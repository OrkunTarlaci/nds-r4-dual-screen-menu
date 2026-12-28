# Programs for building and testing

**English | [Türkçe](TEST_TOOLS.tr.md)**

Everything here is free. You can let your AI assistant (Codex, Claude Code, Gemini CLI, Cursor, ...) do it: open the folder and say
*"Read AGENTS.md and do step 0."* If you prefer to do it yourself, follow this page.

## Overview

| Program | What it is for | Needed? | Official download |
|---|---|---|---|
| **Python 3.10+** | runs all tools in `tools/` | yes | <https://www.python.org/downloads/> |
| **Python packages** | read, shrink and paint 3D models | yes | installed with one command, see below |
| **WSL + Ubuntu** | a small Linux inside Windows, home of the compiler | Windows only | <https://learn.microsoft.com/windows/wsl/install> |
| **BlocksDS** | turns the source code into `dualDS.nds` | yes | <https://blocksds.skylyrac.net/docs/setup/> |
| **melonDS** | Nintendo DS emulator: shows the menu on your PC | yes, for testing | <https://melonds.kuribo64.net/downloads.php> |
| **Git** | downloads and updates this project | handy | <https://git-scm.com/downloads> |
| **Blender** | opens `.fbx` / `.blend`, repairs models | only sometimes | <https://www.blender.org/download/> |

You need **no game, no BIOS file, no flash card and no SD card** for testing.

> Download only from the addresses above. Emulators and compilers on "download portals" often come with unwanted extras.

What is missing on your computer?

```
python tools/test/check_tools.py
```

It changes nothing; it only prints `OK` or `MISSING`.

---

## 1. Python

- **Windows:** download the installer from <https://www.python.org/downloads/>. On the first page tick **"Add python.exe to PATH"**, then *Install Now*.
- **Linux:** `sudo apt install python3 python3-pip python3-venv`
- **macOS:** installer from the same page.

Then, inside the project folder:

```
python -m pip install -r requirements.txt
```

On newer Linux and macOS systems pip may refuse with "externally managed environment". Then use a private environment:

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

A package cannot be installed? Very new Python versions sometimes have no ready-made packages yet. The project was tested with 3.13.

## 2. WSL (Windows only)

1. Right-click the Start button → **Terminal (Admin)**.
2. Type: `wsl --install -d Ubuntu`
3. Restart the computer. Ubuntu opens and asks for a user name and a password. Choose both yourself and remember them.

## 3. BlocksDS (the compiler)

On Windows do this **inside the Ubuntu window**; on Linux in a normal terminal.

1. Open <https://wonderful.asie.pl/wiki/doku.php?id=getting_started>, section *Linux*, and download the **Installer script** (`wf-installer.sh`).
   In Ubuntu your Windows downloads are at `/mnt/c/Users/<your name>/Downloads`.
2. Run it from the folder it is in and follow its questions (keep the folder `/opt/wonderful`):
   ```
   chmod +x wf-installer.sh && ./wf-installer.sh
   ```
3. Install the DS compiler:
   ```
   export PATH=/opt/wonderful/bin:$PATH
   wf-pacman -Syu wf-tools
   wf-config repo enable blocksds
   wf-pacman -Syu
   wf-pacman -S blocksds-toolchain
   sudo apt install make
   ```
4. The build expects BlocksDS at `/opt/blocksds/core`. If that folder does not exist yet:
   ```
   sudo mkdir -p /opt/blocksds
   sudo ln -s /opt/wonderful/thirdparty/blocksds/core /opt/blocksds/core
   ```

If the official page says something different, the official page is right: <https://blocksds.skylyrac.net/docs/setup/linux/>.
On macOS use the *macOS* part of the same pages (not tested by us).

## 4. melonDS (the emulator)

1. Open <https://melonds.kuribo64.net/downloads.php>.
2. Take the file for your system: *Windows x64*, *Linux AppImage x64* or *macOS Universal*.
3. Make a folder `test_tools` in this project and unpack it there (Linux: also `chmod +x` the AppImage).
   macOS: move melonDS to *Applications*.
4. You do not have to set anything up. `tools/test/run_menu.py` makes its own settings and leaves yours alone.

Is melonDS somewhere else already? Tell the tools: PowerShell `$env:MELONDS = "D:\melonDS\melonDS.exe"`, Linux `export MELONDS=/path/melonDS`.

## 5. Blender (only when needed)

You need it only if a model is a `.fbx`, `.blend`, `.max` or compressed `.glb`: open it, then **File → Export → glTF 2.0 (.glb)**, with *Animation* and *Skinning* ticked and *Compression* off.

---

## The first test (about 5 minutes, no game needed)

In the project folder:

```
python tools/test/placeholder_art.py      # simple drawn cartridges, so no photos are needed yet
python tools/make_assets.py .             # fonts, logo, cartridge shells
python tools/assemble_dual.py             # joins the source parts
wsl bash ./build.sh                       # builds dualDS.nds   (Linux/macOS: bash ./build.sh)
python tools/test/make_test_card.py       # pretend SD card with dummy games
python tools/test/run_menu.py             # starts melonDS, takes pictures
```

The pictures are in `test_shots/`. It should look like this (the coloured squares are the dummy games):

![Test card in melonDS](img/test_card.png)

`make_assets.py` uses the Windows fonts in `C:/Windows/Fonts`. On Linux/macOS set `FD` at the top of that file to a folder with similar fonts and change the font names (for example Noto Sans).

### What each test tool does

| Tool | What it does |
|---|---|
| `tools/test/check_tools.py` | lists missing programs |
| `tools/test/placeholder_art.py` | draws neutral cartridges; never overwrites your own pictures |
| `tools/test/make_test_card.py` | makes `test_card/`. Each dummy "game" has only a code, a title and an icon. `make_test_card.py AYW` shows just that game |
| `tools/test/run_menu.py` | starts the menu, saves pictures. `--times 9,10,11` chooses the seconds, `--keep` leaves melonDS open so you can click around |
| `tools/test/make_bench.py` | builds a copy with a stopwatch |

### Measuring the speed

```
python tools/test/make_bench.py 0                                 # games 0-7; use 8 for 8-15, 16 for 16-23
wsl bash ./bench_build/build.sh bench
copy bench_build\bench.nds .                                      # Linux/macOS: cp bench_build/bench.nds .
python tools/test/run_menu.py --rom bench.nds --fast --times 20,40
```

One line per game appears, for example `1: 1100/3044 k0 62-104 h2490`:

| Part | Meaning | Good |
|---|---|---|
| `1` | place in the game list | |
| `1100/3044` | polygons / corners per frame | under 2048 / under 6144 |
| `k0` | missed frames | **must be 0** |
| `62-104` | average and slowest frame, in tenths of a millisecond (6.2 and 10.4 ms) | slowest under 160 |
| `h2490` | free memory in KB | over 300 |

The test card has almost no pictures, so the free memory is much larger there than on a card full of games.

## What the emulator cannot tell you

- melonDS is close to a real DS, but a real console can be a little slower. Stay clearly under the limits.
- Dummy games cannot be started, and starting real games depends on your flash card. **Only the real console shows that.**

## Common problems

| Problem | Solution |
|---|---|
| `python` is not found | reinstall Python with "Add to PATH" ticked, open a new terminal; on Linux/macOS type `python3` |
| `ROM was not loaded` | the tool tries three times by itself; then run it again |
| melonDS shows only a white or black screen | wait: the menu starts after about 4 seconds. Use later times: `--times 10,14` |
| Character missing, only the background | the `.scn` file is not on the card, or its name differs from `name` in `scene.json` |
| `/opt/blocksds/core/... No such file` | see step 3.4 above |
| `$'\r': command not found` | the file got Windows line endings: `git config core.autocrlf input`, then download the project again |
| build fails with `assets.h` missing | run `placeholder_art.py` and `make_assets.py` first |
