"""Round two: the body mechanics and the miss each read in a continuous wide shot."""

from math import radians
import bpy
from mathutils import Vector as V, Quaternion


def direct(scene):
    def lens(name, start, end, first, last, mm, shake=(), stop=5.6):
        camera = bpy.data.cameras.new(name)
        o = bpy.data.objects.new(name, camera)
        scene.collection.objects.link(o)
        camera.lens = mm
        camera.clip_start = 0.015
        camera.clip_end = 100.0
        camera.dof.use_dof = True
        camera.dof.aperture_fstop = stop
        camera.dof.aperture_blades = 9
        o.rotation_mode = "QUATERNION"
        prev = None
        for f in range(start, end + 1):
            u = (f - start) / (end - start)
            t = (u + u * u * (3 - 2 * u)) * 0.5

            def vec(i):
                return V(first[i]).lerp(V(last[i]), t)

            c, p = vec(0), vec(1)
            roll = first[2] * (1 - t) + last[2] * t
            for hit, gain in shake:
                df = f - hit
                tremor = {0: 0, 1: -0.014, 2: 0.006, 3: 0.011, 4: -0.002, 5: -0.004, 6: 0.001, 7: 0.002}.get(
                    df, 0
                ) * gain
                p.z += tremor
                c.x += tremor * 0.43
                roll += tremor * 29.0
            q = (p - c).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), radians(roll))
            if prev:
                q.make_compatible(prev)
            prev = q.copy()
            o.rotation_quaternion = q
            o.location = c
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
            camera.dof.focus_distance = (p - c).length + first[3] * (1 - u) + last[3] * u
            camera.dof.keyframe_insert("focus_distance", frame=f)
        scene.timeline_markers.new(name, frame=start).camera = o
        if start == 1:
            scene.camera = o

    lens(
        "01 | Lock",
        1,
        18,
        ((1.48, -0.98, 1.586), (0.11, -0.025, 1.552), 0, -0.05),
        ((1.31, -0.805, 1.555), (0.085, -0.021, 1.522), -3, -0.09),
        54,
        stop=4,
    )
    lens(
        "02 | Step in",
        19,
        49,
        ((0.94, -4.71, 0.67), (0.51, -0.06, 0.976), 0, -0.09),
        ((-0.16, -4.29, 0.875), (0.575, -0.06, 0.976), 0, -0.09),
        37.5,
        [(42, 0.7)],
    )
    lens(
        "03 | Two",
        50,
        71,
        ((-0.679, -2.6, 1.803), (0.608, -0.1, 1.407), -4, -0.085),
        ((-0.367, -2.367, 1.483), (0.674, -0.092, 1.411), 0, 0),
        51,
        [(59, 1.15)],
    )
    lens(
        "04 | Armed",
        72,
        84,
        ((0.778, -1.29, 1.86), (1.59, -0.113, 1.745), 0, -0.097),
        ((0.49, -1.60, 1.94), (1.457, -0.136, 1.743), 4, -0.09),
        52,
        stop=4,
    )
    lens(
        "05 | Slip",
        85,
        110,
        ((-0.696, -3.94, 1.065), (0.61, 0, 1.063), 0, -0.08),
        ((0.38, -4.245, 0.815), (0.54, 0, 1.014), -2, -0.04),
        33,
    )
    lens(
        "06 | Load",
        111,
        121,
        ((1.453, -1.495, 1.164), (0.105, -0.04, 1.401), -5, -0.25),
        ((1.194, -1.563, 1.232), (0.195, -0.04, 1.393), -2, -0.16),
        44,
        stop=4.5,
    )
    lens(
        "07 | Drive",
        122,
        148,
        ((-0.328, -2.384, 2.15), (0.66, -0.1, 1.386), 2, -0.024),
        ((-0.879, -2.33, 1.652), (0.77, -0.08, 1.411), -3, 0),
        48,
        [(127, 1.7)],
    )
    lens(
        "08 | Reset",
        149,
        179,
        ((-0.212, -4.577, 0.887), (0.59, 0, 1.003), 0, -0.1),
        ((0.746, -5.068, 1.243), (0.44, 0, 1.00), 0, -0.1),
        39,
    )
    lens(
        "09 | Clear",
        180,
        192,
        ((1.503, -1.148, 1.562), (1.657, -0.351, 1.454), 1, 0),
        ((1.529, -1.069, 1.518), (1.657, -0.351, 1.454), 0, 0),
        47,
        stop=6.3,
    )
