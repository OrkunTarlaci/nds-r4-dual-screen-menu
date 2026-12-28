"""Neutral drawn cartridges, so the menu can be built and tested BEFORE any real card photos are there.
Writes tools/carts/AD3P.png and tools/photos/gba_cart.png - only if they do not exist yet; your own pictures are never overwritten.
For the real look replace them later (README, "Generate artwork"), then run make_assets.py again."""
import pathlib
from PIL import Image, ImageDraw, ImageFont

T = pathlib.Path(__file__).resolve().parents[1]


def font(n):
    for f in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default(n)


def ds(p):                                                              # dark card, white band on top of the label, plain picture area
    im = Image.new("RGBA", (400, 352), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((20, 6, 380, 346), 16, fill=(58, 60, 66, 255)); d.rounded_rectangle((28, 14, 372, 338), 12, fill=(74, 76, 84, 255))
    d.rectangle((62, 40, 338, 290), fill=(255, 255, 255, 255)); d.rectangle((66, 90, 334, 286), fill=(70, 120, 180, 255)); d.text((200, 65), "DUAL SCREEN", font=font(30), fill=(70, 70, 76, 255), anchor="mm"); im.save(p)


def gba(p):                                                             # grey cartridge; the label sits at (59, 71, 335, 215)
    im = Image.new("RGB", (395, 250), (255, 255, 255)); d = ImageDraw.Draw(im); d.rounded_rectangle((12, 10, 382, 240), 18, fill=(92, 92, 102)); d.rounded_rectangle((20, 18, 374, 58), 12, fill=(110, 110, 120)); d.rounded_rectangle((50, 62, 344, 224), 8, fill=(66, 66, 74)); d.rectangle((59, 71, 335, 215), fill=(120, 120, 130)); im.save(p)


if __name__ == "__main__":
    for n, f in (("carts/AD3P.png", ds), ("photos/gba_cart.png", gba)):
        p = T / n; p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists(): print("kept   ", p.name, "(already there)")
        else: f(p); print("drawn  ", p.name)
