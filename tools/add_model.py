"""Puts any free 3D model into the menu, animated.

  python tools/add_model.py info  model.glb                     what is inside: size, licence, skeleton, animations
  python tools/add_model.py code  "D:/01 - Games/game.nds"      the game code of a ROM (reads 16 bytes, changes nothing)
  python tools/add_model.py add   model.glb --name yoshi --code AYW --theme hills
  python tools/add_model.py build yoshi                         again, after editing scene.json or moves.py  (or: all)
  python tools/add_model.py list                                everything that has been added

"add" makes models/custom/<name>/ with scene.json (all settings), a copy of the model and preview pictures, and writes
sdroot/_macro/scenes/<name>.scn. Then: python tools/assemble_dual.py, build the menu, copy both to the card.
Accepts .glb and .gltf. Also .obj .dae .ply .stl .off (converted; these lose their skeleton). Full guide: docs/ADD_3D_MODELS.md"""
import argparse, importlib.util, json, math, pathlib, re, shutil, sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent; CUSTOM = ROOT / "models" / "custom"
sys.path.insert(0, str(ROOT / "tools"))
THEMES = dict(castle=0, hills=1, race=2, village=3, jungle=4, stage=5, dreamland=6, dreamland_night=7, sunset=8, coast=9, garden=10, bedroom=12, park=13, candy=14, kitchen=15, ice=16)
ENTER = ("run", "walk", "drive", "drop")
KEYS = ("idle", "run", "act", "act2"); LIMIT = dict(idle=4., run=2., act=1.7, act2=3.)
POLY = 1700


def die(s): raise SystemExit("ERROR: " + s)
def read(name):
    p = CUSTOM / name / "scene.json"
    if not p.exists(): die(f"{p} does not exist. Use 'add' first.")
    return json.loads(p.read_text(encoding="utf-8")), p.parent
def save(d, D): (D / "scene.json").write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def to_glb(src, dst):
    if src.suffix.lower() == ".glb": shutil.copyfile(src, dst); return
    if src.suffix.lower() == ".gltf":
        for f in src.parent.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".gltf", ".bin", ".png", ".jpg", ".jpeg", ".webp"): q = dst.parent / f.relative_to(src.parent); q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, q)
        return
    if src.suffix.lower() in (".fbx", ".blend", ".max", ".ma", ".usdz", ".3ds"): die(f"{src.suffix} cannot be read directly. Open it in Blender (free, blender.org), then File > Export > glTF 2.0 (.glb), and use that file. Skeleton and animations are kept.")
    import trimesh
    trimesh.load(src, force="scene").export(dst); print("Converted to .glb. Note: this format carries no skeleton here, so one will be added.")


def info(path, quiet=False):
    from glbany import Any
    g = Any(str(path)); m = g.load(); a = g.J.get("asset", {}).get("extras", {}); sk = sum(len(s["joints"]) for s in g.J.get("skins", []))
    if not quiet:
        lo, hi = m.V.min(0), m.V.max(0); print(f"title     : {a.get('title', '-')}\nauthor    : {a.get('author', '-')}\nlicence   : {a.get('license', 'NOT IN THE FILE - look at the page you downloaded it from')}\nsource    : {a.get('source', '-')}")
        print(f"triangles : {len(m.F)}   size x/y/z: {np.round(hi - lo, 2).tolist()}\nmaterials : {', '.join(m.names[k] for k in np.unique(m.M))}\nskeleton  : {f'{sk} joints' if sk else 'none'}\nanimations: " + (", ".join(f"{n} ({b - t:.1f} s)" for n, (t, b) in g.anims) or "none"))
        kind = case(g, "auto"); print({"A": "=> case A: the file's own animations will be played", "B": "=> case B: own skeleton, movements will be written on it", "C": "=> case C: no skeleton, one will be added (try --body biped for a figure with arms and legs)"}[kind])
        if g.anims: from glbany import pick; print("   chosen by name:", ", ".join(f"{k} = {v or '(written)'}" for k, v in pick(g.anims).items()))
        if re.search(r"\bND\b|-ND|NoDeriv|standard|editorial", str(a.get("license", "")), re.I): print("!! This licence does not allow sharing a changed version. Keep the result private.")
    return g, m, a


def case(g, body):
    if body in ("spine", "biped"): return "C"
    if any(b - a > .15 for _, (a, b) in g.anims): return "A"
    return "B" if any(len(s["joints"]) > 1 for s in g.J.get("skins", [])) else "C"


BIPED = dict(hips=(0, .95, 0), chest=(0, 1.25, 0), neck=(0, 1.75, 0), shL=(.32, 1.60, 0), elL=(.62, 1.38, 0), wrL=(.88, 1.18, 0), legL=(.20, .92, 0), knL=(.21, .52, .02), anL=(.21, .16, -.02), toeL=(.22, .06, .28), top=(0, 2.9, 0))


def user_moves(D):
    p = D / "moves.py"
    if not p.exists(): return None
    sp = importlib.util.spec_from_file_location("moves_" + D.name, p); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M); return M


def source(d, D):
    """-> make() inputs for cast.py: mesh, rig, weights, clips"""
    import glbany as ga
    g = ga.Any(str(D / d["file"])); kind = case(g, d.get("body", "auto")); own = ga.pick(g.anims, d.get("clips")) if kind == "A" else {}; m = g.load(d.get("skip", ()))
    hull = [] if d.get("keep_outline") else outline(m)
    if hull: print("   left out (inside-out outline layer):", ", ".join(hull)); m.keep(~np.isin(m.M, [m.mat(n) for n in hull]))
    ref, t0 = (own.get("idle"), dict(g.anims)[own["idle"]][0]) if own.get("idle") else (None, 0.)
    if ref:                                                             # base shape = first frame of the idle clip
        A, B = g.world(None, [0.])[0], g.world(ref, [t0])[0]; vh = np.c_[m.V, np.ones(len(m.V))]; P = np.zeros_like(m.V)
        for k, (nd, _) in enumerate(g.ent):
            w = m.W[:, k]; q = w > 0
            if q.any(): P[q] += w[q, None] * (vh[q] @ (B[nd] @ np.linalg.pinv(A[nd])).T)[:, :3]
        m.V = P
    a = math.radians(d.get("turn", 0)); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    if d.get("up", "y") == "z": R = R @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    if d.get("up", "y") == "-z": R = R @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    V = m.V @ R.T; u = np.unique(m.F); lo, hi = V[u].min(0), V[u].max(0); k = min(3 / max(hi[1] - lo[1], 1e-9), 4.2 / max(hi[0] - lo[0], hi[2] - lo[2], 1e-9)); c = np.array(((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)); N = np.eye(4); N[:3, :3] = R * k; N[:3, 3] = -c * k
    m.V = (V - c) * k; top = (hi[1] - lo[1]) * k; mine = user_moves(D)
    if d.get("two_sided"):                                              # thin cloth, hair cards, wings: also visible from behind
        q = np.isin(m.M, [i for i, n in enumerate(m.names) if n in d["two_sided"]]); m.F = np.r_[m.F, m.F[q][:, ::-1]]; m.UV = np.r_[m.UV, m.UV[q][:, ::-1]]; m.M = np.r_[m.M, m.M[q]]
    if kind == "C" and d.get("body") == "biped":
        from charrig import Rig, Moves
        import cast
        
        if "joints" not in d: d["joints"] = guess(m, top); save(d, D)
        J = {b: tuple(v) for b, v in d["joints"].items()}; rig = Rig(J, d.get("radius")); W = rig.weights
        st = dict(cast.REST); mv = Moves(st); std = {n: (l, lp, f) for n, l, lp, f in cast.std(mv, cast.leap(st, .95, flip=360 if d.get("flip") else 0), cast.waving(mv))}; m.W = np.ones((len(m.V), 1))
        clips = [(q, *(getattr(mine, "CLIPS", {}) if mine else {}).get(q, std[q])) for q in KEYS]; return m, rig, W, clips, top, kind, own
    if kind == "C": body, W = ga.spine(m.V, top)
    else:
        nm, par, W = ga.skeleton(g, m, d.get("bones")); hd = next((n for n in sorted(nm.values(), key=len) if "head" in n.lower()), None)
        if hd is None: hd = max(nm.values(), key=lambda n: (m.V * W[:, [list(nm.values()).index(n)]]).sum(0)[1] / max(W[:, list(nm.values()).index(n)].sum(), 1e-6))
        ren = {n: "head" if n == hd else n + "_" if n == "head" else n for n in nm.values()}; nm = {i: ren[n] for i, n in nm.items()}; par = {ren[a]: ren.get(b) for a, b in par.items()}; W0 = g.world(ref, [t0])[0]
        body = ga.Body(list(nm.values()), par, {n: (N @ W0[i])[:3, 3] for i, n in nm.items()}, g, {n: i for i, n in nm.items()}, N, top); body.ref, body.t0 = ref, t0
    auto = ga.written(body, d.get("lively", 1.)); clips = []
    for q in KEYS:
        f = getattr(mine, "CLIPS", {}).get(q) if mine else None; an = own.get(q); L, lp, fn = f or auto[q]
        if an and not f: a0, b0 = dict(g.anims)[an]; dur = b0 - a0; L = min(dur, LIMIT[q]); b1 = b0 if not lp and dur < 2 * L or dur <= L * 1.35 else a0 + L * 1.35; clips.append((q, L, lp, (None, an, a0, b1)))
        elif own.get("idle") and (f is None or getattr(mine, "ON_IDLE", True)): a0, b0 = dict(g.anims)[own["idle"]]; b1 = min(b0, a0 + L); clips.append((q, L, lp, (fn, own["idle"], a0, b1)))       # written movement on top of the idle clip
        else: clips.append((q, L, lp, (fn, None, 0, 0)))
    return m, body, W, clips, top, kind, own


def points(V, F, n=20000):
    T = V[F]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); g = np.random.RandomState(1); t = np.searchsorted(np.cumsum(a) / a.sum(), g.rand(n)).clip(0, len(F) - 1); r, e = np.sqrt(g.rand(n))[:, None], g.rand(n)[:, None]; return T[t, 0] * (1 - r) + T[t, 1] * r * (1 - e) + T[t, 2] * r * e


def outline(m):
    """cartoon models often carry a second, inside-out skin that draws the black outline; on the DS it would cover the colours"""
    vol = {}
    for k in np.unique(m.M): T = m.V[m.F[m.M == k]]; T = T - T.reshape(-1, 3).mean(0); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); vol[k] = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6 / max(np.prod(hi - lo), 1e-12)
    big = lambda k: np.ptp(m.V[m.F[m.M == k]].reshape(-1, 3), 0).max() > .5 * np.ptp(m.V[m.F].reshape(-1, 3), 0).max()
    return [m.names[k] for k, v in vol.items() if v < -.08 and big(k) and any(w > .08 for w in vol.values())]


def reduce(m, target):
    """fewer triangles: several ways are tried, the one closest to the original wins"""
    import fast_simplification as fs, pymeshlab as ml
    from scipy.spatial import cKDTree
    u, inv = np.unique(m.F, return_inverse=True); V, F = m.V[u], inv.reshape(-1, 3)
    if len(F) > 60000: V, F = fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=40000, agg=3)
    V, F = np.asarray(V, float), np.asarray(F, int); out = []
    P = points(V, F); tree = cKDTree(P)
    def keep(A, B, how):
        A, B = np.asarray(A, float), np.asarray(B, int)
        if 50 < len(B) <= target * 1.1: Q = points(A, B); e = np.mean(cKDTree(Q).query(P)[0] ** 2) + np.mean(tree.query(Q)[0] ** 2); out.append((e, len(out), A, B, how))
    for topo, edge in ((True, True), (False, True), (False, False)):
        s = ml.MeshSet(); s.add_mesh(ml.Mesh(V, F.astype(np.int32))); s.meshing_remove_duplicate_vertices()
        s.meshing_decimation_quadric_edge_collapse(targetfacenum=int(target), preserveboundary=edge, boundaryweight=1., preservenormal=True, preservetopology=topo, optimalplacement=True, planarquadric=True, qualitythr=.3); q = s.current_mesh(); keep(q.vertex_matrix().copy(), q.face_matrix(), f"careful, topology {topo}, edges {edge}")
    for ag in (3, 5, 7, 9): keep(*fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=int(target), agg=ag), f"fast {ag}")
    if not out: die("this model cannot be reduced to the DS limit automatically: leave parts out with \"skip\" in scene.json, or simplify it in Blender (Decimate) first")
    e, _, A, B, how = min(out, key=lambda x: x[:2]); print(f"   reduced ({how}), average difference {math.sqrt(e / 2) / 3 * 100:.1f} % of the height"); return A, B


def guess(m, top):
    """first guess of the joints of a standing figure (arms out or hanging); correct them in scene.json if needed"""
    V = points(m.V, m.F, 40000); y, ax = V[:, 1] / top, np.abs(V[:, 0]); J = {k: list(np.array(v) * (1, top / 3, 1)) for k, v in BIPED.items()}
    q = ax[(y > .40) & (y < .47)]; hw = float(np.percentile(q, 60)) if len(q) else .3; X = float(ax.max()); arm = (ax > hw * 1.25) & (y > .22) & (y < .95)
    if X > hw * 1.6 and arm.sum() > 20:                                 # follow the middle line of the arm
        def mid(x): q = arm & (np.abs(ax - x) < .07 * X); return [x, *V[q][:, 1:].mean(0)] if q.any() else None
        sh, el, wr = mid(hw * 1.3), mid(hw + (X - hw) * .48), mid(hw + (X - hw) * .80)
        if sh and el and wr: J["shL"] = [hw * 1.02, sh[1], sh[2]]; J["elL"], J["wrL"] = el, wr
    q = (y > .04) & (y < .30) & (ax < hw * 2.2)
    if q.any(): x = float(np.median(ax[q])); z = float(np.median(V[q & (y > .1)][:, 2])) if (q & (y > .1)).any() else 0; J["legL"], J["knL"], J["anL"], J["toeL"] = [x * .95, .47 * top * .98, z], [x, .26 * top, z + .02], [x, .07 * top, z - .02], [x * 1.1, .02 * top, z + .26]
    J["hips"] = [0, .48 * top, J["legL"][2]]; ys = np.arange(max(.50, J["shL"][1] / top + .01), .86, .02); w = [np.percentile(ax[(y > a) & (y < a + .03)], 95) if ((y > a) & (y < a + .03)).sum() > 5 else 9 for a in ys]
    ny = float(ys[int(np.argmin(w))]) + .01 if len(w) else .6; J["neck"] = [0, ny * top, J["hips"][2]]; J["chest"] = [0, (J["hips"][1] + min(J["shL"][1], ny * top)) / 2, J["hips"][2]]; J["top"] = [0, top * .97, J["hips"][2]]
    return {k: [round(float(a), 2) for a in v] for k, v in J.items()}


def build(name):
    import cast, castsrc
    from scipy.spatial import cKDTree
    d, D = read(name); target = min(int(d.get("triangles", 1300)), POLY); got = {}
    def src():
        m, rig, W, clips, top, kind, own = source(d, D)
        if not callable(W): m.W = W
        m.weld(); got.update(rig=rig, clips=clips, top=top, kind=kind, own=own, n=len(m.F))
        if callable(W): got["W"] = W
        else:                                                           # weights of the nearest points of the original
            t, w0 = cKDTree(m.V), m.W
            def W(V): q, i = t.query(V, k=3); q = 1 / (q + 1e-4); return (w0[i] * q[..., None]).sum(1) / q.sum(1)[:, None]
            got["W"] = W
        return m, None
    def fewer(m): return (m.V, m.F) if len(m.F) <= target else reduce(m, target)
    castsrc.ALL[name] = src; h = None
    cast.CAST[name] = cast.C(name, free=lambda m: (got["rig"], got["W"], got["clips"]), target=fewer, head=d.get("face_detail", 1.5), ao=d.get("shading", .45), crease=d.get("crease", 60), credit=d.get("credit", ""), eye=tuple(d.get("eye", (.12, 2.2, .5))))
    cast.SCENES[name] = [[(name, 0, 0, 256, 128)]]; ks = cast.build(name); k = ks[0]
    print(f"case {got['kind']}: " + ", ".join(f"{q} = {got['own'].get(q) or 'written'}" for q in KEYS) + f"   triangles {got['n']} -> {len(k['F'])}")
    print("bones (name, parent, x y z) for moves.py:"); [print(f"   {b:26} {str(k['rig'].par[b]):26} {np.round(k['rig'].at[b], 2).tolist()}") for b in k["rig"].bones]
    shutil.move(ROOT / f"tools/_sc_{name}.png", D / "preview.png"); film(cast, k, D / "preview.gif"); joints(k, D / "joints.png"); s = ROOT / f"sdroot/_macro/scenes/{name}.scn"
    if s.stat().st_size > 600 * 1024: die("the scene is larger than 600 KB; use shorter clips or fewer bones")
    print(f"OK  {s.relative_to(ROOT)}   look at models/custom/{name}/preview.gif")


def joints(k, path):
    """front and side view with the joints drawn on top (red: joint, yellow: bone)"""
    from chartex import view
    from PIL import Image, ImageDraw
    o = Image.new("RGB", (900, 560)); r = k["rig"]
    for c, yaw in enumerate((0, -90)):
        im = view([(k["V"], k["F"], k["N"], k["uv_a"], k["img"])], 450, 560, yaw, pitch=0, look=1.55, zoom=1.35, bg=(104, 150, 210)); g = ImageDraw.Draw(im); a = math.radians(yaw)
        def at(p): x, y, z = p; X, Z = math.cos(a) * x + math.sin(a) * z, -math.sin(a) * x + math.cos(a) * z; q = 2.1 * 280 / (9 - Z) * 1.35; return 225 + X * q, 280 - (y - 1.55) * q
        for b in r.bones:
            if r.par[b]: g.line([at(r.at[r.par[b]]), at(r.at[b])], fill=(255, 230, 0), width=2)
        for b in r.bones: x, y = at(r.at[b]); g.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(230, 0, 0)); g.text((x + 5, y - 5), b[:14], fill=(0, 0, 0))
        o.paste(im, (c * 450, 0))
    o.save(path)


def film(cast, k, path):
    """preview: idle, run, act, act2 one after the other"""
    from chartex import view
    from PIL import ImageDraw
    tex = k["img"]; out = []
    for cn, ln, lp, fr in k["clips"]:
        n = int(ln * 12)
        for i in range(n):
            V, N = cast.posed(k, fr[min(len(fr) - 1, round(i / n * len(fr)))]); im = view([(V, k["F"], N, k["uv_a"], tex)], 220, 260, -90 if cn == "run" else -28, pitch=6, look=1.55, zoom=1.35, bg=(104, 150, 210)); ImageDraw.Draw(im).text((6, 5), cn, fill=(255, 255, 255)); out.append(im)
    out[0].save(path, save_all=True, append_images=out[1:], duration=83, loop=0)


def add(a):
    if not re.fullmatch(r"[a-z0-9_]{1,24}", a.name): die("--name: only a-z, 0-9 and _ (at most 24)")
    import cast
    if a.name in cast.SCENES: die(f"'{a.name}' is the name of a built-in scene; choose another one")
    codes = [c.upper() for c in a.code]
    for c in codes:
        if not re.fullmatch(r"[A-Z0-9]{3,4}", c): die(f"game code '{c}': 3 or 4 characters, for example AYW or AYWE. Find it with: python tools/add_model.py code game.nds")
    src = pathlib.Path(a.model).resolve(); D = CUSTOM / a.name
    if not src.exists(): die(f"{src} not found")
    if D.exists() and not a.replace: die(f"models/custom/{a.name} exists already. Edit its scene.json and run 'build {a.name}', or add --replace")
    D.mkdir(parents=True, exist_ok=True); fn = "model.gltf" if src.suffix.lower() == ".gltf" else "model.glb"
    if fn == "model.gltf": to_glb(src, D / fn); fn = src.name
    elif src != (D / fn).resolve(): to_glb(src, D / fn)
    _, _, x = info(D / fn); cl = {q: getattr(a, q) for q in KEYS if getattr(a, q)}
    credit = a.credit or " - ".join(str(x[q]) for q in ("title", "author", "license", "source") if x.get(q))
    d = dict(name=a.name, file=fn, codes=[c[:3] for c in codes], theme=a.theme, enter=a.enter, scale=a.scale, face=a.face, body=a.body, turn=a.turn, up=a.up, triangles=a.triangles, credit=credit or "UNKNOWN - fill in author, link and licence")
    if cl: d["clips"] = cl
    if a.skip: d["skip"] = a.skip
    save(d, D)
    if not credit: print("!! No author/licence found in the file. Write it into scene.json (credit) before you share anything.")
    build(a.name)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q = p.add_subparsers(dest="cmd", required=True)
    x = q.add_parser("info"); x.add_argument("model"); x = q.add_parser("code"); x.add_argument("rom"); x = q.add_parser("build"); x.add_argument("name"); q.add_parser("list"); x = q.add_parser("add"); x.add_argument("model")
    x.add_argument("--name", required=True, help="short name, a-z 0-9 _"); x.add_argument("--code", nargs="+", required=True, help="game code(s), e.g. AYW"); x.add_argument("--theme", choices=THEMES, default="hills"); x.add_argument("--enter", choices=ENTER, default="run"); x.add_argument("--scale", type=float, default=.66); x.add_argument("--face", type=float, default=-28)
    x.add_argument("--body", choices=("auto", "spine", "biped"), default="auto"); x.add_argument("--turn", type=float, default=0, help="degrees, if the model does not face the viewer"); x.add_argument("--up", choices=("y", "z", "-z"), default="y", help="if the model lies on its back or belly"); x.add_argument("--triangles", type=int, default=1300); x.add_argument("--credit"); x.add_argument("--skip", nargs="+", default=[], help="materials to leave out (names from 'info'), e.g. effects, ground"); x.add_argument("--replace", action="store_true")
    for k in KEYS: x.add_argument("--" + k, help="animation of the file to use (part of its name)")
    a = p.parse_args()
    if a.cmd == "info": info(a.model)
    elif a.cmd == "add": add(a)
    elif a.cmd == "code":
        with open(a.rom, "rb") as f: h = f.read(16)
        print(f"title {h[:12].split(bytes(1))[0].decode('ascii', 'replace')}   code {h[12:16].decode('ascii', 'replace')}   -> use --code {h[12:15].decode('ascii', 'replace')}")
    else:
        names = sorted(q.parent.name for q in CUSTOM.glob("*/scene.json"))
        if a.cmd == "list": [print(f"{n:20} games {', '.join(read(n)[0]['codes'])}   theme {read(n)[0]['theme']}   {read(n)[0]['credit'][:90]}") for n in names] or print("nothing added yet")
        else: [build(n) for n in (names if a.name == "all" else [a.name])]


if __name__ == "__main__":
    for q in (sys.stdout, sys.stderr): q.reconfigure(encoding="utf-8", errors="replace")
    main()
