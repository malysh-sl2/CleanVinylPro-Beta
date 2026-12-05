#!/usr/bin/env python3
"""
Self-checks of the Clean Vinyl Pro server (folder CleanVinylPro2; the program was shown as "Pro 2" up to 4.7.0).
No AI models, no GPU and no Photoshop needed.

    python tests/run_checks.py            # quick run (about 35 minutes)
    python tests/run_checks.py --full     # more random cases
    python tests/run_checks.py stage http # only the groups whose name contains one of the words

Part 1 - what was NOT meant to change still gives the pixels of the original program (folder CleanVinylPro,
v3.2.1). These comparisons run in the "legacy regime": quality mode, smoke protection off, cyclorama 0, clothing
off, stains 0, floor-joint pieces judged one by one - the places where this program works differently on
purpose - "toneEdge" off: the repair is blended under the protected band and hidden there by the layer, as it
always was - "bigFill" off: what is too large for the network is given to it all the same, as it always was - and
"borderReach" off: the strip along the borders is left out of the dust search whole, as it always was.
(In the interactive window also: background blur 0. With the backdrop blurred the layer covers the
whole backdrop; the window now shows that in two greens and repairs a brush stroke there - see `mask`.)
  convert   fast pixel conversions give the same numbers as the plain NumPy formulas (all 8/16-bit values)
  process   one-shot clean: current engine == v3.2.1 engine, pixel for pixel
  session   interactive window (open / sliders / brush / apply): current engine == v3.2.1
  http      every HTTP endpoint: current server == v3.2.1 server (needs the `httpx` package)
  stage     interactive stage cache: a recompute that re-uses stored stages == a full recompute
  quick     light preview after the sliders: the layer made by "light refreshes + one full computation at Apply"
            == the layer of the old way (a full recompute after every change); the preview itself stays close
  white     the "white patch after Apply" bug stays fixed
  gpu       the cuDNN option can never push the models from the GPU onto the CPU

Part 2 - what this program does differently from v3.2.1, each with its own measurable promise:
  cyc       cyclorama: the wall-floor line goes away, people are not touched, a frame without a corner is not touched
  dress     clothing: wrinkles get weaker; volume, colour, fine texture, denim and everything outside stay
  speed     the two ways of closing defects - the full AI fill (the only mode of the panel since 4.7.0) and the fast
            way (the light preview) - find exactly the same defects
  smoke     smoke protection: no "protected ring" around the person; real smoke is still protected
  empty     a frame without people: nobody is invented
  format    format 5:7: size, seamless join, nothing drawn over the photo, 8/16 bit, both orientations
  scene     automatic preset: the frame is recognised (whole figure / cut at the waist or knees / close-up / dark
            backdrop) and the window opens exactly as if the suitable preset had been chosen by hand
  stains    stains and shoe marks: evened next to the person as well as away from it; shadows, props, the light,
            the person and a clean frame stay as they are
  seam      the joint of two backdrop sheets: removed on both sides of the person, short pieces and dark lines
            included; two different lines are not joined; works together with the wall-floor corner
  mask      the whole backdrop is evened: the mask view tells "found and repaired" from "evened", the brush
            repairs what it paints, the eraser leaves alone what it erases
  brush     the brush and the eraser of the big window: a soft edge without a step (a hard one when asked), a
            painted zone made of the tone and the grain of the backdrop around it, the same in the window and
            in the layer; the soft brush never touches the person; a shadow that a stroke crosses or touches is
            neither smeared nor spread; "fill" repaints nothing
  dark      a dark backdrop with a pool of light: the noise of the lit part is not taken for dust (it is judged
            against the noise found there), real dust is still found, an evenly lit frame is searched exactly as
            before; the pictures of the big window keep the fine noise of a dark frame (JPEG 100 instead of 90)
  gear      studio gear is told by its body: dust at the hard edge of a cast shadow and a scratch on the floor
            are repaired (both used to be kept untouched as "gear"); a stand, a cable and a reflector at the frame
            border are still left alone; a shadow edge is not taken for smoke
  shadow    a dirty spot inside a cast shadow is repaired; the rim of the shadow, its denser parts, a contact shadow
            and a light gap in it are not (the rule is also tried on drawn spots with the owner's numbers)
  undo      the big window: every mask edit (brush, eraser, fill, clear, invert) can be taken back and made again,
            also after the sliders were moved; Apply after a step back == Apply without that edit
  exact     the exact picture of the big window comes by itself: a background recompute gives the frame of a full
            recompute; the brush and the eraser are answered while it computes and stay in the result; new slider
            values, Apply, closing the window or another photo make it stop at its next safe place with the
            session untouched (tried at every such place), and so does the window when a slider is taken; Apply
            waits for it when it computes the very frame Apply needs; a mask that is the user's own drawing is
            never replaced by itself; the clothing switch used meanwhile shows in the exact pictures
  sharp     the pictures the big window is sent are twice the working size (up to 2160 px, never larger than the
            frame): what the layer leaves alone - the person - is the photo of that size, pixel for pixel, several
            times sharper than the working picture enlarged; the layer shows what it showed (also after a stroke,
            the eraser, a light refresh, the exact picture); ironed clothing keeps the weave of the cloth; the
            working size, by which the window places everything, is unchanged
  edge      the corner and the stains change the tone of the backdrop right up to the person: no strip of the old
            tone is left around it (the rim along a hem and around the shoes); the person is not touched; the
            repair away from the person is what it was;
            what the fill is shown in place of the person (4.16.0): the backdrop that lies right beside the
            protected band, not a wide average - a repair that ends at the band no longer takes another tone
            there (a dark wall near a lit floor, a shade beside a skirt); a marked place is no backdrop; the
            second pass of the cleaning follows the same rule
  line      a joint of the vinyl that the corner tool takes for the corner: its thin dark line goes with the step,
            with the seam tool on and off - also when the line runs beside the middle of the step (one line, one
            tool: the seam tool marks nothing of it); a joint or a corner without such a line: nothing is taken out
  hair      the slider of the single hairs: hairs that stick out of the hairdo are repaired (also a dead straight
            one), from the wall as the photo has it; what stays: the fuzz of the outline, a hair that
            runs along it, an eyelash, a dark line that grows out of the lit face, a line that touches nobody, a
            wisp of crossing hairs, a thread at the clothes, a cable (also one crossed by hairs), a pole that goes
            on beyond the searched zone or to the top of the frame, and the person;
            the lower the slider, the longer a hair must be, and a higher position never takes less; dark and
            light hairs, a close-up; at 0 nothing is looked for; in the big window a light refresh and a full
            recompute give the frame of that slider value
  fallback  an error of the GPU costs one run, not the session (since 4.10.0): the processor finishes the fill the
            GPU refused, with the same pixels and with all processors but one; the answer says where the fill ran
            and why; the next run asks the GPU again; when the processor fails too, the error comes out; the
            silhouette network follows the same rule
  fastwin   the fast window (since 4.10.0): a start request that asks for pictures of the working size gets them,
            also with the automatic preset and after a stroke; without the request the pictures are the large
            ones; an Apply that computes the real frame says what its AI fill took and where it ran
  mix       the mixer brush (since 4.12.0): the open backdrop is blended towards a smooth copy of itself - about
            half of the grain and of the blotches at 50, the blotches gone at 100 while a share of the grain
            always stays; the person, the gear, the shadow and protected smoke are not brushed over, the slow light
            stays; switched off it changes nothing; in the window another strength re-uses the smooth copy, Apply
            computes the frame anew, the light refresh shows the brush
  restart   the newest values win (since 4.12.0): a recompute the window waits for stops as soon as a newer one is
            asked for, answers "superseded" and leaves the session as it was; the newer run gives the frame of a
            run that was never disturbed and re-uses the stages the stopped one had finished; a request
            overtaken while it waited computes nothing; a light refresh gives way the same way; a brush stroke
            stops nothing
  stands    the tick "remove the stands" (since 4.13.0) takes what can be taken whole - the thin and dark, the large
            and black - and leaves the hard edge of a person's shadow, a thin shadow, a grey panel; the place of a
            removed stand is treated as plain backdrop afterwards
  haze      smoke and the tools that even the tone (since 4.13.0): a wall-floor line seen through smoke only is no
            corner; next to a dense cloud the corner, the stains and the mixer brush fade out before the cloud
  depth     "depth" of the corner tool (since 4.14.0): a wider cove - a dark belt of far floor takes the tone
            around it, the tone of a lit floor is carried up a dark wall; the floor next to the camera, the far
            wall and the person stay; nothing without a corner or without the corner tool
  bigfill   what is too large for the network (since 4.14.0): a black curtain at the border is marked whole and
            its place gets the wall beside it, continued - tone, a shadow that ran into it, grain - where a
            network that paints too light is no longer asked; what is thin stays the network's
  border    what stands at the border goes whole (since 4.15.0): the lit side of a softbox between its black
            body and the border, black on a dark wall, a light panel right beside a taken flag, the black foot
            of a stand on a dark floor, the parquet beyond the sheet - not a pool of warm light, not a bench the
            person leans on, not the wall behind a free pole; the wall is continued from backdrop only; a strip
            along the person is the person's, a stain and a crumb beside it are not
  things    the things of the scene («Предмети», since 4.22.0): the tick "remove the stands" takes away what the
            matting network draws apart from the person - a cake on the floor with the stand; "keepThings"
            keeps what stands free and is no stand (not a softbox on a pole, not a thing cut by the border or
            leaning on gear), one clicked point ("thingFlips") keeps or takes away exactly the piece under it;
            a kept thing is left alone by every later stage, like the person; nothing changes without the tick
  click     ...in the big window: what a click of the tool «Предмет» is answered (POST /session/thing), the
            light preview shows the thing kept or gone, Apply gives the layer of a full recompute; a clicked
            thing costs the search again, never the person or the maps

Part 3 - the program around the engine:
  server    settings migration, binary packets, one version everywhere; the name a person reads has no 2 (since
            4.8.0), layers of older versions are still recognised, the plugin icon is opaque; no id / port /
            url scheme / task / data folder shared with the original program (both can run side by side)
  plugin    plugin settings migration and the behaviour of the big window (needs Node.js; the window test
            also needs the jsdom package), the .ccx package and the download archive CleanVinylPro2.zip being
            up to date, CRLF line endings of the .bat files

Part 4 - installing (tests/install_checks.py; needs nothing but Python):
  folders   folders.ini (shared folders for the AI models, Python and its libraries): read alike by Python and by
            install_windows.bat; the models are found in the shared folder, copied before they are downloaded
  install   server/setup_env.py really run in an imitated PC: libraries once in the shared folder, a second copy
            of the program needs no pip, a moved Python is re-linked, libraries of the old program are re-used
  bat       the .bat files read the way cmd.exe reads them (they cannot be run without Windows)

The comparisons with v3.2.1 use the files of the original program kept in tests/baseline_v321 (engine.py, server.py
and a few more, exactly as they were; the program itself is no longer in the repository).
"""
import base64
import contextlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import types
import warnings

sys.dont_write_bytecode = True  # keep the repository free of __pycache__ folders

import cv2  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402
import install_checks as IC  # noqa: E402

# The seam detector (unchanged since v3.2.1) averages an empty selection on some frames; NumPy reports that
# as a RuntimeWarning in both versions. It is not what these checks are about.
warnings.filterwarnings("ignore", category=RuntimeWarning)

FULL = "--full" in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith("-")]
E = H.load_engine()
E_OLD, SRV_OLD = H.load_baseline()
# The address the plugin calls. The server answers only a caller that names this computer in "Host" (4.21.0), so the
# test client must not come as its default "testserver".
SRV_URL = "http://127.0.0.1:18746"
ENG = E.CleanVinylEngine

_results = []


def report(group: str, ok: bool, text: str) -> None:
    _results.append((group, ok))
    print(f"[{'ok' if ok else 'FAIL'}] {group:8s} {text}", flush=True)


def _quiet(fn, *a, **k):
    """Runs fn with the engine's console chatter hidden."""
    real = sys.stdout
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
    try:
        return fn(*a, **k)
    finally:
        sys.stdout.close()
        sys.stdout = real


def _legacy(p: dict) -> dict:
    """The parameters under which the engine must still give the pixels of v3.2.1 (see the header)."""
    return dict(p, speedMode="quality", smokeOn=False, cycCurve=0, dressSmooth=False, scuffs=0, seamJoin=False,
                grainLocal=False, previewQuality=90, gearBody=False, shadowSpots=False, brushSoft=False, previewLong=1080,
                toneEdge=False, cornerHair=False, strayHair=0, mixOn=False, bigFill=False, srcNear=False, borderReach=False)


def _legacy_window(p: dict) -> dict:
    """
    The legacy regime for the interactive window: also without the background blur. With any stage that works on
    the whole backdrop the layer covers the whole backdrop; the window then shows what was found and repaired apart
    from what is only evened, and repairs a brush stroke there - on purpose, see check_mask. (The blur itself is
    still compared with v3.2.1 by the one-shot checks.)
    """
    return dict(_legacy(p), blur=0)


def _same_stats(a: dict, b: dict) -> bool:
    skip = ("elapsed_ms", "reused_stages", "timing")
    return all(a[k] == b.get(k) for k in a if k not in skip)


# ----------------------------------------------------------------------------------------------------------------------
def check_convert():
    bad = []
    u8 = np.arange(256, dtype=np.uint8).reshape(16, 16)
    u16 = np.arange(65536, dtype=np.uint16).reshape(256, 256)
    for arr, ps in ((u8, 255.0), (u16, 32768.0)):
        unit_ref = np.clip(arr.astype(np.float32) * (1.0 / ps), 0.0, 1.0)
        if not np.array_equal(ENG._to_unit_f32(arr, ps), unit_ref):
            bad.append(f"_to_unit_f32 {arr.dtype}")
        if not np.array_equal(ENG._to_analysis_u8(arr, ps), np.clip(unit_ref * 255.0 + 0.5, 0, 255).astype(np.uint8)):
            bad.append(f"_to_analysis_u8 {arr.dtype}")
        # the formula the session code used before: (x / ps) * 255 + 0.5
        if not np.array_equal(ENG._to_analysis_u8(arr, ps), np.clip((arr.astype(np.float32) / ps) * 255.0 + 0.5, 0, 255).astype(np.uint8)):
            bad.append(f"_to_analysis_u8 (session formula) {arr.dtype}")

    rng = np.random.default_rng(0)
    for dt, ps in ((np.uint8, 255.0), (np.uint16, 32768.0)):
        ties = (np.arange(int(ps)) + 0.5) / ps
        vals = np.concatenate([rng.random(400_000), ties, [-0.5, -1e-9, 0.0, 1.0, 1.0000001, 1.7, 3.0]])
        for ftype in (np.float32, np.float64):
            x = vals.astype(ftype).reshape(-1, 1)
            ref = np.clip(np.round(x * ps), 0, ps).astype(dt)
            if not np.array_equal(ENG._quantize_unit(x.copy(), ps, dt), ref):
                bad.append(f"_quantize_unit {np.dtype(ftype).name}->{np.dtype(dt).name}")
    x = rng.random((300, 7)).astype(np.float64)  # layer mask of a 16-bit document: float64 alpha -> uint8
    if not np.array_equal(ENG._quantize_unit(x.copy(), 255.0, np.uint8), np.clip(np.round(x * 255.0), 0, 255).astype(np.uint8)):
        bad.append("_quantize_unit float64->uint8 mask")

    for dt in (np.uint8, np.uint16):
        rgba = rng.integers(0, 256, (37, 53, 4)).astype(dt)
        if not np.array_equal(ENG._rgb_planes(rgba), rgba[:, :, :3]):
            bad.append(f"_rgb_planes {np.dtype(dt).name}")
        ro = rgba.copy()
        ro.setflags(write=False)
        ENG._rgb_planes(ro)

    for trial in range(40):  # 128px cell detection of the heal blend
        h, w = int(rng.integers(1, 700)), int(rng.integers(1, 900))
        a = np.zeros((h, w), np.float32)
        for _ in range(int(rng.integers(0, 6))):
            a[int(rng.integers(0, h)), int(rng.integers(0, w))] = float(rng.choice([1.0, 0.5, 0.0015, 0.0025]))
        cells, bbox = ENG._heal_cells(a)
        ref_cells = [(y, min(h, y + 128), x, min(w, x + 128)) for y in range(0, h, 128) for x in range(0, w, 128)
                     if (a[y:y + 128, x:x + 128] > 0).any()]
        ys, xs = np.where(a > 0.002)
        ref_bbox = (int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1) if ys.size else None
        if cells != ref_cells or bbox != ref_bbox:
            bad.append(f"_heal_cells trial {trial}")
            break
    report("convert", not bad, "pixel conversions and cell detection match the NumPy formulas" if not bad else f"differences: {bad}")


# ----------------------------------------------------------------------------------------------------------------------
SIZES = [(2000, 1500), (1500, 2000), (1777, 1333), (640, 480), (300, 200), (2600, 1731), (1024, 1024), (129, 257), (3000, 2000)]


def _rand_params(rng):
    p = dict(H.STD)
    p["speedMode"] = str(rng.choice(["fast", "quality"]))
    for k, lo, hi in (("spots", 0, 100), ("scuffs", 0, 100), ("blur", 0, 60), ("cycCurve", 0, 80), ("feather", 0, 100),
                      ("seam", 0, 100), ("edge", 0, 100), ("smoke", 0, 100), ("grain", 0, 100), ("master", 60, 200),
                      ("dressStrength", 0, 100)):
        r = rng.random()
        if k in ("blur", "cycCurve") and r < 0.5:
            p[k] = 0
        elif k in ("spots", "scuffs", "grain") and r < 0.12:
            p[k] = 0
        elif r < 0.75 or k in ("blur", "cycCurve"):
            p[k] = int(rng.integers(lo, hi + 1))
    for k, pr in (("seamOn", 0.8), ("smokeOn", 0.8), ("shadow", 0.8), ("removeStands", 0.3), ("fracFine", 0.85),
                  ("fracMed", 0.85), ("fracLarge", 0.85), ("dressSmooth", 0.25)):
        p[k] = bool(rng.random() < pr)
    p["cleanPasses"] = 2 if rng.random() < 0.25 else 1
    return p


def _mutate(p, rng):
    p = dict(p)
    for _ in range(int(rng.integers(1, 4))):
        k = str(rng.choice(["spots", "scuffs", "blur", "cycCurve", "feather", "seam", "edge", "smoke", "grain", "master",
                            "seamOn", "smokeOn", "shadow", "removeStands", "fracFine", "fracMed", "fracLarge",
                            "cleanPasses", "speedMode", "autoFractions", "same", "blur", "cycCurve", "scuffs", "blur",
                            "feather", "spots", "smokeAuto", "seamJoin", "cycCurve", "scuffs", "smokeFaint"]))
        if k == "same":
            continue
        if k in ("seamOn", "smokeOn", "shadow", "removeStands", "fracFine", "fracMed", "fracLarge", "autoFractions",
                 "smokeAuto", "seamJoin", "smokeFaint"):
            p[k] = not bool(p.get(k, False))
        elif k == "cleanPasses":
            p[k] = 3 - int(p.get(k, 1))
        elif k == "speedMode":
            p[k] = "quality" if p.get(k) == "fast" else "fast"
        elif k == "master":
            p[k] = int(rng.choice([60, 100, 100, 130, 200]))
        elif k in ("blur", "cycCurve"):
            p[k] = int(rng.choice([0, 0, 10, 25, 40, 70]))
        else:
            p[k] = int(rng.integers(0, 101))
    # The mixer brush (4.12.0) takes part in the walks with random numbers of its own: the steps of the other keys
    # stay the ones every earlier version was checked with. (With two more keys in the list above the walk of
    # `quick` came to "Сліди" at 6 %, where the mask picture of a light refresh differs from the exact one - a
    # difference of the «Маска» view that is as old as the light refresh; see AGENTS.md, known limits.)
    # (they are drawn from where the walk stands, without moving it on: the same in a single group and in a full run)
    own = np.random.default_rng(int(rng.bit_generator.state["state"]["state"]) % (2 ** 63))
    roll = int(own.integers(0, 5))
    if roll == 0:
        p["mixOn"] = not bool(p.get("mixOn", False))
    elif roll == 1:
        p["mix"] = int(own.integers(0, 101))
    elif roll == 2:
        p["cycDepth"] = int(own.integers(0, 101))      # 4.14.0, on the same terms: "depth" of the corner tool...
    elif roll == 3:
        p["bigFill"] = not bool(p.get("bigFill", True))  # ...and the wall continued into what is too large for the network
    return p


def _rand_selection(rng, w, h, bit16):
    kind = str(rng.choice(["none", "none", "small", "large", "soft", "empty"]))
    if kind == "none":
        return None
    sel = np.zeros((h, w), np.uint8)
    if kind == "small":
        x0, y0 = int(rng.integers(0, int(w * 0.7))), int(rng.integers(int(h * 0.5), int(h * 0.85)))
        sel[y0:y0 + max(4, h // 8), x0:x0 + max(4, w // 6)] = 255
    elif kind == "large":
        sel[h // 10:, : int(w * 0.9)] = 255
    elif kind == "soft":
        cv2.circle(sel, (w // 3, int(h * 0.75)), max(6, min(w, h) // 5), 255, -1)
        sel = cv2.GaussianBlur(sel, (0, 0), max(1.0, min(w, h) / 60))
    if bit16 and rng.random() < 0.5:
        sel = sel.astype(np.uint16) * 128
    return sel


def check_process():
    if E_OLD is None:
        report("process", True, "SKIPPED - v3.2.1 is not available (tests/baseline_v321 is missing)")
        return
    rng = np.random.default_rng(1000)
    n_cases = 60 if FULL else 14
    bad = []
    t_old = t_new = 0.0
    for ci in range(n_cases):
        w, h = SIZES[int(rng.integers(0, len(SIZES)))]
        bit16, rgba, lowkey = bool(rng.random() < 0.4), bool(rng.random() < 0.5), bool(rng.random() < 0.3)
        img, sil = H.make_studio_image(w, h, n_dust=int(rng.integers(0, 160)), n_hair=int(rng.integers(0, 14)),
                                       seed=int(rng.integers(0, 10 ** 6)), bit16=bit16, rgba=rgba, lowkey=lowkey)
        if rng.random() < 0.15:
            sil = np.zeros_like(sil)  # nobody in the frame
        params = _legacy(_rand_params(rng))
        sel = _rand_selection(rng, w, h, bit16)
        kw = {}
        custom = str(rng.choice(["none", "none", "none", "fg", "heal", "both"]))
        if custom in ("fg", "both"):
            kw["custom_fg_mask"] = (cv2.resize(sil, (w, h)) * 255).astype(np.uint8)
        if custom in ("heal", "both"):
            hm = np.zeros((h, w), np.uint8)
            for _ in range(int(rng.integers(0, 9))):
                cv2.circle(hm, (int(rng.integers(0, w)), int(rng.integers(0, h))), int(rng.integers(2, max(3, min(w, h) // 10))), 255, -1)
            kw["custom_heal_mask"] = hm
        outs = []
        for mod in (E_OLD, E):
            eng = H.make_engine(mod, sil)
            src = img.copy()
            src.setflags(write=False)  # the server hands over a read-only view of the request body
            oc = {}
            t0 = time.perf_counter()
            res, st = _quiet(eng.process, src, 16 if bit16 else 8, dict(params),
                             selection_alpha=None if sel is None else sel.copy(), out_cache=oc,
                             **{k: v.copy() for k, v in kw.items()})
            dt = time.perf_counter() - t0
            if mod is E:
                t_new += dt
            else:
                t_old += dt
            outs.append((res, st, oc, eng.lama_sess.calls))
        (r0, s0, c0, l0), (r1, s1, c1, l1) = outs
        # (the current engine may hand over more than v3.2.1 did; what v3.2.1 handed over must be the same)
        same_oc = set(c0) <= set(c1) and all(
            np.array_equal(c0[k], c1[k]) if isinstance(c0[k], np.ndarray) else c0[k] == c1[k] for k in c0)
        if not (np.array_equal(r0, r1) and _same_stats(s0, s1) and same_oc and l0 == l1):
            bad.append(f"case {ci}: {w}x{h} {'16' if bit16 else '8'}-bit {'RGBA' if rgba else 'RGB'} {params}")
    report("process", not bad, f"{n_cases} random one-shot cleans (legacy regime) identical to v3.2.1 "
                               f"(time {t_old:.1f}s -> {t_new:.1f}s)" if not bad else "DIFFERENT:\n  " + "\n  ".join(bad))


def check_stage():
    rng = np.random.default_rng(2000)
    bad = []
    steps = reused = 0
    for (w, h, bit16, rgba) in ([(2000, 1500, False, False), (1500, 2000, True, True)] + ([(2600, 1731, False, True)] if FULL else [])):
        img, sil = H.make_studio_image(w, h, seed=w, bit16=bit16, rgba=rgba)
        fg_raw = np.clip(sil * 255.0, 0, 255).astype(np.uint8)
        sel = None
        if rgba:
            sel = np.zeros((h, w), np.uint8)
            sel[h // 3:, : int(w * 0.8)] = 255
        eng = H.make_engine(E, sil)
        cache: dict = {}
        p = dict(H.STD, speedMode="fast")
        for step in range(24 if FULL else 12):
            if step:
                p = _mutate(p, rng)
            p["dressSmooth"] = False
            a, sa = _quiet(eng.process, img, 16 if bit16 else 8, dict(p), selection_alpha=sel, cached_fg_raw_1024=fg_raw, stage_cache=cache)
            b, sb = _quiet(eng.process, img, 16 if bit16 else 8, dict(p), selection_alpha=sel, cached_fg_raw_1024=fg_raw)
            steps += 1
            reused += len(sa["reused_stages"])
            if not (np.array_equal(a, b) and _same_stats(sa, sb)):
                bad.append(f"{w}x{h} step {step} reused={sa['reused_stages']} params={p}")
        # same parameters again -> everything cached, still identical
        a, sa = _quiet(eng.process, img, 16 if bit16 else 8, dict(p), selection_alpha=sel, cached_fg_raw_1024=fg_raw, stage_cache=cache)
        if not np.array_equal(a, b) or "heal" not in sa["reused_stages"]:
            bad.append(f"{w}x{h} repeat call reused={sa['reused_stages']}")
    report("stage", not bad, f"{steps} recomputes with the stage cache identical to full recomputes "
                             f"({reused} stages re-used)" if not bad else "DIFFERENT:\n  " + "\n  ".join(bad))


def _count_full_frames(eng):
    """Counts how many times the engine computes the real, full-size cleaned frame."""
    counter = {"n": 0}
    real = eng.process

    def counted(*a, **k):
        if k.get("analysis") is None and not k.get("analysis_only", False):
            counter["n"] += 1
        return real(*a, **k)

    eng.process = counted
    return counter


def check_quick():
    """
    The big window after the "light preview" change. Two engines get the same frame and the same actions:
      A (new way): every slider change only refreshes the preview (quick=True); the real frame is computed at Apply;
      B (old way): every slider change recomputes the real frame at once.
    Both must hand Photoshop exactly the same layer.
    """
    rng = np.random.default_rng(7100)
    bad = []
    n_steps = n_apply = n_quick = 0
    worst_col = worst_mask = 0.0
    worst_person = -1.0
    frames = [(2600, 1800, False, False, False), (1800, 2600, True, True, True)] + ([(3000, 2000, False, True, False)] if FULL else [])
    for (w, h, bit16, rgba, with_sel) in frames:
        img, sil = H.make_studio_image(w, h, seed=w + 7, bit16=bit16, rgba=rgba)
        bd = 16 if bit16 else 8
        sel = None
        if with_sel:
            sel = np.zeros((h, w), np.uint16 if bit16 else np.uint8)
            sel[h // 3:, : int(w * 0.85)] = 32768 if bit16 else 255
        A, B = H.make_engine(E, sil), H.make_engine(E, sil)
        full_a, full_b = _count_full_frames(A), _count_full_frames(B)
        p = dict(H.STD, speedMode="fast", cycCurve=40, dressSmooth=True, dressStrength=50, autoFractions=True)
        ra = _quiet(A.start_session, img, bd, dict(p), sel)
        rb = _quiet(B.start_session, img, bd, dict(p), sel)
        sa_id, sb_id = ra["session_id"], rb["session_id"]
        if A._active_session.get("proxy") is None:
            bad.append(f"{w}x{h}: no reduced copy was prepared for the light preview")
            continue
        tag = f"{w}x{h}/{bd}bit"

        def apply_both(label, params_for_a=None):
            nonlocal n_apply
            n_apply += 1
            oa, ma, sta = _quiet(A.apply_session, sa_id, 90.0, True, True, 50.0, None, params_for_a)
            ob, mb, stb = _quiet(B.apply_session, sb_id, 90.0, True, True, 50.0)
            if not (np.array_equal(oa, ob) and np.array_equal(ma, mb)):
                bad.append(f"{tag} {label}: the applied layer differs from the old way")
            if not np.array_equal(A._active_session["cleaned_base_rgba"], B._active_session["cleaned_base_rgba"]):
                bad.append(f"{tag} {label}: the real frame after Apply differs from the old way")
            return sta, stb

        # ---- 1. sliders, brush, eraser, then Apply: same layer as the old way
        for step in range(14 if FULL else 9):
            p = _mutate(p, rng)
            p["dressSmooth"], p["dressStrength"] = True, 50
            base_before = full_a["n"]
            qa = _quiet(A.recompute_session, sa_id, dict(p), True, None, True)
            qb = _quiet(B.recompute_session, sb_id, dict(p), True, None, False)
            n_steps += 1
            light = int(p.get("cleanPasses", 1)) < 2
            if qa["quick"] is not light or qb["quick"] is not False:
                bad.append(f"{tag} step {step}: answer quick={qa['quick']}/{qb['quick']}, expected {light}/False")
            if light:
                n_quick += 1
                if full_a["n"] != base_before:
                    bad.append(f"{tag} step {step}: a light refresh computed the real frame")
                sa, sb = A._active_session, B._active_session
                col = np.abs(sa["clean_base_small_bgr"].astype(np.int16) - sb["clean_base_small_bgr"].astype(np.int16))
                msk = np.abs(sa["auto_mask_small_u8"].astype(np.int16) - sb["auto_mask_small_u8"].astype(np.int16))
                worst_col, worst_mask = max(worst_col, float(col.mean())), max(worst_mask, float(msk.mean()))
                if col.mean() > 0.6 or np.percentile(col, 99) > 2 or msk.mean() > 3.0:
                    bad.append(f"{tag} step {step}: light preview is far from the exact one (colour mean {col.mean():.2f}, "
                               f"p99 {np.percentile(col, 99):.0f}; mask mean {msk.mean():.2f}) params={p}")
                # The person is not cleaned, so in the preview it must stay as sharp as in the original picture
                # (the clothing preview shows exactly these pixels). The exact preview is the yardstick.
                core = cv2.resize(sb["core_mask_u8"], (sa["preview_w"], sa["preview_h"]), interpolation=cv2.INTER_AREA) > 128
                if np.any(core):
                    orig_core = sa["orig_small_bgr"].astype(np.int16)[core]
                    off_a = float(np.abs(sa["clean_base_small_bgr"].astype(np.int16)[core] - orig_core).mean())
                    off_b = float(np.abs(sb["clean_base_small_bgr"].astype(np.int16)[core] - orig_core).mean())
                    worst_person = max(worst_person, off_a - off_b)
                    if off_a > off_b + 0.1:
                        bad.append(f"{tag} step {step}: the person in the light preview is off by {off_a:.2f} levels (exact preview: {off_b:.2f})")
            if qa["auto_fractions"] != qb["auto_fractions"]:
                bad.append(f"{tag} step {step}: automatic fractions differ")
            if step % 3 == 1:
                pts = [{"x": float(rng.uniform(0.1, 0.9)), "y": float(rng.uniform(0.1, 0.9)), "norm": 1} for _ in range(int(rng.integers(1, 4)))]
                erase = bool(rng.random() < 0.5)
                radius = float(rng.integers(12, 40))
                for eng_, sid_ in ((A, sa_id), (B, sb_id)):
                    eng_.edit_session_mask(sid_, "stroke", pts, radius, erase=erase, dress_smooth=True, dress_strength=50.0)
            if step % 4 == 3:
                before = full_a["n"]
                sta, _ = apply_both(f"apply after step {step}")
                if light and not (sta["recomputed"] is True and full_a["n"] == before + 1):
                    bad.append(f"{tag} step {step}: Apply after light refreshes must compute the real frame exactly once")
                before = full_a["n"]
                sta, _ = apply_both(f"second apply after step {step}")
                if sta["recomputed"] is not False or full_a["n"] != before:
                    bad.append(f"{tag} step {step}: a second Apply computed the real frame again")

        # ---- 2. sliders moved with no refresh at all: Apply carries the values
        for k in range(3):
            p = _mutate(_mutate(p, rng), rng)
            p["dressSmooth"], p["dressStrength"] = True, 50
            _quiet(B.recompute_session, sb_id, dict(p), True, None, False)
            before = full_a["n"]
            sta, _ = apply_both(f"apply with new settings #{k}", dict(p))
            if full_a["n"] - before > 1:
                bad.append(f"{tag} apply with new settings #{k}: more than one full computation")
            same = dict(p, dressStrength=77, dressSmooth=False, someUnknownKey=5)
            before = full_a["n"]
            sta, _ = apply_both(f"apply with the same settings #{k}", same)
            if sta["recomputed"] is not False or full_a["n"] != before:
                bad.append(f"{tag} apply with the same settings #{k}: the real frame was computed again")

        # ---- 3. the cost promise, counted
        if full_b["n"] <= full_a["n"]:
            bad.append(f"{tag}: the new way computed the real frame {full_a['n']} times, the old way {full_b['n']} times")

        # ---- 4. "invert + brush" makes the mask the user's own drawing: Apply must use exactly the one on screen
        p = dict(H.STD, speedMode="fast", spots=88, cycCurve=30)
        _quiet(A.recompute_session, sa_id, dict(p), False, None, True)
        A.edit_session_mask(sa_id, "invert")
        A.edit_session_mask(sa_id, "stroke", [{"x": 0.3, "y": 0.5, "norm": 1}, {"x": 0.5, "y": 0.55, "norm": 1}], 30.0, erase=False)
        shown = A._compute_effective_mask_small(A._active_session).copy()
        _, mask_a, sta = _quiet(A.apply_session, sa_id, 100.0, True, False, 0.0)
        n_apply += 1
        after = A._compute_effective_mask_small(A._active_session)
        ref = cv2.resize(shown, (w, h), interpolation=cv2.INTER_LINEAR)
        if sta["recomputed"] is not True or not np.array_equal(shown, after) or np.abs(mask_a.astype(np.int16) - ref.astype(np.int16)).max() > 1:
            bad.append(f"{tag}: after invert + brush the applied mask is not the one shown")
        A.close_session(sa_id)
        B.close_session(sb_id)

    # ---- 5. where there is no light way, the server says so and does the full recompute
    img, sil = H.make_studio_image(1500, 1000, seed=5)
    S = H.make_engine(E, sil)
    r = _quiet(S.start_session, img, 8, dict(H.STD, speedMode="fast"))
    q = _quiet(S.recompute_session, r["session_id"], dict(H.STD, speedMode="fast", blur=30), True, None, True)
    if S._active_session.get("proxy") is not None or q["quick"] is not False or S._active_session.get("base_stale"):
        bad.append("small frame: must be recomputed in full and say quick=False")

    # ---- 6. Apply notices every setting of the clean, and only those
    sig = ENG._clean_signature
    ref = sig(dict(H.STD, speedMode="fast"))
    for key, val in (("spots", 76), ("scuffs", 64), ("blur", 1), ("cycCurve", 1), ("feather", 61), ("seamOn", False), ("seam", 84),
                     ("edge", 71), ("smokeOn", False), ("smoke", 81), ("grain", 89), ("shadow", False), ("removeStands", True),
                     ("master", 101), ("speedMode", "quality"), ("fracFine", False), ("fracMed", False), ("fracLarge", False),
                     ("cleanPasses", 2), ("strayHair", 1), ("toneEdge", False), ("cornerHair", False)):
        changed = dict(H.STD, speedMode="fast")
        changed[key] = val
        if sig(changed) == ref:
            bad.append(f"Apply would not notice a change of '{key}'")
    for key, val in (("dressSmooth", True), ("dressStrength", 99), ("autoFractions", True), ("unknown", 1), ("master", 60), ("spots", 75.0)):
        changed = dict(H.STD, speedMode="fast")
        changed[key] = val
        if sig(changed) != ref:
            bad.append(f"Apply would recompute for '{key}', which does not change the clean")
    import inspect
    read_by_process = set(re.findall(r'params\.get\("(\w+)"', inspect.getsource(ENG.process)))
    in_signature = set(re.findall(r'(?:p\.get|fl)\("(\w+)"', inspect.getsource(sig)))
    missing = read_by_process - in_signature - {"dressSmooth", "dressStrength"}
    if missing or not read_by_process:
        bad.append(f"settings read by process() but unknown to Apply: {sorted(missing)}")

    _quick_takes_real_repair(bad)

    report("quick", not bad,
           f"{n_steps} slider steps ({n_quick} light refreshes) + {n_apply} applies: same layer as full recomputes after every step; "
           f"a light refresh never computes the real frame, Apply computes it once; light preview differs from the exact one by "
           f"<= {worst_col:.2f} levels (mask <= {worst_mask:.2f})" if not bad else "DIFFERENT:\n  " + "\n  ".join(bad))


# ("dress_s", the clothing mask, is built differently on purpose - see check_dress)
SESSION_ARRAYS = ["cleaned_base_rgba", "auto_mask_small_u8", "clean_paint_small_bgr", "clean_base_small_bgr", "user_paint_u8",
                  "user_erase_u8", "core_mask_u8", "orig_small_bgr", "fg_raw_1024", "img_rgba_orig"]


def _session_state_diff(eo, en):
    so, sn = eo._active_session, en._active_session
    bad = [k for k in SESSION_ARRAYS if (so.get(k) is None) != (sn.get(k) is None) or (so.get(k) is not None and not np.array_equal(so[k], sn[k]))]
    if bool(so.get("inverted")) != bool(sn.get("inverted")):
        bad.append("inverted")
    if so["params"] != sn["params"]:
        bad.append("params")
    return bad


def _response_diff(ro, rn):
    bad = []
    for k in ro:
        if k in ("mask_png_b64", "session_id"):  # the unused mask PNG is no longer sent
            continue
        if k == "stats":
            if not _same_stats(ro[k], rn[k]):
                bad.append("stats")
        elif ro[k] != rn.get(k):
            bad.append(k)
    return bad


def check_session():
    if E_OLD is None:
        report("session", True, "SKIPPED - v3.2.1 is not available (tests/baseline_v321 is missing)")
        return
    rng = np.random.default_rng(5000)
    bad = []
    n_steps = n_apply = 0
    t_old = t_new = 0.0
    for qi in range(8 if FULL else 3):
        w, h = [(2000, 1500), (1500, 2000), (1777, 1333), (2600, 1731), (900, 700)][int(rng.integers(0, 5))]
        bit16, rgba, lowkey = bool(rng.random() < 0.4), bool(rng.random() < 0.6), bool(rng.random() < 0.3)
        img, sil = H.make_studio_image(w, h, n_dust=int(rng.integers(20, 150)), n_hair=int(rng.integers(0, 12)),
                                       seed=int(rng.integers(0, 10 ** 6)), bit16=bit16, rgba=rgba, lowkey=lowkey)
        sel = None
        if rng.random() < 0.3:
            sel = np.zeros((h, w), np.uint8)
            sel[h // 3:, : int(w * 0.8)] = 255
        p = _legacy_window(dict(H.STD, autoFractions=bool(rng.random() < 0.6)))
        eo, en = H.make_engine(E_OLD, sil), H.make_engine(E, sil)
        src = img.copy()
        src.setflags(write=False)
        bd = 16 if bit16 else 8
        t0 = time.perf_counter()
        ro = _quiet(eo.start_session, src, bd, dict(p), selection_alpha=None if sel is None else sel.copy())
        t1 = time.perf_counter()
        rn = _quiet(en.start_session, src, bd, dict(p), selection_alpha=None if sel is None else sel.copy())
        t_old, t_new = t_old + t1 - t0, t_new + time.perf_counter() - t1
        d = _response_diff(ro, rn) + _session_state_diff(eo, en)
        n_steps += 1
        if d:
            bad.append(f"sequence {qi} start: {d}")
        so, sn = ro["session_id"], rn["session_id"]
        sent = dict(p)
        for oi in range(18 if FULL else 12):
            op = str(rng.choice(["recompute", "recompute", "recompute", "paint", "paint", "erase", "fill", "clear",
                                 "invert", "reset_auto", "dress", "apply", "apply"]))
            d = []
            if op == "recompute":
                sent = _legacy_window(_mutate(sent, rng))
                keep = bool(rng.random() < 0.8)
                t0 = time.perf_counter()
                ro = _quiet(eo.recompute_session, so, dict(sent), keep)
                t1 = time.perf_counter()
                rn = _quiet(en.recompute_session, sn, dict(sent), keep)
                t_old, t_new = t_old + t1 - t0, t_new + time.perf_counter() - t1
                d = _response_diff(ro, rn) + _session_state_diff(eo, en)
            elif op in ("paint", "erase"):
                pts = [{"x": float(rng.random()), "y": float(rng.random()), "norm": 1} for _ in range(int(rng.integers(1, 6)))]
                rad, ds = float(rng.integers(4, 60)), False
                ro = eo.edit_session_mask(so, "stroke", pts, rad, erase=(op == "erase"), dress_smooth=ds, dress_strength=50.0)
                rn = en.edit_session_mask(sn, "stroke", pts, rad, erase=(op == "erase"), dress_smooth=ds, dress_strength=50.0)
                d = _response_diff(ro, rn) + _session_state_diff(eo, en)
            elif op in ("fill", "clear", "invert", "reset_auto"):
                d = _response_diff(eo.edit_session_mask(so, op), en.edit_session_mask(sn, op)) + _session_state_diff(eo, en)
            elif op == "dress":
                val = float(rng.integers(0, 100))
                d = _response_diff(eo.dress_preview_session(so, False, val), en.dress_preview_session(sn, False, val))
            else:
                mk, ds = bool(rng.random() < 0.5), False
                val, blend = float(rng.integers(10, 100)), float(rng.integers(0, 101))
                with H.fixed_fast_inpaint(eo):  # v3.2.1 with only the white-patch line corrected
                    oo, mo, sto = _quiet(eo.apply_session, so, blend, mk, ds, val)
                on_, mn, stn = _quiet(en.apply_session, sn, blend, mk, ds, val)
                n_apply += 1
                if not np.array_equal(oo, on_):
                    d.append("layer pixels")
                if (mo is None) != (mn is None) or (mo is not None and not np.array_equal(mo, mn)):
                    d.append("layer mask")
                d += [k for k in ("changed_px", "make_mask", "dress_smooth", "blend") if sto[k] != stn[k]]
                d += _session_state_diff(eo, en)
            n_steps += 1
            if d:
                bad.append(f"sequence {qi} step {oi} ({op}): {d}")
    report("session", not bad, f"{n_steps} interactive steps ({n_apply} applies, legacy regime) identical to v3.2.1 "
                               f"(open + recompute time {t_old:.1f}s -> {t_new:.1f}s)" if not bad else "DIFFERENT:\n  " + "\n  ".join(bad))


def check_white():
    """Brush a zone the automatic mask did not cover, press Apply in fast mode: the zone must not turn white."""
    img, sil = H.make_studio_image(1500, 1000, n_dust=40, n_hair=3, seed=9)
    counts = {}
    for name, mod in (("v3.2.1", E_OLD), ("current", E)):
        if mod is None:
            continue
        eng = H.make_engine(mod, sil)
        p = dict(H.STD, speedMode="fast", spots=0, scuffs=0, seamOn=False)  # empty automatic mask
        sid = _quiet(eng.start_session, img, 8, dict(p))["session_id"]
        eng.edit_session_mask(sid, "stroke", [{"x": 0.15, "y": 0.3, "norm": 1}, {"x": 0.3, "y": 0.35, "norm": 1}], 25.0, erase=False)
        out, _, _ = _quiet(eng.apply_session, sid, 100.0, False, False, 45.0)
        zone = out[:, :, 3] > 128
        counts[name] = (int((out[:, :, :3][zone].min(axis=1) >= 250).sum()), int(zone.sum()),
                        float(out[:, :, :3][zone].mean()), float(img[zone].mean()))
    white, total, mean_out, mean_src = counts["current"]
    ok = white == 0 and total > 1000 and abs(mean_out - mean_src) < 12
    extra = f"; v3.2.1 produced {counts['v3.2.1'][0]} white pixels there" if "v3.2.1" in counts else ""
    report("white", ok, f"brushed zone after Apply: {white} white pixels of {total}, brightness {mean_src:.0f} -> {mean_out:.0f}{extra}")


# ----------------------------------------------------------------------------------------------------------------------
# Part 2: what this program does differently from v3.2.1
# ----------------------------------------------------------------------------------------------------------------------
def _comp(src, out):
    """What Photoshop shows after the result layer is put over the photo (8-bit frames), as float levels."""
    a = out[:, :, 3:4].astype(np.float32) / 255.0
    return src[:, :, :3].astype(np.float32) * (1.0 - a) + out[:, :, :3].astype(np.float32) * a


def _step(img, rows, cols, span=12):
    """Largest change of the mean brightness between rows `span` apart inside a column band: a line across it."""
    g = img[rows, cols].astype(np.float32).mean(axis=(1, 2))
    return float(np.abs(g[span:] - g[:-span]).max())


def _plain_frame(w, h, seed=0, person=True):
    """A backdrop without a wall-floor corner (soft lighting only), with the usual 'person' in the middle or empty."""
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    lum = 150.0 * (1.0 - 0.22 * ((xx - 0.5) * 2) ** 2 - 0.15 * ((yy - 0.45) * 2) ** 2) + 25.0 * yy
    img = np.clip(lum[..., None] * np.float32([1.02, 1.0, 0.97]) + rng.standard_normal((h, w, 3)).astype(np.float32) * 1.8, 0, 255).astype(np.uint8)
    _, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    if not person:
        return img, np.zeros_like(sil)
    img[cv2.resize(sil, (w, h)) > 0.5] = (40, 40, 46)
    return img, sil


def _two_line_frame(w, h, level=18.6, upper=0.59, lower=0.77, drop=3.3, lit=14.0, seed=11, noise=1.1, person=(70, 62, 58)):
    """
    A backdrop of brightness `level` with two lines across it:
      at `upper` of the height a faint step - the backdrop right below it is `drop` levels darker and slowly climbs
      back (nine tenths of the step within one percent of the height);
      at `lower` a sharp strong one, `lit` levels up, a little tilted.
    level 18.6, drop 3.3, lit 14: the owner's black backdrop - the upper line is the wall-floor corner (3.4 levels on
    his frame), the lower one the rim of a pool of light, four times as strong.
    A light `level`: the lower line is the corner, the upper one a faint line across the wall.
    Returns (frame, silhouette 1024).
    """
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    fall = 1.0 - 0.10 * ((xx - 0.5) * 2) ** 2
    t = 1.0 / (1.0 + np.exp(-np.clip((yy - upper) * 400.0, -50, 50)))
    below = level - drop + 1.35 * drop * np.clip((yy - upper) / (lower - upper), 0.0, 1.0)
    lum = (level * (1 - t) + below * t) * fall
    edge_y = lower + 0.010 * (xx - 0.5)
    lum = lum + lit * (1.0 / (1.0 + np.exp(-np.clip((yy - edge_y) * 500.0, -50, 50)))) * (1.0 + 0.6 * np.clip((yy - lower) / (1.0 - lower), 0.0, 1.0))
    lum = np.broadcast_to(lum, (h, w)).astype(np.float32)
    img = lum[..., None] * np.float32([1.02, 1.0, 0.97])
    img = img + (rng.standard_normal((h, w, 1)).astype(np.float32) + 0.25 * rng.standard_normal((h, w, 3)).astype(np.float32)) * noise
    _, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    img = np.clip(img, 0, 255)
    img[cv2.resize(sil, (w, h)) > 0.5] = person
    return img.astype(np.uint8), sil


def _across(img, y, cols, gap=0.012, tall=0.02):
    """Mean brightness just below the height `y` minus just above it, in a column band (levels)."""
    h = img.shape[0]
    g = img[:, cols].astype(np.float32).mean(axis=(1, 2))
    return float(g[int(h * (y + gap)):int(h * (y + gap + tall))].mean() - g[int(h * (y - gap - tall)):int(h * (y - gap))].mean())


def check_cyc():
    bad = []
    off = dict(H.STD, spots=0, scuffs=0, seamOn=False, blur=0)
    notes = []
    for (w, h, mode) in ((1500, 2000, "quality"), (2000, 1500, "fast")):
        img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=3)
        eng = H.make_engine(E, sil)
        base = _comp(img, _quiet(eng.process, img, 8, dict(off, speedMode=mode, cycCurve=0))[0])
        rows = slice(int(h * 0.50), int(h * 0.74))  # the corner of this frame is at 0.62 of the height
        bands = [slice(int(w * 0.04), int(w * 0.24)), slice(int(w * 0.76), int(w * 0.96))]
        before = [_step(base, rows, b) for b in bands]
        person = cv2.resize(sil, (w, h)) > 0.9
        for strength, limit in ((30, 0.75), (60, 0.35), (100, 0.30)):
            comp = _comp(img, _quiet(eng.process, img, 8, dict(off, speedMode=mode, cycCurve=strength))[0])
            after = [_step(comp, rows, b) for b in bands]
            if strength == 60:
                notes.append(f"{mode}: step {max(before):.1f} -> {max(after):.1f} levels")
            if max(a / b for a, b in zip(after, before)) > limit:
                bad.append(f"{w}x{h} {mode} strength {strength}: line step {before} -> {after}")
            if float(np.abs(comp - base)[person].max()) > 0.0:
                bad.append(f"{w}x{h} {mode} strength {strength}: the person was changed")
            far = np.r_[0:int(h * 0.12), int(h * 0.985):h]
            if float(np.abs(comp - base)[far].max()) > 0.51:
                bad.append(f"{w}x{h} {mode} strength {strength}: changed far from the corner")
            if float(np.abs(comp - base).max()) > 40.0:
                bad.append(f"{w}x{h} {mode} strength {strength}: a pixel moved by {np.abs(comp - base).max():.0f} levels")
        # the same frame in 16 bit
        img16 = (img.astype(np.uint16) * 128)
        out16 = _quiet(eng.process, img16, 16, dict(off, speedMode=mode, cycCurve=60))[0]
        if out16.dtype != np.uint16 or int(out16[:, :, 3].max()) == 0:
            bad.append(f"{w}x{h} {mode}: 16-bit frame not processed")
        # a backdrop without a corner must stay exactly as it is
        flat, sil2 = _plain_frame(w, h, seed=w)
        eng2 = H.make_engine(E, sil2)
        a0 = _comp(flat, _quiet(eng2.process, flat, 8, dict(off, speedMode=mode, cycCurve=0))[0])
        a1 = _comp(flat, _quiet(eng2.process, flat, 8, dict(off, speedMode=mode, cycCurve=100))[0])
        if float(np.abs(a1 - a0).max()) > 0.0:
            bad.append(f"{w}x{h} {mode}: a frame without a corner was changed by {np.abs(a1 - a0).max():.1f} levels")
    # "Clean inside the selection": the corner goes only when the selection holds the whole line. A selection that
    # holds a part of it must leave the corner alone - a line bent on one side of the selection border only is worse.
    w, h = 1500, 2000
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=3)
    rows = slice(int(h * 0.50), int(h * 0.74))
    left, right = slice(int(w * 0.04), int(w * 0.24)), slice(int(w * 0.76), int(w * 0.96))
    whole = np.zeros((h, w), np.uint8)
    whole[int(h * 0.30):int(h * 0.95)] = 255             # all of the line, most of the frame
    part = np.zeros((h, w), np.uint8)
    part[int(h * 0.30):int(h * 0.95), : int(w * 0.40)] = 255  # only its left end
    eng = H.make_engine(E, sil)
    p60 = dict(off, speedMode="fast", cycCurve=60)
    c_whole = _comp(img, _quiet(eng.process, img, 8, dict(p60), selection_alpha=whole)[0])
    out_part, st_part = _quiet(eng.process, img, 8, dict(p60), selection_alpha=part)
    c_part = _comp(img, out_part)
    before = [_step(img, rows, b) for b in (left, right)]
    after_whole = [_step(c_whole, rows, b) for b in (left, right)]
    after_part = [_step(c_part, rows, b) for b in (left, right)]
    if max(a / b for a, b in zip(after_whole, before)) > 0.40:
        bad.append(f"a selection that holds the whole corner: line step {before} -> {after_whole}")
    if min(a / b for a, b in zip(after_part, before)) < 0.95 or st_part.get("corner_row") is not None or int(out_part[:, :, 3].max()) != 0:
        bad.append(f"a selection that holds a part of the corner must leave it alone: line step {before} -> {after_part}, corner_row {st_part.get('corner_row')}")

    # A black backdrop: the corner is a faint step, and lower on the floor runs something four times as strong and
    # as sharp - the rim of a pool of light, the shadow of a stool. Version 4.5.0 took that for the corner and bent
    # the light there; the corner itself stayed. The corner is the upper line, however faint next to the other.
    # (drop 1.9: as faint to the finder as the corner of the owner's frame, score 0.26)
    sides = (slice(int(w * 0.04), int(w * 0.24)), slice(int(w * 0.76), int(w * 0.96)))
    for drop in (3.3, 1.9):
        dark, sil_d = _two_line_frame(w, h, drop=drop)
        for mode in ("fast", "quality"):
            out, st = _quiet(H.make_engine(E, sil_d).process, dark, 8, dict(off, smokeOn=False, speedMode=mode, cycCurve=65))
            comp = _comp(dark, out)
            row = st.get("corner_row")
            corner = [(_across(dark, 0.59, c), _across(comp, 0.59, c)) for c in sides]
            rim = [(_across(dark, 0.77, c), _across(comp, 0.77, c)) for c in sides]
            if row is None or abs(row - 0.59) > 0.012:
                bad.append(f"black backdrop, corner of {drop} levels at 0.59, rim of a pool of light at 0.77 ({mode}): the corner was looked for at {row}")
            elif max(abs(a) / abs(b) for b, a in corner) > 0.55:
                bad.append(f"black backdrop ({drop} levels, {mode}): the corner step went {corner} (before, after) - not removed")
            if max(abs(a - b) for b, a in rim) > 0.08 * abs(rim[0][0]):
                bad.append(f"black backdrop ({drop} levels, {mode}): the rim of the pool of light was changed: {rim} (before, after)")
            if drop == 3.3 and mode == "fast" and row is not None:
                notes.append(f"black backdrop: faint corner found at {row:.3f} above a rim of light 4x as strong, step {corner[0][0]:.1f} -> {corner[0][1]:.1f}")
    # ...but only where such a faint line can be seen at all. On a light backdrop a line of 5 levels across the wall
    # is nothing next to the corner, and the corner stays the corner (exactly as before).
    light, sil_l = _two_line_frame(w, h, level=150.0, upper=0.45, lower=0.62, drop=5.0, lit=22.0, noise=1.8, person=(40, 40, 46))
    out, st = _quiet(H.make_engine(E, sil_l).process, light, 8, dict(off, smokeOn=False, speedMode="fast", cycCurve=65))
    comp = _comp(light, out)
    row = st.get("corner_row")
    if row is None or abs(row - 0.62) > 0.012 or max(abs(_across(comp, 0.45, c) - _across(light, 0.45, c)) for c in sides) > 0.3:
        bad.append(f"light backdrop with a faint line across the wall at 0.45: the corner (at 0.62) was looked for at {row}")
    report("cyc", not bad, "cyclorama removes the wall-floor line (" + "; ".join(notes) + "), person untouched, no corner -> no change; "
                           "inside a selection only when it holds the whole line" if not bad else "wrong:\n  " + "\n  ".join(bad))


def _depth_frame(kind, w=1500, h=2000):
    """
    The corner of the studio frame (at 0.62 of the height) with the light the "depth" slider is for (4.14.0):
      belt   the far floor lies in grazing light and is darker than the wall; nearer the camera the floor is lit
             (the owner's 1.jpg: wall 69, floor 56 .. 67 over a fifth of the frame height, then 84 .. 140). The
             belt is as long as his - a fifth of the height, further than the plain cove reaches (a sixth);
      pool   a dark wall, and the floor lit right up to it.
    Both with the grain of a camera. Returns (frame, silhouette 1024).
    """
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=41)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    if kind == "belt":
        u = np.clip((y - 0.62) / 0.38 / 0.90, 0.0, 1.0)
        gain = np.where(y > 0.62, 0.68 + 0.52 * u * u * (3.0 - 2.0 * u), 1.0)
    else:
        gain = np.where(y > 0.62, 1.0, 0.45)
    f = img.astype(np.float32) * gain[..., None]
    f += np.random.default_rng(42).normal(0.0, 1.4, (h, w, 1)).astype(np.float32)
    f[person] = img[person]
    return np.clip(f, 0, 255).astype(np.uint8), sil


def check_depth():
    """
    "Глибина" (cycDepth): the cove of the corner tool is wider, so that the tone of the floor is carried up the
    wall and a dark belt of far floor takes the tone of what lies around it - see CORNER_DEPTH_WIDE of engine.py.
    Below the line the wider zone only lifts: the floor next to the camera stays as it was lit.
    """
    bad = []
    w, h = 1500, 2000
    base = dict(H.STD, speedMode="quality", spots=0, scuffs=0, blur=0, seamOn=False, smokeOn=False, cycCurve=65)
    gray = lambda im: im.astype(np.float32).mean(axis=2)  # noqa: E731
    at = lambda prof, a, b: prof[int(a * len(prof)):int(b * len(prof))]  # noqa: E731

    def rows(g):
        """The tone of the backdrop row by row: the darker of the two sides of the frame, away from the person."""
        ww = g.shape[1]
        cols = [np.median(g[:, int(a * ww):int(b * ww)], axis=1) for a, b in ((0.04, 0.24), (0.76, 0.96))]
        return cv2.blur(np.minimum(*cols).reshape(-1, 1).astype(np.float32), (1, 21)).ravel()

    def run(frame, sil, depth, consts=None, **over):
        eng = H.make_engine(E, sil)
        for name_c, value_c in (consts or {}).items():
            setattr(eng, name_c, value_c)
        out, st = _quiet(eng.process, frame, 8, dict(base, cycDepth=depth, **over))
        return _comp(frame, out), st, out

    # ---- a dark belt of far floor between the wall and the lit floor ----
    frame, sil = _depth_frame("belt", w, h)
    person = cv2.resize(sil, (w, h)) > 0.9
    res = {d: run(frame, sil, d) for d in (0, 60, 100)}
    prof = {d: rows(gray(res[d][0])) for d in res}
    p_frame = rows(gray(frame))
    wall = float(at(p_frame, 0.40, 0.56).mean())
    belt = {d: wall - float(at(prof[d], 0.60, 0.80).min()) for d in res}     # how far below the wall the belt lies
    belt_frame = wall - float(at(p_frame, 0.63, 0.80).min())
    if belt_frame < 20.0 or belt[0] < 12.0:
        bad.append(f"the frame of this check must have a belt the plain cove leaves: {belt_frame:.1f} levels below the wall in the frame, {belt[0]:.1f} after the plain cove")
    if belt[60] > 10.5 or belt[100] > 6.5:
        bad.append(f"with depth the belt must take the tone around it: {belt[0]:.1f} levels below the wall at 0, {belt[60]:.1f} at 60, {belt[100]:.1f} at 100")

    # ...over its whole length: from the foot of the wall to the lit floor the tone rises and does not fall back.
    # (Below the line the zone is wider where it lifts - CORNER_DEPTH_FLOOR. With the zone of the plain cove there
    # the far end of a belt as long as this one stays as it was: a dip between the lifted part and the lit floor.
    # The rows of the vinyl seam of this frame are left out, as below.)
    def fall(p):
        seg = np.concatenate([at(p, 0.63, 0.785), at(p, 0.815, 0.86)])
        return float((np.maximum.accumulate(seg) - seg).max())

    falls = {d: fall(prof[d]) for d in res}
    if falls[60] > 1.5 or falls[100] > 1.5:
        bad.append(f"with depth the tone must rise from the foot of the wall to the lit floor without falling back: "
                   f"it falls by {falls[60]:.1f} levels at 60 and by {falls[100]:.1f} at 100 ({falls[0]:.1f} after the plain cove)")
    for d in (60, 100):
        near = float(np.abs(at(prof[d], 0.84, 0.99) - at(prof[0], 0.84, 0.99)).max())
        if near > 1.0:
            bad.append(f"depth {d}: the floor next to the camera must stay as it was lit: moved by {near:.1f} levels")
        if float(np.abs(res[d][0] - res[0][0])[person].max()) > 0.0:
            bad.append(f"depth {d}: the person was changed")
        if res[d][1].get("corner_row") != res[0][1].get("corner_row"):
            bad.append(f"depth {d}: the corner must be found where it was: {res[d][1].get('corner_row')} / {res[0][1].get('corner_row')}")
    far = float(np.abs(at(prof[60], 0.0, 0.18) - at(prof[0], 0.0, 0.18)).max())
    if far > 1.0:
        bad.append(f"depth 60: the wall far above the corner must stay: moved by {far:.1f} levels")
    # What depth adds is one smooth field: no edge where its zones end or change into one another. (The rows of
    # the vinyl seam of this frame are left out: a thin dark line across the floor is part of the tone of its rows,
    # and the wider cove lifts it a little - 3 of its 16 levels here.)
    added = cv2.blur(gray(res[60][0]) - gray(res[0][0]), (9, 9))
    edge = 0.0
    for r0, r1 in ((0.30, 0.785), (0.815, 0.99)):
        for cols in (slice(0, int(0.30 * w)), slice(int(0.70 * w), w)):
            part = added[int(r0 * h):int(r1 * h), cols]
            edge = max(edge, float(np.abs(np.diff(part, axis=0)).max()), float(np.abs(np.diff(part, axis=1)).max()))
    if edge > 0.30:
        bad.append(f"depth 60: what depth adds must have no edge: {edge:.2f} levels from one pixel to the next")

    # ---- a dark wall, the floor lit right up to it ----
    frame2, sil2 = _depth_frame("pool", w, h)
    res2 = {d: run(frame2, sil2, d) for d in (0, 10, 60)}
    prof2 = {d: rows(gray(res2[d][0])) for d in res2}
    up = float((at(prof2[60], 0.48, 0.52) - at(prof2[0], 0.48, 0.52)).mean())    # the wall an eighth of the frame above the line
    dimmed = float((at(prof2[0], 0.79, 0.99) - at(prof2[60], 0.79, 0.99)).max())
    if up < 8.0:
        bad.append(f"the tone of the floor must be carried up the wall: at 0.50 of the height the wall is {up:+.1f} levels against the plain cove")
    if dimmed > 1.0:
        bad.append(f"below the line the wider zone only lifts: the lit floor was dimmed by {dimmed:.1f} levels")
    # A small depth is a small step. The dark presets ship 10 since 4.17.0 (the owner had put 10 on a low-key frame
    # by hand and asked for it as their value); they shipped 0 before because at 60 the pool of light the person
    # stands in is carried up the dark wall - what `up` measures. At 10 it is a tenth of that (+1.5 levels here,
    # no pixel moved by more than 5.7), and it is not nothing. The limits are levels of this frame, not shares of
    # what 60 does: a slider that is twice as strong all along must not pass.
    up10 = float((at(prof2[10], 0.48, 0.52) - at(prof2[0], 0.48, 0.52)).mean())
    step10, step60 = (float(np.abs(gray(res2[d][0]) - gray(res2[0][0])).max()) for d in (10, 60))
    if not 0.7 <= up10 <= 3.0 or step10 > 8.0:
        bad.append(f"a small depth must be a small step: at 10 the dark wall moves by {up10:+.1f} levels an eighth of the frame above the line "
                   f"(0.7 to 3.0 expected; at 60: {up:+.1f}) and a pixel by up to {step10:.1f} (8.0 at most; at 60: {step60:.1f})")
    if float(np.abs(res2[10][0] - res2[0][0])[cv2.resize(sil2, (w, h)) > 0.9].max()) > 0.0:
        bad.append("depth 10 on the dark wall: the person was changed")
    # (the rule is needed: with the wider zone for everything, the lit floor loses light)
    res_all = run(frame2, sil2, 60, consts=dict(CORNER_DEPTH_SIGN=-1e-9))
    dim_all = float((at(prof2[0], 0.79, 0.99) - at(rows(gray(res_all[0])), 0.79, 0.99)).max())
    if dim_all < 3.0:
        bad.append(f"the frame of this check must be one where the wider zone, used for everything, dims the lit floor: {dim_all:.1f} levels")

    # ---- what depth must not touch ----
    # no corner in the frame: nothing
    flat, sil3 = _plain_frame(w, h, seed=7)
    a0, a1 = run(flat, sil3, 0), run(flat, sil3, 100)
    if not np.array_equal(a0[2], a1[2]) or a1[1].get("corner_row") is not None:
        bad.append("a frame without a corner must not be changed by depth")
    # the corner tool off: nothing, and no new computation is asked for
    b0, b1 = run(frame, sil, 0, cycCurve=0), run(frame, sil, 100, cycCurve=0)
    sig = lambda **over: E.CleanVinylEngine._clean_signature(dict(base, **over))  # noqa: E731
    if not np.array_equal(b0[2], b1[2]) or sig(cycCurve=0, cycDepth=0) != sig(cycCurve=0, cycDepth=100) or sig(cycDepth=0) == sig(cycDepth=60):
        bad.append("without the corner tool depth is nothing (same pixels, same signature); with it, it is a setting of its own")
    # the stage cache: a change of depth alone repeats the corner stage, not the repair
    cache: dict = {}
    fg_raw = np.clip(sil * 255.0, 0, 255).astype(np.uint8)
    eng_c = H.make_engine(E, sil)
    # (with the stain tool on: the stages after the corner must follow the new slope)
    for step, d in enumerate((0, 60, 60, 0)):
        a, sa = _quiet(eng_c.process, frame, 8, dict(base, scuffs=65, cycDepth=d), cached_fg_raw_1024=fg_raw, stage_cache=cache)
        b, _ = _quiet(eng_c.process, frame, 8, dict(base, scuffs=65, cycDepth=d), cached_fg_raw_1024=fg_raw)
        ready = sa.get("reused_stages", [])
        if not np.array_equal(a, b) or (step > 0 and not {"heal", "corner"} <= set(ready)) or ("scuffs" in ready) != (step == 2):
            bad.append(f"the stage cache, call {step + 1} (depth {d}): same as a fresh computation {np.array_equal(a, b)}, taken ready {ready}")
    # the reduced copy of the window shows the same slope
    k = 0.5
    small = cv2.resize(frame, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
    out_s, _ = _quiet(H.make_engine(E, sil).process, small, 8, dict(base, cycDepth=60, speedMode="fast"), render_scale=k)
    p_small = rows(gray(_comp(small, out_s)))
    p_big = rows(cv2.resize(gray(res[60][0]), (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA))
    off = float(np.abs(p_small - p_big)[int(0.05 * len(p_small)):int(0.95 * len(p_small))].max())
    if off > 1.0:
        bad.append(f"the reduced copy of the window must show the slope of the real frame: up to {off:.1f} levels apart")
    report("depth", not bad,
           f"a dark belt of far floor ({belt_frame:.0f} levels below the wall; the plain cove leaves {belt[0]:.0f}) takes the tone around it: {belt[60]:.1f} at depth 60, "
           f"{belt[100]:.1f} at 100, and the tone rises to the lit floor without falling back ({falls[60]:.1f} / {falls[100]:.1f} levels; {falls[0]:.1f} after the plain cove); "
           f"the floor next to the camera, the far wall and the person stay; a dark wall takes the tone of a lit floor ({up:+.0f} levels an eighth "
           f"of the frame above the line) and the lit floor is not dimmed ({dimmed:.1f}; with the wider zone for everything {dim_all:.0f}); a small depth is "
           f"a small step - at 10, what the dark presets ship, the dark wall moves by {up10:+.1f} levels there and no pixel by more than {step10:.1f} "
           f"({step60:.1f} at 60); nothing without a corner or "
           f"without the corner tool; the reduced copy within {off:.1f} levels" if not bad else "wrong:\n  " + "\n  ".join(bad))


def _garment_frame(w=1400, h=2000, seed=5, coarse=1.0, creases=70):
    """
    A 'person' in a smooth blue dress with a pair of jeans-like trousers under it. Returns the frame and the
    separate ingredients, so that every promise of the ironing can be measured on its own.
    `coarse`: how many times wider the creases are drawn (1 = as always; the same creases in the same places).
    `creases`: how many of them (70 = as always; more: a dress crumpled all over).
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.full((h, w, 3), 118.0, np.float32)
    core = np.zeros((h, w), np.uint8)
    cx = w // 2
    cv2.ellipse(core, (cx, int(h * 0.15)), (int(w * 0.07), int(h * 0.055)), 0, 0, 360, 255, -1)   # head
    cv2.rectangle(core, (cx - int(w * 0.22), int(h * 0.20)), (cx + int(w * 0.22), int(h * 0.93)), 255, -1)
    dress = np.zeros((h, w), bool)
    dress[int(h * 0.20):int(h * 0.66), cx - int(w * 0.22):cx + int(w * 0.22)] = True
    denim = np.zeros((h, w), bool)
    denim[int(h * 0.66):int(h * 0.93), cx - int(w * 0.22):cx + int(w * 0.22)] = True
    volume = 0.55 + 0.45 * np.cos((xx - cx) / (w * 0.22) * 1.35)            # the roundness of the body
    wrinkles = np.zeros((h, w), np.float32)
    for _ in range(creases):                                                    # many shallow creases
        x0, y0 = rng.integers(cx - int(w * 0.20), cx + int(w * 0.20)), rng.integers(int(h * 0.24), int(h * 0.63))
        ang, length = rng.uniform(0, np.pi), rng.uniform(60, 220)
        x1, y1 = int(x0 + np.cos(ang) * length), int(y0 + np.sin(ang) * length)
        layer = np.zeros((h, w), np.float32)
        cv2.line(layer, (int(x0), int(y0)), (x1, y1), 1.0, max(1, int(round(int(rng.integers(3, 8)) * coarse))), cv2.LINE_AA)
        wrinkles += cv2.GaussianBlur(layer, (0, 0), float(rng.uniform(2.0, 4.0)) * coarse) * float(rng.choice([-1, 1]) * rng.uniform(0.04, 0.08))
    fold = np.zeros((h, w), np.float32)                                         # one deep fold: part of the shape
    cv2.line(fold, (cx - int(w * 0.18), int(h * 0.50)), (cx + int(w * 0.12), int(h * 0.30)), 1.0, 9, cv2.LINE_AA)
    fold = cv2.GaussianBlur(fold, (0, 0), 4.0) * -0.45
    weave = rng.standard_normal((h, w)).astype(np.float32) * 0.012               # fine texture of the cloth
    clean_dress = np.float32([70, 125, 190])[None, None, :] * volume[..., None]
    dress_px = clean_dress * (1.0 + wrinkles + fold + weave)[..., None]
    img[dress] = dress_px[dress]
    jeans = np.float32([52, 70, 105])[None, None, :] * (volume * (1.0 + rng.standard_normal((h, w)).astype(np.float32) * 0.14))[..., None]
    img[denim] = jeans[denim]
    head = core.astype(bool) & (yy < h * 0.20)
    img[head] = (205, 160, 135)
    img += rng.standard_normal((h, w, 3)).astype(np.float32) * 1.5
    img_u8 = np.clip(img, 0, 255).astype(np.uint8)
    return img_u8, core, dict(dress=dress, denim=denim, head=head, wrinkles=wrinkles, fold=fold, clean=clean_dress)


def _mottled_frame(w=1400, h=2000, seed=21):
    """
    A 'person' in a garment of TEXTURED cloth (4.23.0) - the owner's 0Q5A0942 drawn: soft jeans with the mottle of
    a stone wash. The mottle has the strengths measured on his frame (log units, on the 2000 px copy the clothing
    stage works on: 0.019 at 1.5 px, 0.023 at 3 px, 0.032 at 6 px, 0.069 at 12 px) and no direction; where the
    cloth is lighter it is whiter as well, as a wash is. On it:
      clear   a crease twice as strong as the mottle (15% darker, 4 px wide, 370 px long);
      faint   a crease as strong as the mottle (7% lighter);
      fold    a deep fold, as on the dress of _garment_frame (45% darker): a part of the shape.
    Returns (frame, silhouette, ingredients).
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.full((h, w, 3), 118.0, np.float32)
    core = np.zeros((h, w), np.uint8)
    cx = w // 2
    half = 0.22 * w
    cv2.ellipse(core, (cx, int(h * 0.15)), (int(w * 0.07), int(h * 0.055)), 0, 0, 360, 255, -1)   # head
    cv2.rectangle(core, (cx - int(half), int(h * 0.20)), (cx + int(half), int(h * 0.93)), 255, -1)
    cloth = np.zeros((h, w), bool)
    cloth[int(h * 0.20):int(h * 0.93), cx - int(half):cx + int(half)] = True
    volume = 0.55 + 0.45 * np.cos((xx - cx) / half * 1.35)
    mottle = np.zeros((h, w), np.float32)
    for sig, amp in ((1.5, 0.019), (3.0, 0.023), (6.0, 0.032), (12.0, 0.069)):
        n = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), sig)
        mottle += n / float(n.std()) * amp

    def line(p0, p1, amp):
        layer = np.zeros((h, w), np.float32)
        cv2.line(layer, p0, p1, 1.0, 1, cv2.LINE_AA)
        layer = cv2.GaussianBlur(layer, (0, 0), 4.0)
        return layer / float(layer.max()) * amp

    clear = line((cx - 180, int(h * 0.36)), (cx + 170, int(h * 0.47)), -0.15)
    faint = line((cx - 190, int(h * 0.62)), (cx + 150, int(h * 0.55)), 0.07)
    fold = np.zeros((h, w), np.float32)
    cv2.line(fold, (cx - 200, int(h * 0.86)), (cx + 150, int(h * 0.70)), 1.0, 9, cv2.LINE_AA)
    fold = cv2.GaussianBlur(fold, (0, 0), 4.0) * -0.45
    weave = rng.standard_normal((h, w)).astype(np.float32) * 0.012
    clean = np.float32([52, 76, 118])[None, None, :] * volume[..., None]
    wash = np.dstack([1.0 + 1.2 * mottle, 1.0 + 1.1 * mottle, 1.0 + 0.8 * mottle])
    px = clean * wash * (1.0 + clear + faint + fold + weave)[..., None]
    img[cloth] = px[cloth]
    img[core.astype(bool) & (yy < h * 0.20)] = (205, 160, 135)
    img += rng.standard_normal((h, w, 3)).astype(np.float32) * 1.5
    return np.clip(img, 0, 255).astype(np.uint8), core, dict(cloth=cloth, clear=clear, faint=faint, fold=fold, clean=clean)


def _garment_scene(seed=5):
    """
    The drawn garment of _garment_frame with, on it, everything the ironing must even out next to everything it
    must leave alone - each ingredient known exactly:
      stains sized by the garment (a grey mark, a brown one, a tint without darkening, a small dark spot);
      an emblem of another colour with a darker heart (a print); a white panel down the side (a second garment, as smooth as the
      dress); a hand lying on the dress, half of it of a colour the skin rule knows and half ruddy, which the
      rule misses; a scrap of the same cloth away from the person (a cuff seen between two fingers).
    Returns (frame, silhouette, ingredients).
    """
    img, core, g = _garment_frame(seed=seed)
    h, w = img.shape[:2]
    cx = w // 2
    rng = np.random.default_rng(seed + 100)
    f = img.astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    half = 0.22 * w                                             # the half-width of the dress, pixels

    def disc(x, y, r, soft):
        return np.clip((r - np.hypot(xx - x, yy - y)) / max(soft, 1e-3) + 0.5, 0.0, 1.0)

    def grain(n):
        return rng.standard_normal((n, 3)).astype(np.float32) * 1.5

    panel = np.zeros((h, w), bool)
    panel[int(h * 0.38):int(h * 0.66), cx - int(w * 0.22):cx - int(w * 0.15)] = True
    volume = 0.55 + 0.45 * np.cos((xx - cx) / (w * 0.22) * 1.35)
    f[panel] = (np.float32([226, 226, 230])[None, None, :] * volume[..., None])[panel] + grain(int(panel.sum()))
    stains = [("grey mark", disc(cx - 0.40 * half, 0.565 * h, 0.075 * half, 0.04 * half), (0.92, 0.92, 0.92)),
              ("brown mark", disc(cx + 0.02 * half, 0.580 * h, 0.10 * half, 0.05 * half), (0.93, 0.90, 0.85)),
              ("tint", disc(cx + 0.50 * half, 0.570 * h, 0.09 * half, 0.05 * half), (1.03, 1.00, 0.93)),
              ("small spot", disc(cx + 0.20 * half, 0.615 * h, 0.035 * half, 0.02 * half), (0.86, 0.86, 0.86))]
    for _, field, k in stains:
        f *= 1.0 + field[..., None] * (np.float32(k) - 1.0)
    emblem = disc(cx + 0.58 * half, 0.47 * h, 0.13 * half, 2.0)
    heart = disc(cx + 0.58 * half, 0.47 * h, 0.05 * half, 0.03 * half)      # (a print has a drawing of its own)
    f = f * (1.0 - emblem[..., None]) + np.float32([196, 52, 64])[None, None, :] * (1.0 - 0.10 * heart[..., None]) * emblem[..., None]
    hand = np.zeros((h, w), np.uint8)
    cv2.ellipse(hand, (cx - int(0.35 * half), int(0.31 * h)), (int(0.20 * half), int(0.10 * half)), 20, 0, 360, 255, -1)
    hand = hand > 0
    known = hand & (xx < cx - 0.35 * half)
    ruddy = hand & ~known
    f[known] = np.float32([198, 150, 140]) + grain(int(known.sum()))
    f[ruddy] = np.float32([190, 136, 138]) + grain(int(ruddy.sum()))
    scrap = np.zeros((h, w), bool)
    scrap[int(h * 0.50):int(h * 0.50) + 34, int(w * 0.13):int(w * 0.13) + 34] = True
    f[scrap] = np.float32([70, 125, 190]) * 0.8 + grain(int(scrap.sum()))
    core = core.copy()
    core[scrap] = 255
    return np.clip(f, 0, 255).astype(np.uint8), core, dict(g, panel=panel, stains=stains, emblem=emblem > 0.5, hand=hand,
                                                         ruddy=ruddy, scrap=scrap)


CRUMPLED = 170     # creases of the dress that is crumpled all over (check_dress, part 6); the usual dress has 70. (With 200
                   # the creases cross so densely that the rule for textured cloth begins to see a mottle: x0.19 left.)


@contextlib.contextmanager
def _engine_const(**consts):
    """The engine class with some of its constants changed for a while (a rule switched off, to see what it is for)."""
    was = {name: getattr(ENG, name) for name in consts}
    try:
        for name, value in consts.items():
            setattr(ENG, name, value)
        yield
    finally:
        for name, value in was.items():
            setattr(ENG, name, value)


def _dress_mask(img, core):
    """The clothing mask the engine builds for a frame and its silhouette (1024 px, as in the program)."""
    h, w = img.shape[:2]
    sc = min(1.0, 1024.0 / max(h, w))
    small = cv2.resize(img, (int(round(w * sc)), int(round(h * sc))), interpolation=cv2.INTER_AREA)
    return ENG._build_dress_mask_small(small, core, max_dim=1024, tex_rms=ENG._fabric_texture_small(img))


def check_dress():
    er = lambda z, k: cv2.erode(z.astype(np.uint8), np.ones((k, k), np.uint8)) > 0
    di = lambda z, k: cv2.dilate(z.astype(np.uint8), np.ones((k, k), np.uint8)) > 0

    def hue(x):
        """the colour of the cloth apart from its brightness: log R/G and log B/G of the picture, grain averaged out"""
        x = cv2.GaussianBlur(x, (0, 0), 3.0) + 0.02
        return np.log(x[..., 0] / x[..., 1]), np.log(x[..., 2] / x[..., 1])

    def hue_moved(a, b):
        ha, hb = hue(a), hue(b)
        return np.maximum(np.abs(hb[0] - ha[0]), np.abs(hb[1] - ha[1]))

    # ---- 1. the plain garment: creases go, the fold stays, tone, colour, weave, everything else ----------------
    bad = []
    img, core, g = _garment_frame()
    h, w = img.shape[:2]
    mask = _dress_mask(img, core)
    m_full = cv2.resize(mask, (w, h), interpolation=cv2.INTER_LINEAR)
    body = g["dress"] & (np.arange(h)[:, None] > int(h * 0.26))      # (the top of the dress lies in the head zone)
    inner = er(body, 61)
    inner_denim = er(g["denim"], 61)
    backdrop = cv2.dilate(core, np.ones((9, 9), np.uint8)) == 0
    f0 = img.astype(np.float32) / 255.0
    same, alpha0 = ENG._smooth_dress_fabric(f0.copy(), mask, 0.0)
    if not np.array_equal(same, f0) or float(alpha0.max()) != 0.0:
        bad.append("strength 0 changed the picture")

    def amount(image, field, where):
        """How much of a known streak pattern is present in the picture (1 = as drawn, 0 = gone)."""
        resid = np.log(image[:, :, 1] + 0.02) - np.log(g["clean"][:, :, 1] / 255.0 + 0.02)
        f = np.log1p(field)
        resid = resid - cv2.GaussianBlur(resid, (0, 0), 25)
        f = f - cv2.GaussianBlur(f, (0, 0), 25)
        return float((resid[where] * f[where]).sum() / (f[where] * f[where]).sum())

    def broad_off(image):
        """How far the broad tone of the dress is from the tone of the dress as it was drawn without creases."""
        truth = g["clean"] * (1.0 + g["fold"])[..., None]
        wgt = body.astype(np.float32)
        num = cv2.GaussianBlur((image * 255.0 - truth) * wgt[..., None], (0, 0), 45)
        return float((np.abs(num) / np.maximum(cv2.GaussianBlur(wgt, (0, 0), 45), 1e-3)[..., None])[inner].max())

    near_fold = di(np.abs(g["fold"]) > 0.02, 41)
    crease_zone = inner & ~near_fold
    fold_zone = inner & (np.abs(g["fold"]) > 0.05)
    hp = lambda x: x[:, :, 1] - cv2.GaussianBlur(x[:, :, 1], (0, 0), 1.2)
    notes, prev, alphas, outs = [], 1.0, {}, {}
    tone_before = broad_off(f0)
    for strength, max_left in ((20, 0.60), (60, 0.30), (100, 0.25), (150, 0.25)):
        out, alpha = ENG._smooth_dress_fabric(f0.copy(), mask, float(strength))
        outs[strength], alphas[strength] = out, alpha
        left = amount(out, g["wrinkles"], crease_zone) / amount(f0, g["wrinkles"], crease_zone)
        fold_left = amount(out, g["fold"], fold_zone) / amount(f0, g["fold"], fold_zone)
        notes.append(f"{strength}: creases x{left:.2f}, deep fold x{fold_left:.2f}")
        if left > max_left:
            bad.append(f"strength {strength}: {left:.2f} of the creases left (limit {max_left})")
        if left > prev + 0.03:
            bad.append(f"strength {strength} irons less than a weaker setting ({left:.2f} after {prev:.2f})")
        prev = left
        if fold_left < (0.90 if strength <= 100 else 0.80):
            bad.append(f"strength {strength}: the deep fold was flattened to {fold_left:.2f} - a fold of the garment must stay whole")
        diff = (out - f0) * 255.0
        tone = broad_off(out)
        # (above 100 the iron is heavier on purpose: the cloth next to the deep fold may darken by a level more)
        if tone > tone_before + (1.0 if strength <= 100 else 1.6):
            bad.append(f"strength {strength}: the broad tone of the ironed dress is {tone:.1f} levels off the tone of the clean cloth "
                       f"({tone_before:.1f} before the ironing): the roundness of the body or the light on it was moved")
        # colour: the creases of this dress have no colour of their own, so nothing may change the hue of the cloth
        moved = float(np.percentile(hue_moved(f0, out)[crease_zone], 99.5))
        if moved > 0.012:
            bad.append(f"strength {strength}: the hue of plain cloth moved by {100 * moved:.1f}% (creases without a colour were ironed)")
        tex = float(hp(out)[crease_zone].std() / hp(f0)[crease_zone].std())
        if not 0.95 < tex < 1.05:
            bad.append(f"strength {strength}: fine texture x{tex:.2f}")
        if float(np.abs(diff)[core == 0].max()) > 0.0 or float(np.abs(diff)[g["head"]].max()) > 0.0:
            bad.append(f"strength {strength}: backdrop or head changed "
                       f"({np.abs(diff)[core == 0].max():.2f} / {np.abs(diff)[g['head']].max():.2f} levels)")
        if float(np.abs(diff)[inner_denim].mean()) > 0.15:
            bad.append(f"strength {strength}: denim changed by {np.abs(diff)[inner_denim].mean():.2f} levels on average")
        # the layer: the garment itself, evenly - not the spots that happened to change
        if float(alpha[inner].min()) < 0.999:
            bad.append(f"strength {strength}: the layer does not cover the garment evenly (alpha down to {alpha[inner].min():.2f} inside the dress)")
        if float(alpha[backdrop].max()) > 0.0 or float(alpha[er(g['head'], 9)].max()) > 0.0 or float(alpha[inner_denim].max()) > 0.3:
            bad.append(f"strength {strength}: the layer covers more than the smooth cloth (backdrop {alpha[backdrop].max():.2f}, "
                       f"head {alpha[er(g['head'], 9)].max():.2f}, denim {alpha[inner_denim].max():.2f})")
        if float(alpha[np.abs(diff).max(axis=2) > 1.0].min(initial=1.0)) < 0.15:
            bad.append(f"strength {strength}: a changed pixel is not covered by the layer alpha")
    if not np.array_equal(alphas[20], alphas[150]):
        bad.append("the layer alpha depends on the strength: it must be the garment itself")
    # the picture of the window (a small copy) and the full-size result must look alike
    prev_small = cv2.resize(img, (w * 1080 // h, 1080), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    out_small, _ = ENG._smooth_dress_fabric(prev_small.copy(), mask, 80.0, fast_mode=True)
    out_full, _ = ENG._smooth_dress_fabric(f0.copy(), mask, 80.0)
    d_small = (out_small - prev_small)[:, :, 1]
    d_full = cv2.resize((out_full - f0)[:, :, 1], (d_small.shape[1], d_small.shape[0]), interpolation=cv2.INTER_AREA)
    sel = cv2.resize(crease_zone.astype(np.uint8), (d_small.shape[1], d_small.shape[0])) > 0
    corr = float(np.corrcoef(d_small[sel], d_full[sel])[0, 1])
    if corr < 0.75:
        bad.append(f"preview and full-size ironing disagree (correlation {corr:.2f})")
    # calm cloth is ironed as it always was: the rule for textured cloth (4.23.0, part 6 below) must not see this dress
    with _engine_const(DRESS_FLOOR=0.0):
        plain_way, _ = ENG._smooth_dress_fabric(f0.copy(), mask, 60.0)
    if not np.array_equal(plain_way, outs[60]):
        bad.append(f"a calm dress is ironed differently with the rule for textured cloth than without it (by up to "
                   f"{float(np.abs(plain_way - outs[60]).max()) * 255.0:.1f} levels at strength 60): the dress counts as textured")
    report("dress", not bad, "ironing: " + "; ".join(notes) + f"; the broad tone, the hue, the weave, denim, head and backdrop kept; the layer covers the "
           f"garment evenly at every strength; preview~final {corr:.2f}; the rule for textured cloth leaves this dress as it was, to the last bit"
           if not bad else "wrong:\n  " + "\n  ".join(bad))

    # ---- 2. the mask: what is clothing to iron ------------------------------------------------------------------
    bad = []
    simg, score, s = _garment_scene()
    smask = _dress_mask(simg, score)
    sm = cv2.resize(smask, (w, h), interpolation=cv2.INTER_LINEAR)
    stained = np.zeros((h, w), bool)
    for _, field, _k in s["stains"]:
        stained |= field > 0.01
    plain = body & ~di(s["panel"], 61) & ~di(s["hand"], 61) & ~di(s["emblem"], 61) & ~di(stained, 41)
    s_inner = er(plain, 61)
    if float(m_full[inner].mean()) < 0.97 or float(sm[s_inner].mean()) < 0.97:
        bad.append(f"smooth cloth is not in the clothing mask ({m_full[inner].mean():.2f} / {sm[s_inner].mean():.2f})")
    if float(sm[er(s['panel'], 31)].mean()) < 0.95:
        bad.append(f"a second smooth garment is not in the clothing mask ({sm[er(s['panel'], 31)].mean():.2f})")
    den = m_full[inner_denim]
    if float(den.mean()) > 0.10 or float((den > 0.3).mean()) > 0.01:
        bad.append(f"denim must be out of the mask as a whole: mean {den.mean():.2f}, {100 * (den > 0.3).mean():.1f}% of it above 0.3 (dots)")
    head_in = er(g["head"], 9)
    if float(m_full[head_in].max()) > 0.05 or float(m_full[backdrop].max()) > 0.0:
        bad.append("head or backdrop is in the clothing mask")
    hand_known, hand_ruddy = er(s["hand"] & ~s["ruddy"], 15), er(s["ruddy"], 15)
    if float(sm[hand_known].max()) > 0.05:
        bad.append(f"a hand on the dress is in the clothing mask ({sm[hand_known].max():.2f})")
    if float(sm[hand_ruddy].max()) > 0.05:
        bad.append(f"the ruddy half of the hand, which the skin rule alone misses, is in the clothing mask ({sm[hand_ruddy].max():.2f})")
    if float(sm[s["scrap"]].max()) > 0.0:
        bad.append(f"a scrap of cloth 34 px across is in the clothing mask ({sm[s['scrap']].max():.2f}): it would be a dot of the layer")
    n_pieces = cv2.connectedComponents((smask > 0.02).astype(np.uint8), connectivity=8)[0] - 1
    if n_pieces != 1:
        bad.append(f"the clothing mask of the scene has {n_pieces} pieces, one is expected")
    report("dress", not bad, f"the mask: smooth cloth and a second smooth garment are in ({sm[s_inner].mean():.2f} / {sm[er(s['panel'], 31)].mean():.2f}); "
           f"denim is out as a whole (mean {den.mean():.2f}, no dots); a hand on the dress is out, its ruddy half too; a scrap 34 px across is "
           f"dropped; head and backdrop out" if not bad else "wrong:\n  " + "\n  ".join(bad))

    # ---- 3. stains go; a print, a hand, a second garment stay ---------------------------------------------------
    bad = []
    sf0 = simg.astype(np.float32) / 255.0
    clean = simg.astype(np.float32)
    for _, field, k in s["stains"]:
        clean /= 1.0 + field[..., None] * (np.float32(k) - 1.0)
    clean = np.clip(clean, 0, 255) / 255.0                         # the same scene without the stains

    def stain_left(res, ref, field, k):
        """how much of a stain is in the ironed picture, against the ironed picture of the scene without stains"""
        sel = field > 0.02
        drawn = np.log1p(field[sel, None] * (np.float32(k) - 1.0))
        got = np.log(res[sel] + 0.02) - np.log(ref[sel] + 0.02)
        return float((got * drawn).sum() / (drawn * drawn).sum())

    ring = lambda z: di(z, 81) & ~di(z, 13) & body
    panel_side = (di(s["panel"], 81) & ~di(s["panel"], 9) & body) | (er(s["panel"], 9) & ~er(s["panel"], 81))
    notes = []
    limits = {40: 0.65, 100: 0.50}
    for strength in (40, 100):
        out, alpha = ENG._smooth_dress_fabric(sf0.copy(), smask, float(strength))
        ref, _ = ENG._smooth_dress_fabric(clean.copy(), smask, float(strength))
        lefts = {name: stain_left(out, ref, field, k) for name, field, k in s["stains"]}
        notes.append(f"{strength}: " + ", ".join(f"{n} x{v:.2f}" for n, v in lefts.items()))
        for name, v in lefts.items():
            if v > limits[strength]:
                bad.append(f"strength {strength}: {v:.2f} of the {name} left (limit {limits[strength]})")
        ad = np.abs(out - sf0).max(axis=2) * 255.0
        for name, zone, lim in (("the hand", er(s["hand"], 5), 0.5), ("the emblem", er(s["emblem"], 5), 0.5), ("the scrap", s["scrap"], 0.0)):
            if float(ad[zone].max()) > lim:
                bad.append(f"strength {strength}: {name} changed by {ad[zone].max():.1f} levels")
        if float(ad[er(s["panel"], 31)].mean()) > 0.6:
            bad.append(f"strength {strength}: the white panel, smooth and without a crease, changed by {ad[er(s['panel'], 31)].mean():.2f} levels on average")
        moved = hue_moved(sf0, out)
        for name, zone, lim in (("around the hand", ring(s["hand"]), 0.015), ("around the emblem", ring(s["emblem"]), 0.03),
                                ("on both sides of the border between the two garments", panel_side, 0.025),
                                ("on plain cloth", s_inner, 0.015)):
            v = float(np.percentile(moved[zone], 99.5))
            if v > lim:
                bad.append(f"strength {strength}: the hue moved by {100 * v:.1f}% {name} (limit {100 * lim:.1f}%)")
        if float(alpha[er(s["hand"], 31)].max()) > 0.0:
            bad.append(f"strength {strength}: the layer covers the hand (alpha {alpha[er(s['hand'], 31)].max():.2f})")
    report("dress", not bad, "stains: " + "; ".join(notes) + "; the emblem, the hand on the dress, the white panel next to the blue cloth and "
           "the scrap stay, and the hue next to them" if not bad else "wrong:\n  " + "\n  ".join(bad))

    # ---- 4. the size of the garment decides, not the size of the frame ------------------------------------------
    # (What is finer than about 5 px of a 22-megapixel frame is weave and grain to the stage and is never touched,
    # whatever the garment. The wide shot is therefore drawn with creases twice as wide: half as tall, they are the
    # creases of the dress as drawn above.)
    bad = []
    rng = np.random.default_rng(11)
    cimg, ccore, cg = _garment_frame(coarse=2.0)

    def small_person(a, fill, interp=cv2.INTER_AREA, k=0.5):
        """the same person half as tall, in the middle of a frame of the same size"""
        hs, ws = int(h * k), int(w * k)
        y0, x0 = (h - hs) // 2, (w - ws) // 2
        out_ = np.full((h, w) + a.shape[2:], fill, a.dtype)
        out_[y0:y0 + hs, x0:x0 + ws] = cv2.resize(a, (ws, hs), interpolation=interp)
        return out_

    def crease_left(fr, co, wr, cl, zone, blur):
        mk = _dress_mask(fr, co)
        ff = fr.astype(np.float32) / 255.0
        t0 = time.perf_counter()
        out, _ = ENG._smooth_dress_fabric(ff.copy(), mk, 60.0)
        took = time.perf_counter() - t0

        def amt(image):
            resid = np.log(image[:, :, 1] + 0.02) - np.log(cl[:, :, 1] / 255.0 + 0.02)
            f = np.log1p(wr)
            resid = resid - cv2.GaussianBlur(resid, (0, 0), blur)
            f = f - cv2.GaussianBlur(f, (0, 0), blur)
            return float((resid[zone] * f[zone]).sum() / (f[zone] * f[zone]).sum())
        return amt(out) / amt(ff), took

    left_drawn, _ = crease_left(img, core, g["wrinkles"], g["clean"], crease_zone, 25.0)
    # a frame of the camera: the frame as drawn, 2.74 times larger (3840 x 5486)
    k_cam = 3840.0 / w
    size = (3840, int(round(h * k_cam)))
    big = lambda a, interp: cv2.resize(a, size, interpolation=interp)
    left_cam, took_cam = crease_left(big(img, cv2.INTER_CUBIC), big(core, cv2.INTER_NEAREST), big(g["wrinkles"], cv2.INTER_LINEAR),
                                     big(g["clean"], cv2.INTER_LINEAR), big(crease_zone.astype(np.uint8), cv2.INTER_NEAREST) > 0, 25.0 * k_cam)
    if abs(left_cam - left_drawn) > 0.10:
        bad.append(f"a frame of the camera (3840 x {size[1]}): {left_cam:.2f} of the creases left at strength 60, {left_drawn:.2f} in the same "
                   f"frame at 1400 x 2000")
    if took_cam > 30.0:
        bad.append(f"the clothing stage took {took_cam:.0f} s on a frame of the camera")
    c_zone = er(cg["dress"] & (np.arange(h)[:, None] > int(h * 0.26)), 61) & ~di(np.abs(cg["fold"]) > 0.02, 41)
    left_coarse, _ = crease_left(cimg, ccore, cg["wrinkles"], cg["clean"], c_zone, 50.0)
    canvas = np.clip(118.0 + rng.standard_normal((h, w, 3)) * 1.5, 0, 255).astype(np.uint8)
    inside = small_person(np.ones((h, w), np.uint8), 0, cv2.INTER_NEAREST) > 0
    canvas[inside] = small_person(cimg, 0)[inside]
    left_wide, _ = crease_left(canvas, small_person(ccore, 0, cv2.INTER_NEAREST), small_person(cg["wrinkles"], 0.0), small_person(cg["clean"], 118.0),
                               small_person(c_zone.astype(np.uint8), 0, cv2.INTER_NEAREST) > 0, 25.0)
    if abs(left_wide - left_coarse) > 0.12:
        bad.append(f"the same dress in a wide shot (the person half as tall): {left_wide:.2f} of its creases left at strength 60, {left_coarse:.2f} "
                   f"in the close shot - the widths must follow the size of the garment, not of the frame")
    # Broad soft marks, a quarter of the half-width of the dress across and 6% darker: only a window sized by the
    # garment sees them alike in both shots (windows sized by the frame took a third too much of them in the wide
    # shot, or left four tenths of them in the close one).
    cx, half = w // 2, 0.22 * w
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    marks = np.zeros((h, w), np.float32)
    for mx, my in ((-0.45, 0.36), (0.42, 0.45), (-0.12, 0.56)):
        marks += np.clip((0.13 * half - np.hypot(xx - (cx + mx * half), yy - my * h)) / (0.104 * half) + 0.5, 0.0, 1.0) * -0.06
    mimg = np.clip(cimg.astype(np.float32) * np.where(cg["dress"], 1.0 + marks, 1.0)[..., None], 0, 255).astype(np.uint8)
    m_zone = er(cg["dress"] & (np.arange(h)[:, None] > int(h * 0.26)), 61)
    mark_close, _ = crease_left(mimg, ccore, marks, cg["clean"], m_zone, 0.39 * half)
    canvas = np.clip(118.0 + rng.standard_normal((h, w, 3)) * 1.5, 0, 255).astype(np.uint8)
    canvas[inside] = small_person(mimg, 0)[inside]
    mark_wide, _ = crease_left(canvas, small_person(ccore, 0, cv2.INTER_NEAREST), small_person(marks, 0.0), small_person(cg["clean"], 118.0),
                               small_person(m_zone.astype(np.uint8), 0, cv2.INTER_NEAREST) > 0, 0.195 * half)
    if mark_close > 0.35:
        bad.append(f"{mark_close:.2f} of a broad soft mark (a quarter of the half-width of the dress across, 6% darker) is left at strength 60")
    if abs(mark_wide - mark_close) > 0.15:
        bad.append(f"the same broad marks in a wide shot (the person half as tall): {mark_wide:.2f} of them left at strength 60, {mark_close:.2f} "
                   f"in the close shot - the widths must follow the size of the garment, not of the frame")
    report("dress", not bad, f"the size of the garment decides: at strength 60 creases x{left_drawn:.2f} in the frame as drawn and x{left_cam:.2f} in a "
           f"frame of the camera ({took_cam:.1f} s); wide creases x{left_coarse:.2f} in a close shot and x{left_wide:.2f} with the person half as tall; "
           f"broad soft marks x{mark_close:.2f} and x{mark_wide:.2f}" if not bad else "wrong:\n  " + "\n  ".join(bad))

    # ---- 5. the numbers stay inside single precision --------------------------------------------------------------
    # (Found on the owner's 0Q5A3522: run here, the stage made NumPy warn "RuntimeWarning: overflow encountered in
    # square". The rim of a garment whose weights fade and are then cut off - the stage cuts them at the outline -
    # far from the middle of the working copy: the windows just outside see next to no cloth, the plane fitted
    # there is a wild guess, and the square of its departure left single precision. Nothing of it reached the
    # picture, but on his PC such a line lands in the window of the server, and he may send it in as a fault.)
    bad = []
    sh_, sw_ = 1868, 1333                                   # the working copy of a frame of the camera
    yy, xx = np.mgrid[0:sh_, 0:sw_].astype(np.float32)
    lum = -1.2 + 0.4 * xx / sw_ + 0.2 * yy / sh_
    low = np.dstack([lum + 0.02, lum, lum - 0.03]).astype(np.float32)
    low += np.random.default_rng(3).normal(0.0, 0.004, low.shape).astype(np.float32)
    lum_w = np.full((sh_, sw_, 3), 1.0 / 3.0, np.float32)
    piece = np.zeros((sh_, sw_), np.float32)
    piece[1450:1700, 180:360] = 1.0                         # a small garment in the lower left corner
    worst = 0.0
    for feather, sigma in ((1.5, 3.88), (6.0, 3.88), (6.0, 2.80)):
        wgt = cv2.GaussianBlur(piece, (0, 0), feather)
        wgt[wgt < 0.05] = 0.0
        with warnings.catch_warnings(record=True) as heard:
            warnings.simplefilter("always")
            surf, keep, keep_col = ENG._cloth_surface(low, wgt, lum_w, sigma, 0.0972, band_guard=0.5, tint_std=0.03)
        said = sorted({str(x.message) for x in heard})
        if said:
            bad.append(f"a small garment with a soft rim (blurred by {feather:g} px, window {sigma:g} px): NumPy warns \"{'; '.join(said)}\" - a number "
                       f"left single precision next to the garment")
        on = wgt > 0.5
        if not (np.isfinite(surf[on]).all() and np.isfinite(keep[on]).all() and np.isfinite(keep_col[on]).all()):
            bad.append(f"a small garment with a soft rim (blurred by {feather:g} px, window {sigma:g} px): the surface is not a number on the cloth")
            continue
        off = float(np.abs(surf[on] - low[on]).max())
        worst = max(worst, off)
        if off > 0.03:
            bad.append(f"a small garment with a soft rim (blurred by {feather:g} px, window {sigma:g} px): the surface lies {off:.3f} log units off "
                       f"smooth cloth (its grain is 0.004)")
    report("dress", not bad, f"single precision holds: a small garment with a soft rim far from the middle of the frame raises no warning, and its "
           f"surface lies within {worst:.3f} log units of the smooth cloth" if not bad else "wrong:\n  " + "\n  ".join(bad))

    # ---- 6. textured cloth keeps its texture (4.23.0) ---------------------------------------------------------------
    # (The owner's 0Q5A0942: «штани розмило і не доріняло. має тільки помяте заберати у той же час не ромивати а
    # лешаити і колір і текстуру» - soft jeans with the mottle of a stone wash. The mask takes such cloth for
    # smooth, every window of it is calm, and each width pulled all of it onto the surface.)
    bad = []
    timg, tcore, tg = _mottled_frame()
    tmask = _dress_mask(timg, tcore)
    tm_full = cv2.resize(tmask, (w, h), interpolation=cv2.INTER_LINEAR)
    t_inner = er(tg["cloth"] & (np.arange(h)[:, None] > int(h * 0.26)), 61)
    tf0 = timg.astype(np.float32) / 255.0
    drawn_on = di(np.abs(tg["clear"]) > 0.004, 61) | di(np.abs(tg["faint"]) > 0.004, 61) | di(np.abs(tg["fold"]) > 0.004, 61)
    t_plain = t_inner & ~drawn_on

    def band(x):
        """the mottle: what lies between 3 and 12 px"""
        gl = np.log(x[:, :, 1] + 0.02)
        return cv2.GaussianBlur(gl, (0, 0), 3.0) - cv2.GaussianBlur(gl, (0, 0), 12.0)

    def wash(x):
        """the colour of the wash: blue against red, grain averaged out"""
        x = cv2.GaussianBlur(x, (0, 0), 3.0) + 0.02
        return np.log(x[..., 2] / x[..., 0])

    def crease(image, field):
        """how much of a drawn crease is in the picture (1 = as drawn)"""
        zone = t_inner & (np.abs(field) > 0.07 * float(np.abs(field).max()))
        resid = np.log(image[:, :, 1] + 0.02) - np.log(tg["clean"][:, :, 1] / 255.0 + 0.02)
        f = np.log1p(field)
        resid = resid - cv2.GaussianBlur(resid, (0, 0), 25)
        f = f - cv2.GaussianBlur(f, (0, 0), 25)
        return float((resid[zone] * f[zone]).sum() / (f[zone] * f[zone]).sum())

    def texture_kept(image):
        return (float((band(image)[t_plain] ** 2).mean() / (band(tf0)[t_plain] ** 2).mean()),
                float(wash(image)[t_plain].std() / wash(tf0)[t_plain].std()),
                float(np.abs(image - tf0)[t_plain].mean() * 255.0))

    notes = []
    for strength in (45, 100):
        out, _ = ENG._smooth_dress_fabric(tf0.copy(), tmask, float(strength))
        kept, hue_kept, moved = texture_kept(out)
        clear_left = crease(out, tg["clear"]) / crease(tf0, tg["clear"])
        fold_left = crease(out, tg["fold"]) / crease(tf0, tg["fold"])
        notes.append(f"{strength}: the mottle keeps {kept:.2f} of its energy, its colour x{hue_kept:.2f}, plain cloth moves {moved:.2f} levels, "
                     f"a crease twice as strong as the mottle x{clear_left:.2f}, a deep fold x{fold_left:.2f}")
        if fold_left < 0.90:
            bad.append(f"strength {strength}: a deep fold of textured cloth was flattened to {fold_left:.2f} - a fold of the garment must stay whole")
        if kept < 0.85:
            bad.append(f"strength {strength}: the mottle of textured cloth keeps {kept:.2f} of its energy between 3 and 12 px (at least 0.85): "
                       f"the cloth is blurred")
        if hue_kept < 0.90:
            bad.append(f"strength {strength}: the colour of the wash is evened to x{hue_kept:.2f} (at least 0.90)")
        if moved > 0.30:
            bad.append(f"strength {strength}: plain textured cloth moves by {moved:.2f} levels on average (at most 0.30)")
        if clear_left > 0.71:
            bad.append(f"strength {strength}: {clear_left:.2f} of a crease twice as strong as the mottle is left (at most 0.71): what runs as a "
                       f"line must be told from the blotches of the texture")
    with _engine_const(DRESS_FLOOR=0.0):
        former, _ = ENG._smooth_dress_fabric(tf0.copy(), tmask, 45.0)
    former_kept = texture_kept(former)[0]
    if float(tm_full[t_inner].mean()) < 0.9 or former_kept > 0.4:
        bad.append(f"the frame of this check must be mottled cloth that the mask takes for clothing ({tm_full[t_inner].mean():.2f} of it) and "
                   f"that the former way flattens (it keeps {former_kept:.2f} of the mottle at strength 45)")
    # A dress crumpled all over is no textured cloth: creases run as lines, and they are left out when the texture is
    # measured (two and a half times the creases of the dress of part 1, on the same cloth).
    kimg, kcore, kg = _garment_frame(creases=CRUMPLED)
    kmask = _dress_mask(kimg, kcore)
    kf0 = kimg.astype(np.float32) / 255.0
    k_zone = er(kg["dress"] & (np.arange(h)[:, None] > int(h * 0.26)), 61) & ~di(np.abs(kg["fold"]) > 0.02, 41)

    def k_amount(image):
        resid = np.log(image[:, :, 1] + 0.02) - np.log(kg["clean"][:, :, 1] / 255.0 + 0.02)
        f = np.log1p(kg["wrinkles"])
        resid = resid - cv2.GaussianBlur(resid, (0, 0), 25)
        f = f - cv2.GaussianBlur(f, (0, 0), 25)
        return float((resid[k_zone] * f[k_zone]).sum() / (f[k_zone] * f[k_zone]).sum())

    kout, _ = ENG._smooth_dress_fabric(kf0.copy(), kmask, 60.0)
    k_left = k_amount(kout) / k_amount(kf0)
    if k_left > 0.22:
        bad.append(f"a calm dress crumpled all over ({CRUMPLED} creases): {k_left:.2f} of them left at strength 60 (at most 0.22) - the creases "
                   f"themselves were taken for the texture of the cloth")
    report("dress", not bad, "textured cloth (soft jeans with the mottle of a wash): " + "; ".join(notes) + f"; the former way kept {former_kept:.2f} "
           f"of the mottle; a calm dress crumpled all over is still ironed (x{k_left:.2f} of {CRUMPLED} creases)"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def _lint_frame(w=2100, h=3000, seed=61):
    """
    Lint on dark clothes (4.24.0) - the boy's black polo of the owner's 0Q5A0942 drawn, at the size of his frame's
    people: a 'person' in a garment of dark grey cloth (44 of 255, with the roundness of a body, a weave and the
    grain of a camera), a light grey band (150) and a blue cloth under it. On the dark cloth, each thing known
    exactly -
    what has to go:
      lint        six light dots, 30 levels above the cloth, 4..5 px across (his are 3..7 px, 15..60 levels);
      faint       one of 13 levels;
      crumb       a crumb of 5 x 7 px, warm (his is: 61 / 46 / 43 above the cloth), lying on a seam - a lit ridge;
      rim         a dot like the six, 9 px inside the outline of the person (5 px further out it has to stay);
      kept        a dot like the six, where the user wants the frame as it was (`keep`);
    and what has to stay:
      stitches    a row of twelve dots like the six, 14 px apart;
      glitter     170 of them in a patch of 110 px: a cloth that glitters;
      studs       three round studs of 5 px;
      rhinestone  a dot that shines (to 255);
      bluelight   a dot of blue light, as the screen of a phone throws through a weave (his `3.jpg`);
      edge        a dot of 11 levels right at the edge of a black panel (his 0Q5A3413: a bump of the edge);
      thread      a thread of 9 levels with a lighter bit, and
      fibre       a fibre of 5 levels - under what the search takes at all - with a bit of 14 levels;
      tip         the tip of the light band reaching into the dark cloth;
      button      a grey button of 30 px; large: a light spot of 16 px;
      level       a dot of 4.5 levels on a patch of cloth without grain (a third of the camera's): above its grain,
                  under what counts at all;
      grainy      a dot of 9 levels on a patch with 1.7 times the grain: above what counts, within that grain;
      top         a dot like the six where the clothing mask ends ON plain cloth (under the head the cloth is not
                  ironed), 2 px inside it: no other cloth, no outline there;
      nail        a hand in the shade - as dark and as grey as the cloth, so the clothing mask takes it for cloth -
                  with one finger in the light and a nail that catches it (his 0Q5A3413);
      outline     a dot like the six, 4 px inside the outline of the person;
      on_light, on_blue   a dot on the light band and one on the blue cloth; backdrop: two on the wall.
    Returns (frame, silhouette uint8, ingredients: `at` - where each thing is, `clean` - the frame without what
    has to go, `keep` - the zone of `kept`, 0..1).
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.full((h, w, 3), 118.0, np.float32)
    core = np.zeros((h, w), np.uint8)
    cx = w // 2
    half = int(0.22 * w)
    cv2.ellipse(core, (cx, int(h * 0.15)), (int(w * 0.07), int(h * 0.055)), 0, 0, 360, 255, -1)   # head
    cv2.rectangle(core, (cx - half, int(h * 0.20)), (cx + half, int(h * 0.93)), 255, -1)
    x0, x1 = cx - half, cx + half
    volume = 0.55 + 0.45 * np.cos((xx - cx) / half * 1.35)
    weave = 1.0 + rng.standard_normal((h, w)).astype(np.float32) * 0.012
    for y_a, y_b, rgb in ((0.20, 0.72, (44, 42, 43)), (0.72, 0.79, (150, 150, 153)), (0.79, 0.93, (44, 62, 150))):
        z = np.zeros((h, w), bool)
        z[int(h * y_a):int(h * y_b), x0:x1] = True
        img[z] = (np.float32(rgb)[None, None, :] * (volume * weave)[..., None])[z]
    img[core.astype(bool) & (yy < h * 0.20)] = (205, 160, 135)
    lint = np.zeros((h, w, 3), np.float32)          # what has to go, apart from everything else
    at = {}
    Y = lambda v: int(h * v)  # noqa: E731

    def blob(name, x, y, sig, adds, into=None):
        f = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2.0 * sig * sig))
        target = img if into is None else into
        target += f[..., None] * np.float32(adds)[None, None, :]
        at.setdefault(name, []).append((int(x), int(y)))

    def disc(name, x, y, r, adds=None, rgb=None, soft=0.8):
        f = np.clip((r - np.hypot(xx - x, yy - y)) / soft + 0.5, 0.0, 1.0)
        if rgb is not None:
            img[...] = img * (1.0 - f[..., None]) + np.float32(rgb)[None, None, :] * f[..., None]
        else:
            img[...] += f[..., None] * np.float32(adds)[None, None, :]
        at.setdefault(name, []).append((int(x), int(y)))

    def streak(p0, p1, level):
        f = np.zeros((h, w), np.float32)
        cv2.line(f, p0, p1, 1.0, 1, cv2.LINE_AA)
        f = cv2.GaussianBlur(f, (0, 0), 0.9)
        return f / float(f.max()) * level

    # ---- what has to go ----
    for dx, dy in ((-300, 0.30), (-120, 0.26), (60, 0.33), (250, 0.29), (-360, 0.52), (330, 0.55)):
        blob("lint", cx + dx, Y(dy), 1.1, (30, 30, 30), into=lint)
    blob("faint", cx + 150, Y(0.60), 1.2, (13, 13, 13), into=lint)
    blob("kept", cx - 60, Y(0.30), 1.1, (30, 30, 30), into=lint)
    blob("rim", x1 - 9, Y(0.58), 1.1, (30, 30, 30), into=lint)
    seam = np.zeros((h, w), np.float32)
    cv2.line(seam, (cx - 80, Y(0.405)), (cx + 240, Y(0.435)), 1.0, 2, cv2.LINE_AA)
    img += (cv2.GaussianBlur(seam, (0, 0), 1.0) * 8.0)[..., None]
    crumb = np.exp(-(((xx - (cx + 80)) / 1.7) ** 2 + ((yy - Y(0.42)) / 2.3) ** 2) / 2.0)
    lint += crumb[..., None] * np.float32((61, 46, 43))
    at["crumb"] = [(cx + 80, Y(0.42))]
    # ---- what has to stay ----
    for k in range(12):
        blob("stitches", cx - 330 + 14 * k, Y(0.36) + k, 1.1, (30, 30, 30))
    for _ in range(170):
        blob("glitter", cx + 210 + int(rng.integers(0, 110)), Y(0.47) + int(rng.integers(0, 110)), 1.1, (30, 30, 30))
    for dx, dy in ((0, 0), (20, 4), (8, 21)):
        disc("studs", cx - 160 + dx, Y(0.47) + dy, 2.6, adds=(60, 60, 60))
    blob("rhinestone", cx - 60, Y(0.55), 1.6, (215, 215, 215))
    disc("bluelight", cx + 30, Y(0.63), 2.2, adds=(0, 17, 58), soft=1.5)
    panel = np.zeros((h, w), bool)
    panel[Y(0.64):Y(0.70), cx - 330:cx - 230] = True
    img[panel] = (np.float32((9, 9, 9))[None, None, :] * weave[..., None])[panel]
    blob("edge", cx - 227, Y(0.67), 1.1, (11, 11, 11))
    img += streak((cx + 120, Y(0.24)), (cx + 330, Y(0.265)), 9.0)[..., None]
    blob("thread", cx + 225, Y(0.2525), 1.2, (24, 24, 24))
    img += streak((cx - 350, Y(0.245)), (cx - 200, Y(0.262)), 5.0)[..., None]
    blob("fibre", cx - 275, Y(0.2535), 1.2, (14, 14, 14))
    tip = np.zeros((h, w), np.float32)
    cv2.fillPoly(tip, [np.array([[cx - 150, Y(0.72)], [cx - 90, Y(0.72)], [cx - 120, Y(0.72) - 34]], np.int32)], 1.0, cv2.LINE_AA)
    img[...] = img * (1.0 - tip[..., None]) + (np.float32((150, 150, 153))[None, None, :] * volume[..., None]) * tip[..., None]
    at["tip"] = [(cx - 120, Y(0.72) - 31)]
    disc("button", cx - 250, Y(0.42), 15.0, rgb=(150, 150, 152))
    disc("large", cx + 330, Y(0.40), 8.0, adds=(40, 40, 40))
    blob("level", cx + 70, Y(0.53), 1.2, (4.5, 4.5, 4.5))
    blob("grainy", cx - 330, Y(0.58), 1.2, (9, 9, 9))
    blob("top", cx + 20, TOP_OF_MASK + 2, 1.1, (30, 30, 30))
    hand = np.zeros((h, w), np.float32)
    cv2.ellipse(hand, (cx + 110, Y(0.685)), (60, 22), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    img[...] = img * (1.0 - hand[..., None]) + np.float32((30, 27, 26))[None, None, :] * hand[..., None]
    lit = np.zeros((h, w), np.float32)
    cv2.ellipse(lit, (cx + 150, Y(0.685) - 12), (22, 4), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    img[...] = img * (1.0 - lit[..., None]) + np.float32((205, 152, 132))[None, None, :] * lit[..., None]
    nail = np.exp(-(((xx - (cx + 150)) / 1.6) ** 2 + ((yy - (Y(0.685) + 6)) / 1.3) ** 2) / 2.0)
    img += nail[..., None] * np.float32((80, 70, 68))
    at["nail"] = [(cx + 150, Y(0.685) + 6)]
    blob("outline", x1 - 4, Y(0.45), 1.1, (30, 30, 30))
    blob("on_light", cx - 200, Y(0.755), 1.2, (22, 22, 22))
    blob("on_blue", cx + 100, Y(0.86), 1.2, (30, 30, 30))
    for dx, dy in ((-700, 0.4), (720, 0.6)):
        blob("backdrop", cx + dx, Y(dy), 1.2, (40, 40, 40))
    keep = np.zeros((h, w), np.float32)
    cv2.circle(keep, (cx - 60, Y(0.30)), 40, 1.0, -1)
    # the grain of a camera: 1.5 levels a channel - a third of it on the patch of 'level', 1.7 times on that of 'grainy'
    amp = np.full((h, w), 1.5, np.float32)
    amp[np.hypot(xx - at["level"][0][0], yy - at["level"][0][1]) < 50] = 0.5
    amp[np.hypot(xx - at["grainy"][0][0], yy - at["grainy"][0][1]) < 50] = 2.6   # (with 3.5 the clothing mask leaves the patch out)
    img += rng.standard_normal((h, w, 3)).astype(np.float32) * amp[..., None]
    return (np.clip(img + lint, 0, 255).astype(np.uint8), core,
            dict(at=at, keep=keep, clean=np.clip(img, 0, 255).astype(np.uint8), cx=cx))


TOP_OF_MASK = 712      # the row where the clothing mask of _lint_frame begins, under the head zone (check_specks asserts it)
SPECKS_GO = {"lint": 6, "faint": 1, "crumb": 1, "rim": 1}       # what has to go on the frame of _lint_frame (and "kept", where not kept)
# what has to stay, and the rule that holds each: (the verdict - None: it is no candidate at all, the constants that
# switch that rule off - None: the rule has none)
SPECKS_STAY = {
    "stitches": ("row", dict(CLOTH_SPECK_ROW=10 ** 6)),
    "studs": ("alike", dict(CLOTH_SPECK_ALIKE=10 ** 6)),
    "rhinestone": ("glint", dict(CLOTH_SPECK_GLINT=256.0)),
    "bluelight": ("tint", dict(CLOTH_SPECK_TINT=10.0 ** 6)),
    "edge": ("step", dict(CLOTH_SPECK_STEP=10.0 ** 6)),
    "fibre": ("line", dict(CLOTH_SPECK_LINE=10.0 ** 6)),
    "nail": ("skin", dict(CLOTH_SPECK_WARM=1.0)),
    "on_light": ("light", dict(CLOTH_SPECK_CLOTH=255.0)),
    "on_blue": ("colour", dict(CLOTH_SPECK_GREY=255.0)),
    "outline": ("border", None),
    "top": ("border", None),
    "level": (None, dict(CLOTH_SPECK_LEVEL=2.0)),
    "grainy": (None, dict(CLOTH_SPECK_SIGMAS=1.5)),
}


def check_specks():
    """
    Specks on dark clothes (4.24.0; CLOTH_SPECK_* of engine.py). The owner, 2026-12-05, on his result of 0Q5A0942
    with ten places circled on the boy's black polo: «на одягу є прилишпше всякий мусор треба щоб приберало».
    The clothing tool left them alone - it evens creases and stains and keeps what is fine. Since 4.24.0 «Рівняти
    одяг» closes them too: a light dot of a few pixels, alone on dark grey cloth. What is like a speck and is none
    stays - a row of stitches, glitter, studs, a stone that shines, a dot of coloured light, the edge of two
    cloths, a thread, a fingernail of a hand in the shade - and so does every speck on light or coloured cloth.
    """
    img, core, g = _lint_frame()
    h, w = img.shape[:2]
    mask = _dress_mask(img, core)
    f0 = img.astype(np.float32) / 255.0
    at = g["at"]
    lum = lambda im: im.astype(np.float32) @ np.float32([0.299, 0.587, 0.114])  # noqa: E731

    def search(keep=None, **consts):
        found = []
        with _engine_const(**consts):
            specks = ENG._cloth_specks(f0, mask, core, keep_small=keep, found=found)
        return specks, found

    def said(found, name):
        """the verdicts of the candidates at every place of a thing: a list of sets"""
        got = []
        for x, y in at[name]:
            got.append({q["verdict"] for q in found if abs(q["x"] + 0.5 * q["w"] - x) <= 6 and abs(q["y"] + 0.5 * q["h"] - y) <= 6})
        return got

    # ---- 1. what is a speck -------------------------------------------------------------------------------------
    bad, notes = [], []
    t0 = time.perf_counter()
    specks, found = search(keep=g["keep"])
    t_search = time.perf_counter() - t0
    n_speck = sum(1 for q in found if q["verdict"] == "speck")
    for name, n in SPECKS_GO.items():
        got = said(found, name)
        if sum(1 for s in got if s == {"speck"}) != n:
            bad.append(f"'{name}' has to go: {n} of {n} must be specks, the search says {got}")
    if n_speck != sum(SPECKS_GO.values()):
        bad.append(f"{sum(SPECKS_GO.values())} things have to go on this frame, the search takes {n_speck}: "
                   + str(sorted((q['x'], q['y']) for q in found if q['verdict'] == 'speck')))
    for name, (verdict, _) in SPECKS_STAY.items():
        got = said(found, name)
        if any(s != ({verdict} if verdict else set()) for s in got):
            bad.append(f"'{name}' has to stay, " + (f"by the rule '{verdict}'" if verdict else "as no candidate at all") + f": the search says {got}")
    # (where the cloth is ironed, as the search reads it: the mask at its own size, enlarged without smoothing)
    tx, ty = at["top"][0]
    first = int(np.flatnonzero(cv2.resize((mask >= ENG.CLOTH_SPECK_ON).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)[:, tx])[0])
    above, below = (float(lum(g["clean"])[rows, tx - 10:tx + 11].mean()) for rows in (slice(ty - 32, ty - 12), slice(ty + 10, ty + 30)))
    if first != TOP_OF_MASK or abs(above - below) > 2.0:
        bad.append(f"the frame of this check must be one where the clothing mask ends on plain cloth at row {TOP_OF_MASK} (the dot 'top' lies "
                   f"2 px inside it): it begins at row {first}; the cloth is {above:.1f} above and {below:.1f} below")
    got = said(found, "glitter")
    if any("speck" in s for s in got) or sum(1 for s in got if s & {"row", "many", "alike"}) < 0.9 * len(got):
        bad.append(f"glitter has to stay, as a pattern (row / many / alike): {sum(1 for s in got if 'speck' in s)} of {len(got)} dots are "
                   f"specks, {sum(1 for s in got if s & {'row', 'many', 'alike'})} are a pattern")
    for name in ("thread", "tip", "button", "large", "kept", "backdrop"):
        got = said(found, name)
        if any("speck" in s for s in got):
            bad.append(f"'{name}' has to stay: the search says {got}")
    # where the user wants the frame as it was: without the zone that dot is a speck like the others
    _, found_all = search()
    if said(found_all, "kept") != [{"speck"}] or said(found, "kept") != [set()]:
        bad.append(f"a speck where the user wants the frame as it was must not even be looked at, and is a speck without that zone: "
                   f"{said(found, 'kept')} / {said(found_all, 'kept')}")
    # each rule is what holds its thing: switched off, the thing is taken
    alone = {}
    for name, (verdict, consts) in SPECKS_STAY.items():
        if consts is None:
            continue
        _, found_off = search(keep=g["keep"], **consts)
        alone[name] = sum(1 for s in said(found_off, name) if s == {"speck"})
        if alone[name] == 0:
            bad.append(f"the frame of this check must be one where the rule {verdict or tuple(consts)[0]!r} is what keeps '{name}': without "
                       f"it the search says {said(found_off, name)}")
    _, found_off = search(keep=g["keep"], CLOTH_SPECK_ROW=10 ** 6, CLOTH_SPECK_NEAR=10 ** 6, CLOTH_SPECK_CROWD=10 ** 6, CLOTH_SPECK_ALIKE=10 ** 6)
    alone["glitter"] = sum(1 for s in said(found_off, "glitter") if s == {"speck"})
    if alone["glitter"] < 5:
        bad.append(f"the frame of this check must be one where the rules for patterns are what keeps the glitter: without them "
                   f"{alone['glitter']} of its dots are specks")
    # no people, no clothes: nothing
    if ENG._cloth_specks(f0, mask, np.zeros_like(core)) is not None or ENG._cloth_specks(f0, np.zeros_like(mask), core) is not None \
            or ENG._cloth_specks(f0, None, core) is not None:
        bad.append("without people or without clothes there is nothing to look for")
    report("specks", not bad, f"what is a speck: on a drawn dark garment six dots of lint, a faint one, one near the outline and a crumb on a seam are taken "
           f"({n_speck} of {len(found)} candidates, {t_search:.2f} s); a row of stitches, glitter ({len(at['glitter'])} dots), studs, a stone "
           f"that shines, a dot of blue light, a dot at the edge of two cloths, a fibre, a thread, a fingernail of a hand in the shade, a dot "
           f"at the outline and one where the mask ends on plain cloth, one under what counts and one within the grain of a coarse patch, "
           f"dots on light and on blue cloth and on the wall stay; each rule is what holds its thing (without it taken: "
           + ", ".join(f"{k} {v}" for k, v in alone.items()) + "); a zone the user keeps is not looked at"
           if not bad else "wrong:\n  " + "\n  ".join(bad))

    # ---- 2. how it is closed --------------------------------------------------------------------------------------
    bad = []
    out = f0.copy()
    sil = cv2.resize(core, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    alpha, n = H.make_engine(E, sil)._clean_cloth_specks(out, mask, core, keep_small=g["keep"])
    out_u8 = np.clip(np.rint(out * 255.0), 0, 255).astype(np.uint8)
    places = [p for name in SPECKS_GO for p in at[name]]
    near = np.zeros((h, w), bool)
    for x, y in places:
        near[y - 9:y + 10, x - 9:x + 10] = True
    if n != len(places):
        bad.append(f"{len(places)} specks must be closed, the stats say {n}")
    left_before = min(float((lum(img) - lum(g["clean"]))[y - 4:y + 5, x - 4:x + 5].max()) for x, y in places)
    left = {p: float(np.abs(lum(out_u8) - lum(g["clean"]))[p[1] - 4:p[1] + 5, p[0] - 4:p[0] + 5].max()) for p in places}
    on_seam = left.pop(at["crumb"][0])      # (the crumb lies on a seam of 8 levels: the patch has the tone around, not the ridge)
    if max(left.values()) > 6.0:
        bad.append(f"a closed speck must leave no more than the grain of the cloth (6 levels; its sigma is 1.1): up to "
                   f"{max(left.values()):.1f} at {max(left, key=left.get)}")
    if on_seam > 9.0:
        bad.append(f"a crumb on a seam of 8 levels may leave the seam flat under it and no more (9 levels): {on_seam:.1f}")
    # the skirt of a speck goes with it: on average nothing is left right around where it was
    skirt = max(float((lum(out_u8) - lum(g["clean"]))[y - 3:y + 4, x - 3:x + 4].mean()) for x, y in left)
    if skirt > 0.6:
        bad.append(f"a speck goes with its skirt: the 7 x 7 px around one are still {skirt:.2f} levels lighter than the cloth on average (at most 0.6)")
    changed = np.abs(out_u8.astype(np.int16) - img.astype(np.int16)).max(axis=2)
    if int(changed[~near].max()) != 0:
        ys, xs = np.nonzero((changed > 0) & ~near)
        bad.append(f"nothing but the specks may change: {ys.size} px changed further than 9 px from them, e.g. at ({xs[0]}, {ys[0]})")
    if alpha is None or float(alpha[changed > 1].min(initial=1.0)) < 0.5:
        bad.append("the layer must show every pixel of a closed speck: "
                   + ("it shows nothing" if alpha is None else f"it is {alpha[changed > 1].min(initial=1.0):.2f} on a changed pixel"))
    if alpha is not None and float(alpha[~near].max()) > 0.0:
        bad.append(f"the layer of the specks must show nothing but the specks: it is {alpha[~near].max():.2f} further than 9 px from them")
    # the patch has the grain of the cloth (a flat patch on a lit weave shows)
    hp = lambda im: lum(im) - cv2.GaussianBlur(lum(im), (0, 0), 1.2)  # noqa: E731
    cloth = cv2.erode(core, np.ones((41, 41), np.uint8)) > 0           # (the dot at the rim is left out: the outline is no grain)
    hole = (changed > 0) & near & cloth
    ring = cv2.dilate(hole.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool) & ~cv2.dilate(hole.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    grain = float(hp(out_u8)[hole].std() / hp(g["clean"])[ring].std())
    if not 0.6 < grain < 1.5:
        bad.append(f"the patches must have the grain of the cloth around them: x{grain:.2f} of it")
    report("specks", not bad, f"how a speck is closed: {n} specks of {left_before:.0f} levels and more leave at most {max(left.values()):.1f} "
           f"(the grain of the cloth; {skirt:.2f} on average around the worst) - the crumb on a seam {on_seam:.1f}, the seam of 8 levels is "
           f"flat under it; the patches have "
           f"x{grain:.2f} of the grain around them; {int((changed > 0).sum())} px of the frame changed, all within 9 px of a speck, and the "
           f"layer shows exactly those" if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_lint():
    """
    The specks on dark clothes in the program (4.24.0; the rules themselves are in check_specks): «Застосувати», the
    one-shot way, the eraser, a selection, the switch «Рівняти одяг».
    """
    img, core, g = _lint_frame()
    h, w = img.shape[:2]
    at = g["at"]
    lum = lambda im: im.astype(np.float32) @ np.float32([0.299, 0.587, 0.114])  # noqa: E731
    sil = cv2.resize(core, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    places = [p for name in SPECKS_GO for p in at[name]]
    bad = []
    rgba = np.dstack([img, np.full((h, w), 255, np.uint8)])
    on = dict(H.STD, dressSmooth=True, dressStrength=45)
    every = places + at["kept"]
    yy, xx = np.mgrid[0:h, 0:w]
    person = cv2.erode(core, np.ones((25, 25), np.uint8)) > 0

    def here_of(out_rgba):
        a = out_rgba[..., 3:4].astype(np.float32) / 255.0
        return np.clip(np.rint(img.astype(np.float32) * (1.0 - a) + out_rgba[..., :3].astype(np.float32) * a), 0, 255).astype(np.int16)

    def height(image, x, y):
        """how far the thing at (x, y) stands out of the cloth around it"""
        box = lum(image)[y - 12:y + 13, x - 12:x + 13]
        return float(box[8:17, 8:17].max() - np.median(box))

    def judge(label, here, stats, gone, plain):
        """`gone`: the specks that have to be closed; `plain`: the same run with the speck search switched off"""
        if stats.get("cloth_specks") != len(gone):
            bad.append(f"{label}: {len(gone)} specks must be closed, the stats say {stats.get('cloth_specks')}")
        worst = max(height(here, x, y) for x, y in gone) if gone else 0.0
        if worst > 7.0:
            bad.append(f"{label}: a speck that had to go still stands {worst:.1f} levels out of the cloth")
        far = np.ones((h, w), bool)
        for x, y in gone:
            far &= np.hypot(xx - x, yy - y) >= 10.0
        moved = np.abs(here - plain).max(axis=2)
        if int(moved[far].max()) > 1:
            ys, xs = np.nonzero((moved > 1) & far)
            bad.append(f"{label}: nothing but the specks may differ from the same run without the speck search (by more than a level, "
                       f"further than 10 px from one): {ys.size} px, up to {int(moved[far].max())} levels, e.g. at ({xs[0]}, {ys[0]})")
        return worst

    def one_shot(params, sel=None, **consts):
        with _engine_const(**consts):
            out, st = _quiet(H.make_engine(E, sil).process, rgba, 8, dict(params), selection_alpha=sel)
        return out, st

    # the one-shot way
    out_p, st_p = one_shot(on)
    out_plain, _ = one_shot(on, CLOTH_SPECK_ON=2.0)
    plain_p = here_of(out_plain)
    worst_p = judge("one-shot", here_of(out_p), st_p, every, plain_p)
    shown = min(int(out_p[y - 2:y + 3, x - 2:x + 3, 3].min()) for x, y in every)
    if shown < 250:
        bad.append(f"one-shot: the layer must show every closed speck whole: {shown} of 255 at one of them")
    if min(height(plain_p, x, y) for x, y in every) < 10.0:
        bad.append("the frame of this check must be one where the ironing alone leaves every speck standing (10 levels and more): "
                   + ", ".join(f"{height(plain_p, x, y):.0f}" for x, y in every))
    out_off, st_off = one_shot(dict(on, dressSmooth=False))
    if st_off.get("cloth_specks") != 0 or int(out_off[..., 3][person].max()) != 0:
        bad.append(f"one-shot with «Рівняти одяг» off: no speck may be closed and the people are no part of the layer: the stats say "
                   f"{st_off.get('cloth_specks')}, the layer reaches {int(out_off[..., 3][person].max())} of 255 on them")
    # inside a selection: three of the six, and nothing outside it
    sel = np.zeros((h, w), np.uint8)
    inside = at["lint"][:3]
    for x, y in inside:
        cv2.circle(sel, (x, y), 60, 255, -1)
    out_s, st_s = one_shot(on, sel)
    judge("one-shot in a selection", here_of(out_s), st_s, inside, here_of(one_shot(on, sel, CLOTH_SPECK_ON=2.0)[0]))
    if int(out_s[..., 3][sel == 0].max()) != 0:
        bad.append("one-shot in a selection: the layer reaches outside the selection")
    # the window: «Застосувати»
    eng = H.make_engine(E, sil)
    r = _quiet(eng.start_session, rgba, 8, dict(on))

    def apply(dress=True, **consts):
        with _engine_const(**consts):
            out, _, st = _quiet(eng.apply_session, r["session_id"], 100.0, False, dress, 45.0)
        return out, st

    out_a, st_a = apply()
    worst_a = judge("«Застосувати»", here_of(out_a), st_a, every, here_of(apply(CLOTH_SPECK_ON=2.0)[0]))
    shown_a = min(int(out_a[y - 2:y + 3, x - 2:x + 3, 3].min()) for x, y in every)
    if shown_a < 250:
        bad.append(f"«Застосувати»: the layer must show every closed speck whole: {shown_a} of 255 at one of them")
    out_a0, st_a0 = apply(dress=False)
    if st_a0.get("cloth_specks") != 0 or int(out_a0[..., 3][person].max()) != 0:
        bad.append(f"«Застосувати» with «Рівняти одяг» off: no speck may be closed and the people are no part of the layer: the stats "
                   f"say {st_a0.get('cloth_specks')}, the layer reaches {int(out_a0[..., 3][person].max())} of 255 on them")
    # the eraser over one speck: that one stays, with the cloth around it
    kx, ky = at["kept"][0]
    _quiet(eng.edit_session_mask, r["session_id"], "stroke", [{"x": kx / w, "y": ky / h, "norm": 1}], 14.0, True, True, 45.0)
    out_e, st_e = apply()
    judge("«Застосувати» after the eraser", here_of(out_e), st_e, places, here_of(apply(CLOTH_SPECK_ON=2.0)[0]))
    if int(out_e[ky - 6:ky + 7, kx - 6:kx + 7, 3].max()) != 0:
        bad.append("«Застосувати» after the eraser: the erased place is still part of the layer")
    report("lint", not bad, f"in the program: the one-shot way and «Застосувати» close all {len(every)} specks of the drawn garment and "
           f"say so in the stats (what stands out where one was: {worst_p:.1f} / {worst_a:.1f} levels; the ironing alone leaves them "
           f"standing), the layer shows each whole, and no other pixel differs by more than a level from the same run without the speck "
           f"search; with «Рівняти одяг» "
           f"off none is closed and the people are no part of the layer; in a selection only those inside it ({len(inside)}), and the "
           f"layer ends with it; under the eraser a speck stays" if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_speed():
    bad = []
    n = 0
    for (w, h, seed) in ((1500, 2000, 11), (2000, 1500, 12)) + (((2600, 1731, 13),) if FULL else ()):
        img, sil = H.make_studio_image(w, h, n_dust=140, n_hair=10, seed=seed, lowkey=(seed == 12))
        marks = {}
        for mode in ("fast", "quality"):
            eng = H.make_engine(E, sil)
            oc = {}
            _, st = _quiet(eng.process, img, 8, dict(H.STD, speedMode=mode), out_cache=oc)
            marks[mode] = (oc["heal_mask_full"] > 0, st["seam_px"], st["spot_px"])
        n += 1
        if not np.array_equal(marks["fast"][0], marks["quality"][0]) or marks["fast"][1:] != marks["quality"][1:]:
            bad.append(f"{w}x{h}: fast marks {int(marks['fast'][0].sum())} px, quality {int(marks['quality'][0].sum())} px")
        if int(marks["fast"][0].sum()) < 500:
            bad.append(f"{w}x{h}: almost nothing was found on a dusty frame")
        # the green preview shows the very same marks
        eng = H.make_engine(E, sil)
        green, _ = _quiet(eng.preview_action_mask, img, 8, dict(H.STD, speedMode="fast"))
        heal = marks["quality"][0]
        missed = int((heal & (green == 0)).sum())
        extra = int(((green > 0) & (cv2.dilate(heal.astype(np.uint8), np.ones((3, 3), np.uint8)) == 0)).sum())
        if missed or extra:
            bad.append(f"{w}x{h}: green preview differs from the cleaning ({missed} px not shown, {extra} px shown but not cleaned)")
    report("speed", not bad, f"{n} frames: the full fill (the only mode of the panel since 4.7.0), the fast fill (the light preview draws with it) and the green preview mark the same defects" if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_smoke():
    bad = []
    w, h = 1500, 2000
    rng = np.random.default_rng(21)
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=21)
    # soft wisps, like real smoke (hard-edged noise would be taken for cables and stands by both versions)
    wisps = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 10.0)
    wisps *= 6.0 / float(wisps.std())
    cloud = np.zeros((h, w), np.float32)
    cv2.ellipse(cloud, (int(w * 0.17), int(h * 0.30)), (int(w * 0.13), int(h * 0.16)), 0, 0, 360, 1.0, -1)
    cloud = cv2.GaussianBlur(cloud, (0, 0), 25)
    smoky = np.clip(img.astype(np.float32) + (wisps * cloud)[..., None], 0, 255).astype(np.uint8)

    def smoke_map(mod, image, silhouette):
        eng = H.make_engine(mod, silhouette)
        fg, corem = eng._clean_fg_mask(np.clip(silhouette * 255, 0, 255).astype(np.uint8), w, h, 70.0)
        sm = eng._compute_protection_maps_small(image, fg, corem, 80.0, True, True)[2]
        return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR) > 100, fg

    new_plain, fg = smoke_map(E, img, sil)
    # the strip of backdrop right next to the person, above the floor shadow (a shadow is structure of its own)
    near = (cv2.dilate((fg > 22).astype(np.uint8), np.ones((121, 121), np.uint8)) > 0) & (fg < 8)
    near[int(h * 0.60):] = False
    ring_new = float(new_plain[near].mean())
    if ring_new > 0.03:
        bad.append(f"no smoke in the frame, yet {ring_new * 100:.0f}% of the backdrop next to the person is 'smoke'")
    new_smoky, _ = smoke_map(E, smoky, sil)
    in_cloud = cloud > 0.6
    got = float(new_smoky[in_cloud].mean())
    if got < 0.8:
        bad.append(f"only {got * 100:.0f}% of a real smoke cloud is protected")
    note = f"ring around the person {ring_new * 100:.1f}%, smoke cloud protected {got * 100:.0f}%"
    if E_OLD is not None:
        old_plain, _ = smoke_map(E_OLD, img, sil)
        old_smoky, _ = smoke_map(E_OLD, smoky, sil)
        note += f" (v3.2.1: ring {old_plain[near].mean() * 100:.0f}%, cloud {old_smoky[in_cloud].mean() * 100:.0f}%)"
        if got < 0.9 * float(old_smoky[in_cloud].mean()):
            bad.append("smoke is protected worse than in v3.2.1")
        # a frame with smoke and nobody in it: nothing may differ from v3.2.1
        bare, nobody = _plain_frame(w, h, seed=22, person=False)
        bare = np.clip(bare.astype(np.float32) + (wisps * cloud)[..., None], 0, 255).astype(np.uint8)
        a, _ = smoke_map(E, bare, nobody)
        b, _ = smoke_map(E_OLD, bare, nobody)
        if float(a[in_cloud].mean()) < 0.8 or float((a != b).mean()) > 0.0005:
            bad.append(f"frame without people: smoke map differs from v3.2.1 on {(a != b).mean() * 100:.2f}% of the pixels")

    # The automatic mode ("smokeAuto", asked for by the plugin): smoke is protected only when the frame has smoke.
    # A dirty floor gives small mottled patches that look like thin smoke; protecting them keeps exactly the dirt.
    dirt = np.zeros((h, w), np.float32)
    cv2.ellipse(dirt, (int(w * 0.30), int(h * 0.93)), (int(w * 0.06), int(h * 0.022)), 0, 0, 360, 1.0, -1)
    cv2.ellipse(dirt, (int(w * 0.72), int(h * 0.95)), (int(w * 0.055), int(h * 0.020)), 0, 0, 360, 1.0, -1)
    dirt = cv2.GaussianBlur(dirt, (0, 0), 12)
    dirty = np.clip(img.astype(np.float32) + (wisps * dirt)[..., None], 0, 255).astype(np.uint8)

    def texture(a, zone, band=(4.0, 20.0)):
        g = a.astype(np.float32).mean(axis=2)
        mid = cv2.GaussianBlur(g, (0, 0), band[0]) - cv2.GaussianBlur(g, (0, 0), band[1])
        return float(np.sqrt((mid[zone > 0.6] ** 2).mean()))

    def cleaned(frame, zone, band=(4.0, 20.0), **over):
        eng = H.make_engine(E, sil)
        out, stats = _quiet(eng.process, frame, 8, dict(H.STD, spots=0, seamOn=False, speedMode="fast", **over))
        return stats.get("smoke") or {}, texture(_comp(frame, out), zone, band) / texture(frame, zone, band)

    sm, kept = cleaned(dirty, dirt, smokeAuto=True)
    if sm.get("found") is not False or sm.get("protected") != 0.0 or sm.get("on") is not True or sm.get("auto") is not True or kept > 0.7:
        bad.append(f"dirty floor, automatic mode: {sm}, {kept * 100:.0f}% of the dirt left")
    note += f"; automatic mode: dirty patches are cleaned ({kept * 100:.0f}% left"
    sm, kept = cleaned(dirty, dirt)
    if not (sm.get("protected", 0) > 0.01) or sm.get("auto") is not False or kept < 0.95:
        bad.append(f"dirty floor without the automatic mode must behave as before (everything smoke-like kept): {sm}, {kept * 100:.0f}% left")
    note += f", without it {kept * 100:.0f}%)"
    sm, kept = cleaned(dirty, dirt, smokeAuto=True, smoke=ENG.SMOKE_ALWAYS_FROM)
    if not (sm.get("protected", 0) > 0.01) or sm.get("auto") is not False or kept < 0.95:
        bad.append(f"slider at {ENG.SMOKE_ALWAYS_FROM:.0f}: smoke must be protected without asking for evidence: {sm}, {kept * 100:.0f}% left")
    sm, kept = cleaned(smoky, cloud, smokeAuto=True)
    if sm.get("found") is not True or not (sm.get("protected", 0) > 0.05) or kept < 0.95:
        bad.append(f"a real cloud, automatic mode: {sm}, {kept * 100:.0f}% of its texture left")
    note += f", a real cloud is kept ({kept * 100:.0f}%)"
    sm, kept = cleaned(smoky, cloud, smokeAuto=True, smokeOn=False)
    if sm.get("on") is not False or sm.get("found") is not True or sm.get("protected") != 0.0 or kept > 0.8:
        bad.append(f"a real cloud, protection off: {sm}, {kept * 100:.0f}% of its texture left")
    # the window says what it saw: with the first scan and with every refresh
    eng = H.make_engine(E, sil)
    win = dict(H.STD, speedMode="fast", smokeAuto=True)
    r1 = _quiet(eng.start_session, smoky, 8, dict(win))
    r2 = _quiet(eng.recompute_session, r1["session_id"], dict(win, smokeOn=False), True, None, True)
    r3 = _quiet(eng.recompute_session, r1["session_id"], dict(win, smokeOn=False), True, None, False)
    s1, s2, s3 = r1.get("smoke") or {}, r2.get("smoke") or {}, r3.get("smoke") or {}
    if s1.get("found") is not True or not (s1.get("protected", 0) > 0.05) or r1["scene"].get("smoke") != s1 or r1["stats"].get("smoke") != s1:
        bad.append(f"the window must say that smoke was found and protected: {s1}")
    if s2.get("on") is not False or s2.get("protected") != 0.0 or s2.get("found") is not True or s3 != s2:
        bad.append(f"after the protection is switched off the window must say so (light and full refresh alike): {s2} / {s3}")

    # ---- The smoke switch as the user's word ("smokeFaint", sent by the plugin since 4.11.0) ----
    # His report on 4.10.0: on a light backdrop the program knows the smoke where there is much of it and not where
    # there is little, and "I press that there is smoke and it says no, there is none".
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    def billows(seed_b, sigma=22.0, std=2.0):   # thin smoke: soft billows of two levels, no fine wisps
        b = cv2.GaussianBlur(np.random.default_rng(seed_b).standard_normal((h, w)).astype(np.float32), (0, 0), sigma)
        return b * (std / float(b.std()))

    def oval(cx, cy, rx, ry, soft):
        m = np.zeros((h, w), np.float32)
        cv2.ellipse(m, (int(w * cx), int(h * cy)), (int(w * rx), int(h * ry)), 0, 0, 360, 1.0, -1)
        return cv2.GaussianBlur(m, (0, 0), soft)

    def with_smoke(pattern, zone):
        return np.clip(img.astype(np.float32) + (pattern * zone)[..., None], 0, 255).astype(np.uint8)

    def word_map(image, strength=80.0):
        """The smoke map with the switch taken on trust, at the size of the frame."""
        eng_w = H.make_engine(E, sil)
        fg_w, core_w = eng_w._clean_fg_mask(np.clip(sil * 255, 0, 255).astype(np.uint8), w, h, 70.0)
        sm_w = eng_w._compute_protection_maps_small(image, fg_w, core_w, float(strength), True, True, smoke_faint=True)[2]
        return cv2.resize(sm_w, (w, h), interpolation=cv2.INTER_LINEAR) > 100

    thin_band = (11.0, 44.0)
    in_thin = cloud > 0.6
    thin = with_smoke(billows(5), cloud)
    sm, old_left = cleaned(thin, cloud, band=thin_band, smokeAuto=True)   # the way of 4.10.0: this is his report
    if sm.get("found") is not False or sm.get("protected") != 0.0 or old_left > 0.6:
        bad.append(f"the thin cloud of this check must be one that the search by wisps does not see: {sm}, {old_left * 100:.0f}% left")
    sm, kept = cleaned(thin, cloud, band=thin_band, smokeAuto=True, smokeFaint=True)
    if sm.get("faint") is not True or sm.get("auto") is not False or not (sm.get("protected", 0) > 0.04) or kept < 0.9:
        bad.append(f"thin smoke with the switch on must be protected on the user's word: {sm}, {kept * 100:.0f}% of its texture left")
    note += f"; the switch as the user's word: thin smoke kept {kept * 100:.0f}% (the way of 4.10.0: {old_left * 100:.0f}%)"
    sm, kept = cleaned(smoky, cloud, smokeAuto=True, smokeFaint=True)
    if sm.get("found") is not True or not (sm.get("protected", 0) > 0.05) or kept < 0.95:
        bad.append(f"a real cloud with the switch on: {sm}, {kept * 100:.0f}% of its texture left")
    # nothing on a clean wall, nothing next to the person
    plain_w = word_map(img)
    wall_w, ring_w = float(plain_w[: int(h * 0.45)].mean()), float(plain_w[near].mean())
    if wall_w > 0.01 or ring_w > 0.03:
        bad.append(f"no smoke in the frame, the switch on: {wall_w * 100:.1f}% of the wall and {ring_w * 100:.1f}% of the ring around the person are 'smoke'")
    # the slider: under SMOKE_SOFT_FROM only wisps count, higher up it reaches thinner smoke
    got_lo = float(word_map(thin, ENG.SMOKE_SOFT_FROM - 1.0)[in_thin].mean())
    got_60 = float(word_map(thin, 60.0)[in_thin].mean())
    got_80, got_95 = float(word_map(thin)[in_thin].mean()), float(word_map(thin, 95.0)[in_thin].mean())
    thinner = with_smoke(billows(5, 22.0, 1.5), cloud)   # a cloud that 80 % takes in part only
    more_80, more_95 = float(word_map(thinner)[in_thin].mean()), float(word_map(thinner, 95.0)[in_thin].mean())
    if got_lo > 0.02 or got_80 < 0.75 or got_60 > got_80 - 0.1 or got_95 < got_80 or more_95 < more_80 + 0.05:
        bad.append(f"thin smoke by the slider: {got_lo * 100:.0f}% of the cloud under {ENG.SMOKE_SOFT_FROM:.0f}, {got_60 * 100:.0f}% at 60, "
                   f"{got_80 * 100:.0f}% at 80, {got_95 * 100:.0f}% at 95; of a thinner cloud {more_80 * 100:.0f}% at 80 and "
                   f"{more_95 * 100:.0f}% at 95 (every step up must reach thinner smoke)")
    note += f", {got_80 * 100:.0f}% of its cloud at 80 and {got_95 * 100:.0f}% at 95"
    # soft smoke that is strong enough for the threshold of the lowest step: at SMOKE_SOFT_FROM the soft search is
    # on, one percent lower only the wisps count (and this cloud has none)
    strong = with_smoke(billows(5, 28.0, 5.0), cloud)
    at_from = float(word_map(strong, ENG.SMOKE_SOFT_FROM)[in_thin].mean())
    under_from = float(word_map(strong, ENG.SMOKE_SOFT_FROM - 1.0)[in_thin].mean())
    if at_from < 0.5 or under_from > 0.02:
        bad.append(f"strong soft smoke without wisps: {at_from * 100:.0f}% of the cloud at {ENG.SMOKE_SOFT_FROM:.0f} % "
                   f"(the soft search is on), {under_from * 100:.0f}% one percent lower (only the wisps count)")
    # one direction is not smoke: the soft rim of a pool of light on the wall
    r_pool = np.sqrt((xx - 0.30 * w) ** 2 + (yy - 0.30 * h) ** 2)
    pool = 1.0 / (1.0 + np.exp((r_pool - 0.20 * w) / 18.0))
    lit = np.clip(img.astype(np.float32) * (1.0 + 0.30 * pool[..., None]), 0, 255).astype(np.uint8)
    rim = float(word_map(lit)[np.abs(r_pool - 0.20 * w) < 60].mean())
    if rim > 0.3:
        bad.append(f"the rim of a pool of light is taken for smoke on {rim * 100:.0f}% of its length")
    note += f"; rim of a pool of light {rim * 100:.0f}%"
    # the floor next to the feet: dirt stays dirt until the slider says "everything" (100 %)
    line = ENG.SMOKE_FLOOR_FROM
    for value, limit in ((80.0, None), (95.0, None), (100.0, 0.95)):
        sm, kept = cleaned(dirty, dirt, smokeAuto=True, smokeFaint=True, smoke=value)
        in_dirt = float(word_map(dirty, value)[dirt > 0.6].mean())
        if limit is None and (kept > 0.7 or in_dirt > 0.02):
            bad.append(f"dirty floor, the switch on, slider {value:.0f}: {kept * 100:.0f}% of the dirt left, {in_dirt * 100:.0f}% of it protected")
        if limit is not None and (kept < limit or in_dirt < 0.9):
            bad.append(f"slider {value:.0f} means everything soft, the floor too: {kept * 100:.0f}% of the dirt left, {in_dirt * 100:.0f}% of it protected")
    # thin smoke that comes down to the floor is kept there too; thin smoke on the floor alone only at 100 %
    low = oval(0.22, line + 0.02, 0.16, 0.15, 25)
    under = (low > 0.6) & (yy > (line + 0.04) * h)
    down = float(word_map(with_smoke(billows(6), low))[under].mean())
    alone = oval(0.22, line + 0.175, 0.16, 0.05, 20)
    alone_img = with_smoke(billows(6), alone)
    alone_80, alone_100 = float(word_map(alone_img)[alone > 0.6].mean()), float(word_map(alone_img, 100.0)[alone > 0.6].mean())
    if down < 0.9 or alone_80 > 0.05 or alone_100 < 0.9:
        bad.append(f"thin smoke at the floor: {down * 100:.0f}% of the part under the line of a cloud that comes from above; "
                   f"a cloud on the floor alone {alone_80 * 100:.0f}% at 80 and {alone_100 * 100:.0f}% at 100")
    note += f"; floor: dirt cleaned, smoke from above kept {down * 100:.0f}%, alone {alone_80 * 100:.0f}% / {alone_100 * 100:.0f}% at 100"
    # A line is not smoke. (1) A soft straight line across the wall, crossed by the fall-off of the light: two
    # straight things that cross have two directions too - the light is taken out first, up to the very border.
    row_l = int(0.35 * h)
    step_l = 1.0 / (1.0 + np.exp(-np.clip((yy - row_l) / 4.0, -50, 50)))
    lined = np.clip(img.astype(np.float32) - 9.0 * step_l[..., None], 0, 255).astype(np.uint8)
    on_line = np.abs(yy - row_l) < 10
    ends = on_line & ((xx < 0.08 * w) | (xx > 0.92 * w))
    for value in (80.0, 95.0, 100.0):
        got_l = word_map(lined, value)
        if float(got_l[on_line].mean()) > 0.03 or float(got_l[ends].mean()) > 0.03:
            bad.append(f"a straight line on the wall, slider {value:.0f}: {got_l[on_line].mean() * 100:.0f}% of it is 'smoke' "
                       f"({got_l[ends].mean() * 100:.0f}% of its two ends at the frame border)")
    slope = np.add.outer(np.arange(6, dtype=np.float32) * 2, np.arange(5, dtype=np.float32) * 3)
    known = np.ones_like(slope)
    known[0, 1] = 0.0
    past, past_w = ENG._continued_past_border(slope, known, 3)
    want = np.add.outer((np.arange(12, dtype=np.float32) - 3) * 2, (np.arange(11, dtype=np.float32) - 3) * 3)
    if past.shape != (12, 11) or not np.allclose(past, want) or float(past_w[:3, 4].max()) != 0.0 or float(past_w[:3, 5].min()) != 1.0:
        bad.append("_continued_past_border: a slope must go on as the same slope past every border, and what leans on an "
                   "unknown border value must not count")
    # (2) a band of wisps is a line, whichever way it lies; a cloud, a thick band, a short piece, a bent one are not
    shapes = np.zeros((400, 600), np.uint8)
    cv2.line(shapes, (40, 60), (340, 90), 1, 14)              # 1: a thin straight band, a little tilted
    cv2.ellipse(shapes, (470, 80), (70, 45), 0, 0, 360, 1, -1)  # 2: a cloud
    cv2.line(shapes, (40, 200), (340, 200), 1, 60)            # 3: a thick band
    cv2.line(shapes, (420, 200), (455, 200), 1, 14)           # 4: a short piece
    cv2.line(shapes, (60, 300), (260, 300), 1, 14)            # 5: a bent one
    cv2.line(shapes, (260, 300), (260, 390), 1, 14)
    cv2.ellipse(shapes, (450, 911), (611, 611), 0, 257.7, 282.3, 1, 10)   # 6: a thin arc - a tendril, not a line
    left = H.make_engine(E, sil)._smoke_without_lines(shapes > 0)
    probes = {"thin straight band": (190, 75, False), "cloud": (470, 80, True), "thick band": (190, 200, True),
              "short piece": (437, 200, True), "bent band": (160, 300, True), "thin arc": (450, 300, True)}
    wrong = [name for name, (px, py, stays) in probes.items() if bool(left[py, px]) != stays]
    if wrong:
        bad.append(f"_smoke_without_lines: only a thin straight band of wisps is a line; wrong for: {', '.join(wrong)}")

    def after(frame, **over):
        eng_l = H.make_engine(E, sil)
        out, stats = _quiet(eng_l.process, frame, 8, dict(H.STD, speedMode="fast", smokeAuto=True, smokeFaint=True, **over))
        return _comp(frame, out), stats

    def corner_left(res):   # the steepest change across the wall-floor corner, left of the person (levels per pixel)
        g = res[:, int(0.05 * w):int(0.30 * w)].astype(np.float32).mean(axis=(1, 2))
        g = cv2.GaussianBlur(g.reshape(-1, 1), (0, 0), 3).ravel()
        return float(np.abs(np.gradient(g))[int(0.62 * h) - 40:int(0.62 * h) + 40].max())

    # (3) the vinyl seam gives a band of wisps: at 100 % - "everything" - it is still a seam and is repaired
    seam_off, seam_full = after(img, smokeOn=False)[1].get("seam_px", 0), after(img, smoke=100)[1].get("seam_px", 0)
    if seam_off < 5000 or seam_full < 0.9 * seam_off:
        bad.append(f"the seam with the smoke switch at 100 %: {seam_full} px found for repair, {seam_off} with the switch off")
    # (4) the tools for lines stop under thick smoke only: the corner goes under thin smoke as well, and a frame
    # without smoke loses its corner at any value of the slider
    corner_in = corner_left(img)
    corner_off = corner_left(after(img, smokeOn=False, cycCurve=65)[0])
    corner_on = max(corner_left(after(img, smoke=value, cycCurve=65)[0]) for value in (95, 100))
    if corner_in < 0.3 or corner_off > 0.15 or corner_on > corner_off + 0.05:
        bad.append(f"the corner of a frame without smoke: {corner_in:.2f} levels/px in the frame, {corner_off:.2f} after the corner "
                   f"tool, {corner_on:.2f} with the smoke switch at 95-100 %")
    over_corner = oval(0.17, 0.62, 0.14, 0.13, 25)
    thin_c = with_smoke(billows(7), over_corner)
    taken = float(word_map(thin_c)[over_corner > 0.6].mean())
    corner_thin = corner_left(after(thin_c, smoke=80, cycCurve=65)[0])
    if taken < 0.75 or corner_thin > 0.2:
        bad.append(f"thin smoke over the corner: {taken * 100:.0f}% of it is taken for smoke; the corner under it is left at "
                   f"{corner_thin:.2f} levels/px ({corner_left(thin_c):.2f} in the frame)")
    note += (f"; lines: a wall line 0%, the seam at 100 % {seam_full} px (off: {seam_off}), the corner {corner_in:.2f} -> "
             f"{corner_on:.2f} at 95-100 % and {corner_thin:.2f} under thin smoke")

    # the window: the answer says that the switch was taken on trust, and the maps follow the key
    eng = H.make_engine(E, sil)
    win = dict(H.STD, speedMode="fast", smokeAuto=True, smokeFaint=True, smokeOn=False)
    r1 = _quiet(eng.start_session, thin, 8, dict(win))
    r2 = _quiet(eng.recompute_session, r1["session_id"], dict(win, smokeOn=True), True, None, True)
    r3 = _quiet(eng.recompute_session, r1["session_id"], dict(win, smokeOn=True), True, None, False)
    r4 = _quiet(eng.recompute_session, r1["session_id"], dict(win, smokeOn=True, smokeAuto=False, smokeFaint=False), True, None, True)
    s1, s2, s3, s4 = (r.get("smoke") or {} for r in (r1, r2, r3, r4))
    if s1.get("on") is not False or s1.get("faint") is not False or s1.get("protected") != 0.0:
        bad.append(f"the window opens with the switch off: {s1}")
    if s2.get("on") is not True or s2.get("faint") is not True or s2.get("auto") is not False or not (s2.get("protected", 0) > 0.04) or s3 != s2:
        bad.append(f"the switch on in the window: the answer must say 'faint' and what is protected (light and full refresh alike): {s2} / {s3}")
    if s4.get("faint") is not False or s4.get("auto") is not False or s4.get("protected") == s2.get("protected"):
        bad.append(f"the same values without 'smokeFaint' are another request (only the wisps count) - the maps must be made anew: {s4}")
    # ...and so must the real frame: Apply that brings the word back has other settings than the frame it holds
    full = _count_full_frames(eng)
    _quiet(eng.apply_session, r1["session_id"], 90.0, True, True, 50.0)   # the real frame for the values of r4
    before = full["n"]
    st = _quiet(eng.apply_session, r1["session_id"], 90.0, True, True, 50.0, None, dict(win, smokeOn=True))[2]
    if st.get("recomputed") is not True or full["n"] != before + 1:
        bad.append(f"Apply with the same values and 'smokeFaint' back must compute the real frame anew: "
                   f"recomputed={st.get('recomputed')}, {full['n'] - before} full computation(s)")

    # ---- Thick smoke is not gear (4.12.0) ----
    # The owner's first frame with real smoke (0Q5A2507): the brightest part of the cloud has strong edges, was
    # taken for studio gear and, with "remove the stands" on, was painted over.
    def curls(seed_c, sigma, steep):
        n = cv2.GaussianBlur(np.random.default_rng(seed_c).standard_normal((h, w)).astype(np.float32), (0, 0), sigma)
        return 1.0 / (1.0 + np.exp(-steep * n / float(n.std())))

    def drawn(lowkey):
        """(frame, silhouette, zones): thick smoke with strong soft edges, and three dark things that are gear."""
        base_d, sil_d = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=21, lowkey=lowkey)
        env = oval(0.80, 0.30, 0.15, 0.13, 30)
        out_d = np.clip(base_d.astype(np.float32) + (90.0 * cv2.GaussianBlur(curls(5, 14.0, 6.0) * env, (0, 0), 3.0))[..., None], 0, 255)
        rnd = np.random.default_rng(3)
        stand = np.zeros((h, w), np.float32)     # a stand in focus: a pole, a crossbar, two feet
        for (xa, ya), (xb, yb), thick in (((0.20, 0.14), (0.20, 0.50), 9), ((0.14, 0.20), (0.26, 0.26), 7),
                                         ((0.20, 0.50), (0.13, 0.58), 7), ((0.20, 0.50), (0.27, 0.58), 7)):
            cv2.line(stand, (int(w * xa), int(h * ya)), (int(w * xb), int(h * yb)), 1.0, thick)
        pole = np.zeros((h, w), np.float32)      # a soft dark pole from the top border: out of focus, but straight
        cv2.line(pole, (int(w * 0.40), 0), (int(w * 0.40), int(h * 0.20)), 1.0, 34)
        knot = np.zeros((h, w), np.float32)      # a knot of hard dark pieces: no direction at all, every edge hard
        kx, ky = int(w * 0.58), int(h * 0.12)
        for _ in range(26):
            ang, xk, yk, half = rnd.uniform(0, np.pi), kx + rnd.integers(-80, 81), ky + rnd.integers(-80, 81), rnd.integers(18, 46)
            cv2.line(knot, (int(xk - half * np.cos(ang)), int(yk - half * np.sin(ang))),
                     (int(xk + half * np.cos(ang)), int(yk + half * np.sin(ang))), 1.0, int(rnd.integers(5, 10)))
        for _ in range(8):
            cv2.circle(knot, (int(kx + rnd.integers(-80, 81)), int(ky + rnd.integers(-80, 81))), int(rnd.integers(8, 16)), 1.0, -1)
        stand, pole, knot = cv2.GaussianBlur(stand, (0, 0), 0.8), cv2.GaussianBlur(pole, (0, 0), 5.0), cv2.GaussianBlur(knot, (0, 0), 0.8)
        out_d = out_d * (1.0 - (0.90 if lowkey else 0.85) * np.clip(stand + pole + knot, 0, 1)[..., None])
        near_z = lambda m: cv2.dilate((m > 0.5).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0  # noqa: E731
        return out_d.astype(np.uint8), sil_d, {"cloud": env > 0.6, "stand": near_z(stand), "pole": near_z(pole), "knot": near_z(knot)}

    def gear_maps(frame_d, sil_d, word, **consts):
        """(gear that is kept, gear marked for removal, smoke, thick smoke) at the size of the frame."""
        eng_g = H.make_engine(E, sil_d)
        for name_c, value_c in consts.items():
            setattr(eng_g, name_c, value_c)
        fg_g, core_g = eng_g._clean_fg_mask(np.clip(sil_d * 255, 0, 255).astype(np.uint8), w, h, 70.0)
        lines_g = {}
        keep_g, rem_g, sm_g, _ = eng_g._compute_protection_maps_small(frame_d, fg_g, core_g, 80.0, True, True, smoke_auto=True,
                                                                     gear_body=True, smoke_faint=word, lines_out=lines_g)
        up = lambda m: cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR) > 100  # noqa: E731
        return up(keep_g), up(rem_g), up(sm_g), up(lines_g["smoke"])

    dark_f, dark_sil, zd = drawn(True)
    keep_g, rem_g, sm_g, thick_g = gear_maps(dark_f, dark_sil, False)
    old_rem = float(rem_g[zd["cloud"]].mean())
    # (marked for removal: 70 % up to 4.12.0; since 4.13.0 only what is thin and dark is - the gaps between the curls)
    if float(keep_g[zd["cloud"]].mean()) < 0.8 or old_rem < 0.3:
        bad.append(f"the thick cloud of this check must be one that is gear without the user's word: {keep_g[zd['cloud']].mean() * 100:.0f}% "
                   f"of it gear, {old_rem * 100:.0f}% marked for removal")
    keep_g, rem_g, sm_g, thick_g = gear_maps(dark_f, dark_sil, True)
    shares = lambda m, z: float(m[zd[z]].mean())  # noqa: E731
    if shares(rem_g, "cloud") > 0.0 or shares(keep_g, "cloud") > 0.02 or shares(sm_g, "cloud") < 0.97 or shares(thick_g, "cloud") < 0.97:
        bad.append(f"thick smoke with the user's word: {shares(rem_g, 'cloud') * 100:.1f}% marked for removal, {shares(keep_g, 'cloud') * 100:.0f}% gear, "
                   f"{shares(sm_g, 'cloud') * 100:.0f}% smoke, {shares(thick_g, 'cloud') * 100:.0f}% thick smoke")
    for name_z in ("stand", "knot"):
        if shares(keep_g, name_z) < 0.97 or shares(rem_g, name_z) < 0.9 or shares(sm_g, name_z) > 0.3:
            bad.append(f"real gear next to smoke ({name_z}) must stay gear: {shares(keep_g, name_z) * 100:.0f}% kept as gear, "
                       f"{shares(rem_g, name_z) * 100:.0f}% marked for removal, {shares(sm_g, name_z) * 100:.0f}% smoke")
    light_f, light_sil, zl = drawn(False)
    keep_l, rem_l, sm_l, _ = gear_maps(light_f, light_sil, True)
    if float(sm_l[zl["cloud"]].mean()) < 0.97 or float(sm_l[zl["pole"]].mean()) > 0.1 or float(keep_l[zl["pole"]].mean()) < 0.97:
        bad.append(f"a light wall: the cloud {sm_l[zl['cloud']].mean() * 100:.0f}% smoke; a soft straight pole must stay gear: "
                   f"{sm_l[zl['pole']].mean() * 100:.0f}% of it smoke, {keep_l[zl['pole']].mean() * 100:.0f}% gear")
    # ...and what the layer does, with "remove the stands" on
    def cleaned_d(**over):
        eng_d = H.make_engine(E, dark_sil)
        out_d, st_d = _quiet(eng_d.process, dark_f, 8, dict(H.STD, spots=0, seamOn=False, speedMode="fast", removeStands=True, **over))
        res_d = _comp(dark_f, out_d)
        change = np.abs(res_d - dark_f.astype(np.float32)).mean(axis=2)
        return texture(res_d, zd["cloud"].astype(np.float32)) / texture(dark_f, zd["cloud"].astype(np.float32)), change

    left_old, _ = cleaned_d(smokeAuto=True)
    left_new, change = cleaned_d(smokeAuto=True, smokeFaint=True)
    if left_old > 0.85:
        bad.append(f"without the user's word the stands tool must paint over the thick cloud of this check ({left_old * 100:.0f}% of its texture left)")
    if left_new < 0.99 or float(change[zd["cloud"]].max()) > 1.0:
        bad.append(f"'remove the stands' with the smoke switch on: {left_new * 100:.0f}% of the thick smoke left, changed by up to {change[zd['cloud']].max():.0f} levels")
    if float(change[zd["stand"]].mean()) < 5.0 or float(change[zd["knot"]].mean()) < 5.0:
        bad.append(f"...and the real gear must still be removed: the stand changed by {change[zd['stand']].mean():.1f} levels, the knot by {change[zd['knot']].mean():.1f}")
    note += f"; thick smoke is not gear: {left_new * 100:.0f}% left with 'remove the stands' on (without the word: {left_old * 100:.0f}%, {old_rem * 100:.0f}% marked for removal)"
    report("smoke", not bad, note if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_empty():
    bad = []
    w, h = 1500, 2000
    img, sil = H.make_studio_image(w, h, n_dust=30, n_hair=2, seed=31)
    blob = np.zeros((1024, 1024), np.float32)   # what a matting network answers on an empty backdrop: a faint blob
    cv2.circle(blob, (500, 620), 110, 0.03, -1)
    blob = cv2.GaussianBlur(blob, (0, 0), 20)
    eng = H.make_engine(E, blob)
    fg, corem = eng._clean_fg_mask(eng._predict_fg_raw(img), w, h, 70.0)
    if int(fg.max()) != 0 or int(corem.max()) != 0:
        bad.append(f"a faint blob became a person (mask up to {int(fg.max())})")
    note = "empty backdrop -> no person"
    if E_OLD is not None:
        eo = H.make_engine(E_OLD, blob)
        fo, _ = eo._clean_fg_mask(eo._predict_fg_raw(img), w, h, 70.0)
        note += f" (v3.2.1 invented one covering {(fo > 128).mean() * 100:.1f}% of the frame)"
        # a real person is found exactly as before, logits included
        for name, m in (("0..1 mask", sil), ("logits", (sil - 0.5) * 16.0), ("weak but real 0..0.8", sil * 0.8)):
            a = H.make_engine(E, m)._predict_fg_raw(img)
            b = H.make_engine(E_OLD, m)._predict_fg_raw(img)
            if not np.array_equal(a, b):
                bad.append(f"a real person ({name}) is outlined differently from v3.2.1")
    report("empty", not bad, note if not bad else "wrong:\n  " + "\n  ".join(bad))


def _people_matte(w, h, visible, share, people=1, skirt=0.0, stand=False):
    """
    Matte (1024x1024, 0..1) of standing people. Only the upper `visible` part of the body is inside the frame and
    takes `share` of the frame height (visible=1: whole figure with floor under the feet). skirt: half-width of a
    dress hem in body heights (0 = trousers). stand: a softbox on a stand next to the people - a wide box above
    their heads, a pole and wide feet that reach the bottom edge of the frame.
    """
    m = np.zeros((h, w), np.uint8)
    hp = share * h / visible                      # body height in pixels
    y0 = (1.0 - share) * h * (0.45 if visible >= 1.0 else 1.0)
    centres = [w * 0.5] if people == 1 else [w * 0.5 - 0.14 * hp, w * 0.5 + 0.14 * hp]
    for cx in centres:
        pt = lambda fx, fy: (int(round(cx + fx * hp)), int(round(y0 + fy * hp)))  # noqa: E731
        cv2.ellipse(m, pt(0, 0.065), (int(0.048 * hp), int(0.065 * hp)), 0, 0, 360, 255, -1)
        cv2.rectangle(m, pt(-0.025, 0.12), pt(0.025, 0.17), 255, -1)
        cv2.fillPoly(m, [np.array([pt(-0.13, 0.17), pt(0.13, 0.17), pt(0.10, 0.36), pt(0.105, 0.52), pt(-0.105, 0.52), pt(-0.10, 0.36)], np.int32)], 255)
        for s in (-1, 1):
            cv2.fillPoly(m, [np.array([pt(s * 0.13, 0.175), pt(s * 0.165, 0.19), pt(s * 0.16, 0.50), pt(s * 0.125, 0.50)], np.int32)], 255)
        if skirt > 0:
            cv2.fillPoly(m, [np.array([pt(-0.105, 0.45), pt(0.105, 0.45), pt(skirt, 0.99), pt(-skirt, 0.99)], np.int32)], 255)
        else:
            for s in (-1, 1):
                cv2.fillPoly(m, [np.array([pt(s * 0.012, 0.52), pt(s * 0.105, 0.52), pt(s * 0.075, 0.95), pt(s * 0.02, 0.95)], np.int32)], 255)
                cv2.ellipse(m, pt(s * 0.055, 0.975), (int(0.045 * hp), int(0.025 * hp)), 0, 0, 360, 255, -1)
    if stand:
        cv2.rectangle(m, (int(w * 0.58), int(h * 0.02)), (int(w * 0.98), int(h * 0.14)), 255, -1)
        cv2.rectangle(m, (int(w * 0.93), int(h * 0.14)), (int(w * 0.945), h - 1), 255, -1)
        cv2.rectangle(m, (int(w * 0.76), int(h * 0.97)), (int(w * 0.99), h - 1), 255, -1)
    return cv2.resize(m, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def check_scene():
    """The automatic preset: what kind of frame it is, and that the suitable set of values is used from the start."""
    bad = []
    eng0 = ENG("/nonexistent-models", load_models=False)

    def kind_of(matte, w, h, backdrop=150, person=90):
        img = np.full((h, w, 3), backdrop, np.uint8)
        img[cv2.resize(matte, (w, h)) > 0.5] = person
        return eng0._scene_info((matte * 255).astype(np.uint8), img, w, h)

    # 1. the framing is read from the silhouette: every body crop, both orientations, one or two people, dress or trousers
    n_frames = 0
    want = {"full": (1.0, 0.76, "wide"), "full, tight": (1.0, 0.92, "wide"), "waist": (0.50, 0.86, "medium"),
            "bust": (0.27, 0.85, "close"), "head": (0.19, 0.88, "close")}
    for (w, h) in ((2000, 3000), (3000, 2000), (2400, 2400), (2000, 2800), (2800, 2000)):
        for name, (visible, share, kind) in want.items():
            for skirt in (0.0, 0.22):
                for people in (1, 2):
                    if people == 2 and 0.19 * (share * h / visible) > 0.5 * w:
                        continue  # two heads this large do not fit into the frame side by side
                    got = kind_of(_people_matte(w, h, visible, share, people, skirt), w, h)
                    n_frames += 1
                    # two people side by side, cut by the frame: "medium" and "close" are both fine (no floor either way)
                    ok = got["framing"] == kind or (people == 2 and kind != "wide" and got["framing"] in ("medium", "close"))
                    if not ok or got["kind"] != got["framing"] or got["dark"]:
                        bad.append(f"{w}x{h} {name}, people={people}, skirt={skirt}: {got['framing']} (kind {got['kind']}), expected {kind}")
    # a whole figure whose wide hem is cut by the bottom edge is still a whole figure; knees cut -> not a close-up
    for (w, h) in ((2000, 3000), (3000, 2000)):
        got = kind_of(_people_matte(w, h, 0.97, 0.97, 1, 0.30), w, h)
        n_frames += 1
        if got["framing"] != "wide" or not got["cut"]:
            bad.append(f"{w}x{h} whole figure with the hem at the frame edge: {got}")
        got = kind_of(_people_matte(w, h, 0.72, 0.90, 1, 0.0), w, h)
        n_frames += 1
        if got["framing"] == "close":
            bad.append(f"{w}x{h} knees-up frame taken for a close-up: {got}")
    # a softbox on a stand whose feet reach the bottom edge must not turn a whole figure into a cut one
    for skirt in (0.0, 0.22):
        got = kind_of(_people_matte(2000, 3000, 1.0, 0.76, 1, skirt, stand=True), 2000, 3000)
        n_frames += 1
        if got["framing"] != "wide" or got["cut"]:
            bad.append(f"a softbox on a stand next to the person changed the framing: {got}")
    # nobody in the frame
    blob = np.zeros((1024, 1024), np.float32)
    cv2.circle(blob, (500, 620), 110, 0.03, -1)
    for m in (np.zeros((1024, 1024), np.float32), cv2.GaussianBlur(blob, (0, 0), 20)):
        got = kind_of(m, 2000, 3000)
        if got["framing"] != "none" or got["kind"] != "none":
            bad.append(f"an empty frame got a framing: {got}")

    # 2. dark key: decided by the backdrop alone, whatever the person wears
    full = _people_matte(2000, 3000, 1.0, 0.76)
    bust = _people_matte(2000, 3000, 0.27, 0.85)
    limit = ENG.SCENE_DARK_LUMA
    for backdrop, person, dark in ((12, 230, True), (int(limit) - 4, 20, True), (int(limit) + 5, 20, False), (60, 230, False), (150, 10, False), (240, 30, False)):
        for matte, framing in ((full, "wide"), (bust, "close")):
            got = kind_of(matte, 2000, 3000, backdrop, person)
            if got["dark"] != dark or got["framing"] != framing or got["kind"] != ("dark" if dark else framing):
                bad.append(f"backdrop {backdrop}, person {person}: {got}")
            if abs((got["backdrop_luma"] or 0) - backdrop) > 1.5:
                bad.append(f"backdrop {backdrop} measured as {got['backdrop_luma']}")
    # the owner's own backdrops: black (13-20) and dark grey (31) are a dark key to him, his grey one (52) is not
    for backdrop, dark in ((13, True), (20, True), (31, True), (52, False), (78, False)):
        got = kind_of(full, 2000, 3000, backdrop, 120)
        if got["dark"] != dark:
            bad.append(f"the owner's backdrop of brightness {backdrop} must {'be' if dark else 'not be'} a dark key (limit {limit})")
    # ...also when the person takes most of the frame: a bright face on black is dark key, a dark coat on grey is not
    big = np.zeros((1024, 1024), np.float32)
    cv2.ellipse(big, (512, 640), (430, 560), 0, 0, 360, 1.0, -1)
    for backdrop, person, dark in ((12, 230, True), (150, 10, False)):
        got = kind_of(big, 2000, 3000, backdrop, person)
        if got["person_share"] < 0.6 or got["dark"] != dark or abs((got["backdrop_luma"] or 0) - backdrop) > 1.5:
            bad.append(f"person over most of the frame, backdrop {backdrop}, person {person}: {got}")

    # 3. the engine: start_session with the sets by kind of frame == start_session with the suitable set given by hand
    w, h = 1500, 2100
    img, _ = H.make_studio_image(w, h, n_dust=50, n_hair=4, seed=41)
    sil = _people_matte(w, h, 1.0, 0.76)
    sets = {
        "dark": dict(H.STD, speedMode="fast", autoFractions=True, spots=92, scuffs=55, edge=78),
        "close": dict(H.STD, speedMode="fast", autoFractions=False, spots=62, scuffs=48, blur=18, edge=84, seamOn=False, fracLarge=False),
        "medium": dict(H.STD, speedMode="fast", autoFractions=True, blur=10, seam=78, edge=74),
        "wide": dict(H.STD, speedMode="fast", autoFractions=True, spots=85, scuffs=78, edge=66, seam=90),
        "default": dict(H.STD, speedMode="fast", autoFractions=True),
    }
    asked = dict(H.STD, speedMode="fast", autoFractions=True, spots=40, edge=50)  # what the controls showed before
    same = ("auto_fractions", "comp_jpg_b64", "overlay_jpg_b64", "orig_jpg_b64", "mask_share")

    def opened(image, matte, presets, params=asked):
        e = H.make_engine(E, matte)
        return e, _quiet(e.start_session, image, 8, dict(params), None, None, presets)

    cases = [("whole figure", img, sil, "wide", "wide"),
             ("close-up", img, _people_matte(w, h, 0.27, 0.85), "close", "close"),
             ("cut at the waist", img, _people_matte(w, h, 0.50, 0.86), "medium", "medium"),
             ("dark backdrop", (img * 0.12).astype(np.uint8), sil, "dark", "dark"),
             ("nobody", img, np.zeros((1024, 1024), np.float32), "none", "default")]
    for name, image, matte, kind, used in cases:
        e1, r1 = opened(image, matte, sets)
        e2, r2 = opened(image, matte, None, sets[used])
        sc = r1.get("scene") or {}
        if sc.get("kind") != kind or sc.get("applied") != used:
            bad.append(f"{name}: seen as {sc.get('kind')}, used the set '{sc.get('applied')}' (expected {kind} / {used})")
        if any(r1[k] != r2[k] for k in same) or not _same_stats(r1["stats"], r2["stats"]) or e1._active_session["params"] != e2._active_session["params"]:
            bad.append(f"{name}: the window differs from the one opened with that set by hand")
        if (r2.get("scene") or {}).get("applied") is not None or (r2.get("scene") or {}).get("kind") != kind:
            bad.append(f"{name}: without sets nothing may be replaced, yet the frame must still be described: {r2.get('scene')}")
        if name in ("whole figure", "close-up"):
            a1 = _quiet(e1.apply_session, r1["session_id"], 100.0, False, False, 45.0)
            a2 = _quiet(e2.apply_session, r2["session_id"], 100.0, False, False, 45.0)
            if not np.array_equal(a1[0], a2[0]):
                bad.append(f"{name}: the layer after Apply differs from the one made with that set by hand")
    # a deleted preset: its kind falls back to the framing, then to "default"; nothing offered -> `params` as sent
    for presets, used in (({k: v for k, v in sets.items() if k != "dark"}, "wide"),
                          ({"default": sets["default"]}, "default"), ({}, None), ({"close": sets["close"]}, None)):
        e1, r1 = opened((img * 0.12).astype(np.uint8), sil, presets)
        e2, r2 = opened((img * 0.12).astype(np.uint8), sil, None, sets[used] if used else asked)
        if r1["scene"]["applied"] != used or r1["comp_jpg_b64"] != r2["comp_jpg_b64"] or e1._active_session["params"] != e2._active_session["params"]:
            bad.append(f"sets {sorted(presets)}: used '{r1['scene']['applied']}', expected '{used}'")

    # 3b. a dark backdrop has its own sets by framing: "dark_<framing>" first, then the general "dark", then the set
    #     of the framing, then "default". A light frame never takes a dark set.
    dark_img = (img * 0.12).astype(np.uint8)
    dsets = dict(sets,
                 dark_wide=dict(sets["dark"], spots=80, cycCurve=65),
                 dark_medium=dict(sets["dark"], spots=72, edge=82),
                 dark_close=dict(sets["dark"], spots=62, edge=86, seamOn=False, fracLarge=False, autoFractions=False))
    for name, matte, want in (("whole figure", sil, "dark_wide"), ("cut at the waist", _people_matte(w, h, 0.50, 0.86), "dark_medium"),
                              ("close-up", _people_matte(w, h, 0.27, 0.85), "dark_close"), ("nobody", np.zeros((1024, 1024), np.float32), "dark")):
        e1, r1 = opened(dark_img, matte, dsets)
        e2, r2 = opened(dark_img, matte, None, dsets[want])
        if r1["scene"]["applied"] != want or r1["scene"]["kind"] != "dark":
            bad.append(f"dark backdrop, {name}: used the set '{r1['scene']['applied']}' (expected '{want}')")
        elif any(r1[k] != r2[k] for k in same) or e1._active_session["params"] != e2._active_session["params"]:
            bad.append(f"dark backdrop, {name}: the window differs from the one opened with the set '{want}' by hand")
    for dropped, want in ((("dark_wide",), "dark"), (("dark_wide", "dark"), "wide"), (("dark_wide", "dark", "wide"), "default")):
        e1, r1 = opened(dark_img, sil, {k: v for k, v in dsets.items() if k not in dropped})
        if r1["scene"]["applied"] != want:
            bad.append(f"dark backdrop without the sets {dropped}: used '{r1['scene']['applied']}', expected '{want}'")
    e1, r1 = opened(img, sil, dsets)
    if r1["scene"]["applied"] != "wide":
        bad.append(f"a light frame took the set '{r1['scene']['applied']}' although only a dark backdrop has dark sets")

    # 4. "how much of the frame was found and repaired" (the bright green of the mask; the plugin's notes are built
    #    on it): reported after every step and equal to the mask on screen. More about the two greens: check_mask.
    e1, r1 = opened(img, sil, None)
    sid = r1["session_id"]

    def share():
        s = e1._active_session
        return float(np.count_nonzero(e1._compute_marked_mask_small(s, e1._compute_effective_mask_small(s)) > 127)) / (r1["preview_w"] * r1["preview_h"])

    if not (0.0 < r1["mask_share"] < 0.5) or abs(r1["mask_share"] - share()) > 1e-4:
        bad.append(f"mask_share after the scan: {r1.get('mask_share')} vs {share():.5f}")
    r2 = _quiet(e1.recompute_session, sid, dict(asked, spots=95), True, None, True)
    if abs(r2["mask_share"] - share()) > 1e-4 or r2["mask_share"] <= r1["mask_share"]:
        bad.append(f"mask_share after a more sensitive search: {r1['mask_share']} -> {r2.get('mask_share')}")
    # ("fill" shows the layer on the whole frame and repaints nothing: what counts as found stays as it was)
    r3 = _quiet(e1.edit_session_mask, sid, "fill", None, 20, False, False, 45.0)
    shown3 = share()
    r4 = _quiet(e1.edit_session_mask, sid, "clear", None, 20, False, False, 45.0)
    if (r3.get("layer_share") != 1.0 or abs(r3["mask_share"] - shown3) > 1e-4 or abs(r3["mask_share"] - r2["mask_share"]) > 1e-4
            or r4.get("mask_share") != 0.0 or r4.get("layer_share") != 0.0):
        bad.append(f"after fill / clear: mask_share {r3.get('mask_share')} (on screen {shown3:.5f}, before {r2['mask_share']}) / {r4.get('mask_share')}, "
                   f"layer_share {r3.get('layer_share')} / {r4.get('layer_share')}")

    # 5. over HTTP, the way the plugin sends it
    note = ""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from fastapi.testclient import TestClient
    except Exception:
        TestClient = None
        note = "; HTTP part SKIPPED (pip install httpx)"
    if TestClient is not None:
        srv = H.load_server()
        keep = srv.ENGINE, srv.ENGINE_ERROR
        real_out = sys.stdout
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
        try:
            srv.ENGINE, srv.ENGINE_ERROR = H.make_engine(E, sil), None
            with TestClient(srv.app, base_url=SRV_URL) as client:
                def start(extra):
                    meta = dict({"width": w, "height": h, "channels": 3, "bitDepth": 8, "hasSelection": False, "jobId": "s", "params": asked}, **extra)
                    mb = json.dumps(meta).encode("utf-8")
                    return client.post("/session/start", content=struct.pack("<I", len(mb)) + mb + np.ascontiguousarray(img).tobytes())
                ra, rb, rc = start({"scenePresets": sets}), start({}), start({"scenePresets": "nonsense"})
                ja, jb = ra.json(), rb.json()
                if ra.status_code != 200 or ja["scene"]["applied"] != "wide" or ja["scene"]["kind"] != "wide" or srv.ENGINE._active_session is None:
                    bad.append(f"HTTP /session/start with scenePresets: {ra.status_code} {ja.get('scene')}")
                if rb.status_code != 200 or jb["scene"]["applied"] is not None or jb["comp_jpg_b64"] == ja["comp_jpg_b64"]:
                    bad.append("HTTP /session/start without scenePresets must use `params` as sent")
                if rc.status_code != 200 or rc.json()["scene"]["applied"] is not None or rc.json()["comp_jpg_b64"] != jb["comp_jpg_b64"]:
                    bad.append("HTTP /session/start with a broken scenePresets must behave as without it")
                if not isinstance(ja.get("mask_share"), float):
                    bad.append("HTTP /session/start must report mask_share")
        finally:
            sys.stdout.close()
            sys.stdout = real_out
            srv.ENGINE, srv.ENGINE_ERROR = keep
    report("scene", not bad, f"{n_frames} silhouettes framed right (whole figure / waist / close-up, both orientations, 1-2 people); dark key by the "
                             f"backdrop (limit {limit:.0f}), with its own set for every framing; opening with the automatic preset == opening with "
                             f"that preset by hand, layer included{note}"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


# ----------------------------------------------------------------------------------------------------------------------
# Stains, smears and shoe marks ("Сліди взуття та розводи")
# ----------------------------------------------------------------------------------------------------------------------
def _stained_frame(w, h, seed=4, dark=False):
    """
    A lit backdrop with the usual 'person', a contact shadow under the feet, a soft cast shadow, a red ball and a
    strip of yellow tape - and stains over the floor (soft spots of 0.8-2.4% of the frame height, a third of them
    right next to the legs). dark=True: a low-key backdrop with the pool of a lamp on the floor.
    Returns (frame with the stains, the same frame without them, silhouette, what was drawn where).
    """
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    if dark:
        lum = 26.0 * (1.0 - 0.25 * ((xx - 0.5) * 2) ** 2) + 6.0 * yy
        pool = np.exp(-(((xx - 0.27) / 0.20) ** 2 + ((yy - 0.84) / 0.06) ** 2) * 1.2)
        lum = lum + 70.0 * pool
    else:
        lum = 150.0 * (1.0 - 0.22 * ((xx - 0.5) * 2) ** 2 - 0.15 * ((yy - 0.45) * 2) ** 2) + 25.0 * yy
        pool = np.zeros((h, w), np.float32)
    lum = np.broadcast_to(lum, (h, w)).astype(np.float32).copy()
    pool = np.broadcast_to(pool, (h, w)).astype(np.float32)
    _, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    person = cv2.resize(sil, (w, h)) > 0.5
    cx = w // 2
    small = (max(8, h // 8), max(8, w // 8))
    sh = np.zeros(small, np.float32)
    cv2.ellipse(sh, (cx // 8 + 30, int(h * 0.905) // 8), (max(1, int(w * 0.11) // 8), max(1, int(h * 0.022) // 8)), 0, 0, 360, 1.0, -1)
    contact = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 6), (w, h))
    cs = np.zeros(small, np.float32)
    cv2.ellipse(cs, (int(w * 0.76) // 8, int(h * 0.76) // 8), (max(1, int(w * 0.11) // 8), max(1, int(h * 0.04) // 8)), -18, 0, 360, 1.0, -1)
    cast = cv2.resize(cv2.GaussianBlur(cs, (0, 0), 5), (w, h))
    lit = lum * (1.0 - 0.38 * contact) * (1.0 - 0.14 * cast)

    st = np.zeros((h, w), np.float32)
    for i in range(170):
        r = int(rng.uniform(0.004, 0.012) * h)
        if i % 3 == 0:    # next to the legs and the feet
            px = int(cx + rng.choice([-1, 1]) * rng.uniform(0.055, 0.15) * w)
            py = int(rng.uniform(0.74, 0.97) * h)
        else:
            px, py = int(rng.uniform(0.03, 0.97) * w), int(rng.uniform(0.66, 0.98) * h)
        y0, y1, x0, x1 = max(0, py - 4 * r), min(h, py + 4 * r), max(0, px - 4 * r), min(w, px + 4 * r)
        blob = np.zeros((y1 - y0, x1 - x0), np.float32)
        cv2.ellipse(blob, (px - x0, py - y0), (int(r * rng.uniform(1.0, 2.2)), r), float(rng.uniform(0, 180)), 0, 360, 1.0, -1)
        st[y0:y1, x0:x1] += cv2.GaussianBlur(blob, (0, 0), max(1.0, r * 0.35)) * float(rng.choice([-1, -1, -1, 1]) * rng.uniform(3.5, 6.5))
    st *= 0.40 if dark else 1.0
    noise = rng.standard_normal((h, w, 3)).astype(np.float32) * (1.2 if dark else 1.8)
    ball = (np.arange(w)[None, :] - int(w * 0.16)) ** 2 + (np.arange(h)[:, None] - int(h * 0.74)) ** 2 <= (0.035 * w) ** 2
    tape = np.zeros((h, w), bool)
    tape[int(h * 0.940):int(h * 0.940) + max(4, h // 200), int(w * 0.62):int(w * 0.92)] = True
    st[cv2.dilate((ball | tape).astype(np.uint8), np.ones((int(0.03 * h) | 1,) * 2, np.uint8)) > 0] = 0.0  # (measured on their own)

    def paint(l):
        img = l[..., None] * np.float32([1.02, 1.0, 0.97]) + noise
        img[ball] = np.float32([190, 40, 40]) + noise[ball]
        img[tape] = l[tape][:, None] * np.float32([1.16, 1.02, 0.52]) + noise[tape]
        img[person] = np.float32([40, 40, 46]) + noise[person] * 0.5
        return np.clip(img, 0, 255).astype(np.uint8)

    return paint(lit + st), paint(lit), sil, dict(person=person, stains=st, contact=contact, cast=cast, ball=ball, tape=tape, pool=pool)


def _stain_numbers(c, stained, clean, g, dark=False):
    """
    `c`: the cleaned frame (float levels). Returns what is left of the stains (all of them / those within 4% of the
    frame height from the person / those farther than 10%), how deep the two shadows still are, and what happened to
    the person, the ball, the tape and the light.
    """
    h, w = stained.shape[:2]
    gray = lambda im: im.astype(np.float32).mean(axis=2)  # noqa: E731
    S = cv2.GaussianBlur(g["stains"], (0, 0), 2.0)
    R = cv2.GaussianBlur(gray(c) - gray(clean), (0, 0), 2.0)
    person = g["person"]
    bg = ~(cv2.dilate(person.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
    sel = bg & (np.abs(S) > (0.5 if dark else 1.2))
    dist = cv2.distanceTransform((~person).astype(np.uint8), cv2.DIST_L2, 5)
    left = lambda m: float((R[m] * S[m]).sum() / max(1e-6, float((S[m] ** 2).sum())))  # noqa: E731
    d0, d1 = gray(clean), gray(c)
    quiet_bg = bg & (np.abs(S) < 0.2)
    rows, cols = np.arange(h)[:, None], np.arange(w)[None, :]
    con = quiet_bg & (g["contact"] > 0.5)
    con_ref = quiet_bg & (g["contact"] < 0.02) & (g["cast"] < 0.02) & (np.abs(rows - int(h * 0.905)) < 0.03 * h) & (np.abs(cols - w // 2) < 0.30 * w)
    cst = quiet_bg & (g["cast"] > 0.6)
    cst_ref = quiet_bg & (g["cast"] < 0.03) & (g["contact"] < 0.02) & (cv2.dilate((g["cast"] > 0.2).astype(np.uint8), np.ones((int(0.12 * w) | 1,) * 2, np.uint8)) > 0)
    depth = lambda a, inside, ref: float(np.median(a[ref]) - np.median(a[inside]))  # noqa: E731
    ball_core = cv2.erode(g["ball"].astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    lab_b = lambda im: cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB)[..., 2].astype(np.float32)  # noqa: E731
    beside = np.roll(g["tape"], -4 * max(4, h // 200), axis=0)
    tape_colour = lambda im: float(lab_b(im)[g["tape"]].mean() - lab_b(im)[beside].mean())  # noqa: E731
    changed = np.abs(c - stained.astype(np.float32))
    inside = cv2.erode(person.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0  # (the outline itself is a soft edge)
    return dict(
        left=left(sel), near=left(sel & (dist < 0.04 * h)), far=left(sel & (dist > 0.10 * h)),
        contact=depth(d1, con, con_ref) / depth(d0, con, con_ref), cast=depth(d1, cst, cst_ref) / depth(d0, cst, cst_ref),
        person=float(changed[inside].max()), ball=float(changed[ball_core].mean()),
        tape=tape_colour(c) / tape_colour(stained),
        light=float(np.abs(cv2.GaussianBlur(d1 - gray(stained), (0, 0), 0.05 * h))[bg].max()),
    )


def check_stains():
    """
    "Сліди взуття та розводи": stains of the floor are evened - next to the person as well as away from it - while
    shadows, props, the light and the person stay.
    """
    bad, notes = [], []
    only = dict(H.STD, spots=0, seamOn=False, blur=0, cycCurve=0, smokeAuto=True)  # nothing but the stain stage works

    def cleaned(frame, sil, engine=E, bit16=False, **over):
        eng = H.make_engine(engine, sil)
        if not bit16:
            return _comp(frame, _quiet(eng.process, frame, 8, dict(only, **over))[0])
        out = _quiet(eng.process, frame.astype(np.uint16) * 128, 16, dict(only, **over))[0]
        if out.dtype != np.uint16:
            bad.append("16-bit frame: the answer is not 16-bit")
        out = out.astype(np.float32) / 128.0
        a = out[:, :, 3:4] / 255.0
        return frame.astype(np.float32) * (1.0 - a) + out[:, :, :3] * a

    grad = lambda a: np.hypot(cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)) / 8.0  # noqa: E731
    by_strength = {}
    for (w, h, mode) in ((1500, 2000, "quality"), (1500, 2000, "fast"), (2000, 1500, "fast")):
        stained, clean, sil, g = _stained_frame(w, h)
        r = _stain_numbers(cleaned(stained, sil, speedMode=mode, scuffs=65), stained, clean, g)
        tag = f"{w}x{h} {mode}"
        if mode == "fast" and w < h:
            by_strength[65] = r["left"]
            notes.append(f"stains left {r['left'] * 100:.0f}% (next to the person {r['near'] * 100:.0f}%), contact shadow {r['contact'] * 100:.0f}%, "
                         f"soft cast shadow {r['cast'] * 100:.0f}%")
        if r["left"] > 0.55 or r["far"] > 0.55:
            bad.append(f"{tag}: {r['left'] * 100:.0f}% of the stains are left (away from the person {r['far'] * 100:.0f}%)")
        if r["near"] > 0.60 or r["near"] > r["far"] + 0.15:
            bad.append(f"{tag}: next to the person {r['near'] * 100:.0f}% of the stains are left, away from it {r['far'] * 100:.0f}%")
        if r["contact"] < 0.85:
            bad.append(f"{tag}: the contact shadow under the feet kept {r['contact'] * 100:.0f}% of its depth")
        if r["cast"] < 0.62:
            bad.append(f"{tag}: the soft cast shadow kept {r['cast'] * 100:.0f}% of its depth")
        if r["person"] > 0.01:
            bad.append(f"{tag}: the person was changed by {r['person']:.3f} levels")
        if r["ball"] > 1.0 or r["tape"] < 0.75:
            bad.append(f"{tag}: the red ball moved by {r['ball']:.2f} levels, the yellow tape kept {r['tape'] * 100:.0f}% of its colour")
        if r["light"] > 2.0:
            bad.append(f"{tag}: the light itself moved by {r['light']:.2f} levels")
        # a frame with no stains on it stays as it is: nothing is drawn where there is nothing to even
        # (the two shadows are measured above, on their own)
        c0 = cleaned(clean, sil, speedMode=mode, scuffs=65)
        bg = (~(cv2.dilate(g["person"].astype(np.uint8), np.ones((31, 31), np.uint8)) > 0) & (g["contact"] < 0.02) & (g["cast"] < 0.02)
              & ~(cv2.dilate((g["ball"] | g["tape"]).astype(np.uint8), np.ones((61, 61), np.uint8)) > 0))
        a0, a1 = cv2.GaussianBlur(clean.astype(np.float32).mean(axis=2), (0, 0), 3.0), cv2.GaussianBlur(c0.mean(axis=2), (0, 0), 3.0)
        drawn = float(np.percentile((grad(a1) - grad(a0))[bg], 99.9))
        moved = float(np.abs(cv2.GaussianBlur(a1 - a0, (0, 0), 6.0))[bg].max())
        if drawn > 0.10 or moved > 2.5:
            bad.append(f"{tag}: a frame without stains got new edges ({drawn:.3f} levels/px) or moved by {moved:.2f} levels")

    w, h = 1500, 2000
    stained, clean, sil, g = _stained_frame(w, h)
    for strength in (30, 100):
        by_strength[strength] = _stain_numbers(cleaned(stained, sil, speedMode="fast", scuffs=strength), stained, clean, g)["left"]
    if not (by_strength[30] > by_strength[65] + 0.05 > by_strength[100] + 0.10):
        bad.append(f"the slider does not grade the effect: stains left at 30 / 65 / 100 = " + " / ".join(f"{by_strength[k] * 100:.0f}%" for k in (30, 65, 100)))
    if float(np.abs(cleaned(stained, sil, speedMode="fast", scuffs=0) - stained.astype(np.float32)).max()) > 0.0:
        bad.append("slider at 0: the frame was changed")
    r16 = _stain_numbers(cleaned(stained, sil, bit16=True, speedMode="fast", scuffs=65), stained, clean, g)
    if abs(r16["left"] - by_strength[65]) > 0.03 or r16["person"] > 0.51:
        bad.append(f"16-bit frame: stains left {r16['left'] * 100:.0f}% (8-bit: {by_strength[65] * 100:.0f}%), person moved by {r16['person']:.2f}")

    # a low-key backdrop with a lamp's pool on the floor: stains go, the pool keeps its shape and its rim
    dstained, dclean, dsil, dg = _stained_frame(w, h, dark=True)
    cd = cleaned(dstained, dsil, speedMode="fast", scuffs=55)
    rd = _stain_numbers(cd, dstained, dclean, dg, dark=True)
    notes.append(f"dark backdrop: stains left {rd['left'] * 100:.0f}%")
    if rd["left"] > 0.82 or rd["near"] > 0.85 or rd["person"] > 0.01 or rd["contact"] < 0.85:
        bad.append(f"dark backdrop: stains left {rd['left'] * 100:.0f}% (next to the person {rd['near'] * 100:.0f}%), "
                   f"contact shadow {rd['contact'] * 100:.0f}%, person moved by {rd['person']:.3f}")
    bgd = ~(cv2.dilate(dg["person"].astype(np.uint8), np.ones((31, 31), np.uint8)) > 0)
    rim = bgd & (dg["pool"] > 0.2) & (dg["pool"] < 0.8) & (np.abs(dg["stains"]) < 0.1)
    b0, b1 = cv2.GaussianBlur(dclean.astype(np.float32).mean(axis=2), (0, 0), 4.0), cv2.GaussianBlur(cd.mean(axis=2), (0, 0), 4.0)
    rim_sharper = float(np.median(grad(b1)[rim]) / max(1e-6, float(np.median(grad(b0)[rim]))))
    core = bgd & (dg["pool"] > 0.9)
    pool_kept = float((np.median(b1[core]) - np.median(b1[bgd & (dg["pool"] < 0.02) & (np.arange(h)[:, None] > 0.70 * h)]))
                      / (np.median(b0[core]) - np.median(b0[bgd & (dg["pool"] < 0.02) & (np.arange(h)[:, None] > 0.70 * h)])))
    if not (0.93 <= rim_sharper <= 1.07) or not (0.97 <= pool_kept <= 1.03):
        bad.append(f"dark backdrop: the rim of the lamp's pool became x{rim_sharper:.2f} as steep, the pool kept {pool_kept * 100:.0f}% of its light")

    # the rim of a lamp's pool with one slightly steeper spot in it (a repaired seam leaves such a spot): an
    # edge-keeping average flattens both shoulders of the spot and so draws a line there; it must be left alone
    rng = np.random.default_rng(5)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    t = np.clip((yy - 0.69) / 0.11, 0.0, 1.0)
    lum = 11.0 + 50.0 * (t * t * (3 - 2 * t)) + 2.5 / (1.0 + np.exp(-(yy - 0.745) * h / 5.0))
    rim_img = np.clip(np.broadcast_to(lum, (h, w))[..., None] * np.float32([0.9, 0.95, 1.15]) + rng.standard_normal((h, w, 3)).astype(np.float32) * 1.2, 0, 255).astype(np.uint8)
    rim_img[cv2.resize(sil, (w, h)) > 0.5] = (20, 20, 24)
    rim_out = cleaned(rim_img, sil, speedMode="fast", scuffs=55)
    prof = lambda a: a[:, int(w * 0.04):int(w * 0.30)].astype(np.float32).mean(axis=(1, 2))  # noqa: E731
    p0, p1 = prof(rim_img), prof(rim_out)
    k, rows = int(0.004 * h), np.arange(int(0.70 * h), int(0.79 * h))
    climb = lambda q: float(max(q[r + k] - q[r - k] for r in rows))  # noqa: E731
    if climb(p1) > 1.04 * climb(p0):
        bad.append(f"the steepest spot of a lamp's rim became steeper: {climb(p0):.2f} -> {climb(p1):.2f} levels over {2 * k} rows")

    # the darkest corner of the backdrop (a small soft shadow, under half a percent of the frame) is a backdrop like
    # any other: stains in it are evened too. (Left out of the tone range, it stayed as an untouched ragged patch.)
    rng = np.random.default_rng(11)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    lum = np.broadcast_to(150.0 * (1.0 - 0.22 * ((xx - 0.5) * 2) ** 2 - 0.15 * ((yy - 0.45) * 2) ** 2) + 25.0 * yy, (h, w)).astype(np.float32).copy()
    patch = np.zeros((h, w), np.float32)
    cv2.ellipse(patch, (int(w * 0.24), int(h * 0.80)), (int(w * 0.05), int(h * 0.02)), 0, 0, 360, 1.0, -1)
    patch = cv2.GaussianBlur(patch, (0, 0), 10)
    spots = np.zeros((h, w), np.float32)
    for i in range(60):
        if i < 3:    # three small spots inside the patch, apart from one another: dark, light, dark
            sx, sy, sign = int(w * (0.24 + 0.03 * (i - 1))), int(h * 0.80), (-1.0, 1.0, -1.0)[i]
        else:
            sx, sy, sign = int(rng.uniform(0.04, 0.96) * w), int(rng.uniform(0.66, 0.97) * h), float(rng.choice([-1, 1]))
            if abs(sx - 0.24 * w) < 0.09 * w and abs(sy - 0.80 * h) < 0.05 * h:
                continue
        blob = np.zeros((h, w), np.float32)
        cv2.circle(blob, (sx, sy), 9, 1.0, -1)
        spots += cv2.GaussianBlur(blob, (0, 0), 3.5) * sign * float(rng.uniform(4.0, 5.5))
    noise = rng.standard_normal((h, w, 3)).astype(np.float32) * 1.8
    person = cv2.resize(sil, (w, h)) > 0.5
    frames = []
    for with_spots in (True, False):
        f = (lum - 14.0 * patch + (spots if with_spots else 0.0))[..., None] * np.float32([1.02, 1.0, 0.97]) + noise
        f[person] = np.float32([40, 40, 46])
        frames.append(np.clip(f, 0, 255).astype(np.uint8))
    out = cleaned(frames[0], sil, speedMode="fast", scuffs=65)
    S = cv2.GaussianBlur(spots, (0, 0), 2.0)
    R = cv2.GaussianBlur(out.mean(axis=2) - frames[1].astype(np.float32).mean(axis=2), (0, 0), 2.0)
    Rp = cv2.GaussianBlur(cleaned(frames[1], sil, speedMode="fast", scuffs=65).mean(axis=2) - frames[1].astype(np.float32).mean(axis=2), (0, 0), 2.0)
    in_patch = (patch > 0.6) & (np.abs(S) > 1.2) & ~person
    elsewhere = (patch < 0.02) & (np.abs(S) > 1.2) & ~(cv2.dilate(person.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
    # (what the stage does to the shadow itself is taken out: only the stains are asked about)
    left_in = float(((R - Rp)[in_patch] * S[in_patch]).sum() / (S[in_patch] ** 2).sum())
    left_out = float(((R - Rp)[elsewhere] * S[elsewhere]).sum() / (S[elsewhere] ** 2).sum())
    # (inside such a patch a stain has less of its own tone around it, so more of it is left than on the open floor;
    #  what must not happen is that it is left as it was)
    if left_in > 0.60:
        bad.append(f"stains inside the darkest small patch of the backdrop: {left_in * 100:.0f}% left (elsewhere {left_out * 100:.0f}%)")
    notes.append(f"inside a small dark patch {left_in * 100:.0f}% (around it {left_out * 100:.0f}%)")

    if E_OLD is not None:
        ro = _stain_numbers(cleaned(stained, sil, engine=E_OLD, speedMode="fast", scuffs=65), stained, clean, g)
        notes.append(f"v3.2.1 left {ro['left'] * 100:.0f}% (next to the person {ro['near'] * 100:.0f}%)")
    report("stains", not bad, "; ".join(notes) + "; person, ball, tape and light kept, a clean frame stays clean, 8/16 bit" if not bad else "wrong:\n  " + "\n  ".join(bad))


# ----------------------------------------------------------------------------------------------------------------------
# The joint of two backdrop sheets ("Шов з’єднання вінілу"), alone and together with the wall-floor corner
# ----------------------------------------------------------------------------------------------------------------------
def _joint_frame(w, h, left=(0.0, 0.18), right=(0.83, 1.0), y_left=0.80, y_right=0.80, corner=False, seed=7, dark=10.0, weak_left=1.0,
                 narrow=False, step=0.0):
    """
    A floor with the joint of two backdrop sheets (a hair-thin dark line with a faint rim), seen only as two pieces:
    a wide silhouette - a long dress with a train that leaves the frame - hides the middle. `left` / `right`: the
    visible part of the line on each side (shares of the width); `y_left` / `y_right`: its height on each side
    (different values = two different lines); `dark`: how dark the line is (levels). corner=True adds the
    wall-floor corner at 0.62 of the height.
    narrow=True: the usual narrow 'person' instead of the dress - the floor between the two pieces is in plain view.
    step: the line runs along the edge of a lit area - the floor below `y_left` is this many levels lighter.
    Returns (frame, silhouette 1024, mask of the drawn joint).
    """
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    if corner:
        t = 1.0 / (1.0 + np.exp(-np.clip((yy - 0.62) * 220.0, -50, 50)))
        lum = (150.0 * (1 - t) + 172.0 * t) * (1.0 - 0.22 * (((xx - 0.5) * 2) ** 2) - 0.10 * (((yy - 0.45) * 2) ** 2))
    else:
        lum = 150.0 * (1.0 - 0.22 * ((xx - 0.5) * 2) ** 2 - 0.15 * ((yy - 0.45) * 2) ** 2) + 25.0 * yy
    lum = np.broadcast_to(lum, (h, w)).astype(np.float32).copy()
    if step:
        lit = np.zeros((h, w), np.float32)
        lit[int(h * y_left):] = 1.0
        lum += step * cv2.GaussianBlur(lit, (0, 0), 1.5)
    joint = np.zeros((h, w), bool)
    for (x0, x1), yj, k in ((left, y_left, weak_left), (right, y_right, 1.0)):
        ys, xa, xb = int(h * yj), int(w * x0), int(w * x1)
        if xb > xa:
            lum[max(0, ys - 3):ys + 4, xa:xb] -= 0.2 * dark * k
            lum[ys:ys + 2, xa:xb] -= dark * k
            joint[ys:ys + 2, xa:xb] = True
    img = np.clip(lum[..., None] * np.float32([1.02, 1.0, 0.97]) + rng.standard_normal((h, w, 3)).astype(np.float32) * 1.8, 0, 255).astype(np.uint8)
    sil = np.zeros((h, w), np.uint8)
    cx = w // 2
    if narrow:
        _, sil_std = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
        sil[cv2.resize(sil_std, (w, h)) > 0.5] = 255
    else:
        cv2.ellipse(sil, (cx, int(h * 0.20)), (int(w * 0.035), int(h * 0.07)), 0, 0, 360, 255, -1)
        xl, xr = int(w * (left[1] + 0.02)) if left[1] > left[0] else int(w * 0.20), int(w * (right[0] - 0.02)) if right[1] > right[0] else int(w * 0.81)
        dress = np.array([[cx - int(w * 0.05), int(h * 0.26)], [cx + int(w * 0.05), int(h * 0.26)], [xr, int(h * 0.74)], [xr, h], [xl, h], [xl, int(h * 0.74)]], np.int32)
        cv2.fillPoly(sil, [dress], 255)
    img[sil > 0] = (40, 40, 46)
    joint &= sil == 0
    return img, cv2.resize(sil, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0, joint


def _joint_sides(img, joint, heal):
    """Per side (left, right half of the frame): how dark the joint is against the floor above and below it (levels),
    and which share of it the repair mask covers."""
    g = img.astype(np.float32).mean(axis=2)
    w = img.shape[1]
    out = []
    for cols in (slice(0, w // 2), slice(w // 2, w)):
        m = joint[:, cols]
        if not m.any():
            out.append((0.0, 0.0))
            continue
        ys, xs = np.nonzero(m)
        yc, x0, x1 = int(ys.min()), int(xs.min()) + 20, int(xs.max()) - 20
        band = g[:, cols][:, x0:x1]
        dark = float((band[yc - 14:yc - 10].mean() + band[yc + 11:yc + 15].mean()) / 2 - band[yc:yc + 1].mean())
        out.append((dark, float((heal[:, cols][m] > 0).mean()) if heal is not None else 0.0))
    return out


def check_seam():
    """
    The joint of two sheets is removed on BOTH sides of the person, however short the visible pieces are and however
    dark the line is; two different lines are not taken for one; the wall-floor corner and the joint do not get in
    each other's way.
    """
    bad, notes = [], []
    base = dict(H.STD, spots=0, scuffs=0, blur=0, cycCurve=0, smokeAuto=True)

    def run(w=1500, h=2000, mode="fast", engine=E, frame=None, **over):
        img, sil, joint = _joint_frame(w, h, **(frame or {}))
        oc = {}
        eng = H.make_engine(engine, sil)
        out, stats = _quiet(eng.process, img, 8, dict(base, speedMode=mode, **over), out_cache=oc)
        comp = _comp(img, out)
        before, after = _joint_sides(img, joint, oc.get("heal_mask_full")), _joint_sides(comp, joint, oc.get("heal_mask_full"))
        return dict(stats=stats, before=[b[0] for b in before], after=[a[0] for a in after], cover=[a[1] for a in after], img=img, comp=comp, sil=sil)

    def both_gone(r):
        return min(r["cover"]) >= 0.9 and max(a / b for a, b in zip(r["after"], r["before"])) <= 0.25

    def untouched(r, sides=(0, 1)):
        return all(r["cover"][s] == 0.0 and abs(r["after"][s] - r["before"][s]) < 0.3 for s in sides)

    # 1. two short pieces of one line (18% and 17% of the width): judged one by one neither is long enough
    for (w, h, mode) in ((1500, 2000, "fast"), (1500, 2000, "quality"), (2000, 1500, "fast")):
        r = run(w, h, mode)
        if not both_gone(r):
            bad.append(f"{w}x{h} {mode}: two short pieces of one joint: covered {r['cover']}, line {r['before']} -> {r['after']} levels")
        if mode == "fast" and w < h:
            notes.append(f"pieces of 18% + 17% of the width: line {r['before'][0]:.0f}/{r['before'][1]:.0f} -> {r['after'][0]:.1f}/{r['after'][1]:.1f} levels")
        if not untouched(run(w, h, mode, seamJoin=False)):
            bad.append(f"{w}x{h} {mode}: with seamJoin off the pieces must be judged one by one, as the original program did")
    # 2. what must NOT be joined or taken
    r = run(frame=dict(y_right=0.87))
    if not untouched(r):
        bad.append(f"two short lines at different heights were taken for one joint: covered {r['cover']}")
    r = run(frame=dict(left=(0.0, 0.15), right=(1.0, 1.0)))
    if not untouched(r, sides=(0,)):
        bad.append(f"one short piece alone (15% of the width) was taken for a joint: covered {r['cover']}")
    if run(seamOn=False)["stats"]["seam_px"] != 0:
        bad.append("the tool is switched off, yet a seam was marked")
    # 3. a long piece on one side and a short one on the other: the short side is not forgotten
    r = run(frame=dict(left=(0.0, 0.40), right=(0.90, 1.0)))
    if not both_gone(r):
        bad.append(f"a long piece and a short one: covered {r['cover']}, line {r['before']} -> {r['after']} levels")
    r = run(frame=dict(weak_left=0.5))
    if not both_gone(r):
        bad.append(f"one side twice fainter than the other: covered {r['cover']}, line {r['before']} -> {r['after']} levels")
    # 4. however visible the joint is: a faint one and a really dark one (the dark one used to be left in the photo).
    #    With the corner tool on as well: on a floor that darkens towards the camera a faint joint used to pass for
    #    the wall-floor corner, and was then smeared instead of repaired.
    for dark in (2.5, 30.0):
        for cyc in (0, 65):
            r = run(frame=dict(left=(0.0, 0.30), right=(0.72, 1.0), dark=dark), cycCurve=cyc)
            if min(r["cover"]) < 0.9 or r["stats"].get("corner_row") is not None:
                bad.append(f"a joint {dark:.1f} levels dark, cyclorama {cyc}: covered {r['cover']}, 'corner' at {r['stats'].get('corner_row')}")
    # ...and the corner finder itself: no frame with nothing but a joint may give it a line
    worst = 0.0
    for seed in (7, 8, 9):
        for dark in (1.5, 2.5, 4.0):
            img_j, sil_j, _ = _joint_frame(1500, 2000, left=(0.0, 0.30), right=(0.72, 1.0), dark=dark, seed=seed)
            eng_j = H.make_engine(E, sil_j)
            fg_j, core_j = eng_j._clean_fg_mask(_quiet(eng_j._predict_fg_raw, img_j), 1500, 2000, 70.0)
            st_j, _, sk_j, _ = eng_j._compute_protection_maps_small(img_j, fg_j, core_j, 80.0, False, True)
            if eng_j._corner_line_of_frame(img_j, fg_j, st_j, sk_j) is not None:
                worst = max(worst, dark)
    if worst:
        bad.append(f"a faint floor joint (up to {worst} levels dark) was taken for the wall-floor corner")
    # 5. together with the wall-floor corner: the corner is found where it is, the joint is repaired on both sides
    for cyc in (0, 65):
        r = run(frame=dict(corner=True), cycCurve=cyc)
        row = r["stats"].get("corner_row")
        if not both_gone(r):
            bad.append(f"corner + joint, cyclorama {cyc}: joint covered {r['cover']}, line {r['before']} -> {r['after']} levels")
        if cyc and (row is None or abs(row - 0.62) > 0.012):
            bad.append(f"corner + joint: the corner was looked for at {row} of the height, it is at 0.62")
        if cyc:
            h, w = r["img"].shape[:2]
            rows = slice(int(h * 0.50), int(h * 0.74))
            for name, cols in (("left", slice(int(w * 0.02), int(w * 0.16))), ("right", slice(int(w * 0.86), int(w * 0.98)))):
                s0, s1 = _step(r["img"], rows, cols), _step(r["comp"], rows, cols)
                if s1 > 0.40 * s0:
                    bad.append(f"corner + joint: the corner line on the {name} went from {s0:.1f} to {s1:.1f} levels only")
            notes.append(f"with the corner: found at {row:.3f} of the height (drawn at 0.620), joint and corner both removed")
    # A corner with a hair-thin dark crease in it. With the corner tool on, the seam search leaves that strip alone:
    # a strip repaired there blurs the corner and gets in the way of the tool. With the tool off the crease is a
    # line like any other and is repaired.
    w, h = 1500, 2000
    rng = np.random.default_rng(9)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    floor = (yy >= 0.62).astype(np.float32)
    lum = (150.0 * (1 - floor) + 172.0 * floor) * (1.0 - 0.22 * (((xx - 0.5) * 2) ** 2) - 0.10 * (((yy - 0.45) * 2) ** 2))
    lum = np.broadcast_to(lum, (h, w)).astype(np.float32).copy()
    lum[int(h * 0.62) - 1:int(h * 0.62) + 1] -= 8.0
    creased = np.clip(cv2.GaussianBlur(lum, (0, 0), 0.8)[..., None] * np.float32([1.02, 1.0, 0.97]) + rng.standard_normal((h, w, 3)).astype(np.float32) * 1.8, 0, 255).astype(np.uint8)
    _, sil_std = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    creased[cv2.resize(sil_std, (w, h)) > 0.5] = (40, 40, 46)
    strip = slice(int(h * (0.62 - 0.012)), int(h * (0.62 + 0.012)))
    rows_c = slice(int(h * 0.50), int(h * 0.74))
    for cyc in (0, 65):
        oc = {}
        out, stats = _quiet(H.make_engine(E, sil_std).process, creased, 8, dict(base, speedMode="fast", cycCurve=cyc), out_cache=oc)
        marked = int((oc["heal_mask_full"][strip] > 0).sum())
        comp = _comp(creased, out)
        kept = max(_step(comp, rows_c, b) / _step(creased, rows_c, b) for b in (slice(int(w * 0.04), int(w * 0.24)), slice(int(w * 0.76), int(w * 0.96))))
        if cyc and (marked != 0 or kept > 0.35 or stats.get("corner_row") is None):
            bad.append(f"corner with a crease, cyclorama {cyc}: {marked} px marked for repair inside the corner strip, line kept {kept * 100:.0f}%, corner at {stats.get('corner_row')}")
        if not cyc and marked < 0.5 * w * 4:
            bad.append(f"corner with a crease, cyclorama off: the crease must be repaired as a line, {marked} px marked")

    # A soft corner (a step the seam search does not take for a line) with a crease along its right third only. A
    # dark backdrop gives that: the corner is a thin line here and nothing there. With the corner tool off nobody
    # takes the line, and a line repaired in pieces is a dashed, hard-edged remainder - so nothing inside the corner
    # strip may be repaired at all.
    soft = 1.0 / (1.0 + np.exp(-np.clip((yy - 0.62) * 220.0, -50, 50)))
    lum_p = np.broadcast_to((150.0 * (1 - soft) + 172.0 * soft) * (1.0 - 0.22 * (((xx - 0.5) * 2) ** 2) - 0.10 * (((yy - 0.45) * 2) ** 2)), (h, w)).astype(np.float32).copy()
    lum_p[int(h * 0.62) - 1:int(h * 0.62) + 1, int(w * 0.66):] -= 8.0
    part = np.clip(cv2.GaussianBlur(lum_p, (0, 0), 0.8)[..., None] * np.float32([1.02, 1.0, 0.97]) + rng.standard_normal((h, w, 3)).astype(np.float32) * 1.8, 0, 255).astype(np.uint8)
    person_p = cv2.resize(sil_std, (w, h)) > 0.5
    part[person_p] = (40, 40, 46)
    seen_p = ~person_p[int(h * 0.62)]

    def strip_marked(rule_on, **over):
        """(pixels marked for repair inside the corner strip, share of the visible corner they cover)"""
        eng_p = H.make_engine(E, sil_std)
        if not rule_on:  # the search as it is without the "whole line or nothing" rule
            eng_p._whole_line_repair_only = lambda mask, line, fg, need=0.85: mask
        oc_p = {}
        _quiet(eng_p.process, part, 8, dict(base, speedMode="fast", **over), out_cache=oc_p)
        m = oc_p["heal_mask_full"][strip] > 0
        return int(m.sum()), float(m.any(axis=0)[seen_p].mean())

    (pieces, cover_p), (kept_p, _) = strip_marked(False), strip_marked(True)
    if pieces < 2000 or not 0.25 < cover_p < 0.75:
        bad.append(f"the test frame is not what it should be: without the rule the seam search marks {pieces} px, {cover_p * 100:.0f}% of the corner")
    if kept_p != 0:
        bad.append(f"corner creased on one side, cyclorama off: {kept_p} px of it are repaired (a dashed remainder); it must be the whole line or nothing")
    if strip_marked(True, cycCurve=65)[0] != 0:
        bad.append("corner creased on one side, cyclorama 65: the corner strip belongs to the corner tool, nothing may be marked in it")
    # the rule itself: a line repaired along (nearly) all of its visible length stays, a part of it goes
    for cover, slope, expect_kept in ((1.0, 0.0, True), (0.9, 0.02, True), (0.6, 0.0, False), (0.3, -0.03, False)):
        mh, mw = 600, 900
        m = np.zeros((mh, mw), np.uint8)
        fgm = np.zeros((mh, mw), np.uint8)
        fgm[:, 380:520] = 255                                   # the person hides the middle of the line
        line = {"row": 300.0, "slope": slope, "half": 14.0}
        xs = np.arange(mw)
        seen = np.flatnonzero(fgm[300, :] < 40)
        for x in seen[: int(round(cover * seen.size))]:
            yc = int(round(300.0 + slope * (x - (mw - 1) / 2.0)))
            m[yc - 2:yc + 3, x] = 1
        m[80:90, 100:300] = 1                                    # a joint elsewhere on the floor: never touched
        before = m.copy()
        got = ENG._whole_line_repair_only(m, line, fgm)
        strip_px = int(np.count_nonzero(got[250:350]))
        if not np.array_equal(got[:200], before[:200]) or (strip_px > 0) != expect_kept or (expect_kept and not np.array_equal(got, before)):
            bad.append(f"whole-line rule: a repair over {cover * 100:.0f}% of the visible corner (slope {slope}) -> {'kept' if strip_px else 'dropped'}")

    # a floor joint without any corner in the frame is not a corner (it used to be taken for one and smeared)
    r = run(cycCurve=65)
    if r["stats"].get("corner_row") is not None or not both_gone(r):
        bad.append(f"a joint in a frame without a corner: 'corner' at {r['stats'].get('corner_row')}, joint covered {r['cover']}")

    # 6. What only looks like the pieces of a joint (version 4.5.0 repaired both as one; found on the owner's frames).
    # a) Two short lines that stand at one height by chance - a scratch at each border of the frame. Next to a narrow
    #    person the floor between them is in plain view and shows no line; a joint would be seen there. Behind a wide
    #    dress the very same two pieces are one joint.
    ends = dict(left=(0.0, 0.16), right=(0.84, 1.0))
    for mode in ("fast", "quality"):
        r = run(mode=mode, frame=dict(ends, narrow=True))
        if not untouched(r):
            bad.append(f"{mode}: two short lines with the floor in plain view between them were repaired as one joint: covered {r['cover']}")
        r = run(mode=mode, frame=dict(ends))
        if not both_gone(r):
            bad.append(f"{mode}: the same two pieces behind a wide dress are one joint: covered {r['cover']}, line {r['before']} -> {r['after']} levels")
    # b) A thin line along the edge of a lit area: the floor is lighter on one of its sides. A strip repaired there
    #    smears the light. (The line is drawn low on the floor: higher up a straight edge from border to border is
    #    the wall-floor corner and belongs to the corner check.)
    low = dict(y_left=0.88, y_right=0.88)
    for edge in (14.0, -14.0, 10.0):
        r = run(frame=dict(low, step=edge))
        if not untouched(r):
            bad.append(f"a thin line along the edge of a lit area ({edge:+.0f} levels) was repaired as a joint: covered {r['cover']}")
    for edge in (0.0, 5.5):  # ...but a floor that is a little lighter on one side of a joint is still a floor with a joint
        r = run(frame=dict(low, step=edge))
        if not both_gone(r):
            bad.append(f"a joint with the floor {edge} levels lighter on one side: covered {r['cover']}, line {r['before']} -> {r['after']} levels")
    # c) The rules themselves, on drawn arrays.
    #    The floor in plain view between two pieces: 1000 columns, the pieces take 160 at each border, the person 100.
    seen = np.ones((400, 1000), np.float32)
    seen[:, 450:550] = 0.0
    spans, level = [(0, 160), (840, 160)], {"slope": 0.0, "offs": 200.0, "xc": 80.0}

    def in_view(cand, lead=level):
        return ENG._seam_floor_in_view(spans, lead, np.cumsum(cand, axis=0, dtype=np.int32), seen, 7.0)

    nothing = np.zeros((400, 1000), np.uint8)
    on_line, off_line, slanted = nothing.copy(), nothing.copy(), nothing.copy()
    on_line[198:203, 300:420] = 1          # something thin the search saw on the course of the line (not a piece)
    off_line[150:153, 600:700] = 1         # ...and away from it
    for x in range(600, 720):
        slanted[int(round(199.2 + 0.03 * x)), x] = 1
    got = (in_view(nothing), in_view(on_line), in_view(off_line), in_view(slanted), in_view(slanted, {"slope": 0.03, "offs": 199.2, "xc": 80.0}))
    if got != (580, 460, 580, 580, 460):
        bad.append(f"floor in plain view between two pieces: {got}, expected (580, 460, 580, 580, 460)")
    #    A piece is looked at along its own course. A bent joint: across a straight line laid through it the line
    #    smears out (on the owner's black frame it kept a fifth of its strength and the joint was dropped).
    ph, pw = 400, 900
    xs_p = np.arange(150, 750)
    course = 200.0 + 24.0 * ((xs_p - 150) / 600.0) ** 2
    floor = (120.0 + 0.05 * np.arange(ph, dtype=np.float32)[:, None]) * np.ones((1, pw), np.float32)
    away = np.abs(np.arange(ph, dtype=np.float32)[:, None] - np.interp(np.arange(pw), xs_p, course)[None, :])
    inside = (np.arange(pw)[None, :] >= 150) & (np.arange(pw)[None, :] < 750)
    bent = floor.copy()
    bent[(away <= 1.0) & inside] -= 8.0
    bent[(away <= 3.5) & inside] -= 1.6
    y0, bh = 198, 30
    comp = ((away <= 1.0) & inside)[y0:y0 + bh, 150:750]
    path = ENG._seam_piece_path(comp, comp.astype(np.float32), y0)
    slope, offs = (float(v) for v in np.polyfit(xs_p, course, 1))
    piece = {"box": (150, y0, 600, bh), "path": path, "slope": slope, "offs": offs}
    everything = np.ones((ph, pw), np.float32)
    along = ENG._seam_piece_check(bent, everything, piece)
    across = ENG._seam_piece_check(bent, everything, dict(piece, path=None))
    level_piece = {"box": (150, 190, 600, 20), "path": np.full(600, 200.0, np.float32), "slope": 0.0, "offs": 200.0}
    line = floor.copy()
    line[199:202] -= 8.0
    plain = ENG._seam_piece_check(line, everything, level_piece)
    if float(np.abs(path - course).max()) > 1.5:
        bad.append(f"the course of a bent piece is off by {np.abs(path - course).max():.1f} rows")
    if along is None or across is None or along[0] < 0.9 * plain[0] or across[0] > 0.5 * along[0] or abs(along[1]) > 1.0:
        bad.append(f"a bent joint: along its own course {along}, across a straight line {across}, a straight joint {plain}")
    #    ...what the profile says: a joint on a floor that gets lighter towards the camera has no step, a slow slope of
    #    the light is no line, the edge of a lit area gives its height, and too little backdrop gives no answer.
    slow = ENG._seam_piece_check(floor + 0.5 * np.clip(np.arange(ph, dtype=np.float32)[:, None] - 180.0, 0.0, 40.0), everything, level_piece)
    if abs(plain[1]) > 0.5 or slow[0] > 0.1 * plain[0] or abs(slow[1]) > 0.5:
        bad.append(f"profile of a joint {plain} (no step expected), of a slow slope {slow} (no line, no step expected)")
    for height in (12.0, -12.0, 5.0):
        edge_img = floor.copy()
        edge_img[200:] += height
        got_step = ENG._seam_piece_check(cv2.GaussianBlur(edge_img, (0, 0), 1.2), everything, level_piece)[1]
        if abs(got_step - height) > 0.5:
            bad.append(f"the edge of a lit area, {height:+.0f} levels: the profile says {got_step:+.1f}")
    hidden = everything.copy()
    hidden[:, 150:650] = 0.0
    if ENG._seam_piece_check(line, hidden, level_piece) is not None:
        bad.append("a piece with five sixths of the backdrop around it hidden must give no answer")
    notes.append("two scratches at one height are not a joint, a line along the edge of a lit area is not a joint")
    report("seam", not bad, "; ".join(notes) + "; two different lines and a lone short piece are left alone; faint and dark joints alike, "
           "with the corner tool on or off; a corner is repaired as a whole line or not at all"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


# ----------------------------------------------------------------------------------------------------------------------
# The "Маска" view and the brush when the whole backdrop is evened
# ----------------------------------------------------------------------------------------------------------------------
def check_mask():
    """
    With the stain / blur / corner stages on, the layer covers the whole backdrop. The mask view must still tell
    what was found and repaired (bright green) from what is only evened (pale green), "mask_share" must count the
    former, and the brush and the eraser must keep working.
    """
    bad = []
    w, h = 1500, 2000
    pw, ph = int(round(w * 1080.0 / max(w, h))), int(round(h * 1080.0 / max(w, h)))  # the working size of the window
    img, sil = H.make_studio_image(w, h, n_dust=60, n_hair=4, seed=77)
    speck = (int(w * 0.25), int(h * 0.35))          # a mark on the wall that the search is not allowed to take (see `quiet`)
    cv2.circle(img, speck, 7, tuple(int(v) - 45 for v in img[speck[1], speck[0]]), -1, lineType=cv2.LINE_AA)
    on = dict(H.STD, speedMode="fast", smokeAuto=True)   # "Сліди взуття та розводи" 65: the whole backdrop is evened
    off = dict(on, scuffs=0, blur=0, cycCurve=0)          # only what the search finds is repaired

    def opened(params, image=img):
        eng = H.make_engine(E, sil)
        return eng, _quiet(eng.start_session, image, 8, dict(params))

    def jpg(b64):
        """A picture of the window, brought to the working size the masks have (it is sent larger: check_sharp)."""
        import base64
        pic = cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_COLOR)
        if pic.shape[0] > ph:
            pic = cv2.resize(pic, (pw, ph), interpolation=cv2.INTER_AREA)
        return pic.astype(np.float32)

    def counted(eng):
        s = eng._active_session
        eff = eng._compute_effective_mask_small(s)
        return (float(np.count_nonzero(eng._compute_marked_mask_small(s, eff) > 127)) / eff.size, float(np.count_nonzero(eff > 127)) / eff.size)

    def agrees(eng, r):
        mk, ly = counted(eng)
        return abs(r["mask_share"] - mk) <= 1e-4 and abs(r["layer_share"] - ly) <= 1e-4

    # 1. the two numbers
    e_on, r_on = opened(on)
    e_off, r_off = opened(off)
    if not agrees(e_on, r_on) or not agrees(e_off, r_off):
        bad.append("mask_share / layer_share differ from the masks on screen")
    if abs(r_off["mask_share"] - r_off["layer_share"]) > 1e-9:
        bad.append(f"nothing but repairs: the two shares must be the same, got {r_off['mask_share']} / {r_off['layer_share']}")
    if not (r_on["layer_share"] > 0.6 and 0.0 < r_on["mask_share"] < 0.25):
        bad.append(f"backdrop evened: layer_share {r_on['layer_share']}, mask_share {r_on['mask_share']}")
    if abs(r_on["mask_share"] - r_off["mask_share"]) > 0.35 * r_off["mask_share"] + 0.002:
        bad.append(f"the repaired share must not depend on the evening of the backdrop: {r_off['mask_share']} without it, {r_on['mask_share']} with it")

    # 2. the picture: bright green = repaired, pale green = evened, red = left alone
    s = e_on._active_session
    layer, marked = s["auto_mask_small_u8"], s["repair_mask_small_u8"]
    ov, cp = jpg(r_on["overlay_jpg_b64"]), jpg(r_on["comp_jpg_b64"])
    green = lambda a: a[..., 1] - 0.5 * (a[..., 0] + a[..., 2])  # noqa: E731  (BGR)
    red = lambda a: a[..., 2] - 0.5 * (a[..., 0] + a[..., 1])    # noqa: E731
    k = np.ones((5, 5), np.uint8)
    z_marked = cv2.erode((marked > 200).astype(np.uint8), k) > 0
    z_evened = (cv2.erode((layer > 200).astype(np.uint8), k) > 0) & ~(cv2.dilate((marked > 20).astype(np.uint8), k) > 0)
    z_alone = cv2.erode((layer < 20).astype(np.uint8), k) > 0
    if min(int(z_marked.sum()), int(z_evened.sum()), int(z_alone.sum())) < 200:
        bad.append(f"the test frame has too little of one zone: repaired {z_marked.sum()}, evened {z_evened.sum()}, untouched {z_alone.sum()} px")
    else:
        g_m, g_e, g_a = (float(np.median((green(ov) - green(cp))[z])) for z in (z_marked, z_evened, z_alone))
        r_a, r_e = float(np.median((red(ov) - red(cp))[z_alone])), float(np.median((red(ov) - red(cp))[z_evened]))
        if not (g_m > 60.0 and 8.0 < g_e < 0.6 * g_m and g_a < 6.0 and r_a > 12.0 and r_e < 4.0):
            bad.append(f"mask colours: repaired +{g_m:.0f} green, evened +{g_e:.0f} green ({r_e:+.0f} red), untouched +{g_a:.0f} green {r_a:+.0f} red")
    # (without the evening the picture is the old one: everything in the layer is bright green)
    s0 = e_off._active_session
    if s0["repair_mask_small_u8"] is not s0["auto_mask_small_u8"]:
        bad.append("nothing but repairs: the layer and the repaired zones must be one and the same mask")

    # 3. the brush: a mark that the search left in the evened backdrop is repaired when it is painted over
    quiet = dict(on, spots=0, seamOn=False)                 # the search takes nothing; the backdrop is still evened
    px, py = speck[0] / w, speck[1] / h
    contrast = lambda a: float(np.median(a[speck[1] - 20:speck[1] + 21, speck[0] - 20:speck[0] + 21].mean(axis=2))  # noqa: E731
                               - a[speck[1] - 3:speck[1] + 4, speck[0] - 3:speck[0] + 4].mean())
    layers = {}
    for name, stroke in (("left", False), ("painted", True)):
        eng, r = opened(quiet)
        if stroke:
            rs = eng.edit_session_mask(r["session_id"], "stroke", [{"x": px, "y": py, "norm": 1}], 14.0, erase=False, dress_smooth=False, dress_strength=45.0)
            if not agrees(eng, rs) or rs["mask_share"] <= r["mask_share"]:
                bad.append(f"a brush stroke must add to the repaired share: {r['mask_share']} -> {rs.get('mask_share')}")
        out = _quiet(eng.apply_session, r["session_id"], 100.0, False, False, 45.0)[0]
        layers[name] = _comp(img, out)
    c_src, c_left, c_painted = contrast(img.astype(np.float32)), contrast(layers["left"]), contrast(layers["painted"])
    if c_left < 0.7 * c_src:
        bad.append(f"the test mark was removed without the brush ({c_src:.0f} -> {c_left:.0f} levels): nothing to prove")
    if c_painted > 0.3 * c_src:
        bad.append(f"a mark painted over with the brush is still there after Apply: {c_src:.0f} -> {c_painted:.0f} levels")
    far = np.ones((h, w), bool)
    far[speck[1] - 150:speck[1] + 151, speck[0] - 150:speck[0] + 151] = False
    if float(np.abs(layers["painted"] - layers["left"])[far].max()) > 0.0:
        bad.append("the brush stroke changed the layer away from the stroke")

    # 4. the eraser: what is erased is not touched at all, and both shares say so; fill / clear / invert / reset
    eng, r = opened(on)
    sid = r["session_id"]
    ex, ey = 0.82, 0.30                                      # plain wall
    re_ = eng.edit_session_mask(sid, "stroke", [{"x": ex, "y": ey, "norm": 1}], 40.0, erase=True, dress_smooth=False, dress_strength=45.0)
    if not agrees(eng, re_) or re_["layer_share"] >= r["layer_share"]:
        bad.append(f"an eraser stroke must take from the layer: layer_share {r['layer_share']} -> {re_.get('layer_share')}")
    out = _quiet(eng.apply_session, sid, 100.0, False, False, 45.0)[0]
    # (the eraser has a soft edge: it is at full strength within half of its circle - a square that fits in there;
    #  the edge itself is measured in check_brush)
    cy_, cx_, rad = int(ey * h), int(ex * w), int(0.3 * 40.0 * w / r["preview_w"])
    if int(out[cy_ - rad:cy_ + rad, cx_ - rad:cx_ + rad, 3].max()) != 0:
        bad.append("an erased zone is still part of the layer after Apply")
    # "fill" shows the layer on the whole frame and repaints nothing: what counts as found and repaired is what the
    # search found (the eraser stroke is forgotten); "clear" leaves nothing
    rf = eng.edit_session_mask(sid, "fill")
    fill_ok = agrees(eng, rf) and rf["layer_share"] == 1.0 and abs(rf["mask_share"] - r["mask_share"]) <= 1e-9
    rc = eng.edit_session_mask(sid, "clear")
    ra = eng.edit_session_mask(sid, "reset_auto")
    if not fill_ok or (rc["mask_share"], rc["layer_share"]) != (0.0, 0.0):
        bad.append(f"fill / clear: {rf['mask_share']}, {rf['layer_share']} (found before: {r['mask_share']}) / {rc['mask_share']}, {rc['layer_share']}")
    if abs(ra["mask_share"] - r["mask_share"]) > 1e-9 or abs(ra["layer_share"] - r["layer_share"]) > 1e-9 or not agrees(eng, ra):
        bad.append(f"'reset' must bring the automatic mask back: {r['mask_share']}, {r['layer_share']} -> {ra['mask_share']}, {ra['layer_share']}")
    ri = eng.edit_session_mask(sid, "invert")
    if not agrees(eng, ri) or abs(ri["mask_share"] - ri["layer_share"]) > 1e-9 or abs(ri["layer_share"] - (1.0 - r["layer_share"])) > 0.02:
        bad.append(f"inverted mask: {ri['mask_share']}, {ri['layer_share']} (the layer was {r['layer_share']})")
    eng.edit_session_mask(sid, "invert")

    # 5. after the sliders: the light refresh and the full recompute report the same, and more is found at a higher
    #    setting (a frame large enough for the light way: its long side is above PREVIEW_PROXY_MIN_DIM)
    big, _ = H.make_studio_image(1950, 2600, n_dust=80, n_hair=4, seed=78)
    more = dict(on, spots=95)
    e1, r1 = opened(on, big)
    rq = _quiet(e1.recompute_session, r1["session_id"], dict(more), True, None, True)
    e2, r2 = opened(on, big)
    rfull = _quiet(e2.recompute_session, r2["session_id"], dict(more), True, None, False)
    if rq.get("quick") is not True or rfull.get("quick") is not False:
        bad.append(f"recompute: the light way was {rq.get('quick')}, the full way {rfull.get('quick')}")
    if not agrees(e1, rq) or not agrees(e2, rfull):
        bad.append("recompute: the shares differ from the masks on screen")
    if abs(rq["mask_share"] - rfull["mask_share"]) > 0.004 or abs(rq["layer_share"] - rfull["layer_share"]) > 0.004:
        bad.append(f"light refresh vs full recompute: mask_share {rq['mask_share']} / {rfull['mask_share']}, layer_share {rq['layer_share']} / {rfull['layer_share']}")
    if rq["mask_share"] <= r1["mask_share"]:
        bad.append(f"a more sensitive search must find more: {r1['mask_share']} -> {rq['mask_share']}")
    # Apply after a light refresh computes the real frame; the masks must stay the ones that were on screen
    before = counted(e1)
    _quiet(e1.apply_session, r1["session_id"], 100.0, False, False, 45.0)
    after = counted(e1)
    if abs(before[0] - after[0]) > 0.004 or abs(before[1] - after[1]) > 0.004:
        bad.append(f"Apply after a light refresh changed the masks: {before} -> {after}")
    # 6. two passes: what the second pass repaired is marked too (big dark marks: the stand-in repair leaves a smudge
    #    of them for the second pass to find)
    marks = img.copy()
    rng = np.random.default_rng(3)
    for i in range(10):
        mx, my = int(rng.uniform(0.08, 0.92) * w), int(rng.uniform(0.66, 0.95) * h)
        if abs(mx - w // 2) < 0.2 * w:
            mx = int(0.15 * w) + i * 20
        cv2.circle(marks, (mx, my), 12, tuple(int(max(0, int(v) - 70)) for v in marks[my, mx]), -1, lineType=cv2.LINE_AA)
    oc = {}
    _quiet(H.make_engine(E, sil).process, marks, 8, dict(on, cleanPasses=2), out_cache=oc)
    second = 0 if oc.get("heal_mask_pass2") is None else int((oc["heal_mask_pass2"] > 0).sum())
    e3, r3 = opened(dict(on, cleanPasses=2), marks)
    e4, r4 = opened(on, marks)
    if second < 100:
        bad.append(f"two passes: the test frame gave the second pass nothing to repair ({second} px)")
    elif not agrees(e3, r3) or r3["mask_share"] <= r4["mask_share"]:
        bad.append(f"two passes: the second pass repaired {second} px, yet mask_share is {r3['mask_share']} (one pass: {r4['mask_share']})")
    report("mask", not bad, f"backdrop evened: the layer covers {r_on['layer_share'] * 100:.0f}% of the frame, {r_on['mask_share'] * 100:.1f}% of the frame is marked as "
                            f"found and repaired (bright green), the rest of the layer is pale green; a brushed mark is repaired at Apply ({c_src:.0f} -> {c_painted:.0f} levels), "
                            f"an erased zone is left alone; light refresh == full recompute" if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_brush():
    """
    The brush and the eraser of the big window since 4.7.0 (engine.py: "the brush and the eraser of the big window").
    A drawn frame with nothing to find, and nothing searched for or evened (`off`): whatever differs from the photo
    was made by the brush. The engine constants named in the messages are the rules that each part pins down.
    """
    import base64
    bad = []
    w, h = 1500, 2000
    clean, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=501)
    off = dict(H.STD, speedMode="fast", smokeOn=False, spots=0, scuffs=0, blur=0, cycCurve=0, seamOn=False)
    on = dict(H.STD, speedMode="fast", smokeAuto=True)   # the backdrop is evened: the layer covers it
    lum = lambda a: a.astype(np.float32).mean(axis=2)                               # noqa: E731
    tone = lambda a, s=8.0: cv2.GaussianBlur(lum(a), (0, 0), s)                     # noqa: E731
    grain = lambda a: lum(a) - cv2.GaussianBlur(lum(a), (0, 0), 3.0)                # noqa: E731
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR)
    inner = cv2.erode((person > 0.9).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    backdrop = person < 0.02
    far = np.zeros((h, w), bool)
    far[int(0.05 * h):int(0.15 * h), int(0.05 * w):int(0.30 * w)] = True

    def opened(image, params=off, bits=8):
        eng = H.make_engine(E, sil)
        return eng, _quiet(eng.start_session, image, bits, dict(params))

    def edit(eng, r, op):
        return eng.edit_session_mask(r["session_id"], op)

    def stroke(eng, r, pts, radius, erase=False, softness=None):
        return eng.edit_session_mask(r["session_id"], "stroke", [{"x": x, "y": y, "norm": 1} for x, y in pts], float(radius), erase, False, 45.0, softness)

    def layer(eng, r):
        return _quiet(eng.apply_session, r["session_id"], 100.0, False, False, 45.0)[0]

    def edge(line):
        """(pixels between 10 % and 90 % of the layer, the largest step from one pixel to the next) along a line across the edge"""
        return int(((line > 0.1) & (line < 0.9)).sum()), float(np.abs(np.diff(line)).max())

    # ---- 1. a lamp spot with three specks in it: painted over, it is gone; the edge of the stroke; window == layer
    spot = (int(0.22 * w), int(0.30 * h))
    m = np.zeros((h, w), np.float32)
    cv2.circle(m, spot, 70, 1.0, -1)
    lamp = 14.0 * cv2.GaussianBlur(m, (0, 0), 18)[..., None]
    spotted = np.clip(clean.astype(np.float32) + lamp, 0, 255).astype(np.uint8)
    for dx, dy in ((-25, 6), (12, -18), (30, 22)):
        cv2.circle(spotted, (spot[0] + dx, spot[1] + dy), 3, (70, 70, 70), -1, lineType=cv2.LINE_AA)
    eng, r = opened(spotted)
    rad = 60.0 * w / r["preview_w"]                       # the brush circle in pixels of the frame
    seen = {}
    t_stroke = 0.0
    for name, softness in (("soft", 1.0), ("hard", 0.0), ("unsaid", None)):
        edit(eng, r, "reset_auto")
        t1 = time.perf_counter()
        rs = stroke(eng, r, [(0.19, 0.30), (0.25, 0.302)], 60, softness=softness)
        t_stroke = max(t_stroke, time.perf_counter() - t1)
        out = layer(eng, r)
        res = _comp(spotted, out)
        a = out[..., 3].astype(np.float32) / 255.0
        core, band = a >= 0.98, (a > 0.02) & (a < 0.98)
        err = tone(res) - tone(clean)
        seen[name] = dict(out=out, rs=rs, res=res, a=a, core_err=float(np.abs(err[core]).max()), band_err=float(np.abs(err[band]).max()),
                          g=[float(grain(res)[z].std()) for z in (far, core, band)], darkest=float(res[core].min()),
                          edge=edge(a[spot[1]:spot[1] + int(2.0 * rad), spot[0]]), core=core)
    soft, hard = seen["soft"], seen["hard"]
    was = float((tone(spotted) - tone(clean))[soft["core"]].max())
    if was < 8.0:
        bad.append(f"the test spot is too faint ({was:.1f} levels): nothing to prove")
    for name in ("soft", "hard"):
        v = seen[name]
        if v["core_err"] > 1.0 or v["band_err"] > 1.5:
            bad.append(f"{name} brush over a lamp spot of {was:.0f} levels: the tone is off by {v['core_err']:.2f} levels in the middle of the stroke, "
                       f"{v['band_err']:.2f} in its edge (the tone must go on from the backdrop around)")
        g_far, g_core, g_band = v["g"]
        if not (0.9 * g_far <= g_core <= 1.12 * g_far and 0.9 * g_far <= g_band <= 1.12 * g_far):
            bad.append(f"{name} brush: the grain of the painted zone is {g_core:.2f} in the middle and {g_band:.2f} in the edge, {g_far:.2f} on the untouched backdrop")
        if v["darkest"] < float(clean[v["core"]].min()) - 8.0:
            bad.append(f"{name} brush: a speck is still there (darkest pixel {v['darkest']:.0f}, the clean backdrop has {int(clean[v['core']].min())})")
    (ws, ss), (wh, sh_) = soft["edge"], hard["edge"]
    if ws < 0.45 * rad or ss > 0.03:
        bad.append(f"soft brush (BRUSH_SOFT_BAND): the edge of a stroke goes from 10 % to 90 % over {ws} px, largest step {ss:.3f} (circle {rad:.0f} px: at least {0.45 * rad:.0f} px, at most 0.030)")
    if wh > 0.25 * rad or sh_ < 2.5 * ss:
        bad.append(f"hard brush (BRUSH_HARD_BAND): the edge of a stroke goes from 10 % to 90 % over {wh} px, largest step {sh_:.3f} (soft: {ws} px, {ss:.3f})")
    if not np.array_equal(seen["unsaid"]["out"], soft["out"]):
        bad.append("a stroke that does not name its edge must be a soft one")
    # (the window shows what the layer gets)
    win = cv2.imdecode(np.frombuffer(base64.b64decode(soft["rs"]["comp_jpg_b64"]), np.uint8), cv2.IMREAD_COLOR)
    small = cv2.resize(np.clip(soft["res"], 0, 255).astype(np.uint8), (win.shape[1], win.shape[0]), interpolation=cv2.INTER_AREA)
    zone = cv2.resize(soft["a"], (win.shape[1], win.shape[0]), interpolation=cv2.INTER_AREA) > 0.02
    dw = np.abs(cv2.GaussianBlur(lum(small) - lum(win), (0, 0), 3.0))
    if float(dw[zone].max()) > float(dw[~zone].max()) + 0.6:
        bad.append(f"the window shows a painted zone {dw[zone].max():.2f} levels away from what the layer gets (elsewhere the two pictures differ by {dw[~zone].max():.2f})")

    # ---- 2. the person: the soft brush never touches it, the hard brush repaints what it passes over
    eng, r = opened(clean)
    box = np.zeros((h, w), bool)
    box[int(0.74 * h):int(0.78 * h), int(0.40 * w):int(0.60 * w)] = True
    for name, softness in (("soft", 1.0), ("hard", 0.0)):
        edit(eng, r, "reset_auto")
        stroke(eng, r, [(0.40, 0.76), (0.60, 0.76)], 22, softness=softness)   # across both legs
        out = layer(eng, r)
        d = np.abs(_comp(clean, out) - clean.astype(np.float32)).max(axis=2)
        a = out[..., 3]
        if name == "soft":
            if int(a[inner].max()) != 0 or float(d[inner].max()) != 0.0:
                bad.append(f"the soft brush touched the person (layer {int(a[inner].max())} of 255 there, changed by {d[inner].max():.0f} levels)")
            if int(a[box & backdrop].max()) != 255 or float(a[box & backdrop].mean()) < 120.0:
                bad.append(f"the soft brush must still paint the floor between and beside the legs (layer there: at most {int(a[box & backdrop].max())}, mean {a[box & backdrop].mean():.0f} of 255)")
        elif float((d[box & inner] > 8.0).mean()) < 0.9:
            bad.append(f"the hard brush must repaint what it passes over (a prop taken for a person): changed {100 * (d[box & inner] > 8.0).mean():.0f} % of the legs it crossed")

    # ---- 3. determinism: Apply twice gives the same layer; a stroke elsewhere leaves a painted zone as it was
    edit(eng, r, "reset_auto")
    stroke(eng, r, [(0.19, 0.30), (0.25, 0.302)], 40)
    one = layer(eng, r)
    again = layer(eng, r)
    stroke(eng, r, [(0.80, 0.20), (0.85, 0.21)], 40)
    two = layer(eng, r)
    z1 = one[..., 3] > 0
    if not np.array_equal(one, again):
        bad.append("Apply twice in a row gave two different layers")
    if not np.array_equal(one[z1], two[z1]) or int((two[..., 3] > 0).sum()) <= int(z1.sum()):
        bad.append("a second stroke elsewhere changed the zone painted first")

    # ---- 4. "fill": the whole layer is visible, nothing is repainted, and a step back takes it away
    e_on, r_on = opened(clean, on)
    for (eng_, r_, name) in ((eng, r, "nothing searched"), (e_on, r_on, "backdrop evened")):
        edit(eng_, r_, "reset_auto")
        plain = layer(eng_, r_)
        rf = edit(eng_, r_, "fill")
        filled = layer(eng_, r_)
        edit(eng_, r_, "undo")
        back = layer(eng_, r_)
        if int(filled[..., 3].min()) != 255 or rf["layer_share"] != 1.0:
            bad.append(f"fill ({name}): the layer must cover the whole frame (least {int(filled[..., 3].min())} of 255, layer_share {rf['layer_share']})")
        if not np.array_equal(filled[..., :3], plain[..., :3]) or not np.array_equal(filled[..., :3][inner], clean[inner]):
            n_px = int(np.any(filled[..., :3] != plain[..., :3], axis=2).sum())
            bad.append(f"fill ({name}) must repaint nothing: {n_px} px of the layer differ from the layer without it, "
                       f"{int(np.any(filled[..., :3][inner] != clean[inner], axis=1).sum())} px of the person differ from the photo")
        if not np.array_equal(back, plain):
            bad.append(f"fill ({name}): a step back must bring the layer back as it was")

    # ---- 5. the eraser: what it erases is gone from the layer, softly or with a hard edge
    cx, cy = int(0.83 * w), int(0.305 * h)
    rad_e = 40.0 * w / r_on["preview_w"]
    edit(e_on, r_on, "reset_auto")
    if int(layer(e_on, r_on)[cy, cx, 3]) != 255:
        bad.append("the test place of the eraser is not in the layer: nothing to prove")
    erased = {}
    for name, softness in (("soft", 1.0), ("hard", 0.0)):
        edit(e_on, r_on, "reset_auto")
        stroke(e_on, r_on, [(0.80, 0.30), (0.86, 0.31)], 40, erase=True, softness=softness)
        a = layer(e_on, r_on)[..., 3].astype(np.float32) / 255.0
        erased[name] = edge(a[cy:cy + int(2.0 * rad_e), cx])
        if float(a[cy, cx]) != 0.0:
            bad.append(f"{name} eraser: the middle of the stroke is still in the layer ({a[cy, cx]:.2f})")
    (ws_e, ss_e), (wh_e, sh_e) = erased["soft"], erased["hard"]
    if ws_e < 0.45 * rad_e or ss_e > 0.04:
        bad.append(f"soft eraser: the edge of the erased zone goes from 10 % to 90 % over {ws_e} px, largest step {ss_e:.3f} (circle {rad_e:.0f} px)")
    if wh_e > 0.25 * rad_e or sh_e < 2.5 * ss_e:
        bad.append(f"hard eraser: the edge of the erased zone goes from 10 % to 90 % over {wh_e} px, largest step {sh_e:.3f} (soft: {ws_e} px, {ss_e:.3f})")

    # ---- 6. a hard-edged shadow on the wall (30 % darker)
    sh = np.zeros((h, w), np.float32)
    sh[int(0.38 * h):int(0.56 * h), int(0.04 * w):int(0.20 * w)] = 1.0
    sh = cv2.GaussianBlur(sh, (0, 0), 3.0)
    shaded_f = clean.astype(np.float32) * (1.0 - 0.30 * sh)[..., None]
    shaded = np.clip(shaded_f, 0, 255).astype(np.uint8)
    dark, lit = sh > 0.98, sh < 0.02
    # (a) a stroke along its edge: half of the surroundings is shadow, half is lit wall - the tone stays (BRUSH_SECOND;
    #     the two halves are told apart with BRUSH_FIT_TOL)
    eng, r = opened(shaded)
    stroke(eng, r, [(0.20, 0.42), (0.20, 0.52)], 14)
    out = layer(eng, r)
    err = cv2.GaussianBlur(lum(_comp(shaded, out)) - lum(shaded), (0, 0), 4.0)
    z = out[..., 3] > 128
    e_dark, e_lit, e_max = float(err[z & dark].mean()), float(err[z & lit].mean()), float(np.abs(err[out[..., 3] > 0]).max())
    if abs(e_dark) > 4.0 or abs(e_lit) > 4.0 or e_max > 8.0:
        bad.append(f"a stroke along the edge of a shadow (BRUSH_SECOND, BRUSH_FIT_TOL): the shadow side changed by {e_dark:+.1f} levels, the lit side by {e_lit:+.1f}, "
                   f"at most {e_max:.1f} - the edge was smeared")
    # (b) a stroke on the lit wall whose end only touches the shadow, over a light stain: the wall keeps its tone
    #     (BRUSH_MOST, BRUSH_ODD_K: the shadow is left out) and the stain is evened (the tone does not simply stay)
    sc = (int(0.27 * w), int(0.47 * h))
    m = np.zeros((h, w), np.float32)
    cv2.circle(m, sc, 16, 1.0, -1)
    stained = np.clip(shaded_f + 12.0 * cv2.GaussianBlur(m, (0, 0), 6)[..., None], 0, 255).astype(np.uint8)
    mid = (slice(sc[1] - 10, sc[1] + 11), slice(sc[0] - 10, sc[0] + 11))
    eng, r = opened(stained)
    stroke(eng, r, [(0.225, 0.47), (0.31, 0.47)], 14)
    out = layer(eng, r)
    err = cv2.GaussianBlur(lum(_comp(stained, out)) - lum(shaded), (0, 0), 4.0)   # against the frame without the stain
    stain = float(cv2.GaussianBlur(lum(stained) - lum(shaded), (0, 0), 4.0)[mid].mean())
    left, wall = float(err[mid].mean()), float(np.abs(err[(out[..., 3] > 0) & lit]).max())
    if abs(left) > 0.3 * stain:
        bad.append(f"a stain next to a shadow, painted over: {stain:.1f} -> {left:+.1f} levels (the stroke only touches the shadow: the tone must not simply stay, BRUSH_SECOND)")
    if wall > 3.0:
        bad.append(f"a stroke that touches a shadow changed the lit wall by {wall:.1f} levels (BRUSH_MOST, BRUSH_ODD_K: the shadow must be left out of the tone)")

    # ---- 7. nearly the whole backdrop painted over, a strip is left: the tone stays, the grain is still the frame's own
    rows = [0.03 + 0.055 * i for i in range(18)]
    path = []
    for i, y in enumerate(rows):
        path += [(0.0, y), (0.84, y)] if i % 2 == 0 else [(0.84, y), (0.0, y)]
    eng, r = opened(clean)
    stroke(eng, r, path, 60)
    painted = float((eng._brush_strength_small(eng._active_session) > 0).mean())
    t1 = time.perf_counter()
    out = layer(eng, r)
    t_big = time.perf_counter() - t1
    res = _comp(clean, out)
    d = np.abs(tone(res, 4.0) - tone(clean, 4.0))[backdrop]
    if painted < 0.75:
        bad.append(f"the test strokes cover only {100 * painted:.0f} % of the window: nothing to prove")
    if float(d.mean()) > 0.5 or float(np.percentile(d, 99)) > 2.0:
        bad.append(f"the whole backdrop painted over (BRUSH_RING_MIN): its tone changed by {d.mean():.1f} levels on average, {np.percentile(d, 99):.1f} at the 99th percentile")
    if float(np.abs(res - clean.astype(np.float32))[inner].max()) != 0.0:
        bad.append("the whole backdrop painted over: the person changed")
    if not 0.9 <= float(grain(res)[far].std()) / float(grain(clean)[far].std()) <= 1.12:
        bad.append(f"the whole backdrop painted over: grain {grain(clean)[far].std():.2f} -> {grain(res)[far].std():.2f}")

    # ---- 8. a 16-bit frame
    clean16, _ = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=501, bit16=True)
    spotted16 = np.clip(clean16.astype(np.float32) + 128.0 * lamp, 0, 32768).astype(np.uint16)
    eng, r = opened(spotted16, bits=16)
    stroke(eng, r, [(0.19, 0.30), (0.25, 0.302)], 60)
    out = layer(eng, r)
    a = out[..., 3:4].astype(np.float32) / 32768.0
    res16 = (spotted16.astype(np.float32) * (1.0 - a) + out[..., :3].astype(np.float32) * a) / 128.0
    err16 = float(np.abs((tone(res16) - tone(clean16.astype(np.float32) / 128.0))[a[..., 0] >= 0.98]).max())
    if out.dtype != np.uint16 or int(out[..., 3].max()) != 32768 or err16 > 1.0:
        bad.append(f"16-bit frame: layer {out.dtype}, alpha up to {int(out[..., 3].max())}, the tone of the painted spot is off by {err16:.2f} levels")

    # ---- 9. over HTTP: the edge named in the request is the edge of the stroke; a request without it is soft
    note = ""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from fastapi.testclient import TestClient
    except Exception:
        TestClient = None
        note = " (the HTTP part was SKIPPED: the httpx package is missing)"
    if TestClient is not None:
        srv = H.load_server()
        e_direct, r_direct = opened(clean)
        e_http, r_http = opened(clean)
        srv.ENGINE, srv.ENGINE_ERROR = e_http, None
        pts = [{"x": 0.80, "y": 0.30, "norm": 1}, {"x": 0.86, "y": 0.31, "norm": 1}]
        masks = {}
        real_out, real_err = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
        try:
            with TestClient(srv.app, base_url=SRV_URL) as client:
                for softness in (0, 1, None):
                    body = dict(session_id=r_http["session_id"], op="stroke", points=pts, radius_px=40, erase=True)
                    if softness is not None:
                        body["softness"] = softness
                    client.post("/session/mask-edit", json=dict(session_id=r_http["session_id"], op="reset_auto"))
                    ans = client.post("/session/mask-edit", json=body)
                    edit(e_direct, r_direct, "reset_auto")
                    stroke(e_direct, r_direct, [(0.80, 0.30), (0.86, 0.31)], 40, erase=True, softness=None if softness is None else float(softness))
                    masks[softness] = e_http._active_session["user_erase_u8"].copy()
                    if ans.status_code != 200 or not np.array_equal(masks[softness], e_direct._active_session["user_erase_u8"]):
                        bad.append(f"/session/mask-edit with softness {softness}: the stroke differs from the one the engine makes for that edge")
        finally:
            sys.stdout.close()
            sys.stdout, sys.stderr = real_out, real_err
        if len(masks) == 3 and (np.array_equal(masks[0], masks[1]) or not np.array_equal(masks[1], masks[None])):
            bad.append("/session/mask-edit: a hard and a soft stroke must differ, and a request that names no edge must be soft")

    report("brush", not bad,
           f"soft edge: a stroke fades over {ws} px (hard: {wh} px), largest step {ss:.3f} of the layer (hard: {sh_:.3f}); eraser {ws_e} px / {ss_e:.3f} (hard: {wh_e} px / {sh_e:.3f}); "
           f"a lamp spot of {was:.0f} levels painted over is off by {soft['core_err']:.2f} levels, grain {soft['g'][0]:.2f} around / {soft['g'][1]:.2f} inside; "
           f"the soft brush leaves the person alone, the hard one repaints it; fill repaints nothing; a shadow edge is not smeared ({e_dark:+.1f} / {e_lit:+.1f}), "
           f"a touched shadow does not darken the wall ({wall:.1f}), a stain there is evened ({stain:.1f} -> {left:+.1f}); "
           f"{100 * painted:.0f} % of the window painted keeps its tone ({d.mean():.2f}), Apply {t_big:.1f} s; a stroke takes up to {1000 * t_stroke:.0f} ms{note}"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_format():
    bad = []
    notes = []

    def run(name, image, sil, bit=8, expect=None):
        hh, ww = image.shape[:2]
        eng = H.make_engine(E, sil)
        full = np.dstack([image, np.full((hh, ww), 255 if bit == 8 else 32768, image.dtype)])
        full.setflags(write=False)
        out, info = _quiet(eng.extend_canvas, full, bit, {})
        if expect is not None:
            if out is not None or info.get("reason") != expect:
                bad.append(f"{name}: expected '{expect}', got {info}")
            return None, info
        if out is None:
            bad.append(f"{name}: nothing was added ({info})")
            return None, info
        nw, nh, L, T = info["new_w"], info["new_h"], info["left"], info["top"]
        ratio = min(nw, nh) / max(nw, nh)
        if abs(ratio - 5 / 7) > 2.5 / max(nw, nh) or out.shape != (nh, nw, 4) or out.dtype != image.dtype:
            bad.append(f"{name}: size {nw}x{nh}, ratio {ratio:.4f}")
        if (L > 0) == (T > 0) or info["right"] != L or info["bottom"] != T or (nw - ww, nh - hh) != (2 * L, 2 * T):
            bad.append(f"{name}: strips {info}")
        opaque = np.full((nh, nw), 255 if bit == 8 else 32768, image.dtype)
        opaque[T:T + hh, L:L + ww] = 0
        if not np.array_equal(out[:, :, 3], opaque):
            bad.append(f"{name}: the layer is not 'opaque strips, transparent over the photo'")
        return out, info

    w, h = 1000, 1500
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=41)
    out, info = run("portrait 2:3", img, sil)
    if out is not None:
        L = info["left"]
        k = 255.0
        for side, strip, edge in (("left", out[:, :L, :3][:, ::-1], img[:, :L]), ("right", out[:, L + w:, :3], img[:, ::-1][:, :L])):
            strip, edge = strip.astype(np.float32), edge.astype(np.float32)
            seam = float(np.abs(strip[:, :4].mean(axis=(1, 2)) - edge[:, :4].mean(axis=(1, 2))).mean())
            if seam > 1.2:
                bad.append(f"portrait {side}: brightness jumps by {seam:.1f} levels at the old edge")
            hp = lambda x: x[:, :, 1] - cv2.GaussianBlur(x[:, :, 1], (0, 0), 1.5)
            grain = float(hp(strip).std() / hp(edge).std())
            if not 0.85 < grain < 1.2:
                bad.append(f"portrait {side}: grain of the new strip x{grain:.2f}")
            # the wall-floor line and the lighting carry on: each row of the strip resembles the row next to it
            rows_new, rows_old = strip.mean(axis=(1, 2)), edge[:, :24].mean(axis=(1, 2))
            drift = float(np.abs(cv2.blur(rows_new[:, None], (1, 31)) - cv2.blur(rows_old[:, None], (1, 31))).max())
            if drift > 6.0:
                bad.append(f"portrait {side}: rows of the strip drift from the photo by {drift:.1f} levels")
            notes.append(f"{side} seam {seam:.1f} lv, grain x{grain:.2f}")
        if info["subject_at_edge"]:
            bad.append("portrait: person reported at the edge, but stands in the middle")
        out16, info16 = run("portrait 2:3, 16 bit", (img.astype(np.uint16) * 128), sil, bit=16)
        if out16 is not None:
            d16 = float(np.abs(out16[:, :L, :3].astype(np.float32) / 128.0 - out[:, :L, :3]).mean())
            if d16 > 1.0:
                bad.append(f"16-bit strips differ from the 8-bit ones by {d16:.2f} levels")
    land = np.ascontiguousarray(np.rot90(img))
    out_l, info_l = run("landscape 3:2", land, np.ascontiguousarray(np.rot90(sil)))
    if out_l is not None and (info_l["top"] == 0 or info_l["new_w"] != land.shape[1]):
        bad.append(f"landscape: {info_l}")
    run("portrait 4:5 (grows up and down)", np.ascontiguousarray(img[150:1400]), np.zeros_like(sil))
    run("already 5:7", cv2.resize(img, (1000, 1400)), sil, expect="already")
    run("panorama", np.ascontiguousarray(img[:300]), sil, expect="too_far")
    # a person cut by the frame edge cannot be continued: the caller is told, and no half-person is mirrored
    cut = np.ascontiguousarray(img[:, int(w * 0.42):])
    sil_cut = cv2.resize(cv2.resize(sil, (w, h))[:, int(w * 0.42):], (1024, 1024))
    out_c, info_c = run("person at the edge", cut, sil_cut)
    if out_c is not None:
        if not info_c["subject_at_edge"]:
            bad.append("person at the edge was not reported")
        strip = out_c[:, :info_c["left"], :3].astype(np.float32)
        dark = float((strip.mean(axis=2) < 60).mean())
        if dark > 0.02:
            bad.append(f"the cut person was mirrored into the new strip ({dark * 100:.0f}% dark pixels)")
    report("format", not bad, "format 5:7: " + "; ".join(notes) + "; 8/16 bit, portrait/landscape, 'already 5:7' and 'person at the edge' handled"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_gpu():
    CUDA, DML, CPU = "CUDAExecutionProvider", "DmlExecutionProvider", "CPUExecutionProvider"

    def run(avail, behaviour, algo="HEURISTIC", allow_dml=True, n=2):
        calls, cpu_calls = [], []

        def session(path, sess_options=None, providers=None):
            opt = None
            for prov in providers:
                if isinstance(prov, tuple) and prov[0] == CUDA:
                    opt = prov[1].get("cudnn_conv_algo_search", "")
            calls.append(opt)
            active = behaviour(opt)
            return types.SimpleNamespace(get_providers=lambda: list(active))

        fake = types.SimpleNamespace(
            SessionOptions=lambda: types.SimpleNamespace(),
            GraphOptimizationLevel=types.SimpleNamespace(ORT_ENABLE_ALL=99),
            get_available_providers=lambda: list(avail),
            InferenceSession=session,
        )
        eng = H.make_engine(E, np.zeros((1024, 1024), np.float32))
        eng._cudnn_algo = algo
        eng.gpu_error = ""
        eng._preload_ort_cuda = lambda: None
        eng._create_cpu_session = lambda path: (cpu_calls.append(path) or ("CPU_SESSION", CPU))
        real, E.ort = E.ort, fake
        try:
            outs = [_quiet(eng._create_session, "m.onnx", allow_dml=allow_dml) for _ in range(n)]
        finally:
            E.ort = real
        return [o[1] for o in outs], calls, cpu_calls, eng

    def boom():
        raise RuntimeError("unknown option")

    bad = []
    act, calls, cpu, eng = run([CUDA, CPU], lambda a: [CUDA, CPU])
    if calls != ["HEURISTIC", "HEURISTIC"] or act != [CUDA, CUDA]:
        bad.append("option accepted")
    act, calls, cpu, eng = run([CUDA, CPU], lambda a: boom() if a else [CUDA, CPU])
    if calls != ["HEURISTIC", "", ""] or act != [CUDA, CUDA] or eng.gpu_error:
        bad.append("option rejected with an error")
    act, calls, cpu, eng = run([CUDA, CPU], lambda a: [CPU] if a else [CUDA, CPU])
    if calls != ["HEURISTIC", "", ""] or act != [CUDA, CUDA] or eng.gpu_error:
        bad.append("option rejected silently (CPU fallback inside ONNX Runtime)")
    act, calls, cpu, eng = run([CUDA, CPU], lambda a: [CPU])
    if act != [CPU, CPU] or "CUDAExecutionProvider" not in eng.gpu_error:
        bad.append("CUDA broken")
    act, calls, cpu, eng = run([CUDA, DML, CPU], lambda a: [DML, CPU])
    if act != [DML, DML]:
        bad.append("CUDA broken, DirectML available")
    act, calls, cpu, eng = run([CUDA, CPU], lambda a: boom(), n=1)
    if act != [CPU] or cpu != ["m.onnx"]:
        bad.append("everything fails")
    act, calls, cpu, eng = run([DML, CPU], lambda a: [DML, CPU])
    if calls != [None, None]:
        bad.append("DirectML only")
    act, calls, cpu, eng = run([CUDA, CPU], lambda a: [CUDA, CPU], algo="", n=1)
    if calls != [""]:
        bad.append("EXHAUSTIVE override")
    report("gpu", not bad, "cuDNN option: accepted -> used; rejected / broken CUDA -> previous behaviour" if not bad else f"wrong: {bad}")


def check_fallback():
    """
    An error of the GPU costs one run, not the session (4.10.0). The processor finishes the fill that the GPU refused,
    with the same result; the answer says where the fill ran and why; the next run asks the GPU again. Up to 4.9.0
    the processor kept the job until the models were loaded anew - on one thread, and nothing said so.
    """
    bad = []
    CUDA, CPU = "CUDAExecutionProvider", "CPUExecutionProvider"

    class Refusing(H.FakeLama):                      # the GPU's fill: refuses the requests whose numbers are given
        def __init__(self, refuse):
            super().__init__()
            self.refuse, self.asked = set(refuse), 0

        def run(self, outputs, feed):
            self.asked += 1
            if self.asked in self.refuse:
                raise RuntimeError("CUDA out of memory (simulated)")
            return super().run(outputs, feed)        # (.calls counts the tiles it filled)

    class OnCpu(H.FakeLama):
        def get_providers(self):
            return [CPU]

    class Broken(OnCpu):
        def run(self, outputs, feed):
            raise RuntimeError("the processor fails too (simulated)")

    class BrokenLater(OnCpu):                        # the processor's session gives up after its first tile
        def run(self, outputs, feed):
            if self.calls >= 1:
                raise RuntimeError("the processor fails too (simulated)")
            return super().run(outputs, feed)

    img, sil = H.make_studio_image(1500, 1000, seed=5)
    p = dict(H.STD, speedMode="quality")
    ref, ref_st = _quiet(H.make_engine(E, sil).process, img, 8, p)
    tiles = int(ref_st["tiles_run"])
    t_ref = ref_st.get("timing") or {}
    if tiles < 6:
        bad.append(f"the frame of this check asks for {tiles} tiles only")
    if t_ref.get("fill_tiles") != tiles or t_ref.get("fill_ep") != CUDA or t_ref.get("fallback") != {} or not isinstance(t_ref.get("fill_s"), float):
        bad.append(f"a run without trouble must say: {tiles} tiles, on the GPU, no fallback - it says {t_ref}")

    def engine_with(gpu, cpu_cls=OnCpu):
        eng = H.make_engine(E, sil)
        eng.lama_sess, made = gpu, []

        def cpu_session(path, threads=1):
            made.append((threads, cpu_cls()))
            return made[-1][1], CPU

        eng._create_cpu_session = cpu_session
        return eng, made

    # (the machine of this run may have two processors, where "all but one" is the single thread of before: the
    #  engine is told of eight)
    real_count = os.cpu_count
    for name, refuse in (("the 3rd tile", {3}), ("every tile", set(range(1, 500)))):
        gpu = Refusing(refuse)
        eng, made = engine_with(gpu)
        os.cpu_count = lambda: 8
        try:
            out, st = _quiet(eng.process, img, 8, p)
            if made and (made[0][0] != 7 or eng._fallback_threads() != 7):
                bad.append(f"the GPU refuses {name}: of 8 processors the session for this run must get 7 threads, it got {made[0][0]} "
                           f"(_fallback_threads says {eng._fallback_threads()})")
        finally:
            os.cpu_count = real_count
        first_bad = min(refuse)
        t = st.get("timing") or {}
        if not np.array_equal(out, ref):
            bad.append(f"the GPU refuses {name}: the result differs from a run without trouble")
        if eng.lama_sess is not gpu:
            bad.append(f"the GPU refuses {name}: the GPU session was thrown away (the next run cannot ask it again)")
        if len(made) != 1 or made[0][1].calls != tiles - (first_bad - 1) or gpu.calls != first_bad - 1 or gpu.asked != first_bad:
            bad.append(f"the GPU refuses {name}: the processor must finish this run alone - sessions made {len(made)}, tiles filled by the processor "
                       f"{made[0][1].calls if made else None} of {tiles}, by the GPU {gpu.calls}, GPU asked {gpu.asked} times")
        if t.get("fill_ep") != CPU or "simulated" not in str((t.get("fallback") or {}).get("lama")) or t.get("fill_tiles") != tiles \
                or "simulated" not in str(eng.cpu_fallback.get("lama")) or "LaMa" not in eng.gpu_error:
            bad.append(f"the GPU refuses {name}: the answer must say 'processor' and why - it says {t}; engine: {eng.cpu_fallback}")
        if name == "the 3rd tile":
            # the next run: the GPU is asked again and does it all; the note of the fallback is gone
            out2, st2 = _quiet(eng.process, img, 8, p)
            t2 = st2.get("timing") or {}
            if not np.array_equal(out2, ref) or gpu.calls != (first_bad - 1) + tiles or len(made) != 1 or made[0][1].calls != tiles - (first_bad - 1):
                bad.append(f"the run after a fallback must go to the GPU again: GPU filled {gpu.calls - (first_bad - 1)} of {tiles} tiles, "
                           f"processor sessions {len(made)}")
            if t2.get("fill_ep") != CUDA or t2.get("fallback") != {} or eng.cpu_fallback != {}:
                bad.append(f"the run after a fallback: the answer still says {t2}; engine: {eng.cpu_fallback}")
    # the processor fails as well: the error comes out (no going back to the GPU, no tile left out, no silent picture)
    for cpu_cls, when in ((Broken, "at once"), (BrokenLater, "after its first tile")):
        gpu = Refusing({1})
        eng, made = engine_with(gpu, cpu_cls)
        try:
            _quiet(eng.process, img, 8, p)
            bad.append(f"the GPU and the processor both fail ({when}): process() must raise")
        except RuntimeError as exc:
            if "processor fails too" not in str(exc) or len(made) != 1 or gpu.asked != 1:
                bad.append(f"the GPU and the processor both fail ({when}): {exc!r}, processor sessions {len(made)}, GPU asked {gpu.asked} time(s)")

    # the session of the processor really gets the threads it is given
    class Options:
        pass

    seen, ort = [], E.ort
    kept = {k: getattr(ort, k, None) for k in ("SessionOptions", "InferenceSession")}
    ort.SessionOptions = Options
    ort.InferenceSession = lambda path, sess_options=None, providers=None: seen.append((path, sess_options, providers)) or "session"
    try:
        made_s = H.make_engine(E, sil)._create_cpu_session("model.onnx", threads=7)
    finally:
        for k, v in kept.items():
            if v is None:
                delattr(ort, k)
            else:
                setattr(ort, k, v)
    if made_s != ("session", CPU) or len(seen) != 1 or seen[0][2] != [CPU] or getattr(seen[0][1], "intra_op_num_threads", None) != 7:
        bad.append(f"_create_cpu_session(threads=7): the session must be made for the processor with 7 threads - "
                   f"{getattr(seen[0][1], 'intra_op_num_threads', None) if seen else None} thread(s), providers {seen[0][2] if seen else None}")

    # the silhouette network: the same rule
    class RefusingMatting(H.FakeMatting):
        asked, refuse = 0, {1}

        def run(self, outputs, feed):
            self.asked += 1
            if self.asked in self.refuse:
                raise RuntimeError("CUDA out of memory (simulated)")
            return super().run(outputs, feed)

    eng = H.make_engine(E, sil)
    gpu_m, made_m = RefusingMatting(sil), []

    def cpu_matting(path, threads=1):
        made_m.append((threads, H.FakeMatting(sil)))
        return made_m[-1][1], CPU

    eng.matting_sess, eng._create_cpu_session = gpu_m, cpu_matting
    os.cpu_count = lambda: 8
    try:
        out, st = _quiet(eng.process, img, 8, p)
    finally:
        os.cpu_count = real_count
    if not np.array_equal(out, ref) or eng.matting_sess is not gpu_m or len(made_m) != 1 or "simulated" not in str(eng.cpu_fallback.get("matting")) \
            or made_m[0][0] != 7 or "simulated" not in str((st.get("timing") or {}).get("fallback", {}).get("matting")):
        bad.append(f"the GPU refuses the silhouette: same result {np.array_equal(out, ref)}, GPU session kept {eng.matting_sess is gpu_m}, "
                   f"processor sessions {len(made_m)} with {made_m[0][0] if made_m else None} thread(s) (7 expected), engine says {eng.cpu_fallback}, "
                   f"the answer says {st.get('timing')}")
    out, st = _quiet(eng.process, img, 8, p)
    if not np.array_equal(out, ref) or gpu_m.asked < 2 or len(made_m) != 1 or eng.cpu_fallback != {}:
        bad.append(f"the frame after a silhouette fallback must go to the GPU again: asked {gpu_m.asked}, engine says {eng.cpu_fallback}")
    report("fallback", not bad, f"a GPU error costs one run: the processor finishes it ({tiles} tiles, same pixels, all processors but one - 7 threads "
           f"of 8), the answer says where the fill ran and why, the next run is on the GPU again; fill and silhouette" if not bad
           else "wrong:\n  " + "\n  ".join(bad))


def check_mix():
    """
    "Мікс-пензель" (4.12.0, mixOn / mix): the cleaned backdrop is blended towards a smooth copy of itself - what
    the owner does by hand with the mixer brush after the cleaning. See MIX_SIGMA of engine.py.
    """
    bad = []
    w, h = 1500, 2000
    img, sil = H.make_studio_image(w, h, n_dust=40, n_hair=3, seed=33)

    def soft_noise(seed_n, sigma, std, size=(h, w)):
        n = cv2.GaussianBlur(np.random.default_rng(seed_n).standard_normal(size).astype(np.float32), (0, 0), sigma)
        return n * (std / float(n.std()))

    # the frame of most questions: blotches all over the backdrop (something to smooth) and a stand
    stand = np.zeros((h, w), np.float32)
    cv2.line(stand, (int(w * 0.06), int(h * 0.46)), (int(w * 0.06), int(h * 0.60)), 1.0, 9)
    stand = cv2.GaussianBlur(stand, (0, 0), 0.8)
    frame = np.clip((img.astype(np.float32) + soft_noise(9, 9.0, 2.5)[..., None]) * (1.0 - 0.85 * stand[..., None]), 0, 255).astype(np.uint8)
    on_stand = stand > 0.5
    # ...and one with a cloud of smoke on a clean backdrop (with the user's word that the frame has smoke, blotches
    # all over the backdrop ARE smoke, and so are soft dust marks)
    clean_img, clean_sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=21)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    env = np.exp(-(((xx - 0.80 * w) / (0.13 * w)) ** 2 + ((yy - 0.28 * h) / (0.11 * h)) ** 2))
    smoky = np.clip(clean_img.astype(np.float32) + (soft_noise(5, 22.0, 4.0) * env)[..., None], 0, 255).astype(np.uint8)
    cloud = env > 0.6
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    wall = np.zeros((h, w), bool)
    wall[int(h * 0.08):int(h * 0.40), int(w * 0.05):int(w * 0.27)] = True
    quiet = dict(H.STD, speedMode="fast", smokeOn=False, spots=0, seamOn=False, scuffs=0)

    def band(a, lo, hi):
        g = a.astype(np.float32).mean(axis=2)
        return (cv2.GaussianBlur(g, (0, 0), lo) if lo > 0 else g) - cv2.GaussianBlur(g, (0, 0), hi)

    def left(res, ref, zone, lo, hi):
        return float(np.sqrt((band(res, lo, hi)[zone] ** 2).mean()) / np.sqrt((band(ref, lo, hi)[zone] ** 2).mean()))

    def run(image=frame, silhouette=sil, bit=8, **over):
        eng = H.make_engine(E, silhouette)
        out, stats = _quiet(eng.process, image, bit, dict(quiet, **over))
        return out, stats

    plain, _ = run()
    off, _ = run(mixOn=False, mix=80)
    if not np.array_equal(plain, off):
        bad.append("the mixer brush switched off must change nothing, whatever its strength says")
    if ENG._tone_stages_on(dict(scuffs=0, blur=0, cycCurve=0, mixOn=True, mix=50)) is not True \
            or ENG._tone_stages_on(dict(scuffs=0, blur=0, cycCurve=0, mixOn=False, mix=50)) is not False \
            or ENG._mix_strength(dict(mixOn=True, mix=250)) != 100.0 or ENG._mix_strength(dict(mixOn=True)) != 50.0:
        bad.append("the mixer brush is a stage of the whole backdrop while it is on; its strength is 50 unless said, and 100 at most")
    base = _comp(frame, plain)
    # the shadow under the person, where the harness draws it (make_studio_image) - not where the engine says it
    # is: with its own map the question answers itself. The inner part of it, and a ring around its edge.
    sh_c = ((w // 2 // 8 + 30) * 8, int(h * 0.905))
    shadow_u8 = np.zeros((h, w), np.uint8)
    cv2.ellipse(shadow_u8, sh_c, (int(w * 0.085), int(h * 0.016)), 0, 0, 360, 255, -1)
    shadow = (shadow_u8 > 0) & ~person
    edge_u8 = np.zeros((h, w), np.uint8)
    cv2.ellipse(edge_u8, sh_c, (int(w * 0.11), int(h * 0.022)), 0, 0, 360, 255, -1)
    off_edge = cv2.distanceTransform((edge_u8 == 0).astype(np.uint8), cv2.DIST_L2, 5)
    shadow_ring = (off_edge >= 20) & (off_edge < 40) & (cv2.distanceTransform((~person).astype(np.uint8), cv2.DIST_L2, 5) > 150)
    out50, _ = run(mixOn=True, mix=50)
    out100, _ = run(mixOn=True, mix=100)
    res50, res100 = _comp(frame, out50), _comp(frame, out100)
    g50, b50 = left(res50, base, wall, 0, 1.5), left(res50, base, wall, 4, 20)
    g100, b100 = left(res100, base, wall, 0, 1.5), left(res100, base, wall, 4, 20)
    if not (0.40 <= g50 <= 0.72 and 0.40 <= b50 <= 0.75):
        bad.append(f"at 50 the open backdrop keeps about half of its grain and of its blotches: {g50 * 100:.0f}% / {b50 * 100:.0f}%")
    if not (b100 <= 0.45 and b100 < b50 - 0.15 and g100 < g50):
        bad.append(f"at 100 the blotches go and the grain is thinned further: {g100 * 100:.0f}% / {b100 * 100:.0f}% (at 50: {g50 * 100:.0f}% / {b50 * 100:.0f}%)")
    light = float(np.abs(cv2.GaussianBlur(res100.mean(axis=2) - base.mean(axis=2), (0, 0), 60.0))[wall].max())
    if light > 0.5:
        bad.append(f"the slow light of the backdrop must stay as it is: it moved by {light:.2f} levels")
    if float(np.abs(res100 - base)[person].max()) > 0.0 or int(out100[..., 3][person].max()) != 0:
        bad.append("the person must not be touched, and the layer must not cover it")
    if float((out100[..., 3] > 128)[wall].mean()) < 0.99:
        bad.append("the layer must cover the open backdrop where the brush went")
    # Next to the person the tone of the backdrop must stay: the smooth copy is made of the backdrop alone (a
    # dark dress must not darken the wall beside it), and it follows the fall of the light (a plain average is
    # one-sided there). Asked where it is hardest: the transition next to the person at 0 - with the 60 of the
    # other questions the brush hardly comes within 60 px of the person and nothing of this can be seen - on a
    # frame without blotches, with the light falling off across it (60 levels over the width).
    person_c = cv2.resize(clean_sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    lit = clean_img.astype(np.float32) + (30.0 - 60.0 * xx / w)[..., None]
    lit[person_c] = clean_img[person_c]
    lit = np.clip(lit, 0, 255).astype(np.uint8)
    from_person = cv2.distanceTransform((~person_c).astype(np.uint8), cv2.DIST_L2, 5)
    ring = (from_person >= 8) & (from_person < 60)
    ring[int(h * 0.50):] = False                             # (well above the wall-floor line, which the brush softens)
    near = dict(feather=0)
    moved_c = _comp(lit, run(lit, clean_sil, mixOn=True, mix=100, **near)[0]) - _comp(lit, run(lit, clean_sil, **near)[0])
    bleed = float(np.abs(cv2.GaussianBlur(moved_c.mean(axis=2), (0, 0), 6.0))[ring].max())
    grain_near = left(_comp(lit, run(lit, clean_sil, mixOn=True, mix=100, **near)[0]), _comp(lit, run(lit, clean_sil, **near)[0]),
                      (from_person >= 15) & (from_person < 30) & ring, 0, 1.5)
    # (0.4 as built; a plain average: 1.0; the person let into the smooth copy: 4.0)
    if int(ring.sum()) < 60000 or bleed > 0.7 or grain_near > 0.7:
        bad.append(f"the tone of the backdrop next to the person must stay: it moved by up to {bleed:.1f} levels ({int(ring.sum())} px; the brush "
                   f"must come this close for the question: {grain_near * 100:.0f}% of the grain left at 15-30 px)")
    if float(np.abs(res100 - base)[on_stand].mean()) > 0.3:
        bad.append(f"gear is not brushed over: a stand changed by {np.abs(res100 - base)[on_stand].mean():.1f} levels")
    in_shadow = float(np.abs(res100 - base).mean(axis=2)[shadow].mean())
    if int(shadow.sum()) < 10000 or in_shadow > 0.3:
        bad.append(f"the shadow under the person is not brushed over: it changed by {in_shadow:.1f} levels ({int(shadow.sum())} px)")
    # ...and the floor around the shadow keeps its tone (the same one-sidedness; on the frame without blotches:
    # 0.3 as built - a plain average leaves a lighter ring of 1.3 around the shadow)
    moved_s = _comp(clean_img, run(clean_img, clean_sil, mixOn=True, mix=100)[0]) - _comp(clean_img, run(clean_img, clean_sil)[0])
    around = float(cv2.GaussianBlur(moved_s.mean(axis=2), (0, 0), 6.0)[shadow_ring].mean())
    if int(shadow_ring.sum()) < 8000 or abs(around) > 0.7:
        bad.append(f"the floor around the shadow must keep its tone: it moved by {around:+.1f} levels ({int(shadow_ring.sum())} px)")
    # smoke: with the protection on the cloud is left alone, without it the brush goes over it like over any backdrop
    as_shot = _comp(smoky, run(smoky, clean_sil)[0])
    smoke_off = left(_comp(smoky, run(smoky, clean_sil, mixOn=True, mix=100)[0]), as_shot, cloud, 11, 44)
    kept_s = _comp(smoky, run(smoky, clean_sil, mixOn=True, mix=100, smokeOn=True, smokeAuto=True, smokeFaint=True)[0])
    smoke_on = left(kept_s, as_shot, cloud, 11, 44)
    wall_s = left(kept_s, as_shot, wall, 0, 1.5)
    if smoke_off > 0.6 or smoke_on < 0.97 or wall_s > 0.6:
        bad.append(f"smoke: {smoke_on * 100:.0f}% of the cloud's texture left with the protection on (without it: {smoke_off * 100:.0f}%); "
                   f"the grain of the wall away from it: {wall_s * 100:.0f}%")
    # 16 bit: the same blend; and the grain that stays at full strength (in 8 bit the rounding hides it)
    img16, sil16 = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=33, bit16=True)
    wall16 = np.zeros((h, w), bool)
    wall16[int(h * 0.08):int(h * 0.40), int(w * 0.05):int(w * 0.30)] = True

    def grain16(out):
        a = out[:, :, 3:4].astype(np.float32) / 32768.0
        shown = (img16[:, :, :3].astype(np.float32) * (1.0 - a) + out[:, :, :3].astype(np.float32) * a) * (255.0 / 32768.0)
        return float(np.sqrt((band(shown, 0, 1.5)[wall16] ** 2).mean()))

    g_plain = grain16(run(img16, sil16, 16)[0])
    g_half = grain16(run(img16, sil16, 16, mixOn=True, mix=50)[0]) / g_plain
    g_full = grain16(run(img16, sil16, 16, mixOn=True, mix=100)[0]) / g_plain
    g_most = grain16(run(img16, sil16, 16, mixOn=True, mix=80)[0]) / g_plain
    # (the floor is named here, not read from the engine: a check that takes its limit from the code it checks
    #  follows that code wherever it goes - MIX_GRAIN_MIN set to 0 passed)
    if not (0.42 <= g_half <= 0.62) or not (0.29 <= g_full <= 0.47) or not (0.29 <= g_most <= g_half):
        bad.append(f"16 bit: grain left at 50 / 80 / 100: {g_half * 100:.0f}% / {g_most * 100:.0f}% / {g_full * 100:.0f}% "
                   f"(a half at 50; never under about a third - a backdrop without grain shows bands)")

    # ---- the big window (a frame large enough for the light refresh)
    w, h = 2600, 1740
    img, sil = H.make_studio_image(w, h, n_dust=30, n_hair=3, seed=5, rgba=True)
    frame = img.copy()
    frame[..., :3] = np.clip(img[..., :3].astype(np.float32) + soft_noise(9, 9.0, 2.5, (h, w))[..., None], 0, 255).astype(np.uint8)
    win = dict(quiet, speedMode="quality", mixOn=True, mix=50)
    eng = H.make_engine(E, sil)
    r1 = _quiet(eng.start_session, frame, 8, dict(win))
    sid = r1["session_id"]
    r2 = _quiet(eng.recompute_session, sid, dict(win, mix=90), True, None, False)
    ref = H.make_engine(E, sil)
    _quiet(ref.start_session, frame, 8, dict(win, mix=90))
    if "mix" not in r2["stats"].get("reused_stages", []) or not np.array_equal(eng._active_session["cleaned_base_rgba"], ref._active_session["cleaned_base_rgba"]):
        bad.append(f"another strength: the smooth copy is re-used ({r2['stats'].get('reused_stages')}) and the frame is the one of a fresh run")
    r3 = _quiet(eng.recompute_session, sid, dict(win, mix=90, feather=25), True, None, False)
    ref = H.make_engine(E, sil)
    _quiet(ref.start_session, frame, 8, dict(win, mix=90, feather=25))
    if "mix" in r3["stats"].get("reused_stages", []) or not np.array_equal(eng._active_session["cleaned_base_rgba"], ref._active_session["cleaned_base_rgba"]):
        bad.append("another transition next to the person: the smooth copy is made anew, the frame is the one of a fresh run")
    # Apply that brings only another strength (or only the switch) must compute the real frame anew
    for label, changed in (("another strength", dict(win, mix=30)), ("the switch off", dict(win, mixOn=False))):
        eng = H.make_engine(E, sil)
        sid = _quiet(eng.start_session, frame, 8, dict(win))["session_id"]
        full = _count_full_frames(eng)
        layer, mask, st = _quiet(eng.apply_session, sid, 100.0, False, False, 45.0, None, dict(changed))
        ref = H.make_engine(E, sil)
        sid_r = _quiet(ref.start_session, frame, 8, dict(changed))["session_id"]
        layer_r, mask_r, _ = _quiet(ref.apply_session, sid_r, 100.0, False, False, 45.0)
        if st.get("recomputed") is not True or full["n"] != 1 or not np.array_equal(layer, layer_r) or not np.array_equal(mask, mask_r):
            bad.append(f"Apply with {label}: recomputed={st.get('recomputed')}, {full['n']} full computation(s), the layer of a fresh window: "
                       f"{np.array_equal(layer, layer_r)}")
    # the light refresh draws the brush too, and close to what the real frame gives
    eng = H.make_engine(E, sil)
    sid = _quiet(eng.start_session, frame, 8, dict(win, mixOn=False))["session_id"]
    before = eng._active_session["clean_base_small_bgr"].copy()
    q = _quiet(eng.recompute_session, sid, dict(win, mix=100), True, None, True)
    light_pic = eng._active_session["clean_base_small_bgr"].copy()
    _quiet(eng.recompute_session, sid, dict(win, mix=100), True, None, False)
    exact_pic = eng._active_session["clean_base_small_bgr"]
    ph, pw = light_pic.shape[:2]
    wall_p = np.zeros((ph, pw), bool)
    wall_p[int(ph * 0.08):int(ph * 0.40), int(pw * 0.05):int(pw * 0.25)] = True
    moved = float(np.abs(light_pic.astype(np.float32) - before.astype(np.float32))[wall_p].mean())
    off_by = float(np.abs(light_pic.astype(np.float32) - exact_pic.astype(np.float32))[wall_p].mean())
    if q.get("quick") is not True or moved < 0.4 or off_by > 0.6:
        bad.append(f"the light refresh must show the brush: quick={q.get('quick')}, the wall changed by {moved:.2f} levels, "
                   f"{off_by:.2f} levels away from the exact picture")
    report("mix", not bad,
           f"the mixer brush at 50 / 100: grain {g50 * 100:.0f}% / {g100 * 100:.0f}%, blotches {b50 * 100:.0f}% / {b100 * 100:.0f}% left on the open "
           f"backdrop (16 bit: grain {g_half * 100:.0f}% / {g_full * 100:.0f}%, never under a third); the person, the gear, the shadow "
           f"(changed by {in_shadow:.1f} levels) and protected smoke ({smoke_on * 100:.0f}% left, unprotected {smoke_off * 100:.0f}%) are not brushed "
           f"over; the tone next to the person moves by {bleed:.1f} levels at most with the shortest transition, around the shadow by "
           f"{around:+.1f}; the slow light stays; switched off: nothing changes; the window: another strength re-uses the smooth copy, Apply computes "
           f"anew, the light refresh shows it ({off_by:.2f} levels from the exact picture)"
           if not bad else "wrong:\n   " + "\n   ".join(bad))


def check_restart():
    """
    The newest values win (4.12.0): a recompute the window waits for gives way to a newer one - see
    recompute_session of engine.py. Nothing depends on timing: the older run is held at one of its progress points
    until the newer request has been made.
    """
    bad, reused = _quiet(_restart_cases)
    report("restart", not bad,
           "a recompute that the window waits for stops as soon as a newer one is asked for and answers 'superseded' with the "
           "session untouched; the newer one gives the frame of a run that was never disturbed and re-uses the finished stages "
           f"({', '.join(reused) or 'none'}); a request overtaken while it waited computes nothing; a light refresh gives way the "
           "same way; a brush stroke made meanwhile stops nothing"
           if not bad else "wrong:\n   " + "\n   ".join(bad))


def _restart_cases():
    import hashlib
    import threading

    bad = []
    w, h = 2600, 1740
    img, sil = H.make_studio_image(w, h, n_dust=70, n_hair=6, seed=5, rgba=True)
    base = dict(H.STD, speedMode="quality", smokeAuto=True, autoFractions=False)
    first = dict(base, spots=88, scuffs=80, blur=25)    # what the bar is running for
    newer = dict(first, scuffs=40)                      # the user moved a slider meanwhile
    newest = dict(first, scuffs=55, blur=10)
    stroke_pts = [{"x": 0.30, "y": 0.80, "norm": 1}, {"x": 0.36, "y": 0.83, "norm": 1}]

    def state(eng):
        s = eng._active_session
        hsh = hashlib.sha1()
        for key in ("cleaned_base_rgba", "core_mask_u8", "clean_base_small_bgr", "clean_paint_small_bgr",
                    "auto_mask_small_u8", "repair_mask_small_u8", "user_paint_u8", "user_erase_u8"):
            hsh.update(np.ascontiguousarray(s[key]).tobytes())
        hsh.update(repr((bool(s["base_stale"]), sorted(s["params"].items()), len(s["history"]["undo"]))).encode())
        return hsh.hexdigest()

    def pictures(ans):
        return ans.get("comp_jpg_b64"), ans.get("overlay_jpg_b64")

    def opened():
        eng = H.make_engine(E, sil)
        return eng, eng.start_session(img, 8, dict(base))["session_id"]

    def recompute(eng, sid, params, quick=False, cb=None):
        return eng.recompute_session(sid, dict(params), True, cb, quick, False)

    class Gate:
        """A progress callback that holds the run at its first progress point from `pct` on, until open()."""
        def __init__(self, pct):
            self.pct, self.reached, self.go, self.used, self.gave_up = pct, threading.Event(), threading.Event(), False, False

        def __call__(self, pct, txt):
            if not self.used and pct >= self.pct:
                self.used = True
                self.reached.set()
                if not self.go.wait(45):   # (the limit matters only when the engine is broken)
                    self.gave_up = True

    def in_thread(fn):
        box = {}

        def run():
            try:
                box["ans"] = fn()
            except BaseException as exc:  # noqa: B036
                box["err"] = exc
            box["at"] = time.perf_counter()

        th = threading.Thread(target=run, daemon=True)
        th.start()
        return th, box

    def held(eng, sid, params, pct, quick=False):
        """A recompute the window waits for, held in its middle: (gate, thread, box of its answer)."""
        gate = Gate(pct)
        th, box = in_thread(lambda: recompute(eng, sid, params, quick=quick, cb=gate))
        if not gate.reached.wait(120):
            gate.go.set()
            th.join(120)
            raise RuntimeError(f"the run did not reach its middle: {box}")
        return gate, th, box

    def asked(eng, seq):
        """Wait until the engine has counted the request number `seq` (it then waits for its turn)."""
        for _ in range(1500):
            if eng._fg_seq >= seq:
                return True
            time.sleep(0.01)
        return False

    def idle(eng):
        return (not eng._compute_lock.locked() and not eng.lock.locked() and eng._active_jobs == 0
                and eng._compute_waiters == 0 and getattr(eng._bg_local, "check", None) is None)

    def gave_way(ans):
        return isinstance(ans, dict) and ans.get("superseded") is True and "comp_jpg_b64" not in ans and "rev" not in ans

    # ---- what an undisturbed window gives for the newer values (from the picture of the first scan)
    eng, sid = opened()
    start_state = state(eng)
    ref_newer = recompute(eng, sid, newer)
    ref_newer_state = state(eng)
    eng, sid = opened()
    ref_newest = recompute(eng, sid, newest)
    ref_newest_state = state(eng)

    # ---- 1. the bar is running, a slider is moved: the run stops, the newer one gives the undisturbed frame
    eng, sid = opened()
    seq0 = eng._fg_seq
    gate, th1, box1 = held(eng, sid, first, 79)
    before = state(eng)
    th2, box2 = in_thread(lambda: recompute(eng, sid, newer))
    if not asked(eng, seq0 + 2):
        bad.append("the newer request was not counted while the older run was held")
    gate.go.set()
    th1.join(120)
    th2.join(240)
    a1, a2 = box1.get("ans"), box2.get("ans")
    if gate.gave_up or not gave_way(a1):
        bad.append(f"the older run must answer 'superseded' without pictures: {box1.get('err') or (a1 and sorted(a1))}")
    if not isinstance(a2, dict) or a2.get("superseded") or pictures(a2) != pictures(ref_newer) or state(eng) != ref_newer_state:
        bad.append(f"the newer run must give the pictures and the session of an undisturbed recompute: {box2.get('err') or (a2 and sorted(a2))}")
    if before != start_state:
        bad.append("a run that is held in its middle has already changed the session")
    if not (box1.get("at", 9e9) <= box2.get("at", 0)):
        bad.append("the older run must have answered before the newer one")
    if not idle(eng):
        bad.append("after the two runs a lock is still held, or the safe-place hook is still set")
    reused = [s for s in ((a2 or {}).get("stats") or {}).get("reused_stages", []) if not s.startswith("preview:")]
    if not ({"fg", "maps", "detect"} <= set(reused)):
        bad.append(f"the newer run must re-use what the stopped run had finished (the person, the maps, the search): {reused}")
    n_full = _count_full_frames(eng)
    again = recompute(eng, sid, newer)   # the same values once more: an ordinary recompute, the same pictures
    if pictures(again) != pictures(ref_newer) or n_full["n"] != 1:
        bad.append("after a stopped run an ordinary recompute must still work")

    # ---- 2. two newer requests while the first is held: only the last one computes
    eng, sid = opened()
    seq0 = eng._fg_seq
    full = _count_full_frames(eng)
    gate, th1, box1 = held(eng, sid, first, 79)
    th2, box2 = in_thread(lambda: recompute(eng, sid, newer))
    asked(eng, seq0 + 2)
    th3, box3 = in_thread(lambda: recompute(eng, sid, newest))
    asked(eng, seq0 + 3)
    gate.go.set()
    for th in (th1, th2, th3):
        th.join(240)
    a1, a2, a3 = box1.get("ans"), box2.get("ans"), box3.get("ans")
    if not gave_way(a1) or not gave_way(a2):
        bad.append(f"both overtaken requests must answer 'superseded': {a1 and sorted(a1)} / {a2 and sorted(a2)}")
    if not isinstance(a3, dict) or pictures(a3) != pictures(ref_newest) or state(eng) != ref_newest_state:
        bad.append("the last request must give the frame of an undisturbed recompute for its values")
    if full["n"] != 2 or not idle(eng):
        bad.append(f"the frame must be started for the first and the last request only: {full['n']} time(s); idle {idle(eng)}")

    # ---- 3. a light refresh gives way the same way
    eng, sid = opened()
    ref_light = recompute(eng, sid, newer, quick=True)
    ref_light_state = state(eng)
    eng, sid = opened()
    seq0 = eng._fg_seq
    gate, th1, box1 = held(eng, sid, first, 30, quick=True)
    th2, box2 = in_thread(lambda: recompute(eng, sid, newer, quick=True))
    asked(eng, seq0 + 2)
    gate.go.set()
    th1.join(120)
    th2.join(240)
    a1, a2 = box1.get("ans"), box2.get("ans")
    if not gave_way(a1) or not isinstance(a2, dict) or a2.get("quick") is not True or pictures(a2) != pictures(ref_light) \
            or state(eng) != ref_light_state or not idle(eng):
        bad.append(f"a light refresh overtaken by a newer one: 'superseded', then the pictures of an undisturbed light refresh: "
                   f"{a1 and sorted(a1)} / {a2 and a2.get('quick')}")

    # ---- 4. a brush stroke made while the bar is running stops nothing: the frame is finished, then the stroke is drawn
    eng, sid = opened()
    recompute(eng, sid, first)
    eng.edit_session_mask(sid, "stroke", stroke_pts, 24.0, False, False, 45.0)
    ref_stroke_state = state(eng)
    eng, sid = opened()
    gate, th1, box1 = held(eng, sid, first, 79)
    th2, box2 = in_thread(lambda: eng.edit_session_mask(sid, "stroke", stroke_pts, 24.0, False, False, 45.0))
    time.sleep(0.3)
    gate.go.set()
    th1.join(240)
    th2.join(120)
    a1 = box1.get("ans")
    if not isinstance(a1, dict) or a1.get("superseded") or not a1.get("comp_jpg_b64") or state(eng) != ref_stroke_state or not idle(eng):
        bad.append(f"a brush stroke must not stop the recompute: {box1.get('err') or (a1 and sorted(a1))}; {box2.get('err')}")

    # ---- 5. the thread of a stopped run is free for other work: the server takes its threads from a pool, and the
    #         next request in the same thread - Apply here - must not be stopped by what the stopped run left behind
    ref = H.make_engine(E, sil)
    ref_sid = ref.start_session(img, 8, dict(base))["session_id"]
    ref_layer = ref.apply_session(ref_sid, 100.0, False, False, 45.0, None, dict(newest))[0]
    eng, sid = opened()
    seq0 = eng._fg_seq
    gate = Gate(79)

    def stopped_then_apply():
        a_first = recompute(eng, sid, first, cb=gate)
        return a_first, eng.apply_session(sid, 100.0, False, False, 45.0, None, dict(newest))

    th1, box1 = in_thread(stopped_then_apply)
    if not gate.reached.wait(120):
        bad.append("the run of the last case did not reach its middle")
    th2, box2 = in_thread(lambda: recompute(eng, sid, newer))
    asked(eng, seq0 + 2)
    gate.go.set()
    th1.join(300)
    th2.join(300)
    got = box1.get("ans")
    if box1.get("err") is not None or not got or not gave_way(got[0]) or not np.array_equal(got[1][0], ref_layer) or not idle(eng):
        bad.append(f"after a stopped run its thread must be free for an Apply: {type(box1.get('err')).__name__ if box1.get('err') is not None else 'no error'}; "
                   f"the layer of an undisturbed Apply: {bool(got) and np.array_equal(got[1][0], ref_layer)}")
    return bad, sorted(reused)


def check_fastwin():
    """
    The fast window (4.10.0): the panel asks for pictures of the working size ("previewLong" 1080) and gets them -
    also when the automatic preset is on, where the values of the chosen preset replace those of the request.
    (With 4.8.0 the request's word was lost there: the window would have got the large pictures all the same.)
    """
    bad, notes = [], []
    img, sil = H.make_studio_image(3000, 2000, seed=3)
    p = dict(H.STD, speedMode="quality")

    def opened(params, presets=None):
        eng = H.make_engine(E, sil)
        r = _quiet(eng.start_session, img, 8, params, None, None, presets)
        pic = cv2.imdecode(np.frombuffer(base64.b64decode(r["comp_jpg_b64"]), np.uint8), cv2.IMREAD_COLOR)
        a = _quiet(eng.edit_session_mask, r["session_id"], "stroke", [{"x": 0.2, "y": 0.8, "norm": True}, {"x": 0.3, "y": 0.8, "norm": True}], 20.0, False, False, 45.0, 1.0)
        pic2 = cv2.imdecode(np.frombuffer(base64.b64decode(a["comp_jpg_b64"]), np.uint8), cv2.IMREAD_COLOR)
        return (r["preview_w"], r["preview_h"]), pic.shape[1::-1], pic2.shape[1::-1], len(r["comp_jpg_b64"]) + len(r["overlay_jpg_b64"]), r

    presets = {"default": dict(p)}                       # what the panel sends with the automatic preset: no "previewLong" in it
    work, fast, fast_stroke, bytes_fast, r_fast = opened(dict(p, previewLong=1080), presets)
    if not r_fast.get("scene", {}).get("applied"):
        bad.append("the frame of this check did not take a preset of the automatic choice")
    if fast != work or fast_stroke != work:
        bad.append(f"previewLong 1080 with the automatic preset: pictures {fast} / after a stroke {fast_stroke}, the working size is {work}")
    _, plain, _, _, _ = opened(dict(p, previewLong=1080))
    if plain != work:
        bad.append(f"previewLong 1080 without presets: pictures {plain}, the working size is {work}")
    _, big, big_stroke, bytes_big, _ = opened(dict(p, previewLong=2160), presets)
    _, dflt, _, _, _ = opened(dict(p), presets)
    if max(big) != 2160 or big_stroke != big or dflt != big:
        bad.append(f"previewLong 2160 with the automatic preset: pictures {big} / after a stroke {big_stroke}; not asked at all: {dflt}")
    notes.append(f"asked for 1080: pictures {fast[0]}x{fast[1]} (the working size), also with the automatic preset and after a stroke; "
                 f"asked for 2160: {big[0]}x{big[1]}, {bytes_big / max(1, bytes_fast):.1f} times the bytes")

    # With the fast window the real frame is computed by Apply: its answer says what the AI fill took and where it
    # ran - the panel shows that after the window has closed. An Apply that finds the frame ready says nothing of it.
    eng = H.make_engine(E, sil)
    r = _quiet(eng.start_session, img, 8, dict(p, previewLong=1080))
    q = _quiet(eng.recompute_session, r["session_id"], dict(p, previewLong=1080, spots=35), True, None, True)
    _, _, st = _quiet(eng.apply_session, r["session_id"], 100.0, False, False, 45.0)
    t = st.get("timing") or {}
    if q.get("quick") is not True or st.get("recomputed") is not True:
        bad.append(f"the frame of this check: a light refresh (quick={q.get('quick')}), then an Apply that computes (recomputed={st.get('recomputed')})")
    elif not t.get("fill_tiles") or t.get("fill_ep") != "CUDAExecutionProvider" or not isinstance(t.get("fill_s"), float) or t.get("fallback") != {}:
        bad.append(f"Apply computed the real frame: its answer must say the tiles, the seconds and where the fill ran - it says {t}")
    _, _, st2 = _quiet(eng.apply_session, r["session_id"], 100.0, False, False, 45.0)
    if st2.get("recomputed") is not False or "timing" in st2:
        bad.append(f"a second Apply finds the frame ready: recomputed={st2.get('recomputed')}, timing {st2.get('timing')}")
    notes.append(f"Apply after a light refresh computes the frame and says so ({t.get('fill_tiles')} tiles, {t.get('fill_ep')})")
    report("fastwin", not bad, "; ".join(notes) if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_server():
    srv = H.load_server()
    bad = []
    f = srv._idle_unload_from_settings
    for data, exp in (({}, 120.0), ({"schemaVersion": 4, "idleUnloadSec": 30}, 120.0), ({"idleUnloadSec": 30}, 120.0),
                      ({"schemaVersion": 4, "idleUnloadSec": 300}, 300.0), ({"schemaVersion": 4, "idleUnloadSec": 0}, 0.0),
                      ({"schemaVersion": 5, "idleUnloadSec": 30}, 30.0), ({"schemaVersion": 5, "idleUnloadSec": 120}, 120.0),
                      ({"schemaVersion": "x", "idleUnloadSec": 30}, 120.0), ({"schemaVersion": 4, "idleUnloadSec": -5}, 0.0)):
        if f(data) != exp:
            bad.append(f"idle unload {data} -> {f(data)} (expected {exp})")
    if E.DEFAULT_IDLE_UNLOAD_SEC != 120.0:
        bad.append("default idle unload is not 120 s")

    rng = np.random.default_rng(4)
    for dt in (np.uint8, np.uint16):
        for pad in (0, 1, 2, 3):
            arr = rng.integers(0, 255, (5, 7, 3)).astype(dt)
            raw = b"x" * pad + arr.tobytes() + b"tail"
            got = srv._packet_array(raw, pad, arr.shape, dt)
            if got is None or not np.array_equal(got, arr):
                bad.append(f"_packet_array {np.dtype(dt).name} offset {pad}")
            if srv._packet_array(raw, pad, (5, 7, 4), dt) is not None and len(raw) - pad < 5 * 7 * 4 * np.dtype(dt).itemsize:
                bad.append("_packet_array accepted a short body")
    # One version number in three places: a mismatch makes start_gpu_server.bat restart the server on every launch
    root = H.APP_DIR
    old_dir = H.BASELINE_FILES_DIR  # manifest.json and setup_launcher.py of the original program
    if E_OLD is None or SRV_OLD is None:
        bad.append("tests/baseline_v321 is missing or broken: the comparisons with v3.2.1 were skipped")

    def text(*parts):
        with open(os.path.join(*parts), encoding="utf-8") as fh:
            return fh.read()

    bat_versions = set(re.findall(r"get\('version'\)=='([^']+)'", text(root, "start_gpu_server.bat")))
    manifest = json.loads(text(root, "uxp-plugin", "manifest.json"))
    js_versions = re.findall(r'const PLUGIN_VERSION = "([^"]+)";', text(root, "uxp-plugin", "main.js"))
    if bat_versions != {srv.APP_VERSION} or manifest["version"] != srv.APP_VERSION or js_versions != [srv.APP_VERSION]:
        bad.append(f"version mismatch: server {srv.APP_VERSION}, start_gpu_server.bat {sorted(bat_versions)}, manifest {manifest['version']}, "
                   f"main.js {js_versions}")
    # ...and the same number wherever the user reads it: window titles of the .bat files, the first lines of the instruction
    shown = {bat: set(re.findall(r"\bv(\d+\.\d+\.\d+)", text(root, bat))) for bat in sorted(os.listdir(root)) if bat.endswith(".bat")}
    wrong = {bat: sorted(v) for bat, v in shown.items() if v - {srv.APP_VERSION}}
    manual = next(f for f in os.listdir(root) if f.endswith(".txt"))
    if wrong or f"(v{srv.APP_VERSION})" not in "".join(text(root, manual).splitlines(True)[:3]) \
            or f"v{srv.APP_VERSION}" not in text(root, "install_windows.bat"):
        bad.append(f"version shown to the user differs from {srv.APP_VERSION}: {wrong or manual}")
    # the AI models are taken from the folder named in folders.ini, never from a fixed place
    import cvpaths
    if srv.MODELS_DIR != cvpaths.resolve_models_dir() or "MODELS_DIR = cvpaths.resolve_models_dir()" not in text(root, "server", "server.py"):
        bad.append("server.py does not take the models folder from folders.ini")

    # The name. Up to 4.7.0 the program was shown as "Чистий Вініл Pro 2", to tell it from the original program
    # next to which it was installed. The owner removed the original and asked for the name without the 2
    # (4.8.0). Only what a person reads was renamed; everything the two programs register stays apart (below).
    # Since 4.18.0 the version stands next to the name wherever the plugin is named for a person - the Plugins menu
    # and the tab of the panel (manifest.json, written by hand with every version), the header of the panel and the
    # title of the big window (main.js builds both from PLUGIN_VERSION). The owner: «у назві плагіна пиши версію бо
    # деколи не розумію чи установ нову чи то стара».
    shown_name = "Чистий Вініл Pro"
    named = f"{shown_name} {srv.APP_VERSION}"
    html = text(root, "uxp-plugin", "index.html")
    main_js = text(root, "uxp-plugin", "main.js")
    name_problems = [where for where, ok in (
        ("manifest name carries the version", manifest["name"] == named),
        ("panel label carries the version", manifest["entrypoints"][0]["label"]["default"] == named),
        ("the version on the panel", '<div class="brand-version" id="brandVersion"></div>' in html
         and 'el("brandVersion").textContent = "версія " + PLUGIN_VERSION;' in main_js),
        ("the version in the title of the window", f'const PLUGIN_NAME = "{shown_name}";' in main_js
         and 'const PLUGIN_TITLE = PLUGIN_NAME + " " + PLUGIN_VERSION;' in main_js and "title: PLUGIN_TITLE," in main_js),
        ("index.html", "Pro 2" not in html and f"<title>{shown_name}</title>" in html),
        ("main.js strings", not re.search(r'["`][^"`\n]*Вініл (Pro )?2[^"`\n]*["`]', main_js)),
        (".bat files", not any("Pro 2" in text(root, bat) for bat in os.listdir(root) if bat.endswith(".bat"))),
        ("the manual", "Pro 2" not in "".join(text(root, manual).splitlines(True)[:3])),
        ("server banner", "Clean Vinyl Pro 2" not in text(root, "server", "server.py")),
    ) if not ok]
    if name_problems:
        bad.append(f"the name (no 2; the version {srv.APP_VERSION} next to it): {name_problems}")
    # The layers: made under the new names; a document that holds a layer of 4.7.0 or older is still recognised
    for want in ('const LAYER_NAME_AI = "Чистий вініл (AI)";', 'const LAYER_NAME_SELECTION = "Чистий вініл (Виділення)";',
                 '"Чистий вініл 2 (AI)", "Чистий вініл 2 (Виділення)"];', "PLUGIN_LAYER_NAMES.includes(l.name)"):
        if want not in main_js:
            bad.append(f"layer names: main.js lacks {want!r}")
    if re.search(r'create(Pixel)?Layer\(\{ name: "', main_js):
        bad.append("layer names: a layer is created under a name written in place (use LAYER_NAME_AI / LAYER_NAME_SELECTION)")
    # The pictures of the big window are larger than its working size (check_sharp). The window places the photo,
    # the brush and the strokes by "preview_w" / "preview_h" of the answer and must never ask a picture for its size.
    if re.search(r"natural(Width|Height)", main_js) or "sessState.pw = res.preview_w;" not in main_js \
            or "sessState.ph = res.preview_h;" not in main_js:
        bad.append("the big window must take its working size from preview_w / preview_h, never from the pictures (naturalWidth)")

    # The icon of the plugin (Photoshop: the list of plugins). Adobe asks for a picture without transparency, in
    # the size the manifest names and twice that, for every theme of the interface.
    for icon in manifest.get("icons", []):
        if "all" not in icon.get("theme", []) or icon.get("species") != ["pluginList"] or sorted(icon.get("scale", [])) != [1, 2]:
            bad.append(f"plugin icon: theme / species / scale of {icon.get('path')}")
        stem, ext = os.path.splitext(icon["path"])
        for scale, names in ((1, (icon["path"], f"{stem}@1x{ext}")), (2, (f"{stem}@2x{ext}",))):
            for name in names:
                pic = cv2.imread(os.path.join(root, "uxp-plugin", name), cv2.IMREAD_UNCHANGED)
                if pic is None:
                    bad.append(f"plugin icon: {name} is missing")
                elif pic.shape[:2] != (icon["height"] * scale, icon["width"] * scale):
                    bad.append(f"plugin icon: {name} is {pic.shape[1]}x{pic.shape[0]}, the manifest says {icon['width'] * scale}x{icon['height'] * scale}")
                elif pic.ndim == 3 and pic.shape[2] == 4 and int(pic[..., 3].min()) < 255:
                    bad.append(f"plugin icon: {name} has transparent pixels")
                elif len({tuple(int(v) for v in pic[y, x][:3]) for y in (0, -1) for x in (0, -1)}) != 1:
                    bad.append(f"plugin icon: the corners of {name} differ (a picture cut out of a rounded square?)")
    if not manifest.get("icons"):
        bad.append("plugin icon: the manifest names none")

    # Clean Vinyl Pro (folder CleanVinylPro2) must be able to run next to the original program: nothing they
    # register may coincide
    port = str(srv.APP_PORT)
    plugin_js = text(root, "uxp-plugin", "main.js")
    launcher = text(root, "server", "setup_launcher.py")
    scheme = manifest["requiredPermissions"]["launchProcess"]["schemes"][0]
    for where, ok in (
        ("manifest network port", all(d.endswith(":" + port) for d in manifest["requiredPermissions"]["network"]["domains"])),
        ("main.js server address", f'"http://127.0.0.1:{port}"' in plugin_js and f"{scheme}://start" in plugin_js),
        ("main.js checks who answers", f'info.app !== "{srv.APP_ID}"' in plugin_js),
        ("start_gpu_server.bat port", f"127.0.0.1:{port}/health" in text(root, "start_gpu_server.bat")),
        ("launcher url scheme", f"Software\\Classes\\{scheme}\"" in launcher),
        ("data folder", srv._resolve_user_data_dir.__code__.co_consts.count("CleanVinylPro2") == 1),
    ):
        if not ok:
            bad.append(f"identity: {where}")
    if not os.path.isfile(os.path.join(old_dir, "manifest.json")) or not os.path.isfile(os.path.join(old_dir, "setup_launcher.py")):
        bad.append("tests/baseline_v321: manifest.json / setup_launcher.py of the original program are missing")
    else:
        old_manifest = json.loads(text(old_dir, "manifest.json"))
        old_launcher = text(old_dir, "setup_launcher.py")
        old_port = old_manifest["requiredPermissions"]["network"]["domains"][0].rsplit(":", 1)[1]
        task = re.search(r'"/TN", "([^"]+)"', launcher).group(1)
        clashes = [name for name, same in (
            ("plugin id", manifest["id"] == old_manifest["id"]),
            ("panel id", manifest["entrypoints"][0]["id"] == old_manifest["entrypoints"][0]["id"]),
            ("port", port == old_port),
            ("url scheme", scheme in old_manifest["requiredPermissions"]["launchProcess"]["schemes"]),
            ("scheduled task", f'"{task}"' in old_launcher),
            ("registry key", f"Software\\Classes\\{scheme}\"" in old_launcher),
            ("data folder", 'os.path.join(appdata, "CleanVinylPro2")' not in launcher),
        ) if same]
        for bat in sorted(f for f in os.listdir(root) if f.endswith(".bat")):
            if old_port in text(root, bat).replace("на " + old_port, ""):
                clashes.append(f"{bat} mentions port {old_port}")
        if clashes:
            bad.append(f"shared with the original program: {clashes}")

    resp = srv._binary_response({"ok": True, "текст": "ї"}, np.arange(6, dtype=np.uint16).reshape(2, 3), None, np.array([7, 8], np.uint8))
    n = struct.unpack_from("<I", resp.body, 0)[0]
    if json.loads(resp.body[4:4 + n].decode("utf-8")) != {"ok": True, "текст": "ї"} or resp.body[4 + n:] != np.arange(6, dtype=np.uint16).tobytes() + b"\x07\x08":
        bad.append("_binary_response layout")
    report("server", not bad, f"settings migration, packet parsing, version {srv.APP_VERSION} everywhere - also next to the name of the plugin (the Plugins menu, "
           f"the panel, the window) -, the name without the 2, an opaque plugin icon, "
           f"nothing registered in common with the original program (port {srv.APP_PORT})"
           if not bad else f"wrong: {bad}")


def _http_quick_round_trip(client, srv, packet, split, bad) -> int:
    """The requests exactly as the plugin sends them after the 'light preview' change. Returns how many were made."""
    w, h = 1800, 2600
    img, sil = H.make_studio_image(w, h, n_dust=60, n_hair=6, seed=77)
    keep = srv.ENGINE
    n = 0
    try:
        srv.ENGINE = H.make_engine(E, sil)
        p = dict(H.STD, speedMode="fast", cycCurve=40, autoFractions=False)
        meta = {"width": w, "height": h, "channels": 3, "bitDepth": 8, "hasSelection": False, "jobId": "s", "params": p}
        r = client.post("/session/start", content=packet(meta, img)); n += 1
        sid = r.json()["session_id"]
        p1 = dict(p, spots=90)
        r = client.post("/session/recompute", json=dict(session_id=sid, params=p1, preserve_edits=True, quick=True)); n += 1
        if r.status_code != 200 or r.json().get("quick") is not True or not r.json().get("comp_jpg_b64"):
            bad.append("/session/recompute with quick=true must refresh only the preview and say quick=true")
        r = client.post("/session/recompute", json=dict(session_id=sid, params=p1, preserve_edits=True, jobId="j")); n += 1
        if r.status_code != 200 or r.json().get("quick") is not False:
            bad.append("/session/recompute without quick must stay a full recompute and say quick=false")
        p2 = dict(p, spots=90, blur=25, cycCurve=70)
        body = dict(session_id=sid, blend=100, makeMask=False, dressSmooth=False, dressStrength=45, jobId="a")
        r_new = client.post("/session/apply", json=dict(body, params=p2)); n += 1
        client.post("/session/recompute", json=dict(session_id=sid, params=p2, preserve_edits=True, jobId="j")); n += 1
        r_ref = client.post("/session/apply", json=body); n += 1
        if r_new.status_code != 200 or r_ref.status_code != 200:
            bad.append(f"/session/apply with settings: status {r_new.status_code}/{r_ref.status_code}")
        else:
            (m_new, px_new), (m_ref, px_ref) = split(r_new.content), split(r_ref.content)
            if px_new != px_ref or len(px_new) != w * h * 4:
                bad.append("/session/apply with settings: the layer differs from 'full recompute, then apply'")
            if m_new["stats"].get("dress_smooth") is not False or m_new != m_ref:
                bad.append("/session/apply with settings: the answer header differs from 'full recompute, then apply'")
        # The exact picture by itself: "background" in /session/recompute, "followBackground" in /session/apply
        # (what a background run does when other requests come in is checked on the engine - see check_exact)
        p3 = dict(p2, spots=70)
        r = client.post("/session/recompute", json=dict(session_id=sid, params=p3, preserve_edits=True, quick=True)); n += 1
        light = r.json()
        r = client.post("/session/recompute", json=dict(session_id=sid, params=p3, preserve_edits=True, background=True, jobId="b")); n += 1
        exact = r.json()
        if r.status_code != 200 or light.get("exact") is not False or exact.get("exact") is not True or exact.get("quick") is not False \
                or exact.get("rev") != light.get("rev", -9) + 1 or not exact.get("comp_jpg_b64") or exact.get("superseded") or exact.get("skipped"):
            bad.append("/session/recompute with background=true must compute the real frame and say exact=true with the next rev")
        prog = client.get("/progress", params={"job_id": "b"}).json(); n += 1
        if prog.get("pct") != 100 or prog.get("done") is not True:
            bad.append(f"/progress of a finished background recompute must be 100 %, done: {prog}")
        r = client.post("/session/mask-edit", json=dict(session_id=sid, op="invert")); n += 1
        edit1 = r.json()
        r = client.post("/session/mask-edit", json=dict(session_id=sid, op="stroke", radius_px=20, erase=False,
                                                        points=[{"x": 0.3, "y": 0.8, "norm": 1}, {"x": 0.4, "y": 0.8, "norm": 1}])); n += 1
        edit2 = r.json()
        if not (exact.get("rev", 0) < edit1.get("rev", 0) < edit2.get("rev", 0)) or edit2.get("exact") is not True:
            bad.append("/session/mask-edit must carry a growing rev and say whether the real frame is behind the pictures")
        r = client.post("/session/dress-preview", json=dict(session_id=sid, dressSmooth=False, dressStrength=45)); n += 1
        if r.json().get("rev") != edit2.get("rev") or r.json().get("exact") is not True:
            bad.append("/session/dress-preview must carry the rev of the pictures as they are (it changes nothing)")
        client.post("/session/recompute", json=dict(session_id=sid, params=p3, preserve_edits=True, quick=True)); n += 1
        client.post("/session/mask-edit", json=dict(session_id=sid, op="invert")); n += 1
        client.post("/session/mask-edit", json=dict(session_id=sid, op="stroke", radius_px=20, erase=False,
                                                    points=[{"x": 0.6, "y": 0.8, "norm": 1}])); n += 1
        r = client.post("/session/recompute", json=dict(session_id=sid, params=p3, preserve_edits=True, background=True, jobId="c")); n += 1
        if r.status_code != 200 or r.json().get("skipped") is not True or r.json().get("exact") is not False or "comp_jpg_b64" in r.json():
            bad.append("/session/recompute with background=true and the user's own mask on screen must answer skipped=true")
        # "a slider was taken": the request reaches the engine with the session it names
        told = []
        plain_stop = srv.ENGINE.stop_background

        def watched_stop(session_id):
            told.append(session_id)
            return plain_stop(session_id)

        srv.ENGINE.stop_background = watched_stop
        r = client.post("/session/stop-background", json=dict(session_id=sid)); n += 1
        r2 = client.post("/session/stop-background", json=dict(session_id="another-window")); n += 1
        srv.ENGINE.stop_background = plain_stop
        if r.status_code != 200 or r.json() != {"ok": True, "stopped": False} or r2.json() != {"ok": True, "stopped": False} \
                or told != [sid, "another-window"]:
            bad.append(f"/session/stop-background must hand the session to the engine and answer stopped=false when nothing runs: {told}")
        asked_to_follow = []
        plain_apply = srv.ENGINE.apply_session

        def watched_apply(*a, **k):  # (what the engine does with it is checked in check_exact)
            asked_to_follow.append(a[7] if len(a) > 7 else k.get("follow_background", False))
            return plain_apply(*a, **k)

        srv.ENGINE.apply_session = watched_apply
        r_follow = client.post("/session/apply", json=dict(body, params=p3, followBackground=True)); n += 1
        r_plain = client.post("/session/apply", json=dict(body, params=p3)); n += 1
        srv.ENGINE.apply_session = plain_apply
        if r_follow.status_code != 200 or r_plain.status_code != 200 or split(r_follow.content)[1] != split(r_plain.content)[1]:
            bad.append("/session/apply with followBackground=true and nothing running must give the layer of a plain Apply")
        if asked_to_follow != [True, False]:
            bad.append(f"/session/apply must hand followBackground to the engine, and only when the panel asked for it: {asked_to_follow}")
        client.post("/session/close", json=dict(session_id=sid))
    finally:
        srv.ENGINE = keep
    return n


def _http_backup_round_trip(client, srv, bad) -> int:
    """
    Backups of the settings: what the plugin sends is written as one file into the backup folder, listed and given
    back unchanged; only files of that folder can be read; files that are not backups are skipped; of the copies
    the program makes by itself before a restore only the newest are kept. Returns the number of requests made.
    """
    import tempfile
    n = 0
    tmp = tempfile.mkdtemp(prefix="cv_backup_")
    folder = os.path.join(tmp, "backup")
    keep_env = os.environ.get("CLEANVINYL_BACKUP_DIR")
    os.environ["CLEANVINYL_BACKUP_DIR"] = folder
    try:
        with open(os.path.join(H.SERVER_DIR, "presets_defaults.json"), "r", encoding="utf-8") as f:
            presets = json.load(f)
        presets.insert(0, {"id": "usr_1", "name": "Мій пресет", "color": "#54d182", "builtin": False, "cfg": {"spots": 50, "smokeOn": True}})
        settings = {"schemaVersion": 5, "activePresetId": "usr_1", "autoPreset": False, "cfg": {"spots": 50}, "presetMoves": ["cyc65"]}

        def get(path):
            nonlocal n
            n += 1
            return client.get(path)

        def post(path, **kw):
            nonlocal n
            n += 1
            return client.post(path, **kw)

        if get("/health").json().get("backup_dir") != folder:
            bad.append("backup: /health must name the backup folder")
        r = get("/backup/list")
        if r.status_code != 200 or r.json() != {"ok": True, "folder": folder, "backups": []} or os.path.exists(folder):
            bad.append(f"backup: an empty list for a folder that does not exist yet (and no folder made by looking): {r.status_code} {r.text[:120]}")
        r1 = post("/backup/save", json={"presets": presets, "settings": settings})
        j1 = r1.json()
        on_disk = {}
        path1 = os.path.join(folder, j1.get("file", "?"))
        if r1.status_code != 200 or not j1.get("ok") or j1.get("path") != path1 or j1.get("folder") != folder or not os.path.isfile(path1) \
                or j1.get("presets") != len(presets) or j1.get("user_presets") != 1 or not re.fullmatch(r"CleanVinylPro2_backup_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.json", j1.get("file", "")):
            bad.append(f"backup: /backup/save answer {r1.status_code} {r1.text[:200]}")
        else:
            with open(path1, "r", encoding="utf-8") as f:
                on_disk = json.load(f)
            if on_disk.get("presets") != presets or on_disk.get("settings") != settings or on_disk.get("version") != srv.APP_VERSION or on_disk.get("kind") != srv.BACKUP_KIND:
                bad.append("backup: the file does not hold what was sent")
        j2 = post("/backup/save", json={"presets": presets, "settings": settings}).json()     # within the same second: another name
        j3 = post("/backup/save", json={"presets": presets[1:], "settings": settings, "label": "before-restore/../x y"}).json()
        names = {j1.get("file"), j2.get("file"), j3.get("file")}
        if len(names) != 3 or not str(j3.get("file", "")).endswith("_before-restorexy.json") or os.sep in str(j3.get("file")) or len(os.listdir(folder)) != 3:
            bad.append(f"backup: three saves must give three plain file names inside the folder: {sorted(map(str, names))}")
        # what is not a backup of this program is skipped; a file the owner renamed is still a backup
        with open(os.path.join(folder, "notes.json"), "w", encoding="utf-8") as f:
            f.write('{"a": 1}')
        with open(os.path.join(folder, "broken.json"), "w", encoding="utf-8") as f:
            f.write("{not json")
        with open(os.path.join(folder, "other program.json"), "w", encoding="utf-8") as f:   # the same shape, made by something else
            json.dump({"kind": "settings-of-another-program", "presets": presets, "settings": settings}, f)
        with open(os.path.join(tmp, "outside.json"), "w", encoding="utf-8") as f:
            json.dump(on_disk, f)
        os.replace(path1, os.path.join(folder, "мій бекап (копія).json"))
        listed = get("/backup/list").json().get("backups", [])
        if sorted(b["file"] for b in listed) != sorted(["мій бекап (копія).json", j2.get("file"), j3.get("file")]):
            bad.append(f"backup: the list must hold the three backups and nothing else: {[b['file'] for b in listed]}")
        elif not all(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", b["saved_at"]) and b["version"] == srv.APP_VERSION for b in listed) \
                or sorted((b["presets"], b["user_presets"], b["label"]) for b in listed) != sorted([(len(presets), 1, ""), (len(presets), 1, ""), (len(presets) - 1, 0, "before-restorexy")]):
            bad.append(f"backup: the list must say when each backup was made and what it holds: {listed}")
        r = post("/backup/read", json={"file": "мій бекап (копія).json"})
        jr = r.json()
        if r.status_code != 200 or jr.get("presets_list") != presets or jr.get("settings") != settings or jr.get("presets") != len(presets):
            bad.append(f"backup: /backup/read must give back exactly what was saved: {r.status_code}")
        for name, want in (("../outside.json", 404), (os.path.join(tmp, "outside.json"), 404), ("nope.json", 404), ("", 404), (None, 404),
                           ("notes.json", 400), ("broken.json", 400), ("other program.json", 400)):
            r = post("/backup/read", json={"file": name})
            if r.status_code != want or r.json().get("ok") is not False or "presets_list" in r.json():
                bad.append(f"backup: /backup/read of {name!r} answered {r.status_code}, expected {want}")
        for body, want in (({"presets": [], "settings": {}}, 400), ({"presets": [{"id": "a"}], "settings": {}}, 400), ({"presets": presets}, 400), ([1, 2], 400)):
            r = post("/backup/save", json=body)
            if r.status_code != want or r.json().get("ok") is not False:
                bad.append(f"backup: /backup/save of a broken request answered {r.status_code}")
        if post("/backup/save", content=b"{not json").status_code != 400 or len(os.listdir(folder)) != 6:
            bad.append("backup: a broken request must write nothing")
        # copies made before a restore: the newest few stay, the owner's backups are never removed
        for _ in range(srv.BACKUP_AUTO_KEEP + 3):
            post("/backup/save", json={"presets": presets, "settings": settings, "label": "before-restore"})
        left = os.listdir(folder)
        if sum(x.endswith("_before-restore.json") for x in left) != srv.BACKUP_AUTO_KEEP or not {"мій бекап (копія).json", j2.get("file"), j3.get("file")} <= set(left):
            bad.append(f"backup: {srv.BACKUP_AUTO_KEEP} automatic copies must stay and every other backup: {sorted(left)}")
        r = post("/backup/open-folder")
        if r.status_code != 200 or r.json().get("folder") != folder or r.json().get("opened") is not (sys.platform == "win32"):
            bad.append(f"backup: /backup/open-folder {r.status_code} {r.text[:120]}")
        # the folder cannot be written: the answer says so instead of a crash
        blocked = os.path.join(tmp, "a file, not a folder")
        with open(blocked, "w", encoding="utf-8") as f:
            f.write("x")
        os.environ["CLEANVINYL_BACKUP_DIR"] = os.path.join(blocked, "backup")
        r = post("/backup/save", json={"presets": presets, "settings": settings})
        if r.status_code != 500 or r.json().get("ok") is not False or not r.json().get("error"):
            bad.append(f"backup: a folder that cannot be made must give an error with a reason: {r.status_code} {r.text[:120]}")
        if get("/backup/list").json().get("backups") != []:
            bad.append("backup: a folder that cannot be read lists nothing")
    finally:
        if keep_env is None:
            os.environ.pop("CLEANVINYL_BACKUP_DIR", None)
        else:
            os.environ["CLEANVINYL_BACKUP_DIR"] = keep_env
        shutil.rmtree(tmp, ignore_errors=True)
    return n


def check_http():
    if SRV_OLD is None:
        report("http", True, "SKIPPED - v3.2.1 is not available (tests/baseline_v321 is missing)")
        return
    try:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from fastapi.testclient import TestClient
    except Exception as exc:
        report("http", True, f"SKIPPED - FastAPI test client is not available ({exc}); install it with: pip install httpx")
        return
    srv = H.load_server()

    def packet(meta, *arrays):
        mb = json.dumps(meta).encode("utf-8")
        return struct.pack("<I", len(mb)) + mb + b"".join(np.ascontiguousarray(a).tobytes() for a in arrays)

    def split(body):
        n = struct.unpack_from("<I", body, 0)[0]
        meta = json.loads(body[4:4 + n].decode("utf-8"))
        # ("recomputed" is new: Apply says whether it had to compute the real frame itself; "smoke" is new: what
        #  was seen of smoke in the frame; "cloth_specks" is new: how many specks the clothing stage closed - none
        #  here, that stage is off in the legacy regime, and the number must say so)
        meta["stats"] = {k: v for k, v in meta.get("stats", {}).items()
                         if k not in ("elapsed_ms", "reused_stages", "recomputed", "smoke", "timing") and not (k == "cloth_specks" and v == 0)}
        return meta, body[4 + n:]

    def norm(d):
        # ("quick" is new: a recompute says whether it only refreshed the preview; "scene", "smoke", "mask_share" and
        #  "layer_share" are new: the answer describes the frame, what was seen of smoke, and how much of the frame
        #  was found and repaired / is covered by the layer; "history" is new: how many mask edits can be taken
        #  back and made again; "rev" and "exact" are new: the number of the pictures in order, and whether the
        #  real frame is behind them - see check_exact; "things" is new: what "remove the stands" found of the
        #  things of the scene, nothing without that tick - see check_click)
        d = {k: v for k, v in d.items()
             if k not in ("session_id", "mask_png_b64", "quick", "scene", "smoke", "mask_share", "layer_share", "history", "rev", "exact", "things")}
        if "stats" in d:
            d["stats"] = {k: v for k, v in d["stats"].items()
                          if k not in ("elapsed_ms", "reused_stages", "smoke", "timing") and not (k == "cloth_specks" and v == 0)}
        return d

    bad = []
    n = 0
    cases = [(1203, 901, True, False, 1), (901, 1203, False, True, 2)] + ([(1400, 1000, False, False, 0), (1000, 1400, True, True, 0)] if FULL else [])
    real_out = sys.stdout
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
    real_err, sys.stderr = sys.stderr, sys.stdout  # the "session expired" case prints a traceback on purpose
    try:
        for (w, h, bit16, rgba, pad) in cases:
            img, sil = H.make_studio_image(w, h, n_dust=60, n_hair=6, seed=w + h, bit16=bit16, rgba=rgba)
            SRV_OLD.ENGINE, SRV_OLD.ENGINE_ERROR = H.make_engine(E_OLD, sil), None
            srv.ENGINE, srv.ENGINE_ERROR = H.make_engine(E, sil), None
            bd = 16 if bit16 else 8
            sel = np.zeros((h, w), np.uint16 if bit16 else np.uint8)
            sel[h // 2:, : w // 2] = 32768 if bit16 else 255
            heal = np.zeros((h // 2, w // 2), np.uint8)
            heal[h // 3:h // 3 + 20, w // 5:w // 5 + 40] = 255
            prot = (np.clip(cv2.resize(sil, (w, h)), 0, 1) * 255).astype(np.uint8)
            with TestClient(SRV_OLD.app) as co, TestClient(srv.app, base_url=SRV_URL) as cn:
                def both(path, **kw):
                    return co.post(path, **kw), cn.post(path, **kw)

                def binary_same(name, ro, rn):
                    nonlocal n
                    n += 1
                    if not (ro.status_code == rn.status_code == 200 and split(ro.content) == split(rn.content)):
                        bad.append(f"{w}x{h} {name}")

                for mode in ("quality",):
                    meta = {"width": w, "height": h, "channels": img.shape[2], "bitDepth": bd,
                            "params": _legacy(H.STD), "jobId": "j", "note": "x" * pad}
                    binary_same(f"/process {mode}", *both("/process", content=packet(meta, img)))
                    binary_same(f"/process {mode} selection", *both("/process", content=packet(dict(meta, hasSelection=True, selectionBitDepth=bd), img, sel)))
                    binary_same(f"/process {mode} custom masks", *both("/process", content=packet(
                        dict(meta, hasCustomProtect=True, hasCustomHeal=True, healMaskWidth=w // 2, healMaskHeight=h // 2), img, prot, heal)))
                    # (a selection that did not arrive: v3.2.1 cleaned the whole frame instead; since 4.21.0 nothing
                    #  is done and the plugin is told - see check_guard)
                    ro, rn = both("/process", content=packet(dict(meta, hasSelection=True), img))
                    n += 1
                    if ro.status_code != 200 or rn.status_code != 400 or rn.json().get("ok") is not False:
                        bad.append(f"{w}x{h} /process {mode} selection missing: {ro.status_code} / {rn.status_code}")
                # (the green "action" preview now shows the thorough search in both speed modes - see check_speed)
                binary_same("/preview-mask protection", *both("/preview-mask", content=packet(dict(meta, maskType="protection"), img)))
                rn = cn.post("/preview-mask", content=packet(dict(meta, maskType="action"), img))
                n += 1
                if rn.status_code != 200 or len(split(rn.content)[1]) != w * h:
                    bad.append(f"{w}x{h} /preview-mask action")
                ro, rn = both("/process", content=packet(meta, img)[:-1000])
                n += 1
                if not (ro.status_code == rn.status_code == 400 and ro.json() == rn.json()):
                    bad.append(f"{w}x{h} truncated body")

                for mode in ("quality",):
                    p = _legacy(dict(H.STD, autoFractions=True))
                    meta = {"width": w, "height": h, "channels": img.shape[2], "bitDepth": bd, "params": p, "note": "x" * pad}
                    ro, rn = both("/session/start", content=packet(meta, img))
                    n += 1
                    if not (ro.status_code == rn.status_code == 200 and norm(ro.json()) == norm(rn.json())):
                        bad.append(f"{w}x{h} /session/start {mode}")
                        continue
                    so, sn = ro.json()["session_id"], rn.json()["session_id"]
                    # (the window is compared in its legacy regime: no stage that works on the whole backdrop - see
                    #  _legacy_window; "Сліди взуття та розводи" and the blur used to be among these steps)
                    steps = [
                        ("recompute", dict(params=dict(p, spots=85), preserve_edits=True)),
                        ("mask-edit", dict(op="stroke", points=[{"x": 0.2, "y": 0.8, "norm": 1}, {"x": 0.4, "y": 0.7, "norm": 1}], radius_px=20, erase=False)),
                        ("mask-edit", dict(op="stroke", points=[{"x": 0.6, "y": 0.6, "norm": 1}], radius_px=30, erase=True, dressSmooth=False, dressStrength=60)),
                        ("recompute", dict(params=dict(p, spots=85, grain=60, edge=80), preserve_edits=True)),
                        ("dress-preview", dict(dressSmooth=False, dressStrength=70)),
                        ("mask-edit", dict(op="invert")),
                        ("recompute", dict(params=dict(p, spots=50, autoFractions=False, fracMed=False), preserve_edits=False)),
                        ("mask-edit", dict(op="stroke", points=[{"x": 0.3, "y": 0.85, "norm": 1}], radius_px=40, erase=False)),
                    ]
                    for i, (ep, payload) in enumerate(steps):
                        ro = co.post(f"/session/{ep}", json=dict(payload, session_id=so))
                        rn = cn.post(f"/session/{ep}", json=dict(payload, session_id=sn))
                        n += 1
                        if not (ro.status_code == rn.status_code == 200 and norm(ro.json()) == norm(rn.json())):
                            bad.append(f"{w}x{h} /session/{ep} #{i} {mode}")
                    for mk, ds in ((False, False), (True, False)):
                        payload = dict(blend=80, makeMask=mk, dressSmooth=ds, dressStrength=55)
                        with H.fixed_fast_inpaint(SRV_OLD.ENGINE):
                            ro = co.post("/session/apply", json=dict(payload, session_id=so))
                        rn = cn.post("/session/apply", json=dict(payload, session_id=sn))
                        binary_same(f"/session/apply {mode} mask={mk}", ro, rn)
                    ro = co.post("/session/recompute", json=dict(session_id="nope", params=p))
                    rn = cn.post("/session/recompute", json=dict(session_id="nope", params=p))
                    n += 1
                    if not (ro.status_code == rn.status_code == 500 and ro.json() == rn.json()):
                        bad.append(f"{w}x{h} expired session answer")
                    co.post("/session/close", json=dict(session_id=so))
                    cn.post("/session/close", json=dict(session_id=sn))

                # ---- what v3.2.1 does not have ----
                n += 1
                hl = cn.get("/health").json()
                if hl.get("app") != srv.APP_ID or hl.get("version") != srv.APP_VERSION or hl.get("models_dir") != srv.MODELS_DIR:
                    bad.append("/health does not name this program and its models folder")
                # /health tells the panel what the processor had to compute although a GPU is there (4.10.0)
                if hl.get("cpu_fallback") != {}:
                    bad.append(f"/health: cpu_fallback must be empty without trouble, it is {hl.get('cpu_fallback')!r}")
                srv.ENGINE.cpu_fallback["lama"] = "CUDA out of memory"
                if cn.get("/health").json().get("cpu_fallback") != {"lama": "CUDA out of memory"}:
                    bad.append("/health does not pass on what the processor had to compute")
                srv.ENGINE.cpu_fallback.clear()
                # clothing + cyclorama through the whole interactive round trip
                p2 = dict(H.STD, speedMode="fast", cycCurve=60, dressSmooth=True, dressStrength=60)
                r = cn.post("/session/start", content=packet({"width": w, "height": h, "channels": img.shape[2], "bitDepth": bd, "params": p2}, img))
                n += 1
                if r.status_code != 200:
                    bad.append(f"{w}x{h} /session/start with clothing + cyclorama")
                else:
                    sid = r.json()["session_id"]
                    for ep, payload in (("recompute", dict(params=dict(p2, cycCurve=100), preserve_edits=True)),
                                        ("dress-preview", dict(dressSmooth=True, dressStrength=90))):
                        n += 1
                        if cn.post(f"/session/{ep}", json=dict(payload, session_id=sid)).status_code != 200:
                            bad.append(f"{w}x{h} /session/{ep} (new features)")
                    r = cn.post("/session/apply", json=dict(session_id=sid, blend=100, makeMask=False, dressSmooth=True, dressStrength=60))
                    n += 1
                    if r.status_code != 200 or len(split(r.content)[1]) != w * h * 4 * (2 if bit16 else 1):
                        bad.append(f"{w}x{h} /session/apply (new features)")
                    cn.post("/session/close", json=dict(session_id=sid))
                # light preview: "quick" in /session/recompute, the current settings inside /session/apply
                if (w, h) == cases[0][:2]:
                    n += _http_quick_round_trip(cn, srv, packet, split, bad)
                    n += _http_backup_round_trip(cn, srv, bad)
                # format 5:7
                r = cn.post("/extend-canvas", content=packet({"width": w, "height": h, "channels": img.shape[2], "bitDepth": bd,
                                                              "params": {"ratioShort": 5, "ratioLong": 7}, "jobId": "f"}, img))
                n += 1
                plan = ENG._extension_plan(w, h)
                if r.status_code != 200:
                    bad.append(f"{w}x{h} /extend-canvas status {r.status_code}")
                elif (plan["new_w"], plan["new_h"]) == (w, h):
                    # this test frame already is 5:7: nothing to add, the answer is plain JSON
                    if r.json().get("unchanged") is not True:
                        bad.append(f"{w}x{h} /extend-canvas on a frame that already is 5:7 (first request)")
                else:
                    m5, body = split(r.content)
                    if (m5["width"], m5["height"], m5["left"], m5["top"]) != (plan["new_w"], plan["new_h"], plan["left"], plan["top"]) \
                            or len(body) != plan["new_w"] * plan["new_h"] * 4 * (2 if bit16 else 1):
                        bad.append(f"{w}x{h} /extend-canvas answer")
                    ext = np.frombuffer(body, np.uint16 if bit16 else np.uint8).reshape(plan["new_h"], plan["new_w"], 4)
                    again = cn.post("/extend-canvas", content=packet({"width": plan["new_w"], "height": plan["new_h"], "channels": 4, "bitDepth": bd,
                                                                      "params": {}}, ext))
                    n += 1
                    if again.status_code != 200 or again.json().get("unchanged") is not True:
                        bad.append(f"{w}x{h} /extend-canvas on a frame that already is 5:7")
    finally:
        sys.stdout.close()
        sys.stdout, sys.stderr = real_out, real_err
    report("http", not bad, f"{n} HTTP requests: legacy regime answered identically to the v3.2.1 server, new endpoints answer correctly" if not bad else f"DIFFERENT: {bad}")


# ----------------------------------------------------------------------------------------------------------------------
# A dark backdrop: dust against the noise of the place, the pictures of the big window
# ----------------------------------------------------------------------------------------------------------------------
def _low_key_frame(w, h, kind="floor", seed=3, dust=24):
    """
    A frame whose noise grows with the light, as the noise of a camera does (white, the same in the three channels,
    plus a little colour noise): about 1.2 levels where the backdrop is nearly black, 2.6 where it is lit.
      "floor"  a dark wall over a lit floor, the left part of the floor darker - a low-key shot. Most of the frame is
               dark, so the noise of the frame as a whole is the noise of the dark part;
      "even"   the same light everywhere (the brightness of the lit floor);
      "vignette" a light backdrop that gets a quarter darker towards the corners - an ordinary studio frame.
    `dust`: real specks (30-45 levels darker or lighter, 4-10 px across) drawn where the frame is lit.
    The frame is big on purpose: the two passes of the dust search work at different scales, and only on a frame of
    about this size do they see what they see on a real 20-megapixel photo.
    Returns (frame, silhouette 1024, how lit every pixel is 0..1, person (bool), centres of the specks).
    """
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    if kind == "floor":
        light = 1.0 / (1.0 + np.exp(-(yy - 0.58) * 9.0)) * (0.55 + 0.45 * xx)
    elif kind == "even":
        light = np.ones((h, w), np.float32)
    else:
        light = 1.0 - 0.25 * (((xx - 0.5) * 2) ** 2 + ((yy - 0.5) * 2) ** 2) / 2.0
    light = np.broadcast_to(light, (h, w)).astype(np.float32)
    lum = 16.0 + 105.0 * light
    sigma = 0.4 + 0.2 * np.sqrt(lum)
    img = lum[..., None] * np.float32([1.02, 1.0, 0.97])
    img = img + (rng.standard_normal((h, w, 1)).astype(np.float32) + 0.25 * rng.standard_normal((h, w, 3)).astype(np.float32)) * sigma[..., None]
    _, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    person = cv2.resize(sil, (w, h)) > 0.5
    centres, tries = [], 0
    while len(centres) < dust and tries < 5000:
        tries += 1
        cx, cy = int(rng.integers(60, w - 60)), int(rng.integers(int(h * 0.70), h - 60))
        if light[cy, cx] < 0.6 or person[cy - 40:cy + 40, cx - 40:cx + 40].any() or any((cx - a) ** 2 + (cy - b) ** 2 < 90 ** 2 for a, b in centres):
            continue
        spot = np.zeros((h, w), np.float32)
        cv2.circle(spot, (cx, cy), int(rng.choice([2, 3, 3, 4, 5])) * max(1, w // 1500), 1.0, -1, lineType=cv2.LINE_AA)
        img -= float(rng.integers(30, 46)) * (1 if rng.random() < 0.7 else -1) * spot[..., None]
        centres.append((cx, cy))
    img = np.clip(img, 0, 255)
    img[person] = (70, 62, 58)
    return img.astype(np.uint8), sil, light, person, centres


def check_dark():
    bad, notes = [], []
    w, h = 2800, 4200
    base = dict(H.STD, spots=80, scuffs=0, blur=0, cycCurve=0, seamOn=False, smokeOn=False, speedMode="fast")

    # 1. a dark wall over a lit floor: plain noise of the lit part is not dust
    img, sil, light, person, centres = _low_key_frame(w, h, "floor")
    away = ~(cv2.dilate(person.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0)
    near = np.zeros((h, w), np.uint8)
    for cx, cy in centres:
        cv2.circle(near, (cx, cy), 40, 1, -1)
    lit = (light > 0.6) & away & (near == 0)       # the lit floor without the drawn dust and the person
    got = {}
    for local in (False, True):
        oc = {}
        _quiet(H.make_engine(E, sil).process, img, 8, dict(base, grainLocal=local), out_cache=oc)
        heal = oc["heal_mask_full"] > 0
        got[local] = (float(heal[lit].mean()), sum(bool(heal[cy, cx]) for cx, cy in centres), heal)
    oc = {}
    _quiet(H.make_engine(E, sil).process, img, 8, dict(base), out_cache=oc)
    if not np.array_equal(oc["heal_mask_full"] > 0, got[True][2]):
        bad.append("judging dust against the local noise must be the default (no 'grainLocal' in the request)")
    was, now = got[False][0], got[True][0]
    if was < 0.30:
        bad.append(f"the test frame is not what it should be: judged against the noise of the frame only {was * 100:.1f}% of the lit floor is 'dust'")
    if now > 0.02 or now > was / 20.0:
        bad.append(f"lit floor of a dark frame: {now * 100:.1f}% of it is marked as dust (it was {was * 100:.0f}% with the noise of the whole frame)")
    if got[True][1] < len(centres) - 1:
        bad.append(f"real dust in the lit floor: only {got[True][1]} of {len(centres)} specks found")
    dark_part = (light < 0.05) & away
    if not np.array_equal(got[False][2][dark_part], got[True][2][dark_part]):
        bad.append("the dark part of the frame must be searched exactly as before")
    notes.append(f"lit floor of a dark frame: {was * 100:.0f}% -> {now * 100:.2f}% of it taken for dust, {got[True][1]} of {len(centres)} real specks found")

    # 2. where the light is even nothing changes: the search gives the very same mask as before
    for kind in ("even", "vignette"):
        img_e, sil_e, _, _, cen_e = _low_key_frame(w, h, kind, seed=5)
        eng = H.make_engine(E, sil_e)
        fg, core = eng._clean_fg_mask(_quiet(eng._predict_fg_raw, img_e), w, h, 70.0)
        st, _, sk, shd = eng._compute_protection_maps_small(img_e, fg, core, 80.0, False, True)
        a, _ = eng._detect_spots_mask(img_e, fg, st, sk, shd, 80.0, fast_mode=False, local_grain=False)
        b, _ = eng._detect_spots_mask(img_e, fg, st, sk, shd, 80.0, fast_mode=False, local_grain=True)
        if not np.array_equal(a, b):
            bad.append(f"evenly lit frame ('{kind}'): the dust mask differs on {int((a != b).sum())} px from the search of before")
        if sum(bool(b[cy, cx]) for cx, cy in cen_e) < len(cen_e) - 1:
            bad.append(f"evenly lit frame ('{kind}'): real dust is not found")
    notes.append("evenly lit frames: the same mask as before")

    # 2b. the rule itself, on drawn noise maps: 45 x 30 cells of known noise, the noise of the frame as a whole is 1
    def gain_of(cells):
        hp = np.abs(np.random.default_rng(11).standard_normal((600, 900)).astype(np.float32)) * np.kron(cells, np.ones((20, 20), np.float32))
        return ENG._local_grain_gain(hp, np.ones((600, 900), bool), 1.0)

    plain = np.ones((30, 45), np.float32)
    # an ordinary frame, a tenth of it noticeably noisier than the rest (his light-grey sample is like that)
    cells = plain.copy()
    cells[10:20, 5:19] = 1.15
    if gain_of(cells) is not None:
        bad.append("an ordinary frame with a part 15% noisier than the rest must be searched exactly as before")
    # an evenly lit frame with one small patch far noisier: only that patch is judged more strictly, and only partly
    cells = plain.copy()
    cells[12:18, 20:26] = 1.42
    g = gain_of(cells)
    if g is None or g.shape != (30, 45) or not 1.05 < float(g[14:16, 22:24].mean()) < 1.30 or float(g[:8].max()) != 1.0 or float(g[:, :14].max()) != 1.0:
        bad.append(f"a small noisier patch on an evenly lit frame: gain {None if g is None else (round(float(g[14:16, 22:24].mean()), 2), float(g[:8].max()))}"
                   ", expected about 1.17 in the patch and exactly 1 elsewhere")
    # a low-key frame, the lit two fifths twice as noisy as the dark majority: the lit part is judged by its own noise
    cells = plain.copy()
    cells[18:] = 1.9
    g = gain_of(cells)
    if g is None or not 1.75 < float(g[22:].mean()) < 2.05 or float(g[:14].max()) > 1.15 or float(g.min()) < 1.0:
        bad.append(f"a low-key frame: gain {None if g is None else (round(float(g[22:].mean()), 2), round(float(g[:14].max()), 2))}, expected about 1.9 in the lit part and 1 in the dark one")

    # 3. the pictures of the big window: a dark frame keeps its fine noise (JPEG 100), a light one stays at 90
    import base64

    def opened(frame, matte, **over):
        eng = H.make_engine(E, matte)
        r = _quiet(eng.start_session, frame, 8, dict(base, **over))
        return eng, r

    def fine_kept(eng, r, key="orig_jpg_b64"):
        """
        How much of the pixel-to-pixel noise of the dark wall is left in the picture the window gets. Measured
        against what the picture is made of: the photo at the size of the picture - and, for the cleaned photo of a
        picture larger than the working size, the working-size photo enlarged like the layer is (check_sharp).
        """
        s = eng._active_session
        pic = cv2.imdecode(np.frombuffer(base64.b64decode(r[key]), np.uint8), cv2.IMREAD_GRAYSCALE).astype(np.float32)
        made_of = s["orig_small_bgr"]
        if pic.shape != made_of.shape[:2]:
            made_of = (s["orig_disp_bgr"] if key == "orig_jpg_b64" else
                       cv2.resize(made_of, (pic.shape[1], pic.shape[0]), interpolation=cv2.INTER_CUBIC))
        src = cv2.cvtColor(made_of, cv2.COLOR_BGR2GRAY).astype(np.float32)
        ph, pw = src.shape
        wall = (slice(int(ph * 0.05), int(ph * 0.45)), slice(int(pw * 0.05), int(pw * 0.30)))
        return float(np.abs(np.diff(pic[wall], axis=1)).mean() / max(1e-6, np.abs(np.diff(src[wall], axis=1)).mean()))

    small, sil_s, _, _, _ = _low_key_frame(1500, 2000, "floor", seed=4, dust=6)
    light_frame, sil_l = H.make_studio_image(1500, 2000, n_dust=40, n_hair=3, seed=5)
    e_dark, r_dark = opened(small, sil_s)
    e_90, r_90 = opened(small, sil_s, previewQuality=90)
    e_light, r_light = opened(light_frame, sil_l)
    q = lambda e: e._active_session.get("preview_q")  # noqa: E731
    if q(e_dark) != ENG.PREVIEW_JPEG_QUALITY_DARK or q(e_light) != ENG.PREVIEW_JPEG_QUALITY or q(e_90) != 90:
        bad.append(f"preview quality: dark frame {q(e_dark)}, light frame {q(e_light)}, dark frame with 'previewQuality' 90 -> {q(e_90)}")
    k100, k90 = fine_kept(e_dark, r_dark), fine_kept(e_90, r_90)
    if k100 < 0.85 or k90 > 0.6:
        bad.append(f"dark frame: the picture keeps {k100 * 100:.0f}% of the fine noise (must keep it), at quality 90 {k90 * 100:.0f}% (the test expects a visible loss there)")
    if fine_kept(e_dark, r_dark, "comp_jpg_b64") < 0.6:
        bad.append("dark frame: the picture of the cleaned photo lost its fine noise")
    sid = r_dark["session_id"]
    r_re = _quiet(e_dark.recompute_session, sid, dict(base, spots=60), True, None, True)
    r_ed = _quiet(e_dark.edit_session_mask, sid, "stroke", [{"x": 0.2, "y": 0.2, "norm": 1}], 20, True, False, 45.0)
    if min(fine_kept(e_dark, r_re, "comp_jpg_b64"), fine_kept(e_dark, r_ed, "comp_jpg_b64")) < 0.6 or q(e_dark) != ENG.PREVIEW_JPEG_QUALITY_DARK:
        bad.append("dark frame: a refresh or a brush stroke brought the coarse picture back")
    for asked, want in ((70, 70), (5, 50), (300, 100), ("abc", ENG.PREVIEW_JPEG_QUALITY_DARK), (None, ENG.PREVIEW_JPEG_QUALITY_DARK)):
        e_x, _ = opened(small, sil_s, previewQuality=asked)
        if q(e_x) != want:
            bad.append(f"'previewQuality' {asked!r} -> {q(e_x)}, expected {want}")
    notes.append(f"window pictures of a dark frame keep {k100 * 100:.0f}% of the fine noise (at JPEG 90: {k90 * 100:.0f}%), a light frame stays at JPEG 90")
    report("dark", not bad, "; ".join(notes) if not bad else "wrong:\n  " + "\n  ".join(bad))


# ----------------------------------------------------------------------------------------------------------------------
# What is studio gear, and a dirty spot inside a cast shadow
# ----------------------------------------------------------------------------------------------------------------------
def _gear_frame(w=1500, h=2000, seed=6):
    """
    A light floor with real studio gear and with two things that only have long strong edges:
      shadow   a hard-edged cast shadow on the floor (light on one side, shadow on the other - nothing stands there);
      scratch  a thin faint scratch (an eighth of the light is missing in it);
      specks   dust right next to the shadow edge and around the scratch;
      pole     a light stand inside the frame: a thin dark pole with two legs;
      cable    a thin dark cable on the floor;
      panel    a reflector that comes in over the right border: a broad light panel - a one-sided edge without a
               body, like the shadow, but at the border of the frame.
    Returns (frame, silhouette 1024, dict: every item as a float map 0..1, 'shadow_edge', 'panel_edge', 'person',
    'specks': centres of the specks near the shadow edge / the scratch).
    """
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    lum = 150.0 * (1.0 - 0.22 * ((xx - 0.5) * 2) ** 2 - 0.15 * ((yy - 0.45) * 2) ** 2) + 25.0 * yy
    lum = np.broadcast_to(lum, (h, w)).astype(np.float32).copy()
    pts = lambda coords: np.array([[int(x * w), int(y * h)] for x, y in coords], np.int32)  # noqa: E731

    def drawn(fn, blur=1.2):
        m = np.zeros((h, w), np.float32)
        fn(m)
        return cv2.GaussianBlur(m, (0, 0), blur)

    shadow = drawn(lambda m: cv2.fillPoly(m, [pts([(0.07, 0.82), (0.33, 0.79), (0.38, 0.90), (0.10, 0.94)])], 1.0), 1.5)
    scratch = drawn(lambda m: cv2.polylines(m, [pts([(0.66, 0.875), (0.74, 0.915), (0.83, 0.940), (0.88, 0.972)])], False, 1.0, 3, cv2.LINE_AA), 0.8)

    def stand(m):
        for (xa, ya), (xb, yb), thick in (((0.82, 0.30), (0.82, 0.74), 12), ((0.82, 0.70), (0.76, 0.78), 9), ((0.82, 0.70), (0.88, 0.78), 9)):
            cv2.line(m, (int(xa * w), int(ya * h)), (int(xb * w), int(yb * h)), 1.0, thick, cv2.LINE_AA)

    pole = drawn(stand)
    cable = drawn(lambda m: cv2.polylines(m, [pts([(0.06, 0.665), (0.13, 0.700), (0.22, 0.705), (0.30, 0.760)])], False, 1.0, 4, cv2.LINE_AA), 0.8)
    panel = drawn(lambda m: cv2.fillPoly(m, [pts([(0.90, 0.10), (1.01, 0.09), (1.01, 0.43), (0.915, 0.42)])], 1.0))
    lum = lum * (1.0 - 0.40 * shadow) * (1.0 - 0.125 * scratch)
    lum = lum * (1.0 - panel) + 222.0 * panel
    lum = lum * (1.0 - pole) + 32.0 * pole
    lum = lum * (1.0 - cable) + 34.0 * cable
    grown = lambda m, k: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0  # noqa: E731
    edge = cv2.Canny((shadow > 0.5).astype(np.uint8) * 255, 50, 150) > 0
    specks = {"edge": [], "scratch": []}
    for key, zone, n in (("edge", grown(edge, 61) & ~grown(edge, 25), 14), ("scratch", grown(scratch > 0.3, 91) & ~grown(scratch > 0.05, 31), 8)):
        ys, xs = np.nonzero(zone)
        tries = 0
        while len(specks[key]) < n and tries < 4000:
            tries += 1
            i = int(rng.integers(0, ys.size))
            cx, cy = int(xs[i]), int(ys[i])
            if any((cx - a) ** 2 + (cy - b) ** 2 < 70 ** 2 for a, b in specks["edge"] + specks["scratch"]) or not (20 < cx < w - 20 and 20 < cy < h - 20):
                continue
            spot = np.zeros((h, w), np.float32)
            cv2.circle(spot, (cx, cy), 3, 1.0, -1, lineType=cv2.LINE_AA)
            lum -= 38.0 * spot
            specks[key].append((cx, cy))
    img = np.clip(lum[..., None] * np.float32([1.02, 1.0, 0.97]) + rng.standard_normal((h, w, 3)).astype(np.float32) * 1.8, 0, 255)
    _, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    person = cv2.resize(sil, (w, h)) > 0.5
    img[person] = (40, 40, 46)
    return img.astype(np.uint8), sil, dict(shadow=shadow, scratch=scratch, pole=pole, cable=cable, panel=panel, person=person, specks=specks,
                                           shadow_edge=grown(edge, 5), panel_edge=cv2.Canny((panel > 0.5).astype(np.uint8) * 255, 50, 150) > 0)


def check_gear():
    """
    Studio gear is left untouched by every stage, so whatever is taken for gear keeps its dirt. Until 4.5.0 every
    long strong edge was gear - the hard edge of a cast shadow and a scratch on the floor included (the owner's grey
    frame: dust and a scratch left inside untouched rectangles). Gear is now told by its body.
    """
    bad, notes = [], []
    w, h = 1500, 2000
    img, sil, g = _gear_frame(w, h)
    gray = lambda im: im.astype(np.float32).mean(axis=2)  # noqa: E731
    grown = lambda m, k: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0  # noqa: E731
    zones = {"shadow edge": g["shadow_edge"], "scratch": g["scratch"] > 0.5, "stand": g["pole"] > 0.5, "cable": g["cable"] > 0.5,
             "reflector at the border": g["panel_edge"]}
    # 1. the map of what is kept as gear
    eng = H.make_engine(E, sil)
    fg, core = eng._clean_fg_mask(_quiet(eng._predict_fg_raw, img), w, h, 70.0)
    kept, smoke = {}, {}
    for body in (True, False):
        smoke[body] = {}
        st, _, _, _ = eng._compute_protection_maps_small(img, fg, core, 80.0, True, True, smoke_auto=True, info=smoke[body], gear_body=body)
        st_full = cv2.resize(st, (w, h), interpolation=cv2.INTER_LINEAR) > 75
        kept[body] = {k: float(st_full[m].mean()) for k, m in zones.items()}
    for k in ("shadow edge", "scratch"):
        if kept[False][k] < 0.9:
            bad.append(f"the test frame is not what it should be: by the old rule the {k} is kept as gear on {kept[False][k] * 100:.0f}% of its length only")
        if kept[True][k] > 0.05:
            bad.append(f"the {k} is still kept as studio gear ({kept[True][k] * 100:.0f}% of it)")
    for k in ("stand", "cable", "reflector at the border"):
        if kept[True][k] < 0.9:
            bad.append(f"the {k} is not kept as studio gear any more ({kept[True][k] * 100:.0f}% of it)")
    # an edge that is not gear is not smoke either (its outline read as wisps and "smoke" was found in the frame)
    if smoke[True].get("found") or smoke[True].get("share", 1.0) > 0.01:
        bad.append(f"a hard shadow edge that is no gear any more was taken for smoke: {smoke[True]}")
    # 2. the result: dust at the shadow edge and the scratch are repaired, the shadow and the gear stay
    scr = g["scratch"] > 0.5
    beside = grown(scr, 25) & ~grown(scr, 13)
    inside = cv2.erode((g["shadow"] > 0.98).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
    around = grown(g["shadow"] > 0.02, 121) & ~grown(g["shadow"] > 0.02, 41) & ~g["person"]
    thin_gear = (g["pole"] > 0.02) | (g["cable"] > 0.02)
    base = dict(H.STD, scuffs=0, blur=0, cycCurve=0, seamOn=False, smokeAuto=True)
    o = gray(img)

    def cleaned(mode, **over):
        oc = {}
        out, stats = _quiet(H.make_engine(E, sil).process, img, 8, dict(base, speedMode=mode, **over), out_cache=oc)
        heal = oc["heal_mask_full"] > 0
        c = gray(_comp(img, out))
        return dict(heal=heal, stats=stats, c=c, found={k: sum(bool(heal[cy, cx]) for cx, cy in v) for k, v in g["specks"].items()},
                    line=float(c[beside].mean() - c[scr].mean()), shadow=float(np.median(c[around]) - np.median(c[inside])))

    line0, shadow0 = float(o[beside].mean() - o[scr].mean()), float(np.median(o[around]) - np.median(o[inside]))
    n_edge, n_scr = len(g["specks"]["edge"]), len(g["specks"]["scratch"])
    for mode in ("quality", "fast"):
        now, old = cleaned(mode), cleaned(mode, gearBody=False)
        if not np.array_equal(now["heal"], cleaned(mode, gearBody=True)["heal"]):
            bad.append(f"{mode}: telling gear by its body must be the default (no 'gearBody' in the request)")
        if old["found"]["edge"] > n_edge // 2 or float(old["heal"][scr].mean()) > 0.1:
            bad.append(f"{mode}: the test frame is not what it should be: by the old rule {old['found']['edge']} of {n_edge} specks at the shadow edge are found, "
                       f"{old['heal'][scr].mean() * 100:.0f}% of the scratch")
        if now["found"]["edge"] < n_edge - 1 or now["found"]["scratch"] < n_scr - 1:
            bad.append(f"{mode}: dust next to a shadow edge: {now['found']['edge']} of {n_edge} specks found; around a scratch: {now['found']['scratch']} of {n_scr}")
        if float(now["heal"][scr].mean()) < 0.9 or now["line"] > 0.4 * line0:
            bad.append(f"{mode}: the scratch: {now['heal'][scr].mean() * 100:.0f}% of it marked, {line0:.1f} -> {now['line']:.1f} levels")
        if abs(now["shadow"] - shadow0) > 0.03 * shadow0:
            bad.append(f"{mode}: the cast shadow itself changed: {shadow0:.1f} -> {now['shadow']:.1f} levels deep")
        if bool(now["heal"][thin_gear].any()) or float(np.abs(now["c"] - o)[thin_gear].max()) > 0.0:
            bad.append(f"{mode}: the stand or the cable was touched ({int(now['heal'][thin_gear].sum())} px marked for repair)")
        if now["stats"].get("smoke", {}).get("found"):
            bad.append(f"{mode}: smoke was 'found' in a frame without any: {now['stats'].get('smoke')}")
        if mode == "fast":
            notes.append(f"dust at a hard shadow edge: {old['found']['edge']} -> {now['found']['edge']} of {n_edge} specks found; "
                         f"a scratch {line0:.0f} -> {now['line']:.1f} levels (was left as 'gear')")
            # the green preview (before the big window is opened) shows the very same marks
            green, _ = _quiet(H.make_engine(E, sil).preview_action_mask, img, 8, dict(base, speedMode=mode))
            missed, extra = int((now["heal"] & (green == 0)).sum()), int(((green > 0) & ~grown(now["heal"], 3)).sum())
            if missed or extra:
                bad.append(f"the green preview differs from the cleaning ({missed} px not shown, {extra} px shown but not cleaned)")
    report("gear", not bad, "; ".join(notes) + "; the shadow, a stand, a cable and a reflector at the frame border stay as they are; "
           "a shadow edge is not taken for smoke" if not bad else "wrong:\n  " + "\n  ".join(bad))


def _stands_frame(w=1500, h=2000):
    """
    What "Прибирати стійки" may take away, and what it may not (4.13.0). On a plain studio frame:
      stand    a black stand with a foot - thin and dark (and black): goes;
      boom     a dark-grey pole (78 % of the light gone) - thin and dark, but not black: goes by its depth alone;
      curtain  a black curtain at the left border - black and large: goes;
      hem      the hard-edged shadow of the person that runs to the left border (55 % of the light gone) - wide: stays;
      leg      a thin shadow that runs to the right border (60 % gone) - thin, but no black thing: stays;
      arm      a thin shadow along the person, nearly black (80 % gone): stays, because it runs along the person;
      flag     a dark-grey panel in the top right corner (55 % gone) - wide: its edge stays as it is.
    Returns (frame, silhouette 1024, zones: name -> bool map of where each is asked about, parts: float maps).
    """
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=31)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5

    def line(p0, p1, thick):
        m = np.zeros((h, w), np.float32)
        cv2.line(m, (int(p0[0] * w), int(p0[1] * h)), (int(p1[0] * w), int(p1[1] * h)), 1.0, thick, cv2.LINE_AA)
        return m

    def poly(pts):
        m = np.zeros((h, w), np.float32)
        cv2.fillPoly(m, [np.array([(int(x * w), int(y * h)) for x, y in pts], np.int32)], 1.0, cv2.LINE_AA)
        return m

    hard = lambda m: cv2.GaussianBlur(m, (0, 0), 1.5)  # noqa: E731
    parts = dict(
        hem=hard(poly([(0.0, 0.845), (0.47, 0.895), (0.47, 0.940), (0.0, 0.965)])),
        leg=hard(line((0.56, 0.905), (1.0, 0.985), 40)),
        arm=hard(line((0.5891, 0.34), (0.6378, 0.66), 22)),          # (parallel to the side of the dress, 45 px off it)
        stand=hard(np.maximum(line((0.93, 0.28), (0.93, 0.80), 12), line((0.93, 0.80), (0.88, 0.83), 10))),
        boom=hard(line((0.70, 0.04), (0.70, 0.22), 12)),
        curtain=hard(poly([(0.0, 0.0), (0.085, 0.0), (0.085, 0.50), (0.0, 0.56)])),
        flag=hard(poly([(0.78, 0.0), (1.0, 0.0), (1.0, 0.09), (0.78, 0.09)])),
    )
    f = img.astype(np.float32)
    for name, gone in (("hem", 0.55), ("leg", 0.60), ("arm", 0.80), ("stand", 0.94), ("boom", 0.78), ("curtain", 0.97), ("flag", 0.55)):
        f *= (1.0 - gone * parts[name])[..., None]
    f[person] = img[person]
    grown = lambda m, k: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0  # noqa: E731
    shrunk = lambda m, k: cv2.erode(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0  # noqa: E731
    edge_of = lambda m: grown(m > 0.5, 9) & ~shrunk(m > 0.5, 9)  # noqa: E731
    inner = np.zeros((h, w), bool)
    inner[20:-20, 20:-20] = True
    away = ~grown(person, 161)
    zones = {"hem": edge_of(parts["hem"]) & away & inner, "leg": (parts["leg"] > 0.5) & away & inner, "arm": parts["arm"] > 0.5,
             "stand": parts["stand"] > 0.5, "boom": parts["boom"] > 0.5, "curtain": shrunk(parts["curtain"] > 0.5, 31),
             "flag": edge_of(parts["flag"]) & inner}
    parts["person"] = person
    return np.clip(f, 0, 255).astype(np.uint8), sil, zones, parts


def check_stands():
    """
    "Прибирати стійки" (removeStands) takes away what can be taken away as a whole - see GEAR_TAKE_DEPTH of
    engine.py. Up to 4.12.0 it repainted the strip along every edge that counted as gear: on the owner's 0Q5A3534
    the hard edges of the couple's own cast shadows.
    """
    bad = []
    w, h = 1500, 2000
    frame, sil, zones, parts = _stands_frame(w, h)
    stays, goes = ("hem", "leg", "arm", "flag"), ("stand", "boom", "curtain")

    def maps(**consts):
        eng = H.make_engine(E, sil)
        for name_c, value_c in consts.items():
            setattr(eng, name_c, value_c)
        fg, core = eng._clean_fg_mask(np.clip(sil * 255, 0, 255).astype(np.uint8), w, h, 70.0)
        keep, rem, _, _ = eng._compute_protection_maps_small(frame, fg, core, 80.0, False, True, smoke_auto=True, gear_body=True, smoke_faint=True)
        up = lambda m: cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR) > 100  # noqa: E731
        return {k: float(up(keep)[z].mean()) for k, z in zones.items()}, {k: float(up(rem)[z].mean()) for k, z in zones.items()}

    said = lambda d: ", ".join(f"{k} {d[k] * 100:.0f}%" for k in zones)  # noqa: E731
    # the frame is what it should be: the shadows count as gear, and the former way marks them for removal
    kept, old = maps(GEAR_TAKE_DEPTH=-1.0, GEAR_ALONG_PERSON=2.0)
    if min(kept[k] for k in ("hem", "leg", "arm")) < 0.9 or min(old[k] for k in ("hem", "leg", "arm")) < 0.6 or old["flag"] < 0.2:
        bad.append(f"the frame of this check must be one where the former way marks the shadows for removal: gear {said(kept)}; marked {said(old)}")
    _, now = maps()
    if max(now[k] for k in stays) > 0.0 or min(now[k] for k in goes) < 0.95:
        bad.append(f"marked for removal must be the stand, the dark-grey pole and the curtain, nothing of the shadows and of the grey panel: {said(now)}")
    # each of the two rules is needed: the depth alone lets the black shadow along the person go, "not along the
    # person" alone the edges of the wide things
    _, by_depth = maps(GEAR_ALONG_PERSON=2.0)
    _, by_person = maps(GEAR_TAKE_DEPTH=-1.0)
    if by_depth["arm"] < 0.9 or max(by_depth[k] for k in ("hem", "leg", "flag")) > 0.0:
        bad.append(f"the depth rule alone: the shadows that are no black things stay, the nearly black one along the person does not: {said(by_depth)}")
    if by_person["arm"] > 0.0 or min(by_person[k] for k in ("hem", "leg")) < 0.6:
        bad.append(f"'not along the person' alone: only the shadow along the person stays: {said(by_person)}")

    # the result
    base = dict(H.STD, speedMode="fast", scuffs=0, blur=0, cycCurve=0, seamOn=False, smokeOn=False)
    gray = lambda im: im.astype(np.float32).mean(axis=2)  # noqa: E731
    res = {on: gray(_comp(frame, _quiet(H.make_engine(E, sil).process, frame, 8, dict(base, removeStands=on))[0])) for on in (True, False)}
    g0 = gray(frame)
    moved = {on: {k: float(np.abs(res[on] - g0)[z].mean()) for k, z in zones.items()} for on in (True, False)}
    if max(moved[True][k] for k in stays) > 0.3:
        bad.append("with the tick the shadows and the grey panel must stay as they were shot: changed by "
                   + ", ".join(f"{k} {moved[True][k]:.2f}" for k in stays) + " levels")
    st = zones["stand"]
    around = cv2.dilate(st.astype(np.uint8), np.ones((61, 61), np.uint8)).astype(bool) & ~cv2.dilate(st.astype(np.uint8), np.ones((31, 31), np.uint8)).astype(bool)
    was, after, wall = float(g0[st].mean()), float(res[True][st].mean()), float(np.median(res[True][around]))
    if (after - was) < 0.6 * (wall - was):
        bad.append(f"with the tick the stand must go: {was:.0f} in the frame, {after:.0f} after, the backdrop around it {wall:.0f}")
    if max(moved[False].values()) > 0.0:
        bad.append("without the tick none of it is touched: " + ", ".join(f"{k} {v:.2f}" for k, v in moved[False].items()))
    # Where the stand stood, the backdrop is backdrop again: the stages that follow work there like on the wall
    # around (the protection of what was taken away is gone - no sleeve of old grain around the place). Asked with
    # the mixer brush at full strength.
    brushed = gray(_comp(frame, _quiet(H.make_engine(E, sil).process, frame, 8, dict(base, removeStands=True, mixOn=True, mix=100))[0]))
    fine = lambda g: g - cv2.GaussianBlur(g, (0, 0), 1.5)  # noqa: E731
    grain_left = lambda z: float(np.sqrt((fine(brushed)[z] ** 2).mean()) / np.sqrt((fine(res[True])[z] ** 2).mean()))  # noqa: E731
    wall_far = np.zeros((h, w), bool)
    wall_far[int(h * 0.30):int(h * 0.55), int(w * 0.72):int(w * 0.84)] = True
    sleeve, open_wall = grain_left(around), grain_left(wall_far)
    if open_wall > 0.6 or sleeve > open_wall + 0.15:
        bad.append(f"where the stand stood the mixer brush must work as on the wall around: {sleeve * 100:.0f}% of the grain left next to the place, "
                   f"{open_wall * 100:.0f}% on the open wall")
    # the depth of the shadows, measured over each of them whole
    for name in ("hem", "leg", "arm"):
        inside = cv2.erode((parts[name] > 0.9).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        if abs(float(res[True][inside].mean()) - float(g0[inside].mean())) > 0.3:
            bad.append(f"the shadow '{name}' changed its depth: {g0[inside].mean():.1f} -> {res[True][inside].mean():.1f}")
    report("stands", not bad,
           f"'remove the stands' takes the stand ({was:.0f} -> {after:.0f}, backdrop {wall:.0f}), a dark-grey pole and marks the black curtain; the place of "
           f"the stand is brushed like the wall around ({sleeve * 100:.0f}% / {open_wall * 100:.0f}% of the grain left); the hard shadow of a hem "
           f"that leaves the frame, a thin shadow, a nearly black shadow along the person and the edge of a grey panel stay as shot "
           f"(the former way marked {old['hem'] * 100:.0f}% / {old['leg'] * 100:.0f}% / {old['arm'] * 100:.0f}% / {old['flag'] * 100:.0f}% of them); "
           "without the tick nothing is touched" if not bad else "wrong:\n  " + "\n  ".join(bad))


def _cake_frame(w=1500, h=2000, cake_at=(0.27, 0.86), cake_in_matte=True, extra=()):
    """
    The owner's frame of 2026-12-04, drawn: «якщо є стойки і людина і торт на зимлі приберає і стойки і торт».
    On a plain studio frame with a person in the middle:
      stand    a black stand with a foot, free in the frame - thin and dark: gear;
      curtain  a black curtain at the left border - black and large: gear;
      stool    a dark stool with thin legs, free on the floor right of the person - thin and dark: the rules for
               gear take it, the matting network does not draw it;
      cake     a light two-tier cake on a plate, with a candle and a contact shadow, on the floor left of the
               person (`cake_at`: its foot, 0..1). cake_in_matte: the matting network draws it apart from the
               person - that is why "remove the stands" takes it;
      extra    "lamp": a softbox on a stand, free in the frame, drawn whole by the network - a light box on a long
               thin dark pole; "boom": the stand carries a long arm towards the person - a thin black L whose
               outline (convex hull) covers 7 % of the frame, most of it empty wall.
    Returns (frame, silhouette 1024, parts: bool maps).
    """
    img, sil = H.make_studio_image(w, h, n_dust=40, n_hair=0, seed=41)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5

    def line(p0, p1, thick):
        m = np.zeros((h, w), np.float32)
        cv2.line(m, (int(p0[0] * w), int(p0[1] * h)), (int(p1[0] * w), int(p1[1] * h)), 1.0, thick, cv2.LINE_AA)
        return m

    def poly(pts):
        m = np.zeros((h, w), np.float32)
        cv2.fillPoly(m, [np.array([(int(x * w), int(y * h)) for x, y in pts], np.int32)], 1.0, cv2.LINE_AA)
        return m

    hard = lambda m: cv2.GaussianBlur(m, (0, 0), 1.5)  # noqa: E731
    dark = dict(
        stand=(hard(np.maximum(line((0.93, 0.28), (0.93, 0.80), 12), line((0.93, 0.80), (0.88, 0.83), 10))), 0.94),
        curtain=(hard(poly([(0.0, 0.0), (0.085, 0.0), (0.085, 0.50), (0.0, 0.56)])), 0.97),
        stool=(hard(np.maximum(line((0.70, 0.74), (0.80, 0.74), 14),
                               np.maximum(line((0.71, 0.74), (0.70, 0.86), 10), line((0.79, 0.74), (0.80, 0.86), 10)))), 0.92),
    )
    if "boom" in extra:
        dark["stand"] = (np.maximum(dark["stand"][0], hard(line((0.93, 0.28), (0.66, 0.30), 12))), 0.94)
    drawn = np.zeros((h, w), np.uint8)       # what the matting network draws besides the person
    if "lamp" in extra:
        dark["lamp_pole"] = (hard(np.maximum(line((0.22, 0.15), (0.22, 0.60), 12), line((0.22, 0.60), (0.18, 0.63), 10))), 0.94)
    f = img.astype(np.float32)
    for part, gone in dark.values():
        f *= (1.0 - gone * part)[..., None]
    parts = {name: part > 0.5 for name, (part, _) in dark.items()}
    if "lamp" in extra:
        drawn[parts["lamp_pole"]] = 255
        box = np.zeros((h, w), np.uint8)
        cv2.rectangle(box, (int(0.16 * w), int(0.06 * h)), (int(0.28 * w), int(0.15 * h)), 255, -1)
        f[box > 0] = (236, 234, 228)
        parts["lamp_box"] = box > 0
        drawn[box > 0] = 255

    # the cake: a plate, two tiers, a candle - light and coloured, with a soft contact shadow
    cx, cy = int(cake_at[0] * w), int(cake_at[1] * h)
    cake = np.zeros((h, w), np.uint8)
    shadow = np.zeros((h, w), np.float32)
    cv2.ellipse(shadow, (cx + 12, cy + 6), (int(0.075 * w), int(0.012 * h)), 0, 0, 360, 1.0, -1)
    f *= (1.0 - 0.30 * cv2.GaussianBlur(shadow, (0, 0), 9))[..., None]
    for x0, y0, x1, y1, colour in (
            (-0.065, -0.006, 0.065, 0.0, (232, 232, 236)),          # the plate
            (-0.052, -0.050, 0.052, -0.006, (236, 170, 186)),       # the lower tier
            (-0.034, -0.085, 0.034, -0.050, (248, 236, 214)),       # the upper tier
            (-0.003, -0.110, 0.003, -0.085, (210, 60, 60))):        # the candle
        a, b = (cx + int(x0 * w), cy + int(y0 * h)), (cx + int(x1 * w), cy + int(y1 * h))
        cv2.rectangle(cake, a, b, 255, -1)
        cv2.rectangle(f, a, b, colour, -1)
    for k in range(-3, 4):
        cv2.circle(f, (cx + k * int(0.014 * w), cy - int(0.050 * h)), int(0.006 * w), (120, 70, 50), -1)
    parts["cake"] = cake > 0
    if cake_in_matte:
        drawn[cake > 0] = 255
    f[person] = img[person]
    f += np.random.default_rng(42).normal(0.0, 1.2, (h, w, 1)).astype(np.float32)
    matte = np.maximum(sil, cv2.resize(drawn, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0)
    parts["person"] = person
    return np.clip(f, 0, 255).astype(np.uint8), matte, parts


# where the things of _cake_frame are clicked (0..1 of the width and the height)
_CAKE_AT, _STOOL_AT, _STAND_AT, _WALL_AT = (0.27, 0.83), (0.75, 0.80), (0.93, 0.50), (0.50, 0.05)


def check_things():
    """
    «Предмети» (4.22.0): of what "remove the stands" takes away, the things of the scene can stay - by the tick
    ("keepThings") or by one click on the thing ("thingFlips", /session/thing). See THINGS_GEAR_MAX of engine.py.
    The owner: «якщо є стойки і людина і торт на зимлі приберає і стойки і торт… щоб торт чи якись інший обєкт можна
    вернути однією кнопкою без пензля».
    """
    bad = []
    w, h = 1500, 2000
    frame, sil, parts = _cake_frame(w, h)

    def pieces(fr, matte, **consts):
        """(the engine, the map of _taken_things) for a frame; `consts`: constants of the engine to change."""
        eng = H.make_engine(E, matte)
        for name_c, value_c in consts.items():
            setattr(eng, name_c, value_c)
        fh, fw = fr.shape[:2]
        fg, core = eng._clean_fg_mask(np.clip(matte * 255, 0, 255).astype(np.uint8), fw, fh, 70.0)
        lines = {}
        eng._compute_protection_maps_small(fr, fg, core, 80.0, False, True, smoke_auto=True, gear_body=True, smoke_faint=True, lines_out=lines)
        return eng, lines.get("things")

    def share(things_map, part, of):
        """How much of a part of the frame is: "taken" away, a "free" thing of the scene, or in the map `of`."""
        sh, sw = things_map.shape
        small = cv2.resize(part.astype(np.uint8) * 255, (sw, sh), interpolation=cv2.INTER_AREA) > 60
        if isinstance(of, str):
            return float(((things_map > 0) if of == "taken" else (things_map >= ENG.THING_FREE))[small].mean())
        return 0.0 if of is None else float((of > 0)[small].mean())

    names = ("cake", "stand", "curtain", "stool")
    said = lambda d: ", ".join(f"{k} {v * 100:.0f}%" for k, v in d.items())  # noqa: E731

    # ---- 1. what is taken away, piece by piece
    eng, th = pieces(frame, sil)
    if th is None:
        bad.append("the maps do not tell the pieces that are taken away")
        report("things", False, "wrong:\n  " + "\n  ".join(bad))
        return
    taken = {k: share(th, parts[k], "taken") for k in names}
    free = {k: share(th, parts[k], "free") for k in names}
    if min(taken.values()) < 0.95:
        bad.append(f"the frame of this check must be one where the tick takes all four away: {said(taken)}")
    if free["cake"] < 0.95 or max(free[k] for k in ("stand", "curtain", "stool")) > 0.0:
        bad.append(f"the cake - and only the cake - must be a thing of the scene: {said(free)}")
    _, th_plain = pieces(*_cake_frame(w, h, cake_in_matte=False)[:2])
    cake_plain = share(th_plain, parts["cake"], "taken")
    if cake_plain > 0.02:
        bad.append(f"a cake the network does not draw must not be taken away at all (this is why the tick takes it): {cake_plain * 100:.0f}%")

    def kept(things_map, keep, flips, engine=None):
        keep_s, info = (engine or eng)._things_kept(things_map, keep, tuple(flips))
        return keep_s, info

    k0, i0 = kept(th, False, ())
    k1, i1 = kept(th, True, ())
    if k0 is not None or (i0["found"], i0["free"], i0["kept"]) != (4, 1, 0):
        bad.append(f"the plain tick: four pieces, one of them a thing of the scene, nothing stays: {i0}")
    if k1 is None or (i1["found"], i1["free"], i1["kept"]) != (4, 1, 1) or share(th, parts["cake"], k1) < 0.95 \
            or max(share(th, parts[k], k1) for k in ("stand", "curtain", "stool")) > 0.0:
        bad.append(f"'keepThings': the cake stays, the stand, the curtain and the stool go: {i1}")
    # a click changes the side of the piece under it - and of no other
    clicks = (("the cake", _CAKE_AT, "cake"), ("between the legs of the stool", _STOOL_AT, "stool"), ("the stand", _STAND_AT, "stand"),
              ("the curtain", (0.02, 0.20), "curtain"))
    for label, at, name in clicks:
        k2, i2 = kept(th, False, (at,))
        got = {k: share(th, parts[k], k2) for k in names}
        if i2["missed"] or i2["kept"] != 1 or got[name] < 0.95 or max(v for k, v in got.items() if k != name) > 0.0:
            bad.append(f"a click on {label} must leave that piece - whole, and alone - in the frame: {said(got)}; {i2}")
    # a point says outright what becomes of its piece - (x, y, 1): it stays, (x, y, 0): it goes - whatever the tick says.
    # (In the first draft a point changed the side of its piece: a cake kept by a click WENT when «Предмети» was ticked.)
    k3, i3 = kept(th, True, (_CAKE_AT + (1,),))
    if k3 is None or i3["kept"] != 1 or share(th, parts["cake"], k3) < 0.95:
        bad.append(f"a cake kept by a click stays when the tick 'keepThings' is put as well: {i3}")
    k3b, i3b = kept(th, True, (_CAKE_AT + (0,),))
    k3c, i3c = kept(th, False, (_CAKE_AT + (0,),))
    if k3b is not None or i3b["kept"] != 0 or i3b["missed"] or k3c is not None or i3c["missed"]:
        bad.append(f"a point that says 'it goes' takes the cake away, with 'keepThings' and without: {i3b} / {i3c}")
    k4, i4 = kept(th, False, (_CAKE_AT + (1,), (0.27, 0.80, 0)))
    k4b, i4b = kept(th, False, ((0.27, 0.80, 0), _CAKE_AT + (1,)))
    if k4 is not None or i4["kept"] != 0 or i4["missed"] or k4b is None or i4b["kept"] != 1:
        bad.append(f"of two points on the same thing the last counts: {i4} / {i4b}")
    for label, at in (("the empty wall", _WALL_AT), ("the person", (0.50, 0.50)), ("the floor far from everything", (0.50, 0.97))):
        k5, i5 = kept(th, False, (at,))
        if k5 is not None or i5["missed"] != [0]:
            bad.append(f"a click on {label} hits nothing and is told so: {i5}")
    k6, i6 = kept(th, False, ((0.05, 0.80),))      # 0.045 of the width left of the plate: not on the cake
    if k6 is not None or i6["missed"] != [0]:
        bad.append(f"a click beside the cake (further than THINGS_REACH) hits nothing: {i6}")
    # a click right beside a thin thing counts as a click on it. Asked just above the top of the stand: beside its pole
    # the outline of the stand (its foot is wider) holds the point anyway. The reach is 1.2 % of the long side, 12 px here.
    k7, i7 = kept(th, False, ((0.9303, 0.2642),))
    k8, i8 = kept(th, False, ((0.9303, 0.2534),))
    if i7["missed"] or k7 is None or share(th, parts["stand"], k7) < 0.95:
        bad.append(f"a click 7 px (of the 1024 copy) above the top of the stand counts as a click on the stand: {i7}")
    if i8["missed"] != [0] or k8 is not None:
        bad.append(f"...and a click 18 px above it hits nothing: {i8}")

    # ---- 2. which pieces are things of the scene
    lamp_frame, lamp_sil, lamp_parts = _cake_frame(w, h, extra=("lamp",))
    _, th_lamp = pieces(lamp_frame, lamp_sil)
    lamp_free = {k: share(th_lamp, lamp_parts[k], "free") for k in ("lamp_box", "lamp_pole", "cake")}
    lamp_taken = {k: share(th_lamp, lamp_parts[k], "taken") for k in ("lamp_box", "lamp_pole", "cake")}
    if min(lamp_taken.values()) < 0.95:
        bad.append(f"a softbox on a stand that the network drew is taken away by the tick: {said(lamp_taken)}")
    if lamp_free["cake"] < 0.95 or max(lamp_free[k] for k in ("lamp_box", "lamp_pole")) > 0.0:
        bad.append(f"a softbox on a stand is no thing of the scene, though the network drew it whole and it stands free: {said(lamp_free)}")
    # (it is the long thin dark pole that tells it: without that rule it would stay with the cake)
    _, th_len = pieces(lamp_frame, lamp_sil, THINGS_POLE_LEN=9.0)
    if share(th_len, lamp_parts["lamp_box"], "free") < 0.95:
        bad.append("the frame of this check must be one where the softbox is told by its pole alone")
    # a thing that is cut by the border of the frame, or stands against gear, is not kept by the tick - a click keeps it
    edge_frame, edge_sil, edge_parts = _cake_frame(w, h, cake_at=(0.27, 0.999))
    eng_e, th_edge = pieces(edge_frame, edge_sil)
    ke, ie = kept(th_edge, True, (), engine=eng_e)
    ke2, ie2 = kept(th_edge, True, ((0.27, 0.97),), engine=eng_e)
    if share(th_edge, edge_parts["cake"], "free") > 0.0 or ke is not None:
        bad.append(f"a cake cut by the lower border is not kept by the tick (what comes in over a border is gear as a rule): {ie}")
    if ke2 is None or share(th_edge, edge_parts["cake"], ke2) < 0.95:
        bad.append(f"...but one click on it keeps it: {ie2}")
    by_frame, by_sil, by_parts = _cake_frame(w, h, cake_at=(0.155, 0.50))     # its plate touches the curtain
    eng_b, th_by = pieces(by_frame, by_sil)
    kb, ib = kept(th_by, True, (), engine=eng_b)
    kb2, ib2 = kept(th_by, False, ((0.155, 0.47),), engine=eng_b)
    if kb is not None:
        bad.append(f"a cake that stands against the black curtain is not kept by the tick (it hangs together with gear): {ib}")
    if kb2 is None or share(th_by, by_parts["cake"], kb2) < 0.95 or share(th_by, by_parts["curtain"], kb2) > 0.02:
        bad.append(f"...a click on it keeps the cake alone, the curtain still goes: cake {share(th_by, by_parts['cake'], kb2) * 100:.0f}%, "
                   f"curtain {share(th_by, by_parts['curtain'], kb2) * 100:.0f}%; {ib2}")
    lean_frame, lean_sil, lean_parts = _cake_frame(w, h, cake_at=(0.862, 0.60))   # its plate touches the pole of the free stand
    eng_l, th_lean = pieces(lean_frame, lean_sil)
    kl, il = kept(th_lean, True, (), engine=eng_l)
    kl2, il2 = kept(th_lean, False, ((0.862, 0.57),), engine=eng_l)
    if share(th_lean, lean_parts["cake"], "taken") < 0.95 or share(th_lean, lean_parts["stand"], "taken") < 0.95:
        bad.append("the frame of this check must be one where the cake that leans on the stand is taken away with it")
    if kl is not None or share(th_lean, lean_parts["cake"], "free") > 0.0:
        bad.append(f"a cake that leans on a free stand is not kept by the tick - the stand would stay with it: {il}")
    if kl2 is None or share(th_lean, lean_parts["cake"], kl2) < 0.95 or share(th_lean, lean_parts["stand"], kl2) > 0.05:
        bad.append(f"...a click on it keeps the cake alone, the stand still goes: cake {share(th_lean, lean_parts['cake'], kl2) * 100:.0f}%, "
                   f"stand {share(th_lean, lean_parts['stand'], kl2) * 100:.0f}%; {il2}")
    # (the rim the cake is taken with must not cut the pole in two: above the cake and below it, it is one piece)
    kl3, il3 = kept(th_lean, False, ((0.93, 0.30),), engine=eng_l)
    if kl3 is None or il3["found"] != 4 or share(th_lean, lean_parts["stand"], kl3) < 0.95 or share(th_lean, lean_parts["cake"], kl3) > 0.05:
        bad.append(f"...and the stand stays one piece: a click on its pole above the cake keeps the whole stand and not the cake: "
                   f"stand {0.0 if kl3 is None else share(th_lean, lean_parts['stand'], kl3) * 100:.0f}%, "
                   f"cake {0.0 if kl3 is None else share(th_lean, lean_parts['cake'], kl3) * 100:.0f}%; {il3}")
    # (...and of the pole, where the network drew nothing, nothing stays with the cake - a black bit beside its plate)
    fg_lean = eng_l._clean_fg_mask(np.clip(lean_sil * 255, 0, 255).astype(np.uint8), w, h, 70.0)[0]
    sh_l, sw_l = th_lean.shape
    bare_pole = (cv2.resize(lean_parts["stand"].astype(np.uint8) * 255, (sw_l, sh_l), interpolation=cv2.INTER_AREA) > 60) \
        & (cv2.resize(fg_lean, (sw_l, sh_l), interpolation=cv2.INTER_AREA) < 26)
    pole_left = -1 if kl2 is None else int((kl2 > 0)[bare_pole].sum())
    if not 0 <= pole_left <= 15 or int(bare_pole.sum()) < 3000:
        bad.append(f"...and no bit of the pole stays beside the kept cake where the network drew nothing: {pole_left} px of the 1024 copy "
                   f"(of {int(bare_pole.sum())})")
    # the same rule on bare maps: gear in its own right keeps its rim, gear marks inside the rim of a thing are the thing's
    m_take = np.zeros((300, 300), bool)
    m_drawn = np.zeros((300, 300), bool)
    m_drawn[100:160, 60:140] = True                              # a thing the network drew...
    m_pole = np.zeros((300, 300), bool)
    m_pole[20:280, 142:145] = True                               # ...a pole that passes 2 px beside it...
    m_line = np.zeros((300, 300), bool)
    m_line[162:164, 62:138] = True                               # ...and a dark line right under it
    m_rim = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    m_take = cv2.dilate((m_drawn | m_pole | m_line).astype(np.uint8), m_rim) > 0
    m_l = np.full((300, 300), 150.0, np.float32)
    m_things = eng._taken_things(m_take, m_drawn, m_l, m_pole | m_line) & 127
    n_gear = cv2.connectedComponents(((m_things == ENG.THING_GEAR) & m_pole).astype(np.uint8), connectivity=8)[0] - 1
    if not bool((m_things[m_pole] == ENG.THING_GEAR).all()) or n_gear != 1:
        bad.append(f"bare maps: a pole that passes a drawn thing stays gear, in one piece: {float((m_things[m_pole] == ENG.THING_GEAR).mean()) * 100:.0f}% "
                   f"of it is gear, in {n_gear} piece(s)")
    if not bool((m_things[m_line] == ENG.THING_DRAWN).all()) or not bool((m_things[100:160, 55:60] == ENG.THING_DRAWN).all()):
        bad.append(f"bare maps: a dark line right under a drawn thing, and the rim of the thing away from the pole, are the thing's: "
                   f"line {float((m_things[m_line] == ENG.THING_DRAWN).mean()) * 100:.0f}%, rim {float((m_things[100:160, 55:60] == ENG.THING_DRAWN).mean()) * 100:.0f}%")
    if bool(((eng._taken_things(m_take, m_drawn, m_l) & 127)[m_pole] == ENG.THING_GEAR).all()):
        bad.append("bare maps: this check must be one where, without the rule, the rim of the thing cuts the pole")
    # a click on empty wall inside the outline of a large thing with thin parts hits nothing; on the thing it does
    boom_frame, boom_sil, boom_parts = _cake_frame(w, h, extra=("boom",))
    eng_o, th_boom = pieces(boom_frame, boom_sil)
    ko, io_ = kept(th_boom, False, ((0.86, 0.45),), engine=eng_o)
    ko2, io2 = kept(th_boom, False, ((0.80, 0.2896),), engine=eng_o)
    if ko is not None or io_["missed"] != [0]:
        bad.append(f"a click on the empty wall between the pole and the arm of a boom stand must hit nothing (its outline covers too much): {io_}")
    if ko2 is None or share(th_boom, boom_parts["stand"], ko2) < 0.95:
        bad.append(f"...a click on the arm itself keeps the stand: {io2}")
    eng_o2, th_boom2 = pieces(boom_frame, boom_sil, THINGS_HULL_MAX=1.0)
    if kept(th_boom2, False, ((0.86, 0.45),), engine=eng_o2)[1]["missed"]:
        bad.append("the frame of this check must be one where only the limit of the outline rule keeps that click off the boom stand")
    # (...and one where the click between the legs of the stool needs the outline rule. Asked here, after the rule's own
    # question: this line switches the rule off by its limit.)
    eng_h, th_hull = pieces(frame, sil, THINGS_HULL_MAX=0.0)
    if kept(th_hull, False, (_STOOL_AT,), engine=eng_h)[1]["missed"] != [0]:
        bad.append("the frame of this check must be one where the click between the legs of the stool needs the outline rule")
    # the points as they are read
    pts = ENG._thing_flips({"thingFlips": [[0.25, 0.5], {"x": 2, "y": -1}, "x", [0.1], [float("nan"), 0.2], (0.123456, 0.9),
                                           [0.3, 0.4, 0], [0.5, 0.6, 1], [0.5, 0.7, False], {"x": 0.7, "y": 0.8, "stays": 0}, [0.1, 0.2, "x"]]})
    want = ((0.25, 0.5, 1), (1.0, 0.0, 1), (0.1235, 0.9, 1), (0.3, 0.4, 0), (0.5, 0.6, 1), (0.5, 0.7, 0), (0.7, 0.8, 0))
    if pts != want or ENG._thing_flips({"thingFlips": "no"}) != () or ENG._thing_flips({}) != () \
            or len(ENG._thing_flips({"thingFlips": [[0.5, 0.5]] * 500})) != ENG.THINGS_FLIPS_MAX:
        bad.append(f"the points of 'thingFlips' are read as places inside the frame with what they say (1: it stays - also when nothing is "
                   f"said; 0: it goes), broken ones dropped, no more than {ENG.THINGS_FLIPS_MAX}: {pts}")

    # ---- 3. the result
    base = dict(H.STD, speedMode="fast", scuffs=40, blur=0, cycCurve=0, seamOn=True, smokeOn=False)
    gray = lambda im: im.astype(np.float32).mean(axis=2)  # noqa: E731
    g0 = gray(frame)

    def run(**params):
        out, stats = _quiet(H.make_engine(E, sil).process, frame, 8, dict(base, **params))
        return out, stats

    def moved(out):
        g = gray(_comp(frame, out))
        return {k: float(np.abs(g - g0)[parts[k]].mean()) for k in names + ("person",)}

    levels = lambda d: ", ".join(f"{k} {v:.1f}" for k, v in d.items())  # noqa: E731
    out_off, st_off = run(removeStands=False)
    out_tick, st_tick = run(removeStands=True)
    out_keep, st_keep = run(removeStands=True, keepThings=True)
    m_off, m_tick, m_keep = moved(out_off), moved(out_tick), moved(out_keep)
    if m_tick["cake"] < 8.0 or m_tick["stand"] < 30.0 or m_tick["stool"] < 30.0 or m_tick["person"] > 0.01:
        bad.append(f"the tick alone takes the cake with the stand and the stool (this is what the owner saw): changed by {levels(m_tick)} levels")
    # (without the tick a few pixels at the outline of the cake are repaired as dust: that is "as shot" here)
    if m_keep["cake"] > m_off["cake"] + 0.01 or m_off["cake"] > 0.05 or m_keep["person"] > 0.01:
        bad.append(f"with 'keepThings' the cake must stay as it was shot: changed by {m_keep['cake']:.3f} levels (without the tick {m_off['cake']:.3f}; "
                   f"the person {m_keep['person']:.3f})")
    if min(m_keep["stand"], m_keep["stool"]) < 30.0 or abs(m_keep["stand"] - m_tick["stand"]) > 1.0 or abs(m_keep["stool"] - m_tick["stool"]) > 1.0 \
            or abs(m_keep["curtain"] - m_tick["curtain"]) > 0.5:
        bad.append(f"...and the stand, the stool and the curtain must go as with the tick alone: {levels(m_keep)} against {levels(m_tick)}")
    if st_tick.get("things") != {"found": 4, "free": 1, "kept": 0, "missed": [], "keep": False, "flips": 0} \
            or st_keep.get("things") != {"found": 4, "free": 1, "kept": 1, "missed": [], "keep": True, "flips": 0} or "things" in st_off:
        bad.append(f"what is told about the things: {st_tick.get('things')} / {st_keep.get('things')} / without the tick {st_off.get('things')}")
    # one click on the cake is the same frame as the tick - and stays that frame when the tick is put after the click;
    # with the tick, the cake told to go is the plain tick again
    out_click, st_click = run(removeStands=True, thingFlips=[list(_CAKE_AT) + [1]])
    out_both, st_both = run(removeStands=True, keepThings=True, thingFlips=[list(_CAKE_AT) + [1]])
    out_back, st_back = run(removeStands=True, keepThings=True, thingFlips=[list(_CAKE_AT) + [0]])
    if not np.array_equal(out_click, out_keep):
        bad.append("one click on the cake must give exactly the frame of 'keepThings' (here the cake is the only thing of the scene)")
    if not np.array_equal(out_both, out_keep) or (st_both.get("things") or {}).get("kept") != 1:
        bad.append(f"the tick put after a click that kept the cake: the cake stays - exactly the frame of 'keepThings': {st_both.get('things')}")
    if not np.array_equal(out_back, out_tick) or (st_back.get("things") or {}).get("kept") != 0:
        bad.append(f"'keepThings' and the cake told to go must give exactly the frame of the plain tick: {st_back.get('things')}")
    # a click on gear keeps gear: the stool stays as shot, the stand still goes
    out_stool, st_stool = run(removeStands=True, thingFlips=[list(_STOOL_AT)])
    m_stool = moved(out_stool)
    if m_stool["stool"] > 0.5 or m_stool["stand"] < 30.0 or m_stool["cake"] < 8.0:
        bad.append(f"a click on the stool keeps the stool and nothing else: changed by {levels(m_stool)} levels")
    # ...and around it the frame is the one without the tick: the same pixels as far as the band reaches
    near_stool = cv2.dilate(parts["stool"].astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    off_c, stool_c = _comp(frame, out_off), _comp(frame, out_stool)
    ring = float(np.abs(stool_c.astype(np.int16) - off_c.astype(np.int16))[near_stool].mean())
    if ring > 0.5:
        bad.append(f"around a thing that stays the frame is cleaned as without the tick: differs by {ring:.2f} levels next to the stool")
    # a click that hits nothing changes nothing, and says so
    out_miss, st_miss = run(removeStands=True, thingFlips=[list(_WALL_AT)])
    if not np.array_equal(out_miss, out_tick) or (st_miss.get("things") or {}).get("missed") != [0]:
        bad.append(f"a click on the empty wall must change nothing and be told: {st_miss.get('things')}")
    # without the tick «Стійки» neither is read
    out_idle, st_idle = run(removeStands=False, keepThings=True, thingFlips=[list(_CAKE_AT), list(_STAND_AT)])
    if not np.array_equal(out_idle, out_off) or "things" in st_idle:
        bad.append("without 'removeStands' the things must change nothing")
    # the stages that follow leave a kept thing alone, like the person: the tone, the mixer brush, the neutral backdrop
    out_tone, _ = run(removeStands=True, keepThings=True, scuffs=90, mixOn=True, mix=100, bgNeutral=100, cycCurve=40, blur=30)
    m_tone = moved(out_tone)
    if m_tone["cake"] > m_off["cake"] + 0.3 or m_tone["person"] > 0.3:
        bad.append(f"the tone stages, the mixer brush and the neutral backdrop must leave the kept cake as shot: changed by {m_tone['cake']:.2f} levels "
                   f"(the person {m_tone['person']:.2f})")
    out_tone2, _ = run(removeStands=True, thingFlips=[list(_STOOL_AT)], scuffs=90, mixOn=True, mix=100, bgNeutral=100)
    m_tone2 = moved(out_tone2)
    if m_tone2["stool"] > 1.0:
        bad.append(f"...and a kept stool: changed by {m_tone2['stool']:.2f} levels")

    # ---- 4. the green mask of the panel shows what will be repaired: not the cake that stays
    mask_of = lambda **pr: _quiet(H.make_engine(E, sil).preview_action_mask, frame, 8, dict(base, **pr))[0]  # noqa: E731
    mask_off, mask_tick, mask_keep = mask_of(removeStands=False), mask_of(removeStands=True), mask_of(removeStands=True, keepThings=True)
    in_mask = lambda mk, part: float((mk > 40)[part].mean())  # noqa: E731
    green = (in_mask(mask_tick, parts["cake"]), in_mask(mask_keep, parts["cake"]), in_mask(mask_off, parts["cake"]), in_mask(mask_keep, parts["stand"]))
    if green[0] < 0.9 or green[1] > green[2] + 0.01 or green[2] > 0.1 or green[3] < 0.9:
        bad.append(f"the mask of the panel: the cake is green with the tick ({green[0] * 100:.0f}%), with 'keepThings' no more than without the tick "
                   f"({green[1] * 100:.1f}% / {green[2] * 100:.1f}%: its outline); the stand is green ({green[3] * 100:.0f}%)")

    report("things", not bad,
           f"«Предмети»: with the tick «Стійки» alone the cake goes with the stand and the stool ({levels({k: m_tick[k] for k in ('cake', 'stand', 'stool')})} levels); "
           f"with 'keepThings' the cake stays as shot ({m_keep['cake']:.2f}) and the gear still goes; a softbox on a stand, a thing cut by "
           f"the border or standing against gear are not kept by the tick; one click keeps or takes away exactly the piece under it (the cake, the stool, "
           f"the stand - also from right beside it, the curtain), a second click takes it back, a click on nothing is told; a point says outright that its thing stays or goes, "
           f"so the tick put after a click does not undo it; a cake that leans "
           f"on a stand comes back alone and the stand goes whole; the tone stages leave a kept thing alone "
           f"({m_tone['cake']:.2f}); the green mask of the panel shows the cake only while it goes; without «Стійки» nothing changes"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_click():
    """
    The tool «Предмет» and the tick «Предмети» in the big window (4.22.0): what a click is answered
    (thing_click, POST /session/thing), the light preview, Apply, and how much is computed again.
    The frame and the rules are those of `things`.
    """
    bad = []
    w, h = 1500, 2000
    frame, sil, _ = _cake_frame(w, h)
    base = dict(H.STD, speedMode="fast", scuffs=40, blur=0, cycCurve=0, seamOn=True, smokeOn=False)
    # ---- 1. the window opens, and what a click of the tool is answered
    sw_, sh_ = 1800, 2600
    big, big_sil, big_parts = _cake_frame(sw_, sh_)
    A, B = H.make_engine(E, big_sil), H.make_engine(E, big_sil)
    full_a = _count_full_frames(A)
    p = dict(H.STD, speedMode="fast", cycCurve=40, removeStands=True, autoFractions=True, scuffs=50)
    ra = _quiet(A.start_session, big, 8, dict(p))
    rb = _quiet(B.start_session, big, 8, dict(p))
    sa, sb = ra["session_id"], rb["session_id"]
    if ra.get("things") != {"found": 4, "free": 1, "kept": 0, "missed": [], "keep": False, "flips": 0}:
        bad.append(f"the window is told about the things when it opens: {ra.get('things')}")
    if not isinstance(ra.get("things"), dict):
        report("click", False, "wrong:\n  " + "\n  ".join(bad))     # (the rest asks what the answers tell of the things)
        return
    if A._active_session.get("proxy") is None:
        bad.append("no reduced copy was prepared for the light preview")

    def cake_in_preview(sess):
        small = cv2.resize(big_parts["cake"].astype(np.uint8) * 255, (sess["preview_w"], sess["preview_h"]), interpolation=cv2.INTER_AREA) > 200
        d = np.abs(sess["clean_base_small_bgr"].astype(np.int16) - sess["orig_small_bgr"].astype(np.int16)).mean(axis=2)
        return float(d[small].mean())

    first = cake_in_preview(A._active_session)
    if first < 8.0:
        bad.append(f"the first picture of the window shows the cake taken away: changed by {first:.1f} levels")
    # the click of the tool: what lies there, and the list to send
    c1 = A.thing_click(sa, _CAKE_AT[0], _CAKE_AT[1], dict(p))
    c2 = A.thing_click(sa, 0.27, 0.80, dict(p, thingFlips=c1.get("flips")))
    c3 = A.thing_click(sa, _WALL_AT[0], _WALL_AT[1], dict(p))
    c4 = A.thing_click(sa, _STOOL_AT[0], _STOOL_AT[1], dict(p, thingFlips=c1.get("flips")))
    c5 = A.thing_click(sa, _CAKE_AT[0], _CAKE_AT[1], dict(p, keepThings=True))
    c6 = A.thing_click(sa, _CAKE_AT[0], _CAKE_AT[1], dict(p, removeStands=False))
    c7 = A.thing_click(sa, "x", None, dict(p))
    cake_stays, cake_goes = list(_CAKE_AT) + [1], list(_CAKE_AT) + [0]
    if not (c1["hit"] and c1["kept"] is True and c1["kind"] == "drawn" and c1["flips"] == [cake_stays]):
        bad.append(f"a click on the cake: it is hit, it stays, the list holds its point, which says 'it stays': {c1}")
    if not (c2["hit"] and c2["kept"] is False and c2["flips"] == []):
        bad.append(f"a second click on the cake (another point of it): it goes again and the list is empty: {c2}")
    if c3["hit"] or c3["reason"] != "none" or c3["flips"] != []:
        bad.append(f"a click on the empty wall hits nothing: {c3}")
    if not (c4["hit"] and c4["kept"] is True and c4["kind"] == "gear" and c4["flips"] == [cake_stays, list(_STOOL_AT) + [1]]):
        bad.append(f"a click on the stool after the cake: gear, it stays, two points: {c4}")
    if not (c5["hit"] and c5["kept"] is False and c5["flips"] == [cake_goes]):
        bad.append(f"with 'keepThings' a click on the cake takes it away, and its point says 'it goes': {c5}")
    # the tick put after the click: the cake is kept by both, the next click on it takes it away - and one more is as never clicked
    c9 = A.thing_click(sa, 0.27, 0.80, dict(p, keepThings=True, thingFlips=[cake_stays]))
    c10 = A.thing_click(sa, _CAKE_AT[0], _CAKE_AT[1], dict(p, keepThings=True, thingFlips=c9.get("flips")))
    if not (c9["hit"] and c9["kept"] is False and c9["flips"] == [[0.27, 0.8, 0]]):
        bad.append(f"a cake kept by a click, then the tick: the next click on it takes it away (one point, 'it goes'): {c9}")
    if not (c10["hit"] and c10["kept"] is True and c10["flips"] == []):
        bad.append(f"...and a click more leaves it to the tick again (no point): {c10}")
    if c6["hit"] or c6["reason"] != "stands_off" or c7["hit"]:
        bad.append(f"without the tick «Стійки» a click is answered 'stands_off'; a broken point hits nothing: {c6} / {c7}")
    if A._active_session.get("base_stale") or full_a["n"] != 1:
        bad.append("a click of the tool computes nothing and changes nothing of the session")
    full = [ENG.THINGS_FLIPS_MAX, [[0.5, 0.01 + 0.0001 * k] for k in range(ENG.THINGS_FLIPS_MAX)]]
    c8 = A.thing_click(sa, _CAKE_AT[0], _CAKE_AT[1], dict(p, thingFlips=full[1]))
    if c8["hit"] or c8["reason"] != "full":
        bad.append(f"with {full[0]} changed things a further one is refused ('full'): hit {c8['hit']}, reason {c8['reason']!r}")
    try:
        A.thing_click("no-such-session", 0.5, 0.5, dict(p))
        bad.append("a click for a session that is gone must be refused")
    except ValueError:
        pass
    # ---- 2. the light preview and Apply: exactly the layer of the old way (a full recompute after every change)
    steps = (("the tick", dict(p, keepThings=True)),
             ("the tick and a click on the stool", dict(p, keepThings=True, thingFlips=[list(_STOOL_AT)])),
             ("a click on the cake", dict(p, thingFlips=[list(_CAKE_AT)])),
             # (only a tone slider moved: the search is taken ready, the things with it)
             ("the stains slider moved after the click on the cake", dict(p, thingFlips=[list(_CAKE_AT)], scuffs=80)),
             ("the tick put after that click", dict(p, keepThings=True, thingFlips=[list(_CAKE_AT) + [1]])),
             ("a click on the empty wall", dict(p, thingFlips=[list(_WALL_AT)])))
    worst = 0.0
    layers = {}
    for label, q in steps:
        before = full_a["n"]
        qa = _quiet(A.recompute_session, sa, dict(q), True, None, True)
        qb = _quiet(B.recompute_session, sb, dict(q), True, None, False)
        if qa["quick"] is not True or qb["quick"] is not False or full_a["n"] != before:
            bad.append(f"{label}: the window gets a light preview (no real frame): quick {qa['quick']} / {qb['quick']}")
        if "slider" in label and "detect" not in qa["stats"].get("reused_stages", []):
            bad.append(f"{label}: the search must be taken ready: {qa['stats'].get('reused_stages')}")
        if qa.get("things") != qb.get("things") or qa.get("things") is None:
            bad.append(f"{label}: the light and the exact answer tell the same about the things: {qa.get('things')} / {qb.get('things')}")
        if not isinstance(qa.get("things"), dict):
            continue                                              # (the rest of the step asks what that answer tells)
        s1, s2 = A._active_session, B._active_session
        col = np.abs(s1["clean_base_small_bgr"].astype(np.int16) - s2["clean_base_small_bgr"].astype(np.int16))
        worst = max(worst, float(col.mean()))
        if col.mean() > 0.6 or np.percentile(col, 99) > 2:
            bad.append(f"{label}: the light preview is far from the exact one (colour mean {col.mean():.2f}, p99 {np.percentile(col, 99):.0f})")
        stays = qa["things"]["kept"] > 0 and "wall" not in label
        seen = cake_in_preview(s1)
        if (seen > 0.1) if stays else (seen < 8.0):
            bad.append(f"{label}: the cake in the light preview is changed by {seen:.1f} levels - it must {'stay as shot' if stays else 'be gone'}")
        oa, ma, sta = _quiet(A.apply_session, sa, 90.0, True, True, 50.0, None, dict(q))
        ob, mb, stb = _quiet(B.apply_session, sb, 90.0, True, True, 50.0)
        if not (np.array_equal(oa, ob) and np.array_equal(ma, mb)):
            bad.append(f"{label}: the applied layer differs from the old way")
        layers[label] = (ob, mb)
        if sta["recomputed"] is not True or full_a["n"] != before + 1:
            bad.append(f"{label}: Apply after a light preview computes the real frame exactly once")
    # only what the change touches is computed: the person and the maps are taken ready, the search is made again;
    # the same values once more: nothing is computed; a later stage alone: the search is taken ready as well
    q1 = _quiet(B.recompute_session, sb, dict(p, thingFlips=[list(_CAKE_AT)]), True, None, False)
    q2 = _quiet(B.recompute_session, sb, dict(p, thingFlips=[list(_CAKE_AT)], mixOn=True, mix=60), True, None, False)
    r1, r2 = q1["stats"].get("reused_stages", []), q2["stats"].get("reused_stages", [])
    if "fg" not in r1 or "maps" not in r1 or "detect" in r1:
        bad.append(f"a clicked thing: the person and the maps are taken ready, the search is made again: {r1}")
    if "detect" not in r2 or "heal" not in r2:
        bad.append(f"the mixer brush moved with a thing kept: the search and the AI fill are taken ready: {r2}")
    # ...and nothing of the plain tick that a kept thing changes is taken ready (the matte the tone stages end at): the window
    # that first showed the plain tick gives the layer of a window opened with the thing kept. Asked with every tone stage on -
    # they are what the outline of a kept thing has to be guarded from.
    strong = dict(p, thingFlips=[list(_CAKE_AT)], scuffs=90, mixOn=True, mix=100, bgNeutral=100, blur=30)
    _quiet(B.recompute_session, sb, dict(strong), True, None, False)
    ob2, mb2, _ = _quiet(B.apply_session, sb, 90.0, True, True, 50.0)
    C = H.make_engine(E, big_sil)
    rc = _quiet(C.start_session, big, 8, dict(strong))
    oc, mc, _ = _quiet(C.apply_session, rc["session_id"], 90.0, True, True, 50.0)
    if not (np.array_equal(oc, ob2) and np.array_equal(mc, mb2)):
        far = np.abs(oc.astype(np.int16) - ob2.astype(np.int16)).max(axis=2)
        bad.append(f"a thing kept in a window that first showed the plain tick: the layer differs from that of a window opened with the thing "
                   f"kept ({int((far > 0).sum())} px, by up to {int(far.max())} levels) - something of the plain tick was taken ready")
    # Apply is given the values of the window: a tick or a click that no recompute has seen yet is in the layer all the same
    # (the window showed the plain tick; then the tick «Предмети» and at once Apply; then a click and at once Apply)
    D = H.make_engine(E, big_sil)
    sd = _quiet(D.start_session, big, 8, dict(p))["session_id"]
    for label, q in steps[:2]:
        if label not in layers:
            continue
        od, md, std = _quiet(D.apply_session, sd, 90.0, True, True, 50.0, None, dict(q))
        if std["recomputed"] is not True or not (np.array_equal(od, layers[label][0]) and np.array_equal(md, layers[label][1])):
            bad.append(f"Apply right after {label}, before any recompute: the layer must be that of the new values, computed for them "
                       f"(recomputed: {std['recomputed']}, the same layer: {bool(np.array_equal(od, layers[label][0]))})")
    sig = ENG._clean_signature
    if sig(dict(p)) == sig(dict(p, keepThings=True)) or sig(dict(p)) == sig(dict(p, thingFlips=[[0.2, 0.3]])) \
            or sig(dict(p, thingFlips=[[0.2, 0.3]])) == sig(dict(p, thingFlips=[[0.2, 0.31]])) \
            or sig(dict(p, thingFlips=[[0.2, 0.3, 1]])) == sig(dict(p, thingFlips=[[0.2, 0.3, 0]])):
        bad.append("the tick 'keepThings', every clicked point and what it says must make the frame out of date")
    off = dict(p, removeStands=False)
    if sig(off) != sig(dict(off, keepThings=True)) or sig(off) != sig(dict(off, thingFlips=[[0.2, 0.3]])):
        bad.append("without 'removeStands' the things must not make the frame out of date")

    # ---- 3. over HTTP, the way the window asks
    note = ""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from fastapi.testclient import TestClient
    except Exception:
        TestClient = None
        note = "; HTTP part SKIPPED (pip install httpx)"
    if TestClient is not None:
        srv = H.load_server()
        keep_engine = srv.ENGINE, srv.ENGINE_ERROR
        real_out = sys.stdout
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
        try:
            srv.ENGINE, srv.ENGINE_ERROR = H.make_engine(E, sil), None
            with TestClient(srv.app, base_url=SRV_URL) as client:
                params = dict(base, removeStands=True)
                meta = json.dumps({"width": w, "height": h, "channels": 3, "bitDepth": 8, "hasSelection": False, "jobId": "t", "params": params}).encode("utf-8")
                j0 = client.post("/session/start", content=struct.pack("<I", len(meta)) + meta + np.ascontiguousarray(frame).tobytes()).json()
                ask = lambda at, pr, sid=None: client.post("/session/thing", json=dict(session_id=sid or j0["session_id"], x=at[0], y=at[1], params=pr))  # noqa: E731
                j1 = ask(_CAKE_AT, params).json()
                j2 = ask(_WALL_AT, params).json()
                j3 = ask(_CAKE_AT, params, sid="gone")
                j4 = ask(_CAKE_AT, dict(params, keepThings=True)).json()    # (the tick was put and no recompute came yet)
                if (j0.get("things") or {}).get("free") != 1 or not (j1.get("ok") and j1.get("hit") and j1.get("kept") is True and j1.get("flips") == [list(_CAKE_AT) + [1]]):
                    bad.append(f"HTTP: /session/start tells of the things, /session/thing answers a click on the cake: {j0.get('things')} / {j1}")
                if not (j4.get("hit") and j4.get("kept") is False):
                    bad.append(f"HTTP: a click is judged by the values the window sends with it - with the tick «Предмети» a click on the cake takes it away: {j4}")
                if j2.get("hit") is not False or j2.get("reason") != "none" or j3.status_code != 500 or "error" not in j3.json():
                    bad.append(f"HTTP: a click on the wall hits nothing; a session that is gone is refused: {j2} / {j3.status_code}")
                if isinstance(j1.get("flips"), list):
                    jr = client.post("/session/recompute", json=dict(session_id=j0["session_id"], params=dict(params, thingFlips=j1["flips"]), preserve_edits=True)).json()
                    if (jr.get("things") or {}).get("kept") != 1 or jr["things"].get("flips") != 1:
                        bad.append(f"HTTP: /session/recompute with the clicked point keeps the cake and says so: {jr.get('things')}")
        finally:
            sys.stdout.close()
            sys.stdout = real_out
            srv.ENGINE, srv.ENGINE_ERROR = keep_engine
    report("click", not bad,
           f"the window is told about the things when it opens; a click of the tool «Предмет» names the piece under it and gives the points to send "
           f"(the cake stays, a second click takes that back, the stool is gear, the wall is nothing, without «Стійки» nothing is asked, "
           f"a cake kept by a click stays when the tick is put after it, "
           f"{ENG.THINGS_FLIPS_MAX} changed things are the limit) and computes nothing; the light preview shows the thing kept or gone "
           f"(mean {worst:.2f} from the exact one), Apply gives the layer of a full recompute and computes the frame once; a clicked thing "
           f"costs the search again, never the person or the maps, and the window that showed the plain tick first gives the layer of one "
           f"opened with the thing kept{note}"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


# The rules of 4.15.0 for what stands at the border, switched off (constants of the engine): the former way.
_BORDER_OFF = dict(GEAR_BLACK_DEEP=-1.0, GEAR_BLACK_PURE=-1.0, GEAR_HULL_MAX=0.0, GEAR_FLOOR_MAX=0.0, GEAR_LIGHT_OVER=0.0)


def _curtain_frame(w=1500, h=2000):
    """
    What is too large for the network (4.14.0). On a plain studio frame with grain:
      curtain  a black curtain at the left border, 12 % of the width, with a top that hangs wider (15 %); the wall
               beside that top lies in the shade of the corner of the room - nearly as dark as the curtain;
      band     a soft-edged shadow band that runs from the middle of the frame into the curtain;
      strip    a black strip at the right border, 4.5 % of the width: tall, but thin;
      stand    a black stand with a foot.
    Returns (frame, silhouette 1024, parts: float maps and the bool map 'person').
    """
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=37)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5

    def line(p0, p1, thick):
        m = np.zeros((h, w), np.float32)
        cv2.line(m, (int(p0[0] * w), int(p0[1] * h)), (int(p1[0] * w), int(p1[1] * h)), 1.0, thick, cv2.LINE_AA)
        return m

    def poly(pts):
        m = np.zeros((h, w), np.float32)
        cv2.fillPoly(m, [np.array([(int(x * w), int(y * h)) for x, y in pts], np.int32)], 1.0, cv2.LINE_AA)
        return m

    hard = lambda m: cv2.GaussianBlur(m, (0, 0), 1.5)  # noqa: E731
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    shade = 1.0 - 0.88 * np.clip((0.36 - xx / w) / 0.12, 0.0, 1.0) * np.clip((0.16 - yy / h) / 0.05, 0.0, 1.0)
    parts = dict(
        curtain=hard(poly([(0.0, 0.0), (0.15, 0.0), (0.12, 0.10), (0.12, 0.52), (0.0, 0.56)])),
        band=hard(poly([(0.0, 0.30), (0.40, 0.335), (0.40, 0.375), (0.0, 0.36)])),
        strip=hard(poly([(0.955, 0.10), (1.0, 0.10), (1.0, 0.50), (0.955, 0.50)])),
        stand=hard(np.maximum(line((0.84, 0.28), (0.84, 0.80), 12), line((0.84, 0.80), (0.79, 0.83), 10))),
    )
    f = img.astype(np.float32) * cv2.GaussianBlur(shade, (0, 0), 12.0)[..., None]
    for name, gone in (("band", 0.40), ("curtain", 0.97), ("strip", 0.97), ("stand", 0.94)):
        f *= (1.0 - gone * parts[name])[..., None]
    f += np.random.default_rng(38).normal(0.0, 1.6, (h, w, 1)).astype(np.float32)   # the grain of the camera
    f[person] = img[person]
    parts["person"] = person
    return np.clip(f, 0, 255).astype(np.uint8), sil, parts


def check_bigfill():
    """
    What is too large for the network gets the wall beside it, continued ("bigFill", BIG_FILL_THICK of engine.py),
    and a black thing at the border is marked whole (GEAR_BLACK_L). The owner's 0Q5A3534 and 0Q5A2507 in 4.12.0:
    in place of a black curtain the real network painted a column 11..22 levels lighter than the wall beside it,
    and the top of the curtain, wider than the strip it was looked for in, stayed as a black block.
    The stand-in network of this check (H.LightLama) paints lighter than what it sees, as the real one did.
    """
    bad = []
    w, h = 1500, 2000
    frame, sil, parts = _curtain_frame(w, h)
    xx = np.mgrid[0:h, 0:w][1]
    grown = lambda m, k: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0  # noqa: E731
    shrunk = lambda m, k: cv2.erode(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0  # noqa: E731
    gray = lambda im: im.astype(np.float32).mean(axis=2)  # noqa: E731
    top = (parts["curtain"] > 0.5) & (xx > 0.125 * w)    # the part of the top that hangs beyond the strip
    off_band = (parts["band"] > 0.5) & (parts["curtain"] < 0.01) & ~grown(parts["curtain"] > 0.5, 61)

    # ---- the mask ----
    def marked(**consts):
        eng = H.make_engine(E, sil)
        for name_c, value_c in consts.items():
            setattr(eng, name_c, value_c)
        fg, core = eng._clean_fg_mask(np.clip(sil * 255, 0, 255).astype(np.uint8), w, h, 70.0)
        _, rem, _, _ = eng._compute_protection_maps_small(frame, fg, core, 80.0, False, True, smoke_auto=True, gear_body=True, smoke_faint=True)
        up = cv2.resize(rem, (w, h), interpolation=cv2.INTER_LINEAR) > 100
        return {"curtain": float(up[parts["curtain"] > 0.5].mean()), "top": float(up[top].mean()), "strip": float(up[parts["strip"] > 0.5].mean()),
                "stand": float(up[parts["stand"] > 0.5].mean()), "band": float(up[off_band].mean())}

    said = lambda d: ", ".join(f"{k} {v * 100:.0f}%" for k, v in d.items())  # noqa: E731
    # (the former way: the rules of 4.14.0 and of 4.15.0 for what is black off - see _BORDER_OFF; `near`: the rule by
    #  itself - near the border what is black outright is followed by another one as well, see GEAR_HULL_MAX)
    was, now, near = marked(GEAR_BLACK_L=-1.0, **_BORDER_OFF), marked(), marked(GEAR_BLACK_REACH=0.002, GEAR_HULL_MAX=0.0)
    if was["top"] > 0.2 or was["curtain"] < 0.5:
        bad.append(f"the frame of this check must be one where the former way leaves the wide top of the curtain unmarked: {said(was)}")
    if min(now["curtain"], now["top"], now["strip"], now["stand"]) < 0.97 or now["band"] > 0.02:
        bad.append(f"the whole curtain, with its wide top, the strip and the stand must be marked for removal, the shadow band not: {said(now)}")
    if near["top"] > 0.5:
        bad.append(f"the rest of a black thing is looked for near what was marked, no further (GEAR_BLACK_REACH): with a reach of 0.2% the top is marked {near['top'] * 100:.0f}%")

    # the rule itself: never the person, never beyond the reach, never a black backdrop
    eng0 = H.make_engine(E, sil)
    L = np.full((200, 600), 120.0, np.float32)
    L[:, :60] = 3.0                      # a black thing, 60 px wide and marked up to x = 24...
    L[80:120, 60:200] = 3.0              # ...with a long arm; a person in black stands in it (x = 150..170)
    row_mid = np.full((200, 1), 120.0, np.float32)
    mark = np.zeros((200, 600), np.uint8)
    mark[:, :24] = 1
    fg_s = np.zeros((200, 600), np.float32)
    fg_s[80:120, 150:170] = 1.0
    none = np.zeros((200, 600), bool)
    whole = eng0._whole_black_thing(L, row_mid, mark, fg_s, np.zeros_like(fg_s), none)
    reach = int(round(eng0.GEAR_BLACK_REACH * 600))      # 48: what is marked and 48 px on - or, along the border,
    zone = 2 * reach                                     # twice the strip (96 px), since 4.15.0
    if not (whole[:, :60].all() and whole[80:120, 60:zone - 2].all() and not whole[:, zone + 2:].any()):
        bad.append("the whole black thing: what is black, hangs together with a marked piece and lies within the reach - along the "
                   f"border: within twice the strip - is taken, and nothing further (zone {zone} px: taken to "
                   f"x={int(np.flatnonzero(whole.any(axis=0)).max())})")
    eng0.GEAR_BLACK_REACH = 0.5
    far = eng0._whole_black_thing(L, row_mid, mark, fg_s, np.zeros_like(fg_s), none)
    if not far[80:120, 60:150].all() or far[:, 150:].any():
        bad.append("with a reach that covers it, the arm of the black thing must be taken up to the person, and nothing of the person "
                   "or behind the person")
    eng0.GEAR_BLACK_MAX = 0.10           # (thing and arm, up to the person, are 13% of this frame)
    if int(eng0._whole_black_thing(L, row_mid, mark, fg_s, np.zeros_like(fg_s), none).sum()) != int(mark.sum()):
        bad.append("black that hangs together over more of the frame than GEAR_BLACK_MAX is a backdrop, not a thing: it must be left as it was marked")

    # ---- the result ----
    base = dict(H.STD, speedMode="quality", spots=0, scuffs=0, blur=0, cycCurve=0, seamOn=False, smokeOn=False, removeStands=True)

    def run(consts=None, **over):
        eng = H.make_engine(E, sil)
        eng.lama_sess = H.LightLama()
        for name_c, value_c in (consts or {}).items():
            setattr(eng, name_c, value_c)
        out, st = _quiet(eng.process, frame, 8, dict(base, **over))
        return gray(_comp(frame, out)), st, eng.lama_sess.calls, out

    def beside(g, part, k_in):
        """Row by row, over rows of plain wall: the middle of the place against the wall beside it (5 / 50 / 95 %)."""
        m = parts[part] > 0.5
        inner = shrunk(m, k_in)
        ring = grown(m, 121) & ~grown(m, 41) & ~grown(parts["person"], 41)
        d = []
        for y in list(range(int(0.20 * h), int(0.27 * h), 4)) + list(range(int(0.40 * h), int(0.49 * h), 4)):
            a, b = inner[y], ring[y]
            if a.sum() >= 5 and b.sum() >= 5:
                d.append(float(np.median(g[y][a]) - np.median(g[y][b])))
        return np.percentile(d, [5, 50, 95]), inner, ring

    def grain(g, zone):
        fine = (g - cv2.GaussianBlur(g, (0, 0), 2.0))[zone]
        return 1.4826 * float(np.median(np.abs(fine - np.median(fine))))

    def band_left(g):
        """How much of the depth of the shadow band is left where the curtain hung, next to the border of the frame."""
        xs, xw = slice(10, int(0.04 * w)), slice(int(0.16 * w), int(0.20 * w))
        there = float(g[int(0.22 * h):int(0.26 * h), xs].mean() - g[int(0.315 * h):int(0.345 * h), xs].mean())
        wall = float(g[int(0.22 * h):int(0.26 * h), xw].mean() - g[int(0.345 * h):int(0.360 * h), xw].mean())
        return there / max(wall, 1e-6)

    g_on, st_on, calls_on, out_on = run()
    g_off, st_off, calls_off, _ = run(bigFill=False)
    q_on, inner, ring = beside(g_on, "curtain", 25)
    q_off = beside(g_off, "curtain", 25)[0]
    s_on = beside(g_on, "strip", 15)[0]
    if q_off[1] < 10.0:
        bad.append(f"the frame of this check must be one where the stand-in network paints the place of the curtain too light: {q_off[1]:+.1f} levels")
    if abs(q_on[1]) > 4.0 or q_on[2] > 6.0 or q_on[0] < -14.0:
        bad.append(f"where the curtain hung the wall must be the wall beside it: {q_on[0]:+.1f} / {q_on[1]:+.1f} / {q_on[2]:+.1f} levels against it (rows 5 / 50 / 95%)")
    big = st_on.get("big_fill")
    if not big or big.get("pieces") != 1 or not (0.05 < big.get("share", 0) < 0.10) or "big_fill" in st_off:
        bad.append(f"the answer must say what was too large for the network, and only when there was such a thing: {big}; with bigFill off: {st_off.get('big_fill')}")
    if not calls_on < calls_off:
        bad.append(f"the network must not be asked for what it is not trusted with: {calls_on} tiles against {calls_off} with bigFill off")
    if s_on[1] < 10.0:
        bad.append(f"the thin strip is the network's: its place must carry the mark of the stand-in ({s_on[1]:+.1f} levels against the wall beside it)")
    # the top, where the wall beside the curtain is dark: as dark as that wall, neither black nor light
    top_in, top_wall = np.zeros((h, w), bool), np.zeros((h, w), bool)
    top_in[int(0.01 * h):int(0.05 * h), 10:int(0.11 * w)] = True
    top_wall[int(0.01 * h):int(0.05 * h), int(0.18 * w):int(0.22 * w)] = True
    top_on, top_ref, top_off = float(g_on[top_in].mean()), float(g_on[top_wall].mean()), float(g_off[top_in].mean())
    if abs(top_on - top_ref) > 8.0 or top_off - top_ref < 20.0:
        bad.append(f"the dark top: the place {top_on:.0f}, the wall beside it {top_ref:.0f} (the stand-in alone paints {top_off:.0f})")
    # the shadow band goes on to the border of the frame; the tone is carried along the rows
    band_on = band_left(g_on)
    g_iso, _, _, _ = run(consts=dict(BIG_FILL_SQUEEZE=1))
    q_iso, band_iso = beside(g_iso, "curtain", 25)[0], band_left(g_iso)
    if band_on < 0.4:
        bad.append(f"a shadow that runs into the curtain must go on to the border of the frame: {band_on * 100:.0f}% of its depth is left there")
    if band_iso > 0.2 or abs(q_iso[1]) < 6.0:
        bad.append(f"the frame of this check must tell a fill that is carried along the rows from one that is not: without it the band keeps {band_iso * 100:.0f}% "
                   f"and the place is {q_iso[1]:+.1f} levels off")
    # grain: as much as the wall beside the place has, times the grain slider (90 in these runs); none at 0
    gr_on = grain(g_on, inner) / max(grain(g_on, ring), 1e-6)
    g_nog, g_low = run(grain=0)[0], run(grain=30)[0]
    gr_nog = grain(g_nog, inner) / max(grain(g_nog, ring), 1e-6)
    gr_low = grain(g_low, inner) / max(grain(g_low, ring), 1e-6)
    if not 0.6 < gr_on < 1.5 or gr_nog > 0.3:
        bad.append(f"the new wall must have the grain of the wall beside it: {gr_on * 100:.0f}% of it (grain slider at 0: {gr_nog * 100:.0f}%)")
    if not 0.2 * gr_on < gr_low < 0.55 * gr_on:
        bad.append(f"the grain slider is the user's word for the new wall too: at 30 it must have about a third of what it has at 90, "
                   f"it has {gr_low * 100:.0f}% against {gr_on * 100:.0f}% of the grain of the wall beside it")
    # nothing too large: nothing is said, nothing changes
    for label, over in (("without 'remove the stands'", dict(removeStands=False)),):
        g_a, st_a, _, out_a = run(**over)
        _, st_b, _, out_b = run(bigFill=False, **over)
        if "big_fill" in st_a or not np.array_equal(out_a, out_b):
            bad.append(f"{label} nothing is too large for the network: the switch must change nothing ({st_a.get('big_fill')})")
    # the reduced copy of the window decides as the real frame does (the depth is meant in real pixels)
    k = 0.4
    small = cv2.resize(frame, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
    eng_s = H.make_engine(E, sil)
    eng_s.lama_sess = H.LightLama()
    _, st_s = _quiet(eng_s.process, small, 8, dict(base, speedMode="fast"), render_scale=k)
    eng_s = H.make_engine(E, sil)
    eng_s.lama_sess = H.LightLama()
    _, st_1 = _quiet(eng_s.process, small, 8, dict(base, speedMode="fast"))
    if not st_s.get("big_fill") or st_s["big_fill"].get("pieces") != 1 or "big_fill" in st_1:
        bad.append(f"a reduced copy of the frame must decide as the frame does: {st_s.get('big_fill')}; the same copy taken for a frame of its own: {st_1.get('big_fill')}")
    # the stage cache keeps the two apart: the switch repeats the repair, a second call with the same takes it ready
    cache: dict = {}
    fg_raw = np.clip(sil * 255.0, 0, 255).astype(np.uint8)
    eng_c = H.make_engine(E, sil)
    eng_c.lama_sess = H.LightLama()
    for step, on in enumerate((True, False, True, True)):
        a, sa = _quiet(eng_c.process, frame, 8, dict(base, bigFill=on), cached_fg_raw_1024=fg_raw, stage_cache=cache)
        b, _ = _quiet(eng_c.process, frame, 8, dict(base, bigFill=on), cached_fg_raw_1024=fg_raw)
        ready = "heal" in sa.get("reused_stages", [])
        if not np.array_equal(a, b) or ready != (step == 3) or ("big_fill" in sa) != on:
            bad.append(f"the stage cache, call {step + 1} (bigFill {on}): same as a fresh computation {np.array_equal(a, b)}, "
                       f"repair taken ready {ready}, big_fill said {'big_fill' in sa}")
    report("bigfill", not bad,
           f"a black curtain at the border, wider at the top than the strip it is looked for in, is marked whole (the former way: {was['top'] * 100:.0f}% of the top); "
           f"its place gets the wall beside it, continued: {q_on[1]:+.1f} levels against that wall where the stand-in network alone paints {q_off[1]:+.1f}, "
           f"the dark top {top_on:.0f} beside {top_ref:.0f} (the network: {top_off:.0f}), a shadow band goes on to the border ({band_on * 100:.0f}% of its depth), "
           f"grain {gr_on * 100:.0f}% of the wall's ({gr_low * 100:.0f}% with the grain slider at 30 instead of 90); {calls_on} tiles instead of {calls_off}; "
           f"a thin strip stays the network's; the reduced copy decides alike"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def _border_frame(w=1500, h=2000):
    """
    What stands at the border, and what lies along the person (4.15.0) - the owner's 0Q5A3610 drawn: a wall as
    dark as his (grey 10..13) over a lit floor.
      body     the black body of a softbox at the left border; it reaches the border above and below the...
      face     ...lit side of the softbox: a light strip BETWEEN the body and the border;
      base     its black base lower down, wider than the strip things are looked for in (`far`: what of it lies
               beyond that strip and the rims);
      leg      a thin dark leg of the stand, running out over the floor;
      parquet  the floor beyond the sheet, at the left border: the colour of wood, planks, a sharp edge (`paper`:
               the sheet beside it);
      pool     a pool of warm light at the right border: the same colour, but it fades;
      bench    a wooden bench the person leans on: it reaches the right border AND the person;
      flag     a black flag at the right border, with a light
      panel    right beside it, on the side of the frame - not between the flag and the border: light gear that
               hangs together with a taken thing;
      pole     a thin dark pole that stands free, 6% of the width from the right border (`behind`: the wall
               between it and the border);
      strap    a dark strip along the outer side of a leg of the person, half under the protected band;
      stain    a light streak that touches the band of the other leg and reaches out from it, and
      crumb    a dark crumb a little way off that leg;
      grit     a dark speck right beside that leg, 4..6 px from its protected band: dust, though the search marks
               it with the same rim as the strap;
      joint    the joint of the floor, which the drawn frame has anyway: the piece of it between the two legs.
    Returns (frame, silhouette 1024, parts: bool maps).
    """
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=43)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    f = img.astype(np.float32)
    # the wall: grey 13 in the middle, 10 at the borders - with the grain of a camera put back (the floor keeps its own)
    wall_rows = slice(0, int(0.615 * h))
    f[wall_rows] = f[wall_rows] * 0.085 + np.random.default_rng(44).normal(0.0, 1.1, (int(0.615 * h), w, 1)).astype(np.float32)
    cx = int(w * 0.5)

    def poly(pts):
        m = np.zeros((h, w), np.float32)
        cv2.fillPoly(m, [np.array([(int(round(x * w)), int(round(y * h))) for x, y in pts], np.int32)], 1.0, cv2.LINE_AA)
        return m

    def line(p0, p1, thick):
        m = np.zeros((h, w), np.float32)
        cv2.line(m, (int(p0[0] * w), int(p0[1] * h)), (int(p1[0] * w), int(p1[1] * h)), 1.0, thick, cv2.LINE_AA)
        return m

    hard = lambda m: cv2.GaussianBlur(m, (0, 0), 1.5)  # noqa: E731
    maps = dict(
        body=hard(poly([(0.0, 0.0), (0.10, 0.0), (0.10, 0.40), (0.06, 0.46), (0.0, 0.46), (0.0, 0.33), (0.04, 0.33), (0.04, 0.06), (0.0, 0.06)])),
        face=hard(poly([(0.0, 0.06), (0.04, 0.06), (0.04, 0.33), (0.0, 0.33)])),
        base=hard(poly([(0.0, 0.50), (0.14, 0.50), (0.14, 0.60), (0.0, 0.60)])),
        leg=hard(line((0.03, 0.60), (0.14, 0.685), 10)),
        parquet=hard(poly([(0.0, 0.76), (0.11, 0.76), (0.11, 0.90), (0.0, 0.97)])),
        bench=hard(poly([(0.545, 0.685), (1.0, 0.685), (1.0, 0.72), (0.545, 0.72)])),
        flag=hard(poly([(0.89, 0.10), (1.0, 0.10), (1.0, 0.44), (0.89, 0.44)])),
        panel=hard(poly([(0.85, 0.14), (0.89, 0.14), (0.89, 0.40), (0.85, 0.40)])),
        pole=hard(line((0.93, 0.50), (0.93, 0.60), 10)),
    )
    # the lit side of the softbox and the light panel, then the black things over them
    for name in ("face", "panel"):
        f = f * (1.0 - maps[name])[..., None] + np.float32([66.0, 64.0, 62.0]) * maps[name][..., None]
    for name in ("body", "base", "leg", "flag", "pole"):
        f *= (1.0 - 0.97 * maps[name])[..., None]
    # wood: the parquet (planks) and the bench
    planks = 1.0 - 0.22 * (np.mod(xx * 0.6 + yy, 26.0) < 2.0)
    wood = np.float32([98.0, 70.0, 36.0])[None, None, :] * planks[..., None]
    for name in ("parquet", "bench"):
        f = f * (1.0 - maps[name])[..., None] + wood * maps[name][..., None]
    # a pool of warm light at the right border: it fades
    glow = np.exp(-(((xx - w) / (0.05 * w)) ** 2 + ((yy - 0.87 * h) / (0.035 * h)) ** 2))
    f += glow[..., None] * np.float32([34.0, 16.0, -8.0])
    # along the person: a strap beside the right leg, a stain and a crumb beside the left one
    # (at this size the protected band reaches 6 px beyond a leg; the rule asks about the 9 px after that)
    x_leg_r, x_leg_l = cx + int(w * 0.045), cx - int(w * 0.045)
    strap = np.zeros((h, w), np.float32)
    strap[int(0.7325 * h):int(0.775 * h), x_leg_r - 4:x_leg_r + 16] = 1.0   # (it ends well above the joint of the floor)
    stain = np.zeros((h, w), np.float32)
    stain[int(0.765 * h) - 5:int(0.765 * h) + 5, x_leg_l - 62:x_leg_l - 7] = 1.0
    crumb = np.zeros((h, w), np.float32)
    cv2.circle(crumb, (x_leg_l - 40, int(0.845 * h)), 5, 1.0, -1, cv2.LINE_AA)
    y_grit = int(0.82 * h)                              # (between the joint of the floor and the crumb)
    x_edge = int(np.flatnonzero(person[y_grit, x_leg_l - 40:x_leg_l + 40])[0]) + x_leg_l - 40
    grit = np.zeros((h, w), np.float32)
    cv2.circle(grit, (x_edge - 15, y_grit), 3, 1.0, -1, cv2.LINE_AA)   # (its near side 12 px from the leg, the band reaches 6..8)
    for m in (strap, crumb, grit):
        f *= (1.0 - 0.55 * hard(m))[..., None]
    f *= (1.0 + 0.30 * hard(stain))[..., None]         # (a light stain: a dark one next to a leg reads as its shadow)
    f[person] = img[person]
    parts = {k: v > 0.5 for k, v in maps.items()}
    parts.update(person=person, strap=(strap > 0.5) & ~person & (xx > x_leg_r + 8), stain=stain > 0.5, crumb=crumb > 0.5, grit=grit > 0.5, pool=glow > 0.5)
    parts["far"] = parts["base"] & (xx > 0.118 * w)
    parts["behind"] = (xx > 0.95 * w) & (yy > 0.51 * h) & (yy < 0.59 * h)
    parts["edge"] = (np.abs(yy - 0.76 * h) <= 8) & (xx > 0.01 * w) & (xx < 0.10 * w)   # the upper edge of the parquet
    parts["paper"] = (xx > 0.16 * w) & (xx < 0.22 * w) & (yy > 0.82 * h) & (yy < 0.90 * h)
    parts["wood"] = parts["parquet"] & (yy > 0.82 * h) & (yy < 0.90 * h) & (xx < 0.09 * w)
    ys = int(0.80 * h)
    gap = np.zeros((h, w), bool)
    gap[ys - 1:ys + 2, cx - int(w * 0.012) + 3:cx + int(w * 0.012) - 3] = True
    parts["joint"] = gap
    return np.clip(f, 0, 255).astype(np.uint8), sil, parts


def _foot_frame(w=1500, h=2000):
    """
    The foot of a stand on a dark floor (4.15.0) - the right border of the owner's 0Q5A3411 drawn: a backdrop of
    grey 11, light falling in over the right border and fading, and a thin black leg that comes in over that border
    and ends in the dark, 9.5% of the width from it. Where the light is, the leg is "thin and dark" against the
    backdrop; at its end it is not (`tip`). Returns (frame, silhouette 1024, parts: bool maps).
    """
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=47)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lit = np.exp(-(((xx - w) / (0.16 * w)) ** 2 + ((yy - 0.60 * h) / (0.075 * h)) ** 2))
    f = np.repeat((11.0 + 10.0 * lit)[..., None], 3, axis=2) + np.random.default_rng(48).normal(0.0, 1.1, (h, w, 1)).astype(np.float32)
    leg = np.zeros((h, w), np.float32)
    cv2.line(leg, (w - 1, int(0.60 * h)), (int(0.905 * w), int(0.735 * h)), 1.0, 12, cv2.LINE_AA)
    leg = cv2.GaussianBlur(leg, (0, 0), 1.5)
    f *= (1.0 - 0.97 * leg)[..., None]
    f[person] = img[person]
    parts = dict(leg=(leg > 0.5) & (yy < 0.645 * h), tip=(leg > 0.5) & (yy > 0.70 * h))
    return np.clip(f, 0, 255).astype(np.uint8), sil, parts


def _highkey_frame(w=1500, h=2000):
    """
    A lamp at the side of a high-key frame (4.23.0) - the owner's 0Q5A0942 drawn: wall and floor at L 250, the
    person of the drawn studio frame, and
      softbox  at the left border a strip softbox seen from behind - dark grey cloth (95..125 of 255), slanted, cut
               by the frame - with a light
      logo     on it;
      grid     under it, at the border, the folded honeycomb grid of the lamp - black - and from it
      leg      the black leg of the stand, running out over the floor, and its
      foot;
      flag     a black flag at the right border;
      free     a dark grey panel that stands apart from the flag, 3 % of the width into the frame, with edges of
               its own (a stool, a box - a thing of the scene). (It first stood 1 % from the flag: there its edges
               are one group with the flag's, the group reaches the border, and the panel goes with the flag -
               in that frame only the cast shadow under the two kept it, by GEAR_DARK_LEAK. A dark thing right
               against taken gear at the border is the program's limit, named in the manual.)
      shade    a cast shadow under the flag that runs to the right border: as dark as the cloth of the softbox,
               ONE hard edge (above), fading downwards.
    The silhouette is that of _border_frame (the same drawn person). Returns (frame, parts: bool maps).
    """
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=43)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    f = img.astype(np.float32)
    back = cv2.dilate(person.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0
    f[back] = 235.0 + 0.1 * f[back]                       # the backdrop: 150..172 of the drawn frame -> 250..252

    def poly(pts):
        m = np.zeros((h, w), np.float32)
        cv2.fillPoly(m, [np.array([(int(round(x * w)), int(round(y * h))) for x, y in pts], np.int32)], 1.0, cv2.LINE_AA)
        return m

    def line(p0, p1, thick):
        m = np.zeros((h, w), np.float32)
        cv2.line(m, (int(p0[0] * w), int(p0[1] * h)), (int(p1[0] * w), int(p1[1] * h)), 1.0, thick, cv2.LINE_AA)
        return m

    hard = lambda m: cv2.GaussianBlur(m, (0, 0), 1.5)  # noqa: E731
    maps = dict(
        softbox=hard(poly([(0.0, 0.10), (0.17, 0.11), (0.06, 0.60), (0.0, 0.61)])),
        logo=hard(poly([(0.045, 0.30), (0.065, 0.30), (0.055, 0.38), (0.035, 0.38)])),
        grid=hard(poly([(0.0, 0.612), (0.055, 0.605), (0.045, 0.70), (0.0, 0.71)])),
        leg=hard(line((0.03, 0.66), (0.17, 0.86), 10)),
        foot=hard(poly([(0.0, 0.77), (0.05, 0.77), (0.06, 0.81), (0.0, 0.82)])),
        flag=hard(poly([(0.965, 0.28), (1.0, 0.28), (1.0, 0.553), (0.965, 0.553)])),
        free=hard(poly([(0.865, 0.31), (0.935, 0.31), (0.935, 0.51), (0.865, 0.51)])),
    )
    # the shadow: a hard edge above (y = 0.56 h), fading away over 7% of the height below it
    shade = np.clip((yy - 0.56 * h) / 3.0, 0.0, 1.0) * np.clip(1.0 - (yy - 0.56 * h) / (0.07 * h), 0.0, 1.0) * (xx > 0.80 * w)
    f *= (1.0 - 0.55 * shade)[..., None]
    cloth = 110.0 + 15.0 * np.sin(xx / (0.02 * w)) * np.sin(yy / (0.05 * h))       # the folds of the cloth, soft
    f = f * (1.0 - maps["softbox"])[..., None] + (cloth * maps["softbox"])[..., None] * np.float32([1.01, 1.0, 0.98])
    f = f * (1.0 - maps["logo"])[..., None] + 215.0 * maps["logo"][..., None]
    f = f * (1.0 - maps["free"])[..., None] + np.float32([112.0, 110.0, 108.0]) * maps["free"][..., None]
    for name in ("grid", "leg", "foot", "flag"):
        f = f * (1.0 - maps[name])[..., None] + np.float32([9.0, 9.0, 10.0]) * maps[name][..., None]
    f += np.random.default_rng(47).normal(0.0, 1.0, (h, w, 1)).astype(np.float32)
    parts = {k: cv2.erode((v > 0.9).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0 for k, v in maps.items() if k not in ("leg", "logo")}
    parts["leg"] = maps["leg"] > 0.9
    parts["softbox"] &= ~(maps["logo"] > 0.02)
    parts["shade"] = (shade > 0.5) & (xx > 0.82 * w) & (xx < 0.94 * w)
    parts["wall"] = (xx > 0.22 * w) & (xx < 0.28 * w) & (yy > 0.15 * h) & (yy < 0.55 * h)
    parts["person"] = cv2.erode(person.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    return np.clip(f, 0, 255).astype(np.uint8), parts


def check_border():
    """
    At the border the whole of a thing goes, the floor beyond the sheet goes, and what lies along the person is
    the person's (4.15.0; GEAR_HULL_MAX, GEAR_FLOOR_CHROMA, GEAR_BLACK_PURE, PERSON_EDGE_REACH of engine.py). The
    owner's 0Q5A3610 in 4.14.0: the lit side of a softbox stayed and shone into the wall that was continued into
    the place of its body, the far edge of its black base stayed as a dark line on a dark wall, the parquet
    stayed, and the dark rim of a sheer skirt, outside the silhouette, was repainted with the tone of the floor.
    Found on his older frames while that was cured: the end of a lit strip softbox stayed in the air when the
    black flag it crosses went (0Q5A3413), and the black foot of a stand stayed on a dark floor (0Q5A3411).
    4.23.0, his 0Q5A0942: on a high-key frame the grid and the stand of a softbox went and the softbox itself - dark
    grey cloth on a white wall, neither thin nor black nor lighter than the wall - stayed whole (GEAR_DARK_DEPTH).
    """
    bad = []
    w, h = 1500, 2000
    frame, sil, parts = _border_frame(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    gray = lambda im: im.astype(np.float32).mean(axis=2)  # noqa: E731
    warm = lambda im: im[..., 0].astype(np.float32) - im[..., 2].astype(np.float32)  # noqa: E731
    said = lambda d: ", ".join(f"{k} {v * 100:.0f}%" for k, v in d.items())  # noqa: E731
    names = ("body", "face", "base", "far", "leg", "parquet", "flag", "panel", "pool", "bench", "pole", "behind")

    # ---- what is marked for removal ----
    def marked(**consts):
        eng = H.make_engine(E, sil)
        for name_c, value_c in consts.items():
            setattr(eng, name_c, value_c)
        fg, core = eng._clean_fg_mask(np.clip(sil * 255, 0, 255).astype(np.uint8), w, h, 70.0)
        lines = {}
        _, rem, _, _ = eng._compute_protection_maps_small(frame, fg, core, 80.0, False, True, smoke_auto=True, gear_body=True,
                                                          smoke_faint=True, lines_out=lines)
        up = cv2.resize(rem, (w, h), interpolation=cv2.INTER_LINEAR) > 100
        kept = cv2.resize(lines["gear_kept"], (w, h), interpolation=cv2.INTER_LINEAR) > 100
        got = {k: float(up[parts[k]].mean()) for k in names}
        got["kept"] = float(kept[parts["face"] | parts["parquet"]].mean())   # how much of the two is "gear that stays"
        return got

    was, now = marked(**_BORDER_OFF), marked()
    if was["face"] > 0.6 or was["far"] > 0.6 or was["parquet"] > 0.05 or was["panel"] > 0.05:
        bad.append("the frame of this check must be one where the former way leaves the lit side of the softbox, the far edge of its "
                   f"base, the parquet and the light panel beside the flag: {said(was)}")
    if min(now[k] for k in ("body", "face", "base", "far", "leg", "parquet", "flag", "panel", "pole")) < 0.97:
        bad.append("the softbox with its lit side, its base to the far edge, the leg, the flag with the light panel beside it, the pole "
                   f"and the parquet must be marked for removal: {said(now)}")
    if max(now[k] for k in ("pool", "bench", "behind")) > 0.02:
        bad.append("a pool of warm light, a wooden bench the person leans on and the wall behind a pole that stands free must not be "
                   f"marked: {said(now)}")
    if now["kept"] > 0.02:
        bad.append(f"what is taken away is not gear that stays: {now['kept'] * 100:.0f}% of the lit side and the parquet are still protected as gear")
    # each rule by itself
    no_hull, no_black, no_floor = marked(GEAR_HULL_MAX=0.0), marked(GEAR_BLACK_DEEP=-1.0, GEAR_BLACK_PURE=-1.0), marked(GEAR_FLOOR_MAX=0.0)
    no_light = marked(GEAR_LIGHT_OVER=0.0)
    if not (0.05 < no_light["panel"] < 0.9):
        bad.append("the light panel beside the flag must be what the rule for light gear takes whole (GEAR_LIGHT_OVER) - without that rule "
                   f"a part of it goes with the flag, a part stays: {no_light['panel'] * 100:.0f}% of it is marked")
    if no_hull["face"] > 0.6:
        bad.append(f"the lit side must be what the rule 'to the border' takes (GEAR_HULL_MAX): without it {no_hull['face'] * 100:.0f}% of it is marked")
    if no_black["far"] > 0.6:
        bad.append(f"the far edge of the base must be what the rule for black on a dark wall takes: without it {no_black['far'] * 100:.0f}% of it is marked")
    if no_floor["parquet"] > 0.05:
        bad.append(f"the parquet must be what the rule for the floor beyond the sheet takes: without it {no_floor['parquet'] * 100:.0f}% of it is marked")

    # the rules themselves, on drawn maps
    eng0 = H.make_engine(E, sil)
    take = np.zeros((200, 600), bool)
    take[20:120, 30:60] = True           # a thing that reaches the border in one place only...
    take[60:70, 0:30] = True
    take[130:160, 40:50] = True          # ...a pole that stands free...
    for i in range(300):                 # ...and a cable that comes in over the border and runs on, rising
        take[190 - i // 4, i] = True
    cap, rim = int(round(eng0.GEAR_HULL_MAX * 600)), int(round(eng0.GEAR_HULL_RIM * 600))
    hull = eng0._whole_to_border(take)
    if not hull[20:120, :60].all():
        bad.append("to the border: every row of a thing that reaches the border somewhere must be taken from the border to its far side")
    if not hull[30:110, 60:60 + rim].all():
        bad.append(f"to the border: ...and GEAR_HULL_RIM further ({rim} px)")
    stays = np.zeros((200, 600), bool)
    stays[20:120, 63:70] = True          # gear that stays, three pixels beyond the thing
    held = eng0._whole_to_border(take, gear=stays)
    if held[30:110, 63:].any() or not held[30:110, 60:63].all():
        bad.append("to the border: the rim goes up to gear that stays and not into it")
    two = np.zeros((200, 600), bool)
    two[20:40, 0:30] = two[44:60, 0:30] = True         # two things 2% of the height apart...
    two[110:130, 0:30] = two[142:160, 0:30] = True     # ...and two that are 6% apart
    closed = eng0._whole_to_border(two)
    if not closed[40:44, :30].all() or closed[132:140, :30].any():
        bad.append("to the border: rows left out between two rows of a thing are closed when they are few (GEAR_HULL_GAP), not when they are many")
    if hull[130:160, :38].any():
        bad.append("to the border: behind a pole that stands free the wall stays")
    if (hull & ~take)[:, cap + rim + 1:].any():
        bad.append(f"to the border: nothing is added further into the frame than GEAR_HULL_MAX and the rim ({cap} + {rim} px)")
    if not np.array_equal(eng0._whole_to_border(take[:, ::-1])[:, ::-1], hull):
        bad.append("to the border: the right border must be treated like the left one")

    def light_of(x0=40, x1=70, panel_l=70.0, spot=False, gear=True, mirror=False, ask="panel"):
        """
        A flag taken at the left border of a wall of 12, and a panel from x0 to x1 with a black end on its far side:
        how much of the panel goes with it (ask: of its black "end", of the "rim" of 4 px beyond its far side, of
        what lies "beyond" 12 px from it).
        """
        L = np.full((300, 400), 12.0, np.float32)
        L[60:180, x0:x1] = panel_l
        L[100:112, x1:x1 + 12] = 1.0
        if spot:
            L[100:105, x0 + 10:x0 + 15] = 70.0
        taken = np.zeros((300, 400), bool)
        taken[40:200, :40] = True
        edges = np.zeros((300, 400), np.uint8)
        cv2.rectangle(edges, (x0, 60), (x1 - 1, 179), 1, 3)
        if mirror:
            L, taken, edges = (np.ascontiguousarray(m[:, ::-1]) for m in (L, taken, edges))
        n_e, lbl_e, st_e, _ = cv2.connectedComponentsWithStats(edges, connectivity=8)
        lut = np.zeros(n_e, np.float32)
        lut[1:] = 1.0 if gear else 0.0
        z = np.zeros((300, 400), np.float32)
        got = eng0._light_gear_of_thing(taken, lbl_e, st_e, lut, np.ascontiguousarray(L), np.zeros((300, 400), bool),
                                        np.full((300, 1), 12.0, np.float32), z, z)
        got = got[:, ::-1] if mirror else got
        where = {"panel": got[60:180, x0:x1], "end": got[100:112, x1:x1 + 12], "rim": got[70:95, x1 + 1:x1 + 5],
                 "beyond": got[70:95, x1 + 12:]}
        return float(where[ask].mean())

    lights = {"a light panel right beside a taken flag": light_of(), "the same at the right border": light_of(mirror=True),
              "its black end": light_of(ask="end"), "a rim of 4 px beyond it": light_of(ask="rim"),
              "a panel 55 px wide, with what its edges enclose": light_of(40, 95),
              "a panel 10 px away from the flag": light_of(50, 80), "a panel no lighter than the wall": light_of(panel_l=20.0),
              "a dark panel with a speck of light": light_of(panel_l=20.0, spot=True), "a panel that reaches into the frame": light_of(40, 140),
              "gear that may not be taken": light_of(gear=False), "the black end of a panel that stays": light_of(50, 80, ask="end"),
              "12 px beyond the panel": light_of(ask="beyond")}
    if min(list(lights.values())[:5]) < 0.99 or max(list(lights.values())[5:]) > 0.01:
        bad.append("light gear goes with a taken thing at the border when it hangs together with it, has something lighter than the "
                   "backdrop by GEAR_LIGHT_OVER (at least GEAR_LIGHT_MIN of the frame), ends within GEAR_LIGHT_REACH of the border and "
                   f"may be taken - then whole, with its black end and a rim, otherwise not at all: {said(lights)}")

    def dark_of(x0=0, x1=70, panel_l=110.0, dark_to=None, upper_only=False, person=None, gear=True, stand=True, mirror=False, ask="panel"):
        """
        A stand taken at the left border of a white wall (250) and, over it, a dark panel from `x0` to `x1` with an
        outline above, on its far side and below - none at the border, where the frame cuts it; a panel that stands
        away from the border (`x0` > 0) has its whole outline. How much of the panel goes with the stand (ask: of a
        "rim" of 4 px beyond its far side; of what lies "beyond" 12 px from it).
        dark_to: the dark goes on to that column, beyond the outline (a shadow with a line in it); upper_only: only
        the upper third inside the outline is dark; person: the columns beyond the far side that are the person's;
        stand=False: nothing is taken at the border.
        """
        L = np.full((300, 400), 250.0, np.float32)
        L[60:180, x0:(dark_to or x1)] = panel_l
        if upper_only:
            L[100:180, x0:x1] = 240.0
        taken = np.zeros((300, 400), bool)
        if stand:
            taken[180:260, :30] = True
        edges = np.zeros((300, 400), np.uint8)
        for p0, p1 in (((x0, 60), (x1 - 1, 60)), ((x1 - 1, 60), (x1 - 1, 179)), ((x0, 179), (x1 - 1, 179))) + ((((x0, 60), (x0, 179)),) if x0 else ()):
            cv2.line(edges, p0, p1, 1, 3)
        who = np.zeros((300, 400), bool)
        if person:
            who[80:160, x1 + person[0]:x1 + person[1]] = True
        if mirror:
            L, taken, edges, who = (np.ascontiguousarray(m[:, ::-1]) for m in (L, taken, edges, who))
        n_e, lbl_e, st_e, _ = cv2.connectedComponentsWithStats(edges, connectivity=8)
        lut = np.zeros(n_e, np.float32)
        lut[1:] = 1.0 if gear else 0.0
        z = np.zeros((300, 400), np.float32)
        got = eng0._light_gear_of_thing(taken, lbl_e, st_e, lut, np.ascontiguousarray(L), who, np.full((300, 1), 250.0, np.float32), z, z)
        got = got[:, ::-1] if mirror else got
        # (the middle of the panel: the rule for light gear may take the strip along an outline that lies in the dark)
        where = {"panel": got[75:165, x0 + 10:x1 - 12], "rim": got[75:165, x1 + 1:x1 + 5], "beyond": got[75:165, x1 + 12:x1 + 40]}
        return float(where[ask].mean())

    darks = {"a dark grey panel that comes in over the border, on a taken stand": dark_of(), "the same at the right border": dark_of(mirror=True),
             "a rim of 4 px beyond it": dark_of(ask="rim"), "a black one (L 30)": dark_of(panel_l=30.0),
             "a panel that does not reach the border": dark_of(x0=12, x1=82), "a light grey panel (L 200 on 250)": dark_of(panel_l=200.0),
             "a shadow with a line in it (the dark goes on beyond the outline)": dark_of(dark_to=140),
             "an outline with its upper third dark": dark_of(upper_only=True), "a panel that touches the person": dark_of(person=(1, 40)),
             "gear that may not be taken": dark_of(gear=False), "a panel with nothing taken at the border": dark_of(stand=False),
             "a panel that reaches into the frame": dark_of(x1=140), "12 px beyond the panel": dark_of(ask="beyond")}
    if min(list(darks.values())[:4]) < 0.99 or max(list(darks.values())[4:]) > 0.01:
        bad.append("dark gear goes with a taken thing at the border when it hangs together with it, comes in over that border itself, has "
                   "GEAR_DARK_DEPTH of the light of the backdrop missing on at least half of it, ends where its outline ends "
                   "(GEAR_DARK_LEAK), does not touch the person, ends within GEAR_LIGHT_REACH of the border and may be taken - then "
                   f"whole, with a rim, otherwise not at all: {said(darks)}")

    # ...and in a frame: a lamp at the side of a high-key frame (the owner's 0Q5A0942)
    hk, hk_parts = _highkey_frame(w, h)

    def hk_marked(**consts):
        eng = H.make_engine(E, sil)
        for name_c, value_c in consts.items():
            setattr(eng, name_c, value_c)
        fg, core = eng._clean_fg_mask(np.clip(sil * 255, 0, 255).astype(np.uint8), w, h, 70.0)
        lines = {}
        _, rem, _, _ = eng._compute_protection_maps_small(hk, fg, core, 80.0, False, True, smoke_auto=True, gear_body=True,
                                                          smoke_faint=True, lines_out=lines)
        up = cv2.resize(rem, (w, h), interpolation=cv2.INTER_LINEAR) > 100
        got = {k: float(up[v].mean()) for k, v in hk_parts.items() if k != "wall"}
        got["kept"] = float((cv2.resize(lines["gear_kept"], (w, h), interpolation=cv2.INTER_LINEAR) > 100)[hk_parts["softbox"]].mean())
        return got

    hk_now, hk_was = hk_marked(), hk_marked(GEAR_DARK_DEPTH=0.0)
    if min(hk_now[k] for k in ("softbox", "grid", "leg", "foot", "flag")) < 0.97:
        bad.append(f"a dark grey softbox at the border of a high-key frame must go whole, with its stand: {said(hk_now)}")
    if max(hk_now[k] for k in ("free", "shade", "person")) > 0.02:
        bad.append("a dark panel that stands apart from a taken flag (3 % of the width), a cast shadow that runs to the border and the "
                   f"person must not be marked: {said(hk_now)}")
    if hk_now["kept"] > 0.02:
        bad.append(f"the softbox that is taken away is not gear that stays: {hk_now['kept'] * 100:.0f}% of it is still protected as gear")
    if hk_was["softbox"] > 0.3 or hk_was["leg"] < 0.9:
        bad.append("the high-key frame of this check must be one where the former way takes the stand and leaves the softbox: "
                   f"{said(hk_was)}")

    # the black end of a thin thing: the foot of a stand on a floor too dark for "thin and dark" (the owner's 0Q5A3411)
    foot, foot_sil, foot_parts = _foot_frame()

    def foot_marked(**consts):
        eng = H.make_engine(E, foot_sil)
        for name_c, value_c in consts.items():
            setattr(eng, name_c, value_c)
        fh, fw = foot.shape[:2]
        fg, core = eng._clean_fg_mask(np.clip(foot_sil * 255, 0, 255).astype(np.uint8), fw, fh, 70.0)
        _, rem, _, _ = eng._compute_protection_maps_small(foot, fg, core, 80.0, False, True, smoke_auto=True, gear_body=True,
                                                          smoke_faint=True, lines_out={})
        up = cv2.resize(rem, (fw, fh), interpolation=cv2.INTER_LINEAR) > 100
        return {k: float(up[v].mean()) for k, v in foot_parts.items()}

    foot_was, foot_now, foot_grey = foot_marked(**_BORDER_OFF), foot_marked(), foot_marked(GEAR_BLACK_DEEP=-1.0, GEAR_BLACK_PURE=-1.0)
    if foot_was["leg"] < 0.97 or foot_was["tip"] > 0.05:
        bad.append("the frame with the foot of a stand must be one where the former way takes the leg and leaves its end on the dark "
                   f"floor: {said(foot_was)}")
    if min(foot_now.values()) < 0.97:
        bad.append(f"the black end of a thin thing at the border must go with it (the foot of a stand on a dark floor): {said(foot_now)}")
    if foot_grey["tip"] > 0.05:
        bad.append("the end of the leg must be what the rule for black takes (GEAR_BLACK_PURE): without that rule "
                   f"{foot_grey['tip'] * 100:.0f}% of it is marked")

    def end_of(x_end=50, l_end=1.0, x0=0, mirror=False, ask="end", person=None, wall=8.0):
        """
        A black leg (L 1) from `x0` to `x0` + 30 on a wall of 8 (`wall`), taken with its rim, and its end, of L
        `l_end`, on to `x_end`: how much of that end _black_end_at_border takes (ask: of a "rim" of 3 px above it;
        of what lies "beyond" 72 px from the border; of what lies "after" the person). person: the columns of the
        end, counted from where it begins, that belong to the person (with the band).
        """
        L = np.full((300, 400), wall, np.float32)
        L[140:146, x0:x0 + 30] = 1.0
        L[140:146, x0 + 30:x_end] = l_end
        take = np.zeros((300, 400), bool)
        take[135:151, x0:x0 + 30] = True
        who = np.zeros((300, 400), bool)
        if person:
            who[130:156, x0 + 30 + person[0]:x0 + 30 + person[1]] = True
        if mirror:
            L, take, who = L[:, ::-1], take[:, ::-1], who[:, ::-1]
        got = eng0._black_end_at_border(np.ascontiguousarray(take), np.ascontiguousarray(L), np.ascontiguousarray(who))
        got = got[:, ::-1] if mirror else got
        where = {"end": got[140:146, x0 + 32:min(x_end, x0 + 60)], "rim": got[137:140, x0 + 36:x_end - 2], "beyond": got[140:146, 72:x_end],
                 "after": got[140:146, x0 + 30 + (person[1] if person else 0) + 6:x_end]}
        return float(where[ask].mean())

    ends = {"the black end of a taken leg": end_of(), "the same at the right border": end_of(mirror=True), "a rim of 3 px along it": end_of(ask="rim"),
            "a dark-grey end (L 5)": end_of(l_end=5.0), "the end where it is the person's": end_of(person=(2, 26)),
            "black that hangs together with the thing through the person only": end_of(x_end=60, person=(0, 12), ask="after"),
            "a black end beyond GEAR_HULL_MAX of the width": end_of(x_end=120, ask="beyond"),
            "the end of a thing that stands in the middle of the frame": end_of(x_end=200, x0=150),
            "the end on a backdrop that is black itself": end_of(wall=1.0)}
    if min(list(ends.values())[:3]) < 0.99 or max(list(ends.values())[3:]) > 0.01:
        bad.append("the black end of a taken thing goes with it within GEAR_HULL_MAX of the left or right border, with a rim - and nothing "
                   "that is not black, not the person or what only the person joins to the thing, nothing further in and no black "
                   f"backdrop (GEAR_BLACK_MAX): {said(ends)}")

    def black_rest(thing_l, wall_l):
        """A dark thing 80 px wide at the border of a wall, marked up to 24 px: how much of the rest is taken with it."""
        L = np.full((200, 600), wall_l, np.float32)
        L[:, :80] = thing_l
        mark = np.zeros((200, 600), np.uint8)
        mark[:, :24] = 1
        z = np.zeros((200, 600), np.float32)
        return float(eng0._whole_black_thing(L, np.full((200, 1), wall_l, np.float32), mark, z, z, np.zeros((200, 600), bool))[:, 24:80].mean())

    blacks = {"black (3.5) on a wall of 10": black_rest(3.5, 10.0), "black outright (1.5) on a wall of 6": black_rest(1.5, 6.0),
              "dark (3.5) on a wall of 6": black_rest(3.5, 6.0), "dark (6) on a wall of 10": black_rest(6.0, 10.0)}
    if min(list(blacks.values())[:2]) < 0.99 or max(list(blacks.values())[2:]) > 0.01:
        bad.append("black on a dark wall: under GEAR_BLACK_DEEP where the middle of the row is above GEAR_BLACK_WALL, or under "
                   f"GEAR_BLACK_PURE anywhere - and nothing else: {said(blacks)}")

    def floor_of(a_val, b_val, x0=0, soft=False, touch_person=False, size=(60, 80), dark=False):
        """
        A patch of one colour at the left border (or `x0` from it) of a grey sheet: what _foreign_floor takes of it
        (of its middle). dark: the patch lies in deep shade (L 15 of 255).
        """
        L = np.full((300, 400), 120.0, np.float32)
        A, B = np.zeros_like(L), np.zeros_like(L)
        m = np.zeros_like(L)
        m[100:100 + size[1], x0:x0 + size[0]] = 1.0
        m = cv2.GaussianBlur(m, (0, 0), 14.0 if soft else 0.8)
        A += a_val * m
        B += b_val * m
        if dark:
            L -= 105.0 * m
        fg_s = np.zeros_like(L)
        if touch_person:
            fg_s[90:200, x0 + size[0] + 4:x0 + size[0] + 40] = 1.0
        excl = cv2.dilate((fg_s > 0.12).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0
        edge = min(8, size[0] // 3, size[1] // 3)
        return float(eng0._foreign_floor(L, A, B, fg_s, excl)[100 + edge:100 + size[1] - edge, x0 + edge:x0 + size[0] - edge].mean())

    floors = {"wood at the border": floor_of(8.0, 18.0), "the same colour, fading": floor_of(8.0, 18.0, soft=True),
              "wood away from the border": floor_of(8.0, 18.0, x0=40), "wood that touches the person": floor_of(8.0, 18.0, touch_person=True),
              "blue at the border": floor_of(2.0, -20.0), "wood over a third of the frame": floor_of(8.0, 18.0, size=(390, 150)),
              "a faintly warm patch at the border": floor_of(3.0, 6.0), "a speck of wood at the border": floor_of(8.0, 18.0, size=(7, 7)),
              "wood in deep shade": floor_of(8.0, 18.0, dark=True)}
    if floors["wood at the border"] < 0.95 or max(v for k, v in floors.items() if k != "wood at the border") > 0.02:
        bad.append("the floor beyond the sheet is what has the colour of wood (far enough from the colour of the backdrop: "
                   "GEAR_FLOOR_CHROMA), is not in deep shade, reaches a border, has a sharp edge, does not touch the person and is "
                   f"neither a speck (GEAR_FLOOR_MIN) nor a backdrop of its own (GEAR_FLOOR_MAX): {said(floors)}")

    # along the person, on drawn masks: two legs 10 px apart, and what the two searches found around them
    fg_d = np.zeros((400, 600), np.uint8)
    fg_d[50:350, 265:290] = fg_d[50:350, 300:325] = 255
    seam_d, spot_d = np.zeros((400, 600), np.uint8), np.zeros((400, 600), np.uint8)
    seam_d[100:300, 259:263] = 1         # the joint search: a long line along a leg (the rim of a sheer skirt)...
    seam_d[198:202, 290:300] = 1         # ...the joint of the floor between the legs...
    seam_d[248:252, 325:600] = 1         # ...and the same joint where it runs away from the person
    spot_d[100:160, 327:333] = 1         # the dust search: a strip along a leg...
    spot_d[300:308, 360:368] = 1         # ...and a crumb a little way off
    seam_0, spot_0 = seam_d.copy(), spot_d.copy()
    joined, gone_j, gone_s = eng0._found_beside_person(seam_d, spot_d, fg_d)
    left = {"a long line of the joint search along a leg": float(joined[100:300, 259:263].mean()),
            "a strip of the dust search along a leg": float(joined[100:160, 327:333].mean()),
            "the joint between the legs": float(joined[198:202, 290:300].mean()),
            "the joint that runs away from the person": float(joined[248:252, 325:600].mean()),
            "a crumb a little way off": float(joined[300:308, 360:368].mean())}
    if max(list(left.values())[:2]) > 0.0 or min(list(left.values())[2:]) < 1.0 or (gone_j, gone_s) != (800, 360):
        bad.append("along the person, on drawn masks: a long line of the joint search and a strip of the dust search are dropped, the joint "
                   f"between the legs, a joint that runs away and a crumb stay: {said(left)}; dropped {gone_j} and {gone_s} px, expected 800 and 360")
    if not (np.array_equal(seam_d, seam_0) and np.array_equal(spot_d, spot_0)):
        bad.append("along the person: the two masks of the searches must stay as they were found (the stage cache holds them)")

    def beside(kind, **consts):
        """
        A dark leg on a plain backdrop (its protected band ends 4 px beyond it, at column 159), one thing right of it,
        marked as the dust search marks: with a rim of 6 px, never nearer than 3 px to the band. Is the piece left
        alone (True) or repaired? `kind`: what is drawn; `consts`: constants of the engine for this case.
        """
        pic = np.full((240, 320), 150.0, np.float32)
        band = np.zeros((240, 320), np.uint8)
        band[:, 100:160] = 255
        thing, extra = np.zeros((240, 320), np.uint8), np.zeros((240, 320), np.uint8)
        if kind in ("speck", "lace", "shade"):
            cv2.circle(thing, (164, 120), 2, 1, -1)                 # a speck: its near side 3 px from the band
        elif kind == "rim":
            thing[80:160, 150:168] = 1                              # the rim of a skirt: out of the person, 8 px beyond the band
        elif kind == "crumb":
            cv2.circle(thing, (161, 120), 3, 1, -1)                 # a crumb that lies against the band
        if kind == "lace":
            extra[108:112, 150:163] = 1                             # the end of a lace beside the speck: it stops inside the guard strip
        pic[(thing > 0) | (extra > 0)] = 70.0
        if kind == "shade":
            pic[60:180, 160:169] -= 12.0                            # the faint shade of the leg, over the speck and up to the band
        pic[:, 104:156] = 40.0
        pic += np.random.default_rng(46).normal(0.0, 1.0, pic.shape).astype(np.float32)
        seen = thing.copy() if kind != "none" else np.zeros_like(thing)
        if kind == "none":
            seen[118:122, 165:169] = 1                              # the search marked a place where nothing is to be seen
        guard = cv2.dilate((band > 22).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
        seen[guard] = 0
        mark = cv2.dilate(seen, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
        mark[guard] = 0
        eng_b = H.make_engine(E, sil)
        for name_c, value_c in consts.items():
            setattr(eng_b, name_c, value_c)
        rgb_b = np.repeat(np.clip(pic, 0, 255).astype(np.uint8)[..., None], 3, axis=2)
        gone_b = eng_b._along_person(mark, band, rgb=rgb_b)
        by_mask = eng_b._along_person(mark, band)
        if by_mask is None or not bool(by_mask[mark > 0].all()):
            return None                                             # (the case must be one the mask alone leaves to the person)
        return gone_b is not None and bool(gone_b[mark > 0].all())

    joined_to = {"a speck 3 px from a leg": beside("speck"), "the rim of a skirt": beside("rim"),
                 "a crumb that lies against the leg": beside("crumb"), "a mark with nothing to see in it": beside("none"),
                 "a speck beside the end of a lace": beside("lace"), "a speck in the faint shade of the leg": beside("shade"),
                 "a speck, the frame not asked": beside("speck", PERSON_EDGE_TOUCH=-1.0)}
    want_b = {"a speck 3 px from a leg": False, "the rim of a skirt": True, "a crumb that lies against the leg": True,
              "a mark with nothing to see in it": True, "a speck beside the end of a lace": False,
              "a speck in the faint shade of the leg": False, "a speck, the frame not asked": True}
    if joined_to != want_b:
        told = ", ".join(f"{k}: {'?' if v is None else ('left alone' if v else 'repaired')}" for k, v in joined_to.items())
        bad.append("along the person, the frame asked: a piece of the dust search is the person's only when the THING in it goes on into "
                   "the protected band without a gap (PERSON_EDGE_TOUCH, PERSON_EDGE_GUARD) - the rim of a skirt, a crumb that lies "
                   "against the leg; a speck with backdrop around it is dust, also beside the end of a lace and in the faint shade of "
                   f"the leg; a mark with nothing to see in it is left alone (PERSON_EDGE_SEEN): {told}")

    # the wall is continued from backdrop only: gear that stays is no wall
    rng = np.random.default_rng(45)
    src = np.clip(100.0 + rng.normal(0.0, 1.5, (300, 400, 3)), 0, 255).astype(np.uint8)
    src[:, :40] = 215                                    # a lit thing at the border...
    heal = np.zeros((300, 400), np.uint8)
    heal[:, 40:130] = 1                                  # ...and beside it what was taken away
    gear = np.zeros((300, 400), np.uint8)
    gear[:, :44] = 255
    tone = {}
    for label, g_map in (("no", None), ("yes", gear)):
        big = eng0._big_pieces(src, heal, np.zeros((300, 400), np.uint8), 0.25, gear_s=g_map)
        tone[label] = None if big is None else float(big["tone"][100:200, 50:70].mean() * 255.0)
    if tone["no"] is None or tone["yes"] is None or tone["no"] < 125.0 or abs(tone["yes"] - 100.0) > 3.0:
        bad.append(f"the wall is continued from backdrop only: next to gear that stays the place must have the tone of the wall (100): "
                   f"{tone['yes']} with the gear named, {tone['no']} without")

    # ---- the result ----
    base = dict(H.STD, speedMode="quality", scuffs=0, blur=0, cycCurve=0, smokeOn=False, removeStands=True)
    g0 = gray(frame)

    named = []                                           # every call of the fill for large places: was the gear that stays named

    def run(consts=None, src=None, scale=None, **over):
        eng = H.make_engine(E, sil)
        eng.lama_sess = H.LightLama()
        for name_c, value_c in (consts or {}).items():
            setattr(eng, name_c, value_c)
        fill = eng._big_pieces

        def fill_heard(*args, **kwargs):
            named.append(getattr(kwargs.get("gear_s"), "size", 0) > 1)
            return fill(*args, **kwargs)

        eng._big_pieces = fill_heard
        pic = frame if src is None else src
        out, st = _quiet(eng.process, pic, 8, dict(base, **over), **({} if scale is None else {"render_scale": scale}))
        return _comp(pic, out), st, out

    def measure(c):
        g = gray(c)
        rows = slice(int(0.10 * h), int(0.30 * h))
        place, wall = (xx > 0.01 * w) & (xx < 0.08 * w), (xx > 0.15 * w) & (xx < 0.21 * w)
        flag_rows = slice(int(0.16 * h), int(0.38 * h))
        flag_place, flag_wall = (xx > 0.91 * w) & (xx < 0.99 * w), (xx > 0.74 * w) & (xx < 0.82 * w)
        return dict(
            softbox=float(np.median(g[rows][place[rows]]) - np.median(g[rows][wall[rows]])),
            flag=float(np.median(g[flag_rows][flag_place[flag_rows]]) - np.median(g[flag_rows][flag_wall[flag_rows]])),
            panel=float(np.median(g[parts["panel"]]) - np.median(g[flag_rows][flag_wall[flag_rows]])),
            parquet=float(np.median(g[parts["wood"]]) - np.median(g[parts["paper"]])),
            wood=float(np.median(warm(c)[parts["wood"]]) - np.median(warm(c)[parts["paper"]])),
            edge=float(np.percentile(warm(c)[parts["edge"]], 90) - np.median(warm(c)[parts["paper"]])),
            strap=float(np.median((g - g0)[parts["strap"]])), strap_max=float(np.abs(g - g0)[parts["strap"]].max()),
            stain=float(np.median((g - g0)[parts["stain"]])), crumb=float(np.median((g - g0)[parts["crumb"]])),
            grit=float(np.median((g - g0)[parts["grit"]])),
            joint=float(np.median((g - g0)[parts["joint"]])),
            pool=float(np.median(warm(c)[parts["pool"]]) - np.median(warm(frame)[parts["pool"]])),
            bench=float(np.abs(g - g0)[parts["bench"]].max()), behind=float(np.abs(g - g0)[parts["behind"]].max()),
            person=float(np.abs(c - frame.astype(np.float32))[_person_core(cv2.resize(sil, (w, h)))].max()),
        )

    old_way = dict(_BORDER_OFF, PERSON_EDGE_REACH=0.0)
    c_was, st_was, _ = run(old_way)
    c_now, st_now, _ = run()
    m_was, m_now = measure(c_was), measure(c_now)
    num = lambda d: ", ".join(f"{k} {v:+.1f}" for k, v in d.items())  # noqa: E731
    if m_was["strap"] < 30.0 or m_was["wood"] < 30.0 or abs(m_was["softbox"]) < 6.0 or m_was["panel"] < 20.0:
        bad.append("the frame of this check must be one where the former way repaints the strap, leaves the parquet, the softbox and the "
                   f"light panel: {num(m_was)}")
    if abs(m_now["softbox"]) > 3.0:
        bad.append(f"where the softbox stood the wall must be the wall beside it: {m_now['softbox']:+.1f} levels against it")
    if abs(m_now["flag"]) > 3.0 or abs(m_now["panel"]) > 3.0:
        bad.append("where the flag hung and where the light panel stood beside it the wall must be the wall beyond them: "
                   f"{m_now['flag']:+.1f} and {m_now['panel']:+.1f} levels against that wall")
    if abs(m_now["parquet"]) > 5.0 or abs(m_now["wood"]) > 3.0:
        bad.append(f"where the parquet lay the floor must be the sheet beside it: {m_now['parquet']:+.1f} levels against it, "
                   f"red minus blue {m_now['wood']:+.1f} against it")
    if m_now["edge"] > 4.0:
        bad.append(f"the edge of the parquet must go with it (GEAR_FLOOR_RIM): a line {m_now['edge']:+.1f} warmer than the sheet is left along it")
    if m_now["strap_max"] > 1.0:
        bad.append(f"a strip along the person is the person's: the strap must stay as shot, it was moved by up to {m_now['strap_max']:.1f} levels")
    if m_now["stain"] > -10.0 or m_now["crumb"] < 30.0 or m_now["joint"] < 15.0:
        bad.append("a stain that reaches out from the person, a crumb a little way off and the joint between the legs must still be "
                   f"repaired: {num({k: m_now[k] for k in ('stain', 'crumb', 'joint')})} levels "
                   f"(the former way: {num({k: m_was[k] for k in ('stain', 'crumb', 'joint')})})")
    if m_now["grit"] < 0.6 * m_was["grit"] or m_was["grit"] < 15.0:
        bad.append("a speck of dust right beside a leg is dust, not the person's: it must be repaired as before - "
                   f"{m_now['grit']:+.1f} levels, the former way {m_was['grit']:+.1f}")
    if abs(m_now["pool"]) > 2.0 or m_now["bench"] > 1.0 or m_now["behind"] > 1.0 or m_now["person"] > 0.0:
        bad.append(f"the pool of light, the bench, the wall behind the free pole and the person must stay: {num({k: m_now[k] for k in ('pool', 'bench', 'behind', 'person')})}")
    big = st_now.get("big_fill") or {}
    if big.get("pieces") != 3:
        bad.append("the places of the softbox, of the flag and of the parquet are too large for the network - three pieces: the answer "
                   f"says {st_now.get('big_fill')}")
    if not named or not all(named):
        bad.append("the cleaning must name the gear that stays to the fill for large places (gear_s) - it is no wall to continue from: "
                   f"named in {sum(named)} of {len(named)} calls")
    if not (500 < st_was["spot_px"] - st_now["spot_px"] < 4000):
        bad.append(f"what was dropped along the person is not counted as found: spot_px {st_was['spot_px']} -> {st_now['spot_px']}")

    # without the tick nothing is taken away; the strap is the person's with the tick and without it
    c_no, st_no, _ = run(removeStands=False)
    m_no = measure(c_no)
    if m_no["wood"] < 30.0 or abs(m_no["softbox"]) < 6.0 or "big_fill" in st_no:
        bad.append(f"without 'Прибирати стійки' the softbox and the parquet stay: {num(m_no)}; big_fill {st_no.get('big_fill')}")
    if m_no["strap_max"] > 1.0:
        bad.append(f"without 'Прибирати стійки' the strap must stay as well: moved by up to {m_no['strap_max']:.1f} levels")
    # the second pass of the cleaning looks again, and must not find the strap either
    m_two = measure(run(cleanPasses=2)[0])
    if m_two["strap_max"] > 1.0:
        bad.append(f"two passes: the second search must leave the strap as well: moved by up to {m_two['strap_max']:.1f} levels")
    # the green preview shows what the cleaning does
    green, _ = _quiet(H.make_engine(E, sil).preview_action_mask, frame, 8, dict(base))
    shown = {k: float((green > 32)[parts[k]].mean()) for k in ("strap", "parquet", "face", "crumb", "grit")}
    if shown["strap"] > 0.02 or min(shown["parquet"], shown["face"], shown["crumb"], shown["grit"]) < 0.95:
        bad.append("the green preview must show what will be cleaned - the parquet, the lit side, the crumb, the speck beside the leg - "
                   f"and not the strap: {said(shown)}")
    # the reduced copy of the window decides as the frame does
    k = 0.5
    small = cv2.resize(frame, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
    c_s, st_s, _ = run(src=small, scale=k, speedMode="fast")
    half = lambda m: cv2.resize(m.astype(np.uint8), (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST) > 0  # noqa: E731
    gs, gs0 = gray(c_s), gray(small)
    strap_s = float(np.abs(gs - gs0)[cv2.erode(half(parts["strap"]).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0].max())
    wood_s = float(np.median(warm(c_s)[half(parts["wood"])]) - np.median(warm(c_s)[half(parts["paper"])]))
    if strap_s > 1.5 or abs(wood_s) > 3.0 or (st_s.get("big_fill") or {}).get("pieces") != 3:
        bad.append(f"a reduced copy of the frame must decide as the frame does: the strap moved by {strap_s:.1f} levels, the place of the parquet "
                   f"is {wood_s:+.1f} warmer than the sheet, big_fill {st_s.get('big_fill')}")
    # the lamp at the side of the high-key frame: where it stood the wall is the wall beside it, and what stays is as shot
    c_hk, _, _ = run(src=hk)
    g_hk, g_hk0 = gray(c_hk), gray(hk)
    hk_wall = float(np.median(g_hk[hk_parts["wall"]]))
    hk_place = float(np.median(g_hk[hk_parts["softbox"]])) - hk_wall
    hk_worst = float(np.percentile(np.abs(g_hk - hk_wall)[hk_parts["softbox"]], 99))
    if abs(hk_place) > 3.0 or hk_worst > 8.0:
        bad.append(f"where the dark softbox of the high-key frame stood the wall must be the wall beside it: {hk_place:+.1f} levels against it, "
                   f"{hk_worst:.1f} in the worst hundredth of the place")
    # ...and the rule takes nothing else: the panel that stands free is what it is without the rule, the person as shot
    c_hk0, _, _ = run(dict(GEAR_DARK_DEPTH=0.0), src=hk)
    hk_free = float(np.abs(g_hk - gray(c_hk0))[hk_parts["free"]].max())
    hk_person = float(np.abs(g_hk - g_hk0)[hk_parts["person"]].max())
    if hk_free > 1.5 or hk_person > 0.0:
        bad.append(f"the rule for dark gear must leave the dark panel that stands free as it is without the rule (it differs by up to "
                   f"{hk_free:.1f} levels) and the person as shot (moved by up to {hk_person:.1f})")
    if abs(float(np.median(gray(c_hk0)[hk_parts["softbox"]])) - hk_wall) < 60.0:
        bad.append("the high-key frame of this check must be one where the former way leaves the softbox in the result")
    report("border", not bad,
           f"a dark grey softbox at the border of a high-key frame goes whole with its stand (the former way marked {hk_was['softbox'] * 100:.0f}% "
           f"of it) and its place is the wall beside it ({hk_place:+.1f} levels); a dark panel that stands apart from a taken flag and a cast "
           f"shadow that runs to the border stay; "
           f"a softbox at the border goes whole - with its lit side between the body and the border and the far edge of its black base on a dark "
           f"wall (the former way marked {was['face'] * 100:.0f}% and {was['far'] * 100:.0f}% of them) - and its place is the wall beside it "
           f"({m_now['softbox']:+.1f} levels); a flag goes, and the light panel that stands right beside it goes with it, whole (without that rule: "
           f"{no_light['panel'] * 100:.0f}% of it): {m_now['flag']:+.1f} and {m_now['panel']:+.1f} levels against the wall beyond them, "
           f"{m_was['panel']:+.0f} the former way; the black foot of a stand on a dark floor goes with its leg (the former way: "
           f"{foot_was['tip'] * 100:.0f}% of it); the wall is continued from backdrop only (on a drawn map: {tone['yes']:.0f} next to gear "
           f"that stays, {tone['no']:.0f} when the gear counts as wall); the parquet goes with its edge ({m_now['parquet']:+.1f} levels against the sheet beside it, no warmer), a pool of warm light, a bench "
           f"the person leans on and the wall behind a free pole stay; a dark strip along a leg is the person's (the former way repainted it by "
           f"{m_was['strap']:+.0f} levels), a stain, a crumb, the joint between the legs and a speck of dust right beside a leg are repaired as before; the green preview, the "
           f"second pass and the reduced copy decide alike; without the tick nothing is taken away"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def _reach_frame(w=1500, h=2000):
    """
    Small things that the border of the frame cuts (4.24.0) - the metal ring at the left border of the owner's
    0Q5A0942 drawn: wall and floor at L 250, the person of the drawn studio frame, and
      ring   a ring of thin metal, cut by the left border (his: 20 x 58 px of a ring of 9 px metal, at 5760 px);
      loop   a loop of wire at the right border;
      eye    the eye of a bolt at the bottom border;
      hook   a hook at the top border;
      smudge a soft dark smudge at the right border, on the floor (no sharp edge: only the search for spots sees it);
      box    a black box and
      rod    a thick black rod, each cut by a border: gear, larger than dust;
      edge   the dark edge of the paper along the bottom border, 375 px long, with a bump.
    Returns (frame, silhouette 1024, parts: bool maps).
    """
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=43)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    f = img.astype(np.float32)
    back = cv2.dilate(person.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0
    f[back] = 235.0 + 0.1 * f[back]
    parts = {}

    def put(name, draw, level):
        nonlocal f
        m = np.zeros((h, w), np.float32)
        draw(m)
        m = cv2.GaussianBlur(m, (0, 0), 1.0)
        f = f * (1.0 - m[..., None]) + np.float32(level) * m[..., None]
        parts[name] = m > 0.5

    put("ring", lambda m: cv2.circle(m, (-4, int(0.86 * h)), 22, 1.0, 4, cv2.LINE_AA), 90.0)
    put("loop", lambda m: cv2.circle(m, (w + 2, int(0.40 * h)), 20, 1.0, 4, cv2.LINE_AA), 70.0)
    put("eye", lambda m: cv2.ellipse(m, (int(0.30 * w), h + 1), (13, 22), 0, 0, 360, 1.0, 4, cv2.LINE_AA), 60.0)
    put("hook", lambda m: cv2.ellipse(m, (int(0.72 * w), -2), (12, 22), 0, 0, 360, 1.0, 4, cv2.LINE_AA), 70.0)
    put("box", lambda m: cv2.rectangle(m, (0, int(0.20 * h)), (69, int(0.34 * h)), 1.0, -1), 14.0)
    put("rod", lambda m: cv2.line(m, (w - 1, int(0.60 * h)), (w - 60, int(0.66 * h)), 1.0, 22, cv2.LINE_AA), 20.0)

    def paper(m):
        m[h - 9:, int(0.55 * w):int(0.80 * w)] = 1.0
        cv2.circle(m, (int(0.62 * w), h - 12), 12, 1.0, -1, cv2.LINE_AA)

    put("edge", paper, 90.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    soft = np.exp(-((xx - (w - 1)) ** 2 + (yy - 0.90 * h) ** 2) / (2.0 * 10.0 ** 2))
    f *= (1.0 - 0.22 * soft)[..., None]      # (250 -> 195 at its middle. Twice as deep, the search takes it for no spot at all.)
    parts["smudge"] = soft > 0.5
    f += np.random.default_rng(47).normal(0.0, 1.0, (h, w, 1)).astype(np.float32)
    return np.clip(f, 0, 255).astype(np.uint8), sil, parts


def check_reach():
    """
    A small thing that the border of the frame cuts goes whole (4.24.0; BORDER_REACH_* of engine.py). The owner,
    2026-12-05, on his result of 0Q5A0942: «дись у низу справа залишело шнур» - a metal ring at the left border,
    circled. The dust search leaves a strip along every border out; of the ring only what lay beyond the strip was
    marked, and it stood nearly whole in his result. Now the strip is marked too where the search has hold of the
    thing beyond it, the thing is small, and it ends there.
    """
    # ---- 1. the rule itself, on drawn maps --------------------------------------------------------------------------
    bad = []
    w, h = 1500, 2000
    strip_w, dil = 14, 13
    k_mark = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dil, dil))

    def scene(kind):
        """(the frame as grey, the marks of the search, what it found inside the strip, where nothing may be marked) - at the left border"""
        gray = np.full((h, w), 250, np.uint8)
        found = np.zeros((h, w), np.uint8)       # what the search found: beyond the strip it is marked, inside it kept apart
        hard = np.zeros((h, w), bool)
        if kind in ("small", "protected", "light"):
            gray[496:505, 0:40] = 70             # a bar of 9 px that comes 40 px into the frame
            found[496:505, 0:40] = 1
            if kind == "protected":
                hard[480:520, 0:10] = True       # (a hand at the border, over the end of the bar)
                gray[480:520, 0:10] = 190
            if kind == "light":
                gray[...] = 40
                gray[496:505, 0:40] = 220
        elif kind == "alone":
            gray[496:505, 0:10] = 70             # all of it lies in the strip
            found[496:505, 0:10] = 1
        elif kind == "long":
            gray[900:1100, 0:9] = 90             # the edge of the paper, 200 px along the border, with a bump
            cv2.circle(gray, (12, 1000), 14, 90, -1)
            found[900:1100, 0:9] = 1
            cv2.circle(found, (12, 1000), 14, 1, -1)
        elif kind == "cable":
            gray[1298:1303, 0:600] = 30          # a cable of 5 px that runs on into the frame; from 44 px on it is known gear
            found[1298:1303, 0:44] = 1
            hard[1290:1311, 44:600] = True
        elif kind == "box":
            gray[1500:1700, 0:70] = 14           # a black box; the search found a bit of its upper edge
            found[1497:1503, 2:40] = 1
        strip = found.copy()
        strip[:, strip_w:] = 0
        beyond = found.copy()
        beyond[:, :strip_w] = 0
        heal = cv2.dilate(beyond, k_mark)
        heal[hard] = 0
        return gray, heal, strip, hard

    def turned(arrays, border):
        """the scene of the left border, turned to another border"""
        if border == "left":
            return arrays
        if border == "right":
            return tuple(np.ascontiguousarray(a[:, ::-1]) for a in arrays)
        if border == "top":
            return tuple(np.ascontiguousarray(a.T) for a in arrays)
        return tuple(np.ascontiguousarray(a.T[::-1, :]) for a in arrays)

    def back(a, border):
        return turned((a,), {"left": "left", "right": "right", "top": "top"}[border])[0] if border != "bottom" else np.ascontiguousarray(a[::-1, :].T)

    want = {"small": "reach", "light": "reach", "protected": "reach", "alone": "alone", "long": "large", "cable": "part", "box": "part"}
    verdicts = {}
    for kind, verdict in want.items():
        base = None
        for border in ("left", "right", "top", "bottom"):
            gray, heal, strip, hard = turned(scene(kind), border)
            before = heal.copy()
            tried = []
            after = ENG._border_reach(heal, strip, strip_w, hard, dil, gray, tried)
            got = sorted({t["verdict"] for t in tried})
            verdicts.setdefault(kind, set()).update(got)
            now = back((after > 0).astype(np.uint8), border) > 0
            added = now & ~(back((before > 0).astype(np.uint8), border) > 0)
            if border == "left":
                base = added
                if got != [verdict]:
                    bad.append(f"'{kind}' at the left border: the verdict must be '{verdict}', it is {got}")
                if kind in ("small", "light"):
                    # the bar inside the strip, with the margin every mark has (6 px) and no more
                    if not now[496:505, 0:strip_w].all() or added[:, strip_w + 7:].any() or added[:496 - 7].any() or added[505 + 7:].any():
                        bad.append(f"'{kind}': the part of the thing inside the strip must be marked, with the margin of a mark and no more: "
                                   f"{int(now[496:505, 0:strip_w].sum())} of {9 * strip_w} px of it are, {int(added.sum())} px were added")
                elif kind == "protected":
                    if now[480:520, 0:10].any() or not now[496:505, 10:strip_w].all():
                        bad.append("'protected': what is protected (a hand at the border) is cut out of the new mark, the rest of the thing "
                                   f"is marked: {int(now[480:520, 0:10].sum())} px on the hand, {int(now[496:505, 10:strip_w].sum())} of "
                                   f"{9 * (strip_w - 10)} px of the bar beside it")
                elif added.any():
                    bad.append(f"'{kind}' must be left as it was: {int(added.sum())} px were marked")
            elif int((added ^ base).sum()) > 0.05 * int(base.sum()):
                # (the round margin of a mark is not the same shape turned by a quarter - OpenCV draws it by rows: a few
                #  pixels of the rim may differ, no more)
                bad.append(f"'{kind}': the {border} border must be treated like the left one ({int(added.sum())} px added, {int(base.sum())} at "
                           f"the left, {int((added ^ base).sum())} px apart)")
    # nothing found in the strip: nothing happens, and nothing is computed
    gray, heal, strip, hard = scene("small")
    before = heal.copy()
    if not np.array_equal(ENG._border_reach(heal, np.zeros_like(strip), strip_w, hard, dil, gray), before):
        bad.append("with nothing found inside the strip the marks must stay as they were")
    report("reach", not bad, "the rule on drawn maps, at each of the four borders alike: a small thing the border cuts is marked into the strip "
           "(a dark one and a light one; a protected place is cut out of it); what lies in the strip alone, the edge of the paper along the "
           "border, a cable that runs on into the frame and the upper edge of a black box are left as they were ("
           + ", ".join(f"{k}: {'/'.join(sorted(v))}" for k, v in verdicts.items()) + ")" if not bad else "wrong:\n  " + "\n  ".join(bad))

    # ---- 2. in the program: a ring, a loop, an eye and a hook, one at each border, and a soft smudge -----------------
    bad = []
    frame, sil, parts = _reach_frame(w, h)
    rgba = np.dstack([frame, np.full((h, w), 255, np.uint8)])
    params = dict(H.STD, smokeOn=False)          # (the plain wall of a drawn high-key frame reads as smoke with that tick on)
    small, large = ("ring", "loop", "eye", "hook", "smudge"), ("box", "rod", "edge")
    zone = {k: cv2.dilate(v.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0 for k, v in parts.items()}

    def run(over=None, **consts):
        real = ENG._border_reach.__func__
        tried = []

        def spy(cls, heal, strip, reach_w, hard_bad, dil_k, gray, _tried=None):
            return real(cls, heal, strip, reach_w, hard_bad, dil_k, gray, tried)

        with _engine_const(_border_reach=classmethod(spy), **consts):
            eng = H.make_engine(E, sil)
            eng.lama_sess = H.LightLama(0.0)     # (a fill that reads only what is outside the mask: what is left is what was not marked)
            oc = {}
            out, _ = _quiet(eng.process, rgba, 8, dict(params, **(over or {})), out_cache=oc)
        a = out[..., 3:4].astype(np.float32) / 255.0
        here = (frame.astype(np.float32) * (1.0 - a) + out[..., :3].astype(np.float32) * a).mean(axis=2)
        return here, oc["heal_mask_full"] > 0, tried

    src = frame.astype(np.float32).mean(axis=2)
    here, heal, tried = run()
    was, heal_was, tried_was = run(dict(borderReach=False))       # the former way: a request that switches the rule off
    if tried_was or not np.array_equal(heal_was, run(BORDER_REACH_MAX=0.0)[1]):
        bad.append("with 'borderReach' off in the request the rule must not be asked at all, and the marks are those of the rule "
                   "that takes nothing")
    if not np.array_equal(run(dict(borderReach=True))[1], heal):
        bad.append("the rule must be the default (no 'borderReach' in the request)")
    dark = lambda im, k: int((im[zone[k]] < 200).sum())  # noqa: E731
    notes = []
    lowest = {}
    for k in small:
        lowest[k] = float(here[zone[k]].min())
        notes.append(f"{k} {dark(src, k)} -> {dark(here, k)} (the former way {dark(was, k)})")
        if dark(was, k) < 0.15 * dark(src, k):
            bad.append(f"the frame of this check must be one where the former way leaves a part of the {k} ({dark(was, k)} of {dark(src, k)} dark px)")
        # (whole: with its rim - the backdrop is 250 with a grain of 1, and the darkest pixel left there is 240 or lighter;
        #  of the smudge, which fades away, the far skirt is under what the search sees: 235)
        if dark(here, k) != 0 or float(heal[parts[k]].mean()) < 0.999 or lowest[k] < (235.0 if k == "smudge" else 240.0):
            bad.append(f"the {k} must go whole, with its rim: {dark(here, k)} of {dark(src, k)} dark px are left, {heal[parts[k]].mean() * 100:.0f}% "
                       f"of it is marked, the darkest pixel there is {lowest[k]:.0f} (the backdrop is 250)")
    for k in large:
        # (the edge of the paper lies on the floor, whose tone the program evens: it may move by some levels, it stays dark)
        if heal[zone[k]].any() or dark(here, k) < 0.98 * dark(src, k) or (k != "edge" and float(np.abs(here - src)[zone[k]].max()) > 0.5):
            bad.append(f"the {k} must stay as it is: {int(heal[zone[k]].sum())} px of it are marked, {dark(here, k)} of {dark(src, k)} dark "
                       f"px are left, it changed by up to {np.abs(here - src)[zone[k]].max():.1f} levels")
    reached = sum(1 for t in tried if t["verdict"] == "reach")
    if reached != len(small):
        bad.append(f"{len(small)} pieces of the strip must be taken, one per small thing: "
                   + str([(t['verdict'], t['x'], t['y'], t['w'], t['h']) for t in tried if t['verdict'] != 'alone']))
    # the rule adds marks and takes none away; away from the borders nothing changes
    inner = np.zeros((h, w), bool)
    inner[40:-40, 40:-40] = True
    if (heal_was & ~heal).any() or (heal != heal_was)[inner].any():
        bad.append("the rule may only add marks, and only at the borders")
    report("reach", not bad, "in the program (a drawn high-key frame, dark px under 200 before -> after): " + ", ".join(notes)
           + f"; nothing darker than {min(v for k, v in lowest.items() if k != 'smudge'):.0f} is left where they were, {lowest['smudge']:.0f} "
           "at the skirt of the smudge (the backdrop is 250); a black box "
           "and a rod cut by the border stay untouched, the edge of the paper along it stays unmarked and as dark; no mark is added further "
           "than 40 px from a border"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_haze():
    """
    Smoke and the tools that move the tone (4.13.0, the owner's 0Q5A2507 with the smoke tick and an ordinary preset):
    a wall-floor line seen through smoke only is no corner; beside a thick cloud the corner tool fades out; the
    stains stage and the mixer brush fade out before they reach the smoke map (see CORNER_IN_SMOKE,
    CORNER_SMOKE_FADE and SMOKE_TONE_HALO of engine.py).
    """
    bad = []
    w, h = 1500, 2000
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=21)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    def noise(seed_n, sigma):
        n = cv2.GaussianBlur(np.random.default_rng(seed_n).standard_normal((h, w)).astype(np.float32), (0, 0), sigma)
        return n / float(n.std())

    def oval(cx, cy, rx, ry, soft):
        m = np.zeros((h, w), np.float32)
        cv2.ellipse(m, (int(w * cx), int(h * cy)), (int(w * rx), int(h * ry)), 0, 0, 360, 1.0, -1)
        return cv2.GaussianBlur(m, (0, 0), soft)

    def thick(zone):   # thick smoke with strong soft edges (the cloud of check_smoke)
        return 90.0 * cv2.GaussianBlur(zone / (1.0 + np.exp(-6.0 * noise(5, 14.0))), (0, 0), 3.0)

    def drawn(extra):
        f = img.astype(np.float32) + extra[..., None]
        f[person] = img[person]
        return np.clip(f, 0, 255).astype(np.uint8)

    def maps(frame):
        eng = H.make_engine(E, sil)
        fg, core = eng._clean_fg_mask(np.clip(sil * 255, 0, 255).astype(np.uint8), w, h, 70.0)
        lines = {}
        sm = eng._compute_protection_maps_small(frame, fg, core, 80.0, True, True, smoke_auto=True, gear_body=True, smoke_faint=True, lines_out=lines)[2]
        up = lambda m: cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR) > 100  # noqa: E731
        return up(sm), up(lines["smoke"])

    def after(frame, consts=None, **over):
        eng = H.make_engine(E, sil)
        for name_c, value_c in (consts or {}).items():
            setattr(eng, name_c, value_c)
        out, stats = _quiet(eng.process, frame, 8, dict(H.STD, speedMode="fast", smokeAuto=True, smokeFaint=True, smokeOn=True, smoke=80,
                                                        spots=0, seamOn=False, **over))
        return _comp(frame, out), stats

    def corner_left(res):   # the steepest change across the wall-floor corner, left of the person (levels per pixel)
        g = res[:, int(0.05 * w):int(0.30 * w)].astype(np.float32).mean(axis=(1, 2))
        g = cv2.GaussianBlur(g.reshape(-1, 1), (0, 0), 3).ravel()
        return float(np.abs(np.gradient(g))[int(0.62 * h) - 40:int(0.62 * h) + 40].max())

    tone = lambda a, b: cv2.GaussianBlur((a - b).mean(axis=2), (0, 0), 6.0)  # noqa: E731

    # 1. The corner lies behind a thick cloud on one side of the person and under a thin haze on the other: what
    #    is in view of it is seen through smoke only. The corner tool leaves the frame alone.
    cloud_env, haze_env = oval(0.80, 0.62, 0.16, 0.10, 30), oval(0.17, 0.62, 0.17, 0.13, 25)
    behind = drawn(thick(cloud_env) + 2.0 * noise(7, 22.0) * haze_env)
    sm_all, sm_thick = maps(behind)
    haze = (haze_env > 0.3) & ~person
    if float(sm_all[haze_env > 0.6].mean()) < 0.7 or float(sm_thick[haze_env > 0.6].mean()) > 0.05 or float(sm_thick[cloud_env > 0.6].mean()) < 0.9:
        bad.append(f"the frame of this check must have a thin haze ({sm_all[haze_env > 0.6].mean() * 100:.0f}% of it smoke, "
                   f"{sm_thick[haze_env > 0.6].mean() * 100:.0f}% thick) and a thick cloud ({sm_thick[cloud_env > 0.6].mean() * 100:.0f}% thick)")
    ref, _ = after(behind, scuffs=0, cycCurve=0)
    res, stats = after(behind, scuffs=0, cycCurve=65)
    moved_now = float(np.abs(tone(res, ref))[haze].max())
    res_old, stats_old = after(behind, dict(CORNER_IN_SMOKE=2.0), scuffs=0, cycCurve=65)
    moved_old = float(np.abs(tone(res_old, ref))[haze].max())
    if stats_old.get("corner_row") is None or moved_old < 3.0:
        bad.append(f"the frame of this check must be one where the former way finds a line through the haze and bends the tone there: "
                   f"corner {stats_old.get('corner_row')}, the haze moved by {moved_old:.1f} levels")
    if stats.get("corner_row") is not None or moved_now > 0.0 or not np.array_equal(res, ref):
        bad.append(f"a line seen through smoke only is no corner: corner {stats.get('corner_row')}, the haze moved by {moved_now:.1f} levels")

    # 2. The corner in plain view beside a thick cloud: found, removed where it is in view, and the correction
    #    fades out towards the cloud instead of ending at its outline.
    beside = drawn(thick(oval(0.88, 0.62, 0.10, 0.10, 25)))
    _, thick_b = maps(beside)
    off_cloud = cv2.distanceTransform((~thick_b).astype(np.uint8), cv2.DIST_L2, 5)
    rows = (np.abs(yy - 0.62 * h) < 0.03 * h) & ~person
    ref_b, _ = after(beside, scuffs=0, cycCurve=0)
    res_b, stats_b = after(beside, scuffs=0, cycCurve=65)
    d_b = np.abs(tone(res_b, ref_b))
    at_rim, far = float(d_b[rows & (off_cloud >= 1) & (off_cloud < 10)].max()), float(d_b[rows & (off_cloud >= 120) & (off_cloud < 240)].max())
    res_nf, _ = after(beside, dict(CORNER_SMOKE_FADE=1e-6), scuffs=0, cycCurve=65)
    rim_nf = float(np.abs(tone(res_nf, ref_b))[rows & (off_cloud >= 1) & (off_cloud < 10)].max())
    left_b = corner_left(res_b)
    if stats_b.get("corner_row") is None or abs(float(stats_b["corner_row"]) - 0.62) > 0.01 or left_b > 0.15:
        bad.append(f"a corner in plain view beside a thick cloud must still go: corner {stats_b.get('corner_row')}, {corner_left(beside):.2f} -> {left_b:.2f} levels/px left of the person")
    if far < 5.0 or rim_nf < 3.0:
        bad.append(f"the frame of this check must show the fade: the corner tool moves the tone by {far:.1f} levels along the corner away from the "
                   f"cloud, and by {rim_nf:.1f} at its outline without the fade")
    if at_rim > 0.5:
        bad.append(f"towards thick smoke the corner tool must fade out: it moves the tone by {at_rim:.1f} levels right at the outline of the cloud "
                   f"({far:.1f} away from it; {rim_nf:.1f} at the outline without the fade)")

    # 3. The haze goes on beyond its map: a cloud whose texture the search finds, in a glow without texture that
    #    reaches further. The stains stage and the mixer brush fade out before the map.
    core = oval(0.78, 0.30, 0.10, 0.08, 20)
    glow = np.exp(-(((xx - 0.78 * w) / (0.20 * w)) ** 2 + ((yy - 0.30 * h) / (0.16 * h)) ** 2))
    hazy = drawn(3.0 * noise(5, 22.0) * core + 7.0 * glow)
    sm_h, _ = maps(hazy)
    off_map = cv2.distanceTransform((~sm_h).astype(np.uint8), cv2.DIST_L2, 5)
    top = (yy < 0.55 * h) & ~person
    rim, well_off = top & (off_map >= 2) & (off_map < 50), top & (off_map >= 50) & (off_map < 100)
    if float(sm_h[core > 0.6].mean()) < 0.8 or float(sm_h.mean()) > 0.10 or int(rim.sum()) < 20000:
        bad.append(f"the frame of this check: the map must hold the core of the cloud ({sm_h[core > 0.6].mean() * 100:.0f}%) and little else "
                   f"({sm_h.mean() * 100:.1f}% of the frame)")

    def grain(a):
        g = a.astype(np.float32).mean(axis=2)
        return g - cv2.GaussianBlur(g, (0, 0), 1.5)

    def near_map(consts):
        ref_h, _ = after(hazy, consts, scuffs=0, cycCurve=0)
        stains_h, _ = after(hazy, consts, scuffs=78, cycCurve=0)
        mix_h, _ = after(hazy, consts, scuffs=0, cycCurve=0, mixOn=True, mix=100)
        left_g = lambda z: float(np.sqrt((grain(mix_h)[z] ** 2).mean()) / np.sqrt((grain(ref_h)[z] ** 2).mean()))  # noqa: E731
        return float(np.abs(tone(stains_h, ref_h))[rim].mean()), left_g(top & (off_map >= 2) & (off_map < 20)), left_g(well_off)

    stains_now, grain_now, grain_off = near_map(None)
    stains_old, grain_old, _ = near_map(dict(SMOKE_TONE_HALO=0.0))
    if stains_old < 0.3 or grain_old > 0.7:
        bad.append(f"the frame of this check must be one where the former way works right up to the map: the stains stage moves the tone at its "
                   f"rim by {stains_old:.2f} levels, the mixer brush leaves {grain_old * 100:.0f}% of the grain there")
    if stains_now > 0.15 or grain_now < 0.9:
        bad.append(f"next to the smoke map the tone tools must have faded out: the stains stage moves the tone by {stains_now:.2f} levels there "
                   f"(without the rim: {stains_old:.2f}), the mixer brush leaves {grain_now * 100:.0f}% of the grain ({grain_old * 100:.0f}%)")
    if grain_off > 0.75:
        bad.append(f"...and be back a little further off: the mixer brush leaves {grain_off * 100:.0f}% of the grain 50-100 px from the map")
    # a frame without smoke: nothing of this exists
    eng = H.make_engine(E, sil)
    none = np.zeros((40, 60), np.float32)
    if eng._smoke_with_halo(none) is not none:
        bad.append("an empty smoke map must come back as it is")
    report("haze", not bad,
           f"a wall-floor line seen through smoke only is no corner (the former way moved the haze by {moved_old:.1f} levels); a corner in plain view "
           f"beside a thick cloud goes ({corner_left(beside):.2f} -> {left_b:.2f} levels/px) and the correction fades out towards the cloud "
           f"({at_rim:.1f} levels at its outline, {far:.1f} away from it; {rim_nf:.1f} without the fade); next to the smoke map the stains stage moves "
           f"the tone by {stains_now:.2f} levels ({stains_old:.2f} without the rim) and the mixer brush leaves {grain_now * 100:.0f}% of the grain "
           f"({grain_old * 100:.0f}%)" if not bad else "wrong:\n  " + "\n  ".join(bad))


def _shadow_frame(w=2800, h=4200, seed=8, stain=12.3, faint=9.8):
    """
    A light floor with a broad cast shadow next to the person (denser towards one side, as real shadows are), and:
      stain    a dirty spot wholly inside the shadow - what the rule is for. Sized and shaded like the owner's scuff
               under a hand's shadow: 1.4 x the threshold of the place, the shadow around it varying by a good half
               of its depth; too big and too faint for the fine pass of the dust search;
      faint    a patch only a little darker than the shadow (the shadow's own unevenness);
      gap      a light patch (a gap in the shadow);
      rim      a dark patch on the soft rim of the shadow;
      tip      a short narrow tongue of the shadow sticking out into the lit floor (the shadow of a finger);
      contact  the dark core of the contact shadow, right at a shoe.
    The frame is big for the reason given at _low_key_frame.
    Returns (frame, silhouette 1024, dict: every item as a float map 0..1, 'shadow', 'person').
    """
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    lum = 150.0 * (1.0 - 0.22 * ((xx - 0.5) * 2) ** 2 - 0.15 * ((yy - 0.45) * 2) ** 2) + 25.0 * yy
    lum = np.broadcast_to(lum, (h, w)).astype(np.float32).copy()
    _, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    person = cv2.resize(sil, (w, h)) > 0.5
    cx = w // 2
    u = w / 1500.0

    def ell(x, y, ax, ay, blur):
        m = np.zeros((h, w), np.float32)
        cv2.ellipse(m, (int(x * w), int(y * h)), (int(ax * u), int(ay * u)), 0, 0, 360, 1.0, -1, lineType=cv2.LINE_AA)
        return cv2.GaussianBlur(m, (0, 0), blur * u)

    shadow = ell(0.755, 0.80, 0.16 * 1500, 0.065 * 2000, 12.0)
    dense = 1.0 + 0.36 * np.clip((xx - 0.755) / 0.10, -1.0, 1.0)
    tip = np.zeros((h, w), np.float32)
    cv2.line(tip, (int(0.60 * w), int(0.745 * h)), (int(0.645 * w), int(0.765 * h)), 1.0, int(16 * u), cv2.LINE_AA)
    tip = cv2.GaussianBlur(tip, (0, 0), 2.0 * u)
    small = np.zeros((max(8, h // 8), max(8, w // 8)), np.float32)
    cv2.ellipse(small, (cx // 8 + int(30 * u), int(h * 0.905) // 8), (max(1, int(w * 0.11) // 8), max(1, int(h * 0.022) // 8)), 0, 0, 360, 1.0, -1)
    contact_soft = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6 * u), (w, h))
    items = dict(
        stain=ell(0.735, 0.805, 15, 8, 2.2),
        faint=ell(0.800, 0.775, 15, 8, 0.8),
        gap=ell(0.700, 0.770, 15, 8, 2.2),
        rim=ell(0.915, 0.800, 15, 8, 2.2),
        contact=ell(0.5 + 0.030, 0.9095, 15, 8, 2.2),
    )
    lum = lum * (1.0 - 0.28 * np.maximum(shadow * dense, tip)) * (1.0 - 0.38 * contact_soft)
    lum = lum - stain * items["stain"] - faint * items["faint"] + 18.0 * items["gap"] - 18.0 * items["rim"] - 18.0 * items["contact"]
    img = lum[..., None] * np.float32([1.02, 1.0, 0.97])
    img = img + (rng.standard_normal((h, w, 1)).astype(np.float32) + 0.25 * rng.standard_normal((h, w, 3)).astype(np.float32)) * 1.8
    img = np.clip(img, 0, 255)
    img[person] = (40, 40, 46)
    items.update(shadow=shadow, tip=tip, person=person)
    return img.astype(np.uint8), sil, items


def _shadow_rule_cases():
    """
    The shadow-spot rule on drawn inputs, at the working size of a 20-megapixel frame: one blob per case.
    A case: (name, how dark the blob is against the shadow in units of the threshold, by how much the shadow around
    it varies as a share of the blob's depth, size (w, h) in px, what else is there, taken or not).
    Returns (cases, centre of every blob, the mask the rule gives, the map of the blobs).
    """
    thr = 8.46  # the threshold inside a full shadow at the usual settings
    cases = [
        # the owner's frames (the numbers are in the engine, at SHADOW_SPOT_*)
        ("the scuff in a hand's shadow, quality mode", 1.36, 0.61, (18, 9), None, True),
        ("the scuff in a hand's shadow, fast mode", 1.41, 0.50, (14, 9), None, True),
        ("a faint patch along the rim of a pool of light", 1.13, 0.30, (25, 8), None, False),
        ("another such patch", 1.07, 0.30, (11, 8), None, False),
        ("a piece of a hard shadow edge", 4.64, 0.98, (8, 20), None, False),
        # every limit from its other side
        ("a clear spot in an even shadow", 3.0, 0.20, (16, 12), None, True),
        ("a spot whose surroundings vary by 0.9 of its depth", 1.36, 0.90, (18, 9), None, False),
        ("a deep spot, the shadow around it varies by 14 levels", 3.5, 14.0 / (3.5 * thr), (16, 12), None, False),
        ("a deep spot, the shadow around it varies by 10 levels", 3.5, 10.0 / (3.5 * thr), (16, 12), None, True),
        ("a spot right next to the person", 1.6, 0.2, (18, 9), "person", False),
        ("a spot at the border of the frame", 1.6, 0.2, (18, 9), "border", False),
        ("a spot with other finds all around it", 1.6, 0.2, (18, 9), "busy", False),
        ("a long streak", 1.6, 0.2, (48, 8), None, False),
        ("a big patch", 1.6, 0.2, (90, 60), None, False),
        ("a light patch", 1.6, 0.2, (18, 9), "light", False),
    ]
    sw, sh = 1365, 2048
    l_med = np.full((sh, sw), 100.0, np.float32)
    dd = np.zeros((sh, sw), np.float32)
    lighter = np.zeros((sh, sw), np.float32)
    safe = np.ones((sh, sw), bool)
    extra = np.zeros((sh, sw), np.uint8)
    centres = []
    for i, (_, peak, vary, (bw, bh), what, _) in enumerate(cases):
        cx, cy = (12 if what == "border" else 200 + 320 * (i % 4)), 200 + 320 * (i // 4)
        depth = peak * thr
        l_med[cy - 150:cy + 150, cx:min(sw, cx + 150)] += vary * depth      # the shadow: two tones that meet at the blob
        blob = np.zeros((sh, sw), np.float32)
        cv2.ellipse(blob, (cx, cy), (bw // 2, bh // 2), 0, 0, 360, 1.0, -1, lineType=cv2.LINE_AA)
        blob = cv2.GaussianBlur(blob, (0, 0), 0.8)
        if what == "light":
            lighter += depth * blob
        else:
            dd += depth * blob
        if what == "person":
            safe[cy - 4:cy + 4, cx + bw // 2 + 3:cx + bw // 2 + 9] = False
        if what == "busy":
            extra[cy - bh:cy + bh:2, cx - bw:cx + bw:2] = 1
        centres.append((cx, cy))
    cand = ((dd > thr) | (lighter > thr)).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
    out = ENG._shadow_spots(np.arange(1, n), stats, labels, np.maximum(cand, extra), dd, np.full((sh, sw), thr, np.float32),
                            l_med - dd + lighter, l_med, safe, 1.8)
    return cases, centres, out, dd


def check_shadow():
    """
    A dirty spot inside a cast shadow is repaired (the owner's grey frame: a scuff under the shadow of a hand was
    the one mark the dust search kept, because inside a shadow it used to drop everything bigger than a speck);
    the shadow itself - its rim, its denser parts, the shadow under a shoe - is not.
    """
    bad, notes = [], []
    # 1. the rule itself, with the numbers measured on the owner's frames
    cases, centres, out, dd = _shadow_rule_cases()
    rows, cols = np.arange(out.shape[0])[:, None], np.arange(out.shape[1])[None, :]
    for (name, _, _, _, _, want), (cx, cy) in zip(cases, centres):
        got = bool(out[cy, cx])
        if got != want:
            bad.append(f"{name}: {'taken' if got else 'left'}, must be {'taken' if want else 'left'}")
        elif got and not bool(out[(dd > 1.8) & (np.abs(rows - cy) < 80) & (np.abs(cols - cx) < 80)].all()):
            bad.append(f"{name}: taken, but not whole (its faint rim would stay as a ring)")
    # 2. a whole frame, both speed modes
    w, h = 2800, 4200
    img, sil, g = _shadow_frame(w, h)
    gray = lambda im: im.astype(np.float32).mean(axis=2)  # noqa: E731
    grown = lambda m, k: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0  # noqa: E731
    names = ("stain", "faint", "gap", "rim", "contact")
    core = {n: g[n] > 0.5 for n in names}
    ring = {n: grown(core[n], 121) & ~grown(g[n] > 0.02, 31) & ~g["person"] for n in names}
    near_stain = grown(g["stain"] > 0.05, 61)
    marks = np.maximum.reduce([g[n] for n in names])
    in_shadow = (g["shadow"] > 0.98) & ~grown(marks > 0.02, 61)
    lit_floor = grown(g["shadow"] > 0.02, 241) & ~grown(g["shadow"] > 0.02, 81) & ~g["person"] & (g["tip"] < 0.01)
    depth = lambda a, n: float(np.median(a[ring[n]]) - a[core[n]].mean())  # noqa: E731
    base = dict(H.STD, scuffs=0, blur=0, cycCurve=0, seamOn=False, smokeOn=False, smokeAuto=True)
    o = gray(img)
    shadow0 = float(np.median(o[lit_floor]) - np.median(o[in_shadow]))

    def cleaned(mode, **over):
        oc = {}
        out_l, _ = _quiet(H.make_engine(E, sil).process, img, 8, dict(base, speedMode=mode, **over), out_cache=oc)
        return oc["heal_mask_full"] > 0, gray(_comp(img, out_l))

    for mode, left_max in (("quality", 0.80), ("fast", 0.40)):  # (the stand-in for the repair network only blurs: a big spot stays half visible)
        (h_on, c_on), (h_off, c_off) = cleaned(mode), cleaned(mode, shadowSpots=False)
        if not np.array_equal(h_on, cleaned(mode, shadowSpots=True)[0]):
            bad.append(f"{mode}: looking for dirt inside shadows must be the default (no 'shadowSpots' in the request)")
        if float(h_off[core["stain"]].mean()) > 0.0:
            bad.append(f"{mode}: the test frame is not what it should be: the spot inside the shadow is found without the rule")
        d0, d1 = depth(o, "stain"), depth(c_on, "stain")
        if float(h_on[core["stain"]].mean()) < 0.9 or d1 > left_max * d0:
            bad.append(f"{mode}: the dirty spot inside the shadow: {h_on[core['stain']].mean() * 100:.0f}% of it marked, {d0:.1f} -> {d1:.1f} levels")
        added = h_on & ~h_off
        if bool((added & ~near_stain).any()):
            bad.append(f"{mode}: the rule marked {int((added & ~near_stain).sum())} px of the shadow that are not the dirty spot")
        for n in names[1:]:
            if abs(depth(c_on, n) - depth(c_off, n)) > 0.05:
                bad.append(f"{mode}: '{n}' was changed by the rule: {depth(c_off, n):.1f} -> {depth(c_on, n):.1f} levels")
        shadow1 = float(np.median(c_on[lit_floor]) - np.median(c_on[in_shadow]))
        if abs(shadow1 - shadow0) > 0.03 * shadow0:
            bad.append(f"{mode}: the cast shadow itself changed: {shadow0:.1f} -> {shadow1:.1f} levels deep")
        if mode == "fast":
            notes.append(f"a dirty spot inside a cast shadow: {d0:.1f} -> {d1:.1f} levels (was left alone)")
            green, _ = _quiet(H.make_engine(E, sil).preview_action_mask, img, 8, dict(base, speedMode=mode))
            missed, extra = int((h_on & (green == 0)).sum()), int(((green > 0) & ~grown(h_on, 3)).sum())
            if missed or extra:
                bad.append(f"the green preview differs from the cleaning ({missed} px not shown, {extra} px shown but not cleaned)")
    report("shadow", not bad, "; ".join(notes) + f"; the rule on drawn spots: {len(cases)} cases, the owner's scuff taken, the rim of a shadow, a faint "
           "patch, a contact shadow, a streak and a light gap left; nothing else in the shadow is touched" if not bad else "wrong:\n  " + "\n  ".join(bad))


# ----------------------------------------------------------------------------------------------------------------------
# The pictures the window is sent (4.8.0)
# ----------------------------------------------------------------------------------------------------------------------
def check_sharp():
    """
    "The person looks blurred in the window, and is fine after Apply." The session works at <= 1080 px (masks,
    strokes, the cleaned proxy), and up to 4.7.0 the window was sent pictures of that size: in a large window or
    zoomed in, the whole photo was soft. Now the pictures are drawn at up to DISPLAY_LONG px: the photo at that
    size, and over it the layer of the working size, enlarged.
      * the size: twice the working size on a large frame, never larger than the frame, not at all where little
        would be gained; "previewLong" of the request overrules it (the checks against v3.2.1 ask for 1080);
        the working size ("preview_w" / "preview_h"), by which the window places everything, stays;
      * what the layer leaves alone IS the photo of that size, pixel for pixel - the person is as sharp in the
        cleaned picture as in the picture of the original, and several times sharper than the working picture
        enlarged;
      * the layer shows what it showed: reduced to the working size, the pictures are the working pictures (the
        cleaned photo and the mask view), also after the eraser, a light refresh and the exact picture;
      * the eraser brings the photo back (the specks it erased along are as dark as in the picture of the
        original), and what the brush paints away is gone in the larger picture too;
      * ironed clothing keeps the weave of the cloth: the photo takes only the change the ironing makes;
      * a small frame gets the working pictures, as before.
    """
    import base64
    bad, notes = [], []

    def dec(b64):
        return cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_COLOR)

    def fine(pic, zone):
        """Fine detail: the mean step between neighbouring pixels inside the zone (levels of 255)."""
        g = cv2.cvtColor(pic, cv2.COLOR_BGR2GRAY).astype(np.float32)
        d = np.abs(np.diff(g, axis=1))
        return float(d[zone[:, 1:] & zone[:, :-1]].mean())

    def gap(a, b, zone=None):
        """How far two pictures are apart (mean of the absolute difference, levels of 255)."""
        d = np.abs(a.astype(np.float32) - b.astype(np.float32)).mean(axis=2)
        return float(d.mean() if zone is None else d[zone].mean())

    # ---- 1. the size, by the rule alone
    for (fw, fh, asked), want in (
        ((5760, 3840, None), (2160, 1440)),      # his camera: twice the working size
        ((3840, 5760, None), (1440, 2160)),
        ((3000, 2000, None), (2160, 1440)),
        ((2000, 1500, None), (2000, 1500)),      # never larger than the frame itself
        ((1300, 900, None), None),               # less than a quarter larger than the working picture: not worth it
        ((1000, 700, None), None),               # a small frame: the working picture is the frame
        ((5760, 3840, 1080), None),              # the working size was asked for (the checks against v3.2.1)
        ((5760, 3840, 0), None),
        ((5760, 3840, 2880), (2880, 1920)),
        ((5760, 3840, 99999), (4320, 2880)),     # the request has a limit
        ((5760, 3840, "abc"), (2160, 1440)),     # nonsense: the usual size
    ):
        sc = min(1.0, 1080.0 / max(fw, fh))
        got = ENG._display_size(fw, fh, max(16, int(round(fw * sc))), max(16, int(round(fh * sc))), asked)
        if got != want:
            bad.append(f"size of the window pictures for a {fw}x{fh} frame, 'previewLong' {asked!r}: {got}, expected {want}")

    # ---- 2. a frame whose person has detail down to one pixel, as skin, hair and cloth have
    w, h = 3000, 2000
    img, sil = H.make_studio_image(w, h, n_dust=60, n_hair=4, seed=77)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_NEAREST) > 0.5
    f = img.astype(np.float32)
    f[person] += np.random.default_rng(11).normal(0.0, 12.0, (h, w)).astype(np.float32)[person][:, None]
    img = np.clip(f, 0, 255).astype(np.uint8)
    dust = [(int((0.66 + 0.02 * i) * w), int(0.70 * h)) for i in range(7)]   # a row of specks on the floor (see 3.)
    for x, y in dust:
        cv2.circle(img, (x, y), 3, tuple(int(v) - 40 for v in img[y, x]), -1, lineType=cv2.LINE_AA)
    # (smoke protection off, as in the owner's presets: with it the stand-in frame keeps parts of the floor
    #  uncleaned, and the row of specks must be something the search removes)
    params = dict(H.STD, speedMode="fast", smokeOn=False)

    def opened(image, matte, **over):
        eng = H.make_engine(E, matte)
        return eng, _quiet(eng.start_session, image, 8, dict(params, **over))

    def stroke(eng, r, pts, radius, erase=False, dress=False):
        return _quiet(eng.edit_session_mask, r["session_id"], "stroke", [{"x": x, "y": y, "norm": 1} for x, y in pts],
                      radius, erase, dress, 80.0, 1.0)

    e_d, r_d = opened(img, sil)                      # as the panel asks: the display pictures
    e_w, r_w = opened(img, sil, previewLong=1080)    # the working pictures, as up to 4.7.0
    pw, ph = r_d["preview_w"], r_d["preview_h"]
    dw, dh = 2160, 1440
    o_d, c_d, v_d = (dec(r_d[key]) for key in ("orig_jpg_b64", "comp_jpg_b64", "overlay_jpg_b64"))
    o_w, c_w, v_w = (dec(r_w[key]) for key in ("orig_jpg_b64", "comp_jpg_b64", "overlay_jpg_b64"))
    if (pw, ph) != (1080, 720) or (r_w["preview_w"], r_w["preview_h"]) != (pw, ph):
        bad.append(f"the working size of the window must stay 1080x720 for a 3000x2000 frame: {pw}x{ph} / {r_w['preview_w']}x{r_w['preview_h']}")
    if not (o_d.shape == c_d.shape == v_d.shape == (dh, dw, 3)):
        bad.append(f"the three pictures of a 3000x2000 frame must be 2160x1440: {o_d.shape}, {c_d.shape}, {v_d.shape}")
    if not (o_w.shape == c_w.shape == v_w.shape == (ph, pw, 3)):
        bad.append(f"with 'previewLong' 1080 the three pictures must be the working ones: {o_w.shape}, {c_w.shape}, {v_w.shape}")
    if bad:
        report("sharp", False, "wrong:\n  " + "\n  ".join(bad))
        return

    def reduced(pic):
        return cv2.resize(pic, (pw, ph), interpolation=cv2.INTER_AREA)

    def zones(eng):
        """(untouched, layer): where the layer shows nothing / everything, with room to spare, at the display size."""
        eff = eng._compute_effective_mask_small(eng._active_session)
        k = np.ones((25, 25), np.uint8)
        big = lambda m: cv2.resize(cv2.erode(m.astype(np.uint8), k), (dw, dh), interpolation=cv2.INTER_NEAREST) > 0  # noqa: E731
        return big(eff == 0), big(eff == 255)

    alone, layer = zones(e_d)
    inside = alone & (cv2.resize(person.astype(np.uint8), (dw, dh), interpolation=cv2.INTER_NEAREST) > 0)
    photo = cv2.cvtColor(cv2.resize(img, (dw, dh), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR)
    if not (inside.mean() >= 0.03 and layer.mean() >= 0.3):
        bad.append(f"test frame: {inside.mean():.1%} of it is the inside of the person, {layer.mean():.1%} is backdrop inside the layer")
    # (a) the picture of the original is the photo at that size
    if not (gap(o_d, photo) <= 2.5 and fine(o_d, inside) >= 0.8 * fine(photo, inside)):
        bad.append(f"the picture of the original is not the photo at 2160x1440: {gap(o_d, photo):.2f} levels apart, "
                   f"fine detail {fine(o_d, inside):.2f} of {fine(photo, inside):.2f}")
    # (b) what the layer leaves alone is that photo, pixel for pixel (the two JPEGs hold the same blocks there)
    if not np.array_equal(c_d[inside], o_d[inside]):
        bad.append(f"inside the person the cleaned picture must BE the picture of the original: "
                   f"{int(np.count_nonzero((c_d != o_d).any(axis=2) & inside))} pixels differ")
    # (c) ...and that is several times sharper than the working picture, enlarged as the window enlarges it
    f_disp, f_photo = fine(c_d, inside), fine(photo, inside)
    f_work = fine(cv2.resize(c_w, (dw, dh), interpolation=cv2.INTER_LINEAR), inside)
    if not (f_disp >= 0.8 * f_photo and f_disp >= 2.0 * f_work):
        bad.append(f"fine detail of the person: {f_disp:.2f} in the window picture, {f_photo:.2f} in the photo of that size, "
                   f"{f_work:.2f} in the working picture enlarged (must keep 80 % and be twice the latter)")

    # (d) the layer shows what it showed
    def same_layer(what, r_disp, r_work, zone_s=None, limit=1.0):
        cd, cw = dec(r_disp["comp_jpg_b64"]), dec(r_work["comp_jpg_b64"])
        vd, vw = dec(r_disp["overlay_jpg_b64"]), dec(r_work["overlay_jpg_b64"])
        if cd.shape != (dh, dw, 3) or vd.shape != (dh, dw, 3) or cw.shape != (ph, pw, 3):
            bad.append(f"{what}: the pictures changed their size ({cd.shape}, {vd.shape} / {cw.shape})")
            return cd
        back = cv2.erode((e_w._compute_effective_mask_small(e_w._active_session) == 255).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        zone = back if zone_s is None else (back & zone_s)
        g_c, g_v = gap(reduced(cd), cw, zone), gap(reduced(vd), vw)
        worst = float(cv2.GaussianBlur(np.abs(reduced(cd).astype(np.float32) - cw.astype(np.float32)).mean(axis=2), (0, 0), 2.0)[zone].max())
        if not (g_c <= limit and worst <= 4.0 and g_v <= 2.0):
            bad.append(f"{what}: reduced to the working size, the cleaned picture is {g_c:.2f} levels from the working one inside "
                       f"the layer (largest patch {worst:.2f}), the mask view {g_v:.2f} (at most {limit}, 4.0 and 2.0)")
        return cd

    same_layer("on opening", r_d, r_w)
    # (e) the mask view of that size carries the same tints as the working one (the two ways of drawing it)
    s_w = e_w._active_session
    eff_w = e_w._compute_effective_mask_small(s_w)
    marked_w = e_w._compute_marked_mask_small(s_w, eff_w)
    for mk in (marked_w, None):
        m = eff_w.astype(np.float32)[:, :, None] / 255.0
        red_a = 0.36 * (1.0 - m)
        grn_a = ENG.OVERLAY_GREEN * m if mk is None else (
            ENG.OVERLAY_GREEN * (mk.astype(np.float32)[:, :, None] / 255.0)
            + ENG.OVERLAY_GREEN_PALE * np.maximum(m - mk.astype(np.float32)[:, :, None] / 255.0, 0.0))
        tints = c_w.astype(np.float32) * (1.0 - red_a) + np.float32([18.0, 18.0, 178.0]) * red_a
        tints = tints * (1.0 - grn_a) + np.float32([52.0, 255.0, 16.0]) * grn_a
        new_way = ENG._overlay_display(c_w, eff_w, mk).astype(np.float32)
        old_way = dec(ENG._encode_overlay_jpg(c_w, eff_w, quality=100, marked_u8=mk)).astype(np.float32)
        d_new, d_old = float(np.abs(new_way - tints).max()), float(np.abs(old_way - tints).mean())
        if d_new > 1.01 or d_old > 2.0:
            bad.append(f"the mask view: the tints of _overlay_display are {d_new:.2f} levels from the rule at most (allowed 1), "
                       f"the JPEG of _encode_overlay_jpg {d_old:.2f} on average (allowed 2)")

    # ---- 3. the eraser, the brush, a light refresh, the exact picture: the same on both, and the size stays
    def dark(pic, at, core=1.5):
        """How dark a mark at `at` (frame pixels) is against the backdrop around it (levels of 255), at the size of the picture."""
        sc = pic.shape[0] / float(h)
        cx_, cy_ = int(round(at[0] * sc)), int(round(at[1] * sc))
        far, near = max(6, int(round(24 * sc))), max(0, int(round(core * sc)))
        around = pic[cy_ - far:cy_ + far + 1, cx_ - far:cx_ + far + 1].astype(np.float32).mean(axis=2)
        return float(np.median(around) - around[far - near:far + near + 1, far - near:far + near + 1].min())

    specks = lambda pic: float(np.mean([dark(pic, at) for at in dust]))  # noqa: E731

    # The eraser is drawn along the row of specks, which the search removes. Where it erased, the specks must be
    # back - in the larger picture as dark as in the picture of the original.
    d_photo, d_clean = specks(o_d), specks(c_d)
    if not (d_photo >= 15.0 and d_clean <= 0.3 * d_photo):
        bad.append(f"test frame: the specks are {d_photo:.1f} levels dark in the picture of the original and {d_clean:.1f} in the cleaned one")
    line_e = [(0.66 + 0.01 * i, 0.70) for i in range(13)]
    rd, rw = stroke(e_d, r_d, line_e, 26, erase=True), stroke(e_w, r_w, line_e, 26, erase=True)
    c_e = same_layer("after the eraser", rd, rw)
    d_erased, d_work, d_work_photo = specks(c_e), specks(dec(rw["comp_jpg_b64"])), specks(o_w)
    if not (d_erased >= 0.75 * d_photo and d_work >= 0.5 * d_work_photo):
        bad.append(f"the eraser must bring the photo back at the full size of the picture: where it erased, the specks are {d_erased:.1f} "
                   f"levels dark ({d_photo:.1f} in the picture of the original; the working pictures: {d_work:.1f} of {d_work_photo:.1f})")

    # The brush: a mark that the search leaves alone is painted away - in the larger picture too.
    mark = (int(0.20 * w), int(0.30 * h))
    marked_img = img.copy()
    cv2.circle(marked_img, mark, 9, tuple(int(v) - 45 for v in marked_img[mark[1], mark[0]]), -1, lineType=cv2.LINE_AA)
    spot = lambda pic: dark(pic, mark, core=4.0)  # noqa: E731

    e_m, r_m = opened(marked_img, sil, spots=0, seamOn=False)       # (the search takes nothing; the backdrop is still evened)
    s_photo, s_before = spot(dec(r_m["orig_jpg_b64"])), spot(dec(r_m["comp_jpg_b64"]))
    r_p = stroke(e_m, r_m, [(mark[0] / float(w), mark[1] / float(h))], 14)
    s_after = spot(dec(r_p["comp_jpg_b64"]))
    if not (s_photo >= 25.0 and s_before >= 0.7 * s_photo):
        bad.append(f"test frame: the mark is {s_photo:.0f} levels dark in the picture of the original and {s_before:.0f} in the cleaned one before the brush")
    if not s_after <= 0.3 * s_photo:
        bad.append(f"a mark painted over with the brush is still in the larger picture: {s_photo:.0f} -> {s_after:.0f} levels")
    _quiet(e_m.close_session, r_m["session_id"])

    moved = dict(params, spots=40, seam=30)
    recompute = lambda eng, r, **k: _quiet(eng.recompute_session, r["session_id"], dict(moved), True, None, **k)  # noqa: E731
    same_layer("after a light refresh", recompute(e_d, r_d, quick=True), recompute(e_w, r_w, quick=True))
    rd, rw = recompute(e_d, r_d, background=True), recompute(e_w, r_w, background=True)
    if rd.get("exact") is not True or rw.get("exact") is not True:
        bad.append("the exact picture did not come")
    else:
        c_x = same_layer("the exact picture", rd, rw)
        alone_x, _ = zones(e_d)
        inside_x = alone_x & inside
        if not np.array_equal(c_x[inside_x], o_d[inside_x]) or not inside_x.mean() >= 0.03:
            bad.append("after the edits and the recomputes the inside of the person must still BE the picture of the original")

    # ---- 4. ironed clothing keeps the weave of the cloth
    gimg, core, g = _garment_frame()
    gh, gw = gimg.shape[:2]
    matte = cv2.resize(core, (1024, 1024), interpolation=cv2.INTER_AREA)
    e_g, r_g = opened(gimg, matte, dressSmooth=True, dressStrength=80)
    e_gw, r_gw = opened(gimg, matte, dressSmooth=True, dressStrength=80, previewLong=1080)
    o_g, c_g, c_gw = dec(r_g["orig_jpg_b64"]), dec(r_g["comp_jpg_b64"]), dec(r_gw["comp_jpg_b64"])
    if c_g.shape != (gh, gw, 3) or o_g.shape != (gh, gw, 3):
        bad.append(f"a {gw}x{gh} frame: the pictures must have the size of the frame itself, they have {c_g.shape}")
    else:
        cloth = cv2.erode(g["dress"].astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
        cloth_s = cv2.resize(cloth.astype(np.uint8), (c_gw.shape[1], c_gw.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        o_gw = dec(r_gw["orig_jpg_b64"])
        near_fold = cv2.dilate((np.abs(g["fold"]) > 0.02).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0

        def creases(pic):
            """How much of the drawn creases is in a picture (about 1 = as drawn, 0 = gone), measured at its own size."""
            size = (pic.shape[1], pic.shape[0])
            field = np.log1p(cv2.resize(g["wrinkles"], size, interpolation=cv2.INTER_AREA))
            zone = cv2.resize((cloth & ~near_fold).astype(np.uint8), size, interpolation=cv2.INTER_NEAREST) > 0
            clean = cv2.resize(np.ascontiguousarray(g["clean"][:, :, 1]), size, interpolation=cv2.INTER_AREA)
            resid = np.log(pic[:, :, 1].astype(np.float32) / 255.0 + 0.02) - np.log(clean / 255.0 + 0.02)
            sigma = 25.0 * size[0] / gw
            resid = resid - cv2.GaussianBlur(resid, (0, 0), sigma)
            field = field - cv2.GaussianBlur(field, (0, 0), sigma)
            return float((resid[zone] * field[zone]).sum() / (field[zone] * field[zone]).sum())

        left_d, left_w = creases(c_g) / creases(o_g), creases(c_gw) / creases(o_gw)   # what the ironing leaves of them
        kept = fine(c_g, cloth) / max(1e-6, fine(o_g, cloth))
        weave = lambda pic: (pic[:, :, 1].astype(np.float32) - cv2.GaussianBlur(pic[:, :, 1].astype(np.float32), (0, 0), 1.5))[cloth]  # noqa: E731
        # Is it the weave of the photo, thread for thread? (The two pictures are JPEGs of a weave two levels deep:
        # about 0.8 is what they can agree. An enlarged layer gives next to nothing, a wrong sign a negative number.)
        own = float(np.corrcoef(weave(c_g), weave(o_g))[0, 1])
        if not own >= 0.6:
            bad.append(f"ironed clothing: the fine detail of the cloth is not that of the photo (correlation {own:.2f}, at least 0.60)")
        if not left_w <= 0.85:
            bad.append(f"test frame: the ironing leaves {left_w:.0%} of the creases in the working picture")
        if not abs(left_d - left_w) <= 0.12:
            bad.append(f"ironed clothing: the window picture keeps {left_d:.0%} of the creases, the working picture {left_w:.0%} - the same ironing must show")
        if not kept >= 0.8:
            bad.append(f"ironed clothing lost the weave of the cloth: {kept:.0%} of the fine detail of the photo is left (at least 80 %)")
        r_off = _quiet(e_g.dress_preview_session, r_g["session_id"], False, 80.0)
        c_off = dec(r_off["comp_jpg_b64"])
        deep = cv2.erode(cloth.astype(np.uint8), np.ones((65, 65), np.uint8)) > 0
        if c_off.shape != c_g.shape or not np.array_equal(c_off[deep], o_g[deep]):
            bad.append("clothing switched off: the cloth must be the photo again, at the size of the other pictures")
        # Apply gives the layer the window showed. Compared at a low strength, where the share of the creases that
        # is left answers every step of the slider (about half at 10, seven tenths at 5; at 80 hardly any are left
        # whatever the strength, and an Apply that irons with another one would not show).
        r_low = _quiet(e_g.dress_preview_session, r_g["session_id"], True, 10.0)
        left_low = creases(dec(r_low["comp_jpg_b64"])) / creases(o_g)
        lay = _quiet(e_g.apply_session, r_g["session_id"], 100.0, False, True, 10.0)[0]
        la = lay[:, :, 3:4].astype(np.float32) / 255.0
        applied = np.clip(gimg.astype(np.float32) * (1.0 - la) + lay[:, :, :3].astype(np.float32) * la, 0, 255).astype(np.uint8)
        left_app = creases(applied) / creases(gimg)
        if not 0.25 <= left_low <= 0.75:
            bad.append(f"test frame: at strength 10 the window shows {left_low:.0%} of the creases left - too few or too many to compare with Apply")
        if not abs(left_app - left_low) <= 0.10:
            bad.append(f"ironed clothing: the layer of Apply keeps {left_app:.0%} of the creases, the window showed {left_low:.0%} at the same "
                       f"strength - Apply must iron as the window did")
        notes.append(f"ironed clothing keeps {kept:.0%} of the weave (the photo's own: correlation {own:.2f}) and shows the same ironing "
                     f"({left_d:.0%} of the creases left; working picture: {left_w:.0%}); at strength 10 the window leaves {left_low:.0%}, "
                     f"the layer of Apply {left_app:.0%}")

    # ---- 5. a small frame: the working pictures are the frame
    simg, ssil = H.make_studio_image(900, 600, n_dust=20, n_hair=2, seed=3)
    e_s, r_s = opened(simg, ssil)
    if dec(r_s["comp_jpg_b64"]).shape != (600, 900, 3) or dec(r_s["orig_jpg_b64"]).shape != (600, 900, 3) \
            or e_s._active_session.get("orig_disp_bgr") is not None:
        bad.append("a 900x600 frame must get pictures of 900x600")

    report("sharp", not bad,
           (f"a 3000x2000 frame: the window gets pictures of 2160x1440 and still works at 1080x720; inside the person the cleaned "
            f"picture is the photo of that size, pixel for pixel: fine detail {f_disp:.1f} levels (the photo: {f_photo:.1f}; the "
            f"working picture enlarged: {f_work:.1f}); the layer shows what it showed, also after the eraser, a light refresh and "
            f"the exact picture; the eraser brings the specks of the photo back ({d_clean:.1f} -> {d_erased:.1f} levels, the photo: "
            f"{d_photo:.1f}), the brush paints a mark away ({s_photo:.0f} -> {s_after:.0f} levels); "
            + "; ".join(notes) + "; a small frame gets its own size")
           if not bad else "wrong:\n  " + "\n  ".join(bad))


# ----------------------------------------------------------------------------------------------------------------------
# Steps back and forward for the mask edits of the big window
# ----------------------------------------------------------------------------------------------------------------------
def check_undo():
    bad = []
    w, h = 1500, 2000
    img, sil = H.make_studio_image(w, h, n_dust=60, n_hair=4, seed=77)
    params = dict(H.STD, speedMode="fast", smokeAuto=True)

    def opened():
        eng = H.make_engine(E, sil)
        return eng, _quiet(eng.start_session, img, 8, dict(params))

    def state(eng):
        s = eng._active_session
        return (s["user_paint_u8"].copy(), s["user_erase_u8"].copy(), bool(s.get("inverted", False)), s["clean_paint_small_bgr"].copy(),
                s["auto_mask_small_u8"].copy(), s["repair_mask_small_u8"].copy(), bool(s.get("mask_detached", False)))

    def same(a, b):
        return all(np.array_equal(x, y) if isinstance(x, np.ndarray) else x == y for x, y in zip(a, b))

    def edit(eng, sid, op, pts=None, erase=True, radius=24):
        return _quiet(eng.edit_session_mask, sid, op, pts, radius, erase, False, 45.0)

    def line(x0, y0, x1, y1):
        return [{"x": x0, "y": y0, "norm": 1}, {"x": x1, "y": y1, "norm": 1}]

    pics = ("comp_jpg_b64", "overlay_jpg_b64")
    eng, r0 = opened()
    sid = r0["session_id"]
    s0 = state(eng)

    # 1. nothing to take back on a fresh window
    r = edit(eng, sid, "undo")
    if r.get("stepped") is not False or r.get("history") != {"undo": 0, "redo": 0} or not same(state(eng), s0) or any(r[k] != r0[k] for k in pics):
        bad.append(f"a step back on a fresh window must change nothing: {r.get('stepped')}, {r.get('history')}")

    # 2. every kind of edit goes back to exactly what was there, and forward again to exactly what it made
    edits = [("eraser stroke", "stroke", line(0.15, 0.80, 0.35, 0.86), True),
             ("brush stroke", "stroke", line(0.70, 0.30, 0.85, 0.36), False),
             ("fill", "fill", None, True), ("clear", "clear", None, True), ("invert", "invert", None, True),
             ("stroke on an inverted mask", "stroke", line(0.20, 0.20, 0.30, 0.25), True)]
    trail = [(s0, r0)]
    for name, op, pts, erase in edits:
        r = edit(eng, sid, op, pts, erase)
        if r.get("history") != {"undo": len(trail), "redo": 0} or "stepped" in r:
            bad.append(f"{name}: history {r.get('history')} after {len(trail)} edits")
        if same(state(eng), trail[-1][0]):
            bad.append(f"the test is not what it should be: the {name} changed nothing")
        trail.append((state(eng), r))
    for i in range(len(edits) - 1, -1, -1):          # all the way back
        r = edit(eng, sid, "undo")
        if r.get("stepped") is not True or r.get("history") != {"undo": i, "redo": len(edits) - i}:
            bad.append(f"step back over the {edits[i][0]}: {r.get('stepped')}, {r.get('history')}")
        if not same(state(eng), trail[i][0]):
            bad.append(f"step back over the {edits[i][0]}: the mask or the preview is not what it was before that edit")
        elif any(r[k] != trail[i][1][k] for k in pics):
            bad.append(f"step back over the {edits[i][0]}: the pictures are not the ones shown before that edit")
    for i in range(1, len(edits) + 1):                # and forward again
        r = edit(eng, sid, "redo")
        if r.get("stepped") is not True or not same(state(eng), trail[i][0]) or any(r[k] != trail[i][1][k] for k in pics):
            bad.append(f"step forward over the {edits[i - 1][0]}: not what that edit had made")
    if edit(eng, sid, "redo").get("stepped") is not False:
        bad.append("a step forward with nothing taken back must say so")

    # 3. a new edit after a step back: what was taken back can no longer be made again
    eng, r0 = opened()
    sid = r0["session_id"]
    edit(eng, sid, "stroke", line(0.15, 0.80, 0.35, 0.86), True)
    edit(eng, sid, "undo")
    r = edit(eng, sid, "stroke", line(0.60, 0.80, 0.80, 0.86), True)
    if r.get("history") != {"undo": 1, "redo": 0} or edit(eng, sid, "redo").get("stepped") is not False:
        bad.append(f"a new edit after a step back must drop the steps forward: {r.get('history')}")
    # ...and the history is not endless
    for i in range(ENG.EDIT_HISTORY_MAX + 8):
        r = edit(eng, sid, "stroke", [{"x": 0.1 + 0.015 * i, "y": 0.5, "norm": 1}], True, 10)
    if r.get("history") != {"undo": ENG.EDIT_HISTORY_MAX, "redo": 0}:
        bad.append(f"{ENG.EDIT_HISTORY_MAX + 9} edits must leave {ENG.EDIT_HISTORY_MAX} steps: {r.get('history')}")

    # 4. the sliders were moved in between (light and full recompute): the edit is still taken back, and the window
    #    is then exactly the window of a session that never had that edit; Apply gives the same layer as well
    moved = dict(params, spots=92, edge=80)
    for quick in (True, False):
        eng, r0 = opened()
        sid = r0["session_id"]
        twin, t0 = opened()
        edit(eng, sid, "stroke", line(0.15, 0.80, 0.35, 0.86), True)       # erased by accident
        edit(eng, sid, "stroke", line(0.70, 0.30, 0.85, 0.36), False)      # painted by accident
        r_re = _quiet(eng.recompute_session, sid, dict(moved), True, None, quick)
        t_re = _quiet(twin.recompute_session, t0["session_id"], dict(moved), True, None, quick)
        if r_re.get("history") != {"undo": 2, "redo": 0} or t_re.get("history") != {"undo": 0, "redo": 0}:
            bad.append(f"{'light' if quick else 'full'} recompute: the steps must survive it: {r_re.get('history')}")
        if any(r_re[k] == t_re[k] for k in pics):
            bad.append("the test is not what it should be: the two strokes do not show after the recompute")
        edit(eng, sid, "undo")
        r = edit(eng, sid, "undo")
        if r.get("history") != {"undo": 0, "redo": 2} or not same(state(eng), state(twin)) or any(r[k] != t_re[k] for k in pics):
            bad.append(f"{'light' if quick else 'full'} recompute, then two steps back: the window differs from one that never had the strokes")
        a = _quiet(eng.apply_session, sid, 100.0, False, False, 45.0, None, dict(moved))
        b = _quiet(twin.apply_session, t0["session_id"], 100.0, False, False, 45.0, None, dict(moved))
        if not np.array_equal(a[0], b[0]):
            bad.append(f"{'light' if quick else 'full'} recompute, two steps back, Apply: the layer differs from the layer without the strokes")
    # a recompute that drops the edits on purpose drops their history too
    eng, r0 = opened()
    sid = r0["session_id"]
    edit(eng, sid, "stroke", line(0.15, 0.80, 0.35, 0.86), True)
    r = _quiet(eng.recompute_session, sid, dict(moved), False, None, True)
    if r.get("history") != {"undo": 0, "redo": 0} or edit(eng, sid, "undo").get("stepped") is not False:
        bad.append(f"a recompute without the edits must clear the steps: {r.get('history')}")

    # 5. a step forward, then Apply: the layer of the edit (the eraser leaves the zone alone)
    eng, r0 = opened()
    sid = r0["session_id"]
    twin, t0 = opened()
    for e, s in ((eng, sid), (twin, t0["session_id"])):
        edit(e, s, "stroke", line(0.15, 0.80, 0.35, 0.86), True)
    edit(eng, sid, "undo")
    edit(eng, sid, "redo")
    a = _quiet(eng.apply_session, sid, 100.0, False, False, 45.0)
    b = _quiet(twin.apply_session, t0["session_id"], 100.0, False, False, 45.0)
    if not np.array_equal(a[0], b[0]):
        bad.append("back and forward again, Apply: the layer differs from the layer of the edit itself")

    # 6. over HTTP, the way the plugin asks
    note = ""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from fastapi.testclient import TestClient
    except Exception:
        TestClient = None
        note = "; HTTP part SKIPPED (pip install httpx)"
    if TestClient is not None:
        srv = H.load_server()
        keep = srv.ENGINE, srv.ENGINE_ERROR
        real_out = sys.stdout
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
        try:
            srv.ENGINE, srv.ENGINE_ERROR = H.make_engine(E, sil), None
            with TestClient(srv.app, base_url=SRV_URL) as client:
                meta = json.dumps({"width": w, "height": h, "channels": 3, "bitDepth": 8, "hasSelection": False, "jobId": "u", "params": params}).encode("utf-8")
                j0 = client.post("/session/start", content=struct.pack("<I", len(meta)) + meta + np.ascontiguousarray(img).tobytes()).json()
                post = lambda **body: client.post("/session/mask-edit", json=dict(body, session_id=j0["session_id"])).json()  # noqa: E731
                j1 = post(op="stroke", points=line(0.15, 0.80, 0.35, 0.86), radius_px=24, erase=True)
                j2 = post(op="undo")
                j3 = post(op="redo")
                j4 = post(op="undo")
                j5 = post(op="undo")
                if j1.get("history") != {"undo": 1, "redo": 0} or j2.get("stepped") is not True or j2.get("history") != {"undo": 0, "redo": 1} or j2["comp_jpg_b64"] != j0["comp_jpg_b64"]:
                    bad.append(f"HTTP: a stroke, then a step back: {j1.get('history')}, {j2.get('stepped')}, {j2.get('history')}")
                if j3.get("stepped") is not True or j3["comp_jpg_b64"] != j1["comp_jpg_b64"] or j4.get("stepped") is not True or j5.get("stepped") is not False:
                    bad.append(f"HTTP: forward, back, back: {j3.get('stepped')}, {j4.get('stepped')}, {j5.get('stepped')}")
                jr = client.post("/session/recompute", json=dict(session_id=j0["session_id"], params=dict(params, spots=85), preserve_edits=True, quick=True)).json()
                if jr.get("history") != {"undo": 0, "redo": 1}:
                    bad.append(f"HTTP: /session/recompute must report the steps: {jr.get('history')}")
        finally:
            sys.stdout.close()
            sys.stdout = real_out
            srv.ENGINE, srv.ENGINE_ERROR = keep
    report("undo", not bad, f"{len(edits)} kinds of mask edits go back and forward exactly; also after the sliders were moved (light and full recompute); "
                            f"Apply after a step back == Apply without the edit; {ENG.EDIT_HISTORY_MAX} steps are kept{note}"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_exact():
    """
    The exact picture comes by itself: recompute_session(background=True) - see engine.py.
    Nothing here depends on timing: a background run is either held at one of its progress points by the check
    (Gate) while the other requests are made, or told to give way at its k-th safe place.
    """
    # (the console of the engine is silenced once for the whole group: _quiet() swaps sys.stdout, and that cannot
    #  be done from two threads at a time)
    bad, n_places, tried = _quiet(_exact_cases)
    report("exact", not bad,
           f"a background recompute gives the frame of a full one ({n_places} safe places); it gave way at {tried} of them with the "
           "session untouched and the next run correct; strokes are answered and kept meanwhile, the clothing switch too; new "
           "values, a slider taken, Apply, closing and another photo stop it; Apply waits for the frame it needs (computed "
           "once); the user's own mask is never replaced"
           if not bad else "wrong:\n   " + "\n   ".join(bad))


def _exact_cases():
    import hashlib
    import threading

    bad = []
    w, h = 2600, 1740  # (the long side must reach PREVIEW_PROXY_MIN_DIM, or there is no quick preview to replace)
    img, sil = H.make_studio_image(w, h, n_dust=70, n_hair=6, seed=5, rgba=True)
    base = dict(H.STD, speedMode="quality", smokeAuto=True, autoFractions=False)
    moved = dict(base, spots=88, scuffs=80, blur=25)   # the sliders after the user moved them
    moved_again = dict(moved, scuffs=40)
    stroke_a = [{"x": 0.30, "y": 0.80, "norm": 1}, {"x": 0.36, "y": 0.83, "norm": 1}, {"x": 0.40, "y": 0.80, "norm": 1}]
    stroke_b = [{"x": 0.70, "y": 0.85, "norm": 1}, {"x": 0.76, "y": 0.86, "norm": 1}]

    def state(eng):
        """Everything of the session that a recompute or a mask edit can change, as one short text."""
        s = eng._active_session
        hsh = hashlib.sha1()
        for key in ("cleaned_base_rgba", "core_mask_u8", "clean_base_small_bgr", "clean_paint_small_bgr",
                    "auto_mask_small_u8", "repair_mask_small_u8", "user_paint_u8", "user_erase_u8"):
            hsh.update(np.ascontiguousarray(s[key]).tobytes())
        hsh.update(repr((bool(s["base_stale"]), bool(s["mask_detached"]), bool(s["inverted"]), bool(s["fill_all"]),
                         sorted(s["params"].items()), len(s["history"]["undo"]), len(s["history"]["redo"]))).encode())
        return hsh.hexdigest()

    def pictures(ans):
        return ans.get("comp_jpg_b64"), ans.get("overlay_jpg_b64")

    def opened():
        """A window with the quick preview for `moved` on screen: the real frame is still the one for `base`."""
        eng = H.make_engine(E, sil)
        first = eng.start_session(img, 8, dict(base))
        sid = first["session_id"]
        ans = eng.recompute_session(sid, dict(moved), True, None, True)
        if first.get("exact") is not True or not isinstance(first.get("rev"), int) or ans.get("quick") is not True \
                or ans.get("exact") is not False or ans.get("rev") != first.get("rev", 0) + 1:
            bad.append(f"opening must answer exact=True with a rev, a light refresh quick=True, exact=False and the next rev: "
                       f"{first.get('exact')}, {first.get('rev')} / {ans.get('quick')}, {ans.get('exact')}, {ans.get('rev')}")
        return eng, sid

    def recompute(eng, sid, params, quick=False, background=False, cb=None):
        return eng.recompute_session(sid, dict(params), True, cb, quick, background)

    def stroke(eng, sid, pts, erase, radius=24.0):
        return eng.edit_session_mask(sid, "stroke", pts, radius, erase, False, 45.0)

    def apply(eng, sid, params, cb=None, follow=False):
        return eng.apply_session(sid, 100.0, False, False, 45.0, cb, dict(params), follow)

    class Gate:
        """A progress callback that holds the run at its first progress point from `pct` on, until open()."""
        def __init__(self, pct=79):
            self.pct, self.reached, self.go, self.used = pct, threading.Event(), threading.Event(), False
            self.gave_up = False

        def __call__(self, pct, txt):
            if not self.used and pct >= self.pct:
                self.used = True
                self.reached.set()
                # (the check opens the gate within seconds. The limit matters only when the engine is broken and
                #  the request that should have been answered meanwhile waits for this very run.)
                if not self.go.wait(45):
                    self.gave_up = True

        def holding(self):
            """True while the run stands at the gate: what was answered before this turned False was answered
            'meanwhile'. (A request that had to wait until the gate gave up was not.)"""
            return self.reached.is_set() and not self.go.is_set() and not self.gave_up

        def open(self):
            self.go.set()

    def in_thread(fn):
        box = {}

        def run():
            try:
                box["ans"] = fn()
            except BaseException as exc:  # noqa: B036  (the check must see whatever came out)
                box["err"] = exc

        th = threading.Thread(target=run, daemon=True)
        th.start()
        return th, box

    def held_run(eng, sid, params=moved):
        """A background recompute, held in its middle: (gate, thread, box of its answer)."""
        gate = Gate()
        th, box = in_thread(lambda: recompute(eng, sid, params, background=True, cb=gate))
        if not gate.reached.wait(120):
            gate.open()
            th.join(120)
            raise RuntimeError(f"the background run did not reach its middle: {box}")
        return gate, th, box

    def wait_for_waiter(eng):
        for _ in range(1200):
            if eng._compute_waiters > 0:
                return True
            time.sleep(0.01)
        return False

    def idle(eng):
        return (not eng._compute_lock.locked() and not eng.lock.locked() and eng._active_jobs == 0 and eng._bg_runs == 0
                and eng._compute_waiters == 0 and getattr(eng._bg_local, "check", None) is None and eng._bg_follower is None)

    def gave_way(ans):
        return isinstance(ans, dict) and ans.get("superseded") is True and "comp_jpg_b64" not in ans

    # ---- 1. a background recompute gives exactly what a recompute the user waits for gives
    eng, sid = opened()
    light_state = state(eng)
    ref = recompute(eng, sid, moved)
    ref_state = state(eng)
    eng, sid = opened()
    if state(eng) != light_state:
        bad.append("two windows opened the same way differ (the check itself is not repeatable)")
    cold_cache = dict(eng._active_session["stage_cache"])
    plain_checkpoint = eng._checkpoint
    places = [0]

    def counting():
        if getattr(eng._bg_local, "check", None) is not None:
            places[0] += 1
        plain_checkpoint()

    eng._checkpoint = counting
    ans = recompute(eng, sid, moved, background=True)
    eng._checkpoint = plain_checkpoint
    n_places = places[0]
    if pictures(ans) != pictures(ref) or state(eng) != ref_state or ans.get("exact") is not True or ans.get("quick") is not False \
            or ans.get("rev") != ref.get("rev") or ans.get("superseded") or ans.get("skipped") or not idle(eng):
        bad.append("a background recompute must give the pictures, the session and the answer of a full recompute")
    if n_places < 20:
        bad.append(f"a background recompute passed only {n_places} safe places")

    # ---- 2. it gives way at every safe place and leaves nothing behind; the next run ends with the same frame
    eng, sid = opened()
    sess = eng._active_session
    plain_checkpoint = eng._checkpoint  # (of this engine: the one above belongs to the window before)
    tried, wrong_at, warm = 0, [], {}
    resume_at = {max(1, n_places // 4), max(1, n_places // 2), max(1, (3 * n_places) // 4)}
    for k in range(1, n_places + 1):
        if not FULL and 3 < k < n_places - 2 and k % 3 and k not in resume_at:
            continue
        tried += 1
        sess["stage_cache"] = dict(cold_cache)  # (as if no run had been here before: every place is met again)
        seen = [0]

        def waiter_at_k():
            if getattr(eng._bg_local, "check", None) is not None:
                seen[0] += 1
                if seen[0] == k:
                    eng._compute_waiters += 1  # from here on somebody is waiting for the frame
            plain_checkpoint()

        eng._checkpoint = waiter_at_k
        try:
            ans = recompute(eng, sid, moved, background=True)
        finally:
            eng._checkpoint = plain_checkpoint
            if seen[0] >= k:
                eng._compute_waiters -= 1
        if seen[0] < k or not gave_way(ans) or state(eng) != light_state or not idle(eng):
            wrong_at.append(k)
        if k in resume_at:
            warm[k] = dict(sess["stage_cache"])
    if wrong_at:
        bad.append(f"giving way at safe place(s) {wrong_at} of {n_places}: the answer must be 'superseded', the session untouched, the locks free")
    # (the cache now holds whatever the last run finished - nearly everything)
    ans = recompute(eng, sid, moved, background=True)
    if pictures(ans) != pictures(ref) or state(eng) != ref_state:
        bad.append("after giving way at the last safe place, the next background run must end with the frame of an undisturbed one")
    for k in sorted(warm):
        eng, sid = opened()
        eng._active_session["stage_cache"] = warm[k]  # what a run that gave way at place k left behind
        ans = recompute(eng, sid, moved, background=True)
        if pictures(ans) != pictures(ref) or state(eng) != ref_state:
            bad.append(f"after giving way at safe place {k}, the next background run must end with the frame of an undisturbed one")

    # ---- 3. the brush and the eraser are answered while the run computes, and stay in the result
    eng, sid = opened()
    stroke(eng, sid, stroke_a, False)
    stroke(eng, sid, stroke_b, True, 30.0)
    ref_drawn = recompute(eng, sid, moved)
    ref_drawn_state = state(eng)
    eng, sid = opened()
    gate, th, box = held_run(eng, sid)
    s1 = stroke(eng, sid, stroke_a, False)
    s2 = stroke(eng, sid, stroke_b, True, 30.0)
    answered_meanwhile = th.is_alive() and gate.holding()
    gate.open()
    th.join(120)
    ans = box.get("ans") or {}
    if not answered_meanwhile:
        bad.append("brush strokes must be answered while a background recompute is still computing")
    if s1.get("exact") is not False or s2.get("exact") is not False or not (s1.get("rev", 0) < s2.get("rev", 0) < ans.get("rev", 0)):
        bad.append(f"strokes during a background run: exact must stay False and the rev must grow: {s1.get('rev')}, {s2.get('rev')}, {ans.get('rev')}")
    if pictures(ans) != pictures(ref_drawn) or state(eng) != ref_drawn_state or ans.get("exact") is not True \
            or ans.get("history") != {"undo": 2, "redo": 0} or not idle(eng):
        bad.append("strokes made during a background run: the result must be that of 'the strokes, then a full recompute'")

    # ---- 3b. the clothing switch used while the run computes: the exact pictures are drawn with the clothing as
    #          the window asked for it last, not as it was when the run started
    eng, sid = opened()
    ref_dressed = recompute(eng, sid, dict(moved, dressSmooth=True, dressStrength=90))
    eng, sid = opened()
    gate, th, box = held_run(eng, sid)  # (it starts with the clothing switch off)
    worn = eng.dress_preview_session(sid, True, 90.0)
    worn_meanwhile = th.is_alive() and gate.holding()
    gate.open()
    th.join(120)
    ans = box.get("ans") or {}
    if not worn_meanwhile:
        bad.append("the clothing switch must be answered while a background recompute is still computing")
    if pictures(ref_dressed) == pictures(ref):
        bad.append("the clothing switch changes nothing on the frame of this check: the check is blind")
    elif pictures(ans) != pictures(ref_dressed) or not worn.get("comp_jpg_b64") or worn.get("exact") is not False or not idle(eng):
        bad.append("the clothing switch used during a background run: the exact pictures must show the clothing as the window asked last")
    # ...and a run that starts after the switch was used draws with what its own request says
    ans = recompute(eng, sid, dict(moved_again, dressSmooth=False), background=True)
    off_again = recompute(eng, sid, dict(moved_again, dressSmooth=False))
    if pictures(ans) != pictures(off_again):
        bad.append("a background run must draw the clothing as its own request says when nothing was said after it")

    # ---- 4. new slider values go first: the run gives way, the session is as if it had never started
    eng, sid = opened()
    ref_light2 = recompute(eng, sid, moved_again, quick=True)
    ref_light2_state = state(eng)
    eng, sid = opened()
    gate, th, box = held_run(eng, sid)
    th2, box2 = in_thread(lambda: recompute(eng, sid, moved_again, quick=True))
    waited = wait_for_waiter(eng)
    gate.open()
    th.join(120)
    th2.join(120)
    ans2 = box2.get("ans") or {}
    if not waited or not gave_way(box.get("ans")) or pictures(ans2) != pictures(ref_light2) or state(eng) != ref_light2_state \
            or ans2.get("exact") is not False or not idle(eng):
        bad.append("new slider values during a background run: the run must give way and the light refresh must come out as without it")
    # ...and so does an older background run for a newer one
    gate, th, box = held_run(eng, sid, moved_again)
    th2, box2 = in_thread(lambda: recompute(eng, sid, moved, background=True))
    waited = wait_for_waiter(eng)
    gate.open()
    th.join(120)
    th2.join(120)
    ans2 = box2.get("ans") or {}
    if not waited or not gave_way(box.get("ans")) or ans2.get("exact") is not True or pictures(ans2) != pictures(ref) or not idle(eng):
        bad.append("a newer background run must make the older one give way, and come out as an undisturbed one")

    # ---- 4b. the window says that a slider was taken (stop_background): the run stops although nobody waits for
    #          the frame yet; a run asked for afterwards is not affected
    eng, sid = opened()
    gate, th, box = held_run(eng, sid)
    told = eng.stop_background(sid)
    gate.open()
    th.join(120)
    if told != {"ok": True, "stopped": True} or not gave_way(box.get("ans")) or state(eng) != light_state or not idle(eng):
        bad.append(f"stop_background during a background run: the run must stop and leave the session untouched ({told})")
    if eng.stop_background(sid) != {"ok": True, "stopped": False} or eng.stop_background("another-window") != {"ok": True, "stopped": False}:
        bad.append("stop_background with no background run, or for another window, must answer stopped=False")
    ans = recompute(eng, sid, moved, background=True)
    if pictures(ans) != pictures(ref) or state(eng) != ref_state or not idle(eng):
        bad.append("a background run asked for after stop_background must run to its end")
    # ...and a run that still waits for its turn when the window says so does not start at all
    eng, sid = opened()
    runs = []
    plain_process = eng.process

    def counted_process(*a, **k):
        runs.append(1)
        return plain_process(*a, **k)

    eng.process = counted_process
    front = Gate()
    th, box = in_thread(lambda: recompute(eng, sid, moved, cb=front))            # a recompute the user waits for...
    front.reached.wait(120)
    th2, box2 = in_thread(lambda: recompute(eng, sid, moved, background=True))   # ...and a background one behind it
    for _ in range(1200):
        if eng._bg_runs == 1 and eng._compute_waiters == 1:
            break
        time.sleep(0.01)
    told = eng.stop_background(sid)
    front.open()
    th.join(120)
    th2.join(120)
    eng.process = plain_process
    if told != {"ok": True, "stopped": True} or not gave_way(box2.get("ans")) or len(runs) != 1 or state(eng) != ref_state or not idle(eng):
        bad.append(f"stop_background for a run that still waits for its turn: it must not start (frames computed: {len(runs)}, {told})")

    # ---- 5. Apply: waits for a run that computes the very frame it needs; stops it otherwise. The layer is the same.
    eng, sid = opened()
    ref_layer = apply(eng, sid, moved)[0]
    for follow in (True, False):
        eng, sid = opened()
        runs = []
        plain_process = eng.process

        def counted(*a, **k):
            runs.append(1)
            return plain_process(*a, **k)

        eng.process = counted
        shown = []
        gate, th, box = held_run(eng, sid)
        th2, box2 = in_thread(lambda: apply(eng, sid, moved, cb=lambda pct, txt: shown.append(pct), follow=follow))
        if follow:
            for _ in range(1200):
                if eng._bg_follower is not None:
                    break
                time.sleep(0.01)
        else:
            wait_for_waiter(eng)
        gate.open()
        th.join(120)
        th2.join(240)
        eng.process = plain_process
        out = box2.get("ans")
        ans = box.get("ans") or {}
        if out is None or not np.array_equal(out[0], ref_layer) or not idle(eng):
            bad.append(f"Apply during a background run (follow={follow}): the layer must be the one of a plain Apply: {box2.get('err')}")
        elif follow and (ans.get("exact") is not True or len(runs) != 1 or out[2].get("recomputed") is not False
                         or any(b < a for a, b in zip(shown, shown[1:])) or not shown or shown[0] >= 60):
            bad.append(f"Apply that follows a background run: the frame must be computed once (was {len(runs)}), by that run, "
                       f"and the progress must go on from its numbers without going back: {shown[:3]}..{shown[-3:]}")
        elif not follow and (not gave_way(ans) or out[2].get("recomputed") is not True):
            bad.append("Apply without 'follow' must stop the background run and compute the frame itself")

    # ---- 6. a mask that is the user's own drawing is never replaced by itself
    eng, sid = opened()
    eng.edit_session_mask(sid, "invert")
    stroke(eng, sid, stroke_a, False)
    drawn = state(eng)
    computed = []
    plain_process = eng.process
    eng.process = lambda *a, **k: (computed.append(1), plain_process(*a, **k))[1]
    ans = recompute(eng, sid, moved, background=True)
    eng.process = plain_process
    # ("nothing" includes the frame: a run that computes it first and declines afterwards costs seconds each time)
    if ans.get("skipped") is not True or "comp_jpg_b64" in ans or ans.get("exact") is not False or state(eng) != drawn \
            or not idle(eng) or computed:
        bad.append(f"with the user's own mask on screen a background recompute for the same settings must do nothing "
                   f"(frames computed: {len(computed)})")
    layer_drawn = apply(eng, sid, moved)[0]  # (Apply computes the real frame then, and keeps the mask - as before)
    if eng._active_session["mask_detached"] is not True or eng._active_session["base_stale"] is not False:
        bad.append("Apply with the user's own mask must compute the real frame and keep that mask")
    eng, sid = opened()
    gate, th, box = held_run(eng, sid)
    eng.edit_session_mask(sid, "invert")
    stroke(eng, sid, stroke_a, False)
    drawn_meanwhile = th.is_alive() and gate.holding()
    gate.open()
    th.join(120)
    ans = box.get("ans") or {}
    if not drawn_meanwhile:
        bad.append("the inversion and a stroke must be answered while a background recompute is still computing")
    if ans.get("skipped") is not True or state(eng) != drawn or not idle(eng):
        bad.append("a mask drawn by hand while a background recompute was computing must not be replaced by its result")
    elif not np.array_equal(apply(eng, sid, moved)[0], layer_drawn):
        bad.append("Apply after such a skipped run must give the layer of a plain Apply")
    ans = recompute(eng, sid, moved_again, background=True)  # new values are the user's own doing: as any recompute
    if ans.get("skipped") or ans.get("exact") is not True or eng._active_session["mask_detached"] is not False:
        bad.append("a background recompute for NEW slider values must work as any recompute (also with the user's own mask)")

    # ---- 7. closing the window stops the run; opening another photo does too
    eng, sid = opened()
    gate, th, box = held_run(eng, sid)
    eng.close_session(sid)
    gate.open()
    th.join(120)
    if not gave_way(box.get("ans")) or not idle(eng):
        bad.append("closing the window must stop a background recompute")
    eng, sid = opened()
    gate, th, box = held_run(eng, sid)
    th2, box2 = in_thread(lambda: eng.start_session(img, 8, dict(base)))
    waited = wait_for_waiter(eng)
    gate.open()
    th.join(120)
    th2.join(240)
    if not waited or not gave_way(box.get("ans")) or not (box2.get("ans") or {}).get("session_id") or not idle(eng):
        bad.append("opening another photo must stop a background recompute of the former window")

    # ---- 8. no quick way (2 passes): the background run is the only refresh, and it is a full recompute
    eng, sid = opened()
    twice = dict(moved, cleanPasses=2)
    ref2 = recompute(eng, sid, twice)
    ref2_state = state(eng)
    eng, sid = opened()
    ans = recompute(eng, sid, twice, background=True)
    if pictures(ans) != pictures(ref2) or state(eng) != ref2_state or ans.get("exact") is not True or ans.get("quick") is not False:
        bad.append("2 passes: a background recompute must give the pictures and the session of a full recompute")

    return bad, n_places, tried


# ----------------------------------------------------------------------------------------------------------------------
# 4.9.0: the tone stages reach the person, the thin line of the corner, single hairs
# ----------------------------------------------------------------------------------------------------------------------
def _person_core(matte):
    """
    The person of a synthetic frame for "is not touched": every pixel the network is sure of (matte above 0.9).
    Since 4.9.0 the tone of the backdrop is shifted right up to the person, and along the soft edge of the matte
    the photo decides where that is - but never where the network is sure (TONE_GATE_SURE).
    """
    return matte > 0.9


def _hem_frame(w=1500, h=2000, kind="dark", line=True, marks=False, person=(52, 40, 44), seed=31):
    """
    What lies right beside the person (4.16.0) - the hem of the owner's 0Q5A3610 drawn: a wall as dark as his over
    a pool of light on the floor, a person in a wide skirt whose hem lies in the light, and a line of the paper
    that runs into the skirt on both sides. The tone of the backdrop changes fast near the skirt:
      kind "dark"   the line lies where the light begins: beside the skirt the floor is lit, the dark wall is near;
      kind "shade"  the line lies in the light and the skirt casts a shade to its right: beside the skirt the floor
                    is dark, the lit floor is near.
    line=False: the same frame without the line (what a repair should give).
    marks: big dark marks on the floor, away from the line and from the person (the stand-in repair leaves a smudge
    of them for the second pass of the cleaning), and a light one right beside the skirt (`spot`: its centre; a
    dark one there reads as the shadow of the person).
    Returns (frame, silhouette 1024, {"y": the row of the line, "spot": (x, y)}).
    """
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    ramp = np.clip((yy - (0.61 if kind == "dark" else 0.56)) / 0.06, 0.0, 1.0)
    lum = 12.0 + 104.0 * (ramp * ramp * (3.0 - 2.0 * ramp)) * (1.0 - 0.18 * ((xx - 0.5) * 2) ** 2)
    sil = np.zeros((h, w), np.uint8)
    cx = w // 2
    cv2.ellipse(sil, (cx, int(h * 0.20)), (int(w * 0.04), int(h * 0.05)), 0, 0, 360, 255, -1)
    cv2.fillPoly(sil, [np.array([[cx - int(w * 0.05), int(h * 0.24)], [cx + int(w * 0.05), int(h * 0.24)],
                                 [cx + int(w * 0.07), int(h * 0.50)], [cx - int(w * 0.07), int(h * 0.50)]], np.int32)], 255)
    cv2.fillPoly(sil, [np.array([[cx - int(w * 0.07), int(h * 0.50)], [cx + int(w * 0.07), int(h * 0.50)],
                                 [cx + int(w * 0.30), int(h * 0.80)], [cx + int(w * 0.24), int(h * 0.86)],
                                 [cx - int(w * 0.22), int(h * 0.86)], [cx - int(w * 0.27), int(h * 0.78)]], np.int32)], 255)
    if kind == "shade":
        shade = np.clip(1.0 - cv2.distanceTransform((sil == 0).astype(np.uint8), cv2.DIST_L2, 5) / 70.0, 0.0, 1.0)
        shade = shade * shade * (3.0 - 2.0 * shade)
        shade[:, :cx] = 0.0
        shade[:int(h * 0.60)] = 0.0
        lum = lum * (1.0 - 0.40 * cv2.GaussianBlur(shade, (0, 0), 4.0))
    y = int(h * 0.665)
    if line:
        lum[y - 8:y + 9] -= 2.5
        lum[y - 1:y + 2] -= 13.0
    img = np.clip(lum[..., None] * np.float32([1.02, 1.0, 0.97]), 0, 255)
    spot = (int(np.flatnonzero(sil[int(h * 0.74)])[0]) - 30, int(h * 0.74))
    if marks:
        for i, mx in enumerate((0.05, 0.10, 0.15, 0.84, 0.90, 0.94)):
            px, py = int(mx * w), int((0.74 + 0.03 * (i % 3)) * h)
            cv2.circle(img, (px, py), 12, tuple(float(max(0.0, v - 70.0)) for v in img[py, px]), -1, lineType=cv2.LINE_AA)
        cv2.circle(img, spot, 12, tuple(float(min(255.0, v + 45.0)) for v in img[spot[1], spot[0]]), -1, lineType=cv2.LINE_AA)
    soft = cv2.GaussianBlur(sil.astype(np.float32) / 255.0, (0, 0), 1.2)[..., None]
    img = img * (1.0 - soft) + np.float32(person)[None, None, :] * soft
    img = np.clip(img + rng.standard_normal((h, w, 3)).astype(np.float32) * 1.2, 0, 255).astype(np.uint8)
    return img, cv2.resize(sil, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0, {"y": y, "spot": spot}


def check_edge():
    """
    "toneEdge". The corner and the stains change the tone of the backdrop - and stopped at the margin of the
    protection, so a strip around the person kept the old tone: a rim along the hem and around the shoes that no
    position of the protection slider removed (it only made the strip wider or narrower). A change of tone is no
    repair: it now goes right up to the person, whose outline is taken from the network and from the photo itself.
    """
    bad, notes = [], []
    off = dict(H.STD, spots=0, scuffs=0, seamOn=False, blur=0, smokeOn=False)
    gray = lambda a: a[..., :3].astype(np.float32).mean(axis=2)  # noqa: E731
    w, h = 1500, 2000
    img, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=3)
    matte = cv2.resize(sil, (w, h))
    dist = cv2.distanceTransform((matte <= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    inside = _person_core(matte)
    # the corner of this frame is at 0.62 of the height: the floor right under it gets darker, the wall above lighter
    under = np.zeros((h, w), bool)
    under[int(h * 0.625):int(h * 0.645)] = True
    over = np.zeros((h, w), bool)
    over[int(h * 0.595):int(h * 0.615)] = True
    eng = H.make_engine(E, sil)
    for mode in ("fast", "quality"):
        for edge in (70, 90):
            share = {}
            for on in (True, False):
                comp = _comp(img, _quiet(eng.process, img, 8, dict(off, speedMode=mode, cycCurve=65, edge=edge, toneEdge=on))[0])
                d = gray(comp) - gray(img)
                # how much of the shift of the open backdrop (90..130 px away) arrives 2..4 px from the person
                share[on] = [float(d[rows & (dist >= 2) & (dist < 4)].mean() / d[rows & (dist >= 90) & (dist < 130)].mean()) for rows in (under, over)]
                if float(np.abs(comp - img.astype(np.float32))[inside].max()) > 0.0:
                    bad.append(f"corner, {mode}, protection {edge}, toneEdge {on}: the person was changed by {np.abs(comp - img.astype(np.float32))[inside].max():.2f} levels")
            if min(share[True]) < 0.85 or max(share[True]) > 1.15:
                bad.append(f"corner, {mode}, protection {edge}: next to the person the backdrop moves {share[True]} of what it moves in the open (under, over the corner)")
            if max(share[False]) > 0.50:
                bad.append(f"corner, {mode}, protection {edge}: the measurement does not see the strip the former way leaves ({share[False]})")
            if mode == "fast" and edge == 70:
                notes.append(f"corner: next to the person the floor moves {100 * share[True][0]:.0f}% of what it moves in the open (the former way: {100 * share[False][0]:.0f}%)")

    # Stains: what is left of them right at the person. (The stage itself judges by less backdrop there, so it is
    # weaker than in the open; the strip of the protection no longer adds to that.)
    stained, clean, sil_s, g = _stained_frame(w, h)
    person = g["person"]
    dist_s = cv2.distanceTransform((~person).astype(np.uint8), cv2.DIST_L2, 5)
    S = cv2.GaussianBlur(g["stains"], (0, 0), 2.0)
    strip = (dist_s >= 2) & (dist_s < 5) & (np.abs(S) > 1.2)
    eng_s = H.make_engine(E, sil_s)
    left = {}
    for on in (True, False):
        comp = _comp(stained, _quiet(eng_s.process, stained, 8, dict(off, scuffs=65, speedMode="fast", toneEdge=on))[0])
        R = cv2.GaussianBlur(gray(comp) - gray(clean), (0, 0), 2.0)
        left[on] = float((R[strip] * S[strip]).sum() / float((S[strip] ** 2).sum()))
        core = cv2.erode(person.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
        if float(np.abs(comp - stained.astype(np.float32))[core].max()) > 0.0:
            bad.append(f"stains, toneEdge {on}: the person was changed")
    if left[True] > 0.76 or left[True] > left[False] - 0.06:
        bad.append(f"stains 2..5 px from the person: {left[True]:.2f} of them left (the former way: {left[False]:.2f})")
    notes.append(f"stains right at the person: {100 * left[True]:.0f}% left (the former way: {100 * left[False]:.0f}%)")

    # The repair under the protected band stays what it was: with no tone stage the result is the one of the
    # former way wherever the protection is whole or absent (in between, the repair fades once instead of twice).
    img_d, sil_d = H.make_studio_image(w, h, seed=5)
    eng_d = H.make_engine(E, sil_d)
    p_d = dict(H.STD, scuffs=0, blur=0, cycCurve=0, smokeOn=False, speedMode="fast")
    c_on = _comp(img_d, _quiet(eng_d.process, img_d, 8, dict(p_d, toneEdge=True))[0])
    c_off = _comp(img_d, _quiet(eng_d.process, img_d, 8, dict(p_d, toneEdge=False))[0])
    matte_d = cv2.resize(sil_d, (w, h))
    dist_d = cv2.distanceTransform((matte_d <= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    apart = dist_d > 0.02 * h
    core_d = _person_core(matte_d)
    if float(np.abs(c_on - c_off)[apart].max()) > 0.0 or float(np.abs(c_on - img_d.astype(np.float32))[core_d].max()) > 0.0:
        bad.append(f"repair without tone stages: away from the person the result differs from the former way by {np.abs(c_on - c_off)[apart].max():.2f} levels, "
                   f"the person by {np.abs(c_on - img_d.astype(np.float32))[core_d].max():.2f}")
    if float(np.abs(c_off - img_d.astype(np.float32)).max()) < 5.0:
        bad.append("repair without tone stages: nothing was repaired in the frame of this check")

    # ...and with a tone stage on, a repair still ends where the protection begins. The seam of this frame runs
    # into the legs: it is repaired up to the protected band and stays inside it, as it always did - although the
    # layer now covers the band (the tone is shifted there), nothing of the repair may show through it.
    seam_row = int(h * 0.80)
    row_dist = dist[seam_row]

    def seam_depth(pic, lo, hi):
        cols = np.flatnonzero((row_dist >= lo) & (row_dist < hi))
        g_ = gray(pic)
        around = np.concatenate([g_[seam_row - 16:seam_row - 11][:, cols], g_[seam_row + 12:seam_row + 17][:, cols]]).mean()
        return float(around - g_[seam_row - 1:seam_row + 2][:, cols].mean())

    d0 = seam_depth(img, 2, 5)
    for mode in ("fast", "quality"):
        kept = {}
        for on in (True, False):
            comp = _comp(img, _quiet(eng.process, img, 8, dict(H.STD, spots=0, blur=0, cycCurve=0, smokeOn=False, scuffs=65, speedMode=mode, toneEdge=on))[0])
            kept[on] = (seam_depth(comp, 2, 5) / d0, seam_depth(comp, 14, 22) / d0, seam_depth(comp, 60, 140) / d0)
        if kept[True][0] < 0.65 or abs(kept[True][0] - kept[False][0]) > 0.08 or max(abs(v) for v in kept[True][1:]) > 0.15:
            bad.append(f"seam next to the legs, {mode}: {kept[True]} of its depth is left at 2-5 / 14-22 / 60-140 px from the person (the former way: {kept[False]})")
        if mode == "fast":
            notes.append(f"a seam that runs into the legs is repaired up to the protection and stays inside it ({100 * kept[True][0]:.0f}% of its depth right at the leg, "
                         f"{100 * abs(kept[True][1]):.0f}% from 14 px on)")
    report("edge", not bad, "the tone stages reach the person: " + "; ".join(notes) + "; the person is not touched; the repair away from the person is as before"
           if not bad else "wrong:\n  " + "\n  ".join(bad))
    _check_edge_source()


def _check_edge_source():
    """
    4.16.0, "srcNear": what the fill is shown in place of the person. The person with the protected band is painted
    over before the fill looks, so that nothing of the person bleeds into a repair. The paint used to be one wide
    average of the backdrop around. Where the tone of the backdrop changes near the person, the band then stood in
    that picture as a shape of another tone with a stepped edge, and a repair that ended at the band took that
    tone: the dark stepped smear where the line of the paper met the hem on the owner's 0Q5A3610. The paint is now
    the backdrop that lies right beside the band.
    """
    bad, notes = [], []
    gray = lambda a: a[..., :3].astype(np.float32).mean(axis=2)  # noqa: E731
    base = dict(H.STD, spots=0, scuffs=0, blur=0, cycCurve=0, smokeOn=False, seamOn=True, seam=90)

    def run(img, sil, params, out_cache=None):
        """(what Photoshop shows, [(picture, marked)] of every fill, [(backdrop that stays, near)] of every paint)"""
        eng = H.make_engine(E, sil)
        fills, paints = [], []
        for name in ("_run_lama_tiles", "_run_fast_inpaint"):
            def heard(src, mask, *a, _fn=getattr(eng, name), **k):
                fills.append((src.copy(), mask > 0))
                return _fn(src, mask, *a, **k)
            setattr(eng, name, heard)
        paint = eng._backdrop_under_person

        def paint_heard(src_s, w_bg, near=True):
            paints.append((w_bg.copy(), near))
            return paint(src_s, w_bg, near=near)
        eng._backdrop_under_person = paint_heard
        out = _quiet(eng.process, img, 8, params, out_cache=out_cache)[0]
        return _comp(img, out), fills, paints

    def band_of(img, src, marked):
        """
        The protected band as the fill saw it: everything that was painted over (single pixels where the paint is
        the frame are closed). Returns (how far every pixel is from the band, how deep inside it).
        """
        band = cv2.morphologyEx(((src != img).any(axis=2) & ~marked).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
        return (cv2.distanceTransform((~band).astype(np.uint8), cv2.DIST_L2, 5), cv2.distanceTransform(band.astype(np.uint8), cv2.DIST_L2, 5))

    def tone_beside(pic, far, marked):
        """The tone of the backdrop 2..8 px outside the band, carried to the pixels around (and where there is any)."""
        beside = ((far >= 2) & (far <= 8) & ~marked).astype(np.float32)
        den = cv2.blur(beside, (25, 25))
        return cv2.blur(pic * beside, (25, 25)) / np.maximum(den, 1e-4), den > 0.05

    # The rule itself, on a drawn copy of 240 x 240 px: a dark wall over a lit floor (20 -> 120 within 20 px), the
    # band right of column 150 (the person, 250: never to show) and a marked place right beside the band on the lit
    # floor (black: never to show either). Beside a mark as tall as the narrowest window is wide, that window is
    # blind - the next wider one must still find the floor.
    def painted(tall):
        """{near: (the paint beside the middle of the mark minus the floor, its least, its most, beside the wall, beside the floor)}"""
        n = 240
        ramp = np.clip((np.arange(n, dtype=np.float32)[:, None] - 120.0) / 20.0, 0.0, 1.0)
        src = np.repeat(np.broadcast_to(20.0 + 100.0 * ramp * ramp * (3.0 - 2.0 * ramp), (n, n))[:, :, None], 3, axis=2).astype(np.float32)
        stays = np.ones((n, n), np.float32)
        stays[:, 150:], src[:, 150:] = 0.0, 250.0
        r0 = 147 - tall // 2
        stays[r0:r0 + tall, 138:150], src[r0:r0 + tall, 138:150] = 0.0, 0.0
        eng = H.make_engine(E, np.zeros((1024, 1024), np.float32))
        got = {}
        for near in (True, False):
            v = eng._backdrop_under_person(src, stays, near=near)[:, 150:153, 0]     # the first 3 px of the band
            got[near] = (float(v[r0 + tall // 2 - 1:r0 + tall // 2 + 1].mean()) - 120.0, float(v.min()), float(v.max()),
                         float(v[20:60].mean()), float(v[200:230].mean()))
        return got

    unit = {tall: painted(tall) for tall in (4, 10)}
    for tall, limit in ((4, 2.0), (10, 5.0)):
        off, least, most, wall, floor = unit[tall][True]
        if abs(off) > limit:
            bad.append(f"the rule on a drawn copy: beside a marked place {tall} px tall the paint under the band is {off:+.1f} levels off the floor "
                       f"(the wide average: {unit[tall][False][0]:+.1f})")
        if least < 19.0 or most > 121.0:
            bad.append(f"the rule on a drawn copy (a mark of {tall} px): the paint under the band runs from {least:.0f} to {most:.0f} - "
                       f"the backdrop is 20..120, the person 250, the marked place 0")
        if abs(wall - 20.0) > 1.0 or abs(floor - 120.0) > 1.0:
            bad.append(f"the rule on a drawn copy: beside a plain wall of 20 the paint is {wall:.1f}, beside a plain floor of 120 it is {floor:.1f}")
        if abs(unit[tall][False][0]) < limit + 4.0:
            bad.append(f"the drawn copy does not show what the wide average does beside a mark of {tall} px ({unit[tall][False][0]:+.1f})")
    notes.append(f"beside a marked place 10 px tall in the reduced copy the paint under the band is {unit[10][True][0]:+.1f} levels off the floor "
                 f"(the wide average: {unit[10][False][0]:+.1f})")

    for kind in ("dark", "shade"):
        img, sil, g = _hem_frame(kind=kind)
        clean = gray(_hem_frame(kind=kind, line=False)[0])
        y, (h, w) = g["y"], img.shape[:2]
        core = _person_core(cv2.resize(sil, (w, h)))
        for mode in ("quality", "fast"):
            tag = f"{kind} beside the skirt, {mode}"
            res, off_edge, smear = {}, {}, {}
            for near in (True, False):
                res[near], fills, _ = run(img, sil, dict(base, speedMode=mode, srcNear=near))
                if not fills or not fills[0][1][y - 3:y + 4].any():
                    bad.append(f"{tag}, srcNear {near}: the line was not found in the frame of this check")
                    break
                src, marked = fills[0]
                far, deep = band_of(img, src, marked)
                # 1. the paint at the edge of the band against the backdrop right beside it
                tone, known = tone_beside(gray(img), far, marked)
                d = np.abs(gray(src) - tone)[(deep >= 1) & (deep <= 5) & known]
                off_edge[near] = (float((d > 6.0).mean()), float(d.max()))
                # 2. the repair where the line ends at the band, against the frame drawn without the line: what is
                #    left 4..12 px from the band beyond what is left in the open (the stand-in fill leaves some)
                diff = gray(res[near]) - clean
                smear[near] = []
                for cols in (slice(0, w // 2), slice(w // 2, None)):
                    part, away = diff[y - 10:y + 11, cols], far[y - 10:y + 11, cols]
                    smear[near].append(float(part[(away >= 4) & (away < 12)].mean() - part[(away >= 60) & (away < 140)].mean()))
                if float(np.abs(res[near] - img.astype(np.float32))[core].max()) > 0.0:
                    bad.append(f"{tag}, srcNear {near}: the person was changed")
            else:
                if off_edge[True][0] > 0.02 or off_edge[True][1] > 12.0:
                    bad.append(f"{tag}: the paint under the band is up to {off_edge[True][1]:.1f} levels off the backdrop beside it, "
                               f"more than 6 on {100 * off_edge[True][0]:.1f}% of the edge")
                if off_edge[False][0] < 0.04 or off_edge[False][1] < 18.0:
                    bad.append(f"{tag}: the frame of this check does not show what the former way does ({off_edge[False]})")
                # (every end of the line where the former way leaves a smear: the left one only in the dark kind)
                ends = [i for i in (0, 1) if abs(smear[False][i]) >= 2.5]
                if not ends:
                    bad.append(f"{tag}: the former way leaves no smear at the band in the frame of this check ({smear[False]})")
                for i in ends:
                    if abs(smear[True][i]) > 0.65 * abs(smear[False][i]) or abs(smear[True][i]) > 4.5:
                        bad.append(f"{tag}: where the line ends at the band ({('left', 'right')[i]}) the repair is {smear[True][i]:+.2f} levels off "
                                   f"(the former way: {smear[False][i]:+.2f})")
                apart = far > 60
                if float(np.abs(res[True] - res[False])[apart].max()) > 0.0:
                    bad.append(f"{tag}: away from the person the result differs from the former way by {np.abs(res[True] - res[False])[apart].max():.2f} levels")
                if mode == "quality" and ends:
                    i = ends[-1]
                    notes.append(f"{'a dark wall' if kind == 'dark' else 'a shade'} beside the skirt: the paint under the protected band is within "
                                 f"{off_edge[True][1]:.0f} levels of the backdrop beside it (the former way: up to {off_edge[False][1]:.0f}, more than 6 on "
                                 f"{100 * off_edge[False][0]:.0f}% of the edge), a line repaired up to the band leaves {smear[True][i]:+.1f} levels there "
                                 f"(the former way: {smear[False][i]:+.1f})")

    # A marked place is no backdrop to carry in (a light mark right beside the skirt), and the second pass of the
    # cleaning paints the person over by the same rule - what that pass marked is no backdrop either.
    img, sil, g = _hem_frame(kind="dark", marks=True)
    plain = gray(_hem_frame(kind="dark")[0])
    for near in (True, False):
        oc = {}
        _, fills, paints = run(img, sil, dict(base, spots=75, cleanPasses=2, srcNear=near), out_cache=oc)
        second = oc.get("heal_mask_pass2")
        if len(fills) != 2 or second is None or int((second > 0).sum()) < 100:
            bad.append(f"two passes, srcNear {near}: the test frame gave the second pass nothing to repair ({len(fills)} fills)")
            continue
        if [p[1] for p in paints] != [near, near]:
            bad.append(f"two passes, srcNear {near}: the person was painted over {[p[1] for p in paints]} (near the band or not, pass by pass)")
            continue
        if not near:
            continue
        src, marked = fills[0]
        far, deep = band_of(img, src, marked)
        yy_, xx_ = np.mgrid[0:img.shape[0], 0:img.shape[1]]
        beside_mark = np.hypot(xx_ - g["spot"][0], yy_ - g["spot"][1]) < 30.0
        if int((marked & beside_mark).sum()) < 300:
            bad.append("the light mark beside the skirt was not marked in the frame of this check")
        tone, known = tone_beside(plain, far, marked & False)
        lift = float((gray(src) - tone)[(deep >= 1) & (deep <= 5) & known & beside_mark].mean())
        if abs(lift) > 2.0:
            bad.append(f"beside a marked light spot the paint under the band is {lift:+.1f} levels off the floor: the spot was taken for backdrop")
        still = [int((w_bg[cv2.resize(m.astype(np.uint8), (w_bg.shape[1], w_bg.shape[0]), interpolation=cv2.INTER_NEAREST) > 0] > 0).sum())
                 for (w_bg, _), m in zip(paints, (marked, second > 0))]
        if still != [0, 0]:
            bad.append(f"what was marked counted as backdrop for the paint: {still} px of the reduced copy (first pass, second pass)")
        notes.append(f"beside a marked spot the paint is the floor ({lift:+.1f} levels), in the second pass of the cleaning too")

    # the stage cache keeps the two ways apart, and Apply notices the switch
    img, sil, g = _hem_frame(kind="dark")
    cache: dict = {}
    fg_raw = np.clip(sil * 255.0, 0, 255).astype(np.uint8)
    eng_c = H.make_engine(E, sil)
    for step, near in enumerate((True, False, True, True)):
        a, sa = _quiet(eng_c.process, img, 8, dict(base, srcNear=near), cached_fg_raw_1024=fg_raw, stage_cache=cache)
        b, _ = _quiet(eng_c.process, img, 8, dict(base, srcNear=near), cached_fg_raw_1024=fg_raw)
        ready = "heal" in sa.get("reused_stages", [])
        if not np.array_equal(a, b) or ready != (step == 3):
            bad.append(f"the stage cache, call {step + 1} (srcNear {near}): same as a fresh computation {np.array_equal(a, b)}, repair taken ready {ready}")
    sig = E.CleanVinylEngine._clean_signature
    if sig(dict(base, srcNear=False)) == sig(base) or sig(dict(base, srcNear=True)) != sig(base):
        bad.append("Apply would not notice a change of 'srcNear' (or takes the default for a change)")
    report("edge", not bad, "the fill is shown the backdrop that lies beside the person: " + "; ".join(notes)
           + "; the person is not touched, away from the person nothing changed" if not bad else "wrong:\n  " + "\n  ".join(bad))


def _hairline_frame(w=1500, h=2000, at=0.77, slope=0.012, depth=2.2, lit=30.0, level=24.0, seed=21, noise=1.1, line=True, off=0.0):
    """
    A dark floor with the joint of two vinyl sheets across the frame, as on the owner's frame 3417: above the joint
    the floor is lit, below it is not, and along the joint runs a thin dark line - `depth` levels deep, two pixels
    wide, a little tilted. There is no wall-floor corner sharp enough to be found: the joint is what the corner tool
    takes for the corner. line=False: the same frame without the thin line. off: the thin line runs so many pixels
    below the middle of the step of light.
    Returns (frame, silhouette, the row of the thin line for every column).
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rows = at * h + slope * (xx[0] - w / 2.0)
    t = 1.0 / (1.0 + np.exp(-np.clip((yy - rows[None, :]) / (0.004 * h), -40, 40)))
    lum = level + lit * (1.0 - t) * (0.55 + 0.45 * np.exp(-((xx / w - 0.62) / 0.45) ** 2))
    lum = lum * (1.0 - 0.10 * ((xx / w - 0.5) * 2) ** 2)
    rows = rows + off
    if line:
        lum -= depth * np.exp(-0.5 * ((yy - rows[None, :]) / 0.9) ** 2)
    _, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    person = cv2.resize(sil, (w, h)) > 0.5
    img = lum[..., None] * np.float32([1.03, 1.0, 0.95]) + rng.standard_normal((h, w, 3)).astype(np.float32) * noise
    img[person] = np.float32([12, 12, 14]) + rng.standard_normal((int(person.sum()), 3)).astype(np.float32) * 0.5
    return np.clip(img + 0.5, 0, 255).astype(np.uint8), sil, rows


def _line_dip(pic, rows, cols, off=(5, 9)):
    """How much darker the rows of a thin line are than the rows 5..9 px above and below it (levels; columns averaged)."""
    g = pic[..., :3].astype(np.float32).mean(axis=2)
    xs = np.arange(cols.start, cols.stop)
    r0 = np.round(rows[xs]).astype(int)
    at = np.mean([g[r0 + k, xs] for k in (-1, 0, 1)], axis=0)
    around = np.mean([g[r0 + s * k, xs] for k in range(off[0], off[1] + 1) for s in (-1, 1)], axis=0)
    return float((around - at).mean())


def _step_over(pic, rows, cols, gap=30, tall=20):
    """Mean brightness `gap` px above a line minus `gap` px below it (levels; columns averaged)."""
    g = pic[..., :3].astype(np.float32).mean(axis=2)
    xs = np.arange(cols.start, cols.stop)
    r0 = np.round(rows[xs]).astype(int)
    return float((np.mean([g[r0 - gap - k, xs] for k in range(tall)], axis=0) - np.mean([g[r0 + gap + k, xs] for k in range(tall)], axis=0)).mean())


def _pool_frame(w=1500, h=2000, at=0.77, slope=0.012, lit=34.0, level=22.0, reach=0.04, seed=23, noise=1.1):
    """
    The joint of _hairline_frame (no thin line), with two things of the owner's frame 3417 added: the train of the
    dress lies on the floor to the right of the legs and hides the floor below the joint there, and next to the
    person the pool of light reaches below the joint (by `reach` of the height at the hem, fading out to the right).
    Returns (frame, silhouette 1024, row of the joint per column, silhouette of the frame size).
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rows = at * h + slope * (xx[0] - w / 2.0)
    cx = w // 2
    ext = reach * h * np.exp(-((xx[0] - (cx + 0.055 * w)) / (0.11 * w)) ** 2)        # how far the light goes below the joint
    edge = rows + ext
    soft = 0.004 * h + 0.35 * ext                                                   # the further, the softer its lower edge
    t = 1.0 / (1.0 + np.exp(-np.clip((yy - edge[None, :]) / soft[None, :], -40, 40)))
    lum = level + lit * (1.0 - t) * (0.55 + 0.45 * np.exp(-((xx / w - 0.62) / 0.45) ** 2))
    lum = lum * (1.0 - 0.10 * ((xx / w - 0.5) * 2) ** 2)
    _, sil = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=1)
    person = (cv2.resize(sil, (w, h)) > 0.5).astype(np.uint8)
    train = np.array([[cx + int(0.03 * w), int((at + 0.045) * h)], [cx + int(0.33 * w), int((at + 0.060) * h)],
                      [cx + int(0.36 * w), int(0.93 * h)], [cx + int(0.03 * w), int(0.93 * h)]], np.int32)
    cv2.fillPoly(person, [train], 1)
    img = lum[..., None] * np.float32([1.03, 1.0, 0.95]) + rng.standard_normal((h, w, 3)).astype(np.float32) * noise
    img[person > 0] = np.float32([12, 12, 14]) + rng.standard_normal((int(person.sum()), 3)).astype(np.float32) * 0.5
    return (np.clip(img + 0.5, 0, 255).astype(np.uint8), cv2.resize(person * 255, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0,
            rows, person)


def check_line():
    """
    "cornerHair". A joint of the vinyl that the corner tool takes for the corner: the tool turns the step into a
    slope - and left the thin dark line of the joint lying on that slope (about a third of its depth), while the
    seam tool leaves the corner to the corner tool. The corner tool now takes the thin line as well.
    """
    bad, notes = [], []
    w, h = 1500, 2000
    frame, sil, rows = _hairline_frame(w, h)
    sides = (slice(int(w * 0.05), int(w * 0.30)), slice(int(w * 0.70), int(w * 0.95)))
    dip0 = [_line_dip(frame, rows, c) for c in sides]
    step0 = [_step_over(frame, rows, c) for c in sides]
    if min(dip0) < 1.0 or min(step0) < 15.0:
        bad.append(f"the frame of this check has no line to remove: dip {dip0}, step {step0}")
    eng = H.make_engine(E, sil)
    p = dict(H.STD, spots=0, scuffs=0, blur=0, smokeOn=False, cycCurve=65)
    core = _person_core(cv2.resize(sil, (w, h)))
    for mode in ("fast", "quality"):
        for seam in (False, True):
            got = {}
            for on in (True, False):
                out, st = _quiet(eng.process, frame, 8, dict(p, speedMode=mode, seamOn=seam, seam=90, cornerHair=on))
                comp = _comp(frame, out)
                got[on] = ([_line_dip(comp, rows, c) for c in sides], [_step_over(comp, rows, c) for c in sides], st)
                if float(np.abs(comp - frame.astype(np.float32))[core].max()) > 0.0:
                    bad.append(f"{mode}, seam {seam}, cornerHair {on}: the person was changed")
            dip, step, st = got[True]
            tag = f"{mode}, seam tool {'on' if seam else 'off'}"
            if st.get("corner_row") is None or abs(st["corner_row"] - 0.77) > 0.012 or not st.get("corner_hair"):
                bad.append(f"{tag}: the joint at 0.77 was not taken with its thin line (corner_row {st.get('corner_row')}, corner_hair {st.get('corner_hair')})")
            if st.get("seam_px"):
                bad.append(f"{tag}: the seam tool marked {st.get('seam_px')} px of the line the corner tool takes (one line, one tool)")
            if max(abs(a) / b for a, b in zip(dip, dip0)) > 0.15:
                bad.append(f"{tag}: the thin line went {dip0} -> {dip} levels - still there")
            if max(a / b for a, b in zip(step, step0)) > 0.45:
                bad.append(f"{tag}: the step of the joint went {step0} -> {step} levels - not evened")
            if min(a / b for a, b in zip(got[False][0], dip0)) < 0.22 or got[False][2].get("corner_hair"):
                bad.append(f"{tag}: the measurement does not see the line the former way leaves ({got[False][0]}, corner_hair {got[False][2].get('corner_hair')})")
            if mode == "fast" and not seam:
                notes.append(f"thin line of a joint taken for the corner: {max(dip0):.1f} -> {max(abs(v) for v in dip):.2f} levels (the former way: {max(got[False][0]):.2f}), "
                             f"its step {max(step0):.0f} -> {max(step):.0f}")
    # The thin line need not lie in the middle of the step. Here it runs 38 px below it: outside the strip that the
    # seam search always leaves to the corner tool, inside the zone in which the corner tool looks for its line.
    # One line, one tool: the corner tool takes it, and the seam tool - switched on - marks nothing of it.
    beside, sil_s, rows_s = _hairline_frame(w, h, off=38.0)
    out, st = _quiet(H.make_engine(E, sil_s).process, beside, 8, dict(p, speedMode="fast", seamOn=True, seam=90))
    dip_s0 = [_line_dip(beside, rows_s, c) for c in sides]
    dip_s = [_line_dip(_comp(beside, out), rows_s, c) for c in sides]
    if not min(dip_s0) >= 1.0:
        bad.append(f"the frame with the line beside the step has no line to remove: dip {dip_s0}")
    elif not st.get("corner_hair") or st.get("seam_px") or not max(abs(a) / b for a, b in zip(dip_s, dip_s0)) <= 0.15:
        bad.append(f"a thin line 38 px beside the middle of the step, seam tool on: corner_hair {st.get('corner_hair')}, the seam tool marked {st.get('seam_px')} px "
                   f"(one line, one tool), the line went {dip_s0} -> {dip_s} levels")
    # the same frame without the thin line: nothing is found, nothing is taken out
    plain, sil_p, rows_p = _hairline_frame(w, h, line=False)
    eng_p = H.make_engine(E, sil_p)
    out, st = _quiet(eng_p.process, plain, 8, dict(p, speedMode="fast", seamOn=False))
    comp = _comp(plain, out)
    if st.get("corner_hair") or max(abs(_line_dip(comp, rows_p, c)) for c in sides) > 0.12:
        bad.append(f"a joint without a thin line: corner_hair {st.get('corner_hair')}, dip after {[_line_dip(comp, rows_p, c) for c in sides]}")
    # a real wall-floor corner has no thin line either, and the usual frame is cleaned as before
    img, sil_c = H.make_studio_image(w, h, n_dust=0, n_hair=0, seed=3)
    eng_c = H.make_engine(E, sil_c)
    off = dict(H.STD, spots=0, scuffs=0, seamOn=False, blur=0, smokeOn=False, cycCurve=65, speedMode="fast")
    o1, s1 = _quiet(eng_c.process, img, 8, dict(off))
    o0, s0 = _quiet(eng_c.process, img, 8, dict(off, cornerHair=False))
    far = cv2.distanceTransform((cv2.resize(sil_c, (w, h)) <= 0.5).astype(np.uint8), cv2.DIST_L2, 5) > 0.03 * h
    if s1.get("corner_hair") or float(np.abs(_comp(img, o1) - _comp(img, o0))[far].max()) > 0.0:
        bad.append(f"a plain wall-floor corner: corner_hair {s1.get('corner_hair')}, the result away from the person differs from the former way by "
                   f"{np.abs(_comp(img, o1) - _comp(img, o0))[far].max():.2f} levels")
    # The pool of light that reaches below the joint next to the hem, where the train hides the floor further down.
    # The corner tool lifted that strip as if it were as dark as the floor in the open: a lighter streak along the
    # joint, right at the dress. A piece of backdrop in plain view is no longer left lighter than its own slope.
    pool, sil_o, rows_o, person_o = _pool_frame(w, h)
    eng_o = H.make_engine(E, sil_o)
    g_ = lambda a: a[..., :3].astype(np.float32).mean(axis=2)  # noqa: E731
    cols_o = np.arange(int(w * 0.567), int(w * 0.627))      # next to the hem, over the train
    r_o = np.round(rows_o[cols_o]).astype(int)
    streak = {}
    for on in (True, False):
        out, st = _quiet(eng_o.process, pool, 8, dict(p, speedMode="fast", seamOn=False, cornerHair=on))
        c = g_(_comp(pool, out))
        above = np.mean([c[r_o - k, cols_o] for k in range(20, 50)])
        below = np.mean([c[r_o + k, cols_o] for k in range(15, 60)])
        streak[on] = float(below - above)
        if on and (st.get("corner_row") is None or abs(st["corner_row"] - 0.77) > 0.012):
            bad.append(f"pool of light next to the hem: the joint was looked for at {st.get('corner_row')}")
        if float(np.abs(_comp(pool, out) - pool.astype(np.float32))[cv2.erode(person_o, np.ones((7, 7), np.uint8)) > 0].max()) > 0.0:
            bad.append(f"pool of light next to the hem, cornerHair {on}: the person was changed")
    if streak[True] > 3.0:
        bad.append(f"pool of light next to the hem: below the joint the floor is left {streak[True]:.1f} levels lighter than above it")
    if streak[False] < 8.0:
        bad.append(f"pool of light next to the hem: the measurement does not see the streak the former way leaves ({streak[False]:.1f} levels)")
    notes.append(f"a pool of light that reaches below the joint at the hem: the strip under the joint is {streak[True]:+.1f} levels against the floor above it (the former way: {streak[False]:+.1f})")
    report("line", not bad, "; ".join(notes) + "; with the seam tool on and off, both fills; a line that runs beside the middle of the step is taken by the corner tool "
           "alone; a joint or a corner without such a line: nothing is taken out"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def _hair_frame(w=1500, h=2000, zoom=1.0, wall=150.0, hair=26.0, skin=188.0, line=62.0, thick=2, seed=9, noise=1.2, spot=0.0, skip=(),
                top="hair"):
    """
    A head in profile against a plain wall, with thin things that stick out of it:
      "out"    three single hairs that grow out of the hairdo and lead away from it (two of them curved);
      "up"     one more on top of the head, dead straight and exactly vertical (next to such a line the line search
               finds faint side lines, which point across it);
      "short"  one more such hair, a tenth of the head long;
      "fringe" short hairs that lie along the outline of the hairdo - its soft edge;
      "along"  a hair that leaves the hairdo and then runs along its outline;
      "lash"   a short dark line on the lit face (an eyelash in profile);
      "face"   a long line of the same kind that grows out of the lit face;
      "apart"  such a line that touches nobody;
      "tuft"   a wisp: six faint hairs that cross each other;
      "low"    a thread that sticks out of the clothes, three head widths below the top of the head;
      "cable"  such a line that starts at the hairdo and goes on to the border of the frame;
      "long"   with top="pole", in the place of "up": a straight line a head width long, two degrees off the
               vertical - it leaves the searched zone, and in a close-up it reaches the top of the frame (a pole,
               a strap behind the head).
    zoom: the size of the head (1 = about 300 px wide in a frame 1500 px wide). spot: a spot of light on the wall
    behind the head, so many levels at its middle. skip: the names that are not drawn (the same frame without them).
    Returns (frame, silhouette for the stand-in matting network, {name: the pixels drawn}, silhouette of the frame size).
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = w / 1500.0 * zoom
    rx, ry = int(150 * s), int(190 * s)
    cx, cy = int(w * 0.50), int(max(h * 0.30, ry + 110 * s + 0.03 * h))
    lum = wall * (1.0 - 0.10 * ((xx / w - 0.5) * 2) ** 2 - 0.06 * ((yy / h - 0.4) * 2) ** 2)
    if spot:
        lum = lum + spot * np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (1.25 * ry) ** 2))
    img = np.repeat(lum[..., None], 3, axis=2) * np.float32([1.02, 1.0, 0.97])
    sil = np.zeros((h, w), np.uint8)
    cv2.ellipse(sil, (cx, cy), (rx, ry), 0, 0, 360, 255, -1)
    body = np.array([[cx - int(120 * s), cy + int(150 * s)], [cx + int(120 * s), cy + int(150 * s)],
                     [cx + int(330 * s), h + int(400 * s)], [cx - int(330 * s), h + int(400 * s)]], np.int32)
    cv2.fillPoly(sil, [body], 255)
    person = np.empty((h, w, 3), np.float32)
    person[:] = hair
    face = np.zeros((h, w), np.uint8)   # the lit face: the front part of the head
    cv2.ellipse(face, (cx, cy), (rx, ry), 0, 0, 360, 255, -1)
    face[:, cx - int(60 * s):] = 0
    face[: cy - int(70 * s)] = 0
    person[face > 0] = (skin, skin * 0.84, skin * 0.74)
    person[min(h, cy + int(240 * s)):] = (40, 40, 46)
    marks = {}

    def draw(name, pts, width=None, tone=None):
        if name in skip:
            return
        m = np.zeros((h, w), np.uint8)
        cv2.polylines(m, [np.round(np.array(pts, np.float32)).astype(np.int32)], False, 255,
                      max(1, int(round((thick if width is None else width) * zoom))), lineType=cv2.LINE_AA)
        if not (m > 128).any():
            return   # (the thing lies outside this frame)
        a = (m.astype(np.float32) / 255.0)[..., None]
        img[:] = img * (1 - a) + (line if tone is None else tone) * a
        marks[name] = np.maximum(marks.get(name, 0), (m > 128).astype(np.uint8))

    def ray(angle, r0, r1, bend=0.0, n=14):
        """From the outline of the head outwards; the angle is counted from 'up', clockwise, in degrees."""
        pts = []
        for t in np.linspace(0.0, 1.0, n):
            a = np.deg2rad(angle + bend * t * t)
            pts.append((cx + (rx + r0 + (r1 - r0) * t) * np.sin(a), cy - (ry + r0 + (r1 - r0) * t) * np.cos(a)))
        return pts

    for angle, far, bend in ((-14, 95, 0.0), (10, 75, 9.0), (40, 62, 7.0)):
        draw("out", ray(angle, -4 * s, far * s, bend))
    if top == "pole":
        draw("long", ray(-2, -4 * s, 300 * s, n=2))
    else:
        draw("up", ray(0, -4 * s, 85 * s, n=2))
    draw("short", ray(25, -4 * s, 36 * s))
    draw("along", ray(-60, -4 * s, 28 * s, n=5)
         + [(cx + (rx + 28 * s) * np.sin(a), cy - (ry + 28 * s) * np.cos(a)) for a in np.deg2rad(np.linspace(-58.0, -28.0, 16))])
    for angle in (62, 70, 78, 86):   # along the outline, 5..11 px from it
        d = (5 + (angle % 7)) * s
        draw("fringe", [(cx + (rx + d) * np.sin(a), cy - (ry + d) * np.cos(a)) for a in np.deg2rad(np.linspace(angle - 4.0, angle + 4.0, 8))], width=1)
    ex, ey = cx - rx * np.cos(np.deg2rad(8)), cy - ry * np.sin(np.deg2rad(8))
    draw("lash", [(ex + 3 * s, ey), (ex - 12 * s, ey - 5 * s)])
    fx, fy = cx - rx * np.cos(np.deg2rad(-20)), cy - ry * np.sin(np.deg2rad(-20))
    draw("face", [(fx + 3 * s, fy), (fx - 80 * s, fy + 14 * s)])
    draw("apart", ray(55, 60 * s, 125 * s, n=4))
    # a wisp: six faint hairs that cross each other like a lattice, three leaning one way and three the other
    # (faint: drawn as strongly as the single hairs, such a patch is a thing to the map of the gear)
    for angle, lean in ((99, 1), (104, 1), (109, 1), (107, -1), (112, -1), (117, -1)):
        root = ray(angle, -4 * s, 0, n=2)[0]
        out_dir = np.deg2rad(angle + 32 * lean)
        draw("tuft", [root, (root[0] + 74 * s * np.sin(out_dir), root[1] - 74 * s * np.cos(out_dir))], tone=wall + 0.2 * (line - wall))
    # a thread that sticks out of the clothes, three head widths below the top of the head
    low_y = cy - ry + 6.0 * rx
    low_x = cx + 120 * s + 210 * s * (low_y - cy - 150 * s) / max(1.0, h + 400 * s - cy - 150 * s)
    draw("low", [(low_x - 4 * s, low_y), (low_x + 70 * s, low_y - 24 * s)])
    k0 = (cx + rx * np.sin(np.deg2rad(125)), cy - ry * np.cos(np.deg2rad(125)))
    draw("cable", [(k0[0] - 3 * s, k0[1]), (w - 1, k0[1] + 0.10 * (w - 1 - k0[0]))])

    a = (cv2.GaussianBlur(sil, (0, 0), 0.8).astype(np.float32) / 255.0)[..., None]
    img[:] = img * (1 - a) + person * a
    img += rng.normal(0.0, noise, (h, w, 1)).astype(np.float32)
    return (np.clip(img + 0.5, 0, 255).astype(np.uint8), cv2.resize(sil, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0,
            marks, sil)


def _mark_depth(pic, mark, ring=7):
    """How far the pixels of a drawn line are from the tone of the wall around them (levels, darker or lighter)."""
    around = (cv2.dilate(mark, np.ones((2 * ring + 1, 2 * ring + 1), np.uint8)) > 0) & ~(cv2.dilate(mark, np.ones((7, 7), np.uint8)) > 0)
    g = pic[..., :3].astype(np.float32).mean(axis=2)
    return abs(float(np.median(g[around]) - g[mark > 0].mean()))


def check_hair():
    """
    "strayHair": the single hairs that stick out of the hairdo are found where the dust search never looks - from
    the edge of the hairdo outwards - and repaired like dust. Everything else that is thin and near a head stays.
    """
    bad, notes = [], []
    p = dict(H.STD, spots=0, scuffs=0, seamOn=False, blur=0, cycCurve=0, smokeOn=False)

    STAY = ("fringe", "along", "lash", "face", "apart", "tuft", "low", "cable", "long")

    def judged(tag, frame, marks, sil_full, out, st, taken=0.30, stay=STAY):
        comp = _comp(frame, out)
        dist = cv2.distanceTransform((sil_full == 0).astype(np.uint8), cv2.DIST_L2, 5)
        head_w = float((sil_full[: int(np.nonzero(sil_full.any(axis=1))[0][0] + 0.08 * frame.shape[0])] > 0).sum(axis=1).max())
        kept = {}
        for name, m in marks.items():
            if name not in stay:
                # (the first pixels of a hair, in the fuzz of the outline, stay: a hair is judged from there on)
                m = ((m > 0) & (dist > (0.06 if name == "short" else 0.12) * head_w)).astype(np.uint8)
            if int(m.sum()) < 20:
                bad.append(f"{tag}: '{name}' has {int(m.sum())} pixels to judge by")
                kept[name] = float("nan")
                continue
            kept[name] = _mark_depth(comp, m) / _mark_depth(frame, m)
        if not st.get("hair_px"):
            bad.append(f"{tag}: no hair was marked (hair_px {st.get('hair_px')})")
        for name in marks:
            if name in stay:
                if not kept[name] >= 0.90:
                    bad.append(f"{tag}: '{name}' must stay, {100 * kept[name]:.0f}% of it is left")
            elif not kept[name] <= (taken if name == "out" else 0.45):
                bad.append(f"{tag}: the hairs '{name}' kept {100 * kept[name]:.0f}% of their contrast")
        changed = np.abs(comp - frame.astype(np.float32)).max(axis=2)
        if float(changed[sil_full > 0].max()) > 0.0:
            bad.append(f"{tag}: the person was changed by {changed[sil_full > 0].max():.1f} levels")
        # (everything that may be taken in this scene, with room for the soft edge of the repair; 0.01: where the
        #  layer is faintly there and says what the photo says, the composite differs by the rounding of floats)
        may_go = np.zeros_like(marks["out"])
        for name, m in marks.items():
            if name not in stay:
                may_go |= m
        away = cv2.dilate(may_go, np.ones((int(0.32 * head_w) | 1,) * 2, np.uint8)) == 0
        if float(changed[away].max()) > 0.01:
            bad.append(f"{tag}: the frame was changed away from the hairs (by {changed[away].max():.2f} levels)")
        return kept

    def with_fill_source(eng_, frame_, params):
        """process(), and what the inpainting was given: (layer, stats, {"src": the picture, "mask": what to fill})."""
        seen = {}

        def spy(fn):
            def call(img, mask, *a, **k):
                if "src" not in seen and img.shape[:2] == frame_.shape[:2]:
                    seen["src"], seen["mask"] = img.copy(), mask.copy()
                return fn(img, mask, *a, **k)
            return call

        eng_._run_fast_inpaint, eng_._run_lama_tiles = spy(eng_._run_fast_inpaint), spy(eng_._run_lama_tiles)
        try:
            out_, st_ = _quiet(eng_.process, frame_, 8, params)
        finally:
            del eng_.__dict__["_run_fast_inpaint"], eng_.__dict__["_run_lama_tiles"]
        return out_, st_, seen

    frame, sil, marks, sil_full = _hair_frame()
    eng = H.make_engine(E, sil)
    for mode in ("fast", "quality"):
        out0, st0 = _quiet(eng.process, frame, 8, dict(p, speedMode=mode))
        out_z, st_z = _quiet(eng.process, frame, 8, dict(p, speedMode=mode, strayHair=0))
        if st0.get("hair_px") or st_z.get("hair_px") or int(out0[..., 3].max()) != 0 or not np.array_equal(out0, out_z):
            bad.append(f"{mode}: with the slider at 0 nothing may be looked for (hair_px {st0.get('hair_px')}, layer {int(out0[..., 3].max())})")
        out, st, fill = with_fill_source(eng, frame, dict(p, speedMode=mode, strayHair=100))
        kept = judged(f"{mode}, slider 100", frame, marks, sil_full, out, st)
        # The mark of a hair begins inside the protected band, so the network must be shown the wall around it as
        # the photo has it. (Elsewhere the band is painted over with an average of the backdrop further away, to
        # keep the colours of the person out of a repair that ends before the band: next to a head that average
        # is not the tone of the wall right there.) Looked at from 5 px off the person: beyond the guard strip,
        # which is painted over either way, and still inside the band.
        if "src" not in fill:
            bad.append(f"{mode}: no repair was asked for")
        else:
            off_person = cv2.distanceTransform((sil_full == 0).astype(np.uint8), cv2.DIST_L2, 5) > 5
            around = (cv2.dilate((fill["mask"] > 0).astype(np.uint8), np.ones((49, 49), np.uint8)) > 0) & off_person & (fill["mask"] == 0)
            differs = np.abs(fill["src"].astype(np.int16) - frame[..., :3].astype(np.int16)).max(axis=2)[around]
            if differs.size == 0 or int(differs.max()) > 0:
                bad.append(f"{mode}: around the hairs the repair is shown something else than the photo "
                           f"({100.0 * float((differs > 0).mean()) if differs.size else 0:.0f}% of the surroundings, up to {int(differs.max()) if differs.size else 0} levels)")
        if mode == "fast":
            notes.append(f"hairs that stick out of the hairdo: {100 * kept['out']:.0f}% of their contrast left (a dead straight vertical one: {100 * kept['up']:.0f}%); "
                         f"the fuzz of the outline {100 * kept['fringe']:.0f}%, "
                         f"a hair that turns to run along the outline {100 * kept['along']:.0f}%, "
                         f"an eyelash {100 * kept['lash']:.0f}%, a line out of the lit face {100 * kept['face']:.0f}%, a line that touches nobody {100 * kept['apart']:.0f}%, "
                         f"a thread at the clothes {100 * kept['low']:.0f}%, a cable that goes on to the frame border {100 * kept['cable']:.0f}%")
            short100 = kept["short"]
    # a hair of a tenth of the head goes at 100 (above) and stays at 30: the lower the slider, the longer a hair must be
    out, st = _quiet(eng.process, frame, 8, dict(p, speedMode="fast", strayHair=30))
    k30 = judged("slider 30", frame, marks, sil_full, out, st, stay=("short",) + STAY)
    notes.append(f"a hair a tenth of the head long: {100 * short100:.0f}% left at 100, {100 * k30['short']:.0f}% at 30")
    # A wisp - hairs that cross each other - is no single hair. (Judged without the cable: next to it the map of
    # the gear takes the wisp for a part of the same thing, and the search does not look there at all.)
    # In the same frame a pole stands where the vertical hair was: a line that grows out of the hairdo like a hair
    # and is still there where the searched zone ends.
    fw, sw_, mw, fullw = _hair_frame(skip=("cable",), top="pole")
    ow, stw = _quiet(H.make_engine(E, sw_).process, fw, 8, dict(p, speedMode="fast", strayHair=100))
    kw_ = judged("a wisp and a pole", fw, mw, fullw, ow, stw)
    notes.append(f"a wisp of crossing hairs {100 * kw_['tuft']:.0f}%, a pole that leaves the searched zone {100 * kw_['long']:.0f}%")
    # the slider: what a lower position takes, a higher one takes too
    px = [int(_quiet(eng.process, frame, 8, dict(p, speedMode="fast", strayHair=v))[1].get("hair_px") or 0) for v in (25, 50, 75, 100)]
    if sorted(px) != px or px[-1] == 0:
        bad.append(f"marked pixels at 25 / 50 / 75 / 100 of the slider: {px}")
    # Light hairs in front of a dark wall (a light line that grows out of the lit face is a hair there: only a
    # dark hair is asked what it grows out of); a close-up, with thicker hairs - there the wisp reaches the cable,
    # and the piece of the cable between the head and that knot ends in the open like a hair; the pole on top of
    # the head ends at the top of the frame there, before the searched zone does.
    for tag, kw, taken, stay in (("light hairs on a dark wall", dict(wall=34.0, hair=92.0, line=150.0, seed=10), 0.35, tuple(n for n in STAY if n != "face")),
                                 ("close-up", dict(zoom=3.2, seed=11, top="pole"), 0.35, STAY)):
        f2, s2, m2, full2 = _hair_frame(**kw)
        o2, st2 = _quiet(H.make_engine(E, s2).process, f2, 8, dict(p, speedMode="fast", strayHair=100))
        k2 = judged(tag, f2, m2, full2, o2, st2, taken=taken, stay=stay)
        notes.append(f"{tag}: {100 * k2['out']:.0f}% left" + (f", the pole that ends at the top of the frame {100 * k2['long']:.0f}%" if "long" in k2 else ""))
    # the hairs go together with the usual clean, and the person stays untouched there too
    out, st = _quiet(eng.process, frame, 8, dict(H.STD, smokeOn=False, cycCurve=65, speedMode="fast", strayHair=100))
    comp = _comp(frame, out)
    core = cv2.erode(sil_full, np.ones((7, 7), np.uint8)) > 0
    if not st.get("hair_px") or float(np.abs(comp - frame.astype(np.float32))[core].max()) > 0.0:
        bad.append(f"with the usual clean: hair_px {st.get('hair_px')}, the person changed by {np.abs(comp - frame.astype(np.float32))[core].max():.1f}")
    # The tool changes nothing about the other repairs. Around a marked hair the inpainting is shown the photo
    # right up to the person; everywhere else the protected band is painted over with the backdrop as always.
    # So dust next to the legs, far below the hairs, must be repaired pixel for pixel as with the slider at 0.
    dusty, specks = frame.copy(), np.zeros(frame.shape[:2], np.uint8)
    off_p = cv2.distanceTransform((sil_full == 0).astype(np.uint8), cv2.DIST_L2, 5)
    ys_d, xs_d = np.nonzero((off_p > 10) & (off_p < 16) & (np.arange(frame.shape[0])[:, None] > 0.62 * frame.shape[0]))
    for i in np.random.default_rng(5).choice(ys_d.size, 24, replace=False):
        cv2.circle(dusty, (int(xs_d[i]), int(ys_d[i])), 2, (70, 70, 70), -1)
        cv2.circle(specks, (int(xs_d[i]), int(ys_d[i])), 2, 1, -1)
    low = int(0.55 * frame.shape[0])
    for mode in ("fast", "quality"):
        pd = dict(H.STD, smokeOn=False, cycCurve=0, scuffs=0, seamOn=False, speedMode=mode)
        o_off, st_off = _quiet(eng.process, dusty, 8, pd)
        o_on, st_on = _quiet(eng.process, dusty, 8, dict(pd, strayHair=100))
        seen = dusty[..., :3].astype(np.float32).mean(axis=2)
        left = float(np.abs(_comp(dusty, o_off)[..., :3].mean(axis=2) - 150.0)[specks > 0].mean() / max(1e-6, np.abs(seen - 150.0)[specks > 0].mean()))
        if left > 0.5 or not st_on.get("hair_px"):
            bad.append(f"{mode}, dust next to the legs: the scene judges nothing ({100 * left:.0f}% of the dust left with the slider at 0, hair_px {st_on.get('hair_px')} at 100)")
        elif not np.array_equal(o_on[low:], o_off[low:]):
            diff = np.abs(_comp(dusty, o_on) - _comp(dusty, o_off)).max(axis=2)[low:]
            bad.append(f"{mode}, dust next to the legs: with the hair slider at 100 its repair is another one than at 0 "
                       f"({int((diff > 0).sum())} px, up to {float(diff.max()):.1f} levels)")

    # The big window: the slider moved after the window opened gives the frame of a window opened with that value,
    # the quick way and the full way; back at 0 nothing is left of it.
    big, sil_b, marks_b, full_b = _hair_frame(2100, 2800, seed=12)
    win = dict(p, speedMode="quality")

    def applied(eng_, sid):
        return _quiet(eng_.apply_session, sid, 100.0, False, False, 0.0)[0]

    e_ref = H.make_engine(E, sil_b)
    ref100 = applied(e_ref, _quiet(e_ref.start_session, big, 8, dict(win, strayHair=100))["session_id"])
    e_ref0 = H.make_engine(E, sil_b)
    ref0 = applied(e_ref0, _quiet(e_ref0.start_session, big, 8, dict(win))["session_id"])
    if int(ref0[..., 3].max()) != 0 or int(ref100[..., 3].max()) == 0:
        bad.append("window: a session opened with the slider at 0 / at 100 gives a layer / no layer")
    for quick in (True, False):
        e1 = H.make_engine(E, sil_b)
        r = _quiet(e1.start_session, big, 8, dict(win))
        q = _quiet(e1.recompute_session, r["session_id"], dict(win, strayHair=100), True, None, quick)
        if quick and (q.get("quick") is not True or not q["stats"].get("hair_px")):
            bad.append(f"window: the light refresh did not mark the hairs (quick {q.get('quick')}, hair_px {q['stats'].get('hair_px')})")
        if not np.array_equal(applied(e1, r["session_id"]), ref100):
            bad.append(f"window: slider moved to 100 ({'light refresh' if quick else 'full recompute'}), then Apply: not the frame of a window opened at 100")
        e2 = H.make_engine(E, sil_b)
        r = _quiet(e2.start_session, big, 8, dict(win, strayHair=100))
        q = _quiet(e2.recompute_session, r["session_id"], dict(win, strayHair=0), True, None, quick)
        if q["stats"].get("hair_px") or not np.array_equal(applied(e2, r["session_id"]), ref0):
            bad.append(f"window: slider back at 0 ({'light refresh' if quick else 'full recompute'}), then Apply: something of the hair repair is left")
    # ...and between two values that both look for hairs (what one value found is not what the other finds)
    e_ref1 = H.make_engine(E, sil_b)
    r1 = _quiet(e_ref1.start_session, big, 8, dict(win, strayHair=1))
    px1 = r1["stats"].get("hair_px")
    ref1 = applied(e_ref1, r1["session_id"])
    e3 = H.make_engine(E, sil_b)
    r = _quiet(e3.start_session, big, 8, dict(win, strayHair=100))
    q = _quiet(e3.recompute_session, r["session_id"], dict(win, strayHair=1), True, None, True)
    if q["stats"].get("hair_px") != px1 or not np.array_equal(applied(e3, r["session_id"]), ref1):
        bad.append(f"window: slider moved from 100 to 1: hair_px {q['stats'].get('hair_px')} (a window opened at 1: {px1}), or the layer differs")
    if px1 == r["stats"].get("hair_px"):
        bad.append(f"window: the slider at 1 and at 100 marks the same {px1} px in the frame of this check")
    report("hair", not bad, "; ".join(notes) + "; the person untouched; dust far from the hairs repaired as with the slider at 0; slider at 0: nothing looked for; the big window: light refresh and full recompute == opened with that value"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def _quick_takes_real_repair(bad: list) -> None:
    """
    (4.21.0) The light preview starts from the REAL repair: process() hands it over reduced ("proxy_seed"), under the
    key the light preview asks with. From 4.16.0 to 4.20.0 the two keys differed (one named "srcNear", the other
    did not): the preview never recognised the record, ran the AI fill over its small copy again after the first
    scan and after every exact run, and showed its own rough repair. A change of a tone slider needs no fill at all.
    """
    w, h = 2600, 1800
    img, sil = H.make_studio_image(w, h, seed=77)
    eng = H.make_engine(E, sil)
    p = dict(H.STD, speedMode="fast", autoFractions=True)
    sid = _quiet(eng.start_session, img, 8, dict(p), None)["session_id"]
    if eng._active_session.get("proxy") is None:
        bad.append("the real repair for the light preview: no reduced copy was prepared")
        return
    fills = {"n": 0}
    real = eng._run_fast_inpaint

    def counted(*a, **k):
        fills["n"] += 1
        return real(*a, **k)

    eng._run_fast_inpaint = counted
    try:
        p1 = dict(p, scuffs=40)                     # a tone slider right after the window opened
        _quiet(eng.recompute_session, sid, dict(p1), True, None, True)
        if fills["n"]:
            bad.append("the light preview ran the AI fill for a change of a tone slider right after the first scan "
                       "(the real repair of the scan was not recognised)")
        _quiet(eng.recompute_session, sid, dict(p1), True, None, False, True)   # the exact picture, by itself
        fills["n"] = 0
        _quiet(eng.recompute_session, sid, dict(p1, scuffs=80), True, None, True)
        if fills["n"]:
            bad.append("the light preview ran the AI fill for a change of a tone slider after an exact run "
                       "(the real repair of that run was not recognised)")
    finally:
        eng._run_fast_inpaint = real


def check_neutral():
    """«Нейтральність фону» (bgNeutral, 4.21.0): the colour cast leaves the backdrop, nothing else changes."""
    bad, notes = [], []
    w, h = 1500, 1000
    img, sil = H.make_studio_image(w, h, n_dust=30, n_hair=2, seed=91)
    person = cv2.resize(sil, (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    k9 = np.ones((9, 9), np.uint8)
    inside = cv2.erode(person.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    near = (cv2.dilate(person.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) & ~(cv2.dilate(person.astype(np.uint8), k9) > 0)
    far = ~(cv2.dilate(person.astype(np.uint8), np.ones((61, 61), np.uint8)) > 0)

    # the scene: a red dress, a warm vinyl, and the pink reflex of the dress on the floor beside it
    scene = img.astype(np.float32)
    scene[person] = (185.0, 28.0, 30.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    reflex = np.exp(-(((xx - 0.62 * w) / (0.10 * w)) ** 2 + ((yy - 0.86 * h) / (0.07 * h)) ** 2))
    reflex[person] = 0.0
    scene[..., 0] *= 1.0 + 0.12 * reflex
    scene[..., 1] *= 1.0 - 0.05 * reflex
    scene[..., 2] *= 1.0 - 0.05 * reflex
    scene = np.clip(scene, 0, 255).astype(np.uint8)

    fg_raw = np.clip(sil * 255.0, 0, 255).astype(np.uint8)   # the person map a window keeps for its recomputes

    def run(frame, value=None, cache=None, session=False):
        p = dict(H.STD)
        if value is not None:
            p["bgNeutral"] = value
        eng = H.make_engine(E, sil)
        if session or cache is not None:
            out, stats = _quiet(eng.process, frame, 8, p, cached_fg_raw_1024=fg_raw, stage_cache=cache)
        else:
            out, stats = _quiet(eng.process, frame, 8, p)
        a = out[:, :, 3:4].astype(np.float32) / 255.0
        comp = np.clip(frame.astype(np.float32) * (1 - a) + out[:, :, :3].astype(np.float32) * a, 0, 255)
        return out, comp, stats

    def tint(pic, where):
        """How coloured the picture is there: the spread of the three channels of its smoothed copy, in levels."""
        low = cv2.GaussianBlur(pic.astype(np.float32), (0, 0), 3.0)
        return float((low.max(axis=2) - low.min(axis=2))[where].mean())

    def luma(pic):
        return pic[..., 0] * 0.299 + pic[..., 1] * 0.587 + pic[..., 2] * 0.114

    out_none, comp_none, st_none = run(scene)
    out_0, comp_0, st_0 = run(scene, 0)
    if not np.array_equal(out_none, out_0) or "neutral" in st_0:
        bad.append("at 0 the tool must change nothing and say nothing")
    out_50, comp_50, st_50 = run(scene, 50)
    out_100, comp_100, st_100 = run(scene, 100)

    t0, t50, t100 = tint(comp_0, far), tint(comp_50, far), tint(comp_100, far)
    if not (t0 > 6.0 and t100 < 0.15 * t0 and 0.35 * t0 < t50 < 0.65 * t0):
        bad.append(f"the cast of the backdrop: {t0:.1f} levels, at 50% {t50:.1f}, at 100% {t100:.1f} (expected about half and under 15%)")
    spot = reflex > 0.5
    r0, r100 = tint(comp_0, spot), tint(comp_100, spot)
    if not (r0 > 15.0 and r100 < 0.15 * r0):
        bad.append(f"the pink reflex beside the dress: {r0:.1f} levels, at 100% {r100:.1f}")
    dl = float(np.abs(luma(comp_100) - luma(comp_0))[far].mean())
    if dl > 0.6:
        bad.append(f"the brightness of the backdrop moved by {dl:.2f} levels (the tool takes colour out, not light)")
    moved = float(np.abs(comp_100 - comp_0).max(axis=2)[inside].max())
    if moved > 0.0:
        bad.append(f"the person changed by up to {moved:.0f} levels")
    # right beside the red dress the backdrop must not get the opposite of red: it may only lose colour
    n0, n100 = tint(comp_0, near), tint(comp_100, near)
    low100 = cv2.GaussianBlur(comp_100, (0, 0), 3.0)
    green = float(np.clip(low100[..., 1] - low100[..., 0], 0, None)[near].max())
    if n100 > n0 + 0.5 or green > 2.5:
        bad.append(f"beside the dress: colour {n0:.1f} -> {n100:.1f} levels, green over red by up to {green:.1f} (a halo of the opposite colour)")
    if st_100.get("neutral", {}).get("asked") != 100.0 or st_100["neutral"].get("coloured", 1.0) > 0.01:
        bad.append(f"the answer must name the slider and find no meant colour on this backdrop: {st_100.get('neutral')}")
    notes.append(f"cast {t0:.1f} -> {t50:.1f} (50%) -> {t100:.1f} levels (100%), the reflex {r0:.1f} -> {r100:.1f}, brightness moved {dl:.2f}")

    # the stage cache: only this stage is computed again when only this slider moves, and the frame is the same
    cache = {}
    run(scene, 30, cache)
    out_c, _comp_c, st_c = run(scene, 100, cache)
    out_f, _comp_f, _st_f = run(scene, 100, session=True)        # the same window, nothing taken ready
    reused = set(st_c.get("reused_stages") or ())
    if not np.array_equal(out_c, out_f):
        bad.append("with the stages taken from the cache the frame differs from a fresh run")
    if not {"heal", "scuffs"} <= reused or "neutral" in reused:
        bad.append(f"moving only this slider must recompute only this stage; taken ready: {sorted(reused)}")
    out_c2, _c2, st_c2 = run(scene, 100, cache)
    if "neutral" not in set(st_c2.get("reused_stages") or ()) or not np.array_equal(out_c2, out_f):
        bad.append("the same value again must take the stage ready")
    sig = ENG._clean_signature
    if sig(dict(H.STD, bgNeutral=0)) == sig(dict(H.STD, bgNeutral=50)) or sig(dict(H.STD)) != sig(dict(H.STD, bgNeutral=0)):
        bad.append("the signature of the clean must follow the slider (and 0 must equal 'not sent')")
    if not ENG._tone_stages_on(dict(H.STD, scuffs=0, bgNeutral=40)) or ENG._tone_stages_on(dict(H.STD, scuffs=0, bgNeutral=0)):
        bad.append("with the tool on the layer covers the backdrop (_tone_stages_on)")

    # coloured light: a pool of a blue gel on the floor, fading out - the pool and its rim stay, the rest goes neutral
    gel = scene.astype(np.float32)
    pool = np.exp(-(((xx - 0.22 * w) / (0.16 * w)) ** 2 + ((yy - 0.84 * h) / (0.10 * h)) ** 2))
    pool[person] = 0.0
    blue = np.float32([40.0, 70.0, 230.0])
    gel = gel * (1.0 - pool[..., None]) + blue * pool[..., None]
    gel = np.clip(gel, 0, 255).astype(np.uint8)
    _g0, comp_g0, _s = run(gel, 0)
    _g1, comp_g100, st_g = run(gel, 100)
    core = pool > 0.6
    rim = (pool > 0.06) & (pool < 0.20)
    away = far & (pool < 0.002) & (reflex < 0.02)
    d_core = float(np.abs(comp_g100 - comp_g0).max(axis=2)[core].mean())
    rim0, rim100 = tint(comp_g0, rim), tint(comp_g100, rim)
    a0, a100 = tint(comp_g0, away), tint(comp_g100, away)
    if d_core > 1.0:
        bad.append(f"the pool of coloured light changed by {d_core:.1f} levels")
    if rim100 < 0.7 * rim0:
        bad.append(f"the fading rim of the coloured light lost its colour: {rim0:.1f} -> {rim100:.1f} levels")
    if a100 > 0.3 * a0:
        bad.append(f"away from the coloured light the backdrop must still go neutral: {a0:.1f} -> {a100:.1f} levels")
    if st_g.get("neutral", {}).get("coloured", 0.0) < 0.02:
        bad.append(f"the answer must say that the backdrop carries meant colour: {st_g.get('neutral')}")
    notes.append(f"a gel: the pool moved {d_core:.1f} levels, its rim keeps {100 * rim100 / max(rim0, 1e-6):.0f}% of its colour, "
                 f"the rest of the backdrop {a0:.1f} -> {a100:.1f}")

    # a dark backdrop, 16 bit: a blue haze over black vinyl goes as well
    dark, sil_d = H.make_studio_image(w, h, n_dust=10, n_hair=0, seed=92, lowkey=True)
    dark = dark.astype(np.float32)
    dark[..., 2] *= 1.25
    dark16 = (np.clip(dark, 0, 255) * 128.0).astype(np.uint16)
    eng = H.make_engine(E, sil_d)
    o0, _ = _quiet(eng.process, dark16, 16, dict(H.STD, bgNeutral=0), None, None, None, None)
    o1, _ = _quiet(H.make_engine(E, sil_d).process, dark16, 16, dict(H.STD, bgNeutral=100), None, None, None, None)

    def comp16(o):
        a = o[:, :, 3:4].astype(np.float32) / 32768.0
        return (dark16.astype(np.float32) * (1 - a) + o[:, :, :3].astype(np.float32) * a) / 128.0

    person_d = cv2.resize(sil_d, (w, h)) > 0.5
    far_d = ~(cv2.dilate(person_d.astype(np.uint8), np.ones((61, 61), np.uint8)) > 0)
    b0, b1 = tint(comp16(o0), far_d), tint(comp16(o1), far_d)
    if not (b0 > 4.0 and b1 < 0.2 * b0):
        bad.append(f"a blue haze on a dark backdrop (16 bit): {b0:.1f} -> {b1:.1f} levels")
    notes.append(f"dark 16-bit backdrop {b0:.1f} -> {b1:.1f}")

    report("neutral", not bad, "«Нейтральність фону»: " + "; ".join(notes) + "; the person untouched, no opposite colour beside a "
           "red dress, 0 = nothing, only this stage is recomputed when only this slider moves"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_guard():
    """
    (4.21.0) Who may talk to the server, and what it does with a request that cannot be a frame. Found by the review
    of 2026-11-29: until 4.20.0 the server answered every web page open in a browser on the same PC.
    """
    import tempfile
    import threading
    srv = H.load_server()
    bad = []
    n = 0
    try:
        from fastapi.testclient import TestClient
    except Exception:
        report("guard", True, "SKIPPED - the packages fastapi / httpx are not installed")
        return
    img, sil = H.make_studio_image(640, 480, n_dust=12, n_hair=1, seed=5)
    tmp = tempfile.mkdtemp(prefix="cv_guard_")
    keep_env = os.environ.get("CLEANVINYL_BACKUP_DIR")
    os.environ["CLEANVINYL_BACKUP_DIR"] = os.path.join(tmp, "backup")
    keep_exit, keep_engine_cls = srv._exit_process, srv.CleanVinylEngine
    # (the server also keeps a copy of the presets next to itself: in this check that copy goes to the temporary folder)
    keep_legacy, srv.LEGACY_PRESETS_PATH = srv.LEGACY_PRESETS_PATH, os.path.join(tmp, "presets.json")
    exits = []
    srv._exit_process = lambda code=0: exits.append(code)
    real_out, real_err = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")

    def packet(meta, *arrays):
        mb = json.dumps(meta).encode("utf-8")
        return struct.pack("<I", len(mb)) + mb + b"".join(np.ascontiguousarray(a).tobytes() for a in arrays)

    try:
        srv.ENGINE, srv.ENGINE_ERROR = H.make_engine(E, sil), None
        calls = {"n": 0}
        real_process = srv.ENGINE.process

        def counted(*a, **k):
            calls["n"] += 1
            return real_process(*a, **k)

        srv.ENGINE.process = counted
        presets = [{"id": "mine", "name": "Мій", "cfg": {"spots": 70}}]
        with TestClient(srv.app, base_url=SRV_URL) as client:
            client.post("/presets", json=presets)
            settings_before = client.get("/presets").json()

            # ---- 1. a web page is refused before anything else looks at the request
            pages = [("a page of another site", {"Origin": "https://ads.example"}),
                     ("a page that says so itself", {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "cors"}),
                     ("a page of a neighbour port", {"Sec-Fetch-Site": "same-site", "Origin": "http://localhost:3000"}),
                     ("a page that reached the server under a name of its own", {"Host": "rebind.example:18746"}),
                     ("the same, writing", {"Host": "rebind.example:18746", "Origin": "http://rebind.example:18746", "Sec-Fetch-Site": "same-origin"})]
            asks = [("GET", "/health", None), ("GET", "/presets", None), ("POST", "/presets", [{"id": "x", "cfg": {}}]),
                    ("POST", "/settings", {"idleUnloadSec": 5}), ("POST", "/backup/save", {"presets": presets, "settings": {}}),
                    ("POST", "/backup/open-folder", None), ("POST", "/unload", None), ("POST", "/session/close", {}),
                    ("POST", "/shutdown", None), ("OPTIONS", "/presets", None)]
            for who, hdrs in pages:
                for method, path, body in asks:
                    extra = dict(hdrs, **({"Access-Control-Request-Method": "POST"} if method == "OPTIONS" else {}))
                    r = client.request(method, path, headers=extra, **({"json": body} if body is not None else {}))
                    n += 1
                    if r.status_code != 403 or "access-control-allow-origin" in {k.lower() for k in r.headers} or r.json().get("ok") is not False:
                        bad.append(f"{who}: {method} {path} answered {r.status_code} (expected 403, no permission headers)")
            time.sleep(0.45)
            if exits:
                bad.append("a web page stopped the server")
            if client.get("/presets").json() != settings_before:
                bad.append("a web page changed the presets")
            if os.path.isdir(os.environ["CLEANVINYL_BACKUP_DIR"]) and os.listdir(os.environ["CLEANVINYL_BACKUP_DIR"]):
                bad.append("a web page wrote into the backup folder")

            # ---- 2. the plugin is let in whatever it is found to send: no such header, or one that no web page has
            for who, hdrs in (("no headers of a browser", {}), ("an origin that is not a web address", {"Origin": "plugin://com.cleanvinylpro2.photoshop"}),
                              ("the origin 'null'", {"Origin": "null"}), ("the address typed into a browser by hand", {"Sec-Fetch-Site": "none"}),
                              ("the name localhost", {"Host": "localhost:18746"}), ("no port in Host", {"Host": "127.0.0.1"})):
                r = client.get("/health", headers=hdrs)
                r2 = client.post("/session/close", headers=hdrs, json={})
                n += 2
                if r.status_code != 200 or r2.status_code != 200:
                    bad.append(f"the plugin must be let in ({who}): {r.status_code} / {r2.status_code}")
            r = client.get("/health", headers={"Origin": "plugin://x", "User-Agent": "UXP/8.1 test"})
            seen = r.json().get("client") or {}
            n += 1
            if seen.get("origin") != "plugin://x" or seen.get("agent") != "UXP/8.1 test" or seen.get("fetch_site") is not None:
                bad.append(f"/health must show the headers the request came with: {seen}")
            if client.get("/docs").status_code != 404 or client.get("/openapi.json").status_code != 404:
                bad.append("the server must have no pages of its own")

            # ---- 3. a request that cannot be a frame is answered 400, and nothing is computed
            meta = {"width": 640, "height": 480, "channels": img.shape[2], "bitDepth": 8, "params": dict(H.STD)}
            wrong = [("a selection that did not arrive", dict(meta, hasSelection=True), img, "виділення"),
                     ("a negative width", dict(meta, width=-1), img, "розмір"),
                     ("no width", {k: v for k, v in meta.items() if k != "width"}, img, "розмірів"),
                     ("one channel", dict(meta, channels=1), img, "каналів"),
                     ("12 bit", dict(meta, bitDepth=12), img, "біт"),
                     ("a strip 4 px wide", dict(meta, width=4), img, "вузька"),
                     ("an absurd size", dict(meta, width=70000), img, "розмір")]
            for path in ("/process", "/session/start"):
                for what, m, pixels, word in wrong:
                    r = client.post(path, content=packet(m, pixels))
                    n += 1
                    if r.status_code != 400 or word not in str(r.json().get("error", "")):
                        bad.append(f"{path}, {what}: {r.status_code} {r.text[:90]}")
                r = client.post(path, content=struct.pack("<I", 10 ** 6) + json.dumps(meta).encode("utf-8"))
                n += 1
                if r.status_code != 400 or "довший" not in str(r.json().get("error", "")):
                    bad.append(f"{path}: a header longer than the data must be answered 400 and named: {r.status_code} {r.text[:90]}")
            for path in ("/preview-mask", "/extend-canvas"):
                r = client.post(path, content=packet(dict(meta, width=-1), img))
                n += 1
                if r.status_code != 400:
                    bad.append(f"{path}: a negative width must be answered 400, got {r.status_code}")
            if calls["n"] or srv.ENGINE._active_session is not None:
                bad.append("a request that was refused reached the engine")
            thin = np.full((8, 300, 3), 180, np.uint8)
            r = client.post("/process", content=packet(dict(meta, width=300, height=8), thin))
            n += 1
            if r.status_code != 200:
                bad.append(f"a strip 8 px high is still a frame: {r.status_code} {r.text[:90]}")

            # ---- 4. the backup folder takes no more files than its limit; Explorer is opened once per press
            keep_max = srv.BACKUP_FILES_MAX
            srv.BACKUP_FILES_MAX = 3
            try:
                codes = [client.post("/backup/save", json={"presets": presets, "settings": {}}).status_code for _ in range(5)]
            finally:
                srv.BACKUP_FILES_MAX = keep_max
            n += 5
            if codes != [200, 200, 200, 507, 507] or len(os.listdir(os.environ["CLEANVINYL_BACKUP_DIR"])) != 3:
                bad.append(f"the backup folder must stop at its limit and say so: {codes}")

            # ---- 5. «Зупинити сервер»: the answer first, the end a moment later
            r = client.post("/shutdown")
            n += 1
            if r.status_code != 200 or r.json().get("stopping") is not True or exits:
                bad.append(f"/shutdown must answer before the server ends: {r.status_code} {r.text[:60]}, ended {exits}")
            time.sleep(0.6)
            if exits != [0]:
                bad.append(f"/shutdown must end the server once, with code 0: {exits}")

        # ---- 6. a failed start of the engine is tried again later, not on every request
        made = {"n": 0, "fail": True}

        class FakeEngine:
            def __init__(self, *a, **k):
                made["n"] += 1
                if made["fail"]:
                    raise FileNotFoundError("диск із моделями ще не підключено")
                self.idle_unload_sec = 0.0

        srv.CleanVinylEngine = FakeEngine
        srv.ENGINE, srv.ENGINE_ERROR, srv.ENGINE_ERROR_AT = None, None, 0.0
        first = srv.get_engine()
        again = [srv.get_engine() for _ in range(3)]
        time.sleep(0.3)
        n += 1
        if first is not None or any(x is not None for x in again) or made["n"] != 1 or "ще не підключено" not in str(srv.ENGINE_ERROR):
            bad.append(f"a failed engine: asked {made['n']} times within the waiting time (expected once), error {srv.ENGINE_ERROR!r}")
        # after the waiting time the next request starts another attempt - beside the request, which is answered
        # at once with "not ready" (the panel must not wait for the models inside its question)
        made["fail"] = False
        made["slow"] = 0.4

        class SlowEngine(FakeEngine):
            def __init__(self, *a, **k):
                time.sleep(made["slow"])
                super().__init__(*a, **k)

        srv.CleanVinylEngine = SlowEngine
        srv.ENGINE_ERROR_AT = time.monotonic() - srv.ENGINE_RETRY_SEC - 1.0
        t_ask = time.monotonic()
        at_once = [srv.get_engine() for _ in range(3)]
        asked_for = time.monotonic() - t_ask
        for _ in range(40):
            if srv.ENGINE is not None:
                break
            time.sleep(0.05)
        if any(x is not None for x in at_once) or asked_for > 0.2:
            bad.append(f"the request that starts the next attempt must be answered at once (it took {asked_for:.2f} s)")
        if srv.get_engine() is None or made["n"] != 2 or srv.ENGINE_ERROR is not None:
            bad.append(f"after the waiting time the engine must be asked for once more and the error forgotten: {made['n']}, {srv.ENGINE_ERROR!r}")

        # ---- 7. two writers of one settings file at the same moment; a file Windows holds for an instant
        target = os.path.join(tmp, "data", "user_settings.json")
        errors = []

        def writer(i):
            try:
                for j in range(25):
                    srv._atomic_write_json(target, {"writer": i, "n": j, "pad": "x" * 2000})
            except Exception as exc:
                errors.append(repr(exc))

        threads = [threading.Thread(target=writer, args=(i,)) for i in range(6)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        with open(target, encoding="utf-8") as fh:
            whole = json.load(fh)
        left = [f for f in os.listdir(os.path.dirname(target)) if f != "user_settings.json"]
        n += 1
        if errors or left or whole.get("n") != 24:
            bad.append(f"six writers at once: errors {errors[:2]}, files left {left}, the file holds {str(whole)[:40]}")
        real_replace, fails = os.replace, {"n": 2}

        def busy_replace(src, dst):
            if fails["n"] > 0:
                fails["n"] -= 1
                raise PermissionError("the file is in use")
            return real_replace(src, dst)

        os.replace = busy_replace
        try:
            srv._atomic_write_json(target, {"after": "busy"})
        except Exception as exc:
            bad.append(f"a file held for an instant must be tried again: {exc!r}")
        finally:
            os.replace = real_replace
        with open(target, encoding="utf-8") as fh:
            if json.load(fh) != {"after": "busy"}:
                bad.append("the file was not written after the short hold")
    finally:
        sys.stdout.close()
        sys.stdout, sys.stderr = real_out, real_err
        srv._exit_process, srv.CleanVinylEngine = keep_exit, keep_engine_cls
        srv.LEGACY_PRESETS_PATH = keep_legacy
        srv.ENGINE, srv.ENGINE_ERROR = None, None
        if keep_env is None:
            os.environ.pop("CLEANVINYL_BACKUP_DIR", None)
        else:
            os.environ["CLEANVINYL_BACKUP_DIR"] = keep_env
        shutil.rmtree(tmp, ignore_errors=True)
    report("guard", not bad, f"the server answers the plugin only: {n} requests - five kinds of web page refused on ten addresses "
                             "(403, nothing read, nothing changed, the server not stopped), the plugin let in whatever it sends; a "
                             "request that cannot be a frame answered 400 before the engine; the backup folder has a limit; "
                             "«Зупинити сервер» answers and ends; a failed engine is tried again later; six writers of one settings file"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_download():
    """
    (4.21.0) A model that comes from the internet is taken only when it is whole and is the model: the size the
    server promised, the size and the SHA-256 its publisher lists. And a file with the right name that is not a
    whole model is never handed to ONNX Runtime.
    """
    import hashlib
    import http.server
    import tempfile
    import threading
    import download_models
    import cvpaths
    bad = []
    tmp = tempfile.mkdtemp(prefix="cv_dl_")
    good = bytes([8, 7]) + os.urandom(300000)          # (a model is binary from its first bytes)
    twin = bytes([8, 7]) + os.urandom(300000)          # the same size, other bytes
    keep_known, keep_min = dict(download_models.KNOWN_FILES), dict(cvpaths.MODEL_MIN_MB)
    served = {"/whole": (good, None), "/cut": (good[:280000], len(good)), "/short": (good[:290000], None),
              "/page": (b"<html><body>Sign in to the Wi-Fi</body></html>" * 9000, None), "/twin": (twin, None)}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body, promised = served.get(self.path, (b"", None))
            self.send_response(200 if self.path in served else 404)
            self.send_header("Content-Length", str(promised if promised is not None else len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except Exception:
                pass

        def log_message(self, *a):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        digest = hashlib.sha256(good).hexdigest()
        # Each case breaks ONE rule and passes all the others, so every rule is seen to work by itself:
        # (what is tried, the address, the name it is saved under, the smallest size in MB, what the table says of it)
        cases = [("a download that was cut off", "/cut", "nameless.onnx", 0, None),
                 ("a text page instead of the model", "/page", "nameless.onnx", 0, None),
                 ("a file smaller than a whole model", "/short", "small.onnx", 0.28, None),
                 ("a file of another size than its publisher lists", "/short", "sized.onnx", 0, {"size": len(good), "sha256": ""}),
                 ("a file with another checksum than its publisher lists", "/twin", "summed.onnx", 0, {"size": len(good), "sha256": digest}),
                 ("an address that answers 404", "/gone", "nameless.onnx", 0, None)]
        for what, path, fname, min_mb, known in cases:
            cvpaths.MODEL_MIN_MB[fname] = min_mb
            download_models.KNOWN_FILES.pop(fname, None)
            if known:
                download_models.KNOWN_FILES[fname] = known
            ok = _quiet(download_models.download_file, base + path, os.path.join(tmp, fname))
            if ok or os.listdir(tmp):
                bad.append(f"{what} was taken for the model (files left: {os.listdir(tmp)})")
                shutil.rmtree(tmp)
                os.makedirs(tmp)
        name = "lama_fp32.onnx"
        cvpaths.MODEL_MIN_MB[name] = 0.25
        download_models.KNOWN_FILES[name] = {"size": len(good), "sha256": digest}
        dest = os.path.join(tmp, name)
        if not _quiet(download_models.download_file, base + "/whole", dest) or open(dest, "rb").read() != good or os.listdir(tmp) != [name]:
            bad.append("the whole, unaltered file was not taken")
        # the table is about downloads: the addresses name one state of a repository, the files have their checksums
        for m in download_models.MODELS:
            for url in m["urls"] + m["fallback_urls"]:
                if "huggingface.co" in url and not re.search(r"/resolve/[0-9a-f]{40}/", url):
                    bad.append(f"an address that can change under the program: {url}")
        listed = {m["filename"] for m in download_models.MODELS} | {m["fallback_filename"] for m in download_models.MODELS}
        if listed != set(keep_known) or any(not v.get("size") for v in keep_known.values()) \
                or sum(1 for v in keep_known.values() if re.fullmatch(r"[0-9a-f]{64}", v.get("sha256") or "")) < 3:
            bad.append(f"every model needs its size, and its checksum where the publisher lists one: {keep_known}")

        # the engine: a file that is not a whole model is not a model
        cvpaths.MODEL_MIN_MB.update(keep_min)
        models = os.path.join(tmp, "models")
        os.makedirs(models)
        for fname, size in (("bria-rmbg-2.0.onnx", 56), ("lama_fp32.onnx", 11), ("lama.onnx", 11)):
            with open(os.path.join(models, fname), "wb") as fh:
                fh.write(b"x" * size)
        tried = []
        keep_dl, keep_flag = download_models.download_model, ENG._fp32_download_tried
        download_models.download_model = lambda n_, d_: tried.append(n_) or False
        ENG._fp32_download_tried = False
        try:
            eng = ENG.__new__(ENG)
            eng.models_dir = models
            for attempt in range(2):
                try:
                    _quiet(eng._resolve_model_paths)
                    bad.append("a 56-byte file was taken for the matting model")
                except FileNotFoundError as exc:
                    if "обірваний" not in str(exc) or "install_windows.bat" not in str(exc):
                        bad.append(f"the error must say that the file is cut off and what to do: {exc}")
            IC.sparse(os.path.join(models, "bria-rmbg-2.0.onnx"), keep_min["bria-rmbg-2.0.onnx"] + 1)
            for attempt in range(2):
                try:
                    _quiet(eng._resolve_model_paths)
                    bad.append("11-byte files were taken for the fill model")
                except FileNotFoundError as exc:
                    if "lama_fp32.onnx" not in str(exc) or "обірваний" not in str(exc):
                        bad.append(f"the error must name the cut-off fill model: {exc}")
            if tried != ["lama_fp32.onnx"]:
                bad.append(f"the download of the fill model is tried once in the life of the server, not at every attempt: {tried}")
            IC.sparse(os.path.join(models, "lama_fp32.onnx"), keep_min["lama_fp32.onnx"] + 1)
            _quiet(eng._resolve_model_paths)
            if eng.matting_kind != "rmbg2" or not eng.lama_path.endswith("lama_fp32.onnx") or eng._is_quant_lama:
                bad.append("two whole models must be taken as they are")
        finally:
            download_models.download_model, ENG._fp32_download_tried = keep_dl, keep_flag
    finally:
        httpd.shutdown()
        download_models.KNOWN_FILES.clear()
        download_models.KNOWN_FILES.update(keep_known)
        cvpaths.MODEL_MIN_MB.clear()
        cvpaths.MODEL_MIN_MB.update(keep_min)
        shutil.rmtree(tmp, ignore_errors=True)
    # A server without a window fetches nothing by itself: with onnxruntime missing, "--quiet" ends the start with
    # words; in a window the package is fetched as before. (Seen only where onnxruntime is not installed.)
    probe = (
        "import sys, subprocess\n"
        f"sys.path.insert(0, {os.path.join(H.APP_DIR, 'server')!r})\n"
        "calls = []\n"
        "def fake(*a, **k):\n"
        "    calls.append(a)\n"
        "    raise RuntimeError('no pip in this check')\n"
        "subprocess.check_call = fake\n"
        "sys.argv = ['server.py'] + sys.argv[1:]\n"
        "try:\n"
        "    import engine\n"
        "    print('IMPORTED')\n"
        "except ModuleNotFoundError as exc:\n"
        "    print('MISSING|' + str(len(calls)) + '|' + str(exc))\n"
    )
    seen = {}
    for mode in ("--quiet", "--window"):
        r = subprocess.run([sys.executable, "-c", probe, mode], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           text=True, encoding="utf-8", errors="replace")
        seen[mode] = (r.stdout.strip().splitlines() or [""])[-1]
    if "IMPORTED" not in seen.values():
        quiet, window = seen["--quiet"].split("|", 2), seen["--window"].split("|", 2)
        if quiet[0] != "MISSING" or quiet[1] != "0" or "install_windows.bat" not in quiet[-1]:
            bad.append(f"a server without a window must not fetch onnxruntime by itself and must say what to do: {seen['--quiet'][:120]}")
        if window[0] != "MISSING" or window[1] == "0":
            bad.append(f"in a window the missing onnxruntime is fetched as before: {seen['--window'][:120]}")

    report("download", not bad, "a model from the internet is taken only whole and unaltered: a cut-off download, a wrong size, a text "
                                "page, another checksum and a missing address are refused and leave no file; the addresses name one "
                                "state of each repository; the engine takes no cut-off file for a model and tries its own download once; "
                                "a server without a window does not fetch a missing library by itself"
           if not bad else "wrong:\n  " + "\n  ".join(bad))


def check_plugin():
    root = H.REPO_ROOT
    r = subprocess.run([sys.executable, os.path.join(root, "tools", "build_ccx.py"), "--check"], capture_output=True, text=True)
    report("plugin", r.returncode == 0, r.stdout.strip().splitlines()[0] if r.stdout.strip() else "build_ccx.py --check failed")
    # the one file people download: same content as the folder, .bat files with CRLF (cmd.exe needs them)
    r = subprocess.run([sys.executable, os.path.join(root, "tools", "build_zip.py"), "--check"], capture_output=True, text=True)
    report("plugin", r.returncode == 0, r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip()
           else "build_zip.py --check: " + " | ".join((r.stdout + r.stderr).strip().splitlines()[:12]))
    node = shutil.which("node")
    if not node:
        report("plugin", True, "settings migration test SKIPPED - Node.js is not installed")
        return
    r = subprocess.run([node, os.path.join(root, "tests", "plugin_settings.test.js")], capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["no output"])[-1]
    report("plugin", r.returncode == 0, last if r.returncode == 0 else r.stdout + r.stderr)
    # the big window: when the plugin asks the server for what (prints SKIPPED by itself when jsdom is missing)
    r = subprocess.run([node, os.path.join(root, "tests", "plugin_preview.test.js")], capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["no output"])[-1]
    report("plugin", r.returncode == 0, last if r.returncode == 0 else r.stdout + r.stderr)


GROUPS = [("convert", check_convert), ("process", check_process), ("stage", check_stage), ("quick", check_quick),
          ("session", check_session),
          ("white", check_white), ("gpu", check_gpu), ("fallback", check_fallback), ("fastwin", check_fastwin),
          ("cyc", check_cyc), ("depth", check_depth), ("dress", check_dress), ("specks", check_specks), ("lint", check_lint), ("speed", check_speed), ("smoke", check_smoke),
          ("haze", check_haze),
          ("empty", check_empty),
          ("format", check_format), ("scene", check_scene), ("stains", check_stains), ("seam", check_seam), ("mask", check_mask),
          ("brush", check_brush),
          ("dark", check_dark), ("gear", check_gear), ("stands", check_stands), ("things", check_things),
          ("click", check_click), ("bigfill", check_bigfill),
          ("border", check_border), ("reach", check_reach),
          ("shadow", check_shadow), ("undo", check_undo),
          ("exact", check_exact), ("restart", check_restart), ("mix", check_mix), ("sharp", check_sharp),
          ("edge", check_edge), ("line", check_line), ("hair", check_hair),
          ("neutral", check_neutral),
          ("server", check_server), ("http", check_http), ("guard", check_guard), ("download", check_download),
          ("folders", lambda: IC.check_folders(report)), ("install", lambda: IC.check_install(report)),
          ("bat", lambda: IC.check_bat(report)), ("plugin", check_plugin)]


def main() -> int:
    t0 = time.perf_counter()
    print(f"Clean Vinyl Pro self-checks ({'full' if FULL else 'quick'} run); NumPy {np.__version__}, OpenCV {cv2.__version__}; "
          f"baseline v3.2.1: {'available' if E_OLD is not None else 'NOT available'}", flush=True)
    for name, fn in GROUPS:
        if ONLY and not any(word in name for word in ONLY):
            continue
        try:
            fn()
        except Exception as exc:  # a crashed check is a failed check
            import traceback
            traceback.print_exc()
            report(name, False, f"crashed: {type(exc).__name__}: {exc}")
    failed = [g for g, ok in _results if not ok]
    print(f"\n{'ALL CHECKS PASSED' if not failed else 'FAILED: ' + ', '.join(sorted(set(failed)))} "
          f"({len(_results)} results, {time.perf_counter() - t0:.0f} s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
