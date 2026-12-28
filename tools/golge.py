"""Giratina (Pokemon Platinum sahnesi): dosyanin KENDI iskeleti ve agirliklari; hareketler burada yazilir (dosyada animasyon yok).
Poz: kemik adi -> (one egilme, donme, yana yatma) derece, ustundekine gore | root (x,y,z)
  wL/wR kanat: (disa acilma, yana yatma, kaldirma); w2, w3 kanadin orta ve uc parcasi icin ek acilma
  f1L.. f3R ayak (1 on, 2 orta, 3 arka): (x,y,z) yerden fark; up1 0..1: on ayaklar govdeyle birlikte kalkar"""
from charrig import *
from glbclip import Bones

KEEP = dict(body="Waist_", neck1="Neck1_", neck2="Neck2_", neck3="Neck3_", head="Head_", jaw="Jaw_", tail1="Tail1_", tail3="Tail3_", tail4="Tail4_", wL1="LFeelerA1", wL2="LFeelerA3", wL3="LFeelerA5", wR1="RFeelerA1", wR2="RFeelerA3", wR3="RFeelerA5",
            f1L="LThigh_", f1R="RThigh_", f2L="LThigh2", f2R="RThigh2", f3L="LThigh3", f3R="RThigh3")
FOOT = dict(f1=(.76, .0, .92), f2=(.75, .0, .24), f3=(.75, .0, -.42))


class Golge(Bones):
    def fk(s, p):
        g = p.get; Z = (0, 0, 0); R = {"body": eul(g("body", Z))}; X = {"body": np.array(g("root", Z), float) + PIV + R["body"] @ (s.at["body"] - PIV)}
        order = [b for b in s.bones if b != "body" and b[0] != "f"]
        while order:
            b = order.pop(0); a = s.par[b]
            if a not in R: order.append(b); continue
            X[b] = X[a] + R[a] @ (s.at[b] - s.at[a])
            if b[0] == "w":
                sg = 1 if b[1] == "L" else -1; w = g("w" + b[1], (24, 14, 0)); k = b[2]
                E = ry(-sg * w[0]) @ rz(-sg * w[1]) @ rx(w[2]) if k == "1" else ry(-sg * g("w" + k, 8)) @ rx(w[2] * .45)
            else: E = eul(g(b, Z))
            R[b] = R[a] @ E
        for b in s.bones:                                              # bacak: ayak yerinde kalir, ust ucu govdeyi izler
            if b[0] != "f": continue
            sg = 1 if b[2] == "L" else -1; f = np.array(FOOT[b[:2]]) * (sg, 1, 1); h = X["body"] + R["body"] @ (s.at[b] - s.at["body"]); u = g("up1", 0) if b[1] == "1" else 0
            fw = f + np.array(g(b, Z), float) * (sg, 1, 1); fb = X["body"] + R["body"] @ (f + (0, .10, -.10) - s.at["body"]); t = fw * (1 - u) + fb * u
            R[b] = arc(f - s.at[b], t - h); X[b] = t - R[b] @ (f - s.at[b])
        return R, X

    def bake(s, fn, length, fps, loop):
        n = int(round(length * fps)) + (not loop); out = []
        for i in range(n): R, X = s.fk(fn(i / fps)); out.append([np.c_[R[b], X[b] - R[b] @ s.at[b]] for b in s.bones])
        return np.array(out)


PIV = np.array((0, .75, -.45))                                         # sahlanirken arka bacaklarin ustunden doner


def alive(t, L, k=1.):                                                 # nefes + boyundan kuyruga gecen yilan dalgasi + kanat dalgasi
    b, n = osc(t, 2 / L), lambda ph: osc(t, 1 / L, ph); q = osc(t, 2 / L, -.10)
    return dict(root=(.045 * n(0) * k, .022 * b * k, 0), body=(-1.4 * b * k, 2 * n(-.1) * k, 1.8 * n(0) * k),
                neck1=((4 * b - 3) * k, 8 * n(.02) * k, 4 * n(-.05) * k), neck2=((5 * osc(t, 2 / L, -.08) + 2) * k, 9 * n(-.10) * k, 6 * n(-.15) * k), neck3=((-5 * osc(t, 2 / L, -.16) + 3) * k, 7 * n(-.20) * k, 5 * n(-.25) * k), head=((-4 * osc(t, 2 / L, -.24) + 1) * k, -12 * n(-.12) * k, -9 * n(-.2) * k), jaw=(2 + 2 * b, 0, 0),
                tail1=(2 * b, 13 * n(-.25) * k, 0), tail3=(5 * osc(t, 2 / L, -.2) + 3, 19 * n(-.40) * k, 0), tail4=(8 * osc(t, 2 / L, -.35) + 6, 24 * n(-.55) * k, 0),
                wL=(28 + 11 * q * k, 16 + 9 * osc(t, 2 / L, -.18) * k, 5 * b * k), wR=(28 + 11 * q * k, 16 + 9 * osc(t, 2 / L, -.18) * k, 5 * b * k), w2=10 + 11 * osc(t, 2 / L, -.26) * k, w3=10 + 15 * osc(t, 2 / L, -.38) * k)


def idle(t, L=5.0): return alive(t, L)
REST = alive(0, 5.0)


def enter(t, T=2.2):                                                   # golgeden: boyun ice kivrik, kanatlar kapali -> dogrulur, kanatlarini savurarak acar
    curl = dict(REST, root=(0, -.06, -.05), body=(6, 0, 0), neck1=(34, 10, 0), neck2=(34, 14, 6), neck3=(26, 10, 6), head=(18, 8, 0), tail1=(-6, 30, 0), tail3=(-4, 42, 0), tail4=(0, 46, 0), wL=(-4, 0, 34), wR=(-4, 0, 34), w2=-6, w3=-10)
    mid = dict(REST, neck1=(12, -14, -6), neck2=(6, -16, -8), neck3=(4, -10, -6), head=(14, 4, 6), tail1=(0, -20, 0), tail3=(4, -28, 0), tail4=(8, -30, 0), wL=(8, 6, 22), wR=(8, 6, 22), w2=-4, w3=-8)
    wide = dict(REST, root=(0, .03, 0), body=(-4, 0, 0), neck1=(-10, 4, 2), neck2=(-9, 4, 2), neck3=(2, 0, 0), head=(12, 0, 0), jaw=(10, 0, 0), tail1=(4, 14, 0), tail3=(9, 20, 0), tail4=(14, 24, 0), wL=(62, 34, -12), wR=(62, 34, -12), w2=16, w3=30)
    return seq(t, [(0, curl), (.55, curl), (1.10, mid, "io"), (1.62, wide, "out"), (T, REST, "io")])


def roar(t, T=1.7):                                                    # sahlan, ayaklarini yere vur (.43), boynu uzatip kukre, titre
    back = dict(REST, root=(0, .04, -.05), body=(-25, 0, 0), up1=1, neck1=(-15, 0, 0), neck2=(-16, 0, 0), neck3=(4, 0, 0), head=(26, 0, 0), wL=(4, 4, 30), wR=(4, 4, 30), w2=-6, w3=-14, tail1=(10, 0, 0), tail3=(4, 0, 0), tail4=(0, 0, 0))
    slam = dict(REST, root=(0, -.05, .05), body=(5, 0, 0), up1=0, neck1=(17, 0, 0), neck2=(17, 0, 0), neck3=(2, 0, 0), head=(-30, 0, 0), jaw=(34, 0, 0), wL=(64, 6, 16), wR=(64, 6, 16), w2=10, w3=16, tail1=(16, 0, 0), tail3=(16, 0, 0), tail4=(18, 0, 0))
    p = seq(t, [(0, REST), (.30, back, "out"), (.43, slam, "in"), (1.08, dict(slam, root=(0, -.02, .03), wL=(56, 6, 12), wR=(56, 6, 12))), (T, REST, "io")]); k = win(t, .40, 1.18, .12)
    return add(p, head=(2 * osc(t, 9) * k, 9 * osc(t, 3.6) * k, 7 * osc(t, 3.6, .2) * k), neck2=(0, 6 * osc(t, 3.6, .1) * k, 0), wL=(5 * osc(t, 8) * k, 0, 0), wR=(5 * osc(t, 8) * k, 0, 0), w3=9 * osc(t, 8, -.2) * k, tail3=(0, 14 * osc(t, 2.4) * k, 0), tail4=(0, 20 * osc(t, 2.4, -.15) * k, 0))


def prowl(t, T=3.0):                                                   # basini egip yaklastirir, iki kez kanat cirpar, on ayagiyla yeri eseler
    low = dict(REST, root=(0, -.02, .05), body=(3, 4, 0), neck1=(20, 14, 0), neck2=(18, 16, 5), neck3=(0, 10, 5), head=(-20, 10, 12), jaw=(12, 0, 0), tail1=(12, -16, 0), tail3=(12, -26, 0), tail4=(14, -30, 0)); high = dict(REST, neck1=(-10, -6, 0), neck2=(-10, -8, -3), neck3=(4, -6, 0), head=(12, -8, -6), tail1=(4, 18, 0), tail3=(8, 26, 0), tail4=(10, 30, 0))
    p = seq(t, [(0, REST), (.55, low, "io"), (1.25, dict(low, head=(-16, -8, -12))), (1.75, high, "io"), (2.45, high), (T, REST, "io")])
    k = win(t, 1.45, 2.85, .2); w = osc(t - 1.45, 1.6, -.25); v = osc(t - 1.45, 1.6, -.38); z = osc(t - 1.45, 1.6, -.5); p = add(p, wL=((22 + 30 * w) * k, (10 + 16 * w) * k, -8 * v * k), wR=((22 + 30 * w) * k, (10 + 16 * w) * k, -8 * v * k), w2=16 * v * k, w3=22 * z * k, root=(0, -.02 * w * k, 0))
    if .55 < t < 1.45: u = (t - .55) / .45 % 1; p["f1L"] = (0, .16 * math.sin(math.pi * u), .16 * math.cos(math.pi * u) * math.sin(math.pi * min(1, (t - .55) / .9)))
    return p


CLIPS = [("idle", 5.0, True, idle), ("run", 2.2, False, enter), ("act", 1.7, False, roar), ("act2", 3.0, False, prowl)]
