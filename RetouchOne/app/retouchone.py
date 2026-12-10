# -*- coding: utf-8 -*-
"""RetouchOne — Етап 1: вікно «до/після» та збереження PSD (без AI).

Запуск:  python retouchone.py [шлях_до_фото]
Lightroom передає шлях як перший аргумент (Edit In → RetouchOne).
Результат НЕ повертається у Lightroom: PSD зберігається на ПК
і за бажанням відкривається у Photoshop.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image, ImageTk

sys.path.insert(0, str(Path(__file__).resolve().parent))
import retouchone_core as core  # noqa: E402

MAX_EDGE = 1400
SETTINGS_PATH = Path(__file__).resolve().parent / "settings.json"


def _load_settings() -> dict:
    try:
        return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _save_settings(data: dict) -> None:
    try:
        SETTINGS_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception:  # noqa: BLE001
        pass


def _unique_path(path: Path) -> Path:
    """Якщо файл уже є — додає _1, _2... щоб не перезаписувати."""
    if not path.exists():
        return path
    for i in range(1, 1000):
        cand = path.with_name(f"{path.stem}_{i}{path.suffix}")
        if not cand.exists():
            return cand
    return path


class App:
    def __init__(self, root: tk.Tk, path: str | None = None) -> None:
        self.root = root
        self.root.title("RetouchOne")
        self.root.geometry("1120x800")
        self.root.minsize(720, 520)

        self.full: Image.Image | None = None
        self.base: Image.Image | None = None
        self.soft: Image.Image | None = None
        self.src_path: str | None = None
        self.mix = 65
        self.showing_orig = False
        self._photo: ImageTk.PhotoImage | None = None
        self._img_id: int | None = None

        self._build_ui()
        if path:
            self.open_path(path)
        else:
            self.root.after(150, self.ask_open)

    # ---------------- UI ----------------
    def _build_ui(self) -> None:
        top = tk.Frame(self.root)
        top.pack(fill="x", padx=10, pady=8)

        compare = tk.Button(top, text="До/Після (тримати)")
        compare.pack(side="left")
        compare.bind("<ButtonPress-1>", lambda _e: self._show(True))
        compare.bind("<ButtonRelease-1>", lambda _e: self._show(False))

        self.status = tk.Label(
            top, text="Відкрий фото: «Відкрити» або з Lightroom (Edit In)",
            anchor="w",
        )
        self.status.pack(side="left", padx=14)

        self.canvas = tk.Canvas(self.root, bg="#1b1b1b", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=4)
        self.canvas.bind("<Configure>", lambda _e: self._render())

        bottom = tk.Frame(self.root)
        bottom.pack(fill="x", padx=10, pady=8)

        tk.Label(bottom, text="Сила:").pack(side="left")
        self.scale = tk.Scale(
            bottom, from_=0, to=100, orient="horizontal", length=320,
            command=self._on_scale,
        )
        self.scale.set(self.mix)
        self.scale.pack(side="left", padx=8)

        tk.Button(bottom, text="Відкрити інше", command=self.ask_open).pack(side="right", padx=4)
        tk.Button(bottom, text="Скасувати", command=self.cancel).pack(side="right", padx=4)
        tk.Button(bottom, text="Зберегти як…", command=self.save_as).pack(side="right", padx=4)
        tk.Button(bottom, text="Зберегти (PSD)", command=self.save).pack(side="right", padx=4)

        self.root.bind("<Control-o>", lambda _e: self.ask_open())
        self.root.bind("<Control-s>", lambda _e: self.save())

    # ---------------- дії ----------------
    def ask_open(self) -> None:
        p = filedialog.askopenfilename(
            title="Відкрити фото",
            filetypes=[
                ("Фото", "*.jpg *.jpeg *.png *.tif *.tiff *.psd"),
                ("Усі файли", "*.*"),
            ],
        )
        if p:
            self.open_path(p)

    def open_path(self, path: str) -> None:
        try:
            full = core.load_image(path)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Помилка", f"Не вдалося відкрити:\n{path}\n\n{exc}")
            return
        self.full = full
        self.src_path = path
        self.base, self.soft = core.make_previews(full, MAX_EDGE)
        self.showing_orig = False
        self.status.config(text=Path(path).name)
        self._render()

    def _on_scale(self, value: str) -> None:
        self.mix = int(float(value))
        if not self.showing_orig:
            self._render()

    def _show(self, orig: bool) -> None:
        self.showing_orig = orig
        self._render()

    def cancel(self) -> None:
        """Скасування: показати оригінал і скинути силу. Нічого не записано."""
        self.scale.set(0)
        self.mix = 0
        self.showing_orig = False
        self._render()
        if self.src_path:
            self.status.config(text=f"{Path(self.src_path).name} — скасовано (оригінал)")

    # ---------------- збереження ----------------
    def save(self) -> None:
        """Швидке збереження: у запам'ятовану папку (перший раз — діалог)."""
        if self.full is None:
            messagebox.showinfo("RetouchOne", "Спочатку відкрий фото.")
            return
        settings = _load_settings()
        results_dir = settings.get("results_dir")
        if results_dir and Path(results_dir).is_dir():
            target = _unique_path(Path(results_dir) / self._default_name())
        else:
            target = self._ask_target()
            if target is None:
                return
        if not self._write_psd(target):
            return
        settings["results_dir"] = str(target.parent)
        _save_settings(settings)
        self._after_save(target)

    def save_as(self) -> None:
        """Зберегти в іншу папку (завжди з діалогом)."""
        if self.full is None:
            messagebox.showinfo("RetouchOne", "Спочатку відкрий фото.")
            return
        target = self._ask_target()
        if target is None:
            return
        if not self._write_psd(target):
            return
        settings = _load_settings()
        settings["results_dir"] = str(target.parent)
        _save_settings(settings)
        self._after_save(target)

    def _default_name(self) -> str:
        stem = Path(self.src_path).stem if self.src_path else "photo"
        return f"{stem}-RetouchOne.psd"

    def _ask_target(self) -> Path | None:
        if self.src_path and Path(self.src_path).is_file():
            initialdir = str(Path(self.src_path).parent)
        else:
            settings = _load_settings()
            initialdir = settings.get("results_dir") or str(Path.home())
        p = filedialog.asksaveasfilename(
            title="Зберегти PSD на ПК",
            defaultextension=".psd",
            filetypes=[("Photoshop", "*.psd")],
            initialdir=initialdir,
            initialfile=self._default_name(),
        )
        return Path(p) if p else None

    def _write_psd(self, target: Path) -> bool:
        try:
            effect = core.smoothed(self.full)
            core.save_psd(target, self.full, effect, self.mix)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Помилка", f"Не вдалося зберегти:\n{target}\n\n{exc}")
            return False
        self.status.config(text=f"{target.name} — збережено ✅")
        return True

    def _after_save(self, target: Path) -> None:
        """Пропонуємо одразу відкрити PSD у Photoshop (лише Windows)."""
        if sys.platform != "win32":
            messagebox.showinfo("Готово", f"PSD збережено:\n{target}")
            return
        if messagebox.askyesno(
            "Готово", f"PSD збережено:\n{target}\n\nВідкрити у Photoshop?"
        ):
            try:
                os.startfile(str(target))
            except OSError as exc:
                messagebox.showerror(
                    "Помилка", f"Не вдалося відкрити Photoshop:\n{exc}"
                )

    # ---------------- малювання ----------------
    def _render(self) -> None:
        if self.base is None or self.soft is None:
            return

        img = self.base if self.showing_orig else core.blend(self.base, self.soft, self.mix)

        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        scale = min(cw / img.width, ch / img.height, 1.0)
        if scale < 1.0:
            size = (max(1, round(img.width * scale)), max(1, round(img.height * scale)))
            img = img.resize(size, Image.Resampling.BILINEAR)

        self._photo = ImageTk.PhotoImage(img)
        if self._img_id is None:
            self._img_id = self.canvas.create_image(cw // 2, ch // 2, image=self._photo)
        else:
            self.canvas.coords(self._img_id, cw // 2, ch // 2)
            self.canvas.itemconfig(self._img_id, image=self._photo)


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else None
    root = tk.Tk()
    App(root, path)
    root.mainloop()


if __name__ == "__main__":
    main()
