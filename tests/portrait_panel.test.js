// The panel of «Чистий Портрет Pro» (CleanPortraitPro/uxp-plugin/main.js) run as it is - against a stand-in for
// Photoshop and against the REAL local server.
//
//   node tests/portrait_panel.test.js                 every scenario (about a minute)
//   node tests/portrait_panel.test.js "two people"    only the scenarios whose name has these words
//
// CPP_PYTHON  - the Python that has the server's libraries (default: python3)
// CPP_APP_DIR - another copy of the folder CleanPortraitPro (tests/portrait_try_defects.py proves with it that the
//               test notices a broken one)
//
// What stands in for Photoshop (below, makePhotoshop): documents with layers and groups, the picture of a document
// as its visible layers give it, new layers appearing where Photoshop puts them - above the selected layer, which
// may be INSIDE a group. Everything that changes a document throws when it is called outside executeAsModal, as
// Photoshop does. What it cannot stand in for is Photoshop itself: whether doc.createLayerGroup and layer.delete
// behave on the owner's Photoshop 28 as Adobe documents them was never seen.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawn, spawnSync } = require("child_process");

const ROOT = path.join(__dirname, "..");
const APP_DIR = process.env.CPP_APP_DIR || path.join(ROOT, "CleanPortraitPro");
const PLUGIN_DIR = path.join(APP_DIR, "uxp-plugin");
const SERVER_DIR = path.join(APP_DIR, "server");
const PYTHON = process.env.CPP_PYTHON || "python3";
const PORT = 18793;
const MAIN_SRC = fs.readFileSync(path.join(PLUGIN_DIR, "main.js"), "utf8");
const HTML = fs.readFileSync(path.join(PLUGIN_DIR, "index.html"), "utf8");
const CSS = fs.readFileSync(path.join(PLUGIN_DIR, "styles.css"), "utf8");
const MANIFEST = JSON.parse(fs.readFileSync(path.join(PLUGIN_DIR, "manifest.json"), "utf8"));
const VERSION = MAIN_SRC.match(/^const PLUGIN_VERSION = "([^"]+)";/m)[1];
const OWN = " · Чистий Портрет";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let failed = 0;
let passed = 0;
function ok(cond, name, detail) {
  if (cond) passed++;
  else {
    failed++;
    console.log("FAIL  " + name + (detail ? "  [" + detail + "]" : ""));
  }
  return !!cond;
}

// ---------------------------------------------------------------------------------------------- the stand-in DOM
function makeDom() {
  const els = {};
  class El {
    constructor(id, cls) {
      this.id = id;
      this.className = cls || "";
      this.style = {};
      this.textContent = "";
      this._html = "";
      this.children = [];
      this.handlers = {};
      this.kids = {};
      const self = this;
      this.classList = {
        list: () => self.className.split(/\s+/).filter(Boolean),
        contains: (c) => self.classList.list().includes(c),
        add: (c) => { if (!self.classList.contains(c)) self.className = (self.className + " " + c).trim(); },
        remove: (c) => { self.className = self.classList.list().filter((x) => x !== c).join(" "); },
        toggle: (c, on) => {
          const want = on === undefined ? !self.classList.contains(c) : !!on;
          if (want) self.classList.add(c); else self.classList.remove(c);
        }
      };
    }
    get innerHTML() { return this._html; }
    set innerHTML(v) { this._html = String(v); this.children = []; }      // new contents: the old children are gone
    addEventListener(type, fn) { (this.handlers[type] = this.handlers[type] || []).push(fn); }
    querySelector(sel) { return this.kids[sel] || null; }
    getBoundingClientRect() { return { left: 100, top: 0, width: 200, height: 14 }; }
    appendChild(c) { this.children.push(c); return c; }
    async fire(type, event) {
      for (const fn of this.handlers[type] || []) await fn(Object.assign({ button: 0, preventDefault() {}, stopPropagation() {} }, event || {}));
    }
  }
  for (const line of HTML.split("\n")) {
    const re = /<\w+[^>]*\sid="([^"]+)"[^>]*>/g;
    let m;
    while ((m = re.exec(line))) {
      const cls = (m[0].match(/class="([^"]*)"/) || [null, ""])[1];
      const node = new El(m[1], cls);
      if (cls.split(" ").includes("cv-slider")) {
        if (line.includes("cv-slider-fill")) node.kids[".cv-slider-fill"] = new El(null, "cv-slider-fill");
        if (line.includes("cv-slider-thumb")) node.kids[".cv-slider-thumb"] = new El(null, "cv-slider-thumb");
      }
      const style = (m[0].match(/style="([^"]*)"/) || [null, ""])[1];
      style.split(";").forEach((pair) => {
        const [k, v] = pair.split(":");
        if (k && v) node.style[k.trim()] = v.trim();
      });
      els[m[1]] = node;
    }
  }
  const docHandlers = {};
  return {
    els,
    document: {
      getElementById: (id) => els[id] || null,
      createElement: () => new El(null, ""),
      addEventListener: (type, fn) => { (docHandlers[type] = docHandlers[type] || []).push(fn); }
    },
    fireDocument: (type, event) => (docHandlers[type] || []).forEach((fn) => fn(event || {}))
  };
}

// ---------------------------------------------------------------------------------------------- the stand-in Photoshop
function makePhotoshop() {
  const ps = {
    modal: 0, commands: [], history: [], resumed: 0, selected: null, selectionCleared: 0, fail: {}, float32: false,
    read: [], withProfile: 0, nextId: 100, outside: []
  };
  const guard = (what) => {
    if (ps.modal <= 0) {
      ps.outside.push(what);
      throw new Error("Photoshop: " + what + " outside executeAsModal");
    }
  };
  const listOf = (layer) => (layer.parent ? layer.parent.layers : layer.doc.layers);

  class Layer {
    constructor(doc, name, isGroup) {
      this.id = ps.nextId++;
      this.doc = doc;
      this._name = name;
      this._visible = true;
      this.opacity = 100;
      this.layers = isGroup ? [] : null;
      this.pixels = null;
      this.parent = null;
    }
    get name() { return this._name; }
    get visible() { return this._visible; }
    set visible(v) { guard("layer.visible"); this._visible = !!v; }
    async delete() {
      guard("layer.delete");
      if (ps.fail.delete) throw new Error("Photoshop: the layer cannot be deleted");
      const list = listOf(this);
      list.splice(list.indexOf(this), 1);
      if (ps.selected === this) ps.selected = null;
    }
    async move(ref, placement) {
      guard("layer.move");
      if (placement !== "placeBefore") throw new Error("Photoshop: unknown placement " + placement);
      if (ps.fail.move) throw new Error("Photoshop: cannot move");
      const from = listOf(this);
      from.splice(from.indexOf(this), 1);
      this.parent = ref.parent;
      const to = listOf(ref);
      to.splice(to.indexOf(ref), 0, this);       // "before" = above
    }
  }

  class Doc {
    constructor(id, frame, mode) {
      this.id = id;
      this.width = frame.width;
      this.height = frame.height;
      this.mode = mode || "RGBColorMode";
      this.name = "photo" + id + ".jpg";
      this.layers = [];
      this.base = frame.pixels;
      this.components = frame.channels;
      this.bitDepth = frame.bitDepth;
      this.profile = "sRGB IEC61966-2.1";
    }
    // Photoshop puts a new layer above the selected one - inside its group; with a group selected, inside it at the top
    async createPixelLayer(opts) {
      guard("doc.createPixelLayer");
      if (ps.fail.create) throw new Error("Photoshop: cannot create a layer");
      const layer = new Layer(this, opts.name, false);
      layer.opacity = opts.opacity;
      const sel = ps.selected && ps.selected.doc === this ? ps.selected : null;
      if (sel && sel.layers) {
        layer.parent = sel;
        sel.layers.unshift(layer);
      } else if (sel) {
        layer.parent = sel.parent;
        const list = listOf(sel);
        list.splice(list.indexOf(sel), 0, layer);
      } else {
        this.layers.unshift(layer);
      }
      ps.selected = layer;
      return layer;
    }
    async createLayerGroup(opts) {
      guard("doc.createLayerGroup");
      if (ps.fail.group) throw new Error("Photoshop: cannot create a group");
      const group = new Layer(this, opts.name, true);
      const members = opts.fromLayers.slice().sort((a, b) => order(this, a) - order(this, b));
      const first = members[0];
      const list = listOf(first);
      list.splice(list.indexOf(first), 0, group);
      group.parent = first.parent;
      members.forEach((m) => {
        const l = listOf(m);
        l.splice(l.indexOf(m), 1);
        m.parent = group;
        group.layers.push(m);
      });
      ps.selected = group;
      return group;
    }
  }

  // the place of a layer in the stack, top first
  function order(doc, layer) {
    const flat = [];
    const walk = (list) => list.forEach((l) => { flat.push(l); if (l.layers) walk(l.layers); });
    walk(doc.layers);
    return flat.indexOf(layer);
  }

  function findLayer(doc, id) {
    let hit = null;
    const walk = (list) => list.forEach((l) => { if (l.id === id) hit = l; if (l.layers) walk(l.layers); });
    walk(doc.layers);
    return hit;
  }

  // the picture of a document: its base and every visible layer over it, bottom first
  function picture(doc, onlyBase) {
    const out = doc.base.slice();
    if (onlyBase) return out;
    const full = doc.bitDepth === 16 ? 32768 : 255;
    const c = doc.components;
    const draw = (layer) => {
      if (!layer._visible) return;
      if (layer.layers) {
        for (let i = layer.layers.length - 1; i >= 0; i--) draw(layer.layers[i]);
        return;
      }
      const p = layer.pixels;
      if (!p) return;
      for (let y = 0; y < p.height; y++) {
        for (let x = 0; x < p.width; x++) {
          const s = (y * p.width + x) * 4;
          const a = p.data[s + 3] / full;
          if (a === 0) continue;
          const d = ((p.top + y) * doc.width + p.left + x) * c;
          for (let k = 0; k < 3; k++) out[d + k] = Math.round(out[d + k] * (1 - a) + p.data[s + k] * a);
        }
      }
    };
    for (let i = doc.layers.length - 1; i >= 0; i--) draw(doc.layers[i]);
    return out;
  }

  const app = { documents: [], _active: null };
  Object.defineProperty(app, "activeDocument", {
    get: () => app._active,
    set: (d) => { if (!ps.fail.activate) app._active = d; }
  });

  const photoshop = {
    app,
    constants: { ElementPlacement: { PLACEBEFORE: "placeBefore" } },
    core: {
      executeAsModal: async (fn, opts) => {
        if (ps.modal > 0) throw new Error("Photoshop: a modal command is already running");
        ps.modal++;
        ps.commands.push(opts && opts.commandName);
        try {
          return await fn({
            hostControl: {
              suspendHistory: async (o) => { ps.history.push(o.name); return 7; },
              resumeHistory: async () => { ps.resumed++; }
            }
          });
        } finally {
          ps.modal--;
        }
      }
    },
    action: {
      batchPlay: async (cmds) => {
        guard("action.batchPlay");
        for (const cmd of cmds) {
          if (cmd._obj === "select") {
            const doc = app._active;
            const hit = doc && findLayer(doc, cmd._target[0]._id);
            if (!hit) throw new Error("Photoshop: no such layer to select");
            ps.selected = hit;
          } else if (cmd._obj === "set") {
            ps.selectionCleared++;
          }
        }
        return [];
      }
    },
    imaging: {
      getPixels: async (opts) => {
        if (ps.modal <= 0) { ps.outside.push("imaging.getPixels"); throw new Error("Photoshop: getPixels outside executeAsModal"); }
        if (ps.fail.getPixels) throw new Error("Photoshop: cannot read the pixels");
        const doc = app.documents.find((d) => d.id === opts.documentID);
        const data = ps.float32 ? new Float32Array(8) : picture(doc);
        const item = { disposed: false, hidden: [] };
        const walk = (list) => list.forEach((l) => { if (!l._visible) item.hidden.push(l.name); if (l.layers) walk(l.layers); });
        walk(doc.layers);
        ps.read.push(item);
        return {
          imageData: {
            width: ps.fail.readSize ? doc.width - 1 : doc.width, height: doc.height, components: doc.components, colorProfile: doc.profile,
            getData: async () => data,
            dispose: () => { item.disposed = true; }
          },
          sourceBounds: { left: 0, top: 0, right: doc.width, bottom: doc.height }
        };
      },
      createImageDataFromBuffer: async (typed, opts) => {
        if (typed.length !== opts.width * opts.height * opts.components) throw new Error("Photoshop: the buffer does not fit the size");
        if (opts.colorProfile) ps.withProfile++;
        return { typed, width: opts.width, height: opts.height, components: opts.components, dispose() {} };
      },
      putPixels: async (opts) => {
        guard("imaging.putPixels");
        const doc = app.documents.find((d) => d.id === opts.documentID);
        const layer = doc && findLayer(doc, opts.layerID);
        if (!layer) throw new Error("Photoshop: no such layer");
        const im = opts.imageData;
        const { left, top } = opts.targetBounds;
        if (left < 0 || top < 0 || left + im.width > doc.width || top + im.height > doc.height) throw new Error("Photoshop: pixels outside the canvas");
        const wanted = doc.bitDepth === 16 ? Uint16Array : Uint8Array;
        if (!(im.typed instanceof wanted)) throw new Error("Photoshop: pixels of another bit depth");
        layer.pixels = { data: im.typed, left, top, width: im.width, height: im.height };
      }
    }
  };
  return { ps, photoshop, app, Doc, picture, order, findLayer };
}

// ---------------------------------------------------------------------------------------------- one panel
function makePanel(opts) {
  const o = opts || {};
  const dom = makeDom();
  const shop = makePhotoshop();
  const net = { calls: [], down: !!o.down, intercept: null, before: null };
  const files = Object.assign({}, o.files || {});
  const opened = [];
  const env = { onOpen: null };
  const uxp = {
    shell: {
      openExternal: async (url) => {
        opened.push(url);
        if (env.onOpen) await env.onOpen(url);
        return "";
      }
    },
    storage: {
      localFileSystem: {
        getDataFolder: async () => ({
          getEntry: async (name) => {
            if (!(name in files)) throw new Error("no such file");
            return { read: async () => files[name] };
          },
          createFile: async (name) => ({ write: async (text) => { files[name] = text; } })
        })
      }
    }
  };
  const panelFetch = async (url, init) => {
    const method = (init && init.method) || "GET";
    net.calls.push({ url, method, body: init && init.body });
    if (net.before) await net.before(url, init);
    if (net.down) throw new TypeError("Network request failed");
    if (net.intercept) {
      const r = await net.intercept(url, init);
      if (r) return r;
    }
    return fetch(url.replace(/:18760\b/, ":" + PORT), init);
  };
  let src = MAIN_SRC;
  const swap = (a, b) => {
    if (!src.includes(a)) throw new Error("main.js no longer has: " + a);
    src = src.replace(a, b);
  };
  swap("const SERVER_START_WAIT_MS = 40000;", "const SERVER_START_WAIT_MS = " + (o.startWait || 1200) + ";");
  swap("const SERVER_START_POLL_MS = 700;", "const SERVER_START_POLL_MS = 60;");
  src += "\n;return { runRetouch, toggleCompare, resetSliders, stopServer, launchServer, probeHealth, ownPerson, decodeAnswer, " +
    "encodePacket, values, DEFAULTS, state: () => ({ isBusy, serverOnline, peopleState, compareHidden }) };";
  const make = new Function("require", "document", "window", "fetch", "setTimeout", "setInterval", "clearTimeout", "clearInterval", "console", src);
  const api = make((name) => {
    if (name === "photoshop") return shop.photoshop;
    if (name === "uxp") return uxp;
    throw new Error("the panel asks for an unknown module: " + name);
  }, dom.document, {}, panelFetch, setTimeout, setInterval, clearTimeout, clearInterval, console);
  const panel = Object.assign({ api, dom, net, files, opened, env, els: dom.els }, shop);
  panel.status = () => dom.els.statusBox.textContent;
  panel.statusKind = () => dom.els.statusBox.className;
  panel.open = (frame, mode) => {
    const doc = new shop.Doc(shop.app.documents.length + 1, frame, mode);
    shop.app.documents.push(doc);
    shop.app._active = doc;
    return doc;
  };
  panel.ready = async () => {
    for (let i = 0; i < 100 && dom.els.srvText.textContent === "Перевірка..."; i++) await sleep(20);
    await sleep(30);
  };
  return panel;
}

// ---------------------------------------------------------------------------------------------- helpers
let FRAMES = null;

function frame(name, depth, channels) {
  const f = FRAMES[name];
  let pixels = f.pixels;
  let ch = 3;
  if (channels === 4) {
    const four = new Uint8Array(f.width * f.height * 4);
    for (let i = 0, n = f.width * f.height; i < n; i++) {
      four[i * 4] = pixels[i * 3];
      four[i * 4 + 1] = pixels[i * 3 + 1];
      four[i * 4 + 2] = pixels[i * 3 + 2];
      four[i * 4 + 3] = 255;
    }
    pixels = four;
    ch = 4;
  }
  if (depth === 16) {
    const wide = new Uint16Array(pixels.length);
    for (let i = 0; i < pixels.length; i++) wide[i] = Math.floor((pixels[i] * 32768) / 255);
    pixels = wide;
  } else {
    pixels = pixels.slice();
  }
  return { width: f.width, height: f.height, channels: ch, bitDepth: depth === 16 ? 16 : 8, pixels };
}

// The server asked directly (not through the panel): the picture the layers of its answer give over `frame`
async function serverPicture(fr, head) {
  const meta = Buffer.from(JSON.stringify(Object.assign({ width: fr.width, height: fr.height, channels: fr.channels, bitDepth: fr.bitDepth }, head || {})), "utf8");
  const px = Buffer.from(fr.pixels.buffer, fr.pixels.byteOffset, fr.pixels.byteLength);
  const len = Buffer.alloc(4);
  len.writeUInt32LE(meta.length, 0);
  const resp = await fetch(`http://127.0.0.1:${PORT}/retouch`, { method: "POST", body: Buffer.concat([len, meta, px]) });
  const buf = Buffer.from(await resp.arrayBuffer());
  const headLen = buf.readUInt32LE(0);
  const answer = JSON.parse(buf.slice(4, 4 + headLen).toString("utf8"));
  const out = fr.pixels.slice();
  const full = fr.bitDepth === 16 ? 32768 : 255;
  const bytes = fr.bitDepth === 16 ? 2 : 1;
  for (const l of answer.layers) {
    const start = 4 + headLen + l.offset;
    const raw = buf.slice(start, start + l.length);
    const data = bytes === 2 ? new Uint16Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length)) : new Uint8Array(raw);
    for (let y = 0; y < l.height; y++) {
      for (let x = 0; x < l.width; x++) {
        const s = (y * l.width + x) * 4;
        const a = data[s + 3] / full;
        if (a === 0) continue;
        const d = ((l.top + y) * fr.width + l.left + x) * fr.channels;
        for (let k = 0; k < 3; k++) out[d + k] = Math.round(out[d + k] * (1 - a) + data[s + k] * a);
      }
    }
  }
  return { picture: out, answer };
}

function same(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

function differing(a, b) {
  let n = 0;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) n++;
  return n;
}

// the layers of a document as text: «Портрет 1 · …{Очі й зуби 1 · …, …}»
function stack(doc) {
  const show = (l) => (l.visible ? "" : "(off)") + l.name.replace(OWN, "") + (l.layers ? "{" + l.layers.map(show).join(", ") + "}" : "");
  return doc.layers.map(show).join(" | ");
}

const GROUP = (n) => `Портрет ${n}{Очі й зуби ${n}, Плями й волосинки ${n}, Шкіра ${n}}`;

function sentBodies(panel) {
  return panel.net.calls.filter((c) => c.url.endsWith("/retouch")).map((c) => {
    const buf = Buffer.from(c.body);
    const n = buf.readUInt32LE(0);
    return { head: JSON.parse(buf.slice(4, 4 + n).toString("utf8")), pixels: buf.slice(4 + n) };
  });
}

// ---------------------------------------------------------------------------------------------- scenarios
const scenarios = [];
const scenario = (name, fn) => scenarios.push([name, fn]);

scenario("the files of the panel fit each other", async () => {
  const ids = new Set();
  let m;
  const re = /\bel\("([A-Za-z_0-9]+)"\)/g;
  while ((m = re.exec(MAIN_SRC))) ids.add(m[1]);
  const keys = MAIN_SRC.match(/^const SLIDER_KEYS = \[(.*)\];/m)[1].split(",").map((s) => s.trim().replace(/"/g, ""));
  keys.forEach((k) => { ids.add("sl_" + k); ids.add("val_" + k); });
  const dom = makeDom();
  const missing = [...ids].filter((id) => !dom.els[id]);
  ok(missing.length === 0, "every element main.js asks for is in index.html", missing.join(", "));
  ok(keys.length === 7 && keys.every((k) => dom.els["sl_" + k].kids[".cv-slider-fill"] && dom.els["sl_" + k].kids[".cv-slider-thumb"]),
    "seven sliders, each with its track and its thumb");
  ok(/<link rel="stylesheet" href="styles\.css"/.test(HTML) && /<script src="main\.js"><\/script>/.test(HTML), "index.html loads styles.css and main.js");
  ok(!/:not\(|gradient|display:\s*grid|@media|calc\(/.test(CSS.replace(/\/\*[\s\S]*?\*\//g, "")),
    "styles.css keeps to what Photoshop is known to draw (no :not(), no gradients, no grid)");
  const defined = new Set((CSS.match(/--[\w-]+(?=\s*:)/g) || []));
  const used = [...new Set(CSS.match(/var\((--[\w-]+)\)/g) || [])].map((v) => v.slice(4, -1));
  ok(used.every((v) => defined.has(v)), "every colour variable of styles.css is defined", used.filter((v) => !defined.has(v)).join(", "));
  const classes = new Set();
  (HTML.match(/class="([^"]+)"/g) || []).forEach((c) => c.slice(7, -1).split(/\s+/).forEach((x) => classes.add(x)));
  const reCls = /classList\.(?:add|remove|toggle)\("([\w-]+)"/g;
  while ((m = reCls.exec(MAIN_SRC))) classes.add(m[1]);
  ["success", "error", "off", "loading", "on", "chip", "status", "srv-pill"].forEach((c) => classes.add(c));
  const unstyled = [...classes].filter((c) => !new RegExp("\\." + c + "(?![\\w-])").test(CSS));
  ok(unstyled.length === 0, "every class of the panel has its rule in styles.css", unstyled.join(", "));
  ok(MANIFEST.manifestVersion === 5 && MANIFEST.host.app === "PS" && MANIFEST.main === "index.html" &&
    MANIFEST.entrypoints.length === 1 && MANIFEST.entrypoints[0].type === "panel" && MANIFEST.id === "com.cleanportraitpro.photoshop",
    "manifest.json describes one panel for Photoshop under its own id");
  const cleaning = path.join(ROOT, "CleanVinylPro2", "uxp-plugin", "manifest.json");
  if (fs.existsSync(cleaning)) {
    const theirs = JSON.parse(fs.readFileSync(cleaning, "utf8"));
    ok(theirs.id !== MANIFEST.id && theirs.entrypoints[0].id !== MANIFEST.entrypoints[0].id &&
      JSON.stringify(theirs.requiredPermissions.network.domains) !== JSON.stringify(MANIFEST.requiredPermissions.network.domains) &&
      theirs.requiredPermissions.launchProcess.schemes[0] !== MANIFEST.requiredPermissions.launchProcess.schemes[0],
      "nothing is shared with the cleaning plugin: id, panel, port, start address");
    ok(JSON.stringify(Object.keys(theirs).sort()) === JSON.stringify(Object.keys(MANIFEST).sort()) &&
      JSON.stringify(Object.keys(theirs.requiredPermissions).sort()) === JSON.stringify(Object.keys(MANIFEST.requiredPermissions).sort()),
      "manifest.json has the same fields and permissions as the cleaning plugin's (that one loads in the owner's Photoshop)");
  }
});

scenario("the panel starts: version, sliders, the server is only asked", async () => {
  const p = makePanel({ down: true });
  await p.ready();
  ok(p.els.brandVersion.textContent === "версія " + VERSION, "the version is written under the name", p.els.brandVersion.textContent);
  const shown = Object.keys(p.api.DEFAULTS).map((k) => p.els["val_" + k].textContent).join(" ");
  ok(shown === "60 50 40 30 30 20 30", "the sliders show the standard values", shown);
  ok(p.els.sl_spots.kids[".cv-slider-fill"].style.width === "60%" && p.els.sl_spots.kids[".cv-slider-thumb"].style.left === "60%", "a slider is drawn at its value");
  ok(p.opened.length === 0 && p.ps.commands.length === 0, "nothing is started and Photoshop is not touched at start");
  ok(p.els.srvText.textContent === "Не запущено" && p.els.btnPlay.style.display === "flex" && /запуститься сам/.test(p.status()), "a sleeping server is said plainly", p.status());
  const q = makePanel();
  await q.ready();
  ok(q.els.srvText.textContent === "Готовий" && q.els.btnPlay.style.display === "none" && !q.els.errorCard.classList.contains("shown"), "a running server shows «Готовий»", q.els.srvText.textContent);
});

scenario("one person: the layers lie where the server put them", async () => {
  for (const [depth, channels] of [[8, 3], [8, 4], [16, 3]]) {
    const tag = `${depth} bit, ${channels} channels`;
    const p = makePanel();
    await p.ready();
    const fr = frame("one", depth, channels);
    const doc = p.open(fr);
    const before = fr.pixels.slice();
    await p.els.btnRun.fire("click");
    const want = await serverPicture(fr);
    ok(stack(doc) === GROUP(1), `${tag}: one group with three layers, skin at the bottom`, stack(doc));
    ok(same(p.picture(doc), want.picture) && differing(want.picture, before) > 5000, `${tag}: the document looks exactly as the server's layers make it`,
      `differing numbers: ${differing(p.picture(doc), want.picture)}`);
    ok(same(doc.base, before), `${tag}: the photo itself is not changed`);
    ok(p.ps.history.length === 1 && p.ps.history[0] === "Чистий Портрет" && p.ps.resumed === 1, `${tag}: one step in History`, p.ps.history.join(","));
    ok(p.ps.outside.length === 0, `${tag}: Photoshop is changed only inside a modal command`, p.ps.outside.join(","));
    ok(p.ps.read.length === 1 && p.ps.read[0].disposed, `${tag}: the picture read from Photoshop is released`);
    ok(p.ps.withProfile === 3 && p.ps.selectionCleared === 1, `${tag}: the layers carry the colour profile of the document; a selection is taken off first`);
    ok(/Готово за/.test(p.status()) && /№1/.test(p.status()) && p.statusKind().includes("success"), `${tag}: the panel says what was done`, p.status());
    ok(!p.api.state().isBusy && !p.els.btnRun.classList.contains("is-disabled") && !p.els.progressBox.classList.contains("shown"), `${tag}: the panel is free again`);
    const sent = sentBodies(p);
    ok(sent.length === 1 && sent[0].head.only === null && JSON.stringify(sent[0].head.params) === JSON.stringify(p.api.DEFAULTS) &&
      sent[0].pixels.length === fr.pixels.byteLength, `${tag}: one request, with the sliders and the whole picture`);
    ok(p.els.peopleSection.style.display === "none", `${tag}: one person - no row «Кого ретушувати»`);
  }
});

scenario("a second press replaces the layers, nobody is retouched twice", async () => {
  const p = makePanel();
  await p.ready();
  const fr = frame("one", 8, 3);
  const doc = p.open(fr);
  await p.api.runRetouch();
  const first = p.picture(doc);
  const ids1 = doc.layers[0].layers.map((l) => l.id).join(",");
  await p.api.runRetouch();
  ok(stack(doc) === GROUP(1), "still one group of three layers", stack(doc));
  ok(doc.layers[0].layers.map((l) => l.id).join(",") !== ids1, "the layers are new ones");
  ok(same(p.picture(doc), first), "the picture is the same as after the first press", `differing numbers: ${differing(p.picture(doc), first)}`);
  ok(p.ps.read[0].hidden.length === 0 && p.ps.read[1].hidden.join() === "Портрет 1" + OWN,
    "the photo was read with the group of the first press switched off", p.ps.read[1].hidden.join(", "));
  const sent = sentBodies(p);
  ok(same(sent[0].pixels, sent[1].pixels), "the server got the untouched photo both times");
  ok(doc.layers[0].visible && doc.layers[0].layers.every((l) => l.visible), "after the reading every layer is switched on again");
});

scenario("a slider at 0 takes its layer away at the next press", async () => {
  const p = makePanel();
  await p.ready();
  const doc = p.open(frame("one", 8, 3));
  await p.api.runRetouch();
  ["eyes", "teeth"].forEach((k) => { p.api.values[k] = 0; });
  await p.api.runRetouch();
  ok(stack(doc) === "Портрет 1{Плями й волосинки 1, Шкіра 1}", "no layer of eyes and teeth is left", stack(doc));
  Object.keys(p.api.DEFAULTS).forEach((k) => { p.api.values[k] = 0; });
  await p.api.runRetouch();
  ok(stack(doc) === "" && /шарів немає/.test(p.status()), "everything at 0: the old layers go, the panel says there is nothing to do", stack(doc) + " / " + p.status());
});

scenario("two people: numbered left to right, each in a group, one can be left out", async () => {
  const p = makePanel();
  await p.ready();
  const fr = frame("two", 8, 3);
  const doc = p.open(fr);
  await p.api.runRetouch();
  ok(stack(doc) === GROUP(2) + " | " + GROUP(1), "two groups, each with its own three layers", stack(doc));
  const want = await serverPicture(fr);
  ok(same(p.picture(doc), want.picture), "the document looks exactly as the server's layers make it", `differing: ${differing(p.picture(doc), want.picture)}`);
  ok(want.answer.people[0].box[0] < want.answer.people[1].box[0], "person 1 is the one on the left");
  const g1 = doc.layers[1];
  ok(g1.layers[2].pixels.left + g1.layers[2].pixels.width < fr.width / 2, "the skin of person 1 lies in the left half");
  const chips = p.els.peopleChips.children;
  ok(p.els.peopleSection.style.display === "block" && chips.length === 2 && chips.every((c) => c.className === "chip on") && chips.map((c) => c.textContent).join("") === "12",
    "the row «Кого ретушувати» shows 1 and 2, both chosen");
  const ids1 = g1.layers.map((l) => l.id).join(",");
  const ids2 = doc.layers[0].layers.map((l) => l.id).join(",");
  await chips[0].fire("click");
  ok(p.els.peopleChips.children[0].className === "chip" && p.els.peopleChips.children[1].className === "chip on", "a click on 1 leaves person 1 out");
  await p.api.runRetouch();
  const sent = sentBodies(p);
  ok(JSON.stringify(sent[1].head.only) === "[2]", "the request names person 2 only", JSON.stringify(sent[1].head.only));
  const stillG1 = doc.layers.find((l) => l.name.startsWith("Портрет 1"));
  const newG2 = doc.layers.find((l) => l.name.startsWith("Портрет 2"));
  ok(stack(doc) === GROUP(2) + " | " + GROUP(1) && stillG1.layers.map((l) => l.id).join(",") === ids1 && newG2.layers.map((l) => l.id).join(",") !== ids2,
    "the layers of person 1 are the old ones, of person 2 - new ones", stack(doc));
  ok(same(p.picture(doc), want.picture), "the picture is still right");
  ok(p.els.peopleChips.children[0].className === "chip", "the choice is remembered for the next press");
  await p.els.peopleChips.children[1].fire("click");
  const callsBefore = p.net.calls.length;
  await p.api.runRetouch();
  ok(/Не вибрано жодної людини/.test(p.status()) && p.net.calls.length === callsBefore, "nobody chosen: a sentence, and nothing is sent", p.status());
});

scenario("the layers of one person never land in the group of another", async () => {
  // (Photoshop puts a new layer INTO the selected group: the panel has to take it out)
  const p = makePanel();
  await p.ready();
  const doc = p.open(frame("two", 8, 3));
  await p.api.runRetouch();
  const names = doc.layers.map((g) => g.layers.map((l) => l.name.replace(OWN, "").slice(-1)).join(""));
  ok(names.join(" ") === "222 111", "each group holds only its own person's layers", names.join(" "));
  const q = makePanel();
  await q.ready();
  const doc2 = q.open(frame("two", 8, 3));
  q.ps.fail.group = true;
  await q.api.runRetouch();
  ok(doc2.layers.length === 6 && doc2.layers.every((l) => !l.layers) && /Готово/.test(q.status()),
    "Photoshop refuses to make a group: six loose layers, the run still succeeds", stack(doc2));
  const want = await serverPicture(frame("two", 8, 3));
  ok(same(q.picture(doc2), want.picture), "…and the picture is right all the same");
  q.ps.fail.group = false;
  await q.api.runRetouch();
  ok(stack(doc2) === GROUP(2) + " | " + GROUP(1), "the next press replaces the loose layers by groups", stack(doc2));
});

scenario("layers that are not the plugin's are left alone", async () => {
  const p = makePanel();
  await p.ready();
  const fr = frame("one", 8, 3);
  const doc = p.open(fr);
  // the owner's own layers, one of them named almost like ours
  for (const name of ["Чистий вініл (AI)", "Портрет 1", "Шкіра 1 · Чистий Портрет (копія)"]) {
    p.ps.modal++;
    await doc.createPixelLayer({ name, opacity: 100 });
    p.ps.modal--;
  }
  p.ps.selected = null;
  await p.api.runRetouch();
  await p.api.runRetouch();
  ok(stack(doc) === GROUP(1) + " | Шкіра 1 (копія) | Портрет 1 | Чистий вініл (AI)", "the owner's layers stay, ours lie on top", stack(doc));
  ok(p.ps.read[1].hidden.join() === "Портрет 1" + OWN, "only our group was switched off for the reading", p.ps.read[1].hidden.join(", "));
  const names = [["Портрет 1" + OWN, 1], ["Шкіра 12" + OWN, 12], ["Плями й волосинки 3" + OWN, 3], ["Очі й зуби 2" + OWN, 2], ["Портрет 1", 0],
    ["Фон" + OWN, 0], ["Щось 1" + OWN, 0], ["Шкіра 1" + OWN + " копія", 0], ["", 0], [OWN, 0], ["Шкіра x" + OWN, 0]];
  const wrong = names.filter(([n, want]) => p.api.ownPerson(n) !== want).map(([n]) => n);
  ok(wrong.length === 0, "a layer is ours only by its exact name", wrong.join(" / "));
});

scenario("«До / Після» switches the layers off and on", async () => {
  const p = makePanel();
  await p.ready();
  const fr = frame("two", 8, 3);
  const doc = p.open(fr);
  await p.api.toggleCompare();
  ok(/ще немає/.test(p.status()), "no layers yet: a sentence", p.status());
  await p.api.runRetouch();
  const after = p.picture(doc);
  await p.els.btnCompare.fire("click");
  ok(same(p.picture(doc), fr.pixels) && p.els.btnCompare.classList.contains("active") && /оригінал/.test(p.els.btnCompare.textContent), "first click: the photo as it was");
  await p.els.btnCompare.fire("click");
  ok(same(p.picture(doc), after) && !p.els.btnCompare.classList.contains("active"), "second click: the retouch again");
  await p.els.btnCompare.fire("click");
  await p.api.runRetouch();
  ok(same(p.picture(doc), after) && !p.els.btnCompare.classList.contains("active") && p.els.btnCompare.textContent === "До / Після",
    "a press on «Ретушувати» while the layers are off gives them back switched on", stack(doc));
});

scenario("no face on the photo", async () => {
  const p = makePanel();
  await p.ready();
  const doc = p.open(frame("none", 8, 3));
  await p.api.runRetouch();
  ok(/Облич на фото не знайдено/.test(p.status()) && stack(doc) === "" && p.ps.history.length === 0, "a sentence, no layer, no step in History", p.status());
  ok(!p.api.state().isBusy && p.els.peopleSection.style.display === "none", "the panel is free again");
});

scenario("the server sleeps: the button wakes it", async () => {
  const p = makePanel({ down: true });
  await p.ready();
  const doc = p.open(frame("one", 8, 3));
  p.env.onOpen = async () => { await sleep(150); p.net.down = false; };
  await p.api.runRetouch();
  ok(p.opened.join() === "cleanportrait://start", "the start address is opened once", p.opened.join());
  ok(stack(doc) === GROUP(1) && /Готово/.test(p.status()) && p.els.srvText.textContent === "Готовий", "the retouch goes on by itself when the server answers", p.status());
});

scenario("the server does not start", async () => {
  const p = makePanel({ down: true, startWait: 400 });
  await p.ready();
  const doc = p.open(frame("one", 8, 3));
  await p.api.runRetouch();
  ok(p.opened.length === 1 && p.els.errorCard.classList.contains("shown") && /start_server\.bat/.test(p.els.errorBody.innerHTML) && /install_windows\.bat/.test(p.els.errorBody.innerHTML),
    "the red card says what to run", p.els.errorBody.innerHTML.slice(0, 80));
  ok(/не запустився/.test(p.status()) && p.statusKind().includes("error"), "the status says so", p.status());
  ok(p.ps.commands.length === 0 && stack(doc) === "" && !p.api.state().isBusy && !p.els.btnRun.classList.contains("is-disabled"), "Photoshop was not touched; the panel is free");
  ok(p.els.srvText.textContent === "Не запущено" && p.els.btnPlay.style.display === "flex", "the pill shows «Не запущено» with the ▶ button");
  // Photoshop refuses to open the address
  const q = makePanel({ down: true, startWait: 300 });
  await q.ready();
  q.open(frame("one", 8, 3));
  q.env.onOpen = async () => { throw new Error("Launch denied by the user"); };
  await q.api.runRetouch();
  ok(/Launch denied by the user/.test(q.els.errorBody.innerHTML), "what Photoshop answered to the start is repeated on the card");
});

scenario("something else answers on the port", async () => {
  const json = (o) => new Response(JSON.stringify(o), { status: 200, headers: { "Content-Type": "application/json" } });
  const p = makePanel({ startWait: 300 });
  p.net.intercept = async (url) => (url.endsWith("/health") ? json({ ok: true, app: "cleanvinylpro2", version: "4.24.0" }) : null);
  await p.ready();
  p.open(frame("one", 8, 3));
  await p.api.runRetouch();
  ok(p.els.srvText.textContent === "Не запущено" && p.opened.length === 1 && sentBodies(p).length === 0, "another program is not taken for our server: no photo is sent to it");

  // a server of another version of this program: asked to leave, the right one started
  const q = makePanel();
  let old = true;
  q.net.intercept = async (url, init) => {
    if (!old) return null;
    if (url.endsWith("/shutdown")) { old = false; q.net.down = true; return json({ ok: true }); }
    if (url.endsWith("/health")) return json({ ok: true, app: "cleanportraitpro", version: "0.0.1" });
    return new Response("old server", { status: 500 });
  };
  await q.ready();
  ok(q.els.srvText.textContent === "Версія 0.0.1", "an older server is shown by its version", q.els.srvText.textContent);
  const doc = q.open(frame("one", 8, 3));
  q.env.onOpen = async () => { q.net.down = false; };
  await q.api.runRetouch();
  const order = q.net.calls.map((c) => c.method + " " + c.url.split("/").pop().split("?")[0]).filter((c) => !c.startsWith("GET progress"));
  ok(order.includes("POST shutdown") && q.opened.length === 1 && order.indexOf("POST shutdown") < order.indexOf("POST retouch") && stack(doc) === GROUP(1),
    "the older server is stopped, the right one started, the retouch done", order.join(", "));

  // …and one that will not leave
  const r = makePanel();
  r.net.intercept = async (url) => (url.endsWith("/health") || url.endsWith("/shutdown") ? json({ ok: true, app: "cleanportraitpro", version: "0.0.1" }) : null);
  await r.ready();
  const doc3 = r.open(frame("one", 8, 3));
  await r.api.runRetouch();
  ok(/не зупинився/.test(r.status()) && /stop_server\.bat/.test(r.status()) && sentBodies(r).length === 0 && stack(doc3) === "", "an older server that stays: a sentence, no photo sent", r.status());
});

scenario("the server answers with an error or half an answer", async () => {
  const p = makePanel();
  await p.ready();
  const doc = p.open(frame("one", 8, 3));
  p.net.intercept = async (url) => (url.endsWith("/retouch")
    ? new Response(JSON.stringify({ ok: false, error: "Помилка сервера: щось зламалося" }), { status: 500 }) : null);
  await p.api.runRetouch();
  ok(p.status() === "Помилка: Помилка сервера: щось зламалося" && stack(doc) === "" && !p.api.state().isBusy, "the sentence of the server is shown", p.status());

  for (const [name, cut] of [["half of the pixels", (b) => b.slice(0, b.length - 5000)], ["three bytes", (b) => b.slice(0, 3)], ["the header only", (b) => b.slice(0, 4 + b.readUInt32LE(0))]]) {
    const q = makePanel();
    await q.ready();
    const d = q.open(frame("one", 8, 3));
    q.net.intercept = async (url, init) => {
      if (!url.endsWith("/retouch")) return null;
      const real = await fetch(url.replace(/:18760\b/, ":" + PORT), init);
      return new Response(cut(Buffer.from(await real.arrayBuffer())), { status: 200 });
    };
    await q.api.runRetouch();
    ok(/обірвалася/.test(q.status()) && stack(d) === "" && q.ps.history.length === 0, `${name}: «the answer was cut off», no layer`, q.status());
  }

  // a header that lies about a layer
  const r = makePanel();
  await r.ready();
  const d = r.open(frame("one", 8, 3));
  r.net.intercept = async (url, init) => {
    if (!url.endsWith("/retouch")) return null;
    const real = Buffer.from(await (await fetch(url.replace(/:18760\b/, ":" + PORT), init)).arrayBuffer());
    const n = real.readUInt32LE(0);
    const head = JSON.parse(real.slice(4, 4 + n).toString("utf8"));
    head.layers[0].width += 1;
    const hb = Buffer.from(JSON.stringify(head), "utf8");
    const len = Buffer.alloc(4);
    len.writeUInt32LE(hb.length, 0);
    return new Response(Buffer.concat([len, hb, real.slice(4 + n)]), { status: 200 });
  };
  await r.api.runRetouch();
  ok(/обірвалася/.test(r.status()) && stack(d) === "", "a layer whose size does not fit its bytes is refused", r.status());
});

scenario("the photo changes while the server works", async () => {
  const cases = [
    ["closed", (p, doc) => { p.app.documents.splice(0, 1); p.app._active = null; }, /уже закрито/],
    ["resized", (p, doc) => { doc.width -= 10; }, /розмір фото змінили/],
    ["another photo in front, and Photoshop will not switch back", (p, doc) => { p.open(frame("none", 8, 3)); p.ps.fail.activate = true; }, /інше фото/]
  ];
  for (const [name, change, want] of cases) {
    const p = makePanel();
    await p.ready();
    const doc = p.open(frame("one", 8, 3));
    p.net.before = async (url) => { if (url.endsWith("/retouch")) change(p, doc); };
    await p.api.runRetouch();
    const others = p.app.documents.filter((d) => d !== doc);
    ok(want.test(p.status()) && stack(doc) === "" && others.every((d) => stack(d) === "") && !p.api.state().isBusy, `${name}: a sentence, nothing written anywhere`, p.status());
  }
  // another photo in front, Photoshop switches back: the layers go to the right photo
  const p = makePanel();
  await p.ready();
  const doc = p.open(frame("one", 8, 3));
  let other = null;
  p.net.before = async (url) => { if (url.endsWith("/retouch") && !other) other = p.open(frame("none", 8, 3)); };
  await p.api.runRetouch();
  ok(stack(doc) === GROUP(1) && stack(other) === "" && p.app.activeDocument === doc, "another photo in front: the layers go to the photo they were made for", stack(doc));
});

scenario("documents the panel cannot work with", async () => {
  const p = makePanel();
  await p.ready();
  await p.api.runRetouch();
  ok(/відкрийте фотографію/.test(p.status()) && p.net.calls.filter((c) => c.method === "POST").length === 0, "no document: a sentence", p.status());
  const doc = p.open(frame("one", 8, 3), "CMYKColorMode");
  await p.api.runRetouch();
  ok(/режим RGB/.test(p.status()) && p.ps.commands.length === 0, "CMYK: a sentence, Photoshop not touched", p.status());
  doc.mode = "RGBColorMode";
  p.ps.float32 = true;
  await p.api.runRetouch();
  ok(/32-бітні/.test(p.status()) && sentBodies(p).length === 0 && p.ps.read[0].disposed, "32 bit: a sentence, nothing sent, the picture released", p.status());
  p.ps.float32 = false;
  p.ps.fail.readSize = true;
  await p.api.runRetouch();
  ok(/Photoshop віддав картинку/.test(p.status()) && sentBodies(p).length === 0, "a picture of another size than the document: refused", p.status());
  p.ps.fail.readSize = false;
  await p.api.runRetouch();
  ok(stack(doc) === GROUP(1), "after that the same panel works", p.status());
  p.ps.fail.getPixels = true;
  await p.api.runRetouch();
  ok(/cannot read the pixels/.test(p.status()) && doc.layers[0].visible && doc.layers[0].layers.every((l) => l.visible) && !p.api.state().isBusy,
    "the reading fails: the layers that were switched off for it are on again", p.status());
});

scenario("Photoshop refuses to delete or to create", async () => {
  const p = makePanel();
  await p.ready();
  const fr = frame("one", 8, 3);
  const doc = p.open(fr);
  await p.api.runRetouch();
  const first = p.picture(doc);
  p.ps.fail.delete = true;
  await p.api.runRetouch();
  ok(same(p.picture(doc), first) && /Готово/.test(p.status()), "old layers that cannot be deleted are switched off: the picture is right", stack(doc));
  p.ps.fail.delete = false;
  await p.api.runRetouch();
  ok(stack(doc) === GROUP(1), "the next press clears the leftovers too", stack(doc));
  const q = makePanel();
  await q.ready();
  q.open(frame("one", 8, 3));
  q.ps.fail.create = true;
  await q.api.runRetouch();
  ok(/cannot create a layer/.test(q.status()) && q.ps.resumed === 1 && !q.api.state().isBusy, "no layer can be created: the error is shown, History is closed, the panel is free", q.status());
});

scenario("sliders: drag, save, restore", async () => {
  const p = makePanel();
  await p.ready();
  await p.els.sl_tone.fire("mousedown", { clientX: 250 });            // the slider spans x 100..300
  ok(p.api.values.tone === 75 && p.els.val_tone.textContent === "75", "a press at three quarters sets 75", String(p.api.values.tone));
  p.dom.fireDocument("mousemove", { clientX: 40 });
  ok(p.api.values.tone === 0 && p.els.val_tone.textContent === "вимк." && p.els.val_tone.classList.contains("is-off"), "dragged past the left end: 0, shown as «вимк.»");
  p.dom.fireDocument("mousemove", { clientX: 900 });
  ok(p.api.values.tone === 100, "dragged past the right end: 100");
  p.dom.fireDocument("mousemove", { clientX: 133 });
  p.dom.fireDocument("mouseup", {});
  await sleep(30);
  p.dom.fireDocument("mousemove", { clientX: 250 });
  ok(p.api.values.tone === 17, "after the button is released the slider no longer follows the mouse", String(p.api.values.tone));
  ok(JSON.parse(p.files["sliders.json"]).tone === 17 && Object.keys(JSON.parse(p.files["sliders.json"])).length === 7, "the values are written to the plugin's data folder", p.files["sliders.json"]);
  await p.els.sl_tone.fire("mousedown", { clientX: 250, button: 2 });
  ok(p.api.values.tone === 17, "the right mouse button does not move a slider");

  const q = makePanel({ files: { "sliders.json": p.files["sliders.json"] } });
  await q.ready();
  ok(q.api.values.tone === 17 && q.els.val_tone.textContent === "17" && q.api.values.spots === 60, "the next start reads them back");
  const doc = q.open(frame("one", 8, 3));
  await q.api.runRetouch();
  ok(sentBodies(q)[0].head.params.tone === 17, "…and the request carries them");
  await q.els.btnReset.fire("click");
  await sleep(30);
  ok(JSON.stringify(q.api.values) === JSON.stringify(q.api.DEFAULTS) && JSON.parse(q.files["sliders.json"]).tone === 40 && q.els.val_tone.textContent === "40", "«Стандартні» puts every slider back and saves that");

  for (const [name, text] of [["broken", "{not json"], ["of another kind", JSON.stringify({ tone: "many", spots: 1e9, hairs: -5, eyes: null, extra: 1 })]]) {
    const r = makePanel({ files: { "sliders.json": text } });
    await r.ready();
    const v = r.api.values;
    ok(v.tone === 40 && v.eyes === 20 && Object.keys(v).length === 7 && v.spots >= 0 && v.spots <= 100 && v.hairs >= 0, `a settings file that is ${name} harms nothing`, JSON.stringify(v));
  }
});

scenario("a second press while the first is working is ignored", async () => {
  const p = makePanel();
  await p.ready();
  const doc = p.open(frame("one", 8, 3));
  const a = p.api.runRetouch();
  const b = p.api.runRetouch();
  await p.api.toggleCompare();
  await Promise.all([a, b]);
  ok(sentBodies(p).length === 1 && stack(doc) === GROUP(1), "one request, one group", stack(doc));
});

scenario("«Зупинити сервер» stops it, the next press starts it again", async () => {
  const p = makePanel();
  await p.ready();
  let stopped = false;
  p.net.intercept = async (url) => {
    if (url.endsWith("/shutdown")) { stopped = true; p.net.down = true; return new Response("{\"ok\": true}", { status: 200 }); }
    return null;
  };
  await p.els.btnStop.fire("click");
  ok(stopped && p.els.srvText.textContent === "Не запущено" && /запуститься сам/.test(p.status()), "the server is asked to stop and the panel says so", p.status());
  const doc = p.open(frame("one", 8, 3));
  p.env.onOpen = async () => { p.net.down = false; };
  await p.api.runRetouch();
  ok(p.opened.length === 1 && stack(doc) === GROUP(1), "the next press starts it and works");
});

// ---------------------------------------------------------------------------------------------- run
async function main() {
  const wanted = process.argv.slice(2);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "cpp_panel_"));
  const made = spawnSync(PYTHON, [path.join(ROOT, "tests", "portrait_checks.py"), "frames", tmp], { encoding: "utf8" });
  if (made.status !== 0) {
    console.log("The trial frames could not be made (set CPP_PYTHON to a Python with the server's libraries):\n" + made.stdout + made.stderr);
    process.exit(2);
  }
  const listed = JSON.parse(fs.readFileSync(path.join(tmp, "frames.json"), "utf8"));
  FRAMES = {};
  for (const [name, f] of Object.entries(listed)) FRAMES[name] = Object.assign({}, f, { pixels: new Uint8Array(fs.readFileSync(path.join(tmp, f.file))) });

  const server = spawn(PYTHON, [path.join(SERVER_DIR, "server.py")], {
    cwd: SERVER_DIR, env: Object.assign({}, process.env, { CLEAN_PORTRAIT_TEST_PORT: String(PORT), PYTHONIOENCODING: "utf-8" }), stdio: ["ignore", "pipe", "pipe"]
  });
  let serverSaid = "";
  server.stdout.on("data", (d) => { serverSaid += d; });
  server.stderr.on("data", (d) => { serverSaid += d; });
  let up = false;
  for (let i = 0; i < 150 && !up && server.exitCode === null; i++) {
    try { up = (await fetch(`http://127.0.0.1:${PORT}/health`)).ok; } catch (_) { await sleep(100); }
  }
  if (!up) {
    console.log("The server did not start:\n" + serverSaid);
    process.exit(2);
  }
  const t0 = Date.now();
  let ran = 0;
  try {
    for (const [name, fn] of scenarios) {
      if (wanted.length && !wanted.some((w) => name.includes(w))) continue;
      ran++;
      const before = failed;
      try {
        await fn();
      } catch (err) {
        failed++;
        console.log("FAIL  " + name + ": the scenario stopped: " + (err && err.stack ? err.stack.split("\n").slice(0, 4).join(" | ") : err));
      }
      console.log((failed === before ? "ok    " : "BAD   ") + name);
    }
  } finally {
    try { await fetch(`http://127.0.0.1:${PORT}/shutdown`, { method: "POST" }); } catch (_) {}
    await sleep(400);
    if (server.exitCode === null) server.kill();
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  console.log(`\n${ran} scenarios, ${passed + failed} checks, ${failed} failed, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  process.exit(failed ? 1 : 0);
}

main();
