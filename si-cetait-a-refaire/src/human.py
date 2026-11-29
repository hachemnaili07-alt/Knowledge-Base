"""Humains réalistes à partir des DONNÉES MakeHuman (aucun code tiers exécuté).

Sources (voir tools/fetch_assets.sh) :
  assets/ext/mpfb2/src/mpfb/data   maillage de base hm08, morphologies (targets),
                                   squelette « default » + poids, expressions
  assets/ext/mha/base              vêtements, cheveux, sourcils, cils, dents, peaux

Pipeline :
  1. base.obj (décimètres, Y vers le haut) + morphologies macro (sexe, âge,
     musculature, poids, taille, origine) + détails du visage par personnage
  2. clés de forme d'expression (bouche ouverte, sourire, tristesse,
     sourcils, clignement) à partir des « expression units »
  3. squelette (articulations calculées sur le maillage déformé) + pondérations
  4. vêtements / cheveux / sourcils / cils / dents ajustés via les .mhclo
     (y compris leurs clés de forme), corps masqué sous les vêtements
  5. matériaux : peau texturée + diffusion sous-surfacique, yeux procéduraux

L'interface reproduit celle de characters.Character pour réutiliser anim.py :
  char.j[...] (articulations), char.mouth (clés de forme), char.track, etc.
"""
import gzip
import json
import math
import os
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

import config
from bible import srgb

EXT = config.ROOT / "assets" / "ext"
MPFB = Path(os.environ.get("MPFB_DATA", EXT / "mpfb2" / "src" / "mpfb" / "data"))
MHA = Path(os.environ.get("MH_ASSETS", EXT / "mha" / "base"))

_CACHE = {}


# --------------------------------------------------------------------------
# Lecture des données
# --------------------------------------------------------------------------
def load_obj(path):
    if path in _CACHE:
        return _CACHE[path]
    V, VT, F, FT, G = [], [], [], [], {}
    group = None
    with open(path, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("vt "):
                VT.append([float(x) for x in line.split()[1:3]])
            elif line.startswith("f "):
                vs, ts = [], []
                for tok in line.split()[1:]:
                    p = tok.split("/")
                    vs.append(int(p[0]) - 1)
                    ts.append(int(p[1]) - 1 if len(p) > 1 and p[1] else -1)
                G.setdefault(group, []).append(len(F))
                F.append(vs)
                FT.append(ts)
            elif line.startswith("g "):
                group = line.split(None, 1)[1].strip()
    res = (np.array(V, dtype=np.float64), np.array(VT) if VT else None, F, FT, G)
    _CACHE[path] = res
    return res


def read_target(path):
    path = Path(path)
    if not path.exists():
        return None
    op = gzip.open if path.suffix == ".gz" else open
    idx, d = [], []
    with op(path, "rt") as fh:
        for line in fh:
            p = line.split()
            if len(p) == 4 and not line.startswith("#"):
                idx.append(int(p[0]))
                d.append([float(p[1]), float(p[2]), float(p[3])])
    if not idx:
        return None
    return np.array(idx), np.array(d)


def add_target(coords, name, w):
    if abs(w) < 1e-4:
        return
    t = read_target(MPFB / "targets" / (name + ".target.gz"))
    if t is not None:
        coords[t[0]] += t[1] * w


def mh2bl(v):
    v = np.asarray(v)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], axis=-1) * 0.1


# --------------------------------------------------------------------------
# Morphologie macro (algorithme de MakeHuman)
# --------------------------------------------------------------------------
def _pair(x, lo, hi, a, b):
    t = (x - lo) / (hi - lo)
    return {a: 1 - t, b: t}


def macro_weights(gender, age, muscle, weight):
    G = {"female": 1 - gender, "male": gender}
    if age < 0.1875:
        A = _pair(age, 0, 0.1875, "baby", "child")
    elif age < 0.5:
        A = _pair(age, 0.1875, 0.5, "child", "young")
    else:
        A = _pair(age, 0.5, 1.0, "young", "old")
    M = _pair(muscle, 0, 0.5, "minmuscle", "averagemuscle") if muscle < 0.5 else \
        _pair(muscle, 0.5, 1.0, "averagemuscle", "maxmuscle")
    W = _pair(weight, 0, 0.5, "minweight", "averageweight") if weight < 0.5 else \
        _pair(weight, 0.5, 1.0, "averageweight", "maxweight")
    return G, A, M, W


def apply_macros(coords, p):
    G, A, M, W = macro_weights(p["gender"], p["age"], p["muscle"], p["weight"])
    for g, wg in G.items():
        for a, wa in A.items():
            for m, wm in M.items():
                for w, ww in W.items():
                    k = wg * wa * wm * ww
                    add_target(coords, f"macrodetails/universal-{g}-{a}-{m}-{w}", k)
                    h = p.get("height", 0.5)
                    if h > 0.5:
                        add_target(coords, f"macrodetails/height/{g}-{a}-{m}-{w}-maxheight", k * (h - 0.5) * 2)
                    elif h < 0.5:
                        add_target(coords, f"macrodetails/height/{g}-{a}-{m}-{w}-minheight", k * (0.5 - h) * 2)
                    pr = p.get("proportions", 0.5)
                    if a != "baby" and pr != 0.5:
                        n = "idealproportions" if pr > 0.5 else "uncommonproportions"
                        add_target(coords, f"macrodetails/proportions/{g}-{a}-{m}-{w}-{n}",
                                   k * abs(pr - 0.5) * 2)
            for race, wr in p["race"].items():
                add_target(coords, f"macrodetails/{race}-{g}-{a}", wg * wa * wr)
    for name, w in p.get("details", {}).items():
        add_target(coords, name, w)


def expression_delta(name, race, n):
    d = np.zeros((n, 3))
    for r, w in race.items():
        t = read_target(MPFB / "targets" / "expression" / "units" / r / f"{name}.target.gz")
        if t is not None:
            d[t[0]] += t[1] * w
    return d


EXPRESSION_KEYS = {
    "open": [("mouth-open", 1.0)],
    "smile": [("mouth-corner-puller", 1.0), ("mouth-elevation", 0.15)],
    "sad": [("mouth-depression", 0.9), ("eyebrows-left-inner-up", 0.6), ("eyebrows-right-inner-up", 0.6)],
    "brow_up": [("eyebrows-left-up", 1.0), ("eyebrows-right-up", 1.0)],
    "brow_angry": [("eyebrows-left-down", 1.0), ("eyebrows-right-down", 1.0)],
    "brow_sad": [("eyebrows-left-inner-up", 1.0), ("eyebrows-right-inner-up", 1.0)],
    "blink": [("eye-left-closure", 1.0), ("eye-right-closure", 1.0)],
}


# --------------------------------------------------------------------------
# Proxies (.mhclo)
# --------------------------------------------------------------------------
def load_mhclo(path):
    if path in _CACHE:
        return _CACHE[path]
    info = dict(refs=[], scale={}, delete=[], material=None, obj=None)
    section = None
    with open(path, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            p = line.split()
            key = p[0]
            if key == "verts":
                section = "verts"
                continue
            if key == "delete_verts":
                section = "delete"
                continue
            if section == "verts":
                if len(p) == 9:
                    info["refs"].append(([int(x) for x in p[:3]], [float(x) for x in p[3:6]],
                                         [float(x) for x in p[6:9]]))
                    continue
                if len(p) == 1 and p[0].isdigit():
                    info["refs"].append(([int(p[0])] * 3, [1.0, 0, 0], [0.0, 0, 0]))
                    continue
            if section == "delete":
                if all(t.isdigit() or t == "-" for t in p):
                    i = 0
                    while i < len(p):
                        if i + 2 < len(p) and p[i + 1] == "-":
                            info["delete"].extend(range(int(p[i]), int(p[i + 2]) + 1))
                            i += 3
                        else:
                            info["delete"].append(int(p[i]))
                            i += 1
                    continue
            if key in ("x_scale", "y_scale", "z_scale"):
                info["scale"][key[0]] = (int(p[1]), int(p[2]), float(p[3]))
            elif key == "obj_file":
                info["obj"] = path.parent / p[1]
            elif key == "material":
                info["material"] = path.parent / p[1]
    r = info["refs"]
    info["ri"] = np.array([a for a, _, _ in r])
    info["rw"] = np.array([b for _, b, _ in r])
    info["ro"] = np.array([c for _, _, c in r])
    _CACHE[path] = info
    return info


def fit_proxy(info, coords):
    """Positions des sommets du proxy (coordonnées MakeHuman)."""
    V = coords[info["ri"]]                      # (n, 3, 3)
    pos = np.einsum("nk,nkd->nd", info["rw"], V)
    sc = np.ones(3)
    for i, ax in enumerate("xyz"):
        if ax in info["scale"]:
            a, b, dist = info["scale"][ax]
            sc[i] = abs(coords[a][i] - coords[b][i]) / dist
    return pos + info["ro"] * sc


def read_mhmat(path):
    m = {}
    if path and Path(path).exists():
        for line in open(path, encoding="utf-8", errors="ignore"):
            p = line.strip().split(None, 1)
            if len(p) == 2 and not p[0].startswith("#"):
                m[p[0]] = p[1].strip()
    return m


# --------------------------------------------------------------------------
# Matériaux
# --------------------------------------------------------------------------
def _img(path):
    path = str(path)
    for im in bpy.data.images:
        if im.filepath == path:
            return im
    return bpy.data.images.load(path)


def textured_material(name, tex, normal=None, tint=None, rough=0.6, alpha=False, sss=0.0,
                      sheen=0.0, color_space_non=False, spec=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if tex and Path(tex).exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = _img(tex)
        col = t.outputs["Color"]
        if tint:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = srgb(tint)
            nt.links.new(col, mix.inputs[6])
            col = mix.outputs[2]
        nt.links.new(col, b.inputs["Base Color"])
        if alpha:
            nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    elif tint:
        b.inputs["Base Color"].default_value = srgb(tint)
    if normal and Path(normal).exists():
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = _img(normal)
        tn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.6
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.006
    return m


def eye_material(name, iris_hex):
    """Œil procédural : sclère, iris strié, pupille, vernis brillant."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # « devant » de l'œil = -Y local ; on normalise par le rayon (objet de rayon 1)
    neg = nt.nodes.new("ShaderNodeMath")
    neg.operation = "MULTIPLY"
    neg.inputs[1].default_value = -1.0
    nt.links.new(sep.outputs["Y"], neg.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    iris = srgb(iris_hex)
    dark = tuple(c * 0.35 for c in iris[:3]) + (1,)
    stops = [(0.0, srgb("#E9E2DA")), (0.76, srgb("#EFEAE4")), (0.79, dark), (0.81, iris),
             (0.93, tuple(min(1, c * 1.4) for c in iris[:3]) + (1,)), (0.945, (0.01, 0.01, 0.01, 1)),
             (1.0, (0.0, 0.0, 0.0, 1))]
    cr.elements[0].position, cr.elements[0].color = stops[0]
    cr.elements[1].position, cr.elements[1].color = stops[-1]
    for pos, col in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = col
    # stries de l'iris
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 40
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "OVERLAY"
    mix.inputs["Factor"].default_value = 0.25
    nt.links.new(neg.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs[6])
    nt.links.new(noise.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def recolor_texture(tex, out, uv_faces, color, strength=1.0):
    """Recolore la zone UV donnée (ex. le t-shirt) en gardant l'ombrage du tissu."""
    from PIL import Image, ImageDraw, ImageFilter
    out = Path(out)
    if out.exists():
        return out
    im = Image.open(tex).convert("RGBA")
    W, Hh = im.size
    mask = Image.new("L", (W, Hh), 0)
    d = ImageDraw.Draw(mask)
    for poly in uv_faces:
        d.polygon([(u * W, (1 - v) * Hh) for u, v in poly], fill=255)
    mask = mask.filter(ImageFilter.MaxFilter(5))
    a = np.asarray(im).astype(np.float32) / 255
    lum = a[..., :3] @ np.array([0.3, 0.59, 0.11])
    m = np.asarray(mask).astype(np.float32)[..., None] / 255 * strength
    ref = np.median(lum[np.asarray(mask) > 0]) if (np.asarray(mask) > 0).any() else 0.5
    col = np.array(srgb(color)[:3]) ** (1 / 2.2)
    shaded = np.clip((lum / max(ref, 1e-3))[..., None] * col, 0, 1)
    a[..., :3] = a[..., :3] * (1 - m) + shaded * m
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((a * 255).astype(np.uint8)).save(out)
    return out


# --------------------------------------------------------------------------
# Construction Blender
# --------------------------------------------------------------------------
def make_mesh(name, verts_bl, faces, uvs=None, face_uvs=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts_bl.tolist(), [], faces)
    if uvs is not None and face_uvs is not None:
        uvl = me.uv_layers.new(name="UVMap")
        flat = []
        for ft in face_uvs:
            flat.extend(ft)
        arr = uvs[np.array(flat)]
        uvl.data.foreach_set("uv", arr.ravel())
    for p in me.polygons:
        p.use_smooth = smooth
    me.update()
    return me


class BoneProxy:
    """Se comporte comme un Empty pour anim.py, mais pilote des os.

    La rotation demandée (Euler XYZ, axes « personnage » : X tangage,
    Y roulis latéral, Z lacet) est convertie dans le repère de repos de
    chaque os : q = R_repos⁻¹ · Q · R_repos.
    """

    def __init__(self, arm, bones, offset=None, pre=None):
        self.arm = arm
        self.pre = pre                      # décalage hérité du parent (bras en A)
        self.bones = bones                  # [(nom, part)]
        self.offset = offset or Quaternion()
        self.rest = {n: arm.data.bones[n].matrix_local.to_3x3() for n, _ in bones}
        self.rotation_euler = (0.0, 0.0, 0.0)
        self.location = (0.0, 0.0, 0.0)
        self.scale = (1.0, 1.0, 1.0)
        self.name = bones[0][0]

    def keyframe_insert(self, path, frame):
        if path != "rotation_euler":
            return  # échelle / translation d'os non utilisées sur les humains
        e = self.rotation_euler
        for i, (n, share) in enumerate(self.bones):
            Q = Euler([a * share for a in e], "XYZ").to_quaternion()
            if self.pre is not None:
                Q = self.pre.inverted() @ Q @ self.pre
            if i == 0:
                Q = Q @ self.offset
            R = self.rest[n]
            q = (R.inverted() @ Q.to_matrix() @ R).to_quaternion()
            pb = self.arm.pose.bones[n]
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=frame)


JOINT_MAP = {
    "hips": [("root", 1.0)],
    "spine": [("spine03", 0.5), ("spine02", 0.5)],
    "neck": [("neck01", 0.5), ("neck02", 0.5)],
    "head": [("head", 1.0)],
    "head_c": [("neck03", 1.0)],
    "shoulder_L": [("upperarm01.L", 1.0)], "shoulder_R": [("upperarm01.R", 1.0)],
    "elbow_L": [("lowerarm01.L", 1.0)], "elbow_R": [("lowerarm01.R", 1.0)],
    "wrist_L": [("wrist.L", 1.0)], "wrist_R": [("wrist.R", 1.0)],
    "thigh_L": [("upperleg01.L", 1.0)], "thigh_R": [("upperleg01.R", 1.0)],
    "knee_L": [("lowerleg01.L", 1.0)], "knee_R": [("lowerleg01.R", 1.0)],
    "ankle_L": [("foot.L", 1.0)], "ankle_R": [("foot.R", 1.0)],
}


class Human:
    """Personnage humain réaliste construit depuis la bible (spec['human'])."""

    is_human = True

    def __init__(self, key, prefix=None):
        from bible import CHARACTERS
        self.key = key
        self.spec = spec = CHARACTERS[key]
        H = spec["human"]
        self.p = p = (prefix or spec["nom"].split()[0]) + "_"
        self.track = []
        self.s = spec["height"] / 1.80
        self.b = spec["build"]

        V0, VT, F, FT, G = load_obj(MPFB / "3dobjs" / "base.obj")
        coords = V0.copy()
        apply_macros(coords, H)
        n = len(coords)

        # mise à l'échelle exacte vers la taille de la bible
        body_faces = G["body"]
        body_vidx = np.unique(np.concatenate([F[i] for i in body_faces]))
        ys = coords[body_vidx, 1]
        cur_h = (ys.max() - ys.min()) * 0.1
        k = spec["height"] / cur_h
        coords *= k
        coords[:, 1] -= coords[body_vidx, 1].min()
        self.coords = coords

        # expressions (deltas mis à l'échelle)
        race = H["race"]
        keys = {}
        for kname, parts in EXPRESSION_KEYS.items():
            d = np.zeros((n, 3))
            for unit, w in parts:
                d += expression_delta(unit, race, n) * w
            keys[kname] = d * k

        # ---------------- corps ----------------
        deleted = set()
        proxies = list(H.get("clothes", []))
        for pr in proxies:
            deleted.update(load_mhclo(MHA / pr)["delete"])
        keep_faces = [i for i in body_faces if not any(v in deleted for v in F[i])]
        bl = mh2bl(coords)
        me = make_mesh(p + "body", bl, [F[i] for i in keep_faces], VT, [FT[i] for i in keep_faces])
        body = bpy.data.objects.new(p + "body", me)
        bpy.context.scene.collection.objects.link(body)
        skin = textured_material(p + "skin", MHA / "skins" / "textures" / H["skin_tex"],
                                 tint=H.get("skin_tint"), rough=0.48, sss=0.12, spec=0.35)
        me.materials.append(skin)
        self._shape_keys(body, bl, {kk: mh2bl(d) for kk, d in keys.items()})
        self.body = body
        self.mouth = body  # compatibilité anim.key_shape

        # ---------------- squelette ----------------
        arm = self._build_armature(coords, G, F)
        self.arm = arm
        body.parent = arm
        self._skin(body, np.arange(n), None)
        mod = body.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        sub = body.modifiers.new("Subsurf", "SUBSURF")
        sub.levels = 0
        sub.render_levels = 1

        # ---------------- proxies ----------------
        self.proxies = []
        for kind, rel in ([("eyebrows", H["eyebrows"]), ("eyelashes", H["eyelashes"]),
                           ("teeth", "teeth/teeth_base/teeth_base.mhclo"),
                           ("tongue", "tongue/tongue01/tongue01.mhclo"),
                           ("hair", H["hair"])] + [("clothes", c) for c in proxies]):
            self._add_proxy(kind, MHA / rel, coords, keys)

        # ---------------- yeux ----------------
        self.eyes = []
        for side in ("l", "r"):
            grp = G[f"helper-{side}-eye"]
            vid = np.unique(np.concatenate([F[i] for i in grp]))
            c = mh2bl(coords[vid].mean(axis=0))
            r = float(np.linalg.norm(mh2bl(coords[vid]) - c, axis=1).mean()) * 0.97
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=c)
            eye = bpy.context.active_object
            eye.name = p + f"eye_{side}"
            eye.scale = (r, r, r)
            bpy.ops.object.shade_smooth()
            eye.data.materials.append(eye_material(p + "eye_mat", H.get("iris", spec["eyes"])))
            bone = "eye.L" if side == "l" else "eye.R"
            mw = eye.matrix_world.copy()
            eye.parent = arm
            eye.parent_type = "BONE"
            eye.parent_bone = bone
            eye.matrix_world = mw
            self.eyes.append(eye)

        # ---------------- articulations (interface anim.py) ----------------
        self.j = {"root": arm}
        offs = {}
        for side in "LR":
            b = arm.data.bones[f"upperarm01.{side}"]
            d = (b.tail_local - b.head_local).normalized()
            offs[side] = d.rotation_difference(Vector((0, 0, -1)))
        for jn, bones in JOINT_MAP.items():
            side = jn[-1]
            off = offs[side] if jn.startswith("shoulder") else None
            pre = offs[side] if jn.startswith(("elbow", "wrist")) else None
            self.j[jn] = BoneProxy(arm, bones, off, pre)
        hb = arm.data.bones["head"]
        self.head_z = (hb.head_local.z + hb.tail_local.z) / 2 + 0.02
        self.R = 0.11
        self._sockets = {}

    # ------------------------------------------------------------------
    def _shape_keys(self, obj, base_bl, deltas_bl):
        obj.shape_key_add(name="Basis")
        for kk, d in deltas_bl.items():
            sk = obj.shape_key_add(name=kk)
            sk.data.foreach_set("co", (base_bl + d).ravel())
            sk.slider_min = -1.0
            sk.value = 0.0

    def _build_armature(self, coords, G, F):
        rig = json.loads((MPFB / "rigs" / "standard" / "rig.default.json").read_text())
        bl = mh2bl(coords)
        cube = {}

        def cube_pos(name):
            if name not in cube:
                vid = np.unique(np.concatenate([F[i] for i in G[name]]))
                cube[name] = bl[vid].mean(axis=0)
            return cube[name]

        def pos(spec_):
            st = spec_.get("strategy")
            if st == "CUBE" and spec_.get("cube_name") in G:
                return Vector(cube_pos(spec_["cube_name"]))
            if st == "VERTEX":
                return Vector(bl[spec_["vertex_index"]])
            if st == "MEAN" and "vertex_indices" in spec_:
                return Vector(bl[spec_["vertex_indices"]].mean(axis=0))
            return Vector(spec_["default_position"])

        ad = bpy.data.armatures.new(self.p + "rig")
        arm = bpy.data.objects.new(self.p + "rig", ad)
        bpy.context.scene.collection.objects.link(arm)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        for name, b in rig.items():
            eb = ad.edit_bones.new(name)
            eb.head = pos(b["head"])
            eb.tail = pos(b["tail"])
            if (eb.tail - eb.head).length < 1e-4:
                eb.tail = eb.head + Vector((0, 0, 0.01))
            eb.roll = b.get("roll", 0.0)
        for name, b in rig.items():
            if b.get("parent"):
                ad.edit_bones[name].parent = ad.edit_bones[b["parent"]]
                ad.edit_bones[name].use_connect = b.get("use_connect", False)
        bpy.ops.object.mode_set(mode="OBJECT")
        ad.display_type = "STICK"
        arm.hide_render = True
        return arm

    def _skin(self, obj, vids, interp):
        """Pondérations : directes (corps) ou interpolées (proxies)."""
        if "weights" not in _CACHE:
            w = json.loads((MPFB / "rigs" / "standard" / "weights.default.json").read_text())["weights"]
            n = len(self.coords)
            _CACHE["weights"] = {b: (np.array([a for a, _ in l], dtype=int),
                                     np.array([c for _, c in l])) for b, l in w.items()}
            _CACHE["n"] = n
        n = _CACHE["n"]
        for bone, (idx, val) in _CACHE["weights"].items():
            full = np.zeros(n)
            full[idx] = val
            if interp is None:
                vals = full
                targets = np.nonzero(vals > 1e-4)[0]
            else:
                ri, rw = interp
                vals = (full[ri] * rw).sum(axis=1)
                targets = np.nonzero(vals > 1e-4)[0]
            if len(targets) == 0:
                continue
            vg = obj.vertex_groups.new(name=bone)
            for t in targets:
                vg.add([int(t)], float(vals[t]), "REPLACE")

    def _add_proxy(self, kind, path, coords, keys):
        info = load_mhclo(path)
        V, VT, F, FT, G = load_obj(info["obj"])
        if len(info["refs"]) != len(V):
            print(f"[human] {path.name}: {len(info['refs'])} réfs pour {len(V)} sommets, ignoré")
            return
        pos = mh2bl(fit_proxy(info, coords))
        name = self.p + kind + "_" + path.stem
        me = make_mesh(name, pos, F, VT, FT if VT is not None else None)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        mat = read_mhmat(info["material"])
        tex = info["obj"].parent / mat["diffuseTexture"] if "diffuseTexture" in mat else None
        nrm = info["obj"].parent / mat["normalmapTexture"] if "normalmapTexture" in mat else None
        H = self.spec["human"]
        if kind == "hair":
            m = textured_material(name, tex, nrm, tint=H.get("hair_tint"), rough=0.65, alpha=True,
                                  sheen=0.1, spec=0.25)
        elif kind in ("eyebrows", "eyelashes"):
            m = textured_material(name, tex, None, tint=H.get("brow_tint"), rough=0.6, alpha=True)
        elif kind == "teeth":
            m = textured_material(name, None, None, tint="#EDE6D6", rough=0.25)
        elif kind == "tongue":
            m = textured_material(name, None, None, tint="#B8565A", rough=0.35, sss=0.2)
        else:
            tint = H.get("tints", {}).get(path.stem)
            rc = H.get("recolor", {}).get(path.stem)
            if rc and tex is not None and VT is not None:
                color, ymin = rc
                ymax_body = self.coords[:, 1].max()
                fitted = fit_proxy(info, coords)
                polys = [[VT[t] for t in FT[i]] for i, f in enumerate(F)
                         if fitted[f, 1].mean() > ymin * ymax_body]
                tex = recolor_texture(tex, config.BUILD / "textures" / f"{self.key}_{path.stem}.png",
                                      polys, color)
            m = textured_material(name, tex, nrm, tint=tint, rough=0.8, sheen=0.3)
        me.materials.append(m)
        # clés de forme du proxy (le sourcil suit le sourcil, etc.)
        if kind in ("eyebrows", "eyelashes", "teeth", "tongue"):
            deltas = {}
            for kk, d in keys.items():
                deltas[kk] = mh2bl(fit_proxy(info, coords + d)) - pos
            self._shape_keys(ob, pos, deltas)
            for kk in keys:
                fc = ob.data.shape_keys.key_blocks[kk].driver_add("value")
                var = fc.driver.variables.new()
                var.name = "v"
                var.targets[0].id_type = "KEY"
                var.targets[0].id = self.body.data.shape_keys
                var.targets[0].data_path = f'key_blocks["{kk}"].value'
                fc.driver.expression = "v"
        ob.parent = self.arm
        self._skin(ob, None, (info["ri"], info["rw"]))
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = self.arm
        if kind in ("clothes", "hair"):
            sub = ob.modifiers.new("Subsurf", "SUBSURF")
            sub.levels = 0
            sub.render_levels = 1 if kind == "clothes" else 0
        self.proxies.append(ob)

    # ------------------------------------------------------------------
    def socket(self, joint):
        """Empty attaché à l'os d'une articulation (accessoires, taches…)."""
        bone = JOINT_MAP[joint][0][0] if joint in JOINT_MAP else joint
        if bone in self._sockets:
            return self._sockets[bone]
        e = bpy.data.objects.new(self.p + "sock_" + bone, None)
        bpy.context.scene.collection.objects.link(e)
        e.parent = self.arm
        e.parent_type = "BONE"
        e.parent_bone = bone
        # Blender place l'enfant à la QUEUE de l'os : on le ramène à la tête
        b = self.arm.data.bones[bone]
        e.location = (0, -b.length, 0)
        self._sockets[bone] = e
        return e

    def rest_pose(self):
        pass
