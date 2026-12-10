#!/usr/bin/env python3
"""A before/after sheet of one frame for the owner: places of the photo as they are and as «Чистий Портрет Pro»
leaves them.

    python tools/portrait/owner_sheet.py <photo> <sheet.jpg> [--was <picture> <label>] [row ...]

Without rows the sheet shows every face that was found and the largest piece of body skin, with the standard
sliders. A row may be given by hand, as  "title|x0,y0,x1,y1|slider=value,slider=value" : the place (px of the
photo) and the sliders it is shown with - what moving those sliders in the panel would give, for the layers are
computed once and a slider is the opacity of its layer.

--was: a picture of the same frame to show BETWEEN «before» and «after» - the owner's own result of an earlier
version, under its label (say «0.2.0»). He sends such pairs; the sheet then answers «what is different now».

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
import whois  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TILE_W = 520           # px: the width of one picture of a pair
MAX_H = 700
GAP = 14
KIND = {"woman": "жінка", "man": "чоловік", "child": "дитина"}
TITLES = {"spots": "плями", "hairs": "волосинки", "tone": "рівний тон", "smooth": "гладкість", "shine": "блиск",
          "undereye": "під очима", "eyes": "очі", "teeth": "зуби", "body_tone": "тіло: рівний тон",
          "body_smooth": "тіло: гладкість"}


def words(p):
    info = p["info"]
    parts = [KIND.get(p["kind"], "")]
    if info.get("spots"):
        parts.append(f"плям прибрано: {info['spots']}")
    if info.get("hairs"):
        parts.append(f"волосин прибрано: {info['hairs']}")
    if info.get("moles_kept"):
        parts.append(f"родимок залишено: {info['moles_kept']}")
    return ", ".join(x for x in parts if x)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]
    was, was_label = None, ""
    if args[:1] == ["--was"]:
        was, was_label = cv2.cvtColor(faces.read_picture(args[1]), cv2.COLOR_BGR2RGB), args[2]
        args = args[3:]
    bgr = faces.read_picture(src)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    if was is not None and was.shape != rgb.shape:
        raise SystemExit(f"--was: the picture is {was.shape[1]} x {was.shape[0]}, the photo {w} x {h}")
    people, layers = P.retouch_frame(rgb, faces.FaceFinder(), who=whois.WhoIs())
    rows = []                                              # (title, (x0, y0, x1, y1), {slider: value})
    for a in args:
        title, rect, sliders = (a.split("|") + ["", ""])[:3]
        x0, y0, x1, y1 = (int(v) for v in rect.split(","))
        rows.append((title, (x0, y0, x1, y1), {k: float(v) for k, v in (s.split("=") for s in sliders.split(",") if s)}))
    if not rows:
        for p in people:
            x0, y0, x1, y1 = p["box"]
            fw, fh = x1 - x0, y1 - y0
            rows.append((f"Людина {p['n']}: {words(p)}",
                         (max(0, int(x0 - 0.3 * fw)), max(0, int(y0 - 0.45 * fh)), min(w, int(x1 + 0.3 * fw)), min(h, int(y1 + 0.3 * fh))), {}))
        body = [l for l in layers if l["kind"] == "body_tone"]
        if body:
            on = body[0]["rgba"][..., 3] > 0
            n, lbl, st, _ = cv2.connectedComponentsWithStats(on.astype(np.uint8), 8)
            if n > 1:
                i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
                x0, y0 = body[0]["left"] + int(st[i, 0]), body[0]["top"] + int(st[i, 1])
                rows.append(("Шкіра тіла", (x0, y0, x0 + int(st[i, 2]), y0 + int(st[i, 3])), {}))
    cache = {}

    def after_with(sliders):
        key = tuple(sorted(sliders.items()))
        if key not in cache:
            cache[key] = np.rint(P.lay_over(rgb, layers, {k: v for k, v in sliders.items() if k in P.LIVE_KEYS}) * 255.0).astype(np.uint8)
        return cache[key]

    f_title, f_sub, f_tag, f_row = (ImageFont.truetype(FONT_B, 30), ImageFont.truetype(FONT, 20),
                                    ImageFont.truetype(FONT_B, 22), ImageFont.truetype(FONT, 21))
    made = []
    tile_w = TILE_W if was is None else 420
    tags = ("ДО", "ПІСЛЯ") if was is None else ("ДО", was_label, "ПІСЛЯ")
    for title, (x0, y0, x1, y1), sliders in rows:
        k = min(tile_w / float(x1 - x0), MAX_H / float(y1 - y0))
        size = (int(round((x1 - x0) * k)), int(round((y1 - y0) * k)))
        shown = (rgb, after_with(sliders)) if was is None else (rgb, was, after_with(sliders))
        pics = [Image.fromarray(pic[y0:y1, x0:x1]).resize(size, Image.LANCZOS) for pic in shown]
        moved = ", ".join(f"{TITLES.get(key, key)} {int(v)}" for key, v in sliders.items())
        made.append((title, pics, k, moved))
    width = len(tags) * tile_w + (len(tags) + 1) * GAP
    head = 96
    height = head + sum(pics[0].height + 44 + 30 + GAP for _, pics, _, _ in made) + 46
    sheet = Image.new("RGB", (width, max(height, 200)), (32, 32, 34))
    d = ImageDraw.Draw(sheet)
    name = os.path.splitext(os.path.basename(src))[0]
    import re
    with open(os.path.join(ROOT, "CleanPortraitPro", "server", "server.py"), encoding="utf-8") as f:
        version = re.search(r'^APP_VERSION = "([^"]+)"', f.read(), re.M).group(1)
    d.text((GAP, 14), f"Чистий Портрет Pro {version} — ваш кадр {name}", font=f_title, fill=(255, 255, 255))
    d.text((GAP, 56), ("Ліворуч — як було, праворуч — після ретуші." if was is None else
                       f"Ліворуч — як було, посередині — ваш результат «{was_label}», праворуч — тепер.") +
           " Повзунки стандартні, де не сказано інше.", font=f_sub, fill=(200, 200, 204))
    y = head
    for title, pics, k, moved in made:
        d.text((GAP, y + 8), title, font=f_row, fill=(240, 200, 215))
        y += 44
        x = GAP
        for pic, tag in zip(pics, tags):
            sheet.paste(pic, (x, y))
            tw = d.textlength(tag, font=f_tag)
            d.rectangle([x + 10, y + 10, x + 10 + tw + 20, y + 44], fill=(20, 20, 22))
            d.text((x + 20, y + 14), tag, font=f_tag, fill=(255, 255, 255))
            x += tile_w + GAP
        if k > 1.05:
            note = ("Збільшено у %.1f раза." % k).replace(".", ",", 1)
        else:
            note = "Зменшено до %.0f %%." % (100 * k) if k < 0.95 else "У натуральний розмір."
        d.text((GAP, y + pics[0].height + 4), note + (" Повзунки: " + moved + "." if moved else ""), font=f_sub, fill=(170, 170, 174))
        y += pics[0].height + 30 + GAP
    if not made:
        d.text((GAP, head), "Облич на цьому кадрі програма не знайшла.", font=f_row, fill=(240, 200, 215))
    d.text((GAP, sheet.height - 36), "Рахував рушій програми на сервері агента, не Photoshop.", font=f_sub, fill=(170, 170, 174))
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    sheet.save(dst, quality=92)
    print(dst, sheet.size, [(p["n"], p["kind"], p["age"], p["plan"], p["info"]) for p in people])


if __name__ == "__main__":
    main()
