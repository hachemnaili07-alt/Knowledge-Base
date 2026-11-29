"""Animation par clés : déplacements, marche, regard, expressions,
synchro labiale à partir de l'enveloppe des voix, clignements, respiration."""
import math
import random

from mathutils import Vector

D = math.radians


def key_loc(obj, f, loc):
    obj.location = loc
    obj.keyframe_insert("location", frame=f)


def key_rot(obj, f, deg):
    obj.rotation_euler = [D(a) for a in deg]
    obj.keyframe_insert("rotation_euler", frame=f)


def key_scale(obj, f, sc):
    obj.scale = sc
    obj.keyframe_insert("scale", frame=f)


def key_shape(char, name, f, value):
    kb = char.mouth.data.shape_keys.key_blocks[name]
    kb.value = value
    kb.keyframe_insert("value", frame=f)


# --------------------------------------------------------------------------
# Racine : position et orientation au sol
# --------------------------------------------------------------------------
def yaw_towards(p_from, p_to):
    dx, dy = p_to[0] - p_from[0], p_to[1] - p_from[1]
    return math.degrees(math.atan2(dx, -dy))


def place(char, f, pos, yaw):
    r = char.j["root"]
    key_loc(r, f, (pos[0], pos[1], pos[2] if len(pos) > 2 else 0.0))
    key_rot(r, f, (0, 0, yaw))
    char.track.append((f, pos[0], pos[1], yaw))
    char.track.sort()


def root_at(char, f):
    tr = char.track
    if not tr:
        return 0.0, 0.0, 0.0
    if f <= tr[0][0]:
        return tr[0][1:]
    for a, b in zip(tr, tr[1:]):
        if a[0] <= f <= b[0]:
            t = (f - a[0]) / max(1, b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    return tr[-1][1:]


def turn(char, f0, f1, yaw_to):
    x, y, yaw = root_at(char, f0)
    # chemin angulaire le plus court
    while yaw_to - yaw > 180:
        yaw_to -= 360
    while yaw_to - yaw < -180:
        yaw_to += 360
    place(char, f0, (x, y), yaw)
    place(char, f1, (x, y), yaw_to)
    # petit pas de pied pendant le pivot
    mid = (f0 + f1) // 2
    J = char.j
    key_rot(J["thigh_L"], f0, (0, 0, 0))
    key_rot(J["thigh_L"], mid, (-12, 0, 0))
    key_rot(J["knee_L"], mid, (20, 0, 0))
    key_rot(J["thigh_L"], f1, (0, 0, 0))
    key_rot(J["knee_L"], f0, (0, 0, 0))
    key_rot(J["knee_L"], f1, (0, 0, 0))
    return yaw_to


# --------------------------------------------------------------------------
# Poses
# --------------------------------------------------------------------------
NEUTRAL = {
    "shoulder_L": (4, -7, 0), "elbow_L": (-10, 0, 0), "wrist_L": (0, 0, 0),
    "shoulder_R": (4, 7, 0), "elbow_R": (-10, 0, 0), "wrist_R": (0, 0, 0),
    "thigh_L": (0, 0, 0), "knee_L": (0, 0, 0), "ankle_L": (0, 0, 0),
    "thigh_R": (0, 0, 0), "knee_R": (0, 0, 0), "ankle_R": (0, 0, 0),
    "spine": (0, 0, 0), "hips": (0, 0, 0),
}

POSES = {
    "neutral": {},
    "arms_crossed": {
        "shoulder_L": (-8, -6, 38), "elbow_L": (-88, 0, 0), "wrist_L": (0, 0, 0),
        "shoulder_R": (-8, 6, -38), "elbow_R": (-82, 0, 0), "wrist_R": (0, 0, 0),
    },
    "hold_cup_R": {"shoulder_R": (-15, 6, 0), "elbow_R": (-80, 0, 0), "wrist_R": (0, 0, 0)},
    "phone_R": {"shoulder_R": (-25, 8, -10), "elbow_R": (-95, 0, -20), "wrist_R": (10, 0, 0)},
    "phone_L": {"shoulder_L": (-25, -8, 10), "elbow_L": (-95, 0, 20), "wrist_L": (10, 0, 0)},
    "hands_up_sorry": {
        "shoulder_L": (-30, -10, 0), "elbow_L": (-80, 0, 0),
        "shoulder_R": (-30, 10, 0), "elbow_R": (-80, 0, 0),
    },
    "shrug": {
        "shoulder_L": (-10, -28, 0), "elbow_L": (-70, 0, 0), "wrist_L": (0, 0, 20),
        "shoulder_R": (-10, 28, 0), "elbow_R": (-70, 0, 0), "wrist_R": (0, 0, -20),
    },
    "gesture_R": {"shoulder_R": (-18, 14, 0), "elbow_R": (-60, 0, -10)},
    "gesture_L": {"shoulder_L": (-18, -14, 0), "elbow_L": (-60, 0, 10)},
    "hand_on_table": {
        "shoulder_L": (-30, -6, 0), "elbow_L": (-35, 0, 0),
        "shoulder_R": (-30, 6, 0), "elbow_R": (-35, 0, 0),
    },
    "look_down_jacket": {"spine": (12, 0, 0), "shoulder_L": (-10, -22, 0), "elbow_L": (-30, 0, 0),
                         "shoulder_R": (-10, 22, 0), "elbow_R": (-30, 0, 0)},
    "laugh": {"spine": (-6, 0, 0)},
    "step_back": {"spine": (-8, 0, 0)},
}


def pose(char, f, name="neutral", only=None, extra=None):
    """Pose complète (neutre + surcharge). `only` restreint aux articulations listées."""
    p = dict(NEUTRAL)
    p.update(POSES[name])
    if extra:
        p.update(extra)
    for j, rot in p.items():
        if only and not any(j.startswith(o) for o in only):
            continue
        key_rot(char.j[j], f, rot)


# --------------------------------------------------------------------------
# Marche
# --------------------------------------------------------------------------
def walk(char, f0, f1, p0, p1, stride=0.62, arms=True):
    yaw = yaw_towards(p0, p1)
    dist = math.dist(p0, p1)
    n = max(2, round(dist / stride))
    J = char.j
    r = char.j["root"]
    place(char, f0, p0, yaw)
    for i in range(n * 2 + 1):
        t = i / (n * 2)
        f = round(f0 + (f1 - f0) * t)
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        contact = (i % 2 == 0)
        bob = -0.025 * char.s if contact else 0.01 * char.s
        if i in (0, n * 2):
            bob = 0.0
        key_loc(r, f, (x, y, bob))
        key_rot(r, f, (0, 0, yaw))
        lead = "L" if (i // 2) % 2 == 0 else "R"
        trail = "R" if lead == "L" else "L"
        if i in (0, n * 2):
            for s in "LR":
                key_rot(J["thigh_" + s], f, (0, 0, 0))
                key_rot(J["knee_" + s], f, (0, 0, 0))
                key_rot(J["ankle_" + s], f, (0, 0, 0))
            if arms:
                pose(char, f, "neutral", only=["shoulder", "elbow"])
            continue
        if contact:
            key_rot(J["thigh_" + lead], f, (-24, 0, 0))
            key_rot(J["knee_" + lead], f, (6, 0, 0))
            key_rot(J["ankle_" + lead], f, (-10, 0, 0))
            key_rot(J["thigh_" + trail], f, (16, 0, 0))
            key_rot(J["knee_" + trail], f, (18, 0, 0))
            key_rot(J["ankle_" + trail], f, (20, 0, 0))
            if arms:
                sw = 1 if lead == "L" else -1
                key_rot(J["shoulder_L"], f, (sw * 16, -7, 0))
                key_rot(J["shoulder_R"], f, (-sw * 16, 7, 0))
                key_rot(J["elbow_L"], f, (-15 - max(0, -sw) * 15, 0, 0))
                key_rot(J["elbow_R"], f, (-15 - max(0, sw) * 15, 0, 0))
        else:
            swing = "R" if (i // 2) % 2 == 0 else "L"
            stand = "L" if swing == "R" else "R"
            key_rot(J["thigh_" + stand], f, (0, 0, 0))
            key_rot(J["knee_" + stand], f, (4, 0, 0))
            key_rot(J["ankle_" + stand], f, (0, 0, 0))
            key_rot(J["thigh_" + swing], f, (-8, 0, 0))
            key_rot(J["knee_" + swing], f, (48, 0, 0))
            key_rot(J["ankle_" + swing], f, (0, 0, 0))
            if arms:
                key_rot(J["shoulder_L"], f, (0, -7, 0))
                key_rot(J["shoulder_R"], f, (0, 7, 0))
    char.track.append((f1, p1[0], p1[1], yaw))
    char.track.sort()
    return yaw


# --------------------------------------------------------------------------
# Regard et tête
# --------------------------------------------------------------------------
def look(char, f, target, amount=1.0, extra_pitch=0.0, tilt=0.0):
    """Oriente la tête (yaw / pitch) vers un point du monde."""
    x, y, yaw = root_at(char, f)
    head_z = getattr(char, "head_z", char.spec["height"] - char.R)
    d = Vector(target) - Vector((x, y, head_z))
    world_yaw = math.degrees(math.atan2(d.x, -d.y))
    rel = (world_yaw - yaw + 180) % 360 - 180
    rel = max(-75, min(75, rel)) * amount
    horiz = math.hypot(d.x, d.y)
    # rotation +X = tête qui s'incline vers le bas : on inverse (pitch>0 = regarder en haut)
    pitch = -math.degrees(math.atan2(d.z, max(0.05, horiz))) * amount
    # partage rotation cou / tête
    key_rot(char.j["neck"], f, (pitch * 0.3, 0, rel * 0.35))
    key_rot(char.j["head"], f, (pitch * 0.7 + extra_pitch, tilt, rel * 0.65))


def look_ahead(char, f, pitch=0.0, yaw=0.0, tilt=0.0):
    key_rot(char.j["neck"], f, (pitch * 0.3, 0, yaw * 0.35))
    key_rot(char.j["head"], f, (pitch * 0.7, tilt, yaw * 0.65))


# --------------------------------------------------------------------------
# Expressions
# --------------------------------------------------------------------------
def expr(char, f, smile=0.25, sad=0.0, brow_up=0.0, brow_angry=0.0, mouth_open=None):
    key_shape(char, "smile", f, smile)
    key_shape(char, "sad", f, sad)
    if mouth_open is not None:
        key_shape(char, "open", f, mouth_open)
    if getattr(char, "is_human", False):
        key_shape(char, "brow_up", f, max(-0.3, min(1.0, brow_up)))
        key_shape(char, "brow_angry", f, max(0.0, brow_angry))
        key_shape(char, "brow_sad", f, max(0.0, -brow_angry))
        return
    R = char.R
    for side in "LR":
        br = char.j["brow_" + side]
        base = br["base_loc"]
        sx = br["sx"]
        key_loc(br, f, (base[0], base[1], base[2] + brow_up * 0.09 * R - abs(brow_angry) * 0.03 * R))
        key_rot(br, f, (0, -sx * 8 - sx * brow_angry * 18, 0))


def talk(char, f0, envelope, gain=1.0, nod=True, seed=0):
    """Synchro labiale : ouverture de bouche = enveloppe RMS de la voix (1 valeur / image)."""
    rnd = random.Random(seed)
    key_shape(char, "open", f0 - 2, 0.0)
    prev = None
    for i, e in enumerate(envelope):
        v = max(0.0, min(1.0, e * gain))
        # quantification légère, évite des clés inutiles
        v = round(v * 20) / 20
        if prev is None or abs(v - prev) > 0.04 or i == len(envelope) - 1:
            key_shape(char, "open", f0 + i, v)
            prev = v
    key_shape(char, "open", f0 + len(envelope) + 2, 0.0)
    if nod:
        hc = char.j["head_c"]
        n = len(envelope)
        key_rot(hc, f0, (0, 0, 0))
        for k in range(f0 + 8, f0 + n, 10):
            key_rot(hc, k, (rnd.uniform(-5, 4), rnd.uniform(-4, 4), rnd.uniform(-3, 3)))
        key_rot(hc, f0 + n + 6, (0, 0, 0))


def blinks(char, f0, f1, seed=0):
    rnd = random.Random(seed)
    f = f0 + rnd.randint(10, 50)
    if getattr(char, "is_human", False):
        while f < f1:
            key_shape(char, "blink", f - 1, 0.0)
            key_shape(char, "blink", f + 1, 1.0)
            key_shape(char, "blink", f + 3, 0.0)
            f += rnd.randint(55, 120)
        return
    while f < f1:
        for e in char.eyes:
            key_scale(e, f - 1, (1, 1, 1))
            key_scale(e, f + 1, (1, 1, 0.08))
            key_scale(e, f + 3, (1, 1, 1))
        f += rnd.randint(55, 120)


def breathe(char, f0, f1, period=96):
    sp = char.j["spine"]
    f = f0
    i = 0
    while f <= f1:
        s = 1.0 + (0.012 if i % 2 else 0.0)
        key_scale(sp, f, (s, s, 1.0 + (0.006 if i % 2 else 0)))
        f += period // 2
        i += 1


def bounce_laugh(char, f0, f1):
    """Rire : petits sursauts des épaules et de la tête, bouche ouverte souriante."""
    sp = char.j["spine"]
    for k, f in enumerate(range(f0, f1, 4)):
        key_rot(sp, f, (-6 + (3 if k % 2 else 0), 0, 0))
        key_shape(char, "open", f, 0.55 if k % 2 else 0.25)
    key_rot(sp, f1, (0, 0, 0))
    key_shape(char, "open", f1, 0.0)


# --------------------------------------------------------------------------
# Transitions avec maintien : on garde l'état courant jusqu'à f0 puis on
# passe au nouvel état à f1 (évite les dérives d'interpolation).
# --------------------------------------------------------------------------
def pose_to(char, f0, f1, name="neutral", extra=None, only=None):
    cur_name, cur_extra = getattr(char, "cur_pose", ("neutral", None))
    pose(char, f0, cur_name, only=only, extra=cur_extra)
    pose(char, f1, name, only=only, extra=extra)
    char.cur_pose = (name, extra)


EXPR_DEFAULT = dict(smile=0.25, sad=0.0, brow_up=0.0, brow_angry=0.0)


def expr_to(char, f0, f1, **kw):
    cur = dict(getattr(char, "cur_expr", EXPR_DEFAULT))
    expr(char, f0, **cur)
    new = dict(EXPR_DEFAULT)
    new.update(kw)
    expr(char, f1, **new)
    char.cur_expr = new


def look_to(char, f0, f1, target=None, **kw):
    """target=None : regard droit devant."""
    cur = getattr(char, "cur_look", (None, {}))
    if cur[0] is None:
        look_ahead(char, f0, **cur[1])
    else:
        look(char, f0, cur[0], **cur[1])
    if target is None:
        look_ahead(char, f1, **kw)
    else:
        look(char, f1, target, **kw)
    char.cur_look = (target, kw)


def head_pos(char, f, dz=0.0):
    x, y, _ = root_at(char, f)
    return (x, y, getattr(char, "head_z", char.spec["height"] - char.R) + dz)
