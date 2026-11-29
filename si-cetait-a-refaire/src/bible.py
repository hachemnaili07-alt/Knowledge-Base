"""Bible des personnages : source unique de vérité pour leur apparence.

Chaque personnage est construit à partir de ces seules valeurs, dans toutes
les scènes : même visage, même coiffure, même morphologie, même tenue de
référence. Modifier un personnage = modifier cette fiche, jamais une scène.

Couleurs en sRGB hexadécimal. Distances en mètres.
"""

CHARACTERS = {
    "adam": dict(
        nom="Adam", age=22,
        description="Ambitieux, drôle, sensible. Cache ses blessures derrière son sourire.",
        height=1.80, build=1.00,          # morphologie : largeur relative
        head_scale=1.00,
        skin="#C98E6C", lips="#7A3A30",
        eyes="#4A2E1C", brows="#2B1A12",
        hair="#2B1A12", hair_style="quiff",
        top="#B07A45", top_kind="jacket",  # veste camel (celle qui sera tachée)
        shirt="#F2EFE8",                   # t-shirt blanc
        pants="#2C3A55", shoes="#F0F0F0",
        voice=dict(voice="mb-fr1", pitch=42, speed=158),
    ),
    "lina": dict(
        nom="Lina", age=21,
        description="Douce, indépendante, pleine de caractère. Aime les petites attentions.",
        height=1.66, build=0.86,
        head_scale=0.97,
        skin="#E2B08F", lips="#9E3F48",
        eyes="#3B2414", brows="#3A2416",
        hair="#3A2416", hair_style="long_waves",
        top="#EFE4CF", top_kind="sweater",  # pull crème
        shirt="#EFE4CF",
        accent="#8C2F3B",                    # écharpe bordeaux
        pants="#6F8FB3", shoes="#6B4026",
        voice=dict(voice="mb-fr4", pitch=55, speed=160),
    ),
    "yanis": dict(
        nom="Yanis", age=23,
        description="Meilleur ami d'Adam. Drôle et loyal, toujours de bon conseil.",
        height=1.83, build=1.08,
        head_scale=1.02,
        skin="#8A5A3C", lips="#4A261C",
        eyes="#24160E", brows="#140D09",
        hair="#140D09", hair_style="curls",
        top="#3E6B4C", top_kind="hoodie",   # sweat vert forêt
        shirt="#3E6B4C",
        pants="#222222", shoes="#F0F0F0",
        voice=dict(voice="mb-fr3", pitch=35, speed=165),
    ),
    "ines": dict(
        nom="Inès", age=21,
        description="Meilleure amie de Lina. Protectrice et franche.",
        height=1.63, build=0.88,
        head_scale=0.97,
        skin="#B98063", lips="#7E3434",
        eyes="#2E1B10", brows="#5A2A18",
        hair="#7A3420", hair_style="bun",
        glasses=True,
        top="#1E1E22", top_kind="jacket",   # veste noire
        shirt="#7E2338",                    # haut bordeaux
        pants="#1A1A1A", shoes="#1A1A1A",
        voice=dict(voice="mb-fr2", pitch=60, speed=168),
    ),
    "fille": dict(
        nom="Lou (leur fille)", age=4,
        description="Apparaît dans la scène 10. Cheveux de Lina, sourire d'Adam.",
        height=1.02, build=0.70,
        head_scale=0.92,
        skin="#D9A383", lips="#B5545A",
        eyes="#3B2414", brows="#3A2416",
        hair="#3A2416", hair_style="pigtails",
        top="#F2B8C6", top_kind="sweater",
        shirt="#F2B8C6",
        pants="#F2B8C6", shoes="#F7D35C",
        voice=dict(voice="mb-fr4", pitch=85, speed=150),
    ),
}


def srgb(hex_color, alpha=1.0):
    """Hex sRGB -> RGBA linéaire (espace de travail de Blender)."""
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, alpha)
