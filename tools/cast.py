"""Oyuncu kadrosu: her karakterin kaynagi, eklemleri, durusu, hareketleri ve sahneleri (chartex.py + charrig.py + castsrc.py).
Kullanim: python cast.py <sahne> ...  |  hepsi        ->  sdroot/_macro/scenes/<sahne>.scn (karta kopyalanir)  +  tools/_sc_<sahne>.png (onizleme)
Klip sirasi sabittir: idle, run, act (dokununca, en cok 1.7 sn), act2 (bekleme dongusunde)."""
import sys, math
import numpy as np
import castsrc, zelda
from castsrc import sample, math as _m
from chartex import *
from charrig import *

H_HIP = dict(aL=(50, -28), fL=(66, 162), aR=(50, -28), fR=(66, 162))         # eller belde
REST = dict(aL=(17, 25), fL=(30, 62), aR=(17, 25), fR=(30, 62))


class C:
    """karakter tanimi"""
    def __init__(s, src, J=None, st=None, r=None, target=None, head=1.6, neck=1.7, credit="", extra=(), rules=None, moves=None, cmap=None, free=None, ao=.5, crease=62, eye=(.18, 2.1, .5), qem=False, **mv):
        s.qem = qem
        s.src, s.J, s.st, s.r, s.target, s.head, s.neck, s.credit, s.extra, s.rules, s.moves, s.cmap, s.free, s.ao, s.crease, s.eye, s.mv = src, J, dict(REST, **(st or {})), r, target, head, neck, credit, extra, rules, moves, cmap, free, ao, crease, eye, mv


# ------------------------------------------------------------------ ortak hareketler (poz poz)
def leap(st, h=.95, up="R", flip=0, yaw=0, T=1.7, land=None):
    """comel - firla (yumruk yukari) - havada toplan - ezilerek in - yayla dogrul"""
    o = "L" if up == "R" else "R"; land = land or {}
    crouch = over(st, root=(0, -.26, 0), hips=(20, 0, 0), chest=(16, 0, 0), head=(-22, 0, 0), aL=(52, -72), aR=(52, -72), fL=(70, -60), fR=(70, -60), sq=.90)
    lift = over(st, root=(0, h * .45, 0), air=1, sq=1.12, hips=(-4, 0, 0), chest=(-8, 0, 0), head=(-14, 0, 0), **{"a" + up: (168, 60), "f" + up: (174, 80), "a" + o: (38, -70), "f" + o: (62, 20), "p" + up: (0, .10, -.12, -40, 0), "p" + o: (0, .42, .20, -10, 0)})
    apex = over(lift, root=(0, h, 0), sq=1.02, chest=(-2, 0, 0), **{"p" + up: (0, .22, -.20, -55, 0), "p" + o: (0, .50, .24, 0, 0)})
    fall = over(st, root=(0, h * .30, 0), air=.9, sq=1.06, chest=(6, 0, 0), aL=(112, 25), aR=(112, 25), fL=(120, 35), fR=(120, 35), pL=(.03, .06, .10, 10, 0), pR=(.03, .02, -.02, -8, 0))
    squash = over(st, root=(0, -.28, 0), sq=.86, hips=(18, 0, 0), chest=(14, 0, 0), head=(-12, 0, 0), aL=(74, 15), aR=(74, 15), fL=(70, 40), fR=(70, 40), pL=(.05, 0, .03, 0, 0), pR=(.05, 0, 0, 0, 0))
    end = over(st, **land); up2_ = over(end, root=(0, .05, 0), sq=1.04)
    def f(t):
        p = seq(t, [(0, st), (.20, crouch, "out"), (.32, lift, "in"), (.60, apex, "out"), (.90, fall, "in"), (1.00, squash, "out"), (1.18, up2_, "io"), (1.36, end, "io"), (T, st, "io")]); k = EASE["io"](clamp((t - .30) / .60))
        if flip: p["flip"] = flip * k
        if yaw: p["yaw"] = yaw * k
        return p
    return f


def waving(mv, hand="R", T=2.4, el=(118, 22)):
    def f(t):
        k = win(t, 0, T, .32); p = mv.idle(t); w = osc(t, 2.4); q = over(p, **{"a" + hand: (el[0] + 4 * w, el[1]), "f" + hand: (166 + 0 * w, 0 if w > 0 else 0)})
        d = 24 * w; q["f" + hand] = (abs(180 - 14 - d) if d > -14 else 180 - abs(-14 - d) , 10); q["h" + hand] = (0, 0, -12 * osc(t, 2.4, -.1)); q = add(q, head=(-4, -6, 7 * osc(t, 1.2)), chest=(0, 0, -4), root=(0, .015 * abs(w), 0)); return mix(p, q, k)
    return f


def hipsway(mv, T=2.6, f0=1.25, arms=None):                             # neseli dans
    def f(t):
        k = win(t, 0, T, .3); w, w2 = osc(t, f0), osc(t, f0 * 2, .1); st = mv.st
        q = add(st, root=(.10 * w, -.06 + .05 * w2, 0), hips=(0, 10 * w, 9 * w), chest=(0, -14 * w, -13 * w), head=(0, 8 * w, 9 * w))
        q["pL"] = (0, .16 * max(0, w), 0, 16 * max(0, w), 8); q["pR"] = (0, .16 * max(0, -w), 0, 16 * max(0, -w), 8)
        q["aL"], q["aR"] = (72 + 38 * w, 45), (72 - 38 * w, 45); q["fL"], q["fR"] = (128 + 24 * w, 85), (128 - 24 * w, 85)
        if arms: q.update(arms(t, w))
        return mix(st, q, k)
    return f


def std(mv, act, act2, La=1.7, L2=2.4, idle=None, run=None, Li=4.0, rf=2.0):
    return [("idle", Li, True, idle or (lambda t: mv.idle(t, Li))), ("run", 1.0, True, run or (lambda t: mv.run(t, rf))), ("act", La, False, act), ("act2", L2, False, act2)]


# ------------------------------------------------------------------ kisiye ozel
def m_m64(mv):
    st = mv.st; yahoo = dict(aL=(128, 15), aR=(128, 15), fL=(140, 10), fR=(140, 10), chest=(-10, 0, 0), head=(-16, 0, 0), pL=(.10, 0, 0, 0, 14), pR=(.10, 0, 0, 0, 14))
    return std(mv, leap(st, 1.05, flip=360, land=yahoo), waving(mv), run=lambda t: mv.run(t, 2.0, stride=.62, lift=.48, lean=12, bob=.12))


def m_nsmb(mv):
    st = mv.st; peace = dict(aR=(104, 58), fR=(150, 70), aL=(44, -25), fL=(66, 158), head=(-6, 0, 9), hips=(0, -10, -4), chest=(0, 6, 5))
    def pose(t):                                                        # donup zafer isareti
        a = over(st, root=(0, -.16, 0), yaw=-30, hips=(10, 0, 0), aL=(50, 60), aR=(50, 60), sq=.94); b = over(st, root=(0, .16, 0), yaw=200, air=.8, sq=1.06, aL=(80, 10), aR=(80, 10)); c = over(st, yaw=360, root=(0, -.08, 0), sq=.93, **peace); d = over(st, yaw=360, **peace)
        return seq(t, [(0, st), (.22, a, "out"), (.50, b, "in"), (.78, c, "out"), (.98, over(d, sq=1.03), "io"), (1.15, d, "io"), (2.1, add(d, head=(2, 0, 3)), "io"), (2.5, over(st, yaw=360), "io")])
    return std(mv, leap(st, .92), pose, L2=2.5)


def m_mario(mv):
    st = mv.st; return std(mv, leap(st, .80, land=dict(aR=(118, 40), fR=(168, 60), aL=(48, -25), fL=(66, 158))), waving(mv, T=2.2), L2=2.2)


def m_luigi(mv):
    st = mv.st
    def flutter(t):                                                     # havada cirpinarak suzulur
        p = leap(st, 1.05, up="L")(t); k = win(t, .34, .98, .1); w = osc(t, 7)
        return add(p, pL=(0, .16 * w * k, .26 * w * k, 0, 0), pR=(0, -.16 * w * k, -.26 * w * k, 0, 0), aR=(24 * w * k, 0), aL=(-14 * abs(w) * k, 0))
    def shy(t):                                                         # ensesini kasir, utanir
        k = win(t, 0, 2.4, .35); p = mv.idle(t); w = osc(t, 3.2); q = over(p, aR=(146, -18), fR=(120 + 5 * w, 160), aL=(24, 30), fL=(46, 100), head=(12, 14, -11 + 1.5 * w), chest=(6, 0, 5), shrR=(0, .05, 0)); return mix(p, q, k)
    return std(mv, flutter, shy)


def m_baby(kind):
    def f(mv):
        st = mv.st
        def hop(t):                                                     # iki kisa, sevincli ziplama
            u = (t / .62); i = min(int(u), 1); k = u - i if u < 2 else 1; e = win(t, 0, 1.45, .12); h = math.sin(math.pi * clamp((k - .18) / .64)); c = 1 - h
            p = over(st, root=(0, .62 * h - .14 * (1 if h < .05 and u < 2 else 0), 0), air=1 if h > .02 else 0, sq=1 + .10 * (h > .02) * (1 - abs(2 * k - 1)) - .12 * (h < .05) * (u < 2), aL=(150, 20), aR=(150, 20), fL=(162 + 10 * osc(t, 5), 10), fR=(162 - 10 * osc(t, 5), 10), head=(-14, 0, 8 * (1 if i else -1)), pL=(.04, .10 * h, .05, -20 * h, 0), pR=(.04, .10 * h, -.05, -20 * h, 0)); return mix(st, p, e)
        def dizzy(t):                                                   # doner, basi doner, silkinir
            a = seq(t, [(0, st), (.2, over(st, yaw=-40, root=(0, -.08, 0)), "out"), (1.0, over(st, yaw=720, aL=(84, 0), aR=(84, 0), fL=(86, 0), fR=(86, 0)), "io"), (1.25, over(st, yaw=720, aL=(50, 10), aR=(50, 10)), "out"), (2.4, over(st, yaw=720), "io")]); k = win(t, 1.0, 2.1, .2)
            return add(a, root=(.10 * osc(t, 1.4) * k, 0, 0), hips=(6 * osc(t, 1.4, .25) * k, 0, 12 * osc(t, 1.4) * k), head=(10 * osc(t, 1.4, .1) * k, 0, 18 * osc(t, 1.4, -.12) * k))
        return std(mv, hop, dizzy if kind == "bmario" else hipsway(mv, 2.4, 1.6), run=lambda t: mv.run(t, 3.0, stride=.36, lift=.26, lean=16, bob=.08), Li=3.0)
    return f


def m_dk(mv):
    st = mv.st; roar = over(st, root=(0, -.02, 0), chest=(-20, 0, 0), head=(-26, 0, 0), aL=(112, 5), aR=(112, 5), fL=(150, 20), fR=(150, 20), sq=1.05)
    def pound(t):                                                       # egil, dogrul, gogsune dort hizli yumruk, bagir
        base = seq(t, [(0, st), (.20, over(st, root=(0, -.24, .04), chest=(30, 0, 0), head=(-20, 0, 0), aL=(40, 60), aR=(40, 60), sq=.93), "out"), (.38, over(st, chest=(-10, 0, 0), head=(-14, 0, 0), sq=1.03), "out"), (1.12, over(st, chest=(-14, 0, 0), head=(-18, 0, 0)), "lin"), (1.26, roar, "back"), (1.50, roar, "lin"), (1.7, st, "io")])
        k = win(t, .30, 1.20, .1); w = osc(t, 4.6); L, R = max(0, w), max(0, -w); hit = lambda q: ((64 - 6 * q, 62 - 10 * q), (128 - 26 * q, 128 + 30 * q)); (a, fa), (b, fb) = hit(L), hit(R)
        q = over(base, aL=a, fL=fa, aR=b, fR=fb, hips=(0, 6 * w, 3 * w), root=(0, -.05 + .03 * abs(w), 0)); q["chest"] = (base["chest"][0] if "chest" in base else 0, -9 * w, 0); return mix(base, q, k)
    def clap(t):                                                        # yere iki kez vurup ziplar
        k = win(t, 0, 2.4, .3); u = (t * 1.25) % 1; d = EASE["in"](clamp((u - .30) / .25)) * (1 - EASE["io"](clamp((u - .62) / .38))); q = over(st, root=(0, -.30 * d + .06 * (1 - d), 0), hips=(14 * d, 0, 0), chest=(34 * d - 10, 0, 0), head=(-26 * d - 6, 0, 0), aL=(148 - 112 * d, 60), aR=(148 - 112 * d, 60), fL=(160 - 128 * d, 60), fR=(160 - 128 * d, 60), sq=1.05 - .12 * d); return mix(st, q, k)
    def drun(t):                                                        # agir, kollari sallayarak
        return mv.run(t, 1.7, stride=.50, lift=.30, lean=24, bob=.10, yaw=14, spread=34)
    return std(mv, pound, clap, run=drun, idle=lambda t: add(mv.idle(t), chest=(4, 0, 0)))


def m_wario(mv):
    st = mv.st
    def laugh(t):                                                       # gobegini tutup kahkaha
        k = win(t, 0, 1.7, .22); s = osc(t, 5.2); q = over(st, root=(0, -.05 + .035 * abs(s), 0), hips=(-4, 0, 0), chest=(-16 + 4 * s, 0, 3 * osc(t, 1.3)), head=(-20 + 5 * osc(t, 5.2, -.12), 0, 5 * osc(t, 1.3)), aL=(44, 48), aR=(44, 48), fL=(84 + 3 * s, 140), fR=(84 + 3 * s, 140), sq=1 + .035 * s, shrL=(0, .03 * abs(s), 0), shrR=(0, .03 * abs(s), 0)); return mix(st, q, k)
    def flex(t):                                                        # kas gosterisi: once sag, sonra sol
        F = lambda sd: over(st, root=(-.05 * sd, -.05, 0), hips=(0, 16 * sd, -5 * sd), chest=(-6, 10 * sd, 6 * sd), head=(-4, 26 * sd, 6 * sd), aL=(94, 12) if sd > 0 else (56, -20), fL=(168, 150) if sd > 0 else (70, 160), aR=(94, 12) if sd < 0 else (56, -20), fR=(168, 150) if sd < 0 else (70, 160))
        p = seq(t, [(0, st), (.22, over(st, root=(0, -.16, 0), sq=.93, aL=(40, 50), aR=(40, 50)), "out"), (.45, over(F(-1), sq=1.05), "back"), (1.10, F(-1), "io"), (1.30, over(st, root=(0, -.14, 0), sq=.94), "io"), (1.55, over(F(1), sq=1.05), "back"), (2.2, F(1), "io"), (2.6, st, "io")]); return add(p, aL=(1.5 * osc(t, 6), 0), aR=(1.5 * osc(t, 6), 0))
    return std(mv, laugh, flex, L2=2.6, run=lambda t: mv.run(t, 2.0, stride=.40, lift=.24, lean=6, bob=.12, yaw=16, width=.02, spread=48), idle=lambda t: add(mv.idle(t, 3.2), root=(.02 * osc(t, 1 / 3.2), 0, 0)), Li=3.2)


def m_sonic(mv):
    st = mv.st
    def idle(t):                                                        # eli belinde, sabirsiz ayak vurur
        k = max(0, osc(t, 2.0)); return add(mv.idle(t), pR=(0, 0, 0, 24 * k, 0), head=(0, 0, 1.5 * osc(t, 2)))
    ball = over(st, hips=(34, 0, 0), chest=(46, 0, 0), head=(52, 0, 0), hs=0, air=1, aL=(62, 80), aR=(62, 80), fL=(74, 118), fR=(74, 118), pL=(-.04, .80, .34, -30, 0), pR=(-.04, .80, .34, -30, 0), sq=.92)
    wag = over(st, aR=(92, 46), fR=(158, 60), head=(-3, -8, -8), hips=(0, -8, -3), chest=(0, 4, 4))
    def spin(t):                                                        # top olur, havada uc tur, inip parmak sallar
        p = seq(t, [(0, st), (.16, over(st, root=(0, -.28, 0), hips=(24, 0, 0), chest=(26, 0, 0), aL=(60, -70), aR=(60, -70), sq=.9), "out"), (.28, add(ball, root=(0, .35, 0)), "in"), (.55, add(ball, root=(0, .80, 0)), "out"), (.84, add(ball, root=(0, .15, 0)), "in"),
                    (.95, over(st, root=(0, -.30, 0), sq=.86, pL=(.10, 0, .16, 0, 10), pR=(.10, 0, -.16, 0, 10), aL=(80, 0), aR=(80, 0)), "out"), (1.18, over(wag, sq=1.05), "back"), (1.52, wag, "lin"), (1.7, st, "io")])
        u = clamp((t - .20) / .66); p["flip"] = 1080 * u if u < 1 else 0; k = win(t, 1.12, 1.6, .1); return add(p, fR=(0, 0), hR=(0, 0, 22 * osc(t, 4.5) * k))
    def tsk(t): k = win(t, 0, 2.4, .25); q = add(wag, hR=(0, 0, 26 * osc(t, 3)), fR=(5 * osc(t, 3), 0), head=(0, 5 * osc(t, 3, -.1), 0), pL=(0, 0, 0, 22 * max(0, osc(t, 2)), 0)); return mix(idle(t), q, k)
    return std(mv, spin, tsk, idle=idle, run=lambda t: mv.run(t, 3.0, stride=.80, lift=.50, lean=30, bob=.05, arms="back", yaw=6))


def m_zombie(mv):
    st = mv.st; reach = dict(aL=(74, 72), fL=(84, 88), aR=(64, 66), fR=(74, 80))
    def idle(t): w = osc(t, .25); return add(over(mv.idle(t), **st), root=(.05 * w, -.04, 0), hips=(4, 4 * w, 5 * w), chest=(10 + 2 * osc(t, .5), 0, -4 * w), head=(6 + 3 * osc(t, .5, .2), 10 * osc(t, .25, .3), 14 + 6 * osc(t, .5)), aL=(5 * osc(t, .5), 0), aR=(5 * osc(t, .5, .4), 0), fL=(9 * osc(t, .5, -.1), 0), fR=(9 * osc(t, .5, .3), 0))
    def walk(t):                                                        # sol ayak basar, sag ayak surunur; govde devrilecek gibi
        ph = t % 1; w = math.sin(tau * ph); s1 = clamp(ph / .45); s2 = clamp((ph - .5) / .45); a = EASE["io"](s1); b = EASE["io"](s2); zL = -.28 + .56 * a if ph < .5 else .28 - .56 * (ph - .5) / .5; zR = .24 - .48 * ph / .5 if ph < .5 else -.24 + .48 * b
        return over(st, root=(-.06 * w, -.07 + .03 * abs(w), 0), hips=(6, 9 * w, 7 * w), chest=(16, -6 * w, -9 * w), head=(-2, 0, 13 + 11 * math.sin(tau * ph - .7)), pL=(0, .16 * math.sin(math.pi * s1) * (ph < .5), zL, -20 * math.sin(math.pi * s1), 0), pR=(.03, 0, zR, -26 * math.sin(math.pi * s2) if ph > .5 else 0, 18), aL=(76 + 7 * w, 74), fL=(84 + 12 * math.sin(tau * ph - .6), 90), aR=(66 - 7 * w, 66), fR=(76 + 12 * math.sin(tau * ph - 1.2), 82))
    def groan(t):                                                       # geri yaslanir, one atilip isirir
        k = lambda **a: over(st, **a); return add(seq(t, [(0, st), (.40, k(root=(0, -.02, -.08), hips=(-8, 0, 0), chest=(-16, 0, 0), head=(-24, 0, -10), aL=(100, 60), fL=(130, 70), aR=(92, 55), fR=(126, 70)), "out"), (.66, k(root=(0, -.16, .16), hips=(16, 0, 0), chest=(26, 0, 0), head=(-14, 0, 8), aL=(84, 84), fL=(82, 92), aR=(80, 82), fR=(80, 92), pL=(0, 0, .30, 0, 0)), "in"), (.80, k(root=(0, -.14, .14), hips=(16, 0, 0), chest=(24, 0, 0), head=(14, 0, 8), aL=(80, 84), aR=(76, 82), pL=(0, 0, .30, 0, 0)), "out"), (1.05, k(root=(0, -.12, .12), hips=(14, 0, 0), chest=(20, 0, 0), head=(-12, 0, 8), pL=(0, 0, .30, 0, 0)), "io"), (1.20, k(root=(0, -.12, .12), hips=(14, 0, 0), chest=(22, 0, 0), head=(12, 0, 8), pL=(0, 0, .30, 0, 0)), "out"), (1.7, st, "io")]), hL=(8 * osc(t, 3), 0, 0), hR=(8 * osc(t, 3, .4), 0, 0))
    def headfall(t):                                                    # basi yana duser, duzeltir
        p = idle(t); q = seq(t, [(0, dict(head=(0, 0, 0))), (.25, dict(head=(10, 0, 44)), "in"), (.45, dict(head=(8, 0, 34)), "out"), (1.3, dict(head=(8, 0, 38)), "io"), (1.5, dict(head=(-14, 0, -16)), "out"), (1.8, dict(head=(0, 0, 0)), "back"), (2.2, dict(head=(0, 0, 0)))]); return add(p, **q)
    return std(mv, groan, headfall, L2=2.2, idle=idle, run=walk)


def m_woody(mv):
    st = mv.st
    def tip(t):                                                         # sapkasini tutar, selam verir
        G = over(st, aR=(122, 52), fR=(148, 152)); return seq(t, [(0, st), (.26, over(G, head=(-6, -6, -4)), "io"), (.34, G, "lin"), (.62, over(G, aR=(108, 62), fR=(134, 138), chest=(16, -6, 0), hips=(8, 0, 0), head=(20, -10, -10), root=(0, -.06, 0), aL=(34, -40), fL=(60, -20)), "io"), (1.0, over(G, aR=(108, 62), fR=(134, 138), chest=(14, -6, 0), hips=(8, 0, 0), head=(16, -10, -10), root=(0, -.05, 0), aL=(34, -40), fL=(60, -20)), "lin"), (1.32, over(G, head=(-10, 0, 0), sq=1.02), "back"), (1.7, st, "io")])
    def lasso(t):                                                       # kement cevirir
        k = win(t, 0, 2.6, .35); a = tau * 2.2 * t; e = 26; x, z = math.cos(a) * e, math.sin(a) * e; q = over(st, root=(.04 * math.cos(a), -.08, .03 * math.sin(a)), hips=(0, -8, 4), chest=(-4, 6, -6), head=(-12, -6, 6), aR=(150, 30), fR=(math.hypot(x, z) and 180 - e, math.degrees(a) % 360 - 180), aL=(52, -28), fL=(68, 160), pL=(.12, 0, .05, 0, 14), pR=(.10, 0, -.05, 0, 14)); q["fR"] = (152, 60 + 40 * math.sin(a)); q["aR"] = (148 + 10 * math.cos(a), 40 + 30 * math.sin(a)); return mix(mv.idle(t), q, k)
    def loose(t): return add(mv.run(t, 2.0, stride=.62, lift=.52, lean=8, bob=.13, yaw=14), aL=(14, 0), aR=(14, 0), hL=(26 * osc(t, 2), 0, 0), hR=(-26 * osc(t, 2), 0, 0), head=(0, 0, 5 * osc(t, 2)))      # bez bebek gibi savruk
    return std(mv, tip, lasso, L2=2.6, run=loose)


def m_jake(mv):
    st = mv.st
    def stretch(t):                                                     # kollar lastik gibi uzar, geri seker
        s = seq(t, [(0, dict(k=0.)), (.25, dict(k=-.12), "out"), (.55, dict(k=1.), "back"), (1.05, dict(k=.92), "io"), (1.22, dict(k=-.10), "in"), (1.45, dict(k=0.), "el"), (1.7, dict(k=0.))])["k"]; w = osc(t, 2.4)
        return over(st, stL=1 + 1.1 * s, stR=1 + 1.1 * s, aL=(18 + 70 * max(s, 0) + 8 * w * s, 10), aR=(18 + 70 * max(s, 0) - 8 * w * s, 10), fL=(30 + 66 * max(s, 0) - 16 * w * s, 10), fR=(30 + 66 * max(s, 0) + 16 * w * s, 10), sq=1 - .10 * s, root=(0, -.02, 0), head=(-6 * s, 0, 0))
    def dance(t): return add(hipsway(mv, 2.6, 1.5)(t), sq=.06 * osc(t, 3.0) * win(t, 0, 2.6, .3))
    def drop(t): return stretch(t)
    return std(mv, stretch, dance, L2=2.6, run=lambda t: add(mv.run(t, 2.0, stride=.45, lift=.35, lean=6, bob=.14, yaw=12), aL=(20, 0), aR=(20, 0)), idle=lambda t: add(mv.idle(t), sq=.018 * osc(t, .5, .1)))


def m_mama(mv):
    st = mv.st; thumb = over(st, aR=(76, 72), fR=(96, 82), aL=(48, -26), fL=(68, 158), head=(-2, -6, -13), hips=(0, -10, -4), chest=(-3, -6, 4), pL=(0, 0, 0, 0, 10), pR=(0, 0, .05, 0, 6))
    def good(t):                                                        # ziplayip "harika!" der
        return seq(t, [(0, st), (.18, over(st, root=(0, -.16, 0), sq=.92, chest=(10, 0, 0), aL=(46, 40), aR=(46, 40)), "out"), (.40, over(thumb, root=(0, .34, 0), air=1, sq=1.06, pL=(0, .20, -.14, -40, 0), pR=(0, .20, -.10, -40, 0)), "out"), (.60, over(thumb, root=(0, -.10, 0), sq=.92), "in"), (.78, over(thumb, sq=1.04), "out"), (.95, thumb, "io"), (1.40, add(thumb, head=(4, 0, 2)), "io"), (1.7, st, "io")])
    def stir(t):                                                        # tencere karistirir
        k = win(t, 0, 2.6, .3); a = tau * 1.6 * t; q = over(st, aL=(46, 62), fL=(84, 118), aR=(58 + 8 * math.cos(a), 70 + 14 * math.sin(a)), fR=(74 + 8 * math.sin(a), 96 + 16 * math.cos(a)), chest=(8, 7 * math.sin(a), 3 * math.cos(a)), hips=(0, -5 * math.sin(a), 3 * math.sin(a)), head=(10, 0, 9 * osc(t, .8)), root=(.03 * math.sin(a), -.02, 0)); return mix(st, q, k)
    return std(mv, good, stir, L2=2.6, run=lambda t: mv.run(t, 2.4, stride=.40, lift=.30, lean=8, bob=.10))


# ------------------------------------------------------------------ serbest iskelet (kart, kopek, Kirby, yildiz)
class Free(Rig):
    """B: [(kemik, ust, eklem)]; poz: kemik -> (rx,ry,rz), kemik_t -> kayma; root, yaw, flip, roll, sq ortak"""
    def __init__(s, B, extra=()):
        s.par = {b: p for b, p, _ in B}; s.at = {b: np.array(a, float) for b, _, a in B}; s.jig = {}; s.extra = list(extra)
        for nm, pa, at, tip, k, rad in s.extra: s.par[nm] = pa; s.at[nm] = np.array(at, float); s.jig[nm] = (np.array(tip, float) - at, k, rad)
        s.bones = list(s.par)
    def fk(s, p):
        R, X = {}, {}; g = p.get
        for b in s.bones:
            pa = s.par[b]; e = eul(g(b, (0, 0, 0))); t = np.array(g(b + "_t", (0, 0, 0)), float)
            if pa is None: R[b] = ry(g("yaw", 0)) @ rx(g("flip", 0)) @ rz(g("roll", 0)) @ e; X[b] = s.at[b] + np.array(g("root", (0, 0, 0)), float) + t
            else: R[b] = R[pa] @ e; X[b] = X[pa] + R[pa] @ (s.at[b] - s.at[pa] + t)
        X["hips"] = X[s.bones[0]]; return R, X


def f_kart(m):
    W = {}; sel = m.M == m.mat("kart_tire"); v = np.unique(m.F[sel]); P = m.V[v]; mz = (P[:, 2].min() + P[:, 2].max()) / 2
    for nm, q in (("wLF", (P[:, 0] > 0) & (P[:, 2] > mz)), ("wRF", (P[:, 0] < 0) & (P[:, 2] > mz)), ("wLB", (P[:, 0] > 0) & (P[:, 2] < mz)), ("wRB", (P[:, 0] < 0) & (P[:, 2] < mz))): W[nm] = (P[q].min(0) + P[q].max(0)) / 2; W[nm + "v"] = set(v[q])
    face = set(np.unique(m.F[m.M == m.mat("E_face")])); mainv = m.F[m.M == m.mat("E_main")]; ny = m.V[list(face)][:, 1].min(); head = face | {i for i in np.unique(mainv) if m.V[i, 1] > ny + .12}
    rig = Free([("hips", None, (0, .5, 0)), ("head", "hips", (0, ny, m.V[list(face)][:, 2].mean() - .25))] + [(k, "hips", W[k]) for k in ("wLF", "wRF", "wLB", "wRB")])
    lab = np.zeros(len(m.V), int)
    for i in range(len(m.V)):
        b = "head" if i in head else "hips"
        for k in ("wLF", "wRF", "wLB", "wRB"):
            if i in W[k + "v"]: b = k
        lab[i] = rig.bones.index(b)
    def wh(p, a, steer=0):
        for k in ("wLF", "wRF", "wLB", "wRB"): p[k] = (a * 360, steer if k.endswith("F") else 0, 0)
        return p
    idle = lambda t: wh(dict(root=(0, .008 * osc(t, 9) + .006 * osc(t, 2), 0), hips=(.5 * osc(t, 4.5), 0, .9 * osc(t, 1)), head=(2 * osc(t, .5), 14 * osc(t, .25), 3 * osc(t, .5, .2)), hips_t=(0, 0, 0)), 0, 16 * osc(t, .25))
    run = lambda t: wh(dict(root=(0, .025 * abs(osc(t, 3)), 0), hips=(-2.5 + .8 * osc(t, 6), 0, 1.6 * osc(t, 3)), head=(6, 0, 3 * osc(t, 3))), 3 * t)
    def act(t):                                                         # hizlan, zipla, havada tur, sekerek in
        p = seq(t, [(0, dict(root=(0, 0, 0), hips=(0, 0, 0), sq=1.)), (.18, dict(root=(0, -.04, -.10), hips=(7, 0, 0), sq=.90), "out"), (.34, dict(root=(0, .50, 0), hips=(-16, 0, 0), sq=1.08), "in"), (.62, dict(root=(0, .95, 0), hips=(-4, 0, 0), sq=1.), "out"), (.94, dict(root=(0, .06, 0), hips=(9, 0, 0), sq=1.06), "in"), (1.02, dict(root=(0, -.02, 0), hips=(3, 0, 0), sq=.86), "out"), (1.20, dict(root=(0, .12, 0), hips=(-2, 0, 0), sq=1.04), "out"), (1.36, dict(root=(0, 0, 0), hips=(1, 0, 0), sq=.95), "in"), (1.6, dict(root=(0, 0, 0), hips=(0, 0, 0), sq=1.), "io")])
        p["yaw"] = 360 * EASE["io"](clamp((t - .30) / .62)); p["head"] = (-14 * win(t, .3, .95, .12), 0, 0); return wh(p, 2.4 * t, 22 * win(t, .3, 1., .1))
    def rev(t): k = win(t, 0, 2.0, .25); return wh(dict(root=(0, .02 * abs(osc(t, 7)) * k, -.05 * k), hips=(-4 * k + 1.5 * osc(t, 7) * k, 0, 1.5 * osc(t, 5) * k), head=(8 * k, 18 * osc(t, .5) * k, 0)), 3 * t * k, 0)
    return rig, np.eye(len(rig.bones))[lab], [("idle", 4.0, True, idle), ("run", 1.0, True, run), ("act", 1.7, False, act), ("act2", 2.0, False, rev)]


def f_dog(m):
    L = [("hips", None, (0, 1.15, -.35)), ("chest", "hips", (0, 1.15, .15)), ("head", "chest", (0, 1.80, .80))]
    for s, x in (("L", 1), ("R", -1)): L += [("fu" + s, "chest", (.26 * x, 1.0, .50)), ("fl" + s, "fu" + s, (.27 * x, .52, .53)), ("bu" + s, "hips", (.27 * x, 1.0, -.55)), ("bl" + s, "bu" + s, (.29 * x, .55, -.72))]
    rig = Free(L, extra=[("tail", "hips", (0, 1.32, -.82), (0, 1.95, -1.2), None, 0), ("eaL", "head", (.55, 2.62, .88), (.68, 1.75, .9), (15, .30, .5), 0), ("eaR", "head", (-.55, 2.62, .88), (-.68, 1.75, .9), (15, .30, .5), 0)])
    P = m.V; n = np.zeros(len(P), int); n[np.unique(m.F, return_index=False)] = 0; W = np.zeros((len(P), len(rig.bones))); ix = rig.bones.index; lab = np.zeros(len(P), int); lab[m.F] = m.M[:, None]
    sm = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
    for i, p in enumerate(P):
        nm = m.names[lab[i]]; w = {}
        if nm in ("head", "nose"): w = {"head": 1}
        elif nm in ("earL", "earR"): w = {"ea" + nm[-1]: 1}
        elif nm == "tail": w = {"tail": 1}
        elif nm == "collar": w = {"chest": .5, "head": .5}
        else:
            sd = "L" if p[0] > 0 else "R"; c = sm(p[2], -.35, .20); w = {"chest": c, "hips": 1 - c}
            if p[1] > 1.45 and p[2] > .3: k = sm(p[1], 1.42, 1.78); w = {"chest": 1 - k, "head": k}
            elif p[1] < 1.0 and abs(p[0]) > .06:
                f = p[2] > 0; k = 1 - sm(p[1], .72, 1.0); a, b = ("fu", "fl") if f else ("bu", "bl"); j = 1 - sm(p[1], .42, .62); w = {q: v * (1 - k) for q, v in w.items()}; w[a + sd] = k * (1 - j); w[b + sd] = k * j
        for q, v in w.items(): W[i, ix(q)] += v
    W /= W.sum(1, keepdims=True)
    wag = lambda t, a=34, f=3: {"tail": (8, a * osc(t, f), 0)}
    def idle(t):                                                        # nefes, kuyruk, koklama, merakla basini yatirir
        sn, ti = win(t, 1.6, 2.6, .3), win(t, 2.9, 3.8, .22); p = dict(root=(0, .008 * osc(t, 1), 0), chest=(1.2 * osc(t, 1) + 9 * sn, 0, 0), head=(3 * osc(t, .5) + 34 * sn - 6 * ti + 5 * sn * osc(t, 5), 16 * osc(t, .25) * (1 - sn) * (1 - ti), 24 * ti), hips=(0, 0, 1.5 * osc(t, .5))); p.update(wag(t, 30 + 14 * ti, 3)); return p
    def run(t):                                                         # dortnala
        ph = t * 2.5 % 1; w, c = math.sin(tau * ph), math.cos(tau * ph); q = lambda o: math.sin(tau * (ph + o)); p = dict(root=(0, .14 * max(0, c) - .04, 0), hips=(-11 * w, 0, 0), chest=(20 * w, 0, 0), head=(-12 * w - 6, 0, 0), tail=(-24 + 12 * c, 8 * w, 0))
        for s, o in (("L", 0), ("R", .10)): p["fu" + s] = (52 * q(o + .02), 0, 0); p["fl" + s] = (34 * max(0, q(o - .22)) + 6, 0, 0); p["bu" + s] = (-50 * q(o + .05), 0, 0); p["bl" + s] = (-30 * max(0, -q(o - .2)), 0, 0)
        return p
    def bark(t):                                                        # iki kez havlar, on ayaklari yerden kesilir
        u = t / .55; i = int(u); k = u - i if i < 2 else 1; e = 1 if i < 2 else 0; d = math.sin(math.pi * clamp(k * 1.5)) * e; c = (1 - clamp(k / .25)) * e * (k < .25)
        p = dict(root=(0, .10 * d - .05 * c, .05 * d), hips=(-12 * d + 4 * c, 0, 0), chest=(-8 * d, 0, 0), head=(-20 * d + 12 * c, 0, 0), sq=1 + .03 * d - .05 * c); p.update(wag(t, 46, 5))
        for s in "LR": p["fu" + s] = (-34 * d, 0, 0); p["fl" + s] = (46 * d, 0, 0); p["bu" + s] = (12 * d, 0, 0)
        return p
    def sit(t):                                                         # oturup pati verir
        k = win(t, 0, 2.8, .4); a = win(t, .7, 2.2, .3); s = osc(t, 2.4) * a; p = dict(root=(0, -.42 * k, -.10 * k), hips=(-34 * k, 0, 0), chest=(8 * k, 0, 0), head=(22 * k, 0, 14 * a), tail=(38 * k, 40 * osc(t, 3.5), 0))
        for q in "LR": p["bu" + q] = (-46 * k, 0, 8 * k * (1 if q == "L" else -1)); p["bl" + q] = (78 * k, 0, 0); p["fu" + q] = (26 * k, 0, 0)
        p["fuR"] = (26 * k - (92 + 10 * s) * a, 0, 0); p["flR"] = (52 * a, 0, 0); return p
    return rig, W, [("idle", 4.0, True, idle), ("run", .8, True, run), ("act", 1.7, False, bark), ("act2", 2.8, False, sit)]


def f_kirby(hold):
    def f(m):
        B = [("hips", None, (0, 1.38, 0)), ("head", "hips", (0, 1.38, 0)), ("shL", "hips", (.88, 1.42, .04)), ("shR", "hips", (-.88, 1.42, .04)), ("legL", None, (.52, .42, .05)), ("legR", None, (-.52, .42, .05))]
        rig = Free(B, extra=[("box", "head", (0, 2.40, 0), (0, 3.4, 0), (13, .28, 0), 0)] if hold else ()); lab = np.zeros(len(m.V), int); lab[m.F] = m.M[:, None]; mp = dict(ball="head", armL="shL", armR="shR", footL="legL", footR="legR", box="box", lid="box", lock="box", gold="box"); W = np.eye(len(rig.bones))[[rig.bones.index(mp[m.names[k]]) for k in lab]]
        up = 58 if hold else 0
        def fix(p):                                                     # ayaklar govdeyle (root) birlikte dondurulur
            return p
        def legs(p, L=(0, 0, 0), R=(0, 0, 0), Lt=(0, 0, 0), Rt=(0, 0, 0)): p["legL"], p["legR"], p["legL_t"], p["legR_t"] = L, R, Lt, Rt; return p
        def body(p, y=0, x=0, r=(0, 0, 0)): p["hips_t"] = (x, y, 0); p["hips"] = r; return p
        def idle(t):
            b = osc(t, .5); hop = win(t, 2.55, 3.05, .12); h = math.sin(math.pi * clamp((t - 2.6) / .42)); p = dict(sq=1 + .022 * b - .03 * win(t, 2.4, 2.62, .1) - .04 * win(t, 3.0, 3.2, .1), shL=(0, 0, up + 7 * osc(t, .5, .2) + 40 * hop), shR=(0, 0, -up - 7 * osc(t, .5, .2) - 40 * hop), root=(0, .26 * h, 0)); return legs(body(p, 0, .03 * osc(t, .25), (2 * b, 10 * osc(t, .25), 3.5 * osc(t, .25))), (-14 * h, 0, 0), (-14 * h, 0, 0))
        def run(t):
            ph = t * 2.5; w = osc(ph, 1); p = dict(root=(0, .13 * abs(w), 0), sq=1 + .05 * (abs(w) - .5), shL=(-46 * w * (not hold), 0, up + 16), shR=(46 * w * (not hold), 0, -up - 16)); return legs(body(p, 0, 0, (12, 9 * w, 9 * osc(ph, 1, .05))), (-46 * w, 0, 0), (46 * w, 0, 0), (0, .14 * max(0, w), .30 * w), (0, .14 * max(0, -w), -.30 * w))
        def flip(t):                                                    # comel, havada takla (sandikliyken donus), ezilerek in, yildiz pozu
            p = seq(t, [(0, dict(root=(0, 0, 0), sq=1., arm=0.)), (.20, dict(root=(0, 0, 0), sq=.80, arm=-20.), "out"), (.34, dict(root=(0, .5, 0), sq=1.16, arm=50.), "in"), (.62, dict(root=(0, 1.15, 0), sq=1., arm=60.), "out"), (.92, dict(root=(0, .1, 0), sq=1.1, arm=70.), "in"), (1.02, dict(root=(0, 0, 0), sq=.76, arm=30.), "out"), (1.18, dict(root=(0, .10, 0), sq=1.08, arm=70.), "out"), (1.32, dict(root=(0, 0, 0), sq=.96, arm=62.), "in"), (1.50, dict(root=(0, 0, 0), sq=1., arm=60.), "io"), (1.7, dict(root=(0, 0, 0), sq=1., arm=0.), "io")]); a = p.pop("arm"); k = EASE["io"](clamp((t - .30) / .58)); y = p["root"][1]
            p["shL"] = (0, 0, up + a * (.3 if hold else 1)); p["shR"] = (0, 0, -up - a * (.3 if hold else 1)); p = body(p); an = math.radians(360 * k)
            if hold: p["yaw"] = 360 * k; p = legs(p, (-20 * min(1, y), 0, 0), (-20 * min(1, y), 0, 0)); d = (.52, 0, .05); q = ry(360 * k); [p.__setitem__(b + "_t", tuple(q @ np.array((sx * .52, 0, .05)) - (sx * .52, 0, .05))) for b, sx in (("legL", 1), ("legR", -1))]; return p
            p["flip"] = -360 * k; q = rx(-360 * k); [p.__setitem__(b + "_t", tuple(q @ np.array((sx * .52, .42 - 1.38, .05)) - (sx * .52, .42 - 1.38, .05))) for b, sx in (("legL", 1), ("legR", -1))]; return p
        def dance(t):                                                   # zafer dansi
            k = win(t, 0, 2.8, .25); b = 1.6; w = osc(t, b / 2); j = abs(osc(t, b / 2)); sp = EASE["io"](clamp((t - 1.5) / .55)); p = dict(root=(.16 * w * k, .12 * j * k, 0), sq=1 + .07 * (j - .4) * k, yaw=360 * sp, shL=(0, 0, up + ((52 + 26 * osc(t, b)) if not hold else 6 * w) * k), shR=(0, 0, -up - ((52 + 26 * osc(t, b, .5)) if not hold else -6 * w) * k)); p = body(p, 0, 0, (-4 * k, 0, 13 * w * k)); q = ry(360 * sp)
            for bn, sx in (("legL", 1), ("legR", -1)): p[bn] = (-18 * max(0, w * sx) * k, 0, 0); p[bn + "_t"] = tuple(q @ np.array((sx * .52, 0, .05)) - (sx * .52, 0, .05) + (0, .12 * max(0, w * sx) * k, 0))
            return p
        return rig, W, [("idle", 4.0, True, idle), ("run", .8, True, run), ("act", 1.7, False, flip), ("act2", 2.8, False, dance)]
    return f


def f_star(m):
    rig = Free([("hips", None, (0, 1.5, 0)), ("head", "hips", (0, 1.5, 0))]); W = np.tile([1., 0], (len(m.V), 1))
    return rig, W, [("idle", 4.0, True, lambda t: dict(root=(0, .06 * osc(t, .5), 0), hips=(6 * osc(t, .5, .25), 14 * osc(t, .25), 0))), ("run", 1.0, True, lambda t: dict(hips=(-8 + 4 * osc(t, 2), 0, 10 * osc(t, 1)))), ("act", 1.2, False, lambda t: dict(hips=(360 * EASE["io"](clamp(t / 1.2)), 0, 0))), ("act2", 1.4, False, lambda t: dict(yaw=360 * EASE["io"](clamp(t / 1.4))))]


# ------------------------------------------------------------------ konuma gore boyama (kodla kurulanlar)
def _lerp(a, b, k): return np.array(a, float) * (1 - k[:, None]) + np.array(b, float) * k[:, None]
def paint_dog(Cc, P, nm):
    nm = np.array(nm); X = P * (1, 1, 1); ax = np.abs(P[:, 0]); F1, F2, F3 = (246, 214, 150), (255, 240, 206), (214, 160, 92); o = np.tile(np.array(F1, float), (len(P), 1)); sm = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
    bl = np.maximum(sm(P[:, 1], .62, .25), sm(P[:, 2] - .3 * P[:, 1], .42, .62) * sm(P[:, 1], 1.6, 1.3)); bl = np.maximum(bl, sm(P[:, 1], .95, .78)); b = nm == "body"; o[b] = _lerp(F1, F2, bl)[b]; back = sm(P[:, 1], 1.35, 1.6) * (P[:, 2] < .4); o[b] = _lerp(o[0] * 0, o[0] * 0, back)[b] + o[b] * (1 - .10 * back[b, None])
    h = nm == "head"; mz = np.clip(1.5 - np.sqrt((P[:, 0] / .36) ** 2 + ((P[:, 1] - 2.04) / .28) ** 2 + ((P[:, 2] - 1.5) / .42) ** 2), 0, 1); mz = np.maximum(mz, sm(P[:, 1], 1.95, 1.8)); bz = np.clip(1.4 - np.sqrt((P[:, 0] / .10) ** 2 + ((P[:, 1] - 2.45) / .30) ** 2), 0, 1) * (P[:, 2] > 1.1); o[h] = _lerp(F1, F2, np.maximum(mz, bz * .8))[h]
    e = np.isin(nm, ("earL", "earR")); o[e] = _lerp(F3, (226, 176, 106), sm(P[:, 1], 1.8, 2.6))[e]; o[nm == "tail"] = (246, 216, 156); o[nm == "nose"] = (34, 26, 28); n = (nm == "nose") & (((P[:, 0] + .03) / .05) ** 2 + ((P[:, 1] - 2.245) / .022) ** 2 < 1); o[n] = (150, 140, 150); o[nm == "collar"] = (224, 40, 62)
    fr = h & (P[:, 2] > 1.05); ey = lambda dx, dy, rx_, ry_, cx=.255, cy=2.36: ((ax - cx - dx) / rx_) ** 2 + ((P[:, 1] - cy - dy) / ry_) ** 2 < 1
    o[fr & ey(0, .005, .104, .122)] = (206, 158, 100); o[fr & ey(0, 0, .086, .104)] = (46, 26, 18); o[fr & ey(0, -.045, .056, .04)] = (112, 66, 36); o[fr & (((P[:, 0] - np.sign(P[:, 0]) * .255 + .026) / .030) ** 2 + ((P[:, 1] - 2.402) / .034) ** 2 < 1)] = 255
    o[fr & (((ax - .22) / .09) ** 2 + ((P[:, 1] - 2.565) / .026) ** 2 < 1)] = (222, 178, 112)
    mth = h & (P[:, 2] > 1.42) & (P[:, 1] < 2.14) & ((ax < .012) | (np.abs(P[:, 1] - (1.985 + .55 * (ax - .13) ** 2 * 8 - .0)) < .014) & (ax < .24)); o[mth] = (122, 66, 54); return o
def paint_kirby(Cc, P, nm):
    nm = np.array(nm); o = np.tile(np.array((255, 170, 200), float), (len(P), 1)); q = (P - (0, 1.38, 0)) / (1.12, 1.08, 1.06); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9; la, lo = np.degrees(np.arcsin(np.clip(q[:, 1], -1, 1))), np.degrees(np.arctan2(q[:, 0], q[:, 2])); al = np.abs(lo); b = nm == "ball"; ell = lambda cx, cy, rx_, ry_: ((al - cx) / rx_) ** 2 + ((la - cy) / ry_) ** 2 < 1
    o[b] = _lerp((255, 160, 194), (255, 186, 210), np.clip((la + 30) / 90, 0, 1))[b]; ch = np.clip(1.6 - np.sqrt(((al - 27) / 8.5) ** 2 + ((la - 1) / 4.6) ** 2) * 1.3, 0, 1); o[b] = (o * (1 - ch[:, None]) + np.array((246, 92, 136.)) * ch[:, None])[b]
    f = b & (al < 60); e = f & ell(11.5, 17.5, 6.6, 16.5); o[e] = (22, 18, 44); o[e & ell(11.5, 9.5, 5.4, 8.2)] = (40, 92, 226); o[e & ell(11.5, 6, 4.2, 4.6)] = (112, 178, 255); o[f & ell(11.5, 25, 3.7, 6.2)] = 255
    mo = f & ((lo / 8.6) ** 2 + ((la + 2.6) / 10.5) ** 2 < 1) & (la < -3.4 + .035 * lo ** 2 * .6); o[mo] = (150, 20, 46); o[mo & ((lo / 5.6) ** 2 + ((la + 11.5) / 4.2) ** 2 < 1)] = (252, 116, 134)
    ft = np.isin(nm, ("footL", "footR")); o[ft] = _lerp((206, 20, 52), (244, 52, 84), np.clip(P[:, 1] / .6, 0, 1))[ft]
    bx = nm == "box"; o[bx] = _lerp((30, 104, 200), (62, 150, 236), np.clip((P[:, 1] - 2.42) / .5, 0, 1))[bx]; ld = nm == "lid"; o[ld] = _lerp((66, 160, 240), (150, 220, 255), np.clip((P[:, 1] - 3.05) / .42, 0, 1))[ld]; gd = nm == "gold"; o[gd] = _lerp((226, 150, 30), (255, 222, 96), np.clip((P[:, 1] - 2.42) / 1.05, 0, 1))[gd]
    lk = nm == "lock"; o[lk] = (255, 226, 110); o[lk & ((P[:, 0] / .085) ** 2 + ((P[:, 1] - 3.0) / .11) ** 2 < 1) & (P[:, 2] > .68)] = (232, 34, 48); o[lk & (((P[:, 0] + .03) / .025) ** 2 + ((P[:, 1] - 3.04) / .03) ** 2 < 1) & (P[:, 2] > .68)] = (255, 190, 190); return o
def paint_star(Cc, P, nm):
    q = np.hypot(P[:, 2], P[:, 1] - 1.5); o = _lerp((255, 236, 120), (255, 196, 30), np.clip(q / 1.15, 0, 1)); s = np.abs(P[:, 0]) < .12; o[s] = (240, 150, 24); g = np.exp(-(((P[:, 2] + .25) / .20) ** 2 + ((P[:, 1] - 1.85) / .32) ** 2)); return o * (1 - g[:, None]) + 255 * g[:, None]


S_ = "castsrc."
CAST = {
    "m64": C("m64", dict(hips=(0, 1.02, 0), chest=(0, 1.31, 0), neck=(0, 1.71, 0), shL=(.30, 1.56, 0), elL=(.58, 1.27, -.05), wrL=(.76, 1.05, .0), legL=(.24, .98, 0), knL=(.25, .54, .02), anL=(.25, .22, -.02), toeL=(.26, .08, .30), top=(0, 2.6, 0)),
             r=dict(arm=.13, leg=.18, head=.62, hips=.40, chest=.36, hand=.20), moves=m_m64, credit="Mario 64 Mario - 2903jmds (sketchfab.com/2903jmds), CC BY 4.0", eye=(.13, 2.16, .52)),
    "nsmb": C("nsmb", dict(hips=(0, .80, -.05), chest=(0, 1.15, -.05), neck=(0, 1.66, -.06), shL=(.40, 1.52, -.06), elL=(.78, 1.52, -.06), wrL=(1.08, 1.52, -.04), legL=(.19, .72, -.04), knL=(.20, .45, .0), anL=(.20, .20, -.05), toeL=(.21, .08, .25), top=(0, 2.6, 0)),
              r=dict(arm=.12, leg=.15, head=.62, hips=.36, chest=.34, hand=.20), moves=m_nsmb, credit="Mario Bros DS - EriclikefanMonsterHousePS2GCNDS (sketchfab.com/ericcontreras974), CC BY 4.0", eye=(.14, 2.16, .5)),
    "luigi": C("luigi", dict(hips=(0, .84, .01), chest=(0, 1.18, -.03), neck=(0, 1.70, -.09), shL=(.29, 1.56, -.1), elL=(.56, 1.57, -.12), wrL=(.83, 1.55, -.11), legL=(.19, .84, .01), knL=(.19, .58, .05), anL=(.20, .28, 0), toeL=(.2, .10, .32), top=(0, 2.6, 0)),
               st=dict(aL=(15, 30), aR=(15, 30), fL=(34, 70), fR=(34, 70)), target=480, moves=m_luigi, credit="Luigi DS - EriclikefanMonsterHousePS2GCNDS (sketchfab.com/ericcontreras974), CC BY 4.0", eye=(.12, 2.2, .45)),
    "kart": C("kart", free=f_kart, credit="DS DSi - Nintendogs - Mario Kart Toy Mario - AidenB47455 (sketchfab.com/AidenB47455), CC BY 4.0", eye=(.2, 2.2, .3)),
    "wario": C("wario", dict(hips=(0, .75, -.05), chest=(0, 1.15, -.05), neck=(0, 1.62, 0), shL=(.62, 1.50, -.12), elL=(1.15, 1.50, -.15), wrL=(1.58, 1.50, -.15), legL=(.42, .62, -.05), knL=(.52, .36, .0), anL=(.52, .18, -.08), toeL=(.56, .07, .22), top=(0, 2.6, 0)),
               st=dict(aL=(44, 18), aR=(44, 18), fL=(34, 42), fR=(34, 42), pL=(.02, 0, 0, 0, 12), pR=(.02, 0, 0, 0, 12)), r=dict(arm=.20, leg=.24, hips=.66, chest=.62, head=.7, hand=.26), moves=m_wario, heavy=1.4, sway=1.4, credit="DS DSi - Super Mario 64 DS - Wario - DokigerElRojito (sketchfab.com/dokigerelrojito), CC BY 4.0", eye=(.22, 2.2, .5)),
    "sonic": C("sonic", dict(hips=(0, 1.02, .16), chest=(0, 1.26, .18), neck=(0, 1.60, .20), shL=(.26, 1.48, .21), elL=(.55, 1.30, .21), wrL=(.88, 1.06, .21), legL=(.15, .98, .19), knL=(.16, .66, .22), anL=(.17, .34, .17), toeL=(.17, .10, .55), top=(0, 2.7, 0)),
               st=dict(aL=(46, -30), fL=(58, 158), aR=(24, 35), fR=(42, 70), pL=(.08, 0, .04, 0, 14), pR=(.08, 0, 0, 0, 12), hips=(0, -6, 0)), moves=m_sonic, credit="Sonic (different version) - DayTimeShows (sketchfab.com/DayTimeShows), CC BY 4.0; karakter SEGA", eye=(.18, 2.2, .6)),
    "zombie": C("zombie", dict(hips=(0, 1.38, .05), chest=(0, 1.75, .04), neck=(0, 2.36, .05), shL=(.34, 2.24, .04), elL=(.92, 2.12, .02), wrL=(1.42, 1.98, .04), legL=(.18, 1.30, .05), knL=(.19, .74, .09), anL=(.20, .20, .02), toeL=(.24, .08, .30), top=(0, 2.85, .1)),
                st=dict(aL=(74, 72), fL=(84, 88), aR=(64, 66), fR=(74, 80), chest=(8, 0, 0), hs=.3), r=dict(arm=.14, leg=.15, hips=.42, chest=.36, head=.32, hand=.14, neck=.12), target=820, head=1.7, neck=2.38, moves=m_zombie, credit="PvZ Classic Zombie - MaxArons (sketchfab.com/MaxArons), CC BY 4.0; karakter PopCap Games / EA", eye=(.12, 2.66, .4)),
    "woody": C("woody", dict(hips=(0, 1.44, .04), chest=(0, 1.70, .04), neck=(0, 2.06, .03), shL=(.19, 1.95, .03), elL=(.60, 1.95, .02), wrL=(.96, 1.95, .03), legL=(.09, 1.40, .04), knL=(.10, .78, .07), anL=(.10, .20, .0), toeL=(.12, .06, .28), top=(0, 2.75, .05)),
               r=dict(arm=.08, leg=.10, hips=.20, chest=.20, head=.36, neck=.09, hand=.10), target=950, head=1.9, neck=2.02, moves=m_woody, sway=1.3, credit="Woody (Toy Story 3 The Video Game) - Scorpion4241 (sketchfab.com/Scorpion4241), CC BY 4.0; karakter Disney / Pixar", eye=(.08, 2.45, .25)),
    "jake": C("jake", dict(hips=(0, 1.05, 0), chest=(0, 1.55, 0), neck=(0, 2.0, 0), shL=(.60, 2.08, .04), elL=(1.05, 2.10, .05), wrL=(1.45, 2.10, .05), legL=(.34, 1.02, .06), knL=(.35, .58, .10), anL=(.35, .14, .06), toeL=(.36, .05, .25), top=(0, 2.7, 0)),
              st=dict(aL=(26, 15), aR=(26, 15), fL=(18, 40), fR=(18, 40)), r=dict(arm=.08, leg=.08, hips=.62, chest=.62, head=.62, hand=.09, neck=.62), ao=.85, target={"Material_006": 560, "Material": 110, "Material_001": 60, "Material_002": 100}, moves=m_jake, sway=1.3, breath=1.6, credit="Jake el Perro Toon - Luis Angel (sketchfab.com/laj220704), CC BY 4.0; karakter Cartoon Network", eye=(.25, 2.5, .6), neck=2.1),
    "mama": C("mama", dict(hips=(0, .92, .24), chest=(0, 1.12, .23), neck=(0, 1.44, .22), shL=(.16, 1.34, .24), elL=(.42, 1.34, .24), wrL=(.68, 1.34, .25), legL=(.12, .82, .26), knL=(.13, .50, .29), anL=(.13, .16, .25), toeL=(.14, .05, .42), top=(0, 2.7, .2)),
              r=dict(arm=.08, leg=.09, hips=.26, chest=.22, head=.7, hand=.09, neck=.08), target=930, head=1.5, neck=1.45, moves=m_mama, credit="Cooking Mama (kullanicinin DAE dosyalari); karakter Office Create", eye=(.22, 1.95, .85)),
    "dog": C("dog", free=f_dog, cmap=paint_dog, head=1.5, neck=1.75, credit="Labrador yavrusu: tools/castsrc.py ile kodla kuruldu", eye=(.255, 2.36, 1.4)),
    "kirby": C("kirby", free=f_kirby(False), cmap=paint_kirby, head=1, ao=.32, credit="Kirby: tools/castsrc.py ile kodla kuruldu (karakter Nintendo / HAL Laboratory)", eye=(.23, 1.85, 1.0)),
    "kirbyss": C("kirbyss", free=f_kirby(True), cmap=paint_kirby, head=1, ao=.32, credit="Kirby ve hazine sandigi: tools/castsrc.py ile kodla kuruldu (karakter Nintendo / HAL Laboratory)", eye=(.23, 1.85, 1.0)),
    "star": C("star", free=f_star, cmap=paint_star, head=1, ao=.15, credit="Warp yildizi: tools/castsrc.py ile kodla kuruldu", eye=(0, 1.5, 0)),
}
BJ = dict(hips=(0, .72, 0), chest=(0, .88, 0), neck=(0, 1.10, 0), shL=(.28, 1.04, 0), elL=(.52, .88, -.05), wrL=(.72, .74, -.02), legL=(.24, .68, 0), knL=(.25, .40, .02), anL=(.25, .17, -.02), toeL=(.26, .06, .28), top=(0, 2.6, 0))
for _k in ("bmario", "bluigi"): CAST[_k] = C(_k, BJ, r=dict(arm=.12, leg=.16, head=.9, hips=.32, chest=.28, hand=.16), target=430, head=1.5, neck=1.15, moves=m_baby(_k), credit="Mario 64 Mario - 2903jmds (sketchfab.com/2903jmds), CC BY 4.0; bebege cevrildi", eye=(.2, 1.75, .8))
CAST["mario"] = C("nsmb", CAST["nsmb"].J, r=CAST["nsmb"].r, target=480, moves=m_mario, credit=CAST["nsmb"].credit, eye=CAST["nsmb"].eye)

CAST["link"] = C("zelda", target=760, credit="Toon Link (Phantom Hourglass) - oscar3dmodel (sketchfab.com/oscar3dmodel), CC BY 4.0")
CAST["sword"] = C("zelda", credit="Kilic: tools/link_anim.py ile kodla kuruldu")
CAST["engineer"] = C("zelda", target=640, credit="Link (Engineer), Spirit Tracks (Nintendo; DS modeli, models-resource)")
CAST["train"] = C("zelda", target=900, credit="Spirit train From Zelda Spirit tracks - totidoki (sketchfab.com/totidoki), Sketchfab Standard lisansi")

import ayaz as _ay
castsrc.ALL["ayaz"] = _ay.ayaz
CAST["ayaz"] = C("ayaz", free=_ay.rig, cmap=_ay.paint, head=1.6, ao=.5, credit="Ayaz: bu proje icin ozgun tasarim (tools/ayaz.py)", eye=(.2, 2.29, 1.5))

# Black Kyurem: kullanicinin verdigi GLB; ag, doku ve animasyonlar dosyanin kendisinden (glbclip.py)
import glbclip as _gc
KY_KEEP = dict(hips="waist", chest="spine_02", neck="neck_01", neck2="neck_03", head="head_5", jaw="jaw_0", armL="left_arm_01", foreL="left_arm_02", armR="right_arm_01", foreR="right_arm_02", wingL="left_wing_01", wingR="right_wing_01",
               legL="left_leg_01", shinL="left_leg_02", footL="left_foot_97", legR="right_leg_01", shinR="right_leg_02", footR="right_foot_104", tail="tail_01", tail2="tail_03")
KY_N = np.diag((.75, .75, .75, 1.))
def _ky_src():
    g = _gc.Glb(castsrc._find("black_kyurem.glb")); m = g.mesh(skip=(6, 7, 8, 9, 10, 11, 14, 15, 16)); m.V = m.V * .75
    q = m.F[m.M == m.mat("body_a_01")]; T = m.V[q]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); vn = np.zeros_like(m.V); [np.add.at(vn, q[:, k], fn) for k in range(3)]; m.V += .012 * vn / (np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12)      # kuyrugun siyah katmani en ustte
    m.weld(); m.glb = g; return m, None      # simsek ve savas borulari alinmaz
def _ky_rig(m):
    r = _gc.Bones(m.glb, KY_KEEP, KY_N, still=("00100_run01",)); return r, r.weights(m.W), [("idle", 3.0, True, ("00000_defaultwait01", 0, 3.0)), ("run", 1.1, True, ("00100_run01", 0, 1.1)), ("act", 1.7, False, ("00300_roar01", .2, 2.65)), ("act2", 2.15, False, ("00400_attack01", 0, 2.15))]
def _ky_col(Cc, P, nm):                                                # siyah kuyruk katmani: sadelesen yuzeyde de duzgun sinirli
    import trimesh
    if not hasattr(_ky_col, "t"): m, _ = _ky_src(); _ky_col.t = trimesh.Trimesh(m.V, m.F[m.M == m.mat("body_a_01")], process=False)
    q = np.nonzero(P[:, 2] < -.9)[0]; d = trimesh.proximity.closest_point(_ky_col.t, P[q])[1]; o = Cc.copy(); o[q[d < .035]] = (16, 16, 20); return o
castsrc.ALL["kyurem"] = _ky_src
CAST["kyurem"] = C("kyurem", free=_ky_rig, cmap=_ky_col, target={("body_a_00", "body_a_01", "body_a_02", "l_eye", "r_eye"): 860, "body_b_00": 420, "body_b_01": 560}, head=1.5, ao=.35, crease=50, credit="Black Kyurem - Mariokart07 (sketchfab.com/Mariokart07), CC BY 4.0; karakter Nintendo / Game Freak", eye=(.09, 1.81, 1.18))

# Giratina: kullanicinin verdigi GLB; dosyanin kendi iskeleti, hareketler golge.py
import golge as _gol
def _gi_src():
    g = _gc.Glb(castsrc._find("giratina.glb")); m = g.mesh(); k = 3 / np.ptp(m.V[:, 1]); lo = m.V[:, 1].min(); m.gN = np.diag((k, k, k, 1.)); m.gN[:3, 3] = (0, -lo * k, 30 * k); m.V = (m.V - (0, lo, -30)) * k; m.weld(); m.glb = g
    m.mid = (m.V, m.F, ((m.V[:, 1] > 2.22) & (m.V[:, 2] > .55)).astype(float)); return m, None
def _gi_rig(m): r = _gol.Golge(m.glb, _gol.KEEP, m.gN); return r, r.weights(m.W), _gol.CLIPS
castsrc.ALL["giratina"] = _gi_src
CAST["giratina"] = C("giratina", free=_gi_rig, target=1800, qem=True, head=1.8, ao=.4, crease=55, credit="Giratina - nguyenlouis32 (sketchfab.com/nguyenlouis32), CC BY 4.0; karakter Nintendo / Game Freak", eye=(.09, 2.42, 1.42))

# Donkey Kong: kullanicinin verdigi cok yogun GLB (2 milyon ucgen, iskeletsiz): kopuk tuyler atilir, kendi pozunda durur
import goril as _go
def _dk_ape(): return _go.Ape(_go.J, extra=[("tie", "chest", (0, 1.26, .42), (0, .3, .42), None, .1)])
def _dk_src():
    m, v, f = _gc.dense(castsrc._find("donkey_kong.glb"), lambda q: np.c_[q[:, 0], q[:, 2], -q[:, 1]], carve=_dk_ape().carve)
    h = lambda V: ((V[:, 1] > 1.7) & (np.abs(V[:, 0]) < .62) & (V[:, 2] > .15)).astype(float); m.mid = (v, f, .45 * h(v) + .12 * ((np.abs(v[:, 0]) < .36) & (v[:, 1] < 1.3) & (v[:, 2] > .3) & (v[:, 2] < .56))); m.W = np.c_[1 - h(m.V), h(m.V)]; _dk_col.eye = m.eye; return m, None
def _dk_rig(m): r = _dk_ape(); return r, r.weights, _go.CLIPS
def _dk_col(Cc, P, nm):                                                # gozler: dosyanin kendi dokusu tam ayrintidan; goz cukuru kara delik gibi durmasin
    from scipy.spatial import cKDTree
    p, e = _dk_col.eye; e = e.copy(); w = np.minimum(((p[:, 0] + .094) / .098) ** 2, ((p[:, 0] - .096) / .098) ** 2) + ((p[:, 1] - 2.244) / .118) ** 2; k = np.clip(1 - e.max(1) / 90, 0, 1)[:, None] * (w > .9)[:, None]; e = e * (1 - k) + np.array((92, 48, 24)) * k
    # burun, yukaridan bakinca gozun altini kapatir: goz dokusu bir tik yukari alinir
    up = .042; q = w < 1.12; keep = ~q & (np.minimum(((p[:, 0] + .094) / .098) ** 2, ((p[:, 0] - .096) / .098) ** 2) + ((p[:, 1] - 2.244 - up) / .118) ** 2 > 1.12); p = np.r_[p[keep], p[q] + (0, up, 0)]; e = np.r_[e[keep], e[q]]
    o = Cc.copy(); q = np.nonzero((P[:, 2] > .75) & (np.abs(P[:, 0]) < .40) & (P[:, 1] > 2.02) & (P[:, 1] < 2.50))[0]; g = (1, 1, .35); d, i = cKDTree(p * g).query(P[q] * g, k=10); ok = d[:, 0] < .06; o[q[ok]] = e[i[ok]].mean(1); return o
castsrc.ALL["dk"] = _dk_src
CAST["dk"] = C("dk", free=_dk_rig, cmap=_dk_col, target=1750, qem=True, head=2.1, ao=.35, crease=70, credit="Donkey Kong - Maneo (sketchfab.com/Majroeo), CC BY 4.0; karakter Nintendo", eye=(.14, 2.5, .8))

# sahne: dokular (en cok iki tane, 256x128) ve icindeki karakterler (ad, x, y, en, boy)
SCENES = {k: [[(k, 0, 0, 256, 128)]] for k in ("m64", "nsmb", "kart", "dk", "wario", "kirbyss", "sonic", "zombie", "woody", "dog", "jake", "mama", "kyurem", "giratina")}
SCENES["ml"] = [[("mario", 0, 0, 128, 128), ("luigi", 128, 0, 128, 128)], [("bmario", 0, 0, 128, 128), ("bluigi", 128, 0, 128, 128)]]
SCENES["link"] = [[("link", 0, 0, 232, 128), ("sword", 232, 0, 24, 128)]]
SCENES["st"] = [[("train", 0, 0, 256, 128)], [("engineer", 0, 0, 256, 128)]]
SCENES["kirby"] = [[("star", 192, 0, 64, 128), ("kirby", 0, 0, 192, 128)]]


# ------------------------------------------------------------------ kurulum
def gsimp(m, target):
    """delik acmayan sadelestirme: kenarlar ve topoloji korunur (pymeshlab)"""
    import pymeshlab as ml
    mV, mF, hw = m.mid if hasattr(m, "mid") else (m.V, m.F, m.W[:, 1])
    u, inv = np.unique(mF, return_inverse=True); s = ml.MeshSet(); s.add_mesh(ml.Mesh(mV[u], inv.reshape(-1, 3), v_scalar_array=1. + 14 * hw[u]))
    s.meshing_decimation_quadric_edge_collapse(targetfacenum=int(target), preserveboundary=True, boundaryweight=2., preservenormal=True, preservetopology=True, optimalplacement=True, planarquadric=True, qualitythr=.3, qualityweight=True)
    c = s.current_mesh(); return c.vertex_matrix().copy(), c.face_matrix().astype(int)


def make(name, rw, rh):
    c = CAST[name]
    if c.src == "zelda": return zelda.make(c, name, rw, rh)
    m, wb = getattr(castsrc, "ALL")[c.src]()
    if callable(c.target): V, F = c.target(m); same = F is m.F
    elif c.qem: V, F = gsimp(m, c.target); same = False
    elif c.target and (isinstance(c.target, dict) or len(m.F) > c.target): V, F = simplify(m, c.target if not isinstance(c.target, dict) else 0, c.target if isinstance(c.target, dict) else None); same = False
    else: V, F, same = m.V, m.F, True
    if c.free:
        rig, W, clips = c.free(m)
        if callable(W): W = W(V)
        if len(W) != len(V):                                           # sadelesen ag: agirlik en yakin kaynak koseden
            from scipy.spatial import cKDTree
            W = W[cKDTree(m.V).query(V)[1]]
    else:
        W0 = None
        if m.W is not None:
            from scipy.spatial import cKDTree
            W0 = m.W if same else m.W[cKDTree(m.V).query(V)[1]]
        rig = Rig(c.J, c.r, c.extra, W0, wb); W = rig.weights(V, rules=c.rules); clips = c.moves(Moves(c.st, **c.mv))
    N = normals(V, F, c.crease); y = V[F].mean(1)[:, 1]; hb = rig.bones.index("head") if "head" in rig.bones else -1; hw = W[F][:, :, hb].mean(1) > .5 if hb >= 0 else y > 9
    uv = unwrap(V, F, N, np.where(hw, c.head, 1.), rw, rh); img, mask = bake(m, V, F, N, uv, rw, rh, same, ao=c.ao, cmap=c.cmap); sl, idx = slots(W, rig.bones, V, F)
    fps = lambda cn: 40 if name == "sonic" and cn == "act" else 12 if cn == "idle" and name not in ("sonic", "dog", "kart") else 15 if name in ("mario", "luigi", "bmario", "bluigi") else 20     # cok hizli donuste sik, sakin beklemede seyrek kare
    fr = [(cn, ln, lp, rig.bake(fn, ln, fps(cn), lp)) for cn, ln, lp, fn in clips]
    return dict(name=name, c=c, V=V, F=F, N=N, uv=uv, img=img, mask=mask, rig=rig, slots=sl, sl=idx, clips=fr)


def posed(k, M):
    S = np.array([M[a] * (1 - w / 4) + M[b] * (w / 4) for a, b, w in k["slots"]])[k["sl"]]; V = np.einsum("nij,nj->ni", S[:, :, :3], k["V"]) + S[:, :, 3]; i = k["F"]; N = np.einsum("mkij,mkj->mki", S[i][..., :3], k["N"]); return V, N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9)


def preview(ks, texs, path, n=8):
    rows = []
    for k in ks:
        for cn, ln, lp, fr in k["clips"]:
            row = Image.new("RGB", (n * 150, 190))
            for i in range(n):
                V, N = posed(k, fr[min(len(fr) - 1, int(round(i * (len(fr) - (0 if lp else 1)) / (n if lp else n - 1))))]); row.paste(view([(V, k["F"], N, k["uv_a"], texs[k["tex"]])], 150, 190, -90 if cn == "run" else -28, pitch=4, look=1.55, zoom=1.45, bg=(104, 150, 210)), (i * 150, 0))
            rows.append(row)
    o = Image.new("RGB", (n * 150, 190 * len(rows)))
    for i, r in enumerate(rows): o.paste(r, (0, 190 * i))
    o.save(path)


def build(sc):
    layout = SCENES[sc]; ks, texs, pals, idxs = [], [], [], []
    for ti, L in enumerate(layout):
        img = np.zeros((AH, AW, 3)); mk = np.zeros((AH, AW), bool)
        for nm, x, y, w, h in L: k = make(nm, w, h); k["tex"] = ti; k["uv_a"] = k["uv"] + (x, y); img[y:y + h, x:x + w] = k["img"]; mk[y:y + h, x:x + w] = k["mask"]; ks.append(k)
        idx, pal = quantize(img, mk); idxs.append(idx); pals.append(pal); texs.append(np.vstack([[0, 0, 0], pal])[idx])
    # ikili sahne dosyasi: baslik [SCN3, doku sayisi, karakter sayisi, boy], doku (palet, piksel) x2, karakter basina 48 sozcuk (en cok 8 klip)
    body = bytearray(4 * (8 + 48 * 4)); head = [0x334E4353, len(idxs), len(ks), 0]
    def put(a):
        while len(body) % 32: body.append(0)
        at = len(body); body.extend(np.asarray(a).tobytes()); return at
    for t in range(2):
        if t < len(idxs):
            q = np.clip(np.round(pals[t] / 255 * 31), 0, 31).astype(int); p16 = np.zeros(256, "<u2"); p16[1:len(q) + 1] = q[:, 0] | q[:, 1] << 5 | q[:, 2] << 10; head += [put(p16), put(idxs[t].astype(np.uint8))]
        else: head += [0, 0]
    for k in ks:
        nm, rig = k["name"], k["rig"]; dl, nt, nv, ns = make_list(k["V"], k["F"], k["N"], k["uv_a"], k["sl"]); hp = rig.at["head"]; e = k["c"].eye; f = lambda v: int(round(v * 4096))
        def under(b):
            while b:
                if b == "head": return 1
                b = rig.par[b]
            return 0
        w = [put(np.array(dl, "<u4")), put(np.array(k["slots"], np.uint8)), put(np.array([under(b) for b in rig.bones], np.uint8))]
        for cn, ln, lp, fr in k["clips"]:
            m = np.concatenate([np.transpose(fr[..., :3], (0, 1, 3, 2)).reshape(len(fr), len(rig.bones), 9), fr[..., 3]], -1); w += [put(np.clip(np.round(m * 4096), -32768, 32767).astype("<i2")), len(fr), round((len(fr) - (not lp)) / ln), int(lp)]
        w += [0] * (35 - len(w)) + [len(k["slots"]), len(rig.bones), rig.bones.index("head"), k["tex"], f(hp[0]), f(hp[1]), f(hp[2]), f(e[0]), f(e[1]), f(e[2])]; head += w + [0] * (48 - len(w))
        print(f"{sc}/{nm}: ucgen {nt} kose {nv} serit {ns} yuva {len(k['slots'])} kemik {len(rig.bones)} liste {len(dl) * 4 // 1024} KB animasyon {sum(q.size for *_, q in k['clips']) * 2 // 1024} KB")
    while len(body) % 32: body.append(0)
    head[3] = len(body); hb = np.array(head, "<i4").tobytes(); body[:len(hb)] = hb; d = ROOT / "sdroot/_macro/scenes"; d.mkdir(parents=True, exist_ok=True); (d / f"{sc}.scn").write_bytes(bytes(body)); print(f"{sc}.scn {len(body) // 1024} KB")
    preview(ks, texs, ROOT / f"tools/_sc_{sc}.png"); return ks


def _job(s):
    try: build(s)
    except FileNotFoundError as e: print(f"{s}: skipped, {e}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a in (["hepsi"], ["all"]): a = list(SCENES)
    if len(a) > 1:
        from multiprocessing import Pool
        with Pool(5) as p: p.map(_job, a, chunksize=1)
    else: _job(a[0])
