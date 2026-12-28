"""Mario 64 modelinden turetilen karakterler: Mario (sade), Luigi, Bebek Mario, Bebek Luigi, Wario.
Dokular boyanir (renkler, sapka arması L / W, biyik), govde olceklenir (Luigi uzun ince, bebekler buyuk basli, Wario genis),
eklemler ayni donusumle tasinir. Kaynak model: 2903jmds (sketchfab.com/2903jmds), CC BY 4.0"""
import sys, os, io, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import GLB_CLIPS
import ch_m64 as M

SRC = M.SRC
HEADM = {"Material_0", "Material_1", "Material_2", "Material_3", "Material_4"}
RED = {"Material_12", "Material_13", "Material_14", "Material_16", "Material_20"}
BLUE = {"Material_10", "Material_7", "Material_9", "Material_6", "Material_17", "Material_19"}
SHOE = {"Material_5", "Material_8"}; GLOVE = {"Material_11", "Material_15"}
NECK = -0.20; HC = np.array([0, -.03, -2.65])                         # basin alti, bas merkezi


def emblem(im, letter, col):
    """sapka armasi: beyaz daire icindeki M silinir, yerine harf"""
    a = np.array(im.convert("RGBA")); h, w = a.shape[:2]
    yy, xx = np.mgrid[:h, :w]; inner = (abs(xx - 32) < 21) & (yy > 8) & (yy < 50)
    red = (a[..., 0] > 150) & (a[..., 1] < 90)
    a[inner & red] = (248, 248, 248, 255); im = Image.fromarray(a); d = ImageDraw.Draw(im)
    if letter == "L": d.polygon([(23, 15), (32, 15), (32, 36), (43, 36), (43, 44), (23, 44)], fill=col)
    if letter == "W": d.polygon([(14, 16), (21, 16), (25, 33), (29, 18), (35, 18), (39, 33), (43, 16), (50, 16), (43, 44), (36, 44), (32, 30), (28, 44), (21, 44)], fill=col)
    return im


def recolor(im, src, dst):
    a = np.array(im.convert("RGBA")).astype(int); m = (np.abs(a[..., :3] - src).sum(-1) < 120)
    a[m, :3] = dst; return Image.fromarray(a.astype(np.uint8))


def eyes3d(V, T, F, tex):
    """dokudaki gozler (beyaz + mavi) -> her yan icin merkez, yuzey normali, iki eksen, yari olculer"""
    im = np.array(Image.open(io.BytesIO(tex["Material_1"])).convert("RGB"), float); h, w = im.shape[:2]; pts = {1: [], -1: []}
    for (a, ta), (b, tb), (c, tc), m in F:
        if m != "Material_1": continue
        n = np.cross(V[b] - V[a], V[c] - V[a]); n /= np.linalg.norm(n) + 1e-12
        for i in range(13):
            for j in range(13 - i):
                bb = np.array((i, j, 12 - i - j)) / 12.; u = bb @ T[[ta, tb, tc]]; r, g, b_ = im[int((1 - u[1]) % 1 * h) % h, int(u[0] % 1 * w) % w]
                if (r > 200 and g > 200 and b_ > 200) or (b_ > 150 and r < 140):
                    p = bb @ V[[a, b, c]]; pts[1 if p[0] > 0 else -1].append((p, n))
    out = {}
    for s, L in pts.items():
        P = np.array([q[0] for q in L]); N = np.array([q[1] for q in L]).mean(0); N /= np.linalg.norm(N)
        c = P.mean(0); up = np.array([0, 1., 0]); up -= N * (up @ N); up /= np.linalg.norm(up); rt = np.cross(up, N)
        out[s] = (c, N, rt, up, 2.0 * np.std((P - c) @ rt), 2.0 * np.std((P - c) @ up))
    return out


def add_disc(V, T, F, tex, mat, col, c, N, rt, up, rw, rh, off, n=10):
    if mat not in tex:
        b = io.BytesIO(); Image.new("RGBA", (4, 4), tuple(col) + (255,)).save(b, "PNG"); tex[mat] = b.getvalue()
    V = list(V); T = list(T); i0 = len(V); V.append(c + N * off); T.append((.5, .5))
    for k in range(n):
        a = 2 * math.pi * k / n; V.append(c + N * off + rt * rw * math.cos(a) + up * rh * math.sin(a)); T.append((.5, .5))
    t0 = len(T) - n - 1
    for k in range(n):
        a_, b_ = i0 + 1 + k, i0 + 1 + (k + 1) % n
        F.append(((i0, t0), (a_, t0 + 1 + k), (b_, t0 + 1 + (k + 1) % n), mat))
    return np.array(V), np.array(T), F


def setup(G, kind):
    cap, shirt, over, shoe, letter, lcol, stache = {
        "mario": ((236, 10, 12), (236, 10, 12), (16, 40, 220), (114, 40, 16), None, None, True),
        "luigi": ((20, 170, 40), (20, 170, 40), (24, 40, 170), (110, 60, 24), "L", (20, 170, 40), True),
        "bmario": ((236, 10, 12), (236, 10, 12), (30, 70, 230), (114, 40, 16), None, None, False),
        "bluigi": ((20, 170, 40), (20, 170, 40), (30, 60, 200), (110, 60, 24), "L", (20, 170, 40), False),
        "wario": ((250, 210, 20), (250, 210, 20), (120, 30, 160), (20, 120, 40), "W", (30, 60, 200), "W")}[kind]
    baby = kind[0] == "b"; luigi = "luigi" in kind
    def xf(p):                                                         # govde/bas olcegi
        p = np.array(p, float); head = p[1] > NECK
        if baby:
            if head: return HC + (p - HC) * 1.32
            q = p.copy(); q[1] = NECK + (p[1] - NECK) * .62; q[0] *= .88; q[2] = HC[2] + (p[2] - HC[2]) * .88; return q
        if kind == "luigi":
            if head: q = p.copy(); q[0] *= .94; return q
            q = p.copy(); q[1] = NECK + (p[1] - NECK) * 1.2; q[0] *= .9; q[2] = HC[2] + (p[2] - HC[2]) * .92; return q
        if kind == "wario":
            if head: q = HC + (p - HC) * 1.06; q[0] = p[0] * 1.12; return q
            q = p.copy(); q[1] = NECK + (p[1] - NECK) * .9; q[0] *= 1.3; q[2] = HC[2] + (p[2] - HC[2]) * 1.32; return q
        return p
    def prep(V, T, F, tex):
        E = eyes3d(V, T, F, tex) if G.get("DISC_EYES") else None
        V = np.array([xf(p) for p in V])
        for k in list(tex):
            im = Image.open(io.BytesIO(tex[k])).convert("RGBA")
            if k == "Material_4":
                im = recolor(im, (255, 0, 0), cap)
                if letter: im = emblem(im, letter, lcol)
            elif k == "Material_3": im = recolor(im, (115, 6, 0), tuple(int(c * .5) for c in cap))
            elif k in RED: im = recolor(im, (255, 0, 0), shirt)
            elif k in BLUE: im = recolor(im, (0, 0, 255), over)
            elif k in SHOE: im = recolor(im, (114, 28, 14), shoe)
            elif k == "Material_2":
                if not stache: im = recolor(im, (0, 0, 0), (247, 191, 126))
                elif stache == "W":                                     # Wario: zikzak biyik
                    a = Image.new("RGBA", im.size, (247, 191, 126, 255)); d = ImageDraw.Draw(a); W_, H_ = im.size
                    d.polygon([(int(W_ * x), int(H_ * y)) for x, y in ((.25, .45), (.62, .2), (.95, .05), (.85, .4), (1, .55), (.8, .75), (.9, .95), (.55, .8), (.3, .95), (.28, .7))], fill=(20, 12, 8)); im = a
            elif k == "Material_0" and baby: im = recolor(im, (178, 99, 54), (190, 110, 60))
            b = io.BytesIO(); im.save(b, "PNG"); tex[k] = b.getvalue()
        if E:                                                          # gozler ayri cokgen: beyaz, mavi, siyah, parlama, kas
            b = io.BytesIO(); Image.new("RGBA", (4, 4), (247, 191, 126, 255)).save(b, "PNG"); tex["Material_1"] = b.getvalue()
            sc = 1.32 if baby else 1.0
            for s_, (c, N, rt, up, rw, rh) in E.items():
                c = xf(c); rw *= sc; rh *= sc; d = .004 * sc; inw = -s_ * rt
                for mat, col, cc, w_, h_, o in (("eyeW", (250, 250, 250), c, rw * 1.05, rh * 1.0, 1), ("eyeB", (30, 90, 230), c + inw * rw * .18 - up * rh * .08, rw * .62, rh * .74, 2),
                                                ("eyeK", (10, 10, 30), c + inw * rw * .22 - up * rh * .06, rw * .32, rh * .46, 3), ("eyeH", (255, 255, 255), c + inw * rw * .05 + up * rh * .30, rw * .16, rh * .16, 4),
                                                ("brow", (60, 30, 10), c + up * rh * 1.35, rw * 1.0, rh * .2, 1)):
                    V, T, F = add_disc(V, T, F, tex, mat, col, cc, N, rt, up, w_, h_, d * o, 10 if mat != "eyeH" else 6)
        return V, T, F, tex
    G["prep"] = prep
    G["JOINTS"] = [(n, p, tuple(xf(q))) for n, p, q in M.JOINTS]
    G["bone"] = lambda m, p: M.PART.get(m, "head"); G["CLIPS"] = GLB_CLIPS; G["BONES"] = M.BONES; G["BASE_SPLIT_ONLY"] = True; G["TOTAL"] = True
    G["VECTOR"] = {"Material_1": (.30, 70)}
    from alib import life
    G["RIG_CLIPS"] = life(rest=45, hang=72, u=M.U * (.75 if baby else 1), acts={"mario": ("jump", "wave"), "luigi": ("jump", "wave"), "bmario": ("cheer", "dance"), "bluigi": ("jump", "spin"), "wario": ("laugh", "flex")}[kind],
                          heavy=1.4 if kind == "wario" else 1, stride=.8 if baby else 1.0, bounce=1.5 if baby else 1.0, xs=-1)   # bu modelde kolun one kalkisi ters eksende
    G["POINTS"] = {"EYE": tuple(xf(M.POINTS["EYE"]))}
    G["CREDIT"] = "Model: Mario 64 Mario - 2903jmds (sketchfab.com/2903jmds), CC BY 4.0; " + {"mario": "", "luigi": "Luigi'ye boyandi", "bmario": "Bebek Mario'ya cevrildi", "bluigi": "Bebek Luigi'ye cevrildi", "wario": "Wario'ya cevrildi"}[kind] + " (tools/chars/m64fam.py)"
    G["SRC"] = SRC
