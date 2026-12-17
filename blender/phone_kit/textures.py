"""Paints every texture map used by the phone. Each job is independent and runs
in its own process:  python textures.py [job ...]"""
import math
import os
import random
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter, zoom

import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "build", "phone_textures")


def font(name, size):
    return ImageFont.truetype(os.path.join(HERE, "fonts", name + ".ttf"), max(1, int(size)))


def save(im, name):
    if isinstance(im, np.ndarray):
        im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    im.save(os.path.join(OUT, name + ".png"), compress_level=3)


def normal_from_height(h, strength, wrap=False):
    if wrap:
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    else:
        dy, dx = np.gradient(h)
        dx, dy = dx * 2 * strength, dy * 2 * strength
    n = np.stack([-dx, dy, np.ones_like(h)], 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * .5 + .5) * 255


def tracked(d, xy, text, f, fill, tr=0., anchor="la"):
    """Text with letter tracking (em)."""
    ad = [d.textlength(c, font=f) + tr * f.size for c in text]
    x, y = xy
    if anchor[0] == "m":
        x -= (sum(ad) - tr * f.size) / 2
    elif anchor[0] == "r":
        x -= sum(ad) - tr * f.size
    for c, a in zip(text, ad):
        d.text((x, y), c, font=f, fill=fill, anchor="l" + anchor[1])
        x += a


def datamatrix(d, x, y, s, n, fill, seed=1):
    r = random.Random(seed)
    c = s / n
    for i in range(n):
        for j in range(n):
            on = i == 0 or j == n - 1 or (i == n - 1 and j % 2 == 0) or \
                (j == 0 and i % 2 == 0) or (0 < i < n - 1 and 0 < j < n - 1 and r.random() < .5)
            if on:
                d.rectangle([x + i * c, y + j * c, x + (i + 1) * c - .01, y + (j + 1) * c - .01], fill=fill)


# ------------------------------------------------------------------ screen
def screen():
    w, h = 1322, 2882
    s = 4
    yy, xx = np.mgrid[0:h // s + 1, 0:w // s + 1].astype(float)
    u, v = xx / (w / s), yy / (w / s)
    # folded-silk wallpaper: iterated domain warp, lit from its own gradient
    a, b = u * 1.15 + .2, v * .95
    for k in range(1, 5):
        a, b = (a + .42 / k * np.sin(k * 1.35 * b + .6 * k + .4),
                b + .42 / k * np.cos(k * 1.2 * a + 1.1 * k))
    f = .5 + .5 * np.sin(2.1 * a + 1.2 * b)
    g = .5 + .5 * np.sin(1.4 * b - 1.9 * a + 1.3)
    stops = np.array([[6, 14, 38], [16, 52, 120], [36, 118, 190], [240, 136, 92], [255, 214, 168]], float)
    t = np.clip(.62 * f + .5 * g * f + .05, 0, 1) * (len(stops) - 1)
    i = np.clip(t.astype(int), 0, len(stops) - 2)
    fr = (t - i)[..., None]
    fr = fr * fr * (3 - 2 * fr)
    col = stops[i] * (1 - fr) + stops[i + 1] * fr
    gy, gx = np.gradient(f + .6 * g)
    lit = 1 + np.clip((gx * .7 - gy) * 26, -.55, .5)
    col = col * lit[..., None]
    vig = 1 - .42 * np.clip((v / v.max() - .55) * 2, 0, 1) ** 1.5 - .25 * np.clip(.3 - v / v.max(), 0, 1) * 2
    col = np.clip(col * vig[..., None], 0, 255)
    col = zoom(col, (s, s, 1), order=1)[:h, :w]
    col += np.random.default_rng(1).normal(0, 1.1, col.shape)
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert("RGBA")

    glass = im.filter(ImageFilter.GaussianBlur(38))
    ov = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(ov)
    W = (255, 255, 255, 255)
    d.text((w / 2, 452), "Thursday 17 December", font=font("Inter-500", 56), fill=(255, 255, 255, 225), anchor="mm")
    tracked(d, (w / 2, 650), "10:24", font("Inter-600", 330), W, -.045, "mm")
    # status bar
    d.text((168, 140), "Recivo", font=font("Inter-600", 46), fill=W, anchor="mm")
    for k in range(4):
        d.rounded_rectangle([1010 + k * 15, 152 - 10 - k * 7, 1020 + k * 15, 156], 3, fill=W)
    for k, r in enumerate((12, 25, 38)):
        d.arc([1110 - r, 156 - r - 4, 1110 + r, 156 + r - 4], 225, 315, fill=W, width=8)
    d.rounded_rectangle([1166, 122, 1240, 158], 11, outline=(255, 255, 255, 150), width=4)
    d.rounded_rectangle([1172, 128, 1222, 152], 6, fill=W)
    d.rounded_rectangle([1244, 133, 1249, 147], 2, fill=(255, 255, 255, 150))

    def pane(box, r, tint=(255, 255, 255, 46)):
        m = Image.new("L", im.size)
        ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
        im.paste(glass, (0, 0), m)
        d.rounded_rectangle(box, r, fill=tint, outline=(255, 255, 255, 58), width=2)

    pane([62, 2130, w - 62, 2350], 58)
    d.rounded_rectangle([98, 2172, 234, 2308], 34, fill=(12, 20, 34, 255))
    d.ellipse([134, 2208, 198, 2272], outline=(120, 220, 200, 255), width=11)
    d.line([187, 2261, 210, 2284], fill=(120, 220, 200, 255), width=12)
    d.text((276, 2212), "Repair complete", font=font("Inter-600", 47), fill=W, anchor="lm")
    d.text((276, 2274), "New screen and battery are working", font=font("Inter-400", 41),
           fill=(255, 255, 255, 215), anchor="lm")
    d.text((w - 108, 2212), "now", font=font("Inter-400", 38), fill=(255, 255, 255, 180), anchor="rm")
    for cx in (190, w - 190):
        pane([cx - 78, 2586, cx + 78, 2742], 78)
    x, y = 190, 2664  # torch glyph
    d.polygon([(x - 23, y - 38), (x + 23, y - 38), (x + 23, y - 24), (x + 12, y - 4), (x + 12, y + 40), (x - 12, y + 40),
               (x - 12, y - 4), (x - 23, y - 24)], fill=W)
    d.ellipse([x - 5, y + 4, x + 5, y + 14], fill=(60, 80, 110, 255))
    x = w - 190
    d.rounded_rectangle([x - 40, y - 24, x + 40, y + 32], 13, fill=W)
    d.rounded_rectangle([x - 17, y - 35, x + 17, y - 15], 6, fill=W)
    d.ellipse([x - 18, y - 14, x + 18, y + 22], outline=(60, 80, 110, 255), width=7)
    d.rounded_rectangle([w / 2 - 225, h - 52, w / 2 + 225, h - 38], 7, fill=W)
    save(Image.alpha_composite(im, ov).convert("RGB"), "screen")


# ------------------------------------------------------------------ PCB
def _offset_poly(pts, off):
    out = []
    for i, p in enumerate(pts):
        ns = []
        for a, b in ((i - 1, i), (i, i + 1)):
            if a >= 0 and b < len(pts):
                dx, dy = pts[b][0] - pts[a][0], pts[b][1] - pts[a][1]
                l = math.hypot(dx, dy)
                ns.append((-dy / l, dx / l))
        nx, ny = sum(n[0] for n in ns), sum(n[1] for n in ns)
        k = 2 / (nx * nx + ny * ny) if len(ns) == 2 else 1
        out.append((p[0] + nx * k * off, p[1] + ny * k * off))
    return out


def pcb(bottom=False):
    S, SS = (24, 2) if bottom else (40, 2)
    x0, y0, x1, y1 = L.BOARD_BB
    k = S * SS
    w, h = int((x1 - x0) * k), int((y1 - y0) * k)
    px = (lambda x, y: ((x1 - x) * k, (y1 - y) * k)) if bottom else (lambda x, y: ((x - x0) * k, (y1 - y) * k))
    rnd = random.Random(8 if bottom else 5)

    def layer():
        im = Image.new("L", (w, h))
        return im, ImageDraw.Draw(im)

    def rect(d, x, y, rw, rh, v=255, r=0.):
        a, b = px(x - rw / 2, y + rh / 2), px(x + rw / 2, y - rh / 2)
        d.rounded_rectangle([min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]], r * k, fill=v)

    def dot(d, x, y, r, v=255):
        c = px(x, y)
        d.ellipse([c[0] - r * k, c[1] - r * k, c[0] + r * k, c[1] + r * k], fill=v)

    traces, dt = layer()
    vias, dv = layer()
    gold, dg = layer()
    silk, ds = layer()
    pour, dp = layer()

    # copper pour blocks with clearance channels
    for _ in range(90):
        rect(dp, rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(3, 12), rnd.uniform(3, 12), 255, .4)
    # bus bundles at 45 degree increments
    q = 12
    occ = Image.new("L", (int((x1 - x0) * q), int((y1 - y0) * q)))
    anchors = [(c[0] + rnd.uniform(-.5, .5) * c[2], c[1] + rnd.uniform(-.5, .5) * c[3])
               for c in L.CHIPS.values() for _ in range(26)] + \
              [(c[0], c[1]) for c in L.CONNS.values() for _ in range(6)]
    D = [(math.cos(a * math.pi / 4), math.sin(a * math.pi / 4)) for a in range(8)]
    for t in range(1500):
        x, y = rnd.choice(anchors) if t < 800 else (rnd.uniform(-33, 32), rnd.uniform(-44, 61))
        n, pitch, a = rnd.choice([1, 2, 3, 4, 5, 6, 8, 10]), .2, rnd.randrange(8)
        pts = [(x, y)]
        for _ in range(rnd.randint(2, 5)):
            l = rnd.uniform(1.8 + n * .12, 8.5)
            x, y = x + D[a][0] * l, y + D[a][1] * l
            pts.append((x, y))
            a = (a + rnd.choice([-1, 1])) % 8
        test = Image.new("L", occ.size)
        ImageDraw.Draw(test).line([((p[0] - x0) * q, (y1 - p[1]) * q) for p in pts], fill=255,
                                  width=int((n * pitch + .24) * q), joint="curve")
        bb = test.getbbox()
        if not bb:
            continue
        A, B = np.asarray(test.crop(bb)) > 0, np.asarray(occ.crop(bb)) > 0
        if (A & B).sum() > .015 * A.sum():
            continue
        occ = ImageChops.lighter(occ, test)
        for i in range(n):
            o = (i - (n - 1) / 2) * pitch
            pp = _offset_poly(pts, o)
            st = [.0, .22][i % 2]
            e0 = (pp[0][0] + (pp[1][0] - pp[0][0]) * st / 3, pp[0][1] + (pp[1][1] - pp[0][1]) * st / 3)
            pp[0] = e0
            dt.line([px(*p) for p in pp], fill=255, width=max(2, int(.09 * k)), joint="curve")
            for e in (pp[0], pp[-1]):
                dot(dv, *e, .1)
    for _ in range(900):
        dot(dv, rnd.uniform(-33, 32), rnd.uniform(-44, 61), .085)

    keep = L.keepouts()

    def free(x, y, r):
        return all(abs(x - c[0]) > c[2] / 2 + r or abs(y - c[1]) > c[3] / 2 + r for c in keep)

    comps = [] if bottom else L.components()
    if not bottom:
        for t, x, y, r in comps:
            bw, bh, _ = L.SMD[t]
            keep.append((x, y, bh if r else bw, bw if r else bh))
            for s in (-1, 1):
                o = s * (bw / 2 - .02)
                pw, ph = bw * .36, bh * 1.06
                rect(dg, x + (0 if r else o), y + (o if r else 0), ph if r else pw, pw if r else ph, 255, .05)
        for cid, (cx, cy, cw, ch, _, kind) in L.CHIPS.items():
            if kind in ("bga", "csp"):
                p = .5 if cid in ("soc", "modem", "pmic") else .62 if cid == "nand" else .42
                nx, ny = int((cw - .5) / p), int((ch - .5) / p)
                for i in range(nx):
                    for j in range(ny):
                        u, v = abs(i - (nx - 1) / 2) / nx, abs(j - (ny - 1) / 2) / ny
                        if cid == "soc" and .22 < max(u, v) < .29:
                            continue
                        if cid == "nand" and v < .16 and u > .2:
                            continue
                        dot(dg, cx + (i - (nx - 1) / 2) * p, cy + (j - (ny - 1) / 2) * p, p * .27)
            else:
                rect(dg, cx, cy, cw * .55, ch * .55, 255, .1)
                m = int(cw / .5)
                for i in range(m):
                    for s in (-1, 1):
                        rect(dg, cx + (i - (m - 1) / 2) * .5, cy + s * (ch / 2 + .05), .26, .5)
            cxl, cyl = cx - cw / 2 - .22, cy + ch / 2 + .22
            dot(ds, cxl, cyl, .11)
        for cx, cy, l, s, v in L.CONNS.values():
            n = int((l - 1.2) / .35)
            for i in range(n):
                o = (i - (n - 1) / 2) * .35
                for sgn in (-1, 1):
                    q2 = sgn * (s / 2 + .12)
                    rect(dg, cx + (q2 if v else o), cy + (o if v else q2), .42 if v else .2, .2 if v else .42)
        sx, sy, sw, sh = L.SHIELD
        for dx in (-1, 1):
            rect(dg, sx + dx * sw / 2, sy, .75, sh + .7, 255, .2)
        for dy in (-1, 1):
            rect(dg, sx, sy + dy * sh / 2, sw + .7, .75, 255, .2)
    else:
        for _ in range(26):
            cx, cy = rnd.uniform(-30, -10), rnd.uniform(-40, 57)
            n, m = rnd.randint(3, 11), rnd.randint(2, 9)
            for i in range(n):
                for j in range(m):
                    dot(dg, cx + i * .55, cy + j * .55, .15)
    for x, y in L.BOARD_SCREWS:
        dot(dg, x, y, 1.75)
    for x, y in L.BRACKET_SCREWS:
        dot(dg, x, y, 1.2)
    # test points
    n = 0
    for _ in range(4000):
        x, y, r = rnd.uniform(-32, 31), rnd.uniform(-43, 60), rnd.choice([.28, .34, .42])
        if free(x, y, r + .1) and L._in_board(x, y, 2 * r, 2 * r):
            dot(dg, x, y, r)
            keep.append((x, y, 2 * r + .2, 2 * r + .2))
            n += 1
            if n > (190 if bottom else 120):
                break
    # silkscreen
    f, f2 = font("Inter-600", .78 * k), font("Mono-500", .5 * k)
    if not bottom:
        for cid, (cx, cy, cw, ch, _, _) in L.CHIPS.items():
            c = [px(cx - cw / 2 - .2, cy + ch / 2 + .2), px(cx + cw / 2 + .2, cy - ch / 2 - .2)]
            e = .7 * k
            for X, dx in ((c[0][0], 1), (c[1][0], -1)):
                for Y, dy in ((c[0][1], 1), (c[1][1], -1)):
                    ds.line([(X + dx * e, Y), (X, Y), (X, Y + dy * e)], fill=220, width=int(.07 * k))
        for i, (t, x, y, r) in enumerate(comps):
            if i % 5 == 0 and free(x + .9, y + .55, .22):
                ds.text(px(x + .9, y + .55), "%s%d" % (t[0].upper(), 100 + i), font=f2, fill=190, anchor="mm")
        ds.text(px(24.0, 37.0), "RECIVO  RB-01 MAIN  REV C", font=f, fill=235, anchor="mm")
    else:
        ds.text(px(-20, 25), "RECIVO RB-01  BTM", font=f, fill=235, anchor="mm")

    T, Vv, G, K, P = [np.asarray(i.resize((w // SS, h // SS), Image.BOX)).astype(np.float32) / 255
                      for i in (traces, vias, gold, silk, pour)]
    clear = gaussian_filter(G, S * .055) > .06
    T, Vv, K = T * (1 - clear), Vv * (1 - clear), K * (1 - clear)
    halo = np.clip(gaussian_filter(T, S * .05) * 2.2, 0, 1)
    P = P * (1 - halo)
    rng = np.random.default_rng(3)
    base = np.array([9, 37, 36], np.float32)
    c = base + P[..., None] * np.array([3, 13, 12]) + (T[..., None]) * np.array([14, 50, 44]) \
        + Vv[..., None] * np.array([26, 62, 50])
    c += gaussian_filter(rng.normal(0, 1, T.shape), 1.2)[..., None] * 3
    edge = (clear & (G < .5))[..., None]
    c = np.where(edge, np.array([44, 52, 30], np.float32), c)
    gcol = np.array([233, 184, 98], np.float32) + gaussian_filter(rng.normal(0, 1, T.shape), 3)[..., None] * 30
    c = c * (1 - G[..., None]) + gcol * G[..., None]
    c = c * (1 - K[..., None]) + np.array([214, 222, 216]) * K[..., None]
    name = "pcb_bottom" if bottom else "pcb"
    save(c, name + "_col")
    orm = np.zeros((*T.shape, 3), np.float32)
    orm[..., 0] = 255
    orm[..., 1] = 255 * (.36 + .05 * P - .06 * T + K * .35) * (1 - G) + 255 * .3 * G
    orm[..., 2] = 255 * G
    save(orm, name + "_orm")
    if not bottom:
        ht = gaussian_filter(T * .8 + P * .35 + Vv * .7 + K * .6 + G * .35, .7)
        save(normal_from_height(ht, .42), name + "_nrm")


def pcb_bottom():
    pcb(True)


# ------------------------------------------------------------------ chips
MARKS = {
    "soc": ("R1 PRO", ["RCV-8E03G", "4 nm  B2", "2649 TWN"]),
    "nand": ("512 GB", ["RF512-U40A", "UFS 4.0", "K4 2647"]),
    "pmic": ("RP2210", ["PMU 00-3", "2645 A1"]),
    "modem": ("RM75", ["5G NR SUB6", "2646 B0"]),
    "wifi": ("RW7", ["802.11be", "BT 6.0"]),
    "rfic": ("RX905", ["2644"]),
    "pa1": ("PA77", ["H4 41"]),
    "pa2": ("PA41", ["L2 41"]),
    "codec": ("A88", ["K1"]),
    "chg": ("CH6", ["M3"]),
    "nfc": ("N21", ["V2"]),
    "uwb": ("U2", ["2643"]),
    "amp": ("CS4", ["0B"]),
    "imu": ("G6", ["7X"]),
    "pmic2": ("RP18", ["C0"]),
    "lpddr_pwr": ("RV7", ["D1"]),
}


def chips():
    for i, (cid, (cx, cy, cw, ch, _, kind)) in enumerate(L.CHIPS.items()):
        big = cid in ("soc", "nand", "pmic", "modem", "wifi")
        w = 1024 if cid == "soc" else 640 if big else 256
        h = int(w * ch / cw)
        rng = np.random.default_rng(i)
        base = {"bga": (27, 28, 31), "qfn": (32, 32, 34), "csp": (34, 40, 52), "can": (176, 174, 168)}[kind]
        n = rng.normal(0, 1, (h, w))
        n = n * 1.6 + gaussian_filter(n, 1.5) * 5
        c = np.array(base, float) + n[..., None] * (1 if kind != "csp" else .25)
        im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        ink = {"bga": (158, 160, 162), "qfn": (150, 150, 150), "csp": (132, 146, 168), "can": (70, 70, 72)}[kind]
        head, rows = MARKS[cid]
        if cid == "soc":
            d.ellipse([84, 92, 148, 156], outline=ink, width=10)
            d.line([138, 146, 164, 172], fill=ink, width=11)
            tracked(d, (186, 124), "recivo", font("Inter-600", 78), ink, -.02, "lm")
            tracked(d, (84, 400), head, font("Inter-700", 190), ink, -.03, "lm")
            for j, r in enumerate(rows):
                d.text((86, 590 + j * 88), r, font=font("Mono-500", 62), fill=ink, anchor="lm")
            datamatrix(d, 760, 760, 176, 18, ink, 4)
            d.ellipse([52, h - 96, 92, h - 56], fill=tuple(int(v * .62) for v in ink))
        else:
            s = min(w, h)
            f1 = font("Inter-700", s * (.2 if big else .3))
            while d.textlength(head, font=f1) > w * .78:
                f1 = font("Inter-700", f1.size - 3)
            d.text((w * .1, h * .28), head, font=f1, fill=ink, anchor="lm")
            for j, r in enumerate(rows):
                f2 = font("Mono-500", s * (.088 if big else .19))
                d.text((w * .1, h * (.5 + j * (.12 if big else .2))), r, font=f2, fill=ink, anchor="lm")
            if big:
                datamatrix(d, w * .7, h * .7, s * .19, 14, ink, i)
            d.ellipse([w * .06, h * .9 - 3, w * .06 + s * .045, h * .9 - 3 + s * .045],
                      fill=tuple(int(v * .7) for v in ink))
        save(im, "chip_" + cid)


# ------------------------------------------------------------------ labels
def battery():
    w, h = 1120, 2048
    rng = np.random.default_rng(2)
    n = gaussian_filter(rng.normal(0, 1, (h, w)), 1)
    im = Image.fromarray(np.clip(np.array([23, 24, 26.]) + n[..., None] * 3.5, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    ink, dim = (214, 216, 218), (138, 141, 145)
    tracked(d, (92, 170), "recivo", font("Inter-600", 118), ink, -.03, "lm")
    d.text((92, 272), "Rechargeable Li-ion polymer battery", font=font("Inter-400", 36), fill=dim, anchor="lm")
    d.text((92, 520), "4 420", font=font("Inter-300", 240), fill=ink, anchor="lm")
    d.text((800, 566), "mAh", font=font("Inter-500", 70), fill=ink, anchor="lm")
    d.line([92, 690, w - 92, 690], fill=(80, 82, 86), width=3)
    for i, (a, b) in enumerate([("Nominal voltage", "3.87 V"), ("Charge limit", "4.48 V"), ("Rated energy", "17.1 Wh"),
                                ("Model", "RB-BT442"), ("Cell", "1ICP4/38/73")]):
        y = 756 + i * 68
        d.text((92, y), a, font=font("Inter-400", 38), fill=dim, anchor="lm")
        d.text((w - 92, y), b, font=font("Inter-500", 38), fill=ink, anchor="rm")
    d.line([92, 1092, w - 92, 1092], fill=(80, 82, 86), width=3)
    txt = ["Do not bend, puncture, crush or heat above 60 °C.",
           "Disconnect the battery before servicing any other",
           "module. Replace if the pouch is swollen or marked.",
           "Dispose of at an approved battery recycling point."]
    for i, t in enumerate(txt):
        d.text((92, 1150 + i * 47), t, font=font("Inter-400", 33), fill=dim, anchor="lm")
    # pictograms
    y = 1450
    x = 92
    d.polygon([(x + 60, y), (x + 120, y + 106), (x, y + 106)], outline=ink, width=8)
    d.text((x + 60, y + 72), "!", font=font("Inter-700", 64), fill=ink, anchor="mm")
    x = 268
    d.rounded_rectangle([x + 22, y + 24, x + 84, y + 92], 8, outline=ink, width=7)
    d.line([x + 12, y + 22, x + 94, y + 22], fill=ink, width=7)
    d.ellipse([x + 30, y + 88, x + 46, y + 104], fill=ink)
    d.line([x, y, x + 106, y + 106], fill=ink, width=7)
    d.line([x + 106, y, x, y + 106], fill=ink, width=7)
    x = 440
    for a in range(3):
        a0 = a * 120 - 80
        d.arc([x, y, x + 106, y + 106], a0, a0 + 84, fill=ink, width=10)
        t = math.radians(a0 + 90)
        cx, cy = x + 53 + 48 * math.cos(t), y + 53 + 48 * math.sin(t)
        d.regular_polygon((cx, cy, 17), 3, rotation=-(a0 + 90) + 180, fill=ink)
    d.text((x + 53, y + 54), "Li", font=font("Inter-700", 34), fill=ink, anchor="mm")
    datamatrix(d, w - 92 - 190, y - 30, 190, 22, ink, 9)
    r = random.Random(4)
    x = 92
    while x < w - 100:
        bw = r.choice([3, 3, 6, 9])
        d.rectangle([x, 1690, x + bw, 1800], fill=ink)
        x += bw + r.choice([3, 5, 8])
    d.text((92, 1842), "F8Y 2648 0417 RCV 55190 R1C", font=font("Mono-500", 37), fill=dim, anchor="lm")
    save(im, "battery")


def battery_bad():
    """The old battery: same label, burnt and stained from the corner that took the hit."""
    battery()
    im = np.asarray(Image.open(os.path.join(OUT, "battery.png"))).astype(float)
    h, w = im.shape[:2]
    rng = np.random.default_rng(12)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cloud = sum(gaussian_filter(rng.normal(0, 1, (h, w)), s) * s for s in (6, 18, 50, 110))
    cloud /= cloud.std()
    d = np.hypot((xx - w * .93) * 1.05, (yy - h * .07)) / w + cloud * .045
    char, foil, scorch, halo = [np.clip((r - d) / f, 0, 1)[..., None] for r, f in ((.27, .07), (.40, .02), (.47, .09), (.72, .34))]
    im = im * (1 - halo * .45) + np.array([104, 62, 28]) * halo * .45
    im = im * (1 - scorch * .85) + np.array([58, 30, 14]) * scorch * .85
    # the label has burnt away here, down to foil gone blue and bronze with heat
    heat = np.clip((.40 - d) / .13, 0, 1)[..., None]
    tint = np.array([176, 164, 146]) * (1 - heat) + np.array([128, 84, 46]) * heat
    tint = tint + np.array([-70, -20, 60]) * np.exp(-((heat - .62) / .13) ** 2) * .7
    im = im * (1 - foil) + (tint + cloud[..., None] * 12) * foil
    ash = np.clip(gaussian_filter(rng.normal(0, 1, (h, w)), 2.5) * 5 - .6, 0, 1)[..., None]
    im = im * (1 - char) + (np.array([9, 8, 8]) + ash * 62) * char
    dr = gaussian_filter(np.clip(1 - np.abs(xx - w * .80 - 26 * np.sin(yy / 150) - cloud * 7) / 20, 0, 1) * (yy > h * .1) * (yy < h * .56), 5)[..., None]
    im = im * (1 - dr * .6) + np.array([150, 112, 58]) * dr * .6  # dried electrolyte
    save(im, "battery_bad")


def bench():
    rng = np.random.default_rng(5)
    n = 1000  # 10 cm of mat with a 1 cm grid
    g = gaussian_filter(rng.normal(0, 1, (n, n)), .9, mode="wrap")
    c = np.array([98, 113, 128.]) + g[..., None] * 5
    k = np.arange(n) % 100
    line = (np.minimum(k, 100 - k) < 1.2).astype(float)
    grid = np.maximum(line[:, None], line[None, :])[..., None]
    major = (np.minimum(np.arange(n), n - np.arange(n)) < 2).astype(float)
    grid = np.maximum(grid * .28, np.maximum(major[:, None], major[None, :])[..., None] * .5)
    save(c * (1 - grid) + np.array([168, 181, 194]) * grid, "mat")
    n = 2048
    yy = np.linspace(0, 1, n, endpoint=False)[:, None]

    def nz(sy, sx):
        a = gaussian_filter(rng.normal(0, 1, (n, n)), (sy, sx), mode="wrap")
        return a / a.std()
    rings = .5 + .5 * np.sin(2 * math.pi * (yy * 9 + nz(70, 420) * .42))
    fibre, pore = nz(1.2, 60), np.clip(nz(1.1, 26) - 1.5, 0, 1)
    t = np.clip(.30 + rings ** 1.5 * .34 + fibre * .10 + nz(90, 300) * .07, 0, 1)
    plank = (np.floor(yy * 5) % 5 * np.array(1)).astype(int)
    tone = np.array([1.0, .9, 1.06, .95, 1.03])[plank]
    c = (np.array([203, 163, 118]) * (1 - t[..., None]) + np.array([126, 86, 54]) * t[..., None]) * tone[..., None] * (1 - pore[..., None] * .3)
    seam = np.abs((yy * 5) % 1 - 0) < .004
    c = c * np.where(seam, .45, 1)[..., None]
    save(c, "oak")
    save(normal_from_height(fibre * .4 - pore * 2 - seam * 4, .25, True), "oak_nrm")


def _label(name, w, h, rows, bg, ink, code=True, noise=2):
    rng = np.random.default_rng(1)
    im = Image.fromarray(np.clip(np.array(bg, float) + rng.normal(0, noise, (h, w, 1)), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for x, y, t, f, s in rows:
        d.text((x * w, y * h), t, font=font(f, s * h), fill=ink, anchor="lm")
    if code:
        s = h * .5
        datamatrix(d, w - s - h * .2, h * .22, s, 16, ink, len(name))
    save(im, name)


def labels():
    _label("lbl_display", 900, 420, [(.07, .26, "recivo", "Inter-600", .2), (.07, .52, "OLED 6.3  LTPO", "Inter-500", .12),
                                     (.07, .72, "RB-DS063 A1 2648", "Mono-500", .1)], (236, 236, 232), (28, 29, 31))
    _label("lbl_haptic", 900, 480, [(.07, .34, "RB-HX2", "Inter-600", .2), (.07, .64, "LRA 2648-11", "Mono-500", .1)],
           (170, 170, 168), (62, 63, 66), noise=3)
    _label("lbl_earpiece", 900, 378, [(.06, .34, "RB-EP1", "Inter-600", .22), (.06, .68, "RCV 2648-04", "Mono-500", .13)],
           (170, 170, 168), (62, 63, 66), noise=3)
    _label("lbl_speaker", 900, 500, [(.07, .30, "RB-LS01", "Inter-600", .17), (.07, .56, "8R 1.2W", "Inter-500", .11),
                                     (.07, .76, "2647-19", "Mono-500", .11)], (30, 31, 33), (128, 130, 133))
    _label("lbl_shield", 640, 400, [(.07, .32, "RB-01", "Inter-600", .2), (.07, .66, "C 2649", "Mono-500", .15)],
           (238, 238, 234), (26, 27, 29))
    _label("lbl_cam", 720, 220, [(.06, .5, "RB-CM 2649", "Mono-500", .42)], (198, 152, 70), (70, 44, 12), False)
    w, h = 900, 644
    im = Image.new("RGB", (w, h), (243, 243, 240))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 150], fill=(20, 68, 120))
    tracked(d, (56, 76), "recivo", font("Inter-600", 92), (255, 255, 255), -.02, "lm")
    d.text((w - 56, 76), "nano-SIM", font=font("Inter-500", 46), fill=(200, 220, 240), anchor="rm")
    d.text((56, 560), "89234 0000 4471 2093", font=font("Mono-500", 42), fill=(60, 62, 66), anchor="lm")
    save(im, "sim")


# ------------------------------------------------------------------ tiles
def tiles():
    rng = np.random.default_rng(7)
    n = 512

    def blur(a, s):
        return gaussian_filter(a, s, mode="wrap")
    g = rng.normal(0, 1, (n, n))
    fine = blur(g, 1.1)
    fine /= fine.std()
    save(normal_from_height(fine, .07, True), "grain_nrm")
    coarse = blur(g, 2.2)
    coarse /= coarse.std()
    save(normal_from_height(coarse, .16, True), "cast_nrm")
    br = blur(rng.normal(0, 1, (n, n)), (.6, 46))
    br /= br.std()
    save(normal_from_height(br, .05, True), "brushed_nrm")
    rough = np.clip(128 + br * 22, 0, 255)
    save(np.stack([np.full_like(rough, 255), rough, np.full_like(rough, 255)], 2), "brushed_orm")
    # woven acoustic mesh
    m = 256
    yy, xx = np.mgrid[0:m, 0:m] / m * 2 * math.pi * 8
    a, b = np.abs(np.sin(xx / 2)), np.abs(np.sin(yy / 2))
    over = np.sign(np.sin(xx / 2) * np.sin(yy / 2))
    hgt = np.maximum(a * (1 + .3 * over), b * (1 - .3 * over))
    hole = np.clip((hgt - .62) * 4, 0, 1)
    save(np.repeat((20 + hole * 96)[..., None], 3, 2), "mesh_col")
    save(normal_from_height(hgt, 2.2, True), "mesh_nrm")
    # hex dimples for the vapour chamber
    m = 256
    yy, xx = np.mgrid[0:m, 0:m] / m
    d = np.full((m, m), 9.)
    for cx, cy in [(0, 0), (1, 0), (0, 1), (1, 1), (.5, .5)]:
        d = np.minimum(d, np.hypot(xx - cx, yy - cy))
    save(normal_from_height(-np.clip(1 - (d / .2) ** 2, 0, 1) ** 1.2, 5, True), "dimple_nrm")
    # flex circuits: traces run along U
    h = 256
    v = np.arange(h)
    tr = np.zeros(h)
    r = random.Random(3)
    y = 16
    while y < h - 18:
        t = r.choice([4, 4, 5, 10, 18])
        tr[y:y + t] = 1
        y += t + r.choice([4, 5, 6])
    tr = np.tile(gaussian_filter(tr, .8)[:, None], (1, 64))
    for nm, lo, hi in (("flex_black", (20, 20, 22), (37, 36, 35)), ("flex_amber", (118, 58, 16), (196, 116, 42))):
        save(np.array(lo, float) + tr[..., None] * (np.array(hi, float) - np.array(lo)), nm + "_col")
    save(normal_from_height(tr, 1.1, True), "flex_nrm")
    del v


JOBS = dict(pcb=pcb, screen=screen, pcb_bottom=pcb_bottom, battery_bad=battery_bad, bench=bench, chips=chips, labels=labels, tiles=tiles)


def _run(n):
    JOBS[n]()
    return n


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or list(JOBS)
    with Pool(min(6, len(names))) as p:
        for n in p.imap_unordered(_run, names):
            print("painted", n, flush=True)
