"""Goril iskeleti ve hareketleri (charrig.Rig ustune): eller yere basar (ters kinematik), govde arkaya kalkar, gogus dover.
Ek poz alanlari: gL/gR (x,y,z) elin yerdeki durusundan farki (x disa) | cL/cR 0..1 el yerden gogse gecer | bL/bR (x,y,z) gogus onundeki bilek yeri (dosyadaki durusa gore)."""
from charrig import *

J = dict(hips=(0, 1.10, -.95), chest=(0, 1.55, -.35), neck=(0, 2.02, .22), top=(0, 2.7, .55), shL=(.88, 1.88, .02), elL=(1.42, 1.12, .50), wrL=(1.25, .46, .62), legL=(.55, 1.02, -.95), knL=(.86, .72, -.62), anL=(.80, .24, -1.10), toeL=(.85, .08, -.72))
IN, OUT = (.62, .74, .34), (1.06, .60, .70)                          # yumruk goguste / geri cekilmis
G0 = dict(hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), hs=.55, gL=(0, 0, 0), gR=(0, 0, 0), cL=0, cR=0, bL=OUT, bR=OUT)


class Ape(Rig):
    def dist(s, V):
        P = s.P; sg = [("hips", (0, 1.05, -1.05), (0, 1.25, -.75), .52), ("chest", (0, 1.5, -.35), (0, 1.75, .0), .62), ("tie", (0, .30, .43), (0, 1.20, .42), .10), ("hips", (-.25, .92, -.35), (.25, .92, -.35), .44), ("chest", (-.3, 1.2, -.05), (.3, 1.2, -.05), .42), ("head", (0, 2.45, .50), (0, 2.6, .60), .42), ("head", (0, 1.80, 1.0), (0, 1.80, .85), .50)]
        for q, x in (("L", 1), ("R", -1)):
            sg += [("sh" + q, P["sh" + q], P["el" + q], .40), ("el" + q, P["el" + q], P["wr" + q], .36), ("ha" + q, P["wr" + q] + (0, -.16, 0), P["wr" + q] + (-.1 * x, -.36, 0), .30),
                   ("leg" + q, P["leg" + q], P["kn" + q], .34), ("kn" + q, P["kn" + q], P["an" + q], .28), ("ft" + q, P["an" + q] + (0, -.12, -.1), P["toe" + q], .22)]
        D = np.full((len(V), len(s.bones)), 1e9)
        for b, a, c, r in sg:
            a, c = np.array(a, float), np.array(c, float); d = c - a; t = np.clip((V - a) @ d / (d @ d), 0, 1); v = (np.linalg.norm(V - a - t[:, None] * d, axis=1) - r) / .16
            if b[-1] in "LR": v = np.where(V[:, 0] * (1 if b[-1] == "L" else -1) < .05, 1e8, v)
            k = s.bones.index(b); D[:, k] = np.minimum(D[:, k], v)
        return D

    def carve(s, V):                                                   # dururken birbirine degen ama ayri oynayan yerler: arada ince bosluk acilir
        D = s.dist(V); g = lambda f: D[:, [i for i, b in enumerate(s.bones) if b[:2] in f]].min(1); near = lambda a, b: (np.abs(a - b) < .55) & (np.minimum(a, b) < 2.5)
        y = V[:, 1]; return near(g(("el", "ha")), g(("ch", "he", "hi", "le", "kn", "ft"))) & (y < 1.5) | near(g(("sh",)), g(("le", "kn", "ft"))) & (y < 1.5) | near(g(("kn", "ft")), g(("ch",))) & (y < .95)

    def weights(s, V):
        D = s.dist(V); b0 = D.argmin(1); nb = np.eye(len(s.bones), dtype=bool)
        for i, b in enumerate(s.bones):
            if s.par[b]: j = s.bones.index(s.par[b]); nb[i, j] = nb[j, i] = True
        e = np.exp(-(D - D[np.arange(len(V)), b0][:, None]) * 1.5) * nb[b0]; e[e < .08] = 0; return e / e.sum(1, keepdims=True)

    def fk(s, p):
        R, X = Rig.fk(s, p); P = s.P; Ry = ry(p.get("yaw", 0)); Rc = R["chest"]
        for q, sg in (("L", 1), ("R", -1)):
            sh, el, wr = P["sh" + q], P["el" + q], P["wr" + q]; A = X["chest"] + Rc @ (sh - P["chest"]); l1, l2 = np.linalg.norm(el - sh), np.linalg.norm(wr - el); c = p.get("c" + q, 0); g = np.array(p.get("g" + q, (0, 0, 0)), float) * (sg, 1, 1)
            T = Ry @ (wr + g) * (1 - c) + (X["chest"] + Rc @ (np.array(p.get("b" + q, OUT), float) * (sg, 1, 1) - P["chest"])) * c
            d = T - A; L = np.linalg.norm(d); L2 = clamp(L, abs(l1 - l2) + .05, (l1 + l2) * .995); u = d / (L + 1e-9)
            pole = Ry @ ((el - sh) - (wr - sh) * ((el - sh) @ (wr - sh)) / ((wr - sh) @ (wr - sh))) * (1 - c) + Rc @ np.array((sg * .55, -.15, .05)) * c; pole = unit(pole - u * (pole @ u))
            ca = clamp((l1 * l1 + L2 * L2 - l2 * l2) / (2 * l1 * L2), -1, 1); K = A + u * l1 * ca + pole * l1 * math.sqrt(1 - ca * ca); T = A + u * L2
            B = ortho(Ry * (1 - c) + Rc * c); R1 = arc(B @ (el - sh), K - A) @ B; R2 = arc(R1 @ (wr - el), T - K) @ R1
            X["sh" + q], R["sh" + q], X["el" + q], R["el" + q], X["ha" + q] = A, R1, K, R2, T; k = clamp(1 - np.linalg.norm(g) * .8 + .2) * (1 - c); R["ha" + q] = ortho(Ry * k + R2 * (1 - k)) @ eul(p.get("h" + q, (0, 0, 0)))
        c = max(p.get("cL", 0), p.get("cR", 0)); X["tie"] = X["tie"] + Ry @ np.array((0, 0, .10 * c)); R["tie"] = Ry @ rx(-4 - 11 * c + .35 * (p.get("hips", (0,))[0] + p.get("chest", (0,))[0]) * (1 - c)); return R, X


def idle(t, L=4.0):                                                    # yumruklara dayali: agir nefes, agirlik aktarma, omuz oynatma
    b, w, w2 = osc(t, 2 / L), osc(t, 1 / L), osc(t, 1 / L, -.14); lift = max(0, osc(t, 1 / L, -.30)) ** 3
    return dict(G0, root=(.09 * w, -.03 + .035 * b, .02 * w2), hips=(1.5 * b, 2.5 * w2, 2.5 * w), chest=(-4.5 * b, -4 * w2, -4 * w), head=(3 * osc(t, 2 / L, -.18), 10 * osc(t, 1 / L, .2), 3 * w2), gR=(.02 * lift, .16 * lift, .10 * lift), sq=1 + .012 * b)


def run(t, f=2.0):                                                     # dort ayak dortnala: once yumruklar, sonra arka ayaklar
    u = t * f % 1
    def step(v, n, h):
        v %= 1
        if v < .42: return 0, n * (1 - 2 * v / .42)
        k = (v - .42) / .58; return h * math.sin(math.pi * k), -n + 2 * n * k * k * (3 - 2 * k)
    a, b, c, d = step(u, .48, .40), step(u - .12, .48, .40), step(u - .50, .40, .30), step(u - .60, .40, .30); w = math.sin(tau * (u - .05)); v = math.cos(tau * (u - .05))
    return dict(G0, root=(0, .10 + .12 * math.sin(tau * (u - .62)), 0), hips=(9 * w, 0, 0), chest=(-12 * w, 3 * v, 0), head=(4 * w, 0, 0), hs=.8, gL=(0, a[0], a[1]), gR=(0, b[0], b[1]), pL=(0, c[0], c[1], -40 * c[0], 0), pR=(0, d[0], d[1], -40 * d[0], 0))


UP = dict(G0, root=(0, .34, .10), hips=(-44, 0, 0), chest=(-10, 0, 0), head=(-6, 0, 0), hs=.75, cL=1, cR=1)


def beat(t, T=1.7):                                                    # comel, arkaya kalk, gogsu dov (saniyede 7 vurus), iki yumrugu yere indir
    crouch = dict(G0, root=(0, -.16, -.06), hips=(7, 0, 0), chest=(8, 0, 0), head=(6, 0, 0), sq=.95)
    air = dict(UP, root=(0, .42, .16), hips=(-34, 0, 0), chest=(-8, 0, 0), head=(-14, 0, 0), bL=(1.15, 1.75, 1.25), bR=(1.15, 1.75, 1.25)); hit = dict(G0, root=(0, -.14, .06), hips=(9, 0, 0), chest=(9, 0, 0), head=(-8, 0, 0), sq=.92)
    p = seq(t, [(0, G0), (.16, crouch, "out"), (.40, UP, "io"), (1.18, UP, "lin"), (1.30, air, "out"), (1.42, hit, "in"), (1.55, dict(G0, root=(0, .03, 0)), "io"), (T, G0, "io")]); k = win(t, .34, 1.22, .10)
    if k > 0:
        s = math.sin(tau * 3.5 * (t - .40)); m = lambda v: tuple(o + (i - o) * EASE["io"]((v + 1) / 2) for i, o in zip(IN, OUT)); p = mix(p, dict(p, bL=m(s), bR=m(-s)), k)
        p = add(p, chest=(1.5 * abs(s) * k, 7 * s * k, 3 * s * k), head=(-9 * k, -5 * s * k, 4 * s * k), root=(.03 * s * k, .02 * abs(s) * k, 0))
    return p


def slap(t, T=2.4):                                                    # sag eliyle yere iki kez vurur, kafasini sallar
    up = dict(G0, root=(.12, .02, -.04), hips=(-5, 0, 3), chest=(-9, 10, 7), head=(-6, -8, 0), gR=(.12, .95, .45)); dn = dict(G0, root=(.06, -.08, .04), hips=(3, 0, 0), chest=(6, -4, -4), head=(7, 0, 0), gR=(.04, 0, .22), sq=.97)
    p = seq(t, [(0, G0), (.30, up, "out"), (.44, dn, "in"), (.56, dn), (.80, up, "out"), (.94, dn, "in"), (1.10, dn), (1.40, G0, "io"), (T, G0)]); k = win(t, 1.25, 2.25, .25); return add(p, head=(-5 * k, 16 * osc(t, 2.2) * k, 5 * osc(t, 2.2, .2) * k), chest=(-3 * k, 0, 0))


CLIPS = [("idle", 4.0, True, idle), ("run", 1.0, True, run), ("act", 1.7, False, beat), ("act2", 2.4, False, slap)]
