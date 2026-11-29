"""SCÈNE 1 – LA RENCONTRE (scène pilote, ~50 s).

Un vendredi soir, au café « La Petite Lune ». Adam et Yanis discutent à une
table haute. Lina entre avec Inès, prend un chocolat chaud, se retourne… et
le renverse sur la veste d'Adam.

Découpage (voir storyboard/storyboard.md, scène 1) :
  P1  Plan large d'ensemble, travelling avant lent.  Yanis raconte, Adam rit.
  P2  Plan moyen vers la porte : la clochette, Lina et Inès entrent.
  P3  Plan latéral au comptoir : Inès commande, Lina reçoit son chocolat.
  P4  Plan à deux, de profil : la collision, l'éclaboussure, la tache.
  P5  Amorce épaule d'Adam -> gros plan Lina  : « Oh mon Dieu… »
  P6  Amorce épaule de Lina -> gros plan Adam : « C'est pas grave… »
  P7  Gros plan Lina, bras croisés : « T'es toujours aussi arrogant ? »
  P8  Gros plan Adam : « Seulement quand on me plaît. »
  P9  Plan à deux : ils rient, échangent leurs numéros.
  P10 Contrechamp Inès / Yanis : regards complices.
  P11 Plan large qui recule, fondu au noir, titre.
"""
import math

import bpy

import anim as A
import scenekit as K
from audio import tts
from characters import Character, capsule, ellipsoid, material
from human import Human
from mathutils import Euler, Matrix, Vector
from config import FPS, sec
from sets import cafe
from sets.cafe import box, cylinder, emission_mat

SCENE_ID = "s01"
HUMANS = True  # False : personnages stylisés (première version)
TITLE = "Scène 1 – La rencontre"


def make_cup(name, parent, mat_ceramic, mat_choco):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.parent = parent
    cylinder(name + "_body", 0.042, 0.095, mat_ceramic, (0, 0, 0.048), parent=root, r2=0.05, verts=20)
    ellipsoid(name + "_choc", (0.046, 0.046, 0.006), mat_choco, root, (0, 0, 0.09), seg=(14, 6))
    ellipsoid(name + "_cream", (0.03, 0.03, 0.012), material("#F6EBDD", 0.6), root, (0, 0, 0.096), seg=(12, 6))
    from characters import torus
    torus(name + "_handle", 0.022, 0.006, mat_ceramic, root, (0.05, 0, 0.05), (90, 0, 0))
    return root


def make_phone(name, parent, case_color):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.parent = parent
    box(name + "_body", (0.072, 0.008, 0.145), material(case_color, 0.35), (0, 0, 0), parent=root)
    box(name + "_screen", (0.064, 0.004, 0.132), emission_mat("M_screen", "#BFD8FF", 1.6),
        (0, -0.005, 0), parent=root)
    return root


def build(sc):
    sets = cafe.build()
    hinge = sets["door_hinge"]
    ceramic = bpy.data.materials["M_ceramic"]
    choco = bpy.data.materials["M_choco"]

    # lumières de visage pour les plans rapprochés (zone du dialogue)
    K.light("AREA", "face_key_lina", (1.6, 1.1, 2.3), 70, "#FFE7CF", 1.2, (0.8, 2.15, 1.5))
    K.light("AREA", "face_key_adam", (0.1, 2.7, 2.3), 70, "#FFE7CF", 1.2, (0.85, 1.7, 1.6))
    K.light("AREA", "counter_key", (0.4, 3.6, 2.5), 60, "#FFE0C0", 1.5, (0.4, 2.3, 1.4))
    Kind = Human if HUMANS else Character
    adam, lina, yanis, ines = (Kind(k) for k in ("adam", "lina", "yanis", "ines"))
    cast = [adam, lina, yanis, ines]

    events, subs = [], []

    def line(lid, who, char, text, t, gain=1.15):
        info = tts.say(lid, who, text)
        f0 = sec(t)
        A.talk(char, f0, info["envelope"], gain=gain, seed=hash(lid) & 0xFF)
        events.append(dict(type="voice", path=info["path"], t=t, gain=1.0))
        subs.append(dict(t0=t, t1=t + info["duration"] + 0.25, who=char.spec["nom"], text=text))
        return t + info["duration"]

    def sfx(name, t, gain=1.0):
        events.append(dict(type="sfx", name=name, t=t, gain=gain))

    # ------------------------------------------------------------------
    # Positions de départ
    # ------------------------------------------------------------------
    HT = cafe.HIGH_TABLE
    P_adam0 = (1.55, 1.3)
    P_yanis = (2.45, 0.45)
    A.place(adam, 1, P_adam0, A.yaw_towards(P_adam0, HT))
    A.place(yanis, 1, P_yanis, A.yaw_towards(P_yanis, HT))
    P_door_out = (-7.2, 1.0)
    A.place(lina, 1, P_door_out, -90)
    A.place(ines, 1, (P_door_out[0] - 0.6, 0.9), -90)
    for c in cast:
        A.pose(c, 1, "neutral")
        A.expr(c, 1, **A.EXPR_DEFAULT)
        c.cur_pose = ("neutral", None)
        c.cur_expr = dict(A.EXPR_DEFAULT)
        c.cur_look = (None, {})
        A.look_ahead(c, 1)
    A.pose(adam, 1, "hand_on_table")
    adam.cur_pose = ("hand_on_table", None)

    # Accessoires
    # (rattachés aux mains / au torse en fin de construction, voir attach())
    cup = make_cup("lina_cup", None, ceramic, choco)
    A.key_scale(cup, 1, (0, 0, 0))
    A.key_rot(cup, 1, (0, 0, 0))
    stain_m = material("#3E2013", 0.2, coat=0.9)
    stain = ellipsoid("adam_stain", (0.07, 0.012, 0.09), stain_m, None)
    stain2 = ellipsoid("adam_stain2", (0.028, 0.011, 0.055), stain_m, None, (0.05, 0.002, -0.1))
    stain2.parent = stain
    A.key_scale(stain, 1, (0, 0, 0))
    ph_a = make_phone("adam_phone", None, "#1C1C1C")
    ph_l = make_phone("lina_phone", None, "#D9A5B3")
    for ph in (ph_a, ph_l):
        A.key_scale(ph, 1, (0, 0, 0))
    attach_jobs = []

    # ------------------------------------------------------------------
    # P1 – Plan large (0 -> 6 s)
    # ------------------------------------------------------------------
    camA, tA = K.camera("P1_large", (-4.9, -3.9, 2.25), (1.2, 1.4, 1.05), lens=26)
    A.key_loc(camA, sec(0), (-4.9, -3.9, 2.25))
    A.key_loc(camA, sec(6.2), (-4.1, -3.1, 2.0))
    K.cut(sc, sec(0), camA)

    A.look_to(adam, 1, sec(0.5), A.head_pos(yanis, 1))
    A.look_to(yanis, 1, sec(0.5), A.head_pos(adam, 1))
    A.pose_to(yanis, sec(0.9), sec(1.3), "gesture_R")
    t = line("s01_y0", "yanis", yanis, "Franchement, t'aurais dû voir sa tête !", 1.0)
    A.pose_to(yanis, sec(t), sec(t + 0.4), "gesture_L")
    A.expr_to(adam, sec(t - 0.3), sec(t), smile=0.9, brow_up=0.5)
    A.bounce_laugh(adam, sec(t + 0.1), sec(t + 1.9))
    A.expr_to(yanis, sec(t), sec(t + 0.3), smile=0.85, brow_up=0.3)
    A.bounce_laugh(yanis, sec(t + 0.3), sec(t + 1.7))
    A.pose_to(yanis, sec(t + 1.8), sec(t + 2.3), "neutral")

    # ------------------------------------------------------------------
    # P2 – La porte (6 -> 11.5 s)
    # ------------------------------------------------------------------
    camB, tB = K.camera("P2_porte", (0.9, -1.3, 1.55), (-5.6, 1.0, 1.35), lens=30)
    A.key_loc(tB, sec(6.0), (-5.6, 1.0, 1.35))
    A.key_loc(tB, sec(7.4), (-5.2, 1.1, 1.35))
    A.key_loc(tB, sec(11.0), (-0.6, 2.0, 1.3))
    K.cut(sc, sec(6.0), camB)
    A.key_rot(hinge, sec(6.2), (0, 0, 0))
    A.key_rot(hinge, sec(6.8), (0, 0, -82))
    A.key_rot(hinge, sec(8.6), (0, 0, -82))
    A.key_rot(hinge, sec(9.6), (0, 0, 0))
    sfx("door_bell", 6.25, 0.8)
    P_lina_c = (0.78, 2.28)
    P_ines_c = (0.05, 2.32)
    A.walk(lina, sec(6.3), sec(10.7), P_door_out, P_lina_c)
    A.walk(ines, sec(6.5), sec(10.9), (P_door_out[0] - 0.6, 0.9), P_ines_c)
    for c in (lina, ines):
        c.cur_pose = ("neutral", None)
    events.append(dict(type="steps", t0=6.4, t1=10.7, gain=0.5))
    A.expr_to(lina, sec(6.3), sec(7.0), smile=0.45)
    A.look_to(lina, sec(7.0), sec(8.0), A.head_pos(ines, sec(8)), amount=0.6)
    A.look_to(lina, sec(9.0), sec(9.8), None)
    A.turn(lina, sec(10.7), sec(11.1), 180)
    A.turn(ines, sec(10.9), sec(11.3), 170)
    A.look_to(adam, sec(5.5), sec(6.5), A.head_pos(yanis, 1), amount=0.9)
    A.expr_to(adam, sec(6.0), sec(6.6), smile=0.5)
    A.expr_to(yanis, sec(6.0), sec(6.6), smile=0.4)

    # ------------------------------------------------------------------
    # P3 – Au comptoir (11.5 -> 15 s)
    # ------------------------------------------------------------------
    camC, tC = K.camera("P3_comptoir", (1.7, 3.75, 1.6), (0.35, 2.3, 1.4), lens=30,
                        dof="target", fstop=4.0)
    K.cut(sc, sec(11.5), camC)
    A.look_to(ines, sec(11.4), sec(11.8), A.head_pos(lina, sec(11.8)), amount=0.7)
    t = line("s01_i0", "ines", ines, "Je te l'avais dit : c'est le meilleur chocolat de la ville.", 11.7)
    A.pose_to(ines, sec(11.9), sec(12.3), "gesture_L")
    A.pose_to(ines, sec(t), sec(t + 0.4), "neutral")
    A.look_to(lina, sec(11.9), sec(12.3), A.head_pos(ines, sec(12)), amount=0.6)
    A.expr_to(lina, sec(12.0), sec(12.4), smile=0.7, brow_up=0.3)
    # elle reçoit sa tasse
    A.pose_to(lina, sec(12.4), sec(12.9), "hold_cup_R")
    A.key_scale(cup, sec(12.55), (0, 0, 0))
    A.key_scale(cup, sec(12.75), (1, 1, 1))
    sfx("cup_clink", 12.7, 0.5)
    # Adam quitte la table en riant, sans regarder devant lui
    t_end_i = t
    P_adam1 = (0.86, 1.80)
    A.pose_to(adam, sec(12.6), sec(12.9), "neutral")
    A.walk(adam, sec(13.0), sec(15.15), P_adam0, P_adam1, stride=0.5)
    adam.cur_pose = ("neutral", None)
    A.look_to(adam, sec(13.0), sec(13.5), A.head_pos(yanis, 1), amount=1.0)
    t = line("s01_a0", "adam", adam, "Attends, je reviens.", 14.15)
    A.pose_to(yanis, sec(13.0), sec(13.4), "gesture_R")
    A.pose_to(yanis, sec(14.6), sec(15.0), "neutral")

    # ------------------------------------------------------------------
    # P4 – La collision (15 -> 17.6 s)
    # ------------------------------------------------------------------
    camD, tD = K.camera("P4_collision", (-0.85, 1.15, 1.42), (0.83, 1.95, 1.3), lens=34,
                        dof="target", fstop=5.6)
    K.cut(sc, sec(15.0), camD)
    yaw_l = A.turn(lina, sec(14.8), sec(15.35), 0)
    P_lina2 = (0.8, 2.14)
    A.walk(lina, sec(15.35), sec(15.6), P_lina_c, P_lina2, arms=False)
    lina.track.append((sec(15.6), *P_lina2, 0))
    A.place(lina, sec(15.6), P_lina2, 0)
    tc = 15.55  # impact
    sfx("splash", tc, 0.9)
    # la tasse bascule vers Adam
    A.key_rot(cup, sec(tc - 0.1), (0, 0, 0))
    A.key_rot(cup, sec(tc + 0.12), (55, 0, 0))
    A.key_rot(cup, sec(tc + 0.6), (0, 0, 0))
    drop_job = dict(tc=tc)
    drops = []
    A.key_scale(stain, sec(tc) + 4, (0, 0, 0))
    A.key_scale(stain, sec(tc) + 7, (1, 1, 1))
    # réactions
    A.look_to(adam, sec(14.9), sec(15.3), A.head_pos(lina, sec(15.3)), amount=0.8)
    A.expr_to(adam, sec(tc), sec(tc + 0.2), smile=0.0, brow_up=0.9, mouth_open=0.6)
    A.expr_to(lina, sec(tc), sec(tc + 0.2), smile=0.0, brow_up=1.0, sad=0.3, mouth_open=0.7)
    P_adam2 = (0.85, 1.66)
    yaw_a = A.yaw_towards(P_adam2, P_lina2)
    A.place(adam, sec(tc + 0.1), P_adam1, adam.track[-1][3])
    A.place(adam, sec(tc + 0.5), P_adam2, yaw_a)
    A.pose_to(adam, sec(tc + 0.1), sec(tc + 0.5), "look_down_jacket")
    A.look_to(adam, sec(tc + 0.2), sec(tc + 0.6), None, pitch=28)
    A.expr_to(adam, sec(tc + 0.6), sec(tc + 0.9), smile=0.0, brow_up=0.4, mouth_open=0.0)
    A.expr_to(lina, sec(tc + 0.6), sec(tc + 0.9), smile=0.0, sad=0.6, brow_up=0.6, brow_angry=-0.6,
              mouth_open=0.0)
    A.pose_to(lina, sec(tc + 0.4), sec(tc + 0.9), "hands_up_sorry")
    A.key_scale(cup, sec(tc + 0.85), (1, 1, 1))
    A.key_scale(cup, sec(tc + 0.9), (0, 0, 0))  # elle la pose (hors champ)
    A.look_to(lina, sec(tc + 0.2), sec(tc + 0.5), A.head_pos(adam, sec(16), dz=-0.35), amount=0.9)
    A.look_to(ines, sec(tc + 0.1), sec(tc + 0.6), A.head_pos(lina, sec(16)), amount=1.0)
    A.turn(ines, sec(tc + 0.3), sec(tc + 0.9), 120)
    A.expr_to(ines, sec(tc + 0.1), sec(tc + 0.4), smile=0.0, brow_up=0.9, mouth_open=0.4)
    A.expr_to(ines, sec(tc + 0.8), sec(tc + 1.1), smile=0.15, brow_up=0.4, mouth_open=0.0)
    A.look_to(yanis, sec(tc + 0.1), sec(tc + 0.5), A.head_pos(adam, sec(16)), amount=1.0)
    A.expr_to(yanis, sec(tc + 0.2), sec(tc + 0.5), smile=0.0, brow_up=1.0, mouth_open=0.5)
    A.expr_to(yanis, sec(tc + 1.0), sec(tc + 1.4), smile=0.6, brow_up=0.6, mouth_open=0.0)

    # ------------------------------------------------------------------
    # Dialogue en champ / contrechamp
    # ------------------------------------------------------------------
    hl = A.head_pos(lina, sec(17))
    ha = A.head_pos(adam, sec(17))
    camL, tL = K.camera("CU_lina", (1.75, 0.95, 1.53), hl, lens=62, dof="target", fstop=2.0)
    camAd, tAd = K.camera("CU_adam", (1.47, 2.85, 1.58), ha, lens=55, dof="target", fstop=2.0)
    tL.location = (hl[0], hl[1], hl[2] - 0.02)
    tAd.location = (ha[0], ha[1], ha[2] - 0.02)

    # P5 – Lina : « Oh mon Dieu… »
    t5 = 17.4
    K.cut(sc, sec(t5 - 0.35), camL)
    A.look_to(lina, sec(t5 - 0.4), sec(t5), A.head_pos(adam, sec(t5)), amount=1.0)
    t = line("s01_l1", "lina", lina, "Oh mon Dieu, je suis tellement désolée !", t5)
    # Adam relève la tête vers elle pendant qu'elle parle
    A.pose_to(adam, sec(t5 + 0.6), sec(t5 + 1.2), "neutral")
    A.look_to(adam, sec(t5 + 0.8), sec(t5 + 1.4), A.head_pos(lina, sec(t5)), amount=1.0)
    A.expr_to(adam, sec(t5 + 1.0), sec(t - 0.2), smile=0.55, brow_up=0.2)

    # P6 – Adam : « C'est pas grave… »
    t6 = t + 0.6
    K.cut(sc, sec(t6 - 0.3), camAd)
    A.pose_to(adam, sec(t6), sec(t6 + 0.5), "shrug")
    A.expr_to(adam, sec(t6), sec(t6 + 0.4), smile=0.6, brow_up=0.3)
    t = line("s01_a1", "adam", adam,
             "C'est pas grave… Fallait juste trouver une excuse pour me parler, c'est ça ?", t6)
    A.pose_to(adam, sec(t - 0.8), sec(t - 0.2), "neutral")
    A.expr_to(adam, sec(t - 0.8), sec(t - 0.3), smile=0.95, brow_up=0.6, brow_angry=0.2)
    A.pose_to(lina, sec(t6 + 0.5), sec(t6 + 1.0), "neutral")
    A.expr_to(lina, sec(t6 + 1.2), sec(t6 + 1.8), smile=0.1, brow_up=0.8)

    # P7 – Lina : « T'es toujours aussi arrogant ? »
    t7 = t + 0.7
    K.cut(sc, sec(t7 - 0.3), camL)
    A.pose_to(lina, sec(t7 - 0.3), sec(t7 + 0.2), "arms_crossed")
    A.expr_to(lina, sec(t7 - 0.3), sec(t7 + 0.1), smile=0.35, brow_angry=0.55, brow_up=0.0)
    A.look_to(lina, sec(t7 - 0.2), sec(t7 + 0.2), A.head_pos(adam, sec(t7)), amount=1.0, tilt=8)
    t = line("s01_l2", "lina", lina, "T'es toujours aussi arrogant ?", t7)

    # P8 – Adam : « Seulement quand on me plaît. »
    t8 = t + 0.6
    K.cut(sc, sec(t8 - 0.25), camAd)
    A.expr_to(adam, sec(t8 - 0.2), sec(t8 + 0.2), smile=0.9, brow_up=0.5)
    A.look_to(adam, sec(t8 - 0.2), sec(t8 + 0.3), A.head_pos(lina, sec(t8)), amount=1.0, tilt=-7)
    t = line("s01_a2", "adam", adam, "Seulement quand on me plaît.", t8)
    A.expr_to(lina, sec(t - 0.3), sec(t + 0.2), smile=0.8, brow_up=0.5)

    # P9 – Ils rient, échangent leurs numéros
    t9 = t + 0.35
    camE, tE = K.camera("P9_deux", (-0.8, 1.25, 1.48), (0.83, 1.9, 1.38), lens=40, dof="target", fstop=4)
    K.cut(sc, sec(t9), camE)
    A.pose_to(lina, sec(t9), sec(t9 + 0.4), "neutral")
    A.expr_to(lina, sec(t9), sec(t9 + 0.2), smile=1.0, brow_up=0.5)
    A.expr_to(adam, sec(t9), sec(t9 + 0.2), smile=1.0, brow_up=0.5)
    A.bounce_laugh(lina, sec(t9 + 0.1), sec(t9 + 1.6))
    A.bounce_laugh(adam, sec(t9 + 0.2), sec(t9 + 1.6))
    tp = t9 + 1.9
    A.pose_to(adam, sec(tp), sec(tp + 0.5), "phone_R")
    A.pose_to(lina, sec(tp + 0.2), sec(tp + 0.7), "phone_R")
    for ph, dt in ((ph_a, 0.25), (ph_l, 0.45)):
        A.key_scale(ph, sec(tp + dt), (0, 0, 0))
        A.key_scale(ph, sec(tp + dt + 0.1), (1, 1, 1))
    A.look_to(adam, sec(tp + 0.3), sec(tp + 0.7), None, pitch=25)
    A.look_to(lina, sec(tp + 0.5), sec(tp + 0.9), None, pitch=25)
    sfx("phone_ding", tp + 1.6, 0.7)
    A.look_to(adam, sec(tp + 1.9), sec(tp + 2.3), A.head_pos(lina, sec(tp)), amount=1.0)
    A.look_to(lina, sec(tp + 2.0), sec(tp + 2.4), A.head_pos(adam, sec(tp)), amount=1.0)

    # P10 – Inès et Yanis échangent un regard complice
    t10 = tp + 2.6
    camF, tF = K.camera("P10_complices", (-0.6, -0.4, 1.55), (1.2, 1.4, 1.45), lens=24)
    K.cut(sc, sec(t10), camF)
    A.look_to(ines, sec(t10), sec(t10 + 0.5), A.head_pos(yanis, sec(t10)), amount=1.0)
    A.look_to(yanis, sec(t10 + 0.3), sec(t10 + 0.8), A.head_pos(ines, sec(t10)), amount=1.0)
    A.pose_to(ines, sec(t10), sec(t10 + 0.5), "arms_crossed")
    A.expr_to(ines, sec(t10 + 0.4), sec(t10 + 0.9), smile=0.85, brow_up=0.8)
    A.expr_to(yanis, sec(t10 + 0.6), sec(t10 + 1.1), smile=1.0, brow_up=1.0)
    A.pose_to(yanis, sec(t10 + 0.9), sec(t10 + 1.4), "shrug")
    A.pose_to(adam, sec(t10 + 0.5), sec(t10 + 1.0), "neutral")
    A.pose_to(lina, sec(t10 + 0.5), sec(t10 + 1.0), "neutral")
    for ph, dt in ((ph_a, 0.9), (ph_l, 0.95)):
        A.key_scale(ph, sec(t10 + dt), (1, 1, 1))
        A.key_scale(ph, sec(t10 + dt + 0.1), (0, 0, 0))

    # P11 – Plan large qui recule + titre
    t11 = t10 + 3.0
    end = t11 + 6.5
    camG, tG = K.camera("P11_fin", (0.3, -1.4, 1.7), (0.8, 2.0, 1.3), lens=32)
    A.key_loc(camG, sec(t11), (0.3, -1.4, 1.7))
    A.key_loc(camG, sec(end), (0.3, -3.3, 1.75))
    A.key_loc(tG, sec(t11), (0.8, 2.0, 1.3))
    A.key_loc(tG, sec(end), (0.9, 1.8, 1.1))
    K.cut(sc, sec(t11), camG)
    A.look_to(adam, sec(t11 - 0.5), sec(t11), A.head_pos(lina, sec(t11)), amount=1.0)
    A.look_to(lina, sec(t11 - 0.5), sec(t11), A.head_pos(adam, sec(t11)), amount=1.0)
    A.expr_to(adam, sec(t11 + 0.5), sec(t11 + 1.0), smile=0.75)
    A.expr_to(lina, sec(t11 + 0.5), sec(t11 + 1.0), smile=0.8, brow_up=0.2)
    A.walk(ines, sec(t11 + 1.0), sec(t11 + 3.5), P_ines_c, (1.75, 0.95))
    A.look_to(yanis, sec(t11 + 1.0), sec(t11 + 1.5), A.head_pos(ines, sec(t11 + 3)), amount=0.8)
    A.expr_to(yanis, sec(t11 + 1.5), sec(t11 + 2.0), smile=0.7)

    # ------------------------------------------------------------------
    # Accessoires : rattachement aux os, évalué sur la pose réelle
    # ------------------------------------------------------------------
    def socket_of(char, joint):
        return char.socket(joint) if HUMANS else char.j[joint]

    def hand_point(char, f):
        sc.frame_set(f)
        if HUMANS:
            pb = char.arm.pose.bones["wrist.R"]
            return char.arm.matrix_world @ pb.tail
        return char.j["wrist_R"].matrix_world.translation.copy()

    def attach(obj, char, joint, f, loc, rot):
        sock = socket_of(char, joint)
        sc.frame_set(f)
        desired = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
        obj.parent = sock
        obj.matrix_parent_inverse = sock.matrix_world.inverted() @ desired

    f_hold = sec(13.2)
    g = hand_point(lina, f_hold)
    attach(cup, lina, "wrist_R", f_hold, g - Vector((0, 0, 0.06)), (0, 0, A.root_at(lina, f_hold)[2]))
    for ph, char, dt in ((ph_a, adam, 0.9), (ph_l, lina, 1.1)):
        f = sec(tp + dt)
        g = hand_point(char, f)
        attach(ph, char, "wrist_R", f, g + Vector((0, 0, 0.04)), (-20, 0, A.root_at(char, f)[2] + 180))
    # tache : sur le torse d'Adam, face à l'avant
    f_st = sec(tc + 0.3)
    sc.frame_set(f_st)
    yaw = A.root_at(adam, f_st)[2]
    fwd = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
    if HUMANS:
        chest = adam.arm.matrix_world @ adam.arm.pose.bones["spine02"].tail
        p_chest = chest + fwd * 0.13 - Vector((0, 0, 0.02))
    else:
        p_chest = adam.j["spine"].matrix_world @ Vector((0.025, -0.12, 0.31 * adam.s))
    attach(stain, adam, "spine", f_st, p_chest, (0, 0, yaw))
    # éclaboussures (de la tasse vers la tache)
    sc.frame_set(sec(tc))
    p_cup = cup.matrix_world.translation.copy() + Vector((0, 0, 0.08))
    import random as _r
    rnd = _r.Random(4)
    for i in range(9):
        d = ellipsoid(f"drop{i}", (0.018,) * 3, choco, None, p_cup, seg=(8, 6))
        A.key_scale(d, sec(tc) - 1, (0, 0, 0))
        A.key_loc(d, sec(tc), tuple(p_cup))
        A.key_scale(d, sec(tc), (1, 1, 1))
        mid = [(a + b) / 2 for a, b in zip(p_cup, p_chest)]
        mid = (mid[0] + rnd.uniform(-0.08, 0.08), mid[1] + rnd.uniform(-0.05, 0.05), mid[2] + rnd.uniform(0.05, 0.15))
        A.key_loc(d, sec(tc) + 3, mid)
        hit = (p_chest[0] + rnd.uniform(-0.05, 0.05), p_chest[1] + rnd.uniform(-0.02, 0.02),
               p_chest[2] + rnd.uniform(-0.08, 0.04))
        A.key_loc(d, sec(tc) + 6, hit)
        A.key_scale(d, sec(tc) + 5, (1, 1, 1))
        A.key_scale(d, sec(tc) + 7, (0, 0, 0))
        drops.append(d)

    # Vie : clignements, respiration
    nf = sec(end)
    for i, c in enumerate(cast):
        A.blinks(c, 1, nf, seed=i + 1)
        A.breathe(c, 1, nf, period=88 + 8 * i)

    events.append(dict(type="music", name="theme", t=0.0, dur=end, gain=0.55, duck=True))
    events.append(dict(type="ambience", name="cafe", t=0.0, dur=end, gain=0.7))
    return dict(frame_end=nf, duration=end, events=events, subs=subs,
                title=dict(text="SI C'ÉTAIT À REFAIRE", t0=end - 4.5, t1=end))
