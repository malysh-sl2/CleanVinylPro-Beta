"""
people_map_reference.py - reference code for the agent of Retouch Studio (see RETOUCH_PEOPLE_SPLIT.md).

Опорний код для агента Retouch Studio: кроки НАВКОЛО моделей, коли фото ділять на людей -
хто власник кожного пікселя, рівна межа між двома людьми, точний край, виправлення одним
клацанням. Потрібні лише numpy та OpenCV (без opencv-contrib, без PyTorch).

What was tested, and how:
  - `python people_map_reference.py` runs the checks at the bottom on DRAWN pictures (no photo, no model);
  - `refine_edge` was also measured on one photo of the owner, 3840 x 5760 px (numbers in the text);
  - nothing here was run together with SAM 3, Sapiens2 or a pose model: the agent of this file has
    no GPU and cannot download weights. Treat it as a tested starting point, not as a finished stage.
"""
import cv2
import numpy as np


def guided(guide, src, r, eps=1e-4):
    """Guided filter (He et al.) with a grey guide. `guide`, `src`: float32 in 0..1, same size."""
    k = (2 * r + 1, 2 * r + 1)

    def box(a):
        return cv2.boxFilter(a, cv2.CV_32F, k, borderType=cv2.BORDER_REFLECT)

    mean_i, mean_p = box(guide), box(src)
    a = (box(guide * src) - mean_i * mean_p) / (box(guide * guide) - mean_i * mean_i + eps)
    b = mean_p - a * mean_i
    return box(a) * guide + box(b)


def to_photo(logits, width, height):
    """The model's small mask brought to the photo in the RIGHT order: enlarge the logits, cut last.

    logits: float [h, w] as the model gives them (before any threshold). Returns values 0..1 [height, width].
    Cutting first (a binary mask at the model's size, then enlarged) leaves steps of a quarter of a cell.
    """
    big = cv2.resize(np.asarray(logits, np.float32), (width, height), interpolation=cv2.INTER_LINEAR)
    return 1.0 / (1.0 + np.exp(-np.clip(big, -60, 60)))


def refine_edge(prob, grey, r=10, eps=1e-4):
    """Pull the 0.5 line of a mask to the edges of the photo.

    prob: the mask as values 0..1 ALREADY at the size of the photo (logits resized, then sigmoid);
    grey: the photo in grey, float32 0..1; r: about half a cell of the model's own mask grid, in photo pixels.
    Use it when the model's answer is steep or binary; a smooth, well calibrated answer needs none.
    """
    return np.clip(guided(grey, prob.astype(np.float32), r, eps), 0.0, 1.0)


def owners(probs, floor=0.5):
    """One owner per pixel. probs [N, H, W], values 0..1 at the size of the photo.

    Returns int32 [H, W]: 0 = nobody, i + 1 = person i. Compare the VALUES of the people, not their
    binary masks: where two masks overlap, the larger value wins.
    """
    probs = np.asarray(probs, np.float32)
    return np.where(probs.max(axis=0) > floor, probs.argmax(axis=0) + 1, 0).astype(np.int32)


def smooth_owners(label, sigma=3.0):
    """Straighten the border BETWEEN people and drop crumbs. The outline of all people together stays."""
    n = int(label.max())
    if n < 2:
        return label.copy()
    soft = np.stack([cv2.GaussianBlur((label == i + 1).astype(np.float32), (0, 0), sigma) for i in range(n)])
    out = soft.argmax(axis=0).astype(np.int32) + 1
    out[label == 0] = 0
    return out


def extend_owners(label):
    """Every pixel of the photo gets its NEAREST person - so that hair outside a coarse mask finds an owner."""
    if int(label.max()) == 0:
        return label.copy()
    _, near = cv2.distanceTransformWithLabels((label == 0).astype(np.uint8), cv2.DIST_L2, 5,
                                              labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros(int(near.max()) + 1, np.int32)
    lut[near[label > 0]] = label[label > 0]
    return lut[near]


def alphas(label, matte, feather=2.0):
    """The matte of all people, shared out: float32 [N, H, W]. The alphas of the people sum to the matte."""
    n = int(label.max())
    full = extend_owners(label)
    soft = np.stack([cv2.GaussianBlur((full == i + 1).astype(np.float32), (0, 0), max(feather, 0.1))
                     for i in range(n)])
    return soft * np.asarray(matte, np.float32)[None]      # the shares sum to 1: every pixel has an owner


def pieces_from_parts(parts):
    """Cut the body-part map into pieces: every connected region of one class is a piece.

    parts: int [H, W], the class of the body part per pixel, 0 = none (e.g. the 29 classes of Sapiens2).
    Returns (pieces int32 [H, W] with 0 = none, {piece id: class}).
    """
    pieces = np.zeros(parts.shape, np.int32)
    kinds = {}
    for c in np.unique(parts):
        if c == 0:
            continue
        n, lab = cv2.connectedComponents((parts == c).astype(np.uint8), connectivity=8)
        for i in range(1, n):
            pid = len(kinds) + 1
            pieces[lab == i] = pid
            kinds[pid] = int(c)
    return pieces, kinds


def assign_pieces(label, pieces, kinds, joints, reach=6, limb_classes=(), min_share=0.7):
    """A hand cannot be half one person's and half another's: give each piece WHOLE to one person.

    joints: one list per person of (x, y, classes) - a joint of the skeleton and the part classes it can
            lie in (a wrist: hand and forearm; an elbow: forearm and upper arm; ...);
    reach:  a joint claims the pieces of its classes within this many pixels of it;
    limb_classes: classes that are ONE limb of ONE person (hands, forearms, feet, ...). Only such a piece
            may follow the majority when no joint claims it. Never put clothes, hair or the torso here:
            the clothes of two people touching are one piece.
    Returns (new label, unsure): `unsure` lists the pieces claimed by two people. They are left as they
    were - ask the model again there (points on each person's joints) or let the user click.
    """
    out = label.copy()
    h, w = label.shape
    yy, xx = np.mgrid[-reach:reach + 1, -reach:reach + 1]
    disc = (xx * xx + yy * yy) <= reach * reach
    claims = {}
    for person, person_joints in enumerate(joints, start=1):
        for x, y, classes in person_joints:
            xi, yi = int(round(x)), int(round(y))
            if not (reach <= xi < w - reach and reach <= yi < h - reach):
                continue
            near = pieces[yi - reach:yi + reach + 1, xi - reach:xi + reach + 1][disc]
            for pid in np.unique(near):
                if pid and kinds[int(pid)] in classes:
                    claims.setdefault(int(pid), set()).add(person)
    unsure = []
    for pid, kind in kinds.items():
        who = claims.get(pid, set())
        if len(who) > 1:
            unsure.append(pid)
            continue
        inside = pieces == pid
        if len(who) == 1:
            out[inside] = next(iter(who))
        elif kind in limb_classes:
            held = label[inside]
            held = held[held > 0]
            if held.size:
                counts = np.bincount(held)
                if counts.max() >= min_share * held.size:
                    out[inside] = int(counts.argmax())
    return out, unsure


def reassign(label, pieces, x, y, person):
    """One click of the user: the piece under the click goes to `person`. Returns False where there is no piece."""
    pid = int(pieces[int(y), int(x)])
    if pid == 0:
        return False
    label[pieces == pid] = person
    return True


# ------------------------------------------------------------------------------------------------ checks
def _self_test():
    TORSO, HAND, FOREARM, CLOTHES = 22, 15, 16, 23
    h, w = 300, 400
    rng = np.random.default_rng(0)

    # two drawn people: A stands at the left, B at the right; B's forearm and hand lie on A's body
    truth = np.zeros((h, w), np.int32)
    parts = np.zeros((h, w), np.int32)
    cv2.rectangle(truth, (60, 40), (180, 260), 1, -1)
    cv2.rectangle(parts, (60, 40), (180, 260), TORSO, -1)
    cv2.rectangle(truth, (200, 60), (290, 260), 2, -1)
    cv2.rectangle(parts, (200, 60), (290, 260), CLOTHES, -1)
    cv2.rectangle(truth, (150, 142), (199, 158), 2, -1)          # B's forearm
    cv2.rectangle(parts, (150, 142), (199, 158), FOREARM, -1)
    cv2.circle(truth, (136, 150), 14, 2, -1)                     # B's hand on A's body
    cv2.circle(parts, (136, 150), 14, HAND, -1)
    cv2.circle(truth, (100, 220), 12, 1, -1)                     # a hand of A ...
    cv2.circle(parts, (100, 220), 12, HAND, -1)
    cv2.circle(truth, (120, 228), 12, 2, -1)                     # ... under a second hand of B: one piece, two owners
    cv2.circle(parts, (120, 228), 12, HAND, -1)
    truth[20:37, 150:210], truth[20:37, 210:231] = 1, 2          # the clothes of A and of B touch: one piece,
    parts[20:37, 150:231] = CLOTHES                              # two owners, no joint in it

    # 1. owners(): one owner per pixel, the larger value wins, weak values are nobody
    pa = cv2.GaussianBlur((truth == 1).astype(np.float32), (0, 0), 2.0)
    pb = cv2.GaussianBlur((truth == 2).astype(np.float32), (0, 0), 2.0)
    pa[100:120, 185:215] = 0.8                                   # the two masks overlap here
    pb[100:120, 185:215] = 0.9
    lab = owners([pa, pb])
    assert set(np.unique(lab)) == {0, 1, 2}
    assert (lab[100:120, 185:215] == 2).all(), "where two masks overlap the larger value must win"
    assert lab[5, 5] == 0 and lab[150, 100] == 1 and lab[200, 250] == 2

    # 2. smooth_owners(): a ragged border gets shorter, a crumb goes, the outline of both people stays
    ragged = truth.copy()
    for y in range(60, 260, 4):                                  # teeth along the border of A and B
        ragged[y:y + 2, 181:187] = 1
        ragged[y + 2:y + 4, 194:200] = 2
    ragged[61:260, 181:200][ragged[61:260, 181:200] == 0] = 1
    ragged[100:104, 240:244] = 1                                 # a crumb of A inside B

    def border(l):
        return int(((l[:, 1:] != l[:, :-1]) & (l[:, 1:] > 0) & (l[:, :-1] > 0)).sum()
                   + ((l[1:] != l[:-1]) & (l[1:] > 0) & (l[:-1] > 0)).sum())

    smooth = smooth_owners(ragged, 3.0)
    assert ((smooth > 0) == (ragged > 0)).all(), "the outline of all people together must not move"
    assert (smooth[100:104, 240:244] == 2).all(), "the crumb must go to the person around it"
    assert border(smooth) < 0.75 * border(ragged), (border(smooth), border(ragged))

    # 3. assign_pieces(): what a model typically answers - B's hand and half of the forearm given to A
    model = truth.copy()
    model[(parts == HAND) & (truth == 2)] = 1
    model[142:159, 150:178] = 1
    pieces, kinds = pieces_from_parts(parts)
    joints = [
        [(70, 50, (TORSO,)), (170, 50, (TORSO,)), (100, 232, (HAND, FOREARM))],                    # A
        [(210, 70, (CLOTHES,)), (198, 150, (FOREARM,)), (150, 150, (HAND, FOREARM)),
         (120, 240, (HAND, FOREARM))],                                                            # B
    ]
    fixed, unsure = assign_pieces(model, pieces, kinds, joints, reach=6, limb_classes=(HAND, FOREARM))
    hand_b = (parts == HAND) & (truth == 2) & (pieces == pieces[150, 136])
    assert (fixed[hand_b] == 2).all(), "the hand on the other body must follow its wrist"
    assert (fixed[parts == FOREARM] == 2).all(), "the forearm must follow its elbow and wrist"
    assert (fixed[parts == TORSO] == 1).all() and (fixed[100:200, 220:280] == 2).all()
    assert (fixed[20:37, 150:210] == 1).all() and (fixed[20:37, 210:231] == 2).all(), \
        "clothes of two people that touch are one piece: they must never follow the majority"
    two = int(pieces[220, 100])
    assert unsure == [two], "a piece with the joints of two people must be reported, not guessed"
    assert (fixed[pieces == two] == model[pieces == two]).all(), "... and left as it was"
    wrong_before = int((model != truth)[pieces != two].sum())
    wrong_after = int((fixed != truth)[pieces != two].sum())
    assert wrong_before > 800 and wrong_after == 0, (wrong_before, wrong_after)

    # 4. reassign(): one click moves a whole piece; a click beside any piece changes nothing
    clicked = fixed.copy()
    assert reassign(clicked, pieces, 120, 232, 2) and (clicked[pieces == two] == 2).all()
    assert not reassign(clicked, pieces, 5, 5, 2)

    # 5. alphas(): the people share the matte; a wisp of hair outside the coarse mask goes to the nearest
    matte = cv2.GaussianBlur((truth > 0).astype(np.float32), (0, 0), 1.5)
    matte[30:38, 296:300] = 0.4                                  # a wisp beside B, outside every mask
    al = alphas(truth, matte, feather=2.0)
    assert al.shape == (2, h, w) and float(al.min()) >= 0.0 and float(al.max()) <= 1.0001
    assert float(np.abs(al.sum(axis=0) - matte).max()) < 1e-5, "the alphas must sum to the matte"
    assert float(al[1, 34, 298]) > 0.39 and float(al[0, 34, 298]) < 0.01, "the wisp belongs to B"
    assert float(al[0, 150, 100]) > 0.99 and float(al[1, 200, 250]) > 0.99
    assert 0.2 < float(al[1, 136, 136]) < 0.8, "the border between two people must be soft, not a step"

    # 6. refine_edge(): a mask whose edge sits 4 px off the edge in the photo is pulled onto it
    grey = np.full((120, 200), 0.85, np.float32)
    grey[:, 100:] = 0.15
    grey += rng.normal(0, 0.01, grey.shape).astype(np.float32)
    off = np.zeros((120, 200), np.float32)
    off[:, 104:] = 1.0
    off = cv2.GaussianBlur(off, (0, 0), 2.0)
    pulled = refine_edge(off, grey, r=10)
    before = float(np.abs((off[10:110] > 0.5).argmax(axis=1) - 100).mean())
    after = float(np.abs((pulled[10:110] > 0.5).argmax(axis=1) - 100).mean())
    assert before == 4.0 and after <= 1.0, (before, after)
    if hasattr(cv2, "ximgproc"):                                 # equal to OpenCV's own filter where it exists
        ref = cv2.ximgproc.guidedFilter(grey, off, 10, 1e-4)
        assert float(np.abs(ref - guided(grey, off, 10, 1e-4)).max()) < 1e-3

    # 7. to_photo(): enlarging the logits and cutting last is finer than cutting first
    H, W, n = 1800, 1200, 60                                     # one cell of the model = 20 x 30 px
    shape = np.zeros((H, W), np.uint8)
    cv2.ellipse(shape, (600, 900), (380, 640), 12, 0, 360, 1, -1)
    cover = np.clip(cv2.resize(shape.astype(np.float32), (n, n), interpolation=cv2.INTER_AREA), 1e-4, 1 - 1e-4)
    logits = np.log(cover / (1 - cover))

    def edge_error(mask):
        def rim(m):
            m = m.astype(np.uint8)
            return (m - cv2.erode(m, np.ones((3, 3), np.uint8))) > 0
        far = cv2.distanceTransform((~rim(shape)).astype(np.uint8), cv2.DIST_L2, 5)
        return float(far[rim(mask)].mean())

    last = edge_error(to_photo(logits, W, H) > 0.5)
    first = edge_error(cv2.resize((logits > 0).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST) > 0)
    assert last < 1.5 and first > 2.5 * last, (last, first)

    print("people_map_reference: 7 groups of checks pass "
          f"(pieces: {wrong_before} wrong pixels -> {wrong_after}; edge: {before:.1f} px off -> {after:.1f} px; "
          f"cut last {last:.1f} px, cut first {first:.1f} px)")


if __name__ == "__main__":
    _self_test()
