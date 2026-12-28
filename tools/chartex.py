"""Karakter uretici (dokulu): kaynak modelin GERCEK dokusunu korur.
  1) kaynak (GLB / DAE / kodla kurulan) okunur, boy 3 birime getirilir; gerekirse sadelesir (geometri hatasi olcutu)
  2) yeni, ust uste binmeyen bir UV acilir (xatlas); renk kaynaktan isin atilarak bu dokuya aktarilir, kivrimlara
     ortam golgesi (AO) islenir
  3) koseler kemiklere baglanir; en cok iki kemigin karisimi "matris yuvasi" olur: iskeleti DS'in 3B motoru tasir
  4) sahnedeki tum karakterler tek 256x128 / 256 renk dokuda birlesir; cizim, ucgen seritli tek komut listesidir
Kullanim: python chartex.py <sahne> [...]     (ayarlar: tools/cast.py)   ->  source/sc_<sahne>.h, tools/_sc_<sahne>.png
Gerekenler: numpy scipy pillow opencv-python xatlas fast-simplification trimesh embreex numba"""
import sys, os, io, json, struct, math, pathlib
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "chars"))
ROOT = pathlib.Path(__file__).resolve().parent.parent
AW, AH = 256, 128                                                      # sahne dokusu
SLOT0, NSLOT = 3, 27                                                   # matris yigininda karaktere ayrilan yuvalar


# ------------------------------------------------------------------ kaynak
class Mesh:
    """V: (n,3), F: (m,3), UV: (m,3,2) [v asagi], M: (m,) doku sirasi, tex: [RGBA float], names: malzeme adlari, W: (n,kemik) ya da None"""
    def __init__(s, V, F, UV, M, tex, names, W=None): s.V, s.F, s.UV, s.M, s.tex, s.names, s.W = np.asarray(V, float), np.asarray(F, int), np.asarray(UV, float), np.asarray(M, int), tex, names, W
    def mat(s, n): return s.names.index(n)
    def keep(s, mask): s.F, s.UV, s.M = s.F[mask], s.UV[mask], s.M[mask]; return s
    def weld(s, eps=5):
        _, i, inv = np.unique(np.round(s.V, eps), axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
        if s.W is not None: s.W = s.W[i]
        s.V = s.V[i]; s.F = inv[s.F]; ok = (s.F[:, 0] != s.F[:, 1]) & (s.F[:, 1] != s.F[:, 2]) & (s.F[:, 0] != s.F[:, 2]); return s.keep(ok)
    def normalize(s, h=3.0):
        used = np.unique(s.F); lo, hi = s.V[used].min(0), s.V[used].max(0); k = h / (hi[1] - lo[1]); c = np.array([0, lo[1], (lo[2] + hi[2]) / 2]); s.V = (s.V - c) * k; return s


def arr(png): return np.array(Image.open(io.BytesIO(png)).convert("RGBA"), float)


def from_meshio(t):
    V, T, F, tex = t; names = list(dict.fromkeys(f[3] for f in F)); T = np.asarray(T, float)
    ix = np.array([[c[0] for c in f[:3]] for f in F]); ti = np.array([[c[1] for c in f[:3]] for f in F]); uv = T[ti].copy(); uv[..., 1] = 1 - uv[..., 1]
    return Mesh(V, ix, uv, [names.index(f[3]) for f in F], [arr(tex[n]) for n in names], names)


def load_glb(src, skinmap=None):
    """skinmap: dosyanin eklem sirasi -> kemik adi (kendi iskelet agirliklari kullanilsin)"""
    import meshio; m = from_meshio(meshio.load_glb(src))
    if skinmap is None: return m, None
    from gltfanim import Glb
    G = Glb(src); J = G.J; Ws = []; bones = sorted(set(skinmap.values()))
    for nd in J["nodes"]:
        if "mesh" not in nd: continue
        for p in J["meshes"][nd["mesh"]]["primitives"]:
            if p.get("mode", 4) != 4: continue
            jn, wt = G.acc(p["attributes"]["JOINTS_0"]).astype(int), G.acc(p["attributes"]["WEIGHTS_0"]); w = np.zeros((len(jn), len(bones)))
            for k in range(4):
                for i in range(len(jn)):
                    if wt[i, k] > 0: w[i, bones.index(skinmap[jn[i, k]])] += wt[i, k]
            Ws.append(w)
    W = np.concatenate(Ws); m.W = W / np.maximum(W.sum(1, keepdims=True), 1e-9); return m, bones


def up2(im, k):                                                        # kucuk DS dokulari: yumusak ama kenarlari diri buyutme
    import cv2
    a = im.astype(np.float32); pad = 4; a = cv2.copyMakeBorder(a, pad, pad, pad, pad, cv2.BORDER_WRAP)
    a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC); b = cv2.GaussianBlur(a, (0, 0), k * .45); a = a + (a - b) * .9
    return np.clip(a[pad * k:-pad * k, pad * k:-pad * k], 0, 255).astype(float)


def sample(im, uv):                                                    # cift dogrusal, tekrarli
    h, w = im.shape[:2]; x = uv[:, 0] * w - .5; y = uv[:, 1] * h - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    g = lambda a, b: im[b % h, a % w]
    return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy


# ------------------------------------------------------------------ sadelestirme
def simplify(m, target, keep=None):
    """keep: (bolum adi -> hedef) sozlugu ya da None; bolumler malzeme gruplaridir"""
    import fast_simplification as fs
    parts = []
    groups = keep or {None: target}
    done = np.zeros(len(m.F), bool)
    for g, tg in groups.items():
        sel = np.ones(len(m.F), bool) if g is None else np.isin(m.M, [m.mat(x) for x in ((g,) if isinstance(g, str) else g)]); done |= sel
        F = m.F[sel]; u, inv = np.unique(F, return_inverse=True); V = m.V[u]; F = inv.reshape(-1, 3)
        for ag in (3, 5, 7, 9):
            if len(F) <= tg * 1.05: break
            V, F = fs.simplify(np.asarray(V, np.float32), np.asarray(F, np.int32), target_count=int(tg), agg=ag)
        parts.append((V, F))
    if not done.all():
        F = m.F[~done]; u, inv = np.unique(F, return_inverse=True); parts.append((m.V[u], inv.reshape(-1, 3)))
    o, VV, FF = 0, [], []
    for V, F in parts: VV.append(V); FF.append(np.asarray(F) + o); o += len(V)
    return np.concatenate(VV).astype(float), np.concatenate(FF).astype(int)


def normals(V, F, crease=62):
    """kose basina normal: aci agirlikli, keskin kenarda (crease) ayrilir. Donus (m,3,3)"""
    key = {}; ids = np.array([key.setdefault(tuple(p), len(key)) for p in np.round(V, 4)]); T = V[F]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fl = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12)
    inc = {}
    ang = np.zeros((len(F), 3))
    for k in range(3):
        a, b = T[:, (k + 1) % 3] - T[:, k], T[:, (k + 2) % 3] - T[:, k]; ang[:, k] = np.arccos(np.clip((a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-12), -1, 1))
        for i, v in enumerate(ids[F[:, k]]): inc.setdefault(v, []).append((i, k))
    N = np.zeros((len(F), 3, 3)); cc = math.cos(math.radians(crease))
    for L in inc.values():
        ii = np.array([i for i, _ in L]); aa = np.array([ang[i, k] for i, k in L]); D = fl[ii] @ fl[ii].T
        for q, (i, k) in enumerate(L):
            s = D[q] > cc; n = (fl[ii[s]] * aa[s, None]).sum(0); N[i, k] = n / (np.linalg.norm(n) + 1e-12)
    return N


# ------------------------------------------------------------------ UV acma
def unwrap(V, F, N, scale, rw, rh, pad=2, cost=4.0):
    """scale: ucgen basina doku yogunlugu carpani (yuz daha buyuk). Donus: (m,3,2) piksel koordinatlari, rw x rh icinde"""
    import xatlas
    sc = np.round(scale, 3); vals = sorted(set(sc)); meshes = []
    key = {}; ids = np.array([key.setdefault(tuple(p), len(key)) for p in np.round(V, 4)]); P = np.array(list(key))
    for s in vals:
        fi = np.nonzero(sc == s)[0]; u, inv = np.unique(ids[F[fi]], return_inverse=True); meshes.append((fi, (P[u] * s).astype(np.float32), inv.reshape(-1, 3).astype(np.uint32)))
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    at = xatlas.Atlas()
    for _, p, f in meshes: at.add_mesh(p, f)
    co = xatlas.ChartOptions(); co.max_iterations = 4; co.normal_deviation_weight = 1.0; co.roundness_weight = .02; co.straightness_weight = 2; co.normal_seam_weight = 1.0; co.max_cost = cost
    po = xatlas.PackOptions(); po.texels_per_unit = 64; po.padding = 0
    at.generate(co, po); charts = []                                   # parca: (ucgenler, uv [birim])
    for k, (fi, _, _) in enumerate(meshes):
        _, idx, uv = at[k]; uv = uv * (at.width, at.height) / 64; n = len(uv); e = np.r_[idx[:, :2], idx[:, 1:]]; _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)
        for c in np.unique(lab[idx[:, 0]]):
            q = lab[idx[:, 0]] == c; t = uv[idx[q]].copy(); pts = t.reshape(-1, 2); best = None
            for ang in np.radians(np.arange(0, 90, 6)):                # en kucuk kutu
                R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]); r = pts @ R; w = np.ptp(r, 0)
                if best is None or w.prod() < best[0]: best = (w.prod(), r)
            r = best[1]; r = r - r.min(0); r = r if np.ptp(r[:, 0]) >= np.ptp(r[:, 1]) else np.c_[r[:, 1], r[:, 0].max() - r[:, 0]]; charts.append((fi[q], r.reshape(-1, 3, 2)))
    charts.sort(key=lambda c: -np.ptp(c[1].reshape(-1, 2), 0).prod())
    lo, hi, best = 4., 160., None
    for _ in range(9):
        t = math.sqrt(lo * hi); o = _pack(charts, t, rw, rh, pad)
        if o is not None:
            lo = t; best = np.zeros((len(F), 3, 2))
            for (fi, _), q in zip(charts, o): best[fi] = q
        else: hi = t
    print("   doku: %.1f piksel/birim, %d parca" % (lo, len(charts))); return best


def _pack(charts, t, W, H, pad):
    import cv2
    occ = np.zeros((H, W), np.uint8); out = []; g = pad / 2
    for _, q in charts:
        q = q * t; found = None; sz = q.reshape(-1, 2).max(0)
        for rot in (0, 1):
            r = q if not rot else np.stack([q[..., 1], sz[0] - q[..., 0]], -1); w, h = np.ceil(r.reshape(-1, 2).max(0) + pad + 1).astype(int)
            if w > W or h > H: continue
            m = np.zeros((h, w), np.uint8)
            for tr in r: cv2.fillPoly(m, [np.round((tr + g) * 16).astype(np.int32)], 1, shift=4); cv2.polylines(m, [np.round((tr + g) * 16).astype(np.int32)], True, 1, max(1, pad), shift=4)
            c = cv2.matchTemplate(occ.astype(np.float32), m.astype(np.float32), cv2.TM_CCORR); ys, xs = np.nonzero(c < .5)
            if not len(ys): continue
            k = np.argmin((xs + w) * 1.0 + (ys + h) * .002) if W >= H else np.argmin((ys + h) * 1.0 + (xs + w) * .002)
            sc = xs[k] + w if W >= H else ys[k] + h
            if found is None or sc < found[0]: found = (sc, xs[k], ys[k], m, r)
        if found is None: return None
        _, x, y, m, r = found; occ[y:y + m.shape[0], x:x + m.shape[1]] |= m; out.append(r + g + (x, y))
    return out


# ------------------------------------------------------------------ renk aktarma + ortam golgesi
def bake(src, V, F, N, uv, rw, rh, same, ao=.5, reach=.25, ss=3, up=4, ground=True, cmap=None):
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    SW, SH = rw * ss, rh * ss; own = np.full((SH, SW), -1, int); bc = np.zeros((SH, SW, 3))
    for i, t in enumerate(uv * ss):
        x0, y0 = np.maximum(np.floor(t.min(0) - 1), 0).astype(int); x1, y1 = np.minimum(np.ceil(t.max(0) + 1), (SW - 1, SH - 1)).astype(int)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); A = np.array([[*t[0], 1], [*t[1], 1], [*t[2], 1]]).T
        if abs(np.linalg.det(A)) < 1e-9: continue
        b = np.stack([gx, gy, np.ones_like(gx)], -1) @ np.linalg.inv(A).T; ins = b.min(-1) > -.02; s = own[y0:y1 + 1, x0:x1 + 1]; ins &= (s < 0) | (b.min(-1) > 0); s[ins] = i; bc[y0:y1 + 1, x0:x1 + 1][ins] = b[ins]
    ys, xs = np.nonzero(own >= 0); ti = own[ys, xs]; b = np.clip(bc[ys, xs], 0, 1); b /= b.sum(1, keepdims=True)
    P = (V[F[ti]] * b[..., None]).sum(1); Nn = (N[ti] * b[..., None]).sum(1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
    tex = [up2(t, up) if max(t.shape[:2]) <= 128 and max(t.shape[:2]) > 8 else t for t in src.tex]
    tm = trimesh.Trimesh(src.V, src.F, process=False); R = RayMeshIntersector(tm)
    if same: hit, hb = ti, b
    else:                                                              # disaridan iceri isin; olmazsa en yakin nokta
        hit = np.full(len(P), -1); hb = np.zeros((len(P), 3)); dist = np.full(len(P), 1e9)
        for sgn, off in ((1, reach), (-1, 0)):
            O = P + Nn * off; D = -Nn * sgn; loc, ri, tr = R.intersects_location(O, D, multiple_hits=False); d = np.linalg.norm(loc - P[ri], axis=1); ok = d < (np.minimum(dist[ri], reach) if not hasattr(src, "CC") else np.where(dist[ri] < 1e8, 0, reach * 1.6))      # kose renkli: en distaki katman kazanir
            ri, tr, loc = ri[ok], tr[ok], loc[ok]; dist[ri] = d[ok]; hit[ri] = tr; hb[ri] = trimesh.triangles.points_to_barycentric(src.V[src.F[tr]], loc)
        miss = np.nonzero(hit < 0)[0]
        if len(miss):
            cp, _, tr = trimesh.proximity.closest_point(tm, P[miss]); hit[miss] = tr; hb[miss] = trimesh.triangles.points_to_barycentric(src.V[src.F[tr]], cp)
        hb = np.nan_to_num(np.clip(hb, 0, 1), nan=1 / 3); hb /= np.maximum(hb.sum(1, keepdims=True), 1e-9)
    C = np.zeros((len(P), 4)); suv = (src.UV[hit] * hb[..., None]).sum(1)
    for k in range(len(tex)):
        q = src.M[hit] == k
        if q.any(): C[q] = sample(tex[k], suv[q])
    if hasattr(src, "CC"): C[:, :3] = (src.CC[hit] * hb[..., None]).sum(1)      # kose renkli kaynak
    if cmap is not None: C[:, :3] = cmap(C[:, :3], P, [src.names[k] for k in src.M[hit]])
    if ao:                                                             # yarim kureye kosinus dagilimli isinlar
        # seyrek ornekle (2 pikselde bir), sonra yumusat
        k = 56; rng = np.random.RandomState(3); u1, u2 = (np.arange(k) + .5) / k, (np.arange(k) * .61803) % 1; r = np.sqrt(u1); L = np.c_[r * np.cos(2 * np.pi * u2), r * np.sin(2 * np.pi * u2), np.sqrt(1 - u1)]
        sel = ((xs // 2 + ys // 2) % 2 == 0) & (xs % 2 == 0) & (ys % 2 == 0) if len(P) > 20000 else np.ones(len(P), bool); si = np.nonzero(sel)[0]
        n = Nn[si]; t = np.cross(n, np.where(np.abs(n[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]])); t /= np.linalg.norm(t, axis=1, keepdims=True); bt = np.cross(n, t); occ = np.zeros(len(si))
        T3 = trimesh.Trimesh(V, F, process=False); RL = RayMeshIntersector(T3); rad = .75
        for d in L:
            D = t * d[0] + bt * d[1] + n * d[2]; O = P[si] + n * .02
            loc, ri, _ = RL.intersects_location(O, D, multiple_hits=False); dd = np.linalg.norm(loc - O[ri], axis=1); occ[ri] += np.clip(1 - dd / rad, 0, 1)
            if ground: gd = np.where(D[:, 1] < -.05, O[:, 1] / np.maximum(-D[:, 1], .05), 9); occ += .5 * np.clip(1 - gd / rad, 0, 1)
        occ = np.clip(occ / k, 0, 1); im = np.zeros((SH, SW)); wt = np.zeros((SH, SW)); im[ys[si], xs[si]] = occ; wt[ys[si], xs[si]] = 1
        import cv2; g = 1.6 * ss; A = cv2.GaussianBlur(im, (0, 0), g) / np.maximum(cv2.GaussianBlur(wt, (0, 0), g), 1e-6); a = A[ys, xs]
        s = np.clip(1 - ao * 1.35 * a, .35, 1)[:, None]; C[:, :3] *= s ** np.array([.92, 1.0, .88])     # golge biraz morumsu-sicak
    lost = np.setdiff1d(np.arange(len(F)), np.unique(own)) if len(F) else []        # hic piksel almayan minik ucgen: ortasina bir piksel
    img = np.zeros((SH, SW, 4)); img[ys, xs, :3] = C[:, :3]; img[ys, xs, 3] = 1; img[..., :3] *= img[..., 3:]
    img = img.reshape(rh, ss, rw, ss, 4).sum((1, 3)); a = img[..., 3]; rgb = img[..., :3] / np.maximum(a[..., None], 1e-6); m = a > 0
    for t in lost:
        x, y = np.clip(uv[t].mean(0).astype(int), 0, (rw - 1, rh - 1)); k = src.M[t] if same else src.M[np.argmin(((src.V[src.F].mean(1) - V[F[t]].mean(0)) ** 2).sum(1))]
        if not m[y, x]: rgb[y, x] = src.tex[k][..., :3].reshape(-1, 3).mean(0); m[y, x] = True
    while not m.all() and m.any():                                                 # kenar tasirma: dikislerde arka renk gorunmesin
        s = np.zeros_like(rgb); c = np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            q = np.roll(np.roll(m, dy, 0), dx, 1); s += np.roll(np.roll(rgb, dy, 0), dx, 1) * q[..., None]; c += q
        new = ~m & (c > 0); rgb[new] = (s / np.maximum(c, 1)[..., None])[new]; m = m | new
    return np.clip(rgb, 0, 255), m


def quantize(img, mask, n=255):
    import cv2
    px = (img[mask] * (1.0, 1.15, .9)).astype(np.float32); _, lab, pal = cv2.kmeans(px, min(n, len(px)), None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 24, .3), 1, cv2.KMEANS_PP_CENTERS)
    pal = pal / (1.0, 1.15, .9); idx = np.zeros(mask.shape, np.uint8); idx[mask] = lab.ravel() + 1; return idx, np.clip(pal, 0, 255)


# ------------------------------------------------------------------ kemik agirliklari -> matris yuvalari
def slots(W, bones, V, F, maxslots=NSLOT):
    """W: (n, kemik). En cok iki kemik, pay 1/4 adim. Donus: yuva listesi [(a, b, pay4)], kose basina yuva"""
    W = W / W.sum(1, keepdims=True); o = np.argsort(-W, 1); n = np.arange(len(W)); a, b = o[:, 0], o[:, 1]; wa, wb = W[n, a], W[n, b]; q = np.round(4 * wb / (wa + wb + 1e-9)).astype(int); q[q > 2] = 2
    comb = []
    for x, y, k in zip(a, b, q):
        if k == 0: comb.append((x, x, 0))
        elif k == 2: comb.append((min(x, y), max(x, y), 2))
        else: comb.append((x, y, 1))
    while True:
        cnt = {}
        for c in comb: cnt[c] = cnt.get(c, 0) + 1
        if len(cnt) <= maxslots: break
        c = min((c for c in cnt if c[2]), key=lambda c: cnt[c]); r = (c[0], c[0], 0) if c[2] == 1 else (c[0], c[0], 0)
        comb = [r if x == c else x for x in comb]
    L = sorted(set(comb)); return L, np.array([L.index(c) for c in comb])


# ------------------------------------------------------------------ DS komut listesi (ucgen seritleri)
C_REST, C_NORM, C_TEX, C_V16, C_BEGIN, C_END, C_V10, C_COL = 0x14, 0x21, 0x22, 0x23, 0x40, 0x41, 0x24, 0x20


class DList:
    def __init__(s): s.cmd, s.par, s.words = [], [], []
    def add(s, c, *p):
        s.cmd.append(c); s.par += p
        if len(s.cmd) == 4: s.flush()
    def flush(s):
        if not s.cmd: return
        while len(s.cmd) < 4: s.cmd.append(0)
        s.words.append(s.cmd[0] | s.cmd[1] << 8 | s.cmd[2] << 16 | s.cmd[3] << 24); s.words += [p & 0xFFFFFFFF for p in s.par]; s.cmd, s.par = [], []
    def done(s): s.flush(); return [len(s.words)] + s.words


def strips(tri):
    """tri: (m,3) kose kimligi (tum ozellikleri ayni olan kose ayni kimlik). Seritlere bol (sarma yonu korunur)"""
    m = len(tri); ed = {}
    for i, t in enumerate(tri):
        for k in range(3): ed.setdefault((t[k], t[(k + 1) % 3]), []).append(i)
    used = [False] * m; out = []
    nb = lambda i: sum(1 for k in range(3) for j in ed.get((tri[i][(k + 1) % 3], tri[i][k]), ()) if not used[j])
    def walk(i, k, mark):
        t = tri[i]; s = [t[k], t[(k + 1) % 3], t[(k + 2) % 3]]; seen = {i}; odd = 1
        while True:                                                    # siradaki ucgen: (s[-2], s[-1]) kenari; tekte ters
            e = (s[-1], s[-2]) if odd else (s[-2], s[-1])
            c = [j for j in ed.get(e, ()) if not used[j] and j not in seen]
            if not c: break
            j = c[0]; x = [v for v in tri[j] if v != e[0] and v != e[1]]
            if len(x) != 1: break
            s.append(x[0]); seen.add(j); odd ^= 1
        return s, seen
    left = set(range(m))
    while left:
        cand = sorted(left, key=nb)[:12]; best = None
        for i in cand:
            for k in range(3):
                s, seen = walk(i, k, False)
                if best is None or len(seen) > len(best[1]): best = (s, seen)
        out.append(best[0])
        for j in best[1]: used[j] = True
        left -= best[1]
    return out


def make_list(V, F, N, uv, sl, scale=4096):
    key, tri = {}, []
    f16 = lambda v: int(np.clip(round(v * scale), -32768, 32767)) & 0xFFFF
    n10 = lambda v: int(np.clip(round(v * 511), -511, 511)) & 0x3FF
    for f, n, u in zip(F, N, uv):
        t = []
        for k in range(3):
            p = V[f[k]]; q = (f16(p[0]) | f16(p[1]) << 16, f16(p[2]), n10(n[k][0]) | n10(n[k][1]) << 10 | n10(n[k][2]) << 20, int(round(u[k][0] * 16)) & 0xFFFF | (int(round(u[k][1] * 16)) & 0xFFFF) << 16, SLOT0 + int(sl[f[k]]))
            t.append(key.setdefault(q, len(key)))
        if len(set(t)) == 3: tri.append(tuple(t))
    K = list(key); D = DList(); st = strips(tri); last = [None] * 3; nv = 0
    for s in st:
        D.add(C_BEGIN, 2 if len(s) > 3 else 0)
        for v in s:
            xy, z, n, t, m = K[v]
            if m != last[0]: D.add(C_REST, m); last[0] = m; last[1] = None
            if t != last[2]: D.add(C_TEX, t); last[2] = t
            if n != last[1]: D.add(C_NORM, n); last[1] = n
            D.add(C_V16, xy, z); nv += 1
    D.add(C_END); return D.done(), len(tri), nv, len(st)


# ------------------------------------------------------------------ onizleme (DS'e yakin: en yakin piksel doku, kose isigi)
def _raster(w, h, P, uv, col, tex, zb, out, idb, pid):
    import numba
    global _rr
    if "_rr" not in globals():
        @numba.njit(cache=True)
        def _rr(w, h, P, uv, col, tex, zb, out, idb, pid):
            for i in range(len(P)):
                x0, y0, z0 = P[i, 0]; x1, y1, z1 = P[i, 1]; x2, y2, z2 = P[i, 2]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                if ar >= 0: continue                                   # arka yuz atilir
                for y in range(max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1) + 1):
                    for x in range(max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1) + 1):
                        px, py = x + .5, y + .5; a = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / ar; b = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / ar; c = 1 - a - b
                        if a < 0 or b < 0 or c < 0: continue
                        iz = a / z0 + b / z1 + c / z2
                        if iz <= zb[y, x]: continue
                        a, b, c = a / z0 / iz, b / z1 / iz, c / z2 / iz
                        u = int(a * uv[i, 0, 0] + b * uv[i, 1, 0] + c * uv[i, 2, 0]); v = int(a * uv[i, 0, 1] + b * uv[i, 1, 1] + c * uv[i, 2, 1]); u = min(max(u, 0), tex.shape[1] - 1); v = min(max(v, 0), tex.shape[0] - 1)
                        zb[y, x] = iz; idb[y, x] = pid
                        for q in range(3): out[y, x, q] = tex[v, u, q] * (a * col[i, 0, q] + b * col[i, 1, q] + c * col[i, 2, q])
    _rr(w, h, P, uv, col, tex, zb, out, idb, pid)


L_DIR = np.array([-.50, .62, .60]); L_DIR /= np.linalg.norm(L_DIR); R_DIR = np.array([.75, .35, -.55]); R_DIR /= np.linalg.norm(R_DIR)
L_COL, R_COL, AMB = np.array([.58, .56, .52]), np.array([.30, .34, .42]), np.array([.50, .51, .55])


def shade(n): return np.clip(AMB + np.clip(n @ L_DIR, 0, 1)[..., None] * L_COL + np.clip(n @ R_DIR, 0, 1)[..., None] * R_COL, 0, 1)


def view(items, w, h, yaw=0, pitch=6, dist=9, look=1.5, f=2.1, bg=(92, 92, 108), zoom=1, outline=True, cx=0):
    """items: [(V, F, N, uv, tex)]"""
    out = np.zeros((h, w, 3)); out[:] = bg; zb = np.zeros((h, w)); idb = np.zeros((h, w), np.int64); a, p = math.radians(yaw), math.radians(pitch)
    R = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]]) @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    for k, (V, F, N, uv, tex) in enumerate(items):
        Q = (V - (cx, look, 0)) @ R.T; z = dist - Q[:, 2]; S = np.stack([w / 2 + Q[:, 0] * f * h / 2 / z * zoom, h / 2 - Q[:, 1] * f * h / 2 / z * zoom, z], -1); _raster(w, h, S[F], uv.astype(float), shade(N @ R.T), tex.astype(float), zb, out, idb, k + 1)
    if outline:
        e = np.zeros((h, w), bool)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): e |= (np.roll(np.roll(idb, dy, 0), dx, 1) == 0) & (idb > 0)
        out[e] = out[e] * .25
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
