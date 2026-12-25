"""Two advances, a jab-cross, a bob under the counter-arm, a power cross and two retreats.

All axial strike coordinates here denote the face of the knuckles. The wrist
centre is offset by the closed fist length, not by a trial-and-error distance.
"""

from math import sqrt
from mathutils import Matrix, Vector as V
from motion import SIDES, rx, ry, rz, joint, frame_down, curve

STRIKES = ((42, 1, 0.045), (59, -1, 0.075), (127, -1, 0.11))
FIST = 0.151
STEPS = {
    1: ((0.225, 0.19, 6), (16, 26, 0.365, 0.177, 4), (160, 172, 0.03, 0.142, 7)),
    -1: ((-0.245, -0.19, -16), (26, 35, -0.125, -0.215, -20), (146, 159, -0.50, -0.236, -19)),
}


def _foot(f, s):
    initial, *moves = STEPS[s]
    x, y, angle = initial
    tip = lift = 0.0
    for start, end, tx, ty, target in moves:
        if f < start:
            break
        if f < end + 3:
            u = (f - start) / (end - start)
            advance = curve(u, (0, 0), (0.18, 0.04), (0.83, 0.947), (1, 1))
            x += (tx - x) * advance
            y += (ty - y) * advance
            angle += (target - angle) * advance
            tip = curve(u, (0, 0), (0.21, 8), (0.56, 1), (0.87, -6), (1, -4), (1.22, 0))
            lift = curve(u, (0, 0), (0.14, 0.009), (0.52, 0.048), (0.82, 0.014), (1, 0))
            break
        x, y, angle = tx, ty, target
    # Use the ball of the rear foot as the drive pivot and unwind on recovery.
    flat = rz(angle)
    swivel = 0
    if s < 0:
        drive = curve(f, (49, 0), (57, 0.82), (62, 1), (74, 0), (115, 0), (125, 0.84), (130, 1), (143, 0))
        tip += 19 * drive
        swivel = 13 * drive
    toe = flat @ rz(swivel)
    sole = toe @ ry(tip)
    pivot = V((0.14, 0, -0.048)) if tip >= 0 else V((-0.068, 0, -0.1))
    ankle = V((x, y, 0.1 + lift)) + flat @ pivot - sole @ pivot
    return ankle, sole, toe if tip >= 0 else sole


def pose(f, *, arrivals=None):
    def C(*k):
        return curve(f, *k)

    x = C(
        (1, -0.011),
        (9, 0.002),
        (17, -0.061),
        (26, 0.07),
        (30, 0.133),
        (36, 0.079),
        (42, 0.11),
        (45, 0.127),
        (51, 0.038),
        (59, 0.129),
        (62, 0.144),
        (70, 0.048),
        (80, 0.078),
        (87, 0.036),
        (95, -0.014),
        (104, 0.03),
        (114, 0.045),
        (119, 0.006),
        (127, 0.137),
        (130, 0.161),
        (140, 0.056),
        (148, 0.115),
        (159, -0.13),
        (165, -0.258),
        (174, -0.20),
        (185, -0.242),
        (192, -0.238),
    )
    y = C(
        (1, 0.002),
        (8, 0.027),
        (19, -0.087),
        (25, 0.012),
        (30, 0.084),
        (36, -0.024),
        (44, -0.073),
        (52, -0.038),
        (61, 0.044),
        (70, -0.037),
        (80, 0.041),
        (90, 0.062),
        (99, -0.085),
        (110, -0.022),
        (119, -0.075),
        (129, 0.061),
        (140, -0.033),
        (149, 0.069),
        (160, -0.056),
        (164, -0.118),
        (175, -0.016),
        (187, -0.057),
        (192, -0.053),
    )
    z = C(
        (1, 0.896),
        (8, 0.876),
        (16, 0.843),
        (21, 0.895),
        (27, 0.856),
        (31, 0.889),
        (36, 0.846),
        (43, 0.88),
        (52, 0.827),
        (61, 0.878),
        (69, 0.843),
        (77, 0.887),
        (83, 0.85),
        (91, 0.605),
        (96, 0.565),
        (100, 0.603),
        (109, 0.82),
        (113, 0.867),
        (120, 0.791),
        (130, 0.876),
        (138, 0.841),
        (148, 0.862),
        (153, 0.9),
        (159, 0.80),
        (165, 0.876),
        (173, 0.84),
        (181, 0.892),
        (188, 0.87),
        (192, 0.878),
    )
    yaw = C(
        (1, -15),
        (9, -24),
        (17, -11),
        (25, -27),
        (33, -8),
        (37, -16),
        (43, -43),
        (46, -45),
        (52, -25),
        (59, 29),
        (62, 33),
        (72, -23),
        (80, -14),
        (91, -26),
        (100, 7),
        (111, -18),
        (119, -37),
        (127, 28),
        (130, 34),
        (141, -23),
        (149, -12),
        (158, -26),
        (166, -16),
        (173, -21),
        (192, -14),
    )
    hyaw = C(
        (1, -9),
        (16, -6),
        (26, -16),
        (36, -9),
        (44, -22),
        (52, -13),
        (59, 16),
        (62, 19),
        (72, -12),
        (84, -7),
        (94, -19),
        (102, 1),
        (117, -20),
        (127, 17),
        (130, 21),
        (141, -11),
        (151, -8),
        (160, -17),
        (173, -8),
        (192, -9),
    )
    lean = C(
        (1, 5),
        (9, 8),
        (16, 4),
        (26, 7),
        (36, 4),
        (43, 9),
        (46, 10),
        (52, 3),
        (59, 10),
        (62, 11),
        (71, 3),
        (80, 5),
        (92, 33),
        (97, 35),
        (100, 32),
        (110, 7),
        (119, 4),
        (127, 10),
        (130, 12),
        (141, 3),
        (153, 1),
        (161, 6),
        (175, 5),
        (185, 7),
        (192, 5),
    )
    bob = C((79, 0), (91, 1), (100, 1), (112, 0))
    roll = y * 40 + C((80, 0), (88, -8), (99, 10), (110, 0))
    hiprot = rz(hyaw) @ rx(y * 20)
    back = ry(lean * 0.88) @ rz((yaw + hyaw) / 2) @ rx(roll)
    chest = ry(lean) @ rz(yaw) @ rx(roll)
    feet = {s: _foot(f, s) for _, s in SIDES}
    for _, s in SIDES:
        q = feet[s][0] - hiprot @ V((0, s * 0.113, 0))
        z = min(z, q.z + sqrt(0.856**2 - (q.x - x) ** 2 - (q.y - y) ** 2))
    hip = V((x, y, z))
    waist = hip + hiprot @ V((0, 0, 0.115))
    ribs = waist + back @ V((0, 0, 0.19))
    n = ribs + chest @ V((0, 0, 0.295))
    gaze = (
        rz(
            C(
                (1, -6),
                (19, -10),
                (41, -3),
                (65, -10),
                (80, -3),
                (90, 4),
                (102, -14),
                (114, -5),
                (130, -9),
                (165, -4),
                (192, -7),
            )
        )
        @ ry(6 + lean * 0.3 - 24 * bob)
        @ rx(roll * 0.4 - 0.032)
    )
    neck = ry(lean + 4 - 20 * bob) @ rz(yaw * 0.4)
    result = {
        "root": (V((x, 0, 0)), Matrix.Identity(3)),
        "pelvis": (hip, hiprot),
        "spine": (waist, back),
        "chest": (ribs, chest),
        "neck": (n, neck),
        "head": (n + neck @ V((0, 0, 0.08)), gaze),
    }
    for side, s in SIDES:
        ankle, sole, toe = feet[s]
        h = hip + hiprot @ V((0, s * 0.113, 0))
        knee, _ = joint(h, ankle, V((1, s * (0.23 + 0.40 * bob), 0)), 0.43, 0.43)
        lateral = toe @ V((0, 1, 0))
        result["thigh" + side] = h, frame_down(knee - h, lateral)
        result["shin" + side] = knee, frame_down(ankle - knee, lateral)
        result["foot" + side] = ankle, sole
        result["toe" + side] = ankle + sole @ V((0.14, 0, -0.048)), toe
        hit, _, travel = min((h for h in STRIKES if s == h[1]), key=lambda h: abs(f - h[0]))
        t = f - hit
        launch = curve(t, (-8, 0), (-5, 0.15), (0, 1), (4, 1), (15, 0))
        cl = ribs + chest @ V((0, s * 0.045, 0.215))
        clav = chest @ rx(s * (4 + launch * 6 + 3 * bob))
        shoulder = cl + clav @ V((0, s * 0.21, 0))
        # The non-striking hand follows the head into the roll. Hold elbows
        # closer to the ribs as the hips drop below the sweeping arm.
        if s > 0:
            gx = C(
                (1, 0.392),
                (16, 0.344),
                (27, 0.422),
                (37, 0.31),
                (50, 0.335),
                (60, 0.194),
                (72, 0.365),
                (85, 0.361),
                (95, 0.27),
                (109, 0.38),
                (120, 0.426),
                (130, 0.228),
                (145, 0.366),
                (157, 0.409),
                (178, 0.345),
                (192, 0.387),
            )
            gy = C(
                (1, 0.16),
                (24, 0.146),
                (45, 0.115),
                (60, 0.203),
                (80, 0.145),
                (95, 0.20),
                (115, 0.12),
                (130, 0.192),
                (155, 0.126),
                (192, 0.145),
            )
            gz = C(
                (1, 0.504),
                (17, 0.557),
                (30, 0.509),
                (38, 0.553),
                (54, 0.554),
                (60, 0.541),
                (80, 0.565),
                (99, 0.544),
                (123, 0.551),
                (140, 0.527),
                (156, 0.573),
                (184, 0.506),
                (192, 0.525),
            )
        else:
            gx = C(
                (1, 0.25),
                (19, 0.293),
                (27, 0.243),
                (40, 0.225),
                (52, 0.162),
                (66, 0.294),
                (78, 0.28),
                (96, 0.208),
                (112, 0.262),
                (119, 0.144),
                (135, 0.21),
                (149, 0.294),
                (166, 0.261),
                (192, 0.25),
            )
            gy = C(
                (1, -0.225),
                (18, -0.182),
                (40, -0.177),
                (52, -0.264),
                (65, -0.224),
                (78, -0.181),
                (91, -0.224),
                (105, -0.174),
                (119, -0.27),
                (135, -0.211),
                (155, -0.195),
                (192, -0.223),
            )
            gz = C(
                (1, 0.497),
                (18, 0.559),
                (27, 0.505),
                (43, 0.576),
                (52, 0.471),
                (66, 0.504),
                (76, 0.564),
                (94, 0.507),
                (111, 0.568),
                (119, 0.463),
                (138, 0.535),
                (151, 0.563),
                (171, 0.505),
                (192, 0.518),
            )
        guard = hip + V((gx + 0.218 * bob, gy - 0.07 * roll / 10 * bob, gz - 0.104 * bob))
        attack = curve(
            t, (-7, 0), (-5, 0.109), (-3, 0.363), (-1, 0.825), (0, 1), (4, 1), (7, 0.49), (10, 0.11), (14, 0)
        )
        # At the target the two hands have parallel contact normals.
        depth = curve(t, (-1, 0), (0, 0), (1, 0.52), (2, 0.875), (3, 1), (4, 0.76), (5, 0.12), (6, 0))
        target = V((1 - FIST + travel * depth, -0.045 if s > 0 else -0.12, 1.44))
        # At the instant of first contact, follow any residual sled displacement
        # left by the previous hit. The commanded follow-through is unchanged.
        if arrivals is not None and f == hit:
            target.x += arrivals[hit]
        wrist = guard.lerp(target, attack)
        pole = V((-0.43, s * (0.51 + 0.15 * bob), -1))
        elbow, wrist = joint(shoulder, wrist, pole, 0.32, 0.29)
        armrot = frame_down(elbow - shoulder, (wrist - elbow).cross(elbow - shoulder).normalized())
        turn = curve(t, (-8, 0), (-4, 14), (-1, 83), (0, 90), (5, 90), (10, 17), (14, 0))
        handrot = frame_down(wrist - elbow, V((0, 1, 0))) @ rz(-s * turn)
        square = frame_down(V((1, 0, 0)), V((0, 1, 0))) @ rz(-s * 90)
        lock = curve(t, (-4, 0), (0, 1), (5, 1), (11, 0))
        hand = handrot.to_quaternion().slerp(square.to_quaternion(), lock).to_matrix()
        result["clavicle" + side] = cl, clav
        result["upper_arm" + side] = shoulder, armrot
        result["forearm" + side] = elbow, handrot
        result["hand" + side] = wrist, hand
    return result
