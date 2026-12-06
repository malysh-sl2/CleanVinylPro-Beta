#!/usr/bin/env python3
"""A before/after sheet of one frame for the owner: each face as it is and as «Чистий Портрет Pro» leaves it.

    python tools/portrait/owner_sheet.py <photo> <sheet.jpg> [slider=value ...]

Needs the server's libraries and Pillow. The sheet is for showing in the chat (it goes under _local/, never into
the repository: it is a client's photo).
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "CleanPortraitPro", "server"))
import faces  # noqa: E402
import portrait as P  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ROW_H = 640            # px: the height of the crop of a whole face
NEAR_H = 520           # px: the height of the close-up under it
GAP = 14


def words(info):
    parts = []
    if info.get("spots"):
        parts.append(f"плям прибрано: {info['spots']}")
    if info.get("hairs"):
        parts.append(f"волосин прибрано: {info['hairs']}")
    if info.get("moles_kept"):
        parts.append(f"родимок залишено: {info['moles_kept']}")
    if info.get("teeth"):
        parts.append("зуби")
    return ", ".join(parts) if parts else "лише тон шкіри й очі"


def main():
    src, dst = sys.argv[1], sys.argv[2]
    params = {}
    for a in sys.argv[3:]:
        k, v = a.split("=")
        params[k] = float(v)
    bgr = faces.read_picture(src)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    people, layers = P.retouch_frame(rgb, faces.FaceFinder(), params)
    after = np.rint(P.lay_over(rgb, layers) * 255.0).astype(np.uint8)
    h, w = rgb.shape[:2]
    rows = []
    for p in people:
        x0, y0, x1, y1 = p["box"]
        fw, fh = x1 - x0, y1 - y0
        cx0, cx1 = max(0, int(x0 - 0.28 * fw)), min(w, int(x1 + 0.28 * fw))
        cy0, cy1 = max(0, int(y0 - 0.45 * fh)), min(h, int(y1 + 0.25 * fh))
        k = ROW_H / float(cy1 - cy0)
        size = (int(round((cx1 - cx0) * k)), ROW_H)
        pair = [Image.fromarray(pic[cy0:cy1, cx0:cx1]).resize(size, Image.LANCZOS) for pic in (rgb, after)]
        # the close-up: where the spots and hairs of this person were mended (or the middle of the face)
        mine = [l for l in layers if l["person"] == p["n"] and l["kind"] == "defects"]
        if mine:
            bx0, by0 = mine[0]["left"], mine[0]["top"]
            bx1, by1 = bx0 + mine[0]["width"], by0 + mine[0]["height"]
        else:
            bx0, by0, bx1, by1 = x0 + 0.2 * fw, y0 + 0.35 * fh, x1 - 0.2 * fw, y1 - 0.15 * fh
        want = size[0] / float(NEAR_H)                       # the same shape as the place it gets on the sheet
        mx, my = (bx0 + bx1) / 2.0, (by0 + by1) / 2.0
        nh = max(by1 - by0, (bx1 - bx0) / want) * 1.12
        nh = min(max(nh, NEAR_H / 3.0), float(h))            # never enlarged more than three times
        nw = nh * want
        nx0, ny0 = int(min(max(0, mx - nw / 2), w - nw)), int(min(max(0, my - nh / 2), h - nh))
        nx1, ny1 = int(nx0 + nw), int(ny0 + nh)
        near = [Image.fromarray(pic[ny0:ny1, nx0:nx1]).resize((size[0], NEAR_H), Image.LANCZOS) for pic in (rgb, after)]
        rows.append((p, pair, k, near, NEAR_H / float(ny1 - ny0)))
    f_title, f_sub, f_tag, f_row = (ImageFont.truetype(FONT_B, 30), ImageFont.truetype(FONT, 20),
                                    ImageFont.truetype(FONT_B, 22), ImageFont.truetype(FONT, 21))
    width = max(2 * row[1][0].width + GAP for row in rows) + 2 * GAP if rows else 900
    head = 96
    height = head + sum(ROW_H + NEAR_H + 44 + 2 * GAP + 30 for _ in rows) + 46
    sheet = Image.new("RGB", (width, max(height, 200)), (32, 32, 34))
    d = ImageDraw.Draw(sheet)
    name = os.path.splitext(os.path.basename(src))[0]
    moved = {k: int(v) for k, v in params.items() if P.DEFAULTS.get(k) != v}
    d.text((GAP, 14), "Чистий Портрет Pro — ваш кадр " + name, font=f_title, fill=(255, 255, 255))
    d.text((GAP, 56), ("Повзунки стандартні." if not moved else "Повзунки: " + ", ".join(f"{k} {v}" for k, v in moved.items()) + ".")
           + " Ліворуч — як було, праворуч — після ретуші.", font=f_sub, fill=(200, 200, 204))
    y = head
    for p, pair, k, near, k2 in rows:
        d.text((GAP, y + 8), f"Людина {p['n']}:  {words(p['info'])}", font=f_row, fill=(240, 200, 215))
        y += 44
        for pics, tall, scale in ((pair, ROW_H, k), (near, NEAR_H, k2)):
            x = GAP
            for pic, tag in zip(pics, ("ДО", "ПІСЛЯ")):
                sheet.paste(pic, (x, y))
                tw = d.textlength(tag, font=f_tag)
                d.rectangle([x + 10, y + 10, x + 10 + tw + 20, y + 44], fill=(20, 20, 22))
                d.text((x + 20, y + 14), tag, font=f_tag, fill=(255, 255, 255))
                x += pic.width + GAP
            if tall == NEAR_H:
                d.text((GAP, y + tall + 4), f"Збільшено у {scale:.1f} раза: місце, де прибрано плями й волосинки.".replace(".", ",", 1),
                       font=f_sub, fill=(170, 170, 174))
            y += tall + GAP
        y += 30
    if not rows:
        d.text((GAP, head), "Облич на цьому кадрі програма не знайшла.", font=f_row, fill=(240, 200, 215))
    d.text((GAP, sheet.height - 36), "Рахував рушій програми на сервері агента. У Photoshop ця версія ще не запускалася.",
           font=f_sub, fill=(170, 170, 174))
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    sheet.save(dst, quality=93)
    print(dst, sheet.size, [(p["n"], p["info"]) for p in people], "scale", [(round(r[2], 2), round(r[4], 2)) for r in rows])


if __name__ == "__main__":
    main()
