# The variable-width English font for the story text: letters into the game's 12x12 font, src/patches/vwf.s
# assembled into SLPS_014.77. Needs clang + ld.lld (LLVM) and ImageMagick.
#
# The font (in the exe at RAM 8017365C): u32 count N, N sorted Shift-JIS codes (u16), then 12x12 4bpp cells of 72
# bytes; glyph k is bit (k % 4) of cell k // 4 (the CLUT picks the bit plane). Each ASCII letter is drawn with a
# full-width glyph the game already has (CODES), redrawn here with the English font left-aligned.
import json
import os
import shutil
import struct
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gfx"))
from tim import read_rgba  # noqa: E402

LOAD = 0x80010000 - 0x800       # RAM address of file offset 0
FONT = 0x8017365C
FONT_DIR = "src/font"
PATCH_DIR = "src/patches"
BUILD = "build/vwf"
TOP = 3                          # English font row drawn at the game's row 0 (caps 4-12 -> 1-9, descenders -> 10-11)
# patch site -> the original instructions it replaces (checked before writing); the cave must be zero
SITES = {".hook": struct.pack("<2I", 0x90830000, 0), ".adv": struct.pack("<I", 0x94633DD8), ".cave": None,
         # the pad's two button bytes joined and inverted: sll v0,v0,8 / nor v0,v0,a3 (digital), v1 / a0 (analog)
         ".dig1": struct.pack("<2I", 0x00021200, 0x00471027), ".dig2": struct.pack("<2I", 0x00021200, 0x00471027),
         ".ana1": struct.pack("<2I", 0x00031A00, 0x00641827), ".ana2": struct.pack("<2I", 0x00031A00, 0x00641827),
         ".arrow": struct.pack("<2H", 0x20, 0x40)}

# ASCII characters with no full-width glyph in the font borrow one English won't use (the glyph is redrawn).
BORROW = {".": "◇", "-": "◆", "'": "△", '"': "▲", ";": "▼", "*": "゛", "+": "゜", "<": "［", ">": "］", "=": "々",
          "#": "○", "\\": "～", "^": "～", "_": "～", "`": "△", "{": "［", "}": "］"}


# Only these borrowed characters occur in the English story; the rest draw blank rather than overwrite a glyph
# other screens use (the kana pages of the name entry need ゛゜～).
BORROWED_USED = set(".-'\";")


def sjis(ch):
    return struct.unpack(">H", ch.encode("cp932"))[0]


def host(c):
    ch = chr(c)
    if ch == " ":
        return sjis("　")
    if ch == "|":
        return 0x0A00                    # a line feed for the draw function
    if ch in BORROW:
        return sjis(BORROW[ch] if ch in BORROWED_USED else "　")
    return sjis(chr(c + 0xFEE0))


def font(exe):
    """English letters into the exe's font; returns (codes, widths) for ASCII 20-7E."""
    meta = json.load(open(os.path.join(FONT_DIR, "en-vwf.json"), encoding="utf-8"))
    w, h, px = read_rgba(os.path.join(FONT_DIR, "en-vwf.png"))
    cw, ch = meta["cell"]
    base = FONT - LOAD
    n = struct.unpack_from("<H", exe, base)[0]
    codes = list(struct.unpack_from(f"<{n}H", exe, base + 4))
    cells = base + 4 + n * 2
    out_codes, widths, done = [], [], set()

    def has_ink(c):
        i = c - meta["first"]
        gx, gy = (i % 16) * cw, (i // 16) * ch
        return any(px[(gy + y) * w + gx + x][0] < 128 for y in range(ch) for x in range(cw))

    for c in range(0x20, 0x7F):
        code = host(c)
        out_codes.append(code)
        widths.append(meta["widths"].get(chr(c), 8))
        if c == 0x20 or chr(c) == "|" or (chr(c) in BORROW and chr(c) not in BORROWED_USED) or not has_ink(c):
            continue                     # no English glyph: the host keeps the game's own
        if code not in codes:
            raise SystemExit(f"font: no glyph {code:04X} for {chr(c)!r}")
        if code in done:
            continue
        done.add(code)
        k = codes.index(code)
        cell, bit = cells + (k // 4) * 72, k % 4
        i = c - meta["first"]
        gx, gy = (i % 16) * cw, (i // 16) * ch
        for y in range(12):
            for x in range(12):
                sy = y + TOP
                ink = x < cw and sy < ch and px[(gy + sy) * w + gx + x][0] < 128
                at = cell + y * 6 + x // 2
                mask = 1 << (bit + 4 * (x & 1))
                exe[at] = (exe[at] | mask) if ink else (exe[at] & ~mask)
    return out_codes, widths


def llvm(tool):
    found = shutil.which(tool)
    if not found:
        raise SystemExit(f"{tool} not found (LLVM: clang, ld.lld, llvm-objcopy, llvm-readelf)")
    return found


def assemble(codes, widths):
    os.makedirs(BUILD, exist_ok=True)
    with open(os.path.join(BUILD, "vwf-codes.s"), "w") as f:
        f.writelines(f"\t.byte 0x{c >> 8:02X}, 0x{c & 0xFF:02X}\n" for c in codes)
    with open(os.path.join(BUILD, "vwf-widths.s"), "w") as f:
        f.writelines(f"\t.byte {w}\n" for w in widths)
    obj, elf = os.path.join(BUILD, "vwf.o"), os.path.join(BUILD, "vwf.elf")
    subprocess.run([llvm("clang"), "--target=mipsel-unknown-elf", "-march=mips1", "-mno-abicalls", "-fno-pic",
                    "-c", os.path.join(PATCH_DIR, "vwf.s"), "-I", BUILD, "-o", obj], check=True)
    subprocess.run([llvm("ld.lld"), "-T", os.path.join(PATCH_DIR, "vwf.ld"), obj, "-o", elf], check=True)
    heads = subprocess.run([llvm("llvm-readelf"), "-S", "-W", elf], capture_output=True, text=True, check=True).stdout
    out = {}
    for sect in SITES:
        b = os.path.join(BUILD, f"vwf{sect}.bin")
        subprocess.run([llvm("llvm-objcopy"), "-O", "binary", f"--only-section={sect}", elf, b], check=True)
        out[sect] = (int(heads.split(f" {sect} ")[1].split()[1], 16), open(b, "rb").read())
    return out


# One-instruction patches: (RAM address, original word, new word).
POKES = [
    (0x8003B5E0, 0x24020001, 0x24020000),   # name entry opens on page 0 (English letters), not 1 (hiragana)
]


def apply(exe):
    """Font + code into the exe (bytearray, in place)."""
    for addr, old, new in POKES:
        off = addr - LOAD
        if struct.unpack("<I", exe[off:off + 4])[0] != old:
            raise SystemExit(f"{addr:08X} does not hold {old:08X}")
        exe[off:off + 4] = struct.pack("<I", new)
    codes, widths = font(exe)
    for sect, (addr, data) in assemble(codes, widths).items():
        off = addr - LOAD
        old = bytes(exe[off:off + len(data)])
        want = SITES[sect] if SITES[sect] is not None else bytes(len(data))
        if len(data) > len(want) or old[:len(want)] != want[:len(old)]:
            raise SystemExit(f"{sect}: {addr:08X} does not hold the expected bytes (or the patch is too long)")
        exe[off:off + len(data)] = data
    return widths
