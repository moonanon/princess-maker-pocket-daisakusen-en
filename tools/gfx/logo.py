# The English title logo: "Princess Maker: Pocket Operation" over the original's leaf wreath.
#   python3 tools/gfx/logo.py [build/tim] [build/gfx]   (build.py runs it)
# The Japanese letters are painted out (filled from the wreath around them), then the English is drawn in the
# original's colours: a small red title with a gold edge on top, the big name in bevelled blue with a navy edge.
# build.py maps the PNG back onto the TIM's 256-colour palette.
import os

import numpy as np
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

NAME = "H00_01cf9d8_8.png"   # the logo on its own, 280x71
BACKDROPS = ["H00_01d49d8_8.png", "H00_025d814_8.png"]   # the title screen, logo painted in at 274x69 (24, 49)
AT, SIZE = (24, 49), (274, 69)
SUB, MAIN = "PRINCESS MAKER", "Pocket Operation"


def font(pt):
    return ImageFont.truetype("src/font/comfortaa-bold.otf", pt)


def paint_out(im):
    """Blue letters (and the small red title's band) -> the colours around them, growing inwards."""
    w, h = im.size
    px = im.load()
    hole = set()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and ((b > r + 40 and b > 110) or (max(r, g, b) < 110 and b >= g and b >= r)):
                hole.add((x, y))   # blue letters and their navy edges and shadow
            elif y < 19 and 80 <= x < 200 and a:
                px[x, y] = (0, 0, 0, 0)   # above the wreath: nothing but the small title
    hole |= {(x + dx, y + dy) for x, y in hole for dx in (-1, 0, 1) for dy in (-1, 0, 1)
             if 0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy][3]}   # and their soft edge
    while hole:
        done = {}
        for x, y in hole:
            n = [px[x + dx, y + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                 if 0 <= x + dx < w and 0 <= y + dy < h and (x + dx, y + dy) not in hole]
            if n:
                done[(x, y)] = tuple(sum(c[i] for c in n) // len(n) for i in range(4))
        if not done:
            break
        for p, c in done.items():
            px[p] = c
            hole.discard(p)
    return im


def text_layer(size, xy, text, f, fill_top, fill_bottom, edge, edge_w, shadow=None):
    w, h = size
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).text(xy, text, font=f, fill=255)
    out = Image.new("RGBA", size)
    if shadow:
        sh = Image.new("L", size)
        ImageDraw.Draw(sh).text((xy[0] + 2, xy[1] + 2), text, font=f, fill=255, stroke_width=edge_w,
                                stroke_fill=255)
        out.paste(Image.new("RGBA", size, shadow), (0, 0), sh)
    ring = Image.new("L", size)
    ImageDraw.Draw(ring).text(xy, text, font=f, fill=255, stroke_width=edge_w, stroke_fill=255)
    out.paste(Image.new("RGBA", size, edge), (0, 0), ring)
    grad = Image.new("RGBA", size)
    top, bottom = mask.getbbox()[1], mask.getbbox()[3]
    gd = ImageDraw.Draw(grad)
    for y in range(h):
        t = min(1, max(0, (y - top) / max(1, bottom - top)))
        gd.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(fill_top, fill_bottom)) + (255,))
    out.paste(grad, (0, 0), mask)
    below = Image.new("L", size)      # each letter's top edge (no ink above it) gets a light rim: the bevel
    below.paste(mask, (0, 1))
    rim = Image.composite(Image.new("L", size, 0), mask, below)
    out.paste(Image.new("RGBA", size, (220, 248, 255, 255)), (0, 0), rim)
    return out


def main():
    tim = sys.argv[1] if len(sys.argv) > 1 else "build/tim"
    out = sys.argv[2] if len(sys.argv) > 2 else "build/gfx"
    im = paint_out(Image.open(os.path.join(tim, NAME)).convert("RGBA"))
    w, h = im.size
    small, big = font(11), font(25)
    sw = small.getbbox(SUB)[2]
    im.alpha_composite(text_layer(im.size, ((w - sw) // 2, 2), SUB, small, (240, 60, 40), (190, 20, 20),
                                  (250, 220, 80, 255), 1))
    bw = big.getbbox(MAIN)[2]
    im.alpha_composite(text_layer(im.size, ((w - bw) // 2, 24), MAIN, big, (150, 230, 255), (30, 100, 230),
                                  (16, 32, 96, 255), 2, shadow=(8, 16, 48, 255)))
    im.save(os.path.join(out, NAME))
    print(NAME, im.size)
    old = Image.open(os.path.join(tim, NAME)).convert("RGBA").resize(SIZE, Image.BILINEAR)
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
