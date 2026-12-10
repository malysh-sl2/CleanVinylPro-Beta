// Runs the real setIdleUnloadSec / buildSettingsSnapshot / applySettingsSnapshot / applyPresetDefaultMoves of the
// plugin (main.js) in a stub environment and checks:
//   - the move of the idle-unload default from 30 s to 2 minutes;
//   - that the settings added in 4.3.0 (automatic preset; the AUTO button of the fractions as the user left it and
//     as the active preset made it) are read from old and new files and written back;
//   - the one-time moves of changed preset defaults (4.4.0: "Циклорама" 0 -> 65 in four built-in presets; 4.5.0:
//     smoke protection off except in "Зйомка з димом", "Темний ключ" with dust 92 -> 80 and "Циклорама" 0 -> 65):
//     made once, only where the stored value is still the former default, never in the user's own presets;
//   - the built-in presets added by a new version (4.5.0: three dark presets by framing) land under the preset
//     they follow, once, and never come back after the user deleted them;
//   - the automatic preset knows the dark framings;
//   - 4.7.0: the edge of the brush and the eraser (soft unless a file says otherwise) is read and written back; the
//     speed mode of an older file is not read - the file written back names the one mode that is left;
//   - 4.9.0: the slider of the single hairs ("strayHair") is read, applied and part of what makes the preview out
//     of date; a preset that does not name it - every built-in one - leaves the tool off;
//   - 4.17.0: "Глибина" is 10 in the three dark presets that have the corner tool (the owner: «я поставив 10 став
//     одразу»): on a PC that holds its presets they get it once, the slider of the active one follows, a value
//     the user chose stays, "Темний ближній план" and the light presets are left alone;
//   - 4.18.0: the tick «Стійки» is the user's own switch (the owner: «я ставлю галочку щзі стойками а вона
//     відключається зроби як я посллідніраз ш так би вона і другий раз була»): kept with the settings, read from
//     a file of an older version the way the tick stood there, carried by every set of values, written into no
//     preset, put by a click by hand on «Без стійок (AI)» and taken off by nothing but the user;
//   - 4.22.0: the things clicked with the tool «Предмет» make the preview out of date only while «Стійки» is
//     ticked; the clicked points travel with the requests of the window as copies; what the window says about
//     the things. (The tick «Лишати предмети» of 4.22.0 and 4.23.0 - "keepThings" - is gone since 4.24.0: no
//     set of values names it, the settings neither write nor read "thingsOn".)
//   - 4.24.0: «Рівняти одяг» is the user's own switch (the owner: «кнопка одягу за стантарно увімкнена має
//     бути»): on until the user takes it off, kept with the settings ("dressOn"), on for a file of an older
//     version whatever stood among its values, carried by every set of values, written into no preset; the
//     strength of the ironing stays the preset's.
//   node tests/plugin_settings.test.js
const fs = require("fs");
const path = require("path");
// (CV_PLUGIN_DIR points the test at another copy of the plugin - tests/try_defects.py proves with it that the
// test notices a broken one)
const PLUGIN_DIR = process.env.CV_PLUGIN_DIR || path.join(__dirname, "..", "CleanVinylPro2", "uxp-plugin");
const src = fs.readFileSync(path.join(PLUGIN_DIR, "main.js"), "utf8");

function grab(name) {
  const start = src.indexOf("function " + name + "(");
  if (start < 0) throw new Error("function not found in main.js: " + name);
  let depth = 0;
  for (let k = src.indexOf("{", start); k < src.length; k++) {
    if (src[k] === "{") depth++;
    else if (src[k] === "}" && --depth === 0) return src.slice(start, k + 1);
  }
  throw new Error("unbalanced braces in " + name);
}

const consts = src.match(
  /const DEFAULT_IDLE_UNLOAD_SEC = .*;\nconst LEGACY_IDLE_UNLOAD_SEC = .*;.*\nconst SETTINGS_SCHEMA_VERSION = .*;\nlet idleUnloadSec = .*;\nlet settingsMigrated = .*;/
);
if (!consts) throw new Error("idle-unload constants block not found in main.js");

const code = `
${consts[0]}
const speedMode = "quality";
let activePresetId = "std", makeMaskDefault = false, fracAuto = true, fracAutoUser = true, autoPreset = true;
let deletedDefaultIds = [], knownDefaultIds = [], presetsList = [], appliedPresetMoves = [];
const sessState = { brushSize: 24, brushSoft: true };
let detailPreview = false;
let mixEnabled = false;
let standsEnabled = false;
let dressSmoothEnabled = true;
const sliders = { gSlMix: 50 };
function getSliderVal(id) { return sliders[id]; }
function setSliderVal(id, v) { sliders[id] = Math.max(0, Math.min(100, Math.round(Number(v) || 0))); return sliders[id]; }
function updateSliderVisuals() {}
function sayInWindow() {}
function updateRecomputeButton() {}
function scheduleExactPreview() {}
function cancelExactTimer() {}
function stopBackgroundRun() {}
function updatePreviewBadge() {}
function updateModeBadge() {}
const pills = [30, 120, 300, 0].map((sec) => ({ dataset: { sec: String(sec) }, active: sec === 120 }));
pills.forEach((p) => (p.classList = { toggle: (cls, on) => (p.active = on) }));
function el(id) { return id === "gIdlePills" ? { querySelectorAll: () => pills } : null; }
function scheduleSaveSettings() {}
function readCurrentConfig() { return {}; }
function applyConfig() {}
${grab("setIdleUnloadSec")}
${grab("setAutoPreset")}
${grab("setDetailPreview")}
${grab("updateBrushEdgeUI")}
${grab("setBrushSoft")}
${grab("buildSettingsSnapshot")}
${grab("applySettingsSnapshot")}
module.exports = function run(snapshot, standsBefore, dressBefore) {
  idleUnloadSec = DEFAULT_IDLE_UNLOAD_SEC;
  settingsMigrated = false;
  fracAuto = fracAutoUser = autoPreset = true;
  detailPreview = false;
  mixEnabled = false;
  standsEnabled = !!standsBefore;   // (how the tick stands before the file is read: a backup is read into a running panel)
  dressSmoothEnabled = dressBefore === undefined ? true : !!dressBefore;   // (a panel that has just started: on)
  sliders.gSlMix = 50;
  sessState.brushSoft = true;
  pills.forEach((p) => (p.active = Number(p.dataset.sec) === 120));
  applySettingsSnapshot(snapshot);
  return {
    sec: idleUnloadSec,
    migrated: settingsMigrated,
    activePill: pills.filter((p) => p.active).map((p) => Number(p.dataset.sec)),
    saved: buildSettingsSnapshot()
  };
};
`;
const mod = { exports: null };
new Function("module", code)(mod);
const run = mod.exports;

const cases = [
  ["nothing saved yet", {}, 120, false],
  ["old settings, untouched default 30 s", { schemaVersion: 4, idleUnloadSec: 30 }, 120, true],
  ["very old settings without a schema, 30 s", { idleUnloadSec: 30 }, 120, true],
  ["old settings, user chose 5 min", { schemaVersion: 4, idleUnloadSec: 300 }, 300, false],
  ["old settings, user chose Keep", { schemaVersion: 4, idleUnloadSec: 0 }, 0, false],
  ["old settings, user chose 2 min", { schemaVersion: 4, idleUnloadSec: 120 }, 120, false],
  ["new settings, user chose 30 s again", { schemaVersion: 5, idleUnloadSec: 30 }, 30, false],
  ["new settings, 2 min", { schemaVersion: 5, idleUnloadSec: 120 }, 120, false],
  ["broken value", { schemaVersion: 5, idleUnloadSec: "abc" }, 120, false]
];

let failed = 0;
for (const [name, snapshot, expSec, expMigrated] of cases) {
  const r = run(snapshot);
  const ok =
    r.sec === expSec &&
    r.migrated === expMigrated &&
    r.saved.schemaVersion === 5 &&
    r.saved.idleUnloadSec === expSec &&
    JSON.stringify(r.activePill) === JSON.stringify([expSec]);
  if (!ok) {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r));
  }
}
// [name, saved file, expected in the file written back: autoPreset, fracAuto (the user's choice), fracAutoNow]
const newKeys = [
  ["a file of 4.2.0: the automatic preset is on, AUTO as saved", { schemaVersion: 5, fracAuto: true }, true, true, true],
  ["a file of 4.2.0 with AUTO switched off", { schemaVersion: 5, fracAuto: false }, true, false, false],
  ["automatic preset switched off", { schemaVersion: 5, autoPreset: false, fracAuto: true }, false, true, true],
  ["a preset that names its fractions was active", { schemaVersion: 5, fracAuto: true, fracAutoNow: false }, true, true, false],
  ["nothing saved yet", {}, true, true, true],
  ["broken values are ignored", { autoPreset: "no", fracAuto: 0, fracAutoNow: "x" }, true, true, true]
];
for (const [name, snapshot, expAutoPreset, expUser, expNow] of newKeys) {
  const r = run(snapshot);
  if (r.saved.autoPreset !== expAutoPreset || r.saved.fracAuto !== expUser || r.saved.fracAutoNow !== expNow) {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r.saved));
  }
}
// 4.10.0: "Детальний перегляд" is off unless the settings say that the user ticked it
// [name, saved file, expected in the file written back: detailPreview]
const detailKeys = [
  ["nothing saved yet: the fast window", {}, false],
  ["a file of 4.9.0 (no word of it): the fast window", { schemaVersion: 5, brushSoft: true, autoPreset: true }, false],
  ["the detailed preview was ticked", { schemaVersion: 5, detailPreview: true }, true],
  ["the detailed preview was unticked", { schemaVersion: 5, detailPreview: false }, false],
  ["a broken value is ignored", { schemaVersion: 5, detailPreview: "yes" }, false]
];
for (const [name, snapshot, expDetail] of detailKeys) {
  const r = run(snapshot);
  if (r.saved.detailPreview !== expDetail) {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r.saved));
  }
}
// 4.12.0: the mixer brush is the user's own switch, kept with the settings - off, at 50, unless they say otherwise
// [name, saved file, expected in the file written back: mixOn, mixStrength]
const mixKeys = [
  ["nothing saved yet: the mixer brush is off, at 50", {}, false, 50],
  ["a file of 4.11.0 (no word of it): off, at 50", { schemaVersion: 5, detailPreview: false, brushSoft: true }, false, 50],
  ["the mixer brush was ticked, at 70", { schemaVersion: 5, mixOn: true, mixStrength: 70 }, true, 70],
  ["it was unticked, the strength stays", { schemaVersion: 5, mixOn: false, mixStrength: 35 }, false, 35],
  ["a strength out of range is brought into it", { schemaVersion: 5, mixOn: true, mixStrength: 250 }, true, 100],
  ["broken values are ignored", { schemaVersion: 5, mixOn: "yes", mixStrength: "strong" }, false, 50]
];
for (const [name, snapshot, expOn, expStrength] of mixKeys) {
  const r = run(snapshot);
  if (r.saved.mixOn !== expOn || r.saved.mixStrength !== expStrength) {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r.saved));
  }
}
// 4.18.0: the tick «Стійки» is the user's own switch, kept with the settings. A file of an older version holds the
// tick among the values of the controls ("cfg"), the way it stood when the file was last written.
// [name, saved file, expected in the file written back: standsOn, how the tick stands before the file is read]
const standsKeys = [
  ["nothing saved yet: the stands stay in the frame", {}, false],
  ["the tick stands, a backup of 4.18.0 made with it off is read: off", { schemaVersion: 5, standsOn: false, cfg: { removeStands: false } }, false, true],
  ["the tick stands, a backup of 4.17.0 made with it off is read: off", { schemaVersion: 5, autoPreset: true, cfg: { spots: 80, removeStands: false } }, false, true],
  ["the tick stands, a file that says nothing of it is read: it stays", { schemaVersion: 5, autoPreset: true, mixOn: true }, true, true],
  ["a file of 4.17.0 written while the tick stood: the tick is on", { schemaVersion: 5, autoPreset: true, cfg: { spots: 80, removeStands: true } }, true],
  ["a file of 4.17.0 written while the tick was off: off", { schemaVersion: 5, autoPreset: true, cfg: { spots: 80, removeStands: false } }, false],
  ["a file of 4.17.0 without the values of the controls: off", { schemaVersion: 5, autoPreset: true, mixOn: true }, false],
  ["a file of 4.18.0, the tick left on", { schemaVersion: 5, standsOn: true, cfg: { removeStands: true } }, true],
  ["a file of 4.18.0, the tick left off", { schemaVersion: 5, standsOn: false, cfg: { removeStands: false } }, false],
  ["the word of 4.18.0 goes before the values of the controls: off", { schemaVersion: 5, standsOn: false, cfg: { removeStands: true } }, false],
  ["...and on", { schemaVersion: 5, standsOn: true, cfg: { removeStands: false } }, true],
  ["broken values are ignored", { schemaVersion: 5, standsOn: "yes", cfg: { removeStands: 1 } }, false],
  ["a broken word, a sound value of the controls: the value counts", { schemaVersion: 5, standsOn: 1, cfg: { removeStands: true } }, true]
];
for (const [name, snapshot, expOn, before] of standsKeys) {
  const r = run(snapshot, before);
  if (r.saved.standsOn !== expOn) {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r.saved));
  }
}
// 4.24.0: the tick «Лишати предмети» of 4.22.0 and 4.23.0 is gone. Whatever a file says of it, the file written
// back holds no "thingsOn".
// [name, saved file]
const goneKeys = [
  ["nothing saved yet", {}],
  ["a file of 4.23.0, the tick left on", { schemaVersion: 5, standsOn: true, thingsOn: true }],
  ["a file of 4.23.0, the tick left off", { schemaVersion: 5, standsOn: true, thingsOn: false }],
  ["a value among the controls (no version ever wrote one there)", { schemaVersion: 5, cfg: { keepThings: true } }]
];
for (const [name, snapshot] of goneKeys) {
  const r = run(snapshot);
  if ("thingsOn" in r.saved || "keepThings" in r.saved) {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r.saved));
  }
}
// 4.24.0: «Рівняти одяг» - the user's own switch, kept with the settings. ON unless the user took it off: a file
// of an older version holds the switch among the values of the controls ("cfg"), the way the last preset left
// it - mostly off - and that is NOT read.
// [name, saved file, expected in the file written back: dressOn, how the switch stands before the file is read]
const dressKeys = [
  ["nothing saved yet: the clothing is ironed", {}, true],
  ["a file of 4.23.0 written while the clothing was off: on", { schemaVersion: 5, autoPreset: true, cfg: { spots: 80, dressSmooth: false, dressStrength: 45 } }, true],
  ["a file of 4.23.0 written while it was on: on", { schemaVersion: 5, autoPreset: true, cfg: { spots: 80, dressSmooth: true } }, true],
  ["a file of 4.23.0 without the values of the controls: on", { schemaVersion: 5, autoPreset: true, mixOn: true }, true],
  ["a file of 4.24.0, the switch left off", { schemaVersion: 5, dressOn: false, cfg: { dressSmooth: false } }, false],
  ["a file of 4.24.0, the switch left on", { schemaVersion: 5, dressOn: true, cfg: { dressSmooth: true } }, true],
  ["the word goes before the values of the controls: off", { schemaVersion: 5, dressOn: false, cfg: { dressSmooth: true } }, false],
  ["...and on", { schemaVersion: 5, dressOn: true, cfg: { dressSmooth: false } }, true],
  ["the switch is off, a backup of 4.24.0 made with it on is read: on", { schemaVersion: 5, dressOn: true }, true, false],
  ["the switch is off, a file that says nothing of it is read: it stays off", { schemaVersion: 5, autoPreset: true, mixOn: true }, false, false],
  ["the switch is off, a file of 4.23.0 with the value on among the controls is read: it stays off", { schemaVersion: 5, cfg: { dressSmooth: true } }, false, false],
  ["broken values are ignored", { schemaVersion: 5, dressOn: "no", cfg: { dressSmooth: 0 } }, true],
  ["...also while the switch is off", { schemaVersion: 5, dressOn: 1 }, false, false]
];
for (const [name, snapshot, expOn, before] of dressKeys) {
  const r = run(snapshot, false, before);
  if (r.saved.dressOn !== expOn) {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r.saved));
  }
}
// [name, saved file, expected in the file written back: brushSoft, speedMode]
const brushKeys = [
  ["nothing saved yet: the soft edge", {}, true],
  ["a file of 4.6.0 (no word of the edge, fast mode): soft edge, the one mode", { schemaVersion: 5, speedMode: "fast", brushSize: 40 }, true],
  ["the hard edge was chosen", { schemaVersion: 5, speedMode: "quality", brushSoft: false }, false],
  ["the soft edge was chosen", { schemaVersion: 5, brushSoft: true }, true],
  ["a broken value is ignored", { schemaVersion: 5, brushSoft: "hard", speedMode: 7 }, true]
];
for (const [name, snapshot, expSoft] of brushKeys) {
  const r = run(snapshot);
  if (r.saved.brushSoft !== expSoft || r.saved.speedMode !== "quality") {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r.saved));
  }
}
// ------------------------------------------------------------------ one-time moves of changed preset defaults
const movesConst = src.match(/const PRESET_DEFAULT_MOVES = \[[\s\S]*?\n\];\n/);
if (!movesConst) throw new Error("PRESET_DEFAULT_MOVES not found in main.js");
const switchesConst = src.match(/const PRESET_SWITCHES = \{[\s\S]*?\n\};\n/);
if (!switchesConst) throw new Error("PRESET_SWITCHES not found in main.js");
const movesCode = `
${movesConst[0]}
${switchesConst[0]}
const speedMode = "quality";
let activePresetId = "std", makeMaskDefault = false, fracAuto = true, fracAutoUser = true, autoPreset = true;
let idleUnloadSec = 120, settingsMigrated = false, smokeEnabled = true;
const DEFAULT_IDLE_UNLOAD_SEC = 120, LEGACY_IDLE_UNLOAD_SEC = 30, SETTINGS_SCHEMA_VERSION = 5;
let deletedDefaultIds = [], knownDefaultIds = [], presetsList = [], appliedPresetMoves = [];
const sessState = { brushSize: 24 };
let detailPreview = false;
let mixEnabled = false;
let standsEnabled = false;
let dressSmoothEnabled = true;
function setDetailPreview(on) { detailPreview = !!on; }
function updateSliderVisuals() {}
const sliders = {};
function el() { return null; }
function getSliderVal(id) { return sliders[id] ?? 0; }
function setSliderVal(id, v) { sliders[id] = v; return v; }
function setIdleUnloadSec() {}
function readCurrentConfig() {
  return { cycCurve: getSliderVal("gSlCyc"), cycDepth: getSliderVal("gSlDepth"), spots: getSliderVal("gSlSpots"), smokeOn: smokeEnabled };
}
function applyConfig(cfg) {
  const c = cfg || {};
  setSliderVal("gSlCyc", c.cycCurve ?? 0);
  setSliderVal("gSlDepth", c.cycDepth ?? 0);
  setSliderVal("gSlSpots", c.spots ?? 75);
  smokeEnabled = c.smokeOn !== undefined ? !!c.smokeOn : false;
}
${grab("setAutoPreset")}
${grab("buildSettingsSnapshot")}
${grab("applySettingsSnapshot")}
${grab("applyPresetDefaultMoves")}
module.exports = function runMoves(presets, snapshot, times) {
  presetsList = JSON.parse(JSON.stringify(presets));
  appliedPresetMoves = [];
  activePresetId = "std";
  setSliderVal("gSlCyc", 0);
  setSliderVal("gSlDepth", 0);
  setSliderVal("gSlSpots", 75);
  smokeEnabled = true;
  if (snapshot) applySettingsSnapshot(snapshot);
  const changed = [];
  for (let i = 0; i < (times || 1); i++) changed.push(applyPresetDefaultMoves());
  const cyc = {}, spots = {}, smoke = {}, depth = {};
  presetsList.forEach((p) => { cyc[p.id] = p.cfg.cycCurve; spots[p.id] = p.cfg.spots; smoke[p.id] = p.cfg.smokeOn; depth[p.id] = p.cfg.cycDepth; });
  return { changed, cyc, spots, smoke, depth, slider: getSliderVal("gSlCyc"), depthSlider: getSliderVal("gSlDepth"), spotsSlider: getSliderVal("gSlSpots"),
           smokeNow: smokeEnabled, saved: buildSettingsSnapshot() };
};
`;
const modMoves = { exports: null };
new Function("module", movesCode)(modMoves);
const runMoves = modMoves.exports;

// (read from next to the plugin under test: tests/try_defects.py puts a copy of the file there, so that a defect
// in the server's list of presets is seen here as well)
const defaultsNow = JSON.parse(fs.readFileSync(path.join(PLUGIN_DIR, "..", "server", "presets_defaults.json"), "utf8"));
// "Зйомка з димом" was a built-in preset up to 4.12.0 (taken out in 4.13.0: the owner asked for it). The PCs of
// earlier versions hold it, so the lists of those versions are built with it, the way 4.12.0 shipped it.
const SMOKE_PRESET_412 = {
  id: "smoke", name: "Зйомка з димом", color: "#56d8c9", builtin: true,
  cfg: { spots: 72, scuffs: 65, blur: 0, cycCurve: 0, feather: 60, seamOn: true, seam: 80, edge: 75, smokeOn: true, smoke: 95, grain: 90, shadow: true, removeStands: false, master: 100, fracFine: true, fracMed: true, fracLarge: true, dressSmooth: false, dressStrength: 40, cleanPasses: 1 }
};
const defaultsThen = (() => {
  const list = JSON.parse(JSON.stringify(defaultsNow));
  list.splice(list.findIndex((p) => p.id === "clean_stands"), 0, JSON.parse(JSON.stringify(SMOKE_PRESET_412)));
  return list;
})();
// The built-in presets as the PCs of earlier versions hold them
const IDS_440 = ["std", "medium_shot", "closeup", "wide_shot", "lowkey", "smoke", "clean_stands", "gentle"];
const FLOOR_440 = ["std", "medium_shot", "wide_shot", "clean_stands"];      // "Циклорама" 65 since 4.4.0
const SMOKE_OFF = IDS_440.filter((id) => id !== "smoke");                     // smoke protection off since 4.5.0
// (a preset saved before 4.14.0 has no word of "Глибина")
const noDepth = (cfg) => { const c = Object.assign({}, cfg); delete c.cycDepth; return c; };
const older = (cycOf) => defaultsThen.filter((p) => IDS_440.includes(p.id)).map((p) => Object.assign({}, p, {
  cfg: Object.assign(noDepth(p.cfg), { cycCurve: cycOf(p.id), smokeOn: true }, p.id === "lowkey" ? { spots: 92 } : {})
}));
const as430 = () => older(() => 0);
const as440 = () => older((id) => (FLOOR_440.includes(id) ? 65 : 0));
const mine = { id: "my_1", name: "Мій", builtin: false, cfg: { cycCurve: 0, spots: 92, smokeOn: true } };
const MOVES_4130 = ["cyc65", "smokeOff", "lowkeySpots80", "lowkeyCyc65"];
const MOVES_4160 = MOVES_4130.concat(["depth60"]);
const ALL_MOVES = MOVES_4160.concat(["darkDepth10"]);
const cycNow = Object.fromEntries(IDS_440.map((id) => [id, FLOOR_440.includes(id) || id === "lowkey" ? 65 : 0]));
const smokeNow = Object.fromEntries(IDS_440.map((id) => [id, id === "smoke"]));
const same = (got, want) => Object.keys(want).every((id) => got[id] === want[id]);
let moveCases = 0;
function moveCase(name, ok, r) {
  moveCases++;
  if (!ok) {
    failed++;
    console.log("FAIL " + name + " -> " + JSON.stringify(r));
  }
}
let r = runMoves(as430(), { schemaVersion: 5, activePresetId: "wide_shot", cfg: { cycCurve: 0, spots: 85, smokeOn: true } });
moveCase("presets of 4.3.0: every move is made, the controls of the active preset follow",
  r.changed[0] === true && same(r.cyc, cycNow) && same(r.smoke, smokeNow) && r.spots.lowkey === 80 && r.spots.wide_shot === 85 &&
  r.slider === 65 && r.smokeNow === false && ALL_MOVES.every((id) => r.saved.presetMoves.includes(id)), r);
r = runMoves(as430(), { schemaVersion: 5, activePresetId: "wide_shot", cfg: { cycCurve: 0 } }, 2);
moveCase("the moves are made once", r.changed[0] === true && r.changed[1] === false && same(r.cyc, cycNow) && same(r.smoke, smokeNow), r);
const edited = as430();
edited.find((p) => p.id === "std").cfg.cycCurve = 40;
r = runMoves(edited.concat([mine]), { schemaVersion: 5, activePresetId: "std", cfg: { cycCurve: 40, smokeOn: true } });
moveCase("a value the user chose stays; the user's own preset is never touched",
  r.cyc.std === 40 && r.cyc.wide_shot === 65 && r.slider === 40 &&
  r.cyc.my_1 === 0 && r.spots.my_1 === 92 && r.smoke.my_1 === true, r);
r = runMoves(as430(), { schemaVersion: 5, activePresetId: "smoke", cfg: { cycCurve: 0, spots: 72, smokeOn: true } });
moveCase("the controls are left alone when the active preset is not one a move names",
  r.slider === 0 && r.spotsSlider === 72 && r.smokeNow === true && r.cyc.smoke === 0 && r.smoke.smoke === true && r.cyc.std === 65, r);
r = runMoves(as430().concat([mine]), { schemaVersion: 5, activePresetId: "my_1", cfg: { cycCurve: 0, spots: 92, smokeOn: true } });
moveCase("...or is the user's own", r.slider === 0 && r.spotsSlider === 92 && r.smokeNow === true && r.cyc.my_1 === 0, r);
r = runMoves(as430(), { schemaVersion: 5, activePresetId: "std", cfg: { cycCurve: 0, smokeOn: true }, presetMoves: ALL_MOVES });
moveCase("settings that remember the moves: what the user set afterwards stays",
  r.changed[0] === false && r.cyc.std === 0 && r.cyc.wide_shot === 0 && r.slider === 0 && r.smoke.std === true && r.smokeNow === true && r.spots.lowkey === 92, r);
r = runMoves(defaultsNow, null);
moveCase("a fresh install: nothing to move, the moves are remembered",
  r.cyc.std === 65 && r.cyc.lowkey === 65 && r.cyc.closeup === 0 && r.smoke.std === false && r.smoke.smoke === undefined && r.spots.lowkey === 80 &&
  ALL_MOVES.every((id) => r.saved.presetMoves.includes(id)), r);
r = runMoves(as430(), { schemaVersion: 5, presetMoves: "broken", activePresetId: "std", cfg: { cycCurve: 0 } });
moveCase("a broken list in the file counts as no list", r.changed[0] === true && r.cyc.std === 65, r);

// 4.4.0 -> 4.5.0: the PC remembers the move of 4.4.0 and holds its presets
const back0 = as440();
back0.find((p) => p.id === "std").cfg.cycCurve = 0;   // "Циклорама" put back to 0 by the user after 4.4.0
r = runMoves(back0.concat([mine]), { schemaVersion: 5, activePresetId: "lowkey", cfg: { cycCurve: 0, spots: 92, smokeOn: true }, presetMoves: ["cyc65"] });
moveCase("presets of 4.4.0: smoke off everywhere but in the smoke preset, the dark preset gets dust 80 and the corner tool",
  r.changed[0] === true && same(r.smoke, smokeNow) && r.spots.lowkey === 80 && r.cyc.lowkey === 65 &&
  r.cyc.std === 0 && r.cyc.wide_shot === 65 && r.smoke.my_1 === true && r.spots.my_1 === 92, r);
moveCase("...and the controls of the active dark preset follow all three", r.spotsSlider === 80 && r.slider === 65 && r.smokeNow === false, r);
const tuned = as440();
Object.assign(tuned.find((p) => p.id === "lowkey").cfg, { spots: 85, cycCurve: 30 });
tuned.find((p) => p.id === "closeup").cfg.smokeOn = false;   // already switched off by the user
r = runMoves(tuned, { schemaVersion: 5, activePresetId: "lowkey", cfg: { cycCurve: 30, spots: 70, smokeOn: false }, presetMoves: ["cyc65"] });
moveCase("values the user chose in the dark preset stay, on the controls too",
  r.spots.lowkey === 85 && r.cyc.lowkey === 30 && r.spotsSlider === 70 && r.slider === 30 && r.smokeNow === false && r.smoke.closeup === false && r.smoke.lowkey === false, r);
r = runMoves(as440(), { schemaVersion: 5, activePresetId: "std", cfg: { cycCurve: 65, spots: 75, smokeOn: true }, presetMoves: ["cyc65"] }, 2);
moveCase("the smoke switch of the active preset goes off once; switched on again by the user it stays on",
  r.changed[0] === true && r.changed[1] === false && r.smokeNow === false && r.slider === 65, r);

// 4.13.0 -> 4.14.0: "Глибина" (the wider cove of the corner tool) is 60 in the light presets with a floor;
// 4.16.0 -> 4.17.0: ...and 10 in the dark presets with a floor. A PC of 4.13.0 gets both.
const LIGHT_FLOOR = ["std", "medium_shot", "wide_shot", "clean_stands"];
const DARK_FLOOR = ["lowkey", "lowkey_medium", "lowkey_wide"];
const shipsDepth = (id) => (LIGHT_FLOOR.includes(id) ? 60 : DARK_FLOOR.includes(id) ? 10 : 0);
const as4130 = () => defaultsNow.map((p) => Object.assign({}, p, { cfg: noDepth(p.cfg) }));
const depthNow = Object.fromEntries(defaultsNow.map((p) => [p.id, shipsDepth(p.id) || undefined]));
r = runMoves(as4130().concat([mine]), { schemaVersion: 5, activePresetId: "wide_shot", cfg: { cycCurve: 65, spots: 85, smokeOn: false }, presetMoves: MOVES_4130 }, 2);
moveCase("presets of 4.13.0: the light presets with a floor get depth 60, the dark ones with a floor 10, the close ones and the user's own nothing; once",
  r.changed[0] === true && r.changed[1] === false && same(r.depth, depthNow) && r.depth.my_1 === undefined &&
  r.saved.presetMoves.includes("depth60") && r.saved.presetMoves.includes("darkDepth10"), r);
moveCase("...and the slider of the active light preset follows; nothing else of it moves", r.depthSlider === 60 && r.slider === 65 && r.spotsSlider === 85 && r.smokeNow === false, r);
r = runMoves(as4130(), { schemaVersion: 5, activePresetId: "lowkey", cfg: { cycCurve: 65, spots: 80, smokeOn: false }, presetMoves: MOVES_4130 });
moveCase("the slider of an active dark preset goes to 10, not to 60", r.depthSlider === 10 && r.depth.lowkey === 10 && r.depth.std === 60, r);
const deep = as4130();
deep.find((p) => p.id === "std").cfg.cycDepth = 25;
r = runMoves(deep, { schemaVersion: 5, activePresetId: "std", cfg: { cycCurve: 65, cycDepth: 25 }, presetMoves: MOVES_4130 });
moveCase("a depth the user chose stays, in the preset and on the slider", r.depth.std === 25 && r.depthSlider === 25 && r.depth.wide_shot === 60, r);
r = runMoves(defaultsNow, { schemaVersion: 5, activePresetId: "std", cfg: { cycCurve: 65, cycDepth: 0 }, presetMoves: ALL_MOVES });
moveCase("depth put back to 0 by the user after 4.14.0 stays at 0", r.changed[0] === false && r.depthSlider === 0, r);
moveCase("presets_defaults.json: the light presets with a floor carry depth 60, the dark ones with a floor 10, every other preset 0",
  defaultsNow.every((p) => p.cfg.cycDepth === shipsDepth(p.id)), defaultsNow.map((p) => [p.id, p.cfg.cycDepth]));

// 4.16.0 -> 4.17.0: "Глибина" 10 in the dark presets with a floor. The owner had put 10 on the slider of a low-key
// frame himself; asked whether the dark presets should come with it: «я поставив 10 став одразу».
// (a PC of 4.16.0: every built-in preset as it shipped then - the dark ones with depth 0 - and the moves up to depth60)
const as4160 = () => defaultsNow.map((p) => Object.assign({}, p, { cfg: Object.assign({}, p.cfg, DARK_FLOOR.includes(p.id) ? { cycDepth: 0 } : {}) }));
const depth4170 = Object.fromEntries(defaultsNow.map((p) => [p.id, shipsDepth(p.id)]));
const dark = (id, over) => Object.assign({}, defaultsNow.find((p) => p.id === id).cfg, { cycDepth: 0 }, over || {});
r = runMoves(as4160().concat([mine]), { schemaVersion: 5, activePresetId: "lowkey_wide", cfg: dark("lowkey_wide"), presetMoves: MOVES_4160 }, 2);
moveCase("presets of 4.16.0: the three dark presets with a floor get depth 10, once; no other preset moves",
  r.changed[0] === true && r.changed[1] === false && same(r.depth, depth4170) && r.depth.lowkey_close === 0 && r.depth.my_1 === undefined &&
  r.saved.presetMoves.includes("darkDepth10") && r.saved.presetMoves.length === ALL_MOVES.length, r);
moveCase("...the slider of the active dark preset follows; nothing else of it moves", r.depthSlider === 10 && r.slider === 65 && r.spotsSlider === 80 && r.smokeNow === false, r);
r = runMoves(as4160(), { schemaVersion: 5, activePresetId: "lowkey_wide", cfg: dark("lowkey_wide", { cycDepth: 10 }), presetMoves: MOVES_4160 });
moveCase("the owner's PC: 10 put on the slider by hand and never saved - the slider stays at 10, the preset gets it",
  r.changed[0] === true && r.depthSlider === 10 && r.depth.lowkey_wide === 10 && r.depth.lowkey === 10 && r.depth.lowkey_medium === 10, r);
r = runMoves(as4160(), { schemaVersion: 5, activePresetId: "lowkey", cfg: dark("lowkey", { cycDepth: 35 }), presetMoves: MOVES_4160 });
moveCase("another depth on the slider of the active dark preset stays; its preset still gets 10", r.depthSlider === 35 && r.depth.lowkey === 10, r);
const chosen = as4160();
chosen.find((p) => p.id === "lowkey_wide").cfg.cycDepth = 25;   // saved into the preset by the user
chosen.find((p) => p.id === "lowkey_medium").cfg.cycDepth = 10;  // (the same value as the new default: nothing to do there)
r = runMoves(chosen, { schemaVersion: 5, activePresetId: "lowkey_wide", cfg: dark("lowkey_wide", { cycDepth: 25 }), presetMoves: MOVES_4160 });
moveCase("a depth the user saved into a dark preset stays, in the preset and on the slider",
  r.depth.lowkey_wide === 25 && r.depthSlider === 25 && r.depth.lowkey_medium === 10 && r.depth.lowkey === 10, r);
r = runMoves(as4160(), { schemaVersion: 5, activePresetId: "lowkey_close", cfg: dark("lowkey_close"), presetMoves: MOVES_4160 });
moveCase("\"Темний ближній план\" has no corner tool: its preset and its slider stay at 0",
  r.depth.lowkey_close === 0 && r.depthSlider === 0 && r.slider === 0 && r.depth.lowkey_wide === 10, r);
r = runMoves(as4160(), { schemaVersion: 5, activePresetId: "wide_shot", cfg: Object.assign({}, defaultsNow.find((p) => p.id === "wide_shot").cfg), presetMoves: MOVES_4160 });
moveCase("an active light preset: its slider stays at 60, its preset too", r.depthSlider === 60 && r.depth.wide_shot === 60 && r.depth.std === 60 && r.depth.lowkey_wide === 10, r);
r = runMoves(as4160().concat([Object.assign({}, mine, { cfg: { cycCurve: 65, cycDepth: 0, spots: 80, smokeOn: false } })]),
  { schemaVersion: 5, activePresetId: "my_1", cfg: { cycCurve: 65, cycDepth: 0, spots: 80, smokeOn: false }, presetMoves: MOVES_4160 });
moveCase("the user's own dark preset is his: depth 0 stays, on the slider too", r.depth.my_1 === 0 && r.depthSlider === 0 && r.depth.lowkey_wide === 10, r);
r = runMoves(as4160(), { schemaVersion: 5, activePresetId: "lowkey_wide", cfg: dark("lowkey_wide"), presetMoves: ALL_MOVES });
moveCase("depth put back to 0 in a dark preset after 4.17.0 stays at 0", r.changed[0] === false && r.depth.lowkey_wide === 0 && r.depthSlider === 0, r);
r = runMoves(defaultsNow, { schemaVersion: 5, activePresetId: "lowkey_wide", cfg: Object.assign({}, defaultsNow.find((p) => p.id === "lowkey_wide").cfg) });
moveCase("a fresh install of 4.17.0 with a dark preset on the controls: 10 is there already, nothing moves, the moves are remembered",
  r.changed[0] === false && same(r.depth, depth4170) && r.depthSlider === 10 && ALL_MOVES.every((id) => r.saved.presetMoves.includes(id)), r);

const FLOOR_NOW = ["std", "medium_shot", "wide_shot", "clean_stands", "lowkey", "lowkey_medium", "lowkey_wide"];
moveCase("presets_defaults.json: exactly the presets with a floor carry \"Циклорама\" 65",
  defaultsNow.every((p) => p.cfg.cycCurve === (FLOOR_NOW.includes(p.id) ? 65 : 0)), defaultsNow.map((p) => [p.id, p.cfg.cycCurve]));
moveCase("presets_defaults.json: smoke protection is off in every preset, and the smoke preset is gone (4.13.0)",
  defaultsNow.length === 10 && defaultsNow.every((p) => p.cfg.smokeOn === false && p.id !== "smoke" && p.name !== "Зйомка з димом"),
  defaultsNow.map((p) => [p.id, p.cfg.smokeOn]));
moveCase("every move names presets that exist, a key they have, and leads to the value the preset ships with", (() => {
  const moves = new Function(movesConst[0] + "return PRESET_DEFAULT_MOVES;")();
  return moves.length === ALL_MOVES.length && moves.every((m) => ALL_MOVES.includes(m.id) && m.presets.every((id) => {
    const p = defaultsNow.find((x) => x.id === id);
    return p && p.cfg[m.key] === m.to && typeof m.from === typeof m.to && m.from !== m.to;
  }));
})(), null);

// The built-in presets exist twice: in the plugin (DEFAULT_PRESETS, used before the server answers) and on the
// server (presets_defaults.json). They must say the same.
const inPlugin = src.match(/const DEFAULT_PRESETS = \[[\s\S]*?\n\];\n/);
if (!inPlugin) throw new Error("DEFAULT_PRESETS not found in main.js");
const pluginPresets = new Function(inPlugin[0] + "return DEFAULT_PRESETS;")();
const flat = (list) => list.map((p) => [p.id, p.name, p.color, !!p.builtin, Object.keys(p.cfg).sort().map((k) => [k, p.cfg[k]])]);
const differ = [];
flat(pluginPresets).forEach((row, i) => {
  if (JSON.stringify(row) !== JSON.stringify(flat(defaultsNow)[i])) differ.push(row[0]);
});
moveCase("the built-in presets of the plugin and of the server are the same",
  pluginPresets.length === defaultsNow.length && differ.length === 0, { plugin: pluginPresets.length, server: defaultsNow.length, differ });

// ------------------------------------------------------------------ built-in presets added by a new version
const DARK_NEW = ["lowkey_medium", "lowkey_close", "lowkey_wide"];
const addCode = `
${inPlugin[0]}
let presetsList = [], deletedDefaultIds = [], knownDefaultIds = [], hasLocalPresets = true;
${grab("appendNewDefaultPresets")}
module.exports = function runAppend(presets, known, deleted, times) {
  presetsList = JSON.parse(JSON.stringify(presets));
  knownDefaultIds = known.slice();
  deletedDefaultIds = deleted.slice();
  const added = [];
  for (let i = 0; i < (times || 1); i++) added.push(appendNewDefaultPresets());
  return { added, ids: presetsList.map((p) => p.id), known: knownDefaultIds.slice(), list: presetsList };
};
`;
const modAdd = { exports: null };
new Function("module", addCode)(modAdd);
const runAppend = modAdd.exports;
const order = (ids) => ids.map((id) => as440().find((p) => p.id === id) || mine);
// (a PC that came from the first versions: the three framing presets were added at the end of its list in 4.3.0)
const PC_ORDER = ["my_1", "std", "lowkey", "smoke", "clean_stands", "gentle", "medium_shot", "closeup", "wide_shot"];
r = runAppend(order(PC_ORDER), IDS_440, [], 2);
moveCase("the three dark presets by framing land right under \"Темний ключ\", once",
  r.added[0] === true && r.added[1] === false &&
  r.ids.join() === ["my_1", "std", "lowkey"].concat(DARK_NEW, ["smoke", "clean_stands", "gentle", "medium_shot", "closeup", "wide_shot"]).join() &&
  DARK_NEW.every((id) => r.known.includes(id)), r.ids);
moveCase("...with the values they ship with",
  DARK_NEW.every((id) => JSON.stringify(flat([r.list.find((p) => p.id === id)])) === JSON.stringify(flat([defaultsNow.find((p) => p.id === id)]))), null);
r = runAppend(order(IDS_440.filter((id) => id !== "lowkey")), IDS_440, ["lowkey"]);
moveCase("\"Темний ключ\" deleted by the user: the new ones go under the built-in preset before it, the deleted one stays deleted",
  r.ids.join() === ["std", "medium_shot", "closeup", "wide_shot"].concat(DARK_NEW, ["smoke", "clean_stands", "gentle"]).join(), r.ids);
r = runAppend([mine], IDS_440, IDS_440);
moveCase("no built-in preset left in the list: the new ones go to its end", r.ids.join() === ["my_1"].concat(DARK_NEW).join(), r.ids);
r = runAppend(order(IDS_440), IDS_440.concat(DARK_NEW), ["lowkey_close", "lowkey_medium", "lowkey_wide"]);
moveCase("dark presets deleted by the user do not come back", r.added[0] === false && r.ids.join() === IDS_440.join(), r.ids);

// ------------------------------------------------------------------ a built-in preset that no longer exists (4.13.0)
const retiredConst = src.match(/const RETIRED_PRESET_IDS = \[[^\]]*\];\n/);
if (!retiredConst) throw new Error("RETIRED_PRESET_IDS not found in main.js");
const retireCode = `
${inPlugin[0]}
${retiredConst[0]}
let presetsList = [], activePresetId = "std";
const applied = [];
function applyConfig(cfg) { applied.push(cfg); }
${grab("dropRetiredPresets")}
module.exports = function runRetire(presets, active, times) {
  presetsList = JSON.parse(JSON.stringify(presets));
  activePresetId = active;
  applied.length = 0;
  const changed = [];
  for (let i = 0; i < (times || 1); i++) changed.push(dropRetiredPresets());
  return { changed, ids: presetsList.map((p) => p.id), active: activePresetId, applied: applied.slice(), list: presetsList };
};
`;
const modRetire = { exports: null };
new Function("module", retireCode)(modRetire);
const runRetire = modRetire.exports;
const ownSmoke = { id: "usr_1700000000000", name: "Зйомка з димом", builtin: false, cfg: { cycCurve: 0, spots: 70, smokeOn: true, smoke: 95 } };
const pc412 = defaultsThen.concat([mine, ownSmoke]);
r = runRetire(pc412, "wide_shot", 2);
moveCase("a PC of 4.12.0: the built-in smoke preset leaves the list, once; every other preset stays where it was",
  r.changed[0] === true && r.changed[1] === false && !r.ids.includes("smoke") &&
  r.ids.join() === pc412.map((p) => p.id).filter((id) => id !== "smoke").join(), r);
moveCase("...the user's own preset of the same name stays, and so do the active preset and the controls",
  r.ids.includes(ownSmoke.id) && r.ids.includes("my_1") && r.active === "wide_shot" && r.applied.length === 0, r);
r = runRetire(pc412, "smoke");
moveCase("the smoke preset was the active one: the first preset of the list takes its place, with its values on the controls",
  r.changed[0] === true && r.active === "std" && r.applied.length === 1 && JSON.stringify(r.applied[0]) === JSON.stringify(r.list[0].cfg) &&
  r.list[0].cfg.smokeOn === false && r.list[0].cfg.cycCurve === 65, r);
r = runRetire(defaultsNow.concat([mine]), "my_1");
moveCase("a list without it: nothing changes", r.changed[0] === false && r.ids.length === 11 && r.active === "my_1" && r.applied.length === 0, r);
r = runRetire([SMOKE_PRESET_412], "smoke");
moveCase("a list of nothing but the smoke preset: the built-in presets of this version take its place",
  r.changed[0] === true && r.ids.join() === defaultsNow.map((p) => p.id).join() && r.active === "std", r);

// ------------------------------------------------------------------ the automatic preset and the defaults of a preset
const sceneConst = src.match(/const AUTO_PRESET_BY_SCENE = \{[\s\S]*?\n\};\n/);
if (!sceneConst) throw new Error("AUTO_PRESET_BY_SCENE not found in main.js");
const sceneCode = `
${sceneConst[0]}
let presetsList = [];
let mixEnabled = false;
let standsEnabled = false;
let dressSmoothEnabled = true;
function presetRequestParams(p) { return Object.assign({}, p.cfg); }
function clampSliderVal(id, v) { return v; }
function getSliderVal(id) { return id === "gSlMix" ? 50 : 0; }
${grab("buildScenePresets")}
${grab("normalizedPresetConfig")}
module.exports = { scene: (presets) => { presetsList = presets; return buildScenePresets(); }, norm: normalizedPresetConfig, map: AUTO_PRESET_BY_SCENE };
`;
const modScene = { exports: null };
new Function("module", sceneCode)(modScene);
const sceneApi = modScene.exports;
const DARK_KEYS = { dark_close: "lowkey_close", dark_medium: "lowkey_medium", dark_wide: "lowkey_wide", dark: "lowkey" };
let sp = sceneApi.scene(defaultsNow);
moveCase("the automatic preset: a dark backdrop has its own preset for every framing, a light one as before",
  sp && Object.keys(sp.ids).length === 8 && same(sp.ids, Object.assign({ close: "closeup", medium: "medium_shot", wide: "wide_shot", default: "std" }, DARK_KEYS)) &&
  sp.params.dark_wide.cycCurve === 65 && sp.params.dark_close.seamOn === false, sp && sp.ids);
moveCase("...and what the server is sent for a dark frame carries depth 10 (4.17.0); for a dark close-up 0, for a light frame 60",
  sp && sp.params.dark_wide.cycDepth === 10 && sp.params.dark_medium.cycDepth === 10 && sp.params.dark.cycDepth === 10 &&
  sp.params.dark_close.cycDepth === 0 && sp.params.wide.cycDepth === 60 && sp.params.close.cycDepth === 0,
  sp && Object.fromEntries(Object.keys(sp.params).map((k) => [k, sp.params[k].cycDepth])));
sp = sceneApi.scene(defaultsNow.filter((p) => p.id !== "lowkey_wide"));
moveCase("...a deleted dark preset is simply not offered (the server then takes the general dark one)",
  sp && !("dark_wide" in sp.ids) && sp.ids.dark === "lowkey" && Object.keys(sp.ids).length === 7, sp && sp.ids);
moveCase("a preset that does not say whether smoke is protected: it is not", sceneApi.norm({}).smokeOn === false &&
  sceneApi.norm({ smokeOn: true }).smokeOn === true && sceneApi.norm({ smokeOn: false }).smokeOn === false, sceneApi.norm({}));

// ------------------------------------------------------------------ 4.9.0: the slider of the single hairs
const standsIdsConst = src.match(/const STANDS_PRESET_IDS = \[[^\]]*\];\n/);
if (!standsIdsConst) throw new Error("STANDS_PRESET_IDS not found in main.js");
const sliderTables = src.match(/const ALL_SLIDER_IDS = \[[\s\S]*?\n\];\nconst SLIDER_VAL_MAP = \{[\s\S]*?\n\};\nconst SLIDER_MAX_MAP = .*;\nconst sliderState = \{[\s\S]*?\n\};\n/);
if (!sliderTables) throw new Error("the slider tables were not found in main.js");
const hairCode = `
${sliderTables[0]}
const sliderDisabled = {};
const badges = {};
let seamEnabled = true, smokeEnabled = false, fracFine = true, fracMed = true, fracLarge = true, cleanPasses = 1;
${src.match(/^let dressSmoothEnabled = .*;$/m)[0]}
let mixEnabled = false;
let standsEnabled = false;
const sessState = { thingFlips: [] };
const speedMode = "quality";
let activePresetId = "std", fracAuto = true, fracAutoUser = true;
${standsIdsConst[0]}
function el(id) { return /^(gVal|dlgVal)/.test(id) ? (badges[id] = badges[id] || { textContent: "" }) : null; }
function updateFractionButtonsUI() {}
${grab("getSliderMax")}
${grab("getSliderVal")}
${grab("clampSliderVal")}
${grab("setSliderVal")}
${grab("setSliderDisabled")}
${grab("readCurrentConfig")}
${grab("setCleanPassesUI")}
${grab("normalizedPresetConfig")}
${grab("applyConfig")}
${grab("updateSliderVisuals")}
${grab("previewSettingsSignature")}
${grab("sessionParams")}
${grab("thingsNoteText")}
${grab("thingsOffHintText")}
${grab("presetFracAuto")}
${grab("applyPreset")}
${grab("presetConfigToSave")}
module.exports = {
  ids: ALL_SLIDER_IDS, map: SLIDER_VAL_MAP, state: sliderState, read: readCurrentConfig, norm: normalizedPresetConfig, apply: applyConfig,
  sig: previewSettingsSignature, badge: (id) => (badges[id] ? badges[id].textContent : null),
  set: (id, v) => { setSliderVal(id, v); updateSliderVisuals(); },
  mix: (on) => { mixEnabled = !!on; updateSliderVisuals(); },
  stands: (on) => { standsEnabled = !!on; updateSliderVisuals(); },
  dress: (on) => { dressSmoothEnabled = !!on; updateSliderVisuals(); },
  dressNow: () => dressSmoothEnabled,
  flips: (list) => { sessState.thingFlips = list; },
  params: sessionParams, note: thingsNoteText, offHint: thingsOffHintText,
  preset: (p, byHand) => { applyPreset(p, byHand); return { active: activePresetId, stands: standsEnabled }; },
  toSave: presetConfigToSave
};
`;
const modHair = { exports: null };
new Function("module", hairCode)(modHair);
const hair = modHair.exports;
moveCase("the hair slider is one of the sliders: listed, with its own value badge, at 0 until it is moved, sent as 'strayHair'",
  hair.ids.includes("gSlHair") && hair.map.gSlHair === "gValHair" && hair.state.gSlHair === 0 && hair.read().strayHair === 0,
  { ids: hair.ids, read: hair.read().strayHair });
moveCase("a preset that does not name the hair slider leaves the tool off; one that does gives its value, kept within 0..100",
  hair.norm({}).strayHair === 0 && hair.norm({ strayHair: 55 }).strayHair === 55 && hair.norm({ strayHair: 180 }).strayHair === 100 &&
  hair.norm({ strayHair: -3 }).strayHair === 0 && hair.norm({ strayHair: "x" }).strayHair === 0, hair.norm({ strayHair: 180 }));
hair.apply({ strayHair: 40 });
const hairAt40 = { read: hair.read().strayHair, badge: hair.badge("gValHair") };
hair.apply({});
moveCase("a preset puts its value on the hair slider ('40%'); a preset without one puts it back to 0 ('Вимк.')",
  hairAt40.read === 40 && hairAt40.badge === "40%" && hair.read().strayHair === 0 && hair.badge("gValHair") === "Вимк.",
  { at40: hairAt40, after: hair.read().strayHair, badge: hair.badge("gValHair") });
const sigHair0 = hair.sig();
hair.set("gSlHair", 30);
const sigHair30 = hair.sig();
hair.set("gSlHair", 0);
moveCase("moving the hair slider makes the preview out of date; back at its value it is up to date again",
  sigHair0 !== sigHair30 && hair.sig() === sigHair0, { sigHair0, sigHair30 });
moveCase("every built-in preset leaves the hair tool off (in the plugin and on the server)",
  defaultsNow.every((p) => hair.norm(p.cfg).strayHair === 0) && pluginPresets.every((p) => hair.norm(p.cfg).strayHair === 0), null);

// 4.12.0: the mixer brush - a slider with a switch; the strength counts only while the switch is on
const sigMixOff = hair.sig();
hair.set("gSlMix", 80);
moveCase("the mixer brush switched off: 'Вимк.', and its slider does not make the preview out of date",
  hair.badge("gValMix") === "Вимк." && hair.sig() === sigMixOff && hair.read().mixOn === false && hair.read().mix === 80, { badge: hair.badge("gValMix") });
hair.mix(true);
const sigMix80 = hair.sig();
hair.set("gSlMix", 40);
moveCase("switched on: the value is shown, the switch and the strength both make the preview out of date",
  hair.badge("gValMix") === "40%" && sigMix80 !== sigMixOff && hair.sig() !== sigMix80 && hair.read().mixOn === true && hair.read().mix === 40, { badge: hair.badge("gValMix") });
moveCase("a preset says nothing of the mixer brush: what it would send carries the user's own switch, and applying it leaves the switch alone",
  defaultsNow.every((p) => p.cfg.mixOn === undefined && p.cfg.mix === undefined && hair.norm(p.cfg).mixOn === true && hair.norm(p.cfg).mix === 40) &&
  (hair.apply(defaultsNow[0].cfg), hair.read().mixOn === true && hair.read().mix === 40), null);
hair.mix(false);

// 4.18.0: the stands - the user's own switch. No preset carries it: every set that is sent says what the tick
// says; a click by hand on «Без стійок (AI)» puts the tick, nothing but the user takes it off.
const byId = (id) => defaultsNow.find((p) => p.id === id);
const sigStandsOff = hair.sig();
hair.stands(true);
moveCase("the stands tick is sent as 'removeStands' and makes the preview out of date",
  hair.read().removeStands === true && hair.sig() !== sigStandsOff && (hair.stands(false), hair.read().removeStands === false && hair.sig() === sigStandsOff),
  { read: hair.read().removeStands });
moveCase("the tick off: what a preset would send keeps the stands in the frame - also «Без стійок (AI)», which ships 'removeStands: true'",
  byId("clean_stands").cfg.removeStands === true && defaultsNow.every((p) => hair.norm(p.cfg).removeStands === false),
  defaultsNow.map((p) => [p.id, hair.norm(p.cfg).removeStands]));
hair.stands(true);
moveCase("the tick on: what a preset would send removes the stands - every preset, although all but one ship 'removeStands: false'",
  defaultsNow.filter((p) => p.cfg.removeStands === false).length === defaultsNow.length - 1 && defaultsNow.every((p) => hair.norm(p.cfg).removeStands === true),
  defaultsNow.map((p) => [p.id, hair.norm(p.cfg).removeStands]));
moveCase("the values of a preset put on the controls leave the tick as it is: on stays on",
  defaultsNow.every((p) => (hair.apply(p.cfg), hair.read().removeStands === true)), null);
moveCase("a preset applied by the program (the automatic choice) leaves the tick on, a preset clicked by hand too",
  defaultsNow.every((p) => hair.preset(p, false).stands === true && hair.preset(p, true).stands === true && hair.read().removeStands === true), null);
hair.stands(false);
moveCase("the tick off: the values of a preset - also of «Без стійок (AI)» - do not put it",
  defaultsNow.every((p) => (hair.apply(p.cfg), hair.read().removeStands === false)), null);
moveCase("...nor does a preset applied by the program, «Без стійок (AI)» among them",
  defaultsNow.every((p) => hair.preset(p, false).stands === false) && hair.read().removeStands === false, null);
moveCase("...nor a click by hand on any preset but «Без стійок (AI)»",
  defaultsNow.filter((p) => p.id !== "clean_stands").every((p) => hair.preset(p, true).stands === false) && hair.read().removeStands === false, null);
r = hair.preset(byId("clean_stands"), true);
moveCase("a click by hand on «Без стійок (AI)» puts the tick, and what is sent says so",
  r.stands === true && r.active === "clean_stands" && hair.read().removeStands === true, r);
r = hair.preset(byId("std"), true);
moveCase("...and it stays when another preset is clicked afterwards",
  r.stands === true && r.active === "std" && hair.read().removeStands === true, r);
moveCase("a preset that is saved holds no word of the stands, with the tick on or off",
  !("removeStands" in hair.toSave()) && (hair.stands(false), !("removeStands" in hair.toSave())) && "spots" in hair.toSave() && "fracAuto" in hair.toSave(),
  Object.keys(hair.toSave()));
moveCase("a preset saved by an older version with 'removeStands: true' - the user's own, or a built-in one saved with the tick - does not put it",
  [{ id: "usr_1700000000000", builtin: false, cfg: { spots: 70, removeStands: true } }, { id: "wide_shot", builtin: true, cfg: { spots: 85, removeStands: true } }]
    .every((p) => hair.preset(p, true).stands === false && hair.preset(p, false).stands === false), null);

// 4.22.0: «Предмет» - the things of the scene that are clicked with the tool. They are read only while «Стійки»
// is ticked (as the server reads them). 4.24.0: the tick «Лишати предмети» ("keepThings") is gone.
hair.stands(false);
hair.flips([]);
moveCase("no set of values names 'keepThings' any more: not the controls, not what a preset would send - also a preset that carries the key -, not a preset that is saved",
  !("keepThings" in hair.read()) && !("keepThings" in hair.norm({})) && !("keepThings" in hair.norm({ keepThings: true })) &&
  defaultsNow.every((p) => !("keepThings" in hair.norm(p.cfg))) && !("keepThings" in hair.toSave()) &&
  (hair.preset({ id: "usr_1700000000009", builtin: false, cfg: { spots: 70, keepThings: true } }, true), !("keepThings" in hair.read())), Object.keys(hair.read()));
const sigPlain = hair.sig();
hair.flips([[0.27, 0.83]]);
moveCase("without «Стійки» a clicked thing does not make the preview out of date",
  hair.sig() === sigPlain, { same: hair.sig() === sigPlain });
hair.flips([]);
hair.stands(true);
const sigStands = hair.sig();
hair.flips([[0.27, 0.83]]);
const sigOne = hair.sig();
hair.flips([[0.27, 0.83], [0.93, 0.5]]);
const sigTwo = hair.sig();
hair.flips([[0.27, 0.84]]);
const sigMoved = hair.sig();
hair.flips([]);
moveCase("with «Стійки» every clicked thing does: one, two, another place; without any the preview is up to date again",
  new Set([sigStands, sigOne, sigTwo, sigMoved]).size === 4 && hair.sig() === sigStands, null);
hair.stands(true);
hair.flips([]);
let sent = hair.params();
moveCase("a request of the window without a clicked thing carries no 'thingFlips' (a server of 4.21.0 is sent what it knows)",
  !("thingFlips" in sent) && sent.removeStands === true && "autoFractions" in sent, Object.keys(sent));
const clicked = [[0.27, 0.83], [0.93, 0.5]];
hair.flips(clicked);
sent = hair.params();
moveCase("...with clicked things it carries their points, as copies (what is sent cannot change the list of the window)",
  JSON.stringify(sent.thingFlips) === "[[0.27,0.83],[0.93,0.5]]" && sent.thingFlips !== clicked && sent.thingFlips[0] !== clicked[0] &&
  (sent.thingFlips[0][0] = 9, sent.thingFlips.push([0, 0]), JSON.stringify(clicked) === "[[0.27,0.83],[0.93,0.5]]"), sent.thingFlips);
moveCase("the points are not part of the values of the controls: no preset and no settings file can hold them",
  !("thingFlips" in hair.read()) && !("thingFlips" in hair.toSave()) && !("thingFlips" in hair.norm({ thingFlips: [[0.1, 0.1]] })), Object.keys(hair.read()));
hair.flips([]);
hair.stands(false);
moveCase("what the window says after a click: the thing stays / is gone, how to take that back, and that T shows the original again for the next thing; any other reason says nothing - also the 'on' / 'off' of the tick that is gone",
  hair.note("kept").includes("лишається в кадрі") && hair.note("kept").includes("знову її прибере") &&
  hair.note("kept").includes("T (вікно знову покаже оригінал)") && hair.note("gone").includes("прибрано з кадру") &&
  hair.note("gone").includes("ще раз його поверне") && hair.note("") === "" && hair.note("other") === "" && hair.note("on") === "" && hair.note("off") === "", hair.note("kept"));
moveCase("the hint of the opening: one thing or several went with the stands, and the one way to keep them - the tool, one click, no brush; no word of a tick",
  hair.offHint({ free: 1 }).includes("окрему річ") && !hair.offHint({ free: 1 }).includes("(1)") && hair.offHint({ free: 3 }).includes("окремі речі (3)") &&
  hair.offHint({ free: 1 }).includes("інструментом «Предмет»") && hair.offHint({ free: 1 }).includes("кнопка з тортом, T") && hair.offHint({ free: 1 }).includes("без пензля") &&
  !/галочк/.test(hair.offHint({ free: 1 })) && !hair.offHint({ free: 3 }).includes("Лишати предмети"), hair.offHint({ free: 3 }));

// 4.24.0: «Рівняти одяг» - the user's own switch, ON until the user takes it off. No preset carries it: every set
// that is sent says what the switch says; the strength of the ironing stays a value of the preset.
hair.set("gSlDress", 45);
moveCase("the clothing switch is on from the start (the very line of main.js) and is sent as 'dressSmooth'; its slider shows a value",
  hair.dressNow() === true && hair.read().dressSmooth === true && hair.badge("gValDress") === "45%", { now: hair.dressNow(), badge: hair.badge("gValDress") });
moveCase("every built-in preset ships 'dressSmooth: false', as it always did - and none switches the clothing off: not what it would send, not its values put on the controls, not the automatic choice, not a click by hand",
  defaultsNow.every((p) => p.cfg.dressSmooth === false && hair.norm(p.cfg).dressSmooth === true) && pluginPresets.every((p) => p.cfg.dressSmooth === false && hair.norm(p.cfg).dressSmooth === true) &&
  defaultsNow.every((p) => (hair.apply(p.cfg), hair.read().dressSmooth === true)) &&
  defaultsNow.every((p) => (hair.preset(p, false), hair.read().dressSmooth === true) && (hair.preset(p, true), hair.read().dressSmooth === true)),
  defaultsNow.map((p) => [p.id, hair.norm(p.cfg).dressSmooth]));
moveCase("...but how strongly it irons is the preset's: its value goes into what is sent, onto the slider and its badge",
  new Set(defaultsNow.map((p) => p.cfg.dressStrength)).size > 1 &&
  defaultsNow.every((p) => hair.norm(p.cfg).dressStrength === p.cfg.dressStrength && (hair.apply(p.cfg), hair.read().dressStrength === p.cfg.dressStrength && hair.badge("gValDress") === p.cfg.dressStrength + "%")),
  defaultsNow.map((p) => [p.id, p.cfg.dressStrength]));
hair.dress(false);
moveCase("taken off by the user it stays off: 'Вимк.' on the slider, and no preset puts it back - not one that was saved with 'dressSmooth: true'",
  hair.read().dressSmooth === false && hair.badge("gValDress") === "Вимк." &&
  defaultsNow.every((p) => hair.norm(p.cfg).dressSmooth === false && (hair.preset(p, true), hair.read().dressSmooth === false) && (hair.preset(p, false), hair.read().dressSmooth === false)) &&
  (hair.preset({ id: "usr_1700000000010", builtin: false, cfg: { spots: 70, dressSmooth: true, dressStrength: 60 } }, true),
   hair.read().dressSmooth === false && hair.read().dressStrength === 60 && hair.badge("gValDress") === "Вимк."),
  { read: hair.read().dressSmooth, badge: hair.badge("gValDress") });
moveCase("a preset that is saved holds no word of the switch, on or off, and keeps the strength",
  !("dressSmooth" in hair.toSave()) && hair.toSave().dressStrength === 60 && (hair.dress(true), !("dressSmooth" in hair.toSave()) && hair.toSave().dressStrength === 60), Object.keys(hair.toSave()));
const sigDressOn = hair.sig();
hair.dress(false);
moveCase("the switch does not make the cleaned backdrop out of date: the clothing has its own instant path",
  hair.sig() === sigDressOn && (hair.dress(true), hair.sig() === sigDressOn), null);

const total = cases.length + newKeys.length + detailKeys.length + mixKeys.length + standsKeys.length + goneKeys.length + dressKeys.length + brushKeys.length + moveCases;
console.log(failed ? `plugin settings migration: ${failed} of ${total} cases FAILED` : `plugin settings migration: ${total} cases pass`);
process.exit(failed ? 1 : 0);
