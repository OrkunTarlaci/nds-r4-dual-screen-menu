"""Pokemon HeartGold icin 3B gosteri modeli (Ho-Oh). Kullanim: python hooh.py <proje>  ->  source/hooh.h, tools/_hooh.png
Eksenler: x saga, y yukari (0 = govde ortasi), z bakis yonu. Govde ucusta gibi dik durur; kanatlar x boyunca acik (0 derece)."""
from mesh import *

RED, WHITE, GREEN = (236, 66, 42), (232, 236, 226), (140, 204, 84)
ORANGE, YELLOW, SLATE, CLAW = (246, 160, 44), (248, 242, 164), (78, 86, 134), (176, 180, 194)
MOUTH, TONGUE, INK = (128, 80, 100), (226, 140, 150), (18, 14, 20)
RIM[:] = (135, 62, 34)                                               # altin gokyuzu
parts.update({k: [] for k in ("BODY", "TAIL", "HEAD", "JAW", "EYES", "WINGL", "TIPL", "WINGR", "TIPR")})
HP = np.array((0, 1.40, .66)); HS = 1.42                             # bas: ekranda okunsun diye resimdekinden az buyuk
SH, EL = (.30, .42, .08), 1.02                                       # omuz, dirsek uzakligi
H = lambda x, y, z: HP + np.array((x, y, z)) * HS
JP = H(0, -.045, .13)
PIV.update({"BODY": (0, 0, 0), "TAIL": (0, -.66, -.40), "HEAD": tuple(HP), "EYES": tuple(HP), "JAW": tuple(JP)})
C = np.array((0, -.74, -.67)); C /= np.linalg.norm(C)                # kanat tuylerinin arkaya uzandigi yon
UPN = np.cross((1, 0, 0), C); UPN = UPN if UPN[2] > 0 else -UPN      # kanat yuzeyinin one bakan normali
for s, n in ((-1, "L"), (1, "R")):
    PIV["WING" + n] = (s * SH[0], SH[1], SH[2])
    PIV["TIP" + n] = (s * (SH[0] + EL), SH[1] + .0, SH[2])
mixc = lambda a, b, t: tuple(np.array(a, float) * (1 - t) + np.array(b, float) * t)

# ---- govde + boyun: karin beyaz, sirt ve gogus kirmizi, boyunda yesil halka
path = [(0, -.80, -.50, .10, .10), (0, -.70, -.38, .27, .25), (0, -.52, -.24, .42, .39), (0, -.28, -.10, .50, .47), (0, -.02, .02, .52, .48),
        (0, .24, .13, .47, .43), (0, .46, .24, .37, .34), (0, .64, .34, .27, .25), (0, .82, .43, .205, .19), (0, .97, .495, .175, .165),
        (0, 1.06, .53, .165, .155), (0, 1.22, .585, .185, .175), (0, 1.36, .64, .21, .20)]
SIDES = 12


def body_col(i, k):
    a = math.sin(2 * math.pi * (k + 1) / SIDES)                      # + sirt, - karin
    if i == 9: return GREEN
    if i <= 4 and a < .55: return WHITE
    if i == 5 and a < -.45: return WHITE
    return RED


loft("BODY", path, SIDES, body_col)
# ---- ayaklar: beyaz but, sikili lacivert pence, gri tirnak
for s in (-1, 1):
    X = s * .27
    loft("BODY", [(X * .9, -.34, .18, .20, .20), (X, -.52, .26, .20, .20), (X, -.68, .30, .10, .10)], 7, lambda i, k: WHITE)
    loft("BODY", [(X, -.62, .28, .07, .07), (X, -.70, .33, .15, .10), (X, -.76, .46, .17, .12), (X, -.84, .55, .15, .10), (X, -.93, .54, .08, .05)], 7, lambda i, k: SLATE)
    for dx in (-.105, 0, .105):                                      # parmaklar
        loft("BODY", [(X + dx, -.72, .50, .045, .05), (X + dx, -.80, .64, .058, .062), (X + dx, -.93, .62, .054, .055), (X + dx, -.97, .53, .03, .03)], 5,
             lambda i, k: mixc(SLATE, (150, 160, 205), .22))
        cone("BODY", (X + dx, -.955, .56), (X + dx, -.95, .43), .04, CLAW, 3)


def feather(part, base, d, n, length, w0, w1, cols, jag=0, curl=0.0, seg=(0, .45, .78, 1), tipw=.62):
    """yassi tuy: d boyunca, n yuzey normali; bir kenari koyu (komsu tuyden ayrilsin). cols: her kesitte renk"""
    b, d, n = np.array(base, float), np.array(d, float), np.array(n, float)
    d /= np.linalg.norm(d); u = np.cross(n, d); u /= np.linalg.norm(u); R = []
    for t in seg:
        w = w0 + (w1 - w0) * min(1, t / .6)
        if t == seg[-1]: w = w1 * tipw
        c = b + d * length * t + n * curl * t * t
        R.append((c - u * w, c + u * w))
    for i in range(len(seg) - 1):
        c0, c1 = lit(cols[i], n, .62, True), lit(cols[i + 1], n, .62, True)
        dk = lambda c: tuple(v * .74 for v in c)
        face(part, [R[i][0], R[i][1], R[i + 1][1], R[i + 1][0]], [dk(c0), c0, c1, dk(c1)])
    if jag:                                                          # tirtikli uc
        a, e = R[-1]; m = (a + e) / 2; c1 = lit(cols[-1], n, .62, True)
        face(part, [a, m, (a * .7 + m * .3) + d * jag], [c1] * 3); face(part, [m, e, (e * .6 + m * .4) + d * jag * .8], [c1] * 3)


# ---- kuyruk: altta uzun, ucu acik sari; ustte kisa turuncu tuyler
back = np.array((0, -.80, -.60)); back /= np.linalg.norm(back); fn = np.array((0, -.60, .80)); fn /= np.linalg.norm(fn)
for i in range(9):
    a = math.radians(-62 + 124 * i / 8); d = back * math.cos(a) + np.array((1, 0, 0)) * math.sin(a)
    dark = .84 if i % 2 else 1
    o = tuple(np.array(ORANGE) * dark)
    feather("TAIL", np.array(PIV["TAIL"]) + fn * (.02 * (i % 2)) + d * .05, d, fn, 1.62 - .22 * abs(i - 4) / 4 - .10 * (i % 2), .055, .165,
            [tuple(np.array(o) * .72), o, mixc(o, YELLOW, .75), YELLOW], jag=.09, curl=.16)
for i in range(7):
    a = math.radians(-54 + 108 * i / 6); d = back * math.cos(a) + np.array((1, 0, 0)) * math.sin(a)
    o = tuple(np.array((238, 146, 36)) * (.86 if i % 2 else 1))
    for sg in (-1, 1):
        feather("TAIL", np.array(PIV["TAIL"]) + fn * sg * .055, d, fn, .92 - .10 * (i % 2), .06, .125, [tuple(np.array(o) * .62), tuple(np.array(o) * .9), o], jag=.07, curl=.05, seg=(0, .5, 1), tipw=.8)

# ---- bas
HR = [(-.21, -.075, .118, .110), (-.13, -.02, .160, .158), (-.03, .015, .176, .178), (.07, .020, .168, .168), (.16, .005, .138, .138), (.225, -.01, .095, .10)]
loft("HEAD", [(*H(0, y, z), rx * HS, ry * HS) for z, y, rx, ry in HR], 12, lambda i, k: RED)


def hx(y, z):                                                        # basin yan yuzeyi
    for (z0, y0, a0, b0), (z1, y1, a1, b1) in zip(HR, HR[1:]):
        if z <= z1 or z1 == HR[-1][0]:
            t = min(1, max(0, (z - z0) / (z1 - z0))); yc, rx, ry = y0 + (y1 - y0) * t, a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
            return rx * math.sqrt(max(.05, 1 - ((y - yc) / ry) ** 2))


def patch(part, s, pts, cols, lift):                                 # basin yanina yatan cokgen; pts (z, y)
    m = np.mean(pts, axis=0); P = [H(s * (hx(y, z) + lift), y, z) for z, y in pts]; c = H(s * (hx(m[1], m[0]) + lift + .004), m[1], m[0])
    for i in range(len(P)): face(part, [P[i], P[(i + 1) % len(P)], c], [cols[0], cols[0], cols[1]])


oval = lambda cz, cy, rz, ry, n, tilt=0: [(cz + rz * math.cos(a) * math.cos(tilt) - ry * math.sin(a) * math.sin(tilt), cy + rz * math.cos(a) * math.sin(tilt) + ry * math.sin(a) * math.cos(tilt))
                                          for a in [2 * math.pi * k / n for k in range(n)]]
for s in (-1, 1):
    patch("HEAD", s, oval(.015, .050, .125, .068, 10, .18), (INK, (52, 48, 56)), .012)          # siyah goz cevresi
    patch("EYES", s, oval(.050, .050, .072, .052, 10, .12), ((222, 224, 230), (255, 255, 255)), .016)
    patch("EYES", s, oval(.082, .050, .036, .043, 8), ((196, 24, 44), (240, 70, 84)), .024)
    patch("EYES", s, oval(.090, .052, .015, .021, 6), (INK, INK), .031)
    patch("EYES", s, oval(.080, .068, .009, .010, 4), ((255, 255, 255), (255, 255, 255)), .036)
    brow = [(-.045, .118), (.05, .122), (.150, .082), (.150, .058), (.05, .088), (-.04, .098)]        # kizgin kas
    P = [H(s * (hx(y, z) + .034), y, z) for z, y in brow]
    for q in ((0, 1, 4, 5), (1, 2, 3, 4)): face("EYES", [P[k] for k in q], [(168, 30, 26), (206, 44, 34), INK, INK] if q[0] == 0 else [(206, 44, 34), (168, 30, 26), INK, INK])


def ubeak(t, u):                                                     # ust gaga: kalin, ucu asagi kivrik ve kut
    w = (.128 * (1 - t) ** .55 * (1 - .30 * t) + .020); top = .105 + .030 * math.sin(math.pi * min(1, t * 1.3)) - .155 * t ** 2.6
    bot = -.045 + .020 * math.sin(math.pi * t) - .070 * max(0, t - .62) / .38
    k = abs(u)
    return np.array((w * u, bot + (max(top, bot + .012) - bot) * (1 - k ** 2.4), .125 + .47 * t - .05 * (1 - t) * k * k))


BT, BU = [0, .15, .32, .50, .68, .84, .95, 1], [-1, -.75, -.4, 0, .4, .75, 1]
grid("HEAD", [[H(*ubeak(t, u)) for u in BU] for t in BT], lambda r, c: mixc(ORANGE, (255, 206, 104), .5) if c == 3 else tuple(np.array(ORANGE) * (.74 if c in (0, 6) else 1)), H(0, 0, .22))
face("HEAD", [H(*ubeak(1, u)) for u in (-1, -.4, .4, 1)], [tuple(np.array(ORANGE) * .62)] * 4)
for a, b in zip(BT, BT[1:]):
    face("HEAD", [H(*(ubeak(t, u) * (.90, 1, 1) + (0, .016, 0))) for t, u in ((a, -1), (a, 1), (b, 1), (b, -1))], [MOUTH] * 4)


def lbeak(t, u):                                                     # alt gaga: kalin kepce
    w = .118 * (1 - t ** 2.2) ** .6 * (1 - .25 * t) + .016; k = abs(u)
    top = -.050 - .012 * math.sin(math.pi * t); bot = -.150 - .035 * math.sin(math.pi * min(1, t * 1.25)) + .105 * t ** 2
    return np.array((w * u, top + (min(bot, top - .010) - top) * (1 - k ** 2.4), .105 + .40 * t - .03 * (1 - t) * k * k))


BL = [0, .2, .42, .64, .84, 1]
grid("JAW", [[H(*lbeak(t, u)) for u in BU] for t in BL], lambda r, c: tuple(np.array(ORANGE) * (1.02 if c in (0, 6) else .88 if c == 3 else .95)), H(0, -.05, .22))
for a, b in zip(BL, BL[1:]):
    face("JAW", [H(*(lbeak(t, u) * (.88, 1, 1) + (0, -.004, 0))) for t, u in ((a, -1), (a, 1), (b, 1), (b, -1))], [MOUTH] * 4)
face("JAW", [H(-.05, -.046, .16), H(.05, -.046, .16), H(.038, -.034, .34), H(-.038, -.034, .34)], [TONGUE] * 4)

# ibik: dar dipten yelpaze gibi acilan bitisik dort lob; uclari geriye kivrilan toparlak topuz
for j, (ang, ln, dx) in enumerate(((82, .43, .0), (101, .40, .020), (121, .35, -.020), (143, .29, .0))):
    a = math.radians(ang); o = np.array((0, .120 - .010 * j, .060 - .030 * j)); d = np.array((0, math.sin(a), math.cos(a))); sd = np.array((0, math.cos(a), -math.sin(a)))
    col = np.array((252, 176, 58)) * (1 if j % 2 == 0 else .88); G = []
    for t, wz, wx in ((0, .034, .036), (.35, .070, .054), (.70, .100, .066), (.80, .080, .058), (.95, .098, .074), (1.10, .070, .054), (1.17, .012, .012)):
        c = o + d * ln * t + sd * .045 * max(0, t - .55) ** 1.0 + np.array((dx * t, 0, 0))
        G.append([H(*(c + np.array((wx * math.cos(b), 0, 0)) + sd * wz * math.sin(b))) for b in [2 * math.pi * k / 7 for k in range(8)]])
    ctr = o + d * ln * .6
    grid("HEAD", G, lambda r, c, col=col: tuple(col * (.70 if r == 3 else 1)) if r else tuple(col * .7), H(*ctr))

# ---- kanatlar: kalin kirmizi kol, kirmizi ortu tuyleri (iki yuzde), beyaz-yesil uzun tuyler
lead = lambda x: .02 + .10 * math.sin(math.pi * min(1, x / 1.3)) - .16 * max(0, x - 1.0) ** 1.5      # on kenar (+ : tuylerin tersi yon)
for s, inn, out in ((-1, "WINGL", "TIPL"), (1, "WINGR", "TIPR")):
    W = lambda x, c, y=0.0: np.array((s * (SH[0] + x), SH[1], SH[2])) + C * -c + UPN * y
    for part, xs in ((inn, (-.10, .25, .62, EL)), (out, (EL, 1.35, 1.66, 1.92))):
        loft(part, [(*W(x, lead(x) - .05), .11 - .036 * x, .11 - .036 * x) for x in xs], 6, lambda i, k: (222, 52, 36))
    for i in range(11):                                              # uzun tuyler: dipte arkaya, ucta disari bakar
        q = i / 10; x = .10 + 1.62 * q; a = math.radians(4 + 72 * q ** 1.25)
        d = C * math.cos(a) + np.array((s, 0, 0)) * math.sin(a); part = inn if x < EL - .02 else out
        feather(part, W(x, lead(x) - .04, .012 * (i % 2)), d, UPN, .86 + .20 * math.sin(math.pi * min(1, q * .75 + .15)), .080, .112,
                [RED, RED, WHITE, mixc(WHITE, GREEN, .6), GREEN, GREEN], seg=(0, .42, .50, .72, .92, 1), tipw=.55)
    for i in range(9):
        q = i / 8; x = .08 + 1.52 * q; a = math.radians(6 + 68 * q ** 1.25)
        d = C * math.cos(a) + np.array((s, 0, 0)) * math.sin(a); part = inn if x < EL - .02 else out
        for sg in (-1, 1):
            r = tuple(np.array(RED) * (.90 if i % 2 else 1))
            feather(part, W(x, lead(x) - .02, sg * (.032 + .014 * (i % 2))), d, UPN * sg, .55 + .10 * q, .11, .122, [tuple(np.array(r) * .86), r, mixc(r, (255, 130, 104), .5)], seg=(0, .7, 1), tipw=.62)

export("hooh", "O")


def posed(w, t):                                                     # onizleme: kanatlar kalkik
    sv = {k: v for k, v in parts.items()}
    for s, a, b in ((-1, "WINGL", "TIPL"), (1, "WINGR", "TIPR")):
        rz = lambda g: np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]])
        A, B, pa, pb = rz(math.radians(s * w)), rz(math.radians(s * t)), np.array(PIV[a]), np.array(PIV[b])
        parts[a] = [([tuple(A @ (np.array(p) - pa) + pa) for p in f], c) for f, c in sv[a]]
        parts[b] = [([tuple(A @ (B @ (np.array(p) - pb) + pb - pa) + pa) for p in f], c) for f, c in sv[b]]
    return sv


sv = posed(44, 10); sheet = Image.new("RGB", (1500, 1000))
for i, yaw in enumerate((-48, -10, -80)): sheet.paste(render(500, 500, yaw, 4, 104, at=.15, jaw=16), (i * 500, 0))
for i, (yaw, jaw) in enumerate(((-56, 24), (-20, 8), (-90, 30))): sheet.paste(render(500, 500, yaw, 4, 340, at=1.52, jaw=jaw), (i * 500, 500))
sheet.save(ROOT / "tools/_hooh.png")
print({k: len(v) for k, v in parts.items()}, "cokgen", sum(map(len, parts.values())), "kose", sum(len(p) for v in parts.values() for p, _ in v))
