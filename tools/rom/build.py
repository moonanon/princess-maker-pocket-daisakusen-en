# Build the English disc: base track 1 + src/text/script-en.json + src/text/story/ + the pictures drawn from the disc (src/gfx/labels.json) -> build/ bin/cue + dist/ xdelta.
#   python3 tools/rom/build.py [--check]     (needs requirements.txt, ImageMagick 7 and LLVM)
# --check runs the checks (tools/text/checks.py) and writes nothing; --accept REASON lists the current problems.
# The executable is patched in place (same size), written back over its sectors, and each touched sector gets new
# EDC/ECC, so the disc image stays the same size as the original.
import hashlib
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "text"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gfx"))

from disc import DATA, DATA_OFF, RAW, Disc, default_image  # noqa: E402
from en_text import WARNINGS, encode  # noqa: E402
import story_text  # noqa: E402
import checks  # noqa: E402
import tim  # noqa: E402
import vwf  # noqa: E402
from sector import fix_sector  # noqa: E402

BASE_MD5 = "70f4d19c4f5b904ce3e92592ed87605f"
EXE_NAME = "/SLPS_014.77"
PAC_NAME = "/DATA/H00.PAC"
SCRIPT_EN = "src/text/script-en.json"
OUT = "build/pocket-daisakusen-en"
DIST = "dist/pocket-daisakusen-en.xdelta"
GFX = "build/gfx"  # the English pictures, drawn over the disc's own on every build: no game art in the repo
LABELS = "src/gfx/labels.json"
ORIG = "build/tim"  # the pictures they start from, extracted from the disc
LOGO = ["H00_01cf9d8_8.png", "H00_01d49d8_8.png", "H00_025d814_8.png"]  # logo.py's NAME and BACKDROPS (not imported: it needs numpy)


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(exe, off):
    """The Japanese string at `off` and the room it has: its bytes, the NUL and the zero padding after it."""
    end = exe.find(0, off)
    jp = exe[off:end].decode("cp932")
    while end < len(exe) and exe[end] == 0:
        end += 1
    return {"jp": jp, "room": end - off}


def patch_exe(exe, en, gates):
    original = bytes(exe)
    errors = []
    for key, text in en.items():
        if not text:
            continue
        checks.line(gates, f"exe@{key}", text, record(original, int(key, 16))["jp"] if original[int(key, 16)] else "")
        before = len(WARNINGS)
        if not original[int(key, 16)]:
            errors.append(f"{key}: no string there")
            continue
        entry = record(original, int(key, 16))
        try:
            data = encode(text, entry["jp"], int(key, 16))
        except ValueError as err:
            errors.append(f"{key}: {err}")
            continue
        for w in WARNINGS[before:]:
            gates.fail("wrap", f"exe@{key}", w)
        if len(data) + 1 > entry["room"]:
            errors.append(f"{key}: {len(data) + 1} bytes, room {entry['room']}: {text!r}")
            continue
        off = int(key, 16)
        exe[off:off + entry["room"]] = data + bytes(entry["room"] - len(data))
    return errors


def patch_pac(pac):
    """Story scripts go back into their own entries, NUL-padded; entries keep their size and offset."""
    from dump_story import entries as pac_entries, scripts as pac_scripts
    offsets = {i: off for i, off, _ in pac_entries(bytes(pac))}
    errors, done = [], 0
    for i, room, data in story_text.entries(list(pac_scripts(bytes(pac)))):
        if len(data) >= room:
            errors.append(f"H00.PAC entry {i}: {len(data)} bytes, room {room}")
            continue
        pac[offsets[i]:offsets[i] + room] = data + bytes(room - len(data))
        done += 1
    return errors, done


def patch_gfx(pacs, read):
    """build/gfx/<PAC>_<offset hex>_<bpp>.png -> that TIM's pixels. pacs: {name: bytearray}, filled via read(name)."""
    errors, done = [], 0
    for png in sorted(os.listdir(GFX)) if os.path.isdir(GFX) else []:
        parts = png[:-4].split("_")
        if not png.endswith(".png") or len(parts) != 3:
            continue
        name = f"/DATA/{parts[0]}.PAC"
        if name not in pacs:
            pacs[name] = read(name)
        try:
            tim.import_png(pacs[name], int(parts[1], 16), os.path.join(GFX, png))
            done += 1
        except ValueError as err:
            errors.append(str(err))
    return errors, done


def draw_gfx(read):
    """Extract the originals from the disc and run label.py and logo.py over them into GFX."""
    names = list(json.load(open(LABELS, encoding="utf-8"))) + LOGO
    os.makedirs(ORIG, exist_ok=True)
    shutil.rmtree(GFX, ignore_errors=True)
    os.makedirs(GFX)
    pacs = {}
    for name in names:
        pac, offset, _ = name[:-4].split("_")
        if pac not in pacs:
            pacs[pac] = read(f"/DATA/{pac}.PAC")
        d = pacs[pac]
        tim.write_png(os.path.join(ORIG, name), tim.to_rgba(d, tim.parse(d, int(offset, 16))))
    for script in ("label.py", "logo.py"):
        subprocess.run([sys.executable, os.path.join("tools", "gfx", script), ORIG, GFX], check=True,
                       stdout=subprocess.DEVNULL)


def check_story(gates):
    """Gates on every English story line (key: file:line), and pages that do not fit their box."""
    left = 0
    for name in sorted(os.listdir(story_text.STORY_EN)):
        limit = story_text.LINE_PX
        for n, line in enumerate(open(os.path.join(story_text.STORY_EN, name), encoding="utf-8").read().split("\n"), 1):
            key = f"{name}:{n}"
            m = story_text.WIND.match(line)
            if m:
                limit = story_text.LINE_PX if m.group(1) == "1" else story_text.BUBBLE
            if line.startswith(";") or story_text.CONTROL.match(line) or story_text.SETMENU.match(line):
                continue
            if not line.translate(story_text.PUNCT).isascii():
                left += 1
                continue
            checks.line(gates, key, line)
            before = len(story_text.OVERFLOW)
            story_text.line_bytes(line, limit)
            for page in story_text.OVERFLOW[before:]:
                gates.fail("wrap", key, f"page over {story_text.PAGE_LINES} lines: {page!r}")
    gates.count("story lines left in Japanese", left)


def write_file(f, lba, data):
    for k in range((len(data) + DATA - 1) // DATA):
        f.seek((lba + k) * RAW)
        sector = bytearray(f.read(RAW))
        chunk = data[k * DATA:(k + 1) * DATA]
        sector[DATA_OFF:DATA_OFF + len(chunk)] = chunk
        fix_sector(sector)
        f.seek((lba + k) * RAW)
        f.write(sector)


def movie(f):
    """The opening in English, if tools/movie/make.py has made it: its changed sectors, at their own places."""
    made = "build/movie/OPENING.sectors"
    if not os.path.exists(made):
        print("the opening movie stays Japanese (tools/movie/make.py makes the English one)")
        return
    data = open(made, "rb").read()
    for at in range(0, len(data), 4 + RAW):
        lba = int.from_bytes(data[at : at + 4], "little")
        f.seek(lba * RAW)
        old = f.read(24)
        assert old == data[at + 4 : at + 28], f"sector {lba} of the movie is not where it was"
        f.seek(lba * RAW)
        f.write(data[at + 4 : at + 4 + RAW])
    print(f"the opening movie in English: {len(data) // (4 + RAW)} sectors")


def main():
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    check = "--check" in sys.argv
    base = default_image()
    if md5(base) != BASE_MD5:
        sys.exit(f"{base}: md5 is not the Japanese track 1 ({BASE_MD5})")
    disc = Disc(base)
    lba, size = next((l, s) for p, l, s in disc.walk() if p == EXE_NAME)
    exe = bytearray(disc.read(lba, size))
    en = json.load(open(SCRIPT_EN, encoding="utf-8"))
    gates = checks.Report()
    exe_ledger = checks.Ledger("SLPS_014.77", exe)
    errors = patch_exe(exe, en, gates)
    exe_ledger.step("strings", exe, gates)
    vwf.apply(exe)
    exe_ledger.step("vwf", exe, gates)
    check_story(gates)
    files = {p: (l, s) for p, l, s in disc.walk()}

    def read(name):
        return bytearray(disc.read(*files[name]))
    pacs = {PAC_NAME: read(PAC_NAME)}
    pac_ledger = checks.Ledger("H00.PAC", pacs[PAC_NAME])
    pac_errors, scripts = patch_pac(pacs[PAC_NAME])
    pac_ledger.step("story", pacs[PAC_NAME], gates)
    draw_gfx(read)
    gfx_errors, images = patch_gfx(pacs, read)
    pac_ledger.step("pictures", pacs[PAC_NAME], gates)
    errors += pac_errors + gfx_errors
    for e in errors:
        gates.fail("fit", e.split(":")[0], e)
    if "--accept" in sys.argv:
        gates.accept(sys.argv[sys.argv.index("--accept") + 1])
    if not gates.finish():
        sys.exit("build stopped: fix the new problems, or list them with a reason in src/text/known-problems.json")
    if check:
        sys.exit(0)

    os.makedirs("build", exist_ok=True)
    out_bin = OUT + " (Track 1).bin"
    shutil.copyfile(base, out_bin)
    with open(out_bin, "r+b") as f:
        write_file(f, lba, exe)
        for name, data in pacs.items():
            write_file(f, files[name][0], data)
        movie(f)

    track2 = base.replace("(Track 1)", "(Track 2)")
    with open(OUT + ".cue", "w") as f:
        f.write(f'FILE "{os.path.basename(out_bin)}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
        if os.path.exists(track2):
            out2 = OUT + " (Track 2).bin"
            if not os.path.exists(out2):  # missing, or a link left from where the repo used to be
                if os.path.lexists(out2):
                    os.unlink(out2)
                os.symlink(os.path.abspath(track2), out2)
            f.write(f'FILE "{os.path.basename(out2)}" BINARY\n  TRACK 02 AUDIO\n'
                    "    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n")

    print(f"{out_bin}\n{OUT}.cue\n{len(en)} lines, {scripts} story scripts, {images} images, {len(errors)} skipped")
    print(f"md5 {md5(out_bin)}")
    if shutil.which("xdelta3"):  # a local patch for testing; this is not the released patch
        os.makedirs("dist", exist_ok=True)
        subprocess.run(["xdelta3", "-f", "-e", "-9", "-s", base, out_bin, DIST], check=True)

if __name__ == "__main__":
    main()
