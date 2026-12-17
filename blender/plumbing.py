"""Builds the kitchen sink job. Run with:  npm run models

x: left to right, y: front (-) to wall (+), z: floor up. All in centimetres.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from kit import *  # noqa: E402,F403

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
clear()

# ------------------------------------------------------------- materials

def wood(dark, light, rings=5.0):
    n = 1024
    v = np.linspace(0, 1, n, endpoint=False)[:, None]
    warp = noise(n, 0.5, 2.2, 2.2)
    grain = 0.5 + 0.5 * np.sin(math.tau * (v * rings + warp * 3.2))
    fibre = noise(n, 0.06, 3, 0.9)
    pores = np.clip((noise(n, 0.05, 5, 0.5) - 0.72) * 5, 0, 1)
    tone = np.clip(grain**1.6 * 0.24 + fibre * 0.42 + warp * 0.22, 0, 1)
    color = mix(light, dark, tone) * (1 - 0.35 * pores[..., None])
    return color, np.clip(0.48 + 0.2 * fibre + 0.15 * pores, 0, 1), 1 - pores * 0.7 - fibre * 0.2


birch, birch_r, birch_h = wood((0.66, 0.53, 0.39), (0.87, 0.77, 0.62))
oak, oak_r, oak_h = wood((0.38, 0.28, 0.2), (0.63, 0.51, 0.39), 7)
material("birch", color_map=birch, rough_map=birch_r, height=birch_h, bump=1.2, tile=45)
material("oak", color_map=oak, rough_map=oak_r, height=oak_h, bump=2, tile=60)

fine = noise(1024, 1, 1, 0.9)
blotch = noise(1024, 1, 1, 2.0)
material("paint", color_map=mix((0.17, 0.25, 0.31), (0.2, 0.285, 0.345), blotch), rough_map=0.4 + 0.12 * blotch, height=fine, bump=0.5, tile=25)
material("plaster", color_map=mix((0.83, 0.83, 0.81), (0.89, 0.89, 0.87), blotch), rough=0.9, height=fine * 0.6 + blotch * 0.4, bump=2, tile=40)

speck = noise(1024, 1, 1, 0.35)
stone = mix((0.80, 0.80, 0.78), (0.9, 0.89, 0.87), blotch)
stone = mix(stone, (0.42, 0.40, 0.39), np.clip((noise(1024, 1, 1, 0.7) - 0.74) * 9, 0, 1))
stone = mix(stone, (0.97, 0.97, 0.96), np.clip((speck - 0.8) * 8, 0, 1))
material("stone", color_map=stone, rough_map=0.16 + 0.1 * fine, tile=22)
material("tile", color_map=mix((0.86, 0.89, 0.88), (0.94, 0.95, 0.94), noise(1024, 1, 1, 1.8)), rough_map=0.07 + 0.1 * blotch, height=noise(1024, 1, 1, 2.6), bump=3, tile=34)
material("grout", "#b9b7b0", rough=0.95)

brush = noise(1024, 0.02, 4, 0.5)
material("steel", color_map=mix((0.72, 0.73, 0.74), (0.8, 0.81, 0.82), brush), metal=1, rough_map=0.24 + 0.16 * brush + 0.06 * blotch, height=brush, bump=0.6, tile=24)
material("chrome", "#e6e8ea", metal=1, rough_map=0.04 + 0.1 * np.clip(blotch - 0.45, 0, 1) + 0.02 * fine, tile=14)
material("zinc", color_map=mix((0.62, 0.63, 0.63), (0.75, 0.75, 0.73), blotch), metal=1, rough_map=0.3 + 0.2 * fine, tile=5)
material("brass", color_map=mix((0.74, 0.57, 0.27), (0.85, 0.69, 0.37), blotch), metal=1, rough_map=0.2 + 0.2 * fine, tile=8)
material("copper", color_map=mix((0.66, 0.36, 0.24), (0.85, 0.52, 0.37), blotch), metal=1, rough_map=0.22 + 0.25 * blotch, tile=9)

material("pvc", color_map=mix((0.88, 0.885, 0.88), (0.93, 0.93, 0.925), blotch), rough_map=0.26 + 0.14 * fine, height=fine, bump=0.35, tile=16)
grime = np.clip((noise(1024, 1, 1, 1.7) - 0.5) * 2.2, 0, 1)
old = mix((0.80, 0.77, 0.67), (0.72, 0.66, 0.52), blotch)
material("pvc_old", color_map=mix(old, (0.47, 0.39, 0.27), grime * 0.55), rough_map=0.4 + 0.25 * grime, height=fine * 0.7 + grime * 0.3, bump=0.8, tile=18)
material("crack", "#0d0a08", rough=0.95)
material("rubber", "#17181a", rough=0.78, height=fine, bump=0.6, tile=8)
material("fibre", color_map=mix((0.45, 0.2, 0.13), (0.58, 0.29, 0.19), fine), rough=0.9, tile=8)
material("red", "#b3161d", rough=0.3)
material("blue", "#1646b0", rough=0.3)
material("bucket", "#d9772b", rough=0.42, height=fine, bump=0.5, tile=20)
material("water", "#bfe0ee", rough=0.03, alpha=0.42)
ripple = noise(1024, 1, 1, 2.3)
material("water_top", "#a9d3e2", rough=0.04, height=ripple, bump=9, tile=26, alpha=0.6)

# Stainless braid: bundles of wire going over and under each other.
g = np.linspace(0, 1, 512, endpoint=False)
U, V = np.meshgrid(g, g)
a, b = (U + V) * 8, (U - V) * 8
over = (np.floor(a) + np.floor(b)) % 2 == 0
ridge = lambda across, along: np.sin(math.pi * (across % 1)) ** 0.6 * (0.75 + 0.25 * np.abs(np.sin(math.pi * 4 * across))) * (0.55 + 0.45 * np.sin(math.pi * (along % 1)))
weave = np.where(over, ridge(a, b), ridge(b, a))
material("braid", color_map=mix((0.2, 0.21, 0.22), (0.82, 0.83, 0.84), np.clip(weave * 1.3, 0, 1)), metal=1, rough_map=0.42 - 0.14 * weave, height=weave, bump=5, tile=4.2)

# ------------------------------------------------------- room and cabinet

group("Room")
floor = Geo()
for i in range(13):
    x0 = -98 + i * 15.1
    split = random.uniform(-50, 5)
    for y in ((-82, split - 0.1), (split + 0.1, 31)):
        floor += box((x0, x0 + 15), y, (-2, 0), "oak", 0.12, "y")
piece("floor", "Floor", floor, (0, 0, 0))

wall = box((-75, 75), (28, 31), (0, 138), "plaster", 0.2)
for (x, z) in [(i, j) for i in range(10) for j in range(6)]:
    x0, z0 = -75 + x * 15, 89.2 + z * 7.6
    t = box((x0 + 0.12, x0 + 14.88), (26.95, 28.2), (z0 + 0.12, z0 + 7.48), "tile", 0.22)
    c = Vector((x0 + 7.5, 27.6, z0 + 3.8))
    tilt = Matrix.Rotation(math.radians(random.uniform(-0.5, 0.5)), 4, "X") @ Matrix.Rotation(math.radians(random.uniform(-0.4, 0.4)), 4, "Z")
    wall += t.tf(Matrix.Translation(c) @ tilt @ Matrix.Translation(-c))
wall += box((-75, 75), (27.35, 28.1), (89, 134.8), "grout", 0)
piece("wall", "Tiled wall", wall, (0, 28, 89))

cab = box((-45, -43.2), (-26, 27), (10, 86), "paint", 0.1, "z") + box((43.2, 45), (-26, 27), (10, 86), "paint", 0.1, "z")
cab += box((-43.15, -42.9), (-25.9, 26.5), (12, 85.9), "birch", 0, "z") + box((42.9, 43.15), (-25.9, 26.5), (12, 85.9), "birch", 0, "z")
cab += box((-43.2, 43.2), (-26, 27), (10.2, 12), "birch", 0.05, "x")
cab += box((-45, 45), (-20.5, -19), (0, 10.2), "paint", 0.05)
cab += box((-45, -40.5), (-28, -26), (10, 86), "paint", 0.18, "z") + box((40.5, 45), (-28, -26), (10, 86), "paint", 0.18, "z")
cab += box((-40.5, 40.5), (-28, -26), (81, 86), "paint", 0.18) + box((-40.5, 40.5), (-28, -26), (10, 12.6), "paint", 0.18)
piece("cabinet", "Cabinet", cab, (0, 0, 10))
piece("back_panel", "Back panel", box((-42.9, 42.9), (26.5, 27.1), (12, 85.9), "birch", 0.03, "x", (12, 20)), (0, 26.5, 49))

# The sink sits slightly forward of the middle.
SINK_Y = -3
counter = plate([[(x, y - 2) for x, y in rounded_rect(130, 60, 0.8)],
                 [(x, y + SINK_Y) for x, y in rounded_rect(55.6, 39.6, 5)][::-1]], 86, 89, "stone", 0.25)
piece("countertop", "Countertop", counter, (0, 0, 87.5))

# ------------------------------------------------------------------ basin

def basin():
    rows, uvs, length = [], [], 0.0
    W, D = 54, 38
    n = len(rounded_rect(W, D, 5))
    prof = [(4.6, 89.02, 7), (4.5, 89.28, 7), (4.2, 89.4, 7), (1.2, 89.42, 6), (0.5, 89.3, 5.6), (0.1, 88.9, 5.3), (-0.1, 88.2, 5.2)]
    prof += [(-0.1 - 1.4 * t, 88.2 - 15.2 * t, 5.1 - 0.4 * t) for t in (0.25, 0.5, 0.75, 1)]
    prof += [(-1.5 - 6 * (1 - math.cos(q)), 73 - 3.4 * math.sin(q), 4.7) for q in (math.pi / 2 * k / 8 for k in range(1, 9))]
    for grow, z, r in prof:
        rows.append([Vector((x, y, z)) for x, y in rounded_rect(W + grow, D + grow, r)])
    last = rows[-1]
    for t in (0.2, 0.4, 0.6, 0.8, 0.94, 1.0):
        ring = []
        for p in last:
            ang = math.atan2(p.y, p.x)
            q = Vector((6.1 * math.cos(ang), 6.1 * math.sin(ang), 69.1))
            ring.append(p.lerp(q, t))
        rows.append(ring)
    for r, z in ((5.9, 68.95), (5.7, 68.6), (4.6, 68.5)):
        rows.append([Vector((r * math.cos(math.atan2(p.y, p.x)), r * math.sin(math.atan2(p.y, p.x)), z)) for p in last])
    # Underside: the same skin, a little lower and wider, walked back up.
    def under(row, k):
        nxt, prv = rows[min(k + 1, len(rows) - 1)], rows[max(k - 1, 0)]
        out = []
        for i, p in enumerate(row):
            along = nxt[i] - prv[i]
            side = row[(i + 1) % n] - row[i - 1]
            out.append(p + along.cross(side).normalized() * -0.14)
        return out
    skin = rows + [under(r, k) for k, r in reversed(list(enumerate(rows))) if k > 2]
    g = grid(skin, "steel", [(0, 1)] * (len(skin) + 1), closed_rows=True)
    # Brushed finish follows the walls, so map it flat from whichever side each face points to.
    for i, f in enumerate(g.f):
        pts = [g.v[j] for j in f]
        nrm = (pts[2] - pts[0]).cross(pts[3] - pts[1])
        g.uv[i] = box_uv(pts, nrm) if nrm.length else [(0, 0)] * 4
    return g.at(y=SINK_Y)


piece("basin", "Sink basin", basin(), (0, SINK_Y, 80), smooth=50)

group("Clips, hinges and screws")
clip = box((-1.1, 1.1), (-0.12, 0.12), (-4.6, 0), "zinc", 0.05) + box((-1.1, 1.1), (-1.5, 0.1), (-4.7, -4.45), "zinc", 0.05) + box((-1.1, 1.1), (-0.1, 1.3), (-0.2, 0), "zinc", 0.05)
clip_screw = phillips_screw(5.4, "zinc", 0.5, 0.24, 0.14).rot("X", 180)
for i, (x, side) in enumerate([(-17, -1), (17, -1), (-17, 1), (17, 1)], 1):
    y = SINK_Y + side * 21.6
    shape = clip if side < 0 else clip.rot("Z", 180)
    piece(f"clip_{i}", "Sink clip", shape, (x, y, 86), (0, side * 3 if side < 0 else 0, -5), share=f"clip{side}", about="Pulls the sink down onto the countertop.")
    piece(f"clip_screw_{i}", "Clip screw", clip_screw, (x, y + side * 0.75, 81.2), (0, side * 3 if side < 0 else 0, -13), share="clip_screw", about="Tightens the sink clip.")

# ------------------------------------------------- drain, top to bottom

group("Drain")
DX, DY = 0, SINK_Y
FRONT = -62 - DY  # pulled-apart view lines the drain up in front of the cabinet


def drain(pid, label, g, z, z_apart, about, dx=0):
    piece(pid, label, g.at(DX, DY, 0), (DX, DY, z), (dx, FRONT, z_apart - z), about=about)


holes = [circle(0.32, 2.5 * math.cos(q), 2.5 * math.sin(q), 14) for q in (math.tau * k / 10 for k in range(10))]
holes += [circle(0.32, 1.5 * math.cos(q), 1.5 * math.sin(q), 14) for q in (math.tau * (k + 0.5) / 6 for k in range(6))]
basket = plate([circle(3.2, seg=64)] + holes, 65.4, 65.6, "steel", 0.04)
basket += lathe([(3.1, 65.4), (3.2, 65.4), (3.85, 68.1), (4.6, 68.75), (4.6, 68.9), (3.75, 68.2), (3.1, 65.6)], "steel", closed=True)
basket += lathe([(0, 65.5), (0.28, 65.5), (0.28, 67.4), (0.75, 67.7), (0.85, 68.1), (0.7, 68.45), (0, 68.55)], "chrome", 40)
basket += lathe([(0, 65.1), (1.1, 65.1), (1.25, 65.45), (0, 65.45)], "rubber", 40)
drain("strainer_basket", "Strainer basket", basket, 67, 124, "Catches food before it reaches the drain. Lifts straight out.")

body = lathe([(5.55, 68.72), (5.5, 68.85), (5.2, 68.9), (4.75, 68.75), (4.1, 67.9), (3.5, 64.4), (2.2, 63.4), (1.75, 63.2), (1.75, 60.2),
              (2.0, 60.2), (2.0, 63), (2.5, 63.3), (3.75, 64.2), (4.3, 65), (4.3, 68.4), (5.5, 68.6)], "steel", 80, closed=True)
body += thread(4.42, 64.9, 68.3, "steel", 0.3, 0.13, 72) + thread(2.1, 60.2, 62.6, "steel", 0.26, 0.12)
drain("strainer_body", "Strainer body", body, 65, 108, "Sits in the sink hole. Its flange seals against the steel.")
drain("strainer_gasket", "Rubber gasket", lathe([(4.45, 67.75), (5.7, 67.75), (5.75, 67.95), (5.7, 68.3), (4.45, 68.3)], "rubber", closed=True), 68, 97.5, "Keeps water from leaking around the sink hole.")
drain("friction_ring", "Friction ring", lathe([(4.45, 67.5), (5.65, 67.5), (5.65, 67.72), (4.45, 67.72)], "fibre", closed=True), 67.6, 93, "Lets the locknut turn without twisting the gasket.")
lock = lathe([(4.45, 65.9), (5.2, 65.9), (5.35, 66.1), (5.35, 66.7), (5.9, 66.9), (5.9, 67.45), (4.45, 67.45)], "zinc", 96, closed=True)
for k in range(6):
    lock += box((5.15, 6.15), (-0.55, 0.55), (65.95, 67.3), "zinc", 0.12).rot("Z", 60 * k)
drain("strainer_locknut", "Strainer locknut", lock, 66.7, 87, "Clamps the strainer to the sink from below.")

drain("tailpiece_washer", "Tailpiece washer", lathe([(1.7, 60.0), (2.2, 60.0), (2.2, 60.2), (1.7, 60.2)], "pvc", closed=True), 60.1, 79.5, "Seals the tailpiece to the strainer.")
drain("tailpiece_nut", "Tailpiece nut", hex_nut(2.75, 2.12, 59.0, 61.4, "chrome", 0.2) + lathe([(1.98, 59), (2.2, 59), (2.2, 59.25), (1.98, 59.25)], "chrome", closed=True), 60.2, 74, "Holds the tailpiece up against the strainer.")
tail = lathe([(1.9, 44.2), (1.9, 59.75), (2.15, 59.8), (2.15, 59.98), (1.7, 59.98), (1.7, 44.2)], "pvc", closed=True)
drain("tailpiece", "Tailpiece", tail, 52, 62, "Straight pipe from the strainer down to the trap.")


def washer(top):
    return lathe([(1.93, top - 0.75), (2.15, top - 0.75), (2.55, top - 0.1), (2.55, top), (1.93, top)], "rubber", closed=True)


nut = ribbed_nut(3.15, 2.66, 2.0, 0, 2.5, "pvc")
drain("slip_nut_1", "Slip nut", nut.at(z=45.1), 46.3, 46, "Hand-tight nut that joins the trap to the tailpiece.")
drain("washer_1", "Slip washer", washer(47.1), 46.8, 50.5, "Squeezed by the slip nut to make the joint watertight.")

# The U-bend. It keeps some water in it to block smells from the drain.
LEG = 10
bend_path = Path(fillet([(0, 0, 46.9), (0, 0, 36), (LEG, 0, 36), (LEG, 0, 44.4)], 4.99, 0.16))
TOTAL = bend_path.s[-1]


def bend(mat):
    def outer(s, ang):
        for near in (s, TOTAL - s):
            if near < 2.7:
                fade = min(1, near / 0.3, (2.7 - near) / 0.3)
                return 2.62 - 0.13 * abs(((near / 0.3 - ang / math.tau) % 1) * 2 - 1) * max(0, fade)
            if near < 3.3:
                return 2.72
            if near < 3.6:
                return 2.72 - 0.5 * (near - 3.3) / 0.3
        return 2.22
    return tube(bend_path, 2.22, mat, bore=1.92, seg=48, shape=outer)


def crack_marks():
    """Jagged hairline around the front of the bend, with two branches."""
    def line(points, width):
        g = Geo()
        for i, (s, ang) in enumerate(points):
            idx = min(range(len(bend_path.s)), key=lambda k: abs(bend_path.s[k] - s))
            w = width * math.sin(math.pi * (i + 0.6) / (len(points) + 0.2))
            g.v += [bend_path.point(idx, ang - w / 2, 2.235), bend_path.point(idx, ang + w / 2, 2.235)]
            if i:
                k = i * 2
                g.f.append((k - 2, k - 1, k + 1, k))
                g.uv.append([(0, 0)] * 4)
                g.m.append("crack")
        return g
    mid = len(bend_path.p) // 2
    face = bend_path.angle_to(mid, (0, -1, -0.15))
    r = random.Random(3)
    main = [(TOTAL * 0.34 + 0.32 * i, face + 0.5 * math.sin(i * 0.33) + r.uniform(-0.13, 0.13)) for i in range(26)]
    b1 = [(main[9][0] + 0.27 * i, main[9][1] - 0.13 * i + r.uniform(-0.07, 0.07)) for i in range(9)]
    b2 = [(main[16][0] + 0.2 * i, main[16][1] + 0.16 * i + r.uniform(-0.07, 0.07)) for i in range(8)]
    return line(main, 0.1) + line(b1, 0.06) + line(b2, 0.06)


drain("j_bend", "Cracked trap", bend("pvc_old") + crack_marks(), 40, 36, "The U-bend holds water to block drain smells. This one is cracked.")
piece("new_j_bend", "New trap", bend("pvc").at(-33, -14, -21.7), (-33, -14, 18.3), about="Same size as the old trap, 38 mm.")

# Arm from the trap to the wall.
OUT = LEG + DX
arm = tube(Path(fillet([(OUT, DY, 41.4), (OUT, DY, 53), (OUT, 23.5, 53)], 4.6, 0.4)), 1.9, "pvc", bore=1.68, seg=48)
arm += tube([(OUT, DY, 48.8), (OUT, DY, 49.4)], 2.15, "pvc", bore=1.85, seg=48)
piece("trap_arm", "Trap arm", arm, (OUT, DY, 50), (16, FRONT - 6, 0), about="Carries water from the trap to the wall.")
piece("slip_nut_2", "Slip nut", nut.at(OUT, DY, 42.6), (OUT, DY, 43.8), (16, FRONT, -6), about="Joins the trap to the arm.")
piece("washer_2", "Slip washer", washer(44.6).at(OUT, DY, 0), (OUT, DY, 44.3), (16, FRONT, -2.2), about="Seals the joint under the slip nut.")

wall_tf = Matrix.Translation((OUT, 0, 53)) @ Matrix.Rotation(math.radians(90), 4, "X")  # +Z now points at the viewer
stub = lathe([(1.95, -28.6), (2.2, -28.6), (2.2, -24.2), (2.45, -24.1), (2.45, -23.8), (2.45, -21.3), (1.95, -21.3)], "pvc", closed=True) + thread(2.62, -23.8, -21.3, "pvc", 0.3, 0.13)
piece("wall_stub", "Wall drain pipe", stub.tf(wall_tf), (OUT, 24, 53), about="Goes through the wall to the main drain.")
piece("drain_flange", "Wall flange", lathe([(2.25, -26.5), (5.2, -26.5), (5.1, -26.2), (3.6, -25.5), (2.5, -25.2), (2.25, -25.2)], "chrome", closed=True).tf(wall_tf), (OUT, 26, 53), (0, -5, 0), about="Covers the hole in the back panel.")
piece("slip_nut_3", "Slip nut", nut.at(z=-23.2).tf(wall_tf), (OUT, 22, 53), (0, -12, 0), about="Joins the arm to the wall pipe.")
piece("washer_3", "Slip washer", washer(-21.2).tf(wall_tf), (OUT, 21.5, 53), (0, -16, 0), about="Seals the joint at the wall.")

# ----------------------------------------------------- valves and hoses

group("Valves and hoses")
VALVE_Z = 47
PANEL = 26.5


def valve(side, x, color, title):
    tf = Matrix.Translation((x, PANEL, VALVE_Z)) @ Matrix.Rotation(math.radians(90), 4, "X")

    def part(pid, label, g, depth, pull, about, world=None):
        piece(f"{side}_{pid}", label, g.tf(tf) if world is None else world, (x, PANEL - depth, VALVE_Z), (0, -pull, 0), about=about)

    part("flange", "Wall flange", lathe([(0.86, 0), (3.1, 0), (3.05, 0.2), (2.2, 0.75), (1.1, 1.0), (0.86, 1.0)], "chrome", closed=True), 0.5, 4, "Covers the hole around the pipe.")
    part("supply_pipe", f"{title} water pipe", lathe([(0.63, -2), (0.8, -2), (0.8, 4.6), (0.63, 4.6)], "copper", 40, closed=True), 2, 0, f"Brings {title.lower()} water from the wall.")
    part("compression_nut", "Compression nut", hex_nut(1.2, 0.82, 2.6, 4.3, "brass"), 3.4, 10, "Squeezes a brass ring onto the copper pipe.")
    part("ferrule", "Brass ring", lathe([(0.81, 4.1), (0.95, 4.2), (1.02, 4.45), (0.95, 4.7), (0.81, 4.8)], "brass", 40, closed=True), 4.4, 13, "Crushed by the nut so the pipe can't leak.")

    core = lathe([(0.6, 3.9), (0.98, 3.9), (0.98, 5.0), (1.2, 5.1), (1.3, 5.6), (1.62, 6.4), (1.7, 7.1), (1.62, 7.8), (1.3, 8.6), (1.15, 8.9), (1.0, 9.0), (1.0, 9.7), (0.36, 9.7), (0.36, 11.6), (0, 11.6)], "chrome", 56)
    core = core.tf(tf) + thread(1.05, 3.9, 5.0, "chrome", 0.14, 0.07).tf(tf)
    spout = lathe([(1.15, 0.8), (1.05, 1.9), (1.2, 2.0), (1.2, 2.3), (0.85, 2.4), (0.85, 3.9), (0.5, 3.9), (0.5, 2)], "chrome", 48) + thread(0.97, 2.5, 3.9, "chrome", 0.16, 0.08)
    part("valve_body", f"{title} water valve", None, 7, 19, f"Shuts off {title.lower()} water to the tap.", world=core + spout.at(x, PANEL - 7.1, VALVE_Z))
    part("packing_nut", "Packing nut", hex_nut(1.0, 0.4, 9.1, 10.3, "chrome", 0.1), 9.7, 25, "Stops water leaking around the valve stem.")

    def oval(ang, r, _z):
        if r < 0.5:
            return r
        return r / math.sqrt((math.cos(ang) / 1.32) ** 2 + (math.sin(ang) / 0.78) ** 2) * (1 + 0.025 * math.cos(ang * 12))
    knob = lathe([(0.3, 11.0), (0.9, 11.0), (1.75, 11.25), (1.95, 11.6), (1.95, 12.5), (1.8, 12.85), (1.2, 13.0), (0.75, 12.8), (0.3, 12.8)], "chrome", 96, closed=True, shape=oval)
    knob += lathe([(0.75, 12.82), (1.0, 13.06), (1.12, 13.06), (1.2, 12.98)], color, 64, shape=lambda a, r, z: r)
    part("handle", f"{title} water valve handle", knob, 12, 31, "Turn it clockwise to shut the water.")
    part("handle_screw", "Handle screw", phillips_screw(1.6, "zinc", 0.42, 0.17).at(z=12.85), 12.9, 37, "Holds the handle on the valve stem.")


valve("hot", -20, "red", "Hot")
valve("cold", 27, "blue", "Cold")

FAUCET_Y = 21.8
for side, x, sx in (("hot", -20, -0.75), ("cold", 27, 0.75)):
    y0, z0 = PANEL - 7.1, VALVE_Z + 3.0
    g = hex_nut(1.18, 0.5, z0, z0 + 1.7, "chrome", 0.12).at(x, y0)
    piece(f"{side}_hose_nut", "Hose nut", g, (x, y0, z0 + 0.85), (0, -19, 3), about="Screws the hose onto the valve.")
    top = Vector((sx, FAUCET_Y, 79))
    path = Path(bezier((x, y0, z0 + 3.3), (x, y0, z0 + 21), (sx * 3, FAUCET_Y - 3, 60), tuple(top), 0.35))
    hose = tube(path, 0.62, "braid", seg=24)
    end = lathe([(0.45, 0), (0.82, 0), (0.82, 1.7), (0.7, 1.85), (0.45, 1.85)], "chrome", 40, closed=True)
    hose += end.at(x, y0, z0 + 1.65) + end.rot("X", 180).at(sx, FAUCET_Y, 80.4)
    piece(f"{side}_hose", f"{'Hot' if side == 'hot' else 'Cold'} water hose", hose, (x, y0, z0 + 12), (0, -19, 6), about="Braided steel hose from the valve up to the tap.")

# ------------------------------------------------------------------- tap

group("Tap")
F = Matrix.Translation((0, FAUCET_Y, 0))
piece("faucet_gasket", "Tap gasket", lathe([(0.9, 89), (2.95, 89), (2.95, 89.22), (0.9, 89.22)], "rubber", closed=True).tf(F), (0, FAUCET_Y, 89.1), (0, 0, 3), about="Keeps splashes from running under the tap.")
R = 8.8
spout_path = [(0, 0, 100)] + [(0, 0, 100 + 15 * k / 10) for k in range(1, 11)]
spout_path += [(0, -R + R * math.cos(q), 115 + R * math.sin(q)) for q in (math.pi * k / 40 for k in range(1, 41))] + [(0, -2 * R, 113.2)]
tap = lathe([(0, 89.22), (2.85, 89.22), (2.85, 89.6), (2.6, 90), (2.2, 90.3), (2.05, 91), (1.95, 99.4), (1.85, 99.9), (1.55, 100.3), (1.2, 100.4)], "chrome", 80)
tap += tube(resample(list(map(Vector, spout_path)), 0.4), 1.15, "chrome", bore=0.95, seg=48)
tap += lathe([(0, 1.5), (1.45, 1.5), (1.45, 2.7), (1.35, 2.85), (0, 2.85)], "chrome", 56).rot("Y", 90).at(0, 0, 95.5)
piece("faucet", "Tap", tap.tf(F), (0, FAUCET_Y, 90), (0, 0, 12), about="Mixes hot and cold water.")

lever = lathe([(0, 2.9), (1.42, 2.9), (1.42, 4.1), (1.25, 4.4), (0, 4.5)], "chrome", 56).rot("Y", 90)
blade = box((3.2, 3.95), (-0.65, 0.65), (0.9, 9.6), "chrome", 0.32)
blade = blade.tf(Matrix.Translation((3.5, 0, 0)) @ Matrix.Rotation(math.radians(14), 4, "Y") @ Matrix.Translation((-3.5, 0, 0)))
piece("faucet_handle", "Tap lever", (lever + blade).at(0, 0, 95.5).tf(F), (3.6, FAUCET_Y, 95.5), (9, 0, 12), about="Lift to run the water.")
piece("faucet_handle_screw", "Lever grub screw", hex_nut(0.2, 0.09, 0, 0.3, "zinc", 0.03, 36).to_front().at(3.6, FAUCET_Y - 1.36, 95.5), (3.6, FAUCET_Y, 95.5), (9, -6, 12), about="Tiny screw that locks the lever.")
tip = Vector((0, FAUCET_Y - 2 * R, 113))
aer = lathe([(0.8, -1.3), (1.2, -1.3), (1.28, -1.2), (1.28, 0.1), (1.18, 0.25), (0.8, 0.25)], "chrome", 144, closed=True, shape=lambda a, r, z: r - (0.04 * (math.cos(a * 36) > 0) if r > 1.25 else 0))
aer += plate([circle(0.85, seg=40)] + [circle(0.07, 0.17 * i, 0.17 * j, 6) for i in range(-4, 5) for j in range(-4, 5) if i * i + j * j < 17], -1.15, -1.05, "steel", 0.01)
piece("aerator", "Aerator", aer.at(*tip), tuple(tip), (0, 0, 6), about="Fine mesh that softens the stream. Unscrews for cleaning.")

shank = lathe([(1.0, 80.6), (1.35, 80.6), (1.35, 89), (1.0, 89)], "brass", closed=True) + thread(1.5, 80.8, 86, "brass", 0.2, 0.12)
piece("faucet_shank", "Tap shank", shank.tf(F), (0, FAUCET_Y, 84), (0, -14, -6), about="Threaded stem that goes through the countertop.")
piece("faucet_plate", "Tap washer", lathe([(1.55, 85.6), (2.9, 85.6), (2.9, 85.95), (1.55, 85.95)], "zinc", closed=True).tf(F), (0, FAUCET_Y, 85.8), (0, -14, -2.5), about="Spreads the load under the countertop.")
piece("faucet_nut", "Tap mounting nut", hex_nut(2.2, 1.45, 83.8, 85.55, "brass", 0.2).tf(F), (0, FAUCET_Y, 84.7), (0, -14, -10.5), about="Clamps the tap to the countertop.")

# ------------------------------------------------------- cabinet screws

group("Clips, hinges and screws")
wood_screw = phillips_screw(3.2, "zinc", 0.62, 0.22).to_front()
for i, (x, z) in enumerate([(-37, 66), (-8, 62), (37, 66), (-37, 24), (-6, 24), (37, 24)], 1):
    piece(f"panel_screw_{i}", "Panel screw", wood_screw, (x, PANEL - 0.02, z), (0, -6, 0), share="wood_screw", about="Holds the back panel on.")

hinge = box((-0.02, 0.22), (-2.3, 2.3), (-2.6, 2.6), "zinc", 0.08) + box((0.15, 1.0), (-2.2, 2.0), (-0.75, 0.75), "zinc", 0.15)
side_screw = phillips_screw(1.8, "zinc", 0.5, 0.2).rot("Y", 90)
n = 0
for i, (s, z) in enumerate([(-1, 70), (-1, 25), (1, 70), (1, 25)], 1):
    turn = 0 if s < 0 else 180
    piece(f"hinge_{i}", "Hinge plate", hinge.rot("Z", turn), (s * 42.9, -21.5, z), (-s * 3, 0, 0), share=f"hinge{s}", about="The cabinet door hangs here. The doors are off for this job.")
    for dz in (-1.75, 1.75):
        n += 1
        piece(f"hinge_screw_{n}", "Hinge screw", side_screw.rot("Z", turn), (s * 42.68, -21.5, z + dz), (-s * 8, 0, 0), share=f"side_screw{s}", about="Holds the hinge plate to the cabinet.")

# ------------------------------------------------------- tools and water

group("Tools")
H = 17
pail = lathe([(0, 0), (8.6, 0), (8.9, 0.3), (9.1, 1.0), (11.3, H - 0.9), (12, H - 0.9), (12.1, H - 0.7), (12.1, H - 0.2), (11.9, H), (11.3, H), (11.1, H - 0.3), (8.8, 0.9), (8.5, 0.5), (0, 0.5)], "bucket", 96)
for z, r in ((H - 3, 11.05), (H - 4.2, 10.88)):
    pail += lathe([(r - 0.1, z - 0.25), (r + 0.25, z - 0.2), (r + 0.25, z + 0.2), (r - 0.1, z + 0.25)], "bucket", 96, closed=True)
for s in (-1, 1):
    pail += lathe([(0, 0), (0.9, 0), (0.9, 0.5), (0, 0.6)], "bucket", 32).rot("Y", 90 * s).at(s * 11.15, 0, H - 3.4)
bail = [Vector((11.9 * math.cos(q), -11.2 * math.sin(q), H - 3.4 + 2.2 * math.sin(q))) for q in (math.pi * k / 60 for k in range(61))]
pail += tube(bail, 0.16, "zinc", seg=12)
piece("bucket", "Bucket", pail.at(50, -48, 0), (50, -48, 0), about="Catches the water left in the trap.")

FLOOR = 12.02
r = random.Random(5)
wob = [r.uniform(0, math.tau) for _ in range(3)]
blob = lambda a, rr, z: rr * (1 + 0.13 * math.sin(2 * a + wob[0]) + 0.08 * math.sin(3 * a + wob[1]) + 0.05 * math.sin(5 * a + wob[2]))
piece("puddle", "Puddle", lathe([(0, 0.16), (9, 0.16), (10.3, 0.12), (10.8, 0.0)], "water", 96, shape=blob).at(5, DY, FLOOR), (5, DY, FLOOR))
drop = lathe([(0, 0.75), (0.07, 0.5), (0.2, 0.16), (0.26, -0.06), (0.2, -0.24), (0, -0.32)], "water", 24)
for i in range(1, 4):
    piece(f"drip_{i}", "Drip", drop, (4.4 + i * 0.35, DY - 0.6, 33.5), share="drop")


def pour(length, top, bottom):
    """Falling water: narrows as it speeds up, with a slight twist. Hangs down from its origin."""
    prof = [(0, 0)] + [(top + (bottom - top) * math.sqrt(t) + 0.035 * math.sin(t * 19), -length * t) for t in (k / 48 for k in range(49))]
    return lathe(prof, "water", 28, shape=lambda a, rr, z: rr * (1 + 0.1 * math.sin(2 * a + z * 0.35) + 0.05 * math.sin(3 * a - z * 0.8)))


def surface(outline, pid, label, at):
    """Flat water top. The app raises and widens it to fill things up."""
    ring = [(x * t, y * t, 0) for t in (0.001, 0.25, 0.5, 0.75, 1) for x, y in outline]
    n = len(outline)
    g = grid([ring[i : i + n] for i in range(0, len(ring), n)], "water_top", [(0, 1)] * 5)
    for i, f in enumerate(g.f):
        g.uv[i] = [(g.v[j].x, g.v[j].y) for j in f]
    piece(pid, label, g.at(*at), at)


# Tap water, and the water filling the basin. Sized to fit the basin at z = 80.
piece("stream", "Water", pour(42, 0.78, 0.55).at(0, tip.y, tip.z - 1.2), (0, tip.y, tip.z - 1.2))
surface(rounded_rect(53.05, 37.05, 4.8), "sink_water", "Water", (0, SINK_Y, 70.6))
# What's left in the trap pours out of both open ends, into the bucket.
piece("pour_1", "Water", pour(30.5, 1.35, 0.6).at(DX, DY, 44), (DX, DY, 44))
piece("pour_2", "Water", pour(28, 0.9, 0.4).at(OUT, DY, 41.4), (OUT, DY, 41.4))
surface(circle(9.5, seg=64), "bucket_water", "Water", (5, DY, FLOOR + 0.7))

export(os.path.join(ROOT, "blender", "build", "sink.glb"), os.path.join(ROOT, "src", "trades", "plumbing.pieces.json"),
       ["Drain", "Valves and hoses", "Tap", "Clips, hinges and screws", "Tools", "Room"])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", "build", "sink.blend"), compress=True)
