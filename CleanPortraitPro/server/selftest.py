"""A check that the retouch works on this computer: the models load, a face is found on a trial photo, its layers
come out. install_windows.bat runs it at the end; it can be run by hand:

    server\\.venv\\Scripts\\python.exe server\\selftest.py

The trial photo (selftest_face.png) is a portrait of the astronaut Eileen Collins from the NASA archive - public
domain, the sample picture of many image libraries. Exit code 0 when everything works.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    import faces          # (first: it quiets OpenCV's own chatter before OpenCV is loaded)
    import portrait
    import whois
    import cv2
    import numpy as np

    t0 = time.monotonic()
    finder = faces.FaceFinder()
    who = whois.WhoIs()
    small = faces.read_picture(os.path.join(HERE, "selftest_face.png"))
    if small is None:
        print("Не читається пробне фото selftest_face.png.")
        return 1
    # (the trial photo is small; enlarged, its face has the size of a face on a studio frame)
    bgr = cv2.resize(small, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    t1 = time.monotonic()
    people, layers = portrait.retouch_frame(rgb, finder, who=who)
    t2 = time.monotonic()
    if len(people) != 1 or not people[0]["done"]:
        print(f"Обличчя на пробному фото не знайдено (знайдено: {len(people)}).")
        return 1
    kinds = [layer["kind"] for layer in layers]
    if "tone" not in kinds or "smooth" not in kinds:
        print(f"Ретуш не дала шарів шкіри (шари: {kinds}).")
        return 1
    if people[0]["kind"] != "woman":
        print(f"На пробному фото жінка, а програма каже: {people[0]['kind']}.")
        return 1
    over = portrait.lay_over(rgb, layers)
    change = np.abs(over - portrait.to_unit(rgb)).max(axis=2) * 255.0
    changed = int((change > 0.5).sum())
    if changed < 1000 or float(change.max()) > 120.0 or not np.isfinite(over).all():
        print(f"Результат ретуші підозрілий: змінено {changed} px, найбільша зміна {change.max():.0f} рівнів.")
        return 1
    print(f"OpenCV {cv2.__version__}, NumPy {np.__version__}, ядер процесора: {os.cpu_count()}")
    print(f"Моделі завантажено за {t1 - t0:.2f} с; обличчя знайдено й відретушовано за {t2 - t1:.2f} с "
          f"(шари: {len(layers)}).")
    print("Самоперевірка пройшла.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        import traceback
        traceback.print_exc()
        print(f"Самоперевірка зупинилася з помилкою: {type(exc).__name__}: {exc}")
        sys.exit(1)
