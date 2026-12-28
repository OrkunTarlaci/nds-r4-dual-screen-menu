# Instructions for AI coding assistants

This file is for **any** AI assistant that works in this repository: **OpenAI Codex**, Claude Code, Gemini CLI, Cursor, GitHub
Copilot, Windsurf, Aider and others. Nothing here depends on one particular AI. You need to be able to read and write files and
to run commands on the user's computer.

The user may not be technical. Talk to them in **their own language**, in plain words, one question at a time, and show pictures
instead of describing changes.

What the project is: a two-screen game menu for Nintendo DS flash cards (C, BlocksDS), with Python tools that prepare artwork and
turn 3D models into animated scenes.

---

## STEP 0 - your FIRST job: get the test programs

Do this before you change, build or promise anything. Without these programs you cannot check your own work.

1. Run:
   ```
   python tools/test/check_tools.py
   ```
   No Python yet? Install it first: <https://www.python.org/downloads/> (on Windows tick "Add python.exe to PATH").
2. It prints `OK` or `MISSING` for each program, with the official address. Show the user the list of missing programs (name, what
   it is for, where it comes from) and ask **once** whether you may download and install them.
3. After a yes, install them in this order. Exact steps for each system: [docs/TEST_TOOLS.md](docs/TEST_TOOLS.md).

   | Order | Program | What for | Official source |
   |---|---|---|---|
   | 1 | Python 3.10+ | all tools | <https://www.python.org/downloads/> |
   | 2 | Python packages | 3D conversion | `python -m pip install -r requirements.txt` |
   | 3 | WSL + Ubuntu (Windows only) | Linux inside Windows, for the compiler | <https://learn.microsoft.com/windows/wsl/install> |
   | 4 | BlocksDS | compiles the menu | <https://blocksds.skylyrac.net/docs/setup/> |
   | 5 | melonDS | DS emulator: shows the menu on the PC | <https://melonds.kuribo64.net/downloads.php> |
   | - | Blender (only if needed) | opens `.fbx`/`.blend`, repairs models | <https://www.blender.org/download/> |

   Use only these official pages, never a "download portal". Steps that need an administrator password or a restart are for the
   user: tell them exactly what to click.
4. Run `check_tools.py` again until it says *Everything needed is installed.*
5. Prove that the whole chain works. This needs **no game and no SD card**:
   ```
   python tools/test/placeholder_art.py
   python tools/make_assets.py .
   python tools/assemble_dual.py
   wsl bash ./build.sh                       (Linux/macOS: bash ./build.sh)
   python tools/test/make_test_card.py
   python tools/test/run_menu.py
   ```
   Open the pictures in `test_shots/`. You should see the menu with a cartridge and a moving 3D character. Show one to the user.

If something here fails, solve that first. Do not go on with an untested setup.

---

## What does the user want?

| The user says... | Do this |
|---|---|
| "Set this menu up for my card" | [README.md, "Instructions for the AI"](README.md#instructions-for-the-ai): ask the questions there, back up first, follow the steps |
| "Set this menu up on my DSi", "TWiLight Menu++" | [docs/DSI_TWILIGHT.md](docs/DSI_TWILIGHT.md) |
| "Add this 3D model", "I want a character for game X" | the section below, then [docs/ADD_3D_MODELS.md](docs/ADD_3D_MODELS.md) |
| "Change the design / the language" | [README.md](README.md), then test in melonDS |

## Adding a 3D model - the result must be ANIMATED

A model that only stands still is **not finished**. Every scene needs four movements:

| Name | When it plays | Length |
|---|---|---|
| `idle` | all the time (loop) | about 4 s |
| `run` | while the character comes in (loop) | about 1 s |
| `act` | when the user touches the character | at most 1.7 s |
| `act2` | now and then while waiting | about 2 to 3 s |

1. **Look:** `python tools/add_model.py info FILE.glb` prints size, licence, skeleton and animations.
2. **Licence:** if the file has none, ask the user for the page it came from. Tell the user when the licence forbids changes or
   sharing. Always fill in `credit`.
3. **Game code:** `python tools/add_model.py code "path/to/game.nds"` (reads 16 bytes, changes nothing).
4. **Add:** `python tools/add_model.py add FILE.glb --name NAME --code ABC --theme hills`. A figure with two arms and two legs but
   no skeleton: add `--body biped`.
5. **Look at the result yourself:** `models/custom/NAME/preview.png` (each row is one movement: idle, run, act, act2),
   `preview.gif` and `joints.png`. Check: right way up? facing the viewer? colours right? joints inside the limbs? nothing torn?
6. **Make the movements fit the character.** The automatic movements are a start. A dragon should roar and beat its wings, a car
   should not hop. Write `models/custom/NAME/moves.py` (template in the guide), then
   `python tools/add_model.py build NAME`. Repeat until it looks right.
7. **Test in the menu:** `assemble_dual.py`, build, `make_test_card.py ABC`, `run_menu.py`, look at `test_shots/`.
8. **Measure:** `python tools/test/make_bench.py 0`. Zero missed frames is required.
9. **Show the user** `preview.gif` and a menu picture. Only after their yes, copy to the SD card.

Do not edit C code for a new model: `assemble_dual.py` writes the needed lines from `scene.json`.

Hard limits: 1,700 triangles per character here (the DS draws 2,048 polygons per frame including background and cartridge),
24 bones, 256x128 texture with 255 colours, 600 KB per scene file.

---

## Rules that always apply

- **Never** write into ROM or save files (`.nds`, `.gba`, `.gb`, `.gbc`, `.sav`).
- Before the first write to a real SD card: full backup with `tools/sd/raw_backup.py`. Ask before every write. Read back and compare.
- Never run `chkdsk` or a Windows repair on the card.
- Never add games, saves, cover art, card photos or the flash card's own software to the repository.
- Publish a 3D model only if its licence allows it, with author, link and licence in `models/CREDITS.md`.
- `source/main.c` is generated. Edit `source/_*.txt`, then run `python tools/assemble_dual.py`.
- Measure speed, do not guess. Say honestly what you tested in the emulator and what is untested on a real console.
- Comments in the code are mostly Turkish. That is fine; write new ones in English or Turkish.
