# Dump the story-mode scenario scripts from DATA/H00.PAC as UTF-8 text.
#   python3 -I tools/text/dump_story.py [build/disc/DATA/H00.PAC] [reference/text/story]
# H00.PAC starts with a u32 offset table; the scenarios are the entries whose data is plain Shift-JIS text starting
# with ';' (comment lines). A script ends at its '$END(n)' line; the bytes after that are stale buffer data. Lines are LF-separated: ';' comments, '#nnn' labels,
# '$CMD(args)' commands, everything else is dialogue ('%0' is the daughter's name).
# Writes <out>/h00_<entry>.txt plus index.json (entry, offset, room = bytes available).
import json
import os
import struct
import sys

PAC = "build/disc/DATA/H00.PAC"
OUT = "reference/text/story"


def entries(data):
    first = struct.unpack_from("<I", data)[0]
    offs = [o for o in struct.unpack_from(f"<{first // 4}I", data) if 0 < o <= len(data)]
    offs.append(len(data))
    return [(i, offs[i], offs[i + 1] - offs[i]) for i in range(len(offs) - 1)]


def scripts(data):
    for i, off, room in entries(data):
        if data[off:off + 1] == b";":
            body = data[off:off + room]
            end = body.index(b"\n", body.index(b"$END(")) + 1
            yield i, off, room, body[:end].decode("cp932")


def main():
    pac = sys.argv[1] if len(sys.argv) > 1 else PAC
    out = sys.argv[2] if len(sys.argv) > 2 else OUT
    data = open(pac, "rb").read()
    os.makedirs(out, exist_ok=True)
    index = []
    for i, off, room, text in scripts(data):
        name = f"h00_{i:03d}.txt"
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        index.append({"entry": i, "file": name, "offset": off, "room": room})
        print(name, room, "bytes,", sum(1 for l in text.split("\n") if l and l[0] not in ";#$"), "dialogue lines")
    json.dump(index, open(os.path.join(out, "index.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
