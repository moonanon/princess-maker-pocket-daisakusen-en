"""The English title logo: "Princess Maker: Pocket Operation" on the original's leaf wreath.
    python3 tools/gfx/logo.py [build/tim] [build/gfx]   (build.py runs it)
Only the Japanese strokes are masked and filled (OpenCV); the wreath's leaves and shading stay the disc's own. build.py
maps the PNG back onto the TIM's 256-colour palette."""

import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lettering import S, down, ell, grow, lay, letters, shift

NAME = "H00_01cf9d8_8.png"  # the logo on its own, 280x71
BACKDROPS = ["H00_01d49d8_8.png", "H00_025d814_8.png"]  # the title screen, logo painted in at 274x69 (24, 49)
AT, SIZE = (24, 49), (274, 69)
CURLS = (41, 12, 7), (45, 19.5, 6.5), (50, 27, 6.5), (59, 31, 6), (69, 32, 6.5), (78, 30, 7)
MAIN, SUB = (24, 16, 256, 61), (82, 1, 198, 17)  # where the two lines go


def clear(a):
    r, g, b = (a[..., i].astype(int) for i in range(3))
    al = a[..., 3] > 0
    y, x = np.mgrid[: a.shape[0], : a.shape[1]]
    blue = grow((b > r + 25) & (b > g - 10) & (b > 70) & al, 3)
    red = al & (y < 20) & (x >= 80) & (x < 200) & ~((y >= 17) & (g > r - 60) & (r < 235) & (g > 90))
    m = (blue | red) & al
    A = (
        cv2.inpaint(
            (al * 255).astype(np.uint8),
            (m | (al & (y < 20) & (x >= 80) & (x < 200))).astype(np.uint8) * 255,
            4,
            cv2.INPAINT_NS,
        )
        > 140
    )
    rgb = cv2.inpaint(a[..., :3].copy(), (m | ~al).astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)
    # the silhouette the letters hid: round off, drop specks, and give it the wreath's golden rim, lit from the top left
    soft = cv2.GaussianBlur(A.astype(np.float32), (0, 0), 2.2) > 0.5
    near = grow(m, 5) | (np.add.outer(np.arange(a.shape[0]) * 0, np.arange(a.shape[1])) >= 45) & (
        np.arange(a.shape[0])[:, None] < 16
    ) & grow(m, 15)
    y, x = np.mgrid[: a.shape[0], : a.shape[1]]  # beside the first letter the leaves end in curls, as elsewhere
    curls = np.any([np.hypot(x - cx, y - cy) < r for cx, cy, r in CURLS], 0)
    soft = np.where((x >= 42) & (x < 84) & (y < 34), curls | (y >= 33), soft)
    A = np.where(near, soft, al)
    n, lab, st, _ = cv2.connectedComponentsWithStats(A.astype(np.uint8))
    A = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 150])
    new = near & A
    rgb = cv2.inpaint(rgb, (m | ~al).astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA).astype(float)
    d = cv2.distanceTransform(np.pad(A, 1).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1]
    gy, gx = np.gradient(cv2.GaussianBlur(A.astype(np.float32), (0, 0), 1.5))
    side = (gx + gy) / np.maximum(np.hypot(gx, gy), 1e-3) / 1.414  # 1 on the lit side
    gold = np.array((215, 170, 75)) + side[..., None] * np.array((35, 55, 50))
    k = (np.clip(3.2 - d, 0, 1) * new * (rgb.sum(-1) < 560))[..., None]
    rgb = rgb * (1 - k) + gold * k
    rgb = rgb.clip(0, 255).astype(np.uint8)
    return np.dstack([rgb, (A * 255).astype(np.uint8)]), m


def big(base, box, sub):
    h, w = base.shape[:2]
    o = base.astype(float)
    m = letters((w, h), "Pocket Operation", box, 1000, 0.25, 2)
    fat = cv2.dilate(m, ell(int(2.6 * S) | 1))
    yy = (np.arange(h)[:, None] - box[1]) / (box[3] - box[1])
    sh = cv2.GaussianBlur(np.maximum(shift(fat, 1, 1), shift(fat, 2.5, 2.5)), (0, 0), 0.5 * S)
    o = lay(o, down(sh) / 255 * 0.92, (20, 18, 24))
    o = lay(o, down(fat) / 255, np.dstack([np.full((h, w), v, float) for v in (10, 70, 190)]) + 0)
    mid = cv2.dilate(m, ell(int(0.9 * S) | 1))
    o = lay(o, down(mid) / 255, (30, 150, 255))
    ramp = np.clip(yy, 0, 1)[..., None] * np.array((22, 140, 205)) + (1 - np.clip(yy, 0, 1)[..., None]) * np.array(
        (95, 228, 245)
    )
    ramp = np.broadcast_to(ramp, (h, w, 3))
    core = cv2.erode(m, ell(int(0.8 * S) | 1))
    o = lay(o, down(core) / 255, ramp)
    lit = np.clip(core.astype(int) - shift(core, 0.9, 0.9), 0, 255)
    o = lay(o, down(cv2.GaussianBlur(lit.astype(np.uint8), (0, 0), 0.2 * S)) / 255 * 0.8, (205, 250, 255))
    s = letters((w, h), "Princess Maker", sub, 900, 0.5, 1)
    rim = cv2.dilate(s, ell(int(3.4 * S) | 1))
    o = lay(o, down(cv2.GaussianBlur(shift(rim, 1, 1), (0, 0), 0.4 * S)) / 255 * 0.8, (60, 30, 10))
    o = lay(
        o,
        down(rim) / 255,
        np.broadcast_to(
            np.array((255, 240, 140))
            + np.clip((np.arange(h)[:, None, None] - sub[1]) / 14, 0, 1) * np.array((-35, -65, -80)),
            (h, w, 3),
        ),
    )
    o = lay(
        o,
        down(s) / 255,
        np.broadcast_to(
            np.array((225, 50, 20))
            + np.clip((np.arange(h)[:, None, None] - sub[1]) / 14, 0, 1) * np.array((-55, -35, -10)),
            (h, w, 3),
        ),
    )
    o[..., 3] = np.where(o[..., 3] > 120, 255, 0)
    return o.clip(0, 255).astype(np.uint8)


def english(jp):
    """The English logo from the Japanese one (an RGBA picture)."""
    return Image.fromarray(big(clear(np.array(jp.convert("RGBA")))[0], MAIN, SUB))


def main():
    tim = sys.argv[1] if len(sys.argv) > 1 else "build/tim"
    out = sys.argv[2] if len(sys.argv) > 2 else "build/gfx"
    jp = Image.open(os.path.join(tim, NAME)).convert("RGBA")
    im = english(jp)
    im.save(os.path.join(out, NAME))
    print(NAME, im.size)
    old = jp.resize(SIZE, Image.BILINEAR)
    new = im.resize(SIZE, Image.LANCZOS)
    for name in BACKDROPS:
        bd = Image.open(os.path.join(tim, name)).convert("RGBA")
        hole = Image.new("L", bd.size)
        hole.paste(old.getchannel("A").point(lambda v: 255 if v else 0), AT)
        bd = fill(bd, np.asarray(hole.filter(ImageFilter.MaxFilter(7))) > 0)
        bd.alpha_composite(new, AT)
        bd.save(os.path.join(out, name))
        print(name, bd.size)


def fill(im, hole):
    """Diffuse the pixels around `hole` (a bool mask) into it: the sky behind the old logo is smooth fog."""
    a = np.asarray(im).astype(float)
    known = ~hole
    a[hole] = 0
    for _ in range(400):
        acc = np.zeros_like(a)
        cnt = np.zeros(a.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            acc += np.roll(a, (dy, dx), (0, 1)) * np.roll(known, (dy, dx), (0, 1))[..., None]
            cnt += np.roll(known, (dy, dx), (0, 1))
        new = hole & (cnt > 0)
        a[new] = acc[new] / cnt[new][:, None]
        if new.all() or not (hole & ~known).any():
            break
        known = known | new
        hole = hole  # pixels once filled keep updating with their neighbours (smoother)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


if __name__ == "__main__":
    main()
