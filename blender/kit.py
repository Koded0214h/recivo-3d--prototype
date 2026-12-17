"""Shared tools for building job models in Blender: textures, materials, shapes, export.

Shapes are written in centimetres, Z up, with the front of the job facing -Y.
Every piece becomes its own named object so the app can click, move and label it.
"""
import json
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SCALE = 0.025  # 1 cm in app units. A bigger job can set kit.SCALE to something smaller.
TAU = math.tau
random.seed(7)
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- textures

def noise(n=1024, fu=1.0, fv=1.0, beta=1.6):
    """Seamless noise, 0..1. Raising fu/fv stretches it less along that axis."""
    ky = np.fft.fftfreq(n)[:, None] * n / fv
    kx = np.fft.fftfreq(n)[None, :] * n / fu
    k = np.sqrt(kx * kx + ky * ky)
    k[0, 0] = 1
    spectrum = np.fft.fft2(rng.standard_normal((n, n))) / k**beta
    spectrum[0, 0] = 0
    out = np.real(np.fft.ifft2(spectrum))
    lo, hi = np.percentile(out, [0.5, 99.5])
    return np.clip((out - lo) / (hi - lo), 0, 1)


def mix(a, b, t):
    return np.asarray(a) * (1 - t[..., None]) + np.asarray(b) * t[..., None]


def normal_from(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    nrm = np.stack([-dx, -dy, np.ones_like(height)], -1)
    return nrm / np.linalg.norm(nrm, axis=-1, keepdims=True) * 0.5 + 0.5


def image(name, rgb, data=False):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    if data:
        img.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = rgb
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


# --------------------------------------------------------------- materials

MATERIALS = {}
TILE_CM = {}  # how many cm one texture repeat covers


def srgb(hex_color):
    c = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def material(name, color="#ffffff", metal=0.0, rough=0.5, color_map=None, rough_map=None, height=None,
             bump=4.0, tile=20.0, alpha=1.0):
    """color_map is an sRGB array, rough_map a 0..1 array, height a 0..1 array turned into a normal map."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb(color), 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough

    def tex(img):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        return node

    if color_map is not None:
        nt.links.new(tex(image(name + "_color", color_map)).outputs[0], bsdf.inputs["Base Color"])
    if rough_map is not None:
        orm = np.stack([np.ones_like(rough_map), rough_map, np.full_like(rough_map, metal)], -1)
        split = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex(image(name + "_orm", orm, True)).outputs[0], split.inputs[0])
        nt.links.new(split.outputs[1], bsdf.inputs["Roughness"])
        nt.links.new(split.outputs[2], bsdf.inputs["Metallic"])
    if height is not None:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(image(name + "_normal", normal_from(height, bump), True)).outputs[0], nmap.inputs["Color"])
        nt.links.new(nmap.outputs[0], bsdf.inputs["Normal"])
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
    MATERIALS[name] = m
    TILE_CM[name] = tile
    return m


# ------------------------------------------------------------------ shapes

class Geo:
    """Vertices, faces, UVs (in cm) and a material name per face."""

    def __init__(self):
        self.v, self.f, self.uv, self.m = [], [], [], []

    def __add__(self, other):
        out = Geo()
        for g in (self, other):
            base = len(out.v)
            out.v += g.v
            out.f += [tuple(i + base for i in face) for face in g.f]
            out.uv += g.uv
            out.m += g.m
        return out

    def tf(self, matrix):
        out = Geo()
        out.v = [matrix @ p for p in self.v]
        out.f, out.uv, out.m = list(self.f), list(self.uv), list(self.m)
        return out

    def at(self, x=0, y=0, z=0):
        return self.tf(Matrix.Translation((x, y, z)))

    def rot(self, axis, degrees):
        return self.tf(Matrix.Rotation(math.radians(degrees), 4, axis))

    def to_front(self):
        """Turns something built along +Z so it points at the viewer (-Y)."""
        return self.rot("X", 90)


def grid(rows, mat, uvs, closed_rows=False):
    """Skins a list of rings. Each ring is a list of points going once around."""
    g = Geo()
    n = len(rows[0])
    g.v = [Vector(p) for row in rows for p in row]
    last = len(rows) if closed_rows else len(rows) - 1
    for i in range(last):
        j = (i + 1) % len(rows)
        for k in range(n):
            l = (k + 1) % n
            g.f.append((i * n + k, i * n + l, j * n + l, j * n + k))
            (u0, r0), (u1, r1) = uvs[i], uvs[i + 1]
            around = (r0 + r1) / 2 * TAU
            a, b = k / n * around, (k + 1) / n * around
            g.uv.append([(u0, a), (u0, b), (u1, b), (u1, a)])
            g.m.append(mat)
    return g


def lathe(profile, mat, seg=64, closed=False, shape=None):
    """Spins (radius, z) points around Z. `shape(angle, r, z)` can bend the radius."""
    rows, uvs, length = [], [], 0.0
    prof = list(profile) + ([profile[0]] if closed else [])
    for i, (r, z) in enumerate(prof):
        if i:
            length += math.hypot(r - prof[i - 1][0], z - prof[i - 1][1])
        uvs.append((length, max(p[0] for p in prof)))
        if i < len(profile):
            ring = []
            for k in range(seg):
                a = TAU * k / seg
                rr = shape(a, r, z) if shape else r
                ring.append((rr * math.cos(a), rr * math.sin(a), z))
            rows.append(ring)
    return grid(rows, mat, uvs, closed)


def disc(r, z, mat, seg=64):
    return lathe([(0, z), (r, z)], mat, seg)


def thread(r, z0, z1, mat, pitch=0.25, depth=0.12, seg=48):
    """Outside screw thread. Fades out at both ends like a cut thread."""
    n = max(8, int((z1 - z0) / pitch * 8))
    prof = [(r, z0 + (z1 - z0) * i / n) for i in range(n + 1)]

    def cut(a, _r, z):
        phase = (z / pitch - a / TAU) % 1.0
        fade = min(1.0, (z - z0) / pitch, (z1 - z) / pitch)
        return r - depth * abs(phase * 2 - 1) * max(0, fade)

    return lathe(prof, mat, seg, shape=cut)


def hex_nut(flat, bore, z0, z1, mat, chamfer=0.14, seg=72):
    """Six-sided nut, `flat` is centre to flat side, with the usual turned-off corners."""
    corner = flat / math.cos(math.pi / 6)

    def shape(a, r, z):
        if r <= bore + 1e-6:
            return r
        local = (a % (TAU / 6)) - TAU / 12
        return min(r, flat / math.cos(local))

    prof = [(bore, z0), (corner - chamfer * 1.6, z0), (corner, z0 + chamfer), (corner, z1 - chamfer),
            (corner - chamfer * 1.6, z1), (bore, z1)]
    return lathe(prof, mat, seg, closed=True, shape=shape)


def ribbed_nut(r, bore, lip, z0, z1, mat, ribs=12, depth=0.24, seg=144):
    """Plastic slip-joint nut: grip ribs outside, a lip at the top that traps the washer."""
    h = z1 - z0

    def shape(a, rr, _z):
        if rr < r - 0.31:
            return rr
        return rr + depth * max(0.0, math.cos(a * ribs)) ** 3

    prof = [(lip, z1), (r - 0.3, z1), (r - 0.12, z1 - 0.1), (r - 0.05, z1 - 0.3), (r, z0 + h * 0.5), (r + 0.08, z0 + 0.15),
            (r, z0), (bore, z0), (bore, z1 - 0.45), (lip, z1 - 0.45)]
    return lathe(prof, mat, seg, closed=True, shape=shape)


def fillet(points, radius, step=0.5):
    """Turns corner points into an evenly spaced path with rounded corners."""
    pts = [Vector(p) for p in points]
    dense = [pts[0]]
    for i in range(1, len(pts) - 1):
        p, a, b = pts[i], (pts[i - 1] - pts[i]).normalized(), (pts[i + 1] - pts[i]).normalized()
        half = a.angle(b) / 2
        cut = radius / math.tan(half)
        centre = p + (a + b).normalized() * (radius / math.sin(half))
        s, e = p + a * cut - centre, p + b * cut - centre
        total = s.angle(e)
        for k in range(25):
            t = k / 24
            dense.append(centre + (s * math.sin((1 - t) * total) + e * math.sin(t * total)) / math.sin(total))
    dense.append(pts[-1])
    return resample(dense, step)


def bezier(p0, p1, p2, p3, step=0.5):
    a, b, c, d = map(Vector, (p0, p1, p2, p3))
    return resample([a * (1 - t) ** 3 + b * 3 * t * (1 - t) ** 2 + c * 3 * t * t * (1 - t) + d * t**3
                     for t in (i / 80 for i in range(81))], step)


def resample(pts, step):
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    n = max(2, round(lengths[-1] / step))
    out, j = [], 0
    for i in range(n + 1):
        want = lengths[-1] * i / n
        while j < len(pts) - 2 and lengths[j + 1] < want:
            j += 1
        span = lengths[j + 1] - lengths[j] or 1
        out.append(pts[j].lerp(pts[j + 1], (want - lengths[j]) / span))
    return out


class Path:
    """A path with a steady frame, so tubes don't twist and marks can be put on their surface."""

    def __init__(self, pts):
        pts = [Vector(p) for p in pts]
        self.p = pts
        self.t = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
        self.s = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        n = self.t[0].orthogonal().normalized()
        self.n = []
        for t in self.t:
            n = (n - t * n.dot(t)).normalized()
            self.n.append(n)

    def point(self, i, angle, r):
        b = self.t[i].cross(self.n[i])
        return self.p[i] + (self.n[i] * math.cos(angle) + b * math.sin(angle)) * r

    def angle_to(self, i, direction):
        b = self.t[i].cross(self.n[i])
        d = Vector(direction)
        return math.atan2(d.dot(b), d.dot(self.n[i]))


def tube(path, r, mat, bore=None, seg=40, shape=None):
    """Pipe along a path. `shape(distance, angle)` returns the outer radius. `bore` makes it hollow."""
    path = path if isinstance(path, Path) else Path(path)
    idx = range(len(path.p))
    f = shape or (lambda s, a: r)
    rows = [[path.point(i, TAU * k / seg, f(path.s[i], TAU * k / seg)) for k in range(seg)] for i in idx]
    uvs = [(path.s[i], r) for i in idx]
    if bore is None:
        ends = Geo()
        for i in (0, len(path.p) - 1):
            cap = Geo()
            cap.v = list(map(Vector, rows[i]))
            cap.f, cap.uv, cap.m = [tuple(range(seg))], [[(0, 0)] * seg], [mat]
            ends = ends + cap
        return grid(rows, mat, uvs) + ends
    rows += [[path.point(i, TAU * k / seg, bore) for k in range(seg)] for i in reversed(idx)]
    uvs += [(path.s[i], bore) for i in reversed(idx)] + [uvs[0]]
    return grid(rows, mat, uvs, closed_rows=True)


def box_uv(points, normal, grain="x"):
    """Flat UVs from the side a face points to. U runs along the grain."""
    ax = max(range(3), key=lambda i: abs(normal[i]))
    u, v = [(1, 2), (0, 2), (0, 1)][ax]
    if "xyz".index(grain) == v:
        u, v = v, u
    return [(p[u], p[v]) for p in points]


def from_bmesh(bm, mat, grain="x", shift=(0, 0)):
    g = Geo()
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    g.v = [v.co.copy() for v in bm.verts]
    for face in bm.faces:
        g.f.append(tuple(v.index for v in face.verts))
        uv = box_uv([v.co for v in face.verts], face.normal, grain)
        g.uv.append([(a + shift[0], b + shift[1]) for a, b in uv])
        g.m.append(mat)
    bm.free()
    return g


def box(x, y, z, mat, bevel=0.15, grain="x", shift=None):
    """Box from (min, max) pairs, with softened edges."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    size = [b - a for a, b in (x, y, z)]
    mid = [(a + b) / 2 for a, b in (x, y, z)]
    for v in bm.verts:
        v.co = Vector(c * s + m for c, s, m in zip(v.co, size, mid))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.45), segments=2, affect="EDGES", profile=0.7)
    bm.verts.index_update()
    return from_bmesh(bm, mat, grain, shift or (random.uniform(0, 60), random.uniform(0, 60)))


def rounded_rect(w, d, r, corner=10, edge=6):
    pts = []
    for q, (sx, sy) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        cx, cy = sx * (w / 2 - r), sy * (d / 2 - r)
        arc = [(cx + r * math.cos(math.pi / 2 * (q + k / corner)), cy + r * math.sin(math.pi / 2 * (q + k / corner)))
               for k in range(corner + 1)]
        if pts:
            a, b = pts[-1], arc[0]
            pts += [(a[0] + (b[0] - a[0]) * k / edge, a[1] + (b[1] - a[1]) * k / edge) for k in range(1, edge)]
        pts += arc
    a, b = pts[-1], pts[0]
    return pts + [(a[0] + (b[0] - a[0]) * k / edge, a[1] + (b[1] - a[1]) * k / edge) for k in range(1, edge)]


def plate(outlines, z0, z1, mat, bevel=0.1):
    """Flat sheet from 2D outlines. Outlines inside the first one become holes."""
    cu = bpy.data.curves.new("plate", "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = (z1 - z0) / 2 - bevel, bevel, 2
    cu.offset = -bevel
    for outline in outlines:
        sp = cu.splines.new("POLY")
        sp.points.add(len(outline) - 1)
        for p, (x, y) in zip(sp.points, outline):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new("plate", cu)
    bpy.context.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.objects.remove(ob)
    return from_bmesh(bm, mat).at(z=(z0 + z1) / 2)


def patch(rows, mat, uvs):
    """Open sheet through rows of points. `uvs` has one (u, v) per point."""
    g = Geo()
    n = len(rows[0])
    g.v = [Vector(p) for row in rows for p in row]
    flat = [uv for row in uvs for uv in row]
    for i in range(len(rows) - 1):
        for k in range(n - 1):
            f = (i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k)
            g.f.append(f)
            g.uv.append([flat[j] for j in f])
            g.m.append(mat)
    return g


def folded(profile, x0, x1, mat, thick=0.1):
    """Bent metal: a (y, z) line pushed along X, with a little thickness."""
    n = len(profile)
    back = []
    for i, (y, z) in enumerate(profile):
        a, b = profile[max(i - 1, 0)], profile[min(i + 1, n - 1)]
        dy, dz = b[0] - a[0], b[1] - a[1]
        size = math.hypot(dy, dz) or 1
        back.append((y + dz / size * thick, z - dy / size * thick))
    loop = list(profile) + back[::-1]
    run = [0.0]
    for a, b in zip(loop, loop[1:] + loop[:1]):
        run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    ring = loop + loop[:1]
    g = patch([[(x, y, z) for y, z in ring] for x in (x0, x1)], mat, [[(x, r) for r in run] for x in (x0, x1)])
    for x in (x0, x1):
        for i in range(n - 1):
            g.v += [Vector((x, *p)) for p in (profile[i], profile[i + 1], back[i + 1], back[i])]
            k = len(g.v)
            g.f.append((k - 4, k - 3, k - 2, k - 1))
            g.uv.append([(0, 0)] * 4)
            g.m.append(mat)
    return g


def circle(r, x=0, y=0, seg=24):
    return [(x + r * math.cos(TAU * k / seg), y + r * math.sin(TAU * k / seg)) for k in range(seg)]


def cut(a, b, mat):
    """Boolean a minus b."""
    obs = []
    for g in (a, b):
        me = bpy.data.meshes.new("cut")
        me.from_pydata(g.v, [], g.f)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("cut", me)
        bpy.context.collection.objects.link(ob)
        obs.append(ob)
    mod = obs[0].modifiers.new("cut", "BOOLEAN")
    mod.object, mod.solver = obs[1], "EXACT"
    me = bpy.data.meshes.new_from_object(obs[0].evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new()
    bm.from_mesh(me)
    for ob in obs:
        bpy.data.objects.remove(ob)
    if not bm.faces:
        raise RuntimeError("Boolean cut left nothing")
    return from_bmesh(bm, mat)


def phillips_screw(length, mat, head=0.42, shank=0.2, pitch=0.16):
    """Pan-head cross screw. Head at z=0 looking up +Z, shank going down."""
    dome = [(0, 0.24), (head * 0.45, 0.225), (head * 0.8, 0.15), (head, 0.03), (head, 0), (0, 0)]
    body = lathe(dome, mat, 40)
    # One slot at a time: the boolean gives nothing back if the cutter overlaps itself.
    for turn in (0, 90):
        slot = box((-head * 0.62, head * 0.62), (-head * 0.11, head * 0.11), (head * 0.2, 0.5), mat, bevel=0)
        body = cut(body, slot.rot("Z", turn), mat)
    tip = lathe([(shank - 0.05, -length + 0.3), (0, -length)], mat, 24)
    return body + thread(shank, -length + 0.3, 0, mat, pitch, 0.07, 24) + tip


# ------------------------------------------------------------------ pieces

PIECES = []
GROUPS = []
_shared = {}


def group(name):
    """Heading in the parts list for the pieces that follow."""
    GROUPS.append(name)


def piece(pid, label, geo, origin, explode=(0, 0, 0), share=None, smooth=35, about="", tilt=None):
    """Adds one named object. `origin` is its pivot. `explode` is how far it moves in the pulled-apart view.
    Pieces with the same `share` key reuse one mesh (geo is then given around the origin already).
    `tilt` turns the piece around X, in degrees. Its geo is then given flat, around the origin."""
    origin = Vector(origin)
    if share and share in _shared:
        me = _shared[share]
    else:
        # Meshes need names no piece has: a loader names the halves of a two-material mesh "name_1", "name_2".
        me = bpy.data.meshes.new(f"mesh-{share or pid}")
        shift = Vector() if share or tilt is not None else origin
        me.from_pydata([(p - shift) * SCALE for p in geo.v], [], geo.f)
        names = list(dict.fromkeys(geo.m))
        for name in names:
            me.materials.append(MATERIALS[name])
        layer = me.uv_layers.new(name="UVMap")
        for poly, uv, mat in zip(me.polygons, geo.uv, geo.m):
            poly.material_index = names.index(mat)
            for li, (u, v) in zip(poly.loop_indices, uv):
                layer.data[li].uv = (u / TILE_CM[mat], v / TILE_CM[mat])
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth))
        if share:
            _shared[share] = me
    ob = bpy.data.objects.new(pid, me)
    ob.location = origin * SCALE
    ob.rotation_euler.x = math.radians(tilt or 0)
    bpy.context.collection.objects.link(ob)
    PIECES.append({"id": pid, "label": label, "about": about, "ob": ob, "explode": explode, "group": GROUPS[-1]})
    return ob


def to_app(v):
    """Blender's Z-up to the app's Y-up."""
    return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export(glb, manifest, group_order):
    bpy.context.view_layer.update()
    rows = []
    for p in PIECES:
        ob = p["ob"]
        corners = [Vector(c) for c in ob.bound_box]
        top = max(c.z for c in corners)
        mid = sum(corners, Vector()) / 8
        row = {"id": p["id"], "label": p["label"], "group": p["group"], "position": to_app(ob.location),
               "labelAt": to_app((mid.x, mid.y, top + 0.05)), "centre": to_app(ob.matrix_world.to_3x3() @ mid),
               "size": round(max(ob.dimensions), 4)}
        if ob.rotation_euler.x:
            row["rotation"] = [round(ob.rotation_euler.x, 5), 0, 0]
        if any(p["explode"]):
            row["apart"] = to_app(Vector(p["explode"]) * SCALE)
        if p["about"]:
            row["about"] = p["about"]
        rows.append(row)
    rows.sort(key=lambda row: group_order.index(row["group"]))
    with open(manifest, "w") as fh:
        json.dump(rows, fh, indent=1)
        fh.write("\n")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_yup=True, export_apply=True,
                              export_image_format="JPEG", export_jpeg_quality=90, export_animations=False)
    tris = sum(len(p.vertices) - 2 for ob in bpy.data.objects for p in ob.data.polygons)
    print(f"EXPORTED {len(rows)} pieces, {tris} triangles")
