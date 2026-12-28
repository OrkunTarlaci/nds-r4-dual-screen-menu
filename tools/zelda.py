"""Zelda sahnelerinin kaynaklari (cast.py icin): sahildeki Link (Phantom Hourglass), makinist Link ve Ruh Treni (Spirit Tracks).
Link'lerin asil GLB dosyalari artik yok / kose renkli hale getirilmis: geometri, kemik ve klipler eski dizinlerden
(tools/_src/*.h) okunur, icine islenmis isik geri alinir, renkler gercek dokuya aktarilir. Tren: 56 bin ucgenlik ham hali."""
import re, os, math
import numpy as np
from chartex import *
from castsrc import _find

L1 = np.array([-0.45, 0.75, 0.60]); L1 /= np.linalg.norm(L1)


class Colored(Mesh):
    """doku yerine kose rengi tasiyan kaynak: CC (m,3,3)"""
    def __init__(s, V, F, CC): super().__init__(V, F, np.zeros((len(F), 3, 2)), np.zeros(len(F), int), [np.full((2, 2, 4), 255.)], ["renk"]); s.CC = np.asarray(CC, float)


def _hdr(fn): t = open(_find(fn), encoding="utf-8").read(); return lambda nm: np.array([int(x) for x in re.findall(r"-?\d+", re.search(r" " + nm + r"(?:\[\w*\])+ = \{(.*?)\};", t, re.S).group(1))]), t


def _unlit(c, n):                                                      # glbtex.toon tersine
    t = np.clip((n @ L1 + .02) / .30, 0, 1); t = t * t * (3 - 2 * t); k = .70 + .34 * t + .06 * np.maximum(n[..., 1], 0); return np.clip(c / k[..., None], 0, 255)


def linkhdr(fn, p, target, sword=False):
    """donus: Colored kaynak, sade (V, F), kose agirliklari W, klipler [(ad, kare matrisleri, fps, dongu)]"""
    A, t = _hdr(fn); q = p.lower(); nt = int(re.search(rf"{p}_NT (\d+)", t).group(1)); nb = int(re.search(rf"{p}_NB (\d+)", t).group(1))
    v = A(q + "V").reshape(-1, 4); I = A(q + "I").reshape(-1, 3); c = A(q + "C").reshape(-1, 3); sl = slice(nt, None) if sword else slice(0, nt); I, c = I[sl], c[sl]
    V = v[:, :3] / 2048.; m = v[:, 3]; W = np.zeros((len(V), nb)); w = (m >> 10) / 16.; W[np.arange(len(V)), m & 31] += 1 - w; W[np.arange(len(V)), m >> 5 & 31] += w
    CC = np.stack([c & 31, c >> 5 & 31, c >> 10 & 31], -1) * 255 / 31.; fn_ = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]); ar = np.linalg.norm(fn_, axis=1); ok = ar > 1e-9; I, CC, fn_ = I[ok], CC[ok], fn_[ok] / ar[ok, None]
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector      # eski veride ters donuk yuzler var: disariya acik taraf on yuzdur
    R = RayMeshIntersector(trimesh.Trimesh(V, I, process=False)); cen = V[I].mean(1); sc_ = np.zeros(len(I)); k = 60; z_ = 1 - (np.arange(k) + .5) / k * 2; th = np.arange(k) * 2.39996; D_ = np.c_[np.sqrt(1 - z_ * z_) * np.cos(th), np.sqrt(1 - z_ * z_) * np.sin(th), z_]
    for d in D_: s_ = np.sign(fn_ @ d); sc_ += s_ * ~R.intersects_any(cen + d * .012, np.tile(d, (len(cen), 1))) * np.abs(fn_ @ d)
    fl = sc_ < 0; I[fl] = I[fl][:, ::-1]; CC[fl] = CC[fl][:, ::-1]; fn_[fl] *= -1
    N = normals(V, I, 80); src = Colored(V, I, _unlit(CC, N))
    clips = [(nm, A(f"{q}_{nm}").reshape(-1, nb, 12), fps, lp) for nm, fps, lp in ((a, int(b), int(d)) for a, b, d in re.findall(rf"\{{ {q}_(\w+), \d+, (\d+), (\d) \}}", t))]
    if sword: return src, (V, I), W, clips
    # yuz cikartmalari (tabanin hemen ustundeki ince katman) geometriden cikar; renkleri kaynakta kalir
    R = RayMeshIntersector(trimesh.Trimesh(V, I, process=False)); cen = V[I].mean(1); loc, ri, tr = R.intersects_location(cen - fn_ * .0008, -fn_, multiple_hits=False)
    d = np.linalg.norm(loc - cen[ri], axis=1); dec = np.zeros(len(I), bool); dec[ri[(d < .02) & ((fn_[ri] * fn_[tr]).sum(1) > .8)]] = True
    g = Mesh(V, I[~dec], np.zeros((sum(~dec), 3, 2)), np.zeros(sum(~dec), int), src.tex, src.names, W).weld(3); print(fn, "ucgen", len(I), "cikartma", dec.sum(), "taban", len(g.F))
    Vs, Fs = simplify(g, target); from scipy.spatial import cKDTree; u = np.unique(g.F); Ws = g.W[u][cKDTree(g.V[u]).query(Vs)[1]]
    return src, (Vs, Fs), Ws, clips


def _qem(V, F, target):
    """tek parcayi sadelestir (pymeshlab: kenar ve duzlem korumali)"""
    import pymeshlab as ml
    u = np.unique(F); inv = np.zeros(len(V), int); inv[u] = np.arange(len(u)); v, f = V[u], inv[F]
    if len(f) <= target: return v, f
    ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(v, f)); ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(target), qualitythr=.35, preserveboundary=True, boundaryweight=1., preservenormal=True, optimalplacement=True, planarquadric=True, planarweight=.0005)
    m = ms.current_mesh(); return m.vertex_matrix(), m.face_matrix().astype(int)


def _visible(V, F, fn, yaws=(-172, -155, -140, -126, -112, -98, -84, -70), els=(0, 8, 18, 32)):
    """sahnenin baktigi yonlerin (yan ve arka) en az birinden gorunen ucgenler"""
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
    R = RayMeshIntersector(trimesh.Trimesh(V, F, process=False)); vis = np.zeros(len(F), bool); T = V[F]; g = [(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)]
    for yaw in yaws:
        for el in els:
            a, b = np.radians(yaw), np.radians(el); d = np.array([-np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)])
            for w in g:
                f = np.nonzero(~vis & (fn @ d > .02))[0]; w3 = (np.array(w) + .15) / (6.45); o = np.einsum("k,fkc->fc", w3, T[f]) + fn[f] * .002
                if len(f): vis[f[~R.intersects_any(o, np.tile(d, (len(f), 1)))]] = True
    return vis


def train(target=900):
    """tren + top vagonu. Donus: kaynak, (V, F), kose basina kemik, tekerlekler [(grup, merkez, yaricap)]"""
    z = np.load(_find("train_raw.npz")); P, C, N = z["P"], z["C"], z["N"]; A, _ = _hdr("spirit_train.h"); wh = A("tWheel").reshape(-1, 5) / 1024.
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    def weld(T): _, i, inv = np.unique(np.round(T.reshape(-1, 3) / 1e-4).astype(np.int64), axis=0, return_index=True, return_inverse=True); return T.reshape(-1, 3)[i], inv.reshape(-1, 3)
    out = []
    for gi, (ms, yaw) in enumerate((([4, 3], 16.6), ([0], None))):
        s = np.isin(N, ms); T, cc = P[s], C[s]
        if yaw is None:                                                # yon: buyuk tekerleklerin merkezleri
            V, F = weld(T); r = np.r_[F[:, 0], F[:, 1]]; q = np.r_[F[:, 1], F[:, 2]]; lab = connected_components(coo_matrix((np.ones(len(r)), (r, q)), shape=(len(V),) * 2), directed=False)[1][F[:, 0]]; cs = []
            for k in np.unique(lab):
                x = T[lab == k].reshape(-1, 3); e = np.ptp(x, 0); c = (x.min(0) + x.max(0)) / 2
                if c[1] < .75 and e[1] > .6 and (lab == k).sum() >= 200: cs.append(c[[0, 2]])
            d = np.array(cs); d = d - d.mean(0); ev = np.linalg.eigh(d.T @ d)[1][:, -1]; a = np.arctan2(ev[0], ev[1]); a = a - np.pi if a > np.pi / 2 else a + np.pi if a < -np.pi / 2 else a
        else: a = np.radians(yaw)
        V, _ = weld(T); pv = V.mean(0); ca, sa = np.cos(-a), np.sin(-a); T = (T - pv) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]).T + pv; T[..., 0] -= (T[..., 0].min() + T[..., 0].max()) / 2; out.append((T, cc))
    # tekerlekler: merkezi ve yaricapi tutan parcalar
    TR = np.concatenate([o[0] for o in out]); CO = np.concatenate([o[1] for o in out]); GR = np.concatenate([np.full(len(o[0]), i) for i, o in enumerate(out)]); V, F = weld(TR)
    r = np.r_[F[:, 0], F[:, 1]]; q = np.r_[F[:, 1], F[:, 2]]; lab = connected_components(coo_matrix((np.ones(len(r)), (r, q)), shape=(len(V),) * 2), directed=False)[1][F[:, 0]]; WH = np.full(len(F), -1)
    lo = np.full((lab.max() + 1, 3), 9.); hi = -lo; np.minimum.at(lo, lab, TR.min(1)); np.maximum.at(hi, lab, TR.max(1)); cc = (lo + hi) / 2; ex = hi - lo
    for w, (_, y, zz, rr, x) in enumerate(wh):
        m = (np.hypot(cc[:, 1] - y, cc[:, 2] - zz) < .3 * rr) & (np.abs(cc[:, 0] - x) < .2) & (ex[:, 1] < 2.1 * rr) & (ex[:, 2] < 2.1 * rr) & (ex[:, 0] < .5); WH[m[lab]] = w
    src = Colored(V, F, np.repeat(np.clip((CO - 128) * 1.08 + 134, 0, 255)[:, None], 3, 1)); GV, GF, GB = [], [], []; n = 0
    A = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1)
    # her parca ayri sadelesir (kapali yuzey bozulmaz); minik susler geometriden cikar, renkleri dokuya gecer
    ks = [k for k in np.unique(lab[WH < 0]) if A[lab == k].sum() / 2 > .55 and lo[k, 0] < 9 and hi[k, 0] > .05 or hi[k, 0] > .05 and (ex[k].max() > .42 and np.sort(ex[k])[0] > .16 and A[lab == k].sum() / 2 > .3)]; pw = {k: (A[lab == k].sum() / 2) ** .55 for k in ks}; big_ = max(ks, key=lambda k: A[lab == k].sum()); pw[big_] *= 2.1; bo_ = [k for k in ks if ex[k, 2] > 1.4 and ex[k, 1] > 1.3 and lo[k, 2] > .2]; pw.update({k: pw[k] * 1.9 for k in bo_}); tot = sum(pw.values())      # kabin: ince duvarlar daha cok ucgen ister
    for k in ks:
        q = lab == k; m = Mesh(V, F[q], np.zeros((q.sum(), 3, 2)), np.zeros(q.sum(), int), [], []); tg = max(20, int(target * 1.9 * pw[k] / tot)); v, f = _qem(V, F[q], tg)
        T = v[f]; fnn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); f = f[np.linalg.norm(fnn, axis=1) > 1e-6]; GV.append(v); GF.append(f + n); GB.append(np.full(len(v), GR[q][0])); n += len(v)
    print("parcalar", [(int(tg_), len(f_)) for tg_, f_ in zip([target * 1.9 * pw[k] / tot for k in ks], GF)])
    for w, (g, y, zz, rr, x) in enumerate(wh):                          # yeni tekerlek: 12 kenarli disk + bant; teller dokudadir
        if x < .1: continue
        if not (WH == w).any(): print('BOS', w, wh[w].round(2), [(cc[k].round(2).tolist(), ex[k].round(2).tolist()) for k in np.nonzero(np.hypot(cc[:, 1] - y, cc[:, 2] - zz) < .2)[0]][:8]); continue
        T = TR[WH == w].reshape(-1, 3); x1, x0 = T[:, 0].max(), T[:, 0].min(); a = np.arange(12) * np.pi / 6; o = np.c_[np.sin(a), np.cos(a)] * rr
        v = np.r_[[[x1, y, zz]], np.c_[np.full(12, x1), y + o[:, 0], zz + o[:, 1]], np.c_[np.full(12, x0), y + o[:, 0], zz + o[:, 1]]]; f = []
        for i in range(12): j = (i + 1) % 12; f += [(0, 1 + j, 1 + i), (1 + i, 1 + j, 13 + j), (1 + i, 13 + j, 13 + i)]
        f = np.array(f); fnn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); c = v[f].mean(1) - np.array([(x0 + x1) / 2, y, zz]); bad = (fnn * c).sum(1) < 0; f[bad] = f[bad][:, ::-1]
        GV.append(v); GF.append(f + n); GB.append(np.full(25, 2 + w)); n += 25
    GV, GF, GB = np.concatenate(GV), np.concatenate(GF), np.concatenate(GB); T = GV[GF]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12; vis = _visible(GV, GF, fn)
    print("tren: parca", len(ks), "sade", len(GF), "gorunen", vis.sum()); GF = GF[vis]; u = np.unique(GF); inv = np.zeros(len(GV), int); inv[u] = np.arange(len(u)); return src, (GV[u], inv[GF]), GB[u], wh


# ------------------------------------------------------------------ cast.py icin hazir karakter
class Fixed:
    def __init__(s, bones, par, at): s.bones, s.par, s.at = bones, par, at


def _finish(c, name, src, V, F, W, rig, clips, rw, rh, big, ao=.5, crease=62, cmap=None):
    N = normals(V, F, crease); uv = unwrap(V, F, N, big, rw, rh); img, mask = bake(src, V, F, N, uv, rw, rh, False, ao=ao, reach=.12, ground=False, cmap=cmap); sl, idx = slots(W, rig.bones, V, F)
    return dict(name=name, c=c, V=V, F=F, N=N, uv=uv, img=img, mask=mask, rig=rig, slots=sl, sl=idx, clips=clips)


def _wheels(V, F, b, wh):
    """tekerlek yuzune jant, tel ve gobek boyar"""
    face = [(w, V[b == 2 + w][:, 0].max()) for w in range(len(wh)) if (b == 2 + w).any()]
    def paint(C, P, nm):
        C = C.copy()
        for w, x1 in face:
            _, y, z, r, _ = wh[w]; d = np.hypot(P[:, 1] - y, P[:, 2] - z) / r; x0 = V[b == 2 + w][:, 0].min(); m = (P[:, 0] > x0 - 1e-3) & (P[:, 0] < x1 + 1e-3) & (((np.abs(P[:, 0] - x1) < 2e-3) & (d < 1.001)) | (np.abs(d - 1) < .04)); a = np.arctan2(P[:, 1] - y, P[:, 2] - z)
            n = 8 if r > .4 else 6; sp = np.abs((a * n / (2 * np.pi)) % 1 - .5) * 2 * np.pi / n * d; col = np.full((len(P), 3), (52, 36, 32.)); col[(sp < .085)] = (150, 100, 66); col[d > .76] = (166, 110, 70); col[d > .92] = (118, 76, 52); col[d < .30] = (240, 180, 62); col[d < .13] = (150, 92, 40); C[m] = col[m]
        return C
    return paint


def make(c, name, rw, rh):
    if name == "train":
        src, (V, F), b, wh = train(c.target); nb = 2 + len(wh); bones = ["head", "wagon"] + [f"w{i}" for i in range(len(wh))]; rig = Fixed(bones, {k: None for k in bones}, {"head": np.zeros(3)})
        fr = np.zeros((1, nb, 3, 4)); fr[..., :3] = np.eye(3); return _finish(c, name, src, V, F, np.eye(nb)[b], rig, [("dur", 1., True, fr)], rw, rh, np.where(b[F[:, 0]] == 1, .8, 1.), ao=.45, crease=40, cmap=_wheels(V, F, b, wh))
    fn, p = (("link_st.h", "E") if name == "engineer" else ("link_ph.h", "L")); sword = name == "sword"; src, (V, F), W, cl = linkhdr(fn, p, c.target or 0, sword); _, t = _hdr(fn)
    D = lambda k: np.array([int(re.search(rf"#define {p}_{k}_{a} (-?\d+)", t).group(1)) for a in "XYZ"]) / 2048.; nb = W.shape[1]; hd = int(re.search(rf"{p}_HEAD (\d+)", t).group(1))
    if sword:                                                          # tek kemik (el): sahne kodu elin matrisini koyar
        u = np.unique(F); inv = np.full(len(V), -1); inv[u] = np.arange(len(u)); V, F = V[u], inv[F]; rig = Fixed(["head", "x"], {"head": None, "x": None}, {"head": np.zeros(3)}); fr = np.zeros((1, 2, 3, 4)); fr[..., :3] = np.eye(3)
        return _finish(c, name, src, V, F, np.eye(2)[np.zeros(len(V), int)], rig, [("dur", 1., True, fr)], rw, rh, np.ones(len(F)), ao=0)
    sub = re.search(rf"{p.lower()}HeadSub\[\w+\] = \{{([\d,]+)", t).group(1).split(","); bones = [f"b{i}" for i in range(nb)]; bones[hd] = "head"; par = {b: ("head" if sub[i] == "1" and i != hd else None) for i, b in enumerate(bones)}
    rig = Fixed(bones, par, {"head": D("HEAD")}); c.eye = tuple(D("EYE")); clips = []
    for nm, m, fps, lp in cl:
        if nm in ("jump", "land"): continue
        fr = np.zeros((len(m), nb, 3, 4)); fr[..., :3] = np.transpose(m[..., :9].reshape(len(m), nb, 3, 3), (0, 1, 3, 2)) / 4096.; fr[..., 3] = m[..., 9:] / 2048.; clips.append((nm, (len(m) - (not lp)) / fps, bool(lp), fr))
    hw = np.isin(W.argmax(1), [i for i in range(nb) if sub[i] == "1"])[F].mean(1) > .5; cen = V[F].mean(1); face = hw & (cen[:, 2] > D("EYE")[2] * .45) & (cen[:, 1] < D("EYE")[1] + .45)
    return _finish(c, name, src, V, F, W, rig, clips, rw, rh, np.where(face, 2.1, np.where(hw, 1.35, 1.)))
