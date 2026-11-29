"""Décor : le café « La Petite Lune » (scènes 1 et 9).

Pièce : x de -6 à 5, y de -4.5 à 4, hauteur 3.2 m.
Comptoir au fond (y≈3), grande vitrine sur rue à gauche du fond,
porte d'entrée sur le mur gauche (x=-6, y entre 0.4 et 1.6).
"""
import math
import random

import bmesh
import bpy

import scenekit as K
from bible import srgb
from characters import _link, _mesh_obj, capsule, ellipsoid, empty, material, torus

ROOM = dict(x0=-6.0, x1=5.0, y0=-4.5, y1=4.0, h=3.2)
DOOR = dict(y0=0.4, y1=1.6, h=2.25)
WINDOW = dict(x0=-5.2, x1=-1.8, z0=0.9, z1=2.6)
COUNTER = dict(x0=-1.0, x1=3.6, y0=2.75, y1=3.45, h=1.05)
HIGH_TABLE = (2.0, 0.85)
TABLES = [(-4.0, -1.5), (-1.4, -2.7), (1.2, -2.4), (3.7, -0.9), (-3.4, 3.0)]


def box(name, size, mat, loc, rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return _link(bpy.data.objects.new(name, me), parent, loc, rot)


def cylinder(name, r, depth, mat, loc, rot=(0, 0, 0), verts=32, r2=None, parent=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = len(p.vertices) == 4
    me.materials.append(mat)
    return _link(bpy.data.objects.new(name, me), parent, loc, rot)


def _tex_mat(name, kind, c1, c2, mortar=None, scale=1.0, rough=0.6, extra=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    if kind == "planks":
        t = nt.nodes.new("ShaderNodeTexBrick")
        t.offset = 0.5
        t.inputs["Scale"].default_value = scale
        t.inputs["Mortar Size"].default_value = 0.004
        t.inputs["Brick Width"].default_value = 1.6
        t.inputs["Row Height"].default_value = 0.16
        t.inputs["Color1"].default_value = srgb(c1)
        t.inputs["Color2"].default_value = srgb(c2)
        t.inputs["Mortar"].default_value = srgb(mortar or "#2A1A10")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 40
        n.inputs["Detail"].default_value = 6
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 0.25
        nt.links.new(mapping.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        nt.links.new(t.outputs["Color"], mix.inputs[6])
        nt.links.new(n.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    elif kind == "bricks":
        t = nt.nodes.new("ShaderNodeTexBrick")
        t.inputs["Scale"].default_value = scale
        t.inputs["Mortar Size"].default_value = 0.015
        t.inputs["Brick Width"].default_value = 0.5
        t.inputs["Row Height"].default_value = 0.2
        t.inputs["Color1"].default_value = srgb(c1)
        t.inputs["Color2"].default_value = srgb(c2)
        t.inputs["Mortar"].default_value = srgb(mortar or "#CFC3B4")
        mapping.inputs["Rotation"].default_value = (math.radians(90), 0, 0)
        nt.links.new(mapping.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    elif kind == "noise":
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 4
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = srgb(c1)
        ramp.color_ramp.elements[1].color = srgb(c2)
        nt.links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    m.diffuse_color = srgb(c1)
    return m


def emission_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = srgb(color)
    e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def text(name, body, size, mat, loc, rot=(90, 0, 0), align="CENTER", extrude=0.01):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    try:
        cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")
    except Exception:
        pass
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    return _link(ob, None, loc, rot)


def chair(name, x, y, yaw, wood):
    root = empty(name, None, (x, y, 0), (0, 0, yaw))
    cylinder(name + "_seat", 0.22, 0.05, wood, (0, 0, 0.47), parent=root)
    for a in range(4):
        ang = math.radians(45 + 90 * a)
        cylinder(name + f"_leg{a}", 0.018, 0.47, wood,
                 (0.15 * math.cos(ang), 0.15 * math.sin(ang), 0.235), parent=root, verts=8)
    box(name + "_back", (0.4, 0.04, 0.32), wood, (0, 0.2, 0.75), parent=root)
    return root


def pendant(name, x, y, z_bulb, shade_mat, bulb, power=45, shade="cone"):
    h = ROOM["h"]
    capsule(name + "_cord", 0.006, 0.006, h - z_bulb - 0.15, material("#111111", 0.5),
            None, (x, y, h))
    if shade == "cone":
        cylinder(name + "_shade", 0.06, 0.22, shade_mat, (x, y, z_bulb + 0.08), r2=0.04)
        bpy.data.objects[name + "_shade"].data.polygons.foreach_set(
            "use_smooth", [True] * len(bpy.data.objects[name + "_shade"].data.polygons))
        sh = bpy.data.objects[name + "_shade"]
        # cône ouvert vers le bas : on agrandit la base
        for v in sh.data.vertices:
            if v.co.z < 0:
                v.co.x *= 3.2
                v.co.y *= 3.2
    else:
        ellipsoid(name + "_globe", (0.1, 0.1, 0.1), emission_mat("M_globe", "#FFC98A", 0.7),
                  None, (x, y, z_bulb))
    ellipsoid(name + "_bulb", (0.045, 0.045, 0.06), bulb, None, (x, y, z_bulb))
    K.light("POINT", name + "_light", (x, y, z_bulb - 0.08), power, "#FFC98A", 0.06)


def build(seed=1):
    rnd = random.Random(seed)
    R = ROOM
    floor = _tex_mat("M_floor", "planks", "#7A4E2E", "#8F5F3A", scale=1.6, rough=0.45)
    plaster = _tex_mat("M_plaster", "noise", "#E9DCC7", "#DCCBB2", scale=3, rough=0.9)
    sage = _tex_mat("M_sage", "noise", "#7D9583", "#728A78", scale=3, rough=0.9)
    brick = _tex_mat("M_brick", "bricks", "#9C4E35", "#B5643F", scale=1.0, rough=0.85)
    wood = material("#5C3A22", 0.5, name="M_wood")
    wood_l = material("#A8774C", 0.45, name="M_wood_light")
    dark = material("#1C1C1F", 0.4, name="M_dark")
    brass = material("#C9A15A", 0.3, metal=1.0, name="M_brass")
    steel = material("#B8BCC2", 0.25, metal=1.0, name="M_steel")
    bulb = emission_mat("M_bulb", "#FFD9A0", 18)
    green_l = material("#4F7A45", 0.6, name="M_leaf")
    green_d = material("#2F5530", 0.6, name="M_leaf2")
    terracotta = material("#B0623E", 0.8, name="M_pot")
    ceramic = material("#F4F1EA", 0.25, coat=0.6, name="M_ceramic")
    choco = material("#4A2717", 0.15, coat=0.8, name="M_choco")

    # Sol / plafond
    box("floor", (R["x1"] - R["x0"], R["y1"] - R["y0"], 0.1), floor,
        ((R["x0"] + R["x1"]) / 2, (R["y0"] + R["y1"]) / 2, -0.05))
    box("ceiling", (R["x1"] - R["x0"], R["y1"] - R["y0"], 0.1), wood,
        ((R["x0"] + R["x1"]) / 2, (R["y0"] + R["y1"]) / 2, R["h"] + 0.05))
    for i, x in enumerate(range(-5, 5)):
        box(f"beam{i}", (0.18, R["y1"] - R["y0"], 0.2), wood, (x + 0.5, (R["y0"] + R["y1"]) / 2, R["h"] - 0.1))

    # Mur du fond (briques) avec vitrine
    W = WINDOW
    y = R["y1"] + 0.05
    box("wall_back_r", (R["x1"] - W["x1"], 0.1, R["h"]), brick,
        ((R["x1"] + W["x1"]) / 2, y, R["h"] / 2))
    box("wall_back_l", (W["x0"] - R["x0"], 0.1, R["h"]), brick, ((W["x0"] + R["x0"]) / 2, y, R["h"] / 2))
    box("wall_back_b", (W["x1"] - W["x0"], 0.1, W["z0"]), brick, ((W["x0"] + W["x1"]) / 2, y, W["z0"] / 2))
    box("wall_back_t", (W["x1"] - W["x0"], 0.1, R["h"] - W["z1"]), brick,
        ((W["x0"] + W["x1"]) / 2, y, (W["z1"] + R["h"]) / 2))
    # cadre de vitrine
    for i, xx in enumerate([W["x0"], (W["x0"] + W["x1"]) / 2, W["x1"]]):
        box(f"mullion{i}", (0.07, 0.12, W["z1"] - W["z0"]), dark, (xx, y - 0.02, (W["z0"] + W["z1"]) / 2))
    for i, zz in enumerate([W["z0"], W["z1"]]):
        box(f"transom{i}", (W["x1"] - W["x0"] + 0.07, 0.12, 0.07), dark, ((W["x0"] + W["x1"]) / 2, y - 0.02, zz))
    text("window_sign", "La Petite Lune", 0.22, emission_mat("M_neon", "#FFB36B", 6),
         ((W["x0"] + W["x1"]) / 2, y - 0.04, W["z1"] - 0.25), (90, 0, 0), extrude=0.0)
    # rue la nuit
    street = emission_mat("M_street", "#1D2A4A", 1.0)
    box("street_bg", (14, 0.1, 8), street, (-3.5, 9.5, 2))
    glow_cols = ["#FFB86B", "#FFDCA8", "#8FB8FF", "#FF8F7A", "#FFE6B0"]
    for i in range(26):
        c = rnd.choice(glow_cols)
        ellipsoid(f"bokeh{i}", (0.09,) * 3, emission_mat(f"M_bk{i}", c, rnd.uniform(4, 10)), None,
                  (rnd.uniform(-7.5, 0.5), rnd.uniform(6, 9), rnd.uniform(0.6, 3.5)), seg=(8, 6))
    box("street_ground", (14, 6, 0.1), material("#15161B", 0.3, name="M_asphalt"), (-3.5, 6.5, -0.05))

    # Mur gauche (plâtre) avec porte
    D_ = DOOR
    x = R["x0"] - 0.05
    box("wall_left_a", (0.1, D_["y0"] - R["y0"], R["h"]), plaster, (x, (R["y0"] + D_["y0"]) / 2, R["h"] / 2))
    box("wall_left_b", (0.1, R["y1"] - D_["y1"], R["h"]), plaster, (x, (R["y1"] + D_["y1"]) / 2, R["h"] / 2))
    box("wall_left_t", (0.1, D_["y1"] - D_["y0"], R["h"] - D_["h"]), plaster,
        (x, (D_["y0"] + D_["y1"]) / 2, (R["h"] + D_["h"]) / 2))
    hinge = empty("door_hinge", None, (R["x0"] + 0.02, D_["y0"], 0))
    door = box("door", (0.05, D_["y1"] - D_["y0"] - 0.02, D_["h"] - 0.02), wood, (0, (D_["y1"] - D_["y0"]) / 2, D_["h"] / 2),
               parent=hinge)
    box("door_glass", (0.06, 0.7, 1.0), emission_mat("M_door_glass", "#2A3A62", 0.8),
        (0, (D_["y1"] - D_["y0"]) / 2, 1.45), parent=hinge)
    cylinder("door_handle", 0.015, 0.3, brass, (0.06, D_["y1"] - D_["y0"] - 0.12, 1.05), parent=hinge, verts=8)
    box("outside", (0.1, 6, 5), emission_mat("M_outside", "#1A2440", 0.8), (R["x0"] - 2.0, 1.0, 2.0))
    # clochette au-dessus de la porte
    ellipsoid("bell", (0.04, 0.04, 0.05), brass, None, (R["x0"] + 0.1, D_["y1"] - 0.1, D_["h"] + 0.05))
    # Mur droit
    box("wall_right", (0.1, R["y1"] - R["y0"], R["h"]), sage, (R["x1"] + 0.05, (R["y0"] + R["y1"]) / 2, R["h"] / 2))
    # Mur avant (pour les contrechamps)
    box("wall_front", (R["x1"] - R["x0"], 0.1, R["h"]), plaster, ((R["x0"] + R["x1"]) / 2, R["y0"] - 0.05, R["h"] / 2))
    # cadres décoratifs
    frames_c = ["#D98E5F", "#5F7FD9", "#E3C35A", "#8E5FD9"]
    for i, (fx, fz) in enumerate([(-3.5, 1.8), (-1.5, 2.0), (1.0, 1.7), (3.2, 1.9)]):
        box(f"frame{i}", (0.6, 0.04, 0.45), dark, (fx, R["y0"] + 0.03, fz))
        box(f"art{i}", (0.5, 0.05, 0.35), material(frames_c[i], 0.7), (fx, R["y0"] + 0.035, fz))
    for i, fy in enumerate([-3.0, -0.8]):
        box(f"rframe{i}", (0.04, 0.7, 0.5), dark, (R["x1"] - 0.03, fy, 1.8))
        box(f"rart{i}", (0.05, 0.6, 0.4), material(frames_c[i + 1], 0.7), (R["x1"] - 0.035, fy, 1.8))

    # Comptoir
    C = COUNTER
    cx, cy = (C["x0"] + C["x1"]) / 2, (C["y0"] + C["y1"]) / 2
    box("counter_body", (C["x1"] - C["x0"], C["y1"] - C["y0"] - 0.08, C["h"] - 0.05), wood_l,
        (cx, cy + 0.04, (C["h"] - 0.05) / 2))
    box("counter_top", (C["x1"] - C["x0"] + 0.1, C["y1"] - C["y0"] + 0.06, 0.06), dark,
        (cx, cy, C["h"] - 0.03))
    for i in range(9):  # lames verticales décoratives
        box(f"slat{i}", (0.05, 0.03, C["h"] - 0.2), wood, (C["x0"] + 0.25 + i * 0.5, C["y0"] + 0.03, (C["h"] - 0.1) / 2))
    # machine à expresso
    box("espresso", (0.6, 0.45, 0.45), steel, (2.6, 3.15, C["h"] + 0.22))
    box("espresso_top", (0.62, 0.47, 0.04), brass, (2.6, 3.15, C["h"] + 0.46))
    for i in range(2):
        cylinder(f"group{i}", 0.04, 0.08, dark, (2.45 + 0.3 * i, 2.92, C["h"] + 0.18), verts=12)
    # vitrine à gâteaux (cloche opaque en céramique) + gâteaux
    cylinder("cake_plate", 0.22, 0.03, ceramic, (0.2, 3.1, C["h"] + 0.02))
    cylinder("cake", 0.16, 0.12, material("#E8B8A0", 0.6, name="M_cake"), (0.2, 3.1, C["h"] + 0.09))
    cylinder("cake_top", 0.165, 0.025, material("#5A2E1E", 0.3, name="M_glaze"), (0.2, 3.1, C["h"] + 0.16))
    # tasses sur le comptoir
    for i, (tx, ty) in enumerate([(1.2, 3.2), (1.35, 3.25), (-0.5, 3.15)]):
        cylinder(f"ccup{i}", 0.045, 0.08, ceramic, (tx, ty, C["h"] + 0.04), verts=16)
    # caisse
    box("register", (0.35, 0.3, 0.22), dark, (-0.6, 3.25, C["h"] + 0.11), (0, 0, 10))
    # étagères murales
    for k, sz in enumerate([1.55, 2.05]):
        box(f"shelf{k}", (3.6, 0.25, 0.04), wood, (1.3, R["y1"] - 0.13, sz))
        for i in range(12):
            jx = -0.3 + i * 0.3 + rnd.uniform(-0.04, 0.04)
            col = rnd.choice(["#C9A15A", "#7A4E2E", "#E8DCC8", "#5C8C6A", "#B5643F"])
            hh = rnd.uniform(0.12, 0.24)
            cylinder(f"jar{k}_{i}", rnd.uniform(0.05, 0.07), hh, material(col, 0.35, coat=0.4),
                     (jx, R["y1"] - 0.13, sz + 0.02 + hh / 2), verts=12)
    # ardoise menu
    box("menu_board", (1.6, 0.04, 0.6), material("#1E2420", 0.9, name="M_slate"), (1.3, R["y1"] - 0.02, 2.65))
    chalk = emission_mat("M_chalk", "#F2EEE2", 0.6)
    text("menu_txt", "Chocolat chaud  3,50\nCafé crème  2,80\nThé  2,50", 0.085, chalk,
         (1.3, R["y1"] - 0.05, 2.65), (90, 0, 0), extrude=0.0)

    # Lampes suspendues
    shade_m = material("#2E3B33", 0.4, coat=0.4, name="M_shade")
    for i, lx in enumerate([-0.3, 1.3, 2.9]):
        pendant(f"pend_c{i}", lx, 2.9, 2.15, shade_m, bulb, 40)
    for i, (tx, ty) in enumerate(TABLES):
        pendant(f"pend_t{i}", tx, ty, 2.0, shade_m, bulb, 35, shade="globe")
    pendant("pend_ht", HIGH_TABLE[0], HIGH_TABLE[1], 2.1, shade_m, bulb, 40)

    # Tables et chaises
    for i, (tx, ty) in enumerate(TABLES):
        cylinder(f"table{i}_top", 0.42, 0.04, wood_l, (tx, ty, 0.74))
        cylinder(f"table{i}_stem", 0.04, 0.72, dark, (tx, ty, 0.37), verts=12)
        cylinder(f"table{i}_foot", 0.22, 0.03, dark, (tx, ty, 0.015))
        for k, a in enumerate((0, 180)):
            ang = math.radians(a + rnd.uniform(-20, 20))
            chair(f"chair{i}_{k}", tx + 0.62 * math.sin(ang), ty - 0.62 * math.cos(ang),
                  math.degrees(ang) + 180, wood)
        cylinder(f"tcup{i}", 0.045, 0.08, ceramic, (tx + 0.12, ty, 0.8), verts=16)
        ellipsoid(f"tchoc{i}", (0.04, 0.04, 0.005), choco, None, (tx + 0.12, ty, 0.838), seg=(12, 6))
    hx, hy = HIGH_TABLE
    cylinder("htable_top", 0.38, 0.04, wood_l, (hx, hy, 1.06))
    cylinder("htable_stem", 0.04, 1.04, dark, (hx, hy, 0.52), verts=12)
    cylinder("htable_foot", 0.25, 0.03, dark, (hx, hy, 0.015))
    cylinder("htable_cup1", 0.045, 0.09, ceramic, (hx - 0.1, hy + 0.05, 1.125), verts=16)
    cylinder("htable_cup2", 0.045, 0.09, ceramic, (hx + 0.12, hy - 0.06, 1.125), verts=16)

    # Plantes
    for i, (px, py, sc_) in enumerate([(4.4, 3.5, 1.2), (-5.5, -4.0, 1.0), (4.5, -4.0, 0.9), (-5.5, 3.5, 1.1)]):
        cylinder(f"pot{i}", 0.2 * sc_, 0.4 * sc_, terracotta, (px, py, 0.2 * sc_), r2=0.25 * sc_)
        for k in range(9):
            rr = rnd.uniform(0.18, 0.3) * sc_
            ellipsoid(f"leaf{i}_{k}", (rr, rr, rr * 1.2), rnd.choice([green_l, green_d]), None,
                      (px + rnd.uniform(-0.25, 0.25) * sc_, py + rnd.uniform(-0.25, 0.25) * sc_,
                       (0.6 + rnd.uniform(0, 0.8)) * sc_), seg=(12, 8))

    # Éclairage d'ambiance
    K.light("AREA", "fill_ceiling", (0, 0, R["h"] - 0.05), 260, "#FFD8B0", 5.0, (0, 0, 0))
    K.light("AREA", "window_cool", (-3.5, 3.6, 1.8), 120, "#9FB7FF", 3.0, (-3.0, 0, 1.0))
    K.world(bpy.context.scene, "#0E1220", 0.2)
    return dict(door_hinge=hinge)
