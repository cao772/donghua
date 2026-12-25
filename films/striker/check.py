"""Blender check of the delivered file. Read actual mesh contacts after reopening."""

import bpy
import math

scene = bpy.context.scene
objects = scene.objects
arm = next(o for o in objects if o.type == "ARMATURE")
parts = [o for o in objects if o.type == "MESH" and o.parent == arm and o.parent_type == "BONE"]
assert len(set(o.data for o in parts)) == len(parts)
assert all(o.parent_bone in arm.data.bones for o in parts)
assert all({"Finish", "Wear"} == set(o.data.uv_layers.keys()) for o in parts)
assert any(im.packed_file and "enamel" in im.name for im in bpy.data.images)
assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, 192, 24)
assert len([m for m in scene.timeline_markers if m.camera]) == 8
if scene.sequence_editor:
    assert any(sound.packed_file for sound in bpy.data.sounds)
right = [o for o in parts if "Ceramic striker" in o.name and o.parent_bone.endswith(".R")]
assert len(right) == 4
target = objects["Energy absorber"]
sled = objects["Carriage • displacement"]
pad = objects["Foam • compression"]


def extremum(items, axis, fn):
    def each(ob):
        row = ob.matrix_world[axis]
        return fn(row.xyz.dot(v.co) for v in ob.data.vertices) + row.w

    return fn(map(each, items))


landing = {34: "R", 50: "L", 66: "R", 78: "L"}
prev = {}
peak = {name: (0, 0) for name in ["upper_arm.R", "forearm.R", "hand.R", "thigh.L", "shin.L", "head"]}
for f in range(1, 193):
    scene.frame_set(f)
    for bone in peak:
        q = arm.pose.bones[bone].matrix.to_quaternion()
        if bone in prev:
            angle = math.degrees(q.rotation_difference(prev[bone]).angle)
            peak[bone] = max(peak[bone], (min(angle, 360 - angle), f))
        prev[bone] = q.copy()
    if f in landing:
        shoe = [o for o in parts if o.parent_bone in ("foot." + landing[f], "toe." + landing[f])]
        floor = extremum(shoe, 2, min)
        print("PLANT", f, round(floor * 1000, 5), "mm")
        assert abs(floor) < 0.001
    if 118 <= f <= 127:
        face = extremum([target], 0, min)
        knuckles = extremum(right, 0, max)
        print(
            "CONTACT",
            f,
            "knuckle x",
            round(knuckles, 5),
            "face x",
            round(face, 5),
            "gap mm",
            round((face - knuckles) * 1e3, 3),
            "travel mm",
            round(1e3 * sled.location.x, 2),
            "compression mm",
            round((1 - pad.scale.x) * 110, 2),
        )
        if 120 <= f <= 123:
            assert abs(face - knuckles) < 0.0002
        assert face - knuckles > -0.0002
print("MAX FRAME ROTATION", peak)
print(
    "RIG",
    len(parts),
    "mesh objects",
    len({o.data.name for o in parts}),
    "mesh datablocks",
    sum(len(o.data.loop_triangles) for o in parts),
    "triangles",
    len(arm.data.bones),
    "bones",
    len({o.parent_bone for o in parts}),
    "bones with direct geometry",
)
