"""Kodla kurulan karakterler (tools/chars/<ad>.py: def model(B)): yuvarlak/kutumsu govdeler, borular, koniler, donel parcalar.
Her parca bir malzeme (duz renk ya da cizilmis doku) ve bir kemige baglidir; malzeme adi "renk|kemik" olur.
Yuz, bas elipsoidinin kuresel dokusuna cizilir (FaceTex: aci duzleminde elips, cokgen, kalin cizgi); glbtex.py onu
puruzsuz cokgenlere cevirir (VECTOR)."""
import io, math
import numpy as np
from PIL import Image, ImageDraw
CAPQ = (0,)                                                      # boru ucu kapagi halkalari (yaricap orani)


def rotm(r):
    rx, ry, rz = np.radians(r)
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Y @ X @ Z


def png(im):
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


class FaceTex:
    """kuresel doku: yatay = yaw (-180..180, 0 = yuz onu), dikey = pitch (90 ust .. -90 alt). Cizim 4 kat buyuk yapilir."""
    def __init__(self, base, W=256, H=128, k=4):
        self.W, self.H, self.k = W, H, k; self.im = Image.new("RGBA", (W * k, H * k), tuple(base) + (255,)); self.d = ImageDraw.Draw(self.im)
    def P(self, yaw, pitch): return ((yaw + 180) / 360 * self.W * self.k, (90 - pitch) / 180 * self.H * self.k)
    def ell(self, yaw, pitch, ry, rp, col, rot=0, n=48):
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n; x, y = ry * math.cos(a), rp * math.sin(a); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            pts.append(self.P(yaw + c * x - s * y, pitch + s * x + c * y))
        self.d.polygon(pts, fill=tuple(col))
    def poly(self, pts, col): self.d.polygon([self.P(*p) for p in pts], fill=tuple(col))
    def line(self, pts, col, w):                                   # w: derece
        q = [self.P(*p) for p in pts]; ww = int(w / 360 * self.W * self.k)
        self.d.line(q, fill=tuple(col), width=ww, joint="curve")
        for p in q: self.d.ellipse((p[0] - ww / 2, p[1] - ww / 2, p[0] + ww / 2, p[1] + ww / 2), fill=tuple(col))
    def arc(self, yaw, pitch, ry, rp, a0, a1, col, w, n=24):        # elips yayi (derece; 0 sag, 90 ust)
        self.line([(yaw + ry * math.cos(math.radians(a0 + (a1 - a0) * i / n)), pitch + rp * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], col, w)
    def done(self): return self.im                                  # buyuk, kenar yumusatmasiz (renk bolgeleri net kalsin)


class Builder:
    def __init__(self):
        self.V, self.T, self.F, self.tex, self.mats, self.vkey = [], [], [], {}, {}, {}
    def mat(self, name, c):                                          # c: (r,g,b) ya da PIL resmi
        self.mats[name] = c
    def _key(self, mat, bone):
        k = f"{mat}|{bone}"
        if k not in self.tex:
            c = self.mats[mat]; self.tex[k] = png(c if isinstance(c, Image.Image) else Image.new("RGBA", (4, 4), tuple(c) + (255,)))
        return k
    def _part(self, P, UV, tris, mat, bone):
        """P: konumlar (ayni yerdekiler birlesir, normal yumusak), UV, tris: (i,j,k) ortak dizin"""
        P = np.asarray(P, float); key = self.vkey; vmap = []
        for p in np.round(P, 6):
            t = tuple(p)
            if t not in key: key[t] = len(self.V); self.V.append(p)
            vmap.append(key[t])
        t0 = len(self.T); self.T += [tuple(u) for u in UV]; k = self._key(mat, bone)
        for a, b, c in tris:
            if len({vmap[a], vmap[b], vmap[c]}) < 3: continue
            self.F.append(((vmap[a], t0 + a), (vmap[b], t0 + b), (vmap[c], t0 + c), k))
    def _place(self, P, c, rot, scale=1):
        return (np.asarray(P, float) * scale) @ rotm(rot).T + np.asarray(c, float)

    def ell(self, c, r, mat, bone, seg=(16, 10), rot=(0, 0, 0), lat=(-90, 90), lon=(-180, 180), e=(1, 1), flat=None, inv=False):
        """elipsoid (e<1: kutumsu yuvarlak). UV: (yaw+180)/360, (pitch+90)/180 (FaceTex ile ayni). flat: (eksen, deger) kesme."""
        su, sv = seg; P, UV, tr = [], [], []
        sg = lambda x, p: math.copysign(abs(x) ** p, x)
        for i in range(sv + 1):
            la = math.radians(lat[0] + (lat[1] - lat[0]) * i / sv)
            for j in range(su + 1):
                lo = math.radians(lon[0] + (lon[1] - lon[0]) * j / su)
                cl = sg(math.cos(la), e[0]); x, y, z = r[0] * cl * sg(math.sin(lo), e[1]), r[1] * sg(math.sin(la), e[0]), r[2] * cl * sg(math.cos(lo), e[1])
                if flat: q = [x, y, z]; ax, v = flat; q[ax] = max(q[ax], v) if v < 0 else min(q[ax], v); x, y, z = q
                P.append((x, y, z)); UV.append(((math.degrees(lo) + 180) / 360, (math.degrees(la) + 90) / 180))
        for i in range(sv):
            for j in range(su):
                a, b, cc, d = i * (su + 1) + j, i * (su + 1) + j + 1, (i + 1) * (su + 1) + j, (i + 1) * (su + 1) + j + 1
                tr += [(a, b, d), (a, d, cc)] if not inv else [(a, d, b), (a, cc, d)]
        self._part(self._place(P, c, rot), UV, tr, mat, bone)

    def tube(self, path, mat, bone, seg=10, caps=(1, 1), ell=None):
        """path: [(nokta, yaricap)] (yaricap sayi ya da (rx, rz)); uclar yarim kureyle kapanir (caps: 0 acik, 1 yuvarlak)"""
        pts = [np.asarray(p, float) for p, _ in path]; rs = [r if isinstance(r, (tuple, list)) else (r, r) for _, r in path]
        n = len(pts); P, UV, tr = [], [], []
        tang = [pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)] for i in range(n)]; tang = [t / np.linalg.norm(t) for t in tang]
        up = np.array([0, 0, 1.]) if abs(tang[0][2]) < .9 else np.array([1., 0, 0])
        rings = []
        for i in range(n):
            t = tang[i]; u = up - t * (up @ t); u /= np.linalg.norm(u); v = np.cross(t, u); up = u
            rings.append((pts[i], u, v, rs[i]))
        def ring(cen, u, v, r, k):
            for j in range(seg + 1):
                a = 2 * math.pi * j / seg; P.append(cen + u * r[1] * math.cos(a) + v * r[0] * math.sin(a)); UV.append((j / seg, k))
        rows = []
        if caps[0]:
            c, u, v, r = rings[0]; t = -tang[0]
            for q in (1,) + CAPQ:
                if q == 0: rows.append(len(P)); [P.append(c + t * max(r) * .9) or UV.append((j / seg, 0)) for j in range(seg + 1)]
                elif q != 1: rows.append(len(P)); ring(c + t * max(r) * .9 * math.sqrt(1 - q * q), u, v, (r[0] * q, r[1] * q), 0)
            rows.reverse()
        for i, (c, u, v, r) in enumerate(rings): rows.append(len(P)); ring(c, u, v, r, i / max(1, n - 1))
        if caps[1]:
            c, u, v, r = rings[-1]; t = tang[-1]
            for q in CAPQ:
                rows.append(len(P))
                if q == 0: [P.append(c + t * max(r) * .9) or UV.append((j / seg, 1)) for j in range(seg + 1)]
                else: ring(c + t * max(r) * .9 * math.sqrt(1 - q * q), u, v, (r[0] * q, r[1] * q), 1)
        for a0, b0 in zip(rows, rows[1:]):
            for j in range(seg): tr += [(a0 + j, b0 + j, b0 + j + 1), (a0 + j, b0 + j + 1, a0 + j + 1)]
        self._part(P, UV, tr, mat, bone)

    def cone(self, base, tip, r, mat, bone, seg=8, bend=None):
        """koni (sivri uclu; Sonic dikenleri, sapka ucu): bend: uca dogru egrilme vektoru"""
        base, tip = np.asarray(base, float), np.asarray(tip, float); path = []
        for k in range(4):
            s = k / 3; p = base + (tip - base) * s + (np.asarray(bend, float) * s * s if bend is not None else 0)
            path.append((p, max(r * (1 - s) ** 1.1, r * .01)))
        self.tube(path, mat, bone, seg, caps=(0, 0))

    def lathe(self, prof, c, mat, bone, seg=16, rot=(0, 0, 0), sx=1, sz=1):
        """donel yuzey: prof = [(yaricap, y)] yukaridan asagi; sx/sz: elips"""
        P, UV, tr = [], [], []
        for i, (r, y) in enumerate(prof):
            for j in range(seg + 1):
                a = 2 * math.pi * j / seg; P.append((r * sx * math.sin(a), y, r * sz * math.cos(a))); UV.append((j / seg, 1 - i / (len(prof) - 1)))
        for i in range(len(prof) - 1):
            for j in range(seg):
                a, b = i * (seg + 1) + j, (i + 1) * (seg + 1) + j; tr += [(a, b, b + 1), (a, b + 1, a + 1)]
        self._part(self._place(P, c, rot), UV, tr, mat, bone)

    def head(self, c, r, face, skin, bone, yaw=50, top=45, bot=-35, step=7, back=22, cap=18, rot=(0, 0, 0), e=(1, 1)):
        """bas: tek izgara (dikis yok); on pencere sik (step derece) ve dokulu 'face', geri kalani seyrek ve duz renk"""
        def axis(segs):
            out = []
            for a, b, st in segs:
                n = max(1, int(round((b - a) / st))); out += [a + (b - a) * k / n for k in range(n)]
            return out + [segs[-1][1]]
        lons = axis([(-180, -yaw, back), (-yaw, yaw, step), (yaw, 180, back)]); lats = axis([(-90, bot, cap), (bot, top, step * 1.05), (top, 90, cap)])
        sg = lambda x, p: math.copysign(abs(x) ** p, x)
        P, UV = [], []
        for la_ in lats:
            for lo_ in lons:
                la, lo = math.radians(la_), math.radians(lo_); cl = sg(math.cos(la), e[0])
                P.append((r[0] * cl * sg(math.sin(lo), e[1]), r[1] * sg(math.sin(la), e[0]), r[2] * cl * sg(math.cos(lo), e[1]))); UV.append(((lo_ + 180) / 360, (la_ + 90) / 180))
        P = self._place(P, c, rot); W = len(lons); trF, trS = [], []
        for i in range(len(lats) - 1):
            for j in range(W - 1):
                a, b, cc, d = i * W + j, i * W + j + 1, (i + 1) * W + j, (i + 1) * W + j + 1
                inside = -yaw <= (lons[j] + lons[j + 1]) / 2 <= yaw and bot <= (lats[i] + lats[i + 1]) / 2 <= top
                (trF if inside else trS).extend([(a, b, d), (a, d, cc)])
        self._part(P, UV, trF, face, bone); self._part(P, UV, trS, skin, bone)

    def box(self, c, s, mat, bone, rot=(0, 0, 0), r=.25, seg=(8, 6)):
        """yuvarlatilmis kutu (r: kenar yuvarlakligi 0..1)"""
        self.ell(c, s, mat, bone, seg=seg, rot=rot, e=(r, r))

    def quad(self, pts, mat, bone, two=True):
        P = [np.asarray(p, float) for p in pts]; UV = [(0, 0), (1, 0), (1, 1), (0, 1)][:len(P)]
        tr = [(0, 1, 2), (0, 2, 3)] if len(P) == 4 else [(0, 1, 2)]
        if two: tr += [(a, c, b) for a, b, c in tr]
        self._part(P, UV, tr, mat, bone)

    def mirror(self, fn):                                            # fn(s): s=+1 sol (+x), -1 sag
        fn(1); fn(-1)


def build(M):
    B = Builder(); M.model(B)
    import collections; c = collections.Counter(f[3] for f in B.F); print("parcalar:", dict(c.most_common()), "toplam", len(B.F))
    return np.array(B.V), np.array(B.T), B.F, B.tex


def limb(B, p0, p1, p2, r, mat, b1, b2, seg=8, mat2=None):
    """iki parcali uzuv: p0-p1 (b1), p1-p2 (b2); r: (r0, r1, r2)"""
    p0, p1, p2 = (np.asarray(p, float) for p in (p0, p1, p2))
    B.tube([(p0, r[0]), (p1, r[1])], mat, b1, seg)
    B.tube([(p1, r[1]), (p2, r[2])], mat2 or mat, b2, seg)


def arm_pts(sh, up, fore, ang=72, fwd=8, side=1):
    """omuzdan asagi sarkan kol: ang yatayin altinda aci, fwd one egim (derece)"""
    a, f = math.radians(ang), math.radians(fwd)
    d = np.array([side * math.cos(a) * math.cos(f), -math.sin(a), math.cos(a) * math.sin(f) + .15]); d /= np.linalg.norm(d)
    sh = np.asarray(sh, float); el = sh + d * up; d2 = d + np.array([0, 0, .25]); d2 /= np.linalg.norm(d2); wr = el + d2 * fore
    return sh, el, wr


def _ell_pt(c, r, yaw, pitch, rot=(0, 0, 0)):
    la, lo = math.radians(pitch), math.radians(yaw)
    p = np.array([r[0] * math.cos(la) * math.sin(lo), r[1] * math.sin(la), r[2] * math.cos(la) * math.cos(lo)])
    n = p / np.asarray(r, float) ** 2; n /= np.linalg.norm(n); R = rotm(rot)
    return R @ p + np.asarray(c, float), R @ n


def decal(B, c, r, yaw, pitch, w, h, mat, bone, layer=1, n=12, rot=0, shape=None, rings=1, lift=.006, hrot=(0, 0, 0)):
    """bas elipsoidinin yuzeyine oturan duz renkli sekil (goz, goz bebegi, agiz, kas): aci duzleminde elips ya da sekil
    (shape: [(dyaw, dpitch)] birim olcekte, w/h ile buyur); kenar halkalari yuzeyi izler. layer: ust uste sira"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    if shape is None: shape = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
    m = len(shape); P, UV, tr = [], [], []
    ext = max(r) * lift * layer
    def pt(dx, dy):
        x, y = dx * w, dy * h; p, nn = _ell_pt(c, r, yaw + ca * x - sa * y, pitch + sa * x + ca * y, hrot); return p + nn * ext
    P.append(pt(0, 0)); UV.append((.5, .5))
    for k in range(1, rings + 1):
        f = k / rings
        for dx, dy in shape: P.append(pt(dx * f, dy * f)); UV.append((.5, .5))
    for j in range(m): tr.append((0, 1 + j, 1 + (j + 1) % m))
    for k in range(1, rings):
        a0, b0 = 1 + (k - 1) * m, 1 + k * m
        for j in range(m): j2 = (j + 1) % m; tr += [(a0 + j, b0 + j, b0 + j2), (a0 + j, b0 + j2, a0 + j2)]
    B._part(P, UV, tr, mat, bone)


def arc_shape(a0, a1, th, n=10):
    """kalin yay (gulus, kas): birim elips yayinin icinden disina serit"""
    out = [(math.cos(math.radians(a0 + (a1 - a0) * k / n)), math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    inn = [((1 - th) * x, (1 - th) * y) for x, y in out][::-1]
    return out + inn


def decal_arc(B, c, r, yaw, pitch, w, h, a0, a1, th, mat, bone, layer=1, n=10, lift=.006, hrot=(0, 0, 0)):
    """kalin yay (gulus cizgisi, kas, goz kapagi): elips yayi boyunca serit"""
    ext = max(r) * lift * layer; P, UV, tr = [], [], []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        for f in (1, 1 - th):
            p, nn = _ell_pt(c, r, yaw + w * f * math.cos(a), pitch + h * f * math.sin(a), hrot); P.append(p + nn * ext); UV.append((.5, .5))
    for k in range(n): i = 2 * k; tr += [(i, i + 2, i + 3), (i, i + 3, i + 1)] if a1 > a0 else [(i, i + 3, i + 2), (i, i + 1, i + 3)]
    B._part(P, UV, tr, mat, bone)
