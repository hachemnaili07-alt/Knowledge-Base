"""Construction procédurale des personnages à partir de la bible.

Chaque personnage est une hiérarchie d'articulations (Empties) portant des
maillages lisses. Les articulations sont animées par clés (voir anim.py).
Le visage possède : yeux orientables + clignement, sourcils expressifs,
bouche à shape keys (« open », « smile », « sad ») pour la synchro labiale.

Repère : Z vers le haut, le personnage regarde vers -Y au repos.
Côté gauche du personnage = +X.
"""
import math
import random

import bmesh
import bpy

from bible import CHARACTERS, srgb

_MATS = {}


# --------------------------------------------------------------------------
# Matériaux
# --------------------------------------------------------------------------
def material(color, rough=0.55, sheen=0.0, emit=0.0, metal=0.0, coat=0.0, name=None):
    key = (color, rough, sheen, emit, metal, coat)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name or f"M_{color}")
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    rgba = srgb(color)
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = rgba
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = rgba
    _MATS[key] = m
    return m


# --------------------------------------------------------------------------
# Géométrie
# --------------------------------------------------------------------------
def _link(obj, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), collection=None):
    (collection or bpy.context.scene.collection).objects.link(obj)
    obj.parent = parent
    obj.location = loc
    obj.rotation_euler = [math.radians(a) for a in rot]
    return obj


def _mesh_obj(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def ellipsoid(name, radii, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=(24, 14)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=1.0)
    for v in bm.verts:
        v.co.x *= radii[0]
        v.co.y *= radii[1]
        v.co.z *= radii[2]
    return _link(_mesh_obj(name, bm, mat), parent, loc, rot)


def capsule(name, r_top, r_bot, length, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0),
            flat=1.0):
    """Capsule effilée, origine en haut, s'étendant vers -Z (membres)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1.0)
    for v in bm.verts:
        if v.co.z >= -1e-6:
            r = r_top
            v.co.x *= r
            v.co.y *= r * flat
            v.co.z *= r
        else:
            r = r_bot
            v.co.x *= r
            v.co.y *= r * flat
            v.co.z = v.co.z * r - length
    return _link(_mesh_obj(name, bm, mat), parent, loc, rot)


def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.05
    return _link(e, parent, loc, rot)


def torus(name, major, minor, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    bm = bmesh.new()
    seg_major, seg_minor = 32, 8
    verts = []
    for i in range(seg_major):
        a = 2 * math.pi * i / seg_major
        ring = []
        for j in range(seg_minor):
            b = 2 * math.pi * j / seg_minor
            x = (major + minor * math.cos(b)) * math.cos(a)
            y = (major + minor * math.cos(b)) * math.sin(a)
            z = minor * math.sin(b)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(seg_major):
        for j in range(seg_minor):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg_major][j],
                          verts[(i + 1) % seg_major][(j + 1) % seg_minor],
                          verts[i][(j + 1) % seg_minor]))
    return _link(_mesh_obj(name, bm, mat), parent, loc, rot)


# --------------------------------------------------------------------------
# Personnage
# --------------------------------------------------------------------------
class Character:
    def __init__(self, key, prefix=None):
        self.key = key
        self.spec = spec = CHARACTERS[key]
        self.p = p = (prefix or spec["nom"].split()[0]) + "_"
        self.j = {}
        self.track = []           # (frame, x, y, yaw) pour les calculs de regard
        s = spec["height"] / 1.80
        b = spec["build"]
        self.s, self.b = s, b
        R = 0.158 * spec["head_scale"] * (s ** 0.45)
        self.R = R

        skin = material(spec["skin"], 0.5, sheen=0.2)
        top = material(spec["top"], 0.75, sheen=0.4)
        shirt = material(spec["shirt"], 0.8, sheen=0.3)
        pants = material(spec["pants"], 0.8)
        shoes = material(spec["shoes"], 0.45)
        hairm = material(spec["hair"], 0.6, sheen=0.8)

        J = self.j
        J["root"] = empty(p + "root")
        hip_z = 0.92 * s
        J["hips"] = empty(p + "hips", J["root"], (0, 0, hip_z))
        ellipsoid(p + "pelvis", (0.165 * b, 0.11 * b, 0.11 * s), pants, J["hips"], (0, 0, 0.03 * s))

        # Jambes
        for side, sx in (("L", 1), ("R", -1)):
            hj = J["thigh_" + side] = empty(p + "thigh_" + side, J["hips"], (sx * 0.085 * b, 0, 0))
            capsule(p + "thighM_" + side, 0.075 * b, 0.058 * b, 0.42 * s, pants, hj)
            kj = J["knee_" + side] = empty(p + "knee_" + side, hj, (0, 0, -0.43 * s))
            capsule(p + "shinM_" + side, 0.058 * b, 0.045 * b, 0.40 * s, pants, kj)
            aj = J["ankle_" + side] = empty(p + "ankle_" + side, kj, (0, 0, -0.43 * s))
            ellipsoid(p + "shoe_" + side, (0.055 * b, 0.12 * s, 0.045 * s), shoes, aj,
                      (0, -0.045 * s, -0.035 * s))

        # Buste
        J["spine"] = empty(p + "spine", J["hips"], (0, 0, 0.06 * s))
        tz = 0.27 * s
        torso_r = (0.19 * b, 0.12 * b, 0.28 * s)
        ellipsoid(p + "torso", torso_r, top, J["spine"], (0, 0, tz))
        kind = spec["top_kind"]
        if kind == "jacket":
            ellipsoid(p + "shirt", (0.095 * b, 0.06 * b, 0.21 * s), shirt, J["spine"],
                      (0, -0.075 * b, tz + 0.04 * s))
            for sx in (1, -1):  # revers de veste
                ellipsoid(p + f"lapel{sx}", (0.035 * b, 0.02 * b, 0.16 * s), top, J["spine"],
                          (sx * 0.075 * b, -0.108 * b, tz + 0.10 * s), (0, sx * 12, 0))
        elif kind == "hoodie":
            ellipsoid(p + "hood", (0.17 * b, 0.09 * b, 0.08 * s), top, J["spine"],
                      (0, 0.10 * b, tz + 0.25 * s), (-20, 0, 0))
            ellipsoid(p + "pocket", (0.12 * b, 0.03 * b, 0.06 * s),
                      material("#2F543B", 0.8), J["spine"], (0, -0.112 * b, tz - 0.14 * s))
            for sx in (1, -1):
                capsule(p + f"string{sx}", 0.006, 0.006, 0.14 * s, shirt, J["spine"],
                        (sx * 0.04 * b, -0.118 * b, tz + 0.24 * s))
        if "accent" in spec:  # écharpe
            acc = material(spec["accent"], 0.85, sheen=0.5)
            torus(p + "scarf", 0.072 * b, 0.022 * s, acc, J["spine"], (0, -0.005, 0.56 * s))
            ellipsoid(p + "scarf_end", (0.038 * b, 0.022, 0.10 * s), acc, J["spine"],
                      (0.09 * b, -0.112 * b, tz + 0.17 * s), (8, 0, 14))

        # Cou et tête
        neck_z = 0.56 * s
        J["neck"] = empty(p + "neck", J["spine"], (0, 0, neck_z))
        capsule(p + "neckM", 0.05 * b, 0.055 * b, 0.07 * s, skin, J["neck"], (0, 0, 0.07 * s))
        J["head"] = empty(p + "head", J["neck"], (0, 0, 0.06 * s))
        H = J["head_c"] = empty(p + "head_c", J["head"], (0, 0, R * 0.95))
        self._build_head(H, R, skin, hairm)

        # Bras
        sh_z = 0.49 * s
        for side, sx in (("L", 1), ("R", -1)):
            sj = J["shoulder_" + side] = empty(p + "shoulder_" + side, J["spine"],
                                               (sx * (0.175 * b), 0, sh_z))
            ellipsoid(p + "deltoid_" + side, (0.07 * b, 0.07 * b, 0.07 * b), top, sj)
            capsule(p + "upperM_" + side, 0.062 * b, 0.05 * b, 0.27 * s, top, sj)
            ej = J["elbow_" + side] = empty(p + "elbow_" + side, sj, (0, 0, -0.28 * s))
            capsule(p + "foreM_" + side, 0.05 * b, 0.042 * b, 0.24 * s, top, ej)
            wj = J["wrist_" + side] = empty(p + "wrist_" + side, ej, (0, 0, -0.27 * s))
            ellipsoid(p + "hand_" + side, (0.035 * b, 0.045 * b, 0.055 * s), skin, wj,
                      (0, 0, -0.035 * s))
            ellipsoid(p + "thumb_" + side, (0.015, 0.015, 0.03 * s), skin, wj,
                      (-sx * 0.012, -0.035 * b, -0.025 * s), (20, 0, 0))

        self.rest_pose()

    # ------------------------------------------------------------------
    def _build_head(self, H, R, skin, hairm):
        spec, p, J = self.spec, self.p, self.j
        ellipsoid(p + "headM", (R, 0.96 * R, 1.05 * R), skin, H, seg=(32, 20))
        # oreilles
        for sx in (1, -1):
            ellipsoid(p + f"ear{sx}", (0.12 * R, 0.16 * R, 0.24 * R), skin, H,
                      (sx * 0.97 * R, 0.05 * R, -0.08 * R))
        # nez
        ellipsoid(p + "nose", (0.12 * R, 0.11 * R, 0.14 * R), skin, H, (0, -0.98 * R, -0.18 * R))

        white = material("#F7F4EF", 0.25, name="M_eyewhite")
        iris = material(spec["eyes"], 0.3, coat=0.5)
        black = material("#050505", 0.2, coat=1.0, name="M_pupil")
        glint = material("#FFFFFF", 0.2, emit=3.0, name="M_glint")
        self.eyes = []
        for side, sx in (("L", 1), ("R", -1)):
            e = J["eye_" + side] = empty(p + "eye_" + side, H, (sx * 0.36 * R, -0.74 * R, 0.07 * R))
            ellipsoid(p + "eyeW_" + side, (0.23 * R,) * 3, white, e, seg=(20, 12))
            ellipsoid(p + "iris_" + side, (0.15 * R, 0.075 * R, 0.15 * R), iris, e, (0, -0.18 * R, 0))
            ellipsoid(p + "pupil_" + side, (0.075 * R, 0.035 * R, 0.075 * R), black, e,
                      (0, -0.218 * R, 0))
            ellipsoid(p + "glint_" + side, (0.035 * R,) * 3, glint, e,
                      (0.05 * R, -0.24 * R, 0.06 * R), seg=(8, 6))
            self.eyes.append(e)
            br = J["brow_" + side] = ellipsoid(
                p + "brow_" + side, (0.17 * R, 0.05 * R, 0.045 * R), material(spec["brows"], 0.6),
                H, (sx * 0.36 * R, -0.885 * R, 0.37 * R), (0, -sx * 8, 0))
            br["base_loc"] = list(br.location)
            br["sx"] = sx

        # Bouche avec shape keys
        lips = material(spec["lips"], 0.6, name=f"M_lips_{self.key}")
        m = ellipsoid(p + "mouth", (0.2 * R, 0.03 * R, 0.03 * R), lips, H,
                      (0, -0.848 * R, -0.46 * R), seg=(24, 12))
        m.shape_key_add(name="Basis")
        k_open = m.shape_key_add(name="open")
        k_smile = m.shape_key_add(name="smile")
        k_sad = m.shape_key_add(name="sad")
        for i, v in enumerate(m.data.vertices):
            x, y, z = v.co
            u = x / (0.2 * R)
            k_open.data[i].co = (x * 0.85, y - 0.015 * R * (1 - u * u), z * 4.2 - 0.05 * R)
            k_smile.data[i].co = (x * 1.15, y, z + 0.16 * R * u * u - 0.02 * R)
            k_sad.data[i].co = (x * 0.95, y, z - 0.12 * R * u * u + 0.03 * R)
        self.mouth = m

        # Cheveux
        style = spec["hair_style"]
        rnd = random.Random(hash(self.key) & 0xFFFF)

        def hb(name, c, r, rot=(0, 0, 0), mat=hairm):
            return ellipsoid(p + name, tuple(a * R for a in r), mat, H,
                             tuple(a * R for a in c), rot)

        if style == "quiff":
            hb("hair_cap", (0, 0.18, 0.25), (1.04, 1.02, 1.0))
            hb("quiff1", (0, -0.52, 0.80), (0.56, 0.34, 0.30), (-25, 0, 0))
            hb("quiff2", (0.28, -0.42, 0.86), (0.42, 0.32, 0.26), (-15, 10, -10))
            hb("quiff3", (-0.30, -0.40, 0.84), (0.42, 0.30, 0.25), (-15, -10, 10))
            hb("hair_back", (0, 0.45, -0.1), (0.92, 0.6, 0.8))
        elif style == "long_waves":
            hb("hair_cap", (0, 0.15, 0.22), (1.06, 1.04, 1.02))
            hb("bang", (-0.25, -0.55, 0.62), (0.62, 0.30, 0.24), (-30, 28, 12))
            hb("bang2", (0.42, -0.50, 0.60), (0.42, 0.28, 0.22), (-30, -22, -8))
            hb("hair_back", (0, 0.48, -0.65), (1.02, 0.55, 1.35))
            for sx in (1, -1):
                hb(f"lock{sx}a", (sx * 0.88, -0.12, -0.55), (0.28, 0.32, 0.85), (0, sx * 6, 0))
                hb(f"lock{sx}b", (sx * 0.84, 0.05, -1.35), (0.30, 0.34, 0.60), (8, -sx * 8, 0))
            gold = material("#D9B25A", 0.25, metal=1.0, name="M_gold")
            for sx in (1, -1):
                ellipsoid(p + f"earring{sx}", (0.05 * R,) * 3, gold, H,
                          (sx * 1.0 * R, -0.02 * R, -0.36 * R), seg=(8, 6))
        elif style == "curls":
            hb("hair_cap", (0, 0.14, 0.2), (1.05, 1.03, 1.0))
            n = 0
            while n < 30:
                th = rnd.uniform(0, 2 * math.pi)
                ph = rnd.uniform(0.0, 1.15)
                x, y, z = math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)
                if y < -0.55 and z < 0.75:
                    continue
                c = (1.02 * x, 0.14 + 1.0 * y, 0.22 + 1.0 * z)
                rr = rnd.uniform(0.22, 0.32)
                hb(f"curl{n}", c, (rr, rr, rr))
                n += 1
        elif style == "bun":
            hb("hair_cap", (0, 0.15, 0.2), (1.05, 1.03, 1.02))
            hb("bun", (0, 0.42, 1.12), (0.44, 0.42, 0.40))
            hb("hair_back", (0, 0.45, -0.2), (0.95, 0.6, 0.75))
            for sx in (1, -1):
                hb(f"strand{sx}", (sx * 0.86, -0.35, -0.25), (0.12, 0.12, 0.42), (0, 0, 0))
        elif style == "pigtails":
            hb("hair_cap", (0, 0.15, 0.22), (1.06, 1.04, 1.02))
            hb("bang", (0, -0.62, 0.62), (0.75, 0.30, 0.32))
            for sx in (1, -1):
                hb(f"tail{sx}", (sx * 1.15, 0.25, 0.1), (0.32, 0.32, 0.55), (0, sx * 30, 0))
                ellipsoid(p + f"tie{sx}", (0.1 * R,) * 3, material("#F7D35C", 0.4), H,
                          (sx * 1.0 * R, 0.2 * R, 0.35 * R), seg=(10, 6))

        if spec.get("glasses"):
            frame = material("#2A1A12", 0.3, coat=0.6, name="M_glasses")
            for sx in (1, -1):
                torus(p + f"lens{sx}", 0.25 * R, 0.035 * R, frame, H,
                      (sx * 0.36 * R, -1.02 * R, 0.07 * R), (90, 0, 0))
                capsule(p + f"temple{sx}", 0.025 * R, 0.025 * R, 0.85 * R, frame, H,
                        (sx * 0.6 * R, -0.98 * R, 0.1 * R), (90, 0, 0))
            capsule(p + "bridge", 0.025 * R, 0.025 * R, 0.22 * R, frame, H,
                    (0.11 * R, -1.04 * R, 0.12 * R), (0, 90, 0))

    # ------------------------------------------------------------------
    def rest_pose(self):
        """Pose neutre (bras légèrement écartés)."""
        J = self.j
        for side, sx in (("L", -1), ("R", 1)):
            J["shoulder_" + side].rotation_euler = (math.radians(4), math.radians(sx * 7), 0)
            J["elbow_" + side].rotation_euler = (math.radians(-10), 0, 0)
