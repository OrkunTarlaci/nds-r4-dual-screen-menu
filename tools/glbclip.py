"""Hazir GLB karakteri: dosyanin kendi agi, dokusu, iskeleti ve kendi animasyonlari DS sahnesine tasinir (yeni hareket uydurulmaz).
Cok kemikli iskelet, tutulan kemiklere (en yakin ust) indirgenir. Kullanan: cast.py (Pokemon Black 2 sahnesi)."""
import io, json, struct
import numpy as np
from PIL import Image
from chartex import Mesh

CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
def qmat(q):
    x, y, z, w = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0); return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


class Glb:
    def __init__(s, path):
        d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; s.J = json.loads(d[20:20 + n]); s.B = d[28 + n:]; J = s.J; s.nodes = J["nodes"]; s.par = {c: i for i, x in enumerate(s.nodes) for c in x.get("children", [])}
        s.joints = J["skins"][0]["joints"]; s.ibm = np.transpose(s.acc(J["skins"][0]["inverseBindMatrices"]).reshape(-1, 4, 4), (0, 2, 1)); s.jn = [s.nodes[j].get("name", "") for j in s.joints]
    def acc(s, i):
        a = s.J["accessors"][i]; v = s.J["bufferViews"][a["bufferView"]]; t = np.dtype(CT[a["componentType"]]); c = NC[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride", 0) or t.itemsize * c
        r = np.ndarray((a["count"], c), t, s.B, o, (st, t.itemsize)).astype(float); return r / np.iinfo(t).max if a.get("normalized") else r
    def mesh(s, skip=()):
        """skip: atlanacak ag sirasi. Donus: Mesh (W: butun eklemler)"""
        J = s.J; V, F, UV, M, W, n = [], [], [], [], [], 0; tex, names = [], []
        for m in J["materials"]:
            p = m["pbrMetallicRoughness"]; t = p.get("baseColorTexture"); f = np.array(p.get("baseColorFactor", (1, 1, 1, 1))) ; names.append(m["name"])
            if t is None: tex.append(np.tile(f * 255, (4, 4, 1))); continue
            v = J["bufferViews"][J["images"][J["textures"][t["index"]]["source"]]["bufferView"]]; o = v.get("byteOffset", 0); tex.append(np.array(Image.open(io.BytesIO(s.B[o:o + v["byteLength"]])).convert("RGBA"), float) * f)
        for i, ms in enumerate(J["meshes"]):
            if i in skip: continue
            for p in ms["primitives"]:
                A = p["attributes"]; v = s.acc(A["POSITION"]); t = J["materials"][p["material"]]["pbrMetallicRoughness"].get("baseColorTexture", {}); uv = s.acc(A[f"TEXCOORD_{t.get('texCoord', 0)}"]); x = t.get("extensions", {}).get("KHR_texture_transform", {}); r = x.get("rotation", 0); c, d = np.cos(r), np.sin(r)
                uv = uv * x.get("scale", (1, 1)); uv = np.c_[uv[:, 0] * c + uv[:, 1] * d, -uv[:, 0] * d + uv[:, 1] * c] + x.get("offset", (0, 0)); f = s.acc(p["indices"]).astype(int).reshape(-1, 3); w = np.zeros((len(v), len(s.joints))); jj, ww = s.acc(A["JOINTS_0"]).astype(int), s.acc(A["WEIGHTS_0"])
                for k in range(4): np.add.at(w, (np.arange(len(v)), jj[:, k]), ww[:, k])
                V.append(v); F.append(f + n); UV.append(uv[f]); M.append(np.full(len(f), p["material"])); W.append(w); n += len(v)
        return Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(M), tex, names, np.concatenate(W))
    def clip(s, name, ts):
        """dosyadaki animasyon (ad parcasi) -> (zaman, eklem, 4x4) deri matrisleri; name None: durus"""
        an = next(a for a in s.J["animations"] if name in a["name"]) if name else dict(channels=[], samplers=[]); ch = {}; n = len(ts)
        for c in an["channels"]:
            sm = an["samplers"][c["sampler"]]; t, v = s.acc(sm["input"])[:, 0], s.acc(sm["output"]); 
            if sm.get("interpolation") == "CUBICSPLINE": v = v[1::3]
            i = np.clip(np.searchsorted(t, ts, "right") - 1, 0, max(len(t) - 2, 0)); j = np.minimum(i + 1, len(t) - 1); u = np.clip((ts - t[i]) / np.maximum(t[j] - t[i], 1e-6), 0, 1)[:, None]; a, b = v[i], v[j]
            if sm.get("interpolation") == "STEP": u = u * 0
            if c["target"]["path"] == "rotation": b = np.where((a * b).sum(1, keepdims=True) < 0, -b, b)
            ch[c["target"]["node"], c["target"]["path"]] = a * (1 - u) + b * u
        G = {}
        def world(i):
            if i in G: return G[i]
            x = s.nodes[i]; L = np.tile(np.eye(4), (n, 1, 1))
            if "matrix" in x and not any((i, p) in ch for p in ("rotation", "translation", "scale")): L[:] = np.array(x["matrix"]).reshape(4, 4).T
            else:
                g = lambda p, d: ch.get((i, p), np.tile(np.array(x.get(p, d), float), (n, 1))); L[:, :3, :3] = qmat(g("rotation", (0, 0, 0, 1))) * g("scale", (1, 1, 1))[:, None, :]; L[:, :3, 3] = g("translation", (0, 0, 0))
            G[i] = world(s.par[i]) @ L if i in s.par else L; return G[i]
        return np.stack([world(j) @ s.ibm[k] for k, j in enumerate(s.joints)], 1)


class Bones:
    """tutulan kemikler; make()/build() icin iskelet arayuzu"""
    def __init__(s, g, keep, N, still=()):
        """keep: {kemik adi: dosyadaki eklem adi oneki}; N: ham konum -> sahne (4x4); still: ileri kaymasi silinecek klipler"""
        s.g, s.N, s.Ni, s.still = g, N, np.linalg.inv(N), still; s.bones = list(keep); idx = {b: next(i for i, n in enumerate(g.jn) if n.startswith(p)) for b, p in keep.items()}; s.k = [idx[b] for b in s.bones]
        inv = {g.joints[i]: b for b, i in idx.items()}; s.map = []
        def up(nd):
            while nd is not None:
                if nd in inv: return inv[nd]
                nd = g.par.get(nd)
            return s.bones[0]
        s.map = [s.bones.index(up(j)) for j in g.joints]; s.par = {b: None if up(g.par.get(g.joints[i])) == b else up(g.par.get(g.joints[i])) for b, i in idx.items()}
        s.at = {b: (N @ np.linalg.inv(g.ibm[i]))[:3, 3] for b, i in idx.items()}
    def weights(s, W): o = np.zeros((len(W), len(s.bones))); np.add.at(o.T, s.map, W.T); return o / np.maximum(o.sum(1, keepdims=True), 1e-9)
    def bake(s, fn, length, fps, loop):
        name, t0, t1 = fn; n = int(round(length * fps)) + (not loop); ts = t0 + (t1 - t0) * np.arange(n) / (n if loop else n - 1); M = s.N @ s.g.clip(name, ts)[:, s.k] @ s.Ni
        if name in s.still: h = M[:, 0, :3, 3]; M[:, :, 2, 3] -= (h[:, 2] - h[:, 2].mean())[:, None]
        return M[:, :, :3]


class Still:
    """animasyonsuz dosya: tek parca duran model"""
    def __init__(s, head): s.bones = ["hips", "head"]; s.par = {"hips": None, "head": "hips"}; s.at = {"hips": np.zeros(3), "head": np.array(head, float)}
    def bake(s, fn, length, fps, loop): return np.tile(np.eye(4)[:3], (2, 2, 1, 1))


def dense(path, R, carve=None, mid=260000, step=.022, eyes=((-.42, 1.98, .75), (.42, 2.52, 1.5))):
    """cok yogun, iskeletsiz ve tuylu GLB -> kose renkli ara ag (renk kaynagi) ve altindaki duzgun yuzey. R: eksen cevirme.
    Yuzey: noktalar hacme doldurulur, ince dikenler asindirilir, yumusatilip yeniden orulur (delik kalmaz). Sonuc saklanir."""
    import os; c = path + ".mid.npz"
    if not os.path.exists(c):
        import fast_simplification as fs; from chartex import sample; from scipy import ndimage as nd; from scipy.spatial import cKDTree; from skimage.measure import marching_cubes
        g = object.__new__(Glb); d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; J = g.J = json.loads(d[20:20 + n]); g.B = d[28 + n:]; V, F, C, U, o = [], [], [], [], 0
        x = J["materials"][0]; t = x.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {}).get("diffuseTexture") or x["pbrMetallicRoughness"]["baseColorTexture"]; b = J["bufferViews"][J["images"][J["textures"][t["index"]]["source"]]["bufferView"]]; k = b.get("byteOffset", 0)
        im = np.array(Image.open(io.BytesIO(g.B[k:k + b["byteLength"]])).convert("RGB"), float)
        for m in J["meshes"]:
            for p in m["primitives"]: A = p["attributes"]; v = g.acc(A["POSITION"]); V.append(v); U.append(g.acc(A["TEXCOORD_0"])); C.append(sample(im, U[-1])); F.append(g.acc(p["indices"]).astype(int).reshape(-1, 3) + o); o += len(v)
        V, F, C = R(np.concatenate(V)), np.concatenate(F), np.concatenate(C); lo, hi = V.min(0), V.max(0); V = (V - (0, lo[1], (lo[2] + hi[2]) / 2)) * 3 / (hi[1] - lo[1])
        m = Mesh(V, F, np.zeros((len(F), 3, 2)), np.zeros(len(F), int), [], []).weld(6); v, f = fs.simplify(m.V.astype(np.float32), m.F.astype(np.int32), target_count=mid, agg=3); vc = C[cKDTree(V).query(v, workers=4)[1]]
        U = np.concatenate(U); o = V.min(0) - 8 * step; T = V[F]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); rng = np.random.RandomState(1); ti = np.searchsorted(np.cumsum(ar) / ar.sum(), rng.rand(3000000)); r = np.sqrt(rng.rand(len(ti))); e = rng.rand(len(ti))
        P = np.concatenate([V, T[ti, 0] * (1 - r)[:, None] + T[ti, 1] * (r * (1 - e))[:, None] + T[ti, 2] * (r * e)[:, None]]); q = ((P - o) / step).astype(int); G = np.zeros(q.max(0) + 9, bool); G[tuple(q.T)] = True
        shell = G
        for it in (1, 2, 3, 5, 7):                                      # kabuktaki acikliklar kapanana dek
            X = np.pad(shell, 10); X = nd.binary_fill_holes(nd.binary_dilation(X, iterations=it)); G = nd.binary_erosion(X, iterations=it)[10:-10, 10:-10, 10:-10] | shell; print("dolgu", it, int(shell.sum()), int(G.sum()))
            if G.sum() > 2.5 * shell.sum(): break
        def fine_of(box):                                               # secilen kutudaki yuzeyden sik nokta + dosyanin kendi dokusu
            a, b = np.array(box[0]), np.array(box[1]); cc = T.mean(1); t = np.nonzero(((cc > a) & (cc < b)).all(1))[0]; w = ar[t]; j = t[np.searchsorted(np.cumsum(w) / w.sum(), rng.rand(500000)).clip(0, len(t) - 1)]; r = np.sqrt(rng.rand(len(j)))[:, None]; e = rng.rand(len(j))[:, None]; k = np.stack([1 - r, r * (1 - e), r * e], 1)
            return (T[j] * k).sum(1), sample(im, (U[F[j]] * k).sum(1))
        EP, EC = fine_of(eyes)
        B = nd.binary_opening(G, nd.generate_binary_structure(3, 1), iterations=3); soft = nd.gaussian_filter(B.astype(float), 2.2); fine = nd.gaussian_filter(G.astype(float), 1.0)
        # tuysuz yerler (ten, kravat, goz) ince, kurk kalin yumusatilir
        L = np.zeros(G.shape); w = np.zeros(G.shape); iv = np.minimum(((V - o) / step).astype(int), np.array(G.shape) - 1); furry = (C.sum(1) < 260) & (C[:, 0] > C[:, 2] * 1.5); np.add.at(L, tuple(iv.T), ~furry * 1.); np.add.at(w, tuple(iv.T), 1.); k = nd.gaussian_filter(L, 3) / np.maximum(nd.gaussian_filter(w, 3), 1e-6); k = np.clip(k * 1.6 - .3, 0, 1)
        D = fine * k + soft * (1 - k)
        if carve:
            q = np.nonzero(D > .15); D[tuple(a[carve(np.stack(q, 1) * step + o + step / 2)] for a in q)] = 0; D = nd.gaussian_filter(D, .8)
            # bosluk acilinca koltuk altinda kalan ince kirpintilar atilir
            g = np.meshgrid(*[np.arange(n) * step + a for n, a in zip(D.shape, o)], indexing="ij", sparse=True); box = (np.abs(g[0]) > .35) & (np.abs(g[0]) < 1.3) & (g[1] > .5) & (g[1] < 1.95) & (g[2] > -.9) & (g[2] < .7)
            thick = nd.binary_dilation(nd.binary_opening(D > .5, nd.generate_binary_structure(3, 1), iterations=4), iterations=1); D[box & ~thick] = 0; D = nd.gaussian_filter(D, .7)
        # kravat ince: asinmada kaybolur, dosyadaki noktalarindan geri konur
        q = (((C[:, 0] > 110) & (C[:, 1] < 60) & (C[:, 2] < 60)) | ((C[:, 0] > 170) & (C[:, 1] > 130) & (C[:, 2] < 90))) & (np.abs(V[:, 0]) < .36) & (V[:, 1] < 1.5) & (V[:, 2] > .3) & (V[:, 2] < .56); K = np.zeros(G.shape, bool); K[tuple(iv[q].T)] = True; D = np.maximum(D, nd.gaussian_filter(nd.binary_closing(nd.binary_dilation(K, iterations=2), iterations=3).astype(float), .9)); sv, sf, _, _ = marching_cubes(D, .5); lab, cnt = _comp(sf, len(sv)); sf = sf[lab[sf[:, 0]] == cnt]; sv = sv * step + o + step / 2; T = sv[sf]; vol = np.einsum("ij,ij->i", np.cross(T[:, 0], T[:, 1]), T[:, 2]).sum(); np.savez(c, v=v, f=f, vc=vc, sv=sv, sf=sf if vol > 0 else sf[:, ::-1], ep=EP, ec=EC)
    z = np.load(c); f = z["f"].astype(int); m = Mesh(z["v"], f, np.full((len(f), 3, 2), .5), np.zeros(len(f), int), [np.full((4, 4, 4), 255.)], ["m"]); m.CC = z["vc"][f]; m.eye = (z["ep"], z["ec"]); return m, z["sv"].astype(float), z["sf"].astype(int)
def _comp(F, n):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = np.r_[F[:, :2], F[:, 1:]]; lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)[1]; return lab, np.bincount(lab).argmax()
