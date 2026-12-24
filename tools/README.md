# tools/

Scripts run by hand with `python3 -I` from the repository root. They read the base disc image from `roms/` (not
included). Each file's first comment says what it does and how to run it.

## Building

    python3 tools/rom/build.py                       # -> build/pocket-daisakusen-en.cue

It needs the disc in `roms/`, what is in the repository, and the tools listed in the top README. With `xdelta3`
installed it also writes `dist/pocket-daisakusen-en.xdelta` for local testing; this is not the released patch. The dumpers
in `text/` and `gfx/tim.py extract` are for working on the translation; the build does not need their output.

## movie/

The opening in English: subtitles for the song, and the title logo drawn again.

    .venv/bin/python tools/movie/make.py   # -> build/movie/OPENING.sectors, which rom/build.py puts on the disc

- `captions.py`: the lines and their times.
- `card.py`: the logo: how it fades and moves, and the picture behind it.
- `make.py`: draws them and encodes the changed frames, each into the sectors it had. `--preview OUT.png` shows them.
- `mdec.py`, `pixels.py`: the PlayStation's movie format, read and written.

## rom/: reading the disc and building the patch

- `disc.py`: the ISO 9660 filesystem of a raw PlayStation track.
- `sector.py`: EDC/ECC for rewritten Mode 2 sectors.
- `vwf.py`: the English font into the game's font, and `src/patches/vwf.s` assembled into the executable.
- `build.py`: the whole patch: executable text, story scripts, graphics, VWF; writes the disc.

## text/: the script

- `dump_script.py`, `en_text.py`: the executable's menu and tutorial text, and its English encoding.
- `dump_story.py`, `story_text.py`: the Story Mode scripts in `H00.PAC`, and their English encoding (word wrap,
  pages, the VWF's line format).

## gfx/: graphics

- `tim.py`: TIM images in the `DATA/*.PAC` archives, out to PNG and back onto their own palettes.
- `label.py`: English labels drawn from `src/gfx/labels.json`.
- `logo.py`: the English title logo and the title-screen backdrops.

## exe/

- `disasm.py`: a MIPS disassembler for the executable, by RAM address.
