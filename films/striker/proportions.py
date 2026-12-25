"""First-pass silhouette guide. Section dimensions picked from M07.png's front and side."""

import math, bpy
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(root / "out/guide/")
scene.display.render_aa = "FXAA"
shade = scene.display.shading
shade.light = "STUDIO"
shade.color_type = "OBJECT"
shade.show_cavity = True
shade.cavity_type = "BOTH"
white = (0.74, 0.7, 0.62, 1)
black = (0.054, 0.062, 0.07, 1)
orange = (1, 0.121, 0.018, 1)


def piece(name, y, sections, c=white):
    n = 32
    v = [
        (
            (x + rx * math.cos(i * math.tau / n)) * 0.001,
            (y + ry * math.sin(i * math.tau / n)) * 0.001,
            z * 0.001,
        )
        for z, rx, ry, x in sections
        for i in range(n)
    ]
    faces = [tuple(reversed(range(n))), tuple(range(len(v) - n, len(v)))]
    for j in range(0, len(v) - n, n):
        for i in range(n):
            a = j + i
            b = j + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], faces)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.color = c


piece("Pelvis", 0, [(895, 56, 42, 3), (965, 94, 155, 0), (1066, 77, 123, 0)])
piece("Waist", 0, [(963, 81, 112, 0), (1140, 74, 89, 0), (1285, 106, 143, 0)], black)
piece(
    "Chest",
    0,
    [(1234, 95, 117, 0), (1370, 123, 156, 5), (1430, 135, 177, 6), (1508, 100, 151, 0), (1530, 91, 91, 0)],
)
piece("Neck", 0, [(1520, 75, 89, 0), (1645, 63, 56, 0)], black)
piece("Jaw", 0, [(1630, 39, 32, 57), (1707, 109, 84, 10), (1755, 114, 91, 5)])
piece("Visor", 0, [(1675, 65, 52, 51), (1734, 125, 88, 10), (1790, 118, 86, 6), (1840, 79, 63, 4)], black)
piece("Crown", 0, [(1785, 122, 87, 1), (1832, 91, 72, 0), (1859, 60, 49, 0), (1867, 26, 21, 0)])
for s in (-1, 1):
    a = s * 255
    k = s * 113
    piece("Neck cap", s * 88, [(1706, 33, 11, -13), (1751, 51, 22, -13), (1795, 26, 10, -13)], black)
    piece("Thigh", k, [(580, 57, 54, 0), (718, 90, 78, 4), (864, 82, 86, -2), (920, 66, 60, 0)])
    piece("Knee", k, [(440, 42, 46, 0), (525, 68, 66, 0), (663, 49, 56, 0)], black)
    piece("Shin", k, [(141, 52, 41, 0), (370, 83, 66, -9), (449, 75, 73, -8), (492, 52, 52, 0)])
    piece("Boot", k, [(0, 156, 83, 68), (46, 151, 78, 68), (110, 91, 74, 15), (181, 52, 44, 0)], black)
    piece("Armature", a, [(1060, 53, 52, 0), (1280, 60, 55, 0), (1488, 69, 64, 0)], black)
    piece(
        "Pauldron",
        a,
        [(1383, 75, 72, 0), (1475, 96, 88, 0), (1527, 79, 69, 0), (1559, 46, 44, 0)],
        orange if s < 0 else white,
    )
    piece("Forearm", a, [(880, 47, 42, 0), (1037, 73, 68, 0), (1113, 58, 49, 0)])
    piece("Fist", a, [(717, 46, 45, 0), (755, 64, 56, 0), (840, 59, 46, 0), (885, 33, 30, 0)], black)
cam = bpy.data.objects.new("Silhouette", bpy.data.cameras.new("Study"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 2.1
scene.frame_start = 1
scene.frame_end = 72
for i in range(72):
    a = math.tau * i / 72
    cam.location = (4 * math.cos(a), -4 * math.sin(a), 1.1)
    cam.rotation_euler = (Vector((0, 0, 0.94)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=i + 1)
    cam.keyframe_insert("rotation_euler", frame=i + 1)
bpy.ops.render.render(animation=True)
