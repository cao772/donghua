"""M07 manipulators. The bind pose is the closed fist at contact.

Dimensions below are millimetres, in a local drafting frame: thumb side,
palmar side, distal. Mesh axes and flexion axes are mirrored independently.
"""

import math
import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector

# Each chain runs from joint centre to joint centre. The first finger links
# carry the ceramic strikers. Their outer faces define the contact plane.
DIGITS = (
    ("index", 41, 130, 18, 24, 98, 85, 25),
    ("middle", 13, 130, 19, 24, 96, 82, 26),
    ("ring", -15, 128, 18, 23, 96, 84, 25),
    ("little", -41, 124, 14, 20, 95, 84, 22),
)
THUMB = ((46, 3, 35), (57, 32, 71), (31, 52, 94), (-3, 52, 102))


def _chains():
    for name, x, z, y, dip, d, tip, width in DIGITS:
        yield name, ((x, -23, z), (x, y, z), (x, dip, d), (x, 14, tip)), width
    yield "thumb", THUMB, 26


def _point(wrist, sign, xyz):
    x, y, d = xyz
    return wrist + Vector((x, sign * y, -d)) * 0.001


def bones(rest):
    extra = {}
    for side, sign in ((".R", 1), (".L", -1)):
        parent = "hand" + side
        wrist = Vector(rest[parent][0])
        for name, nodes, width in _chains():
            previous = parent
            for j, (a, b) in enumerate(zip(nodes, nodes[1:]), 1):
                key = f"{name}.{j:02d}{side}"
                extra[key] = (tuple(_point(wrist, sign, a)), tuple(_point(wrist, sign, b)), previous)
                previous = key
    return extra


def _mesh(kind, dims, radius, material):
    mesh = bpy.data.meshes.new("M07." + kind)
    bm = bmesh.new()
    if kind == "ball":
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=dims[0])
    elif kind == "boss":
        r, h, n = dims
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r, radius2=r, depth=h)
    elif kind == "casing":
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts[:])
    else:
        # Octagonal tapered socket and dorsum with softened silhouette.
        rings = []
        for w, y0, y1, d in dims:
            c = min(w / 4, (y1 - y0) * 0.28)
            ring = [
                (-w + c, y0),
                (w - c, y0),
                (w, y0 + c),
                (w, y1 - c),
                (w - c, y1),
                (-w + c, y1),
                (-w, y1 - c),
                (-w, y0 + c),
            ]
            rings.append([bm.verts.new((x, y, d)) for x, y in ring])
        bm.faces.new(rings[0])
        for before, after in zip(rings, rings[1:]):
            for k in range(8):
                bm.faces.new((before[k - 1], before[k], after[k], after[k - 1]))
        bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if radius:
        bm.normal_update()
        edges = [e for e in bm.edges if e.calc_face_angle() > 0.28]
        bmesh.ops.bevel(
            bm, geom=edges, offset=radius, profile=0.5, segments=3, affect="EDGES", clamp_overlap=True
        )
    bmesh.ops.scale(bm, vec=Vector((0.001,) * 3), verts=bm.verts[:])
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(material)
    if kind == "ball":
        for p in mesh.polygons:
            p.use_smooth = True
    elif kind == "boss" and dims[2] > 8:
        for p in mesh.polygons:
            p.use_smooth = abs(p.normal.z) < 0.999
    return mesh


def build(rest, bind, mats):
    for side, sign in ((".R", 1), (".L", -1)):
        hand = "hand" + side
        wrist = Vector(rest[hand][0])

        def pt(xyz):
            return _point(wrist, sign, xyz)

        def emit(bone, label, where, ori, material, kind, dims, bevel=0):
            data = _mesh(kind, dims, bevel, mats[material])
            obj = bpy.data.objects.new(bone + " | " + label, data)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = Matrix.Translation(where) @ ori.to_matrix().to_4x4()
            bind(obj, bone)
            return obj

        def box(bone, label, c, dims, material, r=1.0):
            emit(bone, label, pt(c), Quaternion(), material, "casing", dims, r)

        def pin(bone, label, c, axis, r, h, mat, n=24, bevel=0.45):
            emit(bone, label, pt(c), Vector(axis).to_track_quat("Z", "Y"), mat, "boss", (r, h, n), bevel)

        def link(bone, label, a, b, w, t, material, inset, radius):
            start, end = pt(a), pt(b)
            axis = end - start
            ori = axis.to_track_quat("Z", "Y")
            emit(
                bone,
                label,
                (end + start) * 0.5,
                ori,
                material,
                "casing",
                (w, t, axis.length * 1000 - inset),
                radius,
            )

        # Mirror the socket by flipping its symmetric transverse axis as well.
        orientation = Matrix.Diagonal((-sign, sign, -1)).to_quaternion()
        emit(hand, "Wrist bearing", wrist, Quaternion(), "steel", "ball", (33,))
        pin(hand, "Flex boot", (0, 0, 12), (0, 0, 1), 35, 12, "rubber", 40, 1.8)
        pin(hand, "Retaining ring", (0, 0, 17), (0, 0, 1), 36, 5, "steel", 40, 1)
        pin(hand, "Seal", (0, 0, 20), (0, 0, 1), 35, 2.5, "orange", 40)
        emit(
            hand,
            "Palm chassis",
            wrist,
            orientation,
            "black",
            "loft",
            ((30, -29, 24, 20), (43, -34, 15, 44), (54, -33, 6, 83), (53, -31, 4, 111), (47, -28, -6, 122)),
            2.5,
        )
        emit(
            hand,
            "Dorsal shield",
            wrist,
            orientation,
            "ivory",
            "loft",
            (
                (30, -34, -20, 25),
                (44, -44, -21, 51),
                (56, -45, -23, 91),
                (53, -42, -25, 111),
                (46, -37, -26, 118),
            ),
            2.1,
        )
        box(hand, "Instrument bezel", (0, -44, 68), (55, 4, 24), "black", 1.8)
        box(hand, "Instrument cover", (0, -46, 68), (49, 1.8, 19), "steel", 0.7)
        for k in range(5):
            box(
                hand, "Pressure gauge", (-16 + 8 * k, -47, 68), (4, 1.5, 10), "light" if k < 2 else "black", 0.6
            )
        for k in range(4):
            x = DIGITS[k][1]
            box(hand, "Knuckle ridge", (x, -43, 98), (17, 6, 22), "ivory", 2.6)
            pin(hand, "Knuckle port", (x, -46, 100), (0, 1, 0), 4, 2, "black")
            pin(hand, "Knuckle key", (x, -47, 100), (0, 1, 0), 2.5, 1, "steel", 6, 0.18)
            box(hand, "Palm traction", (x, 4, 75), (19, 12, 40), "rubber", 2.6)
        for k in (-1, 1):
            pin(hand, "Wrist swivel", (43 * k, -7, 52), (1, 0, 0), 13, 7, "steel")
            pin(hand, "Wrist axle", (47 * k, -7, 52), (1, 0, 0), 9, 3, "black")
            pin(hand, "Wrist lock", (49 * k, -7, 52), (1, 0, 0), 4, 2, "gold", 6)

        for name, nodes, width in _chains():
            thumb = name == "thumb"
            for j, (a, b) in enumerate(zip(nodes, nodes[1:])):
                bone = f"{name}.{j + 1:02d}{side}"
                w = width - j * 2
                if thumb:
                    emit(bone, "Opposition bearing", pt(a), Quaternion(), "steel", "ball", (w * 0.49,))
                    link(bone, "Thumb armour", a, b, w, w * 0.87, "ivory", 7, 5)
                    # The last two links oppose the finger pads across the palm.
                    if j:
                        ori = (pt(b) - pt(a)).to_track_quat("Z", "Y")
                        mid = tuple((x + y) * 0.5 for x, y in zip(a, b))
                        # Choose the local plate face most aligned with the palm.
                        axes = [ori @ Vector(v) for v in ((1, 0, 0), (0, 1, 0))]
                        k = int(abs(axes[1].y) > abs(axes[0].y))
                        depth = w * 0.87 if k else w
                        pin(bone, "Thumb seat", mid, axes[k], 6, depth + 1.5, "black")
                        pin(bone, "Thumb cap", mid, axes[k], 3.5, depth + 2.6, "steel", 6)
                    continue
                pin(bone, "Roller", a, (1, 0, 0), w * 0.49, w * 0.88, "rubber")
                pin(bone, "Bushing", a, (1, 0, 0), w * 0.37, w * 0.97, "steel")
                pin(bone, "Through bolt", a, (1, 0, 0), w * 0.22, w, "black", 6)
                if j == 0:
                    x, y, d = a
                    ymid = (y + b[1]) * 0.5
                    box(bone, "Metacarpal saddle", (x, ymid, d), (w - 1, b[1] - y + 11, 24), "black", 5)
                    box(bone, "Ceramic striker", (x, ymid, d + 13), (w, b[1] - y + 14, 16), "ivory", 6)
                    box(bone, "Impact seal", (x, ymid, d + 5), (w, b[1] - y + 13, 4), "orange", 1.7)
                    box(bone, "Flex pad", (x, ymid, d - 11), (w - 5, b[1] - y - 9, 6), "rubber", 2)
                elif j == 1:
                    link(bone, "Intermediate link", a, b, w - 1, 19, "steel", 5, 4)
                    x, y, d = a
                    box(
                        bone,
                        "Finger shield",
                        (x, (y + b[1]) * 0.5 + 9, (d + b[2]) * 0.5),
                        (w, 8, d - b[2] - 7),
                        "ivory",
                        3.5,
                    )
                else:
                    link(bone, "Tactile tip", a, b, w, 18, "rubber", -4, 5)
                    emit(bone, "Finger pad", pt(b), Quaternion(), "rubber", "ball", (8,))


def animate(arm):
    """Local joint controls use the actual edit bone axes, regardless of roll."""
    for side, sign in ((".R", 1), (".L", -1)):
        for digit, (name, nodes, _) in enumerate(_chains()):
            thumb = name == "thumb"
            direction = Vector((0, -1, 0) if thumb else (-sign, 0, 0))
            angles = (29, 38, 17) if thumb else (73, 67, 47)
            # Move the thumb out first and bring it in last when closing.
            offset = (6 if thumb else 3 - digit) + (2 if side == ".L" else 0)
            for j, angle in enumerate(angles, 1):
                pb = arm.pose.bones[f"{name}.{j:02d}{side}"]
                axis = pb.bone.matrix_local.to_3x3().transposed() @ direction
                pb.rotation_mode = "QUATERNION"
                open_fraction = 0.84 if thumb else 0.77 - 0.045 * digit
                for frame, amount in (
                    (1, 0.80),
                    (20, 1),
                    (34, 0.90),
                    (50, 1),
                    (66, 0.85),
                    (75 + offset, 0.90),
                    (90 + offset, 0),
                    (142, 0),
                    (161 - offset, 0.31),
                    (180, 0.24),
                    (192, 0.27),
                ):
                    pb.rotation_quaternion = Quaternion(axis, math.radians(angle) * amount * open_fraction)
                    pb.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=pb.name)
