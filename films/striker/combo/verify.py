"""Verify the saved rig and timing with Blender's evaluated transforms, with no render pass."""

import bpy
import numpy as np
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as screen

scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
parts = list(arm.children)
assert len(parts) == 2968 and len(arm.data.bones) == 167
assert len(scene.timeline_markers) == 9
if scene.sequence_editor:
    assert any(s.sound.packed_file for s in scene.sequence_editor.strips if s.type == "SOUND")
target = scene.objects["Energy absorber"]
sweep = scene.objects["Counter pad"]
sole = {s: [o for o in parts if o.parent_bone in ("foot." + s, "toe." + s)] for s in "LR"}
fists = {s: [o for o in parts if "Ceramic striker" in o.name and o.parent_bone.endswith("." + s)] for s in "LR"}
assert all(len(v) == 4 for v in fists.values())
head = [o for o in parts if o.parent_bone == "head"]


def extreme(objects, index, fn):
    def bound(o):
        vec = o.matrix_world[index]
        return fn(vec.xyz.dot(v.co) for v in o.data.vertices) + vec.w

    return fn(map(bound, objects))


# Cache rigid rest vertices in local bone space. During the pass, compute
# actual vertex distance to the envelope of the rotating cylindrical pad.
def capsule_setup():
    groups = {}
    for o in parts:
        key = o.parent_bone
        if key.split(".")[0] in ("foot", "shin", "thigh", "toe", "patella", "pelvis"):
            continue
        b = arm.pose.bones[key]
        m = np.asarray(b.matrix.inverted() @ o.matrix_world, dtype=np.float32)
        verts = np.empty((len(o.data.vertices), 3), dtype=np.float32)
        o.data.vertices.foreach_get("co", verts.ravel())
        groups.setdefault(key, []).append(verts @ m[:3, :3].T + m[:3, 3])
    return [(arm.pose.bones[k], np.vstack(v)) for k, v in groups.items()]


def margin(groups):
    inv = sweep.matrix_world.inverted()
    result = (10.0, "")
    for bone, points in groups:
        mat = np.asarray(inv @ bone.matrix, dtype=np.float32)
        q = points @ mat[:3, :3].T + mat[:3, 3]
        q[:, 2] = np.maximum(np.abs(q[:, 2]) - 0.494, 0)
        result = min(result, (float(np.sqrt(np.einsum("ij,ij->i", q, q).min())) - 0.067, bone.name))
    return result


scene.frame_set(1)
groups = capsule_setup()
near = (10.0, 0, "")
gap_floor = []
motion = {42: "L", 59: "R", 127: "R"}
framing = []
for f in range(1, 193):
    scene.frame_set(f)
    landed = min(extreme(sole[s], 2, min) for s in "RL")
    gap_floor.append(landed)
    if f in [26, 35, 159, 172]:
        s = "L" if f in [26, 172] else "R"
        gap = extreme(sole[s], 2, min)
        print("PLANT", f, s, round(gap * 1000, 4), "mm")
        assert abs(gap) < 0.001
    for at, s in motion.items():
        if at - 1 <= f <= at + 5:
            face = extreme([target], 0, min)
            x = extreme(fists[s], 0, max)
            print(
                "CONTACT",
                f,
                s,
                "fist",
                round(x, 5),
                "face",
                round(face, 5),
                "gap mm",
                round((face - x) * 1000, 4),
            )
            if at <= f <= at + 3:
                assert abs(face - x) < 0.0015
            assert face - x > -0.0015
    if 85 <= f <= 106:
        gap, name = margin(groups)
        near = min(near, (gap, f, name))
    if scene.camera.name[:2] in ("01", "02", "05", "06", "08"):
        crown = max(screen(scene, scene.camera, o.matrix_world @ V(p)).y for o in head for p in o.bound_box)
        framing.append((crown, f))
print(
    "PAD_CLEARANCE",
    near,
    "MIN/MAX CONTACT HEIGHT",
    min(gap_floor),
    max(gap_floor),
    "MAX VISIBLE HEAD",
    max(framing),
)
assert near[0] > 0.02 and max(gap_floor) < 0.001
for frame in [34, 49, 70, 150, 189]:
    scene.frame_set(frame)
    states = []
    for name in ["Strike 01", "Strike 02", "Strike 03", "Completed"]:
        bs = bpy.data.materials["Hall / " + name].node_tree.nodes.get("Principled BSDF")
        states.append(int(bs.inputs["Emission Strength"].default_value > 1))
    print("LIGHTS", frame, states)
    assert sum(states) == [34, 49, 70, 150, 189].index(frame)
