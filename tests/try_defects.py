#!/usr/bin/env python3
"""
Puts deliberate defects into the program, one at a time, and tells whether the self-checks notice.

    python tests/try_defects.py             # every defect of the list below
    python tests/try_defects.py seam cyc    # only the defects whose check group or name contains one of the words
    python tests/try_defects.py --list      # show the list, change nothing

A check that lets a defect through is a hole in the checks, not a proof that the code is right. For every defect
the script replaces one exact piece of text in a program file, runs the check groups the defect belongs to
(tests/run_checks.py <groups>), puts the file back and reports "caught" or "NOT CAUGHT" - or "CRASHED" when the
checks ended without saying FAIL (killed, or an error of their own): that is not a catch, run the defect again.
Run nothing heavy next to this script: a check that runs out of memory is killed without a word.

A defect of the PANEL (the word "panel" instead of a check group) is put into a copy of the plugin folder, and the
two tests of the panel are pointed at that copy (CV_PLUGIN_DIR): the settings test, and the scenarios of the
window test whose names contain the text (or one of the texts) given with the defect. The program files are not
touched by these. The server's list of built-in presets (presets_defaults.json) is copied next to that folder,
where both tests read it, and can take a defect of the panel as well.
They need Node.js and the jsdom package (tests/README.md).

Do NOT edit the program files, build the package or run the checks yourself while this is going: the script
changes the files in place. It restores them when it ends, also after Ctrl+C or a plain `kill` (SIGINT and
SIGTERM are both taken as "stop and put the file back", also when the script runs as a background job, where a
shell switches SIGINT off). Only `kill -9` leaves the last defect in the file: `git diff` shows it, `git checkout
-- <file>` removes it (mind your own uncommitted work in that file - the script refuses to start when the list no
longer fits the files).

The list holds the defects for what was new in the last version. Replace it when the next version adds rules:
old entries stop fitting as the code moves on, and the script says so ("out of date") instead of guessing.
A defect that changes nothing the program does (a second line of defence, a dead branch) cannot be caught and
does not belong in the list.
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = "CleanVinylPro2/server/engine.py"
SERVER = "CleanVinylPro2/server/server.py"
PLUGIN = "CleanVinylPro2/uxp-plugin"
MAINJS = PLUGIN + "/main.js"
DOWNLOAD = "CleanVinylPro2/server/download_models.py"
PANEL_TESTS = ("plugin_settings.test.js", "plugin_preview.test.js")


def panel(*texts):
    """A defect of the panel: checked by the settings test and by the window scenarios whose names contain one of `texts`."""
    return ("panel",) + tuple(texts)


# (name, check groups - or panel(<text>, ...), file, exact text, replacement)
DEFECTS = [
    # ==== 4.22.0. «Предмети»: of what «Стійки» takes away, the things of the scene stay - by a tick, or by one
    # click on the thing. (The owner, 2026-12-04: the cake on the floor goes with the stands.) ====
    # ---- Which pieces are things of the scene
    ("things: a thing cut by the border of the frame counts as a thing of the scene", "things", ENGINE,
     "        free = (x0 > 1) & (y0 > 1) & (x1 < sw - 1) & (y1 < sh - 1)\n", "        free = x0 > -1\n"),
    ("things: gear that hangs together with a drawn thing stays with it (a cake that leans on a stand keeps the stand)", "things", ENGINE,
     "        thing = free & (net_px > 0) & ((area - net_px) <= self.THINGS_GEAR_MAX * area)\n", "        thing = free & (net_px > 0)\n"),
    ("things: a softbox on a stand that the network drew whole stays with the cake", "things", ENGINE,
     "                    thing[np.unique(lbl[long[lbl_p]])] = False\n", "                    pass\n"),
    ("things: where a drawn thing touches gear the rim between them is the thing's (the pole is cut in two)", "things", ENGINE,
     "                by_net = near & (d_net <= d_gear)\n", "                pass\n"),
    ("things: every gear mark at a drawn thing is gear in its own right (a dark line under the cake is torn off it)", "things", ENGINE,
     "            own = inside * 2.0 < st_m[:, cv2.CC_STAT_AREA]\n", "            own = st_m[:, cv2.CC_STAT_AREA] > 0\n"),
    ("things: what the rules for gear marked is not told to the search for the pieces", "things", ENGINE,
     "            lines_out[\"things\"] = self._taken_things(taken_all, separate_fg > 0.5, L, gear_marks | (taken_all & ~with_rim))\n",
     "            lines_out[\"things\"] = self._taken_things(taken_all, separate_fg > 0.5, L)\n"),
    ("things: what the network drew is not told from gear (a cake against a stand or a curtain cannot be kept alone)", "things", ENGINE,
     "        out[by_net] = self.THING_DRAWN\n", "        out[by_net] = self.THING_GEAR\n"),
    # ---- The tick and the click
    ("things: the tick 'keepThings' is not read", "things", ENGINE,
     "            keep_things = bool(remove_stands and params.get(\"keepThings\", False))\n", "            keep_things = False\n"),
    ("things: the clicked points are not read", "things", ENGINE,
     "            thing_flips = self._thing_flips(params) if remove_stands else ()\n", "            thing_flips = ()\n"),
    ("things: the reach of a click is the whole frame (a click on the empty wall takes the nearest thing)", "things", ENGINE,
     "        reach = max(1, int(round(self.THINGS_REACH * max(sh, sw))))\n", "        reach = max(sh, sw)\n"),
    ("things: a click right beside a thin stand does not count", "things", ENGINE,
     "        reach = max(1, int(round(self.THINGS_REACH * max(sh, sw))))\n", "        reach = 0\n"),
    ("things: a click between the legs of a stool hits nothing (no outline rule)", "things", ENGINE,
     "            if cv2.pointPolygonTest(hull, (float(px), float(py)), False) >= 0:\n", "            if False:\n"),
    ("things: the outline rule has no limit (empty wall between the pole and the arm of a boom stand counts as the stand)", "things", ENGINE,
     "                    if area <= self.THINGS_HULL_MAX * sh * sw:\n", "                    if True:\n"),
    ("things: a point is read as it comes (outside the frame, more than the limit)", "things", ENGINE,
     "            out.append((round(min(1.0, max(0.0, x)), 4), round(min(1.0, max(0.0, y)), 4), stays))\n            if len(out) >= cls.THINGS_FLIPS_MAX:\n                break\n",
     "            out.append((round(x, 4), round(y, 4), stays))\n"),
    ("things: what a point says is not read (a thing told to go stays)", "things", ENGINE,
     "                stays = 0 if float(stays) == 0.0 else 1\n", "                stays = 1\n"),
    ("things: a point changes the side of its thing instead of saying what becomes of it (a cake kept by a click goes when the tick is put)", "things", ENGINE,
     "            keep[i] = bool(pt[2]) if len(pt) > 2 else True\n", "            keep[i] = not keep[i]\n"),
    # ---- A thing that stays is treated as with the tick off
    ("things: a kept thing is not a figure for the stages that follow (the search and the tone go over the cake)", "things", ENGINE,
     "        figures = np.maximum(core_mask_u8, cv2.min(fg_mask_u8, cv2.resize(near, (w, h), interpolation=cv2.INTER_LINEAR)))\n",
     "        figures = core_mask_u8\n"),
    ("things: kept gear is not protected (a kept stool is cleaned like backdrop)", "things", ENGINE,
     "        protect = np.maximum(base, cv2.multiply(stand_protect_s, soft, scale=1.0 / 255.0))\n", "        protect = base\n"),
    ("things: a kept piece is left in the removal map (kept gear goes all the same)", "things", ENGINE,
     "        remove[keep_s > 0] = 0\n", "        pass\n"),
    ("things: the tight matte forgets the kept thing (the tone stages take its outline for backdrop)", "things", ENGINE,
     "                                tight_1024 = self._tight_person_1024(fg_raw_1024, core_only=remove_stands, also=also)\n",
     "                                tight_1024 = self._tight_person_1024(fg_raw_1024, core_only=remove_stands)\n"),
    ("things: the green mask of the panel shows a kept thing as if it went", "things", ENGINE,
     "                    if things_keep_s is not None:\n", "                    if False:\n"),
    ("things: nothing is told about the things", "things click", ENGINE,
     "                stats[\"things\"] = dict(things_info, keep=bool(keep_things), flips=len(thing_flips))\n", "                pass\n"),
    # ---- The big window: what is computed again, and what a click is answered
    ("click: the stages do not notice the things (after a click the old picture stays)", "click", ENGINE,
     "            stands_key = (True, keep_things, thing_flips) if things_on else remove_stands\n", "            stands_key = remove_stands\n"),
    ("click: the tight matte of the plain tick is taken ready when a thing stays", "click", ENGINE,
     "            k_tight = (k_maps, stands_key) if things_on else (remove_stands,)       # the person without the margin (_tight_person_1024)\n",
     "            k_tight = (remove_stands,)\n"),
    ("click: the quick preview is drawn without the pieces (the search knows the kept thing, the drawing does not)", "click", ENGINE,
     "                        \"smoke_lines_s\": smoke_lines_s, \"gear_kept_s\": gear_kept_s, \"things_s\": things_s,\n",
     "                        \"smoke_lines_s\": smoke_lines_s, \"gear_kept_s\": gear_kept_s,\n"),
    ("click: ...also when the search is taken ready (only a tone slider moved)", "click", ENGINE,
     "                        \"smoke_lines_s\": r_maps[1][5], \"gear_kept_s\": r_maps[1][6], \"things_s\": r_maps[1][7],\n",
     "                        \"smoke_lines_s\": r_maps[1][5], \"gear_kept_s\": r_maps[1][6],\n"),
    ("click: Apply does not know the tick (the layer is made without the kept thing)", "click", ENGINE,
     "            bool(p.get(\"removeStands\", False) and p.get(\"keepThings\", False)),\n", "            False,\n"),
    ("click: Apply does not know the clicked points", "click", ENGINE,
     "            CleanVinylEngine._thing_flips(p) if p.get(\"removeStands\", False) else (),\n", "            (),\n"),
    ("click: without «Стійки» the tick makes the frame out of date (a recompute for nothing)", "click", ENGINE,
     "            bool(p.get(\"removeStands\", False) and p.get(\"keepThings\", False)),\n", "            bool(p.get(\"keepThings\", False)),\n"),
    ("click: the window is not told about the things when it opens", "click", ENGINE,
     "                    \"smoke\": stats.get(\"smoke\"),\n                    \"things\": stats.get(\"things\"),\n",
     "                    \"smoke\": stats.get(\"smoke\"),\n"),
    ("click: ...nor after a recompute", "click", ENGINE,
     "            \"smoke\": stats.get(\"smoke\"),\n            \"things\": stats.get(\"things\"),\n", "            \"smoke\": stats.get(\"smoke\"),\n"),
    ("click: a second click on a thing does not take the first back", "click", ENGINE,
     "                rest = [a for a, k in zip(flips, before) if k != i]\n", "                rest = list(flips)\n"),
    ("click: a click judges its thing by the tick alone, not by the points (a cake kept by a click cannot be clicked away)", "click", ENGINE,
     "                        now = bool(a[2])                      # (the last point on a piece counts)\n", "                        pass\n"),
    ("click: a click that leaves a thing as the tick has it keeps a point for it (twice clicked is not 'never clicked')", "click", ENGINE,
     "                if stays != by_tick:\n", "                if True:\n"),
    ("click: the point of a click always says 'it stays' (a thing clicked away with the tick on comes back)", "click", ENGINE,
     "                    rest.append((fx, fy, 1 if stays else 0))\n", "                    rest.append((fx, fy, 1))\n"),
    ("click: the answer of a click says the opposite of what becomes of the thing", "click", ENGINE,
     "                out.update(hit=True, reason=\"\", kept=bool(stays),\n", "                out.update(hit=True, reason=\"\", kept=bool(now),\n"),
    ("click: without «Стійки» a click is answered as if something were taken away", "click", ENGINE,
     "                if not bool(p.get(\"removeStands\", False)):\n                    out[\"reason\"] = \"stands_off\"\n                    return out\n", ""),
    ("click: more things than the engine reads can be clicked (the last ones silently do nothing)", "click", ENGINE,
     "                    if len(rest) >= self.THINGS_FLIPS_MAX:\n", "                    if False:\n"),
    ("click: the server has no address for the click", "click", SERVER,
     "@app.post(\"/session/thing\")\n", "@app.post(\"/session/thing-off\")\n"),
    ("click: the click is judged by the values of the last recompute, not by those the window sends with it", "click", SERVER,
     "            params if isinstance(params, dict) else None,\n", "            None,\n"),
    # ---- The panel: the tick «Предмети»
    ("things (panel): the tick is not sent to the server", panel("Предмет"), MAINJS,
     "    keepThings: thingsEnabled,\n    master: getSliderVal(\"gSlTurbo\"),\n", "    keepThings: false,\n    master: getSliderVal(\"gSlTurbo\"),\n"),
    ("things (panel): a preset - and the automatic preset - takes the tick off", panel("Предмет"), MAINJS,
     "    keepThings: thingsEnabled,\n    master: clampSliderVal(\"gSlTurbo\", Math.max(100, c.master ?? 100)),\n",
     "    keepThings: !!c.keepThings,\n    master: clampSliderVal(\"gSlTurbo\", Math.max(100, c.master ?? 100)),\n"),
    ("things (panel): a saved preset holds the tick", panel("Предмет"), MAINJS,
     "  delete cfg.keepThings;    // (...with the things that stay - see thingsEnabled)\n", ""),
    ("things (panel): the tick is not kept with the settings", panel("Предмет"), MAINJS,
     "    thingsOn: thingsEnabled,\n", ""),
    ("things (panel): the saved tick is not read when Photoshop starts", panel("Предмет"), MAINJS,
     "  if (typeof s.thingsOn === \"boolean\") thingsEnabled = s.thingsOn;\n", ""),
    ("things (panel): the tick does not make the preview out of date", panel("Предмет"), MAINJS,
     "    !!c.removeStands && !!c.keepThings, c.removeStands ? sessState.thingFlips : []\n", "    false, c.removeStands ? sessState.thingFlips : []\n"),
    ("things (panel): without «Стійки» the tick makes the preview out of date", panel("Предмет"), MAINJS,
     "    !!c.removeStands && !!c.keepThings, c.removeStands ? sessState.thingFlips : []\n", "    !!c.keepThings, c.removeStands ? sessState.thingFlips : []\n"),
    ("things (panel): without «Стійки» the tick computes the frame", panel("Предмет"), MAINJS,
     "    if (!standsEnabled) {\n      sessState.thingsNote = \"\";\n", "    if (false) {\n      sessState.thingsNote = \"\";\n"),
    ("things (panel): the pill is not dimmed without «Стійки»", panel("Предмет"), MAINJS,
     "    el(\"dlgWrapThings\").classList.toggle(\"is-dim\", !standsEnabled);  // (without «Стійки» nothing is taken away)\n", ""),
    ("things (panel): the word of the pill does not tick its check box", panel("Предмет"), PLUGIN + "/index.html",
     "id=\"dlgWrapThings\" data-check=\"dlgChkThings\"", "id=\"dlgWrapThings\" data-check=\"dlgChkThing\""),
    ("things (panel): the opening does not say that a thing went with the stands", panel("Предмет"), MAINJS,
     "          : thingsOffHintText(things);\n", "          : \"\";\n"),
    ("things (panel): after the tick the window does not say how many things stay", panel("Предмет"), MAINJS,
     "    sessState.thingsNote = thingsEnabled ? \"on\" : \"off\";\n", "    sessState.thingsNote = \"\";\n"),
    # ---- The panel: the tool «Предмет»
    ("thing tool: a click on the photo does nothing", panel("Предмет"), MAINJS,
     "      e.preventDefault();\n      clickThing(pt);\n      return;\n", "      e.preventDefault();\n      return;\n"),
    ("thing tool: after a hit nothing is computed", panel("Предмет"), MAINJS,
     "  sayInWindow(d.kept ? \"Предмет лишається в кадрі — перераховую…\" : \"Предмет прибирається з кадру — перераховую…\");\n  recomputeExactNow();\n",
     "  sayInWindow(d.kept ? \"Предмет лишається в кадрі — перераховую…\" : \"Предмет прибирається з кадру — перераховую…\");\n"),
    ("thing tool: a click that hits nothing computes the frame", panel("Предмет"), MAINJS,
     "  if (!d || !d.hit) {\n", "  if (!d) {\n"),
    ("thing tool: the list the server gives is not taken (a second click cannot take the first back)", panel("Предмет"), MAINJS,
     "  if (Array.isArray(d.flips)) {\n", "  if (false) {\n"),
    ("thing tool: the clicked points do not travel with the requests", panel("Предмет"), MAINJS,
     "  if (sessState.thingFlips.length > 0) params.thingFlips = sessState.thingFlips.map((p) => p.slice());\n", ""),
    ("thing tool: the window forgets what a point says (a thing told to go is sent as 'it stays')", panel("Предмет"), MAINJS,
     "      .map((p) => [Number(p[0]), Number(p[1]), p.length > 2 && Number(p[2]) === 0 ? 0 : 1]);  // (x, y, it stays / it goes)\n",
     "      .map((p) => [Number(p[0]), Number(p[1])]);\n"),
    ("thing tool: Apply does not carry the clicked points", panel("Предмет"), MAINJS,
     "  const applyParams = sessionParams();\n", "  const applyParams = readCurrentConfig();\n  applyParams.autoFractions = fracAuto;\n"),
    ("thing tool: the clicked points do not make the preview out of date", panel("Предмет"), MAINJS,
     "    !!c.removeStands && !!c.keepThings, c.removeStands ? sessState.thingFlips : []\n", "    !!c.removeStands && !!c.keepThings, []\n"),
    ("thing tool: without «Стійки» the click asks the server", panel("Предмет"), MAINJS,
     "    return false;\n  }\n  sessState.thingBusy = true;\n", "  }\n  sessState.thingBusy = true;\n"),
    ("thing tool: a second click does not wait for the answer to the first", panel("Предмет"), MAINJS,
     "  if (!sid || !pt || sessState.isApplying || sessState.thingBusy) return false;\n", "  if (!sid || !pt || sessState.isApplying) return false;\n"),
    ("thing tool: the answer to a click reaches a window that was closed meanwhile", panel("Предмет"), MAINJS,
     "  if (sessState.id !== sid || !sessState.open) return false;  // that window is closed\n  if (failed) {\n    sayInWindow(\"Предмет: \" + failed);\n",
     "  if (failed) {\n    sayInWindow(\"Предмет: \" + failed);\n"),
    ("thing tool: the tool does not show the original (the thing to click cannot be seen)", panel("Предмет"), MAINJS,
     "  if (sessState.view === \"result\") setView(\"original\");\n", ""),
    ("thing tool: the key T does nothing", panel("Предмет"), MAINJS,
     "(e.key === \"t\" || e.key === \"T\" || e.key === \"е\" || e.key === \"Е\")) {\n      pickThingTool();\n",
     "(e.key === \"t\" || e.key === \"T\" || e.key === \"е\" || e.key === \"Е\")) {\n"),
    ("thing tool: the key does not work with the Ukrainian layout", panel("Предмет"), MAINJS,
     "(e.key === \"t\" || e.key === \"T\" || e.key === \"е\" || e.key === \"Е\")) {\n", "(e.key === \"t\" || e.key === \"T\")) {\n"),
    ("thing tool: Ctrl + T takes the tool", panel("Предмет"), MAINJS,
     "    } else if (!(e.ctrlKey || e.metaKey || e.altKey) && (e.key === \"t\"", "    } else if ((e.key === \"t\""),
    ("thing tool: its button is not lit", panel("Предмет"), MAINJS,
     "(toolName === \"thing\" ? \" thing-active\" : \"\");\n", "\"\";\n"),
    ("thing tool: the pointer stays the cross of the brush", panel("Предмет"), MAINJS,
     "toolName === \"pan\" ? \"grab\" : (toolName === \"thing\" ? \"pointer\" : \"crosshair\");\n", "toolName === \"pan\" ? \"grab\" : \"crosshair\";\n"),
    ("thing tool: a server of 4.21.0 is answered with a bare error number", panel("Предмет"), MAINJS,
     "    if (r.status === 404 || r.status === 405) {\n      throw new Error(\"запущено стару версію сервера", "    if (false) {\n      throw new Error(\"запущено стару версію сервера"),
    ("thing tool: a clicked thing that is not found any more keeps its dead point", panel("Предмет"), MAINJS,
     "  const lostThings = untouched ? dropMissedThings(d.things, params) : 0;\n", "  const lostThings = 0;\n"),
    ("things (panel): the note of the opening stands only in the corner, where it goes away by itself", panel("Предмет"), MAINJS,
     "      if (thingsNote) sayInWindow(thingsNote);\n", ""),
    # ---- The panel: the answer of Photoshop to the launch request
    ("launch: what Photoshop answered is not repeated on the error card", panel("Photoshop said why", "although Photoshop answered"), MAINJS,
     "      (launchSaid ? ` Photoshop на запит запуску відповів: «${escapeHtml(launchSaid.slice(0, 300))}».` : \"\")\n", "      \"\"\n"),
    ("launch: the words of Photoshop go into the card as markup", panel("Photoshop said why", "although Photoshop answered"), MAINJS,
     "«${escapeHtml(launchSaid.slice(0, 300))}»", "«${launchSaid.slice(0, 300)}»"),
    ("launch: an answer with words is taken for a refusal (the panel stops waiting for a server that is starting)", panel("Photoshop said why", "although Photoshop answered"), MAINJS,
     "      if (typeof said === \"string\") launchSaid = said.trim();\n", "      if (typeof said === \"string\") launchSaid = said.trim();\n      if (launchSaid) launchBlocked = true;\n"),
    ("launch: the reason Photoshop throws is lost", panel("Photoshop said why", "although Photoshop answered"), MAINJS,
     "      launchSaid = err && err.message ? String(err.message) : \"\";\n", ""),
]


def _label(groups) -> str:
    return groups if isinstance(groups, str) else groups[0]


def _plugin_copy(tmp):
    """A copy of the plugin folder inside tmp, with the one file of the server that the window test reads next to it."""
    copy = os.path.join(tmp, "uxp-plugin")
    shutil.copytree(os.path.join(ROOT, PLUGIN), copy)
    os.makedirs(os.path.join(tmp, "server"))
    shutil.copy2(os.path.join(ROOT, "CleanVinylPro2", "server", "presets_defaults.json"), os.path.join(tmp, "server"))
    return copy


def _run_panel_tests(plugin_dir, texts):
    """(exit code, output) of the settings test and of the window scenarios named by `texts`, on the plugin in plugin_dir."""
    env = dict(os.environ, CV_PLUGIN_DIR=plugin_dir)
    code, out = 0, ""
    for test, args in ((PANEL_TESTS[0], []), (PANEL_TESTS[1], list(texts))):
        try:
            r = subprocess.run(["node", os.path.join(ROOT, "tests", test)] + args, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        except OSError as exc:
            return None, f"Node.js could not be started: {exc}"
        if "SKIPPED" in r.stdout:
            return None, r.stdout.strip()
        code, out = code or r.returncode, out + r.stdout
    return code, out


def _stop(signum, frame):
    raise KeyboardInterrupt


def main() -> int:
    for sig in (signal.SIGINT, signal.SIGTERM):  # stop = put the file back first (the `finally` blocks below)
        signal.signal(sig, _stop)
    words = [a for a in sys.argv[1:] if not a.startswith("-")]
    chosen = [d for d in DEFECTS if not words or any(wd in _label(d[1]) or wd in d[0] for wd in words)]
    if "--list" in sys.argv:
        for name, groups, rel, _, _ in chosen:
            print(f"{_label(groups):8s} {name}   [{rel}]")
        return 0
    for texts in sorted({d[1][1:] for d in chosen if not isinstance(d[1], str)}):
        # a defect of the panel counts as caught only if the same tests pass without it, on such a copy
        tmp = tempfile.mkdtemp(prefix="cv_panel_")
        try:
            code, out = _run_panel_tests(_plugin_copy(tmp), texts)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if code is None:
            print(f"the panel tests cannot run here ({out[:200]}). Nothing was changed.")
            return 2
        if code != 0:
            print(f"the panel tests {texts} fail without any defect - nothing can be told. Nothing was changed.\n{out[-600:]}")
            return 2
    texts = {}
    for name, _, rel, old, _ in chosen:  # nothing is touched unless the whole list fits
        if rel not in texts:
            with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as f:
                texts[rel] = f.read()
        if texts[rel].count(old) != 1:
            print(f"out of date: '{name}' - its text occurs {texts[rel].count(old)} times in {rel}, expected once. Nothing was changed.")
            return 2
    t0 = time.perf_counter()
    missed = []
    touched = set()
    try:
        for i, (name, groups, rel, old, new) in enumerate(chosen, 1):
            t1 = time.perf_counter()
            if isinstance(groups, str):
                path = os.path.join(ROOT, rel)
                touched.add(rel)
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(texts[rel].replace(old, new))
                try:
                    r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", "run_checks.py")] + groups.split(),
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
                finally:
                    with open(path, "w", encoding="utf-8", newline="") as f:
                        f.write(texts[rel])
                code, out = r.returncode, r.stdout
            else:  # the panel: the defect goes into a copy of the plugin folder
                tmp = tempfile.mkdtemp(prefix="cv_panel_")
                try:
                    copy = _plugin_copy(tmp)
                    with open(os.path.join(copy, os.path.relpath(rel, PLUGIN)), "w", encoding="utf-8", newline="") as f:
                        f.write(texts[rel].replace(old, new))
                    code, out = _run_panel_tests(copy, groups[1:])
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
            # "Caught" means: a check said FAIL. A run that ended badly WITHOUT such a line did not finish - it
            # crashed, or was killed (out of memory when something heavy runs next to it). That proves nothing.
            lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
            at = next((k for k, ln in enumerate(lines) if ln.startswith(("[FAIL]", "FAIL "))), None)
            caught = bool(code) and at is not None
            why = ""
            if caught:
                nxt = lines[at + 1] if at + 1 < len(lines) else ""
                why = (nxt if nxt and not nxt.startswith(("[", "FAIL ", "FAILED", "plugin ")) else lines[at])[:190]
                state = "caught    "
            elif code:
                why = f"the checks did not finish (exit code {code}); last line: {(lines[-1] if lines else '')[:110]}"
                state = "CRASHED   "
                missed.append(name + "  (the checks crashed: run it again by itself)")
            else:
                state = "NOT CAUGHT"
                missed.append(name)
            print(f"[{i:2d}/{len(chosen)}] {state} {name}  ({time.perf_counter() - t1:.0f} s){'  <- ' + why if why else ''}", flush=True)
    finally:
        for rel in touched:  # whatever happened, the files are as they were
            with open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="") as f:
                f.write(texts[rel])
    print(f"\n{len(chosen) - len(missed)} of {len(chosen)} defects caught in {time.perf_counter() - t0:.0f} s"
          + ("" if not missed else "; NOT caught:\n  " + "\n  ".join(missed)))
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
