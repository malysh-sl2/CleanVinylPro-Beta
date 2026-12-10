# -*- coding: utf-8 -*-
"""RetouchOne — ядро Етапу 1 (без AI): ефект, прев'ю, збереження PSD."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageFilter


def load_image(path: str | Path) -> Image.Image:
    """Відкриває фото будь-якого формату як RGB."""
    img = Image.open(str(path))
    img.load()
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img


def smoothed(img: Image.Image) -> Image.Image:
    """Ефект Етапу 1: делікатне пом'якшення (плейсхолдер справжньої ретуші)."""
    return img.filter(ImageFilter.GaussianBlur(radius=2))


def blend(base: Image.Image, soft: Image.Image, mix: int) -> Image.Image:
    """Змішує оригінал і ефект. mix: 0 = оригінал, 100 = повний ефект."""
    mix = max(0, min(100, int(mix)))
    if mix == 0:
        return base.copy()
    if mix == 100:
        return soft.copy()
    return Image.blend(base, soft, mix / 100.0)


def make_previews(full: Image.Image, max_edge: int = 1400) -> tuple[Image.Image, Image.Image]:
    """Зменшені копії для екрана: (оригінал, ефект)."""
    w, h = full.size
    scale = min(1.0, max_edge / max(w, h))
    if scale < 1.0:
        size = (max(1, round(w * scale)), max(1, round(h * scale)))
        base = full.resize(size, Image.Resampling.LANCZOS)
    else:
        base = full.copy()
    return base, smoothed(base)


def save_psd(
    path: str | Path,
    original: Image.Image,
    effect: Image.Image,
    opacity: int,
    layer_original: str = "Original",
    layer_effect: str = "Softening",
) -> str:
    """Пише PSD із двома шарами: оригінал знизу, ефект зверху з opacity (0..100).

    Примітка: psd-tools пише імена шарів у кодуванні Mac Roman (специфікація PSD),
    тому кирилиця туди не вміщується — імена поки англійські.
    """
    from psd_tools import PSDImage

    if original.mode != "RGB":
        original = original.convert("RGB")
    if effect.mode != "RGB":
        effect = effect.convert("RGB")

    psd = PSDImage.new(mode="RGB", size=original.size)
    psd.create_pixel_layer(original, name=layer_original)
    # opacity у psd-tools: 0..255 (255 = 100%)
    pct = max(0, min(100, int(opacity)))
    top = psd.create_pixel_layer(effect, name=layer_effect, opacity=round(pct * 255 / 100))

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    psd.save(str(path))
    return str(path)
