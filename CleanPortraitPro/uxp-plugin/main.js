// Чистий Портрет Pro - the panel in Photoshop.
//
// What it does when «Ретушувати обличчя» is pressed:
//   1. reads the picture of the document as Photoshop shows it (its own layers of an earlier run are switched off
//      for that moment, so that nobody is retouched twice);
//   2. sends it to the local server (http://127.0.0.1:18760), which finds the faces and the skin and makes the layers;
//   3. lays the layers over the photo in one group, «Ретуш · Чистий Портрет»: the mended spots and hairs as an
//      ordinary layer, and ONE LAYER FOR EVERY SLIDER in the blend mode Linear Light. Such a layer holds its
//      correction at full strength, and its opacity is the slider's value.
//
// That is what makes the sliders instant: moving one only changes the opacity of its layer - Photoshop does it at
// once, nothing is computed. (The two sliders that say what to LOOK FOR - spots, hairs - need the button.)
// The photo itself is never changed.
//
// Calls to Photoshop the cleaning plugin («Чистий Вініл Pro») does not make, each with a way out:
//   - doc.createLayerGroup, layer.delete (they worked on the owner's PC in 0.1.0);
//   - a layer in the mode Linear Light (new in 0.2.0): the mode is read back after it is set, and when Photoshop
//     has not taken it, the server is asked once more for ONE ordinary layer with everything in it - then the
//     sliders work at the next press of the button, as in 0.1.0;
//   - layer.opacity = n (new in 0.2.0): a slider that could not be applied says so in the status line.
const { app, core, imaging, action, constants } = require("photoshop");
const uxp = require("uxp");
const uxpShell = uxp.shell;
const uxpFs = uxp.storage && uxp.storage.localFileSystem;

const CANDIDATE_URLS = ["http://127.0.0.1:18760", "http://localhost:18760"];
// The same number as in manifest.json and server.py
const PLUGIN_VERSION = "0.3.0";
const PLUGIN_NAME = "Чистий Портрет Pro";
const APP_NAME = "cleanportraitpro";
const LAUNCH_URL = "cleanportrait://start";
let SERVER_URL = CANDIDATE_URLS[0];

const HEALTH_LIMIT_MS = 6000;
const WORK_LIMIT_MS = 10 * 60000;
const SERVER_START_WAIT_MS = 40000;
const SERVER_START_POLL_MS = 700;

// The sliders: the keys are the names the server knows; the values here are what a new installation starts with
const SLIDER_KEYS = ["spots", "hairs", "tone", "smooth", "shine", "undereye", "eyes", "teeth", "body_tone", "body_smooth"];
const DEFAULTS = { spots: 60, hairs: 50, tone: 60, smooth: 0, shine: 0, undereye: 30, eyes: 20, teeth: 30, body_tone: 60, body_smooth: 0 };
// The version in which the standard values last changed. Sliders saved under another set are NOT restored: the
// owner judged 0.2.0 by its standard values («текстуру шкіри не зберегло»), and those very values were what his
// panel had saved.
const STANDARD_SET = "0.3.0";
// These have a layer of their own, and work at once; the other two say what to look for, and need the button
const LIVE_KEYS = ["tone", "smooth", "shine", "undereye", "eyes", "teeth", "body_tone", "body_smooth"];
const SLIDER_TITLES = {
  spots: "Плями та прищі", hairs: "Волосинки на шкірі", tone: "Рівний тон", smooth: "Гладкість", shine: "Блиск",
  undereye: "Під очима", eyes: "Очі", teeth: "Зуби", body_tone: "Тіло: рівний тон", body_smooth: "Тіло: гладкість"
};
const SETTINGS_FILE = "sliders.json";      // in the data folder Photoshop keeps for this plugin

// The layers this plugin makes. They are known by their names: that is how the next run finds what to replace,
// and how a slider finds its layer. A layer of a slider is called as the slider is.
const OWN_MARK = " · Чистий Портрет";
const GROUP_NAME = "Ретуш" + OWN_MARK;
const LAYER_TITLES = Object.assign({ defects: "Плями й волосинки", retouch: "Ретуш (усе разом)" }, SLIDER_TITLES);
const HISTORY_NAME = "Чистий Портрет";
const PERSON_KINDS = ["woman", "man", "child"];
const KIND_WORDS = { woman: "жінка", man: "чоловік", child: "дитина" };
const PLAN_WORDS = { close: "крупний план", medium: "середній план", far: "дальній план" };

const values = Object.assign({}, DEFAULTS);
let isBusy = false;
let serverOnline = false;
let serverLaunchPromise = null;
let activeDragKey = null;
let dragStartValue = 0;
let progressTimer = null;
// who was found in the last run, who is chosen and who is who:
// { docId, count, chosen: {1: true, 2: false, ...}, kinds: {1: "woman", ...}, said: {2: true} - named by the user }
let peopleState = null;
let compareHidden = false;
// Photoshop has refused a layer in the mode Linear Light: until the panel is loaded again the server is asked for
// one ordinary layer (and the sliders work at the next press)
let liveRefused = false;
let liveBusy = false;
let livePending = null;

function el(id) {
  return document.getElementById(id);
}

function delayMs(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function errText(err) {
  return err && err.message ? String(err.message) : String(err);
}

// ------------------------------------------------------------------
// Small pieces of the panel
// ------------------------------------------------------------------
function setStatus(text, kind) {
  const box = el("statusBox");
  if (!box) return;
  box.textContent = text || "";
  box.className = "status" + (kind === "success" ? " success" : kind === "error" ? " error" : "");
}

function setProgress(pct, text) {
  const box = el("progressBox");
  if (!box) return;
  box.classList.add("shown");
  const fill = el("progressFill");
  if (fill) fill.style.width = Math.max(0, Math.min(100, Math.round(pct))) + "%";
  const label = el("progressText");
  if (label) label.textContent = text || "";
}

function hideProgress() {
  const box = el("progressBox");
  if (box) box.classList.remove("shown");
}

function setButtonsDisabled(disabled) {
  ["btnRun", "btnCompare", "btnReset"].forEach((id) => {
    const node = el(id);
    if (node) node.classList.toggle("is-disabled", !!disabled);
  });
}

function setPill(kind, text) {
  const pill = el("srvPill");
  if (pill) pill.className = "srv-pill" + (kind === "ok" ? "" : kind === "off" ? " off" : " loading");
  const label = el("srvText");
  if (label) label.textContent = text;
  const play = el("btnPlay");
  if (play) play.style.display = kind === "off" ? "flex" : "none";
}

function showErrorCard(html) {
  const card = el("errorCard");
  const body = el("errorBody");
  if (body) body.innerHTML = html;
  if (card) card.classList.add("shown");
}

function hideErrorCard() {
  const card = el("errorCard");
  if (card) card.classList.remove("shown");
}

const SERVER_OFF_HTML =
  "Сервер ретуші не відповідає (порт 18760).<br/>" +
  "<b>Що зробити:</b> відкрийте папку програми <b>CleanPortraitPro</b> і двічі клацніть " +
  "<b>start_server.bat</b> — сервер запуститься у вікні, і в ньому буде видно, що не так.<br/>" +
  "Якщо програму на цьому ПК ще не встановлено — спершу запустіть <b>install_windows.bat</b>.";

// ------------------------------------------------------------------
// Sliders
// ------------------------------------------------------------------
function clampValue(raw) {
  const n = Math.round(Number(raw));
  return Number.isFinite(n) ? Math.max(0, Math.min(100, n)) : 0;
}

function showSlider(key) {
  const v = values[key];
  const node = el("sl_" + key);
  if (node) {
    const fill = node.querySelector(".cv-slider-fill");
    const thumb = node.querySelector(".cv-slider-thumb");
    if (fill) fill.style.width = v + "%";
    if (thumb) thumb.style.left = v + "%";
  }
  const label = el("val_" + key);
  if (label) {
    label.textContent = v === 0 ? "вимк." : String(v);
    label.classList.toggle("is-off", v === 0);
  }
}

function setValue(key, raw) {
  if (SLIDER_KEYS.indexOf(key) < 0) return;
  values[key] = clampValue(raw);
  showSlider(key);
}

function sliderFromClientX(key, clientX) {
  const node = el("sl_" + key);
  if (!node) return;
  const rect = node.getBoundingClientRect();
  if (!rect || rect.width <= 0) return;
  setValue(key, ((clientX - rect.left) / rect.width) * 100);
}

// The sliders are kept between sessions in a small file - read and written the way the cleaning plugin keeps its
// settings. A file that is missing or broken changes nothing: the standard values stay.
// Returns "restored", or "older" when the file was saved under other standard values (then nothing is taken from it).
function applySaved(saved) {
  if (!saved || typeof saved !== "object") return "";
  if (saved.standard !== STANDARD_SET) return "older";
  SLIDER_KEYS.forEach((key) => {
    if (typeof saved[key] === "number" && Number.isFinite(saved[key])) values[key] = clampValue(saved[key]);
  });
  return "restored";
}

async function readSettings() {
  try {
    const folder = await uxpFs.getDataFolder();
    const entry = await folder.getEntry(SETTINGS_FILE);
    return applySaved(JSON.parse(await entry.read()));
  } catch (_) {
    return "";
  }
}

async function saveSettings() {
  try {
    const folder = await uxpFs.getDataFolder();
    const file = await folder.createFile(SETTINGS_FILE, { overwrite: true });
    await file.write(JSON.stringify(Object.assign({ standard: STANDARD_SET }, currentParams())));
  } catch (_) {}
}

function currentParams() {
  const out = {};
  SLIDER_KEYS.forEach((key) => { out[key] = values[key]; });
  return out;
}

// ------------------------------------------------------------------
// The packet: [uint32 length of the header][header as JSON][pixels] - both ways
// ------------------------------------------------------------------
function utf8Encode(str) {
  const bytes = [];
  for (let i = 0; i < str.length; i++) {
    let code = str.charCodeAt(i);
    if (code >= 0xd800 && code <= 0xdbff && i + 1 < str.length) {
      const next = str.charCodeAt(i + 1);
      if (next >= 0xdc00 && next <= 0xdfff) {
        code = ((code - 0xd800) << 10) + (next - 0xdc00) + 0x10000;
        i++;
      }
    }
    if (code < 0x80) bytes.push(code);
    else if (code < 0x800) bytes.push(0xc0 | (code >> 6), 0x80 | (code & 0x3f));
    else if (code < 0x10000) bytes.push(0xe0 | (code >> 12), 0x80 | ((code >> 6) & 0x3f), 0x80 | (code & 0x3f));
    else bytes.push(0xf0 | (code >> 18), 0x80 | ((code >> 12) & 0x3f), 0x80 | ((code >> 6) & 0x3f), 0x80 | (code & 0x3f));
  }
  return new Uint8Array(bytes);
}

function utf8Decode(bytes) {
  let out = "";
  let i = 0;
  while (i < bytes.length) {
    const b1 = bytes[i++];
    if (b1 < 0x80) out += String.fromCharCode(b1);
    else if ((b1 & 0xe0) === 0xc0) out += String.fromCharCode(((b1 & 0x1f) << 6) | (bytes[i++] & 0x3f));
    else if ((b1 & 0xf0) === 0xe0) {
      const b2 = bytes[i++] & 0x3f;
      const b3 = bytes[i++] & 0x3f;
      out += String.fromCharCode(((b1 & 0x0f) << 12) | (b2 << 6) | b3);
    } else {
      const b2 = bytes[i++] & 0x3f;
      const b3 = bytes[i++] & 0x3f;
      const b4 = bytes[i++] & 0x3f;
      const cp = (((b1 & 0x07) << 18) | (b2 << 12) | (b3 << 6) | b4) - 0x10000;
      out += String.fromCharCode(0xd800 + (cp >> 10), 0xdc00 + (cp & 0x3ff));
    }
  }
  return out;
}

function encodePacket(head, pixels) {
  const headBytes = utf8Encode(JSON.stringify(head));
  const pxBytes = new Uint8Array(pixels.buffer, pixels.byteOffset, pixels.byteLength);
  const packet = new Uint8Array(4 + headBytes.length + pxBytes.length);
  new DataView(packet.buffer).setUint32(0, headBytes.length, true);
  packet.set(headBytes, 4);
  packet.set(pxBytes, 4 + headBytes.length);
  return packet;
}

// The answer of /retouch -> { head, layers: [{kind, blend, opacity, left, top, width, height, pixels}] }. An answer that
// was cut off on its way must not become a layer: every layer is checked against the bytes that really came.
function decodeAnswer(arrayBuf) {
  const CUT_OFF = "Відповідь сервера обірвалася: шари прийшли не повністю. Спробуйте ще раз.";
  if (!arrayBuf || arrayBuf.byteLength < 4) throw new Error(CUT_OFF);
  const headLen = new DataView(arrayBuf).getUint32(0, true);
  if (headLen <= 0 || 4 + headLen > arrayBuf.byteLength) throw new Error(CUT_OFF);
  const head = JSON.parse(utf8Decode(new Uint8Array(arrayBuf, 4, headLen)));
  const base = 4 + headLen;
  const bytesPerNumber = head.bitDepth === 16 ? 2 : 1;
  const layers = [];
  (head.layers || []).forEach((info) => {
    const need = info.width * info.height * 4 * bytesPerNumber;
    if (!(info.width > 0 && info.height > 0) || info.length !== need || base + info.offset + need > arrayBuf.byteLength) {
      throw new Error(CUT_OFF);
    }
    // (a copy: 16-bit numbers must start at an even byte, and the header before them has any length)
    const piece = arrayBuf.slice(base + info.offset, base + info.offset + need);
    layers.push({
      kind: info.kind,
      blend: info.blend === "linearLight" ? "linearLight" : "normal",
      opacity: clampValue(info.opacity === undefined ? 100 : info.opacity),
      left: info.left,
      top: info.top,
      width: info.width,
      height: info.height,
      pixels: bytesPerNumber === 2 ? new Uint16Array(piece) : new Uint8Array(piece)
    });
  });
  return { head, layers };
}

// ------------------------------------------------------------------
// The server
// ------------------------------------------------------------------
// A request that gives up after `ms` (fetch itself never does).
function fetchLimited(url, opts, ms) {
  if (typeof AbortController === "undefined") return fetch(url, opts);
  const ctrl = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    try { ctrl.abort(); } catch (_) {}
  }, ms);
  return fetch(url, Object.assign({}, opts || {}, { signal: ctrl.signal })).then(
    (resp) => { clearTimeout(timer); return resp; },
    (err) => {
      clearTimeout(timer);
      if (timedOut) throw new Error("Сервер не відповів вчасно. Спробуйте ще раз.");
      throw err;
    }
  );
}

// Asks every address once. Returns { ok, info, wrongVersion }.
async function probeHealth() {
  for (const base of CANDIDATE_URLS) {
    try {
      const resp = await fetchLimited(base + "/health", { method: "GET" }, HEALTH_LIMIT_MS);
      if (!resp.ok) continue;
      const info = await resp.json();
      if (!info || info.app !== APP_NAME) continue;     // some other program answers on this port
      SERVER_URL = base;
      serverOnline = !!info.ok;
      if (info.ok) {
        hideErrorCard();
        // (a server left running by another version of the program is replaced when the button is pressed)
        setPill("ok", info.version === PLUGIN_VERSION ? "Готовий" : "Версія " + info.version);
      } else {
        setPill("off", "Помилка");
        showErrorCard("Сервер запущено, але він не може працювати: " + escapeHtml(info.error || "невідома причина") +
          ".<br/>Запустіть <b>install_windows.bat</b> у папці програми ще раз.");
      }
      return { ok: !!info.ok, info };
    } catch (_) {}
  }
  serverOnline = false;
  setPill("off", "Не запущено");
  return { ok: false, info: null };
}

function escapeHtml(text) {
  return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// Starts the server without a window (the address cleanportrait:// is registered by install_windows.bat) and waits
// until it answers. Returns true when it does.
async function launchServer() {
  if (serverLaunchPromise) return serverLaunchPromise;
  serverLaunchPromise = (async () => {
    const before = await probeHealth();
    if (before.ok) return true;
    setPill("loading", "Старт...");
    let said = "";
    try {
      if (!uxpShell || !uxpShell.openExternal) throw new Error("ця версія Photoshop не вміє запускати програми з панелі");
      const answer = await uxpShell.openExternal(LAUNCH_URL);
      if (typeof answer === "string") said = answer.trim();
    } catch (err) {
      said = errText(err);
    }
    const startedAt = Date.now();
    while (Date.now() - startedAt < SERVER_START_WAIT_MS) {
      await delayMs(SERVER_START_POLL_MS);
      const res = await probeHealth();
      if (res.ok) return true;
      if (res.info) return false;                        // it answers, and says that it cannot work
      setPill("loading", "Старт...");                    // (the probe has just written "not running")
    }
    setPill("off", "Не запущено");
    showErrorCard(SERVER_OFF_HTML + (said ? "<br/>Photoshop відповів на спробу запуску: " + escapeHtml(said) : ""));
    return false;
  })();
  try {
    return await serverLaunchPromise;
  } finally {
    serverLaunchPromise = null;
  }
}

// The server this panel can work with: of the same version. One left running by another version of the program
// (after an update) is asked to leave, and the right one is started in its place.
async function ensureServer() {
  let res = await probeHealth();
  if (res.ok && res.info.version !== PLUGIN_VERSION) {
    setStatus(`Працює сервер версії ${res.info.version}, а панель — версії ${PLUGIN_VERSION}: перезапускаю сервер...`, "info");
    try {
      await fetchLimited(SERVER_URL + "/shutdown", { method: "POST" }, HEALTH_LIMIT_MS);
    } catch (_) {}
    await delayMs(SERVER_START_POLL_MS);
    res = await probeHealth();
    if (res.ok && res.info.version !== PLUGIN_VERSION) {
      setStatus(`Сервер версії ${res.info.version} не зупинився, а панель — версії ${PLUGIN_VERSION}. Закрийте вікно ` +
        "сервера (або запустіть stop_server.bat у папці програми) і натисніть кнопку ще раз.", "error");
      return false;
    }
  }
  if (res.ok) return true;
  if (res.info) return false;
  setStatus("Запускаю сервер ретуші...", "info");
  return launchServer();
}

async function stopServer() {
  try {
    await fetchLimited(SERVER_URL + "/shutdown", { method: "POST" }, HEALTH_LIMIT_MS);
  } catch (_) {}
  await delayMs(600);
  serverOnline = false;
  setPill("off", "Не запущено");
  setStatus("Сервер зупинено. Він запуститься сам, коли натиснете «Ретушувати обличчя».", "info");
}

function startProgressPolling(jobId) {
  stopProgressPolling();
  progressTimer = setInterval(async () => {
    try {
      const resp = await fetchLimited(`${SERVER_URL}/progress?job_id=${encodeURIComponent(jobId)}`, { method: "GET" }, 3000);
      if (!resp.ok) return;
      const p = await resp.json();
      if (p && p.pct > 0 && progressTimer) setProgress(Math.max(12, p.pct * 0.8), p.stage || "");
    } catch (_) {}
  }, 500);
}

function stopProgressPolling() {
  if (progressTimer) clearInterval(progressTimer);
  progressTimer = null;
}

// ------------------------------------------------------------------
// The layers of this plugin in a document
// ------------------------------------------------------------------
function isOwn(name) {
  const text = String(name || "");
  return text.length > OWN_MARK.length && text.slice(-OWN_MARK.length) === OWN_MARK;
}

function layerName(kind) {
  return (LAYER_TITLES[kind] || String(kind)) + OWN_MARK;
}

// Every group or loose layer of this plugin, wherever it lies (the inside of its own groups is not listed).
// The groups «Портрет N · Чистий Портрет» of version 0.1.0 carry the same mark and are found too.
function ownItems(layers, out) {
  const found = out || [];
  if (!layers) return found;
  for (let i = 0; i < layers.length; i++) {
    const l = layers[i];
    if (isOwn(l.name)) found.push(l);
    else if (l.layers && l.layers.length > 0) ownItems(l.layers, found);
  }
  return found;
}

// The layer of a slider, by its name - inside the group of this plugin or loose.
function findOwnLayer(layers, name) {
  if (!layers) return null;
  for (let i = 0; i < layers.length; i++) {
    const l = layers[i];
    if (l.layers && l.layers.length > 0) {
      const inside = findOwnLayer(l.layers, name);
      if (inside) return inside;
    } else if (l.name === name) {
      return l;
    }
  }
  return null;
}

function findOpenDocument(docId) {
  const docs = app.documents || [];
  for (let i = 0; i < docs.length; i++) {
    if (docs[i] && docs[i].id === docId) return docs[i];
  }
  return null;
}

// Inside executeAsModal. The document the result was made for - in front and of the same size - or an Error with
// the sentence the user is shown.
async function documentForResult(docId, width, height) {
  const doc = findOpenDocument(docId);
  if (!doc) throw new Error("Фото, для якого рахувалася ретуш, уже закрито — шари нікуди покласти.");
  if (Math.abs(doc.width - width) > 0.5 || Math.abs(doc.height - height) > 0.5) {
    throw new Error("Поки сервер рахував, розмір фото змінили: шари до нього вже не підходять. Натисніть кнопку ще раз.");
  }
  if (!app.activeDocument || app.activeDocument.id !== docId) {
    try { app.activeDocument = doc; } catch (_) {}
    await delayMs(30);
    if (!app.activeDocument || app.activeDocument.id !== docId) {
      throw new Error("Поки сервер рахував, у Photoshop відкрили інше фото. Поверніться до свого фото і натисніть " +
        "кнопку ще раз — у чуже фото нічого не записано.");
    }
  }
  return doc;
}

// Reads the picture of the document as it is shown, without this plugin's own layers. Inside executeAsModal.
async function readDocument(doc) {
  const own = ownItems(doc.layers);
  const shown = own.filter((l) => l.visible);
  shown.forEach((l) => { l.visible = false; });
  try {
    const px = await imaging.getPixels({ documentID: doc.id, colorSpace: "RGB" });
    const raw = await px.imageData.getData({ chunky: true });
    if (raw instanceof Float32Array) {
      px.imageData.dispose();
      throw new Error("32-бітні HDR-документи не підтримуються. Переведіть фото у 8 або 16 біт/канал.");
    }
    const info = {
      pixels: raw,
      bitDepth: raw instanceof Uint16Array ? 16 : 8,
      width: px.imageData.width,
      height: px.imageData.height,
      channels: px.imageData.components,
      colorProfile: px.imageData.colorProfile || "",
      dispose: () => { try { px.imageData.dispose(); } catch (_) {} }
    };
    if (info.width !== Math.round(doc.width) || info.height !== Math.round(doc.height)) {
      info.dispose();
      throw new Error(`Photoshop віддав картинку ${info.width}×${info.height} px, а фото має ` +
        `${Math.round(doc.width)}×${Math.round(doc.height)} px. Нічого не змінено.`);
    }
    return info;
  } finally {
    shown.forEach((l) => { try { l.visible = true; } catch (_) {} });
  }
}

async function removeItem(item) {
  try {
    await item.delete();
  } catch (_) {
    try { item.visible = false; } catch (__) {}
  }
}

// Is the blend mode Photoshop reports for a layer the one that was asked for? (Compared as words, whatever their
// case: a refusal must mean that Photoshop did not take the mode, not that it spells the name another way.)
function sameMode(got, wanted) {
  return String(got).toLowerCase() === String(wanted).toLowerCase();
}

function liveRefusedError() {
  const err = new Error("Photoshop не прийняв для шару режим «Лінійне світло».");
  err.liveRefused = true;
  return err;
}

// One new layer on top of everything, filled with the pixels of `layer` at their place. Inside executeAsModal.
// A layer of a slider gets the mode Linear Light and the slider's value as its opacity; the mode is read back, and
// a Photoshop that has not taken it is answered with liveRefusedError: grey pixels in an ordinary layer would
// cover the face with a grey patch.
async function addLayer(doc, name, layer, colorProfile) {
  const topBefore = doc.layers && doc.layers.length > 0 ? doc.layers[0] : null;
  const wantLight = layer.blend === "linearLight";
  const light = constants && constants.BlendMode ? constants.BlendMode.LINEARLIGHT : null;
  if (wantLight && !light) throw liveRefusedError();
  const how = wantLight ? { name, opacity: layer.opacity, blendMode: light } : { name, opacity: 100 };
  let made = null;
  try {
    made = doc.createPixelLayer ? await doc.createPixelLayer(how) : await doc.createLayer(how);
  } catch (err) {
    if (wantLight) throw liveRefusedError();
    throw err;
  }
  if (!made) throw new Error("Photoshop не зміг створити новий шар.");
  if (wantLight) {
    if (!sameMode(made.blendMode, light)) {
      try { made.blendMode = light; } catch (_) {}
    }
    if (!sameMode(made.blendMode, light)) {
      await removeItem(made);
      throw liveRefusedError();
    }
    try {
      if (Math.round(made.opacity) !== layer.opacity) made.opacity = layer.opacity;
    } catch (_) {}
  }
  if (topBefore && made.id !== topBefore.id && constants && constants.ElementPlacement) {
    try { await made.move(topBefore, constants.ElementPlacement.PLACEBEFORE); } catch (_) {}
  }
  await action.batchPlay([{ _obj: "select", _target: [{ _ref: "layer", _id: made.id }], makeVisible: true }], {});
  const opts = { width: layer.width, height: layer.height, components: 4, chunky: true, colorSpace: "RGB" };
  let imageData = null;
  try {
    imageData = await imaging.createImageDataFromBuffer(
      layer.pixels, colorProfile ? Object.assign({ colorProfile }, opts) : opts);
  } catch (_) {
    imageData = await imaging.createImageDataFromBuffer(layer.pixels, opts);
  }
  await imaging.putPixels({
    documentID: doc.id,
    layerID: made.id,
    imageData,
    targetBounds: { left: layer.left, top: layer.top },
    replace: true
  });
  imageData.dispose();
  return made;
}

// Lays the answer of the server over the photo. Inside executeAsModal. Returns how many layers were laid.
// The new layers are made first and what an earlier run left is removed after: if Photoshop refuses a layer
// half-way, the new ones are taken back and the document is as it was.
async function writeLayers(doc, answer, colorProfile) {
  // (a selection would fence the pixels in: the cleaning plugin takes it off before putPixels as well)
  await action.batchPlay([{ _obj: "set", _target: [{ _ref: "channel", _property: "selection" }], to: { _enum: "ordinal", _value: "none" } }], {});
  const old = ownItems(doc.layers);
  const made = [];
  try {
    for (const layer of answer.layers) made.push(await addLayer(doc, layerName(layer.kind), layer, colorProfile));
  } catch (err) {
    for (const item of made) await removeItem(item);
    throw err;
  }
  for (const item of old) await removeItem(item);
  if (made.length > 0 && doc.createLayerGroup) {
    try { await doc.createLayerGroup({ name: GROUP_NAME, fromLayers: made }); } catch (_) {}
  }
  return made.length;
}

// ------------------------------------------------------------------
// A slider that has a layer: its value is the opacity of that layer
// ------------------------------------------------------------------
// Sets the opacity of the layers of `keys` in the document in front to the sliders' values. Returns
// { found: how many of those layers exist, plain: true when the document holds the one-layer result }.
async function applyLive(keys) {
  const result = { found: 0, plain: false, error: "" };
  if (!app.activeDocument) return result;
  const doc = app.activeDocument;
  try {
    await core.executeAsModal(async (executionContext) => {
      const todo = [];
      keys.forEach((key) => {
        const layer = findOwnLayer(doc.layers, layerName(key));
        if (!layer) return;
        result.found += 1;
        if (Math.round(layer.opacity) !== values[key]) todo.push([layer, values[key]]);
      });
      result.plain = result.found === 0 && !!findOwnLayer(doc.layers, layerName("retouch"));
      if (todo.length === 0) return;
      const title = keys.length === 1 ? `${HISTORY_NAME}: ${SLIDER_TITLES[keys[0]]} ${values[keys[0]]}` : `${HISTORY_NAME}: повзунки`;
      const suspensionID = await executionContext.hostControl.suspendHistory({ documentID: doc.id, name: title });
      try {
        todo.forEach(([layer, value]) => { layer.opacity = value; });
      } finally {
        await executionContext.hostControl.resumeHistory(suspensionID);
      }
    }, { commandName: HISTORY_NAME + ": повзунок" });
  } catch (err) {
    result.error = errText(err);
  }
  return result;
}

// A slider was let go (or «Стандартні» pressed): what it means for the photo, said in the status line.
async function sliderReleased(keys) {
  if (isBusy) return;
  const live = keys.filter((key) => LIVE_KEYS.indexOf(key) >= 0);
  const search = keys.filter((key) => LIVE_KEYS.indexOf(key) < 0);
  if (liveBusy) {                       // Photoshop is still setting the one before: this one goes next
    livePending = (livePending || []).concat(keys);
    return;
  }
  liveBusy = true;
  try {
    const one = keys.length === 1 ? keys[0] : null;
    const said = one ? `${SLIDER_TITLES[one]}: ${values[one] === 0 ? "вимкнено" : values[one]}` : "Повзунки змінено";
    let res = { found: 0, plain: false, error: "" };
    if (live.length > 0) res = await applyLive(live);
    if (res.error) {
      setStatus(`${said}. Photoshop не дав змінити шар (${res.error}). Натисніть «Ретушувати обличчя» — нові значення буде враховано.`, "error");
    } else if (search.length > 0) {
      setStatus(`${said}. Це — що шукати: натисніть «Ретушувати обличчя», щоб знайти заново.`, "info");
    } else if (res.found > 0) {
      setStatus(`${said} — застосовано одразу (це непрозорість шару «${one ? SLIDER_TITLES[one] : "…"}»).`, "success");
    } else if (res.plain) {
      setStatus(`${said}. Ретуш у цьому фото лежить одним шаром: натисніть «Ретушувати обличчя», щоб застосувати.`, "info");
    } else if (one) {
      setStatus(`${said}.`, "info");
    }
  } finally {
    liveBusy = false;
    if (livePending) {
      const next = livePending.filter((key, i, all) => all.indexOf(key) === i);
      livePending = null;
      sliderReleased(next);
    }
  }
}

// ------------------------------------------------------------------
// Who is retouched
// ------------------------------------------------------------------
function chosenPeople(docId) {
  if (!peopleState || peopleState.docId !== docId) return null;       // another photo: everybody
  const picked = [];
  for (let n = 1; n <= peopleState.count; n++) if (peopleState.chosen[n]) picked.push(n);
  if (picked.length === peopleState.count) return null;                // everybody
  return picked;
}

// What the user has said about who is who, for the server: {number: kind}; null for another photo.
function saidKinds(docId) {
  if (!peopleState || peopleState.docId !== docId) return null;
  const out = {};
  let any = false;
  for (let n = 1; n <= peopleState.count; n++) {
    if (peopleState.said[n]) { out[n] = peopleState.kinds[n]; any = true; }
  }
  return any ? out : null;
}

// For every person: a chip with the number (retouch or leave out) and a chip with who it is (a click changes it).
function renderPeople() {
  const section = el("peopleSection");
  const box = el("peopleChips");
  if (!section || !box) return;
  const show = !!peopleState && peopleState.count > 0;
  section.style.display = show ? "block" : "none";
  box.innerHTML = "";          // (the way the cleaning plugin empties its list of presets)
  if (!show) return;
  for (let n = 1; n <= peopleState.count; n++) {
    const row = document.createElement("div");
    row.className = "person";
    const chip = document.createElement("div");
    chip.className = "chip" + (peopleState.chosen[n] ? " on" : "");
    chip.textContent = String(n);
    chip.setAttribute("data-person", String(n));
    chip.addEventListener("click", () => {
      if (isBusy || !peopleState) return;
      peopleState.chosen[n] = !peopleState.chosen[n];
      renderPeople();
      setStatus(peopleState.chosen[n] ? `№${n} буде відретушовано. Натисніть «Ретушувати обличчя».`
        : `№${n} буде пропущено. Натисніть «Ретушувати обличчя».`, "info");
    });
    const kind = document.createElement("div");
    kind.className = "chip kind" + (peopleState.chosen[n] ? " on" : "");
    kind.textContent = KIND_WORDS[peopleState.kinds[n]] || "?";
    kind.setAttribute("data-kind-of", String(n));
    kind.addEventListener("click", () => {
      if (isBusy || !peopleState) return;
      const at = PERSON_KINDS.indexOf(peopleState.kinds[n]);
      peopleState.kinds[n] = PERSON_KINDS[(at + 1) % PERSON_KINDS.length];
      peopleState.said[n] = true;
      renderPeople();
      setStatus(`№${n} тепер — ${KIND_WORDS[peopleState.kinds[n]]}. Натисніть «Ретушувати обличчя», щоб ретуш стала такою, як для неї.`, "info");
    });
    row.appendChild(chip);
    row.appendChild(kind);
    box.appendChild(row);
  }
}

function rememberPeople(docId, people) {
  const same = peopleState && peopleState.docId === docId && peopleState.count === people.length ? peopleState : null;
  const chosen = {};
  const kinds = {};
  const said = {};
  people.forEach((p) => {
    chosen[p.n] = same ? !!same.chosen[p.n] : true;
    kinds[p.n] = PERSON_KINDS.indexOf(p.kind) >= 0 ? p.kind : "woman";
    said[p.n] = same ? !!same.said[p.n] : false;
  });
  peopleState = { docId, count: people.length, chosen, kinds, said };
  renderPeople();
}

// «№1 жінка: плям 3, волосин 2, родимок залишено 1»
function personSummary(p) {
  const info = p.info || {};
  const parts = [];
  if (info.spots) parts.push(`плям ${info.spots}`);
  if (info.hairs) parts.push(`волосин ${info.hairs}`);
  if (info.moles_kept) parts.push(`родимок залишено ${info.moles_kept}`);
  if (info.note === "no skin found") parts.push("шкіри не знайдено");
  const who = KIND_WORDS[p.kind] ? " " + KIND_WORDS[p.kind] : "";
  return `№${p.n}${who}` + (parts.length ? ": " + parts.join(", ") : "");
}

// ------------------------------------------------------------------
// «Ретушувати обличчя»
// ------------------------------------------------------------------
// The same frame with another header (the pixels are not read from Photoshop a second time).
function repacket(packet, head) {
  const oldLen = new DataView(packet.buffer, packet.byteOffset, 4).getUint32(0, true);
  const headBytes = utf8Encode(JSON.stringify(head));
  const pixels = packet.subarray(4 + oldLen);
  const out = new Uint8Array(4 + headBytes.length + pixels.length);
  new DataView(out.buffer).setUint32(0, headBytes.length, true);
  out.set(headBytes, 4);
  out.set(pixels, 4 + headBytes.length);
  return out;
}

async function askServer(packet, jobId) {
  startProgressPolling(jobId);
  let resp;
  try {
    resp = await fetchLimited(SERVER_URL + "/retouch", {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      body: packet.buffer
    }, WORK_LIMIT_MS);
  } finally {
    stopProgressPolling();
  }
  if (!resp.ok) {
    let text = `Помилка сервера (${resp.status}).`;
    try { const j = await resp.json(); if (j && j.error) text = j.error; } catch (_) {}
    throw new Error(text);
  }
  return decodeAnswer(await resp.arrayBuffer());
}

async function layOver(docId, captured, answer) {
  let count = 0;
  await core.executeAsModal(async (executionContext) => {
    const target = await documentForResult(docId, captured.width, captured.height);
    const suspensionID = await executionContext.hostControl.suspendHistory({ documentID: target.id, name: HISTORY_NAME });
    try {
      count = await writeLayers(target, answer, captured.colorProfile);
    } finally {
      await executionContext.hostControl.resumeHistory(suspensionID);
    }
  }, { commandName: HISTORY_NAME });
  return count;
}

async function runRetouch() {
  if (isBusy) return;
  if (!app.documents || app.documents.length === 0 || !app.activeDocument) {
    setStatus("Спочатку відкрийте фотографію у Photoshop.", "error");
    return;
  }
  const doc = app.activeDocument;
  const mode = String(doc.mode || "").toLowerCase();
  if (mode && !mode.includes("rgb")) {
    setStatus("Переведіть документ у режим RGB (Зображення → Режим → RGB).", "error");
    return;
  }
  const only = chosenPeople(doc.id);
  if (only && only.length === 0) {
    setStatus("Не вибрано жодної людини: натисніть на номер у рядку «Кого ретушувати».", "error");
    return;
  }

  isBusy = true;
  setButtonsDisabled(true);
  setStatus("");
  const startedAt = Date.now();
  try {
    setProgress(3, "Перевіряю сервер...");
    const ready = await ensureServer();
    if (!ready) {
      const said = el("statusBox");
      if (!said || said.className.indexOf("error") < 0) {
        setStatus("Сервер ретуші не запустився — дивіться червону картку вгорі панелі.", "error");
      }
      return;
    }
    if (!app.activeDocument || app.activeDocument.id !== doc.id) {
      setStatus("Сервер готовий. Поки він запускався, фото у Photoshop змінилося — натисніть кнопку ще раз.", "info");
      return;
    }

    setProgress(6, "Читаю фото з Photoshop...");
    const jobId = "p" + Date.now().toString(36) + Math.floor(Math.random() * 1e6).toString(36);
    let captured = null;
    await core.executeAsModal(async () => {
      const got = await readDocument(doc);
      try {
        const head = {
          width: got.width, height: got.height, channels: got.channels, bitDepth: got.bitDepth,
          jobId, params: currentParams(), only, kinds: saidKinds(doc.id), live: !liveRefused
        };
        captured = { head, packet: encodePacket(head, got.pixels), width: got.width, height: got.height, colorProfile: got.colorProfile };
      } finally {
        got.dispose();
      }
    }, { commandName: "Чистий Портрет: читання фото" });

    setProgress(12, "Шукаю обличчя...");
    let answer = await askServer(captured.packet, jobId);
    const people = answer.head.people || [];
    if (people.length === 0) {
      peopleState = null;
      renderPeople();
      setStatus("Облич на фото не знайдено. Обличчя у профіль, дуже темне або дуже дрібне ця версія не бачить, " +
        "а без обличчя вона не знає кольору шкіри й тіло теж не чіпає.", "info");
      return;
    }

    setProgress(88, "Кладу шари у Photoshop...");
    let count = 0;
    let asOne = answer.head.live === false;
    try {
      count = await layOver(doc.id, captured, answer);
    } catch (err) {
      if (!err || !err.liveRefused) throw err;
      // Photoshop would not take a layer in the mode Linear Light: the same frame once more, as one ordinary layer
      liveRefused = true;
      asOne = true;
      setProgress(40, "Photoshop не прийняв режим шару — рахую одним шаром...");
      const head = Object.assign({}, captured.head, { live: false, jobId: jobId + "b" });
      answer = await askServer(repacket(captured.packet, head), head.jobId);
      setProgress(88, "Кладу шар у Photoshop...");
      count = await layOver(doc.id, captured, answer);
    }
    captured.packet = null;

    rememberPeople(doc.id, answer.head.people || people);
    compareHidden = false;
    const btn = el("btnCompare");
    if (btn) {
      btn.classList.remove("active");
      btn.textContent = "До / Після";
    }
    const sec = ((Date.now() - startedAt) / 1000).toFixed(1).replace(".", ",");
    const shown = answer.head.people || people;
    const told = shown.filter((p) => p.done).map(personSummary).join("; ");
    const plan = shown.length > 0 && PLAN_WORDS[shown[0].plan] ? ` Кадр: ${PLAN_WORDS[shown[0].plan]}.` : "";
    if (count === 0) {
      setStatus(`Готово за ${sec} с, але шарів немає: з такими повзунками виправляти нічого. ${told}`, "info");
    } else if (asOne) {
      setStatus(`✓ Готово за ${sec} с. ${told}.${plan} Ретуш лягла ОДНИМ шаром (Photoshop не прийняв режим «Лінійне світло»): ` +
        "повзунки діють після наступного натискання кнопки.", "success");
    } else {
      setStatus(`✓ Готово за ${sec} с. ${told}.${plan} Повзунки «Обличчя», «Очі й зуби» та «Тіло» тепер діють одразу.`, "success");
    }
  } catch (err) {
    setStatus("Помилка: " + errText(err), "error");
    probeHealth();
  } finally {
    stopProgressPolling();
    hideProgress();
    isBusy = false;
    setButtonsDisabled(false);
  }
}

// «До / Після»: the layers of this plugin off and on again
async function toggleCompare() {
  if (isBusy) return;
  if (!app.activeDocument) {
    setStatus("Немає відкритого фото у Photoshop.", "error");
    return;
  }
  try {
    let found = 0;
    await core.executeAsModal(async () => {
      const own = ownItems(app.activeDocument.layers);
      found = own.length;
      if (found === 0) return;
      const anyShown = own.some((l) => l.visible);
      own.forEach((l) => { l.visible = !anyShown; });
      compareHidden = anyShown;
    }, { commandName: "До / Після (Чистий Портрет)" });
    const btn = el("btnCompare");
    if (found === 0) {
      setStatus("Шарів ретуші у цьому фото ще немає.", "info");
      return;
    }
    if (btn) {
      btn.classList.toggle("active", compareHidden);
      btn.textContent = compareHidden ? "До / Після (оригінал)" : "До / Після";
    }
  } catch (err) {
    setStatus("Помилка До/Після: " + errText(err), "error");
  }
}

async function resetSliders() {
  if (isBusy) return;
  const changed = SLIDER_KEYS.filter((key) => values[key] !== DEFAULTS[key]);
  SLIDER_KEYS.forEach((key) => setValue(key, DEFAULTS[key]));
  saveSettings();
  if (changed.length === 0) {
    setStatus("Повзунки вже стоять на стандартних значеннях.", "info");
    return;
  }
  await sliderReleased(changed.length === 1 ? changed : SLIDER_KEYS.slice());
  const box = el("statusBox");
  if (box && changed.length > 1 && box.className.indexOf("error") < 0) {
    const search = changed.some((key) => LIVE_KEYS.indexOf(key) < 0);
    setStatus("Повзунки повернуто до стандартних значень." +
      (search ? " «Плями» й «Волосинки» — що шукати: натисніть «Ретушувати обличчя», щоб знайти заново." : ""), "info");
  }
}

// ------------------------------------------------------------------
// Start
// ------------------------------------------------------------------
function initEvents() {
  SLIDER_KEYS.forEach((key) => {
    const node = el("sl_" + key);
    if (!node) return;
    node.addEventListener("mousedown", (e) => {
      if (e.button !== 0 || isBusy) return;
      e.preventDefault();
      e.stopPropagation();
      activeDragKey = key;
      dragStartValue = values[key];
      sliderFromClientX(key, e.clientX);
    });
  });
  document.addEventListener("mousemove", (e) => {
    if (activeDragKey) sliderFromClientX(activeDragKey, e.clientX);
  });
  document.addEventListener("mouseup", () => {
    if (!activeDragKey) return;
    const key = activeDragKey;
    activeDragKey = null;
    saveSettings();
    if (values[key] !== dragStartValue) sliderReleased([key]);
  });

  el("btnRun").addEventListener("click", runRetouch);
  el("btnCompare").addEventListener("click", toggleCompare);
  el("btnReset").addEventListener("click", resetSliders);
  el("btnStop").addEventListener("click", stopServer);
  el("srvPill").addEventListener("click", () => { setPill("loading", "Перевірка..."); probeHealth(); });
  el("btnPlay").addEventListener("click", launchServer);
  el("btnRetryPlay").addEventListener("click", launchServer);
  el("btnRecheck").addEventListener("click", () => { setPill("loading", "Перевірка..."); probeHealth(); });
}

(async function init() {
  const version = el("brandVersion");
  if (version) version.textContent = "версія " + PLUGIN_VERSION;
  SLIDER_KEYS.forEach(showSlider);
  initEvents();
  const saved = await readSettings();
  SLIDER_KEYS.forEach(showSlider);
  // The panel is loaded together with Photoshop: the server is only asked whether it is there. It is started when
  // the button is pressed, not here.
  const first = await probeHealth();
  if (saved === "older") {
    setStatus("У цій версії інші стандартні значення: повзунки поставлено на них. «Гладкість» і «Блиск» тепер 0 — " +
      "текстура шкіри і світло лишаються.", "info");
    saveSettings();
  } else if (!first.ok && !first.info) {
    setStatus("Сервер ретуші запуститься сам, коли натиснете «Ретушувати обличчя».", "info");
  }
})();
