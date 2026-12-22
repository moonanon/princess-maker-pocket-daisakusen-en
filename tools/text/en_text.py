# English -> the game's text bytes.
# The executable holds an ASCII-ordered glyph table (0x1628E8: full-width space, !, ", # ...) and a half-width
# katakana one after it, so single-byte ASCII is drawn with the full-width glyphs: one byte, one 16px column.
# The font patch (src/patches/vwf.s) draws those letters at their own widths and wraps whole words at the box's edge, so
# a long line goes in as plain text; tutorial boxes are only measured here, against the rows the box shows.
import json

TUTORIAL = range(0xBCC, 0x1684)  # the Rules boxes: every string the pointer table at 8008470C-800847C0 names
BOX_PX = 133        # a tutorial row, in pixels (on screen 133 fits and 141 wraps)
BOX_ROWS = 5
FONT_META = "src/font/en-vwf.json"
WIDE = {"　": " ", "’": "'", "”": '"'}


def rows(text):
    """The rows the font patch breaks `text` into in a tutorial box."""
    widths = json.load(open(FONT_META, encoding="utf-8"))["widths"]

    def px(s):
        return sum(widths.get(c, 8) for c in s)
    out = [""]
    for word in text.split():
        joined = f"{out[-1]} {word}".strip()
        if px(joined) <= BOX_PX or not out[-1]:
            out[-1] = joined
        else:
            out.append(word)
    return out


WARNINGS = []


def encode(text, jp="", off=0):
    if any(ord(c) > 0x7F and c not in WIDE for c in text):
        return text.encode("cp932")       # a grid that keeps Japanese cells (name entry): byte layout as is
    text ="".join(WIDE.get(c, c) for c in text)
    if off in TUTORIAL:
        n = len(rows(text))
        if n > BOX_ROWS:
            WARNINGS.append(f"{n} rows, the box shows {BOX_ROWS}: {rows(text)}")
    else:
        for line in text.split("\n"):
            if len(line) > max(len(l) for l in jp.split("\n")):
                WARNINGS.append(f"wider than the Japanese ({len(line)} columns): {line!r}")
    try:
        return text.encode("ascii")
    except UnicodeEncodeError as err:
        raise ValueError(f"not ASCII: {text[err.start:err.end]!r}") from None
