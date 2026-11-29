"""Outils communs : réinitialisation, rendu Cycles, caméras, lumières."""
import math

import bpy
from mathutils import Vector

import config
from bible import srgb


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.preferences.addon_enable(module="cycles")
    except Exception:
        pass
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    return sc


def setup_render(sc, frame_end, out_dir, preset=None):
    preset = preset or config.PRESET
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = preset["samples"]
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    if preset.get("fast"):
        # réglages « CPU sans GPU » : GI approximée, moins de rebonds
        sc.cycles.diffuse_bounces = 1
        sc.cycles.glossy_bounces = 1
        sc.cycles.max_bounces = 3
        sc.cycles.use_fast_gi = True
        sc.cycles.adaptive_threshold = 0.05
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y = preset["res"]
    r.resolution_percentage = 100
    r.fps = config.FPS
    sc.frame_start = 1
    sc.frame_end = frame_end
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 30
    r.filepath = str(out_dir) + "/f_"
    r.use_overwrite = False      # relançable : les images existantes sont gardées
    r.use_placeholder = True     # plusieurs processus peuvent rendre en parallèle
    r.use_motion_blur = False
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass


def world(sc, color="#1A1E2C", strength=0.3):
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = srgb(color)
    bg.inputs["Strength"].default_value = strength
    sc.world = w


def light(kind, name, loc, energy, color="#FFFFFF", size=0.5, target=None, spot=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = srgb(color)[:3]
    if kind == "AREA":
        ld.size = size
    elif kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    if kind == "SPOT" and spot:
        ld.spot_size = math.radians(spot)
        ld.spot_blend = 0.6
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if target is not None:
        aim(ob, target)
    return ob


def aim(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(name, loc, target, lens=35, dof=None, fstop=2.8):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    tgt = bpy.data.objects.new(name + "_tgt", None)
    bpy.context.scene.collection.objects.link(tgt)
    tgt.location = target
    c = ob.constraints.new("TRACK_TO")
    c.target = tgt
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    if dof:
        cd.dof.use_dof = True
        cd.dof.focus_object = tgt if dof == "target" else dof
        cd.dof.aperture_fstop = fstop
    ob["tgt"] = tgt.name
    return ob, tgt


def cut(sc, frame, cam):
    m = sc.timeline_markers.new(cam.name + f"@{frame}", frame=frame)
    m.camera = cam
