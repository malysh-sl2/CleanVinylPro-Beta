#!/usr/bin/env python3
"""
Puts deliberate defects into the program, one at a time, and tells whether the self-checks notice.

    python tests/try_defects.py             # every defect of the list below
    python tests/try_defects.py seam cyc    # only the defects whose check group or name contains one of the words
    python tests/try_defects.py --list      # show the list, change nothing
    python tests/try_defects.py --keep=DIR  # also write the whole output of every run to DIR/NN.txt: when a rule is
                                            # new, read EVERY failed line once - a check can fail for a reason other
                                            # than the one its words give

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
    # ==== 4.24.0. «Рівняти одяг» takes the specks off dark clothes. (The owner's 0Q5A0942, 2026-12-05, ten places
    # circled on the boy's black polo: «на одягу є прилишпше всякий мусор треба щоб приберало».) ====
    # ---- What is a speck: each rule that keeps a thing that is none
    ("specks: only the dot that is asked is of the row, not the others on its line (the last stitches of a row are taken)", "specks", ENGINE,
     "            if rows_j.any():\n                in_row[j] = True\n                in_row[near[on_line[rows_j].any(axis=0)]] = True\n",
     "            if rows_j.any():\n                in_row[j] = True\n"),
    ("specks: no row is ever seen (stitches are taken one by one)", "specks", ENGINE,
     "    CLOTH_SPECK_ROW = 4 ", "    CLOTH_SPECK_ROW = 4000 "),
    ("specks: things that are alike are not asked (three studs are taken)", "specks", ENGINE,
     "    CLOTH_SPECK_ALIKE = 2 ", "    CLOTH_SPECK_ALIKE = 2000 "),
    ("specks: what shines is a speck (a rhinestone is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_GLINT = 190.0 ", "    CLOTH_SPECK_GLINT = 256.0 "),
    ("specks: coloured light is a speck (the dot a phone screen throws through a weave is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_TINT = 0.6 ", "    CLOTH_SPECK_TINT = 600.0 "),
    ("specks: the cloth around a speck may be two cloths (a bump of the edge of a black panel is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_STEP = 1.5 ", "    CLOTH_SPECK_STEP = 1500.0 "),
    ("specks: a line through the dot is not asked (the lightest bit of a fibre is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_LINE = 0.2 ", "    CLOTH_SPECK_LINE = 200.0 "),
    ("specks: lit skin nearby is not asked (the nail of a hand in the shade is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_WARM = 0.01 ", "    CLOTH_SPECK_WARM = 1.0 "),
    ("specks: light cloth counts as dark (a dot on a light grey band is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_CLOTH = 100.0 ", "    CLOTH_SPECK_CLOTH = 255.0 "),
    ("specks: coloured cloth counts as grey (a dot on blue cloth is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_GREY = 16.0 ", "    CLOTH_SPECK_GREY = 255.0 "),
    ("specks: a speck may lie where the ironed cloth ends (the dot at the end of the mask is taken)", "specks", ENGINE,
     "                    elif not bool(worn[gy0:gy1, gx0:gx1][wide_t].all()):\n                        verdict = \"border\"\n", ""),
    ("specks: anything above the grain is a candidate (on cloth without grain a dot of 4.5 levels is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_LEVEL = 6.0 ", "    CLOTH_SPECK_LEVEL = 2.0 "),
    ("specks: the grain of the cloth is not asked (on a coarse patch a dot within its grain is taken)", "specks", ENGINE,
     "    CLOTH_SPECK_SIGMAS = 4.5 ", "    CLOTH_SPECK_SIGMAS = 1.5 "),
    ("specks: a speck is at most a third as large (the lint itself is too large: nothing goes)", "specks", ENGINE,
     "    CLOTH_SPECK_SIZE = 0.0042 ", "    CLOTH_SPECK_SIZE = 0.0014 "),
    ("specks: the zone the user keeps is looked at as well", "specks lint", ENGINE,
     "            worn[kept > 0.02] = 0\n", "            pass\n"),
    # ---- How it is closed
    ("specks: the patch has no grain (a flat patch on a lit weave)", "specks", ENGINE,
     "                flat[hy, hx] += np.clip(grain[best[1], best[2]], -lim, lim)\n", "                pass\n"),
    ("specks: the patch is not shown by the layer", "specks", ENGINE,
     "            np.maximum(alpha[y0:y1, x0:x1], np.maximum(a, hole.astype(np.float32)), out=alpha[y0:y1, x0:x1])\n", "            pass\n"),
    ("specks: only the speck itself is closed, without its rim (a ring of it is left)", "specks", ENGINE,
     "            out[gy0:gy1, gx0:gx1] |= cv2.dilate(grown.astype(np.uint8), np.ones((3, 3), np.uint8))\n",
     "            out[gy0:gy1, gx0:gx1] |= (lbl[gy0:gy1, gx0:gx1] == i).astype(np.uint8)\n"),
    # ---- In the program
    ("lint: «Застосувати» does not look for specks", "lint", ENGINE,
     "                    speck_alpha, cloth_specks = self._clean_cloth_specks(cleaned_f32, ds, sess.get(\"core_mask_u8\"), keep_small=erase_s)\n",
     "                    speck_alpha = None\n"),
    ("lint: the one-shot way does not look for specks", "lint", ENGINE,
     "                speck_alpha, cloth_specks = self._clean_cloth_specks(cleaned_f32, dress_s_cached, core_mask_u8, keep_small=sel_out)\n",
     "                speck_alpha = None\n"),
    ("lint: with a selection the specks are looked for all over the frame (the stats count what the user does not get)", "lint", ENGINE,
     "core_mask_u8, keep_small=sel_out)\n", "core_mask_u8, keep_small=None)\n"),
    ("lint: «Застосувати» does not say how many specks it closed", "lint", ENGINE,
     "                    \"cloth_specks\": cloth_specks,  # how many specks were closed on the clothes\n", ""),
    ("lint: the clothing stage of «Застосувати» runs whether «Рівняти одяг» is on or off (specks close with the switch off)", "lint", ENGINE,
     "                if dress_smooth and dress_strength > 0 and sess.get(\"dress_s\") is not None:\n",
     "                if dress_strength > 0 and sess.get(\"dress_s\") is not None:\n"),
    # ==== 4.24.0. A small thing that the border of the frame cuts goes whole. (The same frame: «дись у низу справа
    # залишело шнур» - a metal ring at the left border, of which only the part beyond the search's strip was marked.) ====
    ("reach: the rule is off (of a ring at the border the part in the strip stays)", "reach", ENGINE,
     "    BORDER_REACH_MAX = 0.03 ", "    BORDER_REACH_MAX = 0.0 "),
    ("reach: a request cannot switch the rule off (the legacy regime of the checks searches the strip too)", "reach", ENGINE,
     "            border_reach = bool(params.get(\"borderReach\", True))\n", "            border_reach = True\n"),
    ("reach: a piece of any length is taken (the edge of the paper along the border is marked)", "reach", ENGINE,
     "    BORDER_REACH_MAX = 0.03 ", "    BORDER_REACH_MAX = 1.0 "),
    ("reach: what lies in the strip alone is taken too (nothing vouches for it)", "reach", ENGINE,
     "            if marked[i] == 0:\n                verdict = \"alone\" ", "            if False:\n                verdict = \"alone\" "),
    ("reach: it is not asked whether the thing ends there (the end of a cable, the edge of a black box are bitten off)", "reach", ENGINE,
     "    BORDER_REACH_OPEN = 12 ", "    BORDER_REACH_OPEN = 10 ** 9 "),
    ("reach: only the new part is judged, not the marks that hang with it (the end of a cable goes)", "reach", ENGINE,
     "                whole = np.isin(joint, ids[ids > 0])\n", "                whole = paint > 0\n"),
    ("reach: what is protected is not cut out of the new mark (a hand at the border is painted)", "reach", ENGINE,
     "                paint[hard_bad[y0:y1, x0:x1]] = 0\n", "                pass\n"),
    ("reach: what the search for spots found inside the strip is not kept (a soft smudge at the border stays in part)", "reach", ENGINE,
     "        strip_s[pad_s:-pad_s, pad_s:-pad_s] = 0\n", "        strip_s[:] = 0\n"),
    ("reach: the piece is marked without the margin of a mark (a rim of the thing stays)", "reach", ENGINE,
     "                paint = cv2.dilate(found.astype(np.uint8), k_mark)\n", "                paint = found.astype(np.uint8)\n"),
    # ==== 4.24.0. The panel: «Рівняти одяг» is on from the start and is the user's own switch; the tick «Лишати
    # предмети» is gone. («кнопка одягу за стантарно увімкнена має бути. галочку у горі лишити придмет не потрібно».) ====
    ("panel: «Рівняти одяг» starts off", panel("«Рівняти одяг» is on from the first photo"), MAINJS,
     "let dressSmoothEnabled = true;\n", "let dressSmoothEnabled = false;\n"),
    ("panel: a preset decides about the clothing switch (every built-in preset switches it off)", panel("«Рівняти одяг» is on from the first photo"), MAINJS,
     "    dressSmooth: dressSmoothEnabled,\n    dressStrength: clampSliderVal(\"gSlDress\", c.dressStrength ?? 45),\n",
     "    dressSmooth: flag(c.dressSmooth, false),\n    dressStrength: clampSliderVal(\"gSlDress\", c.dressStrength ?? 45),\n"),
    ("panel: the clothing switch is not saved (taken off, it is on again after a restart)", panel("«Рівняти одяг» taken off stays off"), MAINJS,
     "    dressOn: dressSmoothEnabled,\n", ""),
    ("panel: settings of 4.23.0 switch the clothing off (the value the last preset left is read)", panel("«Рівняти одяг» on a PC of 4.23.0"), MAINJS,
     "  if (typeof s.dressOn === \"boolean\") dressSmoothEnabled = s.dressOn;\n",
     "  if (typeof s.dressOn === \"boolean\") dressSmoothEnabled = s.dressOn;\n"
     "  else if (s.cfg && typeof s.cfg === \"object\" && typeof s.cfg.dressSmooth === \"boolean\") dressSmoothEnabled = s.cfg.dressSmooth;\n"),
    ("panel: a saved preset carries the clothing switch", panel("«Рівняти одяг» is on from the first photo"), MAINJS,
     "  delete cfg.dressSmooth;   // (...and the clothing switch - see dressSmoothEnabled; its strength stays)\n", ""),
    ("panel: every set of values still names 'keepThings'", panel("«Лишати предмети» is gone"), MAINJS,
     "    dressSmooth: dressSmoothEnabled,\n    dressStrength: getSliderVal(\"gSlDress\"),\n",
     "    dressSmooth: dressSmoothEnabled,\n    keepThings: false,\n    dressStrength: getSliderVal(\"gSlDress\"),\n"),
    ("panel: the pill «Лишати предмети» is back on the top bar", panel("«Лишати предмети» is gone"), PLUGIN + "/index.html",
     "          <div class=\"r4m-stands-pill\" id=\"dlgWrapStands\"", "          <div class=\"r4m-stands-pill\" id=\"dlgWrapThings\"></div>\n          <div class=\"r4m-stands-pill\" id=\"dlgWrapStands\""),
    ("panel: after Apply nothing is said about the specks", panel("after Apply the panel says how many specks"), MAINJS,
     "    const speckNote = Number(st.cloth_specks) > 0 ? ", "    const speckNote = false ? "),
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
    keep = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--keep=")), None)
    if keep:
        os.makedirs(keep, exist_ok=True)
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
            if keep:
                with open(os.path.join(keep, f"{i:02d}.txt"), "w", encoding="utf-8") as f:
                    f.write(name + "\n\n" + out)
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
