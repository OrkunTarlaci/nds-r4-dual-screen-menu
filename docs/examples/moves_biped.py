"""Example: movements for a figure WITHOUT a skeleton, added with --body biped (arms and legs are created for it).
Copy to models/custom/<name>/moves.py. Pose words are explained in docs/ADD_3D_MODELS.md."""
from charrig import *

STAND = dict(aL=(17, 25), fL=(30, 62), aR=(17, 25), fR=(30, 62))        # arms hang down, elbows slightly bent


def hello(t, T=1.7):                                                   # raises the right hand and holds it
    up = over(STAND, aR=(70, 60), fR=(160, 120), head=(-6, 0, 6)); return seq(t, [(0, STAND), (.40, up, "out"), (1.20, up), (T, STAND, "io")])


def cheer(t, T=2.4):                                                    # both arms up, three little jumps
    k = win(t, 0, T, .3); h = abs(math.sin(math.pi * t / .8)); up = over(STAND, aL=(150, 10), aR=(150, 10), fL=(165, 10), fR=(165, 10), root=(0, .22 * h, 0), air=1 if h > .15 else 0, sq=.95 + .09 * h, head=(-12, 0, 0)); return mix(STAND, up, k)


CLIPS = {"act": (1.7, False, hello), "act2": (2.4, False, cheer)}
