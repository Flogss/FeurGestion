"""Les phrases toutes faites : sanctions, roulette, insultes vieille France (le « quoi → feur » est dans moteur.py)."""

import random

from .moteur import draw

# Petite phrase ajoutée sous les messages du bot, selon la situation
QUIPS = {
    "ban": ["Parti acheter des clopes.", "Allez, ouste !", "C'est triste. Enfin non.", "La porte, c'est par là.", "Feur-mé. 🔒"],
    "mute": ["Chut.", "Mode avion activé.", "Le silence est d'or.", "Tu peux toujours lire.", "Bouche cousue."],
    "kick": ["La porte reste entrouverte.", "Petit tour dehors.", "Kické avec amour.", "Va prendre l'air."],
    "unban": ["Pardonné. Pour cette fois.", "Pas de troisième chance.", "Il peut revenir. S'il ose."],
    "unmute": ["Choisis bien tes mots.", "Le micro est rallumé 🔊", "Ne gâche pas tout."],
    "not_admin": [
        "🤡 T'as cru t'étais admin ?", "⛔️ Bien essayé. Mais non.", "Tu n'as pas le pouvoir.",
        "Réservé à l'équipe.", "J'ai rien vu. 👀", "T'es pas admin. Quoi ? Feur.",
    ],
}


def quip(kind: str) -> str:
    return draw(f"quip:{kind}", QUIPS[kind])


ROULETTE_SAFE = ["Clic. Tu vis.", "Clic. Ouf.", "Clic. Ta mère peut dormir tranquille.", "Clic. Le barillet t'aime bien. Lui."]
ROULETTE_DEAD = [
    "PAN ! {mention} est mort. 1 minute de silence.",
    "PAN ! {mention} a perdu. Silence, 1 minute.",
    "PAN ! {mention} se tait 1 minute.",
]

INSULT_NOUNS = [
    "paltoquet", "faquin", "maraud", "malotru", "gougnafier", "olibrius", "foutriquet", "freluquet", "cuistre",
    "butor", "goujat", "pignouf", "vaurien", "galopin", "bélître", "jean-foutre", "cornichon", "nigaud",
    "sagouin", "zigoto", "malandrin", "gredin", "pleutre", "fripouille", "bougre d'âne", "va-nu-pieds",
]
INSULT_ADJECTIVES = [
    "mal embouché", "de basse extraction", "à la manque", "en carton", "de pacotille", "mal dégrossi",
    "sans vergogne", "à roulettes", "de compétition", "en promotion", "du dimanche", "au rabais", "sous-cuit",
    "mal luné", "de seconde zone", "en solde", "périmé", "mal fini",
]


# /clash sur quelqu'un qui n'a rien écrit depuis deux jours
SILENT = [
    "Deux jours sans un mot. Le groupe a failli s'améliorer.",
    "Tu lis tout, tu dis rien. Comme un meuble.",
    "Ton silence, c'est ce que tu as écrit de mieux.",
    "La plante verte participe plus que toi.",
    "On t'a cru parti. Personne n'a vérifié.",
    "C'est plus de la discrétion, c'est de la poussière.",
    "Ton dernier message est au musée.",
    "Même tes fautes d'orthographe nous manquent. Un peu.",
]


def insult() -> str:
    """Insulte vieille France, quand l'IA n'est pas là pour faire mieux."""
    return f"espèce de {random.choice(INSULT_NOUNS)} {random.choice(INSULT_ADJECTIVES)}."
