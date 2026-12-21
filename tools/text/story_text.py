# English story scripts (src/text/story/h00_NNN.txt) -> bytes for their H00.PAC entries.
# English lines are written for the VWF (src/patches/vwf.s): 81 40, then one byte per letter, word wrapped with
# '|'. '%0'..'%9' (names the game prints) stay as is. ';' comment lines are dropped to make room.
import json
import os
import re

STORY_EN = "src/text/story"


PUNCT = str.maketrans({"\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
                       "\u2026": "...", "\u00a0": " "})
WIDE = os.environ.get("PD_WIDE") == "1"  # the old full-width English (no VWF)
LINE_PX = 240        # narration box ($WIND(1)): the VWF wraps past x 0x74 from start -0x80
BUBBLE = None        # speech bubbles ($WIND(0)/(3)): sized from the line's length, see bubble_px()
NAME_PX = 40         # %0-%9: a name the game prints (the default names are ASCII, Flutter is 36 px)
_widths = None


def widths():
    global _widths
    if _widths is None:
        meta = json.load(open("src/font/en-vwf.json", encoding="utf-8"))
        _widths = {chr(c): meta["widths"].get(chr(c), 8) for c in range(0x20, 0x7F)}
    return _widths


def px(word):
    w, i = 0, 0
    while i < len(word):
        if word[i] == "%" and word[i + 1:i + 2].isdigit():
            w, i = w + NAME_PX, i + 2
        else:
            w, i = w + widths().get(word[i], 8), i + 1
    return w


def wrap(line, limit=LINE_PX):
    """Word wrap to limit with '|' (the VWF's line break); an existing '|' is kept."""
    out = []
    for part in line.split("|"):
        cur = ""
        for word in part.split(" "):
            test = f"{cur} {word}" if cur else word
            if cur and px(test) > limit:
                out.append(cur)
                cur = word
            else:
                cur = test
        out.append(cur)
    return "|".join(out)


OVERFLOW = []       # pages that do not fit their box, for the build's checks
PAGE_LINES = 3       # the box shows three lines; a longer message goes on as a second text line (a new page)


def bubble_px(nbytes):
    """The text width of a speech bubble (8005A5B4-8005A9F8): n = the line's bytes / 2; box width 148 px for
    n < 31, + 12 px per 3 more (n < 45) or per 4 more. Text runs from 3DC8 = left + 16 and the game wraps a
    letter past 3DD0 = left + width - 20: 36 px less than the box."""
    n = nbytes // 2
    k = 0 if n < 31 else n // 3 - 9 if n < 45 else (n + 3) // 4 - 9
    return 148 + 12 * k - 36 - 2


def bubble_page(words):
    """The page text for these words wrapped to the bubble their own length makes, or None if over 3 lines."""
    text = " ".join(words)
    limit = bubble_px(2 + len(text))
    for _ in range(8):                          # '|' adds bytes, which can widen the bubble: settle
        new = bubble_px(2 + len(wrap(text, limit)))
        if new == limit:
            break
        limit = new
    wrapped = wrap(text, limit)
    return wrapped if wrapped.count("|") < PAGE_LINES else None


def page_text(words, limit):
    """The page text for these words (wrapped for the narration box or the bubble their own length makes), or None
    if it needs more than PAGE_LINES lines."""
    if limit is BUBBLE:
        return bubble_page(words)
    wrapped = wrap(" ".join(words), limit)
    return wrapped if wrapped.count("|") < PAGE_LINES else None


WEAK = set("a an the to of i i'm i'll i'd you your my his her our their that and or but in on at for with be is are was "
           "were who if so as not make get we he she it can could would will must might just even about than "
           "never once going over talks makes who's you'd we've we're".split())


def split_pages(words, limit):
    """Words -> page texts. Fill each page greedily, but when the message takes two pages, split it where the two
    halves are closest in length (a sentence end counts in its favour) so no page is a stray word or two."""
    pages, rest = [], words
    while rest:
        j = len(rest)
        while j > 1 and page_text(rest[:j], limit) is None:
            j -= 1
        pages.append(rest[:j])
        rest = rest[j:]
    if len(pages) == 2:
        best = None
        for j in range(1, len(words)):
            a, b = page_text(words[:j], limit), page_text(words[j:], limit)
            if a is None or b is None:
                continue
            la, lb = len(" ".join(words[:j])), len(" ".join(words[j:]))
            last = words[j - 1]
            score = abs(la - lb) - (30 if last[-1:] in ".!?" else 20 if last[-1:] in ",:;" or last.endswith("...") else 0)
            if last.lower().strip(",.") in WEAK or words[j].lower() in {"it", "if"} and last[-1:] not in ",.!?":
                score += 40            # not after a word that wants the next one ("I | could", "the | road")
            if best is None or score < best[0]:
                best = (score, j)
        if best:
            pages = [words[:best[1]], words[best[1]:]]
    out = []
    for p in pages:
        text = page_text(p, limit)
        if text is None:  # more lines than the box has (or a word wider than it): drawn past the box
            OVERFLOW.append(" ".join(p))
        out.append(text or " ".join(p))
    return out


def english(line, limit=LINE_PX):
    """An English line -> 81 40, then one byte per letter ('|' breaks a line, '%N' names stay as they are)."""
    pages = split_pages(line.split(" "), limit)
    return b"\n".join(b"\x81\x40" + p.encode("ascii") for p in pages)


CONTROL = re.compile(r"\s*[#$]|\s*$|IF\(|if\(|F[AMSBTP](?![a-z])")   # script lines, not text (the parser's keywords)


SETMENU = re.compile(r"(\s*\$SETMENU\(\d+)((?:,[^,)]*)+)\)\s*$")


MENU_CHARS = 14     # a choice is copied into a 32-byte slot: 84 BF + 14 full-width letters + NUL


def menu_bytes(m):
    """$SETMENU(n,a,b): the parser keeps only 2-byte characters, so an English choice is 84 BF (the VWF's menu
    marker) and then full-width letters, which the VWF draws as ASCII at their own widths."""
    def choice(o):
        if not o.isascii():
            return o.encode("cp932")
        if len(o) > MENU_CHARS:
            raise ValueError(f"menu choice over {MENU_CHARS} letters: {o!r}")
        return b"\x84\xBF" + "".join("\u3000" if c == " " else chr(ord(c) + 0xFEE0) for c in o).encode("cp932")
    return m.group(1).encode("ascii") + b"," + b",".join(choice(o) for o in m.group(2)[1:].split(",")) + b")"


def line_bytes(line, limit=LINE_PX):
    m = SETMENU.match(line)
    if m:
        return menu_bytes(m)
    if CONTROL.match(line):
        return line.encode("cp932")
    line = line.translate(PUNCT)
    if WIDE:
        return wide(line).encode("cp932")
    if not line.isascii():
        return line.encode("cp932")          # untranslated Japanese stays as it is
    bad = set(line) - {chr(c) for c in range(0x20, 0x7F)}
    if bad:
        raise ValueError(f"not drawable: {sorted(bad)} in {line!r}")
    return english(line, limit)


def wide(line):
    out, i = [], 0
    while i < len(line):
        if line[i] == "%" and line[i + 1:i + 2].isdigit():
            out.append(line[i:i + 2])
            i += 2
            continue
        c = line[i]
        out.append("　" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c)
        i += 1
    return "".join(out)


WIND = re.compile(r"\s*\$WIND\((\d+)")


def encode(text):
    out, limit = [], LINE_PX
    for line in text.split("\n"):
        if line.startswith(";"):
            continue
        m = WIND.match(line)
        if m:
            limit = LINE_PX if m.group(1) == "1" else BUBBLE
        out.append(line_bytes(line, limit))
    return b"\n".join(out)


def entries(scripts):
    """scripts: (entry index, offset, room, Japanese) from dump_story.scripts. (entry, room, encoded bytes) for every
    English script present."""
    for i, _, room, _ in scripts:
        path = os.path.join(STORY_EN, f"h00_{i:03d}.txt")
        if os.path.exists(path):
            yield i, room, encode(open(path, encoding="utf-8").read())
