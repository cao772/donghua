"""07 / Linear striking dynamometer and test hall. Z up, scale in metres."""

import math
import random

import bmesh
import bpy
from mathutils import Vector

pi = math.pi
R = pi / 2
Y, Z = -0.12, 1.44
CONTACT = 120


def material(name, color, metal=0.0, rough=0.5, luminance=0.0, grain=0.0):
    m = bpy.data.materials.new("Hall / " + name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    tree = m.node_tree
    shader = tree.nodes.get("Principled BSDF")
    inputs = shader.inputs
    inputs["Base Color"].default_value = (*color, 1)
    inputs["Metallic"].default_value = metal
    inputs["Roughness"].default_value = rough
    if luminance:
        inputs["Emission Color"].default_value = (*color, 1)
        inputs["Emission Strength"].default_value = luminance
        if hasattr(m, "cycles") and hasattr(m.cycles, "emission_sampling"):
            m.cycles.emission_sampling = "NONE"
    if grain:

        def node(kind, x, y):
            n = tree.nodes.new("ShaderNode" + kind)
            n.location = (x, y)
            return n

        coords = node("TexCoord", -1160, 180)
        noise = node("TexNoise", -940, 180)
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 5
        noise.inputs["Roughness"].default_value = 0.66
        tint = node("ValToRGB", -660, 430)
        for stop, location, strength in zip(tint.color_ramp.elements, [0.27, 0.7], [0.42, 1.22]):
            stop.position = location
            stop.color = (*[v * strength for v in color], 1)
        gloss = node("MapRange", -660, 130)
        gloss.inputs["To Min"].default_value = rough - 0.21
        gloss.inputs["To Max"].default_value = rough + 0.21
        bump = node("Bump", -660, -150)
        bump.inputs["Strength"].default_value = 0.30
        bump.inputs["Distance"].default_value = min(0.016, 0.047 / grain)
        link = tree.links.new
        link(coords.outputs["Object"], noise.inputs["Vector"])
        link(noise.outputs[0], tint.inputs[0])
        link(noise.outputs[0], gloss.inputs[0])
        link(noise.outputs[0], bump.inputs["Height"])
        link(bump.outputs[0], inputs["Normal"])
        link(tint.outputs[0], inputs["Base Color"])
        link(gloss.outputs[0], inputs["Roughness"])
    return m


class Bay:
    def __init__(self, scene):
        self.scene = scene
        self.cache = {}
        self.container = bpy.data.collections.new("07  |  INERTIA LAB")
        scene.collection.children.link(self.container)
        self.beam = material("Phosphate", (0.056, 0.084, 0.105), 0.61, 0.36)
        self.panel = material("Blue steel", (0.052, 0.082, 0.106), 0.35, 0.49, grain=2.0)
        self.floor = material("Pressed basalt", (0.055, 0.075, 0.092), 0.26, 0.42, grain=4.3)
        self.black = material("Graphite", (0.017, 0.026, 0.035), 0.36, 0.34)
        self.trim = material("Seal", (0.009, 0.014, 0.020), 0.06, 0.56)
        self.steel = material("Polished tool steel", (0.42, 0.5, 0.53), 0.81, 0.24)
        self.brass = material("Brass", (0.59, 0.255, 0.046), 0.71, 0.31)
        self.paint = material("Stencil", (0.51, 0.5, 0.42), 0.16, 0.61, grain=36.0)
        self.yellow = material("Hazard", (0.96, 0.298, 0.036), 0.14, 0.45, grain=31.0)
        self.rubber = material("Oxide rubber", (0.46, 0.033, 0.012), 0.015, 0.48, grain=180.0)
        self.edge = material("Vermilion", (0.86, 0.104, 0.024), 0.12, 0.35)
        self.amber = material("Na", (1.0, 0.255, 0.048), luminance=4)
        self.ice = material("Fluorescent", (0.55, 0.85, 1.0), luminance=3.8)
        self.sky = material("Daylight", (0.37, 0.65, 0.96), luminance=1.4)
        self.led = material("Standby", (0.085, 1.0, 0.76), luminance=2.4)

    def layer(self, name):
        self.col = bpy.data.collections.new(name)
        self.container.children.link(self.col)

    def obj(self, name, data, p, rotation=(0, 0, 0), parent=None):
        ob = bpy.data.objects.new(name, data)
        self.col.objects.link(ob)
        ob.parent = parent
        ob.location = p
        ob.rotation_euler = rotation
        if data is None:
            ob.empty_display_size = 0.06
        return ob

    def piece(self, name, p, d, mat, bevel=0, axis="Z", parent=None, n=0, tilt=0):
        key = (d, mat, bevel, n)
        if key not in self.cache:
            mesh = bpy.data.meshes.new(name)
            bm = bmesh.new()
            if n:
                bmesh.ops.create_cone(
                    bm, cap_ends=True, cap_tris=False, segments=n, radius1=d[0], radius2=d[0], depth=d[1]
                )
            else:
                bmesh.ops.create_cube(bm, size=1)
                bmesh.ops.scale(bm, vec=d, verts=list(bm.verts))
            if bevel:
                edges = [e for e in bm.edges if e.calc_face_angle(0) > 0.4]
                bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=3, affect="EDGES", clamp_overlap=True)
            if n >= 24:
                for face in bm.faces:
                    if abs(face.normal.z) < 0.999:
                        face.smooth = True
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(mat)
            mesh.update()
            self.cache[key] = mesh
        rot = (0, R, 0) if axis == "X" else (R, 0, 0) if axis == "Y" else (0, tilt, 0)
        return self.obj(name, self.cache[key], p, rot, parent)

    def disk(self, name, p, r, h, mat, b=0, axis="X", parent=None, n=64):
        return self.piece(name, p, (r, h), mat, b, axis, parent, n)

    def trace(self, name, points, r, mat, parent=None, loop=False):
        data = bpy.data.curves.new(name, "CURVE")
        data.dimensions = "3D"
        data.resolution_u = 1
        data.bevel_depth = r
        data.bevel_resolution = 2
        data.use_fill_caps = True
        spline = data.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for pt, p in zip(spline.points, points):
            pt.co = (*p, 1.0)
        spline.use_cyclic_u = loop
        data.materials.append(mat)
        return self.obj(name, data, (0, 0, 0), parent=parent)

    def ledges(self):
        self.layer("A   TRACK   /   Datums")
        box = self.piece
        box("Sealed concrete", (0, 0, -0.08), (24, 20, 0.16), self.floor)
        for x in range(-9, 10, 2):
            box("Expansion joint", (x + 0.3, 0, 0.0001), (0.008, 18, 0.0002), self.black)
        for y in (-3.35, -1.86, 1.78, 3.31, 4.9):
            box("Expansion joint", (0, y, 0.0001), (24, 0.009, 0.0002), self.black)
        for sign in (-1, 1):
            box("Lane", (-1.0, 1.52 * sign, 0.0005), (7.6, 0.042, 0.0005), self.paint)
            box("Lane / key", (-1.0, 1.61 * sign, 0.0005), (7.6, 0.012, 0.0005), self.yellow)
            for i in range(-22, 14):
                box(
                    "Divisions",
                    (i * 0.2, sign * 1.46, 0.0005),
                    (0.011, 0.079 if i % 5 == 0 else 0.048, 0.0005),
                    self.paint,
                )
            for i in range(-5, 5):
                box("Mark", (i * 0.5, sign * 0.74, 0.0005), (0.12, 0.018, 0.0006), self.yellow)
        for i in range(8):
            a = pi * 0.25 * i
            pts = [
                (-0.1 + 1.33 * math.cos(t), 1.33 * math.sin(t), 0.0003)
                for t in (a + 0.024 + 0.737 * j / 32 for j in range(33))
            ]
            self.trace("Strike circle", pts, 0.010, self.paint if i % 2 else self.yellow)
        for y in (2.56, 3.19):
            box("Service aisle", (0, y, 0.0005), (18, 0.025, 0.0005), self.yellow)
        for side in (-1, 1):
            for i in range(-4, 5):
                box("Bay deck", (i * 2, side * 4.36, 0.056), (1.984, 1.52, 0.112), self.beam, 0.009)
                box("Aisle strip", (i * 2, side * 3.59, 0.066), (1.51, 0.014, 0.014), self.amber)

    def hall(self):
        self.layer("B   HALL   /   Window banks")
        box = self.piece
        box("Ceiling", (0, 0, 7.15), (23, 20, 0.4), self.black)
        for side in (-1, 1):
            box("Return wall", (side * 9.05, 0, 3.3), (0.21, 17, 7.0), self.panel)
            for y in range(-6, 8, 2):
                box("Louver recess", (side * 8.85, y, 2.8), (0.15, 1.91, 5.0), self.black)
                for i in range(7):
                    box("Louver", (side * 8.7, y, 1.0 + i * 0.57), (0.16, 1.81, 0.52), self.beam)
                box("Vertical lamp", (side * 8.60, y - 0.78, 2.95), (0.05, 0.043, 3.94), self.ice)
            box("Hangar", (0, 6.42 * side, 3.5), (20, 0.42, 7.2), self.black)
            for i in range(-4, 4):
                x = (i + 0.5) * 2.25
                box("Wall cassette", (x, 6.17 * side, 1.37), (2.19, 0.15, 2.69), self.panel, 0.015)
                box("Skirting", (x, 6.0 * side, 0.35), (2.24, 0.17, 0.45), self.beam)
                box("Mid rail", (x, 6.0 * side, 2.68), (2.25, 0.16, 0.19), self.beam)
                box("Clerestory", (x, 6.1 * side, 4.34), (2.14, 0.07, 2.92), self.sky)
                for k in (-1, 0, 1):
                    box("Mullion", (x + k * 0.54, 6.0 * side, 4.34), (0.03, 0.09, 2.97), self.black)
                for k in range(5):
                    box("Light shelf", (x, 5.97 * side, 2.92 + k * 0.61), (2.22, 0.21, 0.076), self.beam)
                box("Column", (x - 1.125, 5.85 * side, 3.33), (0.185, 0.5, 6.67), self.beam, 0.012)
                box("Chase", (x - 1.125, 5.589 * side, 3.33), (0.123, 0.044, 6.58), self.black)
                box(
                    "Guide",
                    (x - 1.125, 5.558 * side, 1.43),
                    (0.023, 0.01, 1.73),
                    self.ice if i % 2 else self.amber,
                )
                if i != -3:
                    for k in range(9):
                        box("Extractor", (x, 6.071 * side, 0.85 + k * 0.106), (1.85, 0.053, 0.045), self.black)
                    box("Vane lamp", (x + 0.64, 6.033 * side, 2.06), (0.43, 0.024, 0.027), self.amber)
                else:
                    data = bpy.data.curves.new("Unit ID", "FONT")
                    data.body = "07"
                    data.size = 1.26
                    data.align_x = "CENTER"
                    data.align_y = "CENTER"
                    data.materials.append(self.paint)
                    self.obj("Bay identification", data, (x, 6.087 * side, 1.62), (R, 0, 0 if side > 0 else pi))
                    box("Unit bar", (x, 6.079 * side, 1.056), (1.33, 0.011, 0.049), self.yellow)
                if side == 1:
                    box("Truss", (x - 1.125, 0, 6.44), (0.22, 12.2, 0.49), self.beam)
                    for y in (-3.0, 0.0, 3.0):
                        box("Luminaire", (x - 1.125, y, 6.186), (0.12, 2.62, 0.019), self.ice)
            for z in (2.45, 2.53):
                self.disk("Conduit", (0, 5.648 * side, z), 0.032, 18.0, self.steel, n=16)

    def lights(self):
        self.layer("D   RIG   /   Key, bounce, edge")
        world = bpy.data.worlds.new("Inertia / ambient")
        self.scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.26, 0.34, 0.46, 1)
        bg.inputs["Strength"].default_value = 0.25

        def soft(name, p, target, power, color, w, h):
            lamp = bpy.data.lights.new(name, "AREA")
            lamp.energy = power
            lamp.color = color
            lamp.shape = "RECTANGLE"
            lamp.size = w
            lamp.size_y = h
            direction = Vector(target) - Vector(p)
            self.obj(name, lamp, p, direction.to_track_quat("-Z", "Y").to_euler())

        soft("K / silk", (1.85, -2.48, 4.75), (-0.51, 0, 0.98), 480, (1.0, 0.885, 0.72), 3.65, 2.05)
        soft("R / skylight", (-2.1, 2.65, 3.75), (-0.48, -0.1, 1.12), 730, (0.52, 0.8, 1.0), 3.55, 1.07)
        soft("F / bounce", (-3.25, -2.37, 2.09), (-0.51, 0, 1.2), 115, (0.52, 0.71, 1.0), 1.38, 3.4)
        soft("R / sodium", (2.83, 1.28, 2.96), (0.24, 0, 1.25), 211, (1.0, 0.48, 0.218), 0.34, 2.84)
        soft("T / hangar", (-1.0, 3.19, 5.57), (0.0, 5.8, 1.27), 260, (0.47, 0.65, 0.92), 8.0, 1.0)

    def target(self):
        self.layer("C   DYNAMOMETER   /   X axis")
        box, disk = self.piece, self.disk
        px = 1.665
        for z, r, h, m in [
            (0.038, 0.365, 0.076, self.trim),
            (0.086, 0.35, 0.051, self.beam),
            (0.119, 0.294, 0.017, self.yellow),
            (0.157, 0.268, 0.064, self.black),
            (0.214, 0.211, 0.077, self.beam),
            (0.256, 0.186, 0.012, self.steel),
        ]:
            disk("Isolation base", (px, Y, z), r, h, m, 0.004, "Z")
        for k in range(10):
            a = k * pi / 5
            disk(
                "Anchor",
                (px + 0.322 * math.cos(a), Y + 0.322 * math.sin(a), 0.12),
                0.021,
                0.024,
                self.steel,
                0.002,
                "Z",
                n=6,
            )
        box("Column", (px, Y, 0.805), (0.232, 0.222, 1.14), self.black, 0.023)
        for s in (-1, 1):
            box("Spine", (px + 0.073 * s, Y, 0.83), (0.033, 0.247, 1.13), self.beam, 0.006)
            box("Caliper", (px, Y + s * 0.119, 0.789), (0.096, 0.026, 0.944), self.beam, 0.01)
            box("Slot", (px, Y + s * 0.134, 0.833), (0.069, 0.007, 0.69), self.black, 0.003)
            for k in range(9):
                box(
                    "Level",
                    (px, Y + s * 0.14, 1.06 - 0.022 * k),
                    (0.049, 0.006, 0.009),
                    self.amber if k > 5 else self.steel,
                )
        for z in (0.311, 0.426, 1.21, 1.282):
            box("Collar", (px, Y, z), (0.264, 0.269, 0.045), self.yellow if z == 0.426 else self.beam, 0.01)
        for x, r, h, m in [
            (px, 0.169, 0.30, self.beam),
            (1.532, 0.174, 0.034, self.black),
            (1.506, 0.124, 0.026, self.steel),
            (1.483, 0.113, 0.032, self.black),
            (1.834, 0.145, 0.033, self.black),
            (1.859, 0.125, 0.024, self.yellow),
        ]:
            disk("Ram jacket", (x, Y, Z), r, h, m, 0.006)
        for s in (-1, 1):
            for t in (-1, 1):
                disk(
                    "Guide ferrule", (1.56, Y + s * 0.101, Z + t * 0.101), 0.032, 0.12, self.black, 0.005, n=24
                )
        sled = self.obj("Carriage • displacement", None, (0, Y, Z))
        for s in (-1, 1):
            for t in (-1, 1):
                disk(
                    "Sliding guide",
                    (1.473, s * 0.101, t * 0.101),
                    0.013,
                    0.56,
                    self.steel,
                    0.003,
                    parent=sled,
                    n=24,
                )
        for x, r, h, m in [
            (1.435, 0.046, 0.525, self.steel),
            (1.198, 0.105, 0.066, self.brass),
            (1.175, 0.189, 0.047, self.beam),
            (1.15, 0.228, 0.026, self.black),
            (1.131, 0.232, 0.014, self.steel),
            (1.119, 0.235, 0.019, self.trim),
        ]:
            disk("Load cell", (x, 0, 0), r, h, m, 0.004, parent=sled)
        for i in range(12):
            a = i * pi / 6
            disk(
                "Torx",
                (1.172, 0.208 * math.cos(a), 0.208 * math.sin(a)),
                0.009,
                0.014,
                self.steel,
                0.001,
                parent=sled,
                n=6,
            )
        spring = self.obj("Spring • travel", None, (1.47, Y, Z))
        self.trace(
            "Return spring",
            [
                (-0.238 * i / 224, 0.081 * math.cos(i * pi / 16), 0.081 * math.sin(i * pi / 16))
                for i in range(225)
            ],
            0.0105,
            self.yellow,
            spring,
        )
        pad = self.obj("Foam • compression", None, (1.11, 0, 0), parent=sled)
        for x, r, h, m, b in [
            (-0.055, 0.244, 0.11, self.rubber, 0.023),
            (-0.019, 0.247, 0.021, self.edge, 0.005),
            (-0.080, 0.245, 0.009, self.edge, 0.002),
            (-0.04, 0.2448, 0.004, self.black, 0.001),
        ]:
            disk("Energy absorber", (x, 0, 0), r, h, m, b, parent=pad, n=96)
        for i in range(48):
            a = i * pi / 24
            tick = box(
                "Index",
                (-0.055, 0.244 * math.cos(a), 0.244 * math.sin(a)),
                (0.015 if i % 4 == 0 else 0.007, 0.002, 0.004),
                self.paint if i % 4 == 0 else self.black,
                parent=pad,
            )
            tick.rotation_euler.x = a
        for r, w, m in [
            (0.209, 0.003, self.edge),
            (0.187, 0.0013, self.paint),
            (0.122, 0.0024, self.paint),
            (0.064, 0.0016, self.paint),
        ]:
            self.trace(
                "Bullseye",
                [(-0.1101, r * math.cos(i * pi / 64), r * math.sin(i * pi / 64)) for i in range(128)],
                w,
                m,
                pad,
                True,
            )
        disk("Bullseye / centre", (-0.1104, 0, 0), 0.034, 0.001, self.paint, parent=pad)
        for f, x, compression in response():
            sled.location.x = x
            spring.scale.x = 1 - x / 0.238
            pad.scale = (1 - compression / 0.11, 1 + compression * 0.53, 1 + compression * 0.53)
            for obj, path in [(sled, "location"), (spring, "scale"), (pad, "scale")]:
                obj.keyframe_insert(data_path=path, frame=f)

    def dust(self):
        self.layer("E   IMPACT   /   Powder")
        rng = random.Random(117)
        m = bpy.data.materials.new("Hall / chalk scatter")
        m.use_nodes = True
        tree = m.node_tree
        tree.nodes.remove(tree.nodes.get("Principled BSDF"))
        node = tree.nodes.new("ShaderNodeVolumeScatter")
        node.inputs["Color"].default_value = (0.84, 0.70, 0.53, 1)
        node.inputs["Anisotropy"].default_value = 0.21
        tree.links.new(node.outputs[0], tree.nodes.get("Material Output").inputs["Volume"])
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.location = (-750, 0)
        noise.inputs["Scale"].default_value = 4
        density = tree.nodes.new("ShaderNodeMapRange")
        density.location = (-440, 0)
        density.inputs["From Min"].default_value = 0.39
        density.inputs["From Max"].default_value = 0.71
        tree.links.new(noise.outputs[0], density.inputs[0])
        # Dissolve the boundary of each expanding volume, keeping fine detail inside.
        coords = tree.nodes.new("ShaderNodeTexCoord")
        coords.location = (-1040, -340)
        dist = tree.nodes.new("ShaderNodeVectorMath")
        dist.operation = "DISTANCE"
        dist.location = (-750, -335)
        dist.inputs[1].default_value = (0.5, 0.5, 0.5)
        falloff = tree.nodes.new("ShaderNodeMapRange")
        falloff.location = (-440, -350)
        falloff.inputs["From Min"].default_value = 0.06
        falloff.inputs["From Max"].default_value = 0.48
        falloff.inputs["To Min"].default_value = 1.0
        falloff.inputs["To Max"].default_value = 0.0
        mix = tree.nodes.new("ShaderNodeMath")
        mix.operation = "MULTIPLY"
        mix.location = (-200, -150)
        tree.links.new(coords.outputs["Generated"], noise.inputs["Vector"])
        tree.links.new(coords.outputs["Generated"], dist.inputs[0])
        tree.links.new(dist.outputs["Value"], falloff.inputs[0])
        tree.links.new(falloff.outputs[0], mix.inputs[0])
        tree.links.new(density.outputs[0], mix.inputs[1])
        tree.links.new(mix.outputs[0], node.inputs["Density"])
        for f, d in [(119, 0), (121, 13), (125, 5), (132, 1.4), (145, 0)]:
            density.inputs["To Max"].default_value = d
            density.inputs["To Max"].keyframe_insert(data_path="default_value", frame=f)
        for kind, count, mat in [("Cloud", 11, m), ("Grain", 116, self.paint)]:
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=2 if kind == "Cloud" else 1, radius=1.0)
            data = bpy.data.meshes.new(kind)
            bm.to_mesh(data)
            bm.free()
            data.materials.append(mat)
            for i in range(count):
                cloud = kind == "Cloud"
                a = 2 * pi * (i + rng.random()) / count
                direction = Vector((0, math.cos(a), math.sin(a)))
                source = Vector((0.992, Y, Z)) + direction * rng.uniform(0.08, 0.196)
                speed = direction * rng.uniform(0.59, 1.41) if cloud else direction * rng.uniform(0.92, 3.08)
                speed.x = -rng.uniform(0.29, 1.03)
                p = self.obj(kind, data, source, speed.to_track_quat("Z", "Y").to_euler())
                r = rng.uniform(0.12, 0.19) if cloud else rng.uniform(0.0009, 0.0033)
                start = CONTACT + rng.randrange(2)
                end = 145 if cloud else start + rng.randrange(8, 18)
                for f in [start - 1, start + 1, start + 4, start + 7, end]:
                    t = max(0, (f - start) / 24)
                    p.location = source + speed * ((1 - math.exp(-4 * t)) / 4 if cloud else t)
                    p.location.z += 0.09 * t if cloud else -4.905 * t * t
                    s = r * ((1 - math.exp(-5 * t)) if cloud else 1.0)
                    if f < start or f >= end:
                        s = 0.000001
                    p.scale = (0.82 * s, s, 1.38 * s if cloud else 2.6 * s)
                    p.keyframe_insert(data_path="location", frame=f)
                    p.keyframe_insert(data_path="scale", frame=f)
                for f, hidden in [(start - 1, True), (start, False), (end, True)]:
                    p.hide_render = hidden
                    p.keyframe_insert(data_path="hide_render", frame=f)


def response():
    """One-sided viscoelastic pad on a damped slider, 20 substeps/frame."""
    stroke = (0.0, 0.0502, 0.0862, 0.1, 0.0887, 0.062, 0.007, -0.08)
    x = velocity = 0.0
    dt = 1 / (24 * 20)
    yield CONTACT, x, 0.0
    for frame in range(1, 73):
        a, b = stroke[min(frame - 1, 7)], stroke[min(frame, 7)]
        for i in range(1, 21):
            delta = a + (b - a) * i / 20 - x
            force = max(0.0, 3900 * delta + 43 * ((b - a) * 24 - velocity)) if delta > 0 else 0.0
            velocity += dt * (force - 804 * x - 35 * velocity) / 4.8
            x += velocity * dt
        yield CONTACT + frame, x, max(0.0, b - x)


def build(scene):
    bay = Bay(scene)
    bay.ledges()
    bay.hall()
    bay.target()
    bay.dust()
    bay.lights()
