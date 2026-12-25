"""Run in Blender 5.3, with --python-exit-code 1."""

import sys, os, json
from pathlib import Path
import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tooling import coatings, uv_pair
from chassis import Machine
import motion, hands, legs, stage


def hardware(scene):
    scene.render.engine = "CYCLES"
    cp = bpy.context.preferences.addons["cycles"].preferences
    for mode in ["METAL", "OPTIX", "CUDA", "HIP"]:
        try:
            cp.compute_device_type = mode
            cp.refresh_devices()
            if not any(x.type == mode for x in cp.devices):
                continue
            for x in cp.devices:
                x.use = x.type == mode
            scene.cycles.device = "GPU"
            break
        except (TypeError, RuntimeError):
            pass
    scene.cycles.samples = int(os.getenv("SAMPLES", "4"))
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    scene.cycles.volume_bounces = 1
    scene.cycles.sample_clamp_indirect = 3
    scene.cycles.use_adaptive_sampling = False
    scene.render.use_persistent_data = True
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 192
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = int(os.getenv("PERCENT", "100"))
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15
    scene.render.filepath = "//out/film/"
    scene.render.film_transparent = False
    scene.render.use_motion_blur = False


def assembly(scene):
    mats = coatings(ROOT / "assets/enamel.png")
    parts = []

    def take(o, key):
        parts.append((o, key))

    machine = Machine(take, mats)
    rest = motion.REST
    hb = hands.bones(rest)
    lb = legs.bones(rest)
    arm = motion.create_rig({**machine.extra, **hb, **lb})
    print("Rig", len(arm.data.bones), "bones, upper", len(machine.extra), flush=True)
    hands.build(rest, take, mats)
    legs.build(rest, take, mats)
    master = bpy.data.collections.new("M07  |  Hardware")
    scene.collection.children.link(master)
    groups = {}
    for label, keys in [
        ("01 | Main chains", rest),
        ("02 | Mechanical drives", machine.extra),
        ("03 | Digits", hb),
        ("04 | Suspension", lb),
    ]:
        collection = arm.data.collections.new(label)
        for key in keys:
            collection.assign(arm.data.bones[key])
        collection.is_visible = keys is rest

    def module(b):
        names = []
        while b:
            names.append(b.name)
            b = b.parent
        for ix, word in enumerate(
            [
                "head",
                "neck",
                "hand",
                "forearm",
                "upper_arm",
                "clavicle",
                "toe",
                "foot",
                "shin",
                "thigh",
                "chest",
                "spine",
                "pelvis",
            ]
        ):
            for name in names:
                if name.split(".")[0] == word:
                    return "%02d | %s" % (ix + 1, name)
        return "00 | root"

    parents = {}
    for bone in arm.data.bones:
        name = module(bone)
        if name not in groups:
            g = bpy.data.collections.new(name)
            master.children.link(g)
            groups[name] = g
        parents[bone.name] = (
            groups[name],
            (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted(),
        )
    for o, key in parts:
        group, inv = parents[key]
        group.objects.link(o)
        if o.name in scene.collection.objects:
            scene.collection.objects.unlink(o)
        o.parent = arm
        o.parent_type = "BONE"
        o.parent_bone = key
        o.matrix_parent_inverse = inv
        uv_pair(o.data)
        # Keep machining inexpensive while drafting, then make even repeated
        # bearings single-user for independent editing in the delivered file.
        if o.data.users > 1:
            o.data = o.data.copy()
    print("Geometry complete", len(parts), flush=True)
    motion.animate(arm)
    hands.animate(arm)
    legs.animate(arm)
    machine.animate(arm)
    scene.frame_set(1)
    mesh = [o.data for o, b in parts]
    stats = {
        "objects": len(mesh),
        "unique_meshes": len(set(mesh)),
        "triangles": sum(len(m.loop_triangles) for m in mesh),
        "bones": len(arm.data.bones),
        "uv_sets": sorted({len(m.uv_layers) for m in mesh}),
        "bound_bones": len({b for _, b in parts}),
    }
    print("METRICS", stats, flush=True)
    (ROOT / "out/rig.json").write_text(json.dumps(stats, indent=2))
    for f in (120, 123):
        scene.frame_set(f)
        front = max(
            (o.matrix_world @ p.co).x for o, b in parts if b in hb and b.endswith(".R") for p in o.data.vertices
        )
        print("FIST", f, "outer limit", front, flush=True)
    scene.frame_set(1)
    return arm


def camera(scene):
    import cinematography

    cinematography.build(scene)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    (ROOT / "out").mkdir(exist_ok=True)
    hardware(scene)
    assembly(scene)
    refs = [ROOT / "assets/M07.png", *sorted((ROOT / "out/sections").glob("*.png"))]
    for ref in refs:
        im = bpy.data.images.load(str(ref))
        im.name = "M07 - reference - " + ref.name
        im.use_fake_user = True
        im.pack()
    stage.build(scene)
    camera(scene)
    if (ROOT / "impact.wav").exists():
        strip = scene.sequence_editor_create().strips.new_sound("07 | Foley", str(ROOT / "impact.wav"), 1, 1)
        strip.sound.pack()
    text = bpy.data.texts.new("M07 | 使用说明")
    text.write("""试击 07     /     24 fps     /     1–192 帧

按空格预览。小键盘 0 退出摄影机，在视口右上角切换覆盖显示。
选择 07 · Rig，切到姿态模式。骨骼属性里打开 Mechanical drives、Digits、Suspension 三个骨骼集合，可分别调整驱动器、手指和下肢联动。
34 / 50 / 66 / 78   脚跟落地
90–98   五指合拢
112   蓄力最低点
120–123   右拳压入靶面
124–140   回弹与撤拳

M07 | Hardware 按解剖区域组织零件，网格已各自独立，可单件改形。
图像编辑器中选择 M07 - reference - M07.png 查看三视图。Finish 用于漆色，Wear 用于粗糙度和微小凹凸。
关节轨迹已烘成关键帧。大幅修改主动作时，同步检查活塞、拳面和测力靶。
""")
    scene.render.use_sequencer = False
    scene.sync_mode = "AUDIO_SYNC"
    scene.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_perspective = "CAMERA"
            view.overlay.show_overlays = False
            view.shading.color_type = "MATERIAL"
            view.shading.show_cavity = True
            view.shading.cavity_type = "BOTH"
            view.clip_start = 0.01
            view.clip_end = 200
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / os.getenv("PROJECT", "M07.blend")), compress=True)
    print("Ready", flush=True)


if __name__ == "__main__":
    main()
