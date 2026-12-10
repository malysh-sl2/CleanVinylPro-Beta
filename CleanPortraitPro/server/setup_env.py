"""Sets «Чистий Портрет Pro» up on this PC. install_windows.bat calls it with the Python it has found.

    python setup_env.py install    the environment server\\.venv, the libraries, a self-test on a real face, the start
                                   of the server from the panel in Photoshop
    python setup_env.py status     exit code 0 - the server of this version answers; 1 - nothing answers (a server of
                                   another version of this program was asked to stop first); 3 - the port is taken
                                   by some other program
    python setup_env.py stop       asks the running server to stop

Only the standard library is used here: this file runs before any library is installed.
What is printed during `install` is also written to server\\install.log; when the libraries cannot be installed,
the reason pip gave is copied there too (the full record of a failed pip stays in server\\pip.log).
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SERVER_DIR)
ENV_DIR = os.path.join(SERVER_DIR, ".venv")
IS_WIN = sys.platform == "win32"
ENV_PYTHON = os.path.join(ENV_DIR, "Scripts", "python.exe") if IS_WIN else os.path.join(ENV_DIR, "bin", "python")
REQUIREMENTS = os.path.join(SERVER_DIR, "requirements.txt")
LOG_PATH = os.path.join(SERVER_DIR, "install.log")
PIP_LOG = os.path.join(SERVER_DIR, "pip.log")
APP_NAME = "cleanportraitpro"
URL_SCHEME = "cleanportrait"
VBS_NAME = "launch_server_quiet.vbs"
MIN_PYTHON = (3, 10)
MIN_OPENCV = (4, 10)

_log = None


def say(text: str = "", show: bool = True) -> None:
    """On the screen and into install.log; with show=False into the log only."""
    if show:
        print(text, flush=True)
    if _log:
        try:
            with open(_log, "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            pass


def server_facts():
    """(version, port) as server.py names them - read from the file, so that the two never disagree."""
    with open(os.path.join(SERVER_DIR, "server.py"), encoding="utf-8") as f:
        text = f.read()
    version = re.search(r'^APP_VERSION = "([^"]+)"', text, re.M).group(1)
    port = int(re.search(r"^APP_PORT = (\d+)", text, re.M).group(1))
    # (tests/portrait_checks.py runs the server on another port; nothing else sets this)
    return version, int(os.environ.get("CLEAN_PORTRAIT_TEST_PORT") or port)


def child_env() -> dict:
    """For the Pythons started from here: nothing that could point them at another installation."""
    env = os.environ.copy()
    for name in ("PYTHONHOME", "PYTHONPATH", "__PYVENV_LAUNCHER__", "VIRTUAL_ENV", "PYTHONSTARTUP"):
        env.pop(name, None)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run(cmd, capture=False, timeout=None):
    """(exit code, text). A command that cannot even start gives 9001."""
    try:
        if capture:
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, env=child_env())
            return p.returncode, p.stdout.decode("utf-8", errors="replace")
        return subprocess.run(cmd, timeout=timeout, env=child_env()).returncode, ""
    except (OSError, subprocess.SubprocessError) as exc:
        return 9001, str(exc)


# ----------------------------------------------------------------------------------------------------------------
# The running server
# ----------------------------------------------------------------------------------------------------------------
def _ask(path: str, post: bool = False, timeout: float = 2.0):
    """The answer of the local server as a dict; None when nothing answers; {} when something else answers."""
    _, port = server_facts()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # never through a proxy
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=b"" if post else None,
                                 method="POST" if post else "GET")
    try:
        with opener.open(req, timeout=timeout) as r:
            body = r.read()
    except urllib.error.HTTPError:
        return {}
    except Exception:
        return None
    try:
        data = json.loads(body.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def port_taken() -> bool:
    import socket
    _, port = server_facts()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if not IS_WIN:                   # (elsewhere a port stays "taken" for a minute after its server has left)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("127.0.0.1", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


def stop_server(wait: float = 6.0) -> bool:
    """True when no server of this program is left running."""
    info = _ask("/health")
    if info is None:
        return True
    if info.get("app") != APP_NAME:
        return False                                  # somebody else's program: not ours to stop
    _ask("/shutdown", post=True)
    t0 = time.monotonic()
    while time.monotonic() - t0 < wait:
        time.sleep(0.3)
        if _ask("/health", timeout=1.0) is None:
            return True
    return False


def cmd_status() -> int:
    version, port = server_facts()
    info = _ask("/health")
    if info is not None and info.get("app") == APP_NAME:
        if info.get("version") == version and info.get("ok"):
            return 0
        stop_server()                                 # an older version, or one that cannot work: make room
    time.sleep(0.2)
    return 3 if port_taken() else 1


def cmd_stop() -> int:
    info = _ask("/health")
    if info is None:
        say("Сервер «Чистий Портрет Pro» зараз не працює.")
        return 0
    if stop_server():
        say("[OK] Сервер «Чистий Портрет Pro» зупинено.")
        return 0
    say("[ПОМИЛКА] Зупинити сервер не вдалося. Закрийте його вікно або перезавантажте комп'ютер.")
    return 1


# ----------------------------------------------------------------------------------------------------------------
# install
# ----------------------------------------------------------------------------------------------------------------
CHECK_CODE = (
    "import sys, numpy, cv2, fastapi, uvicorn\n"
    "v = tuple(int(x) for x in cv2.__version__.split('.')[:2])\n"
    "ok = v >= %r and hasattr(cv2, 'FaceDetectorYN') and hasattr(cv2.dnn, 'readNetFromONNX')\n"
    "print('numpy', numpy.__version__, '| OpenCV', cv2.__version__, '| FastAPI', fastapi.__version__)\n"
    "sys.exit(0 if ok else 1)\n" % (MIN_OPENCV,)
)


def env_runs() -> bool:
    return os.path.isfile(ENV_PYTHON) and run([ENV_PYTHON, "-c", "import sys"], capture=True, timeout=120)[0] == 0


def env_python_version():
    rc, out = run([ENV_PYTHON, "-c", "import sys; print(sys.version_info[0], sys.version_info[1])"], capture=True, timeout=120)
    try:
        a, b = out.split()[:2]
        return int(a), int(b)
    except Exception:
        return None


def libraries_ready():
    rc, out = run([ENV_PYTHON, "-c", CHECK_CODE], capture=True, timeout=300)
    return rc == 0, out.strip().splitlines()[-1] if out.strip() else ""


def keep_reason(rc: int, line: str) -> None:
    """Into install.log only: why the libraries are not there. pip has said it on the screen, but the window gets
    closed and the lines scroll away, while the log is the file the owner is asked to send."""
    say(f"pip: код завершення {rc}", show=False)
    if line:
        say(f"перевірка бібліотек: {line}", show=False)
    try:
        with open(PIP_LOG, encoding="utf-8", errors="replace") as f:
            rows = f.read().splitlines()
    except OSError:
        say("(файлу server\\pip.log немає: pip не запустився або не зміг його створити)", show=False)
        return
    said = [r for r in rows if "ERROR" in r or "WARNING" in r]
    say("--- із server\\pip.log: рядки з помилками, далі останні 40 рядків ---", show=False)
    for r in said[-20:] + ["..."] + rows[-40:]:
        say("    " + r[:400], show=False)


def quiet_vbs(root_dir: str, start_bat: str) -> str:
    """The little script Windows runs for cleanportrait:// - the address the button of the panel opens. It starts
    start_server.bat --quiet with NO window. (The same construction as the cleaning plugin's, which has been
    starting its server this way on the owner's PC.)"""
    def esc(s: str) -> str:
        return s.replace('"', '""')

    return (
        'Set WshShell = CreateObject("WScript.Shell")\r\n'
        f'WshShell.CurrentDirectory = "{esc(root_dir)}"\r\n'
        f'WshShell.Run "cmd.exe /c """"{esc(start_bat)}"" --quiet""", 0, False\r\n'
    )


def register_launcher() -> bool:
    start_bat = os.path.join(ROOT_DIR, "start_server.bat")
    vbs_path = os.path.join(SERVER_DIR, VBS_NAME)
    with open(vbs_path, "w", encoding="utf-16", newline="") as f:
        f.write(quiet_vbs(ROOT_DIR, start_bat))
    if not IS_WIN:
        say(f"    (не Windows: створено лише {vbs_path})")
        return True
    import winreg
    command = f'wscript.exe "{vbs_path}"'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{URL_SCHEME}") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "URL:Clean Portrait Pro Server")
        winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{URL_SCHEME}\shell\open\command") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, command)
    return True


def cmd_install() -> int:
    version, port = server_facts()
    say("==============================================================")
    say(f"  Чистий Портрет Pro {version} - встановлення")
    say("==============================================================")
    if sys.version_info[:2] < MIN_PYTHON or sys.maxsize <= 2 ** 32:
        say(f"[ПОМИЛКА] Потрібен 64-бітний Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} або новіший, а цей - {sys.version.split()[0]}.")
        return 1
    say(f"Python: {sys.executable}  ({sys.version.split()[0]})")
    say(f"Папка програми: {ROOT_DIR}")

    for name in ("face_detection_yunet_2023mar.onnx", "face_landmark_468.onnx", "age_gender_model-shard1",
                 "age_gender_model-weights_manifest.json"):
        if not os.path.isfile(os.path.join(SERVER_DIR, "models", name)):
            say(f"[ПОМИЛКА] Немає файлу server\\models\\{name}. Розпакуйте архів програми ще раз - повністю.")
            return 1

    say("")
    say("[1/4] Зупиняємо сервер, якщо він працює...")
    if not stop_server():
        say("      Порт %d відповідає, але це не «Чистий Портрет Pro». Встановлення триває; якщо сервер потім" % port)
        say("      не запуститься - закрийте програму, яка займає цей порт.")

    say("[2/4] Середовище Python (server\\.venv)...")
    if env_runs() and env_python_version() == tuple(sys.version_info[:2]):
        say("      уже є і працює.")
    else:
        say("      створюємо...")
        rc, out = run([sys.executable, "-m", "venv", "--clear", ENV_DIR], capture=True, timeout=900)
        if rc != 0 or not env_runs():
            say("      " + "\n      ".join(out.strip().splitlines()[-6:]))
            say("[ПОМИЛКА] Не вдалося створити середовище Python. Якщо Python встановлено з Microsoft Store -")
            say("          встановіть його з https://www.python.org/downloads/ (версія 3.12) і запустіть ще раз.")
            return 1

    say("[3/4] Бібліотеки (NumPy, OpenCV, FastAPI)...")
    ready, line = libraries_ready()
    if ready:
        say(f"      уже встановлено: {line}")
    else:
        say("      завантажуємо з інтернету, близько 60 МБ, один раз...")
        try:
            os.remove(PIP_LOG)                        # (pip adds to this file; only the last attempt is of use)
        except OSError:
            pass
        rc, _ = run([ENV_PYTHON, "-m", "pip", "install", "-r", REQUIREMENTS, "--disable-pip-version-check",
                     "--log", PIP_LOG])
        ready, line = libraries_ready()
        if rc != 0 or not ready:
            keep_reason(rc, line)
            if rc == 0 and line:
                say(f"      {line}")                  # installed, yet they do not load: the reason Python gives
            say("[ПОМИЛКА] Бібліотеки не встановилися. Перевірте інтернет і запустіть install_windows.bat ще раз.")
            say("          Якщо помилка повторюється - надішліть файл server\\install.log.")
            return 1
        try:
            os.remove(PIP_LOG)                        # (megabytes of pip's notes; of use only when it failed)
        except OSError:
            pass
        say(f"      встановлено: {line}")

    say("[4/4] Самоперевірка: шукаємо обличчя на пробному фото і ретушуємо його...")
    rc, out = run([ENV_PYTHON, os.path.join(SERVER_DIR, "selftest.py")], capture=True, timeout=600)
    for row in out.strip().splitlines()[-8:]:
        say("      " + row)
    if rc != 0:
        say("[ПОМИЛКА] Самоперевірка не пройшла: ретуш на цьому комп'ютері не працює. Надішліть файл server\\install.log.")
        return 1

    try:
        register_launcher()
        say("[OK] Сервер можна запускати прямо з панелі у Photoshop (без вікна).")
    except Exception as exc:
        say(f"[УВАГА] Запуск із панелі Photoshop налаштувати не вдалося ({exc}).")
        say("        Сервер запускається файлом start_server.bat - двічі клацніть його перед роботою.")
    say("")
    say("Бібліотеки й моделі на місці, ретуш працює.")
    return 0


def main(argv=None) -> int:
    global _log
    argv = list(sys.argv[1:] if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    command = argv[0] if argv else "install"
    if command == "install":
        _log = LOG_PATH
        try:
            if os.path.getsize(_log) > 512 * 1024:
                os.remove(_log)
        except OSError:
            pass
        say("")
        say(f"===== {time.strftime('%Y-%m-%d %H:%M:%S')}  setup_env.py install =====")
        try:
            return cmd_install()
        except Exception as exc:
            say(f"[ПОМИЛКА] {type(exc).__name__}: {exc}")
            return 1
    if command == "status":
        return cmd_status()
    if command == "stop":
        return cmd_stop()
    say(f"Невідома команда: {command}  (install | status | stop)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
