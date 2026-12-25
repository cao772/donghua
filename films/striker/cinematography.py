from mathutils import Vector as V
import bpy


def build(scene):
    def shoot(title, start, end, a, b):
        cam = bpy.data.objects.new(title, bpy.data.cameras.new(title))
        scene.collection.objects.link(cam)
        cam.data.clip_start = 0.025
        cam.data.clip_end = 120
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = 4.5
        cam.data.dof.aperture_blades = 8
        for f, setting in [(start, a), (end, b)]:
            c, t, l, d = setting
            cam.location = c
            cam.rotation_euler = (V(t) - V(c)).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens = l
            cam.data.dof.focus_distance = (V(t) - V(c)).length + d
            cam.data.dof.keyframe_insert("focus_distance", frame=f)
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)
            cam.data.keyframe_insert("lens", frame=f)
        if start == 120:
            for offset, shake in [
                (1, (-0.004, 0.002, -0.015)),
                (3, (0.004, 0, 0.013)),
                (5, (-0.002, 0, -0.006)),
                (8, (0, 0, 0.0015)),
                (10, (0, 0, 0)),
            ]:
                cam.location = V(a[0]).lerp(V(b[0]), offset / (end - start)) + V(shake)
                cam.keyframe_insert("location", frame=start + offset)
        scene.timeline_markers.new(title, frame=start).camera = cam
        if start == 1:
            scene.camera = cam

    shoot(
        "01 | Ready",
        1,
        22,
        ((-0.62, -0.885, 1.655), (-1.365, -0.033, 1.672), 60, -0.074),
        ((-0.54, -1.17, 1.607), (-1.30, -0.03, 1.635), 57, -0.06),
    )
    shoot(
        "02 | Plant",
        23,
        44,
        ((-0.49, -1.98, 0.205), (-1.20, 0, 0.405), 45, -0.06),
        ((-0.06, -2.02, 0.265), (-0.83, 0, 0.412), 45, -0.06),
    )
    shoot(
        "03 | Range",
        45,
        83,
        ((1.20, -5.50, 1.01), (-0.37, 0, 0.95), 48, -0.08),
        ((0.75, -5.14, 1.11), (0.063, 0, 0.965), 46, -0.08),
    )
    shoot(
        "04 | Guard",
        84,
        106,
        ((1.38, -1.37, 1.35), (0.126, -0.065, 1.404), 43, -0.093),
        ((1.25, -1.19, 1.5), (0.12, -0.058, 1.471), 44, -0.096),
    )
    shoot(
        "05 | Cross",
        107,
        119,
        ((-0.42, -4.48, 1.12), (0.38, -0.04, 0.996), 41, 0),
        ((-0.52, -4.39, 1.18), (0.41, -0.04, 0.98), 40, 0),
    )
    shoot(
        "06 | Contact",
        120,
        137,
        ((-0.378, -2.23, 1.635), (0.76, -0.09, 1.439), 57, 0),
        ((-0.45, -2.43, 1.58), (0.665, -0.065, 1.421), 57, 0),
    )
    shoot(
        "07 | Recover",
        138,
        167,
        ((-0.81, -4.65, 1.38), (0.42, 0, 0.971), 41, 0),
        ((0.24, -5.11, 0.96), (0.51, 0, 0.976), 45, 0),
    )
    shoot(
        "08 | Hold",
        168,
        192,
        ((1.78, -1.49, 1.571), (0.174, -0.01, 1.55), 66, -0.048),
        ((1.65, -1.184, 1.66), (0.154, -0.02, 1.563), 64, -0.032),
    )
