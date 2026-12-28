"""Starts the menu in melonDS with test_card/ as its SD card and takes screenshots.

  python tools/test/run_menu.py                         dualDS.nds, pictures after 8, 11 and 14 seconds
  python tools/test/run_menu.py --times 9,10,11 --keep  leaves the emulator open afterwards
  python tools/test/run_menu.py --rom bench.nds --fast  no 60 FPS limit (for bench.nds: the numbers appear sooner)

melonDS is looked for in test_tools/, in PATH and in the variable MELONDS. It runs from a private copy with its own settings in
test_tools/run/, so your own melonDS settings are never touched. Pictures: test_shots/"""
import argparse, pathlib, platform, re, shutil, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_tools import ROOT, melonds

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--rom", default="dualDS.nds"); ap.add_argument("--times", default="8,11,14"); ap.add_argument("--keep", action="store_true"); ap.add_argument("--fast", action="store_true"); a = ap.parse_args()
exe = melonds(); rom = (ROOT / a.rom).resolve(); card = ROOT / "test_card"; out = ROOT / "test_shots"
if not exe: raise SystemExit("melonDS not found. Run: python tools/test/check_tools.py")
if not rom.exists(): raise SystemExit(f"{rom} not found. Build the menu first (build.sh).")
if not card.exists(): raise SystemExit("test_card/ not found. Run: python tools/test/make_test_card.py")
run = ROOT / "test_tools/run"; run.mkdir(parents=True, exist_ok=True); me = run / pathlib.Path(exe).name
if platform.system() == "Darwin": me = pathlib.Path(exe)
elif not me.exists() or me.stat().st_size != pathlib.Path(exe).stat().st_size: shutil.copy2(exe, me)
for p in run.glob("dldi.bin*"): p.unlink()
q = lambda p: str(p).replace("\\", "/")
(run / "melonDS.toml").write_text(f"""PauseLostFocus = false
LimitFPS = {"false" if a.fast else "true"}
AudioSync = false
TargetFPS = 60.0

[DLDI]
Enable = true
ImageSize = 1
ImagePath = "{q(run / 'dldi.bin')}"
ReadOnly = false
FolderSync = true
FolderPath = "{q(card)}"
""", encoding="utf-8")
out.mkdir(exist_ok=True)
for p in out.glob("shot_*.png"): p.unlink()
if platform.system() == "Windows":
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "tools/test/shot.ps1"), "-Rom", str(rom), "-Out", str(out / "shot"), "-Times", a.times, "-Exe", str(me)] + (["-Keep"] if a.keep else [])
    for n in range(3):                                                  # melonDS sometimes opens without the ROM: try again
        r = subprocess.run(cmd, cwd=run, capture_output=True, text=True, errors="replace"); print(r.stdout.strip(), r.stderr.strip())
        if "was not loaded" not in r.stdout: break
        for f in out.glob("shot_*.png"): f.unlink()
        [f.unlink() for f in run.glob("dldi.bin*")]; print("trying again")
    print("pictures:", *sorted(f.name for f in out.glob("shot_*.png"))); sys.exit(0 if any(out.glob("shot_*.png")) else 1)
p = subprocess.Popen([str(me), str(rom)], cwd=run); t0 = time.time()
for t in a.times.split(","):
    time.sleep(max(0, float(t) - time.time() + t0)); f = str(out / f"shot_{t}.png")
    if platform.system() == "Darwin": subprocess.run(["screencapture", "-x", f])
    elif shutil.which("import"): subprocess.run(["import", "-window", "root", f])
    else: print("no screenshot program (install ImageMagick)"); break
if not a.keep: p.terminate()
