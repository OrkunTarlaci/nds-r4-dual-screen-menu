"""Ortadaki kartusun net on yuzu ve ust ekran arka plani.

  sdroot/_macro/cards/<oyun>.crd  256x128, 256 renk (512 B palet + 32768 B): kabuk + etiket tek resimde
  sdroot/_macro/hero/<oyun>.bg2   128x96 RGB15, renk gecisleri noktalanmis, kenar karartmasi islenmis

DS'in 3B motoru dokulari yumusatmaz. Bu yuzden resim dikeyde ekrandaki satir sayisina birebir indirilir
(satir dusmez / tekrarlanmaz; doku satirlarinin kalani bos), yatayda ise ekran boyutunda sadelestirilip
256'ya yayilir: kartus hafifce donerken yazilar titremez.

Kullanim: python card_faces.py <proje> <NDS klasoru> <GBA klasoru;GB klasoru;...>"""
import json
import pathlib
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = pathlib.Path(sys.argv[1]).resolve()
NDS = pathlib.Path(sys.argv[2])
OTHER = [pathlib.Path(d) for d in sys.argv[3].split(";")]
sys.argv = [sys.argv[0], str(ROOT), str(NDS)]
sys.path.insert(0, str(ROOT / "tools"))
import make_assets as ma  # noqa: E402
import nds_labels as nl  # noqa: E402

ZOOM = 1.121                      # ortadaki kartusun ekrandaki buyutmesi (CART_S, CAM_F, CAM_D)
FW, FH = 256, 128


def rgb15_bytes(pal):
    return b"".join(ma.rgb15(pal[k * 3:k * 3 + 3]).to_bytes(2, "little") for k in range(len(pal) // 3))


def to_crd(face, body_w, body_h, logo=None):
    """face: RGBA, kartusun govde kutusu. body_*: ayni kutunun dusuk cozunurluklu dokudaki boyutu"""
    dw, rows = round(body_w * ZOOM * 1.2), round(body_h * ZOOM)          # rows: _part3 geoT[].hqV ile ayni
    pre = Image.new("RGBA", face.size, (90, 90, 96, 255))      # saydam kenarlarda koyu/parlak hale olmasin
    pre.alpha_composite(face)
    rgb = pre.convert("RGB").resize((dw, rows), Image.LANCZOS)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=0.8, percent=60, threshold=2)).resize((FW, rows), Image.BICUBIC)
    if logo:
        logo(rgb)
    a = face.getchannel("A").resize((FW, rows), Image.LANCZOS)
    q = rgb.quantize(colors=255, method=Image.Quantize.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE)
    pal = (q.getpalette() + [0] * 765)[:765]
    idx = np.zeros((FH, FW), dtype=np.uint8)
    idx[:rows] = np.where(np.asarray(a) <= 110, 0, np.asarray(q, dtype=np.uint16) + 1)
    out = struct.pack("<H", 0x7C1F) + rgb15_bytes(pal) + idx.tobytes()
    assert len(out) == 512 + FW * FH
    prev = q.convert("RGB").convert("RGBA")
    prev.putalpha(a.point(lambda v: 255 if v > 110 else 0))
    return out, prev.resize((round(body_w * ZOOM), rows), Image.NEAREST)


def ds_logo(rgb):
    """NINTENDO DS logosu: gercek yerinde ve boyutunda, ama satirlari ekran piksellerine tam oturtulmus.
    Fotograftaki ince cizgiler bu boyutta kayboldugu icin parca parca indirilip koyulastirilir."""
    src, card, lab, _, _ = ma.ds_template()
    raw = Image.open(ROOT / "tools" / "carts" / f"{ma.DS_TEMPLATE}.png").convert("RGBA")
    flat = Image.new("RGBA", raw.size, (255, 255, 255, 255))
    flat.alpha_composite(raw)
    g = np.asarray(flat.convert("L"), dtype=np.float32)
    y0, y1 = lab[1] + 5, ma.DS_ART_TOP - 3
    x0, x1 = lab[0] + 14, lab[2] - 14
    ink = g[y0:y1, x0:x1] < 120
    cols = np.where(ink.sum(0) >= 1)[0]
    left = cols[0]
    # DS harfleri: yuksekligi bandin yarisini gecen ilk/son koyu sutunlar
    h = ink.sum(0)
    span_ = np.array([(np.ptp(np.where(ink[:, c])[0]) + 1) if h[c] else 0 for c in range(ink.shape[1])])
    tall = np.where((span_ >= span_.max() * 0.85) & (h >= 6))[0]
    d0 = tall[0]
    d1 = tall[-1]
    rows_ds = np.where(ink[:, d0:d1 + 1].any(1))[0]
    rows_n = np.where(ink[:, left:left + (d0 - left) // 2].any(1))[0]
    sx, sy = FW / (card[2] - card[0]), rgb.height / (card[3] - card[1])
    X = lambda x: (x + x0 - card[0]) * sx
    Y = lambda y: (y + y0 - card[1]) * sy
    top = round(Y(rows_ds[0]))
    d = ImageDraw.Draw(rgb)
    white = (250, 250, 250)
    d.rectangle((round(X(left)) - 6, top - 3, round(X(cols[-1])) + 6, round(Y(rows_ds[-1])) + 2), fill=white)

    def piece(cx0, cx1, ry0, ry1, th, ty, gain):
        """fotograf parcasi -> tam th satir"""
        im = Image.fromarray((255 - g[y0 + ry0:y0 + ry1 + 1, x0 + cx0:x0 + cx1 + 1]).clip(0, 255).astype(np.uint8))
        w = round((cx1 - cx0 + 1) * sx)
        m = np.asarray(im.resize((w, th), Image.BOX), dtype=np.float32) * gain
        m = Image.fromarray(m.clip(0, 255).astype(np.uint8))
        rgb.paste((14, 14, 18), (round(X(cx0)), ty), m)

    nw = [c for c in cols if c < d0 - 1]
    # son harf O ile kareler ayni sutunlarda: yazi yalniz kendi satirlarindan alinir
    piece(d0, d1, rows_ds[0], rows_ds[-1], 8, top, 1.5)
    piece(left, nw[-1], rows_n[0], rows_n[-1], 5, top, 1.45)
    # logodaki alt kare: 1 piksel cizgi
    qx1 = round(X(d0)) - 3
    qx0 = qx1 - 11
    for r in (top + 5, top + 7):
        d.rectangle((qx0, r, qx1, r), fill=(120, 120, 126))
    d.rectangle((qx0, top + 5, qx0 + 2, top + 7), fill=(120, 120, 126))
    d.rectangle((qx1 - 2, top + 5, qx1, top + 7), fill=(120, 120, 126))


def nds_face(code):
    im = nl.full_card(code)
    return im.crop(ma.ds_template()[1]) if im else None


def soften(img, r, color):
    w, h = img.size
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    bg = Image.new("RGB", (w, h), color)
    bg.paste(img, (0, 0), m)
    return bg


def art(key, size):
    """GBA/GB etiketi istenen boyutta"""
    if key in ma.PHOTO and (ROOT / "tools" / ma.PHOTO[key][0]).exists():
        f, spec, erase = ma.PHOTO[key]
        return ma.photo_label(ROOT / "tools" / f, spec, size, erase, None)[1]
    return ma.make_label(key, True)[1].resize(size, Image.LANCZOS)


class _Null(ma.CWriter):
    def write(self):
        pass


ma.cartridge(_Null())            # yalniz geometri ve tam cozunurluklu kabuk icin


def gba_face(key):
    sh, mk, L = ma.GBA["hi"]
    im = sh.convert("RGBA")
    size = (L[2] - L[0], L[3] - L[1])
    im.paste(soften(art(key, size), 8, ma.GBA["recess"]), L[:2])
    im.putalpha(mk)
    return im


def gb_color(name, cgb):
    n = name.lower()
    for k, c in (("yellow", (31, 25, 3)), ("red version", (26, 5, 5)), ("blue version", (5, 10, 27)),
                 ("green version", (6, 20, 8)), ("gold", (27, 21, 6)), ("silver", (25, 25, 27)), ("crystal", (17, 24, 30))):
        if k in n:
            return c
    return (21, 21, 27) if cgb == 0xC0 else (6, 6, 8) if cgb == 0x80 else (20, 20, 21)


def gb_face(key, name, cgb):
    S = 4
    sh = ma.gb_shell(cgb == 0xC0).resize((128 * S, 128 * S))
    c = gb_color(name, cgb)
    r, g, b, a = sh.split()
    sh = Image.merge("RGBA", [ch.point(lambda v, k=k: v * k // 31) for ch, k in zip((r, g, b), c)] + [a])
    x, y, w, h = [v * S for v in ma.GBL]
    im = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    im.paste(sh, (0, 0))
    im.paste(art(key, (w, h)).convert("RGBA"), (x, y))
    t = ma._t
    return im.crop((int(t(23)) * S, int(t(12)) * S, (round(t(105)) + 1) * S, (round(t(112)) + 1) * S))


def backdrop(img):
    """bulanik kapak + ust/alt/sol karartma, 5 bit renge noktalanarak indirilir (bantlasma olmaz)"""
    w, h = 128, 96
    k = max(w / img.width, h / img.height)
    big = img.convert("RGB").resize((round(img.width * k) + 1, round(img.height * k) + 1), Image.LANCZOS)
    x0, y0 = (big.width - w) // 2, (big.height - h) // 2
    b = big.crop((x0, y0, x0 + w, y0 + h)).filter(ImageFilter.GaussianBlur(5))
    b = ImageEnhance.Color(b).enhance(1.35)
    f = np.asarray(b, dtype=np.float32) / 255
    lum = float((f @ [0.3, 0.59, 0.11]).mean())
    f *= min(0.62, 0.23 / max(lum, 0.05))                      # acik kapaklarda da beyaz yazi okunsun
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h - 1, w - 1]).reshape(2, 1, 1)
    f *= (1 - 0.55 * np.clip((yy - 0.62) / 0.38, 0, 1) - 0.45 * np.clip((0.12 - yy) / 0.12, 0, 1))[..., None]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16
    v = np.clip(f * 31 + np.tile(bayer, (h // 4, w // 4))[..., None], 0, 31).astype(np.uint16)
    return (v[..., 0] | (v[..., 1] << 5) | (v[..., 2] << 10) | 0x8000).astype("<u2").tobytes()


def main():
    cards, hero = ROOT / "sdroot/_macro/cards", ROOT / "sdroot/_macro/hero"
    cards.mkdir(parents=True, exist_ok=True)
    hero.mkdir(parents=True, exist_ok=True)
    prev = []
    g = lambda n: int(__import__("re").search(rf"{n} (\d+)", nl._h).group(1))
    dsb = (g("DS_BODY_X1") - g("DS_BODY_X0"), g("DS_BODY_Y1") - g("DS_BODY_Y0"))
    gbab = (g("CART_BODY_X1") - g("CART_BODY_X0"), g("CART_BODY_Y1") - g("CART_BODY_Y0"))
    gbb = (g("GB_BODY_X1") - g("GB_BODY_X0"), g("GB_BODY_Y1") - g("GB_BODY_Y0"))
    codes = json.load(open(ROOT / "tools/nds_codes.json", encoding="utf-8"))
    for name, code in sorted(codes.items()):
        face = nds_face(code)
        if face is None:
            print("resim yok:", name)
            continue
        stem = pathlib.PurePath(name).stem
        data, p = to_crd(face, *dsb, ds_logo)
        (cards / (stem + ".crd")).write_bytes(data)
        cv = ROOT / "tools/covers" / f"{code}.jpg"
        if cv.exists():
            (hero / (stem + ".bg2")).write_bytes(backdrop(Image.open(cv)))
        prev.append(p)
    for d in OTHER:
        for rom in sorted(d.iterdir()):
            if rom.suffix.lower() not in (".gba", ".gb", ".gbc") or "---" in rom.name:
                continue
            key = ma.match_key(rom.name)
            if not key:
                print("etiket tanimi yok:", rom.name)
                continue
            if rom.suffix.lower() == ".gba":
                data, p = to_crd(gba_face(key), *gbab)
            else:
                with open(rom, "rb") as f:
                    f.seek(0x143)
                    cgb = f.read(1)[0]
                data, p = to_crd(gb_face(key, rom.name, cgb), *gbb)
            (cards / (rom.stem + ".crd")).write_bytes(data)
            (hero / (rom.stem + ".bg2")).write_bytes(backdrop(art(key, (240, 180))))
            prev.append(p)
    sheet = Image.new("RGB", (150 * 8, 132 * ((len(prev) + 7) // 8)), (40, 40, 48))
    for i, p in enumerate(prev):
        sheet.paste(p, ((i % 8) * 150 + 4, (i // 8) * 132 + 4), p)
    sheet.save(ROOT / "tools/_faces.png")
    print(len(prev), "kartus yuzu")


if __name__ == "__main__":
    main()
