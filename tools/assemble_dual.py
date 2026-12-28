"""cift ekranli menu: _part1 + _io_dual + _part3 + _boss + _hooh + _glb + _pika + _ch + _gira + _link + _st + _scenes + _ui_dual -> main.c"""
import json, pathlib, re

S = pathlib.Path(__file__).resolve().parent.parent / "source"
PARTS = ("_part1.txt", "_io_dual.txt", "_part3.txt", "_boss.txt", "_hooh.txt", "_glb.txt", "_pika.txt", "_ch.txt", "_gira.txt", "_link.txt", "_st.txt", "_scenes.txt", "_ui_dual.txt")
out = "".join((S / p).read_text(encoding="utf-8") for p in PARTS)
# models/custom/*/scene.json (tools/add_model.py): extra characters, no C code to write
C = []
for p in sorted((S.parent / "models" / "custom").glob("*/scene.json")):
    d = json.loads(p.read_text(encoding="utf-8")); from add_model import THEMES, ENTER
    if not re.fullmatch(r"[a-z0-9_]{1,24}", d["name"]) or not all(re.fullmatch(r"[A-Z0-9]{3}", c) for c in d["codes"]): raise SystemExit(f"{p}: wrong name or game code")
    C.append(d)
if len(C) > 200: raise SystemExit("at most 200 added models")
rows = "".join(f'    {{ {THEMES[d["theme"]]}, 1, {{ {{ EN_{ENTER[ENTER.index(d["enter"])].upper()}, 0, 0.95f, -5.2f, {float(d["scale"]):.3f}f, {float(d["face"]):.1f}f, 1.0f }} }}, "{d["name"]}" }},   // {24 + i}\n' for i, d in enumerate(C))
code = "".join(f'if (!memcmp(code, "{c}", 3)) g->boss = {24 + i}; ' for i, d in enumerate(C) for c in d["codes"])
out = out.replace("    /*CUSTOM_SCENES*/\n", rows).replace("        /*CUSTOM_CODES*/\n", f"        {code}\n" if code else "")
(S / "main.c").write_text(out, encoding="utf-8", newline="\n")
print("main.c yazildi", len(out.splitlines()), "satir")
if C: print("eklenen modeller / added models:", ", ".join(d["name"] for d in C))
