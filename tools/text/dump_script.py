# Dump every NUL-terminated Shift-JIS string from the game executable.
#   python3 -I tools/text/dump_script.py [build/disc/SLPS_014.77] > reference/text/script-jp.json
# Each entry: id (file offset, hex), room (bytes available including the NUL and the zero padding after it), jp.
# Needs build/disc from `tools/rom/disc.py extract build/disc`.
import json
import re
import sys

EXE = "build/disc/SLPS_014.77"
# Shift-JIS double-byte lead bytes, printable ASCII, newline and tab.
STR = re.compile(rb"(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\x20-\x7e\n\t]){1,}\x00")
SJIS = re.compile(rb"[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]")


def dump(data):
    out = []
    for m in STR.finditer(data):
        raw = m.group()[:-1]
        # Real strings start right after the previous string's NUL and hold 2+ Japanese characters.
        if m.start() and data[m.start() - 1] != 0:
            continue
        if len(SJIS.findall(raw)) < 2:
            continue
        try:
            jp = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        end = m.end()
        while end < len(data) and data[end] == 0:
            end += 1
        out.append({"id": f"{m.start():06X}", "room": end - m.start(), "jp": jp})
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else EXE
    data = open(path, "rb").read()
    json.dump(dump(data), sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
