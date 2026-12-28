"""STEP 0 - which programs are missing for building and testing?   python tools/test/check_tools.py
Installs nothing. Prints what was found, what is missing and the official address of each program."""
import importlib.util, os, pathlib, platform, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]; WIN = platform.system() == "Windows"; bad = 0
PY = dict(numpy="numpy", scipy="scipy", PIL="pillow", cv2="opencv-python", xatlas="xatlas", fast_simplification="fast-simplification", pymeshlab="pymeshlab", trimesh="trimesh", embreex="embreex", numba="numba", skimage="scikit-image", matplotlib="matplotlib", rtree="rtree")


def line(ok, name, note, need=True):
    global bad
    bad += need and not ok; print(f"[{'OK' if ok else 'MISSING' if need else 'optional'}] {name}: {note}")


def run(cmd):
    try: r = subprocess.run(cmd, capture_output=True, timeout=40); return r.returncode == 0, (r.stdout + r.stderr).replace(b"\0", b"").decode("utf-8", "replace").strip()
    except (OSError, subprocess.TimeoutExpired): return False, ""


def melonds():
    c = [os.environ.get("MELONDS"), shutil.which("melonDS"), shutil.which("melonDS.exe")] + [str(p) for d in ("test_tools", "melonDS") for p in (ROOT / d).rglob("melonDS*") if p.is_file() and p.suffix.lower() in (".exe", ".appimage", "")]
    c += ["/Applications/melonDS.app/Contents/MacOS/melonDS"]; return next((p for p in c if p and os.path.isfile(p)), None)


if __name__ == "__main__":
    line(sys.version_info >= (3, 10), "Python", f"{platform.python_version()} (3.10 or newer; https://www.python.org/downloads/)")
    miss = [pip for mod, pip in PY.items() if importlib.util.find_spec(mod) is None]
    line(not miss, "Python packages", "all there" if not miss else "run: python -m pip install -r requirements.txt   (missing: " + ", ".join(miss) + ")")
    line(bool(shutil.which("git")), "Git", "https://git-scm.com/downloads", need=False)
    if WIN:
        ok, _ = run(["wsl", "-e", "true"]); line(ok, "WSL (Linux inside Windows)", "ready" if ok else "in an administrator PowerShell: wsl --install -d Ubuntu   then restart. https://learn.microsoft.com/windows/wsl/install")
        sh = ["wsl", "-e", "sh", "-c"]
    else: ok, sh = True, ["sh", "-c"]
    b, _ = run(sh + ["test -f /opt/blocksds/core/sys/default_makefiles/rom_arm9/Makefile && test -x /opt/wonderful/toolchain/gcc-arm-none-eabi/bin/arm-none-eabi-gcc"]) if ok else (False, "")
    line(b, "BlocksDS (DS compiler)", "ready" if b else "https://blocksds.skylyrac.net/docs/setup/linux/  (steps: docs/TEST_TOOLS.md)")
    m, _ = run(sh + ["command -v make"]) if ok else (False, ""); line(m, "make", "ready" if m else "inside Linux: sudo apt install make")
    e = melonds(); line(bool(e), "melonDS (DS emulator)", e or "https://melonds.kuribo64.net/downloads.php  -> unpack into the folder test_tools/ of this project")
    if not WIN: line(bool(shutil.which("import") or shutil.which("screencapture")), "screenshots", "ImageMagick ('import') on Linux, built in on macOS; or press the screenshot key by hand", need=False)
    line(bool(shutil.which("blender")), "Blender", "only for .fbx/.blend models or for repairing a model: https://www.blender.org/download/", need=False)
    print("\nEverything needed is installed." if not bad else f"\n{bad} thing(s) missing. Install those first, then run this again."); sys.exit(bool(bad))
