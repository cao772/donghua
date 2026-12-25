"""M07 leg modules. Dimensions in millimetres, world axes in bind pose."""

from math import pi, cos, sin, radians, copysign
import bpy
import bmesh
from mathutils import Vector as V, Matrix

SIDES = ((".R", -1), (".L", 1))
Y = V((0, 1, 0))
# Cylinder seats and rod eyes, measured from each leg centreline.
JACKS = [
    ("quad.out", "thigh", "shin", (22, 56, 635), (20, 53, 444)),
    ("quad.in", "thigh", "shin", (22, -56, 635), (20, -53, 444)),
    ("achilles", "shin", "foot", (-47, 0, 258), (-52, 0, 75)),
]


def point(s, p):
    return V((p[0], s * (113 + p[1]), p[2])) * 0.001


def blades():
    for row in (0, 1):
        for j in range(4):
            yield ("fan.%d.%d" % (row, j), (-66, (2 * row - 1) * 19, 837 - 15 * j))


def bones(rest):
    extra = {}
    for side, s in SIDES:

        def add(name, p, q, parent):
            extra[name + side] = (tuple(point(s, p)), tuple(point(s, q)), parent + side)

        add("patella", (0, 0, 530), (0, 0, 465), "thigh")
        for name, a, b, p, q in JACKS:
            add(name + ".ram", p, q, a)
            add(name + ".rod", q, p, b)
        for name, p in blades():
            add(name, p, V(p) + V((0, 25, 0)), "thigh")
    return extra


def animate(arm):
    """Solve opposing struts without dependency cycles, plus knee bisectors."""
    from motion import pose, REST

    defs = bones(REST)
    orient = {n: arm.data.bones[n].matrix_local.to_3x3().to_quaternion() for n in defs}
    for f in range(1, 193):
        body = pose(f)
        for side, s in SIDES:

            def key(n, q):
                b = arm.pose.bones[n + side]
                b.rotation_mode = "QUATERNION"
                b.rotation_quaternion = q
                b.keyframe_insert("rotation_quaternion", frame=f, group=n + side)

            thigh = body["thigh" + side][1].to_quaternion()
            shin = body["shin" + side][1].to_quaternion()
            r = orient["patella" + side]
            key("patella", r.inverted() @ thigh.rotation_difference(thigh.slerp(shin, 0.5)) @ r)
            for n, a, b, p, q in JACKS:

                def locate(parent, local):
                    centre, delta = body[parent + side]
                    return centre + delta @ (point(s, local) - V(REST[parent + side][0]))

                direction = (locate(b, q) - locate(a, p)).normalized()
                for part, d, parent in [(".ram", direction, a), (".rod", -direction, b)]:
                    rot = body[parent + side][1].to_quaternion() @ orient[n + part + side]
                    key(n + part, Y.rotation_difference(rot.inverted() @ d))
    for side, s in SIDES:
        for i, (name, p) in enumerate(blades()):
            b = arm.pose.bones[name + side]
            b.rotation_mode = "XYZ"
            for f, angle in [
                (1, 0),
                (30, 8),
                (65, 18),
                (81, 6),
                (107, 10),
                (119, 43),
                (139, 36),
                (174, 14),
                (187, 4),
            ]:
                b.rotation_euler[1] = radians(-s * angle)
                b.keyframe_insert("rotation_euler", index=1, frame=f + i % 4, group=b.name)


def build(rest, bind, mats):
    for side, s in SIDES:

        def emit(n, label, p, mat, verts, faces, bevel=0, orient=None, smooth=False):
            mesh = bpy.data.meshes.new("07." + label)
            mesh.from_pydata(verts, [], faces)
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.normal_update()
            if bevel:
                edges = [e for e in bm.edges if e.calc_face_angle() > 0.32]
                if edges:
                    bmesh.ops.bevel(
                        bm,
                        geom=edges,
                        offset=bevel,
                        profile=0.5,
                        segments=2,
                        affect="EDGES",
                        clamp_overlap=True,
                    )
            bmesh.ops.scale(bm, vec=V((0.001,) * 3), verts=bm.verts[:])
            bm.normal_update()
            if smooth:
                for face in bm.faces:
                    face.smooth = True
                for e in bm.edges:
                    e.smooth = e.calc_face_angle() < 0.47
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
            mesh.materials.append(mats[mat])
            obj = bpy.data.objects.new(n + side + " | " + label, mesh)
            bpy.context.collection.objects.link(obj)
            orient = orient if orient is not None else Matrix.Identity(3)
            obj.matrix_world = Matrix.Translation(point(s, p)) @ orient.to_4x4()
            bind(obj, n + side)

        def loft(n, label, mat, rings, bevel=1.5, smooth=True):
            # Centre each part on its own pivot, not the armature origin.
            verts = [V((x, s * y, z)) for ring in rings for x, y, z in ring]
            origin = sum(verts, V()) / len(verts)
            k = len(rings[0])
            faces = [list(range(k)), list(range(len(verts) - k, len(verts)))]
            for j in range(0, len(verts) - k, k):
                for i in range(k):
                    a, b = j + i, j + (i + 1) % k
                    faces.append((a, b, b + k, a + k))
            emit(
                n,
                label,
                (origin.x, s * origin.y, origin.z),
                mat,
                [v - origin for v in verts],
                faces,
                bevel,
                smooth=smooth,
            )

        def tube(n, label, mat, a, b, r, steps=24, edge=0.65):
            v = V(b) - V(a)
            v.y *= s
            h = v.length
            o = v.to_track_quat("Z", "Y").to_matrix()
            pts = [(cos(2 * pi * i / steps), sin(2 * pi * i / steps)) for i in range(steps)]
            e = min(edge, h / 3, r * 0.25)
            rings = (
                [(r - e, -h / 2), (r, -h / 2 + e), (r, h / 2 - e), (r - e, h / 2)]
                if e
                else [(r, -h / 2), (r, h / 2)]
            )
            verts = [(x * d, y * d, z) for d, z in rings for x, y in pts]
            f = [list(range(steps)), list(range(len(verts) - steps, len(verts)))]
            for j in range(0, len(verts) - steps, steps):
                for i in range(steps):
                    a1, b1 = j + i, j + (i + 1) % steps
                    f.append((a1, b1, b1 + steps, a1 + steps))
            emit(n, label, (V(a) + V(b)) * 0.5, mat, verts, f, orient=o, smooth=steps > 12)

        def box(n, label, mat, c, dim, e=1, ry=0, rz=0):
            o = Matrix.Rotation(radians(ry), 3, "Y") @ Matrix.Rotation(s * radians(rz), 3, "Z")
            pts = [
                (i * dim[0] * 0.5, j * dim[1] * 0.5, k * dim[2] * 0.5)
                for k in (-1, 1)
                for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))
            ]
            faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            emit(n, label, c, mat, pts, faces, e, o)

        def rounded(t):
            return copysign(abs(t) ** 0.72, t)

        def panel(n, label, mat, sections, span=None, th=5, e=1.4, skew=0):
            a, b, count = (*span, 20) if span else (0, 360, 32)
            rings = []
            for z, x, rx, ry, *twist in sections:
                angles = [
                    radians(a + (b - a) * i / count + (twist[0] if twist else 0))
                    for i in range(count + bool(span))
                ]

                def path(offset):
                    return [
                        (
                            x + (rx - offset) * rounded(cos(t)),
                            (ry - offset) * rounded(sin(t)),
                            z + skew * rounded(cos(t)),
                        )
                        for t in angles
                    ]

                rings.append(path(0) + (path(th)[::-1] if span else []))
            loft(n, label, mat, rings, e)

        def rotor(n, x, z, r, w):
            tube(n, "cross shaft", "rubber", (x, -w, z), (x, w, z), r, 48)
            for d in (-1, 1):

                def disc(m, ra, lo, hi):
                    tube(n, "harmonic drive", m, (x, (w + lo) * d, z), (x, (w + hi) * d, z), r * ra, 48)

                disc("steel", 0.94, -2, 3)
                disc("black", 0.86, 3, 8)
                disc("steel", 0.65, 7, 9)
                disc("black", 0.59, 9, 11)
                disc("steel", 0.38, 11, 13)
                disc("rubber", 0.30, 13, 14)
                for i in range(8):
                    a = i * pi / 4
                    xx, zz = x + r * 0.751 * cos(a), z + r * 0.751 * sin(a)
                    tube(
                        n,
                        "M4 socket",
                        "steel",
                        (xx, (w + 7) * d, zz),
                        (xx, (w + 9) * d, zz),
                        r * 0.060,
                        10,
                        0.22,
                    )
                    tube(
                        n,
                        "hex recess",
                        "rubber",
                        (xx, (w + 9) * d, zz),
                        (xx, (w + 9.3) * d, zz),
                        r * 0.032,
                        6,
                        0,
                    )

        for name, a, b, start, end in JACKS:
            for part, base, tip in [(".ram", start, end), (".rod", end, start)]:
                n = name + part
                u = (V(tip) - V(base)).normalized()

                def piston(m, r, lo, hi):
                    tube(n, "linear drive", m, V(base) + u * lo, V(base) + u * hi, r)

                if part == ".ram":
                    piston("black", 12, 0, 91)
                    piston("steel", 11, 5, 80)
                    piston("steel", 13, 17, 23)
                    piston("gold", 12, 94, 100)
                    piston("black", 13, 88, 96)
                    piston("steel", 12, 97, 103)
                    piston("rubber", 9, 100, 106)
                else:
                    piston("steel", 7.6, 4, 132)
                    piston("black", 11, 3, 20)
                    piston("gold", 9, 19, 23)
                x, y, z = base
                tube(n, "clevis", "black", (x, y - 14, z), (x, y + 14, z), 14)
                tube(n, "clevis pin", "steel", (x, y - 16, z), (x, y + 16, z), 9)
                tube(n, "hex bolt", "black", (x, y - 17, z), (x, y + 17, z), 5, 6)

        n = "thigh"
        tube(n, "femoral stem", "black", (0, 0, 543), (0, 0, 928), 39, 32)
        for i in range(8):
            z = 582 + i * 38
            tube(n, "spindle collar", "steel", (0, 0, z), (0, 0, z + 6), 44, 32)
        for d in (-1, 1):
            tube(n, "power rail", "steel", (-28, d * 32, 554), (-29, d * 32, 914), 10)
            tube(n, "power rail boot", "black", (-30, d * 32, 676), (-29, d * 32, 866), 15)
            tube(n, "flex conduit", "black", (17, d * 37, 637), (19, d * 49, 924), 11)
            tube(n, "safety cuff", "orange", (17, d * 46, 883), (18, d * 47, 898), 12)
        panel(
            n,
            "upper liner",
            "rubber",
            [(598, 0, 51, 42), (647, 1, 65, 61), (789, 4, 77, 70), (861, 4, 70, 67), (886, 3, 56, 51)],
        )
        panel(
            n,
            "quadriceps",
            "ivory",
            [
                (605, 2, 61, 53),
                (630, 4, 66, 62),
                (713, 7, 74, 72),
                (808, 8, 80, 79),
                (858, 8, 75, 79),
                (890, 8, 61, 71),
            ],
            (-58, 58),
            8,
            2,
            -10,
        )
        for d in (-1, 1):
            arc = (61, 121) if d > 0 else (-121, -61)
            panel(
                n,
                "iliotibial cover",
                "ivory",
                [(606, 0, 58, 54), (651, 0, 73, 66), (760, 0, 81, 80), (833, 0, 74, 82), (882, 0, 63, 72)],
                arc,
                8,
                1.6,
                18,
            )
            for i in range(2):
                z = 715 + 24 * i
                panel(
                    n,
                    "hazard slash",
                    "orange",
                    [(z, 0, 82, 76 + (z - 715) * 0.12), (z + 16, 0, 82, 78 + (z - 715) * 0.12)],
                    arc,
                    2,
                    0.32,
                    18,
                )
            for z, x, w in [(636, -20, 62), (826, 22, 82), (844, -20, 81)]:
                tube(n, "panel fastener", "steel", (x, d * (w - 6), z), (x, d * (w + 1), z), 4, 16)
                tube(n, "drive", "rubber", (x, d * (w + 1), z), (x, d * (w + 1.4), z), 2.6, 6, 0)
            for i in range(3):
                box(n, "intake", "black", (76 + i * 1.2, d * 46, 850 - i * 17), (7, 38, 7), 0.7, 4, d * 28)
            for z, x, y in [(681, 69, 36), (869, 64, 31)]:
                tube(n, "retainer", "black", (x - 8, d * y, z), (x + 1, d * y, z), 4.2, 20)
                tube(n, "retainer screw", "steel", (x + 1, d * y, z), (x + 1.8, d * y, z), 3, 6, 0)
            tube(n, "upper sleeve", "steel", (12, d * 45, 878), (9, d * 40, 913), 10.5, 24)
            tube(n, "upper crimp", "black", (11, d * 43, 889), (10, d * 42, 900), 12, 32)
        panel(
            n,
            "hamstring shield",
            "ivory",
            [(639, -1, 64, 59), (715, -1, 70, 71), (790, -1, 71, 79), (862, -2, 70, 76)],
            (124, 236),
            8,
        )
        box(n, "fan plenum", "black", (-70, 0, 813), (8, 81, 66), 3)
        for label, (x, y, z) in blades():
            box(label, "heat extractor", "steel", (x - 9, y, z - 5), (5, 35, 10), 0.8, -24)
            box(label, "louver rubber lip", "black", (x - 10, y, z - 10), (4, 33, 2), 0.3, -24)

        rotor("thigh", 0, 530, 53, 41)
        panel(
            "patella",
            "knee skid",
            "black",
            [(476, 6, 38, 27), (500, 6, 54, 33), (531, 6, 61, 35), (557, 6, 53, 37), (579, 6, 41, 31)],
            (-71, 71),
            10,
            2,
        )
        for d in (-1, 1):
            box("patella", "lateral guard", "black", (26, d * 29, 529), (48, 13, 53), 5)
        box("patella", "wear sensor", "steel", (66, 0, 531), (4, 31, 5), 0.6)
        for z, r in [(510, 63), (548, 64)]:
            box("patella", "pad edge", "rubber", (r, 0, z), (6, 38, 6), 1.2)
            for d in (-1, 1):
                tube("patella", "M5 bolt", "steel", (r - 4, d * 16, z), (r + 3.3, d * 16, z), 2.2, 6, 0)

        n = "shin"
        tube(n, "tibial stem", "black", (1, 0, 159), (0, 0, 525), 29, 32)
        tube(n, "shock strut", "steel", (0, 0, 97), (0, 0, 207), 20, 32)
        for i in range(7):
            z = 128 + i * 6
            tube(n, "bellows", "rubber", (0, 0, z), (0, 0, z + 4), 30 + 2 * i / 3, 32)
        for d in (-1, 1):
            tube(n, "knee link", "black", (0, 33 * d, 523), (-4, 35 * d, 397), 13)
            tube(n, "return spring", "steel", (-32, 26 * d, 453), (-19, 17 * d, 168), 9, 32)
            tube(n, "return collar", "black", (-32, 26 * d, 461), (-31, 25 * d, 423), 12)
            for i in range(7):
                z = 459 - i * 6
                tube(n, "compression ring", "steel", (-31, 25 * d, z), (-31, 25 * d, z + 2), 12.5)
        panel(
            n,
            "shin liner",
            "rubber",
            [(182, 2, 31, 30), (242, 1, 34, 36), (310, -6, 43, 44), (393, -9, 58, 54), (445, -6, 47, 43)],
        )
        panel(
            n,
            "shin shell",
            "ivory",
            [
                (167, 3, 38, 34),
                (198, 4, 39, 35),
                (260, 3, 41, 42),
                (346, -3, 58, 56),
                (403, -6, 65, 64),
                (455, -2, 55, 56),
                (475, -4, 42, 44),
            ],
            (-47, 47),
            7,
            1.8,
            -7,
        )
        for d in (1, -1):
            arc = (50, 121) if d > 0 else (-121, -50)
            panel(
                n,
                "calf guard",
                "ivory",
                [
                    (175, 2, 37, 36),
                    (242, 2, 49, 44),
                    (316, -4, 62, 53),
                    (368, -11, 71, 64),
                    (402, -10, 72, 66),
                    (443, -6, 58, 60),
                    (493, -3, 40, 42),
                ],
                arc,
                6,
                1.6,
                10,
            )
            for z in (256, 277):

                def size(h):
                    return (h, 0, 52 + (h - 253) * 0.18, 46.4 + (h - 253) * 0.125)

                panel(n, "leg slash", "orange", [size(z), size(z + 13)], arc, 2, 0.35, 19)
            for i in range(3):
                box(n, "outlet", "black", (-18 + i * 9, d * 65, 395), (5, 5, 53), 1, 4, 0)
            box(n, "magnetic catch", "black", (39, d * 32, 306), (9, 7, 40), 1.6, 10, 39 * d)
            for z, x, y in [(208, 40, 14), (403, 55, 27), (443, 50, 19)]:
                tube(n, "retainer", "black", (x - 8, d * y, z), (x + 1, d * y, z), 3.4, 20)
                tube(n, "retainer screw", "steel", (x + 1, d * y, z), (x + 1.8, d * y, z), 2.2, 6, 0)

            for z, x, w in [(191, 1, 38), (434, 7, 62), (461, -5, 54), (343, -29, 57)]:
                tube(n, "panel fastener", "steel", (x, d * (w - 6), z), (x, d * (w + 0.5), z), 3.7, 16)
                tube(n, "drive", "rubber", (x, d * (w + 0.5), z), (x, d * (w + 1), z), 2.5, 6, 0)
        panel(
            n,
            "rear cowling",
            "ivory",
            [(306, -8, 62, 54), (347, -9, 69, 60), (396, -9, 75, 65), (439, -6, 58, 55)],
            (125, 235),
            6,
            1.6,
            6,
        )
        box(n, "access latch", "black", (43, 0, 201), (7, 13, 10), 1.6)
        box(n, "access pin", "steel", (47, 0, 201), (2, 7, 5), 0.5)
        rotor(n, 0, 100, 38, 39)

        def shoe(n, label, m, sections, e):
            # X stations shaped to maintain a separate rotating toe.
            rings = []
            for x, half, b, t in sections:
                h = t - b
                rings.append(
                    [
                        (x, y * half, b + u * h)
                        for y, u in [
                            (-0.91, 0),
                            (0.91, 0),
                            (1, 0.15),
                            (0.99, 0.46),
                            (0.86, 0.78),
                            (0.58, 1),
                            (-0.58, 1),
                            (-0.86, 0.78),
                            (-0.99, 0.46),
                            (-1, 0.15),
                        ]
                    ]
                )
            loft(n, label, m, rings, e, True)

        n = "foot"
        shoe(
            n,
            "traction base",
            "rubber",
            [
                (-71, 47, 7, 23),
                (-50, 60, 5, 30),
                (2, 62, 5, 32),
                (42, 54, 11, 29),
                (85, 58, 8, 28),
                (128, 65, 5, 30),
                (137, 66, 6, 30),
            ],
            2,
        )
        shoe(
            n,
            "midsole",
            "black",
            [
                (-74, 51, 19, 38),
                (-43, 60, 20, 42),
                (1, 60, 22, 46),
                (47, 55, 23, 44),
                (123, 64, 20, 43),
                (137, 65, 20, 42),
            ],
            2,
        )
        shoe(
            "toe",
            "toe rocker",
            "rubber",
            [(143, 66, 6, 31), (180, 67, 6, 31), (211, 59, 10, 36), (226, 44, 20, 38)],
            2,
        )
        shoe(
            n,
            "heel counter",
            "ivory",
            [(-72, 48, 32, 62), (-57, 56, 33, 76), (-37, 60, 34, 73), (-18, 59, 35, 58), (-2, 58, 35, 42)],
            2,
        )
        shoe(
            n,
            "instep",
            "rubber",
            [(-33, 53, 38, 85), (7, 51, 37, 99), (43, 47, 35, 96), (96, 55, 34, 74), (138, 63, 33, 70)],
            2,
        )
        tube(n, "metatarsal axle", "black", (140, -62, 52), (140, 62, 52), 14)
        for d in (-1, 1):
            tube(n, "toe disc", "steel", (140, 61 * d, 52), (140, 65 * d, 52), 11)
            tube(n, "toe pivot", "black", (140, 65 * d, 52), (140, 66 * d, 52), 7, 8)
            tube(n, "toe recess", "steel", (140, 66 * d, 52), (140, 67 * d, 52), 4, 6)
            tube(n, "arch brace", "steel", (-28, 51 * d, 55), (24, 47 * d, 51), 6)
            tube(n, "arch damper", "black", (12, 49 * d, 52), (99, 55 * d, 43), 10)
            tube(n, "heel lock", "black", (-35, 54 * d, 53), (-35, 60 * d, 53), 6, 16)
            tube(n, "heel screw", "steel", (-35, 60 * d, 53), (-35, 61 * d, 53), 4, 6)
            for i in range(4):
                x = 40 + 24 * i
                z = 95 - i * 7
                box(n, "strap clip", "ivory", (x, d * (32 + i * 4), z - 11), (14, 17, 16), 2, 12, d * 8)
                tube(
                    n, "strap pin", "steel", (x, d * (32 + i * 4), z - 4), (x, d * (32 + i * 4), z - 2), 3.5, 10
                )
        for i in range(4):
            box(n, "metatarsal strap", "black", (40 + 24 * i, 0, 95 - i * 7), (14, 64 + i * 8, 9), 2, 14)
            box(n, "strap spine", "steel", (40 + 24 * i, 0, 99 - i * 7), (6, 40 + i * 6, 2), 0.6, 14)
        box(n, "instep clasp", "orange", (31, 0, 100), (8, 29, 5), 1, 14)
        n = "toe"
        shoe(
            n,
            "toe bar",
            "black",
            [(143, 65, 22, 43), (178, 66, 21, 48), (210, 60, 25, 48), (228, 43, 28, 40)],
            2,
        )
        shoe(
            n,
            "ceramic toe",
            "ivory",
            [(144, 61, 40, 73), (164, 63, 39, 72), (189, 62, 39, 69), (210, 54, 39, 59), (221, 42, 38, 49)],
            2,
        )
        for d in (-1, 1):
            box(n, "bumper", "black", (216, 25 * d, 42), (17, 31, 15), 2, 26, 16 * d)
            box(n, "toe skid", "rubber", (179, 62 * d, 33), (46, 9, 19), 2)
            tube(n, "toe screw", "black", (165, d * 59, 52), (165, d * 64, 52), 4, 8)
        for bone, xs, width in [("foot", (-59, -36, -13, 9, 82, 105, 127), 51), ("toe", (154, 177, 198), 54)]:
            for x in xs:
                h = 18 if x == 198 else 14
                b = 4 if x == 198 else 0
                for d in (-1, 1):
                    box(
                        bone,
                        "traction lug",
                        "rubber",
                        (x, d * width * 0.52, b + h * 0.5),
                        (16, width, h),
                        2,
                        0,
                        d * 5,
                    )
