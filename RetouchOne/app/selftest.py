# -*- coding: utf-8 -*-
"""Самоперевірка Етапу 1 без вікна:  python selftest.py"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageDraw  # noqa: E402

import retouchone_core as core  # noqa: E402


def main() -> None:
    # Тестове зображення
    img = Image.new("RGB", (480, 360), (180, 140, 120))
    d = ImageDraw.Draw(img)
    d.ellipse((140, 60, 340, 300), fill=(230, 190, 160))
    d.rectangle((0, 300, 480, 360), fill=(60, 90, 140))

    # 1) Змішування
    soft = core.smoothed(img)
    assert core.blend(img, soft, 0).tobytes() == img.tobytes(), "mix=0 має бути оригіналом"
    assert core.blend(img, soft, 100).size == img.size
    assert core.blend(img, soft, 65).size == img.size

    # 2) Прев'ю для екрана
    base, prev_soft = core.make_previews(img, 200)
    assert max(base.size) <= 200, "прев'ю має вміщатися в 200px"
    assert prev_soft.size == base.size

    # 3) PSD з двома шарами
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "test.psd"
        core.save_psd(p, img, soft, opacity=65)
        assert p.exists() and p.stat().st_size > 0, "файл PSD не створився"

        from psd_tools import PSDImage

        psd = PSDImage.open(str(p))
        names = [layer.name for layer in psd]
        assert names == ["Original", "Softening"], f"шари не ті: {names}"
        assert int(psd[1].opacity) == round(65 * 255 / 100), f"opacity не зберігся: {psd[1].opacity}"
        pil = psd[1].topil()
        assert pil is not None and pil.size == img.size, "пікселі шару не збігаються"

    print("OK: Етап 1 — ядро працює (ефект, прев'ю, PSD з 2 шарами)")


if __name__ == "__main__":
    main()
