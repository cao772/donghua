"""A rotating sparring arm, impact-activated test lamps and a spring return sled."""

from math import sin, cos, radians, tau, exp
from random import Random
import bpy, bmesh
from mathutils import Vector as V
import stage
from motion import curve
from combo_motion import STRIKES, pose, FIST


def displacement(f):
    at, s, _ = min(STRIKES, key=lambda k: abs(k[0] - f))
    if not -4 <= f - at <= 8:
        return -0.22
    p, r = pose(f)["hand.R" if s < 0 else "hand.L"]
    return max(-0.22, p.x + (r @ V((0, 0, -FIST))).x - 1)


def spring():
    x = v = 0.0
    dt = 1 / (24 * 32)
    a = displacement(1)
    for f in range(1, 193):
        end = displacement(f)
        for i in range(1, 33):
            penetration = a + (end - a) * i / 32 - x
            load = max(0.0, 3900 * penetration + 43 * (24 * (end - a) - v)) if penetration > 0 else 0.0
            v += dt * (load - 802 * x - 49 * v) / 4.8
            x += dt * v
        yield f, x, max(0, end - x)
        a = end


def recoil(scene):
    sled = scene.objects["Carriage • displacement"]
    pad = scene.objects["Foam • compression"]
    coil = scene.objects["Spring • travel"]
    for o in (sled, pad, coil):
        o.animation_data_clear()
    for f, x, c in spring():
        sled.location.x = x
        pad.scale = (1 - c / 0.11, 1 + 0.5 * c, 1 + 0.5 * c)
        coil.scale.x = 1 - x / 0.238
        for o, k in [(sled, "location"), (pad, "scale"), (coil, "scale")]:
            o.keyframe_insert(k, frame=f)


def signal(name, col, keys):
    mat = stage.material(name, col, 0.32, 0.27, 1)
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.012, 0.019, 0.029, 1.0)
    g = mat.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"]
    for f, value in keys:
        g.default_value = value
        g.keyframe_insert("default_value", frame=f)
    return mat


def mechanism(bay):
    bay.layer("Counterweight")
    warning = signal(
        "Sweep warning",
        (1.0, 0.022, 0.003),
        [(1, 0.05), (72, 0.05), (75, 6), (78, 0.12), (81, 7), (104, 7), (111, 0.05), (192, 0.02)],
    )
    axis = (1.665, -0.12, 1.96)
    pivot = bay.obj("Return arm | sweep", None, axis)
    for f in range(1, 193):
        a = curve(
            f,
            (1, -180),
            (73, -180),
            (81, -137),
            (88, -65),
            (92, -28),
            (95.65, 0),
            (100, 37),
            (106, 108),
            (114, 184),
            (120, 180),
        )
        pivot.rotation_euler.z = radians(a)
        pivot.keyframe_insert("rotation_euler", index=2, frame=f)
    for z, r, h, m in [
        (1.681, 0.097, 0.204, bay.beam),
        (1.75, 0.109, 0.026, bay.steel),
        (1.796, 0.119, 0.085, bay.black),
        (1.843, 0.12, 0.013, warning),
        (1.862, 0.118, 0.019, bay.steel),
        (1.905, 0.085, 0.085, bay.black),
        (2.046, 0.129, 0.037, bay.beam),
        (2.071, 0.103, 0.014, bay.yellow),
        (2.089, 0.078, 0.026, bay.black),
    ]:
        bay.disk("Motor stator", (axis[0], axis[1], z), r, h, m, 0.004, "Z")

    def shaft(name, x, z, r, l, m, along="X", bev=0.003):
        return bay.disk(name, (x, 0, z), r, l, m, bev, axis=along, parent=pivot)

    shaft("Gear head", 0, 0, 0.138, 0.137, bay.beam, "Z")
    shaft("Slip ring", 0, 0.046, 0.143, 0.017, warning, "Z")
    for i in range(12):
        a = tau * i / 12
        bay.disk(
            "M8 lock",
            (axis[0] + 0.112 * cos(a), axis[1] + 0.112 * sin(a), 2.068),
            0.008,
            0.012,
            bay.steel,
            0.001,
            "Z",
            n=6,
        )
    bay.piece("Torque arm", (-0.537, 0, 0), (1.053, 0.116, 0.104), bay.black, 0.018, parent=pivot)
    for s in (-1, 1):
        bay.piece(
            "Arm insert", (-0.547, s * 0.056, 0.002), (0.776, 0.009, 0.071), bay.yellow, 0.004, parent=pivot
        )
        bay.piece(
            "Proximity warning", (-0.553, s * 0.061, 0.005), (0.615, 0.006, 0.013), warning, 0.002, parent=pivot
        )
        for j in range(5):
            bay.piece(
                "Chevron",
                (-0.306 - j * 0.049, s * 0.062, -0.022),
                (0.019, 0.006, 0.022),
                bay.black,
                0.002,
                parent=pivot,
                tilt=-0.45,
            )
    shaft("Return joint", -1.009, -0.146, 0.048, 0.356, bay.steel, "Z")
    for z in (0, -0.292):
        shaft("Return knuckle", -1.009, z, 0.078, 0.143, bay.beam, "Y")
        shaft("Bearing", -1.009, z, 0.055, 0.158, bay.steel, "Y")
        shaft("Bearing race", -1.009, z, 0.036, 0.171, bay.black, "Y")
        shaft("Axle", -1.009, z, 0.019, 0.179, bay.yellow, "Y")
    shaft("Inner shaft", -1.544, -0.295, 0.035, 1.1, bay.black)
    shaft("Counter pad", -1.589, -0.295, 0.065, 0.988, bay.rubber, bev=0.018)
    for x in [-1.134, -1.923, -2.034]:
        shaft("Band", x, -0.295, 0.066, 0.029, bay.trim)
        shaft("Red tracer", x - 0.013, -0.295, 0.067, 0.011, warning)
    for i in range(4):
        shaft("Safety ring", -1.235 - 0.042 * i, -0.295, 0.066, 0.016, bay.yellow)
    # A circular instrument with three separate memory lamps and a pass indicator.
    bay.disk("Readout", (1.665, -0.312, 1.445), 0.14, 0.066, bay.beam, 0.012, "Y")
    bay.disk("Gauge rim", (1.665, -0.348, 1.445), 0.122, 0.015, bay.steel, 0.003, "Y")
    bay.disk("Display", (1.665, -0.358, 1.445), 0.112, 0.01, bay.trim, 0.003, "Y")
    for k, (f, s, _) in enumerate(STRIKES):
        m = signal(
            "Strike %02d" % (k + 1), (0.085, 1.0, 0.57), [(1, 0), (f - 1, 0), (f, 9), (f + 4, 2.8), (192, 2.8)]
        )
        bay.piece("Memory lamp", (1.608 + k * 0.057, -0.365, 1.45), (0.035, 0.009, 0.046), m, 0.0008)
    test = signal("Completed", (0.058, 1.0, 0.49), [(1, 0), (181, 0), (183, 7), (190, 3)])
    for i in range(18):
        a = i * tau / 18
        bay.piece(
            "Status ring",
            (1.665 + 0.096 * cos(a), -0.366, 1.445 + 0.096 * sin(a)),
            (0.015, 0.006, 0.006),
            test,
            0.001,
            tilt=-a,
        )
    data = bpy.data.curves.new("Evaluation", "FONT")
    data.body = "P A S S"
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.size = 0.026
    data.materials.append(test)
    bay.obj("Evaluation", data, (1.665, -0.366, 1.397), (tau / 4, 0, 0))
    # An amber/red edge light sweeps over the helmet as the arm passes.
    lamp = bpy.data.lights.new("Moving signal", "POINT")
    lamp.shadow_soft_size = 0.16
    lamp.color = (1, 0.047, 0.009)
    bay.obj("Moving signal", lamp, (-1.7, 0, -0.39), parent=pivot)
    for f, e in [(1, 0), (81, 0), (91, 8), (95, 13), (102, 9), (108, 0)]:
        lamp.energy = e
        lamp.keyframe_insert("energy", frame=f)


def airborne(bay):
    rng = Random(207)
    bay.layer("Impact | chalk")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    me = bpy.data.meshes.new("Chalk")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bay.paint)
    for k, (f, s, _) in enumerate(STRIKES):
        for j in range([52, 94, 176][k]):
            a = rng.random() * tau
            radial = V((0, sin(a), cos(a)))
            start = V((0.993, -0.12, 1.44)) + radial * rng.uniform(0.083, 0.20)
            vel = radial * rng.uniform(0.8, 2.56)
            vel.x = -rng.uniform(0.4, 1.74)
            p = bay.obj("Fragment", me, start)
            p.rotation_euler = vel.to_track_quat("Z", "Y").to_euler()
            size = rng.uniform(0.0009, 0.003)
            hit = f + rng.randint(0, 1)
            for offset in [-1, 0, 2, 4, 7, 10, 13]:
                time = max(0, offset) / 24
                p.location = start + vel * ((1 - exp(-3 * time)) / 3)
                p.location.z -= 4.4 * time * time
                r = 0.000001 if offset < 0 else max(0.000001, size * (1 - time * 1.95))
                p.scale = (r, r, r * 2.45)
                p.keyframe_insert("location", frame=hit + offset)
                p.keyframe_insert("scale", frame=hit + offset)
            for dt, hidden in [(-1, True), (0, False), (13, True)]:
                p.hide_render = hidden
                p.keyframe_insert("hide_render", frame=hit + dt)


def build(scene):
    recoil(scene)
    bay = stage.Bay(scene)
    mechanism(bay)
    airborne(bay)
    chalk = bpy.data.materials.get("Hall / chalk scatter")
    if chalk:
        chalk = chalk.copy()
        chalk.node_tree.animation_data_clear()
        density = next(
            n
            for n in chalk.node_tree.nodes
            if n.type == "MAP_RANGE" and n.inputs["From Min"].default_value > 0.35
        ).inputs["To Max"]
        for f, d in [(127, 0), (129, 14), (132, 5), (138, 0)]:
            density.default_value = d
            density.keyframe_insert("default_value", frame=f)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        data = bpy.data.meshes.new("Mist")
        bm.to_mesh(data)
        bm.free()
        data.materials.append(chalk)
        for a in (0.65, 2.25, 3.62, 5.06):
            v = V((0, cos(a), sin(a)))
            ob = bay.obj("Pressure mist", data, (1, -0.12, 1.44))
            for f in (127, 129, 132, 137):
                t = (f - 127) / 24
                ob.location = V((1 - t * 0.65, -0.12, 1.44)) + v * (0.12 + 0.48 * (1 - exp(-3.2 * t)))
                w = 0.165 * (1 - exp(-10 * t)) + 0.002
                ob.scale = (w, 0.93 * w, 1.24 * w)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("scale", frame=f)
            for f, h in [(126, True), (127, False), (138, True)]:
                ob.hide_render = h
                ob.keyframe_insert("hide_render", frame=f)
    for name in ("K / silk", "F / bounce", "R / skylight", "R / sodium"):
        light = scene.objects[name].data
        original = light.energy
        for f, fac in [(1, 1), (13, 0.84), (69, 0.84), (78, 0.59), (107, 0.59), (117, 0.95), (192, 0.85)]:
            light.energy = original * (fac if name[0] in "KF" else 1.06)
            light.keyframe_insert("energy", frame=f)
    scene.objects["R / skylight"].data.color = (0.27, 0.72, 1)
    scene.objects["R / sodium"].data.color = (1, 0.315, 0.091)
