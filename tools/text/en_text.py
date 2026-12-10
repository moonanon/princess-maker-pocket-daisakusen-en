# English -> the game's text bytes.
# The executable holds an ASCII-ordered glyph table (0x1628E8: full-width space, !, ", # ...) and a half-width
# katakana one after it, so single-byte ASCII is drawn with the full-width glyphs: one byte, one 16px column.
# Text boxes are 13 columns that wrap on their own; the Japanese fills 12 and spends the 13th on a full-width space.
# A Japanese string of that shape is word-wrapped the same way, and may not use more lines than the Japanese did.
import math

COLS = 12
WIDE = {"　": " ", "’": "'", "”": '"'}


def is_box(jp):
    return len(jp) > COLS + 1 and len(jp.split("　")[0]) == COLS


def wrap(text):
    lines, cur = [], ""
    for word in text.split():
        cand = f"{cur} {word}" if cur else word
        if len(cand) <= COLS:
            cur = cand
            continue
        if len(word) > COLS:
            raise ValueError(f"word longer than a line: {word!r}")
        lines.append(cur)
        cur = word
    lines.append(cur)
    return lines


WARNINGS = []


def encode(text, jp=""):
    if any(ord(c) > 0x7F and c not in WIDE for c in text):
        return text.encode("cp932")       # a grid that keeps Japanese cells (name entry): byte layout as is
    text ="".join(WIDE.get(c, c) for c in text)
    if is_box(jp) and "\n" not in text:
        lines = wrap(text)
        jp_lines = math.ceil(len(jp) / (COLS + 1))
        if len(lines) > jp_lines:
            WARNINGS.append(f"{len(lines)} lines, the box has {jp_lines}: {lines}")
        text = "".join(l.ljust(COLS + 1) for l in lines[:-1]) + lines[-1]
    else:
        for line in text.split("\n"):
            if len(line) > max(len(l) for l in jp.split("\n")):
                WARNINGS.append(f"wider than the Japanese ({len(line)} columns): {line!r}")
    try:
        return text.encode("ascii")
    except UnicodeEncodeError as err:
        raise ValueError(f"not ASCII: {text[err.start:err.end]!r}") from None
