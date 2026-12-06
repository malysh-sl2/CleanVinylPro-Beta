"""The local server of «Чистий Портрет Pro»: the panel in Photoshop sends it a frame, it answers with the layers.

    python server.py            in a window: everything it says is seen there
    python server.py --quiet    without a window (so the button of the panel starts it): what it would say goes to
                                server.log next to this file, and it stops by itself after IDLE_EXIT_SEC without work

It listens on 127.0.0.1 only. A frame lives in memory while it is being worked on and is written nowhere: not to
the disk, not to the log. The processor does all the work - no video card, no internet, no downloads.

Requests ([uint32 length of the header][header as JSON][pixels], the same packet the cleaning plugin uses):
    GET  /health              who answers and whether it is ready
    POST /retouch             a frame -> the layers: the mended spots and hairs, and one layer for every slider
    GET  /progress?job_id=    how far a /retouch has got
    POST /shutdown            stop
"""
import json
import os
import struct
import sys
import threading
import time
import traceback

APP_NAME = "cleanportraitpro"
APP_VERSION = "0.2.0"
APP_PORT = 18760
IDLE_EXIT_SEC = 30 * 60
SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
QUIET = "--quiet" in sys.argv[1:]


def _open_log():
    """Without a window there is nowhere to print: everything goes to server.log (started anew when it grows big)."""
    path = os.path.join(SERVER_DIR, "server.log")
    try:
        if os.path.exists(path) and os.path.getsize(path) > 2_000_000:
            os.replace(path, path + ".old")
        log = open(path, "a", encoding="utf-8", buffering=1)
    except OSError:
        return
    sys.stdout = sys.stderr = log
    print(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} Чистий Портрет Pro {APP_VERSION}: запуск без вікна ===", flush=True)


if QUIET:
    _open_log()

import numpy as np  # noqa: E402
from fastapi import FastAPI, Request  # noqa: E402
from fastapi.concurrency import run_in_threadpool  # noqa: E402
from fastapi.responses import JSONResponse, Response  # noqa: E402

import faces  # noqa: E402
import portrait  # noqa: E402
import whois  # noqa: E402

FINDER = None
FINDER_ERROR = ""
WHO = None                                   # says who a face is (a woman, a man, a child); the retouch works without
WORK_LOCK = threading.Lock()                 # one frame at a time: the second request waits for the first
PROGRESS: dict = {}
LAST_USED = [time.monotonic()]
BUSY = [0]

try:
    FINDER = faces.FaceFinder()
except Exception as exc:  # a model file is missing or OpenCV cannot read it
    FINDER_ERROR = f"{type(exc).__name__}: {exc}"
    print(f"[УВАГА] Моделі обличчя не завантажено: {FINDER_ERROR}", flush=True)
try:
    WHO = whois.WhoIs()
except Exception as exc:
    print(f"[УВАГА] Модель «хто на фото» не завантажено ({type(exc).__name__}: {exc}): усіх вважатиму жінками, "
          "тип людини можна вибрати в панелі.", flush=True)

# (No interactive documentation pages: the only caller is the plugin.)
app = FastAPI(title="Clean Portrait Pro local server", version=APP_VERSION, docs_url=None, redoc_url=None, openapi_url=None)

# ----------------------------------------------------------------------------------------------------------------
# Who may talk to this server. It listens on 127.0.0.1, so no other computer reaches it - but a browser lets every
# web page it shows send requests to http://127.0.0.1. A request that a browser sends for a web page is refused
# before anything else looks at it; it is told apart by what a page cannot forge or leave out ("Sec-Fetch-Site",
# an http(s) "Origin", a "Host" that is not this computer). The panel in Photoshop is not a web page and sends none
# of these. No "Access-Control-Allow-Origin" is ever sent: the panel does not need it (Retouch Studio has worked
# without it on the owner's PC since its 1.6.7), and without it a page cannot read an answer even if it got one.
# ----------------------------------------------------------------------------------------------------------------
LOCAL_HOSTS = ("127.0.0.1", "localhost", "[::1]")
REFUSED_TEXT = "Цей сервер відповідає лише плагіну «Чистий Портрет Pro» у Photoshop, а не вебсторінкам."


def web_page_caller(headers: dict) -> str:
    """'' for a caller that may be the plugin; otherwise what gives a web page away."""
    host = str(headers.get("host", "")).strip().lower()
    name = host if host.endswith("]") else host.rsplit(":", 1)[0] if ":" in host else host
    if name not in LOCAL_HOSTS:
        return f"Host «{host[:60]}»"
    site = str(headers.get("sec-fetch-site", "")).strip().lower()
    if site in ("cross-site", "same-site"):
        return f"Sec-Fetch-Site «{site}»"
    origin = str(headers.get("origin", "")).strip().lower()
    if origin.startswith("http://") or origin.startswith("https://"):
        return f"Origin «{origin[:60]}»"
    return ""


class LocalCallersOnly:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in (scope.get("headers") or [])}
            why = web_page_caller(headers)
            if why:
                print(f"[Захист] Відхилено запит вебсторінки ({why}): {scope.get('method')} {scope.get('path')}", flush=True)
                await JSONResponse(status_code=403, content={"ok": False, "error": REFUSED_TEXT})(scope, receive, send)
                return
        await self.inner(scope, receive, send)


app.add_middleware(LocalCallersOnly)

# ----------------------------------------------------------------------------------------------------------------
# The packet
# ----------------------------------------------------------------------------------------------------------------
MIN_SIDE, MAX_SIDE = 64, 65000


def bad_request(text: str, status: int = 400):
    return JSONResponse(status_code=status, content={"ok": False, "error": text})


def read_packet(raw: bytes):
    """[uint32 header length][header JSON][pixels] -> (header, pixels as an array that shares the memory of `raw`,
    None), or (None, None, the answer 400) when the packet cannot be a frame."""
    if len(raw) < 8:
        return None, None, bad_request("Порожній запит.")
    head_len = struct.unpack_from("<I", raw, 0)[0]
    if head_len <= 0 or 4 + head_len > len(raw):
        return None, None, bad_request("Пошкоджений запит: заголовок довший за самі дані.")
    try:
        head = json.loads(raw[4:4 + head_len].decode("utf-8"))
        w, h = int(head["width"]), int(head["height"])
        channels, depth = int(head.get("channels", 3)), int(head.get("bitDepth", 8))
    except Exception:
        return None, None, bad_request("Пошкоджений запит: у заголовку немає розмірів кадру.")
    if channels not in (3, 4) or depth not in (8, 16):
        return None, None, bad_request(f"Пошкоджений запит: {channels} каналів, {depth} біт (очікується RGB або RGBA, 8 або 16 біт).")
    if w > MAX_SIDE or h > MAX_SIDE or w < 1 or h < 1:
        return None, None, bad_request(f"Неможливий розмір кадру: {w}×{h} px.")
    if min(w, h) < MIN_SIDE:
        return None, None, bad_request(f"Фото надто мале ({w}×{h} px): для ретуші потрібно щонайменше {MIN_SIDE} px у кожен бік.")
    dtype = np.dtype(np.uint16 if depth == 16 else np.uint8)
    count = w * h * channels
    offset = 4 + head_len
    got = len(raw) - offset
    if got < count * dtype.itemsize:
        return None, None, bad_request(f"Фото дійшло до сервера не повністю: {got} байт із {count * dtype.itemsize}. Спробуйте ще раз.")
    if offset % dtype.itemsize == 0:
        img = np.frombuffer(raw, dtype=dtype, count=count, offset=offset)
    else:   # 16-bit numbers that start at an odd byte: copied so that the array is aligned
        img = np.frombuffer(raw[offset:offset + count * dtype.itemsize], dtype=dtype)
    return head, img.reshape(h, w, channels), None


def packet_response(head: dict, arrays=()) -> Response:
    data = json.dumps(head, ensure_ascii=False).encode("utf-8")
    parts = [struct.pack("<I", len(data)), data]
    parts += [np.ascontiguousarray(a).data for a in arrays]
    return Response(content=b"".join(parts), media_type="application/octet-stream")


def clean_params(given) -> dict:
    """Only the sliders this version knows, each as a number 0..100. Anything else in the request is ignored."""
    out = {}
    if isinstance(given, dict):
        for key in portrait.DEFAULTS:
            if key in given:
                try:
                    out[key] = min(100.0, max(0.0, float(given[key])))
                except (TypeError, ValueError):
                    pass
    return out


def clean_only(given):
    """The people to retouch: None (everybody) or a list of numbers from 1."""
    if given is None:
        return None
    if not isinstance(given, (list, tuple)):
        return None
    out = []
    for v in given:
        try:
            n = int(v)
        except (TypeError, ValueError):
            continue
        if 1 <= n <= 200 and n not in out:
            out.append(n)
    return out


def clean_kinds(given) -> dict:
    """What the user has said about who is who: {number of the person: "woman" | "man" | "child"}."""
    out = {}
    if isinstance(given, dict):
        for key, kind in given.items():
            try:
                n = int(key)
            except (TypeError, ValueError):
                continue
            if 1 <= n <= 200 and kind in portrait.KINDS:
                out[n] = kind
    return out


def set_progress(job_id, pct: int, stage: str, done: bool = False):
    if not job_id:
        return
    PROGRESS[str(job_id)[:64]] = {"pct": int(pct), "stage": stage, "done": bool(done), "at": time.monotonic()}
    if len(PROGRESS) > 50:                       # (old jobs: forgotten)
        for key in sorted(PROGRESS, key=lambda k: PROGRESS[k]["at"])[:-20]:
            PROGRESS.pop(key, None)


# ----------------------------------------------------------------------------------------------------------------
# The requests
# ----------------------------------------------------------------------------------------------------------------
@app.get("/health")
def health():
    import cv2
    return {
        "ok": FINDER is not None,
        "app": APP_NAME,
        "version": APP_VERSION,
        "error": FINDER_ERROR,
        "busy": BUSY[0] > 0,
        "defaults": portrait.DEFAULTS,
        "live": list(portrait.LIVE_KEYS),
        "who": WHO is not None,
        "opencv": cv2.__version__,
        "numpy": np.__version__,
        "python": sys.version.split()[0],
        "cores": os.cpu_count(),
        "install_dir": os.path.dirname(SERVER_DIR),
        "quiet": QUIET,
    }


@app.get("/progress")
def progress(job_id: str = ""):
    p = PROGRESS.get(str(job_id)[:64])
    if not p:
        return {"ok": True, "pct": 0, "stage": "", "done": False}
    return {"ok": True, "pct": p["pct"], "stage": p["stage"], "done": p["done"]}


def _work(img, params, only, job_id, live, kinds):
    with WORK_LOCK:
        t0 = time.monotonic()
        people, layers = portrait.retouch_frame(img, FINDER, params, only, live=live, kinds=kinds, who=WHO,
                                                progress=lambda pct, text: set_progress(job_id, pct, text))
        return people, layers, time.monotonic() - t0


@app.post("/retouch")
async def retouch(request: Request):
    """Header: width, height, channels (3 or 4), bitDepth (8 or 16), params {slider: 0..100}, only [numbers of the
    people] or null, kinds {number: "woman" | "man" | "child"} for the people the user has named, live (true unless
    said otherwise), jobId. Answer: a packet whose header names the people found (with who each is and how near)
    and the layers, bottom first - each with its kind, its blend mode ("normal" or "linearLight"), its opacity,
    its place in the document and where its RGBA pixels lie in the block that follows the header. With live the
    layers of the sliders hold their corrections at full strength and the opacity is the slider's value: the panel
    moves a slider by changing that opacity. Without live there is one ordinary layer with everything in it."""
    if FINDER is None:
        return bad_request("Сервер не може працювати: " + (FINDER_ERROR or "моделі обличчя не завантажено") +
                           ". Запустіть install_windows.bat ще раз.", 503)
    job_id = None
    BUSY[0] += 1
    LAST_USED[0] = time.monotonic()
    try:
        raw = await request.body()
        head, img, refused = read_packet(raw)
        if refused is not None:
            return refused
        job_id = head.get("jobId") or None
        params, only = clean_params(head.get("params")), clean_only(head.get("only"))
        live, kinds = head.get("live") is not False, clean_kinds(head.get("kinds"))
        set_progress(job_id, 3, "Фото отримано...")
        people, layers, seconds = await run_in_threadpool(_work, img, params, only, job_id, live, kinds)
        offset = 0
        listed = []
        for layer in layers:
            nbytes = int(layer["rgba"].nbytes)
            listed.append({k: layer[k] for k in ("kind", "blend", "opacity", "left", "top", "width", "height")} |
                          {"offset": offset, "length": nbytes})
            offset += nbytes
        set_progress(job_id, 99, "Передаю шари у Photoshop...", done=True)
        h, w = img.shape[:2]
        done = [p["n"] for p in people if p["done"]]
        print(f"[retouch] {w}×{h}, {img.dtype}: облич {len(people)}, зроблено {done}, шарів {len(layers)} "
              f"({offset / 1e6:.0f} МБ), {seconds:.2f} с", flush=True)
        return packet_response({"ok": True, "width": w, "height": h, "bitDepth": 16 if img.dtype == np.uint16 else 8,
                                "people": people, "layers": listed, "seconds": round(seconds, 2), "live": live,
                                "params": dict(portrait.DEFAULTS) | params, "version": APP_VERSION},
                               [layer["rgba"] for layer in layers])
    except Exception as exc:
        traceback.print_exc()
        set_progress(job_id, 0, f"Помилка: {exc}", done=True)
        return bad_request(f"Помилка сервера: {type(exc).__name__}: {exc}", 500)
    finally:
        BUSY[0] -= 1
        LAST_USED[0] = time.monotonic()


def _exit_soon(code: int = 0):
    def bye():
        time.sleep(0.3)
        os._exit(code)
    threading.Thread(target=bye, daemon=True).start()


@app.post("/shutdown")
async def shutdown():
    print("[shutdown] Зупинка на прохання панелі.", flush=True)
    _exit_soon(0)
    return {"ok": True}


def _idle_watch(limit: float = IDLE_EXIT_SEC, period: float = 30.0):
    """A server started without a window is seen by nobody: it leaves by itself when nobody has needed it for a
    while. The panel starts it again when the button is pressed."""
    while True:
        time.sleep(period)
        if BUSY[0] == 0 and time.monotonic() - LAST_USED[0] > limit:
            print(f"[idle] {limit / 60:.0f} хв без роботи: сервер зупиняється.", flush=True)
            os._exit(0)


if __name__ == "__main__":
    import uvicorn

    # (tests/portrait_checks.py runs the server on another port and with a short idle time; nothing else sets these)
    port = int(os.environ.get("CLEAN_PORTRAIT_TEST_PORT") or APP_PORT)
    idle = os.environ.get("CLEAN_PORTRAIT_TEST_IDLE")

    # Is the port free? Said here in plain words - otherwise the reason is buried in a traceback.
    import socket
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if sys.platform != "win32":      # (elsewhere a port stays "taken" for a minute after its server has left)
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        probe.bind(("127.0.0.1", port))
    except OSError:
        print(f"[ПОМИЛКА] Порт {port} зайнятий: або сервер «Чистий Портрет Pro» вже працює, або цей порт узяла "
              "інша програма. Закрийте її (або перезавантажте комп'ютер) і запустіть ще раз.", flush=True)
        sys.exit(1)
    finally:
        probe.close()

    if QUIET:
        watch = (float(idle), float(idle) / 4.0) if idle else (IDLE_EXIT_SEC, 30.0)
        threading.Thread(target=_idle_watch, args=watch, daemon=True).start()
    else:
        print(f"Чистий Портрет Pro {APP_VERSION}: сервер працює на http://127.0.0.1:{port}", flush=True)
        print("Це вікно можна згорнути, але не закривайте його, поки працюєте у Photoshop.", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", access_log=False)
