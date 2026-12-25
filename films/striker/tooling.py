"""Rigid components in millimetres. The rig and the exported scene use SI units."""

from math import tau, cos, sin, radians, copysign
from mathutils import Vector as V, Quaternion
import bpy, bmesh, numpy as np

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def coatings(file):
    img = bpy.data.images.load(str(file))
    img.pack()
    mats = {}
    for name, col, metal, rough in [
        ("ivory", (0.84, 0.849, 0.849), 0.22, 0.29),
        ("black", (0.048, 0.061, 0.077), 0.78, 0.295),
        ("steel", (0.44, 0.5, 0.57), 0.87, 0.21),
        ("orange", (0.99, 0.121, 0.014), 0.30, 0.27),
        ("rubber", (0.011, 0.015, 0.022), 0.08, 0.52),
        ("light", (0.09, 1.0, 0.57), 0.22, 0.19),
        ("gold", (0.67, 0.30, 0.082), 0.88, 0.25),
        ("glass", (0.003, 0.009, 0.016), 0.46, 0.14),
        ("carbon", (0.128, 0.153, 0.182), 0.8, 0.33),
        ("mark", (0.016, 0.021, 0.034), 0.18, 0.48),
    ]:
        m = bpy.data.materials.new("M07 | " + name)
        mats[name] = m
        m.diffuse_color = (*col, 1)
        m.metallic = metal
        m.roughness = rough
        m.use_nodes = True
        t = m.node_tree
        bs = t.nodes.get("Principled BSDF")
        ins = bs.inputs
        ins["Base Color"].default_value = (*col, 1)
        ins["Roughness"].default_value = rough
        ins["Metallic"].default_value = metal
        if name == "light":
            ins["Emission Color"].default_value = (*col, 1)
            ins["Emission Strength"].default_value = 5.6
        if name in ["glass", "ivory", "orange"]:
            ins["Coat Weight"].default_value = 0.45
            ins["Coat Roughness"].default_value = 0.135
        if name not in ("orange", "ivory", "black", "carbon", "steel"):
            continue

        def node(k, x, y):
            n = t.nodes.new("ShaderNode" + k)
            n.location = (x, y)
            return n

        link = t.links.new
        for i, channel in enumerate(["Finish", "Wear"]):
            uv = node("UVMap", -1160, 350 - 420 * i)
            uv.uv_map = channel
            tx = node("TexImage", -910, 350 - 420 * i)
            tx.image = img
            tx.label = channel
            link(uv.outputs[0], tx.inputs[0])
            if not i:
                mix = node("MixRGB", -480, 340)
                mix.blend_type = "MULTIPLY"
                mix.inputs[0].default_value = 0.88 if name in ("ivory", "orange") else 0.4
                mix.inputs[1].default_value = (*col, 1)
                link(tx.outputs[0], mix.inputs[2])
                link(mix.outputs[0], ins["Base Color"])
            else:
                mapr = node("MapRange", -466, 40)
                mapr.inputs[3].default_value = rough + 0.39
                mapr.inputs[4].default_value = rough - 0.09
                link(tx.outputs[0], mapr.inputs[0])
                link(mapr.outputs[0], ins["Roughness"])
                bump = node("Bump", -457, -240)
                bump.inputs["Distance"].default_value = 0.00023
                bump.inputs["Strength"].default_value = 0.34
                link(tx.outputs[0], bump.inputs["Height"])
                link(bump.outputs[0], ins["Normal"])
    return mats


def uv_pair(me):
    # Separate islands for the six dominant normal directions. The second
    # channel is a rotated, finer metric projection with continuous tiling.
    if me.uv_layers.get("Wear"):
        return
    nv, nf, nl = len(me.vertices), len(me.polygons), len(me.loops)
    if not nl:
        return

    def coords(seq, k, s, dt):
        a = np.empty(s, dtype=dt)
        seq.foreach_get(k, a.ravel())
        return a

    v = coords(me.vertices, "co", (nv, 3), "f")
    n = coords(me.polygons, "normal", (nf, 3), "f")
    c = coords(me.polygons, "loop_total", nf, "i")
    ix = coords(me.loops, "vertex_index", nl, "i")
    k = abs(n).argmax(axis=1)
    back = (n[np.arange(nf), k] < 0).repeat(c)
    k = k.repeat(c)
    cols = np.stack(((k + 1) % 3, (k + 2) % 3), axis=1)
    v -= v.min(0)
    uv = v[ix[:, None], cols]
    mx = v.max(0)
    unit = uv / np.maximum(mx[cols], 1e-8)
    unit[back, 0] = 1 - unit[back, 0]
    unit = (0.925 * unit + 0.0375 + np.stack((k, back), axis=1)) / (3, 2)
    micro = uv @ np.array([[4.78, -2.96], [2.96, 4.78]]) + np.stack((k * 0.273, back * 0.39), 1)
    for name, a in [("Finish", unit), ("Wear", micro)]:
        l = me.uv_layers.new(name=name, do_init=False)
        l.uv.foreach_set("vector", np.asarray(a, dtype="f").ravel())
    me.uv_layers.active = me.uv_layers["Finish"]


def build_mesh(name, v, faces, bevel=0, smooth=True, seg=3):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(V(p) * 0.001) for p in v], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel:
        edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle() > radians(28)]
        if edges:
            bmesh.ops.bevel(
                bm,
                geom=edges,
                offset=bevel * 0.001,
                segments=seg,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
    if smooth:
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            e.smooth = e.is_manifold and e.calc_face_angle(0) < radians(36)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return me


class Tools:
    def __init__(self, bind, mats):
        self.bind = bind
        self.mats = mats
        self.cache = {}

    def obj(self, name, b, m, center, data, rot=None):
        o = bpy.data.objects.new(name, data)
        if not data.materials:
            data.materials.append(self.mats[m])
        o.location = V(center) * 0.001
        if rot is not None:
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = rot
        self.bind(o, b)
        return o

    def part(self, name, b, m, points, faces, r=0, seg=3):
        c = sum((V(p) for p in points), V()) / len(points)
        data = build_mesh(name, [V(p) - c for p in points], faces, r, seg=seg)
        return self.obj(name, b, m, c, data)

    def box(self, name, b, m, c, d, r=0, q=None):
        key = "box", tuple(d), r, m
        if key not in self.cache:
            x, y, z = V(d) / 2
            v = [(i * x, j * y, k * z) for k in (-1, 1) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            self.cache[key] = build_mesh(name, v, rings(4, 2), r)
        return self.obj(name, b, m, c, self.cache[key], q)

    def tube(self, name, b, m, a, z, r, bevel=0, n=24, r2=None):
        delta = V(z) - V(a)
        mid = (V(z) + V(a)) / 2
        h = round(delta.length, 4)
        r2 = r if r2 is None else r2
        key = "tube", h, r, r2, n, bevel, m
        if key not in self.cache:
            v = [
                (rad * cos(tau * i / n), rad * sin(tau * i / n), j)
                for j, rad in [(-h / 2, r), (h / 2, r2)]
                for i in range(n)
            ]
            self.cache[key] = build_mesh(name, v, rings(n, 2), bevel, seg=2)
        return self.obj(name, b, m, mid, self.cache[key], Z.rotation_difference(delta.normalized()))

    def pad(self, name, b, m, c, d, r, h, e=0.6, n=32):
        v = V(d).normalized() * (h / 2)
        return self.tube(name, b, m, V(c) - v, V(c) + v, r, e, n)

    def ball(self, name, b, m, c, r, n=32):
        if isinstance(r, (int, float)):
            r = (r, r, r)
        key = "ball", tuple(r), m, n
        if key not in self.cache:
            v = []
            count = n // 2 + 1
            for j in range(count):
                p = 3.132 * (j / (count - 1) - 0.5)
                v.extend(
                    (cos(a * tau / n) * cos(p) * r[0], sin(a * tau / n) * cos(p) * r[1], sin(p) * r[2])
                    for a in range(n)
                )
            self.cache[key] = build_mesh(name, v, rings(n, count))
        return self.obj(name, b, m, c, self.cache[key])

    def loft(self, name, b, m, y, sections, ex=0.83, n=48, r=1.6):
        v = []

        def curve(u):
            return copysign(abs(u) ** ex, u)

        for z, rx, ry, x, *shift in sections:
            for i in range(n):
                a = tau * i / n
                v.append(
                    (x + rx * curve(cos(a)), y + ry * curve(sin(a)), z + (shift[0] * cos(a) if shift else 0))
                )
        return self.part(name, b, m, v, rings(n, len(sections)), r)

    def panel(self, name, b, m, pts, thick, r=1.2):
        return self.part(name, b, m, list(pts) + [V(p) + V(thick) for p in pts], rings(len(pts), 2), r)

    def bolt(self, b, pos, d, r=3.5):
        a = V(pos)
        v = V(d).normalized()
        self.pad("Countersink", b, "rubber", a, v, r * 1.29, 1.15, 0.16, 16)
        self.pad("Ti fastener", b, "steel", a + v * 0.67, v, r, 1, 0.19, 16)
        self.pad("Hex drive", b, "mark", a + v * 1.15, v, r * 0.53, 0.2, 0, 6)

    def hub(self, b, pos, d, R, acc="gold", teeth=12):
        pos = V(pos)
        d = V(d).normalized()
        for m, z, r, h in [
            ("rubber", -0.19, 1.08, 0.41),
            ("steel", 0.005, 1, 0.14),
            ("black", 0.111, 0.93, 0.17),
            ("carbon", 0.20, 0.82, 0.09),
            ("steel", 0.25, 0.66, 0.064),
            (acc, 0.28, 0.61, 0.064),
            ("black", 0.329, 0.555, 0.09),
            ("carbon", 0.36, 0.47, 0.08),
            ("steel", 0.397, 0.31, 0.044),
            ("black", 0.423, 0.23, 0.042),
        ]:
            self.pad("Harmonic drive", b, m, pos + d * (z * R), d, r * R, h * R, R * 0.018, 48)
        side = d.orthogonal().normalized()
        for i in range(teeth):
            w = Quaternion(d, tau * i / teeth) @ side
            if i % 3 == 0:
                self.bolt(b, pos + d * (R * 0.25) + w * (R * 0.74), d, R * 0.073)
            else:
                self.pad(
                    "Flange pin",
                    b,
                    "black",
                    pos + d * (R * 0.247) + w * (R * 0.745),
                    d,
                    R * 0.058,
                    R * 0.046,
                    0.16,
                    12,
                )


def rings(n, k):
    faces = [tuple(reversed(range(n))), tuple(range((k - 1) * n, k * n))]
    for j in range(0, (k - 1) * n, n):
        for i in range(n):
            a = j + i
            b = j + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    return faces
