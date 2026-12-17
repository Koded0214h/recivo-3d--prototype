"""Builds the leaking roof job. Run with:  npm run models

x: along the ridge, y: front (-) to back (+), z: ground up. All in centimetres.
The front of the house is left open so the leak shows inside.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import kit  # noqa: E402
from kit import *  # noqa: E402,F403

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
kit.SCALE = 0.0125
clear()

PITCH = 22
COS, SIN = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
EAVE_Y, EAVE_Z = -150, 238
SLOPE = 150 / COS  # eave to ridge, along the roof


def on_roof(x, up, lift=0):
    """Point on the front slope: `up` from the eave, `lift` off the underside of the sheets."""
    return (x, EAVE_Y + up * COS - lift * SIN, EAVE_Z + up * SIN + lift * COS)


def on_back(x, up, lift=0):
    x, y, z = on_roof(x, up, lift)
    return (x, -y, z)


# ------------------------------------------------------------- materials

fine = noise(1024, 1, 1, 0.9)
blotch = noise(1024, 1, 1, 2.0)


def spangle(n=1024, cells=900):
    """The crystal pattern on galvanised steel: flat patches, each a slightly different grey."""
    pts = rng.random((cells, 2))
    tone = rng.random(cells)
    yy, xx = np.mgrid[0:n, 0:n] / n
    best, out = np.full((n, n), 9.0), np.zeros((n, n))
    for (px, py), t in zip(pts, tone):
        dx, dy = np.abs(xx - px), np.abs(yy - py)
        d = np.minimum(dx, 1 - dx) ** 2 + np.minimum(dy, 1 - dy) ** 2
        near = d < best
        best[near], out[near] = d[near], t
    return out


flake = spangle()
streak = noise(1024, 4, 0.25, 1.4)
material("zinc_old", color_map=mix((0.53, 0.55, 0.56), (0.68, 0.69, 0.69), flake * 0.2 + streak * 0.8), metal=1,
         rough_map=0.44 + 0.03 * flake + 0.16 * streak, height=blotch, bump=1.5, tile=42)
material("zinc_new", color_map=mix((0.8, 0.82, 0.84), (0.88, 0.89, 0.9), flake), metal=1, rough_map=0.3 + 0.025 * flake, height=blotch, bump=0.5, tile=42)
material("under", "#4a4b4b", rough=0.95)
material("dim", "#0b0a09", rough=1, alpha=0.85)
material("screw", "#c9ccce", metal=1, rough_map=0.22 + 0.15 * fine, tile=5)
material("bolt", "#8e9295", metal=1, rough_map=0.4 + 0.2 * fine, tile=5)
material("rubber", "#17181a", rough=0.8)
material("red", "#b3261e", rough=0.45)

n = 1024
v = np.linspace(0, 1, n, endpoint=False)[:, None]
warp = noise(n, 0.5, 2.2, 2.2)
fibre = noise(n, 0.06, 3, 0.9)
ring = (0.5 + 0.5 * np.sin(math.tau * (v * 5 + warp * 3))) ** 1.6
pine = np.clip(ring * 0.35 + fibre * 0.45 + warp * 0.2, 0, 1)
material("pine", color_map=mix((0.82, 0.66, 0.45), (0.58, 0.41, 0.25), pine), rough_map=0.62 + 0.2 * fibre, height=1 - fibre, bump=2.2, tile=45)

material("render", color_map=mix((0.83, 0.75, 0.6), (0.9, 0.84, 0.71), blotch), rough=0.92, height=fine * 0.6 + blotch * 0.4, bump=2.2, tile=70)
material("concrete", color_map=mix((0.5, 0.49, 0.47), (0.63, 0.62, 0.59), blotch * 0.7 + fine * 0.3), rough=0.85, height=fine, bump=1.2, tile=80)
material("paint", "#eceae4", rough=0.5)
grit = noise(1024, 1, 1, 0.6)
material("soil", color_map=mix((0.47, 0.28, 0.18), (0.67, 0.44, 0.29), np.clip(blotch * 0.65 + grit * 0.35, 0, 1)), rough=0.97, height=grit * 0.5 + blotch * 0.5, bump=5, tile=420)
material("grass", "#58772f", rough=0.8)
material("cloth", color_map=mix((0.2, 0.36, 0.42), (0.27, 0.45, 0.5), fine), rough=0.95, height=noise(1024, 3, 3, 0.4), bump=2, tile=30)
material("alu", color_map=mix((0.72, 0.73, 0.74), (0.82, 0.83, 0.84), noise(1024, 0.04, 4, 0.5)), metal=1, rough=0.34, tile=30)
material("water", "#bfe0ee", rough=0.03, alpha=0.6)
material("wet", "#3d4a52", rough=0.03, alpha=0.55)

# One picture for the whole damaged sheet: rust spreading from the hole and running down the slope.
WIDE, LONG, HOLE_U, HOLE_V = 88, 164, 9, 101
h, w = 1640, 880
vv, uu = np.mgrid[0:h, 0:w]
uu, vv = uu / w * WIDE - WIDE / 2, vv / h * LONG
tex = lambda t: np.tile(t, (2, 1))[:h, :w]
rough_edge = tex(noise(1024, 1, 1, 1.5))
dist = np.hypot(uu - HOLE_U, (vv - HOLE_V) * 0.85)
below = np.clip((HOLE_V - vv) / 90, 0, 1)
run = np.exp(-(((uu - HOLE_U) / (5 + 9 * below)) ** 2)) * (vv < HOLE_V) * (1 - below) ** 0.7
rust = np.clip(np.clip(1.5 - dist / 13, 0, 1) + run * 0.9 + np.clip(0.75 - (vv / 14), 0, 1) * 0.8 + (rough_edge - 0.62) * 1.3, 0, 1)
rust = np.clip((rust - 0.25 + (tex(fine) - 0.5) * 0.7 + (rough_edge - 0.5) * 0.6) * 1.7, 0, 1)
base = mix((0.48, 0.49, 0.49), (0.64, 0.645, 0.64), tex(flake) * 0.2 + tex(streak) * 0.8)
brown = mix(mix((0.27, 0.12, 0.06), (0.56, 0.27, 0.11), tex(fine)), (0.67, 0.39, 0.19), np.clip(rough_edge - 0.35, 0, 1))
rusted = material("rusted", color_map=base * (1 - rust[..., None]) + brown * rust[..., None], rough_map=np.clip(0.5 + 0.42 * rust, 0, 1),
                  height=tex(fine) * rust + tex(blotch) * 0.4, bump=3, tile=1)
# Rust isn't metal, so it needs its own metalness instead of one number.
orm = np.stack([np.ones_like(rust), np.clip(0.5 + 0.42 * rust, 0, 1), 1 - rust], -1)
bpy.data.images["rusted_orm"].pixels.foreach_set(np.concatenate([orm, np.ones((h, w, 1))], -1).astype(np.float32).ravel())
bpy.data.images["rusted_orm"].pack()

# ---------------------------------------------------------------- sheets

CRESTS = (-40, -20, 0, 20, 40)
RIB = 3.0


def rib(u):
    """Height of the folded profile across the sheet."""
    for c in CRESTS:
        d = abs(u - c)
        if d < 4:
            return RIB * min(1, (4 - d) / 2)
    d = min(abs(u - c - 10) for c in (-40, -20, 0, 20))
    return 0.35 * max(0, 1 - d / 1.2)


def sheet(mat, worn=False):
    us = sorted({max(-44, min(44, c + o)) for c in CRESTS for o in (-4, -2.15, -1.85, 1.85, 2.15, 4)}
                | {c + 10 + o for c in (-40, -20, 0, 20) for o in (-1.2, 0, 1.2)} | {-44, 44})
    vs = [LONG * i / 6 for i in range(7)]
    if worn:
        us = sorted(set(us) | {k * 0.8 for k in range(-14, 37)})
        vs = sorted(set(LONG * i / 41 for i in range(42)) | {HOLE_V - 18 + 0.8 * k for k in range(46)})
    r = random.Random(4)
    ph = [r.uniform(0, math.tau) for _ in range(6)]

    def lift(u, v):
        z = rib(u)
        if worn:
            z += 0.35 * math.sin(u * 0.13 + ph[0]) * math.sin(v * 0.07 + ph[1])
            d = math.hypot(u - HOLE_U, v - HOLE_V)
            z -= 1.3 * math.exp(-((d / 11) ** 2))
            z += 5.5 * max(0, (-u - 18) / 26) ** 2 * max(0, 1 - v / 42) ** 2  # corner lifted by the wind
        return z

    def outline(du, dv):
        """How far a point is from the hole's middle, and how far the torn edge is in that direction."""
        a = math.atan2(dv, du)
        edge = 5.4 + 1.5 * math.sin(2 * a + ph[2]) + 1.1 * math.sin(3 * a + ph[3]) + 0.7 * math.sin(7 * a + ph[4]) + 0.5 * math.sin(11 * a + ph[5])
        return math.hypot(du * 1.25, dv * 0.8), edge

    def at(u, v):
        if worn:
            d, edge = outline(u - HOLE_U, v - HOLE_V)
            if abs(d - edge) < 0.7:  # slide onto the edge, so the hole isn't made of square steps
                u, v = HOLE_U + (u - HOLE_U) * edge / d, HOLE_V + (v - HOLE_V) * edge / d
        return u, v

    grid = [[at(u, v) for u in us] for v in vs]
    uv = (lambda u, v: ((u + 44) / WIDE, v / LONG)) if worn else (lambda u, v: (u, v))
    out = Geo()
    for drop in (0, 0.09):
        g = patch([[(u, v, lift(u, v) - drop) for u, v in row] for row in grid], "under" if drop else mat, [[uv(u, v) for u, v in row] for row in grid])
        if worn:
            keep = []
            for i, f in enumerate(g.f):
                c = sum((g.v[j] for j in f), Vector()) / 4
                d, edge = outline(c.x - HOLE_U, c.y - HOLE_V)
                pin = math.hypot(c.x + 3.5, c.y - HOLE_V + 9) < 1.3 or math.hypot(c.x - 17, c.y - HOLE_V - 6) < 1.1
                if d > edge and not pin:
                    keep.append(i)
            g.f, g.uv, g.m = [g.f[i] for i in keep], [g.uv[i] for i in keep], [g.m[i] for i in keep]
        out += g
    return out.at(y=-LONG / 2)


MID = 76  # middle of a sheet, measured up from the eave
ROWS = {"bottom": 10, "middle": 80, "top": 150}
hex_head = lambda mat: hex_nut(0.62, 0.05, 0.28, 0.95, mat, 0.08, 36) + lathe([(0, 0.28), (1.05, 0.28), (1.05, 0.1), (0, 0.1)], mat, 28)

group("Roof sheets")
good = sheet("zinc_old")
for i, x in enumerate((-160, -80, 80, 160), 1):
    piece(f"sheet_{i}", "Roof sheet", good, on_roof(x, MID, 0.1 * i), (0, -10, 62), share="sheet", tilt=PITCH, about="Zinc sheet. Each one laps over the next so rain can't get between them.")
# Daylight reaches everywhere in the app, so a dark pane under the hole stands in for the dim roof space.
dim = lathe([(0, -1.7), (12, -1.7), (12, -1.8), (0, -1.8)], "dim", 32).at(HOLE_U, HOLE_V - LONG / 2, 0)
piece("damaged_sheet", "Rusted sheet", sheet("rusted", True) + dim, on_roof(0, MID, 0.5), (0, -10, 62), tilt=PITCH, smooth=40, about="Rusted right through. Rain comes in at the hole.")
piece("new_sheet", "New sheet", sheet("zinc_new"), on_roof(128, MID - 8, 4.5), (0, -40, 96), tilt=PITCH, about="Same profile as the old one, so the ribs fit together.")
for i, x in enumerate((-160, -80, 0, 80, 160), 1):
    piece(f"back_sheet_{i}", "Back roof sheet", good.rot("Z", 180), on_back(x, MID, 0.1 * i), (0, 34, 62), share="back_sheet", tilt=-PITCH, about="Covers the back of the house.")

cap = [(-21, -21 * SIN / COS), (-20.6, -20.6 * SIN / COS + 0.35)] + [(-3.2, -3.2 * SIN / COS)]
cap += [(2.9 * math.cos(q), 2.2 * math.sin(q)) for q in (math.pi * (1 - k / 12) for k in range(13))]
cap += [(-y, z) for y, z in cap[:3][::-1]]
RIDGE = EAVE_Z + 150 * SIN / COS
for i, x in enumerate((-136, 0, 136), 1):
    piece(f"ridge_cap_{i}", "Ridge cap", folded(cap, -71, 71, "zinc_old").at(0, 0, 0.12 * i), (x, 0, RIDGE + 4.2), (0, 0, 108), share=f"cap{i}", about="Folded strip that covers the gap where the two slopes meet.")

# ---------------------------------------------------------------- screws

group("Screws and washers")
TOP = RIB + 0.5
shank = thread(0.3, -5.2, 0.12, "screw", 0.28, 0.1, 18) + lathe([(0.22, -5.2), (0.16, -5.6), (0.02, -6.6)], "screw", 14)
screw = hex_head("screw") + shank
seal = lathe([(0.32, -0.28), (1.15, -0.28), (1.22, -0.1), (1.05, 0.1), (0.32, 0.1)], "rubber", 28, closed=True)
for row, up in ROWS.items():
    for k, u in enumerate((-20, 0, 20), 1):
        at = on_roof(u, up, TOP + 0.3)
        piece(f"screw_{row}_{k}", f"Roof screw, {row} row", screw, at, (0, -24, 98), share="screw", tilt=PITCH, about="Goes through the rib of the sheet into the timber below.")
        piece(f"washer_{row}_{k}", f"Rubber washer, {row} row", seal, at, (0, -17, 82), share="seal", tilt=PITCH, about="Seals the screw hole so it doesn't leak.")

# The rest of the roof's screws are fixed, so each sheet's set is one light piece.
for i, x in enumerate((-160, -80, 80, 160), 1):
    g = Geo()
    for up in ROWS.values():
        for u in (-20, 0, 20):
            g += (hex_head("bolt") + lathe([(1.2, 0.12), (1.2, -0.2), (0.3, -0.2)], "rubber", 20)).at(u, up - MID, TOP + 0.1 * i - 0.2)
    piece(f"sheet_screws_{i}", "Roof screws", g, on_roof(x, MID), (0, -24, 98), share=f"set{i}", tilt=PITCH, about="Nine screws and washers hold down each sheet.")
for k in range(6):
    s, dx = (-1, 1)[k // 3], (-52, -12, 32)[k % 3]
    at = (dx, s * 15, RIDGE + 4.2 - 15 * SIN / COS + 0.6)
    piece(f"cap_screw_{k + 1}", "Ridge cap screw", screw, at, (0, 0, 132), share="screw", tilt=-PITCH * s, about="Holds the ridge cap down.")
for i, x in ((1, -136), (3, 136)):
    g = Geo()
    for s in (-1, 1):
        for dx in (-52, -12, 32):
            g += hex_head("bolt").rot("X", -PITCH * s).at(dx, s * 15, -15 * SIN / COS + 0.35)
    piece(f"cap_screws_{i}", "Ridge cap screws", g, (x, 0, RIDGE + 4.2), (0, 0, 132), share="cap_set", about="Hold the ridge cap down on both sides.")

dish = lathe([(0, 0), (12.3, 0), (13.4, 0.7), (14.3, 3), (14.7, 3), (13.8, 0.4), (12.5, -0.4), (0, -0.4)], "screw", 56) + lathe([(0, -0.4), (7, -0.4), (7, -1.2), (0, -1.2)], "red", 32)
DISH = (-72, 58)
group("Tools")
piece("dish", "Magnetic dish", dish, on_roof(*DISH, 4.8), (0, -50, 92), tilt=PITCH, about="Sticks to the roof and holds the loose screws.")

# ---------------------------------------------------------------- timber

group("Timber")
for name, up in (("Bottom", 10), ("Middle", 80), ("Top", 150)):
    for side, place, t in (("front", on_roof, PITCH), ("back", on_back, -PITCH)):
        g = box((-203, 203), (-2.5, 2.5), (-5, 0), "pine", 0.15, "x")
        piece(f"purlin_{side}_{name.lower()}", f"{name} purlin, {side}", g, place(0, up), (0, -8 if side == "front" else 12, 30), tilt=t, about="Runs across the rafters. The sheets are screwed to it.")
piece("ridge_board", "Ridge board", box((-203, 203), (-1.6, 1.6), (-14, 0), "pine", 0.15, "x").at(0, 0, RIDGE - 4.5), (0, 0, RIDGE - 10), (0, 0, 44), about="The rafters meet here at the top of the roof.")

TIE = 234
plate_nails = [(-4, -2.5), (-1.3, 2.5), (1.3, -2.5), (4, 2.5), (-4, 2.5), (4, -2.5)]
for i, x in enumerate((-160, -80, 0, 80, 160), 1):
    for side, place, t, s in (("front", on_roof, PITCH, 1), ("back", on_back, -PITCH, -1)):
        g = box((-2.5, 2.5), (-SLOPE / 2, SLOPE / 2 - 2), (-10, 0), "pine", 0.15, "y", (9, 4))
        piece(f"rafter_{side}_{i}", f"Rafter, {side}", g if s > 0 else g.rot("Z", 180), place(x, SLOPE / 2, -5), tilt=t, share=f"rafter{s}", about="Sloping timber that carries the roof down to the wall.")
    piece(f"tie_beam_{i}", "Tie beam", box((2.6, 7.4), (-122, 122), (-5, 5), "pine", 0.15, "y", (3, 8)), (x, 0, TIE + 6), share="tie", about="Stops the rafters pushing the walls apart.")
    piece(f"king_post_{i}", "King post", box((-2.5, 2.5), (-4, 4), (-23, 23), "pine", 0.15, "z", (5, 2)), (x, 0, TIE + 25), share="king", about="Holds the middle of the truss up.")
    for side, s in (("front", -1), ("back", 1)):
        a, b = Vector((0, s * 4, TIE + 4)), Vector((0, s * 62, TIE + 29))
        d = b - a
        g = box((-2.4, 2.4), (0, d.length), (-3.6, 3.6), "pine", 0.15, "y", (2, 6)).rot("X", math.degrees(math.atan2(d.z, d.y)))
        piece(f"strut_{side}_{i}", f"Strut, {side}", g, (x, a.y, a.z), share=f"strut{s}", about="Props up the middle of the rafter.")
        strap = box((-2.9, -2.6), (-6, 6), (-5, 5), "bolt", 0.06)
        for ny, nz in plate_nails:
            strap += lathe([(0, 0.25), (0.45, 0.15), (0.5, 0)], "bolt", 10).rot("Y", -90).at(-2.9, ny, nz)
        piece(f"nail_plate_{side}_{i}", "Nail plate", strap, (x, s * 112, TIE + 7), (-9, 0, 0), share="strap", about="Steel plate that ties the truss joint together.")
for side, s in (("front", -1), ("back", 1)):
    piece(f"wall_plate_{side}", f"Wall plate, {side}", box((-190, 190), (-5, 5), (-3.7, 3.7), "pine", 0.15, "x").at(0, s * 120, 230), (0, s * 120, 230), (0, 0, -6), about="Timber on top of the wall. The trusses sit on it.")
    piece(f"fascia_{side}", f"Fascia board, {side}", box((-203, 203), (-1.1, 1.1), (-9, 9), "paint", 0.2, "x").at(0, s * 150.5, 227), (0, s * 150.5, 227), (0, s * 20, 0), about="Covers the rafter ends and carries the gutter.")

# ---------------------------------------------------------------- gutter

group("Gutter")
GY, GZ = -159.4, 232
half = [(-7.6, 0.9), (-7.2, 0.5)] + [(7 * math.cos(q), 7 * math.sin(q)) for q in (math.pi + math.pi * k / 20 for k in range(21))]
piece("gutter", "Gutter", folded(half, -206, 206, "paint", 0.25).at(0, GY, GZ), (0, GY, GZ), (0, -38, 0), smooth=40, about="Catches the rain from the roof.")
for i, x in enumerate((-160, -80, 0, 80, 160), 1):
    ring_ = [(7.5 * math.cos(q), 7.5 * math.sin(q)) for q in (math.pi + math.pi * k / 16 for k in range(17))]
    g = folded(ring_ + [(7.5, 3)], -1.2, 1.2, "bolt", 0.3)
    for z in (0.4, 2.1):
        g += phillips_screw(2.2, "bolt", 0.5, 0.2).to_front().at(0, 7.1, z)
    piece(f"gutter_bracket_{i}", "Gutter bracket", g, (x, GY, GZ), (0, -20, 0), share="bracket", about="Holds the gutter to the fascia board.")
for name, x in (("left", -206), ("right", 206)):
    end = Geo()
    end.v = [Vector((0, 7.3 * math.cos(q), 7.3 * math.sin(q))) for q in (math.pi + math.pi * k / 20 for k in range(21))]
    end.f, end.uv, end.m = [tuple(range(21))], [[(0, 0)] * 21], ["paint"]
    piece(f"gutter_end_{name}", "Gutter end cap", end, (x, GY, GZ), (24 if x > 0 else -24, -38, 0), share="gutter_end", about="Stops water running out of the end.")
PIPE = 192
down = fillet([(PIPE, GY, GZ - 6), (PIPE, GY, GZ - 18), (PIPE, -133, GZ - 34), (PIPE, -133, 14), (PIPE, -146, 7)], 5, 1.5)
piece("downpipe", "Downpipe", tube(down, 3.6, "paint", bore=3.3, seg=28), (PIPE, -133, 120), (30, -38, -12), about="Takes the water down to the ground.")
for i, z in enumerate((60, 160), 1):
    g = lathe([(3.65, -1.2), (4.1, -1.2), (4.1, 1.2), (3.65, 1.2)], "bolt", 36, closed=True) + box((-6.4, 6.4), (3.9, 4.3), (-1.2, 1.2), "bolt", 0.05)
    for sx in (-5.2, 5.2):
        g += phillips_screw(2.6, "bolt", 0.5, 0.2).to_front().at(sx, 3.9, 0)
    piece(f"pipe_clip_{i}", "Pipe clip", g, (PIPE, -133, z), (30, -16, -12), share="pipe_clip", about="Holds the downpipe to the wall.")

# ---------------------------------------------------------------- ladder

group("Tools")
LEAN = math.degrees(math.atan2(GZ + 8, 62))
lad = Geo()
for s in (-1, 1):
    lad += box((s * 19 - 1.3, s * 19 + 1.3), (0, 290), (-3.2, 3.2), "alu", 0.35, "y") + box((s * 19 - 1.9, s * 19 + 1.9), (-1.5, 5), (-3.8, 3.8), "rubber", 0.4)
for k in range(10):
    lad += lathe([(0, -18), (1.5, -18), (1.5, 18), (0, 18)], "alu", 16).rot("Y", 90).at(0, 18 + k * 28, 0)
LAD_Y = GY - 10 - 62
piece("ladder", "Ladder", lad.rot("X", LEAN).at(-150, LAD_Y, 3), (-150, LAD_Y, 3), (0, -40, 0), about="Leans on the gutter line. Stand it on something flat.")
piece("foot_board", "Foot board", box((-30, 30), (-9, 11), (0, 2.6), "pine", 0.3, "x").at(84, LAD_Y, 0.3), (84, LAD_Y, 0.3), about="Keeps the ladder from sinking into the ground.")

# ----------------------------------------------------------------- house

group("House")
slab = box((-190, 190), (-125, 125), (-8, 4), "concrete", 0.6)
piece("house_floor", "Floor", slab, (0, 0, 0), about="The room under the leak.")
walls = box((-190, -175), (-125, 125), (4, 226), "render", 0.5) + box((175, 190), (-125, 125), (4, 226), "render", 0.5)
for x, z in (((-175, -60), (4, 226)), ((50, 175), (4, 226)), ((-60, 50), (4, 98)), ((-60, 50), (196, 226))):
    walls += box(x, (110, 125), z, "render", 0.3)
walls += box((-175, 175), (-125, -115), (204, 226), "render", 0.4)
piece("walls", "Walls", walls, (0, 0, 115), about="The front is left open so you can see the leak.")
win = Geo()
for x in ((-60, -55), (45, 50), (-7.5, -2.5)):
    win += box(x, (112, 118), (98, 196), "paint", 0.4)
for z in ((98, 103), (191, 196)):
    win += box((-60, 50), (112, 118), z, "paint", 0.4)
win += box((-64, 54), (104, 112), (95, 98), "paint", 0.5)
for k in range(7):
    win += lathe([(0, 100), (0.5, 100), (0.5, 194), (0, 194)], "bolt", 10).at(-50 + k * 15, 121, 0)
piece("window", "Window", win, (-5, 115, 147))
for s, x in ((-1, (-175, -115)),):
    bed = box((-172, -82), (-70, 108), (24, 32), "pine", 0.6, "y") + box((-172, -82), (104, 109), (4, 84), "pine", 0.8, "x")
    bed += box((-170, -84), (-67, 103), (32, 50), "paint", 4) + box((-170.6, -83.4), (-67.6, 52), (36, 51.2), "cloth", 4)
    bed += box((-158, -98), (64, 98), (49, 60), "paint", 4.8)
    for bx in (-171, -87):
        bed += box((bx, bx + 5), (-69, -64), (4, 24), "pine", 0.4, "z")
    piece("bed", "Bed", bed, (-127, 20, 30))
tab = box((78, 160), (62, 106), (70, 74), "pine", 0.5, "x")
for x in (81, 152):
    for y in (65, 98):
        tab += box((x, x + 5), (y, y + 5), (4, 70), "pine", 0.4, "z")
piece("table", "Table", tab, (119, 84, 40))

group("Ground")
r = random.Random(8)
bumpy = lambda a, rr, z: rr * (1 + 0.03 * math.sin(3 * a + 1) + 0.02 * math.sin(7 * a))
soil = lathe([(0, 0), (300, 0), (700, -1), (1300, -4), (1900, -10), (2000, -40), (0, -40)], "soil", 96, shape=bumpy)
for i, f in enumerate(soil.f):
    soil.uv[i] = [(soil.v[j].x, soil.v[j].y) for j in f]
for _ in range(900):
    a, d = r.uniform(0, math.tau), 1150 * r.random() ** 0.7
    x, y = d * math.cos(a), d * math.sin(a)
    if abs(x) < 205 and abs(y) < 150 or (abs(x) < 230 and -420 < y < 0 and r.random() < 0.9):
        continue
    for _ in range(9):
        q, tall, lean = r.uniform(0, math.tau), r.uniform(6, 17), r.uniform(1, 7)
        side = Vector((math.cos(q), math.sin(q), 0))
        foot = Vector((x + r.uniform(-5, 5), y + r.uniform(-5, 5), -2))
        out = Vector((-side.y, side.x, 0)) * lean
        k = len(soil.v)
        soil.v += [foot - side * 0.6, foot + side * 0.6, foot + out + Vector((0, 0, tall))]
        soil.f.append((k, k + 1, k + 2))
        soil.uv.append([(0, 0)] * 3)
        soil.m.append("grass")
piece("ground", "Ground", soil, (0, 0, 0))

# ----------------------------------------------------------------- water

group("Water")
hx, hy, hz = on_roof(HOLE_U, HOLE_V - (LONG / 2 - MID), -1)
drop = lathe([(0, 7), (0.3, 4.4), (0.9, 1.2), (1.15, -0.2), (0.9, -1.2), (0, -1.6)], "water", 16)
for i in range(1, 5):
    piece(f"drip_{i}", "Drip", drop, (hx - 1 + i * 1.3, hy, hz - 4), share="drop")
wob = [r.uniform(0, math.tau) for _ in range(3)]
blob = lambda a, rr, z: rr * (1 + 0.13 * math.sin(2 * a + wob[0]) + 0.08 * math.sin(3 * a + wob[1]) + 0.05 * math.sin(5 * a + wob[2]))
piece("puddle", "Puddle", lathe([(0, 0.3), (27, 0.3), (30, 0.2), (31, 0)], "wet", 72, shape=blob).at(hx, hy, 4.05), (hx, hy, 4.05))

# Rain repeats every 40 cm down, so the app can loop it without a jump.
rain = Geo()
for _ in range(230):
    x, up, length = r.uniform(-200, 200), r.uniform(0, 160), r.uniform(9, 16)
    _, y, z = on_roof(x, up, 0)
    offset = r.uniform(0, 40)
    for k in range(4):
        a = Vector((x, y, z + 46 + offset + 40 * k))
        i = len(rain.v)
        rain.v += [a + Vector((-0.28, 0, 0)), a + Vector((0.28, 0, 0)), a + Vector((0, 0, length))]
        rain.f.append((i, i + 1, i + 2))
        rain.uv.append([(0, 0)] * 3)
        rain.m.append("water")
piece("rain", "Rain", rain, (0, 0, 300))
prof = [(0, 0)] + [(2.6 - 0.8 * t + 0.1 * math.sin(t * 9), -7 * t) for t in (k / 12 for k in range(13))]
piece("spill", "Water", lathe(prof, "water", 20).at(PIPE, -147, 7), (PIPE, -147, 7))

export(os.path.join(ROOT, "blender", "build", "roof.glb"), os.path.join(ROOT, "src", "trades", "roofing.pieces.json"),
       ["Roof sheets", "Screws and washers", "Timber", "Gutter", "Tools", "House", "Ground", "Water"])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", "build", "roof.blend"), compress=True)
