"""Iskelet ve animasyon (chartex.py / cast.py icin). Boy 3 birim, yuz +z, +x karakterin solu, ayak tabani y = 0.
Pozlar YONLE yazilir (modelin dosyadaki durusundan bagimsiz):
  root (x,y,z) govde kaymasi | yaw, flip (derece; flip: one takla) | sq ezilme/uzama (1 = normal)
  hips, chest, head: (one egilme, donme, yana yatma) derece, ustundekine gore | hs: basin govde egimini telafi orani
  aL/aR ust kol, fL/fR on kol: (aci, yon): aci 0 asagi, 90 yatay, 180 yukari; yon 0 yana, 90 one, -90 arkaya
  hL/hR el (rx,ry,rz) | pL/pR ayak: (x,y,z, parmak kaldirma, disa donme), durustan fark | air 0..1: ayaklar govdeye bagli (havada)
  kL/kR diz disa acisi | ek kemikler: (rx,ry,rz)
Ayaklar iki kemikli ters kinematikle yere basar. Ek kemikler ('jig') yayla salinir (kulak, sac, kuyruk, sapka)."""
import math
import numpy as np

tau = 2 * math.pi
clamp = lambda u, a=0., b=1.: max(a, min(b, u))
EASE = {"lin": lambda u: u, "io": lambda u: u * u * (3 - 2 * u), "in": lambda u: u * u, "out": lambda u: 1 - (1 - u) ** 2, "out3": lambda u: 1 - (1 - u) ** 3, "in3": lambda u: u ** 3,
        "back": lambda u: 1 + 2.6 * (u - 1) ** 3 + 1.6 * (u - 1) ** 2, "hold": lambda u: 0. if u < 1 else 1.,
        "el": lambda u: 1 - math.cos(u * 3.2 * math.pi) * (1 - u) ** 2.2 if u < 1 else 1.}


def rx(a): a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def eul(e): return ry(e[1]) @ rx(e[0]) @ rz(e[2])
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)


def arc(a, b):                                                         # a yonunu b'ye goturen en kisa donus
    a, b = unit(a), unit(b); v = np.cross(a, b); c = float(a @ b)
    if c < -.9999: p = unit(np.cross(a, (1, 0, 0) if abs(a[0]) < .9 else (0, 1, 0))); return 2 * np.outer(p, p) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def ortho(M): u, _, v = np.linalg.svd(M); return u @ v
def dirv(e, s): el, az = math.radians(e[0]), math.radians(e[1]); return np.array([s * math.sin(el) * math.cos(az), -math.cos(el), math.sin(el) * math.sin(az)])


class Rig:
    """J: hips chest neck shL elL wrL legL knL anL toeL (saglar aynalanir), top. extra: [(ad, ust kemik, eklem, uc, yay ayari|None, yaricap)]"""
    def __init__(s, J, r=None, extra=(), W=None, wb=None):
        P = {k: np.array(v, float) for k, v in J.items()}
        P.setdefault("anL", np.array((P["knL"][0], .20, P["knL"][2]))); P.setdefault("toeL", P["anL"] + (0, -.12, .35)); P.setdefault("top", P["neck"] + (0, .7, 0))
        for k in list(P):
            if k.endswith("L") and k[:-1] + "R" not in P: P[k[:-1] + "R"] = P[k] * (-1, 1, 1)
        s.P = P; s.r = dict(hips=.42, chest=.40, head=.55, arm=.12, hand=.16, leg=.16, foot=.18); s.r.update(r or {}); s.extra = list(extra)
        s.par = {"hips": None, "chest": "hips", "head": "chest"}
        for q in "LR": s.par.update({"sh" + q: "chest", "el" + q: "sh" + q, "ha" + q: "el" + q})
        for q in "LR": s.par.update({"leg" + q: "hips", "kn" + q: "leg" + q, "ft" + q: "kn" + q})
        s.at = {"hips": P["hips"], "chest": P["chest"], "head": P["neck"]}
        for q in "LR": s.at.update({"sh" + q: P["sh" + q], "el" + q: P["el" + q], "ha" + q: P["wr" + q], "leg" + q: P["leg" + q], "kn" + q: P["kn" + q], "ft" + q: P["an" + q]})
        s.jig = {}
        for nm, pa, at, tip, k, rad in s.extra: s.par[nm] = pa; s.at[nm] = np.array(at, float); s.jig[nm] = (np.array(tip, float) - at, k, rad)
        s.bones = list(s.par); s.W, s.wb = W, wb

    def weights(s, V, side=.03, sharp=2.6, rules=None):
        """rules: fn(i, p) -> kemik adi (kesin baglama) ya da None"""
        if s.W is not None:
            out = np.zeros((len(V), len(s.bones)))
            for k, b in enumerate(s.wb): out[:, s.bones.index(b)] = s.W[:, k]
        else:
            P, r = s.P, s.r; sg = [("hips", P["hips"], P["chest"], r["hips"]), ("chest", P["chest"], P["neck"] - (0, .08, 0), r["chest"]), ("head", P["neck"] + (0, r["head"] * .8, 0), P["top"], r["head"]), ("head", P["neck"], P["top"], r.get("neck", .14))]
            for q in "LR":
                h = P["wr" + q] + unit(P["wr" + q] - P["el" + q]) * r["hand"] * 1.6
                sg += [("sh" + q, P["sh" + q], P["el" + q], r["arm"]), ("el" + q, P["el" + q], P["wr" + q], r["arm"]), ("ha" + q, P["wr" + q] + (h - P["wr" + q]) * .3, h, r["hand"]),
                       ("leg" + q, P["leg" + q], P["kn" + q], r["leg"]), ("kn" + q, P["kn" + q], P["an" + q], r["leg"]), ("ft" + q, P["an" + q] + (0, -.05, 0), P["toe" + q], r["foot"])]
            for nm, (d, _, rad) in s.jig.items(): sg.append((nm, s.at[nm] + d * .15, s.at[nm] + d, rad))
            D = np.full((len(V), len(s.bones)), 1e9)
            for b, a, c, rad in sg:
                d = c - a; t = np.clip(((V - a) @ d) / (d @ d + 1e-12), 0, 1); v = (np.linalg.norm(V - a - t[:, None] * d, axis=1) - rad) / .10
                if b[-1] in "LR" and b not in s.jig: v = np.where(V[:, 0] * (1 if b[-1] == "L" else -1) < -side, 1e8, v)
                k = s.bones.index(b); D[:, k] = np.minimum(D[:, k], v)
            b0 = D.argmin(1); out = np.zeros_like(D); nb = np.zeros((len(s.bones),) * 2, bool)
            for i, b in enumerate(s.bones):
                nb[i, i] = True
                if s.par[b]: j = s.bones.index(s.par[b]); nb[i, j] = nb[j, i] = True
            m = nb[b0]; e = np.exp(-(D - D[np.arange(len(V)), b0][:, None]) * sharp) * m; e[e < .08] = 0; out = e / e.sum(1, keepdims=True)
        if rules:
            for i, p in enumerate(V):
                b = rules(p)
                if b: out[i] = 0; out[i, s.bones.index(b)] = 1
        return out

    def fk(s, p):
        P = s.P; g = p.get; root = np.array(g("root", (0, 0, 0)), float); Ry = ry(g("yaw", 0)); base = Ry @ rx(g("flip", 0)) @ rz(g("roll", 0)); H = P["hips"]; axis = np.array([0, 0, H[2]])
        hp = Ry @ (H - axis) + axis + root; Rh = base @ eul(g("hips", (0, 0, 0))); R, X = {"hips": Rh}, {"hips": hp}
        cp = hp + Rh @ (P["chest"] - H); Rc = Rh @ eul(g("chest", (0, 0, 0))); R["chest"], X["chest"] = Rc, cp
        hs = g("hs", .55); Rn = ortho(Rc * (1 - hs) + base * hs); R["head"], X["head"] = Rn @ eul(g("head", (0, 0, 0))), cp + Rc @ (P["neck"] - P["chest"]) + np.array(g("hd", (0, 0, 0)), float)
        for q, sg in (("L", 1), ("R", -1)):
            sh, el, wr = P["sh" + q], P["el" + q], P["wr" + q]; shr = np.array(g("shr" + q, (0, 0, 0)), float) * (sg, 1, 1)
            A = arc(el - sh, dirv(g("a" + q, (20, 10)), sg)); B = arc(A @ (wr - el), dirv(g("f" + q, (28, 45)), sg)) @ A
            X["sh" + q] = cp + Rc @ (sh + shr - P["chest"]); R["sh" + q] = Rc @ A; X["el" + q] = X["sh" + q] + R["sh" + q] @ (el - sh) * g("st" + q, 1); R["el" + q] = Rc @ B
            X["ha" + q] = X["el" + q] + R["el" + q] @ (wr - el) * g("st" + q, 1); hh = g("h" + q, (0, 0, 0)); R["ha" + q] = R["el" + q] @ eul((hh[0], sg * hh[1], sg * hh[2]))
        air = g("air", 0)
        for q, sg in (("L", 1), ("R", -1)):
            lg, kn, an = P["leg" + q], P["kn" + q], P["an" + q]; o = g("p" + q, (0, 0, 0, 0, 0)); off = np.array((sg * o[0], o[1], o[2]), float)
            Tg = Ry @ (an + off - axis) + axis; Ta = hp + base @ (an + off - H); T = Tg * (1 - air) + Ta * air; fb = ortho(Ry * (1 - air) + base * air)
            A = hp + Rh @ (lg - H); l1, l2 = np.linalg.norm(kn - lg), np.linalg.norm(an - kn); d = T - A; L = float(np.linalg.norm(d)); L2 = clamp(L, abs(l1 - l2) + .02, (l1 + l2) * .9995); u = d / (L + 1e-9)
            pole = fb @ ry(sg * (g("k" + q, 8) + o[4] * .5)) @ np.array([0, 0, 1.]); pole = pole - u * (pole @ u)
            if np.linalg.norm(pole) < 1e-3: pole = fb @ np.array([0, 1., 0]); pole = pole - u * (pole @ u)
            pole = unit(pole); ca = clamp((l1 * l1 + L2 * L2 - l2 * l2) / (2 * l1 * L2), -1, 1); K = A + u * l1 * ca + pole * l1 * math.sqrt(1 - ca * ca); T = A + u * L2
            R1 = fb @ arc(kn - lg, fb.T @ (K - A)); R2 = arc(R1 @ (an - kn), T - K) @ R1
            R["leg" + q], X["leg" + q], R["kn" + q], X["kn" + q] = R1, A, R2, K; X["ft" + q] = T; R["ft" + q] = fb @ ry(sg * o[4]) @ rx(-o[3])
        for nm, pa, at, tip, k, rad in s.extra: X[nm] = X[pa] + R[pa] @ (s.at[nm] - s.at[pa]); R[nm] = R[pa] @ eul(g(nm, (0, 0, 0)))
        return R, X

    def bake(s, fn, length, fps=20, loop=False, sub=3):
        """fn(t) -> poz. Yaylar alt adimlarla hesaplanir; dongude once bir tur isinma. Donus: (kare, kemik, 3x4)"""
        n = int(round(length * fps)) + (0 if loop else 1); st = {}; out = []; dt = 1 / fps / sub; warm = int(math.ceil(1.5 / length)) * n if loop else 0
        for f in range(-warm * sub, n * sub):
            t = (f / (fps * sub)) % length if loop else max(0, f / (fps * sub))
            p = fn(t); R, X = s.fk(p)
            for nm, pa, at, tip, k, rad in s.extra:
                if not k: continue
                d0 = s.jig[nm][0]; L = np.linalg.norm(d0); goal = X[nm] + R[nm] @ d0
                if nm not in st: st[nm] = [goal.copy(), np.zeros(3)]
                x, v = st[nm]; w, z, lag = k; a = (goal - x) * w * w - v * 2 * z * w - np.array([0, 9 * lag, 0]); v = v + a * dt; x = x + v * dt; x = X[nm] + unit(x - X[nm]) * L; st[nm] = [x, v]
                R[nm] = arc(R[nm] @ d0, x - X[nm]) @ R[nm]
            if f < 0 or f % sub: continue
            q = p.get("sq", 1); S = np.diag((1 / math.sqrt(q), q, 1 / math.sqrt(q))); c = np.array([X["hips"][0], 0, X["hips"][2]]) if not p.get("air", 0) else X["hips"]; fr = []
            for b in s.bones: M = S @ R[b]; x = S @ (X[b] - c) + c; fr.append(np.c_[M, x - M @ s.at[b]])
            out.append(fr)
        return np.array(out)


# ------------------------------------------------------------------ poz araclari
def mix(a, b, k):                                                      # iki poz arasi
    if k <= 0: return dict(a)
    if k >= 1 and set(b) >= set(a): return dict(b)
    o = {}
    for q in set(a) | set(b):
        x, y = a.get(q, DEF.get(q)), b.get(q, DEF.get(q))
        if x is None: x = (0,) * len(y) if isinstance(y, tuple) else 0
        if y is None: y = (0,) * len(x) if isinstance(x, tuple) else 0
        o[q] = tuple(u + (v - u) * k for u, v in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * k
    return o


DEF = {"sq": 1, "hs": .55, "kL": 8, "kR": 8, "stL": 1, "stR": 1}


def seq(t, keys):                                                      # [(zaman, poz, gecis bicimi)]: poz poz animasyon
    if t <= keys[0][0]: return dict(keys[0][1])
    for (t0, a, *_), (t1, b, *e) in zip(keys, keys[1:]):
        if t <= t1: return mix(a, b, EASE[e[0] if e else "io"]((t - t0) / (t1 - t0)))
    return dict(keys[-1][1])


def add(p, **kw):                                                      # poza ekle
    o = dict(p)
    for k, v in kw.items(): x = o.get(k, DEF.get(k, (0,) * len(v) if isinstance(v, tuple) else 0)); o[k] = tuple(a + b for a, b in zip(x, v)) if isinstance(v, tuple) else x + v
    return o


def over(p, **kw): o = dict(p); o.update(kw); return o
def win(t, a, b, r=.2): return EASE["io"](clamp((t - a) / r)) * (1 - EASE["io"](clamp((t - b + r) / r)))
def osc(t, f, ph=0): return math.sin(tau * (t * f + ph))


# ------------------------------------------------------------------ hazir klipler
class Moves:
    """st: karakterin durusu (poz). U: hareket olcekleri"""
    def __init__(s, st, breath=1., sway=1., leg=1., heavy=1.): s.st, s.br, s.sw, s.lg, s.hv = st, breath, sway, leg, heavy

    def idle(s, t, L=4.0, look=1.):                                     # nefes, agirlik aktarma, bakinma (dongu)
        b = osc(t, 2 / L); w = osc(t, 1 / L); w2 = osc(t, 1 / L, -.12); k = s.sw
        p = add(s.st, root=(.055 * w * k, -.022 + .018 * b * s.br, 0), hips=(0, 2.5 * w2 * k, 2.6 * w * k), chest=(-2.6 * b * s.br, -3 * w2 * k, -4.2 * w * k), head=(1.6 * osc(t, 2 / L, -.2), 9 * osc(t, 1 / L, .22) * look, 2.4 * w * k),
                aL=(2.5 * b * s.br + 2 * w2 * k, 4 * osc(t, 2 / L, -.15)), aR=(2.5 * b * s.br - 2 * w2 * k, 4 * osc(t, 2 / L, -.15)), fL=(3 * osc(t, 2 / L, -.25), 6 * w2), fR=(3 * osc(t, 2 / L, -.25), -6 * w2),
                shrL=(0, .012 * b * s.br, 0), shrR=(0, .012 * b * s.br, 0))
        return p

    def run(s, t, f=2.0, stride=.55, lift=.42, lean=14, bob=.10, arms="run", yaw=9, width=0, spread=16):
        """dongu: bir tur 1/f saniye. Ayak yerdeyken geriye duz kayar, kalkinca bukulup one savrulur"""
        ph = (t * f) % 1.0; st = s.st
        def foot(u):
            u %= 1.0
            if u < .38: k = u / .38; return (width, 0, stride * (1 - 2 * k), 14 * (1 - k) ** 2 - 26 * k ** 3)
            k = (u - .38) / .62; z = -stride + 2 * stride * (k * k * (3 - 2 * k)); y = lift * math.sin(math.pi * min(1, k * 1.08) ** .8) * (1 if k < .93 else (1 - k) / .07)
            return (width, max(0, y), z, -62 * math.sin(math.pi * k) * (1 - k) - 26 * (1 - k) ** 4 + 14 * k ** 3)
        a, b = foot(ph), foot(ph + .5); w = math.sin(tau * (ph + .06)); c = math.cos(tau * 2 * (ph - .30))
        p = add(st, root=(0, bob * c - bob * .9, 0), hips=(lean * .45, yaw * w, 3 * w), chest=(lean * .75, -2.1 * yaw * w, -3 * w), head=(-lean * .35 + 3 * c, .8 * yaw * w, 0)); p["sq"] = 1 + .035 * c * s.hv
        p["pL"] = (*a, 0); p["pR"] = (*b, 0); p["kL"] = p["kR"] = 2
        if arms == "run":
            def arm(v): return (18 + 34 * abs(v), 90 if v > 0 else -90), (78 + 34 * v, 78)
            v = math.sin(tau * (ph + .5 + .06)); A, F = arm(v); B, G = arm(-v)
            e = lambda q: (math.degrees(math.acos(clamp(math.cos(math.radians(42 * q))))), 0)
            def sw(q): x = 46 * q; return (math.hypot(x, spread), math.degrees(math.atan2(x, spread)))
            p["aL"], p["aR"] = sw(v), sw(-v); g_ = 96 - max(0, spread - 16) * .5; p["fL"], p["fR"] = (84 + 38 * v, g_), (84 - 38 * v, g_)
        elif arms == "back": p["aL"] = p["aR"] = (62 + 5 * c, -68); p["fL"] = p["fR"] = (74 + 6 * c, -72)
        elif callable(arms): p.update(arms(ph))
        return p
