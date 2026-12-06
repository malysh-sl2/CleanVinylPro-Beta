#!/usr/bin/env python3
"""Draws the icons of «Чистий Портрет Pro» (CleanPortraitPro/uxp-plugin/icons). Needs Pillow.

    python tools/portrait/make_icons.py

The glyph is a head and shoulders; the files have the names and sizes the cleaning plugin's icons have (those are
known to load in the owner's Photoshop): 23 px for the panel in two themes, 48 px for the list of plugins, each at
1x, 1.25x, 1.5x and 2x.
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "CleanPortraitPro", "uxp-plugin", "icons")
SS = 8                      # drawn this many times larger, then reduced: smooth edges
ACCENT = (201, 86, 127, 255)


def glyph(size, colour, plate=None):
    big = size * SS
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if plate:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=int(big * 0.2), fill=plate)
    m = 0.20 if plate else 0.06                       # margin
    w = big * (1 - 2 * m)
    x0, y0 = big * m, big * m
    # the shoulders: a wide ellipse cut by the bottom of the icon
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.ellipse([x0 + w * 0.04, y0 + w * 0.62, x0 + w * 0.96, y0 + w * 1.5], fill=colour)
    ds.rectangle([0, int(y0 + w), big, big], fill=(0, 0, 0, 0))
    im.alpha_composite(sh)
    # the head, with a gap between it and the shoulders
    gap = plate if plate else (0, 0, 0, 0)
    d.ellipse([x0 + w * 0.24, y0 - w * 0.02, x0 + w * 0.76, y0 + w * 0.66], fill=gap)
    d.ellipse([x0 + w * 0.29, y0 + w * 0.02, x0 + w * 0.71, y0 + w * 0.60], fill=colour)
    return im.resize((size, size), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    scales = (("", 1.0), ("@1x", 1.0), ("@1.25x", 1.25), ("@1.5x", 1.5), ("@2x", 2.0))
    made = []
    for name, base, colour, plate in (("dark", 23, (214, 214, 214, 255), None),      # a light glyph on a dark theme
                                      ("light", 23, (70, 70, 70, 255), None),
                                      ("plugin", 48, (255, 255, 255, 255), ACCENT)):
        for tag, k in scales:
            size = int(round(base * k))
            path = os.path.join(OUT, f"{name}{tag}.png")
            glyph(size, colour, plate).save(path, optimize=True)
            made.append((os.path.basename(path), size))
    print(", ".join(f"{n} {s}px" for n, s in made))


if __name__ == "__main__":
    main()
