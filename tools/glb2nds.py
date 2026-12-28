"""Hazir bir GLB modelini DS'e uygun hale getirir: durusu degistirmez; ucgen sayisini azaltir, doku rengini ve isigi koselere isler.
Kullanim: python glb2nds.py <proje> <model.glb> <ad> <onek> <ucgen> [skin]   ->  source/<ad>.h, tools/_<ad>.png
 skin: dosyadaki animasyonlar da tasinir (koseler baskin kemigine baglanir, kemik matrisleri 30 kare/sn)"""
import heapq, io, json, struct
from mesh import *

glb, name, prefix, target = sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]); SKIN = len(sys.argv) > 6 and sys.argv[6] == "skin"
HEIGHT = 3.0                                                         # model boyu (birim)
raw = open(glb, "rb").read(); n = struct.unpack("<I", raw[12:16])[0]; J = json.loads(raw[20:20 + n]); BIN = raw[28 + n:]


def acc(i):
    a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]
    dt = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]; c = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    o = v.get("byteOffset", 0) + a.get("byteOffset", 0); w = np.dtype(dt).itemsize * c; st = v.get("byteStride", w)
    return np.stack([np.frombuffer(BIN, dt, c, o + k * st) for k in range(a["count"])]).astype(float if dt == "<f4" else int)


# kemik gruplari (koseler dosyanin kendi iskeletine gore oynatilir): sol kanat, sag kanat, kanadin dis yarisi, bas, cene, kuyruk
WING_OUT = ("ForeArm", "Hand", "Feeler", "Finger")


def contrib(nm):
    v = np.zeros(6)
    for side, k in (("L", 0), ("R", 1)):
        if nm.startswith(side) and nm[1:].startswith(("Shoulder", "Arm") + WING_OUT): v[k] = 1; v[2] = nm[1:].startswith(WING_OUT)
    if nm in ("Neck2", "Neck3", "Head", "Jaw") or nm[1:].startswith(("Hair", "CurlA")): v[3] = 1
    if nm == "Neck1": v[3] = .5
    if nm == "Jaw": v[4] = 1
    if nm.startswith(("Tail", "LTail", "RTail")): v[5] = .4 if nm == "Tail1" else 1
    return v


SK = J["skins"][0]; JN = [J["nodes"][k]["name"].rsplit("_", 1)[0] for k in SK["joints"]]; CT = np.eye(len(JN)) if SKIN else np.array([contrib(nm) for nm in JN])
JP = {nm: np.linalg.inv(m.reshape(4, 4).T)[:3, 3] for nm, m in zip(JN, acc(SK["inverseBindMatrices"]))}   # kemiklerin bas noktasi
DEC = []                                                             # animasyonlu modde: dokulu yuz parcalari
EYE = []                                                             # kucuk parcalar (goz) hic azaltilmaz
EXT = max(np.ptp(acc(p["attributes"]["POSITION"]), 0).max() for m in J["meshes"] for p in m["primitives"])
key, V, F, FC, W = {}, [], [], [], []                                       # konumu ayni koseler birlesir; renk ucgen kosesinde
for m in J["meshes"]:
    for p in m["primitives"]:
        P, UV, I = acc(p["attributes"]["POSITION"]), acc(p["attributes"]["TEXCOORD_0"]), acc(p["indices"]).reshape(-1, 3)
        t = J["textures"][J["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]; bv = J["bufferViews"][J["images"][t]["bufferView"]]
        im = np.array(Image.open(io.BytesIO(BIN[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]])).convert("RGB"), float); h, w = im.shape[:2]
        GW = (acc(p["attributes"]["WEIGHTS_0"])[:, :, None] * CT[acc(p["attributes"]["JOINTS_0"]).astype(int)]).sum(1)
        if SKIN and len(I) < 160:                                    # yuz cikartmasi (goz, agiz, yanak): resim ucgenlere cevrilir
            DEC.append((P, UV, I, im, np.c_[GW, acc(p["attributes"]["NORMAL"])])); continue   # son 3 sutun: dosyadaki yumusak normal
        if len(I) < (160 if SKIN else 120):
            for tr in I: EYE.append((P[tr], GW[tr], [im[int(UV[k][1] % 1 * h) % h, int(UV[k][0] % 1 * w) % w] for k in tr]))
            continue
        ids = []
        for q in P:
            k = tuple(np.round(q / EXT * 4000)) if SKIN else tuple(np.round(q, 2))
            if k not in key: key[k] = len(V); V.append(q); W.append(GW[len(ids)])
            ids.append(key[k])
        for tr in I:
            g = [ids[k] for k in tr]
            if len(set(g)) < 3: continue
            if SKIN and all(JN[int(np.argmax(GW[k]))] == "Feeler" for k in tr): continue   # gorunmeyen yardimci parca
            F.append(g); uc = UV[tr].mean(0); cs = []
            for k in tr:                                             # koseden biraz iceriden ornekle: dikis renkleri karismasin
                u = UV[k] * (.55 if SKIN else .8) + uc * (.45 if SKIN else .2); cs.append(im[int(u[1] % 1 * h) % h, int(u[0] % 1 * w) % w])
            FC.append(cs)
V = np.array(V); SHIFT = np.array(((V[:, 0].min() + V[:, 0].max()) / 2, V[:, 1].min(), 0)); V -= SHIFT; K = HEIGHT / V[:, 1].max(); V *= K; EYE = [((p - SHIFT) * K, w, c, False) for p, w, c in EYE]; W = np.array(W); MP = lambda q: (np.asarray(q) - SHIFT) * K; target -= len(EYE); F = np.array(F); FC = np.array(FC)
print("kaynak: kose", len(V), "ucgen", len(F))
C = np.zeros((len(V), 3)); cnt = np.zeros(len(V))
for f, c in zip(F, FC):
    for a, b in zip(f, c): C[a] += b; cnt[a] += 1
C /= np.maximum(cnt, 1)[:, None]


def decal(P, UV, I, im, GW):
    """dokulu yuz parcasini renk bolgelerine ayirir; zemin (ten) rengi atilir. Cikti: (3 nokta, 3 agirlik, renk, katman)"""
    h, w = im.shape[:2]; pix = lambda uv: im[int(uv[1] % 1 * h) % h, int(uv[0] % 1 * w) % w]
    smp = np.array([pix(UV[t] .T @ b) for t in I for b in ((.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (1 / 3, 1 / 3, 1 / 3))] +
                   [pix(UV[t].T @ np.array((a, b_, 1 - a - b_))) for t in I for a in np.linspace(.05, .9, 7) for b_ in np.linspace(.05, .9, 7) if a + b_ < .95])
    pal = smp[np.linspace(0, len(smp) - 1, 7).astype(int)].copy()
    for _ in range(14):                                              # k-ortalama: 7 renk
        lab = ((smp[:, None] - pal[None]) ** 2).sum(-1).argmin(1)
        for k in range(len(pal)):
            if (lab == k).any(): pal[k] = smp[lab == k].mean(0)
    lab = ((smp[:, None] - pal[None]) ** 2).sum(-1).argmin(1); n_ = np.bincount(lab, minlength=len(pal)).astype(float)
    while True:                                                      # birbirine yakin renkler (gecisler) tek renk olur
        d = [(np.abs(pal[a] - pal[b]).sum(), a, b) for a in range(len(pal)) for b in range(a + 1, len(pal)) if n_[a] > 0 and n_[b] > 0]
        if not d or min(d)[0] > 75: break
        _, a, b = min(d); pal[a] = (pal[a] * n_[a] + pal[b] * n_[b]) / (n_[a] + n_[b]); n_[a] += n_[b]; n_[b] = 0
    keep = [k for k in range(len(pal)) if n_[k] > 0]; pal = pal[keep]
    skin = SKINC
    bg = {k for k in range(len(pal)) if np.abs(pal[k] - skin).sum() < 70}
    lum = pal @ (.3, .59, .11); order = sorted(set(range(len(pal))) - bg, key=lambda k: lum[k]); layer = {k: i + 1 for i, k in enumerate(order)}
    cls = lambda uv: int(((pal - pix(uv)) ** 2).sum(1).argmin())
    out = []
    def sub(p3, uv, wt, d):
        px = max(np.linalg.norm((uv[a] - uv[b]) * (w, h)) for a, b in ((0, 1), (1, 2), (2, 0)))
        cen = uv.mean(0)
        if px <= TH or d > 8:
            k = cls(cen)
            if k not in bg: out.append((p3, wt, pal[k], layer[k]))
            return
        pts = [uv[i] * .84 + cen * .16 for i in range(3)] + [(uv[a] + uv[b]) / 2 for a, b in ((0, 1), (1, 2), (2, 0))] + [cen]
        ks = {cls(q) for q in pts}
        if len(ks) == 1:
            k = ks.pop()
            if k not in bg: out.append((p3, wt, pal[k], layer[k]))
            return
        m = lambda X: [(X[0] + X[1]) / 2, (X[1] + X[2]) / 2, (X[2] + X[0]) / 2]
        P3, U3, W3 = m(p3), m(uv), m(wt)
        sub(np.array(P3), np.array(U3), np.array(W3), d + 1)                  # orta ucgen, sonra uc kose
        sub(np.array([p3[0], P3[0], P3[2]]), np.array([uv[0], U3[0], U3[2]]), np.array([wt[0], W3[0], W3[2]]), d + 1)
        sub(np.array([P3[0], p3[1], P3[1]]), np.array([U3[0], uv[1], U3[1]]), np.array([W3[0], wt[1], W3[1]]), d + 1)
        sub(np.array([P3[2], P3[1], p3[2]]), np.array([U3[2], U3[1], uv[2]]), np.array([W3[2], W3[1], wt[2]]), d + 1)
    for TH in (3.2, 4.5, 6, 8, 11, 15, 20, 28):                      # parca basina en cok DEC_MAX ucgen
        out = []
        for t in I: sub(P[t], UV[t], GW[t], 0)
        if len(out) <= DEC_MAX: break
    print("cikartma:", len(I), "ucgen ->", len(out), "renkler", [tuple(pal[k].astype(int)) for k in order])
    return out


DEC_MAX = 130
SKINC = np.median(C[(C.sum(1) > 300)], 0)
if SKIN:                                                             # canli renk, sicak kenar isigi
    g_ = C.mean(1, keepdims=True); C = np.clip(g_ + (C - g_) * 1.22, 0, 255); RIM[:] = (150, 118, 64)
    g_ = SKINC.mean(); SKINC = np.clip(g_ + (SKINC - g_) * 1.22, 0, 255)
for P_, UV_, I_, im_, GW_ in DEC:
    base = [(P_[t], GW_[t], SKINC, 0) for t in I_]                   # ten rengi zemin: atilirsa yuzde delik kaliyor
    for p3, wt, col, ly in base + decal(P_, UV_, I_, im_, GW_):
        nv = wt[:, -3:]; nv = nv / (np.linalg.norm(nv, axis=1)[:, None] + 1e-12)
        EYE.append((((p3 + nv * EXT * .0016 * ly) - SHIFT) * K, wt[:, :-3], [lit(col, q, .30 if ly == 0 else .5) for q in nv], True))
head = V[np.abs(V[:, 0]) < .35][:, 1].max() - .62                    # bas bolgesi: daha az sadelesir

# ---- karesel hata olcusuyle kenar daraltma (Garland-Heckbert), renk farki da maliyete katilir
Q = np.zeros((len(V), 4, 4)); adj = [set() for _ in V]; edges = {}
for i, f in enumerate(F):
    a, b, c = V[f]; nn = np.cross(b - a, c - a); L = np.linalg.norm(nn)
    if L > 1e-12:
        pl = np.append(nn / L, -nn @ a / L)
        for k in f: Q[k] += np.outer(pl, pl) * L
    for k in range(3): adj[f[k]].add(i); e = tuple(sorted((f[k], f[(k + 1) % 3]))); edges.setdefault(e, []).append(i)
for (a, b), fs in edges.items():
    if len(fs) == 1:                                                 # acik kenar (ince tuy, zar) yerinde kalsin
        f = F[fs[0]]; fn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); d = V[b] - V[a]; m = np.cross(d, fn); L = np.linalg.norm(m)
        if L > 1e-12:
            pl = np.append(m / L, -m @ V[a] / L); B = np.outer(pl, pl) * (d @ d) * 6; Q[a] += B; Q[b] += B
imp = np.where((V[:, 1] > head) & (np.abs(V[:, 0]) < .45) & (V[:, 2] > .2), 7.0, 1.0)
F = F.tolist(); alive = [True] * len(F); gone = [False] * len(V); ver = [0] * len(V); nf = len(F)


def cost(a, b):
    M = Q[a] + Q[b]; best = None
    try: x = np.linalg.solve(M[:3, :3] + np.eye(3) * 1e-7, -M[:3, 3] + (V[a] + V[b]) / 2 * 1e-7); cand = [x] if np.linalg.norm(x - V[a]) < 1.5 * np.linalg.norm(V[a] - V[b]) else []
    except np.linalg.LinAlgError: cand = []
    for x in cand + [V[a], V[b], (V[a] + V[b]) / 2]:
        h = np.append(x, 1); e = h @ M @ h
        if best is None or e < best[0]: best = (e, x)
    d2 = (V[a] - V[b]) @ (V[a] - V[b])
    return (max(best[0], 0) + 1e-6 * d2 + 2e-3 * d2 * (np.abs(C[a] - C[b]).sum() / 255) ** 2) * max(imp[a], imp[b]), best[1]


H = []
for a, b in edges: c, x = cost(a, b); heapq.heappush(H, (c, a, b, 0, 0, tuple(x)))
while nf > target and H:
    c, a, b, va, vb, x = heapq.heappop(H)
    if gone[a] or gone[b] or ver[a] != va or ver[b] != vb: continue
    x = np.array(x); fa, fb = adj[a], adj[b]; both = fa & fb; ok = True
    for v, fs in ((a, fa - both), (b, fb - both)):                   # yuzey ters donmesin
        for i in fs:
            p = [V[k] for k in F[i]]; q = [x if k == v else V[k] for k in F[i]]
            n0, n1 = np.cross(p[1] - p[0], p[2] - p[0]), np.cross(q[1] - q[0], q[2] - q[0])
            if n0 @ n1 < .15 * np.linalg.norm(n0) * np.linalg.norm(n1): ok = False; break
        if not ok: break
    if not ok: continue
    la, lb = np.linalg.norm(x - V[a]), np.linalg.norm(x - V[b]); w = lb / (la + lb + 1e-12)
    V[a] = x; C[a] = C[a] * w + C[b] * (1 - w); W[a] = W[a] * w + W[b] * (1 - w); Q[a] += Q[b]; imp[a] = max(imp[a], imp[b]); gone[b] = True; ver[a] += 1
    for i in both:
        alive[i] = False; nf -= 1
        for k in F[i]: adj[k].discard(i)
    for i in list(adj[b]): F[i] = [a if k == b else k for k in F[i]]; adj[a].add(i)
    adj[b] = set()
    for k in {k for i in adj[a] for k in F[i]} - {a}:
        c2, x2 = cost(a, k); heapq.heappush(H, (c2, a, k, ver[a], ver[k], tuple(x2)))
F = [f for f, s in zip(F, alive) if s]

N = np.zeros_like(V)
for f in F:
    fn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
    for k in f: N[k] += fn
parts["ALL"] = []; PIV["ALL"] = (0, 0, 0)
for f in F: face("ALL", [V[k] for k in f], [lit(C[k], N[k], .30) for k in f])
parts["EYE"] = []; PIV["EYE"] = (0, 0, 0)
for p, _, c, dec in EYE:                                                     # yuzeye gomulmesin: disari dogru cok az kaydir
    if dec: face("EYE", p, c); continue
    out = np.array((np.sign(p[:, 0].mean()) * .006, .001, .006)); face("EYE", p + out, [tuple(np.clip(x, 0, 255)) for x in c])
export(name, prefix)
sheet = Image.new("RGB", (1500, 1000)); hc = V[(np.abs(V[:, 0]) < .3)][:, 1].max() - .35
for i, yaw in enumerate((-50, 0, 130)): sheet.paste(render(500, 500, yaw, 5, 118), (i * 500, 0))
for i, yaw in enumerate((-60, -20, 30)): sheet.paste(render(500, 500, yaw, 5, 380, at=hc), (i * 500, 500))
sheet.save(ROOT / f"tools/_{name}.png"); 

if SKIN:                                                             # ------------- animasyonlu cikti
    from gltfanim import Glb
    G = Glb(glb); MAXB = 22
    owner = [int(np.argmax(W[k])) for f in F for k in f] + [int(np.argmax(x)) for _, w, _, _ in EYE for x in w]
    jpar = {}
    for i, j in enumerate(G.joints):
        p = G.parent.get(j)
        while p is not None and p not in G.joints: p = G.parent.get(p)
        jpar[i] = G.joints.index(p) if p is not None else None
    use = {}
    for o in owner: use[o] = use.get(o, 0) + 1
    rep = {j: j for j in use}
    while len(set(rep.values())) > MAXB:                             # en az kullanilan kemik ust kemigine katilir
        cnt = {}
        for j, r_ in rep.items(): cnt[r_] = cnt.get(r_, 0) + use[j]
        low = min((c, b) for b, c in cnt.items() if jpar[b] is not None)[1]
        up = jpar[low]
        while up is not None and up not in cnt: up = jpar[up]
        for j in rep:
            if rep[j] == low: rep[j] = up
    bones = sorted(set(rep.values())); slot = {b: i for i, b in enumerate(bones)}
    print("kemikler:", [G.names[b] for b in bones])
    bo = [slot[rep[o]] for o in owner]; nA = 3 * len(F)
    Nm = np.diag((K, K, K, 1.0)); Nm[:3, 3] = -K * SHIFT; Ni = np.linalg.inv(Nm)
    h = ROOT / f"source/{name}.h"; o = [h.read_text(encoding="utf-8")]; g = prefix.lower()
    o.append(f"#define {prefix}_NB {len(bones)}")
    jn = {G.names[i]: i for i in range(len(G.names))}
    def under(b, top):                                                # b, top kemiginin altinda mi (kendisi dahil)
        while b is not None:
            if b == top: return True
            b = jpar[b]
        return False
    if "Head" in jn:                                                  # bas kemigi: menu kafayi bununla oynatir
        hb = jn["Head"]; hp = (np.linalg.inv(G.ibm[hb])[:3, 3] - SHIFT) * K * 2048
        o.append(f"#define {prefix}_HEAD {slot[rep[hb]]}")
        o.append(f"static const u8 {g}HeadSub[{prefix}_NB] = {{" + ",".join("1" if under(b, hb) else "0" for b in bones) + "};")
        o.append(f"#define {prefix}_HPX {int(hp[0])}\n#define {prefix}_HPY {int(hp[1])}\n#define {prefix}_HPZ {int(hp[2])}")
    if DEC:                                                           # yanak (ilk yuz parcasi): kivilcimlarin cikacagi yer
        cp = DEC[0][0][DEC[0][0][:, 0] > 0].mean(0); cp = (cp - SHIFT) * K * 2048
        o.append(f"#define {prefix}_CHX {int(cp[0])}\n#define {prefix}_CHY {int(cp[1])}\n#define {prefix}_CHZ {int(cp[2])}")
    o.append(f"static const u8 {g}_ALL_b[] = {{" + ",".join(map(str, bo[:nA])) + "};")
    o.append(f"static const u8 {g}_EYE_b[] = {{" + ",".join(map(str, bo[nA:])) + "};")
    o.append(f"static const u8 *const {g}Bone[{prefix}_N] = {{ {g}_ALL_b, {g}_EYE_b }};")
    o.append("typedef struct { const s16 *m; int frames; } PClip;          // kare basina kemik basina 12 deger (DS 4x3 sirasi)")
    mp = mesh0 = J["meshes"][0]["primitives"][0]["attributes"]          # ana govde: zemine oturtma icin
    G.vj, G.vw = acc(mp["JOINTS_0"]).astype(int), acc(mp["WEIGHTS_0"]); G.vh = np.c_[acc(mp["POSITION"]), np.ones(len(G.vj))]
    sp = ROOT / f"tools/{name}_anim.py"
    if sp.exists():                                                   # sahneye ozel hareketler
        import importlib.util
        spec = importlib.util.spec_from_file_location("anim", sp); am = importlib.util.module_from_spec(spec); spec.loader.exec_module(am); CL = am.clips(G)
    else: CL = {cn.lower(): [G.skin(cn, min(f / 30, G.length(cn))) for f in range(int(G.length(cn) * 30) + 1)] for cn in G.clips}
    names = list(CL); posed = CL.get("idle", CL[names[0]])[0]
    for cn in names:
        vals = []
        for M in CL[cn]:
            for b in bones:
                A = Nm @ M[b] @ Ni; R, t = A[:3, :3], A[:3, 3]
                vals += [int(round(R[c][r_] * 4096)) for r_ in range(3) for c in range(3)] + [int(round(v * 2048)) for v in t]
        assert max(map(abs, vals)) < 32768, cn
        o.append(f"static const s16 {g}_{cn}[] = {{" + ",".join(map(str, vals)) + "};")
    o.append("enum { " + ", ".join(f"{prefix}_{cn.upper()}" for cn in names) + f", {prefix}_CLIPS }};")
    o.append(f"static const PClip {g}Clip[{prefix}_CLIPS] = {{ " + ", ".join(f"{{ {g}_{cn}, {len(CL[cn])} }}" for cn in names) + " };")
    h.write_text("\n".join(o) + "\n", encoding="utf-8", newline="\n")
    # onizleme: bekleme durusu, kosesine sert bagli (DS'te nasil gorunecekse)
    ORIG = {pn: list(parts[pn]) for pn in parts}; k = 0
    for pn in ("ALL", "EYE"):
        nw = []
        for pts, cols in parts[pn]:
            q = []
            for pt in pts:
                A = Nm @ posed[bones[bo[k]]] @ Ni; q.append(tuple(A[:3, :3] @ np.array(pt) + A[:3, 3])); k += 1
            nw.append((q, cols))
        parts[pn] = nw
    sheet = Image.new("RGB", (1500, 500))
    for i, yaw in enumerate((-50, 0, 130)): sheet.paste(render(500, 500, yaw, 5, 118), (i * 500, 0))
    sheet.save(ROOT / f"tools/_{name}_poz.png")
    print("DS: ucgen", len(F) + len(EYE), "kose", 3 * (len(F) + len(EYE)), "animasyon", {cn: len(CL[cn]) for cn in names})
    if len(sys.argv) > 7:                                             # kliplerin onizlemesi: her klipten 6 kare
        rows = []
        for cn in names:
            row = Image.new("RGB", (6 * 220, 260))
            for c in range(6):
                M = CL[cn][len(CL[cn]) * c // 6]; k = 0; save = ORIG
                for pn in ("ALL", "EYE"):
                    nw = []
                    for pts, cols in save[pn]:
                        q = []
                        for pt in pts:
                            A = Nm @ M[bones[bo[k]]] @ Ni; q.append(tuple(A[:3, :3] @ np.array(pt) + A[:3, 3])); k += 1
                        nw.append((q, cols))
                    parts[pn] = nw
                row.paste(render(220, 260, float(sys.argv[7]), 0, 60), (c * 220, 0)); parts.update(save)
            rows.append(row)
        sh = Image.new("RGB", (6 * 220, 260 * len(rows)))
        for i, rw in enumerate(rows): sh.paste(rw, (0, 260 * i))
        sh.save(ROOT / f"tools/_{name}_klip.png")
    raise SystemExit


def meta(w):                                                         # g | agirlik << 3 | ikinci agirlik << 8  (agirlik 0..16)
    wl, wr, wo, hd, jw, tl = w; q = lambda v: int(round(min(1, max(0, v)) * 16))
    g = max(((wl + wr, 1 if wl >= wr else 2), (hd, 3), (tl, 4)))
    if g[0] < .04: return 0
    return g[1] | q(g[0]) << 3 | q(wo if g[1] < 3 else jw if g[1] == 3 else 0) << 8


ms = {"ALL": [meta(W[k]) for f in F for k in f], "EYE": [meta(x) for _, w, _, _ in EYE for x in w]}
fx = lambda v: int(round(v * 2048))
jaw = V[W[:, 4] > .5]; mouth = jaw[jaw[:, 2].argmax()] if len(jaw) else MP(JP["Head"])
dfn = {"PIX": MP(JP["LArm"])[0], "PIY": MP(JP["LArm"])[1], "POX": MP(JP["LForeArm"])[0], "POY": MP(JP["LForeArm"])[1], "NY": MP(JP["Neck2"])[1], "NZ": MP(JP["Neck2"])[2],
       "JY": MP(JP["Jaw"])[1], "JZ": MP(JP["Jaw"])[2], "TZ": MP(JP["Tail2"])[2]}
h = ROOT / f"source/{name}.h"; extra = [f"#define {prefix}_{k} {fx(v)}" for k, v in dfn.items()]
extra += [f"#define {prefix}_MY {mouth[1]:.3f}f", f"#define {prefix}_MZ {mouth[2]:.3f}f"]
for n, m in ms.items(): extra.append(f"static const u16 {prefix.lower()}_{n}_m[] = {{" + ",".join(map(str, m)) + "};")
extra.append(f"static const u16 *const {prefix.lower()}Meta[{prefix}_N] = {{ " + ", ".join(f"{prefix.lower()}_{n}_m" for n in ms) + " };")
h.write_text(h.read_text(encoding="utf-8") + "\n".join(extra) + "\n", encoding="utf-8", newline="\n")
print("gruplar:", {g: sum(1 for m in ms["ALL"] if m & 7 == g) for g in range(5)}, "agiz", mouth.round(2))
a = J["asset"].get("extras", {})
h.write_text(f"// Kaynak: {a.get('title')} - {a.get('author')} - {a.get('license')} - {a.get('source')} (sadelestirildi)\n" + h.read_text(encoding="utf-8").replace("tools/" + name + ".py", "tools/glb2nds.py"), encoding="utf-8", newline="\n")
print("DS: ucgen", len(F) + len(EYE), "kose", 3 * (len(F) + len(EYE)), "boyut", V.min(0).round(2), V.max(0).round(2))
