#!/usr/bin/env python3
"""
Builds what the owner downloads of «Чистий Портрет Pro» (the folder CleanPortraitPro):

    CleanPortraitPro/CleanPortraitPro.ccx   the panel for Photoshop - a zip of CleanPortraitPro/uxp-plugin
    CleanPortraitPro.zip                    the ONE file to download: unpacks into the folder CleanPortraitPro

    python tools/build_portrait.py            rebuild what is out of date
    python tools/build_portrait.py --check    only report (exit code 1 when something is wrong)

It also keeps three things true, and --check reports them:
  - the Windows text files of the folder (*.bat, *.txt) have CRLF line endings - cmd.exe can lose a label in a
    batch file that has LF only;
  - the version is the same wherever it is written (server.py, manifest.json - three places, main.js);
  - the port is the same in server.py, manifest.json, main.js and the batch files.

The cleaning program (CleanVinylPro2) has its own tools/build_ccx.py and tools/build_zip.py; nothing here touches it.
"""
import hashlib
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = "CleanPortraitPro"
BASE = os.path.join(ROOT, FOLDER)
PLUGIN_DIR = os.path.join(BASE, "uxp-plugin")
CCX_PATH = os.path.join(BASE, FOLDER + ".ccx")
ZIP_PATH = os.path.join(ROOT, FOLDER + ".zip")
TOP_ORDER = ["index.html", "main.js", "manifest.json", "styles.css"]
SKIP_DIRS = {".venv", "venv", "__pycache__", "node_modules"}
SKIP_FILES = {"launch_server_quiet.vbs", "python_path.txt"}           # written on the owner's PC
SKIP_ENDINGS = (".pyc", ".pyo", ".log", ".old", ".tmp", ".part")
CRLF_ENDINGS = (".bat", ".cmd", ".txt")
STAMP = (2026, 1, 1, 0, 0, 0)       # every entry carries this date: the same files give the same archive


def read(path, mode="rb"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ------------------------------------------------------------------------------------------------ the .ccx
def plugin_files():
    found = []
    for base, dirs, files in os.walk(PLUGIN_DIR):
        dirs.sort()
        for name in sorted(files):
            found.append(os.path.relpath(os.path.join(base, name), PLUGIN_DIR).replace(os.sep, "/"))
    top = [f for f in TOP_ORDER if f in found]
    return top + sorted(f for f in found if f not in top)


def archive_hashes(path):
    if not os.path.exists(path):
        return {}
    with zipfile.ZipFile(path) as z:
        return {i.filename: sha(z.read(i)) for i in z.infolist() if not i.is_dir()}


def ccx_differences():
    a = archive_hashes(CCX_PATH)
    b = {rel: sha(read(os.path.join(PLUGIN_DIR, rel))) for rel in plugin_files()}
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def write_archive(path, entries):
    """entries: [(name inside the archive, file on disk)]."""
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, src in entries:
            info = zipfile.ZipInfo(name, date_time=STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, read(src), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------ the .zip
def folder_files():
    """Paths relative to the repository root, '/' separated: 'CleanPortraitPro/...'."""
    found = []
    for base, dirs, files in os.walk(BASE):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if name in SKIP_FILES or name.endswith(SKIP_ENDINGS):
                continue
            found.append(os.path.relpath(os.path.join(base, name), ROOT).replace(os.sep, "/"))
    return found


def needs_crlf(rel: str) -> bool:
    return rel.count("/") == 1 and rel.lower().endswith(CRLF_ENDINGS)


def with_crlf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n").replace(b"\n", b"\r\n")


def wrong_line_endings():
    return [rel for rel in folder_files() if needs_crlf(rel) and read(os.path.join(ROOT, rel)) != with_crlf(read(os.path.join(ROOT, rel)))]


def zip_differences():
    a = archive_hashes(ZIP_PATH)
    b = {rel: sha(read(os.path.join(ROOT, rel))) for rel in folder_files()}
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


# ------------------------------------------------------------------------------------------------ one version, one port
def facts():
    """What is written where. Returns (problems, version, port)."""
    problems = []
    server = read(os.path.join(BASE, "server", "server.py"), "r")
    version = re.search(r'^APP_VERSION = "([^"]+)"', server, re.M).group(1)
    port = re.search(r"^APP_PORT = (\d+)", server, re.M).group(1)
    manifest = json.loads(read(os.path.join(PLUGIN_DIR, "manifest.json"), "r"))
    main_js = read(os.path.join(PLUGIN_DIR, "main.js"), "r")
    seen = {
        "manifest.json version": manifest.get("version"),
        "manifest.json name": (manifest.get("name") or "").rsplit(" ", 1)[-1],
        "manifest.json panel label": (manifest["entrypoints"][0]["label"]["default"]).rsplit(" ", 1)[-1],
        "main.js PLUGIN_VERSION": (re.search(r'^const PLUGIN_VERSION = "([^"]+)";', main_js, re.M) or [None, None])[1],
    }
    for where, got in seen.items():
        if got != version:
            problems.append(f"version: server.py says {version}, {where} says {got}")
    domains = manifest["requiredPermissions"]["network"]["domains"]
    if sorted(domains) != sorted([f"http://127.0.0.1:{port}", f"http://localhost:{port}"]):
        problems.append(f"port: server.py says {port}, manifest.json allows {domains}")
    urls = re.search(r"^const CANDIDATE_URLS = \[(.*)\];", main_js, re.M).group(1)
    if urls.count(f":{port}\"") != 2:
        problems.append(f"port: server.py says {port}, main.js asks {urls}")
    scheme = manifest["requiredPermissions"]["launchProcess"]["schemes"]
    setup = read(os.path.join(BASE, "server", "setup_env.py"), "r")
    setup_scheme = re.search(r'^URL_SCHEME = "([^"]+)"', setup, re.M).group(1)
    launch = re.search(r'^const LAUNCH_URL = "([a-z]+)://', main_js, re.M).group(1)
    if scheme != [setup_scheme] or launch != setup_scheme:
        problems.append(f"start address: setup_env.py registers {setup_scheme}://, manifest.json allows {scheme}, main.js opens {launch}://")
    for name in ("start_server.bat",):
        text = read(os.path.join(BASE, name), "r")
        for found in set(re.findall(r"\b(1[0-9]{4})\b", text)):
            if found != port:
                problems.append(f"port: server.py says {port}, {name} names {found}")
    for rel in ("index.html", "main.js", "styles.css", "manifest.json"):
        if not os.path.isfile(os.path.join(PLUGIN_DIR, rel)):
            problems.append(f"missing: uxp-plugin/{rel}")
    for icon in re.findall(r'"path": "([^"]+)"', read(os.path.join(PLUGIN_DIR, "manifest.json"), "r")):
        if not os.path.isfile(os.path.join(PLUGIN_DIR, icon)):
            problems.append(f"missing icon: uxp-plugin/{icon}")
    return problems, version, port


def main() -> int:
    check = "--check" in sys.argv
    problems, version, port = facts()
    if check:
        bad_eol = wrong_line_endings()
        ccx, zp = ccx_differences(), zip_differences()
        for p in problems:
            print("WRONG", p)
        if bad_eol:
            print("NO CRLF in:", ", ".join(bad_eol))
        if ccx:
            print(f"{FOLDER}.ccx is OUT OF DATE:", ", ".join(ccx))
        if zp:
            print(f"{FOLDER}.zip is OUT OF DATE:", ", ".join(zp))
        if problems or bad_eol or ccx or zp:
            return 1
        print(f"{FOLDER} {version} (port {port}): the .ccx matches uxp-plugin ({len(plugin_files())} files), the .zip matches "
              f"the folder ({len(folder_files())} files, {os.path.getsize(ZIP_PATH)} bytes), Windows text files have CRLF")
        return 0

    if problems:
        for p in problems:
            print("WRONG", p)
        return 1
    for rel in wrong_line_endings():
        path = os.path.join(ROOT, rel)
        data = with_crlf(read(path))
        with open(path, "wb") as f:
            f.write(data)
        print("CRLF line endings restored:", rel)
    if ccx_differences():
        write_archive(CCX_PATH, [(rel, os.path.join(PLUGIN_DIR, rel)) for rel in plugin_files()])
        print(f"{FOLDER}.ccx rebuilt ({len(plugin_files())} files, {os.path.getsize(CCX_PATH)} bytes)")
    if zip_differences():
        write_archive(ZIP_PATH, [(rel, os.path.join(ROOT, rel)) for rel in folder_files()])
        print(f"{FOLDER}.zip rebuilt ({len(folder_files())} files, {os.path.getsize(ZIP_PATH)} bytes)")
    left = ccx_differences() + zip_differences() + wrong_line_endings()
    if left:
        print("ERROR: still differs:", left)
        return 1
    print(f"{FOLDER} {version}: up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
