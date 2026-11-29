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
    # ==== 4.21.0. What the review of 2026-11-29 found, and what the owner asked for the same day. ====
    # ---- Who may talk to the server
    ("guard: a web page is told only by its Origin - a page that merely reads (GET) gets in", "guard", SERVER,
     "    if site in (\"cross-site\", \"same-site\"):\n", "    if False:\n"),
    ("guard: the Origin of a web page is not looked at", "guard", SERVER,
     "    if origin.startswith(\"http://\") or origin.startswith(\"https://\"):\n", "    if False:\n"),
    ("guard: a page that reached the server under a name of its own is let in (DNS rebinding)", "guard", SERVER,
     "    if name not in LOCAL_HOSTS:\n", "    if False:\n"),
    ("guard: the server answers everybody, as until 4.20.0", "guard", SERVER,
     "app.add_middleware(LocalCallersOnly)   # (added last = asked first)\n", ""),
    ("guard: the server has its documentation pages again", "guard", SERVER,
     "              docs_url=None, redoc_url=None, openapi_url=None)\n", "              )\n"),
    # ---- A request that cannot be a frame
    ("request: a selection that did not arrive means 'clean the whole frame', as until 4.20.0", "guard http", SERVER,
     "            if selection_alpha is None:\n                return _selection_missing()\n            cur_offset += sel_byte_len\n",
     "            cur_offset += sel_byte_len\n"),
    ("request: the window is opened for a selection that did not arrive", "guard", SERVER,
     "            if selection_alpha is None:\n                return _selection_missing()\n\n        def _pcb(pct: int, stage: str):\n",
     "\n        def _pcb(pct: int, stage: str):\n"),
    ("request: a strip a few pixels wide is handed to the engine", "guard", SERVER,
     "    if min(w, h) < MIN_FRAME_SIDE:\n", "    if False:\n"),
    ("request: a channel count the plugin never sends is taken", "guard", SERVER,
     "    if channels not in (3, 4) or bit_depth not in (8, 16):\n", "    if bit_depth not in (8, 16):\n"),
    ("request: a header longer than the data is read all the same", "guard", SERVER,
     "    if meta_len <= 0 or 4 + meta_len > len(raw):\n", "    if False:\n"),
    # ---- The engine after a failed start, the settings files, the backups, the stop
    ("engine: a failed start is final, as until 4.20.0", "guard", SERVER,
     "    if ENGINE is None and (ENGINE_ERROR is None or time.monotonic() - ENGINE_ERROR_AT >= ENGINE_RETRY_SEC):\n        with _ENGINE_LOCK:\n"
     "            if ENGINE is None and (ENGINE_ERROR is None or time.monotonic() - ENGINE_ERROR_AT >= ENGINE_RETRY_SEC):\n",
     "    if ENGINE is None and ENGINE_ERROR is None:\n        with _ENGINE_LOCK:\n            if ENGINE is None and ENGINE_ERROR is None:\n"),
    ("engine: a failed start is tried again on every request", "guard", SERVER,
     "    if ENGINE is None and (ENGINE_ERROR is None or time.monotonic() - ENGINE_ERROR_AT >= ENGINE_RETRY_SEC):\n        with _ENGINE_LOCK:\n"
     "            if ENGINE is None and (ENGINE_ERROR is None or time.monotonic() - ENGINE_ERROR_AT >= ENGINE_RETRY_SEC):\n",
     "    if ENGINE is None:\n        with _ENGINE_LOCK:\n            if ENGINE is None:\n"),
    ("settings: a file that Windows holds for an instant is not tried again", "guard", SERVER,
     "                except PermissionError:\n                    if attempt == 3:\n                        raise\n",
     "                except PermissionError:\n                    raise\n"),
    ("settings: two writers share one temporary file and do not take turns", "guard", SERVER,
     "    with _WRITE_LOCK:\n        fd, tmp = tempfile.mkstemp(dir=folder, prefix=os.path.basename(path) + \".\", suffix=\".tmp\")\n",
     "    if True:\n        tmp = path + \".tmp\"\n        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC)\n"),
    ("backup: the folder takes files without end", "guard", SERVER,
     "    if held >= BACKUP_FILES_MAX:\n", "    if False:\n"),
    ("stop: the server ends before it has answered", "guard", SERVER,
     "    threading.Timer(0.3, lambda: _exit_process(0)).start()\n", "    _exit_process(0)\n"),
    ("stop: the server says it stops and goes on", "guard", SERVER,
     "    threading.Timer(0.3, lambda: _exit_process(0)).start()\n", "    pass\n"),
    # ---- A model from the internet
    ("download: a download that was cut off is taken, as until 4.20.0", "download", DOWNLOAD,
     "    if promised > 0 and got != promised:\n", "    if False:\n"),
    ("download: a text page saved under the model's name is taken", "download", DOWNLOAD,
     "    if head and all(b in (9, 10, 13) or 32 <= b <= 126 for b in head):   # (a model is binary from its first bytes)\n", "    if False:\n"),
    ("download: a file too small to be the model is taken", "download", DOWNLOAD,
     "    if got < least:\n", "    if False:\n"),
    ("download: the size the publisher lists is not compared", "download", DOWNLOAD,
     "    if known.get(\"size\") and got != known[\"size\"]:\n", "    if False:\n"),
    ("download: the checksum the publisher lists is not compared", "download", DOWNLOAD,
     "    if known.get(\"sha256\") and sha256 != known[\"sha256\"]:\n", "    if False:\n"),
    ("download: an address that can change under the program (main instead of one state of the repository)", "download", DOWNLOAD,
     "\"https://huggingface.co/Carve/LaMa-ONNX/resolve/c3c0c9e468934d62e79c329e35d82dd09ff8c444/lama_fp32.onnx\"",
     "\"https://huggingface.co/Carve/LaMa-ONNX/resolve/main/lama_fp32.onnx\""),
    ("models: any file with the right name is a model, as until 4.20.0", "download", ENGINE,
     "            return os.path.getsize(path) >= max(least, 1)\n", "            return os.path.getsize(path) >= 1\n"),
    ("models: the engine tries its own download at every attempt to start", "download", ENGINE,
     "                CleanVinylEngine._fp32_download_tried = True\n", "                pass\n"),
    # ---- The light preview and the real repair (the key that lost "srcNear" in 4.16.0)
    ("preview: the real repair is handed over under a key the light preview never asks with, as from 4.16.0 to 4.20.0", "quick", ENGINE,
     "                    \"key\": (k_detect, True, grain_keep, tone_edge, big_fill, src_near),\n",
     "                    \"key\": (k_detect, True, grain_keep, tone_edge, big_fill),\n"),
    # ---- «Нейтральність фону»: the engine
    ("neutral: the cast is read next to the person as well - the opposite of the dress is painted beside it", "neutral", ENGINE,
     "        pure = cv2.erode((fg_s < 0.02).astype(np.float32), np.ones((3, 3), np.uint8))\n",
     "        pure = np.ones_like(fg_s, dtype=np.float32)\n"),
    ("neutral: strong colour goes grey as well (a gel, a coloured thing)", "neutral", ENGINE,
     "        meant = u * u * (3.0 - 2.0 * u)                    # 0 = a cast, 1 = colour that is meant\n",
     "        meant = np.zeros_like(u)\n"),
    ("neutral: the fading rim of coloured light is taken for a cast", "neutral", ENGINE,
     "            keep = np.maximum(meant, rim)\n", "            keep = meant\n"),
    ("neutral: the brightness moves with the colour", "neutral", ENGINE,
     "        luma = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114\n        chroma = rgb - luma[..., None]\n",
     "        luma = rgb.min(axis=2)\n        chroma = rgb - luma[..., None]\n"),
    ("neutral: half of the slider is the whole of it", "neutral", ENGINE,
     "        corr = chroma * (-k * (1.0 - keep))[..., None]\n", "        corr = chroma * (-(1.0 - keep))[..., None]\n"),
    ("neutral: the stage does not notice that its slider moved (the old picture stays)", "neutral", ENGINE,
     "            k_neutral = (k_scuffs, neutral_str) if neutral_str > 0 else k_scuffs\n",
     "            k_neutral = (k_scuffs, 1) if neutral_str > 0 else k_scuffs\n"),
    ("neutral: the stages before it are computed again when only this slider moves", "neutral", ENGINE,
     "            k_cyc = (k_heal, cyc_str, cyc_depth)\n", "            k_cyc = (k_heal, cyc_str, cyc_depth, neutral_str)\n"),
    ("neutral: Apply does not know the slider (the layer is made for the old value)", "neutral quick", ENGINE,
     "            float(np.clip(fl(\"bgNeutral\", 0), 0.0, 100.0)),\n        )\n", "        )\n"),
    ("neutral: with only this tool on the layer does not cover the backdrop", "neutral", ENGINE,
     "                or float(p.get(\"bgNeutral\", 0)) > 0 or CleanVinylEngine._mix_strength(p) > 0)\n",
     "                or CleanVinylEngine._mix_strength(p) > 0)\n"),
    ("neutral: a dark backdrop counts as strongly coloured (nothing is taken out of black vinyl)", "neutral", ENGINE,
     "    NEUTRAL_SAT_FLOOR = 0.25\n", "    NEUTRAL_SAT_FLOOR = 0.0\n"),
    # ---- The panel: the result goes into its own photo
    ("photo: the layer of the window goes into whatever photo is in front, as until 4.20.0", panel("layer of the window goes into the photo"), MAINJS,
     "      const doc = await documentForResult(payload.docId, meta.width, meta.height);\n", "      const doc = app.activeDocument;\n"),
    ("photo: the window remembers the photo that is in front when «Застосувати» is pressed, not the one it was opened for",
     panel("layer of the window goes into the photo"), MAINJS,
     "      docId: sessState.docId,   // the photo this window was opened for (see documentForResult)\n", "      docId: app.activeDocument.id,\n"),
    ("photo: «У виділенні» does not look which photo is in front", panel("«У виділенні»: another photo"), MAINJS,
     "      await documentForResult(doc.id, captured.docW, captured.docH);\n", ""),
    ("photo: «Формат 5:7» does not look which photo is in front", panel("«Формат 5:7»: the canvas of another photo"), MAINJS,
     "      await documentForResult(doc.id, captured.width, captured.height);\n", ""),
    ("photo: a photo that Photoshop did not bring to the front is written into all the same", panel("does not bring the photo to the front"), MAINJS,
     "    await delayMs(30);\n    if (!app.activeDocument || app.activeDocument.id !== docId) {\n", "    await delayMs(30);\n    if (false) {\n"),
    ("photo: the other photo is not brought to the front at all - the user is only told", panel("layer of the window goes into the photo", "«Формат 5:7»: the canvas of another photo"), MAINJS,
     "    try { app.activeDocument = doc; } catch (_) {}\n", ""),
    ("photo: the size of the photo is not compared - the result lands in a cropped photo", panel("the photo was cropped"), MAINJS,
     "  if (width && height && (doc.width !== width || doc.height !== height)) {\n", "  if (false) {\n"),
    ("photo: a photo that was closed is not noticed", panel("the photo was closed meanwhile"), MAINJS,
     "  if (!findOpenDocument(payload.docId)) {\n    setFooterStatus(\"Документ у Photoshop було закрито.\", \"error\");\n    return;\n  }\n",
     ""),
    # ---- The panel: «Скасувати» while the layer is prepared, cut-off answers, sessions nobody uses
    ("apply: «Скасувати» closes the whole window, as until 4.20.0", panel("«Скасувати» while the layer is being prepared"), MAINJS,
     "    if (sessState.isApplying) {\n      // «Застосувати» is preparing the layer: stop waiting for it - the window, the mask and the strokes stay\n",
     "    if (false) {\n      // «Застосувати» is preparing the layer: stop waiting for it - the window, the mask and the strokes stay\n"),
    ("apply: «Скасувати» takes the card away, and the layer is made when the server is done", panel("«Скасувати» while the layer is being prepared"), MAINJS,
     "      sessState.applyCancelled = true;\n      try { if (sessState.applyCtrl) sessState.applyCtrl.abort(); } catch (_) {}\n", ""),
    ("apply: the layer of a window that was closed meanwhile is made all the same", panel("window is closed while the layer is being prepared"), MAINJS,
     "    if (sessState.applyCancelled || !sessState.open || sessState.id !== applySid) return;\n", ""),
    ("apply: after «Скасувати» the button «Застосувати» stays grey", panel("«Скасувати» while the layer is being prepared"), MAINJS,
     "    if (!pendingApplyPayload) setBtnDisabled(el(\"dlgBtnApply\"), false);\n", ""),
    ("apply: an answer that was cut off becomes a layer", panel("cut off on its way"), MAINJS,
     "  if (arrayBuf.byteLength < pixOffset + rgbaLen) throw new Error(CUT_OFF);\n", ""),
    ("scan: the session of a window that was closed meanwhile stays on the server", panel("scan that ends after its window was closed"), MAINJS,
     "          if (late && late.session_id) closeOrphanSession(late.session_id);\n", ""),
    ("limit: a request to a server that hangs waits for ever, as until 4.20.0", panel("server that hangs"), MAINJS,
     "    timedOut = true;\n    try { own.abort(); } catch (_) {}\n", "    timedOut = true;\n"),
    ("buttons: «Формат 5:7» stays alive while «У виділенні» works", panel("«У виділенні»: another photo"), MAINJS,
     "  setMainButtonsDisabled(true);\n  opStartMs = Date.now();\n  const jobId = makeJobId();\n  updateProgressUI(8, \"Читання виділеної ділянки...\", \"panel\");\n",
     "  setBtnDisabled(el(\"btnRun\"), true);\n  setBtnDisabled(el(\"btnSelection\"), true);\n  opStartMs = Date.now();\n  const jobId = makeJobId();\n"
     "  updateProgressUI(8, \"Читання виділеної ділянки...\", \"panel\");\n"),
    # ---- The panel: the server has no window
    ("server: «Зупинити сервер» does not tell the server to stop", panel("«Зупинити сервер»: the server is told to end"), MAINJS,
     "    const r = await fetchLimited(`${SERVER_URL}/shutdown`, { method: \"POST\" }, 4000);\n",
     "    const r = await fetchLimited(`${SERVER_URL}/health`, { method: \"GET\" }, 4000);\n"),
    ("server: after the stop the panel still shows a running server", panel("«Зупинити сервер»: the server is told to end"), MAINJS,
     "    if (await waitServerGone(SERVER_STOP_WAIT_MS)) {\n      showServerOff();\n", "    if (await waitServerGone(SERVER_STOP_WAIT_MS)) {\n"),
    ("server: «Перезапустити» stops the server and does not start it again", panel("«Перезапустити»"), MAINJS,
     "    if (await launchServerViaProtocol()) setFooterStatus(\"✓ Сервер перезапущено.\", \"success\");\n", ""),
    ("server: «Перезапустити» starts a second server over an old one that did not stop", panel("older version does not know the stop command"), MAINJS,
     "      if (res.ok || res.modelError) {\n        setFooterStatus(SERVER_OLD_NOTE, \"error\");\n        return;\n      }\n    }\n    showServerOff();\n",
     "    }\n    showServerOff();\n"),
    ("server: a press while a photo is processed stops the server at once", panel("must be pressed twice"), MAINJS,
     "  if (!isBusy) return true;\n  const now = Date.now();\n", "  if (isBusy || !isBusy) return true;\n  const now = Date.now();\n"),
    ("help: the line for the developer stays empty", panel("help box shows what Photoshop put"), MAINJS,
     "        showClientDiag(info.client);\n", ""),
    # ---- The panel: «Нейтральність фону»
    ("neutral (panel): the value is not sent to the server", panel("«Нейтральність фону»"), MAINJS,
     "    bgNeutral: getSliderVal(\"gSlNeutral\"),\n    blur: getSliderVal(\"gSlBlur\"),\n", "    bgNeutral: 0,\n    blur: getSliderVal(\"gSlBlur\"),\n"),
    ("neutral (panel): a preset - and the automatic preset - puts the tool off", panel("«Нейтральність фону»"), MAINJS,
     "    bgNeutral: getSliderVal(\"gSlNeutral\"),\n    blur: clampSliderVal(\"gSlBlur\", c.blur ?? 0),\n",
     "    bgNeutral: clampSliderVal(\"gSlNeutral\", c.bgNeutral ?? 0),\n    blur: clampSliderVal(\"gSlBlur\", c.blur ?? 0),\n"),
    ("neutral (panel): a saved preset holds the value", panel("«Нейтральність фону»"), MAINJS,
     "  delete cfg.bgNeutral;     // (...and the neutral backdrop - see normalizedPresetConfig)\n", ""),
    ("neutral (panel): the value is not kept with the settings", panel("«Нейтральність фону»"), MAINJS,
     "    neutral: getSliderVal(\"gSlNeutral\"),\n", ""),
    ("neutral (panel): the saved value is not read when Photoshop starts", panel("«Нейтральність фону»"), MAINJS,
     "  if (typeof s.neutral === \"number\" && Number.isFinite(s.neutral)) setSliderVal(\"gSlNeutral\", s.neutral);\n", ""),
    ("neutral (panel): moving the slider refreshes nothing", panel("«Нейтральність фону»"), MAINJS,
     "    c.strayHair, !!c.mixOn, c.mixOn ? c.mix : 0, c.bgNeutral\n", "    c.strayHair, !!c.mixOn, c.mixOn ? c.mix : 0\n"),
    ("neutral (panel): the row says 0% instead of «Вимк.»", panel("«Нейтральність фону»"), MAINJS,
     "    } else if (id === \"gSlHair\" || id === \"gSlNeutral\") {\n", "    } else if (id === \"gSlHair\") {\n"),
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
