"""Shared dimensions (mm) and logic-board placement.

Pure python so that the texture painter (Pillow) and the Blender build read the
exact same layout: every pad in the artwork sits under a real component.

Axes: +X right and +Y up looking at the screen, +Z out of the screen.
"""
import random

# ---- phone envelope -------------------------------------------------------
W, H = 71.6, 149.6
CORNER = 12.0
Z_BACK, Z_FRONT = 0.0, 8.2
GLASS_INSET = 1.16
ACTIVE_INSET = 2.75
PILL = (0.0, 66.0, 19.5, 5.7)  # cx, cy, w, h
PANEL_W, PANEL_H = W - 2 * ACTIVE_INSET, H - 2 * ACTIVE_INSET

# ---- rear cameras ---------------------------------------------------------
CAMS = {
    "main": (23.4, 61.9, 13.0),
    "ultrawide": (23.4, 46.2, 12.4),
    "tele": (9.0, 54.1, 12.4),
}
FLASH = (9.0, 66.2)
LIDAR = (9.0, 42.4)
PLATEAU = (16.2, 54.1, 32.6, 33.6)

# ---- logic board ----------------------------------------------------------
BOARD_POLY = [(-32.8, -44), (-7.2, -44), (-7.2, 28.6), (32.4, 28.6),
              (32.4, 38.2), (1.8, 38.2), (1.8, 61), (-32.8, 61)]
BOARD_R = [1.6, 1.6, 1.4, 1.6, 1.6, 1.4, 1.6, 1.6]
BOARD_BB = (-33.8, -45.0, 33.4, 62.0)
BOARD_Z0, BOARD_Z1 = 3.15, 3.95

SHIELD = (-16.2, 45.2, 27.0, 21.0)

# id: (cx, cy, w, h, height, kind)
CHIPS = {
    "soc": (-20.4, 45.2, 14.6, 14.6, 1.05, "bga"),
    "pmic2": (-7.6, 50.4, 5.4, 5.4, 0.7, "csp"),
    "lpddr_pwr": (-7.6, 43.2, 4.4, 4.4, 0.65, "csp"),
    "nand": (-25.2, 17.2, 11.5, 13.5, 0.95, "bga"),
    "pmic": (-26.2, 3.0, 8.8, 8.8, 0.8, "bga"),
    "modem": (-25.4, -10.4, 10.2, 10.2, 0.9, "bga"),
    "rfic": (-13.2, -4.6, 5.6, 5.6, 0.65, "csp"),
    "pa1": (-11.6, -13.4, 5.2, 6.6, 0.75, "qfn"),
    "pa2": (-11.6, -21.6, 5.2, 4.6, 0.75, "qfn"),
    "wifi": (-26.4, -22.2, 9.2, 6.8, 0.95, "can"),
    "codec": (-18.4, -24.6, 3.8, 3.8, 0.6, "csp"),
    "chg": (-18.2, -17.9, 3.6, 4.0, 0.6, "csp"),
    "nfc": (-11.6, -29.0, 4.0, 3.6, 0.6, "csp"),
    "uwb": (-28.4, 31.0, 5.0, 4.2, 0.7, "csp"),
    "amp": (-19.6, 30.6, 3.6, 3.4, 0.55, "csp"),
    "imu": (0.6, 33.6, 3.0, 3.0, 0.75, "qfn"),
}

# board-to-board connectors: cx, cy, long, short, vertical?
CONNS = {
    "c_batt": (-12.4, 21.2, 6.4, 3.0, False),
    "c_disp1": (-12.4, 14.4, 7.6, 2.5, False),
    "c_disp2": (-12.4, 7.8, 7.6, 2.5, False),
    "c_dock": (-13.4, -36.6, 8.2, 2.5, False),
    "c_front": (-13.0, 58.2, 7.8, 2.4, False),
    "c_cam_tele": (8.6, 33.2, 6.8, 2.4, False),
    "c_cam_uw": (17.4, 33.2, 6.8, 2.4, False),
    "c_cam_main": (26.4, 33.2, 6.8, 2.4, False),
    "c_flash": (-0.6, 46.0, 4.6, 1.9, True),
    "c_keys": (-30.6, 39.0, 4.4, 2.0, True),
}
BRACKET = (-12.2, 14.4, 10.2, 22.0)
BRACKET_SCREWS = [(-16.1, 24.1), (-8.5, 3.6), (-16.1, 4.4)]
COAX = [(-9.2, -33.0), (-24.2, 58.2)]
SIM = (-24.6, -35.6, 15.6, 14.0)

BOARD_SCREWS = [(-30.9, 59.0), (-0.2, 58.9), (-9.3, -42.0), (13.0, 36.2)]
BOARD_HOLES = BOARD_SCREWS + BRACKET_SCREWS


def _rects_overlap(a, b, m):
    return (abs(a[0] - b[0]) * 2 < a[2] + b[2] + 2 * m and
            abs(a[1] - b[1]) * 2 < a[3] + b[3] + 2 * m)


def _in_board(x, y, w, h, m=0.45):
    def col(x0, y0, x1, y1):
        return x - w / 2 > x0 + m and x + w / 2 < x1 - m and \
            y - h / 2 > y0 + m and y + h / 2 < y1 - m
    return col(-32.8, -44, -7.2, 61) or col(-32.8, 28.6, 1.8, 61) or \
        col(-32.8, 28.6, 32.4, 38.2)


def keepouts():
    k = [(c[0], c[1], c[2], c[3]) for c in CHIPS.values()]
    for cx, cy, l, s, v in CONNS.values():
        k.append((cx, cy, s + .5, l + .5) if v else (cx, cy, l + .5, s + .5))
    k += [(x, y, 3.4, 3.4) for x, y in BOARD_SCREWS]
    k += [(x, y, 2.6, 2.6) for x, y in BRACKET_SCREWS]
    k += [(x, y, 2.4, 2.4) for x, y in COAX]
    k.append((24.0, 37.0, 14.5, 1.3))  # silkscreen title
    k.append((SIM[0] - 1, SIM[1], SIM[2] + 2, SIM[3]))
    sx, sy, sw, sh = SHIELD
    for dx in (-1, 1):
        k.append((sx + dx * sw / 2, sy, 1.1, sh + 1))
    for dy in (-1, 1):
        k.append((sx, sy + dy * sh / 2, sw + 1, 1.1))
    return k


# type: body w, body h, height
SMD = {
    "c0201": (0.60, 0.30, 0.30),
    "c0402": (1.00, 0.50, 0.50),
    "c0603": (1.55, 0.80, 0.78),
    "r0201": (0.60, 0.30, 0.23),
    "r0402": (1.00, 0.50, 0.35),
    "l2016": (2.00, 1.60, 0.90),
    "l1210": (1.30, 1.00, 0.70),
    "xtal": (2.00, 1.60, 0.60),
    "sot": (1.00, 0.80, 0.45),
    "bead": (1.00, 0.50, 0.50),
}


def components(seed=11):
    """[(type, x, y, rot90)] packed around the ICs the way a real board is:
    rows of decoupling capacitors hugging each package, inductors beside the
    PMICs, then neat banks filling what is left."""
    rnd = random.Random(seed)
    placed, out = keepouts(), []

    def put(t, x, y, r, m=0.1):
        w, h, _ = SMD[t]
        if r:
            w, h = h, w
        box = (x, y, w, h)
        if not _in_board(x, y, w, h):
            return False
        if any(_rects_overlap(box, p, m) for p in placed):
            return False
        placed.append(box)
        out.append((t, round(x, 3), round(y, 3), r))
        return True

    for cid in ("pmic", "pmic2", "lpddr_pwr", "chg"):
        cx, cy, w, h, *_ = CHIPS[cid]
        for side in (1, -1):
            for i in range(-3, 4):
                put("l2016" if cid == "pmic" else "l1210",
                    cx + side * (w / 2 + 1.5), cy + i * 1.95, False, .16)
                put("l2016" if cid == "pmic" else "l1210",
                    cx + i * 2.3, cy + side * (h / 2 + 1.35), False, .16)
    for x, y in ((-18.6, -10.5), (-18.4, 37.2), (-17.6, 0.6), (-29.6, 25.6)):
        put("xtal", x, y, False, .15)
    for cid, (cx, cy, w, h, _, _) in CHIPS.items():
        for ring, t in ((0.42, "c0201"), (1.02, "c0201"), (1.85, "c0402")):
            bw, bh, _ = SMD[t]
            pitch = bh + 0.2
            for s in (1, -1):
                n = int(w / pitch)
                for i in range(n):
                    if rnd.random() < .93:
                        put(t if rnd.random() < .8 else t.replace("c", "r"),
                            cx - w / 2 + (i + .5) * w / n,
                            cy + s * (h / 2 + ring + bw / 2 - .12), True)
                n = int(h / pitch)
                for i in range(n):
                    if rnd.random() < .93:
                        put(t if rnd.random() < .8 else t.replace("c", "r"),
                            cx + s * (w / 2 + ring + bw / 2 - .12),
                            cy - h / 2 + (i + .5) * h / n, False)
    for _ in range(2600):
        x, y = rnd.uniform(-32, 32), rnd.uniform(-43.5, 60.5)
        t = rnd.choices(["c0402", "c0201", "r0402", "sot", "c0603", "bead", "l1210"],
                        [6, 7, 3, 1.2, 1.6, 1.2, .8])[0]
        r = rnd.random() < .5
        w, h, _ = SMD[t]
        n = rnd.choice([2, 3, 4, 5, 6]) if t[0] in "cr" else rnd.choice([1, 1, 2])
        for i in range(n):
            dx, dy = ((i * (h + .22), 0) if r else (0, i * (h + .22)))
            if not put(t, x + dx, y + dy, r, .13):
                break
    return out


if __name__ == "__main__":
    c = components()
    print(len(c), "passives")
