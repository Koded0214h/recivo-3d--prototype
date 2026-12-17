"""Builds the phone repair job. Run with:  npm run models

Shapes are written in millimetres around the middle of the phone: x right, y up, z out of the screen.
The phone stands upright in a repair stand. Shared shape tools are in phone_kit/lib.py.
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "phone_kit"))
import layout as L  # noqa: E402
import materials  # noqa: E402
import parts  # noqa: E402
from lib import *  # noqa: E402,F403

BODY = squircle(L.W, L.H, L.CORNER, 28)
PT = L.BOARD_Z1           # board top surface
ZF = 4.81                 # flex cable plane
BUILD = {}


def builds(pid):
    def deco(f):
        BUILD[pid] = f
        return f
    return deco


def rect_uv(x, y, w, h):
    return ("rect", x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def side_m(side, along, z):
    """Frame a local XY outline onto a side wall; local +Z points outward."""
    W2, H2 = L.W / 2, L.H / 2
    r = math.radians
    if side == "right":
        return Matrix.Translation((W2, along, z)) @ Matrix.Rotation(r(90), 4, 'Y')
    if side == "left":
        return Matrix.Translation((-W2, along, z)) @ Matrix.Rotation(r(-90), 4, 'Y')
    if side == "bottom":
        return Matrix.Translation((along, -H2, z)) @ Matrix.Rotation(r(90), 4, 'X')
    return Matrix.Translation((along, H2, z)) @ Matrix.Rotation(r(-90), 4, 'X')


BUTTONS = {"btn_action": ("left", 44.5, 8.4), "btn_vol_up": ("left", 31.5, 11.4),
           "btn_vol_down": ("left", 17.6, 11.4), "btn_power": ("right", 25.0, 17.0)}
SPK = (11.8, 14.4, 17.0, 19.6)


# ------------------------------------------------------------------ helpers
def recept(g, cx, cy, l, s, vert=False, z=PT):
    """Board-side half of a board-to-board connector with gold contacts."""
    h = Geo()
    box(h, 0, 0, 0, l, s, .22, "connector_black", .04, seg=1, cs=2)
    for k in (-1, 1):
        box(h, 0, k * (s / 2 - .2), .15, l, .4, .55, "connector_black", .05, seg=1, cs=2)
        box(h, k * (l / 2 - .22), 0, .15, .44, s, .55, "connector_black", .05, seg=1, cs=2)
        box(h, k * (l / 2 - .2), 0, .1, .5, s + .1, .64, "gold", .04, seg=1, cs=1)
    box(h, 0, 0, .15, l - 1.5, .42, .5, "connector_black", .06, seg=1, cs=2)
    n = int((l - 1.3) / .35)
    for i in range(n):
        x = (i - (n - 1) / 2) * .35
        for k in (-1, 1):
            box(h, x, k * (s / 2 - .22), .1, .17, .5, .64, "gold", .03, seg=1, cs=1)
            box(h, x, k * (s / 2 + .12), 0, .17, .34, .1, "gold", .02, seg=1, cs=1)
            box(h, x, k * .22, .2, .17, .12, .48, "gold", .02, seg=1, cs=1)
    g.merge(h, Matrix.Translation((cx, cy, z)) @ Matrix.Rotation(math.radians(90 if vert else 0), 4, 'Z'))


def plug(g, cx, cy, l, s, vert=False, mat="flex_black", z=PT, label=True):
    """Flex-side half: housing, contacts, flex pad and steel stiffener."""
    h = Geo()
    box(h, 0, 0, .26, l - 1.1, s - .95, .58, "connector_black", .05, seg=1, cs=2)
    n = int((l - 1.5) / .35)
    for i in range(n):
        x = (i - (n - 1) / 2) * .35
        for k in (-1, 1):
            box(h, x, k * (s / 2 - .5), .3, .17, .12, .5, "gold", .02, seg=1, cs=1)
    prism(h, rrect(l + .5, s + .35, .5), .80, .92, mat, .02, seg=1, uv=("tile", 4))
    prism(h, rrect(l - .1, s - .25, .35), .92, 1.06, "steel", .05, seg=2)
    g.merge(h, Matrix.Translation((cx, cy, z)) @ Matrix.Rotation(math.radians(90 if vert else 0), 4, 'Z'))


def recess(kind, r):
    if kind == "penta":
        return star(5, r * .62, r * .40, .05)
    if kind == "tri":
        return star(3, r * .70, r * .20, .06)
    return cross(r * 1.25, r * .34, .05)


def screw(kind, ztop, head_r=1.15, head_h=.55, shaft_r=.62, length=2.2, mat="screw_steel"):
    g = Geo()
    prism(g, circle(head_r, 40), ztop - head_h, ztop, mat, .12, .04, holes=[recess(kind, head_r)], hb=.05, seg=3)
    cap(g, circle(head_r * .8, 24).P, [], ztop - head_h * .82, True, mat)
    z0 = ztop - head_h
    prof, z, p = [(shaft_r * .8, z0 + .02), (shaft_r * .8, z0 - .25)], z0 - .25, .25
    while z - p > z0 - length + .3:
        prof += [(shaft_r, z - p * .4), (shaft_r, z - p * .55), (shaft_r * .78, z - p)]
        z -= p
    prof += [(shaft_r * .5, z0 - length), (0.001, z0 - length)]
    lathe(g, prof[::-1], mat, 20, 20)
    return g


def boss(g, x, y, z0, z1, r=1.5, hole=.72, mat="aluminium_cut"):
    prism(g, circle(r, 28, x, y), z0, z1, mat, .1, 0, holes=[circle(hole, 20, x, y)], hb=.08, seg=2, caps=(True, False))
    cap(g, circle(hole + .1, 20, x, y).P, [], z0 + .05, True, "connector_black")


def smd(g, t, x, y, r, rnd):
    w, d, h = L.SMD[t]
    q = Geo()

    def b(cx, cy, z, bw, bd, bh, m, bv=.03):
        prism(q, rrect(bw, bd, bv * 1.5, 1, cx, cy), z, z + bh, m, bv, 0, seg=1, caps=(True, False))
    k = t[0]
    if k in "cr":
        e = w * .24
        body = ("mlcc" if rnd.random() < .7 else "mlcc_dark") if k == "c" else "resistor"
        b(0, 0, .02, w - e * 1.6, d - .02, h - .03, body, .015)
        for s in (-1, 1):
            b(s * (w - e) / 2, 0, 0, e, d, h, "tin", .035)
    elif t == "bead":
        b(0, 0, .02, w * .6, d * .96, h - .03, "inductor", .02)
        for s in (-1, 1):
            b(s * w * .38, 0, 0, w * .24, d, h, "tin", .04)
    elif k == "l":
        b(0, 0, .05, w, d, h - .05, "inductor", .07)
        for s in (-1, 1):
            b(s * (w / 2 - .12), 0, 0, .3, d * .82, h * .34, "tin", .03)
    elif t == "xtal":
        b(0, 0, 0, w, d, h * .45, "ceramic", .03)
        b(0, 0, h * .4, w * .86, d * .84, h * .6, "nickel", .08)
    else:
        b(0, 0, .06, w * .8, d * .72, h - .06, "epoxy", .05)
        for s in (-1, 1):
            for i in (-1, 0, 1):
                b(i * .28, s * d * .42, 0, .14, d * .24, .1, "tin", .02)
    g.merge(q, Matrix.Translation((x, y, PT)) @ Matrix.Rotation(math.radians(90 if r else 0), 4, 'Z'))


def chip(g, cid, z=PT, balls=False):
    cx, cy, w, h, t, kind = L.CHIPS[cid]
    uv, mat = rect_uv(cx, cy, w, h), "chip_" + cid
    if kind == "can":
        box(g, cx, cy, z, w + .1, h + .1, .3, "pcb_edge", .02)
        box(g, cx, cy, z + .25, w, h, t - .25, "nickel", .12, .5, 3, top=mat, uv=uv)
    elif kind == "bga":
        box(g, cx, cy, z + .18, w, h, .27, "pcb_edge", .02, .12)
        box(g, cx, cy, z + .44, w - .04, h - .04, t - .44, "epoxy", .05, .15, 2, top=mat, uv=uv)
    elif kind == "qfn":
        box(g, cx, cy, z + .04, w, h, t - .04, "epoxy", .04, .1, 2, top=mat, uv=uv)
        n = int(w / .5)
        for i in range(n):
            for s in (-1, 1):
                box(g, cx + (i - (n - 1) / 2) * .5, cy + s * (h / 2 + .02), z, .24, .12, .2, "tin", .02, seg=1, cs=1)
    else:
        box(g, cx, cy, z + .15, w, h, t - .15, "silicon", .02, .05, 1, top=mat, uv=uv)
    if balls:
        p = .5 if cid != "nand" else .62
        nx, ny = int((w - .5) / p), int((h - .5) / p)
        for i in range(nx):
            for j in range(ny):
                u, v = abs(i - (nx - 1) / 2) / nx, abs(j - (ny - 1) / 2) / ny
                if cid == "soc" and .22 < max(u, v) < .29 or cid == "nand" and v < .16 and u > .2:
                    continue
                q = Geo()
                dome(q, .15, 0, .17, "solder", 6, 2)
                g.merge(q, Matrix.Translation((cx + (i - (nx - 1) / 2) * p, cy + (j - (ny - 1) / 2) * p, z + .18))
                        @ Matrix.Rotation(PI, 4, 'X'))


# ------------------------------------------------------------------ chassis
@builds("chassis")
def chassis():
    ys = [s * 56 + d for s in (-1, 1) for d in (-.55, .55)]
    path = BODY.insert_y(ys).insert_x([-16.55, -15.45])
    pr = poly([(0, .1), (0, 8.12), (-1.06, 8.12), (-1.06, 7.2), (-2.5, 7.2), (-2.5, .86), (-1.06, .86), (-1.06, .1)],
              [1.0, 1.0, .07, .05, .16, .1, .05, .07], 8)

    def row(i):
        a, b = pr.P[i % len(pr.P)], pr.P[(i + 1) % len(pr.P)]
        return None if max(a[0], b[0]) > -1.02 and max(a[0], b[0]) <= 1 and (a[0] + b[0]) / 2 > -1.04 else "aluminium"

    def col(j):
        a, b = path.P[j % len(path.P)], path.P[(j + 1) % len(path.P)]
        m = (a + b) / 2
        if abs(abs(m[1]) - 56) < .54 and abs(a[1] - b[1]) < 1.2:
            return "antenna_band"
        if m[1] > 70 and abs(m[0] + 16) < .54 and abs(a[0] - b[0]) < 1.2:
            return "antenna_band"
        return "titanium"
    fr = Geo()
    revolve_profile(fr, path, pr, "titanium", col_mat=col, row_mat=row)

    cs = []

    def hole(side, along, z, o, depth=3.6, f=.16, m="titanium_polish"):
        cs.append(Geo().merge(flared(o, -depth, 0, f, mat=m), side_m(side, along, z)))
    for side, y, ln in BUTTONS.values():
        hole(side, y, 4.1, stadium(3.06, ln + .16), f=.12)
    hole("left", L.SIM[1], 4.75, stadium(2.06, 14.1), f=.08)
    hole("bottom", 0, 4.1, stadium(9.1, 3.35, 14), f=.28)
    for x in SPK:
        hole("bottom", x, 4.1, circle(.82, 28), f=.14, m="hole_wall")
        hole("bottom", -x, 4.1, circle(.82, 28), f=.14, m="hole_wall")
    for x in (-7.6, 7.6):
        hole("bottom", x, 4.1, circle(1.16, 32), f=.12)
    hole("top", 13, 4.1, circle(.5, 20), f=.1)
    g = cut(fr, cs)

    # mid-plate with camera apertures
    hs = [rrect(s + .5, s + .5, 2.2, 6, x, y) for x, y, s in L.CAMS.values()]
    hs += [circle(3.1, 32, *L.FLASH), circle(2.6, 28, *L.LIDAR)]
    prism(g, BODY.inset(2.3), 1.5, 2.0, "aluminium", .02, holes=hs, hb=.12, seg=2)
    # battery bay fences, ribs, machined pads
    for x, y, w, h in [(-6.2, -10, .5, 66), (13.8, -47.4, 37, .6), (13.8, 27.8, 37, .5)]:
        box(g, x, y, 1.95, w, h, .95, "aluminium", .1, .2)
    for x, y, w, h in [(-20, -67, 18, .7), (-20, -64, 18, .7), (-20, -70, 18, .7), (0, -62, 6, .7), (8, -60, .6, 18)]:
        box(g, x, y, 1.95, w, h, .5, "aluminium_cut", .1, .2)
    for x, y, w, h in [(0, -55, 46, 10), (-22, 48, 18, 26), (-22, 24, 12, 10), (24, 24, 14, 8)]:
        prism(g, rrect(w, h, 2, 5, x, y), 1.22, 1.52, "aluminium_cut", .12, seg=2)
    for x, y in L.BOARD_SCREWS:
        boss(g, x, y, 1.98, L.BOARD_Z0)
    for sid, _, x, y in parts.SCREWS:
        k = sid[6]
        if k == "m":
            boss(g, x, y, 1.98, 5.78, 1.35 if sid != "screw_m3" else 1.25)
        elif k in "sh":
            boss(g, x, y, 1.98, 3.0)
        elif k == "d":
            boss(g, x, y, 1.98, 3.25, 1.35)
    # grounding springs and gaskets round the rim
    for y in (-30, -4, 10):
        for k in (0, 1):
            ribbon(g, fillet_path([(33.1, y, 5.4), (33.1, y, 6.6), (32.75, y, 6.95), (32.9, y + .01, 6.4)], .3), (0, 1, 0), 1.6, .08, "gold") if k else \
                box(g, 33.1, y, 5.0, .5, 2.4, .5, "plastic_black", .05)
    for s in (-1, 1):  # acoustic mesh behind the bottom grilles
        q = Geo()
        prism(q, rrect(11, 2.6, .5), -2.75, -2.5, "mesh", .02, uv=("tile", 2.4))
        g.merge(q, side_m("bottom", s * 15.7, 4.1))
    return g


# ------------------------------------------------------------------ display
def pill(d=0., seg=12):
    x, y, w, h = L.PILL
    return stadium(w + 2 * d, h + 2 * d, seg, x, y)


LIFT = 1.3  # the swollen battery has pushed the old screen this far off the frame


@builds("cover_glass")
def cover_glass():
    g = Geo()
    o = BODY.inset(L.GLASS_INSET)
    prism(g, o, 7.36, 8.2, "cover_glass", .42, .06, seg=8)
    act = BODY.inset(L.ACTIVE_INSET + .06)
    for up, z in ((True, 7.345), (False, 7.335)):
        cap(g, BODY.inset(L.GLASS_INSET + .1).P, [act.P], z, up, "black_print")
        cap(g, pill().P, [circle(1.75, 36, 5.0, 66).P, circle(1.35, 28, -5.6, 66).P, circle(1.1, 28, -1.4, 66).P], z, up,
            "black_print")
    prism(g, stadium(13, .5, 8, 0, L.H / 2 - 2.02), 8.185, 8.206, "mesh", .004, seg=1, uv=("tile", 1.6))
    return g


@builds("oled_panel")
def oled():
    g = Geo()
    o = BODY.inset(L.ACTIVE_INSET)
    prism(g, o, 6.94, 7.32, "oled_edge", .03, holes=[pill(-.05)], top="oled", bot="copper", seg=1,
          uv=rect_uv(0, 0, L.PANEL_W, L.PANEL_H))
    ribbon(g, fillet_path([(0, -70.8, 7.0), (0, -72.15, 7.0), (0, -72.15, 6.5), (0, -66.5, 6.5)], .3, 8), (1, 0, 0), 46, .08,
           "flex_black", 8)
    return g


@builds("display")
def display():
    g = Geo()
    o = BODY.inset(3.05)
    prism(g, o, 6.62, 6.92, "steel", .05, holes=[pill(.2)], bot="graphite")
    # copper spreader with laser slots, seen from behind
    prism(g, rrect(56, 66, 3, 6, 0, 8), 6.54, 6.63, "copper", .03, seg=1)
    prism(g, rrect(48, 20, 2, 5, 0, -51), 6.50, 6.63, "flex_black", .02, seg=1, uv=("tile", 4))
    for x, y, w, h, t, m in [(-12, -51, 9, 5, .34, "epoxy"), (2, -50, 5, 5, .34, "silicon"), (14, -52, 7, 4, .3, "nickel")]:
        box(g, x, y, 6.5 - t, w, h, t + .02, m, .05, .2)
    r = random.Random(2)
    for i in range(54):
        x, y = -21 + (i % 18) * 2.45, (-44.5, -57.2, -58.6)[i // 18]
        box(g, x, y, 6.22, 1.0, .5, .3, "mlcc" if r.random() < .7 else "resistor", .03, seg=1, cs=1)
        for s in (-1, 1):
            box(g, x + s * .42, y, 6.2, .24, .52, .32, "tin", .03, seg=1, cs=1)
    # flex from the driver board up the hinge side, where the two cables leave
    prism(g, poly([(-31, -46), (-22, -46), (-22, 18.6), (-31, 18.6)], 1), 6.40, 6.52, "flex_amber", .02, seg=1, uv=("tile", 4))
    # label
    q = Geo()
    prism(q, rrect(22, 10.2, .6), 0, .05, "pet_white", .01, seg=1, top="lbl_display", uv=rect_uv(0, 0, 22, 10.2))
    g.merge(q, Matrix.Translation((-8, 20, 6.545)) @ Matrix.Rotation(PI, 4, 'Y'))
    for y in (-12, 33):
        prism(g, rrect(30, 5, .6, 4, -6, y), 6.32, 6.56, "foam", .06, seg=2)
    return g


SWING = math.radians(100)  # how far the screen opens, like a book. Same as OPEN in src/trades/phone.ts
FORWARD = 4.0  # and how far it comes forward to clear the stand


def screen_cable(opened=False):
    """The screen's two cables, plugged into the logic board."""
    g = Geo()
    for cid in ("c_disp1", "c_disp2"):
        cx, cy, l, s, v = L.CONNS[cid]
        plug(g, cx, cy, l, s, v, "flex_amber")
        if opened:
            # follows the screen round: up out of the phone, then onto its back
            hx, hz, dz = L.GLASS_INSET - L.W / 2, 7.4 + FORWARD, 6.46 - 7.4
            def on(x):
                d = x - hx
                return (hx + d * math.cos(SWING) - dz * math.sin(SWING), cy, hz + d * math.sin(SWING) + dz * math.cos(SWING))
            path = [(cx, cy, ZF), (-18.5, cy, ZF), (-21.5, cy, 8), (-23, cy, 15), on(-19), on(-23), on(-28)]
        else:
            path = [(cx, cy, ZF), (-18.4, cy, ZF), (-19.8, cy, 6.1), (-21.5, cy, 6.38), (-26, cy, 6.38)]
        ribbon(g, fillet_path(path, 3 if opened else 1.2, 10), (0, 1, 0), 2.7, .12, "flex_amber", 4)
    return g


@builds("gasket")
def gasket():
    g = Geo()
    prism(g, BODY.inset(1.2), 7.2, 7.33, "seal", .02, holes=[BODY.inset(2.4)], seg=1)
    return g


# ------------------------------------------------------------------ board
@builds("logic_board")
def logic_board():
    g = Geo()
    o = poly(L.BOARD_POLY, L.BOARD_R, 8)
    hs = [circle(.95, 24, x, y) for x, y in L.BOARD_SCREWS]
    prism(g, o, L.BOARD_Z0, PT, "pcb_edge", .03, holes=hs, hb=.02, seg=1, top="pcb_top", bot="pcb_bottom",
          uv=("rect",) + L.BOARD_BB)
    for z in (3.34, 3.54, 3.74):  # exposed copper layers on the edge
        prism(g, o.inset(-.006), z, z + .025, "brass", 0, caps=(False, False))
    for x, y in L.BOARD_SCREWS:
        prism(g, circle(1.7, 32, x, y), PT - .01, PT + .05, "gold", .02, holes=[circle(.95, 24, x, y)], seg=1)
    for cid in L.CHIPS:
        if cid not in ("soc", "nand", "pmic", "modem"):
            chip(g, cid)
    rnd = random.Random(3)
    for t, x, y, r in L.components():
        smd(g, t, x, y, r, rnd)
    for cx, cy, l, s, v in L.CONNS.values():
        recept(g, cx, cy, l, s, v)
    # shield fence
    x, y, w, h = L.SHIELD
    prism(g, rrect(w, h, 1, 5, x, y), PT, PT + .42, "nickel", .04, 0, holes=[rrect(w - .5, h - .5, .8, 5, x, y)], seg=1)
    for px, py in L.BRACKET_SCREWS:
        prism(g, circle(1.1, 28, px, py), PT, 5.08, "brass", .06, 0, holes=[circle(.62, 20, px, py)], seg=2, caps=(True, False))
        cap(g, circle(.7, 20, px, py).P, [], PT + .1, True, "connector_black")
    for cx, cy in L.COAX:
        lathe(g, [(1.0, PT), (1.0, PT + .12), (.8, PT + .12), (.78, PT + .55), (.6, PT + .55), (.58, PT + .12), (.2, PT + .12),
                  (.18, PT + .5), (.001, PT + .5)], "gold", 24, x=cx, y=cy)
    # SIM reader cage
    x, y, w, h = L.SIM
    box(g, x, y, PT, w, h, .22, "plastic_black", .04, .4)
    for dy in (-1, 1):
        box(g, x, y + dy * (h / 2 - .1), PT, w, .2, 1.5, "nickel", .05, .06)
        for i in (-1, 0, 1):
            box(g, x + i * 5, y + dy * (h / 2 + .25), PT, 1.2, .6, .12, "tin", .03)
    box(g, x + w / 2 - .1, y, PT, .2, h, 1.5, "nickel", .05, .06)
    win = [rrect(4.2, 3.0, .5, 4, x - 3.4, y + 3.2), rrect(4.2, 3.0, .5, 4, x - 3.4, y - 3.2),
           rrect(3.0, 9.4, .5, 4, x + 3.6, y)]
    prism(g, rrect(w, h, .6, 5, x, y), 5.34, 5.5, "nickel", .05, holes=win, hb=.03, seg=2)
    for i in range(2):
        for j in (-1, 0, 1):
            ribbon(g, fillet_path([(x - 6 + i * 5, y + j * 2.5, PT + .22), (x - 5 + i * 5, y + j * 2.5, PT + .3),
                                   (x - 3.6 + i * 5, y + j * 2.5, 4.36), (x - 3 + i * 5, y + j * 2.5, 4.2)], .4), (0, 1, 0), .9, .1, "gold")
    # underside modules
    for x, y, w, h, t, m in [(-20, 40, 18, 14, .5, "nickel"), (-24, 14, 11, 10, .5, "epoxy"), (-23, -12, 12, 9, .5, "nickel"),
                             (-12, -4, 5, 5, .4, "silicon"), (-13, 20, 6, 8, .45, "epoxy"), (18, 33.4, 12, 5, .4, "epoxy")]:
        box(g, x, y, L.BOARD_Z0 - t, w, h, t, m, .08, .4)
    for i in range(90):
        x, y = -31 + (i % 10) * 2.4, (28, 26, 6.6, 5, -1, -21, -23, 51, 53)[i // 10]
        box(g, x, y, L.BOARD_Z0 - .35, 1, .5, .35, "mlcc", .03, seg=1, cs=1)
    return g


def _chip(cid):
    def f():
        g = Geo()
        chip(g, cid, balls=True)
        return g
    return f


for _c in ("soc", "nand", "pmic", "modem"):
    BUILD[_c] = _chip(_c)


@builds("soc_shield")
def soc_shield():
    g = Geo()
    x, y, w, h = L.SHIELD
    w, h = w + .35, h + .35
    o = rrect(w, h, 1.2, 8, x, y)
    prism(g, o, PT + .08, 5.36, "nickel", .22, 0, holes=[rrect(w - .34, h - .34, 1.03, 8, x, y)], hb=0, seg=5, caps=(False, True))
    prism(g, o, 5.1, 5.4, "nickel", .22, 0, seg=6, caps=(True, False))
    cap(g, rrect(w - .3, h - .3, 1, 8, x, y).P, [], 5.12, False, "nickel")
    # pressed step and vent holes
    prism(g, rrect(w - 4.2, h - 4.2, 1.6, 8, x, y), 5.3, 5.5, "nickel", .16, 0, seg=5, caps=(True, False))
    for i in range(9):
        for s in (-1, 1):
            disc(g, .34, 5.404, True, "connector_black", 16, x + (i - 4) * 2.5, y + s * (h / 2 - 1.1))
    prism(g, rrect(10, 6.25, .4, 4, x - 4.5, y + 2), 5.5, 5.54, "pet_white", .01, seg=1, top="lbl_shield", uv=rect_uv(x - 4.5, y + 2, 10, 6.25))
    box(g, L.CHIPS["soc"][0], L.CHIPS["soc"][1], 5.02, 13.5, 13.5, .12, "thermal_pad", .03)
    return g


@builds("conn_cover")
def conn_cover():
    g = Geo()
    x, y, w, h = L.BRACKET
    hs = [circle(.85, 24, px, py) for px, py in L.BRACKET_SCREWS]
    o = poly([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2 - 2.4), (x + w / 2 - 2.4, y + h / 2),
              (x - w / 2, y + h / 2)], [1.1, 1.1, .9, .9, 1.1], 6)
    prism(g, o, 5.09, 5.31, "steel", .07, holes=hs, hb=.04, seg=3)
    prism(g, rrect(5.6, 14.2, 1, 6, x + .6, y + .2), 5.28, 5.44, "steel", .13, 0, seg=4, caps=(True, False))
    for yy in (19.2, 10.6):
        prism(g, rrect(3.6, .9, .4, 4, x + .6, yy - 1), 5.43, 5.47, "steel_polish", .03, 0, seg=2, caps=(True, False))
    box(g, x + .6, y, 5.0, 5, 15, .1, "foam", .02)
    return g


@builds("vapor_chamber")
def vapor_chamber():
    g = Geo()
    o = poly([(-31, -38.6), (-8.6, -38.6), (-8.6, 30.2), (.4, 30.2), (.4, 55.4), (-31, 55.4)], [2, 2, 2, 2, 2, 2], 8)
    prism(g, o, 2.0, 2.18, "copper", .06, seg=2)
    prism(g, o.inset(1.5), 2.16, 2.36, "copper", .14, 0, seg=4, top="copper_dimple", uv=("tile", 1.7), caps=(True, False))
    tube(g, fillet_path([(-29.6, 55.2, 2.2), (-29.6, 57.0, 2.2), (-26, 57.0, 2.2)], 1), .28, "copper", 10)
    box(g, L.CHIPS["soc"][0], L.CHIPS["soc"][1], 2.34, 13, 13, .16, "thermal_pad", .04, .6)
    return g


@builds("coax")
def coax():
    g = Geo()
    (x0, y0), (x1, y1) = L.COAX
    p = [(x0 + .5, y0, 4.75), (x0 + 2.2, y0, 4.75), (-6.25, y0 + 2.4, 4.0), (-6.25, 0, 3.6), (-6.25, 25.2, 3.8), (-6.0, 28, 4.9), (-2, 31.2, 5.1),
         (1.25, 36.4, 5.0), (1.25, 42, 4.6), (1.25, 55.2, 4.5), (.2, 56.5, 4.5), (-17, 56.5, 4.6), (x1 + 2, y1 - .7, 4.7), (x1 + .5, y1, 4.75)]
    tube(g, fillet_path(p, 1.6, 8), .27, "coax_black", 12)
    for (x, y), a in (((x0, y0), 0), ((x1, y1), -25)):
        lathe(g, [(1.05, 4.2), (1.12, 4.3), (1.12, 4.78), (1.0, 4.92), (.5, 4.92), (.42, 4.86), (.001, 4.86)], "gold", 28, 50, x, y)
        q = Geo()
        box(q, 1.2, 0, 4.42, 1.5, .85, .52, "gold", .1)
        g.merge(q, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(a), 4, 'Z'))
    for y in (-18, 12):
        box(g, -6.25, y, 3.2, .95, 2.2, .85, "tape_black", .2, .25)
    return g


# ------------------------------------------------------------------ power
def battery(bad=False):
    g = Geo()
    x0, x1, y0, y1 = -5.1, 32.5, -46.2, 23.2
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    prism(g, rrect(w, h, 2.2, 8, cx, cy), 2.15, 5.82, "pouch", 1.05, .9, seg=8)
    if bad:
        swollen_top(g, cx, cy, w - 2.6, h - 2.6)
    else:
        prism(g, rrect(w - 2.3, h - 2.3, 1.4, 6, cx, cy), 5.78, 5.845, "battery_label", .03, 0, seg=2, caps=(True, False),
              uv=rect_uv(cx, cy, w - 2.3, h - 2.3), side="pouch")
    # folded side seams and terrace with the protection board
    for s in (-1, 1):
        box(g, cx + s * (w / 2 - .05), cy, 2.9, .34, h - 5, 2.2, "pouch_foil", .14, .16, 3)
    prism(g, rrect(w - 1.4, 4.2, .8, 5, cx, 25.1), 2.3, 3.0, "pouch_foil", .2, seg=3)
    box(g, cx, 25.2, 3.0, w - 5, 3.2, .45, "pcb_edge", .03)
    for i, (dx, ww, m, t) in enumerate([(-11, 3.2, "epoxy", .75), (-6.6, 2.4, "epoxy", .65), (-2.5, 2.0, "silicon", .6),
                                        (1.4, 1.6, "epoxy", .6), (9, 4.2, "nickel", .5), (14, 3.4, "nickel", .5)]):
        box(g, cx + dx, 25.2, 3.44, ww, 2.2, t, m, .05)
    for i in range(11):
        xx = cx - 14.6 + i * .62 if i < 4 else cx + 3 + (i - 4) * .62
        box(g, xx, 25.2, 3.44, .3, .62, .32, "mlcc", .02, seg=1, cs=1)
        for s in (-1, 1):
            box(g, xx, 25.2 + s * .3, 3.44, .32, .16, .33, "tin", .02, seg=1, cs=1)
    ribbon(g, fillet_path([(cx + 5.4, 23.3, 4.6), (cx + 5.4, 24.4, 4.5), (cx + 5.4, 26.6, 4.5), (cx + 5.4, 27.0, 3.1)], .5), (1, 0, 0), 2.4, .06, "kapton")
    ribbon(g, fillet_path([(cx - 15.6, 23.3, 4.6), (cx - 15.6, 24.4, 4.35), (cx - 15.6, 26.6, 4.35), (cx - 15.6, 27.0, 3.1)], .5), (1, 0, 0), 2.0, .06, "kapton")
    return g


PLUG_HINGE = (-1.5, 25.2, 3.6)  # where the battery's cable bends when it's unplugged


def battery_plug():
    g = Geo()
    c = L.CONNS["c_batt"]
    plug(g, *c[:4], c[4])
    ribbon(g, fillet_path([(c[0], c[1], ZF), (-6.6, c[1], ZF), (-5.6, c[1] + .5, 4.6), (-4.0, 24.2, 3.75), (-1.5, 25.2, 3.6)], 1.2), (0, 1, 0), 3.0, .12, "flex_black", 4)
    return g


def battery_tabs():
    g = Geo()
    for xx in (3, 13.7, 24):
        ribbon(g, fillet_path([(xx, -44, 2.12), (xx, -46.6, 2.12), (xx, -46.9, 3.4), (xx, -46.75, 5.2)], .5), (1, 0, 0), 5.2, .1, "adhesive_tab")
        ribbon(g, [(xx, -46.83, 4.3), (xx, -46.80, 4.8), (xx, -46.75, 5.35)], (1, 0, 0), 5.3, .16, "tape_black")
    return g


def swollen_top(g, cx, cy, w, h, nu=64, nv=112):
    """Gas has blown the pouch up into a pillow, creased towards the burst corner."""
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv))
    dome = (1 - np.abs(u) ** 2.4) ** .8 * (1 - np.abs(v) ** 3.2) ** .8
    r = np.hypot((u - .95) * w / 2, (v - .9) * h / 2)
    a = np.arctan2((v - .9) * h, (u - .95) * w)
    crease = (np.abs(np.sin(a * 5.5 + .4 * np.sin(a * 13))) ** .5 - .7) * np.exp(-r / 17) * np.clip(r / 5, 0, 1)
    z = 5.83 + dome * (1.75 + .75 * crease - .9 * np.exp(-(r / 8) ** 2))
    x, y = cx + u * w / 2, cy + v * h / 2
    zy, zx = np.gradient(z, y[:, 0], x[0])
    N = np.stack([-zx, -zy, np.ones_like(z)], 2)
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    loft(g, np.stack([x, y, z], 2), N, "battery_bad", close_u=False, T=np.stack([u / 2 + .5, v / 2 + .5], 2))


@builds("wireless_coil")
def wireless_coil():
    g = Geo()
    cx, cy = 0, -8
    prism(g, circle(22.4, 96, cx, cy), 1.2, 1.44, "ferrite", .05)
    # two-wire copper spiral
    turns, n = 11, 72
    for k in range(2):
        pts = []
        for i in range(turns * n + 1):
            a = 2 * PI * i / n
            r = 10.6 + k * .42 + .92 * i / n
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), 1.02))
        tube(g, pts, .2, "copper", 8)
    prism(g, circle(8.6, 64, cx, cy), 1.0, 1.22, "ferrite", .04, holes=[circle(3.2, 32, cx, cy)])
    # magnet ring
    m = 18
    for i in range(m):
        a0, a1 = 2 * PI * (i + .035) / m + PI / 2, 2 * PI * (i + .965) / m + PI / 2
        if i in (8, 9):
            a0, a1 = (a0, a1 - .12) if i == 8 else (a0 + .12, a1)
        arc = np.linspace(a0, a1, 12)
        pts = [(cx + 27 * math.cos(a), cy + 27 * math.sin(a)) for a in arc] + \
              [(cx + 23.5 * math.cos(a), cy + 23.5 * math.sin(a)) for a in arc[::-1]]
        prism(g, poly(pts, .12, 2), .86, 1.36, "magnet", .07, seg=2)
    prism(g, circle(27.5, 128, cx, cy), 1.34, 1.46, "pet_white", .03, holes=[circle(23, 96, cx, cy)])
    prism(g, rrect(6, 15, .8, 5, 0, -45.6), .9, 1.36, "magnet", .08)
    # lead-out flex and NFC loop
    prism(g, poly([(-3.6, 0), (3.6, 0), (3.6, 19.5), (9, 19.5), (9, 30), (-9, 30), (-9, 19.5), (-3.6, 19.5)], .8, 5), 1.44, 1.5, "flex_black", .01, seg=1, uv=("tile", 4))
    for i in range(3):
        prism(g, rrect(17 - i * 1.2, 9.6 - i * 1.2, 1.2, 5, 0, 24.8), 1.40, 1.45, "copper", .01, holes=[rrect(16.5 - i * 1.2, 9.1 - i * 1.2, 1, 5, 0, 24.8)], seg=1)
    for s in (-1, 1):
        prism(g, rrect(1.6, 3.2, .4, 4, s * 2.0, -8 + 14.5 - 14.5), .9, 1.04, "solder", .05)
    return g


@builds("usb_port")
def usb_port():
    g = Geo()
    q = Geo()  # local: +Z = out of the bottom edge
    prism(q, stadium(9.0, 3.25, 14), -8.6, -.9, "steel_polish", .1, .1, holes=[stadium(8.36, 2.6, 14)], hb=.1, seg=3)
    cap(q, stadium(8.5, 2.7, 14).P, [], -7.2, True, "plastic_black")
    prism(q, rrect(6.7, .72, .14, 3), -7.3, -1.9, "plastic_black", .1, seg=2)
    prism(q, rrect(6.9, 1.2, .2, 3), -7.3, -5.4, "steel_polish", .08, seg=2)
    for i in range(12):
        for s in (-1, 1):
            box(q, (i - 5.5) * .5, s * .37, -5.5, .27, .06, 3.2 if i in (0, 11, 3, 8) else 2.7, "gold", .015, seg=1, cs=1)
    prism(q, stadium(10.2, 4.2, 14), -3.2, -2.55, "rubber", .2, holes=[stadium(8.9, 3.15, 14)], seg=4)
    g.merge(q, side_m("bottom", 0, 4.1))
    # mounting tabs
    for s in (-1, 1):
        prism(g, stadium(4.2, 2.7, 8, s * 6.2, -67.4), 3.28, 3.5, "steel", .06, holes=[circle(.75, 20, s * 6.8, -67.4)], seg=2)
    # lower flex
    o = poly([(-31, -65.6), (8.2, -65.6), (8.2, -60.8), (-5.4, -60.8), (-5.4, -38), (-8.0, -35.3), (-9.4, -35.3), (-9.4, -37.9), (-7.6, -39.4),
              (-7.6, -60.8), (-31, -60.8)], [.8, .8, .8, .8, 1, .6, .3, .3, .5, .9, .8], 5)
    prism(g, o, ZF - .06, ZF + .06, "flex_black", .02, seg=1, uv=("tile", 4))
    plug(g, *L.CONNS["c_dock"][:4])
    box(g, 0, -64.6, 4.2, 9.2, 3.6, .55, "plastic_black", .08)
    for x in (-27.5, -17):  # microphones
        box(g, x, -63.2, ZF + .05, 3.4, 2.5, .85, "nickel", .14, .4, 3)
        disc(g, .3, ZF + .905, True, "connector_black", 16, x + .8, -63.2)
    for i in range(16):
        x = -24.6 + (i % 8) * .7 if i < 8 else -13.4 + (i - 8) * .7
        box(g, x, -62.4, ZF + .05, .3, .6, .3, "mlcc", .02, seg=1, cs=1)
        for s in (-1, 1):
            box(g, x, -62.4 + s * .28, ZF + .05, .32, .15, .31, "tin", .02, seg=1, cs=1)
    box(g, 3, -63.2, ZF + .05, 4, 3, .6, "epoxy", .05)
    for i in range(4):  # antenna contact pads
        box(g, -30 + i * 1.5, -65, ZF + .05, 1, .7, .05, "gold", .01, seg=1)
    # speaker contact springs
    for x in (5.4, 7.2):
        box(g, x, -61.5, ZF + .05, 1.1, .8, .12, "gold", .02)
    return g


# ------------------------------------------------------------------ cameras
def cam_module(s, r, mat_lens="lens_glass", turns=5):
    """Faces +Z; origin on the mid-plate datum."""
    g = Geo()
    prism(g, rrect(s, s, 2.0, 7), -5.0, -1.0, "steel", .28, .1, seg=5)
    prism(g, rrect(s - 1.6, s - 1.6, 1.6, 7), -1.05, -.75, "lens_ring", .12, 0, seg=3, caps=(True, False))
    prism(g, rrect(s - .3, s - .3, 1.6, 6), -5.55, -4.95, "pcb_edge", .04, seg=1)
    prism(g, rrect(s - .9, s - .9, 1.4, 6), -5.72, -5.5, "steel", .06, seg=2)
    # barrel
    top = 1.75
    lathe(g, [(r, -.8), (r, top - .25), (r - .08, top - .08), (r - .25, top), (r - .55, top), (r - .62, top - .08), (r - .62, top - .4)],
          "lens_barrel", 72, 30)
    ri, z, prof = r - .62, top - .4, []
    r_in = r * .50
    prof.append((ri, z))
    for i in range(turns):  # light-trap steps
        ri2 = ri - (ri - r_in) / (turns - i)
        prof += [(ri2 + .03, z - .02), (ri2, z - .30)]
        ri, z = ri2, z - .30
    lathe(g, prof, "lens_barrel", 72, 20)
    lathe(g, [(r - .25, top + .004), (r - .42, top + .004)], "lens_ring", 72)
    dome(g, r_in + .02, z + .02, .55, mat_lens, 64, 14)
    return g


def cam_part(cid, mat, r, cable):
    g = Geo()
    x, y, s = L.CAMS[cid]
    m = cam_module(s, r, mat)
    g.merge(m, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(PI, 4, 'Y'))
    prism(g, rrect(9.0, 2.75, .3, 4, x, y + 2.2), 5.71, 5.75, "kapton", .01, seg=1, top="lbl_cam", uv=rect_uv(x, y + 2.2, 9, 2.75))
    c = L.CONNS["c_cam_" + {"main": "main", "ultrawide": "uw", "tele": "tele"}[cid]]
    plug(g, *c[:4], mat="flex_amber")
    yb = y - s / 2
    if cable == "side":
        xs = 31.3
        box(g, (x + s / 2 + xs) / 2, y - 3, 5.2, xs - x - s / 2 + 2.6, 5, .14, "flex_amber", .02, .6)
        ribbon(g, fillet_path([(xs, y - 1, 5.27), (xs, y - 8, 5.27), (xs, 41, 5.27), (xs, 38.2, ZF), (xs, 32.0, ZF)], 1.5), (1, 0, 0), 2.5, .12, "flex_amber", 4)
        box(g, 30.6, 33.2, ZF - .06, 3.9, 2.6, .12, "flex_amber", .02, .5)
    else:
        ribbon(g, fillet_path([(c[0], yb + 1, 5.27), (c[0], yb - .8, 5.27), (c[0], c[1] + 4.2, ZF), (c[0], c[1], ZF)], 1.2), (1, 0, 0), 5.0, .12, "flex_amber", 4)
    return g


BUILD["cam_main"] = lambda: cam_part("main", "lens_glass", 5.6, "side")
BUILD["cam_ultrawide"] = lambda: cam_part("ultrawide", "lens_deep", 5.2, "down")
BUILD["cam_tele"] = lambda: cam_part("tele", "lens_glass", 5.0, "down")


@builds("cam_cover")
def cam_cover():
    g = Geo()
    # plate follows the three modules, windows expose each label
    o = poly([(2.6, 41.8), (6.6, 41.8), (7.2, 47.2), (16, 47.2), (16, 40.4), (29.4, 40.4), (29.4, 68.2), (27.6, 70), (12.0, 70.2), (12.0, 62.0),
              (2.6, 62.0)], [1.4, 1.4, 1.6, 1.2, 2, 2, 2.6, 2, 1.3, 1.6, 2], 7)
    hs = [rrect(8.4, 8.0, 2, 6, L.CAMS[c][0], L.CAMS[c][1] + (1.2 if c != "main" else 0)) for c in L.CAMS]
    hs += [circle(.85, 24, x, y) for s, _, x, y in parts.SCREWS if s[6] == "m"]
    prism(g, o, 5.80, 5.98, "steel", .06, holes=hs, hb=.05, seg=3)
    for c in L.CAMS:
        x, y, s = L.CAMS[c]
        y += 1.2 if c != "main" else 0
        prism(g, rrect(10.4, 10.0, 2.8, 6, x, y), 5.95, 6.08, "steel", .07, 0, holes=[rrect(9.2, 8.8, 2.3, 6, x, y)], hb=.05, seg=3, caps=(True, False))
    return g


@builds("front_camera")
def front_camera():
    g = Geo()
    prism(g, rrect(21.4, 6.5, 1.2, 6, 0, 66), 3.5, 4.0, "steel", .08, seg=2)
    prism(g, rrect(21.4, 6.5, 1.2, 6, 0, 66), 5.0, 5.25, "steel", .08, seg=3,
          holes=[circle(2.5, 32, 5, 66), circle(1.9, 28, -5.6, 66), rrect(2.8, 3.2, .4, 4, -1.4, 66)])
    for x, s, r, m in ((5.0, 5.8, 2.35, "lens_glass"), (-5.6, 4.8, 1.8, "ir_glass")):
        box(g, x, 66, 3.95, s, s, 1.0, "plastic_black", .1, .6)
        lathe(g, [(r, 4.9), (r, 6.6), (r - .12, 6.75), (r - .35, 6.75), (r - .5, 6.5), (r - .85, 6.35), (r * .5, 6.15)], "lens_barrel", 48, x=x, y=66)
        dome(g, r * .52, 6.16, .26, m, 40, 8, x, 66)
    box(g, -1.4, 66, 3.95, 2.5, 2.9, 2.1, "ceramic", .06, .2)
    prism(g, rrect(1.9, 1.9, .2, 3, -1.4, 66), 6.04, 6.12, "ir_glass", .03)
    box(g, -9.2, 66, 3.95, 1.6, 2.6, .9, "epoxy", .05)
    c = L.CONNS["c_front"]
    plug(g, *c[:4], mat="flex_amber")
    prism(g, poly([(-16.2, 57.6), (-9.8, 57.6), (-9.8, 63.4), (-6, 63.4), (-6, 68), (-13, 68), (-16.2, 64)], [.4, .4, .6, .4, .6, 1.4, 1.4], 5),
          ZF - .06, ZF + .06, "flex_amber", .02, seg=1, uv=("tile", 4))
    return g


@builds("flash")
def flash():
    g = Geo()
    x, y = L.FLASH
    q = Geo()  # faces +Z, then flipped to the rear
    prism(q, circle(2.9, 48), -.9, -.35, "plastic_black", .08)
    prism(q, rrect(3.6, 3.6, .4, 4), -.4, -.05, "ceramic", .06)
    for i in (-1, 1):
        for j in (-1, 1):
            box(q, i * .82, j * .82, -.08, 1.35, 1.35, .16, "phosphor" if i * j > 0 else "flash_lens", .04, .1)
    prof = [(2.8, -.35), (2.8, .75), (2.65, .9), (2.4, .9)]
    for i in range(6):  # Fresnel rings
        r = 2.4 - i * .36
        prof += [(r - .05, .80), (r - .34, .9)]
    prof.append((.001, .92))
    lathe(q, [(2.85, -.4), (2.85, .7), (2.7, .8), (2.45, .8), (2.4, .1)], "lens_ring", 56)
    g.merge(q, Matrix.Translation((x, y, .6)) @ Matrix.Rotation(PI, 4, 'Y'))
    # depth sensor
    q = Geo()
    prism(q, rrect(4.6, 4.6, .8, 5), -1.0, .4, "plastic_black", .12)
    lathe(q, [(2.2, .35), (2.2, .95), (2.1, 1.05), (1.75, 1.05), (1.7, .7)], "lens_ring", 48)
    dome(q, 1.72, .7, .14, "ir_glass", 48, 8)
    g.merge(q, Matrix.Translation((*L.LIDAR, .6)) @ Matrix.Rotation(PI, 4, 'Y'))
    # rear flex
    o = poly([(.2, 41), (8, 41), (8, 43.8), (2.1, 43.8), (2.1, 64.6), (8, 64.6), (8, 67.8), (-1.2, 67.8), (-1.2, 44.4), (.2, 43)], [.6, .4, .4, .7, .7, .4, .4, 1.4, .8, .5], 5)
    prism(g, o, 1.36, 1.46, "flex_black", .02, seg=1, uv=("tile", 4))
    box(g, .4, 52, .66, 2.2, 3, .7, "nickel", .12)  # rear microphone
    disc(g, .28, .655, False, "connector_black", 16, .4, 52.6)
    c = L.CONNS["c_flash"]
    plug(g, *c[:4], c[4])
    ribbon(g, fillet_path([(1.4, 46, 1.4), (2.3, 46, 1.4), (2.3, 46, ZF), (-.6, 46, ZF)], .4), (0, 1, 0), 2.4, .1, "flex_black", 4)
    return g


# ------------------------------------------------------------------ sound and touch
@builds("earpiece")
def earpiece():
    g = Geo()
    x, y = -20.6, 66
    prism(g, rrect(14, 6.8, 1.5, 6, x, y), 2.1, 5.3, "steel", .18, seg=4)
    prism(g, rrect(12.4, 5.2, 1, 6, x, y), 5.28, 5.36, "lbl_earpiece", .03, uv=rect_uv(x, y, 12.4, 5.2), seg=1)
    prism(g, poly([(-27.2, 69.2), (6, 69.9), (6, 71.4), (-25.0, 71.0)], [.4, .5, .5, .6], 4), 4.6, 5.9, "plastic_black", .15, seg=3)
    prism(g, stadium(11, 1.0, 8, 0, 70.6), 5.88, 5.95, "mesh", .02, uv=("tile", 1.6))
    for dx in (-1.4, 1.4):
        ribbon(g, fillet_path([(x + dx, 63.0, 3.2), (x + dx, 62.0, 3.2), (x + dx, 61.2, 4.0), (x + dx, 60.4, 4.15), (x + dx, 59.9, 4.4)], .5), (1, 0, 0), 1.0, .1, "gold")
    return g


@builds("loudspeaker")
def loudspeaker():
    g = Geo()
    o = poly([(13.6, -70.8), (32.6, -70.8), (32.6, -53.3), (27.6, -53.3), (27.6, -48.8), (14.2, -48.8), (14.2, -53.3), (9.2, -53.3), (9.2, -67), (13.6, -67)],
             [1, 8.6, 1, 1.2, 1, 1, 1.2, 1, 1, 1.4], 10)
    prism(g, o, 2.1, 5.5, "plastic_black", .3, seg=4)
    prism(g, rrect(14, 11.5, 2, 7, 20.6, -60.5), 5.46, 5.66, "steel", .1, 0, seg=3, caps=(True, False))
    prism(g, rrect(12, 6.67, .4, 4, 20.6, -60.5), 5.65, 5.68, "tape_black", .01, seg=1, top="lbl_speaker", uv=rect_uv(20.6, -60.5, 12, 6.67))
    for x, y in ((11.4, -51.2), (30.2, -51.2), (11.2, -69.4)):
        prism(g, circle(1.75, 32, x, y), 3.02, 3.4, "plastic_black", .08, holes=[circle(.8, 20, x, y)], seg=2)
        prism(g, circle(1.35, 28, x, y), 3.38, 3.44, "brass", .03, holes=[circle(.8, 20, x, y)], seg=1)
    box(g, 11.6, -55.4, 3.0, 3.2, 4.6, .4, "plastic_black", .06)
    box(g, 30.2, -52.6, 3.0, 3.2, 2, .4, "plastic_black", .06)
    q = Geo()
    prism(q, stadium(11.4, 2.7, 10), -4.6, -2.8, "rubber", .2, holes=[stadium(10.2, 1.7, 10)], seg=3)
    cap(q, stadium(10.4, 1.9, 10).P, [], -3.5, True, "mesh", ("tile", 2.4))
    g.merge(q, side_m("bottom", 15.9, 4.1))
    for i in range(5):  # moulded ribs
        box(g, 14.6 + i * 3, -51.4, 5.45, .5, 3.4, .16, "plastic_black", .06)
    for x in (9.9, 11.5):
        ribbon(g, fillet_path([(x, -57.5, 4.6), (x - 1.6, -59.6, 5.5), (x - 3.6, -61.4, 5.15), (x - 4.2, -62.0, 5.3)], .7), (1, 0, 0), .8, .09, "gold")
    return g


@builds("haptic")
def haptic():
    g = Geo()
    x, y = -20.45, -54.2
    prism(g, rrect(17.6, 10.2, 1.1, 6, x, y), 2.1, 5.3, "steel", .2, seg=4)
    prism(g, rrect(14.6, 7.79, .5, 5, x, y), 5.29, 5.33, "lbl_haptic", .02, seg=1, uv=rect_uv(x, y, 14.6, 7.79))
    for sx, hx in ((-1, -31.0), (1, -9.9)):
        prism(g, stadium(5.0, 3.0, 8, hx - sx * .9, y), 3.02, 3.28, "steel", .06, holes=[circle(.8, 20, hx, y)], seg=2)
        for yy in (-3, 3):
            disc(g, .3, 5.305, True, "steel_polish", 14, x + sx * 7.9, y + yy)
    ribbon(g, fillet_path([(-25, -59.2, 4.2), (-25, -59.7, 4.2), (-25, -60.2, 4.98), (-25, -61.8, 4.98)], .3), (1, 0, 0), 3.2, .1, "flex_amber")
    for i in (-1, 1):
        box(g, -25 + i * .8, -61.3, 5.02, .9, .8, .08, "solder", .03)
    return g


# ------------------------------------------------------------------ enclosure
def text_geo(txt, size, depth, mat, font="Inter-600", spacing=1.):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = txt, size, "CENTER", "CENTER"
    cu.font = bpy.data.fonts.load(os.path.join(HERE, "phone_kit", "fonts", font + ".ttf"), check_existing=True)
    cu.space_character, cu.resolution_u = spacing, 8
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.to_mesh()
    me.calc_loop_triangles()
    g = Geo()
    V = np.array([v.co for v in me.vertices])
    V[:, 2] = depth
    F = np.array([t.vertices[:] for t in me.loop_triangles])
    g.add(V, np.tile([0, 0, 1.], (len(V), 1)), V[:, :2] / 10, F, mat)
    edges = {}
    for t in F:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            edges[(a, b)] = 1
    for a, b in edges:
        if (b, a) not in edges:
            p, q = V[a], V[b]
            d = (q - p) / max(np.linalg.norm(q - p), 1e-9)
            n = np.array([d[1], -d[0], 0])
            g.add([p, q, q - [0, 0, depth], p - [0, 0, depth]], [n] * 4, np.zeros((4, 2)), [(0, 1, 2, 3)], mat)
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)
    return g


@builds("back_glass")
def back_glass():
    g = Geo()
    rear = Matrix.Rotation(PI, 4, 'Y')  # local +Z faces the rear
    cams = [(x, y) for x, y, _ in L.CAMS.values()]
    hs = [circle(6.5, 64, x, y) for x, y in cams] + [circle(3.05, 40, *L.FLASH), circle(2.5, 40, *L.LIDAR)]
    prism(g, BODY.inset(L.GLASS_INSET), .02, .74, "back_glass", .05, .42, holes=hs, hb=.02, seg=8, top="back_print", side="back_glass")
    px, py, pw, ph = L.PLATEAU
    po = squircle(pw, ph, 8.6, 24).move(px, py)
    prism(g, po, -1.35, .06, "plateau_glass", .01, .62, holes=hs, hb=.06, seg=8)
    for (x, y), r in zip(cams, (5.6, 5.2, 5.0)):  # machined lens rings + sapphire covers
        q = Geo()
        lathe(q, [(5.73, 1.42), (r - .04, 1.42)], "lens_barrel", 96)  # light baffle against the barrel
        lathe(q, [(7.15, 1.3), (7.15, 2.35), (7.08, 2.56), (6.9, 2.7), (6.62, 2.74), (6.4, 2.70), (6.28, 2.6), (6.25, 2.45), (6.25, 2.2)], "titanium_polish", 96, 60)
        lathe(q, [(7.15, 1.3), (7.15, 2.0)], "titanium", 96)
        lathe(q, [(6.27, 2.44), (5.72, 2.44)], "black_print", 96)
        lathe(q, [(5.72, 2.44), (5.72, 1.4)], "lens_barrel", 96)
        prism(q, circle(6.26, 96), 2.46, 2.60, "sapphire", .04, 0, seg=2, caps=(True, False))
        g.merge(q, Matrix.Translation((x, y, 0)) @ rear)
    # flash diffuser with Fresnel rings and the depth-sensor window
    q = Geo()
    prof = [(3.05, .9), (3.05, 1.42), (2.95, 1.5), (2.72, 1.5), (2.68, 1.3)]
    lathe(q, prof, "titanium_polish", 64, 50)
    fr = [(2.7, 1.28)]
    for i in range(7):
        r = 2.7 - i * .36
        fr += [(r - .04, 1.40), (r - .34, 1.27)]
    fr.append((.001, 1.36))
    lathe(q, fr, "flash_lens", 64, 25)
    g.merge(q, Matrix.Translation((*L.FLASH, 0)) @ rear)
    q = Geo()
    prism(q, circle(2.52, 56), 1.0, 1.39, "ir_glass", .04, 0, caps=(True, False))
    g.merge(q, Matrix.Translation((*L.LIDAR, 0)) @ rear)
    q = Geo()
    disc(q, .34, 1.356, True, "connector_black", 20)
    g.merge(q, Matrix.Translation((.9 + 1.6, 66.4 - 12.2 + 12.2 - 13.6 + 9, 0)) @ rear)
    # inlaid mark
    g.merge(text_geo("recivo", 12.2, .012, "logo_metal", spacing=.95), Matrix.Translation((0, -6, .02)) @ rear)
    g.merge(text_geo("RB-01  Built to be opened", 2.1, .006, "back_text", "Inter-500"), Matrix.Translation((0, -58, .02)) @ rear)
    return g


def _button(pid):
    def f():
        side, y, ln = BUTTONS[pid]
        q = Geo()
        prism(q, stadium(2.82, ln, 12), -.75, .42, "titanium", .28, 0, seg=6)
        prism(q, stadium(3.5, ln + .9, 10), -2.1, -1.95, "steel", .04)
        prism(q, stadium(2.3, ln - .8, 10), -2.0, -.7, "plastic_black", .04)
        for s in (-1, 1):
            prism(q, circle(.55, 20, 0, s * (ln / 2 - 2.2)), -2.6, -2.05, "steel_polish", .06)
        return Geo().merge(q, side_m(side, y, 4.1))
    return f


for _b in BUTTONS:
    BUILD[_b] = _button(_b)


def _keyflex(side, ys, y0, y1, tail):
    g = Geo()
    s = -1 if side == "left" else 1
    x = s * 32.98
    q = Geo()
    prism(q, rrect(2.6, y1 - y0, .6, 5, 0, (y0 + y1) / 2), -.05, .05, "flex_amber", .02, seg=1, uv=("tile", 4))
    prism(q, rrect(2.3, y1 - y0 - 1, .5, 5, 0, (y0 + y1) / 2), -.16, -.05, "steel", .03, seg=1)
    for y in ys:
        prism(q, circle(1.15, 32, 0, y), .04, .1, "gold", .01)
        dome(q, .95, .1, .2, "steel_polish", 28, 5, 0, y)
    R = Matrix.Rotation(math.radians(90 * s), 4, 'Y')
    g.merge(q, Matrix.Translation((x, 0, 4.1)) @ R)
    tail(g)
    return g


def _left_tail(g):
    c = L.CONNS["c_keys"]
    plug(g, *c[:4], c[4], "flex_amber")
    ribbon(g, fillet_path([(-32.98, 39, 4.4), (-32.98, 39, ZF), (-30.6, 39, ZF)], .3), (0, 1, 0), 3.6, .1, "flex_amber")


def _right_tail(g):
    ribbon(g, fillet_path([(32.98, 34, 3.6), (32.98, 35.6, 3.6), (32.98, 37.0, 3.6)], .3), (0, 0, 1), 1.6, .1, "flex_amber")
    for i in range(3):
        box(g, 32.85, 35.4 + i * .8, 3.2, .12, .5, .9, "gold", .02, seg=1)


BUILD["key_flex"] = lambda: _keyflex("left", [17.6, 31.5, 44.5], 11.5, 50, _left_tail)
BUILD["power_flex"] = lambda: _keyflex("right", [25.0], 16.5, 35, _right_tail)


@builds("sim_tray")
def sim_tray():
    g = Geo()
    y = L.SIM[1]
    q = Geo()
    prism(q, stadium(1.9, 13.94, 12), -1.2, .0, "titanium", .14, .05, holes=[circle(.42, 20, 0, -5.4)], hb=.06, seg=4)
    prism(q, stadium(1.9, 13.9, 12), -1.6, -1.15, "rubber", .1)
    g.merge(q, side_m("left", y, 4.75))
    cx = -26.6
    card = poly([(cx - 6.15, y - 4.4), (cx + 6.15, y - 4.4), (cx + 6.15, y + 2.75), (cx + 4.5, y + 4.4), (cx - 6.15, y + 4.4)], [.8, .8, .3, .3, .8], 5)
    prism(g, rrect(16.2, 12.0, .9, 5, cx + .1, y), 4.42, 5.08, "aluminium_cut", .08, holes=[card.inset(-.12)], hb=.04, seg=2)
    prism(g, card, 4.46, 5.1, "sim_card", .05, seg=2, uv=rect_uv(cx, y, 12.3, 8.8))
    return g


def _screw(sid):
    def f():
        _, kind, x, y = next(s for s in parts.SCREWS if s[0] == sid)
        k = sid[6]
        if k == "p":
            q = screw("penta", 0, 1.05, .6, .62, 3.4)
            return Geo().merge(q, side_m("bottom", x, 4.1) @ Matrix.Translation((0, 0, -.25)))
        zt = dict(c=5.31 + .38, b=PT + .58, m=5.98 + .38, s=3.44 + .55, h=3.28 + .55, d=3.5 + .55)[k]
        hh = .38 if k in "cm" else .5
        return screw(kind, zt, 1.2 if k != "c" else 1.15, hh, .58, dict(c=1.1, b=1.9, m=2.6).get(k, 1.7),
                     "screw_black" if k == "b" else "screw_steel").moved(x, y, 0, rz=sum(map(ord, sid)) * 37 % 90)
    return f


for _s in parts.SCREWS:
    BUILD[_s[0]] = _screw(_s[0])


# ------------------------------------------------------------------ damage
IMPACT = np.array([29.5, 61.0])


def glass_cracks():
    """Cracks run out from the corner that hit the floor, joined by broken rings."""
    g, rnd = Geo(), random.Random(21)
    edge = BODY.inset(L.GLASS_INSET + .5).P

    def inside(p):
        x, y = p
        hit = False
        for (x0, y0), (x1, y1) in zip(edge, np.roll(edge, -1, 0)):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                hit = not hit
        return hit

    def line(pts, w0, w1, z):
        pts = np.array(pts)
        if len(pts) < 2:
            return
        d = np.gradient(pts, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        n = np.stack([-d[:, 1], d[:, 0]], 1) * (np.linspace(w0, w1, len(pts)) / 2)[:, None]
        zz = np.full(len(pts), z)
        P = np.stack([np.column_stack([pts + n, zz]), np.column_stack([pts - n, zz])], 1)
        loft(g, P, np.broadcast_to([0, 0, 1.], P.shape), "crack", close_u=False)

    rays, n = [], 19
    for i in range(n):
        a = 2 * PI * (i + rnd.uniform(-.3, .3)) / n
        p, pts, reach = IMPACT.copy(), [IMPACT.copy()], rnd.choice([26, 40, 70, 120, 190])
        while inside(p) and np.linalg.norm(p - IMPACT) < reach:
            a += rnd.gauss(0, .085)
            p = p + np.array([math.cos(a), math.sin(a)]) * rnd.uniform(1.6, 3.4)
            pts.append(p)
            if rnd.random() < .10 and len(pts) > 4:  # forks
                q, b, fork = p.copy(), a + rnd.choice([-1, 1]) * rnd.uniform(.35, .8), [p.copy()]
                for _ in range(rnd.randint(4, 16)):
                    b += rnd.gauss(0, .1)
                    q = q + np.array([math.cos(b), math.sin(b)]) * rnd.uniform(1.4, 3)
                    if not inside(q):
                        break
                    fork.append(q)
                line(fork, .11, .03, 8.222)
        pts = [q for q in pts if inside(q)]
        rays.append(np.array(pts))
        line(pts, .26, .05, 8.226)

    def on(ray, r):
        d = np.linalg.norm(ray - IMPACT, axis=1)
        k = int(np.searchsorted(d, r))
        if k == 0 or k >= len(ray):
            return None
        t = (r - d[k - 1]) / max(d[k] - d[k - 1], 1e-6)
        return ray[k - 1] * (1 - t) + ray[k] * t

    radii = [2.2, 4.2, 6.8, 10, 14.5, 21, 30, 43]
    hits = [[on(ray, r * rnd.uniform(.9, 1.1)) for r in radii] for ray in rays]
    for i in range(n):
        j = (i + 1) % n
        for k in range(len(radii)):
            a, b = hits[i][k], hits[j][k]
            if a is None or b is None:
                continue
            if rnd.random() < (.95, .95, .9, .8, .65, .45, .3, .2)[k]:
                m = (a + b) / 2 + (IMPACT - (a + b) / 2) * rnd.uniform(-.02, .10)
                line([a, (a + m) / 2, m, (m + b) / 2, b], .14, .09, 8.224)
            # loose shards sit at slightly different angles, so they catch the light differently
            if k and k < 6 and hits[i][k - 1] is not None and hits[j][k - 1] is not None:
                q = [a, b, hits[j][k - 1], hits[i][k - 1]]
                t = np.array([rnd.gauss(0, .06), rnd.gauss(0, .06), 1.])
                z = 8.212 + k * .0005
                V = [(*p, z) for p in q]
                g.add(V, np.tile(t / np.linalg.norm(t), (4, 1)), np.zeros((4, 2)), [(0, 1, 2, 3)],
                      "shard_white" if k < 3 and rnd.random() < .55 else "shard")
    # glass has fallen out where it landed
    chip = poly([tuple(IMPACT + np.array([math.cos(a), math.sin(a)]) * rnd.uniform(1.0, 2.1)) for a in np.arange(9) * 2 * PI / 9], .02, 1)
    cap(g, chip.P, [], 8.229, True, "connector_black")
    return g


# ------------------------------------------------------------------ replacements and tools
@builds("screen_lit")
def screen_lit():
    g = Geo()
    o = BODY.inset(L.ACTIVE_INSET)
    cap(g, o.P, [pill(-.05).P], 7.333, True, "screen_on", rect_uv(0, 0, L.PANEL_W, L.PANEL_H))
    return g


def new_screen():
    g = Geo()
    for part in (display, oled, cover_glass):
        g.merge(part())
    return g


BUILD["battery"] = lambda: battery(True)
BUILD["battery_plug"] = BUILD["new_battery_plug"] = battery_plug
BUILD["screen_cable"] = BUILD["new_screen_cable"] = screen_cable
BUILD["screen_cable_open"] = lambda: screen_cable(True)
BUILD["battery_tabs"] = battery_tabs
BUILD["new_battery"] = lambda: battery().merge(battery_tabs())
BUILD["new_screen"] = new_screen
BUILD["cover_glass"] = lambda: cover_glass().merge(glass_cracks())

FLOOR = -111.54  # the mat, 1.45 app units below the middle of the phone


def flat(g):
    """Shapes drawn lying down (z up) turned to stand in the phone's frame (y up)."""
    return Geo().merge(g, Matrix.Rotation(math.radians(-90), 4, 'X'))


@builds("stand")
def stand():
    q = Geo()  # z up from the mat
    prism(q, rrect(124, 66, 9, 10), 1.2, 9, "stand_paint", 1.6, .5, seg=6)
    prism(q, rrect(96, 40, 5, 8), 8.9, 9.5, "rubber", .3, 0, seg=3, caps=(True, False))
    for x in (-50, 50):
        for y in (-24, 24):
            prism(q, circle(5, 32, x, y), 0, 1.4, "rubber", .3)
        lathe(q, [(0, 0), (4, 0), (4, 102), (3.4, 103), (0, 103)], "steel_polish", 40, x=x, y=-4.1)
        lathe(q, [(4, 9), (8, 9), (8, 13), (7, 14.5), (4, 14.5)], "aluminium_cut", 40, x=x, y=-4.1)
    return Geo().merge(flat(q), Matrix.Translation((0, FLOOR, 0)))


def _clamp(s):
    def f():
        g = Geo()
        j = poly([(36.0, 0), (58, 0), (58, 16), (44, 16), (44, 24), (36.0, 24)], [1, 3, 3, 1.5, 2, 1], 6)
        o = Outline(j.P + np.array([2.2, -22]), j.N)
        prism(g, o, -6.5, 14.7, "stand_paint", .9, seg=5)
        q = Geo()
        prism(q, rrect(17, 21, 1.5, 6), 0, 2.5, "rubber", .5, seg=4)
        for i in range(6):
            box(q, 0, -8 + i * 3.2, -.0, 16, 1, 2.75, "rubber", .2)
        g.merge(q, Matrix.Translation((38.45, -10, 4.1)) @ Matrix.Rotation(math.radians(-90), 4, 'Y'))
        q = Geo()  # thumb wheel
        wheel = [(r * math.cos(a), r * math.sin(a)) for i in range(48) for a, r in [(2 * PI * i / 48, 7.2 if i % 2 else 6.5)]]
        prism(q, poly(wheel, .25, 2), 1.5, 7, "aluminium_cut", .5, seg=3)
        lathe(q, [(0, 0), (2.4, 0), (2.4, 2)], "steel_polish", 24)
        g.merge(q, Matrix.Translation((60.2, -14, 4.1)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
        return g if s > 0 else Geo().merge(g, Matrix.Translation((0, 0, 8.2)) @ Matrix.Rotation(PI, 4, 'Y'))
    return f


BUILD["clamp_right"], BUILD["clamp_left"] = _clamp(1), _clamp(-1)


@builds("charging_cable")
def charging_cable():
    """Drawn plugged in. The power bank lies on the bench behind the stand."""
    g = Geo()
    q = Geo()  # z = out of the port
    prism(q, stadium(8.2, 2.45, 12), -6.4, 1, "steel_polish", .25, 0, holes=[stadium(7.0, 1.3, 10)], hb=.05, seg=3)
    cap(q, stadium(7.1, 1.4, 10).P, [], -2, False, "connector_black")
    prism(q, stadium(12.4, 6.4, 14), .7, 15.5, "pet_white", .7, seg=6)
    lathe(q, [(2.9, 15), (2.5, 17), (2.2, 22.5), (1.5, 22.8)], "pet_white", 32)
    g.merge(q, side_m("bottom", 0, 4.1))
    y = FLOOR + 1.7
    p = fillet_path([(0, -96, 4.1), (0, -100.2, 4.1), (1, -100.4, -20), (3, -100.4, -33), (8, y, -50), (30, y, -66), (44, y, -70)], 7, 10)
    tube(g, p, 1.6, "cable_white", 20)
    q = Geo()
    prism(q, rrect(92, 46, 8, 10), .4, 15, "bank", 2.6, seg=8)
    for i in range(4):
        prism(q, circle(.9, 20, 30 + i * 4, 15), 14.95, 15.05, "screen_dot", .02)
    q.merge(text_geo("recivo", 8, .04, "logo_metal", spacing=.95), Matrix.Translation((-18, 0, 15)))
    g.merge(flat(q), Matrix.Translation((88, FLOOR, -72)))
    return g


@builds("screw_dish")
def screw_dish():
    q = Geo()
    lathe(q, [(0, 0), (19, 0), (20, .4), (25.2, 6.6), (25.6, 7.4), (25.2, 7.9), (24.4, 7.7), (19, 2.4), (17.5, 1.8), (0, 1.8)], "steel_polish", 96, 40)
    return Geo().merge(flat(q), Matrix.Translation((0, FLOOR, 0)))


@builds("battery_tray")
def battery_tray():
    q = Geo()
    o = rrect(64, 100, 7, 10)
    prism(q, o, 0, 11, "steel", .5, .8, holes=[rrect(62, 98, 6, 10)], hb=.4, seg=4, caps=(True, False))
    prism(q, rrect(62.6, 98.6, 6.2, 10), 0, 1.4, "steel", .1, .8)
    prism(q, rrect(67, 103, 8.5, 10), 10, 11.2, "steel", .5, holes=[rrect(62.4, 98.4, 6.2, 10)], hb=.4, seg=4)
    return Geo().merge(flat(q), Matrix.Translation((0, FLOOR, 0)))


@builds("mat")
def mat():
    q = Geo()
    prism(q, rrect(520, 300, 9, 10), -3, 0, "mat", .9, .2, seg=5, uv=("tile", 100))
    prism(q, rrect(508, 288, 6, 8), -.5, .05, "mat_line", .02, 0, holes=[rrect(506.8, 286.8, 5.4, 8)], seg=1, caps=(True, False))
    return Geo().merge(flat(q), Matrix.Translation((0, FLOOR, 12)))


@builds("bench")
def bench():
    q = Geo()
    prism(q, rrect(1800, 760, 6, 8), -35, -3, "oak", 2.5, seg=5, uv=("tile", 600))
    return Geo().merge(flat(q), Matrix.Translation((0, FLOOR, 20)))


# ------------------------------------------------------------------ export
S, RISE = .013, 1.45  # app units per mm, and the height of the phone's middle


def to_app(v, rise=0.):
    return [round(v[0] * S, 4), round(v[1] * S + rise, 4), round(v[2] * S, 4)]


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows, total = [], 0
    # The screen swings open on its left edge, and a battery plug bends up on its cable.
    hinge = (L.GLASS_INSET - L.W / 2, 0, 7.4)
    V = BUILD["new_battery"]().arrays()[0]
    pivots = {"display": hinge, "new_screen": hinge, "battery_plug": PLUG_HINGE, "new_battery_plug": PLUG_HINGE,
              "battery": (V.min(0) + V.max(0)) / 2}
    pivots["new_battery"] = pivots["battery"]
    # Where the spare parts and tools start, in mm: x right, z towards you, and how high the pivot sits.
    places = {"new_screen": (118 + hinge[0], .9, 25), "new_battery": (184, 2.0, 8), "screw_dish": (0, 4, 80), "battery_tray": (-188, 5.6, 12)}
    fixed_to = {"new_screen_cable": "new_screen", "new_battery_plug": "new_battery"}
    for pid, label, group, apart, about in parts.PIECES:
        g = BUILD[pid]()
        if pid in ("display", "oled_panel", "cover_glass"):
            g = g.moved(0, 0, LIFT)
        V = g.arrays()[0]
        lo, hi = V.min(0), V.max(0)
        o = pivots.get(pid)
        if o is None:
            o = (lo + hi) / 2
        o = np.array(o, float)
        if pid == "usb_port":
            port = o
        rows.append([pid, label, group, apart, about, g, o, lo, hi])
    out = []
    for pid, label, group, apart, about, g, o, lo, hi in rows:
        at = np.array(o, float)
        if pid == "charging_cable":
            o, at = port, port + np.array([82, 0, -84])
        elif pid in places:
            x, h, z = places[pid]
            at = np.array([x, FLOOR + h, z])
        elif pid in fixed_to:  # wherever the spare is lying, its cable keeps its place on it
            spare = fixed_to[pid]
            x, h, z = places[spare]
            at = np.array([x, FLOOR + h, z]) + at - pivots[spare]
        to_object(g, pid, o, materials.get, place=lambda v, a=at: (np.asarray(v)) @ np.array([[S, 0, 0], [0, 0, S], [0, -S, 0]]),
                  at=(at[0] * S, -at[2] * S, at[1] * S + RISE))
        mid = (lo + hi) / 2 - o
        row = dict(id=pid, label=label, group=group, position=to_app(at, RISE),
                   labelAt=to_app((mid[0], hi[1] - o[1] + 6, mid[2])), centre=to_app(mid), size=round(float((hi - lo).max()) * S, 4))
        if any(apart):
            row["apart"] = to_app(apart)
        if about:
            row["about"] = about
        out.append(row)
        total += sum(len(f) - 2 for f in g.F)
    out.sort(key=lambda r: parts.GROUPS.index(r["group"]))
    return out, total


if __name__ == "__main__":
    ROOT = os.path.dirname(HERE)
    rows, total = build()
    with open(os.path.join(ROOT, "src", "trades", "phone.pieces.json"), "w") as fh:
        json.dump(rows, fh, indent=1)
        fh.write("\n")
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "build", "phone.glb"), export_format="GLB", export_yup=True,
                              export_image_format="WEBP", export_image_quality=90, export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "build", "phone.blend"), compress=True)
    print(f"EXPORTED {len(rows)} pieces, {total} triangles")
