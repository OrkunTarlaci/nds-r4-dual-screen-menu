# Nintendo DS — Dual Screen Edition (custom menu for R4 flashcarts)

**English | [Türkçe](README.tr.md)**

A two-screen game menu with 3D cartridges for classic R4-style DS flashcarts.
It launches NDS games through the cart's own software (YSMenu), GBA games through **GBARunner2** and GB/GBC games
through **GameYob**.

> **Any AI coding assistant can install and extend this project:** **OpenAI Codex**, **Claude Code**, Gemini CLI, Cursor, GitHub
> Copilot, Windsurf and others. It was built together with an AI, but it is not tied to one. Open the folder in the assistant you
> use and say: *"Read AGENTS.md, do step 0, then set this menu up for my card."* You can write in any language.

![Scenes in the menu, photographed in the emulator with a test card](docs/img/scenes.png)

| I want to... | Go to |
|---|---|
| install the menu on my card | [Installing with an AI assistant](#installing-with-an-ai-assistant-for-users) |
| use the menu on a **DSi without a flashcart** (TWiLight Menu++) | **[docs/DSI_TWILIGHT.md](docs/DSI_TWILIGHT.md)** |
| add an **animated 3D character** to a game that has none | **[docs/ADD_3D_MODELS.md](docs/ADD_3D_MODELS.md)** |
| know which programs I need for testing and where to get them | **[docs/TEST_TOOLS.md](docs/TEST_TOOLS.md)** |
| use the ready-made characters | [scenes/](scenes/README.md) (copy and done) |
| get the 3D models themselves | [models/](models/CREDITS.md) (with authors and licences) |
| **help** with code, characters, tests or translations | **[CONTRIBUTING.md](CONTRIBUTING.md)** |
| let my AI work here | [AGENTS.md](AGENTS.md) (Codex, Cursor, Copilot and others read it by themselves; `CLAUDE.md` and `GEMINI.md` point to it) |

---

## Contents

1. [Features](#features)
2. [Important warnings](#important-warnings)
3. [Installing with an AI assistant (for users)](#installing-with-an-ai-assistant-for-users)
4. [Instructions for the AI](#instructions-for-the-ai)
5. [How it works (architecture)](#how-it-works-architecture)
6. [SD card layout and file names](#sd-card-layout-and-file-names)
7. [Adding games and artwork](#adding-games-and-artwork)
8. [Changing the menu language](#changing-the-menu-language)
9. [Build environment](#build-environment)
10. [Testing with melonDS](#testing-with-melonds)
11. [Controls](#controls)
12. [Troubleshooting and lessons learned](#troubleshooting-and-lessons-learned)
13. [Source files](#source-files)
14. [Contributing](#contributing)
15. [Credits and licenses](#credits-and-licenses)

---

## Features

- **Bottom screen (touch):** a 3D carousel of cartridges.
  - DS cards look like real DS game cards. The label comes from a photo of the real card: NINTENDO DS band, ESRB,
    Nintendo seal, `NTR-XXXX-USA` code.
  - Games without a card photo get a card built from their cover art in the same layout.
  - GBA games sit in a grey GBA shell, GB games in a Game Boy shell.
  - Cartridges reflect on the floor and the selected one floats gently.
- **Top screen (showcase):** the selected game's icon, title, publisher and save status, over a blurred version of its
  cover. Switching games fades smoothly.
- **3D characters:** many NDS games have their own animated scene next to the cartridge. The character comes in, moves while it
  waits and reacts when you touch it.
  - 20 scenes come with this repository, among them Giratina, Black Kyurem, Ho-Oh, Reshiram, Pikachu, Mario, Donkey Kong, Sonic,
    Kirby, Link and Woody.
  - **Your game is missing?** Find a free 3D model and give it to your AI: [docs/ADD_3D_MODELS.md](docs/ADD_3D_MODELS.md). Models with
    animations play them; models without a skeleton get one, so the result always moves.
- **Nintendo DSi:** the same menu also runs from the DSi's own SD card, in front of TWiLight Menu++:
  [docs/DSI_TWILIGHT.md](docs/DSI_TWILIGHT.md).
- **Sections:** `NDS`, `GBA`, `GB`. Switch with L/R or by tapping.
- **Boot:** a 4-second "Nintendo DS" animation. The SD card is read while it plays, so there is no white loading screen.
- **Brightness:** the 4 real backlight levels of the DS Lite (SELECT opens a small panel).
  - The level is set in the power chip and saved as `BRIGHT` in `YSMenu.ini`, so it should stay the same in games
    (not yet confirmed on every console / game).
  - The first DS model has no brightness control; the panel says so.
- **Last game:** the menu starts on the last game you launched. This is read from YSMenu's own `AUTO_BOOT` line; the
  menu writes no extra file to the card.
- **Performance:** every frame stays under 16.7 ms (60 FPS).
  - The top-screen page is drawn in 8 slices spread over several frames.
  - Text and background fade separately; only the changed rows are copied to the screen.
  - Images are loaded in the background while the menu is idle.

> The menu's on-screen text is currently **Turkish**. Your AI assistant asks which language you want and translates it; see
> [Changing the menu language](#changing-the-menu-language).

## Important warnings

- **This repository contains no games.** ROMs, save files (`.sav`), cover/card artwork and the cart's original
  firmware are **not included and must not be added**. Everyone uses their own cart's software and their own backups.
- **Always take a full backup before writing to the SD card.** `tools/sd/raw_backup.py` makes a sector-by-sector
  image.
- **Cheap or faulty USB card readers can corrupt the SD card.** In this project one reader wrote its own USB packets
  ("USBS/USBC") to the card instead of data and broke a folder and the file allocation table. Use a good reader.
- If Windows asks *"Do you want to scan and fix this drive?"*, **do not let it repair.** The repair (chkdsk) can delete
  save files. Back up first, then let your AI assistant inspect the card.

---

## Installing with an AI assistant (for users)

1. Install an AI coding assistant that can read files and run commands: **OpenAI Codex**, **Claude Code**, Gemini CLI, Cursor, ...
   Whichever you already use is fine.
2. Download this repository (green **Code** button → *Download ZIP*) and open the folder in it.
3. First let it get the test programs:
   > Read AGENTS.md and do step 0. Tell me what is missing and where it comes from, and install it after my yes.

   Which programs these are and how to install them yourself: [docs/TEST_TOOLS.md](docs/TEST_TOOLS.md).
4. Connect the SD card to the computer with a **good card reader**.
5. Then write:
   > Read README.md and set this menu up for my card.
6. It will ask you some questions (listed below). Answer them; it does the rest, shows you each step and asks for
   your approval.

If your assistant does something without asking or wants to skip the backup, stop it and point it to the
[safety rules](#1-safety-rules-always).

Have these ready:
- The **exact model name** printed on the cart. You can also take a photo.
- The cart's **currently working software** (the files in the root of the SD card). If the cart already works, they
  are on the SD card.
- Your console model (DS, DS Lite, DSi, 3DS).
- The language you want the menu in.

---

## Instructions for the AI

> This section is for the AI assistant that opens this repository (Codex, Claude, Gemini, Cursor, ...). Read
> [AGENTS.md](AGENTS.md) first and do its **step 0: get the test programs**. Then follow these steps, even if the user did not ask
> for them explicitly.

### 0. Ask the user before you start

Ask these one by one, in plain language. The user may not be technical; explain in one sentence why each question
matters. Keep notes of the answers.

1. **Menu language.** Which language: English, Turkish, something else? The current texts are Turkish; see
   [Changing the menu language](#changing-the-menu-language).
2. **Console model.** Original Nintendo DS, DS Lite, DSi or 3DS?
   - The menu was written for DS and DS Lite.
   - DSi with TWiLight Menu++ on its own SD card, no flashcart: use [docs/DSI_TWILIGHT.md](docs/DSI_TWILIGHT.md) instead of
     the steps below.
   - On DSi/3DS the flashcart runs in DS mode. Brightness and backlight may behave differently; say so before
     installing.
3. **Cart model.** What exactly is printed on the cart? Ask for a photo. Examples: "R4 Upgrade Revolution for DS
   (NDSL/NDS)", "R4i Gold 3DS", "R4i-SDHC", "Acekard 2i", "DSTT".
   - The label may not reflect the real hardware; clones with the same label run different kernels.
   - Work out which software (kernel) it runs from the files in the SD card root:
     - `R4.dat` + `TTMenu/` + `TTMenu.dat` → YSMenu-based.
     - `_wfwd/` → Wood R4.
     - `__rpg/` → AKAIO.
     - `_DS_MENU.DAT` → original R4 kernel.
4. **Does the cart have its original working software?**
   - Does the cart currently boot into its normal menu? This install goes **on top of** that software. NDS games are
     still launched by it; our menu sits in front of it.
   - If not, or if the card is empty: find the right kernel for the model together with the user (the cart maker's
     site or well-known archives). Ask the user to download it and approve it.
5. **SD card.** How many GB, which file system? It must be FAT32. Are there game saves on it? If so, back up first.
6. **Card reader.** Which reader is the card in? If it is an unknown/cheap reader, explain the risk; see
   [Troubleshooting](#troubleshooting-and-lessons-learned).
7. **Games.** Which folders hold the NDS, GBA and GB/GBC games? Does the user want numbered names
   (`0001 - Game Title.nds`)? Always present renaming as a proposal for approval, and rename the `.sav` files along
   with their games.
8. **Look and feel.** Is the current design (real-card look, dark theme) fine, or do they want changes?

### 1. Safety rules (always)

- **First thing: a full raw backup:**
  ```
  set SD_DRIVE=F:
  python tools/sd/raw_backup.py card_backup.img
  ```
  If the reader stalls, the tool waits and retries. Do not write to the card until the backup is complete.
- **Never** write content into ROMs or `.sav` files. Only rename them, and only with the user's approval. Rename in
  two steps (temporary name first) so names cannot collide.
- Do not open large game files unnecessarily. Read the game code from the first 16 bytes of the ROM header (`0x0C`,
  4 bytes).
- After writing to the card, verify **bypassing the Windows cache**:
  `python tools/sd/verify_card.py <card_path> <local_file> ...`.
  The tool checks file contents, that both FAT copies match, every file's cluster chain, and traces of reader
  packets. Windows' `Get-FileHash` can come from the cache and is not enough on its own.
- After writing, flush the cache with `Write-VolumeCache -DriveLetter F` and have the user use "Safely Remove".
- Tell the user what you are about to write to the card before writing. Get approval unless the user explicitly said
  "write without asking".
- Do not run `chkdsk` or Windows repair. If something is wrong, take a backup first and investigate on the backup.

### 2. Set up the cart's boot chain

The path chosen for this project (YSMenu-based R4 clone):

```
DS boots → the cart runs R4.dat from the SD root
         → R4.dat = TWiLight Menu++ "Autoboot" file (the one for this cart model)
         → fat:/_nds/TWiLightMenu/main.srldr runs = THIS MENU
When an NDS game is chosen:
         → the menu rewrites the AUTO_BOOT line in TTMenu/YSMenu.ini in place
         → fat:/_macro/ysmenu.dat (the cart's ORIGINAL R4.dat = YSMenu kernel) is run
         → YSMenu launches the game in AUTO_BOOT directly
```

Steps:
1. Copy the cart's **original** root `R4.dat` to `/_macro/ysmenu.dat`. This is the YSMenu kernel itself. Keep a
   separate backup of the original.
2. Put the matching `R4.dat` (and any files next to it) from the TWiLight Menu++ release's `Autoboot/<cart model>/`
   folder in the SD root.
   - In this project the `Autoboot/R4i-SDHC/` files worked.
   - For another cart, first look it up in TWiLight's "Flashcard users" docs. Choose the right file together with the
     user.
3. Append this line to the end of `TTMenu/YSMenu.ini` **once**: `;MACRO_PAD` + 300 spaces + CRLF.
   - When the menu changes the `AUTO_BOOT` value it takes the length difference out of this line, so the file size
     stays the same. The file is written in place (`r+b`) and the file allocation table (FAT) is never touched.
   - If `YSMenu.ini` has no `AUTO_BOOT=` line, add one together with the user first.
4. Build the menu and copy it as `main.srldr`: `/_nds/TWiLightMenu/main.srldr`.
5. For GBA: `/_nds/GBARunner2_arm7dldi_ds.nds`. This is GBARunner2's DS (arm7 DLDI) build; it also needs a GBA BIOS,
   see the GBARunner2 docs.
6. For GB/GBC: `/_nds/TWiLightMenu/emulators/gameyob.nds` (from the TWiLight Menu++ package).

**If the cart is not YSMenu-based:** NDS games are launched differently. Options:
- an "auto boot" setting of the cart's own kernel;
- TWiLight Menu++'s nds-bootstrap;
- the kernel accepting the ROM path through argv.

Find out by testing on the user's cart. Adapt `launchGame()` and `setAutoBoot()` accordingly.
The settings are the `#define`s at the top of `source/_part1.txt`:

```c
#define NDS_DIR         "fat:/01 - Games"
#define GBA_DIR         "fat:/GBA/gba"
#define GB_DIR          "fat:/GB"
#define GB_DIR2         "fat:/GBA"      // .gb/.gbc files in the GBA folder are listed too
#define LABEL_DIR       "fat:/_macro/labels"
#define YSMENU_KERNEL   "fat:/_macro/ysmenu.dat"
#define YSMENU_INI      "fat:/TTMenu/YSMenu.ini"
#define GBAR2_A7        "fat:/_nds/GBARunner2_arm7dldi_ds.nds"
#define GAMEYOB         "fat:/_nds/TWiLightMenu/emulators/gameyob.nds"
```

### 3. Generate artwork, build, test, install

**First prepare two template images.** They are not in the repository for copyright reasons, but `make_assets.py`
needs them:

| File | What | Where from |
|---|---|---|
| `tools/carts/AD3P.png` | DS card shell and white "NINTENDO DS" band template (Nintendogs card) | `https://art.gametdb.com/ds/cart/EN/AD3P.png` |
| `tools/photos/gba_cart.png` | GBA cartridge shell (the label area is cut out, so any GBA game works) | A flat front photo the user takes, or a product photo the user approves (~400×240, white background) |

Ask the user for permission before downloading. For a first test without any photo, `python tools/test/placeholder_art.py` draws
neutral replacements; delete `tools/carts/AD3P.png` and `tools/photos/gba_cart.png` again before you put the real pictures in.

Then, in order (Windows, project root; `F:` is the user's SD drive):

```
python tools/make_assets.py . "F:/GBA/gba;F:/GB"            # fonts, shells, GBA/GB labels -> source/assets.c/.h
python tools/nds_labels.py . "F:/01 - Games"                 # NDS card labels -> sdroot/_macro/labels
python tools/hero.py . "F:/01 - Games" "F:/GBA/gba" "F:/GB"  # old top-screen backgrounds (.bgb, fallback)
python tools/card_faces.py . "F:/01 - Games" "F:/GBA/gba;F:/GBA;F:/GB"  # sharp cartridge faces (.crd) + backgrounds (.bg2)
python tools/assemble_dual.py                                # source/*.txt parts -> source/main.c
wsl bash ./build.sh                                          # build with BlocksDS -> dualDS.nds (Linux/macOS: bash ./build.sh)
```

Then:
- Test in melonDS ([Testing with melonDS](#testing-with-melonds)), show the user screenshots, get approval.
- Install:
  - `dualDS.nds` → `SD:/_nds/TWiLightMenu/main.srldr`
  - `sdroot/_macro/labels/*` → `SD:/_macro/labels/`
  - `sdroot/_macro/hero/*.bg2` → `SD:/_macro/hero/`
  - `sdroot/_macro/cards/*.crd` → `SD:/_macro/cards/`
  - `scenes/*.scn` (ready-made characters) and `sdroot/_macro/scenes/*.scn` (your own) → `SD:/_macro/scenes/`
- Verify with `tools/sd/verify_card.py`.

### 4. Way of working (this worked well in this project)

- **Show** every visual change to the user first: a melonDS screenshot or a preview PNG.
- If the user does not like a design, produce 3–4 options side by side and let them choose.
- Measure performance, don't guess: `tools/test/make_bench.py` builds a copy that shows frame times on screen.
- Write only changed files to the card. Verify each write with a raw read.

---

## How it works (architecture)

| Part | Role |
|---|---|
| **Bottom screen** (main engine, 3D) | Cartridge carousel: GL2D + videoGL. Each cartridge = shell texture + label texture. `lcdMainOnBottom()` puts the 3D engine on the bottom screen. |
| **Top screen** (sub engine, 16-bit bitmap) | The showcase page is drawn by the CPU (`fb[]`). A new page is drawn into a second layer in 8 stages, then slides in over a cross-faded background. |
| **Launching NDS** | `AUTO_BOOT` in `YSMenu.ini` is updated in place, then `ysmenu.dat` (the cart's original kernel) is run with `runNdsFile`. |
| **Launching GBA / GB** | `runNdsFile(emulator, {emulator, rom})`: GBARunner2 / GameYob take the ROM path from argv. |
| **Boot** | The screens go black immediately. Reading the card (`bootWork`) is spread over the boot animation's frames: file list → 2 games' titles/icons per frame → 2 labels per frame. |
| **Memory** | VRAM A+B+D = 384 KB for textures. Fonts and shells ~177 KB. An NDS label is 64×64 (4 KB), a GBA/GB label 128×64 (8 KB). At most `MAX_LABELS` (48) labels. The rest holds 3 sharp 256×128 faces (centre and both neighbours), swapped 8 KB per VBlank. |
| **Files read** | The menu **never writes** to the card. The only exceptions are the `AUTO_BOOT` and `BRIGHT` values in `YSMenu.ini`, written in place at the same size. |

File formats:
- **`.lbl`:** 512-byte palette (256 × RGB15) + 8192 bytes of pixels (128×64, row length 128). For NDS the top-left 64×64
  is used.
- **`.bg2`:** 128×96 RGB15 blurred, darkened, dithered background; shown at 2× with smoothing.
- **`.bgb`:** older background format, used when there is no `.bg2`.
- **`.crd`:** sharp cartridge face: 512-byte palette + 256×128 pixels. Optional; without it the `.lbl` label is used.
- **`.scn`:** animated 3D character: textures, skeleton, movements, triangle strips. At most 600 KB. Written by `tools/cast.py` and
  `tools/add_model.py`.
- **`.hrb`:** Large cover left over from an older version; no longer read.

## SD card layout and file names

```
SD:/
├── R4.dat                       # TWiLight Autoboot (starts the menu)
├── TTMenu.dat, TTMenu/          # the cart's YSMenu files (YSMenu.ini is here)
├── 01 - Games/                  # NDS games
│   ├── 0002 - Pokemon Platinum Version.nds
│   ├── 0002 - Pokemon Platinum Version.sav
│   └── ...
├── GBA/gba/                     # GBA games
│   ├── 0000-------Pokemon----------.gba   # a file with "---" = section separator (not a game)
│   ├── 0001- Pokemon Fire Red Version.gba
│   └── ...
├── GB/                          # GB / GBC games
│   └── Tetris.gb
├── _macro/
│   ├── ysmenu.dat               # the cart's original R4.dat (YSMenu kernel)
│   ├── labels/                  # cartridge labels (.lbl)
│   ├── cards/                   # sharp cartridge faces (.crd)
│   ├── scenes/                  # animated 3D characters (.scn)
│   └── hero/                    # top-screen backgrounds (.bg2, .bgb)
└── _nds/
    ├── GBARunner2_arm7dldi_ds.nds
    └── TWiLightMenu/
        ├── main.srldr           # THIS MENU (dualDS.nds)
        └── emulators/gameyob.nds
```

Rules:
- **Order follows the file name.** Numbered names (`0001 - …`) keep things in order. Number games of the same series
  next to each other (e.g. all Pokémon games 0002–0006).
- **Displayed title:** for NDS it comes from the game's own title (ROM banner), for GBA/GB from the file name. The
  leading number and dashes are stripped from the file name.
- **Label matching:**
  - An NDS label matches the file name itself: `0011 - Mario Kart DS.nds` → `0011 - Mario Kart DS.lbl`.
  - A GBA/GB label matches the cleaned title: `0001- Pokemon Fire Red Version.gba` → `Pokemon Fire Red Version.lbl`.
- **When you rename a game file,** rename its `.sav`, `.lbl` and `.bgb` too. Also update `tools/nds_codes.json` and the
  `AUTO_BOOT` line in `YSMenu.ini` (keeping the same length).

## Adding games and artwork

### NDS game

1. Put the ROM in `01 - Games/` with a numbered name.
2. Find the game code: the 4 letters at offset `0x0C` in the ROM header (e.g. `AMCE`). The AI does this by reading only
   the first 16 bytes.
3. Add it to `tools/nds_codes.json`: `"0011 - Mario Kart DS.nds": "AMCE"`.
4. Download the artwork (GameTDB):
   - **Real card photo:** `https://art.gametdb.com/ds/cart/US/<CODE>.png` → `tools/carts/<CODE>.png`
   - **Cover:** `https://art.gametdb.com/ds/coverM/US/<CODE>.jpg` → `tools/covers/<CODE>.jpg`
   - If `US` is missing, try `EN` or `EU`. The last letter of the code is the region: `E` USA, `P` Europe, `J` Japan.
5. Run `python tools/nds_labels.py . "F:/01 - Games"` and `python tools/hero.py ...`.

How the label is chosen:
- **If** `tools/carts/<CODE>.png` exists, the label is cut from the real card photo. This gives the best result.
- **Otherwise** a label is generated in the same layout: white top band and logo, cover art, ESRB / Nintendo / seal,
  `NTR-CODE-USA`.
- For games whose logo is at the bottom of the cover (where it would sit under the ESRB box or seal), add the code to
  the `FIT` and `BOTTOM` sets in `nds_labels.py`. The art is shrunk and moved up; the sides are filled with a blurred
  background.
- Preview: `python tools/preview_all.py .` → `tools/_all.png`. Show this to the user.

### 3D character for a game

Copy the ready-made ones from [scenes/](scenes/README.md), or add your own free model:
[docs/ADD_3D_MODELS.md](docs/ADD_3D_MODELS.md). Short form: `python tools/add_model.py add model.glb --name yoshi --code AYW --theme hills`.

### GBA / GB game

Labels are made from cartridge **photos**. Add a line to the `PHOTO` dictionary in `tools/make_assets.py`:

```python
"mario kart super circuit": ("photos/8.png", ("compose", 60, 30, 408, 138, 1.04, 175, 135, 345, 200), [...]),
"tetris": ("tetris_cart_photo.png", ("crop", 72, 122, 268, 306), []),
```

- **Key:** the start of the game's cleaned title, lower case.
- **Crop modes:**
  - `crop`: crops directly.
  - `fit`: fits the whole image.
  - `focus`: takes the area around a focus box.
  - `compose`: places the logo on a clean background.
- **Erase list:** covers small leftovers such as ESRB or the seal with the surrounding colour.
- **Without a photo,** a drawn label is generated from the `ART` dictionary (colours and title).
- Then run `python tools/make_assets.py . "F:/GBA/gba;F:/GB"` and `hero.py`, and rebuild the menu (the GBA/GB shells
  live in `assets.c`).

The user can photograph their own cartridge: flat, in good light, with the whole label visible. The AI adjusts the
crop coordinates by looking at the photo and shows a preview.

## Changing the menu language

The texts are in the code:
- `source/_ui_dual.txt`: section names (`tabLong`), hints, warnings, "Kayıt var" (save present), day/month names
  (`gun[]`, `ay[]`).
- `source/_part3.txt`: boot and error screens.

Find the strings with Turkish characters (`çğıöşü`) using `grep`; have the user approve the translation list.

The font only contains the characters in the `CHARS` list in `tools/make_assets.py`:

```python
CHARS = [chr(c) for c in range(32, 127)] + list("ÇĞİÖŞÜçğıöşü•éÉèêëáàâäíìîïóòôúùûñ™®©")
```

- Add the special letters of the new language (e.g. `ßäöü`, `ąęłńśźż`, `ãõç`) here and run `make_assets.py` again.
- Large character sets such as Japanese or Chinese do not fit this bitmap font approach. Tell the user.
- The bitmap font is generated from Segoe UI on Windows (`C:/Windows/Fonts`). On Linux/macOS, switch to an open font
  (e.g. Noto Sans).

## Build environment

All programs with download addresses and step-by-step installation: **[docs/TEST_TOOLS.md](docs/TEST_TOOLS.md)**.
What is missing on this computer: `python tools/test/check_tools.py`.

- **BlocksDS** (on Windows inside WSL/Ubuntu): `/opt/blocksds/core`, toolchain in `/opt/wonderful`.
- **Python 3.10+** and `python -m pip install -r requirements.txt`. The menu itself needs only Pillow and NumPy; the other packages are
  for the 3D tools.
- `build.sh`:
  - usage: `build.sh [name]` (default name `dualDS`);
  - copies the project to its own temporary folder;
  - builds `bootloader/` (nds-bootloader, GPL) and turns `load.bin` into a C array;
  - builds `arm7/` and the main program;
  - puts `dualDS.nds` in the project root.
- `source/main.c` is not edited by hand. `tools/assemble_dual.py` generates it from the `source/_*.txt` parts and adds the
  characters from `models/custom/`.
- `source/assets.c/.h` are generated files too (`make_assets.py`).

## Testing with melonDS

No game and no SD card needed. The full guide is in [docs/TEST_TOOLS.md](docs/TEST_TOOLS.md).

```
python tools/test/make_test_card.py       # pretend SD card with dummy games
python tools/test/run_menu.py             # starts melonDS and saves pictures in test_shots/
python tools/test/run_menu.py --keep      # the same, but melonDS stays open for you to click around
python tools/test/make_bench.py 0         # a copy of the menu that measures frame times
```

- If there are no cartridge pictures yet, `tools/test/placeholder_art.py` draws neutral ones. Use your own artwork for the real card.
- Launching a game needs the cart's own software, so it can only be tested on the real console.

## Controls

| Button / touch | Action |
|---|---|
| ◀ ▶ (or swipe) | Select game |
| A / tap the middle card | Launch game |
| L / R / tabs at the top | NDS – GBA – GB section |
| START | Open YSMenu (the cart's own menu) |
| SELECT | Brightness panel (◀ ▶ or touch to change; SELECT / A / B closes) |

## Troubleshooting and lessons learned

- **`fat:/_nds/TWiLightMenu/main.srldr not found`:** the file is missing or the folder record is corrupt.
  1. Take a backup with `raw_backup.py`.
  2. Inspect with `verify_card.py`.
  - In this project a faulty reader had written USB packets ("USBS…") into the folder's directory cluster and into two
    FAT sectors.
  - Fix: the overwritten FAT sectors were recomputed from the contiguous file chains, the directory was rewritten as an
    empty directory, the files were copied again, the two FAT copies were synced and orphaned clusters were freed.
  - Everything was first tried on a copy of the backup, then applied to the card.
- **The reader fails on large reads (errno 22):** read in 64 KB pieces; on error wait and reopen the device
  (`raw_backup.py` does this).
- **Windows says "Warning / Dirty":** the dirty flag in byte `0x41` of the boot sector. It can be cleared once the card
  has been verified. Do not run chkdsk blindly.
- **The menu stutters:** measure the frame time with `tools/test/make_bench.py`. Common causes:
  - drawing the whole top screen in a single frame;
  - slow per-pixel colour blending;
  - reading many files at boot.
- **Some games have blank labels:** VRAM may be full. Check the label count and `MAX_LABELS`.
- **A new game has no label:** was it added to `nds_codes.json`? Does the label name exactly match the game's file
  name?

## Source files

| File | Contents |
|---|---|
| `source/_part1.txt` | Settings, colours, `Game` struct |
| `source/_io_dual.txt` | Card reading: game scan, NDS banner, label and background loading |
| `source/_part3.txt` | 3D cartridge drawing, floor/reflection, boot animation |
| `source/_boss.txt`, `source/_gira.txt` | Special 3D scene for Pokémon Platinum: Giratina rises out of its shadow. Model: [Giratina](https://sketchfab.com/3d-models/giratina-9cb181a7b6ff4c9cb94e5757315f2806) by [nguyenlouis32](https://sketchfab.com/nguyenlouis32), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (simplified and re-textured; uses the file's own skeleton; the file has no animation, so the movements are written in `tools/golge.py`). |
| `tools/glbclip.py` (`dense`) | Donkey Kong scene. Model: [Donkey Kong](https://sketchfab.com/3d-models/donkey-kong-6c5b343d60cd47e1b3075c58793f01de) by [Maneo](https://sketchfab.com/Majroeo), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (2 million triangles reduced to about 1,750 and re-textured; the file has no skeleton, so the rig and the gorilla movements are made in `tools/goril.py`). |
| `source/_hooh.txt`, `tools/hooh.py` | Special 3D scene for Pokémon HeartGold; generates `source/hooh.h` (model made in code by this project). `tools/mesh.py` holds the helpers both models share |
| `source/_glb.txt`, `tools/glb2nds.py` | Shows a ready-made GLB model next to Pokémon Black. The script reduces the model, bakes its colours into `source/reshiram.h` and keeps the file's own skeleton weights, which drive the wing, head, jaw and tail animation. Model: [Reshiram](https://sketchfab.com/3d-models/reshiram-d4736ce401024480a600d878907e5755) - [nguyenlouis32](https://sketchfab.com/nguyenlouis32), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/); simplified for the DS |
| `source/_pika.txt`, `tools/glb2nds.py` (skin), `tools/gltfanim.py`, `tools/pikachu_anim.py` | Shows a ready-made GLB model next to Pokémon Mystery Dungeon. In `skin` mode the script keeps the file's own skeleton and its 'Idle' and 'Jump' animations (bone matrices, 30 per second), turns the textured face into coloured triangles and bakes the light; the menu adds the head movement on the head bone. Model: [Pikachu](https://sketchfab.com/3d-models/pikachu-37c740f674cd4719a1d1d2970bbe8c30) - [Raghav Gupta](https://sketchfab.com/raghav-wd), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/); simplified for the DS |
| `source/_link.txt`, `source/_st.txt`, `tools/zelda.py` | Zelda scenes on the same engine as the other characters. Phantom Hourglass: Link runs along the beach, rolls, looks at the cartridge and swings his sword. Spirit Tracks: engineer Link drives the Spirit Train in, brakes, waves; touching blows the whistle and fires the cannon car. **The Spirit Tracks models are not included** (their licence does not allow it), see [models/CREDITS.md](models/CREDITS.md). |
| `tools/glbclip.py` | Pokémon Black 2 has its own scene, separate from Black: Black Kyurem under an aurora, with ice mountains and falling snow; touch it and it roars while ice bursts from the ground. The mesh, textures and animations come from the model file itself, reduced to 20 bones for the DS. Model: [Black Kyurem](https://sketchfab.com/3d-models/black-kyurem-1d41e1a1d3e24b3b8789e659f994c237) by [Mariokart07](https://sketchfab.com/Mariokart07), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (simplified and re-textured). The character belongs to Nintendo / Game Freak. |
| `source/_ch.txt`, `tools/cast.py`, `tools/castsrc.py`, `tools/charrig.py`, `tools/chartex.py` | Character scenes. The models keep their real textures (re-baked with ambient occlusion into a 256x128, 256-colour atlas); skeleton and lighting run on the 3D hardware (matrix stack, triangle strips, DMA), with hardware anti-aliasing and outlines. `python tools/cast.py all` writes one `sdroot/_macro/scenes/<name>.scn` per scene; the menu streams it from the card when a game is selected. Needs the packages in `requirements.txt`; the source models are in `models/`. |
| `tools/add_model.py`, `tools/glbany.py` | Adds any free GLB model as an animated character: finds its animations, writes missing ones, adds a skeleton if there is none. Guide: [docs/ADD_3D_MODELS.md](docs/ADD_3D_MODELS.md) |
| `tools/test/` | Test tools: missing programs, test card, emulator pictures, speed. Guide: [docs/TEST_TOOLS.md](docs/TEST_TOOLS.md) |
| `models/`, `scenes/` | Source models and finished scenes. Authors and licences: [models/CREDITS.md](models/CREDITS.md) |
| `source/_ui_dual.txt` | Top-screen showcase, menu loop, game launching, `main()` |
| `tools/make_assets.py` | Fonts, logo, cartridge shells, GBA/GB labels |
| `tools/nds_labels.py` | NDS card labels (from a real card photo or the cover) |
| `tools/card_faces.py` | Sharp cartridge faces and top-screen backgrounds |
| `tools/hero.py` | Old top-screen backgrounds (fallback) |
| `tools/assemble_dual.py` | Joins the parts into `main.c` |
| `tools/preview_all.py` | Preview sheet of all NDS cards |
| `tools/sd/raw_backup.py` | Raw backup of the SD card (read-only) |
| `tools/sd/verify_card.py` | Verification by reading raw from the card |
| `bootloader/`, `arm7/` | NDS file launcher (nds-bootloader) and ARM7 code |

## Contributing

Contributions are welcome: bug reports, results from real consoles, new 3D characters, translations and code.
Read [CONTRIBUTING.md](CONTRIBUTING.md), ask in [Discussions](../../discussions), or pick an issue labelled
[`good first issue`](../../issues?q=is%3Aopen+label%3A%22good+first+issue%22).

## Credits and licenses

- [BlocksDS](https://github.com/blocksds/sdk): NDS development kit.
- [TWiLight Menu++](https://github.com/DS-Homebrew/TWiLightMenu): Autoboot files, the GameYob package, nds-bootloader.
- [GBARunner2](https://github.com/Gericom/GBARunner2): GBA games on DS.
- GameYob: GB/GBC emulator.
- YSMenu: the cart's kernel. **Not included** in this repository; it comes from the user's own cart.
- [GameTDB](https://www.gametdb.com): cover and card artwork. The artwork is downloaded by the user and is not
  included in this repository.
- **3D models:** made by Sketchfab authors and shared under CC BY 4.0. Everyone is named, with links and changes, in
  [models/CREDITS.md](models/CREDITS.md). The characters belong to their owners.
- [melonDS](https://melonds.kuribo64.net/): the emulator used for testing (not included).
- `bootloader/` and `COPYING`: GNU GPL v2.

Nintendo, Nintendo DS, Game Boy and the game titles are trademarks of their respective owners. This project is not
affiliated with Nintendo. Use it only with backups of games you legally own.
