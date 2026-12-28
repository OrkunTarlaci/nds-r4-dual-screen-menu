"""Builds a pretend SD card (folder test_card/) for the emulator. NO GAME IS NEEDED: every "game" is a 3 KB dummy that only
contains a game code, a title and a plain icon, so the menu shows its scene. It cannot be started.

  python tools/test/make_test_card.py              all games that have a scene + your added models
  python tools/test/make_test_card.py AYW CPU      only these game codes"""
import json, pathlib, re, shutil, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]; CARD = ROOT / "test_card"
BUILT_IN = [("CPU", "Platinum", 1), ("IPK", "HeartGold", 1), ("IRB", "Black", 1), ("C2S", "Mystery Dungeon", 1), ("AZE", "Phantom Hourglass", 1), ("ASM", "Mario 64", 1), ("A2D", "New Mario", 1), ("AMC", "Mario Kart", 1), ("CLJ", "Mario and Luigi", 1), ("ABU", "Donkey Kong", 1),
            ("AZW", "Wario", 1), ("AKW", "Kirby Squeak", 1), ("YKW", "Kirby Super Star", 1), ("ASC", "Sonic Rush", 1), ("VSO", "Sonic Classic", 1), ("BWB", "Garden Zombies", 1), ("ATR", "Blocks", 1), ("VT3", "Toys", 1), ("AD3", "Dogs", 1), ("TAT", "Adventure", 1), ("IRE", "Black 2", 1)]


def dummy(code, title, k):
    h = bytearray(512); h[0:12] = b"TESTDUMMY\0\0\0"; h[12:16] = (code + "E").encode(); struct.pack_into("<I", h, 0x68, 512); b = bytearray(0xA00); struct.pack_into("<H", b, 0, 1)
    c = [(24, 8, 6), (6, 18, 26), (8, 22, 8), (28, 22, 6), (20, 8, 24)][k % 5]; struct.pack_into("<HHH", b, 0x220, 0, c[0] | c[1] << 5 | c[2] << 10, 0x7FFF)
    for y in range(32):
        for x in range(32):
            v = 0 if (x in (0, 31) and y in (0, 31)) else 2 if 10 <= x < 22 and 10 <= y < 22 else 1; o = 0x20 + ((y // 8) * 4 + x // 8) * 32 + (y % 8) * 4 + (x % 8) // 2; b[o] |= v << (4 if x & 1 else 0)
    t = (title + "\nTest dummy").encode("utf-16-le")[:254]
    for i in range(6): b[0x240 + i * 256:0x240 + i * 256 + len(t)] = t
    return bytes(h + b)


def main():
    g = [(c, t) for c, t, _ in BUILT_IN]
    for p in sorted((ROOT / "models/custom").glob("*/scene.json")):
        d = json.loads(p.read_text(encoding="utf-8")); g = [(c, t) for c, t in g if c not in d["codes"]]; g[:0] = [(c, d["name"].replace("_", " ").title()) for c in d["codes"][:1]]
    if len(sys.argv) > 1:
        want = [a.upper()[:3] for a in sys.argv[1:]]; know = dict(g); g = [(w, know.get(w, "Test " + w)) for w in want]
        if not all(re.fullmatch("[A-Z0-9]{3}", w) for w in want): raise SystemExit("game codes have 3 or 4 letters/digits, e.g. AYW")
    if CARD.exists():
        if not (CARD / "THIS_IS_A_TEST_CARD.txt").exists(): raise SystemExit(f"{CARD} was not made by this script; move it away first")
        shutil.rmtree(CARD)
    for d in ("01 - Games", "GBA/gba", "GB", "TTMenu", "_macro/scenes", "_macro/labels", "_macro/cards", "_macro/hero"): (CARD / d).mkdir(parents=True)
    (CARD / "THIS_IS_A_TEST_CARD.txt").write_text("Made by tools/test/make_test_card.py. Safe to delete.\n"); fn = []
    for i, (c, t) in enumerate(g): fn.append(f"{i + 1:04} - {t}.nds"); (CARD / "01 - Games" / fn[-1]).write_bytes(dummy(c, t, i))
    (CARD / "TTMenu/YSMenu.ini").write_bytes(f"[YSMENU]\r\nBRIGHT=-1\r\nAUTO_BOOT=/01 - Games/{fn[0]}\r\n;MACRO_PAD{' ' * 300}\r\n".encode()); n = 0
    for d in (ROOT / "scenes", ROOT / "sdroot/_macro/scenes"):          # your own builds win over the ready-made ones
        for p in d.glob("*.scn"): shutil.copyfile(p, CARD / "_macro/scenes" / p.name)
    for s in ("labels", "cards", "hero"):
        for p in (ROOT / "sdroot/_macro" / s).glob("*"): shutil.copyfile(p, CARD / "_macro" / s / p.name)
    print(f"test_card/: {len(fn)} dummy games, {len(list((CARD / '_macro/scenes').glob('*.scn')))} scenes. First game: {fn[0]}")


if __name__ == "__main__": main()
