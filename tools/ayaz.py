"""Ayaz: Pokemon Black 2 kartusunun sahnesi icin ozgun yaratik (kar vasagi). Mor kurk, kehribar sirt kristalleri,
kutup isigi renginde kuyruk. Tamami kodla kurulur. +z on, +x sol."""
import math
import numpy as np
from chartex import *
from charrig import *


def tube(pts, rad, n=6):
    pts = np.array(pts, float); V, F, R = [], [], []
    for i, p in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); s = np.array((1., 0, 0)); s = unit(s - d * (s @ d)); u = np.cross(d, s); r = rad[i]; a, b = r if isinstance(r, tuple) else (r, r)
        if a <= 1e-6: R.append([len(V)]); V.append(p); continue
        R.append(list(range(len(V), len(V) + n))); V += [p + s * a * math.cos(tau * k / n) + u * b * math.sin(tau * k / n) for k in range(n)]
    for A, B in zip(R, R[1:]):
        for k in range(n):
            j = (k + 1) % n
            if len(A) == 1: F.append((A[0], B[j], B[k]))
            elif len(B) == 1: F.append((A[k], A[j], B[0]))
            else: F += [(A[k], A[j], B[j]), (A[k], B[j], B[k])]
    for r, o in ((R[0], 1), (R[-1], 0)):
        if len(r) > 1: F += [(r[0], r[k + 1], r[k]) if o else (r[0], r[k], r[k + 1]) for k in range(1, n - 1)]
    V, F = np.array(V), np.array(F); T = V[F] - V.mean(0); vol = np.einsum("ij,ij->i", np.cross(T[:, 0], T[:, 1]), T[:, 2]).sum(); return V, (F if vol > 0 else F[:, ::-1])


mir = lambda vf: (vf[0] * (-1, 1, 1), vf[1][:, ::-1])


def ayaz():
    from castsrc import solid, dec, surface, _ell, _cap, _su
    def body(P):
        X = P.copy(); X[..., 0] = np.abs(X[..., 0]); c = lambda a, b, r, s: _cap(X, a, b, r, s)
        d = _su(_ell(P, (0, 1.36, .52), (.38, .46, .50)), _cap(P, (0, 1.36, .3), (0, 1.36, -.6), .34, .31), .2); d = _su(d, _ell(P, (0, 1.34, -.70), (.36, .40, .42)), .2); d = _su(d, _cap(P, (0, 1.52, .72), (0, 1.98, 1.02), .31, .26), .18)
        d = _su(d, c((.22, 1.15, .62), (.25, .62, .58), .18, .125), .12); d = _su(d, c((.25, .62, .58), (.25, .14, .62), .125, .11), .05); d = _su(d, _ell(X, (.25, .12, .73), (.165, .125, .22)), .06)
        d = _su(d, c((.24, 1.2, -.74), (.28, .74, -.60), .26, .16), .12); d = _su(d, c((.28, .74, -.60), (.28, .42, -.92), .15, .10), .06); d = _su(d, c((.28, .42, -.92), (.28, .12, -.84), .10, .10), .05); return _su(d, _ell(X, (.28, .115, -.70), (.155, .12, .21)), .06)
    def head(P):
        X = P.copy(); X[..., 0] = np.abs(X[..., 0]); d = _ell(P, (0, 2.24, 1.18), (.43, .37, .40)); d = _su(d, _ell(X, (.09, 2.10, 1.52), (.13, .12, .17)), .10); return _su(d, _ell(P, (0, 1.99, 1.44), (.13, .07, .17)), .06)
    L = [(*dec(surface(body, (-.7, -.1, -1.4), (.7, 2.4, 1.5), .05), 520), "body"), (*dec(surface(head, (-.7, 1.7, .6), (.7, 2.8, 1.9), .045), 260), "head"), (*tube([(0, 2.20, 1.62), (0, 2.16, 1.70)], [(.085, .055), (.05, .03)], 6), "nose")]
    ear = tube([(.27, 2.46, 1.06), (.36, 2.74, 1.02), (.43, 2.98, .98)], [(.17, .10), (.12, .07), (.03, .02)], 6); tuft = tube([(.42, 2.94, .985), (.45, 3.08, .97), (.50, 3.26, .90)], [.035, .055, 0], 4)
    L += [(*ear, "earL"), (*mir(ear), "earR"), (*tuft, "tuftL"), (*mir(tuft), "tuftR")]
    for a, b, r in (((.33, 2.22, 1.18), (.70, 2.14, 1.02), .13), ((.32, 2.08, 1.20), (.66, 1.88, 1.06), .13), ((.24, 1.98, 1.22), (.46, 1.68, 1.12), .11)):   # yanak tuyleri
        t = tube([a, b], [(r, r * .8), 0], 5); L += [(*t, "ruff"), (*mir(t), "ruff")]
    for x, y, z, h, r, le in ((0, 1.70, .42, .52, .12, -.10), (.13, 1.64, .16, .36, .09, -.10), (-.14, 1.62, .06, .46, .10, -.14), (.05, 1.62, -.22, .56, .12, -.18), (-.08, 1.62, -.50, .36, .09, -.18), (.10, 1.60, -.62, .28, .08, -.16)):  # sirt kristalleri
        L.append((*tube([(x, y - .08, z), (x * 1.5, y + h * .62, z + le * .6), (x * 1.8, y + h, z + le)], [r * .8, r, 0], 5), "gem"))
    L.append((*tube([(0, 1.50, -1.00), (0, 1.60, -1.28), (0, 1.88, -1.55), (0, 2.28, -1.62), (0, 2.66, -1.46), (0, 2.92, -1.16)], [.10, .17, .26, .30, .21, 0], 9), "tail"))
    return solid(L), None


def paint(Cc, P, nm):
    nm = np.array(nm); x, y, z = P.T; ax = np.abs(x); sm = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1); on = lambda *n: np.isin(nm, n)
    mix = lambda a, b, k: np.array(a, float) * (1 - k[:, None]) + np.array(b, float) * k[:, None]
    F1, F2, PL, MT = (104, 66, 156), (134, 92, 186), (236, 222, 248), (120, 255, 206); o = mix(F1, F2, sm(y, .8, 1.8))
    b = on("body"); be = np.maximum(sm(y, 1.18, 1.0) * (ax < .22) * (y > .85), sm(z - .35 * y, .28, .44) * sm(y, 1.0, 1.25)); o[b] = (o * (1 - be[:, None]) + np.array(PL) * be[:, None])[b]
    so = b & (y < .34); o[so] = mix((60, 36, 100), F1, sm(y, .2, .34))[so]; st = b & (y > 1.1) & (ax > .16) & (z < .35) & (np.abs((z * 3.2 + .35 * np.sin(y * 7)) % 1 - .5) < .10); o[st] = MT
    band = b & (np.abs(y - .44) < .028); o[band] = MT; toe = b & (y < .11) & (np.abs(ax - .265) < .10) & (np.abs((ax - .265) * 12 % 1 - .5) < .10) & ((z > .84) | ((z > -.6) & (z < -.4))); o[toe] = (36, 20, 66)
    h = on("head"); mz = np.clip(1.6 - np.sqrt((x / .24) ** 2 + ((y - 2.05) / .15) ** 2 + ((z - 1.54) / .30) ** 2), 0, 1); o[h] = (o * (1 - mz[:, None]) + np.array(PL) * mz[:, None])[h]
    fr = h & (z > 1.25); u = ax - .205; v = y - 2.29 - .28 * u; e = lambda a, c, dx=0, dy=0: ((u - dx) / a) ** 2 + ((v - dy) / c) ** 2 < 1
    o[fr & e(.135, .098)] = (44, 24, 78); o[fr & e(.108, .072)] = (255, 190, 60); o[fr & e(.082, .045, 0, -.02)] = (255, 226, 120); o[fr & e(.030, .066)] = (30, 14, 40); o[fr & e(.024, .022, -.035, .030)] = 255
    dia = h & (z > 1.1) & (ax / .055 + np.abs(y - 2.50) / .10 < 1); o[dia] = MT; o[h & (z > 1.35) & (np.abs(y - (2.045 + .25 * ax)) < .012) & (ax < .16)] = (84, 44, 104)
    o[on("nose")] = (58, 30, 84); er = on("earL", "earR"); o[er] = mix(F2, (70, 42, 116), sm(y, 2.6, 2.95))[er]; o[er & (z > 1.05) & (y < 2.86)] = (238, 166, 200); tf = on("tuftL", "tuftR"); o[tf] = MT
    r = on("ruff"); o[r] = mix(F2, PL, sm(ax, .36, .58))[r]; g = on("gem"); fa = .5 + .5 * np.sign(np.sin(np.arctan2(z * 7 % 1 - .5, x * 7) * 2.5)); o[g] = (mix((226, 116, 24), (255, 214, 96), sm(y, 1.65, 2.15)) + 22 * fa[:, None])[g]
    t = on("tail"); k = sm(y, 1.5, 2.85); c = np.where(k[:, None] < .35, mix(F1, (40, 206, 190), sm(k, .05, .35)), np.where(k[:, None] < .7, mix((40, 206, 190), MT, sm(k, .35, .7)), mix(MT, (255, 150, 214), sm(k, .7, 1.)))); c = c + 20 * np.sin(np.arctan2(x, z + 1.45) * 5 + y * 6)[:, None]; o[t] = c[t]
    return np.clip(o, 0, 255)


def rig(m):
    from cast import Free
    B = [("hips", None, (0, 1.34, -.5)), ("chest", "hips", (0, 1.36, .15)), ("head", "chest", (0, 1.90, .95)), ("t1", "hips", (0, 1.50, -1.02)), ("t2", "t1", (0, 2.0, -1.60))]
    for s, x in (("L", 1), ("R", -1)): B += [("fu" + s, "chest", (.23 * x, 1.15, .60)), ("fl" + s, "fu" + s, (.25 * x, .62, .58)), ("bu" + s, "hips", (.25 * x, 1.2, -.72)), ("bl" + s, "bu" + s, (.28 * x, .74, -.60)), ("ea" + s, "head", (.27 * x, 2.48, 1.05))]
    R = Free(B); ix = R.bones.index; lab = np.zeros(len(m.V), int); lab[m.F] = m.M[:, None]; W = np.zeros((len(m.V), len(R.bones))); sm = lambda v, a, b: float(np.clip((v - a) / (b - a), 0, 1))
    for i, (x, y, z) in enumerate(m.V):
        nm = m.names[lab[i]]; s = "L" if x > 0 else "R"; c = sm(z, -.40, .25)
        if nm in ("head", "nose", "ruff"): w = {"head": 1}
        elif nm[:2] in ("ea", "tu"): w = {"ea" + nm[-1]: 1}
        elif nm == "tail": k = sm(y, 1.75, 2.2); w = {"t1": 1 - k, "t2": k}
        elif nm == "gem": w = {"chest": 1} if z > -.1 else {"hips": 1}
        else:
            w = {"chest": c, "hips": 1 - c}
            if y > 1.55 and z > .45: k = sm(y, 1.6, 1.95); w = {"chest": 1 - k, "head": k}
            elif y < 1.12 and abs(x) > .05: k = 1 - sm(y, .84, 1.12); j = 1 - sm(y, .54, .74); a, b = ("fu", "fl") if z > 0 else ("bu", "bl"); w = {q: v * (1 - k) for q, v in w.items()}; w[a + s] = k * (1 - j); w[b + s] = k * j
        for q, v in w.items(): W[i, ix(q)] += v
    W /= W.sum(1, keepdims=True)
    def idle(t):                                                         # nefes, kuyruk salinimi, kulak seyirmesi
        b = osc(t, .5); s = osc(t, .25); tw = win(t, 2.4, 2.8, .1) * osc(t, 6); return dict(root=(0, .008 * b, 0), chest=(1.2 * b, 0, 0), head=(2 * osc(t, .5, .2), 9 * s, 3 * osc(t, .25, .2)), t1=(4 * osc(t, .5, .1), 16 * osc(t, .5), 0), t2=(6 * osc(t, .5, .3), 14 * osc(t, .5, -.15), 0), eaL=(0, 0, 14 * tw), eaR=(0, 0, 0))
    def run(t):                                                          # uzun sicrayisli kosu
        ph = t * 2.5 % 1; w, c = math.sin(tau * ph), math.cos(tau * ph); q = lambda o: math.sin(tau * (ph + o)); p = dict(root=(0, .18 * max(0, c) - .04, 0), hips=(-10 * w, 0, 0), chest=(19 * w, 0, 0), head=(-10 * w - 4, 0, 0), t1=(-34 + 12 * c, 0, 0), t2=(-22 + 14 * w, 0, 0), eaL=(-22, 0, 0), eaR=(-22, 0, 0))
        for s, o in (("L", 0), ("R", .08)): p["fu" + s] = (54 * q(o + .02), 0, 0); p["fl" + s] = (34 * max(0, q(o - .22)) + 5, 0, 0); p["bu" + s] = (-50 * q(o + .05), 0, 0); p["bl" + s] = (-26 * max(0, -q(o - .2)), 0, 0)
        return p
    K = ("hips", "chest", "head", "t1", "t2", "fuL", "fuR", "flL", "flR", "buL", "buR", "blL", "blR", "eaL", "eaR"); N0 = dict(root=(0, 0, 0), sq=1., **{k: (0, 0, 0) for k in K})
    def howl(t):                                                         # cömelir, on ayaklarini kaldirip yere vurur: buz cikar
        CR = over(N0, root=(0, -.10, -.06), hips=(5, 0, 0), head=(14, 0, 0), buL=(-14, 0, 0), buR=(-14, 0, 0), blL=(20, 0, 0), blR=(20, 0, 0), t1=(16, 0, 0), eaL=(-20, 0, 0), eaR=(-20, 0, 0)); UP = over(N0, root=(0, .10, -.12), hips=(-30, 0, 0), chest=(-10, 0, 0), head=(-10, 0, 0), fuL=(-46, 0, 0), fuR=(-34, 0, 0), flL=(62, 0, 0), flR=(54, 0, 0), buL=(30, 0, 0), buR=(30, 0, 0), t1=(24, 0, 0), t2=(16, 0, 0)); HT = over(N0, root=(0, -.06, .06), chest=(5, 0, 0), head=(-26, 0, 0), t1=(-16, 0, 0), t2=(-12, 0, 0), sq=.97)
        return seq(t, [(0, N0), (.24, CR, "io"), (.52, UP, "out"), (.68, HT, "in"), (1.20, over(HT, root=(0, 0, .03), sq=1.), "io"), (1.7, N0, "io")])
    def stretch(t):                                                      # kedi gibi gerinir, sonra silkinir
        k = win(t, .1, 1.6, .4); s = win(t, 1.7, 2.5, .15); w = osc(t, 7) * s; p = over(N0, root=(0, -.16 * k, -.10 * k), hips=(14 * k, 0, 5 * w), chest=(8 * k, 0, -8 * w), head=(-26 * k, 0, 18 * w), t1=(18 * k, 12 * w, 0), t2=(12 * k, 16 * w, 0), eaL=(0, 0, 16 * w), eaR=(0, 0, 16 * w))
        for q in "LR": p["fu" + q] = (-58 * k, 0, 0); p["fl" + q] = (24 * k, 0, 0); p["bu" + q] = (-14 * k, 0, 0)
        return p
    return R, W, [("idle", 4.0, True, idle), ("run", .8, True, run), ("act", 1.7, False, howl), ("act2", 2.8, False, stretch)]
