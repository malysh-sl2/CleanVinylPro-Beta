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
    # ==== 4.23.0. «Рівняти одяг» keeps the texture of textured cloth. (The owner's 0Q5A0942, 2026-12-04: the mottle
    # of soft jeans was flattened and the folds stayed - «розмило і не доріняло».) ====
    # ---- Which cloth is textured
    ("dress: the rule for textured cloth is off (the mottle of soft jeans is pulled onto the surface with the creases)", "dress", ENGINE,
     "    DRESS_FLOOR = 3.0 ", "    DRESS_FLOOR = 0.0 "),
    ("dress: no cloth counts as textured", "dress", ENGINE,
     "    DRESS_CALM = 0.006 ", "    DRESS_CALM = 1.0 "),
    ("dress: every cloth counts as textured (a calm dress is no longer ironed as it was)", "dress", ENGINE,
     "    DRESS_CALM = 0.006 ", "    DRESS_CALM = 0.00001 "),
    ("dress: the creases count when the texture is measured (a dress crumpled all over is taken for textured cloth)", "dress", ENGINE,
     "        dep[y0:y1, x0:x1] = np.abs(lum[y0:y1, x0:x1] - CleanVinylEngine._cloth_lines(lum[y0:y1, x0:x1], m[y0:y1, x0:x1], sg))\n",
     "        pass\n"),
    ("dress: the level of a cloth is the plain mean of its blocks (the calm blocks do not decide: creases hide themselves)", "dress", ENGINE,
     "        num = cv2.GaussianBlur(v / (level * level), (0, 0), sg, borderType=cv2.BORDER_CONSTANT)\n"
     "        floor = np.where(den > 1e-3, 1.0 / np.sqrt(np.maximum(num, 1e-30) / np.maximum(den, 1e-3)), float(np.median(vals)))\n",
     "        num = cv2.GaussianBlur(v * level, (0, 0), sg, borderType=cv2.BORDER_CONSTANT)\n"
     "        floor = np.where(den > 1e-3, num / np.maximum(den, 1e-3), float(np.median(vals)))\n"),
    # ---- What stands out from the texture
    ("dress: what runs as a line is judged like a blotch (a crease on textured cloth needs the strength of a stain)", "dress", ENGINE,
     "    DRESS_FLOOR_LINE = 2.25 ", "    DRESS_FLOOR_LINE = 3.0 "),
    ("dress: no line ever stands out from textured cloth (its creases all stay)", "dress", ENGINE,
     "            stays_lum += along * under(np.abs(along), k_line)\n", "            stays_lum += along\n"),
    ("dress: every line stands out from textured cloth (the streaks of the mottle are ironed)", "dress", ENGINE,
     "            stays_lum += along * under(np.abs(along), k_line)\n", "            pass\n"),
    ("dress: the lines are averaged across the way they run", "dress", ENGINE,
     "        dx, dy = -np.sin(phi).astype(ft), np.cos(phi).astype(ft)  # ... and along\n",
     "        dx, dy = np.cos(phi).astype(ft), np.sin(phi).astype(ft)\n"),
    ("dress: the lines are averaged over a third of the length (a mottle makes lines that short by itself)", "dress", ENGINE,
     "        sig_l = 2.25 * sg\n", "        sig_l = 0.75 * sg\n"),
    ("dress: the colour of the texture is not kept (the wash of denim is evened as a tint)", "dress", ENGINE,
     "        stays_col = col_a * under(col_far, k)[..., None]\n", "        stays_col = col_a * 0.0\n"),
    ("dress: what a wide copy cannot show is pulled in textured cloth too (the wide widths flatten the fine mottle)", "dress", ENGINE,
     "                fine = textured[box]\n", "                fine = textured[box] * 0.0\n"),
    ("dress: the blotches of the texture count as depth (a crease that crosses them is ironed in pieces)", "dress", ENGINE,
     "                cls._cloth_keeps_texture(depth, r, m_src, lum_w, sig_ref, half, texture, cls.DRESS_FLOOR,\n"
     "                                         cls.DRESS_FLOOR_LINE, blotches_only=True)\n",
     "                pass\n"),
    # ==== 4.23.0. A dark softbox at the border goes with its stand. (The same frame: «світло не забера збоку
    # повністю» - the grid and the stand went, the dark grey softbox on the white wall stayed whole.) ====
    ("border: the rule for dark gear is off (a dark grey softbox stays when its stand goes)", "border", ENGINE,
     "    GEAR_DARK_DEPTH = 0.25\n", "    GEAR_DARK_DEPTH = 0.0\n"),
    ("border: any thing darker than the wall is dark gear (a light grey panel goes)", "border", ENGINE,
     "    GEAR_DARK_DEPTH = 0.25\n", "    GEAR_DARK_DEPTH = 0.05\n"),
    ("border: a dark thing need not reach the border (a panel that hangs together with a taken stand goes, clear of the border)", "border", ENGINE,
     "        edge = group[:, -2:] if right else group[:, :2]\n", "        edge = group\n"),
    ("border: a thing cut by the frame is not closed at the border (its outline is open there: nothing is enclosed)", "border", ENGINE,
     "        body[int(rows[0]):int(rows[-1]) + 1, -1 if right else 0] = 1\n", "        pass\n"),
    ("border: a dark thing that touches the person goes (a bag in a hand, the shadow under a hem)", "border", ENGINE,
     "        if bool((person & wide).any()):\n", "        if False:\n"),
    ("border: a part of the body may be dark (an outline with a dark third goes whole)", "border", ENGINE,
     "        if n_dark < self.GEAR_LIGHT_MIN * frame_px or n_dark < 0.5 * int(own.sum()):\n",
     "        if n_dark < self.GEAR_LIGHT_MIN * frame_px:\n"),
    ("border: the dark may go on beyond the body (a line in a cast shadow takes a piece of the shadow)", "border", ENGINE,
     "        if int((dark & ring).sum()) > self.GEAR_DARK_LEAK * int(ring.sum()):\n", "        if False:\n"),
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
