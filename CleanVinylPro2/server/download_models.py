import hashlib
import os
import shutil
import sys
import urllib.request

import cvpaths

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Where the models are downloaded from. The addresses on Hugging Face name one exact state of the repository (the
# long number after /resolve/), not "main": what lies there cannot be replaced later by whoever owns the account.
MODELS = [
    {
        "filename": "bria-rmbg-2.0.onnx",
        "min_mb": 500,
        "urls": [
            "https://github.com/danielgatis/rembg/releases/download/v0.0.0/bria-rmbg-2.0.onnx",
        ],
        "fallback_filename": "rmbg14.onnx",
        "fallback_urls": [
            "https://huggingface.co/briaai/RMBG-1.4/resolve/da1d078376e6691105a5530a374a010627fc60b5/onnx/model.onnx",
        ],
    },
    {
        "filename": "lama_fp32.onnx",
        "min_mb": 180,
        "urls": [
            "https://huggingface.co/Carve/LaMa-ONNX/resolve/c3c0c9e468934d62e79c329e35d82dd09ff8c444/lama_fp32.onnx",
            "https://huggingface.co/edgetools/lama/resolve/d3f22ee032d32d9a68ac06dd3da40aba1f831f1d/lama_fp32.onnx",
            "https://huggingface.co/Gaurox/frameshift-models/resolve/b4f8fa610edff25e059959fb478bd3879e26f7a7/lama-onnx/lama_fp32.onnx",
        ],
        "fallback_filename": "lama.onnx",
        "fallback_urls": [
            "https://huggingface.co/opencv/inpainting_lama/resolve/aee6d22f0a13e5e35af1c9a1c3afd62841fc6f3f/inpainting_lama_2025jan.onnx",
        ],
    },
]

# What a whole, unaltered DOWNLOAD of each file is: its exact size and its SHA-256. Read on 2026-11-29 from the file
# listings of the publishers (https://huggingface.co/api/models/<repository>/tree/main: "size" and "lfs.oid", which
# is the SHA-256 of the file; the three addresses of lama_fp32.onnx hold the same file). For bria-rmbg-2.0.onnx only
# the size is known: its publisher's listing hides the checksum, and GitHub gives none for that old upload.
# A file that comes from the internet and does not match is not taken (download_file). A model that already lies
# on the disk is never judged by this table - only by its smallest size (cvpaths.model_ok), as before: nothing the
# owner already has is refused or downloaded again.
KNOWN_FILES = {
    "bria-rmbg-2.0.onnx": {"size": 1024331469, "sha256": ""},
    "rmbg14.onnx": {"size": 176153355, "sha256": "8cafcf770b06757c4eaced21b1a88e57fd2b66de01b8045f35f01535ba742e0f"},
    "lama_fp32.onnx": {"size": 208044816, "sha256": "1faef5301d78db7dda502fe59966957ec4b79dd64e16f03ed96913c7a4eb68d6"},
    "lama.onnx": {"size": 92591623, "sha256": "7df918ac3921d3daf0aae1d219776cf0dc4e4935f035af81841b40adcf74fdf2"},
}


def download_problem(name: str, got: int, promised: int, sha256: str, head: bytes) -> str:
    """
    Why what was just downloaded under `name` is not the model, or '' when it is. Until 4.20.0 whatever the
    connection brought was renamed into the model: a download cut off by a blink of the Wi-Fi, the error page of a
    router or of the provider, a file somebody put in place of the real one.
      got / promised - bytes received, and bytes the server said it would send (0 = it did not say);
      sha256 - of what was received;  head - its first bytes.
    """
    mb = 1024 * 1024
    if promised > 0 and got != promised:
        return f"з'єднання обірвалося: отримано {got / mb:.1f} із {promised / mb:.1f} МБ"
    if head and all(b in (9, 10, 13) or 32 <= b <= 126 for b in head):   # (a model is binary from its first bytes)
        return "замість моделі прийшла текстова сторінка (схоже, відповів не той сервер)"
    least = cvpaths.MODEL_MIN_MB.get(name, 0) * mb
    if got < least:
        return f"файл замалий: {got / mb:.1f} МБ, а ціла модель - щонайменше {least // mb} МБ"
    known = KNOWN_FILES.get(name) or {}
    if known.get("size") and got != known["size"]:
        return f"розмір файлу {got} байтів, а має бути {known['size']}"
    if known.get("sha256") and sha256 != known["sha256"]:
        return "контрольна сума файлу не та, що у його видавця (файл підмінено або пошкоджено дорогою)"
    return ""


def download_file(url: str, dest_path: str) -> bool:
    """Downloads into `dest_path`. The file appears there only when it is whole and is the model (download_problem)."""
    tmp_path = dest_path + ".part"
    name = os.path.basename(dest_path)
    print(f"[Завантаження] {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "CleanVinylPro/1.0"})
    try:
        digest = hashlib.sha256()
        head = b""
        with urllib.request.urlopen(req, timeout=60) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            last_pct = -1
            with open(tmp_path, "wb") as out:
                while True:
                    chunk = resp.read(1024 * 512)
                    if not chunk:
                        break
                    out.write(chunk)
                    digest.update(chunk)
                    if len(head) < 64:
                        head += chunk[:64 - len(head)]
                    done += len(chunk)
                    if total > 0:
                        pct = int(done * 100 / total)
                        if pct != last_pct and (pct % 5 == 0 or pct == 100):
                            mb_done = done / (1024 * 1024)
                            mb_tot = total / (1024 * 1024)
                            print(f"  Прогрес: {pct:3d}% ({mb_done:.1f} / {mb_tot:.1f} MB)", flush=True)
                            last_pct = pct
        problem = download_problem(name, done, total, digest.hexdigest(), head)
        if problem:
            print(f"  [Файл не взято] {problem}.")
            os.remove(tmp_path)
            return False
        os.replace(tmp_path, dest_path)
        print(f"  [OK] {name}: {done} байтів, SHA-256 {digest.hexdigest()}")
        return True
    except Exception as exc:
        print(f"  [Помилка завантаження] {exc}")
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        return False


def download_model(name: str, dest_path: str) -> bool:
    """The model `name` (a main one or a stand-in) from the first of its addresses that gives the whole file."""
    for m in MODELS:
        urls = m["urls"] if m["filename"] == name else m["fallback_urls"] if m["fallback_filename"] == name else None
        if urls:
            return any(download_file(u, dest_path) for u in urls)
    return False


def _wanted(lite_mode: bool) -> list:
    """(file name, download addresses, smallest complete size in MB, stand-in entry or None) for each model."""
    out = []
    for m in MODELS:
        if lite_mode and m["fallback_filename"]:
            out.append((m["fallback_filename"], m["fallback_urls"], cvpaths.MODEL_MIN_MB.get(m["fallback_filename"], 0), None))
        else:
            out.append((m["filename"], m["urls"], m["min_mb"], m))
    return out


def missing_models(models_dir: str, lite_mode: bool = False) -> list:
    """Names of the model files that are not (completely) in models_dir."""
    return [name for name, _urls, _mb, _m in _wanted(lite_mode) if not cvpaths.model_ok(models_dir, name)]


def find_copy(name: str, sources) -> str:
    """A complete copy of the file in one of the folders, or ''."""
    for folder in sources or ():
        if cvpaths.model_ok(folder, name):
            return os.path.join(folder, name)
    return ""


def copy_file(src: str, dest_path: str) -> bool:
    tmp_path = dest_path + ".part"
    print(f"[Копіювання] {src}")
    try:
        total = os.path.getsize(src)
        done, last_pct = 0, -1
        with open(src, "rb") as fin, open(tmp_path, "wb") as out:
            while True:
                chunk = fin.read(1024 * 1024 * 8)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                pct = int(done * 100 / total) if total else 100
                if pct != last_pct and (pct % 25 == 0 or pct == 100):
                    print(f"  Прогрес: {pct:3d}% ({done / (1024 * 1024):.1f} / {total / (1024 * 1024):.1f} MB)", flush=True)
                    last_pct = pct
        shutil.copystat(src, tmp_path, follow_symlinks=True)
        os.replace(tmp_path, dest_path)
        return True
    except Exception as exc:
        print(f"  [Помилка копіювання] {exc}")
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        return False


def ensure_models(models_dir: str, lite_mode: bool = False, sources=None, allow_download: bool = True) -> bool:
    """
    Makes sure both models are in models_dir. A missing file is first looked for in `sources` (other copies of
    the program on this PC) and copied; only when there is no copy it is downloaded - into models_dir, once.
    """
    os.makedirs(models_dir, exist_ok=True)
    for fname, urls, _min_mb, m in _wanted(lite_mode):
        dest = os.path.join(models_dir, fname)

        if cvpaths.model_ok(models_dir, fname):
            print(f"[OK] Модель на місці: {fname} ({os.path.getsize(dest) // (1024*1024)} MB)")
            continue

        ok = False
        copy = find_copy(fname, sources)
        if copy:
            ok = copy_file(copy, dest)
        if not ok and not allow_download:
            print(f"[ПОМИЛКА] Немає моделі {fname} у {models_dir}.")
            return False

        if not ok:
            for u in urls:
                if download_file(u, dest):
                    ok = True
                    break

        if not ok and m is not None and m["fallback_urls"]:
            print(f"[Запасний варіант] Переходимо на {m['fallback_filename']}...")
            fb_dest = os.path.join(models_dir, m["fallback_filename"])
            if cvpaths.model_ok(models_dir, m["fallback_filename"]):
                ok = True
            else:
                copy = find_copy(m["fallback_filename"], sources)
                if copy and copy_file(copy, fb_dest):
                    ok = True
            if not ok:
                for u in m["fallback_urls"]:
                    if download_file(u, fb_dest):
                        ok = True
                        break

        if not ok:
            print(f"[ПОМИЛКА] Не вдалося завантажити {fname}. Перевірте інтернет.")
            return False

    print(f"\nУсі AI-моделі готові до роботи: {models_dir}")
    return True


def main():
    lite_mode = "--lite" in sys.argv
    models_dir = cvpaths.resolve_models_dir()
    if not ensure_models(models_dir, lite_mode, cvpaths.model_sources(exclude=models_dir)):
        sys.exit(1)


if __name__ == "__main__":
    main()
