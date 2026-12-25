"""24 Hz whole-body choreography, in metres. +X is downstage, +Z is vertical."""

import bpy
from math import sin, cos, sqrt, radians
from mathutils import Vector as V, Matrix

SIDES = ((".R", -1), (".L", 1))
REST = {
    "root": ((0, 0, 0), (0, 0, 0.14), None),
    "pelvis": ((0, 0, 0.96), (0, 0, 1.075), "root"),
    "spine": ((0, 0, 1.075), (0, 0, 1.265), "pelvis"),
    "chest": ((0, 0, 1.265), (0, 0, 1.56), "spine"),
    "neck": ((0, 0, 1.56), (0, 0, 1.64), "chest"),
    "head": ((0, 0, 1.64), (0, 0, 1.875), "neck"),
}
for side, sign in SIDES:
    y, k = sign * 0.255, sign * 0.113
    REST.update(
        {
            "clavicle" + side: ((0, sign * 0.045, 1.48), (0, y, 1.48), "chest"),
            "upper_arm" + side: ((0, y, 1.48), (0, y, 1.16), "clavicle" + side),
            "forearm" + side: ((0, y, 1.16), (0, y, 0.87), "upper_arm" + side),
            "hand" + side: ((0, y, 0.87), (0, y, 0.719), "forearm" + side),
            "thigh" + side: ((0, k, 0.96), (0, k, 0.53), "pelvis"),
            "shin" + side: ((0, k, 0.53), (0, k, 0.10), "thigh" + side),
            "foot" + side: ((0, k, 0.10), (0.14, k, 0.052), "shin" + side),
            "toe" + side: ((0.14, k, 0.052), (0.225, k, 0.052), "foot" + side),
        }
    )


def create_rig(extra=None):
    data = bpy.data.armatures.new("07 · Articulation")
    arm = bpy.data.objects.new("07 · Rig", data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    arm.show_in_front = True
    data.display_type = "OCTAHEDRAL"
    bpy.ops.object.mode_set(mode="EDIT")
    definitions = {**REST, **(extra or {})}
    for name, (h, t, _) in definitions.items():
        b = data.edit_bones.new(name)
        b.head, b.tail = h, t
    for name, (h, t, p) in definitions.items():
        if p:
            b = data.edit_bones[name]
            b.parent = data.edit_bones[p]
            b.use_connect = name in REST and (b.head - b.parent.tail).length < 0.00001
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def rx(a):
    return Matrix.Rotation(radians(a), 3, "X")


def ry(a):
    return Matrix.Rotation(radians(a), 3, "Y")


def rz(a):
    return Matrix.Rotation(radians(a), 3, "Z")


def curve(f, *keys):
    """Time-aware cubic interpolation, horizontal tangent at local extrema."""
    if f <= keys[0][0]:
        return keys[0][1]
    if f >= keys[-1][0]:
        return keys[-1][1]

    def tangent(i):
        if not 0 < i < len(keys) - 1:
            return 0
        x, y = keys[i]
        a = (y - keys[i - 1][1]) / (x - keys[i - 1][0])
        b = (keys[i + 1][1] - y) / (keys[i + 1][0] - x)
        return 2 * a * b / (a + b) if a * b > 0 else 0

    for i, (x, y) in enumerate(keys[:-1]):
        x2, y2 = keys[i + 1]
        if f <= x2:
            d = x2 - x
            t = (f - x) / d
            return (
                y
                + (y2 - y) * (3 - 2 * t) * t * t
                + d * t * (1 - t) * ((1 - t) * tangent(i) - t * tangent(i + 1))
            )


def frame_down(direction, lateral):
    z = -direction.normalized()
    x = lateral.cross(z).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def joint(a, b, pole, first, second):
    axis = (b - a).normalized()
    d = min((b - a).length, first + second - 0.001)
    along = (first * first - second * second + d * d) / (2 * d)
    bend = (pole - axis * pole.dot(axis)).normalized()
    return a + along * axis + sqrt(max(0, first * first - along * along)) * bend, a + d * axis


def foot(f, s):
    """Heel roll on landing, independent toe hinge on liftoff, fixed ball pivot."""
    if s < 0:
        marks = ((18, -1.52, 0.132, -5), (34, -0.97, 0.117, -4), (66, -0.245, 0.19, -16))
    else:
        marks = ((18, -1.43, 0.132, 5), (50, -0.595, 0.124, 4), (78, 0.225, 0.19, 6))
    x, y, yaw = marks[0][1:]
    pitch = lift = 0.0
    for j, (end, x1, y1, yaw1) in enumerate(marks[1:]):
        start = (18, 50)[j] if s < 0 else (34, 65)[j]
        if f < start:
            break
        if f < end + 3:
            u = (f - start) / (end - start)
            p = curve(u, (0, 0), (0.18, 0.025), (0.76, 0.86), (1, 1))
            x, y, yaw = x + (x1 - x) * p, y + (y1 - y) * p, yaw + (yaw1 - yaw) * p
            pitch = curve(u, (0, 0), (0.22, 25), (0.5, 14), (0.88, -9), (1, -6), (1.18, 0))
            lift = curve(u, (0, 0), (0.22, 0.018), (0.51, 0.078), (0.80, 0.04), (1, 0))
            break
        x, y, yaw = x1, y1, yaw1
    if s < 0:
        pitch += curve(f, (110, 0), (119, 14), (124, 18), (141, 0))
        yaw += curve(f, (110, 0), (120, 10), (124, 11), (141, 0))
    flat = rz(yaw)
    rot = flat @ ry(pitch)
    pivot = V((0.14, 0, -0.048)) if pitch >= 0 else V((-0.068, 0, -0.10))
    fixed = rz(-16) if s < 0 and f >= 110 else flat
    ankle = V((x, s * y, 0.10 + lift)) + fixed @ pivot - rot @ pivot
    return ankle, rot, flat if pitch >= 0 else rot


def pose(f):
    """Map rest bone names to (posed head, rotation relative to rest axes)."""

    def C(*k):
        return curve(f, *k)

    x = C(
        (1, -1.48),
        (15, -1.49),
        (24, -1.405),
        (34, -1.191),
        (50, -0.79),
        (66, -0.421),
        (78, -0.074),
        (91, 0.007),
        (111, -0.072),
        (120, 0.075),
        (123, 0.108),
        (136, -0.029),
        (154, -0.003),
        (192, -0.011),
    )
    y = C(
        (1, 0.0),
        (14, 0.01),
        (24, 0.063),
        (34, 0.007),
        (41, -0.065),
        (50, -0.005),
        (58, 0.063),
        (66, 0.012),
        (71, -0.064),
        (78, -0.015),
        (86, 0.038),
        (100, 0.005),
        (110, -0.042),
        (122, 0.022),
        (136, -0.024),
        (153, 0.011),
        (192, 0.002),
    )
    z = C(
        (1, 0.926),
        (12, 0.932),
        (19, 0.902),
        (26, 0.93),
        (35, 0.898),
        (42, 0.93),
        (51, 0.893),
        (58, 0.931),
        (67, 0.899),
        (72, 0.919),
        (80, 0.883),
        (91, 0.904),
        (102, 0.891),
        (111, 0.848),
        (119, 0.886),
        (123, 0.889),
        (134, 0.862),
        (154, 0.896),
        (171, 0.886),
        (192, 0.896),
    )
    gait = C((1, 0), (18, -0.3), (34, 1), (50, -1), (66, 1), (78, -1), (92, 0))
    wind = C(
        (73, 0),
        (90, -14),
        (101, -18),
        (112, -36),
        (120, 30),
        (123, 38),
        (128, 19),
        (138, -23),
        (148, -14),
        (164, -17),
        (192, -15),
    )
    hyaw = 6 * gait + C((74, 0), (89, -9), (109, -19), (118, 14), (123, 21), (137, -10), (157, -8), (192, -9))
    lean = C(
        (1, 1), (19, 4), (70, 3), (83, 6), (95, 4), (110, 3), (119, 11), (123, 13), (134, 5), (155, 4), (192, 5)
    )
    roll = y * 40
    hiprot = rz(hyaw) @ rx(roll * 0.5)
    back = ry(lean * 0.88) @ rz((hyaw + wind - 8 * gait) / 2) @ rx(roll)
    chest = ry(lean) @ rz(wind - 8 * gait) @ rx(roll)
    feet = {s: foot(f, s) for _, s in SIDES}
    for _, s in SIDES:
        a = feet[s][0] - hiprot @ V((0, 0.113 * s, 0))
        z = min(z, a.z + sqrt(0.856**2 - (a.x - x) ** 2 - (a.y - y) ** 2))
    hip = V((x, y, z))
    waist = hip + hiprot @ V((0, 0, 0.115))
    ribs = waist + back @ V((0, 0, 0.19))
    n = ribs + chest @ V((0, 0, 0.295))
    gaze = rz(C((1, -5), (16, -2), (76, -6), (110, -10), (122, -4), (142, -9), (192, -6))) @ ry(6 + lean * 0.3)
    neck = ry(lean + 4) @ rz(wind * 0.4)
    result = {
        "root": (V((x, 0, 0)), Matrix.Identity(3)),
        "pelvis": (hip, hiprot),
        "spine": (waist, back),
        "chest": (ribs, chest),
        "neck": (n, neck),
        "head": (n + neck @ V((0, 0, 0.08)), gaze),
    }
    for side, s in SIDES:
        ankle, footrot, toerot = feet[s]
        h = hip + hiprot @ V((0, s * 0.113, 0))
        knee, _ = joint(h, ankle, V((1, s * 0.23, 0)), 0.43, 0.43)
        lateral = toerot @ V((0, 1, 0))
        result["thigh" + side] = h, frame_down(knee - h, lateral)
        result["shin" + side] = knee, frame_down(ankle - knee, lateral)
        result["foot" + side] = ankle, footrot
        result["toe" + side] = ankle + footrot @ V((0.14, 0, -0.048)), toerot
        cl = ribs + chest @ V((0, s * 0.045, 0.215))
        shrug = C((72, 0), (90, 5), (110, 4), (120, 10 if s < 0 else 6), (125, 9), (143, 5), (192, 4))
        clav = chest @ rx(s * shrug)
        if s < 0:
            clav = clav @ rz(C((116, 0), (120, -8), (123, -0.8), (127, 0)))
        shoulder = cl + clav @ V((0, s * 0.21, 0))
        swing = -s * gait * 19
        walking = shoulder + V(
            (
                -0.32 * sin(radians(swing)) - 0.29 * sin(radians(swing - 18)),
                s * 0.045,
                -0.32 * cos(radians(swing)) - 0.29 * cos(radians(swing - 18)),
            )
        )
        if s < 0:
            guard = V(
                (
                    C(
                        (76, 0.23),
                        (93, 0.265),
                        (103, 0.235),
                        (112, 0.054),
                        (115, 0.153),
                        (118, 0.547),
                        (120, 0.849),
                        (123, 0.949),
                        (125, 0.911),
                        (130, 0.495),
                        (138, 0.204),
                        (151, 0.252),
                        (192, 0.239),
                    ),
                    C(
                        (77, -0.228),
                        (100, -0.207),
                        (112, -0.309),
                        (120, -0.12),
                        (124, -0.12),
                        (134, -0.243),
                        (150, -0.213),
                        (192, -0.223),
                    ),
                    C(
                        (77, 1.33),
                        (94, 1.44),
                        (112, 1.315),
                        (116, 1.377),
                        (120, 1.44),
                        (124, 1.44),
                        (137, 1.335),
                        (151, 1.428),
                        (192, 1.393),
                    ),
                )
            )
            turn = C((110, 0), (115, 15), (119, 86), (121, 90), (125, 90), (131, 31), (139, 0))
        else:
            guard = V(
                (
                    C(
                        (75, 0.354),
                        (96, 0.408),
                        (111, 0.429),
                        (121, 0.239),
                        (137, 0.41),
                        (158, 0.375),
                        (192, 0.381),
                    ),
                    C((78, 0.181), (110, 0.127), (121, 0.225), (140, 0.152), (192, 0.162)),
                    C((74, 1.33), (93, 1.456), (111, 1.392), (121, 1.413), (139, 1.426), (192, 1.4)),
                )
            )
            turn = 0.0
        blend = C((69 if s > 0 else 73, 0), (89 if s > 0 else 94, 1))
        wrist = walking.lerp(guard, blend)
        pole = V((-1, s * 0.31, -0.22)).lerp(V((-0.43, s * 0.51, -1)), blend)
        elbow, wrist = joint(shoulder, wrist, pole, 0.32, 0.29)
        axis = (wrist - elbow).cross(elbow - shoulder).normalized()
        armrot = frame_down(elbow - shoulder, axis)
        wr = frame_down(wrist - elbow, V((0, 1, 0))) @ rz(turn)
        hand = wr
        if s < 0:
            # Square the contact patch to the target throughout compression.
            square = frame_down(V((1, 0, 0)), V((0, 1, 0))) @ rz(90)
            lock = C((116, 0), (120, 1), (126, 1), (132, 0))
            hand = wr.to_quaternion().slerp(square.to_quaternion(), lock).to_matrix()
        result["clavicle" + side] = cl, clav
        result["upper_arm" + side] = shoulder, armrot
        result["forearm" + side] = elbow, wr
        result["hand" + side] = wrist, hand
    return result


def animate(arm):
    """Bake parent-relative rotations only. Preserve rest lengths and optional child controls."""
    local = {n: arm.data.bones[n].matrix_local.copy() for n in REST}
    prev = {}
    for f in range(1, 193):
        world = {}
        for name, (pos, rot) in pose(f).items():
            p = REST[name][2]
            b = arm.pose.bones[name]
            m = (rot @ local[name].to_3x3()).to_4x4()
            m.translation = pos
            world[name] = m
            basis = local[name].inverted()
            if p:
                basis = basis @ local[p] @ world[p].inverted()
            basis = basis @ m
            q = basis.to_quaternion()
            if name in prev:
                q.make_compatible(prev[name])
            prev[name] = q.copy()
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=f, group=name)
            if name in ("root", "pelvis"):
                b.location = basis.translation
                b.keyframe_insert("location", frame=f, group=name)
    arm.animation_data.action.name = "07 · Approach / Cross / Recover"
    bpy.context.scene.frame_set(1)
