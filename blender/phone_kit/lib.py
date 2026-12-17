"""Geometry kit: everything is generated with *analytic* normals.

Bevels, lathes and sweeps carry the exact surface normal at each vertex, and
booleans look their normals back up from the source surfaces, so no shading
artefacts appear on big flat caps or around cut-outs.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector, geometry
from mathutils.bvhtree import BVHTree

PI = math.pi


# ------------------------------------------------------------------ outlines
class Outline:
    """Closed CCW 2D loop with outward unit normals."""

    def __init__(self, P, N):
        self.P, self.N = np.asarray(P, float), np.asarray(N, float)

    def inset(self, d):
        return Outline(self.P - self.N * d, self.N)

    def move(self, x, y):
        return Outline(self.P + np.array([x, y]), self.N)

    def rot(self, deg):
        a = math.radians(deg)
        R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        return Outline(self.P @ R, self.N @ R)

    def insert_x(self, xs):
        return self._insert(xs, 0)

    def insert_y(self, ys):
        return self._insert(ys, 1)

    def _insert(self, vals, axis):
        """Add samples on straight runs where the given coordinate is crossed."""
        P, N = list(self.P), list(self.N)
        out_p, out_n = [], []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            out_p.append(a)
            out_n.append(N[i])
            if np.dot(N[i], N[(i + 1) % len(P)]) < .99999:
                continue
            ts = [(v - a[axis]) / (b[axis] - a[axis]) for v in vals
                  if abs(b[axis] - a[axis]) > 1e-6]
            for t in sorted(t for t in ts if 1e-4 < t < 1 - 1e-4):
                out_p.append(a + (b - a) * t)
                out_n.append(N[i])
        return Outline(out_p, out_n)


def squircle(w, h, r, seg=28):
    """Rounded rectangle with curvature-continuous (superellipse) corners."""
    a = min(r * 1.3, w / 2 - .001, h / 2 - .001)
    n = -math.log(2) / math.log(1 - .2929 * r / a)
    P, N = [], []
    for q in range(4):
        sx, sy = [(1, 1), (-1, 1), (-1, -1), (1, -1)][q]
        for i in range(seg + 1):
            phi = (PI / 2) * i / seg
            if q % 2:
                phi = PI / 2 - phi
            c, s = math.cos(phi), math.sin(phi)
            if c < 1e-9:
                x, y = 0., 1.
            elif s < 1e-9:
                x, y = 1., 0.
            else:
                k = (s / c) ** (1 / (n - 1))
                x = (1 + k ** n) ** (-1 / n)
                y = k * x
            P.append((sx * (w / 2 - a + a * x), sy * (h / 2 - a + a * y)))
            N.append((sx * c, sy * s))
    return Outline(P, N)


def poly(points, radii=.05, seg=6):
    """Polygon with filleted corners (convex and concave)."""
    pts = [np.array(p, float) for p in points]
    if not hasattr(radii, "__len__"):
        radii = [radii] * len(pts)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts, radii = pts[::-1], list(radii)[::-1]
    P, N, n = [], [], len(pts)
    for i in range(n):
        p, a, b = pts[i], pts[i - 1], pts[(i + 1) % n]
        d1, d2 = p - a, b - p
        l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2)
        d1, d2 = d1 / l1, d2 / l2
        cr = d1[0] * d2[1] - d1[1] * d2[0]
        ang = math.atan2(cr, float(np.dot(d1, d2)))
        if abs(ang) < 1e-4:
            P.append(p)
            N.append(np.array([d1[1], -d1[0]]))
            continue
        r = min(radii[i], .499 * min(l1, l2) / math.tan(abs(ang) / 2))
        t = r * math.tan(abs(ang) / 2)
        s = 1 if ang > 0 else -1
        c = p - d1 * t + np.array([-d1[1], d1[0]]) * r * s
        n0 = np.array([d1[1], -d1[0]])
        k = max(1, int(math.ceil(seg * abs(ang) / (PI / 2))))
        for j in range(k + 1):
            th = ang * j / k
            nn = np.array([n0[0] * math.cos(th) - n0[1] * math.sin(th),
                           n0[0] * math.sin(th) + n0[1] * math.cos(th)])
            P.append(c + nn * r * s)
            N.append(nn)
    return Outline(P, N)


def rrect(w, h, r=.1, seg=5, x=0, y=0):
    return poly([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2),
                 (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)], r, seg)


def circle(r, seg=32, x=0, y=0):
    a = np.arange(seg) * 2 * PI / seg
    n = np.stack([np.cos(a), np.sin(a)], 1)
    return Outline(n * r + np.array([x, y]), n)


def stadium(w, h, seg=10, x=0, y=0):
    return rrect(w, h, min(w, h) / 2 * .998, seg, x, y)


def star(n, r0, r1, rad=.06, seg=3):
    pts = []
    for i in range(n * 2):
        a, r = PI * i / n, r0 if i % 2 == 0 else r1
        pts.append((r * math.cos(a), r * math.sin(a)))
    return poly(pts, rad, seg)


def cross(l, t, rad=.05):
    a, b = l / 2, t / 2
    return poly([(a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b),
                 (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b)], rad, 3)


# ------------------------------------------------------------------ mesh bag
class Geo:
    """GPU-style mesh: one normal + uv per vertex, seams duplicate vertices."""

    def __init__(self):
        self.V, self.N, self.T, self.F, self.M, self.n = [], [], [], [], [], 0

    def add(self, V, N, T, F, mat):
        V, N, T = np.asarray(V, float), np.asarray(N, float), np.asarray(T, float)
        F = np.asarray(F, int)
        if len(F) == 0:
            return self
        fv = V[F]
        fn = np.cross(fv[:, 1] - fv[:, 0], fv[:, 2] - fv[:, 0])
        if F.shape[1] == 4:
            fn = fn + np.cross(fv[:, 2] - fv[:, 0], fv[:, 3] - fv[:, 0])
        ok = np.linalg.norm(fn, axis=1) > 1e-10
        flip = (fn * N[F].sum(1)).sum(1) < 0
        F = np.where(flip[:, None], F[:, ::-1], F)[ok]
        self.V.append(V)
        self.N.append(N)
        self.T.append(T)
        self.F += [tuple(int(i) + self.n for i in f) for f in F]
        self.M += [mat] * len(F) if isinstance(mat, str) else \
            [m for m, k in zip(mat, ok) if k]
        self.n += len(V)
        return self

    def arrays(self):
        return np.concatenate(self.V), np.concatenate(self.N), np.concatenate(self.T)

    def merge(self, o, M=None):
        if not o.n:
            return self
        V, N, T = o.arrays()
        F = list(o.F)
        if M is not None:
            R = np.array(M.to_3x3())
            V = V @ R.T + np.array(M.translation)
            det = np.linalg.det(R)
            N = N @ np.linalg.inv(R)
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
            if det < 0:
                F = [f[::-1] for f in F]
        self.V.append(V)
        self.N.append(N)
        self.T.append(T)
        self.F += [tuple(i + self.n for i in f) for f in F]
        self.M += o.M
        self.n += len(V)
        return self

    def moved(self, x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
        M = Matrix.Translation((x, y, z)) @ \
            Matrix.Rotation(math.radians(rz), 4, 'Z') @ \
            Matrix.Rotation(math.radians(ry), 4, 'Y') @ \
            Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Scale(s, 4)
        return Geo().merge(self, M)

    def remat(self, a, b):
        self.M = [b if m == a else m for m in self.M]
        return self


def uvmap(P, uv):
    """uv: ('tile', mm per repeat) or ('rect', x0, y0, x1, y1)."""
    P = np.asarray(P, float)
    if uv is None:
        uv = ("tile", 10.)
    if uv[0] == "tile":
        return P / uv[1]
    _, x0, y0, x1, y1 = uv
    return np.stack([(P[:, 0] - x0) / (x1 - x0), (P[:, 1] - y0) / (y1 - y0)], 1)


# ------------------------------------------------------------------ builders
def loft(g, P, N, mat, close_u=True, close_v=False, T=None, row_mat=None, col_mat=None):
    """Quad grid from rows of points. P, N: (rows, cols, 3)."""
    P, N = np.asarray(P, float), np.asarray(N, float)
    m, n = P.shape[:2]
    if T is None:
        Q = np.concatenate([P, P[:, :1]], 1) if close_u else P
        du = np.linalg.norm(np.diff(Q, axis=1), axis=2).max(0)
        u = np.concatenate([[0], np.cumsum(du)])
        R = np.concatenate([P, P[:1]], 0) if close_v else P
        dv = np.linalg.norm(np.diff(R, axis=0), axis=2).max(1)
        v = np.concatenate([[0], np.cumsum(dv)])
        uu, vv = np.meshgrid(u, v)
        T = np.stack([uu, vv], 2) / 10.
    if close_u:
        P, N = np.concatenate([P, P[:, :1]], 1), np.concatenate([N, N[:, :1]], 1)
        n += 1
    if close_v:
        P, N = np.concatenate([P, P[:1]], 0), np.concatenate([N, N[:1]], 0)
        m += 1
    T = np.asarray(T)[:m, :n]
    idx = np.arange(m * n).reshape(m, n)
    F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], 2).reshape(-1, 4)
    if row_mat or col_mat:
        mats = [(row_mat(i) if row_mat else None) or (col_mat(j) if col_mat else None) or mat
                for i in range(m - 1) for j in range(n - 1)]
    else:
        mats = mat
    return g.add(P.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 2), F, mats)


def cap(g, outer, holes, z, up, mat, uv=None):
    loops = [outer] + list(holes)
    pts = np.concatenate(loops)
    tris = geometry.tessellate_polygon(
        [[Vector((p[0], p[1], 0)) for p in L] for L in loops])
    n = np.tile([0, 0, 1. if up else -1.], (len(pts), 1))
    V = np.column_stack([pts, np.full(len(pts), z)])
    return g.add(V, n, uvmap(pts, uv), np.array(tris), mat)


def prism(g, o, z0, z1, mat, bt=.1, bb=None, holes=(), hb=None, seg=3, top=None,
          bot=None, uv=None, side=None, caps=(True, True), uvb=None):
    """Extruded outline with rounded edges and optional holes."""
    bb = bt if bb is None else bb
    hb = min(bt, .08) if hb is None else hb
    side = side or mat

    def wall(ol, sgn, b0, b1):
        rows = []
        if b0 > 0:
            rows += [(b0 * (1 - math.cos(a)), z0 + b0 - b0 * math.sin(a), math.cos(a), -math.sin(a))
                     for a in np.linspace(PI / 2, 0, seg + 1)]
        else:
            rows.append((0, z0, 1, 0))
        if b1 > 0:
            rows += [(b1 * (1 - math.cos(a)), z1 - b1 + b1 * math.sin(a), math.cos(a), math.sin(a))
                     for a in np.linspace(0, PI / 2, seg + 1)]
        else:
            rows.append((0, z1, 1, 0))
        k = len(ol.P)
        P = np.array([np.column_stack([ol.P - sgn * ol.N * i, np.full(k, z)]) for i, z, _, _ in rows])
        N = np.array([np.column_stack([sgn * ol.N * c, np.full(k, s)]) for _, _, c, s in rows])
        loft(g, P, N, side)
        return P[0][:, :2], P[-1][:, :2]

    lo, hi = wall(o, 1, bb, bt)
    hs = [wall(h, -1, hb, hb) for h in holes]
    if caps[0]:  # caps = (top, bottom)
        cap(g, hi, [h[1] for h in hs], z1, True, top or mat, uv)
    if caps[1]:
        cap(g, lo, [h[0] for h in hs], z0, False, bot or mat, uvb or uv)
    return g


def box(g, x, y, z0, w, h, t, mat, b=.05, r=None, seg=2, top=None, uv=None, cs=3, bot=None):
    return prism(g, rrect(w, h, r if r is not None else b * 1.6, cs, x, y), z0, z0 + t, mat,
                 b, seg=seg, top=top, uv=uv, bot=bot)


def lathe(g, prof, mat, seg=48, sharp=32, x=0, y=0, closed=False):
    """Revolve [(r, z)] about Z. Corners above `sharp` degrees stay crisp.
    The surface faces to the right of the direction of travel."""
    pr = [np.array(p, float) for p in prof]
    if closed:
        pr.append(pr[0])
    segs = [(a, b) for a, b in zip(pr, pr[1:]) if np.linalg.norm(b - a) > 1e-7]
    ns = []
    for a, b in segs:
        d = (b - a) / np.linalg.norm(b - a)
        ns.append(np.array([d[1], -d[0]]))
    chains, cur = [], [0]
    for i in range(1, len(segs)):
        if np.dot(ns[i - 1], ns[i]) < math.cos(math.radians(sharp)):
            chains.append(cur)
            cur = []
        cur.append(i)
    chains.append(cur)
    an = np.arange(seg) * 2 * PI / seg
    ca, sa = np.cos(an), np.sin(an)
    for ch in chains:
        pts = [segs[ch[0]][0]] + [segs[i][1] for i in ch]
        nn = [ns[ch[0]]]
        for i, j in zip(ch, ch[1:]):
            v = ns[i] + ns[j]
            nn.append(v / np.linalg.norm(v))
        nn.append(ns[ch[-1]])
        P = np.array([np.stack([p[0] * ca + x, p[0] * sa + y, np.full(seg, p[1])], 1) for p in pts])
        N = np.array([np.stack([q[0] * ca, q[0] * sa, np.full(seg, q[1])], 1) for q in nn])
        loft(g, P, N, mat)
    return g


def dome(g, r, z, sag, mat, seg=48, rings=8, x=0, y=0):
    """Spherical cap: apex at z+sag (sag may be negative), rim at z."""
    R = (r * r + sag * sag) / (2 * abs(sag))
    s = 1 if sag > 0 else -1
    m = math.asin(min(1, r / R))
    prof = [(R * math.sin(m * (1 - i / rings)), z + sag - s * (R - R * math.cos(m * (1 - i / rings))))
            for i in range(rings + 1)]
    an = np.arange(seg) * 2 * PI / seg
    ca, sa = np.cos(an), np.sin(an)
    P, N = [], []
    for i, (rr, zz) in enumerate(prof):
        t = m * (1 - i / rings)
        P.append(np.stack([rr * ca + x, rr * sa + y, np.full(seg, zz)], 1))
        N.append(np.stack([s * math.sin(t) * ca, s * math.sin(t) * sa, np.full(seg, math.cos(t))], 1))
    return loft(g, P, N, mat)


def disc(g, r, z, up, mat, seg=48, x=0, y=0, uv=None):
    return cap(g, circle(r, seg, x, y).P, [], z, up, mat, uv)


def fillet_path(pts, r=1., seg=6):
    """Round the corners of a 3D polyline."""
    pts = [np.array(p, float) for p in pts]
    out = [pts[0]]
    for a, p, b in zip(pts, pts[1:], pts[2:]):
        la, lb = np.linalg.norm(a - p), np.linalg.norm(b - p)
        t = min(r, la * .49, lb * .49)
        s, e = p + (a - p) / la * t, p + (b - p) / lb * t
        out += [(1 - u) ** 2 * s + 2 * u * (1 - u) * p + u * u * e for u in np.linspace(0, 1, seg + 1)]
    out.append(pts[-1])
    return np.array(out)


def ribbon(g, path, wdir, width, t, mat, uvw=None):
    """Flat flex cable along `path`, `wdir` = constant width direction."""
    path = np.asarray(path, float)
    w = np.array(wdir, float)
    w /= np.linalg.norm(w)
    k = len(path)
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.cross(T, w)
    N /= np.linalg.norm(N, axis=1)[:, None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    hw = np.full(k, width / 2) if np.isscalar(width) else np.asarray(width) / 2
    A, B = path + w * hw[:, None], path - w * hw[:, None]
    uvw = uvw or width if np.isscalar(width) else uvw or 4
    for s in (1, -1):
        off = N * t / 2 * s
        P = np.stack([A + off, B + off], 1)
        NN = np.stack([N * s, N * s], 1)
        uv = np.stack([np.stack([L / 4, hw / uvw + .5], 1), np.stack([L / 4, -hw / uvw + .5], 1)], 1)
        loft(g, P, NN, mat, close_u=False, T=uv)
    for e, s in ((A, 1), (B, -1)):
        P = np.stack([e + N * t / 2, e - N * t / 2], 1)
        loft(g, P, np.broadcast_to(w * s, P.shape), mat, close_u=False, T=np.zeros((k, 2, 2)))
    for i, s in ((0, -1), (-1, 1)):
        P = np.array([[A[i] + N[i] * t / 2, B[i] + N[i] * t / 2], [A[i] - N[i] * t / 2, B[i] - N[i] * t / 2]])
        loft(g, P, np.broadcast_to(T[i] * s, P.shape), mat, close_u=False, T=np.zeros((2, 2, 2)))
    return g


def tube(g, path, r, mat, seg=10, ends=True):
    path = np.asarray(path, float)
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    up = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0])
    P, N = [], []
    for p, t in zip(path, T):
        a = np.cross(t, up)
        a /= np.linalg.norm(a)
        b = np.cross(a, t)
        up = b
        an = np.arange(seg) * 2 * PI / seg
        n = np.outer(np.cos(an), a) + np.outer(np.sin(an), b)
        P.append(p + n * r)
        N.append(n)
    loft(g, P, N, mat)
    if ends:
        for i, s in ((0, -1), (-1, 1)):
            V = np.concatenate([P[i], [path[i]]])
            F = [(j, (j + 1) % seg, seg) for j in range(seg)]
            g.add(V, np.tile(T[i] * s, (seg + 1, 1)), np.zeros((seg + 1, 2)), F, mat)
    return g


def revolve_profile(g, path, prof, mat, col_mat=None, row_mat=None):
    """Sweep a closed (outward, z) profile outline round a closed path outline."""
    P, N = [], []
    for (px, pz), (nx, nz) in zip(prof.P, prof.N):
        P.append(np.column_stack([path.P + path.N * px, np.full(len(path.P), pz)]))
        N.append(np.column_stack([path.N * nx, np.full(len(path.P), nz)]))
    return loft(g, P, N, mat, close_v=True, col_mat=col_mat, row_mat=row_mat)


# ------------------------------------------------------------------ booleans
def _raw(geo, name):
    V, _, _ = geo.arrays()
    me = bpy.data.meshes.new(name)
    key, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    F = []
    for f in geo.F:
        q = []
        for i in f:
            j = int(inv[i])
            if j not in q:
                q.append(j)
        if len(q) > 2:
            F.append(q)
    me.from_pydata(key.tolist(), [], F)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cut(target, cutters, flip_mat=None):
    """Boolean difference that recovers exact normals, uvs and materials from
    the source surfaces."""
    obs = [_raw(target, "t")]
    col = bpy.data.collections.new("cut")
    for i, c in enumerate(cutters):
        o = _raw(c, "c%d" % i)
        obs.append(o)
        col.objects.link(o)
    m = obs[0].modifiers.new("b", "BOOLEAN")
    m.operation, m.operand_type, m.collection, m.solver = "DIFFERENCE", "COLLECTION", col, "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    res = bpy.data.meshes.new_from_object(obs[0].evaluated_get(dg))
    srcs = []
    for gi, (geo, sg) in enumerate([(target, 1)] + [(c, -1) for c in cutters]):
        V, N, T = geo.arrays()
        tris, mats = [], []
        for f, mt in zip(geo.F, geo.M):
            tris.append(f[:3])
            mats.append(mt)
            if len(f) == 4:
                tris.append((f[0], f[2], f[3]))
                mats.append(mt)
        fn = np.cross(V[[t[1] for t in tris]] - V[[t[0] for t in tris]],
                      V[[t[2] for t in tris]] - V[[t[0] for t in tris]])
        fn = fn / np.maximum(np.linalg.norm(fn, axis=1), 1e-14)[:, None] * sg
        srcs.append((BVHTree.FromPolygons(V.tolist(), tris), tris, mats, V, N * sg, T, fn))
    res.calc_loop_triangles()
    out = Geo()
    OV, ON, OT, OF, OM, memo = [], [], [], [], [], {}
    for tri in res.loop_triangles:
        co = [res.vertices[v].co for v in tri.vertices]
        n = np.array(tri.normal)
        if tri.area < 1e-9:
            continue
        c = (co[0] + co[1] + co[2]) / 3
        best = None
        for si, s in enumerate(srcs):
            for loc, _, fi, d in s[0].find_nearest_range(c, 2e-3):
                a = float(np.dot(s[6][fi], n))
                if best is None or a > best[0]:
                    best = (a, si, fi)
        if best is None or best[0] < .6:
            mt, ns, ts = target.M[0], [n] * 3, [(0, 0)] * 3
        else:
            _, si, fi = best
            bvh, tris, mats, V, N, T, fn = srcs[si]
            mt, ns, ts = mats[fi], [], []
            for p in co:
                cand = [(float(np.dot(fn[k], n)), k) for _, _, k, d in bvh.find_nearest_range(p, 2e-3)]
                cand = [q for q in cand if q[0] > .8 and mats[q[1]] == mt] or [(1, fi)]
                k = max(cand)[1]
                a, b, e = (Vector(V[i]) for i in tris[k])
                nrm = (b - a).cross(e - a)
                ar = nrm.length_squared or 1
                w0 = (b - p).cross(e - p).dot(nrm) / ar
                w1 = (e - p).cross(a - p).dot(nrm) / ar
                w = np.clip([w0, w1, 1 - w0 - w1], 0, 1)
                w /= w.sum()
                ids = list(tris[k])
                q = w @ N[ids]
                ns.append(q / (np.linalg.norm(q) or 1))
                ts.append(tuple(w @ T[ids]))
        f = []
        for p, q, t in zip(co, ns, ts):
            key = tuple(np.round((*p, *q, *t), 4))
            if key not in memo:
                memo[key] = len(OV)
                OV.append(tuple(p))
                ON.append(tuple(q))
                OT.append(t)
            f.append(memo[key])
        OF.append(f)
        OM.append(mt)
    out.add(OV, ON, OT, OF, OM)
    for o in obs:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.collections.remove(col)
    bpy.data.meshes.remove(res)
    return out


def flared(o, z0, z1, f=.2, seg=4, mat="x", deg=68):
    """Cutter: outline prism whose mouth at z1 is flared, so the hole it leaves
    has a softly rounded rim."""
    g = Geo()
    rows = [(0, z0, 1, 0), (0, z1 - f, 1, 0)]
    for a in np.linspace(0, math.radians(deg), seg + 1)[1:]:
        rows.append((f * (1 - math.cos(a)), z1 - f + f * math.sin(a), math.cos(a), -math.sin(a)))
    off = rows[-1][0] + (z1 - rows[-1][1]) * 2.4
    rows.append((off, z1 + .0, math.cos(math.radians(deg)), -math.sin(math.radians(deg))))
    rows.append((off + .5, z1 + .2, math.cos(math.radians(deg)), -math.sin(math.radians(deg))))
    k = len(o.P)
    P = [np.column_stack([o.P + o.N * i, np.full(k, z)]) for i, z, _, _ in rows]
    N = [np.column_stack([o.N * c, np.full(k, s)]) for _, _, c, s in rows]
    loft(g, P, N, mat)
    cap(g, P[0][:, :2], [], z0, False, mat)
    cap(g, P[-1][:, :2], [], z1 + .2, True, mat)
    return g


# ------------------------------------------------------------------ to scene
def to_object(geo, name, origin, get_mat, place, at):
    """One named object. `place` turns and scales mm into Blender's axes, `at` is where it goes."""
    V, N, T = geo.arrays()
    key = np.round(np.concatenate([V, N, T], 1), 4)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    V, N, T = V[first] - np.array(origin), N[first], T[first]
    mats = sorted(set(geo.M))
    F, MI, seen = [], [], set()
    for f, m in zip(geo.F, geo.M):
        q = [int(inv[i]) for i in f]
        k = frozenset(q)
        if len(k) == len(q) and k not in seen:
            seen.add(k)
            F.append(q)
            MI.append(mats.index(m))
    V, N = place(V), place(N)
    # Meshes need names no piece has: a loader names the halves of a two-material mesh "name_1", "name_2".
    me = bpy.data.meshes.new(f"mesh-{name}")
    me.from_pydata(V.tolist(), [], F)
    for m in mats:
        me.materials.append(get_mat(m))
    me.polygons.foreach_set("material_index", MI)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    uv = me.uv_layers.new(name="UVMap")
    li = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", li)
    uv.data.foreach_set("uv", T[li].astype(np.float32).ravel())
    N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    me.update()
    me.normals_split_custom_set_from_vertices(N.tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    return ob
