"""Example: movements for a model WITH a skeleton (case B, or on top of the file's own idle animation in case A).
Copy to models/custom/<name>/moves.py and use the bone names that "add_model.py build <name>" prints.
Written for models/giratina.glb. Angles in degrees; positions in units where the character is 3 high."""
from charrig import *                                                   # seq, add, over, osc, win, math ...

L_WING = ("LFeelerA2_052", "LFeelerA3_053", "LFeelerA4_054", "LFeelerA5_055"); R_WING = ("RFeelerA2_0102", "RFeelerA3_0103", "RFeelerA4_0104", "RFeelerA5_0105")
NECK = ("Neck1_049", "Neck2_050", "Neck3_095"); TAIL = ("Tail1_019", "Tail3_021")


def wings(p, angle):                                                    # each part follows a little: looks soft
    for i, (l, r) in enumerate(zip(L_WING, R_WING)): p[l] = (0, 0, angle * .5 ** i); p[r] = (0, 0, -angle * .5 ** i)
    return p


def idle(t, L=4.):                                                      # loop: use only whole waves in L seconds
    p = dict(root=(0, .02 * osc(t, 2 / L), 0), head=(3 * osc(t, 2 / L, -.2), 8 * osc(t, 1 / L), 0))
    for i, b in enumerate(NECK): p[b] = (2 * osc(t, 2 / L, -.08 * i), 4 * osc(t, 1 / L, -.10 * i), 0)
    for i, b in enumerate(TAIL): p[b] = (0, 12 * osc(t, 1 / L, -.15 * i), 0)
    return wings(p, 10 * osc(t, 2 / L))


def roar(t, T=1.7):                                                     # pull back, thrust forward, shake, return
    rest = wings({"root": (0, 0, 0), "head": (0, 0, 0), **{b: (0, 0, 0) for b in NECK}}, 0)
    back = wings(over(rest, root=(0, .05, -.10), head=(10, 0, 0), **{b: (-12, 0, 0) for b in NECK}), -25)
    out = wings(over(rest, root=(0, -.04, .12), head=(-24, 0, 0), **{b: (12, 0, 0) for b in NECK}), 45)
    p = seq(t, [(0, rest), (.35, back, "out"), (.55, out, "in"), (1.15, out), (T, rest, "io")])
    return add(p, head=(0, 7 * osc(t, 5) * win(t, .5, 1.25, .1), 0))


# name: (seconds, loop?, function). What you leave out keeps its automatic movement (or the animation of the file).
CLIPS = {"idle": (4.0, True, idle), "act": (1.7, False, roar)}
