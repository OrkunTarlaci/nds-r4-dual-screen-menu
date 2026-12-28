# Contributing

**English | [Türkçe](CONTRIBUTING.tr.md)**

Thanks for wanting to help! Bug reports, test results from real hardware, new 3D characters, translations and code are all
welcome. You do not need to be an expert: you can also work with an AI assistant (Codex, Claude Code, Gemini CLI, Cursor,
Copilot...). Tell it: *"Read AGENTS.md and CONTRIBUTING.md, do step 0."*

## Ways to help

| You have... | Do this |
|---|---|
| found a bug | open a [bug report](../../issues/new?template=bug_report.yml) |
| a DS / DSi / flashcart we have not tested | open a [hardware report](../../issues/new?template=hardware_report.yml), "works" is useful too |
| an idea | open a [feature request](../../issues/new?template=feature_request.yml) or start a [discussion](../../discussions) |
| a game without a 3D character | follow [docs/ADD_3D_MODELS.md](docs/ADD_3D_MODELS.md) and send a pull request |
| a language you speak | translate the menu texts or the guides (see "Changing the menu language" in the README) |
| a question | ask in [Discussions](../../discussions) |

New here? Look at issues labelled [`good first issue`](../../issues?q=is%3Aopen+label%3A%22good+first+issue%22).

## Setting up

1. Fork the repository and clone your fork.
2. Install the test programs: `python tools/test/check_tools.py` lists what is missing. Details: [docs/TEST_TOOLS.md](docs/TEST_TOOLS.md).
3. Prove the chain works (no game and no SD card needed):
   ```
   python tools/test/placeholder_art.py
   python tools/make_assets.py .
   python tools/assemble_dual.py
   wsl bash ./build.sh                       (Linux/macOS: bash ./build.sh)
   python tools/test/make_test_card.py
   python tools/test/run_menu.py
   ```
   Pictures appear in `test_shots/`.

## Before you open a pull request

- [ ] It builds with BlocksDS without new warnings.
- [ ] You tested it in melonDS and looked at `test_shots/`.
- [ ] For anything that draws 3D: `python tools/test/make_bench.py 0` shows **0 missed frames**.
- [ ] You say clearly what you tested in the emulator and what on a real console.
- [ ] `source/main.c` is generated: you changed `source/_*.txt` and ran `python tools/assemble_dual.py`.
- [ ] New 3D model: licence allows sharing and changes; author, link and licence are in `models/CREDITS.md`.
- [ ] Docs updated in **both** languages (English and Turkish) where you changed behaviour. If you only speak one, say so and
      someone will translate.

Keep pull requests small: one feature or fix per pull request is much easier to review.

## Never add these

- Games or saves: `.nds`, `.gba`, `.gb`, `.gbc`, `.sav` files.
- Cover art, card photos, the flash card's own software (YSMenu and similar), BIOS or firmware files.
- 3D models ripped from games, or models whose licence does not allow sharing.
- Personal data (paths with your name, serial numbers of your console, photos of your SD card contents).

Pull requests with such files will be closed.

## Code style

- C (BlocksDS, ARM9/ARM7) and Python 3.10+.
- Comments may be in English or Turkish.
- Measure speed, do not guess. The DS draws at most 2,048 polygons and 6,144 vertices per frame.

## Licence

By contributing you agree that your contribution is released under the project's licence,
[GNU GPL v2](COPYING). 3D models keep their own licence, listed in `models/CREDITS.md`.

## Be kind

Be respectful and patient. Many people here are beginners. Harassment is not tolerated.
