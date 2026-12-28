# Add your own 3D characters - animated

**English | [Türkçe](ADD_3D_MODELS.tr.md)**

Your game has no 3D character yet? Find a **free 3D model**, give it to **your AI assistant** (OpenAI Codex, Claude Code, Gemini CLI,
Cursor, Copilot, ... any one that can edit files and run commands), and it puts the character into the menu, **moving**: it runs in,
breathes, looks around and reacts when you touch it.

![Six characters from this project](img/animations.gif)

**Contents:** [The short way](#the-short-way-let-your-ai-do-it) · [Finding a model](#1-find-a-free-model) · [Prompts to copy](#2-prompts-to-copy) ·
[How it works](#3-what-happens-three-cases) · [By hand](#4-doing-it-by-hand) · [scene.json](#5-all-settings-scenejson) · [Writing movements](#6-writing-movements-movespy) ·
[Test](#7-test-in-the-emulator) · [SD card](#8-copy-to-the-sd-card) · [Problems](#9-something-looks-wrong) · [Limits](#10-limits-of-the-ds) · [Sharing](#11-sharing-your-character)

---

## The short way: let your AI do it

1. **Download this project:** green **Code** button on GitHub → *Download ZIP* → unpack. (Or `git clone`.)
2. **Open the folder in your AI program.**
   - *Codex:* start it in this folder (app, editor extension or `codex` in a terminal). It reads `AGENTS.md` by itself.
   - *Claude Code:* open the folder. It reads `CLAUDE.md`, which points to the same instructions.
   - *Gemini CLI:* start `gemini` in the folder. It reads `GEMINI.md`, which points to the same instructions.
   - *Cursor, Copilot, Windsurf, others:* open the folder and begin with "Read AGENTS.md first."
   - A pure chat website without access to your files cannot do this: it cannot run the tools.
3. **First message - test programs:**
   > Read AGENTS.md and do step 0: check which test programs are missing, tell me where they come from, and install them after I say yes. Then show me a picture of the menu in the emulator.
4. **Find a free model** ([where?](#1-find-a-free-model)) and download it as **GLB**.
5. **Second message - your character:**
   > Read docs/ADD_3D_MODELS.md. Add the model C:\Users\me\Downloads\yoshi.glb for the game "D:\01 - Games\Yoshi.nds". It must be animated: idle, run in, a special move when I touch it, and one more move now and then. The movements should suit the character. Show me the preview before you copy anything to my SD card.
6. **Look at the preview** and say what you want different, in normal words: "bigger", "it should flap its wings", "the arms look broken".
7. **Say yes**, and it goes onto the SD card.

> Different AIs work differently well. The tools here do the hard part (shrinking, painting, skeleton, basic movements), so the AI mostly has to look, choose and improve.

---

## 1. Find a free model

| Site | Good to know |
|---|---|
| [Sketchfab](https://sketchfab.com/search?features=downloadable&type=models) | the largest choice. Filter **Downloadable**; for moving models also **Animated**. Needs a free account. Download as **glb** |
| [Quaternius](https://quaternius.com/) | many simple, animated characters, CC0 |
| [Kenney](https://kenney.nl/assets?q=3d) | simple game models, CC0 |
| [Poly Pizza](https://poly.pizza/) | small low-poly models, CC0 and CC BY |
| [OpenGameArt](https://opengameart.org/) | mixed; check each licence |

**The best model for the DS** has:

- [x] format **.glb** (best) or **.gltf**
- [x] its own **skeleton and animations** ("rigged", "animated"): the best movements with the least work
- [x] few triangles (500 to 20,000; more also works)
- [x] one character, no ground, stand or scenery
- [x] colours in a texture; glow and glass effects are lost
- [x] arms slightly away from the body, if it has no skeleton

**Check the licence** on the download page:

| Licence | Put it on your own card | Publish it |
|---|---|---|
| **CC0** / public domain | yes | yes |
| **CC BY** | yes | yes, with author, link, licence and changes |
| **CC BY-SA** | yes | yes, under the same licence |
| **CC BY-NC** | yes | only non-commercially |
| **CC BY-ND** | yes, privately | **no** changed versions, so not the finished scene |
| "Standard", "Editorial", none stated | ask the author | **no** |

Models of well-known characters: the character also belongs to its owner. Keep it free, private or clearly fan-made, and never sell it.

---

## 2. Prompts to copy

Replace the parts in CAPITALS. They work in any language and with any assistant.

**The model already has animations**
> Read docs/ADD_3D_MODELS.md. Add PATH\MODEL.glb for the game PATH\GAME.nds, name NAME. List all animations in the file. Choose the best ones for idle, run, act (at most 1.7 s) and act2, tell me your choice and show me the preview.

**The model has a skeleton but does not move**
> Read docs/ADD_3D_MODELS.md, section 6. Add PATH\MODEL.glb for the game PATH\GAME.nds, name NAME. The file has no animations: use its own skeleton and write moves.py so that it moves like a REAL ANIMAL OR CHARACTER. Idle: breathing and looking around. Act: DESCRIBE THE SPECIAL MOVE. Check preview.png yourself and improve it at least twice before you show me.

**The model is a plain statue (no skeleton)**
> Read docs/ADD_3D_MODELS.md. Add PATH\MODEL.glb with --body biped for the game PATH\GAME.nds, name NAME. Check joints.png: the red dots must sit in the shoulders, elbows, hands, hips, knees and feet. Correct them in scene.json until they do. Then write fitting movements in moves.py and show me the preview.

**I only know the game, please suggest models**
> I want an animated character for the game GAME TITLE. Suggest three free, downloadable models with a licence that allows changes. Give me link, author, licence, triangles and whether they are animated. Do not download anything yet.

**It works, but I do not like it**
> In models/custom/NAME: make it 20 % bigger, slower and heavier, let it stamp its foot when I touch it, and use the jungle theme. Show me before and after.

**Finish**
> Build the menu, test NAME in melonDS with the test card and with the speed test (missed frames must be 0). Then show me exactly which files go onto my SD card F: and wait for my yes. After copying, read the files back and compare.

---

## 3. What happens: three cases

`add_model.py` looks into the file and chooses by itself:

| Case | The file has... | What the tool does | Example here |
|---|---|---|---|
| **A** | skeleton **and** animations | plays the file's own animations; picks idle/run/act/act2 by their names; writes what is missing | Black Kyurem |
| **B** | skeleton, **no** animations | keeps the skeleton and writes movements for it: breathing, a wave through all bones, hopping, a jump with a turn, a little dance | Giratina |
| **C** | **no** skeleton | adds one: `spine` (whole body: hips, chest, head) or `--body biped` (15 bones with arms and legs, real running steps) | Donkey Kong, Woody |

So every model ends up animated, even a statue. With `moves.py` you then make the movements special.

In between the tool also:

- turns the model to 3 units high, feet on the ground;
- leaves out the inside-out "outline" layer of cartoon models (it would cover the colours);
- reduces the triangles in several ways and keeps the result closest to the original;
- repaints everything into one 256x128 picture with soft shadows;
- reduces the skeleton to at most 22 bones, the same left and right;
- keeps the character on the spot, so it does not walk out of the screen.

---

## 4. Doing it by hand

First install the programs: [TEST_TOOLS.md](TEST_TOOLS.md). All commands are for the project folder.

### Step 1 - look into the file

```
python tools/add_model.py info C:\Users\me\Downloads\yoshi.glb
```

It prints title, author, licence, triangles, materials, skeleton, animations, and which case it is.

### Step 2 - find the game code

```
python tools/add_model.py code "D:\01 - Games\Yoshi.nds"
```

Every DS game has a 4-letter code; the first three letters are the game, the fourth is the region. Use the first three, so it works for all languages. The ROM is only read.

### Step 3 - add it

```
python tools/add_model.py add C:\Users\me\Downloads\yoshi.glb --name yoshi --code AYW --theme hills
```

| Option | Meaning |
|---|---|
| `--name` | short name: a-z, 0-9, `_` |
| `--code` | one or more game codes. A code that already has a character gets yours instead |
| `--theme` | background: `castle` `hills` `race` `village` `jungle` `stage` `dreamland` `dreamland_night` `sunset` `coast` `garden` `bedroom` `park` `candy` `kitchen` `ice` |
| `--enter` | how it comes in: `run`, `walk`, `drive` (slides in and turns), `drop` (falls from above) |
| `--body biped` | figure with arms and legs, no skeleton in the file |
| `--turn 90` | the model looks sideways: turn it by this many degrees |
| `--up z` / `--up -z` | the model lies on its back / belly |
| `--idle` `--run` `--act` `--act2` | choose the animation yourself: part of its name, e.g. `--act roar` |
| `--skip` | materials to leave out, e.g. `--skip lightning ground` |
| `--triangles 1500` | more detail (standard 1300, at most 1700) |
| `--scale 0.8` | bigger (standard 0.66) |
| `--replace` | start again with the same name |

### Step 4 - look at the result

In `models/custom/yoshi/`:

- `preview.gif`: all four movements, one after the other;
- `preview.png`: the same as a picture, one row per movement;
- `joints.png`: the joints inside the body. For `biped` they must sit like this:

![Joints](img/joints_example.png)

If a joint is wrong, correct its numbers under `joints` in `scene.json` (x to the side, y up, z to the front; only the left side, the right one is mirrored). Then:

```
python tools/add_model.py build yoshi
```

![Result: a statue that now runs, jumps and waves](img/added_model.gif)

---

## 5. All settings: scene.json

After each change: `python tools/add_model.py build NAME`. For `codes`, `theme`, `enter`, `scale` and `face`, also run `assemble_dual.py` and build the menu again.

| Entry | Meaning |
|---|---|
| `name`, `file` | name of the scene, model file in the same folder |
| `codes` | game codes, 3 characters each: `["AYW"]` |
| `theme`, `enter` | background, way of coming in |
| `scale`, `face` | size in the menu; direction it looks in degrees (-28: slightly towards the cartridge) |
| `body` | `auto`, `spine`, `biped` |
| `turn`, `up` | turn or raise the model |
| `triangles` | detail, at most 1700 |
| `clips` | animations of the file: `{"idle": "Idle", "run": "Run", "act": "Roar", "act2": null}`. `null`: written movement instead |
| `bones` | choose the bones yourself, by the beginning of their names: `["Hips", "Spine", "Head", "Wing_L", "Wing_R"]` |
| `joints`, `radius` | biped: places of the joints; thickness of the limbs, e.g. `{"arm": 0.12, "leg": 0.16, "head": 0.6}` |
| `skip` | materials to leave out |
| `two_sided` | materials that must also be visible from behind (capes, hair, thin wings) |
| `keep_outline` | `true`: do not remove the outline layer |
| `face_detail` | share of the texture for the head (standard 1.5) |
| `shading` | strength of the painted shadows, 0 to 1 (standard 0.45) |
| `crease` | edges sharper than this angle stay sharp (standard 60) |
| `lively` | strength of the automatic movements (standard 1) |
| `credit` | author, link, licence |

---

## 6. Writing movements: moves.py

Put a file `moves.py` next to `scene.json`. Complete, tested examples: [moves_dragon.py](examples/moves_dragon.py) (with skeleton) and [moves_biped.py](examples/moves_biped.py) (arms and legs).

A movement is a function: it gets the time `t` in seconds and returns a **pose**.

```python
from charrig import *

def nod(t, T=1.7):
    rest = dict(root=(0, 0, 0), head=(0, 0, 0))
    down = dict(root=(0, -.1, 0), head=(25, 0, 0))
    return seq(t, [(0, rest), (.4, down, "out"), (.9, down), (T, rest, "io")])

CLIPS = {"act": (1.7, False, nod)}      # name: (seconds, loop?, function)
```

What you leave out of `CLIPS` keeps its automatic movement or the animation of the file. In case A your movement is played on top of the file's idle animation; `ON_IDLE = False` switches that off.

**Words for every body**

| Word | Meaning |
|---|---|
| `root=(x, y, z)` | moves the whole body; the character is 3 high |
| `yaw`, `flip`, `roll` | turns the whole body: around, forward, sideways (degrees; `yaw=360` is a full turn) |
| `sq` | squash and stretch: 0.8 flat, 1 normal, 1.15 stretched |
| `bone name=(forward, turn, sideways)` | bends this bone, in degrees. The names are printed by `build`; the head is always called `head` |

**Extra words for `biped`**

| Word | Meaning |
|---|---|
| `aL`, `aR` | upper arm: (angle, direction). Angle 0 down, 90 level, 180 up. Direction 0 to the side, 90 to the front, -90 to the back |
| `fL`, `fR` | forearm, the same way |
| `hL`, `hR` | hand (three angles) |
| `pL`, `pR` | foot: (x, y, z, toes up, turned out), measured from where it stands. The knee bends by itself |
| `hips`, `chest`, `head` | (forward, turn, sideways) |
| `air=1` | the feet leave the ground with the body (jump) |

**Helpers:** `seq` goes from pose to pose (`"io"` soft, `"in"` faster and faster, `"out"` slowing down, `"back"` a little too far and back, `"el"` springy) · `osc(t, 2)` swings between -1 and 1 twice per second · `win(t, a, b)` is 1 between a and b with soft edges · `add` adds, `over` replaces, `mix(a, b, k)` blends.

**What makes a movement look alive**

1. *Wind up first:* crouch before a jump, pull back before a punch.
2. *Different speeds:* slow wind-up, quick action, short pause, soft return.
3. *Follow through:* tail, ears and wings come a little later than the body (`osc(t, f, -.1)`, the next bone `-.2`).
4. *Weight:* a gorilla lands low and heavy, a bird hardly moves.
5. *Loops* need whole waves: with 4 seconds use `osc(t, 1/4)`, `osc(t, 2/4)`, `osc(t, 3/4)`.
6. `act` and `act2` begin and end in the resting pose.
7. Look at real videos of the animal or character.

Larger examples in this project: `tools/golge.py` (Giratina), `tools/goril.py` (gorilla), `tools/cast.py` (all others).

---

## 7. Test in the emulator

No game is needed: the test card contains a dummy with your code.

```
python tools/assemble_dual.py
wsl bash ./build.sh                          # Linux/macOS: bash ./build.sh
python tools/test/make_test_card.py AYW
python tools/test/run_menu.py --keep
```

The character comes in after about 2 seconds. Touch it (click) to see `act`; wait to see `act2`. Then the [speed test](TEST_TOOLS.md#measuring-the-speed): `k0` is required.

First time? Run `placeholder_art.py` and `make_assets.py` first, see [TEST_TOOLS.md](TEST_TOOLS.md#the-first-test-about-5-minutes-no-game-needed).

## 8. Copy to the SD card

> Back up the card first: [README, Important warnings](../README.md#important-warnings).
> Build with your real artwork, not with the drawn placeholder cartridges.

| File on the PC | On the SD card |
|---|---|
| `sdroot/_macro/scenes/yoshi.scn` | `/_macro/scenes/yoshi.scn` |
| `dualDS.nds` | `/_nds/TWiLightMenu/main.srldr` (new name!) |

Both are needed: the menu program knows which game gets which character. If you later change **only** the movements, copying the `.scn` file is enough.

---

## 9. Something looks wrong

| What you see | What to do |
|---|---|
| Lies on its back or belly | `--up z` or `--up -z` |
| Shows its side or back | `--turn 90`, `-90` or `180` |
| Very small, or something huge around it | leave out ground, stand or effects: `skip` |
| Parts missing from behind (cape, hair, wings) | add the material to `two_sided` |
| Everything dark or spotted | an outline layer: put its material into `skip` |
| Face unclear | `face_detail` 2 to 2.5, `triangles` 1600 |
| Holes or torn surfaces | higher `triangles`; or in Blender: *Merge by Distance*, *Recalculate Normals*, *Decimate* |
| Arms tear or stick to the body | correct `joints`; make `radius` smaller |
| Wrong animation | choose it: `clips` or `--act NAME` |
| Slides or jumps in a loop | choose a real loop animation ("Idle", "Walk_loop") |
| "This file is compressed" | open it in Blender, export as .glb without compression |
| `.fbx`, `.blend` | open it in Blender, export as .glb |
| Very furry or millions of triangles | works, but takes longer; see `dense()` in `tools/glbclip.py`, used for Donkey Kong |
| Only the background in the menu | `.scn` file missing on the card, or the menu was not built again |
| The old character still appears | run `assemble_dual.py`, build and copy the menu again |

## 10. Limits of the DS

| | Limit | Used here |
|---|---|---|
| Polygons per frame (everything together) | 2,048 | character up to 1,700 |
| Corners per frame | 6,144 | |
| Memory of the console | 4 MB | scene file up to 600 KB |
| Texture | small | 256x128, 255 colours |
| Bones | 24 | 22 |
| Speed | 60 pictures per second | 16.7 ms per picture |

One added character per game. Several characters in one scene, own backgrounds or special effects need C code: `chBack()`, `chFront()` and the table `chScene` in `source/_ch.txt`.

## 11. Sharing your character

Only with a licence that allows it (table in section 1).

1. Fill in `credit` in `scene.json` completely.
2. Add a line to `models/CREDITS.md`: title, author, link, licence, changes.
3. Git ignores `models/custom/` on purpose. Add your folder yourself: `git add -f models/custom/yoshi`.
4. Open a pull request with `preview.gif`.

Never include ROMs, saves, cover art or files ripped from a game.
