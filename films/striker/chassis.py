"""M07 shoulder girdle, breastplate, optical assembly and transmission."""

import math
from tooling import X, Y, Z, V, Quaternion, Tools, radians, sin, cos, tau
import motion


class Machine(Tools):
    def __init__(self, bind, mats):
        super().__init__(bind, mats)
        self.extra = {}
        self.panels = {}
        self.cylinders = []
        self.helmet()
        self.trunk()
        for side, s in motion.SIDES:
            self.side = side
            self.s = s
            self.acoustic()
            self.cuirass()
            self.power()
            self.arm()
            import lineset

            lineset.build(self, s, side)

    def hinge(self, b, name, a, axis, gain, drive="heat", delay=0):
        a = V(a) * 0.001
        v = V(axis).normalized()
        self.extra[name] = (a, a + v * 0.024, b)
        self.panels[name] = (v, gain, drive, delay)
        return name

    def piston(self, name, a, b, start, end, R):
        u = V(start)
        v = V(end)
        d = (v - u).normalized()
        m = name + ".body" + self.side
        n = name + ".rod" + self.side
        self.extra[m] = (u * 0.001, u.lerp(v, 0.51) * 0.001, a)
        self.extra[n] = (v * 0.001, v.lerp(u, 0.49) * 0.001, b)
        self.cylinders.append((m, n))
        for key, src in ((m, u), (n, v)):
            self.ball("Pivot socket", key, "black", src, 1.32 * R, 20)
            self.pad("Clevis", key, "steel", src, Y, R * 0.95, 3.04 * R, 0.65, 24)
            self.bolt(key, src + Y * (self.s * R * 1.55), Y * self.s, 0.46 * R)
        for key, mat, p, q, r in [
            (m, "black", 0, 0.49, 1),
            (m, "steel", 0.14, 0.38, 1.03),
            (m, "gold", 0.445, 0.488, 1.032),
            (m, "carbon", 0.49, 0.545, 1.12),
            (m, "rubber", 0.54, 0.567, 0.94),
            (n, "steel", 0.30, 0.98, 0.68),
            (n, "gold", 0.807, 0.856, 0.85),
            (n, "carbon", 0.855, 0.994, 1),
        ]:
            self.tube("Linear actuator", key, mat, u.lerp(v, p), u.lerp(v, q), R * r, 0.38, 24)
        for i in range(4):
            self.pad("Gaiter", m, "rubber", u.lerp(v, 0.061 + 0.021 * i), d, R * 1.13, R * 0.21, 0.35, 24)

    def vanes(self, b, name, c, axis, along, normal, count, step, length, mat="carbon", gain=31):
        c = V(c)
        v = V(axis).normalized()
        u = V(along).normalized()
        d = V(normal).normalized()

        def plate(key, label, mat, p, w, h, t):
            pts = [p + v * (i * w * 0.5) + u * (j * h * 0.5) for i, j in [(1, 1), (-1, 1), (-1, -1), (1, -1)]]
            self.panel(label, key, mat, pts, -d * t, 0.38)

        plate(b, "Cooling well", "rubber", c - d * 0.6, length + 4, count * step + 3, 4)
        for i in range(count):
            p = c + u * ((i - (count - 1) * 0.5) * step)
            key = self.hinge(b, name + ".%02d" % i + self.side, p, v, gain, "heat", i)
            plate(key, "Louver", mat, p + d * 0.7, length, 0.64 * step, 1.65)
            plate(key, "Fin lip", "steel", p + d * 0.95 + u * (0.268 * step), length - 3, 0.083 * step, 0.34)
            for j in (-1, 1):
                self.pad("Axle", key, "carbon", p + v * j * (length * 0.5), v, 0.19 * step, 2.5, 0.15, 12)

    def animate(self, arm):
        table = {
            k: b.matrix_local.to_quaternion().inverted() for k, b in arm.data.bones.items() if k in self.extra
        }
        for name, (v, gain, drive, delay) in self.panels.items():
            pb = arm.pose.bones[name]
            pb.rotation_mode = "QUATERNION"
            axis = table[name] @ v
            keys = {
                "heat": [(1, 0), (65, 0.15), (96, 0.25), (114, 0.11), (124, 1), (144, 0.75), (188, 0.06)],
                "flex": [
                    (1, 0),
                    (35, 0.17),
                    (50, -0.12),
                    (78, 0.12),
                    (95, 0.59),
                    (111, 0.1),
                    (121, 1),
                    (133, 0.28),
                    (155, 0.6),
                    (192, 0.48),
                ],
                "eye": [
                    (1, 0.05),
                    (12, 0.85),
                    (19, 0.25),
                    (101, 0.4),
                    (112, 0.88),
                    (122, 0.02),
                    (144, 0.69),
                    (175, 0.22),
                    (192, 0.3),
                ],
                "rotate": [(1, 0), (36, 0.15), (67, 0.33), (90, 0.5), (119, 0.7), (145, 0.89), (192, 1)],
            }[drive]
            for f, k in keys:
                pb.rotation_quaternion = Quaternion(axis, radians(gain * k))
                pb.keyframe_insert("rotation_quaternion", frame=f + delay, group=name)
        for f in range(1, 193):
            pose = motion.pose(f)

            def anchor(n):
                h, _, p = self.extra[n]
                o, r = pose[p]
                return o + r @ (h - V(motion.REST[p][0]))

            for a, b in self.cylinders:
                for name, other in [(a, b), (b, a)]:
                    u, _, p = self.extra[name]
                    v = self.extra[other][0]
                    d = pose[p][1].transposed() @ (anchor(other) - anchor(name))
                    rot = table[name]
                    pb = arm.pose.bones[name]
                    pb.rotation_mode = "QUATERNION"
                    pb.rotation_quaternion = (rot @ (v - u)).rotation_difference(rot @ d)
                    pb.keyframe_insert("rotation_quaternion", frame=f, group=name)
                    pb.scale.y = max(0.70, min(1.42, d.length / (v - u).length))
                    pb.keyframe_insert("scale", frame=f, group=name)

    def helmet(self):
        b = "head"
        self.loft(
            "Cranium",
            b,
            "black",
            0,
            [
                (1640, 67, 49, 4),
                (1673, 88, 65, 7),
                (1710, 113, 84, 0),
                (1763, 121, 89, -2),
                (1810, 107, 78, -5),
                (1851, 68, 59, -11),
                (1860, 29, 30, -13),
            ],
            0.91,
            64,
        )
        self.loft(
            "Optical glass",
            b,
            "glass",
            0,
            [
                (1665, 48, 35, 64),
                (1684, 72, 60, 48),
                (1724, 102, 85, 28),
                (1762, 108, 90, 23),
                (1796, 100, 87, 24),
                (1825, 72, 69, 27),
                (1843, 35, 31, 27),
            ],
            0.86,
            80,
            2,
        )
        # Swept optical light guide on a curved black lens.
        for name, mat, x, h in [("Lens recess", "black", 132.2, 6.5), ("Optical slit", "light", 133.8, 2.34)]:
            v = []
            for j in range(49):
                a = (j - 24) * 1.03 / 24
                p = V(
                    (
                        x - 108 * (1 - cos(a) ** 0.86),
                        90 * math.copysign(abs(sin(a)) ** 0.86, sin(a)),
                        1747 + 3.4 * abs(sin(a)) ** 4,
                    )
                )
                z = Z * h * (1 - 0.71 * (abs(j - 24) / 24) ** 6)
                v += [p - z, p + z, p + z - X * 7, p - z - X * 7]
            from tooling import rings

            self.part(name, b, mat, v, rings(4, 49), 0.52)
        self.loft(
            "Ceramic crown",
            b,
            "ivory",
            0,
            [
                (1782, 108, 86, -9, 36),
                (1810, 108, 86, -9, 28),
                (1841, 88, 72, -9, 17),
                (1862, 57, 50, -12, 6),
                (1868, 31, 32, -11, 3),
            ],
            0.89,
            64,
            2,
        )
        # Narrow crest, laid over the lens and curving back towards the rear sockets.
        for mat, dz, w in [("rubber", -2, 2), ("ivory", 1, 0)]:
            pts = []
            for x, z, h in [
                (113, 1798, 26),
                (108, 1813, 31),
                (80, 1843, 36),
                (38, 1865, 41),
                (-12, 1870, 40),
                (-58, 1863, 37),
                (-94, 1842, 30),
                (-115, 1812, 24),
            ]:
                for s, k in [(-1, -5), (1, -5), (1, 1), (-1, 1)]:
                    pts.append((x, s * (h + w), z + k + dz))
            self.part("Dorsal inlay", b, mat, pts, rings(4, 8), 1.1)
        self.loft(
            "Occipital shroud",
            b,
            "ivory",
            0,
            [(1714, 19, 47, -95), (1743, 32, 76, -91), (1799, 46, 81, -75), (1822, 37, 68, -65)],
            0.73,
            40,
        )
        self.box("Rear diagnostic", b, "black", (-123, 0, 1758), (8, 61, 26), 3)
        self.box("Rear tag", b, "orange", (-127.2, 0, 1758), (1.7, 43, 10), 0.62)
        for i in range(9):
            self.box("Serial", b, "mark", (-128.2, -17 + 3 * i, 1758), (0.7, 1 + (i % 2) * 0.6, 6), 0.1)
        b = self.hinge(b, "Mandible", (0, 0, 1710), Y, 3, "flex")
        self.loft(
            "Chin",
            b,
            "ivory",
            0,
            [(1630, 25, 22, 72), (1640, 42, 36, 70), (1663, 46, 43, 70), (1672, 29, 32, 82)],
            0.64,
            40,
            2.8,
        )
        for s in (-1, 1):
            self.panel(
                "Cheekbone",
                b,
                "ivory",
                [
                    (x, s * (78 - 0.24 * x), z)
                    for x, z in [(-12, 1714), (12, 1725), (80, 1697), (106, 1664), (91, 1641), (13, 1673)]
                ],
                (0, -s * 16, 0),
                3.2,
            )
            self.panel(
                "Temple joint",
                b,
                "carbon",
                [(x, s * (79 - 0.24 * x), z) for x, z in [(32, 1699), (64, 1686), (75, 1665), (42, 1681)]],
                (0, -s * 5, 0),
                1,
            )
            for x, z in [(15, 1705), (27, 1684), (87, 1660)]:
                self.bolt(b, (x, s * (78 - 0.24 * x), z), (0.24, s, 0), 2.65)
        self.box("Chin gasket", b, "rubber", (105, 0, 1639), (10, 38, 4), 1)

    def acoustic(self):
        s = self.s
        b = "head"
        self.hub(b, (-13, s * 94, 1745), s * Y, 47, "steel")
        g = self.hinge(b, "Auditory iris" + self.side, (-13, s * 96, 1745), s * Y, 230, "rotate")
        for j in range(10):
            a = j * tau / 10
            p = V((-13 + 17.5 * cos(a), s * 113, 1745 + 17.5 * sin(a)))
            self.box("Receiver grille", g, "black", p, (4, 2.2, 1.85), 0.42, Quaternion(Y, -a))
        self.pad("Transducer", g, "gold", (-13, s * 115, 1745), Y, 7, 1.8, 0.4)
        self.pad("Transducer", g, "black", (-13, s * 116, 1745), Y, 4, 1.3, 0.3)
        key = self.hinge(b, "Brow" + self.side, (65, 66 * s, 1811), s * Y, 6, "eye")
        self.panel(
            "Brow armor",
            key,
            "ivory",
            [
                (x, s * (92 - 0.0028 * x * x), z)
                for x, z in [(-39, 1795), (2, 1802), (70, 1793), (95, 1808), (49, 1834), (-22, 1829)]
            ],
            (0, -s * 19, 0),
            2.8,
        )
        for x, z in [(1, 1820), (73, 1807), (-35, 1811)]:
            self.bolt(key, (x, s * (92 - 0.0028 * x * x), z), s * Y, 2.5)
        self.piston("Sternomastoid", "chest", "head", (64, 64 * s, 1510), (38, 45 * s, 1668), 10)
        self.piston("Nape", "chest", "head", (-86, 80 * s, 1518), (-56, 48 * s, 1705), 12)

    def trunk(self):
        b = "neck"
        self.ball("Cervical", b, "black", (0, 0, 1630), 53)
        self.pad("Cervical post", b, "steel", (0, 0, 1598), Z, 38, 152)
        for j in range(12):
            self.pad(
                "Flex collar",
                b,
                "rubber" if j % 3 else "carbon",
                (0, 0, 1553 + 8 * j),
                Z,
                46 + 3 * cos(j),
                6.5,
                1.6,
            )
        b = "chest"
        self.loft(
            "Thoracic chassis",
            b,
            "black",
            0,
            [
                (1231, 82, 96, 0),
                (1284, 110, 135, 0),
                (1394, 117, 169, 0),
                (1479, 108, 169, 0),
                (1518, 87, 127, 0),
                (1534, 68, 93, 0),
            ],
            0.8,
        )
        self.pad("Shoulder yoke", b, "carbon", (0, 0, 1480), Y, 56, 485, 2, 48)
        self.pad("Neck race", b, "steel", (0, 0, 1529), Z, 83, 21, 2)
        self.pad("Neck race", b, "black", (0, 0, 1542), Z, 76, 10, 1)
        for i in range(5):
            self.box("Backplane", b, "carbon", (-119, 0, 1310 + i * 41), (26, 50, 35), 6)
            self.box("Spine window", b, "rubber", (-133, 0, 1310 + i * 41), (5, 32, 19), 2)
            self.box("Indicator", b, "light" if i == 4 else "gold", (-136, 0, 1310 + i * 41), (1, 16, 3), 0.4)
        b = "spine"
        self.loft(
            "Obliques",
            b,
            "rubber",
            0,
            [(1015, 69, 87, 0), (1103, 74, 93, 0), (1206, 83, 109, 0), (1293, 87, 118, 0)],
            0.74,
        )
        for j in range(5):
            z = 1054 + 47 * j
            rx = 79 + j * 4
            ry = 88 + j * 8
            self.loft(
                "Plastron %d" % j,
                b,
                "black" if j % 2 else "carbon",
                0,
                [
                    (z, rx - 7, ry - 7, 0, -15),
                    (z + 9, rx, ry, 0, -12),
                    (z + 44, rx + 2, ry + 8, 0, -6),
                    (z + 50, rx - 1, ry + 6, 0, -4),
                ],
                0.72,
                40,
                1.6,
            )
            self.box("Floating vertebra", b, "steel", (-rx, 0, z + 31), (31, 53, 32), 6)
            for s in (-1, 1):
                self.bolt(b, (-rx - 15, s * 12, z + 31), -X, 4)
                self.bolt(b, (rx, s * 15, z + 9), X, 3)
        b = "pelvis"
        self.loft(
            "Hip block",
            b,
            "black",
            0,
            [(893, 51, 38, 0), (938, 78, 103, 0), (983, 89, 144, 0), (1045, 78, 124, 0), (1088, 65, 105, 0)],
            0.78,
        )
        self.loft(
            "Groin shell",
            b,
            "ivory",
            0,
            [(888, 31, 26, 31), (919, 58, 42, 43), (986, 64, 63, 43), (1017, 46, 56, 56)],
            0.66,
        )
        self.box("Belt", b, "carbon", (101, 0, 1002), (15, 58, 23), 4)
        for i in range(4):
            self.box("Gauge", b, "light" if i < 3 else "black", (109, (i - 1.5) * 11, 1003), (2, 8, 4), 0.6)

    def cuirass(self):
        b = "chest"
        s = self.s

        def shield(name, mat, outline, x, dx, thick, bev=3):
            self.panel(name, b, mat, [(x + dx * y, s * y, z) for y, z in outline], (thick, 0, 0), bev)

        for j in range(2):
            coords = [(3, 1281), (75, 1257), (132, 1220), (162, 1281), (146, 1368), (66, 1397), (3, 1360)]
            shield(
                "Floating rib",
                "ivory" if j == 0 else "carbon",
                [(y, z + 48 * j) for y, z in coords],
                134 + j * 4,
                -0.258,
                -57,
                6,
            )
        shield("Safety paint", "orange", [(76, 1261), (138, 1310), (145, 1300), (86, 1254)], 135, -0.258, -3, 1)
        profile = [
            (2, 1362),
            (97, 1324),
            (157, 1366),
            (161, 1410),
            (126, 1483),
            (51, 1508),
            (13, 1475),
            (2, 1452),
        ]
        shield("Ceramic breastplate", "ivory", profile, 153, -0.23, -62, 7)
        shield(
            "Clavicle guard",
            "ivory",
            [(74, 1490), (126, 1475), (157, 1492), (163, 1524), (135, 1541), (112, 1516)],
            114,
            -0.15,
            -109,
            4,
        )
        normal = V((1, 0.23 * s, 0)).normalized()
        axis = V((-0.23, s, 0)).normalized()
        for y, z in [(19, 1380), (91, 1346), (139, 1379), (125, 1457), (52, 1486)]:
            self.bolt(b, (153 - 0.23 * y, s * y, z), normal, 3.1)
        for y, z in [(29, 1285), (131, 1249)]:
            self.bolt(b, (134 - 0.258 * y, s * y, z), normal, 3.4)
        if s < 0:
            self.vanes(
                b, "Intake", (135, -84, 1420), axis + 0.31 * Z, Z - 0.31 * axis, normal, 4, 10, 68, "black", -32
            )
        else:
            self.vanes(b, "Intake", (127, 122, 1393), Z, axis, normal, 4, 7, 26, "black", 32)

            # Stencilled numerals, individually cut on the inclined shell.
            def stroke(y, z, dy, dz):
                p = V((154.3 - 0.23 * y, y, z))
                d = V((-0.23 * dy, dy, dz))
                w = normal.cross(d).normalized() * 5.7
                self.panel("07 | enamel", b, "mark", [p - w, p + w, p + w + d, p - w + d], -normal * 1.9, 0.42)

            stroke(29, 1446, 22, 0)
            stroke(24, 1444, 0, -48)
            stroke(56, 1444, 0, -48)
            stroke(29, 1395, 22, 0)
            stroke(69, 1446, 34, 0)
            stroke(100, 1446, -19, -55)
        back = [(16, 1367), (72, 1320), (131, 1340), (166, 1423), (134, 1517), (90, 1541), (24, 1490)]
        shield("Scapula", "ivory", back, -142, 0.232, 57, 6)
        for y, z in [(34, 1388), (125, 1434), (100, 1498), (87, 1351)]:
            self.bolt(b, (-142 + 0.232 * y, y * s, z), (-1, s * 0.232, 0), 3.7)
        self.vanes(
            b,
            "Exhaust",
            (-125, s * 79, 1435),
            V((0.232, s, 0.21)),
            Z - V((0.232, s, 0)) * 0.21,
            (-1, s * 0.232, 0),
            6,
            10,
            60,
            "carbon",
            s * 38,
        )
        for i in range(3):
            self.box(
                "Charging strip",
                b,
                "orange" if i == 0 else "black",
                (-126, s * (57 + 9 * i), 1350 + i * 4),
                (7, 6, 24),
                2,
            )

    def power(self):
        s = self.s
        b = "pelvis"
        self.ball("Hip socket", b, "black", (0, s * 113, 960), (67, 65, 72))
        self.hub(b, (0, s * 160, 960), Y * s, 57, "gold")
        self.panel(
            "Pelvic yoke",
            b,
            "ivory",
            [
                (97 - y * 0.31, s * y, z)
                for y, z in [(28, 970), (101, 1024), (155, 1041), (143, 1080), (88, 1061), (36, 1013)]
            ],
            (-51, 0, 0),
            4,
        )
        for y, z in [(68, 1022), (123, 1052)]:
            self.bolt(b, (97 - y * 0.31, s * y, z), (0.95, 0.31 * s, 0))
        self.piston("Rectus", b, "chest", (63, 66 * s, 1014), (86, 121 * s, 1281), 13)
        self.piston("Lateral", b, "chest", (-31, 117 * s, 1016), (-54, 132 * s, 1326), 11)
        self.piston("Lumbar", b, "chest", (-57, 70 * s, 984), (-93, 97 * s, 1280), 14)

    def arm(self):
        s = self.s
        side = self.side
        y = s * 255
        cl = "clavicle" + side
        b = "upper_arm" + side
        f = "forearm" + side
        finish = "orange" if s < 0 else "ivory"
        self.ball("Deltoid actuator", cl, "black", (0, y, 1480), 75)
        self.pad("Shoulder boss", cl, "steel", (0, s * 192, 1480), Y, 61, 29, 1.5, 48)
        self.pad("Shoulder gasket", cl, "rubber", (0, s * 198, 1480), Y, 65, 10, 1.5, 48)
        self.piston("Scapular", cl, b, (-37, s * 219, 1498), (-44, s * 242, 1345), 10)
        self.piston("Tricep", b, f, (-43, y, 1289), (-49, y, 1084), 9)
        # The outer shield floats on the clavicle so it never swings under the armpit.
        key = self.hinge(cl, "Deltoid" + side, (0, y, 1480), X, s * 15, "flex")
        self.loft(
            "Shoulder bell",
            key,
            finish,
            y + s * 6,
            [
                (1418, 76, 68, 0, 14),
                (1450, 94, 81, 0, 7),
                (1497, 95, 83, 0),
                (1536, 82, 70, 1),
                (1558, 54, 49, 1),
                (1564, 21, 25, 0),
            ],
            0.91,
            48,
            3,
        )
        self.panel(
            "Pauldron",
            key,
            finish,
            [
                (x, y + s * (93 - 0.002 * x * x), z)
                for x, z in [
                    (-73, 1447),
                    (-31, 1397),
                    (24, 1393),
                    (79, 1454),
                    (49, 1513),
                    (-17, 1532),
                    (-63, 1514),
                ]
            ],
            (0, -s * 28, 0),
            4.5,
        )
        for x, z in [(38, 1420), (-43, 1435), (44, 1495), (-40, 1499)]:
            self.bolt(key, (x, y + s * (93 - 0.002 * x * x), z), (0.004 * x, s, 0), 3.5)
        self.vanes(key, "Shoulder", (0, y + s * 95, 1451), X, Z, Y * s, 6, 9, 32, "black", s * 34)
        for j in range(3):
            self.box("Deltoid stripe", key, "black", (-24 + 16 * j, y, 1563), (8, 47, 4), 1.1)
        self.tube("Humerus", b, "black", (0, y, 1157), (0, y, 1467), 42, 2, 32, 57)
        m = self.hinge(b, "Bicep" + side, (0, y, 1430), Z, s * 27, "flex")
        for j in range(5):
            self.pad(
                "Torque spacer",
                m,
                "black" if j % 2 == 0 else "steel",
                (0, y, 1313 + 19 * j),
                Z,
                55 + j,
                16,
                2.5,
                32,
            )
        self.panel(
            "Bicep shield",
            m,
            "ivory",
            [
                (59, y + s * i, z)
                for i, z in [(-25, 1343), (-11, 1284), (27, 1267), (43, 1359), (21, 1409), (-15, 1383)]
            ],
            (-36, 0, 0),
            4,
        )
        self.box("Bicep paint", m, finish, (59, y + 10 * s, 1362), (4, 32, 27), 1.7)
        spindle = self.hinge(b, "Transmission" + side, (0, y, 1231), Z, s * 18, "flex")
        for i in range(6):
            v = V((sin(tau * i / 6), cos(tau * i / 6), 0))
            p = V((0, y, 1184)) + v * 42
            for mat, z, w, r in [
                ("carbon", 0, 27, 12),
                ("gold", 25, 7, 10),
                ("steel", 31, 79, 8),
                ("rubber", 110, 13, 12),
                ("black", 123, 33, 13),
            ]:
                self.tube("Bundle", spindle, mat, p + Z * z, p + Z * (z + w), r, 0.82, 20)
        self.pad("Anconeus", b, "black", (0, y, 1205), Z, 53, 14, 2.5, 40)
        self.ball("Elbow ball", b, "rubber", (0, y, 1160), 54)
        elbow = self.hinge(b, "Elbow race" + side, (0, y, 1160), Y, 47, "flex")
        self.hub(elbow, (0, y + s * 51, 1160), Y * s, 49, "gold")
        self.pad("Elbow cap", b, "carbon", (0, y - s * 48, 1160), Y, 37, 15, 2.4)
        self.tube("Radius", f, "black", (0, y, 867), (0, y, 1158), 32, 2, 40, 44)
        self.loft(
            "Gauntlet",
            f,
            "ivory",
            y,
            [
                (893, 43, 43, 0),
                (933, 51, 47, 0),
                (1014, 68, 62, 1, 7),
                (1068, 73, 63, 2, 13),
                (1105, 63, 55, 3, 19),
                (1117, 50, 44, 4, 23),
            ],
            0.78,
            48,
            3.4,
        )
        for i in (-1, 1):
            self.panel(
                "Gauntlet lamina",
                f,
                "ivory",
                [
                    (x, y + s * w, z)
                    for x, w, z in [
                        (i * 5, 47, 901),
                        (i * 31, 39, 925),
                        (i * 51, 52, 1065),
                        (i * 34, 62, 1114),
                        (i * 4, 69, 1097),
                    ]
                ],
                (0, -s * 17, 0),
                2,
            )
            self.bolt(f, (i * 17, y + s * 47, 921), Y * s, 2.9)
            self.bolt(f, (i * 34, y + s * 62, 1087), Y * s, 2.9)
        self.vanes(f, "Gauntlet", (0, y + s * 66, 1047), X, Z + Y * s * 0.11, Y * s, 5, 8, 32, "black", s * 37)
        for z in (948, 971):
            self.panel(
                "Strike stripes",
                f,
                "orange",
                [
                    (x, y + s * (57 + 0.114 * (z - 948) + 0.115 * d), z + d)
                    for x, d in [(-28, -13), (27, 6), (27, 21), (-28, 2)]
                ],
                (0, -7 * s, 0),
                0.8,
            )
        self.panel(
            "Forearm rail",
            f,
            "carbon",
            [
                (-w, y + s * dy, z)
                for w, dy, z in [(51, -9, 960), (67, -15, 1064), (65, 13, 1084), (51, 9, 966)]
            ],
            (16, 0, 0),
            1.4,
        )
        w = self.hinge(f, "Wrist race" + side, (0, y, 896), Z, s * 51, "flex")
        for i, mat in enumerate(["black", "steel", "black", "gold", "black"]):
            self.pad("Wrist flange", w, mat, (0, y, 870 + i * 5.5), Z, 40 + i * 0.5, 5, 1, 40)
        for i in range(16):
            a = tau * i / 16
            self.box(
                "Lock tooth", w, "carbon", (41 * cos(a), y + 41 * sin(a), 881), (5, 7, 15), 1, Quaternion(Z, a)
            )
