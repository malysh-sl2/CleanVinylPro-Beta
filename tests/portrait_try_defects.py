#!/usr/bin/env python3
"""
Do the checks of «Чистий Портрет Pro» notice a broken program? Each defect below is planted into a COPY of the
folder CleanPortraitPro (one line changed), the checks are run against the copy, and they must fail.

    python tests/portrait_try_defects.py              every defect (about six minutes)
    python tests/portrait_try_defects.py mole group   only the defects whose name has one of these words

Run it with a Python that has the server's libraries; node must be on the PATH for the defects of the panel.
A defect the checks do NOT notice is reported as MISSED and the exit code is 1.
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "CleanPortraitPro")
PY = [sys.executable, os.path.join(ROOT, "tests", "portrait_checks.py")]
JS = ["node", os.path.join(ROOT, "tests", "portrait_panel.test.js")]

# (name, file inside CleanPortraitPro, the text to find - exactly once, what replaces it, the command that must fail)
DEFECTS = [
    ("engine: a mole is mended like a spot", "server/portrait.py",
     "            kept[y:y + bh, x:x + bw][m] = 1                # clearly darker than the skin: a mole - it stays\n            moles += 1\n            continue\n",
     "            pass\n",
     PY + ["engine"]),
    ("engine: the hair search goes through a mole", "server/portrait.py",
     "    region.blobs = np.maximum(spots, moles)\n",
     "    region.blobs = np.zeros_like(spots); moles = moles * 0\n",
     PY + ["engine"]),
    ("engine: «only these people» is ignored", "server/portrait.py",
     "        if n not in todo:\n", "        if False:\n", PY + ["engine"]),
    ("engine: people are numbered right to left", "server/faces.py",
     "        faces.sort(key=lambda f: f.center[0])\n", "        faces.sort(key=lambda f: -f.center[0])\n", PY + ["engine"]),
    ("engine: white of a 16-bit photo taken as 65535", "server/portrait.py",
     "np.dtype(np.uint16): 32768.0}", "np.dtype(np.uint16): 65535.0}", PY + ["engine"]),
    ("engine: a layer is placed one pixel to the right", "server/portrait.py",
     '"left": x0 + l, "top": y0 + t,', '"left": x0 + l + 1, "top": y0 + t,', PY + ["engine"]),
    ("engine: the spots slider does nothing", "server/portrait.py",
     '    spots, i1, moles = find_spots(region, p["spots"])\n', '    spots, i1, moles = find_spots(region, 0.0)\n', PY + ["engine"]),
    ("server: web pages are let in", "server/server.py",
     "            if why:\n", "            if False:\n", PY + ["http"]),
    ("server: a slider out of range is passed on as it came", "server/server.py",
     "                    out[key] = min(100.0, max(0.0, float(given[key])))\n", "                    out[key] = float(given[key])\n", PY + ["http"]),
    ("server: a photo that came cut off is not noticed", "server/server.py",
     "    if got < count * dtype.itemsize:\n", "    if False:\n", PY + ["http"]),
    ("server: «stop» is refused", "server/server.py",
     "    _exit_soon(0)\n", "    pass\n", PY + ["http", "setup"]),
    ("setup: a batch file jumps to a label that is not there", "start_server.bat",
     "if \"%CPP_ST%\"==\"0\" goto :already_running", "if \"%CPP_ST%\"==\"0\" goto :already_runing", PY + ["setup"]),
    ("setup: the server of another program is asked to stop", "server/setup_env.py",
     "    if info.get(\"app\") != APP_NAME:\n        return False                                  # somebody else's program: not ours to stop\n",
     "", PY + ["setup"]),
    ("setup: the reason pip gave is not kept in install.log", "server/setup_env.py",
     "            keep_reason(rc, line)\n", "", PY + ["install"]),
    ("panel: its own layers stay on while the photo is read", "uxp-plugin/main.js",
     "  shown.forEach((l) => { l.visible = false; });\n", "", JS + ["second press"]),
    ("panel: the layers of the press before are not removed", "uxp-plugin/main.js",
     "    for (const item of old) await removeItem(item);\n", "", JS + ["second press"]),
    ("panel: every layer is put into the corner of the photo", "uxp-plugin/main.js",
     "    targetBounds: { left: layer.left, top: layer.top },\n", "    targetBounds: { left: 0, top: 0 },\n", JS + ["one person"]),
    ("panel: the chosen people are not sent", "uxp-plugin/main.js",
     "          jobId, params: currentParams(), only\n", "          jobId, params: currentParams(), only: null\n", JS + ["two people"]),
    ("panel: a new layer is left inside the group of the person before", "uxp-plugin/main.js",
     "    try { await made.move(topBefore, constants.ElementPlacement.PLACEBEFORE); } catch (_) {}\n", "", JS + ["group of another"]),
    ("panel: half an answer is laid over the photo", "uxp-plugin/main.js",
     "info.length !== need || base + info.offset + need > arrayBuf.byteLength", "false", JS + ["half an answer"]),
    ("panel: a server of another version is used as it is", "uxp-plugin/main.js",
     "  if (res.ok && res.info.version !== PLUGIN_VERSION) {\n    setStatus(`Працює сервер", "  if (false) {\n    setStatus(`Працює сервер", JS + ["something else answers"]),
    ("panel: the sliders are not saved", "uxp-plugin/main.js",
     "    await file.write(JSON.stringify(currentParams()));\n", "", JS + ["sliders"]),
    ("panel: «До / Після» leaves a group switched on", "uxp-plugin/main.js",
     "      own.forEach((l) => { l.visible = !anyShown; });\n", "      own.slice(1).forEach((l) => { l.visible = !anyShown; });\n", JS + ["До / Після"]),
    ("panel: an element the code asks for is missing in index.html", "uxp-plugin/index.html",
     'id="btnReset"', 'id="btnResetAll"', JS + ["fit each other"]),
]


def main() -> int:
    wanted = sys.argv[1:]
    missed = []
    ran = 0
    for name, rel, find, put, cmd in DEFECTS:
        if wanted and not any(w in name for w in wanted):
            continue
        ran += 1
        tmp = tempfile.mkdtemp(prefix="cpp_defect_")
        try:
            copy = os.path.join(tmp, "CleanPortraitPro")
            shutil.copytree(APP, copy, ignore=shutil.ignore_patterns(".venv", "__pycache__", "*.log"))
            path = os.path.join(copy, rel.replace("/", os.sep))
            with open(path, encoding="utf-8", newline="") as f:
                text = f.read()
            plain = text.replace("\r\n", "\n")
            if plain.count(find) != 1:
                print(f"NOT PLANTED  {name}: the line to change is there {plain.count(find)} times in {rel}")
                missed.append(name)
                continue
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(plain.replace(find, put))
            env = dict(os.environ, CPP_APP_DIR=copy, CPP_PYTHON=sys.executable, PYTHONIOENCODING="utf-8")
            r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
            out = r.stdout.decode("utf-8", errors="replace")
            fails = [line for line in out.splitlines() if line.startswith("FAIL")]
            if r.returncode == 1 and fails:
                print(f"noticed  {name}  ->  {fails[0][6:120]}" + (f"  (+{len(fails) - 1} more)" if len(fails) > 1 else ""), flush=True)
            else:
                print(f"MISSED   {name}  (exit code {r.returncode}; last line: {(out.strip().splitlines() or [''])[-1][:100]})", flush=True)
                missed.append(name)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{ran} defects planted, {len(missed)} missed")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
