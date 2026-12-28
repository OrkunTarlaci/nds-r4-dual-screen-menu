"""Measures the speed of the scenes.   python tools/test/make_bench.py 0      (games 0-7 of the list; 8: games 8-15 ...)
Makes bench_build/ (a copy with a stopwatch in it). Then:
  build:  bash bench_build/build.sh bench        (Windows: wsl -u root -- bash bench_build/build.sh bench)
  run:    copy bench_build/bench.nds here, python tools/test/run_menu.py --rom bench.nds --fast --times 25,40,60
After 8 x 5.5 s the menu shows one line per game:   index: polygons/vertices k<missed> <average>-<slowest> h<free KB>
Good: polygons under 2048, vertices under 6144, k0 (no missed frame), slowest under 160 (= 16.0 ms), more than 300 KB free.
This is a measurement in an emulator; the real console can be a little slower, so stay clearly below the limits."""
import pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]; D = ROOT / "bench_build"; first = int(sys.argv[1]) if len(sys.argv) > 1 else 0
BENCH = "#define FIRST_ %d\n" % first + r"""static int bF = 0, pM[8], vM[8], miss[8], hp[8]; static u32 tM[8], tS[8], t0; static char bm[500];
#define CV_T 330
#define BENCH_KEYS bF++; t0 = cpuGetTiming(); { int k_ = (bF - 1) / CV_T, f_ = (bF - 1) % CV_T; if (k_ < 8) { if (f_ == 0) { int q = FIRST_ + k_; if (q > carN[0] - 1) q = carN[0] - 1; sel[0] = q; pos = q; } } }
#define BENCH_END { u32 dt = cpuGetTiming() - t0; int k_ = (bF - 1) / CV_T, f_ = (bF - 1) % CV_T; if (k_ < 8 && f_ > 30) { int p = GFX_POLYGON_RAM_USAGE, v = GFX_VERTEX_RAM_USAGE; if (p > pM[k_]) pM[k_] = p; if (v > vM[k_]) vM[k_] = v; if (dt > tM[k_]) tM[k_] = dt; tS[k_] += dt / 300; if (dt > 540000) miss[k_]++; if (f_ == 320) hp[k_] = ((int)(getHeapLimit() - getHeapEnd()) + (int)mallinfo().fordblks) / 1024; } \
  if (bF == 8 * CV_T + 2) { int o = 0; for (int i = 0; i < 8; i++) o += snprintf(bm + o, sizeof(bm) - o, "%d: %d/%d k%d %lu-%lu h%d\n", FIRST_ + i, pM[i], vM[i], miss[i], tS[i] * 10 / 33514, tM[i] * 10 / 33514, hp[i]); } if (bF > 8 * CV_T + 2) { beginFront(); box(0, 24, 255, 175, 0, 31); char *q = bm; for (int l = 0; l < 8; l++) { char ln[90]; int c = 0; while (*q && *q != '\n' && c < 89) ln[c++] = *q++; ln[c] = 0; if (*q) q++; drawText(0, 4, 26 + l * 18, ln, C_WHITE, 31, 0); } } }
"""
if D.exists():
    if not (D / "build.sh").exists(): raise SystemExit("bench_build/ was not made by this script")
    shutil.rmtree(D)
D.mkdir(); [shutil.copytree(ROOT / n, D / n) for n in ("arm7", "bootloader", "universal", "source")]; [shutil.copyfile(ROOT / n, D / n) for n in ("Makefile", "build.sh")]
p = D / "source/main.c"; s = p.read_text(encoding="utf-8")
s=re.sub(r"#ifdef MACRO_AUTOTEST\n.*?#endif\n","",s,flags=re.S)
s=re.sub(r"#ifdef MACRO_PERF\n.*?#endif\n","",s,flags=re.S)
a="        int n = carN[curTab];\n        if (intro > 20) {"
assert s.count(a)==1
s=s.replace(a,"        BENCH_KEYS\n"+a)
a="static void menu(void)\n{"
assert s.count(a)==1
s=s.replace(a,BENCH+"\n"+a)
a="        end2D();\n        endFrame2();\n    }\n}\n\n// ================================================================== giris"
assert s.count(a)==1
s=s.replace(a,"        end2D();\n        BENCH_END\n        endFrame2();\n    }\n}\n\n// ================================================================== giris")
a="    initInsetTab();\n"; assert s.count(a)==1
s=s.replace(a,a+"    cpuStartTiming(0);\n")
p.write_text(s, encoding="utf-8", newline="\n"); print("bench_build/ is ready; games", first, "to", first + 7)
