"""Model okuyucular (obj2glb.py icin): hepsi (V koseler, T doku koord. [OBJ yonu: v yukari], yuzler [(v,t)x3, malzeme], dokular {malzeme: png})
 - .obj (+.mtl)            - .glb: iskeletsiz ya da iskeletli (dinlenme durusu), dugum donusumleri uygulanir
 - .py: kodla kurulan karakter (tools/charbuild.py) """
import os, io, json, struct, importlib.util
import numpy as np


def load_obj(src):
    d = os.path.dirname(src); V, T, faces, tex, cur, mat = [], [], [], {}, None, None
    for l in open(src[:-4] + ".mtl", errors="ignore"):
        q = l.split()
        if q and q[0] == "newmtl": cur = q[1]
        if q and q[0] == "map_Kd":
            fn = " ".join(q[1:]); fp = os.path.join(d, fn)
            if os.path.exists(fp): tex[cur] = open(fp, "rb").read()
    for l in open(src, errors="ignore"):
        q = l.split()
        if not q: continue
        if q[0] == "v": V.append(list(map(float, q[1:4])))
        elif q[0] == "vt": T.append(list(map(float, q[1:3])))
        elif q[0] == "usemtl": mat = q[1]
        elif q[0] == "f":
            ix = [(int(a.split("/")[0]) - 1, int(a.split("/")[1]) - 1) for a in q[1:]]
            for k in range(1, len(ix) - 1): faces.append((ix[0], ix[k], ix[k + 1], mat))
    return np.array(V), np.array(T), faces, tex


def load_glb(src):
    raw = open(src, "rb").read(); n = struct.unpack("<I", raw[12:16])[0]; J = json.loads(raw[20:20 + n]); BIN = raw[28 + n:]
    def acc(i):
        a = J["accessors"][i]; bv = J["bufferViews"][a["bufferView"]]
        dt = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; it = np.dtype(dt).itemsize
        return np.ndarray((a["count"], k), dt, BIN, bv.get("byteOffset", 0) + a.get("byteOffset", 0), (bv.get("byteStride", 0) or it * k, it)).astype(float)
    def mat(nd):
        if "matrix" in nd: return np.array(nd["matrix"]).reshape(4, 4).T
        T_ = np.array(nd.get("translation", (0, 0, 0)), float); x, y, z, w = nd.get("rotation", (0, 0, 0, 1)); S = np.array(nd.get("scale", (1, 1, 1)), float)
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M = np.eye(4); M[:3, :3] = R * S; M[:3, 3] = T_; return M
    par = {c: i for i, nd in enumerate(J["nodes"]) for c in nd.get("children", [])}
    def world(i): return (world(par[i]) if i in par else np.eye(4)) @ mat(J["nodes"][i])
    V, T, faces, tex = [], [], [], {}
    for ni, nd in enumerate(J["nodes"]):
        if "mesh" not in nd: continue
        M = world(ni) if "skin" not in nd else world(par[ni]) if ni in par else np.eye(4)
        for pi, p in enumerate(J["meshes"][nd["mesh"]]["primitives"]):
            if p.get("mode", 4) != 4: continue
            P = acc(p["attributes"]["POSITION"]); P = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3]
            UV = acc(p["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in p["attributes"] else np.zeros((len(P), 2))
            I = acc(p["indices"]).astype(int).reshape(-1, 3)
            mt = J["materials"][p["material"]]; nm = (mt.get("name") or f"m{p['material']}").replace(" ", "_")
            ti = mt.get("pbrMetallicRoughness", {}).get("baseColorTexture") or mt.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {}).get("diffuseTexture")
            if ti is not None and nm not in tex:
                bv = J["bufferViews"][J["images"][J["textures"][ti["index"]]["source"]]["bufferView"]]
                tex[nm] = BIN[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
            elif nm not in tex:                                       # dokusuz: duz renk
                from PIL import Image
                c = [int(255 * x) for x in mt.get("pbrMetallicRoughness", {}).get("baseColorFactor", (1, 1, 1, 1))]
                b = io.BytesIO(); Image.new("RGBA", (2, 2), tuple(c)).save(b, "PNG"); tex[nm] = b.getvalue()
            o = len(V); V += P.tolist(); T += [(u, 1 - v) for u, v in UV]
            faces += [((o + a, o + a), (o + b, o + b), (o + c, o + c), nm) for a, b, c in I]
    return np.array(V), np.array(T), faces, tex


def load(src, RG=None):
    if src.endswith(".py"):
        spec = importlib.util.spec_from_file_location("ch", src); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
        import charbuild; V, T, F, tex = charbuild.build(M)
        if RG is not None and hasattr(RG, "prep"): V, T, F, tex = RG.prep(V, T, F, tex)
        return V, T, F, tex
    if src.endswith(".dae") and RG is not None and hasattr(RG, "load_src"): V, T, F, tex = RG.load_src(src)     # Collada: karakter dosyasi birlestirir
    else: V, T, F, tex = load_glb(src) if src.endswith(".glb") else load_obj(src)
    if RG is not None and hasattr(RG, "prep"): V, T, F, tex = RG.prep(V, T, F, tex)     # karaktere ozel: yon, olcek, renk degisimi
    if RG is not None and getattr(RG, "DECIMATE", 0) and len(F) > RG.DECIMATE:
        n0 = len(F); V, T, F = decimate(V, T, F, RG.DECIMATE, getattr(RG, "KEEP", ()), floor=getattr(RG, "FLOOR", .45)); print("sadelesti", n0, "->", len(F))
    return V, T, F, tex


def decimate(V, T, F, target, keep=(), seam_w=1e3, floor=.45, loose=()):
    """Garland-Heckbert: kenar daraltma (bir uc otekine), doku dikisleri, malzeme sinirlari ve acik kenarlar korunur.
    keep: daraltilmayacak malzemeler (ornegin yuz)."""
    import heapq
    V = np.asarray(V, float).copy(); key, rem = {}, []                 # ayni yerdeki koseler birlesir (acik kenar sanilmasin)
    for i, p in enumerate(np.round(V, 5)): rem.append(key.setdefault(tuple(p), i))
    F = [[(rem[a], ta), (rem[b], tb), (rem[c], tc), m] for (a, ta), (b, tb), (c, tc), m in F]; nv = len(V)
    alive = [True] * len(F); vf = [set() for _ in range(nv)]
    for i, f in enumerate(F):
        for c in f[:3]: vf[c[0]].add(i)
    def plane(f):
        a, b, c = V[f[0][0]], V[f[1][0]], V[f[2][0]]; n = np.cross(b - a, c - a); l = np.linalg.norm(n)
        if l < 1e-12: return None, 0
        n /= l; return np.r_[n, -n @ a], l
    Q = np.zeros((nv, 4, 4))
    for f in F:
        p, l = plane(f)
        if p is not None:
            for c in f[:3]: Q[c[0]] += np.outer(p, p) * l
    # kilitli koseler: birden cok doku koordinati/malzeme, acik kenar, korunan malzeme
    lock = np.zeros(nv, bool); bnd = np.zeros(nv, bool); uvs = [set() for _ in range(nv)]; ecount = {}
    for f in F:
        for c in f[:3]: uvs[c[0]].add((0 if f[3] in loose else c[1], f[3]))          # loose: dikisler serbest (renk kose basina zaten)
        for k in range(3):
            e = tuple(sorted((f[k][0], f[(k + 1) % 3][0]))); ecount[e] = ecount.get(e, 0) + 1
        if f[3] in keep:
            for c in f[:3]: lock[c[0]] = True
    for i in range(nv):
        if len(uvs[i]) > 1: lock[i] = True
    for e, n in ecount.items():
        if n != 2:
            for v_ in e:
                if not all(F[i][3] in loose for i in vf[v_]): lock[v_] = True
                else: bnd[v_] = True
    def cost(a, b):                                                   # a -> b
        if lock[a] or (bnd[a] and not bnd[b]): return None
        q = Q[a] + Q[b]; p = np.r_[V[b], 1]; return float(p @ q @ p) + (float(np.sum((V[a] - V[b]) ** 2)) * 4 if bnd[a] else 0)
    heap = []
    for e in ecount:
        for a, b in (e, e[::-1]):
            c = cost(a, b)
            if c is not None: heapq.heappush(heap, (c, a, b))
    live = sum(alive); dead = [False] * nv
    mc = {}; [mc.__setitem__(f[3], mc.get(f[3], 0) + 1) for f in F]
    mfloor = {m: min(n, max(6, int(n * floor))) for m, n in mc.items()}        # kucuk parcalar yok olmasin
    while live > target and heap:
        c, a, b = heapq.heappop(heap)
        if dead[a] or dead[b]: continue
        cc = cost(a, b)
        if cc is None or abs(cc - c) > 1e-12 * (1 + abs(c)): continue
        shared = [i for i in vf[a] if alive[i] and any(x[0] == b for x in F[i][:3])]
        if not shared: continue
        nb_a = {x[0] for i in vf[a] if alive[i] for x in F[i][:3]} - {a}; nb_b = {x[0] for i in vf[b] if alive[i] for x in F[i][:3]} - {b}
        if len(nb_a & nb_b) > 2: continue                             # cokme (manifold disi) olmasin
        tb = next(x[1] for x in F[shared[0]][:3] if x[0] == b)
        ok = True
        for i in vf[a]:                                               # ters donen ucgen yok
            if not alive[i] or i in shared: continue
            f = F[i]; P0 = [V[x[0]] for x in f[:3]]; P1 = [V[b] if x[0] == a else V[x[0]] for x in f[:3]]
            n0 = np.cross(P0[1] - P0[0], P0[2] - P0[0]); n1 = np.cross(P1[1] - P1[0], P1[2] - P1[0])
            if n0 @ n1 <= 0.2 * np.linalg.norm(n0) * np.linalg.norm(n1): ok = False; break
        if not ok: continue
        if any(mc[F[i][3]] - sum(1 for j in shared if F[j][3] == F[i][3]) < mfloor[F[i][3]] for i in shared): continue
        for i in shared: alive[i] = False; live -= 1; mc[F[i][3]] -= 1
        for i in list(vf[a]):
            if not alive[i]: continue
            F[i] = [(b, tb) if x[0] == a else x for x in F[i][:3]] + [F[i][3]]; vf[b].add(i)
        dead[a] = True; Q[b] += Q[a]
        for x in nb_a | nb_b:
            if x == b or dead[x]: continue
            for p_, q_ in ((x, b), (b, x)):
                cc = cost(p_, q_)
                if cc is not None: heapq.heappush(heap, (cc, p_, q_))
    F = [tuple(f) for f, al in zip(F, alive) if al]
    return V, T, [((f[0][0], f[0][1]), (f[1][0], f[1][1]), (f[2][0], f[2][1]), f[3]) for f in F]
