# Nintendo DSi with TWiLight Menu++

**English | [Türkçe](DSI_TWILIGHT.tr.md)**

This version runs on a DSi **without a flashcart**. The console boots [TWiLight Menu++](https://github.com/DS-Homebrew/TWiLightMenu)
from its own SD card slot, and our two-screen 3D menu appears in place of TWiLight's "R4" theme. TWiLight stays installed and still
launches the games, so your saves and per-game settings stay where they are.

## Status

| | State |
|---|---|
| Menu, 3D cartridges and characters on a real DSi | works |
| Launching a DS game on a real DSi | works |
| GBA (GBARunner2) and GB/GBC (GameYob) | built in. GameYob was tested in melonDS; **GBA launching has not been confirmed yet** |
| 3DS, and TWiLight on a flashcart | code is there, **not tested on a console** |

Made and tested with TWiLight Menu++ v27.7.1.

## What you need

- A DSi that already starts TWiLight Menu++ through **Unlaunch**. If yours does not yet, follow <https://dsi.cfw.guide/> first.
- A NAND backup made while following that guide. Check that the file is **not 0 bytes**. This menu does not touch the NAND, but you
  want that backup anyway.
- The build programs: [TEST_TOOLS.md](TEST_TOOLS.md).
- Your own game backups. No games or artwork are included here.

## Folders on the SD card

```
SD:/
├── BOOT.NDS                       # TWiLight Menu++ (leave it alone)
├── roms/NDS/                      # DS games, saves in roms/NDS/saves/
├── roms/GBA/                      # GBA games
├── roms/GB/  roms/GBC/            # Game Boy games
├── _macro/                        # artwork for this menu
│   ├── labels/  cards/  hero/
│   └── scenes/                    # animated 3D characters
└── _nds/TWiLightMenu/
    ├── r4menu.srldr               # THIS MENU
    └── settings.ini               # THEME = 2
```

The folders are the `#define`s under `#ifdef TWILIGHT` at the top of `source/_part1.txt`. Subfolders are not searched.

## Installing

`E:` is the SD card in these examples.

1. Back up `_nds/TWiLightMenu/r4menu.srldr`, `_nds/TWiLightMenu/settings.ini` and your saves to the computer.
2. Prepare the artwork. The two template images are described in the
   [README](../README.md#3-generate-artwork-build-test-install); for a first try, `python tools/test/placeholder_art.py` draws
   neutral ones.
   ```
   python tools/make_assets.py . "E:/roms/GBA;E:/roms/GB"
   python tools/nds_labels.py . "E:/roms/NDS"
   python tools/card_faces.py . "E:/roms/NDS" "E:/roms/GBA;E:/roms/GB"
   ```
3. Build:
   ```
   python tools/assemble_dual.py
   wsl bash ./build.sh dualDSi "-DTWILIGHT"      (Linux/macOS: without "wsl")
   ```
4. Copy to the card:
   - `dualDSi.nds` → `E:/_nds/TWiLightMenu/r4menu.srldr`
   - `sdroot/_macro/*` → `E:/_macro/`
   - `scenes/*.scn` → `E:/_macro/scenes/`
5. In `E:/_nds/TWiLightMenu/settings.ini` change the existing `THEME = ...` line to `THEME = 2`. Change nothing else in that file.
   You can also pick the R4 theme in TWiLight's settings.
6. Read the files back, compare them, and eject the card safely.

After a TWiLight update, copy `r4menu.srldr` again; the update replaces it.

## Controls

| Button / touch | Action |
|---|---|
| ◀ ▶ or swipe | Select game |
| A or tap the middle cartridge | Launch |
| L / R or the tabs | NDS, GBA, GB |
| SELECT | TWiLight settings |
| START | TWiLight's own DSi menu |

The screens go dark for a moment when you launch something. The console restarts at that point, which is how TWiLight does it too.

## Going back

Hold **SELECT** while TWiLight starts. Its settings open; choose another **Theme**. To remove the menu completely, put your backup of
`r4menu.srldr` back.

## How it works

```
Unlaunch → BOOT.NDS → main.srldr (TWiLight) → THEME = 2 → r4menu.srldr = THIS MENU
A pressed → the menu writes the choice into settings.ini
          → warm restart through Unlaunch into main.srldr
          → TWiLight starts the "last played" game with nds-bootstrap
```

- TWiLight picks a menu program by `THEME`. Values 2 and 6 start `r4menu.srldr`, so replacing that one file is enough.
- **The choice** goes into the `[SRLOADER]` section: `ROM_PATH`, `LAUNCH_TYPE`, `HOMEBREW_BOOTSTRAP`, `HOMEBREW_ARG`,
  `PREVIOUS_USED_DEVICE`, `SLOT1_LAUNCHED`. All other lines are kept as they are.

  | What | `LAUNCH_TYPE` | Notes |
  |---|---|---|
  | DS game | 1 | `HOMEBREW_BOOTSTRAP = 0` |
  | Homebrew `.nds`, TWiLight settings, TWiLight's DSi menu | 2 | started directly |
  | GBA on a DSi | 1 | `HOMEBREW_BOOTSTRAP = 1`; the game path is written to `nds-bootstrap.ini` for GBARunner2 |
  | GBA on a flashcart | 17 | |
  | GB / GBC | 5 | GameYob |
- **"Start the last game"** is requested with bits 0 and 3 at `0x02000000` and `RSET` at `0x02000004`.
- **The restart** uses Unlaunch's `AutoLoadInfo` block at `0x02000800` (path in UTF-16, CRC16). Then ARM7 writes the power chip
  registers `0x70` and `0x11`.
- **Memory:** TWiLight keeps data in `0x02000000`-`0x02003FFF`, so `build.sh` links this version at `0x02004000`.
- **SD access on a DSi needs interrupts.** Do all file work before `irqDisable()`, otherwise the console hangs.
- The last selected game is remembered in `/_macro/last.txt`.

The code is in `source/_ui_dual.txt` (search for `TWILIGHT`), `source/_io_dual.txt` and `arm7/source/main.c`.

## Testing

melonDS in DS mode shows the menu and can follow it into TWiLight through the DLDI SD card image. It cannot test the restart through
Unlaunch or the DSi's own SD slot. Those need the real console.

- `BOOT.NDS` says "There is no SD card inserted" in DS mode. That is expected; start `dualDSi.nds` directly.
- Keep the test card below about 128 MB. BlocksDS `mkfatimg` crashed on larger folders here.

## For the AI assistant

- Follow the [safety rules](../README.md#1-safety-rules-always) and ask before writing to the card.
- Ask first: does TWiLight start on this DSi today? Which version? Is there a NAND backup, and is it larger than 0 bytes?
- Never write to the NAND, `BOOT.NDS`, ROMs or saves for this menu.
- Change only the `THEME` line in `settings.ini` and keep the CRLF line endings. GNU `sed` on Windows can rewrite all of them.
