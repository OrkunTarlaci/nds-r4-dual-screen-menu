"""Super Mario 64 DS: Mario (mario_64_mario.glb, 21 kati parca). Kaynak: 2903jmds (sketchfab.com/2903jmds), CC BY 4.0"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import *
_T = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = next((q for q in (os.path.join(_T, "..", "models", "ch_m64_src.glb"), os.path.join(_T, "_src", "ch_m64_src.glb")) if os.path.exists(q)), "ch_m64_src.glb")
CREDIT = "Model: Mario 64 Mario - 2903jmds (sketchfab.com/2903jmds), CC BY 4.0"
Z0 = -2.65
JOINTS = [("hips", None, (0, -.40, Z0)), ("chest", "hips", (0, -.31, Z0)), ("head", "chest", (0, -.18, Z0)),
          ("shL", "chest", (.09, -.22, Z0)), ("elL", "shL", (.19, -.31, Z0 - .03)), ("shR", "chest", (-.09, -.22, Z0)), ("elR", "shR", (-.19, -.31, Z0 - .03)),
          ("legL", "hips", (.08, -.42, Z0)), ("knL", "legL", (.08, -.56, Z0)), ("legR", "hips", (-.08, -.42, Z0)), ("knR", "legR", (-.08, -.56, Z0))]
PART = {"Material_0": "head", "Material_1": "head", "Material_2": "head", "Material_3": "head", "Material_4": "head",
        "Material_10": "legL", "Material_7": "legR", "Material_9": "knL", "Material_6": "knR", "Material_8": "knL", "Material_5": "knR",
        "Material_11": "elR", "Material_12": "elR", "Material_13": "shR", "Material_14": "shL", "Material_16": "elL", "Material_15": "elL",
        "Material_17": "hips", "Material_18": "chest", "Material_19": "chest", "Material_20": "chest"}
def bone(m, p): return PART[m]
import meshio
U = src_height(meshio.load_glb(SRC)[0]) / 3
RIG_CLIPS = life(rest=45, hang=72, u=U, acts=("jump", "spin"), stride=1.1, bounce=1.2, xs=-1)
CLIPS = GLB_CLIPS
BONES = {"HEAD": "head", "HAND": "elR", "HANDL": "elL"}
VECTOR = {"Material_1": (.30, 70)}
FACE_SHARE = .55
BASE_SPLIT_ONLY = True
POINTS = {"EYE": color_point(SRC, "Material_1", lambda r, g, b: b > 150 and r < 120, 1)}
