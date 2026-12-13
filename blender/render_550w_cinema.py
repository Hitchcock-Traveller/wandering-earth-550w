"""Build and render the MOSS 550W Cycles cinema studio in Blender 3.6.5."""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
ASSETS = BASE / "assets"
sys.path.insert(0, str(BASE))
import shaders

FRONT = (math.pi / 2, 0, 0)
REAR = (math.pi / 2, 0, math.pi)
def aim(obj, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
def plane(name, center, size, rotation, material):
    bpy.ops.mesh.primitive_plane_add(size=1, location=center, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    return obj
def artwork() -> None:
    # Exact CAD surface planes (1 mm = 0.001 m, Front=-Y, Rear=+Y, Ground=Z=0):
    # Front bezel Y=-28.0 mm, control sub-plate Y=-24.2 mm, OLED cavity Y=-25.35 mm,
    # Rear bezel Y=+28.0 mm, Rear I/O faceplate Y=+24.6 mm.
    specs = (
        ("OLED_HUD_2048", (0.036, -0.02535, 0.089), (0.0482, 0.0162), FRONT, "oled_hud.png", True),
        ("Silkscreen_Front_Top", (0.0, -0.02818, 0.1092), (0.132, 0.0068), FRONT, "decal_front_top.png", False),
        ("Silkscreen_Front_Mid", (0.0, -0.02818, 0.0445), (0.132, 0.0056), FRONT, "decal_front_mid.png", False),
        ("Silkscreen_Front_Controls", (0.036, -0.02438, 0.0499), (0.056, 0.0024), FRONT, "decal_front_ctrl.png", False),
        ("Silkscreen_Rear_Top", (0.0, 0.02818, 0.1065), (0.132, 0.0074), REAR, "decal_rear_top.png", False),
        ("Silkscreen_Rear_IO", (0.0, 0.02478, 0.0185), (0.120, 0.0036), REAR, "decal_rear_io.png", False),
    )
    for name, center, size, rotation, filename, is_oled in specs:
        obj = plane(name, center, size, rotation, shaders.make_decal_material(ASSETS / filename, is_oled))
        obj.visible_shadow = False


def cyclorama() -> None:
    # Seamless 360-deg dark honed-slate tabletop disc at Z=0 (never blocks rear/orbit cameras)
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=3.0, fill_type="NGON", location=(0.0, 0.0, 0.0))
    obj = bpy.context.object
    obj.name = "Studio / seamless 360 slate floor Z=0"
    obj.data.materials.append(shaders.make_slate_table_material())


def area(name, location, target, color, power, size, size_y, spread=95):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = color
    data.shape = "RECTANGLE"
    data.size = size
    data.size_y = size_y
    data.spread = math.radians(spread)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    aim(obj, target)
    return obj


def lighting() -> None:
    # Balanced 360-deg cinema commercial softbox rig + grazing copper heatsink bounce
    area("Key / front-left softbox", (-0.34, -0.46, 0.56), (0, 0, .072), (1.0, .976, .945), 36, .42, .32, 82)
    area("Rim / right aerospace cyan strip", (.46, .18, .32), (0, 0, .078), (.54, .89, 1.0), 34, .12, .48, 78)
    area("RearKey / sculptural warm-cool key", (.38, .48, .44), (0, 0, .072), (.98, .96, .93), 32, .34, .24, 72)
    area("Fill / left warm copper bounce", (-.44, -.16, .18), (0, 0, .068), (1.0, .82, .66), 10, .34, .24, 110)
    area("LowGrazing / copper fins & louver fill", (0.0, -0.34, 0.032), (0, -0.024, .030), (1.0, .86, .74), 7, .28, .05, 85)
    area("Hair / overhead specular strip", (0.0, 0.02, 0.54), (0, 0, .110), (.93, .97, 1.0), 20, .44, .09, 72)
    world = bpy.data.worlds.new("Dark studio ambient #06090E")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (.018, .028, .044, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .14
    bpy.context.scene.world = world


def camera(name, location, target, focus, lens=65, fstop=3.5):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36
    data.clip_start = .001
    data.clip_end = 20
    data.dof.use_dof = True
    data.dof.aperture_fstop = fstop
    data.dof.aperture_blades = 9
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    aim(obj, target)
    empty = bpy.data.objects.new(f"Focus / {name}", None)
    bpy.context.collection.objects.link(empty)
    empty.location = focus
    empty.empty_display_size = .004
    data.dof.focus_object = empty
    return obj


def cameras() -> dict[str, object]:
    # Macro f/11 gives >14mm razor-sharp DOF spanning front focus collar, 1.77-IOR dome, 6-blade iris, 8 bolts & 550W badge
    return {
        "hero": camera("Cam_Hero", (.39, -.56, .245), (0, -.004, .072), (-.010, -.028, .074), 65, 4.0),
        "macro": camera("Cam_Macro_MOSS", (-.004, -.315, .092), (-.016, -.028, .075), (-.024, -.031, .076), 105, 11.0),
        "rear": camera("Cam_Rear", (-.38, .56, .240), (0, .006, .070), (0, .027, .072), 65, 4.0),
    }
def settings(scene) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 24
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.caustics_reflective = True
    scene.cycles.caustics_refractive = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.render.fps = 24
def compositor(scene) -> None:
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    layers = tree.nodes.new("CompositorNodeRLayers")
    layers.location = (-500, 100)
    glow = tree.nodes.new("CompositorNodeGlare")
    glow.glare_type = "FOG_GLOW"
    glow.quality = "HIGH"
    glow.threshold = 3.2
    glow.mix = -.74
    glow.size = 7
    glow.location = (-260, 100)
    lens = tree.nodes.new("CompositorNodeLensdist")
    lens.inputs["Distort"].default_value = .004
    lens.inputs["Dispersion"].default_value = .0004
    lens.use_fit = True
    lens.location = (-20, 100)
    output = tree.nodes.new("CompositorNodeComposite")
    output.location = (220, 100)
    tree.links.new(layers.outputs["Image"], glow.inputs["Image"])
    tree.links.new(glow.outputs["Image"], lens.inputs["Image"])
    tree.links.new(lens.outputs["Image"], output.inputs["Image"])
def build():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "GLB" / "moss_550w_pro_hq.glb"))
    shaders.upgrade_all_materials()
    artwork()
    cyclorama()
    lighting()
    cams = cameras()
    scene = bpy.context.scene
    settings(scene)
    compositor(scene)
    scene.camera = cams["hero"]
    scene.render.resolution_x = 3840
    scene.render.resolution_y = 2160
    scene.cycles.samples = 128
    scene.cycles.adaptive_threshold = .015
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE / "moss_550w_cinema.blend"))
    return scene, cams
def render_still(scene, cam, path, width, height, samples, threshold) -> None:
    scene.camera = cam
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.cycles.samples = samples
    scene.cycles.adaptive_threshold = threshold
    scene.render.filepath = str(path)
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {path.name} | {width}x{height} | {samples}spp | elapsed={time.perf_counter() - start:.2f}s", flush=True)
def turntable(scene, args) -> None:
    radius = 0.68
    start_angle = math.atan2(-0.56, 0.39)  # begins smoothly from Hero Front 3/4 angle
    cam = camera("Cam_Orbit_360", (radius * math.cos(start_angle), radius * math.sin(start_angle), .240),
                 (0, 0, .072), (0, 0, .072), 65, 4.5)
    for frame in range(1, args.frames + 2):
        angle = start_angle + 2 * math.pi * (frame - 1) / args.frames
        cam.location = (radius * math.cos(angle), radius * math.sin(angle), .240)
        aim(cam, (0, 0, .072))
        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    for curve in cam.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
    scene.camera = cam
    scene.frame_start, scene.frame_end = 1, args.frames
    width, height = (int(v) for v in args.res.split("x"))
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.cycles.samples = args.samples
    scene.cycles.adaptive_threshold = .045
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    out_name = args.out or f"550W_MOSS_Cycles_Turntable_{height}p.mp4"
    out_path = ROOT / "renders" / out_name
    scene.render.filepath = str(out_path)
    t0 = time.perf_counter()
    bpy.ops.render.render(animation=True)
    print(f"RENDERED_VIDEO {out_path.name} | {width}x{height} | {args.frames}f@{scene.render.fps}fps | {args.samples}spp | elapsed={time.perf_counter() - t0:.2f}s", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("preview", "stills4k", "turntable4k"), required=True)
    parser.add_argument("--only", choices=("hero", "macro", "rear"))
    parser.add_argument("--frames", type=int, default=72)
    parser.add_argument("--res", default="1920x1080")
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--out", default="")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene, cams = build()
    if args.mode == "turntable4k":
        turntable(scene, args)
        return
    preview = args.mode == "preview"
    folder = ROOT / ("tmp/blender_preview" if preview else "renders")
    folder.mkdir(parents=True, exist_ok=True)
    names = ("01_hero", "02_macro", "03_rear") if preview else (
        "01_550W_4K_Hero_Studio", "02_550W_4K_Macro_MOSS_Optics", "03_550W_4K_Rear_Core_Engineering")
    for key, name in zip(("hero", "macro", "rear"), names):
        if args.only and args.only != key:
            continue
        render_still(scene, cams[key], folder / f"{name}.png", 1280 if preview else 3840,
                     720 if preview else 2160, 48 if preview else 112, .025 if preview else .015)

if __name__ == "__main__":
    main()
