"""Reads ANY glTF/GLB file and turns it into an animated DS character (used by add_model.py).

Three cases, chosen automatically:
  A  the file has animations      -> they are played (idle / run / act / act2 are picked by name)
  B  skeleton, but no animations  -> movements are written on the file's own skeleton
  C  no skeleton at all           -> a simple skeleton is added (whole body, or "biped" with arms and legs)
Missing movements are always filled in, so every model ends up animated."""
import base64, io, json, math, os, re, struct
import numpy as np
from PIL import Image
import glbclip
from glbclip import CT, NC, qmat
from chartex import Mesh
from charrig import seq, add, over, osc, win, eul, rx, ry, rz

MAX_BONES = 22                                                          # the menu allows 24
IDLE = r"idle|wait|stand|breath|default|rest|stay|loop"
RUN = (r"run|gallop|sprint|dash", r"walk|move|swim|fly|flap|hover|drive")
ACT = (r"roar", r"special|skill|attack", r"punch|slash|shoot|dance|taunt", r"happy|win|victory|cheer|wave|emote|greet|spin", r"jump|act")
BAD = r"death|die|dead|sleep|bind|t-?pose|a-?pose|damage|faint"


class Any(glbclip.Glb):
    def __init__(s, path):
        d = open(path, "rb").read(); s.dir = os.path.dirname(os.path.abspath(path))
        if d[:4] == b"glTF":
            n = struct.unpack("<I", d[12:16])[0]; J = json.loads(d[20:20 + n]); s.B = d[28 + n:]
        else: J = json.loads(d); s.B = b""
        s.J = J; need = set(J.get("extensionsRequired", [])) & {"KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_texture_basisu"}
        if need: raise SystemExit(f"This file is compressed ({', '.join(need)}). Open it in Blender and export it again as .glb with compression turned OFF.")
        s.buf = [s._uri(b["uri"]) if "uri" in b else s.B for b in J.get("buffers", [])]
        s.nodes = J.get("nodes", []); s.par = {c: i for i, x in enumerate(s.nodes) for c in x.get("children", [])}
        s.anims = [(a.get("name") or f"animation_{i}", s._len(a)) for i, a in enumerate(J.get("animations", []))]
        s.ent = []; s.skinent = {}                                      # every "joint": (node, inverse bind matrix)
        for k, sk in enumerate(J.get("skins", [])):
            I = np.transpose(s.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4), (0, 2, 1)) if "inverseBindMatrices" in sk else np.tile(np.eye(4), (len(sk["joints"]), 1, 1))
            s.skinent[k] = len(s.ent); s.ent += [(j, I[i]) for i, j in enumerate(sk["joints"])]

    def _uri(s, u):
        if u.startswith("data:"): return base64.b64decode(u.split(",", 1)[1])
        from urllib.parse import unquote
        p = os.path.abspath(os.path.join(s.dir, unquote(u)))
        if os.path.commonpath([p, s.dir]) != s.dir: raise SystemExit("The file points outside its own folder: " + u)
        return open(p, "rb").read()

    def acc(s, i):
        a = s.J["accessors"][i]; t = np.dtype(CT[a["componentType"]]); c = NC.get(a["type"], 4); n = a["count"]
        def rd(view, off, t, c, n):
            v = s.J["bufferViews"][view]; return np.ndarray((n, c), t, s.buf[v["buffer"]], v.get("byteOffset", 0) + off, (v.get("byteStride", 0) or t.itemsize * c, t.itemsize)).astype(float)
        r = rd(a["bufferView"], a.get("byteOffset", 0), t, c, n) if "bufferView" in a else np.zeros((n, c))
        if "sparse" in a:
            q = a["sparse"]; ix = rd(q["indices"]["bufferView"], q["indices"].get("byteOffset", 0), np.dtype(CT[q["indices"]["componentType"]]), 1, q["count"]).astype(int)[:, 0]; r[ix] = rd(q["values"]["bufferView"], q["values"].get("byteOffset", 0), t, c, q["count"])
        return r / np.iinfo(t).max if a.get("normalized") else r

    def _len(s, a):
        t = [s.J["accessors"][x["input"]] for x in a["samplers"]]; return (min((q.get("min", [0])[0] for q in t), default=0), max((q.get("max", [0])[0] for q in t), default=0))

    def _image(s, tex):
        x = s.J["textures"][tex]; k = x.get("source", x.get("extensions", {}).get("EXT_texture_webp", {}).get("source"))
        if k is None: return None
        im = s.J["images"][k]
        if "uri" in im: raw = s._uri(im["uri"])
        else: v = s.J["bufferViews"][im["bufferView"]]; o = v.get("byteOffset", 0); raw = s.buf[v["buffer"]][o:o + v["byteLength"]]
        im = Image.open(io.BytesIO(raw)).convert("RGBA"); im.thumbnail((1024, 1024)); return np.array(im, float)

    def _mats(s):
        tex, names, info = [], [], []
        for i, m in enumerate(s.J.get("materials", []) + [{}]):         # last one: "no material"
            sg = m.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness"); p = sg or m.get("pbrMetallicRoughness", {})
            t = p.get("diffuseTexture" if sg else "baseColorTexture"); f = np.array(p.get("diffuseFactor" if sg else "baseColorFactor", (1, 1, 1, 1)), float)
            f[:3] = np.where(f[:3] <= .0031308, f[:3] * 12.92, 1.055 * np.maximum(f[:3], 1e-9) ** (1 / 2.4) - .055)       # factors are linear, the DS wants sRGB
            if t is None and "emissiveTexture" in m: t = m["emissiveTexture"]; f = np.ones(4)
            im = s._image(t["index"]) if t is not None else None
            tex.append(np.tile(f * 255, (4, 4, 1)) if im is None else im * f); names.append(m.get("name") or f"material_{i}"); names[-1] += f"_{i}" if names.count(names[-1]) > 1 else ""; info.append((t, m))
        return tex, names, info

    def load(s, skip=()):
        """-> Mesh in world space, posed as in the file; W: weights for s.ent. skip: material names to leave out"""
        V, F, UV, M, W, n = [], [], [], [], [], 0; tex, names, info = s._mats(); vis = []; todo = list(s.J.get("scenes", [{}])[s.J.get("scene", 0)].get("nodes", [])) or [i for i in range(len(s.nodes)) if i not in s.par]
        while todo: i = todo.pop(0); vis.append(i); todo += s.nodes[i].get("children", [])
        parts = []; base = len(s.ent)
        for nd in vis:
            x = s.nodes[nd]
            if "mesh" not in x: continue
            k = s.skinent.get(x.get("skin")); e0 = k
            if k is None: e0 = len(s.ent); s.ent.append((nd, np.eye(4)))
            for p in s.J["meshes"][x["mesh"]]["primitives"]:
                if p.get("mode", 4) not in (4, 5, 6): continue
                mi = p.get("material", len(names) - 1)
                if names[mi] in skip: continue
                A = p["attributes"]; v = s.acc(A["POSITION"]); f = s.acc(p["indices"]).astype(int).ravel() if "indices" in p else np.arange(len(v))
                if p.get("mode", 4) == 4: f = f[:len(f) // 3 * 3].reshape(-1, 3)
                elif p["mode"] == 5: f = np.array([(f[i], f[i + 1], f[i + 2]) if i % 2 == 0 else (f[i + 1], f[i], f[i + 2]) for i in range(len(f) - 2)])
                else: f = np.array([(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)])
                t, mat = info[mi]; t = t or {}; key = f"TEXCOORD_{t.get('texCoord', 0)}"; uv = s.acc(A[key]) if key in A else np.full((len(v), 2), .5); q = t.get("extensions", {}).get("KHR_texture_transform", {}); r = q.get("rotation", 0); c, d = math.cos(r), math.sin(r)
                uv = uv * q.get("scale", (1, 1)); uv = np.c_[uv[:, 0] * c + uv[:, 1] * d, -uv[:, 0] * d + uv[:, 1] * c] + q.get("offset", (0, 0)); mk = mi
                if "COLOR_0" in A and not t:                            # vertex colours without a texture: a small colour strip
                    col = np.clip(s.acc(A["COLOR_0"])[:, :3], 0, 1); col = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055) * 255
                    k5 = np.round(col / 8).astype(int); u, inv = np.unique(k5, axis=0, return_inverse=True); side = int(math.ceil(math.sqrt(len(u)))) ; im = np.zeros((side * 4, side * 4, 4)); im[..., 3] = 255
                    for i, cc in enumerate(u): im[i // side * 4:i // side * 4 + 4, i % side * 4:i % side * 4 + 4, :3] = np.clip(cc * 8, 0, 255)
                    inv = inv.ravel()[f]; inv = np.repeat(inv[:, :1], 3, 1); uvf = np.stack([(inv % side * 4 + 2) / (side * 4), (inv // side * 4 + 2) / (side * 4)], -1); mk = len(tex); tex.append(im * np.r_[tex[mi][0, 0, :3] / 255, 1]); names.append(names[mi] + f"_colours{mk}")
                else: uvf = uv[f]
                w = []
                if k is not None and "JOINTS_0" in A:
                    for z in range(2):
                        if f"JOINTS_{z}" in A: jj, ww = s.acc(A[f"JOINTS_{z}"]).astype(int), s.acc(A[f"WEIGHTS_{z}"]); w += [(jj[:, c] + e0, ww[:, c]) for c in range(4)]
                else: w = [(np.full(len(v), e0), np.ones(len(v)))]
                if mat.get("alphaMode", "OPAQUE") != "OPAQUE" and t:    # leave out the invisible part of cut-out textures
                    im = tex[mi]; c = uvf.mean(1) % 1; a = im[(c[:, 1] * (im.shape[0] - 1)).astype(int), (c[:, 0] * (im.shape[1] - 1)).astype(int), 3]; ok = a > 40; f, uvf = f[ok], uvf[ok]
                parts.append((v, f, uvf, mk, w))
        if not parts: raise SystemExit("No mesh with triangles in this file.")
        W0 = s.world(None, [0.])[0]; nE = len(s.ent)
        for v, f, uvf, mk, w in parts:
            o = np.zeros((len(v), nE), np.float32)
            for j, x in w: np.add.at(o, (np.arange(len(v)), j), x)
            z = o.sum(1) < 1e-6; o[z, w[0][0][0]] = 1; o /= o.sum(1, keepdims=True); use = np.nonzero(o.any(0))[0]; vh = np.c_[v, np.ones(len(v))]; P = np.zeros((len(v), 3))
            for j in use: P += o[:, j:j + 1] * (vh @ (W0[s.ent[j][0]] @ s.ent[j][1]).T)[:, :3]
            j = use[o[:, use].sum(0).argmax()]
            if np.linalg.det((W0[s.ent[j][0]] @ s.ent[j][1])[:3, :3]) < 0: f, uvf = f[:, ::-1], uvf[:, ::-1]                # mirrored part
            V.append(P); F.append(f + n); UV.append(uvf); M.append(np.full(len(f), mk)); W.append(o); n += len(v)
        return Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(M), tex, names, np.concatenate(W))

    def world(s, name, ts):
        """world matrices of every node at the times ts -> (time, node, 4, 4)"""
        ts = np.asarray(ts, float); n = len(ts); ch = {}
        if name is not None:
            an = s.J["animations"][[a for a, _ in s.anims].index(name)]
            for c in an["channels"]:
                if "node" not in c["target"] or c["target"]["path"] == "weights": continue
                sm = an["samplers"][c["sampler"]]; t, v = s.acc(sm["input"])[:, 0], s.acc(sm["output"]); mode = sm.get("interpolation")
                if mode == "CUBICSPLINE": v = v[1::3]
                i = np.clip(np.searchsorted(t, ts, "right") - 1, 0, max(len(t) - 2, 0)); j = np.minimum(i + 1, len(t) - 1); u = np.clip((ts - t[i]) / np.maximum(t[j] - t[i], 1e-6), 0, 1)[:, None]; a, b = v[i], v[j]
                if mode == "STEP": u = (u >= 1) * 1.
                if c["target"]["path"] == "rotation": b = np.where((a * b).sum(1, keepdims=True) < 0, -b, b)
                ch[c["target"]["node"], c["target"]["path"]] = a * (1 - u) + b * u
        G = np.zeros((n, len(s.nodes), 4, 4)); done = set(); todo = [i for i in range(len(s.nodes)) if i not in s.par]
        while todo:
            i = todo.pop(); x = s.nodes[i]; L = np.tile(np.eye(4), (n, 1, 1))
            if "matrix" in x and not any((i, p) in ch for p in ("rotation", "translation", "scale")): L[:] = np.array(x["matrix"], float).reshape(4, 4).T
            else:
                g = lambda p, d: ch.get((i, p), np.tile(np.array(x.get(p, d), float), (n, 1))); L[:, :3, :3] = qmat(g("rotation", (0, 0, 0, 1))) * g("scale", (1, 1, 1))[:, None, :]; L[:, :3, 3] = g("translation", (0, 0, 0))
            G[:, i] = G[:, s.par[i]] @ L if i in s.par else L; todo += x.get("children", [])
        return G


# ------------------------------------------------------------------ choosing the animations
def pick(anims, want=None):
    """{idle, run, act, act2} -> animation name or None. want: the user's own choice (names or parts of names)"""
    want = want or {}; names = [n for n, (a, b) in anims if b - a > .15]; out = {}; low = lambda n: n.lower()
    def find(pats, used=()):
        for p in pats:
            for n in names:
                if n not in used and re.search(p, low(n)) and not re.search(BAD, low(n)): return n
    for k, w in want.items():
        if w in (None, "", "none"): out[k] = None; continue
        q = [n for n, _ in anims if n == w] or [n for n, _ in anims if low(w) in low(n)]
        if not q: raise SystemExit(f'No animation called "{w}". In the file: ' + ", ".join(n for n, _ in anims))
        out[k] = q[0]
    if "idle" not in out: out["idle"] = find([IDLE]) or next((n for n in names if not re.search(BAD, low(n))), None)
    if "run" not in out: out["run"] = find(RUN)
    if "act" not in out: out["act"] = find(ACT, [out["idle"], out["run"]])
    if "act2" not in out: out["act2"] = find(ACT + (r"look|turn|eat|sit|hit|",), [out["idle"], out["run"], out["act"]])
    return out


# ------------------------------------------------------------------ the skeleton the menu sees
class Body:
    """bones / par / at + bake(): plays a clip of the file, a written pose function, or both on top of each other.
    Pose: root (x,y,z) | yaw, flip, roll (degrees, whole body) | sq (squash and stretch, 1 = normal) | bone: (pitch, yaw, roll)"""
    def __init__(s, bones, par, at, g=None, node=None, N=None, top=3.):
        s.bones, s.par, s.at, s.g, s.node, s.N, s.top = bones, par, at, g, node, N, top
        order = []
        while len(order) < len(bones): order += [b for b in bones if b not in order and (par[b] is None or par[b] in order)]
        s.order = order; s.depth = {}
        for b in order: s.depth[b] = 0 if par[b] is None else s.depth[par[b]] + 1

    def file_clip(s, name, ts, loop):
        W0 = s.g.world(s.ref, [s.t0])[0]; W = s.g.world(name, ts); Ni = np.linalg.inv(s.N); M = np.zeros((len(ts), len(s.bones), 4, 4))
        for i, b in enumerate(s.bones): M[:, i] = s.N @ W[:, s.node[b]] @ np.linalg.pinv(W0[s.node[b]]) @ Ni
        p = np.stack([np.einsum("tij,j->ti", M[:, i, :3], np.r_[s.at[b], 1]) for i, b in enumerate(s.bones)], 1).mean(1)       # keep it on the spot
        u = np.linspace(0, 1, len(ts))[:, None]; drift = u * (p[-1] - p[0]); home = np.mean([s.at[b] for b in s.bones], 0); drift = drift + ((p - drift).mean(0) - home if loop else p[0] - home); M[..., 0, 3] -= drift[:, None, 0]; M[..., 2, 3] -= drift[:, None, 2]; return M

    def bake(s, fn, length, fps, loop):
        pose, name, t0, t1 = fn; n = int(round(length * fps)) + (not loop); T = np.arange(n) / fps; nb = len(s.bones); C = np.tile(np.eye(4), (n, nb, 1, 1))
        if name:
            k = min(n // 4, int(.3 * fps)) if loop and s.cut(name, t0, t1) else 0; sp = (t1 - t0) / (n + k if loop else n - 1); C = s.file_clip(name, t0 + sp * np.arange(n + k), loop)
            for i in range(k): u = (i + .5) / k; C[i] = C[n + i] * (1 - u) + C[i] * u        # a cut loop: blend the end into the start
            C = C[:n]
        out = np.zeros((n, nb, 3, 4))
        for f in range(n):
            p = pose(T[f]) if pose else {}; g = p.get; D = {}; q = g("sq", 1); mid = np.array((0, s.top * .45, 0)); G = np.eye(4); R = ry(g("yaw", 0)) @ rx(g("flip", 0)) @ rz(g("roll", 0)); S = np.diag((q ** -.5, q, q ** -.5)); G[:3, :3] = S @ R; G[:3, 3] = S @ (mid - R @ mid + np.array(g("root", (0, 0, 0)), float))
            for b in s.order:
                i = s.bones.index(b); L = np.eye(4); e = g(b)
                if e is not None: x = (C[f, i] @ np.r_[s.at[b], 1])[:3]; L[:3, :3] = eul(e); L[:3, 3] = x - L[:3, :3] @ x
                D[b] = (D[s.par[b]] if s.par[b] else G) @ L; out[f, i] = (D[b] @ C[f, i])[:3]
        return out
    def cut(s, name, t0, t1): a, b = dict(s.g.anims)[name]; return t1 < b - .05 or t0 > a + .05


def skeleton(g, m, keep=None, limit=MAX_BONES):
    """reduces the file's skeleton to the bones that carry most of the body -> (names, parents, node of each, weights)"""
    T = m.V[m.F]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); va = np.zeros(len(m.V)); [np.add.at(va, m.F[:, k], ar) for k in range(3)]
    ma = va @ m.W; ma = ma / ma.sum(); mass = {}
    for (nd, _), a in zip(g.ent, ma): mass[nd] = mass.get(nd, 0) + a
    name = lambda i: re.sub(r"[^A-Za-z0-9]+", "_", g.nodes[i].get("name") or f"node{i}").strip("_") or f"node{i}"
    alive = {i for i, a in mass.items() if a > 0}
    def up(i, S):
        i = g.par.get(i)
        while i is not None and i not in S: i = g.par.get(i)
        return i
    if keep: alive = {next((i for i in mass if name(i).lower().startswith(k.lower())), None) for k in keep} - {None}
    score = {i: a * (3 if "head" in name(i).lower() else 1) for i, a in mass.items()}
    def twin(i):                                                        # name without left/right and numbers: both sides are treated the same
        n = re.sub(r"\d+$", "", name(i)).lower(); n = re.sub(r"left|right", "#", n); n = re.sub(r"(^|_)[lr](_|$)", r"\1#\2", n); return re.sub(r"^[LR](?=[A-Z])", "#", re.sub(r"_?\d+$", "", name(i))).lower() if n == re.sub(r"\d+$", "", name(i)).lower() else n
    tw = {}; [tw.setdefault(twin(i), []).append(i) for i in alive]
    pair = {i: q if len(q) == 2 and "#" in t else [i] for t, q in tw.items() for i in q}
    while len(alive) > limit:
        i = min(alive, key=lambda i: (min(score[j] for j in pair[i]) + max(score[j] for j in pair[i]), i)); rm = pair[i]; alive -= set(rm)
        for j in rm:
            u = up(j, alive)
            if u is not None: score[u] += score[j]
    order = sorted(alive); wpos = g.world(None, [0.])[0][:, :3, 3]; col = []
    for nd, _ in g.ent:
        u = nd if nd in alive else up(nd, alive)
        if u is None: u = min(order, key=lambda j: ((wpos[j] - wpos[nd]) ** 2).sum())
        col.append(order.index(u))
    W = np.zeros((len(m.V), len(order))); [np.add(W[:, c], m.W[:, k], out=W[:, c]) for k, c in enumerate(col)]
    nm = {}
    for i in order:
        q = name(i)[:24]; r, k = q, 2
        while r in nm.values(): r = f"{q}_{k}"; k += 1
        nm[i] = r
    par = {nm[i]: nm.get(up(i, alive)) for i in order}; return nm, par, W


# ------------------------------------------------------------------ written movements that suit any body
def written(body, lively=1.):
    """idle, run, act, act2 for a body without animations: breathing, a wave through the bones, jump with a full turn, a dance"""
    soft = re.compile(r"tail|ear|hair|wing|cape|ribbon|fin|tentacle|feeler|antenna", re.I); H = body.top / 3
    def wave(t, L, k=1.):
        p = {}
        for b in body.order:
            d = body.depth[b]
            if d == 0 or b == "head": continue
            a = (9 if soft.search(b) else 2.2) * k * lively; sg = -1 if re.search(r"(^|_)r(_|$)|right|_R|R$", b) else 1; p[b] = (a * osc(t, 2 / L, -.09 * d), a * .7 * sg * osc(t, 1 / L, -.11 * d), a * .5 * sg * osc(t, 1 / L, -.13 * d))
        return p
    def idle(t, L=4.):
        p = wave(t, L); p.update(root=(.04 * osc(t, 1 / L) * H, .02 * (1 + osc(t, 2 / L)) * H, 0), roll=1.6 * osc(t, 1 / L, -.1), sq=1 + .018 * osc(t, 2 / L)); p["head"] = (3 * osc(t, 2 / L, -.2), 9 * osc(t, 1 / L, .2), 3 * osc(t, 1 / L)); return p
    def run(t, f=2.):                                                   # hops along (1 s = 2 hops)
        u = (t * f) % 1; h = abs(math.sin(math.pi * u)); p = wave(t, 1., 1.6); p.update(root=(0, .30 * h * H, 0), flip=8 + 5 * math.cos(2 * math.pi * u), roll=5 * osc(t, f / 2), sq=.92 + .13 * h); p["head"] = (-6 + 5 * osc(t, f, .2), 0, 0); return p
    def act(t, T=1.7):                                                  # crouch, jump with a full turn, land, spring back
        z = dict(root=(0, 0, 0), yaw=0, flip=0, sq=1, head=(0, 0, 0)); p = seq(t, [(0, z), (.28, dict(z, sq=.80, head=(14, 0, 0)), "out"), (.60, dict(z, root=(0, .95 * H, 0), yaw=190, sq=1.12, flip=-6, head=(-16, 0, 0)), "out"), (.92, dict(z, yaw=360, sq=1.05), "in"), (1.02, dict(z, yaw=360, sq=.78, head=(16, 0, 0)), "out"), (1.24, dict(z, yaw=360, sq=1.08, head=(-8, 0, 0)), "io"), (1.45, dict(z, yaw=360, sq=.98), "io"), (T, dict(z, yaw=360), "io")])
        w = wave(t, 1.1, 2.4 * win(t, 0, T, .25)); [w.pop(k, None) for k in ("head",)]; p.update(w); return p
    def act2(t, T=2.4):                                                 # sways like a little dance
        k = win(t, 0, T, .3); w, b = osc(t, 1.25), abs(osc(t, 1.25)); p = wave(t, 1.6, 2.2 * k); p.update(root=(.13 * w * k * H, .10 * b * k * H, 0), roll=-9 * w * k, yaw=16 * w * k, sq=1 + (.07 * b - .03) * k); p["head"] = (0, 12 * w * k, 10 * w * k); return p
    return dict(idle=(4., True, idle), run=(1., True, run), act=(1.7, False, act), act2=(2.4, False, act2))


def spine(V, top):
    """case C: hips, chest and head by height, softly blended"""
    at = {"hips": np.zeros(3), "chest": np.array((0, .42 * top, 0)), "head": np.array((0, .68 * top, 0))}; ss = lambda a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((V[:, 1] / top - a) / (b - a), 0, 1)); c, h = ss(.28, .52), ss(.58, .74)
    return Body(["hips", "chest", "head"], {"hips": None, "chest": "hips", "head": "chest"}, at, top=top), np.c_[1 - c, c * (1 - h), c * h]
