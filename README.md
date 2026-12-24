# Princess Maker: Pocket Operation, English Patch

*(Princess Maker: Pocket Daisakusen)*

An English translation of *Princess Maker: Pocket Daisakusen*, the 1998 PlayStation spin-off of the Princess
Maker series.

This repository holds the translation's source: the patch code, the English script, the fonts and the tools that build
an English disc from **your own copy** of the game. It does not contain the game. BPS patches are available in
[releases](https://github.com/moonanon/princess-maker-pocket-daisakusen-en/releases).

The script is localized rather than translated word for word, in the same house style as my other PM patches:
[*Legend of Another World*](https://github.com/moonanon/princess-maker-another-world-en) and
[*Yumemiru Yousei*](https://github.com/moonanon/princess-maker-3-en).

**The whole game is fully playable in English.** Issue reports are welcome, whether it's a bug or a line that reads
awkwardly. I tend to keep refining things, so there may be further releases, but the patch is perfectly playable as it
is.

# About the Game

*Pocket Operation* is a *Puyo Puyo* style crossover game. It takes the daughters of the first three games (no Melody from the SNES game, unfortunately): Maria from *Princess Maker*, Olive from *Princess Maker 2* and Lisa, from *Princess Maker 3* and drops them into a puzzle game with everyone they know along for the ride. The PM1 and PM2 girls get personalities the way Lisa has a more obvious personality in PM3. It's a fun, cozy puzzle game that endears you to the Princess Maker cinematic universe.

The game has a "Story Mode" with three difficulties that affect your ending and who you fight. Think of them more like chapters. With Easy being the prologue. 

Outside the story there are **League**, **VS** and **Endless** modes, and **Rules**, an in-game
tutorial.

## Screenshots

| | |
| --- | --- |
| ![The title screen](docs/screenshots/title.png) | ![The main menu](docs/screenshots/menu.png) |
| ![Select Player](docs/screenshots/select-player.png) | ![Maria's opening](docs/screenshots/opening.png) |
| ![Ariel at the market](docs/screenshots/ariel.png) | ![A puzzle battle](docs/screenshots/battle.png) |

### A few lines

> **Patricia:** Why, it looks as if I've been bullying the weak. That would be distasteful...\
> **Maria:** But you did! You DID bully the weak!

> **Cait Sith:** How rude. I am the faery Cait Sith, revered as a god by all of catkind.

> **Charmy:** You're looking a teensy bit plump, dear. Come on, let's dance it off together!\
> **Olive:** How rude! I am not plump!

> **Flutter:** Wait, wait! Are you really going to become a princess of the Underground Kingdom?

> **The Faery Queen:** I wish to test your strength, to see whether you are worthy of being a true princess.

## How to play

A falling-jewel puzzle game with a twist: your field has a back row as well as a front one.

**Controls.** Cross (**X**) confirms and Circle (**O**) cancels, the other way round from the Japanese game. Move with the D-pad (or the left stick); press down to drop faster. **X** and **O** spin the falling
gems 90 degrees one way or the other. **L1/L2** spin them on the up-down axis and **R1/R2** roll them away from you
on the side axis. With an analog pad the right stick spins too.

**Clearing.** Line up **4 or more gems of one colour** to clear them. Gems that roll over to the far side fall into
the **Pocket**, where just **two** of one colour in a row will vanish. Pile gems up to the top and it's game over.

**Battles.** A chain, or a big clear, drops **ice balls** on your rival's field. Ice balls never clear by themselves:
clear gems next to one to burst it. Special gems can turn a match around: the **Bomb** clears everything within 3
squares, the **Cross Bomb** clears its whole row and column, and the **Bonus** gem clears every gem the colour of the
one it lands on. Line up the slot reels (press X three times) for a bonus.

**Rules** on the main menu walks through all of this in the game itself.

## Applying the patch

You'll need your own dump of the game (Track 1 is 196,791,840 bytes, md5 `70f4d19c4f5b904ce3e92592ed87605f`) and a BPS patcher like [Flips](https://github.com/Alcaro/Flips). Grab the
`.bps` file from the [latest release](https://github.com/moonanon/princess-maker-pocket-daisakusen-en/releases/latest), open it in Flips, pick your
dump, and it'll save a patched copy. If Flips says the patch isn't intended for your file, you've got a
different version of the game or a bad dump.

The patch is for Track 1, since Track 2 is just audio and doesn't change. The easiest way is to make a copy of the disc
folder and replace Track 1 in it with the patched file, using the same file name so that the `.cue` still finds it.

**The patch doesn't include the translated opening movie.** The English version is re-encoded from the game's own video, and I'd rather not
distribute that. If you want it, you'll have to build the disc yourself by following the steps under
[Building the English disc](#building-the-english-disc), which include making the movie.

## Requirements

- Python 3.10 or later and the packages in [`requirements.txt`](requirements.txt): `pip install -r requirements.txt`
- Fonts, all free and open-licensed (copies with their licences are in `src/font/`): [Nunito](https://fonts.google.com/specimen/Nunito), [Comfortaa](https://fonts.google.com/specimen/Comfortaa), [Liberation Sans](https://github.com/liberationfonts/liberation-fonts), [Noto Sans CJK](https://github.com/notofonts/noto-cjk)

## Building the English disc

You need:

- Your dump of *Princess Maker - Pocket Daisakusen (Japan)* as bin/cue, with both tracks. Track 1 is 196,791,840
  bytes, md5 `70f4d19c4f5b904ce3e92592ed87605f`.
- Python 3.10 or newer.
- [ImageMagick](https://imagemagick.org) 7 (the `magick` command).
- LLVM: `clang`, `ld.lld`, `llvm-objcopy` and `llvm-readelf` on your PATH.

Clone the repository, copy the disc's files into `roms/` (keep the `(Track 1)` and `(Track 2)` names), then run in the
repository folder:

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python tools/movie/make.py    # the opening with subtitles (optional, takes a minute or two)
    .venv/bin/python tools/rom/build.py

On Windows use `py -m venv .venv`, `.venv\Scripts\pip` and `.venv\Scripts\python`. Windows is untested.

Open `build/pocket-daisakusen-en.cue` in your emulator. Track 2 (the audio) is unchanged and only linked there. A
different version of ImageMagick may draw the picture labels a few pixels differently.

## Known issues

- No lyrics were ever published for the opening song, so its subtitles are translated by ear.

## What is where

| Path | What |
| --- | --- |
| `src/patches/` | The variable-width font code for the story text (MIPS assembly). |
| `src/text/script-en.json` | The English menus and tutorial text. |
| `src/text/story/` | The English Story Mode scripts, one file per daughter and course. |
| `src/font/` | The English font, and the fonts the pictures are drawn with. |
| `src/gfx/` | The wording for the redrawn graphics. The pictures are drawn from your own disc when you build. |
| `tools/` | Building, script dumping, disassembly and graphics tools. |

## Credits

- Translation, patch code and graphics: **moonanon**.
- Title logo, subtitles and labels drawn with [Nunito](src/font/nunito-OFL.txt), [Comfortaa](src/font/comfortaa-OFL.txt), [Liberation Sans](src/font/liberation-OFL.txt)
  and a few characters of [Noto Sans CJK](src/font/noto-sans-cjk-OFL.txt) (SIL Open Font License).

*Princess Maker: Pocket Daisakusen* © 1998 Ninelives. *Princess Maker* © Gainax. This is an unofficial fan
translation, not affiliated with or endorsed by the rights holders. Never distribute the disc image, original or patched.
