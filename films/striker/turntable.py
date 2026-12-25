"""Reopen the finished rig and exhibit it on a 360 degree turntable, independently of the action."""

import sys, math, bpy
from mathutils import Matrix, Quaternion, Vector as V
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from stage import Bay

scene = bpy.context.scene
if scene.sequence_editor:
    scene.sequence_editor_clear()
for note in list(bpy.data.texts):
    if note.name.startswith("M07 | "):
        bpy.data.texts.remove(note)
scene.timeline_markers.clear()
arm = next(o for o in scene.objects if o.type == "ARMATURE")
# The camera and all scene props are rebuilt for this studio, in memory only.
bpy.data.batch_remove(ids=[o for o in scene.objects if o != arm and o.parent != arm])
arm.animation_data_clear()
for pb in arm.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
    pb.rotation_mode = "QUATERNION"


def swing(name, axis, angle):
    b = arm.pose.bones[name]
    local = b.bone.matrix_local.to_3x3().transposed() @ V(axis)
    b.rotation_quaternion = Quaternion(local, math.radians(angle))


for side, s in ((".R", -1), (".L", 1)):
    swing("upper_arm" + side, (1, 0, 0), s * 7)
    swing("forearm" + side, (0, 1, 0), -8)
    swing("foot" + side, (0, 0, 1), s * 7)
    for j, ang in enumerate((27, 32, 19)):
        for name in ("index", "middle", "ring", "little"):
            swing("%s.%02d%s" % (name, j + 1, side), (1, 0, 0), s * ang)
swing("head", (0, 1, 0), 2)
bay = Bay(scene)
bay.layer("Turntable")
# A continuous cove removes the horizon at eye height.
profile = (
    [(8, -0.082)]
    + [(-2 - 2 * math.sin(i * math.pi / 64), 1.918 - 2 * math.cos(i * math.pi / 64)) for i in range(33)]
    + [(-4, 8)]
)
back = bpy.data.meshes.new("Cyclorama")
back.from_pydata(
    [(x, y, z) for x, z in profile for y in (-12, 12)],
    [],
    [(i, i + 1, i + 3, i + 2) for i in range(0, len(profile) * 2 - 2, 2)],
)
back.materials.append(bay.black)
for p in back.polygons:
    p.use_smooth = True
bay.obj("Studio cove", back, (0, 0, 0))
bay.disk("Machined rim", (0, 0, -0.048), 0.635, 0.056, bay.steel, 0.012, "Z", n=192)
bay.disk("Pad", (0, 0, -0.018), 0.623, 0.036, bay.trim, 0.008, "Z", n=192)
for r, m, w in [(0.607, bay.amber, 0.0017), (0.502, bay.beam, 0.0023), (0.548, bay.steel, 0.0009)]:
    bay.trace(
        "Datum",
        [(r * math.cos(i * math.tau / 240), r * math.sin(i * math.tau / 240), 0) for i in range(240)],
        w,
        m,
        None,
        True,
    )
for i in range(80):
    a = i * math.tau / 80
    ob = bay.piece(
        "Index",
        (0.568 * math.cos(a), 0.568 * math.sin(a), 0),
        (0.031 if i % 5 == 0 else 0.012, 0.002, 0.0008),
        bay.yellow if i % 5 == 0 else bay.steel,
    )
    ob.rotation_euler.z = a
bay.lights()
scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.38
cam = bay.obj("Model inspection", bpy.data.cameras.new("Product"), (6.25, 0, 1.70))
cam.data.lens = 93
cam.rotation_euler = (V((0, 0, 0.911)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.frame_start = 1
scene.frame_end = 96
arm.rotation_mode = "XYZ"
for f in range(1, 98):
    arm.rotation_euler.z = math.radians(30) + math.tau * (f - 1) / 96
    arm.keyframe_insert("rotation_euler", index=2, frame=f)
scene.frame_set(1)
scene.render.resolution_percentage = 100
scene.render.resolution_x = 720
scene.render.resolution_y = 900
scene.render.filepath = "//out/orbit/"
scene.cycles.samples = 3
scene.cycles.max_bounces = 2
scene.cycles.volume_bounces = 0
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "M07-studio.blend"), compress=True)
