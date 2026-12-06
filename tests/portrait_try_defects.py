#!/usr/bin/env python3
"""
Do the checks of «Чистий Портрет Pro» notice a broken program? Each defect below is planted into a COPY of the
folder CleanPortraitPro (one line changed), the checks are run against the copy, and they must fail.

    python tests/portrait_try_defects.py              every defect (about an hour and a half)
    python tests/portrait_try_defects.py mole group   only the defects whose name has one of these words

Run it with a Python that has the server's libraries; node must be on the PATH for the defects of the panel.
A defect the checks do NOT notice is reported as MISSED and the exit code is 1.
Two runs side by side are fine; a third run of the engine checks does not fit into 4 GB (each takes over 1 GB) and
one of them is killed - reported as KILLED, which is no verdict.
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
     "        region.blobs = np.maximum(spots, moles)\n",
     "        region.blobs = np.zeros_like(spots); moles = moles * 0\n",
     PY + ["engine"]),
    ("engine: «only these people» is ignored", "server/portrait.py",
     "        if n not in todo:\n            continue\n        person = people[n - 1]\n", "        person = people[n - 1]\n", PY + ["engine"]),
    ("engine: people are numbered right to left", "server/faces.py",
     "        faces.sort(key=lambda f: f.center[0])\n", "        faces.sort(key=lambda f: -f.center[0])\n", PY + ["engine"]),
    ("engine: white of a 16-bit photo taken as 65535", "server/portrait.py",
     "np.dtype(np.uint16): 32768.0}", "np.dtype(np.uint16): 65535.0}", PY + ["engine"]),
    ("engine: a layer is placed one pixel to the right", "server/portrait.py",
     '"left": x0 + l, "top": y0 + t,', '"left": x0 + l + 1, "top": y0 + t,', PY + ["engine"]),
    ("engine: the spots slider does nothing", "server/portrait.py",
     '        spots, i1, moles = find_spots(region, p["spots"])\n', '        spots, i1, moles = find_spots(region, 0.0)\n', PY + ["engine"]),
    ("engine: the tone of a face stops at the oval of its landmarks (the hard line of 0.1.0)", "server/portrait.py",
     "        self.wide_hard = np.maximum(self.skin_hard, ext.astype(np.float32))\n", "        self.wide_hard = self.skin_hard\n", PY + ["engine"]),
    ("engine: the face and the body both even the same skin", "server/portrait.py",
     "        rest = 1.0 - np.minimum(near.cut(x0, y0, x1, y1), 1.0)\n", "        rest = np.ones((y1 - y0, x1 - x0), np.float32)\n", PY + ["engine"]),
    ("engine: a mole on the body is not left out when the skin is looked at (a ring of the old tone around it)", "server/portrait.py",
     "    if sharp.any():\n        # what stands out in the wide band", "    if False:\n        # what stands out in the wide band", PY + ["engine"]),
    ("engine: a grey wall in warm light is taken for skin", "server/portrait.py",
     "            if float(sure[yy:yy + bh, x:x + bw][part].mean()) < 0.20:\n", "            if float(sure[yy:yy + bh, x:x + bw][part].mean()) < -1.0:\n", PY + ["engine"]),
    ("engine: the crest of a knuckle is cut out like a mole (a pale patch with a hard edge)", "server/portrait.py",
     "        things = grown(sharp | ((loudness(mid, y_mid) > 1.8) & on_skin & (grown(sharp, 2.0 * u) > 0)), 1.0 * u)\n",
     "        things = grown(sharp | ((loudness(mid, y_mid) > 1.8) & on_skin), 1.0 * u)\n", PY + ["engine"]),
    ("engine: the form of a body is evened like a blotch", "server/portrait.py",
     "    tone = tone * plain[..., None]\n", "", PY + ["engine"]),
    ("engine: the edges of the form are smoothed (the rim of an ear goes soft)", "server/portrait.py",
     "(soft * known * plain)[..., None]", "(soft * known)[..., None]", PY + ["engine"]),
    ("engine: on a body the evening stops at half strength at a rim (a line around a glint)", "server/portrait.py",
     "        soft = soft_inside(hard, 1.5 * skin.u)\n", "        soft = np.clip(gauss(hard, 0.6 * skin.u), 0, 1) * hard\n", PY + ["engine"]),
    ("engine: skin in a glare is left out (a pale band with its grain on an evened belly)", "server/portrait.py",
     "            taken = share >= 0.5 and steepness <= 3.0\n", "            taken = False\n", PY + ["engine"]),
    ("engine: a pale thing with a hard edge inside the skin is taken for a glare", "server/portrait.py",
     "            taken = share >= 0.5 and steepness <= 3.0\n", "            taken = share >= 0.5\n", PY + ["engine"]),
    ("engine: a cream wall the skin passes into is taken for a glare", "server/portrait.py",
     "            taken = share >= 0.5 and steepness <= 3.0\n", "            taken = steepness <= 3.0\n", PY + ["engine"]),
    ("engine: what the tone takes still holds texture (the grain of the skin is turned down with it)", "server/portrait.py",
     "    d_r, _ = ncblur(d_r, mask, max(0.7, BAND_A * u))\n", "", PY + ["engine"]),
    ("engine: a glare is taken for relief and evened away (the light goes)", "server/portrait.py",
     "BAND_A, BAND_B, BAND_C = 0.30, 1.0, 5.0\n", "BAND_A, BAND_B, BAND_C = 0.30, 12.0, 14.0\n", PY + ["engine"]),
    ("engine: the relief of the skin is not evened (no cleaning)", "server/portrait.py",
     "RELIEF = 0.11 ", "RELIEF = 0.004 ", PY + ["engine"]),
    ("engine: the standard value of «Блиск» is 30 again (the light is dulled)", "server/portrait.py",
     '"smooth": 0, "shine": 0,', '"smooth": 0, "shine": 30,', PY + ["engine"]),
    ("engine: the standard value of «Гладкість» is 20 again (the texture is turned down)", "server/portrait.py",
     '"tone": 60, "smooth": 0,', '"tone": 60, "smooth": 20,', PY + ["engine"]),
    ("engine: light hairs are not looked for", "server/portrait.py",
     "    for dark in (True, False):\n", "    for dark in (True,):\n", PY + ["engine"]),
    ("engine: a tiny dark dot is kept as a mole", "server/portrait.py",
     "SPECK = 1.0 ", "SPECK = 0.0 ", PY + ["engine"]),
    ("engine: every dark mark is cleaned, the moles too", "server/portrait.py",
     "SPECK = 1.0 ", "SPECK = 99.0 ", PY + ["engine"]),
    ("engine: the layer of a slider always has opacity 100", "server/portrait.py",
     '            layer = _cut_layer(key, "linearLight", p[key], x0, y0, to_linear_light(d, on, x0, y0, dtype))\n',
     '            layer = _cut_layer(key, "linearLight", 100.0, x0, y0, to_linear_light(d, on, x0, y0, dtype))\n', PY + ["engine"]),
    ("engine: «nothing» in a Linear Light layer is coded as 127", "server/portrait.py",
     "        up = 128.0 + np.floor(np.maximum(t, 0.0) * 0.5 + r)", "        up = 127.0 + np.floor(np.maximum(t, 0.0) * 0.5 + r)", PY + ["engine"]),
    ("engine: an 8-bit Linear Light layer is rounded without the pattern of noise", "server/portrait.py",
     "        r = _NOISE[(ys + y0) % 256, (xs + x0) % 256]\n", "        r = np.full((ys.size, 3), 0.5, np.float32)\n", PY + ["engine"]),
    ("engine: with nobody chosen the bodies are retouched all the same", "server/portrait.py",
     '    if not any(person["done"] for person in people):\n', "    if False:\n", PY + ["engine"]),
    ("engine: a child gets whiter teeth", "server/portrait.py",
     '"eyes": 0.6, "teeth": 0.0},', '"eyes": 0.6, "teeth": 1.0},', PY + ["engine"]),
    ("server: web pages are let in", "server/server.py",
     "            if why:\n", "            if False:\n", PY + ["http"]),
    ("server: a slider out of range is passed on as it came", "server/server.py",
     "                    out[key] = min(100.0, max(0.0, float(given[key])))\n", "                    out[key] = float(given[key])\n", PY + ["http"]),
    ("server: a photo that came cut off is not noticed", "server/server.py",
     "    if got < count * dtype.itemsize:\n", "    if False:\n", PY + ["http"]),
    ("server: «stop» is refused", "server/server.py",
     "    _exit_soon(0)\n", "    pass\n", PY + ["http", "setup"]),
    ("server: who the user says a person is, is ignored", "server/server.py",
     '        live, kinds = head.get("live") is not False, clean_kinds(head.get("kinds"))\n',
     '        live, kinds = head.get("live") is not False, {}\n', PY + ["http"]),
    ("server: asked for one ordinary layer, it sends the layers of the sliders", "server/server.py",
     '        live, kinds = head.get("live") is not False, clean_kinds(head.get("kinds"))\n',
     '        live, kinds = True, clean_kinds(head.get("kinds"))\n', PY + ["http"]),
    ("setup: a batch file jumps to a label that is not there", "start_server.bat",
     "if \"%CPP_ST%\"==\"0\" goto :already_running", "if \"%CPP_ST%\"==\"0\" goto :already_runing", PY + ["setup"]),
    ("setup: the server of another program is asked to stop", "server/setup_env.py",
     "    if info.get(\"app\") != APP_NAME:\n        return False                                  # somebody else's program: not ours to stop\n",
     "", PY + ["setup"]),
    ("setup: the reason pip gave is not kept in install.log", "server/setup_env.py",
     "            keep_reason(rc, line)\n", "", PY + ["install"]),
    ("panel: sliders saved under older standard values are restored (the 20 and the 30 of 0.2.0 come back)", "uxp-plugin/main.js",
     '  if (saved.standard !== STANDARD_SET) return "older";\n', "", JS),
    ("panel: the standard values of the panel are those of 0.2.0", "uxp-plugin/main.js",
     "tone: 60, smooth: 0, shine: 0,", "tone: 40, smooth: 20, shine: 30,", JS),
    ("panel: its own layers stay on while the photo is read", "uxp-plugin/main.js",
     "  shown.forEach((l) => { l.visible = false; });\n", "", JS + ["second press"]),
    ("panel: the layers of the press before are not removed", "uxp-plugin/main.js",
     "  for (const item of old) await removeItem(item);\n", "", JS + ["second press"]),
    ("panel: every layer is put into the corner of the photo", "uxp-plugin/main.js",
     "    targetBounds: { left: layer.left, top: layer.top },\n", "    targetBounds: { left: 0, top: 0 },\n", JS + ["one person"]),
    ("panel: the layers of the sliders are made as ordinary layers (a grey patch over the face)", "uxp-plugin/main.js",
     '  const wantLight = layer.blend === "linearLight";\n', "  const wantLight = false;\n", JS + ["one person"]),
    ("panel: a layer Photoshop left in the ordinary mode is kept (grey over the face)", "uxp-plugin/main.js",
     "    if (!sameMode(made.blendMode, light)) {\n      await removeItem(made);\n      throw liveRefusedError();\n    }\n", "", JS + ["Linear Light"]),
    ("panel: a slider does not move its layer", "uxp-plugin/main.js",
     "        todo.forEach(([layer, value]) => { layer.opacity = value; });\n", "", JS + ["works at once"]),
    ("panel: a slider asks the server instead of moving its layer", "uxp-plugin/main.js",
     "    if (live.length > 0) res = await applyLive(live);\n", "    if (live.length > 0) { await runRetouch(); return; }\n", JS + ["works at once"]),
    ("panel: the chosen people are not sent", "uxp-plugin/main.js",
     "          jobId, params: currentParams(), only, kinds: saidKinds(doc.id), live: !liveRefused\n",
     "          jobId, params: currentParams(), only: null, kinds: saidKinds(doc.id), live: !liveRefused\n", JS + ["two people"]),
    ("panel: who the user says a person is, is not sent", "uxp-plugin/main.js",
     "          jobId, params: currentParams(), only, kinds: saidKinds(doc.id), live: !liveRefused\n",
     "          jobId, params: currentParams(), only, kinds: null, live: !liveRefused\n", JS + ["two people"]),
    ("panel: a new layer is left inside the group that was selected", "uxp-plugin/main.js",
     "    try { await made.move(topBefore, constants.ElementPlacement.PLACEBEFORE); } catch (_) {}\n", "", JS + ["inside a group"]),
    ("panel: the groups version 0.1.0 left are not taken for the plugin's own", "uxp-plugin/main.js",
     "  return text.length > OWN_MARK.length && text.slice(-OWN_MARK.length) === OWN_MARK;\n",
     "  return text === GROUP_NAME;\n", JS + ["0.1.0 left"]),
    ("panel: half an answer is laid over the photo", "uxp-plugin/main.js",
     "info.length !== need || base + info.offset + need > arrayBuf.byteLength", "false", JS + ["half an answer"]),
    ("panel: a server of another version is used as it is", "uxp-plugin/main.js",
     "  if (res.ok && res.info.version !== PLUGIN_VERSION) {\n    setStatus(`Працює сервер", "  if (false) {\n    setStatus(`Працює сервер", JS + ["something else answers"]),
    ("panel: the sliders are not saved", "uxp-plugin/main.js",
     "    await file.write(JSON.stringify(Object.assign({ standard: STANDARD_SET }, currentParams())));\n", "", JS + ["sliders"]),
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
            elif r.returncode < 0:
                # the checks did not end: something stopped them (out of memory, most likely). That is no verdict.
                print(f"KILLED   {name}  (the checks were stopped by signal {-r.returncode} - no verdict, run this one again)", flush=True)
                missed.append(name)
            else:
                print(f"MISSED   {name}  (exit code {r.returncode}; last line: {(out.strip().splitlines() or [''])[-1][:100]})", flush=True)
                missed.append(name)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{ran} defects planted, {len(missed)} missed")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
