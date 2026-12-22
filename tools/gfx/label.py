# Draw English replacements for small text-label TIMs, from src/gfx/labels.json.
#   python3 -I tools/gfx/label.py [build/tim] [build/gfx] [name.png ...]   (build.py runs it)
# labels.json: {"<tim png name>": {"text": "Easy", "style": "pink"}}. Each output PNG has the original's size and
# goes to build/gfx/<same name>, which build.py maps back onto the TIM's palette. Fix a label here or in labels.json,
# not in the PNG: every build draws them again from the disc.
# Styles:
#   pink: parchment background, pale pink letters with a pink glow (difficulty, mono/stereo); the original's
#         right-hand columns (a pink selection bar on some labels) are kept. Optional "pt" (the height - 7), "bg".
#   overlay: keep the original image, clear the box "clear": [x, y, w, h] to transparent, then draw each of
#            "texts": [[centre x, top y, "text"], ...] (small captions on bigger pictures). Optional "pt" (9),
#            "ink" (#081010) and "edge" (#B4AC9C, a 1.5px outline under the ink), "font" (Liberation-Sans-Bold),
#            "bg" (paint the box this colour instead of clearing it), "strokew" (the outline's width, 1.5) and
#            "blur" (a sigma: blur the result, for a glow layer drawn behind another label).
#            {"style": "overlay", "clear": [...], "texts": [...]} replaces "text".
import json
import os
import subprocess
import sys

FONT = "src/font/comfortaa-bold.otf"
# labels.json names a font; every one is in src/font/ (the CJK one holds only the characters the labels use)
FONTS = {"Liberation-Sans": "src/font/liberation-sans.ttf", "Liberation-Sans-Bold": "src/font/liberation-sans-bold.ttf",
         "Noto-Sans-CJK-JP-Regular": "src/font/noto-sans-cjk-subset.otf"}
STYLES = {
    "pink": {"bg": "#E6D5C5", "glow": "#F6629C", "fill": "#FFDEFF", "keep_right": 3},
}


def size(path):
    out = subprocess.run(["magick", "identify", "-format", "%w %h", path], check=True, capture_output=True, text=True)
    return map(int, out.stdout.split())


def draw(src, dst, text, style, pt=None, bg=None):
    s = STYLES[style] | ({"bg": bg} if bg else {})
    w, h = size(src)
    inner = w - s["keep_right"]
    font = FONT
    pt = pt or h - 7
    text_args = ["-font", font, "-pointsize", str(pt), "-gravity", "center", "-kerning", "0"]
    subprocess.run([
        "magick", "-size", f"{inner}x{h}", f"xc:{s['bg']}",
        "(", "-size", f"{inner}x{h}", "xc:none", *text_args, "-fill", s["glow"], "-stroke", s["glow"],
        "-strokewidth", "2", "-annotate", "+0+0", text, "-blur", "0x0.8", ")", "-composite",
        *text_args, "-stroke", "none", "-fill", s["fill"], "-annotate", "+0+0", text,
        "+gravity", "(", src, "-crop", f"{s['keep_right']}x{h}+{inner}+0", "+repage", ")", "+append",
        "PNG32:" + dst], check=True)


def overlay(src, dst, spec):
    x, y, w, h = spec["clear"]
    font = FONTS[spec.get("font", "Liberation-Sans-Bold")]
    if "bg" in spec:   # an opaque picture: paint the box over instead of clearing it
        cmd = ["magick", src, "-fill", spec["bg"], "-draw", f"rectangle {x},{y} {x + w - 1},{y + h - 1}"]
    else:
        cmd = ["magick", src, "-region", f"{w}x{h}+{x}+{y}", "-alpha", "set", "-channel", "A", "-evaluate", "set",
               "0", "+channel", "+region"]
    cmd += ["-font", font, "-pointsize", str(spec.get("pt", 9))]
    for cx, top, text in spec["texts"]:
        tw = int(subprocess.run(["magick", "-font", font, "-pointsize", str(spec.get("pt", 9)),
                                 f"label:{text}", "-format", "%w", "info:"], check=True, capture_output=True,
                                text=True).stdout)
        ink, edge = spec.get("ink", "#081010"), spec.get("edge", "#B4AC9C")
        cmd += ["-stroke", edge, "-strokewidth", str(spec.get("strokew", 1.5)), "-fill", edge,
                "-annotate", f"+{cx - tw // 2}+{top + spec.get('pt', 9) - 2}", text,
                "-stroke", "none", "-fill", ink, "-annotate", f"+{cx - tw // 2}+{top + spec.get('pt', 9) - 2}", text]
    if "blur" in spec:
        cmd += ["-channel", "RGBA", "-blur", f"0x{spec['blur']}"]
    subprocess.run(cmd + ["PNG32:" + dst], check=True)


def main():
    tim = sys.argv[1] if len(sys.argv) > 1 else "build/tim"
    out = sys.argv[2] if len(sys.argv) > 2 else "build/gfx"
    labels = json.load(open("src/gfx/labels.json", encoding="utf-8"))
    os.makedirs(out, exist_ok=True)
    only = sys.argv[3:]  # optional: just these PNG names
    for name, spec in labels.items():
        if only and name not in only:
            continue
        if spec["style"] == "overlay":
            overlay(os.path.join(tim, name), os.path.join(out, name), spec)
        else:
            draw(os.path.join(tim, name), os.path.join(out, name), spec["text"], spec["style"], spec.get("pt"), spec.get("bg"))
        print(name, spec.get("text") or [t[2] for t in spec["texts"]])


if __name__ == "__main__":
    main()
