"""Karakterlerin kaynak modelleri (cast.py icin): dosyayi okur, renkleri duzeltir, boy 3 birime getirir."""
import os, math, importlib
import numpy as np
from chartex import *

HERE = os.path.dirname(os.path.abspath(__file__)); DESK = os.path.abspath(os.path.join(HERE, "../..")); SRC = os.path.join(HERE, "_src")
MODELS = os.path.abspath(os.path.join(HERE, "..", "models"))
def _find(n):                                                          # models/, tools/_src/, projenin yanindaki klasor
    for d in (MODELS, SRC, DESK):
        if os.path.exists(os.path.join(d, n)) or os.path.exists(os.path.join(d, n + ".mid.npz")): return os.path.join(d, n)
    raise FileNotFoundError(f"{n}: not in models/ (see models/CREDITS.md)")
def glb(n, **k): m, wb = load_glb(_find(n), **k); return m.weld().normalize(), wb
def tint(c, src, dst, tol):                                            # src'ye yakin pikselleri dst'ye tasir (parlaklik farki korunur)
    d = np.linalg.norm(c - np.array(src, float), axis=-1); k = np.clip(1.6 - d / tol, 0, 1)[..., None]; return c + (np.array(dst, float) - np.array(src, float)) * k


def discs(m, L, col, k=12, nm="dot"):
    V, F, UV, M, n = [m.V], [m.F], [m.UV], [m.M], len(m.V); m.names.append(nm); m.tex.append(np.array([[[*col, 255.]] * 4] * 4))
    for x, y, z, r in L:
        V.append(np.array([(x, y, z)] + [(x + r * math.cos(2 * math.pi * j / k), y + r * math.sin(2 * math.pi * j / k), z - r * .1) for j in range(k)])); F.append(np.array([(n, n + 1 + j, n + 1 + (j + 1) % k) for j in range(k)])); UV.append(np.full((k, 3, 2), .5)); M.append(np.full(k, len(m.names) - 1)); n += k + 1
    return Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(M), m.tex, m.names, m.W)


# ---- Sonic: dosyanin kendi iskeletiyle
SONIC_BONES = {**{i: "hips" for i in (0, 1, 2, 3, 4, 19, 20)}, 21: "chest", 22: "head", 5: "hips", 6: "legL", 7: "knL", 8: "ftL", 9: "ftL", 10: "knL", 11: "knL", 12: "knL", 13: "hips", 14: "legR", 15: "knR", 16: "ftR", 17: "ftR", 18: "knR",
               23: "chest", 24: "shL", 25: "elL", 26: "haL", 27: "haL", 28: "haL", 29: "haL", 30: "elL", 31: "elL", 32: "elL", 33: "chest", 34: "shR", 35: "elR", 36: "haR", 37: "haR", 38: "haR", 39: "haR", 40: "elR", 41: "elR", 42: "elR", 43: "ftL", 44: "ftL", 45: "ftR", 46: "ftR"}
def sonic():
    m, wb = glb("sonic_different_version.glb", skinmap=SONIC_BONES)
    for n, t in zip(m.names, m.tex):
        rgb = t[..., :3]
        if n == "Skin": rgb[:] = tint(rgb, (190, 157, 116), (250, 204, 150), 60)
        elif n == "Body": rgb[:] = (28, 84, 236)
        elif n == "Cloth": rgb[:] = (250, 250, 252)
        elif n == "Shoes": rgb[:] = tint(tint(rgb, (186, 0, 0), (226, 22, 26), 60), (190, 190, 190), (250, 250, 250), 50)
        elif n == "Eyes":
            g = (np.ptp(rgb, axis=-1) < 25) & (rgb[..., 0] > 100); rgb[g] = 252; b = rgb[..., 2] > rgb[..., 0] + 60; rgb[b] = (28, 84, 236)
            h, w = g.shape; yy, xx = np.mgrid[:h, :w]; k = (rgb.max(-1) < 60); ys, xs = np.nonzero(k)
            for s in (xs < w / 2, xs >= w / 2):                        # siyah bebegin cevresine yesil iris
                cx, cy = xs[s].mean(), ys[s].mean(); rx, ry = np.ptp(xs[s]) / 2, np.ptp(ys[s]) / 2; e = ((xx - cx) / (rx * 1.75)) ** 2 + ((yy - cy) / (ry * 1.35)) ** 2 < 1; rgb[e & ~k & (rgb[..., 0] > 200)] = (30, 168, 70)
                hl = ((xx - cx + rx * .1) / (rx * .55)) ** 2 + ((yy - cy + ry * .45) / (ry * .3)) ** 2 < 1; rgb[hl] = 255
    return m, wb


LUIGI_BONES = {i: "hips" for i in (0, 1)}
LUIGI_BONES.update({2: "chest", 3: "chest", 4: "chest", 5: "chest", 6: "head", 7: "chest", 8: "shL", 9: "shL", 10: "elL", 11: "elL", 32: "chest", 33: "shR", 34: "shR", 35: "elR", 36: "elR", 57: "legL", 62: "legL", 58: "knL", 61: "knL", 59: "ftL", 60: "ftL", 63: "legR", 68: "legR", 64: "knR", 67: "knR", 65: "ftR", 66: "ftR"})
LUIGI_BONES.update({i: "haL" for i in range(12, 32)}); LUIGI_BONES.update({i: "haR" for i in range(37, 57)})
def luigi(): return glb("luigi_ds_fbx.glb", skinmap=LUIGI_BONES)
def nsmb(): return glb("ch_nsmb_src.glb")
def _clamp64(m):                                                       # goz ve arma dokusu tekrar etmez
    for n in ("Material_1", "Material_2", "Material_4"):
        q = m.M == m.mat(n); m.UV[q] = np.clip(m.UV[q] + (0, 1), .008, .992)
    return m
def m64():
    m, wb = glb("ch_m64_src.glb"); _clamp64(m)
    for t in m.tex: t[..., :3] = tint(tint(tint(t[..., :3], (0, 0, 255), (32, 66, 214), 90), (255, 0, 0), (232, 24, 26), 90), (114, 28, 14), (126, 62, 28), 40)
    return m, wb
def kart():
    m, wb = glb("ch_kart_src.glb"); t = m.tex[m.mat("kart_e")]; a = t[..., 3] < 128; t[a, :3] = (206, 8, 12); return m, wb
def dk():
    m, wb = glb("ch_dk_src.glb"); m.tex[m.mat("m1")][..., :3] = (138, 70, 34); m.tex[m.mat("m3")][..., :3] = (230, 44, 34); m.tex[m.mat("m5")][..., :3] = (252, 200, 144)
    m.tex[m.mat("pupil")][..., :3] = (226, 168, 112); t = m.tex[m.mat("m4")]; d = (t[..., :3].sum(-1) < 170) & (t[..., 3] > 0); t[d, :3] = (112, 54, 26)      # dosyada goz cevresi simsiyahti (delik gibi gorunuyordu): ten ve kurk rengi
    q = m.V[m.F[m.M == m.mat("m0")]].reshape(-1, 3); dots = []
    for sd in (1, -1):                                                 # gozbebegi: iris + bebek
        e = q[q[:, 0] * sd > 0]; r = np.ptp(e[:, 1]) / 2; dots.append((np.median(e[:, 0]) - sd * r * .10, (e[:, 1].min() + e[:, 1].max()) / 2 - r * .10, e[:, 2].max() + .012, r))
    m = discs(m, [(x, y, z, r * .62) for x, y, z, r in dots], (104, 56, 26), nm="iris"); return discs(m, [(x, y, z + .008, r * .36) for x, y, z, r in dots], (16, 10, 8)), wb
def wario(): return glb("ds_dsi_-_super_mario_64_ds_-_wario.glb")
def woody(): return glb("woody_toy_story_3_the_video_game.glb")
def zombie():
    m, wb = glb("pvz_classic_zombie__stylized_3d_character.glb"); m.tex = [np.dstack([np.clip((t[..., :3] - 8) * 1.42, 0, 255), t[..., 3]]) for t in m.tex]
    c = m.V[m.F].mean(1); col = sample(m.tex[0], m.UV.mean(1)); e = (col[:, :3].min(1) > 215) & (c[:, 1] > 2.45) & (c[:, 2] > .1); dots = []
    for sd in (1, -1):                                                 # gozlere kucuk siyah bebek
        q = c[e & (c[:, 0] * sd > 0)]; r = max(np.ptp(q[:, 0]), np.ptp(q[:, 1])) / 2; dots.append((q[:, 0].mean() - sd * r * .22, q[:, 1].mean() - r * .05, q[:, 2].max() + .012, r * .34))
    return discs(m, dots, (18, 16, 14)), wb
def jake():
    m, wb = load_glb(_find("jake_el_perro_toon.glb")); pu = np.unique(m.F[m.M == m.mat("Material_004")]); P = m.V[pu]
    m.keep(~np.isin(m.M, [m.mat("Material_007"), m.mat("Material_004"), m.mat("Material_008")])); W = m.V[np.unique(m.F[m.M == m.mat("Material")])]; V, F, UV, M = [m.V], [m.F], [m.UV], [m.M]; n = len(m.V)
    m.names += ["pupil", "hi"]; m.tex += [np.full((4, 4, 4), 14.), np.full((4, 4, 4), 255.)]
    for sd in (1, -1):                                                 # kirli goz bebegi yerine duzgun, parlamali bebek
        p, w = P[P[:, 0] * sd > 0], W[W[:, 0] * sd > 0]; r = np.ptp(w[:, 0]) / 2; c = np.array([w[:, 0].mean() - sd * r * .10, w[:, 1].mean() + r * .04, 0])
        zf = lambda x, y: w[:, 2].mean() + math.sqrt(max(r * r * 1.02 - (x - w[:, 0].mean()) ** 2 - (y - w[:, 1].mean()) ** 2, 0)) * np.ptp(w[:, 2]) / (2 * r)
        for nm, rr, ox, oy, lift in (("pupil", .60, 0, 0, .03), ("hi", .20, .22, .24, .06)):
            k = 14; q = [(c[0] + r * ox, c[1] + r * oy)] + [(c[0] + r * ox + r * rr * math.cos(j / k * 2 * math.pi), c[1] + r * oy + r * rr * math.sin(j / k * 2 * math.pi)) for j in range(k)]
            V.append(np.array([(x, y, zf(x, y) + r * lift) for x, y in q])); F.append(np.array([(n, n + 1 + j, n + 1 + (j + 1) % k) for j in range(k)])); UV.append(np.full((k, 3, 2), .5)); M.append(np.full(k, m.names.index(nm))); n += k + 1
    m = Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(M), m.tex, m.names); m.tex[m.mat("Material_006")][..., :3] = (244, 172, 44); m.tex[m.mat("Material")][..., :3] = 252; return m.weld().normalize(), wb
def baby(kind):
    import meshio; M = importlib.import_module("ch_" + kind); V, T, F, tex = meshio.load_glb(_find("ch_m64_src.glb")); M.DISC_EYES = 0
    m = _clamp64(from_meshio(M.prep(V, T, F, tex)))
    t = m.tex[m.mat("Material_2")]; t[..., :3] = np.median(t[..., :3].reshape(-1, 3), 0)      # bebekte sakal izi yok
    for t in m.tex: t[..., :3] = tint(tint(t[..., :3], (30, 70, 230), (50, 88, 220), 60), (236, 10, 12), (232, 24, 26), 60)
    return m.weld().normalize(), None
def mama():                                                            # modeli depoda yok (kaynagi ve lisansi belirsiz)
    if not os.path.exists(os.path.join(HERE, "chars", "ch_mama.py")): raise FileNotFoundError("Cooking Mama model is not in this repository (see models/CREDITS.md)")
    import meshio; M = importlib.import_module("ch_mama"); return from_meshio(M.load_src(M.SRC)).weld().normalize(), None


# ------------------------------------------------------------------ kodla kurulan karakterler: yumusak kaynasan yuzey (SDF)
def _ell(P, c, r): q = (P - c) / r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / r, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def _cap(P, a, b, ra, rb): a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def _su(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def surface(fn, lo, hi, step=.05):
    from skimage.measure import marching_cubes
    ax = [np.arange(l, h + step, step) for l, h in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1); D = fn(G); v, f, _, _ = marching_cubes(D, 0, spacing=(step,) * 3); return v + lo, f
def solid(parts):
    """parts: [(V, F, ad)] -> Mesh (renkler cast.py'de konuma gore boyanir)"""
    V, F, M, n = [], [], [], 0
    for k, (v, f, _) in enumerate(parts): V.append(v); F.append(f + n); M.append(np.full(len(f), k)); n += len(v)
    F = np.concatenate(F); return Mesh(np.concatenate(V), F, np.full((len(F), 3, 2), .5), np.concatenate(M), [np.full((4, 4, 4), 255.) for _ in parts], [p[2] for p in parts])
def dec(vf, n):
    import fast_simplification as fs
    v, f = vf
    for ag in (3, 5, 7, 9):                                            # hedefe ulasana kadar
        if len(f) <= n * 1.05: break
        v, f = fs.simplify(np.asarray(v, np.float32), np.asarray(f, np.int32), target_count=n, agg=ag)
    return v, f


def dog():
    """Labrador yavrusu: iri bas, tombul govde, sarkik kulak"""
    def body(P):
        X = P.copy(); X[..., 0] = np.abs(X[..., 0]); d = _su(_ell(P, (0, 1.12, .42), (.46, .47, .52)), _ell(P, (0, 1.08, -.40), (.44, .43, .52)), .30); d = _su(d, _ell(P, (0, .98, .02), (.42, .38, .6)), .2)
        d = _su(d, _cap(P, (0, 1.30, .60), (0, 1.75, .85), .34, .32), .22)
        d = _su(d, _cap(X, (.25, .95, .50), (.27, .16, .56), .20, .145), .14); d = _su(d, _ell(X, (.275, .13, .68), (.17, .13, .24)), .08)
        d = _su(d, _cap(X, (.27, .98, -.55), (.29, .55, -.72), .25, .16), .14); d = _su(d, _cap(X, (.29, .55, -.72), (.28, .16, -.60), .15, .13), .08); d = _su(d, _ell(X, (.285, .13, -.48), (.165, .13, .24)), .08)
        return d
    def head(P):
        X = P.copy(); X[..., 0] = np.abs(X[..., 0]); d = _ell(P, (0, 2.26, .95), (.56, .53, .53)); d = _su(d, _ell(X, (.22, 2.06, 1.22), (.27, .22, .24)), .16); d = _su(d, _ell(P, (0, 2.12, 1.45), (.27, .20, .30)), .15); d = _su(d, _ell(P, (0, 1.95, 1.36), (.20, .11, .28)), .07); return d
    def ear(P): d = _ell((P - (.60, 2.28, .86)) @ np.array([[math.cos(.22), -math.sin(.22), 0], [math.sin(.22), math.cos(.22), 0], [0, 0, 1]]), (0, -.12, 0), (.11, .46, .29)); return d
    tail = lambda P: _su(_cap(P, (0, 1.32, -.80), (0, 1.62, -1.16), .115, .10), _cap(P, (0, 1.62, -1.16), (0, 1.98, -1.22), .10, .05), .05)
    E = surface(ear, (.3, 1.5, .4), (1., 2.8, 1.3), .045); e = dec(E, 52); er = (e[0] * (-1, 1, 1), e[1][:, ::-1])
    return solid([(*dec(surface(body, (-.7, -.1, -1.2), (.7, 2.2, 1.3), .05), 400), "body"), (*dec(surface(head, (-.8, 1.5, .2), (.8, 3., 2.), .045), 250), "head"), (*e, "earL"), (*er, "earR"), (*dec(surface(tail, (-.3, 1.1, -1.5), (.3, 2.2, -.5), .04), 48), "tail"),
                  (*dec(surface(lambda P: _ell(P, (0, 2.20, 1.74), (.125, .095, .075)), (-.2, 2., 1.55), (.2, 2.4, 1.9), .03), 28), "nose"), (*dec(surface(lambda P: np.maximum(_ell(P, (0, 1.62, .78), (.43, .16, .43)), -_ell(P, (0, 1.62, .78), (.30, .5, .30))), (-.5, 1.4, .3), (.5, 1.85, 1.3), .035), 60), "collar")]), None


def kirby(chest=False):
    def ball(P): return _ell(P, (0, 1.38, 0), (1.12, 1.08, 1.06))
    def arm(P): return _ell((P - (1.10, 1.48, .06)) @ np.array([[math.cos(.45), -math.sin(.45), 0], [math.sin(.45), math.cos(.45), 0], [0, 0, 1]]), (0, 0, 0), (.42, .30, .32))
    def foot(P): d = _ell(P - (.52, .28, .18), (0, 0, 0), (.44, .36, .64)); return np.maximum(d, -(P[..., 1] - .015))
    a = dec(surface(arm, (.5, 1., -.4), (1.7, 2.1, .6), .06), 60); f = dec(surface(foot, (0, -.05, -.6), (1.1, .8, 1.), .06), 84); mir = lambda v: (v[0] * (-1, 1, 1), v[1][:, ::-1])
    parts = [(*dec(surface(ball, (-1.3, .2, -1.3), (1.3, 2.6, 1.3), .08), 330), "ball"), (*a, "armL"), (*mir(a), "armR"), (*f, "footL"), (*mir(f), "footR")]
    if chest:
        def prism(pts, x0, x1):                                         # y-z kesiti (disbukey) x boyunca uzatilir
            n = len(pts); v = np.array([(x0, y, z) for y, z in pts] + [(x1, y, z) for y, z in pts]); f = [(i, (i + 1) % n, n + (i + 1) % n) for i in range(n)] + [(i, n + (i + 1) % n, n + i) for i in range(n)] + [(0, i + 1, i) for i in range(1, n - 1)] + [(n, n + i, n + i + 1) for i in range(1, n - 1)]
            f = np.array(f); c = v.mean(0); T = v[f]; w = np.einsum("ij,ij->i", np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), T.mean(1) - c) < 0; f[w] = f[w][:, ::-1]; return v, f
        cut = lambda vf, xs: vf
        lidp = [(3.02 + .46 * math.sin(math.pi * k / 7), .56 * math.cos(math.pi * k / 7)) for k in range(8)]
        for x0, x1, nm, g in ((-.80, -.62, "gold", 1.05), (-.62, .62, "lid", 1.), (.62, .80, "gold", 1.05)): parts.append((*prism([(3.02 + (y - 3.02) * g, z * g) for y, z in lidp], x0, x1), nm))
        for x0, x1, nm, g in ((-.80, -.62, "gold", 1.05), (-.62, .62, "box", 1.), (.62, .80, "gold", 1.05)): parts.append((*prism([(2.42, -.48 * g), (2.42, .48 * g), (2.94, .55 * g), (2.94, -.55 * g)], x0, x1), nm))
        parts.append((*prism([(2.92, -.61), (2.92, .61), (3.06, .61), (3.06, -.61)], -.83, .83), "gold")); parts.append((*prism([(2.80, .58), (2.80, .70), (3.20, .70), (3.20, .58)], -.16, .16), "lock"))
    return solid(parts), None


def star():
    from matplotlib.path import Path as MP
    R, r = 1.5, .80; pts = np.array([((R if k % 2 == 0 else r) * math.cos(math.radians(90 + 36 * k)), (R if k % 2 == 0 else r) * math.sin(math.radians(90 + 36 * k))) for k in range(10)])
    def sd(P):                                                        # yildiz y-z duzleminde; kenari yuvarlak, ortasi siskin
        q = np.stack([P[..., 2], P[..., 1] - 1.5], -1); s = q.shape[:-1]; q = q.reshape(-1, 2); d = np.full(len(q), 1e9)
        for a, b in zip(pts, np.roll(pts, -1, 0)): e = b - a; t = np.clip(((q - a) @ e) / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(q - a - t[:, None] * e, axis=1))
        d = np.where(MP(pts * .999).contains_points(q), -d, d).reshape(s); th = .20 + .34 * np.clip(-d, 0, .6); w = np.stack([np.maximum(d + .12, 0), np.maximum(np.abs(P[..., 0]) - th + .12, 0)], -1); return np.linalg.norm(w, axis=-1) - .12
    return solid([(*dec(surface(sd, (-.6, -.1, -1.7), (.6, 3.2, 1.7), .055), 260), "star")]), None
ALL = dict(m64=m64, nsmb=nsmb, luigi=luigi, bmario=lambda: baby("bmario"), bluigi=lambda: baby("bluigi"), kart=kart, dk=dk, wario=wario, sonic=sonic, zombie=zombie, woody=woody, jake=jake, mama=mama, dog=dog, kirby=kirby, kirbyss=lambda: kirby(True), star=star)
