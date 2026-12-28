import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
DISC_EYES = True
import m64fam; m64fam.setup(globals(), "bmario")
DECIMATE = 250
FLOOR = .22
KEEP = ("eyeW", "eyeB", "eyeK", "eyeH", "brow")
VECTOR = {}
