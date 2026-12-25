"""Run from a copy in memory of ../M07.blend. No geometry is reconstructed."""

from pathlib import Path
from math import radians
from types import SimpleNamespace
from functools import partial
import sys, os
import bpy
from mathutils import Quaternion, Vector as V

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import motion, legs, hands, chassis
import combo_motion, arena, shots


def rig(arm):
    arm.animation_data_clear()
    for b in arm.pose.bones:
        b.matrix_basis.identity()
    # All three solvers use the same world-space samples.
    base = motion.pose
    try:
        contacts = {hit for hit, _, _ in combo_motion.STRIKES}
        arrivals = {f: x - c for f, x, c in arena.spring() if f in contacts}
        print("Sled offsets at impact", arrivals)
        motion.pose = partial(combo_motion.pose, arrivals=arrivals)
        motion.animate(arm)
        legs.animate(arm)
        anchors = {}
        pairs = []
        for bone in arm.data.bones:
            if ".body." in bone.name:
                pair = (bone.name, bone.name.replace(".body.", ".rod."))
                pairs.append(pair)
                for name in pair:
                    b = arm.data.bones[name]
                    anchors[name] = (b.head_local.copy(), b.tail_local.copy(), b.parent.name)
        assert len(pairs) == 14
        chassis.Machine.animate(SimpleNamespace(extra=anchors, cylinders=pairs, panels={}), arm)
    finally:
        motion.pose = base

    def animate_rot(name, axis, deg, keys):
        pb = arm.pose.bones[name]
        pb.rotation_mode = "QUATERNION"
        for f, g in keys:
            pb.rotation_quaternion = Quaternion(axis, radians(deg * g))
            pb.keyframe_insert("rotation_quaternion", frame=f, group=name)

    for side, s in motion.SIDES:
        for k, (digit, _, _) in enumerate(hands._chains()):
            thumb = digit == "thumb"
            axis = V((0, -1, 0) if thumb else (s, 0, 0))
            for i, a in enumerate((29, 38, 17) if thumb else (73, 67, 47), 1):
                name = f"{digit}.{i:02d}{side}"
                local = arm.data.bones[name].matrix_local.to_3x3().transposed() @ axis
                lag = 6 if thumb else 3 - k
                animate_rot(
                    name,
                    local,
                    a * (0.84 if thumb else 0.77 - 0.045 * k),
                    [(1, 0.27), (12 + lag, 0.31), (22 + lag, 0), (146, 0), (174 + lag, 0.35), (192, 0.66)],
                )
    gain = {
        "Mandible": 3,
        "Auditory iris": 175,
        "Brow": 5,
        "Deltoid": 15,
        "Bicep": 27,
        "Transmission": 18,
        "Elbow race": 47,
        "Wrist race": 51,
        "Shoulder": 34,
        "Intake": 32,
        "Exhaust": 38,
        "Gauntlet": 37,
    }
    for b in arm.data.bones:
        k = b.name.split(".")[0]
        if k not in gain:
            continue
        side = -1 if b.name.endswith(".R") else 1
        if k == "Auditory iris":
            keys = [(1, 0), (75, 0.22), (99, 0.64), (192, 1)]
        elif k == "Brow":
            keys = [(1, 0.30), (22, 0.15), (60, 0.8), (78, 0.2), (94, 1), (124, 0.15), (192, 0.32)]
        elif k in ["Shoulder", "Intake", "Exhaust", "Gauntlet"]:
            keys = [
                (1, 0.06),
                (36, 0.24),
                (47, 0.7),
                (65, 0.89),
                (87, 0.39),
                (120, 0.26),
                (134, 1),
                (155, 0.65),
                (192, 0.1),
            ]
        else:
            keys = [
                (1, 0.48),
                (34, 0.53),
                (44, 1 if side > 0 else 0.28),
                (52, 0.31),
                (61, 1 if side < 0 else 0.27),
                (75, 0.51),
                (94, 0.71),
                (115, 0.33),
                (130, 1 if side < 0 else 0.4),
                (156, 0.48),
                (192, 0.19),
            ]
        direction = 1 if k in ["Auditory iris", "Brow", "Mandible", "Elbow race"] else side
        animate_rot(b.name, (0, 1, 0), gain[k] * direction, keys)
    arm.animation_data.action.name = "M07 | jab · cross · roll · counter"


def main():
    scene = bpy.context.scene
    arm = next(o for o in scene.objects if o.type == "ARMATURE")
    assert len(arm.data.bones) == 167 and len(arm.children) == 2968
    scene.timeline_markers.clear()
    if scene.sequence_editor:
        scene.sequence_editor_clear()
    # Keep the original room, its lights and the sprung dynamometer.
    bpy.data.batch_remove(
        ids=[o for o in scene.objects if o.type == "CAMERA" or o.name.startswith(("Cloud", "Grain"))]
    )
    scene.frame_set(1)
    rig(arm)
    arena.build(scene)
    shots.direct(scene)
    scene.render.filepath = "//out/film/"
    scene.render.use_persistent_data = True
    scene.cycles.samples = int(os.getenv("SAMPLES", "3"))
    scene.cycles.use_animated_seed = False
    scene.cycles.max_bounces = 3
    scene.cycles.volume_bounces = 1
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 12
    if (HERE / "round2.wav").is_file():
        strip = scene.sequence_editor_create().strips.new_sound("M07 | Round 2", str(HERE / "round2.wav"), 1, 1)
        strip.sound.pack()
    scene.frame_set(1)
    text = bpy.data.texts.get("M07 | 使用说明") or bpy.data.texts.new("M07 | 使用说明")
    text.clear()
    text.write("""试击 07 · 第二回合　/　24 fps　/　192 帧
空格播放。选择 07 · Rig 进入姿态模式，在视口开启覆盖显示，按需展开骨骼集合。
26、35 帧进步　42 帧左刺拳　59 帧右直拳
75 帧反击警报　95 帧下潜避开横扫　127 帧反击
159、172 帧撤步　183 帧通过
改变主动作后重新运行组合拳脚本，更新活塞和弹簧靶的关键帧。
驱动臂在 Counterweight 集合中，绕竖直轴转动。
""")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "M07-II.blend"), compress=True)


if __name__ == "__main__":
    main()
