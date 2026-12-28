"""Karakter animasyonlari icin ortak kutuphane (obj2glb.py klipleri): insan biciminde iskelet.
Eklemler: hips, chest, head, shL, elL, shR, elR, legL, knL, legR, knR (knee istege bagli). +x karakterin solu, yuz +z.
Klipler hep ayni sirada: idle (dongu), run (dongu), act (bir kez: dokununca), act2 (bir kez: bekleme dongusunde)."""
import math
S = lambda t, f, ph=0: math.sin(2 * math.pi * (t * f + ph))
ease = lambda u: u * u * (3 - 2 * u)
cl = lambda u: max(0., min(1., u))
bump = lambda t, a, b, r=.25: ease(cl((t - a) / r)) * (1 - ease(cl((t - b + r) / r)))


def humanoid(rest=45, hang=78, act="jump", act2="wave", knees=False, heavy=1.0, armfwd=0):
    """rest: kollarin dosyadaki acisi (yatayin altinda, derece); hang: dururken kollarin acisi."""
    d = hang - rest
    def arms(L, R, p):                                                   # (rx, ry, rz) eklenir: L sol, R sag kol (rz isareti aynalanir)
        p["shL"] = (L[0], L[1], -d - L[2]); p["shR"] = (R[0], -R[1], d + R[2])
    def base(t):
        p = {"chest": (1.5 * S(t, .5), 0, 1.2 * S(t, .25)), "head": (-1 + 2 * S(t, .5, .2), 3 * S(t, .2), 0), "_t_hips": (0, .004 * S(t, .5), 0)}
        arms((armfwd - 4 + 3 * S(t, .5), 0, 3 * S(t, .5)), (armfwd - 4 + 3 * S(t, .5, .5), 0, 3 * S(t, .5)), p)
        p["elL"] = (0, -12, 0); p["elR"] = (0, 12, 0); return p
    def idle(t): return base(t)
    def run(t):                                                          # kosu: bacak ve kollar ters, govde one egik, ziplar
        w = S(t, 2); p = base(t); p["chest"] = (10 * heavy, 6 * w, 0); p["head"] = (-8, -5 * w, 0)
        p["legL"] = (-38 * w, 0, 0); p["legR"] = (38 * w, 0, 0)
        if knees: p["knL"] = (40 * max(0, w), 0, 0); p["knR"] = (40 * max(0, -w), 0, 0)
        arms((45 * w - 10, 0, -8), (-45 * w - 10, 0, -8), p); p["elL"] = (0, -55, 0); p["elR"] = (0, 55, 0)
        p["_t_hips"] = (0, .035 * abs(S(t, 2)), 0); return p
    def jump(t):                                                         # comel, ziplar (tek yumruk havada), iner
        p = base(t); crouch = bump(t, 0, .35, .15) * (1 - cl((t - .2) / .1)) + bump(t, 1.05, 1.4, .15)
        up = math.sin(math.pi * cl((t - .3) / .8)) if .3 < t < 1.1 else 0
        p["_t_hips"] = (0, .42 * up - .06 * crouch, 0); p["chest"] = (12 * crouch - 6 * up, 0, 0)
        p["legL"] = (-30 * crouch - 50 * up, 0, 0); p["legR"] = (-30 * crouch + 20 * up, 0, 0)
        if knees: p["knL"] = (60 * crouch + 70 * up, 0, 0); p["knR"] = (60 * crouch + 20 * up, 0, 0)
        arms((-10 - 150 * up, 0, -20 * up), (-10 + 20 * up, 0, 30 * crouch), p); p["elL"] = (0, -10 * up, 0); p["head"] = (-12 * up, 0, 0); return p
    def wave(t):                                                         # sag el kalkar, sallar
        p = base(t); u = bump(t, 0, 2.0, .3)
        arms((-4, 0, 0), (-25 * u, -20 * u, -d * u - 95 * u), p); p["elR"] = (0, 12 + 10 * u, 0 + (-35 + 30 * S(t, 2.2)) * u)
        p["chest"] = (0, -8 * u, 4 * u); p["head"] = (-3 * u, -10 * u, 5 * u * S(t, 1.1)); return p
    def spin(t):                                                         # yerinde doner, kollar acik
        p = base(t); u = bump(t, 0, 1.6, .3); p["_r_hips"] = (0, 360 * ease(cl(t / 1.6)), 0)
        arms((-5, 0, -(d - 5) * u), (-5, 0, -(d - 5) * u), p); p["_t_hips"] = (0, .08 * math.sin(math.pi * cl(t / 1.6)), 0); return p
    def cheer(t):                                                        # iki kol havada, sevinc ziplamasi
        p = base(t); u = bump(t, 0, 1.6, .25); h = abs(S(t, 1.5)) * u
        arms((-15 * u, 0, -d * u - 80 * u), (-15 * u, 0, -d * u - 80 * u), p); p["_t_hips"] = (0, .12 * h, 0); p["head"] = (-10 * u, 0, 0); return p
    lib = {"jump": (jump, 1.5), "wave": (wave, 2.0), "spin": (spin, 1.6), "cheer": (cheer, 1.6)}
    return [("idle", 2.0, 15, idle), ("run", 1.0, 15, run), ("act", lib[act][1], 15, lib[act][0]), ("act2", lib[act2][1], 15, lib[act2][0])]


GLB_CLIPS = [("idle", "idle", 15, 1), ("run", "run", 15, 1), ("act", "act", 15, 0), ("act2", "act2", 15, 0)]


def color_point(src, material, pred, side=1):
    """dokuda pred(r,g,b) tutan yerlerin 3B ortasi (ornegin goz bebegi), x'in isaretine gore bir yan"""
    import sys, os, io, numpy as np
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import meshio
    from PIL import Image
    V, T, F, tex = meshio.load(src); im = np.array(Image.open(io.BytesIO(tex[material])).convert("RGBA"), float); h, w = im.shape[:2]; pts = []
    for (a, ta), (b, tb), (c, tc), m in F:
        if m != material: continue
        for bb in [(i, j, 8 - i - j) for i in range(9) for j in range(9 - i)]:
            bb = np.array(bb) / 8.; u = bb @ T[[ta, tb, tc]]; px = im[int((1 - u[1]) % 1 * h) % h, int(u[0] % 1 * w) % w]
            if px[3] > 128 and pred(*px[:3]): pts.append(bb @ V[[a, b, c]])
    pts = np.array(pts); pts = pts[pts[:, 0] * side > 0]
    return tuple(pts.mean(0)) if len(pts) else None


def blob(hold=False):
    """Kirby gibi yuvarlak karakter: hips = govde ortasi (bas da govdedir), kol kutuklari, ayaklar. hold: sol kol hep yukarida (bas ustunde bir sey tutar)"""
    H = 70 if hold else 0
    def base(t):
        return {"head": (2 * S(t, .5), 4 * S(t, .25), 3 * S(t, .5, .3)), "_t_hips": (0, .012 * S(t, .5), 0),
                "shL": (0, 0, 8 * S(t, .5) + H), "shR": (0, 0, -8 * S(t, .5, .5))}
    def idle(t): return base(t)
    def run(t):
        w = S(t, 2); p = base(t); p["legL"] = (-45 * w, 0, 0); p["legR"] = (45 * w, 0, 0); p["head"] = (8, 5 * w, 0)
        p["shL"] = (0 if hold else 40 * w, 0, H + 10); p["shR"] = (-40 * w, 0, -10); p["_t_hips"] = (0, .05 * abs(S(t, 2)), 0); return p
    def jump(t):
        p = base(t); c = bump(t, 0, .3, .12) + bump(t, 1.25, 1.55, .12); up = math.sin(math.pi * cl((t - .25) / 1.0)) if .25 < t < 1.25 else 0
        p["_t_hips"] = (0, .55 * up - .05 * c, 0); p["_r_hips"] = ((0 if hold else -360) * ease(cl((t - .3) / .9)), 0 if not hold else 360 * ease(cl((t - .3) / .9)), 0)
        p["legL"] = (-20 * up, 0, 0); p["legR"] = (-20 * up, 0, 0); p["shR"] = (0, 0, -40 * up - 10 * c); p["shL"] = (0, 0, H + (0 if hold else 40 * up)); return p
    def wave(t):
        p = base(t); u = bump(t, 0, 2.0, .3); p["shR"] = (0, -10 * u, -(70 + 25 * S(t, 2.2)) * u); p["head"] = (0, -8 * u, 6 * u * S(t, 1.1)); return p
    def idle2(t):                                                     # sallanir, etrafa bakar, kollarini oynatir, ortada minik ziplar
        p = base(t); hop = bump(t, 1.9, 2.5, .15); look = bump(t, .6, 1.7, .3) * 22 - bump(t, 2.7, 3.7, .3) * 22
        p["head"] = (3 * S(t, .5), look, 6 * S(t, .5)); p["_t_hips"] = (0, .015 * S(t, 1) + .16 * math.sin(math.pi * cl((t - 1.95) / .5)) * (1.9 < t < 2.45), 0)
        p["shL"] = (0, 0, H + 10 * S(t, .5) + 35 * hop); p["shR"] = (0, 0, -10 * S(t, .5, .5) - 35 * hop); p["legL"] = (-15 * hop, 0, 0); p["legR"] = (-15 * hop, 0, 0); return p
    def waddle(t):                                                    # ordek gibi yalpalayan kosu
        w = S(t, 2); p = base(t); p["legL"] = (-50 * w, 0, 0); p["legR"] = (50 * w, 0, 0); p["head"] = (10, 8 * w, 10 * w)
        p["shL"] = (0 if hold else 45 * w, 0, H + 25 + 15 * abs(w)); p["shR"] = (-45 * w, 0, -25 - 15 * abs(w)); p["_t_hips"] = (0, .07 * abs(S(t, 2)), 0); return p
    def happy(t):                                                     # kollar havada, saga sola ziplayip bir tur doner
        p = base(t); k = bump(t, 0, 2.4, .25); j = abs(math.sin(2 * math.pi * 1.5 * t)) * k
        p["_t_hips"] = (.08 * math.sin(2 * math.pi * .75 * t) * k, .12 * j, 0); p["_r_hips"] = (0, 360 * ease(cl((t - .8) / .9)), 0)
        p["shL"] = (0, 0, H + (0 if hold else (60 + 25 * S(t, 3)) * k)); p["shR"] = (0, 0, -(60 + 25 * S(t, 3, .5)) * k)
        p["head"] = (-8 * k, 0, 10 * S(t, .75) * k); p["legL"] = (-20 * j, 0, 0); p["legR"] = (-20 * j, 0, 0); return p
    return [("idle", 4.0, 15, idle2), ("run", 1.0, 15, waddle), ("act", 1.6, 15, jump), ("act2", 2.4, 15, happy)]


def auto_rig(V, x_arm=.62):
    """T durusundaki insansi icin eklemler ve kemik secimi (kollar yatay, yuz +z, ayaklar y=0)"""
    import numpy as np
    V = np.asarray(V, float); H = V[:, 1].max(); X = np.abs(V[:, 0]).max()
    arm = V[np.abs(V[:, 0]) > x_arm * X]; ay = float(np.median(arm[:, 1]))
    band = V[(V[:, 1] > ay - .16 * H) & (V[:, 1] < ay - .08 * H)]; tw = float(np.percentile(np.abs(band[:, 0]), 96)) if len(band) else .3 * X
    sx = tw * .97; ex = sx + (X - sx) * .5
    mid = V[np.abs(V[:, 0]) < .03 * H]; crotch = .4 * H                  # ayaklarin ustunde, ortada govdenin basladigi yukseklik
    for y in np.arange(.14 * H, .7 * H, .01 * H):
        if (np.abs(mid[:, 1] - y) < .012 * H).any(): crotch = float(y); break
    lx = float(np.median(np.abs(V[V[:, 1] < crotch * .6, 0]))); ky = crotch * .52
    am = V[(np.abs(V[:, 0]) > sx + .2 * (X - sx)) & (np.abs(V[:, 0]) < sx + .5 * (X - sx))]
    ar = float(np.percentile(np.abs(am[:, 1] - ay), 90)) if len(am) else .06 * H     # kol kalinligi
    neck = ay + .05 * H; hip = crotch + .06 * H; ch = (hip + neck) / 2; cz = float(np.median(V[(V[:, 1] > hip) & (V[:, 1] < neck), 2]))
    J = [("hips", None, (0, hip, cz)), ("chest", "hips", (0, ch, cz)), ("head", "chest", (0, neck, cz)),
         ("shL", "chest", (sx, ay, cz)), ("elL", "shL", (ex, ay, cz)), ("shR", "chest", (-sx, ay, cz)), ("elR", "shR", (-ex, ay, cz)),
         ("legL", "hips", (lx, crotch, cz)), ("knL", "legL", (lx, ky, cz)), ("legR", "hips", (-lx, crotch, cz)), ("knR", "legR", (-lx, ky, cz))]
    def bone(m, p):
        x, y = p[0], p[1]; s = "L" if x > 0 else "R"
        if abs(x) > sx and abs(y - ay) < ar * 1.5 + max(0, abs(x) - ex) * .6: return ("el" if abs(x) > ex else "sh") + s
        if y > neck and (abs(x) < sx or y > ay + ar * 1.2): return "head"
        if abs(x) > sx and y > ay - .17 * H: return ("el" if abs(x) > ex else "sh") + s
        if y > neck: return "head"
        if y < crotch + .015 * H and abs(x) > .01 * H: return ("kn" if y < ky else "leg") + s
        return "chest" if y > ch else "hips"
    def weights(m, p):                                                  # eklem cevresinde iki kemik karisir (kopma olmasin)
        x, y = p[0], p[1]; s = "L" if x > 0 else "R"; a = abs(x); b0 = bone(m, p)
        sm = lambda v, lo, hi: min(1, max(0, (v - lo) / (hi - lo)))
        if b0.startswith(("sh", "el")):
            if a < sx * 1.06: k = sm(a, sx, sx * 1.06); return [("chest", (1 - k) * .3), ("sh" + s, .7 + .3 * k)]
            if abs(a - ex) < .07 * X: k = sm(a, ex - .07 * X, ex + .07 * X); return [("sh" + s, 1 - k), ("el" + s, k)]
        if b0.startswith(("leg", "kn")):
            if abs(y - ky) < .04 * H: k = sm(y, ky + .04 * H, ky - .04 * H); return [("leg" + s, 1 - k), ("kn" + s, k)]
            if y > crotch - .04 * H: k = sm(y, crotch + .015 * H, crotch - .04 * H); return [("hips", 1 - k), ("leg" + s, k)]
        if b0 == "head" and y < neck + .03 * H and a < sx: k = sm(y, neck - .01 * H, neck + .03 * H); return [("chest", 1 - k), ("head", k)]
        if b0 in ("chest", "hips") and abs(y - ch) < .04 * H: k = sm(y, ch - .04 * H, ch + .04 * H); return [("hips", 1 - k), ("chest", k)]
        return [(b0, 1)]
    bone.weights = weights
    return J, bone


def flatten(V, T, F, tex, mats):
    """dokulu malzemeyi ortalama duz renge cevir, doku dikislerini kaldir (sadelestirme serbestce calissin)"""
    import io, numpy as np
    from PIL import Image
    T = list(map(tuple, T)); F = list(F)
    for m in mats:
        im = np.array(Image.open(io.BytesIO(tex[m])).convert("RGBA"), float); h, w = im.shape[:2]; acc = []
        for (a, ta), (b, tb), (c, tc), mm in F:
            if mm != m: continue
            u = (np.array(T[ta]) + T[tb] + T[tc]) / 3; px = im[int((1 - u[1]) % 1 * h) % h, int(u[0] % 1 * w) % w]
            if px[3] > 128: acc.append(px[:3])
        col = tuple(int(c) for c in np.median(np.array(acc), 0)); b_ = io.BytesIO(); Image.new("RGBA", (4, 4), col + (255,)).save(b_, "PNG"); tex[m] = b_.getvalue()
        t0 = len(T); T.append((.5, .5))
        F = [((a, t0), (b, t0), (c, t0), mm) if mm == m else ((a, ta), (b, tb), (c, tc), mm) for (a, ta), (b, tb), (c, tc), mm in F]
    return V, np.array(T), F, tex


def pupils(V, T, F, tex, mat, pred, rel=1.0, col=(12, 10, 10), hi=True):
    """dokudaki goz bebegi (pred tutan pikseller) yerine her yana duz disk; malzemenin kendisi beyaz kalir"""
    import io, numpy as np
    from PIL import Image

    im = np.array(Image.open(io.BytesIO(tex[mat])).convert("RGB"), float); h, w = im.shape[:2]; pts = {1: [], -1: []}
    for (a, ta), (b, tb), (c, tc), m in F:
        if m != mat: continue
        n = np.cross(V[b] - V[a], V[c] - V[a]); n /= np.linalg.norm(n) + 1e-12
        for i in range(9):
            for j in range(9 - i):
                bb = np.array((i, j, 8 - i - j)) / 8.; u = bb @ np.asarray(T)[[ta, tb, tc]]; px = im[int((1 - u[1]) % 1 * h) % h, int(u[0] % 1 * w) % w]
                if pred(*px): p = bb @ V[[a, b, c]]; pts[1 if p[0] > 0 else -1].append((p, n))
    out = []
    for s, L in pts.items():
        if len(L) < 3: continue
        P = np.array([q[0] for q in L]); N = np.array([q[1] for q in L]).mean(0); N /= np.linalg.norm(N); c = P.mean(0)
        up = np.array([0, 1., 0]); up -= N * (up @ N); up /= np.linalg.norm(up); rt = np.cross(up, N)
        r = max(2.2 * np.std((P - c) @ rt), 2.2 * np.std((P - c) @ up)) * rel; out.append((c, N, rt, up, r))
    return out


# ------------------------------------------------------------------ elle eklemli iskelet + canli animasyonlar (boy 3 birimiyle)
def seg_rig(V, J, r=None, side_eps=.04):
    """J: boy 3 birimiyle eklem yerleri (ayak tabani y=0): hips, chest, neck, shL, elL, wrL, legL, knL, ftL (R'ler aynalanir), istege bagli top.
    Kose, yaricapina bolunmus uzakligi en kucuk olan kemige baglanir; komsu kemiklerle yumusak karisir. Donus: JOINTS, bone (bone.weights ile)"""
    import numpy as np
    V = np.asarray(V, float); y0 = V[:, 1].min(); H = V[:, 1].max() - y0; u = H / 3
    P = {k: np.array(v, float) for k, v in J.items()}
    for k in list(P):
        if k.endswith("L"): P[k[:-1] + "R"] = P[k] * (-1, 1, 1)
    P.setdefault("top", np.array((0, 2.85, P["neck"][2])))
    P.setdefault("hlo", P["neck"] + (0, (r or {}).get("head", .6) * .9, 0))          # kafa kapsulu boyunun ustunden baslar
    W = lambda k: (P[k] * u) + (0, y0, 0)
    R = dict(hips=.45, chest=.45, head=.6, arm=.12, leg=.16, neck=.12); R.update(r or {})
    segs = [("hips", "hips", "chest", R["hips"]), ("chest", "chest", "neck", R["chest"]), ("head", "hlo", "top", R["head"]), ("head", "neck", "hlo", R["neck"])]
    for s in "LR":
        segs += [("sh" + s, "sh" + s, "el" + s, R["arm"]), ("el" + s, "el" + s, "wr" + s, R["arm"]), ("leg" + s, "leg" + s, "kn" + s, R["leg"]), ("kn" + s, "kn" + s, "ft" + s, R["leg"])]
    par = {"hips": None, "chest": "hips", "head": "chest", "shL": "chest", "shR": "chest", "elL": "shL", "elR": "shR", "legL": "hips", "legR": "hips", "knL": "legL", "knR": "legR"}
    nb = {b: {b} | ({par[b]} if par[b] else set()) | {c for c, p in par.items() if p == b} for b in par}
    SG = [(b, W(a), W(c) - W(a), rr * u) for b, a, c, rr in segs]
    def dists(p):
        out = {}
        for b, a, d, rr in SG:
            if b[-1] in "LR" and (p[0] * (1 if b[-1] == "L" else -1)) < -side_eps * u: continue
            t = min(1, max(0, np.dot(p - a, d) / (np.dot(d, d) + 1e-12))); v = (np.linalg.norm(p - a - t * d) - rr) / (.1 * u); out[b] = min(v, out.get(b, v))   # yuzeye uzaklik
        return out
    def bone(m, p): d = dists(np.asarray(p, float)); return min(d, key=d.get)
    def weights(m, p, k=2.5):
        d = dists(np.asarray(p, float)); b0 = min(d, key=d.get)
        ws = [(b, math.exp(-(d[b] - d[b0]) * k)) for b in nb[b0] if b in d]; ws = [x for x in ws if x[1] > .06]; s = sum(w for _, w in ws)
        return sorted([(b, w / s) for b, w in ws], key=lambda x: -x[1])[:4]
    bone.weights = weights
    JO = [("hips", None, W("hips")), ("chest", "hips", W("chest")), ("head", "chest", W("neck"))]
    for s in "LR": JO += [("sh" + s, "chest", W("sh" + s)), ("el" + s, "sh" + s, W("el" + s))]
    for s in "LR": JO += [("leg" + s, "hips", W("leg" + s)), ("kn" + s, "leg" + s, W("kn" + s))]
    JO = [(a, b, tuple(float(x) for x in c)) for a, b, c in JO]
    return JO, bone, u


def src_height(V):
    import numpy as np
    V = np.asarray(V, float); return float(V[:, 1].max() - V[:, 1].min())


def life(rest=0, hang=72, u=1.0, acts=("jump", "wave"), heavy=1.0, bow=0, elbow=18, stride=1.0, bounce=1.0, idle_len=4.0, extra=None, zs=1, xs=1):
    """Canli insansi klipler (boy 3 birimi; u = kaynak birim / (boy/3)). rest: kollarin dosyadaki acisi; hang: dururken.
    acts: (act, act2) isimleri: jump, wave, cheer, spin, flex, laugh, bow, dance, stomp, roll, tip, thumb, pound, groan, munch, clap; extra: {ad: (sure, fn)}"""
    d = hang - rest; U = u
    def arms(p, L, R):                                                   # L, R: (one kaldirma, yana acma, dirsek) derece
        p["shL"] = (-xs * L[0], -(L[3] if len(L) > 3 else 0), zs * (-d + L[1])); p["shR"] = (-xs * R[0], R[3] if len(R) > 3 else 0, zs * (d - R[1])); p["elL"] = (0, -L[2], 0); p["elR"] = (0, R[2], 0)   # 4.: kol yatayda one doner
    def base(t, sway=1.0):
        w4, br = S(t, 1 / idle_len), S(t, 2 / idle_len)                       # agirlik aktarma, nefes
        p = {"_t_hips": (.035 * w4 * sway * U, (.006 * br - .01) * U, 0), "hips": (0, 3 * S(t, 1 / idle_len, .3) * sway, 2.5 * w4 * sway),
             "chest": (bow - 2.2 * br, 4 * S(t, 1 / idle_len, .55) * sway, -3.5 * w4 * sway),
             "head": (1.5 * S(t, 3 / idle_len), 16 * S(t, 1 / idle_len, .15) * sway, 1.5 * w4 * sway)}
        p["legL"] = (-4, 0, -2.5 * w4 * sway); p["legR"] = (-4, 0, -2.5 * w4 * sway); p["knL"] = (6 + 4 * max(0, -w4) * sway, 0, 0); p["knR"] = (6 + 4 * max(0, w4) * sway, 0, 0)
        arms(p, (6 + 3 * br, 3 + 2 * br + 3 * w4, elbow + 4 * br), (6 + 3 * br, 3 + 2 * br - 3 * w4, elbow + 4 * br)); return p
    def idle(t): return base(t)
    def run(t):
        ph = 2 * math.pi * 2 * t; w = math.sin(ph); p = base(t, 0)
        p["legL"] = (-48 * w * stride, 0, 0); p["legR"] = (48 * w * stride, 0, 0)
        p["knL"] = (10 + 70 * max(0, math.sin(ph - 1.2)) * stride, 0, 0); p["knR"] = (10 + 70 * max(0, -math.sin(ph - 1.2)) * stride, 0, 0)
        p["_t_hips"] = (0, (.10 * abs(math.cos(ph)) - .03) * bounce * U, 0); p["hips"] = (0, 10 * w, 0)
        p["chest"] = (12 * heavy + bow, -16 * w, 0); p["head"] = (-10 * heavy, 6 * w, 0)
        arms(p, (55 * w + 5, 10, 85), (-55 * w + 5, 10, 85)); return p
    def jump(t):                                                         # comel (hazirlik), firla, havada toplan, yumruk yukari, yere ezilerek in
        p = base(t, 0); cr = bump(t, 0, .4, .18) + .8 * bump(t, 1.12, 1.5, .14); up = math.sin(math.pi * cl((t - .38) / .74)) if .38 < t < 1.12 else 0
        p["_t_hips"] = (0, (1.0 * up - .22 * cr) * U, 0); p["chest"] = (22 * cr - 8 * up + bow, 0, 0); p["head"] = (-14 * cr - 16 * up, 0, 0)
        p["legL"] = (-45 * cr - 70 * up, 0, 0); p["legR"] = (-45 * cr + 15 * up, 0, 0); p["knL"] = (80 * cr + 100 * up, 0, 0); p["knR"] = (80 * cr + 35 * up, 0, 0)
        arms(p, (-30 * cr + 160 * up, 15, 20 + 30 * cr), (-30 * cr - 20 * up, 25 + 30 * up, 30 + 50 * up)); return p
    def wave(t):
        p = base(t); k = bump(t, 0, 2.2, .3); wv = S(t, 2.5)
        arms(p, (8, 3, elbow), (30 * k, 3 + 150 * k, elbow + (40 + 30 * wv) * k)); p["elR"] = (0, (elbow + 15 * k), (-30 - 35 * wv) * k)
        p["chest"] = (bow, -12 * k, 6 * k); p["head"] = (-6 * k, -14 * k, 8 * k * S(t, 1.25)); p["hips"] = (0, 0, -3 * k); return p
    def cheer(t):
        p = base(t, 0); k = bump(t, 0, 1.8, .25); h = abs(S(t, 1.6)) * k
        arms(p, (30 * k, 150 * k + 10 * h, 20), (30 * k, 150 * k + 10 * h, 20)); p["_t_hips"] = (0, .35 * h * U, 0)
        p["knL"] = (40 * (1 - h) * k, 0, 0); p["knR"] = (40 * (1 - h) * k, 0, 0); p["legL"] = (-20 * (1 - h) * k, 0, 0); p["legR"] = (-20 * (1 - h) * k, 0, 0)
        p["head"] = (-18 * k, 8 * S(t, 1.6) * k, 0); p["chest"] = (-10 * k, 0, 0); return p
    def spin(t):
        p = base(t, 0); k = bump(t, 0, 1.6, .25); p["_r_hips"] = (0, 360 * ease(cl((t - .15) / 1.2)), 0)
        p["_t_hips"] = (0, .3 * math.sin(math.pi * cl((t - .15) / 1.2)) * U, 0); arms(p, (10, 80 * k, 10), (10, 80 * k, 10)); p["legL"] = (0, 0, 10 * k); p["legR"] = (0, 0, -10 * k); return p
    def flex(t):                                                         # kas gosterisi: iki kol yukari, dirsek bukuk, govde saga sola
        p = base(t, 0); k = bump(t, 0, 2.0, .3); w = S(t, 1.2)
        arms(p, (10 * k, 95 * k, 20 + 100 * k), (10 * k, 95 * k, 20 + 100 * k)); p["elL"] = (0, -(20 + 100 * k), 0); p["elR"] = (0, 20 + 100 * k, 0)
        p["chest"] = (-8 * k, 18 * w * k, 0); p["head"] = (-12 * k, -10 * w * k, 0); p["knL"] = (25 * k, 0, 0); p["knR"] = (25 * k, 0, 0); p["_t_hips"] = (0, -.08 * k * U, 0); return p
    def laugh(t):                                                        # gobek tutup kahkaha: govde geri, sarsilir
        p = base(t, 0); k = bump(t, 0, 2.0, .3); sh = S(t, 6) * k
        arms(p, (35 * k, 10, 90 * k + elbow), (35 * k, 10, 90 * k + elbow)); p["chest"] = (-18 * k + 4 * sh, 0, 0); p["head"] = (-22 * k + 6 * sh, 0, 0); p["_t_hips"] = (0, .03 * abs(sh) * U, 0); return p
    def stomp(t):                                                        # ayak vurup yumruk sallar (ofke / sevinc)
        p = base(t, 0); k = bump(t, 0, 1.8, .25); w = S(t, 2)
        p["legL"] = (-35 * max(0, w) * k, 0, 0); p["knL"] = (60 * max(0, w) * k, 0, 0); p["legR"] = (-35 * max(0, -w) * k, 0, 0); p["knR"] = (60 * max(0, -w) * k, 0, 0)
        arms(p, (60 * k + 30 * w * k, 20, 110 * k), (60 * k - 30 * w * k, 20, 110 * k)); p["chest"] = (10 * k, 10 * w * k, 0); p["_t_hips"] = (0, .04 * abs(w) * k * U, 0); return p
    def bowc(t):                                                         # selam: egilir, bir eli gogsune
        p = base(t, 0); k = bump(t, 0, 1.8, .4); p["chest"] = (35 * k, 0, 0); p["head"] = (15 * k, 0, 0); arms(p, (40 * k, 10, elbow + 80 * k), (6, 3, elbow)); return p
    def dance(t):
        p = base(t, 0); k = bump(t, 0, 2.4, .3); w = S(t, 1.25)
        p["_t_hips"] = (.12 * w * k * U, .06 * abs(S(t, 2.5)) * k * U, 0); p["hips"] = (0, 0, 8 * w * k); p["chest"] = (0, 0, -12 * w * k); p["head"] = (0, 0, 10 * w * k)
        arms(p, (20, 40 + 60 * w * k, 60), (20, 40 - 60 * w * k, 60)); p["knL"] = (30 * max(0, w) * k, 0, 0); p["knR"] = (30 * max(0, -w) * k, 0, 0); return p
    def clap(t):
        p = base(t, 0); k = bump(t, 0, 1.8, .25); c = abs(S(t, 2.5))
        arms(p, (70 * k, 10 + 25 * c * k, 40 * k + elbow), (70 * k, 10 + 25 * c * k, 40 * k + elbow)); p["elL"] = (0, -(elbow + 40 * k), -40 * k); p["elR"] = (0, elbow + 40 * k, 40 * k)
        p["_t_hips"] = (0, .05 * c * k * U, 0); p["head"] = (-10 * k, 0, 6 * S(t, 1.25) * k); return p
    lib = {"jump": (1.5, jump), "wave": (2.2, wave), "cheer": (1.8, cheer), "spin": (1.6, spin), "flex": (2.0, flex), "laugh": (2.0, laugh),
           "stomp": (1.8, stomp), "bow": (1.8, bowc), "dance": (2.4, dance), "clap": (1.8, clap)}
    if extra: lib.update({k: (L, (lambda f: (lambda t: f(t, base, arms)))(fn)) for k, (L, fn) in extra.items()})
    return [("idle", idle_len, 15, idle), ("run", 1.0, 15, run), ("act", lib[acts[0]][0], 15, lib[acts[0]][1]), ("act2", lib[acts[1]][0], 15, lib[acts[1]][1])]


def color_point_u(src, material, pred, side=1, prep=None):
    """color_point, istege bagli prep (dokusu degistirilen modeller icin) ile"""
    import sys, os, io, numpy as np
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import meshio
    from PIL import Image
    V, T, F, tex = meshio.load_glb(src) if src.endswith(".glb") else meshio.load(src)
    if prep: V, T, F, tex = prep(V, T, F, tex)
    im = np.array(Image.open(io.BytesIO(tex[material])).convert("RGBA"), float); h, w = im.shape[:2]; pts = []
    for (a, ta), (b, tb), (c, tc), m in F:
        if m != material: continue
        for bb in [(i, j, 8 - i - j) for i in range(9) for j in range(9 - i)]:
            uv = (T[ta] * bb[0] + T[tb] * bb[1] + T[tc] * bb[2]) / 8; px = im[int((1 - uv[1]) % 1 * h) % h, int(uv[0] % 1 * w) % w]
            if pred(*px[:3]): pts.append((V[a] * bb[0] + V[b] * bb[1] + V[c] * bb[2]) / 8)
    P = np.array(pts); P = P[P[:, 0] * side > 0] if (P[:, 0] * side > 0).any() else P
    return tuple(float(x) for x in P.mean(0))


def split_head(V, T, F, tex, ylim, mats=None, name="Head"):
    """Ust kisimdaki (boy 3 biriminde y > ylim) yuzleri ayri malzemeye al (ayri sadelestirme / yuz vektoru icin)"""
    import numpy as np
    V = np.asarray(V, float); y0 = V[:, 1].min(); H = V[:, 1].max() - y0; tex = dict(tex); out = []
    for f in F:
        m = f[3]
        if (mats is None or m in mats) and min(V[f[i][0]][1] for i in range(3)) - y0 > ylim * H / 3:
            nm = m + name; tex.setdefault(nm, tex[m]); out.append((f[0], f[1], f[2], nm))
        else: out.append(f)
    return V, T, out, tex


def decimate_groups(V, T, F, targets, floor=.3, seam_w=None, loose=()):
    """targets: {malzeme: hedef ucgen sayisi}; her grup ayri sadelesir (otekiler kilitli)"""
    import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import meshio, collections
    for m, tg in targets.items():
        cnt = collections.Counter(f[3] for f in F); others = [k for k in cnt if k != m]
        if cnt[m] <= tg: continue
        V, T, F = meshio.decimate(V, T, F, len(F) - cnt[m] + tg, tuple(others), floor=floor, loose=tuple(loose), **({"seam_w": seam_w[m]} if seam_w and m in seam_w else {})); print("grup", m, cnt[m], "->", collections.Counter(f[3] for f in F)[m])
    return V, T, F


def add_disc(V, T, F, tex, mat, col, c, N, rt, up, rw, rh, off, n=10):
    """yuzeye yapisik duz renkli disk (goz bebegi, parlama)"""
    import io, numpy as np
    from PIL import Image
    if mat not in tex:
        b = io.BytesIO(); Image.new("RGBA", (4, 4), tuple(col) + (255,)).save(b, "PNG"); tex[mat] = b.getvalue()
    V = list(V); T = list(T); i0 = len(V); V.append(c + N * off); T.append((.5, .5))
    for k in range(n):
        a = 2 * math.pi * k / n; V.append(c + N * off + rt * rw * math.cos(a) + up * rh * math.sin(a)); T.append((.5, .5))
    t0 = len(T) - n - 1; F = list(F)
    for k in range(n):
        a_, b_ = i0 + 1 + k, i0 + 1 + (k + 1) % n
        F.append(((i0, t0), (a_, t0 + 1 + k), (b_, t0 + 1 + (k + 1) % n), mat))
    return np.array(V), np.array(T), F


def split_by(V, T, F, tex, mat, pred, name):
    """mat malzemesinin, pred(agirlik merkezi boy-3 biriminde) tutan yuzlerini 'mat+name' malzemesine al"""
    import numpy as np
    V = np.asarray(V, float); y0 = V[:, 1].min(); H = V[:, 1].max() - y0; tex = dict(tex); out = []; nm = mat + name; tex.setdefault(nm, tex[mat])
    for f in F:
        if f[3] == mat:
            c = (V[f[0][0]] + V[f[1][0]] + V[f[2][0]]) / 3; c = (c - (0, y0, 0)) / H * 3
            if pred(c): f = (f[0], f[1], f[2], nm)
        out.append(f)
    return V, T, out, tex


def eye_discs(V, T, F, tex, mat, pred, layers, inward=.18, step=6, ball=False):
    """gozun dokusunda pred tutan bolgeyi (iris/bebek) her yanda bulur; onune, en ondeki z'ye duz diskler koyar.
    layers: [(malzeme adi, renk, yaricap orani, ust kayma orani (x, y))]; ilk katman en arkada"""
    import io, numpy as np
    from PIL import Image
    im = np.array(Image.open(io.BytesIO(tex[mat])).convert("RGB"), float); h, w = im.shape[:2]; pts = {1: [], -1: []}; allz = {1: [], -1: []}
    for (a, ta), (b, tb), (c_, tc), m in F:
        if m != mat: continue
        for bb in [(i_, j_, step - i_ - j_) for i_ in range(step + 1) for j_ in range(step + 1 - i_)]:
            bb = np.array(bb) / float(step); u = bb @ np.asarray(T)[[ta, tb, tc]]; px = im[int((1 - u[1]) % 1 * h) % h, int(u[0] % 1 * w) % w]
            p = bb @ np.asarray(V)[[a, b, c_]]; sd = 1 if p[0] > 0 else -1; allz[sd].append(p)
            if pred(*px): pts[sd].append(p)
    N = np.array([0, 0, 1.]); up = np.array([0, 1., 0]); rt = np.array([1., 0, 0])
    for sd, L in pts.items():
        if len(L) < 3: continue
        P = np.array(L); c = P.mean(0); r = max(np.ptp(P[:, 0]), np.ptp(P[:, 1])) / 2; A = np.array(allz[sd]); zf = A[:, 2].max()
        if ball: r = max(np.ptp(A[:, 0]), np.ptp(A[:, 1])) / 2                 # oranlar goz kuresinin yaricapina gore
        for k, (nm, col, rr, (ox, oy)) in enumerate(layers):
            q = np.array([c[0] - sd * r * inward + rt[0] * r * ox, c[1] + r * oy, zf + r * (.03 + .03 * k)])
            V, T, F = add_disc(V, T, F, tex, nm, col, q, N, rt, up, r * rr, r * rr, 0, 10 if rr > .2 else 5)
    return V, T, F
