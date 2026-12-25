"""Braided service looms with separate replaceable strain relief rings; encoder markings."""

from tooling import Y, Z, V, Quaternion, cos, sin, tau, rings, build_mesh


def loom(t, b, anchor, guide, exit, r):
    p, q, z = map(V, (anchor, guide, exit))

    def pos(a):
        return (1 - a) ** 2 * p + 2 * a * (1 - a) * q + a * a * z

    def axis(a):
        return ((q - p) * (1 - a) + (z - q) * a).normalized()

    def frame(a):
        tangent = axis(a)
        u = tangent.cross((q - p).cross(z - q)).normalized()
        return u, tangent.cross(u)

    pts = []
    for i in range(33):
        a = i / 32
        u, v = frame(a)
        pts.extend(pos(a) + r * (u * cos(j * tau / 32) + v * sin(j * tau / 32)) for j in range(32))
    t.part("Hose core", b, "rubber", pts, rings(32, 33))
    for end in (0, 1):
        for m, offset, width, k in [
            ("black", 0.02, 1.98, 1.57),
            ("gold", 0.057, 0.42, 1.61),
            ("steel", 0.083, 0.71, 1.42),
        ]:
            a = abs(end - offset)
            t.pad("Compression fitting", b, m, pos(a), axis(a), k * r, width * r, 0.45, 40)
    pitch = (p - q).length + (q - z).length
    for i in range(21):
        a = 0.117 + i * 0.766 / 20
        key = "strain relief", r, round(pitch, 3)
        if key not in t.cache:
            n, k = 40, 16
            pts = []
            faces = []
            for j in range(k):
                beta = tau * j / k
                R = (1.02 + 0.2 * cos(beta)) * r
                for h in range(n):
                    pts.append((R * cos(tau * h / n), R * sin(tau * h / n), sin(beta) * pitch * 0.014))
                    x = j * n + h
                    y = j * n + (h + 1) % n
                    faces.append((x, y, (y + n) % (k * n), (x + n) % (k * n)))
            t.cache[key] = build_mesh("Corrugated sleeve", pts, faces)
        t.obj("Strain relief", b, "black", pos(a), t.cache[key], Z.rotation_difference(axis(a)))


def build(t, s, side):
    for key, y, r, p, q, e in [
        ("neck", 0, 6, (6, 43, 1541), (5, 85, 1584), (0, 49, 1665)),
        ("neck", 0, 7, (-46, 13, 1540), (-81, 38, 1610), (-42, 33, 1668)),
        ("spine", 0, 8, (28, 88, 1060), (66, 125, 1141), (43, 100, 1268)),
        ("spine", 0, 9, (-77, 39, 1052), (-108, 78, 1144), (-76, 76, 1281)),
        ("chest", 0, 7, (-101, 66, 1326), (-145, 45, 1451), (-80, 88, 1523)),
        ("clavicle" + side, 0, 7, (-30, 84, 1521), (-69, 171, 1571), (-35, 233, 1500)),
        ("upper_arm" + side, 255, 6, (-32, 30, 1385), (-56, 51, 1319), (-32, 28, 1213)),
        ("forearm" + side, 255, 5, (-41, 20, 1104), (-56, 12, 1137), (-26, 2, 1172)),
        ("pelvis", 0, 8, (-33, 114, 973), (-89, 128, 1025), (-54, 66, 1061)),
        ("thigh" + side, 113, 8, (-49, 14, 880), (-91, 48, 886), (-32, 49, 931)),
        ("shin" + side, 113, 6, (20, 20, 194), (43, 50, 154), (23, 27, 105)),
        ("shin" + side, 113, 7, (-32, 27, 152), (-66, 33, 245), (-51, 22, 323)),
    ]:

        def pt(v):
            return v[0], (v[1] + y) * s, v[2]

        loom(t, key, pt(p), pt(q), pt(e), r)
    for key, x, y, z, r in [
        ("Auditory iris" + side, -13, 104, 1745, 41),
        ("Elbow race" + side, 0, 317, 1160, 42),
        ("pelvis", 0, 174, 960, 49),
        ("thigh" + side, 0, 162, 530, 42),
    ]:
        for i in range(20):
            a = tau * i / 20
            t.box(
                "Encoder slot",
                key,
                "gold" if i % 5 == 0 else "black",
                (x + r * cos(a), s * y, z + r * sin(a)),
                (4 if i % 5 == 0 else 2.7, 2.8, 1.75),
                0.31,
                Quaternion(Y, -a),
            )
