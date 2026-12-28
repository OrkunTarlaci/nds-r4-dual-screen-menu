"""3B gosteri modelleri icin ortak araclar: isikli yuzeyler, borular, onizleme, C basligi uretimi."""
import math, pathlib, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(sys.argv[1]).resolve()
L1 = np.array([-0.45, 0.75, 0.60]); L1 /= np.linalg.norm(L1)      # ana isik
L2 = np.array([0.85, 0.15, -0.35]); L2 /= np.linalg.norm(L2)       # arkadan mor kenar isigi
RIM = np.array((70.0, 52, 120))                                      # arkadan gelen isigin rengi
parts, PIV = {}, {}                                              # model dosyasi doldurur


def lit(col, n, emis=0.0, both=False):
    n = np.asarray(n, float); n = n / (np.linalg.norm(n) + 1e-9)
    a, b = float(n @ L1), float(n @ L2)
    if both: a, b = abs(a), abs(b) * .5
    k = 0.40 + 0.68 * max(a, 0) + 0.10 * max(n[1], 0)
    c = np.array(col, float) * (k * (1 - emis) + emis) + RIM * max(b, 0) * .38 * (1 - emis)
    return tuple(np.clip(c, 0, 255))


def face(part, pts, cols):                                         # pts: 3 ya da 4 nokta
    parts[part].append(([tuple(map(float, p)) for p in pts], cols))


def fnormal(p):
    p = [np.array(q, float) for q in p]
    return np.cross(p[1] - p[0], p[2] - p[0])


def solid(part, tris, col, centre, emis=0.0):                      # duz yuzeyler; normal merkezden disari
    for t in tris:
        n = fnormal(t); m = np.mean([np.array(q, float) for q in t], axis=0) - np.array(centre)
        if n @ m < 0: n = -n; t = t[::-1]
        face(part, t, [lit(col, n, emis)] * len(t))


def cone(part, base, tip, r, col, sides=3, emis=0.0, dark=.55):    # diken / pence: uca dogru parlar
    b, t = np.array(base, float), np.array(tip, float)
    d = (t - b) / np.linalg.norm(t - b)
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < .8 else (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(d, u)
    ring = [b + r * (math.cos(a) * u + math.sin(a) * v) for a in [2 * math.pi * i / sides + .5 for i in range(sides)]]
    for i in range(sides):
        p = [ring[i], ring[(i + 1) % sides], t]
        n = fnormal(p); m = (p[0] + p[1]) / 2 - b
        if n @ m < 0: n = -n; p = [p[1], p[0], p[2]]
        lo = lit([c * dark for c in col], n, emis)
        face(part, p, [lo, lo, lit(col, n, emis)])


def loft(part, path, sides, colour, cap=True):
    """path: (x, y, z, rx, ry): boru; halka teget dogrultusuna dik. colour(ring, side) -> renk"""
    P = [np.array(p[:3], float) for p in path]; rings, cs = [], []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d)
        right = np.array((1.0, 0, 0)); up = np.cross(d, right); up /= np.linalg.norm(up)
        rings.append([p + math.cos(a) * path[i][3] * right + math.sin(a) * path[i][4] * up
                      for a in [2 * math.pi * (k + .5) / sides for k in range(sides)]])
    for i in range(len(P) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            q = [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]]
            own = [P[i], P[i], P[i + 1], P[i + 1]]
            if fnormal(q) @ (np.mean(q, axis=0) - (P[i] + P[i + 1]) / 2) < 0: q, own = q[::-1], own[::-1]
            col = colour(i, k)
            face(part, q, [lit(col, a - b) for a, b in zip(q, own)])


def spline(pts, n):                                                # Catmull-Rom: her aralikta n parca
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]


def grid(part, G, col, inside):                                    # yumusak isikli yuzey; col(i, j); inside: normalin kactigi nokta
    R, C = len(G), len(G[0]); N = [[None] * C for _ in range(R)]
    for i in range(R):
        for j in range(C):
            du = G[min(i + 1, R - 1)][j] - G[max(i - 1, 0)][j]; dv = G[i][min(j + 1, C - 1)] - G[i][max(j - 1, 0)]
            n = np.cross(du, dv); L = np.linalg.norm(n)
            if L < 1e-7:
                i2 = i + 1 if i < R / 2 else i - 1
                n = np.cross(G[min(i2 + 1, R - 1)][j] - G[max(i2 - 1, 0)][j], G[i2][min(j + 1, C - 1)] - G[i2][max(j - 1, 0)]); L = np.linalg.norm(n) + 1e-9
            n = n / L
            N[i][j] = -n if n @ (G[i][j] - inside) < 0 else n
    for i in range(R - 1):
        for j in range(C - 1):
            I = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
            q = [G[x][y] for x, y in I]; cs = [lit(col(x, y), N[x][y]) for x, y in I]
            if np.linalg.norm(q[0] - q[1]) < 1e-6: q, cs = q[1:], cs[1:]
            elif np.linalg.norm(q[2] - q[3]) < 1e-6: q, cs = q[:3], cs[:3]
            face(part, q, cs)


# ------------------------------------------------------------------ onizleme (z-tamponlu)
def rot(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]]) @ \
        np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])


def render(W, HH, yaw, pitch=6, scale=None, bg=(92, 88, 104), at=0.0, jaw=0):
    H = HH
    img = np.zeros((H, W, 3)); img[:] = bg; zb = np.full((H, W), -1e9); M = rot(yaw, pitch); k = scale or H / 4.4
    for name, fs in parts.items():
        for pts, cols in fs:
            pts = np.array(pts)
            if name == "JAW" and jaw:
                pts = (rot(0, jaw) @ (pts - PIV['JAW']).T).T + PIV['JAW']
            q = (M @ (pts - (0, at, 0)).T).T
            X, Y = W * .5 + q[:, 0] * k, H * (.5 if at else .90) - q[:, 1] * k
            for tri in ((0, 1, 2), (0, 2, 3))[:len(pts) - 2]:
                x, y, z, c = X[list(tri)], Y[list(tri)], q[list(tri), 2], np.array([cols[i] for i in tri], float)
                d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
                if abs(d) < 1e-6: continue
                x0, x1, y0, y1 = max(0, int(x.min())), min(W - 1, int(x.max()) + 1), max(0, int(y.min())), min(H - 1, int(y.max()) + 1)
                if x1 < x0 or y1 < y0: continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
                b = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / d
                e = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / d
                a = 1 - b - e; m = (a >= 0) & (b >= 0) & (e >= 0)
                zz = a * z[0] + b * z[1] + e * z[2]
                sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= zz > sub
                sub[m] = zz[m]
                img[y0:y1 + 1, x0:x1 + 1][m] = (a[..., None] * c[0] + b[..., None] * c[1] + e[..., None] * c[2])[m]
    return Image.fromarray((img.clip(0, 255) // 8 * 8).astype(np.uint8))


def export(name, prefix, types=False):
    o = [f"// tools/{name}.py uretir; elle duzenleme"]
    if types: o += ["typedef struct { s16 x, y, z; u16 c; } GVtx;", "typedef struct { const GVtx *v; int quads, tris; s16 px, py, pz; } GPart;"]
    g, G = prefix.lower(), prefix
    f = lambda v: int(round(v * 4096 / 2))                         # model yarim olcekte saklanir (v16 siniri 8)
    for n, fs in parts.items():
        fs = sorted(fs, key=lambda q: -len(q[0]))
        o.append(f"static const GVtx {g}_{n}[] = {{")
        for pts, cols in fs:
            o.append(" ".join("{%d,%d,%d,%d}," % (*(f(a - b) for a, b in zip(p, PIV[n])),
                     int(c[0]) >> 3 | int(c[1]) >> 3 << 5 | int(c[2]) >> 3 << 10) for p, c in zip(pts, cols)))
        o.append("};")
    o.append("enum { " + ", ".join(f"{G}_{n}" for n in parts) + f", {G}_N }};")
    o.append(f"static const GPart {g}Part[{G}_N] = {{")
    for n, fs in parts.items():
        o.append("    { %s_%s, %d, %d, %d, %d, %d }," % (g, n, sum(len(p) == 4 for p, _ in fs), sum(len(p) == 3 for p, _ in fs), *(f(a) for a in PIV[n])))
    o.append("};")
    (ROOT / f"source/{name}.h").write_text("\n".join(o) + "\n", encoding="utf-8", newline="\n")
