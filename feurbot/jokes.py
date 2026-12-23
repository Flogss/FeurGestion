"""Les phrases toutes faites : sanctions, roulette, insultes vieille France (le « quoi → feur » est dans moteur.py)."""

import random

from .moteur import draw

# Petite phrase ajoutée sous les messages du bot, selon la situation
QUIPS = {
    "ban": [
        "Il est parti acheter des clopes. Pour toujours.",
        "Allez, ouste ! Et on ne revient pas.",
        "Banni. C'est triste. Enfin non, pas vraiment.",
        "La porte, c'est par là. Ah, trop tard, elle est fermée.",
        "Feur-mé définitivement. 🔒",
        "Il a demandé « quoi ? ». On a répondu « dehors ».",
    ],
    "mute": [
        "Chut. On t'a assez entendu.",
        "Mode avion activé.",
        "Le silence est d'or. Profite, t'es riche maintenant.",
        "Tu peux toujours lire. C'est déjà ça.",
        "Bouche cousue, comme un « quoi » sans « feur ».",
        "Ton clavier est en vacances. Pas toi.",
    ],
    "kick": [
        "Dehors ! Mais la porte reste entrouverte.",
        "Petit tour à l'extérieur, ça va te faire du bien.",
        "Kické avec amour. Enfin, avec un pied.",
        "Va prendre l'air, reviens quand t'es calmé.",
    ],
    "unban": [
        "Pardonné. Pour cette fois.",
        "Tout le monde a droit à une deuxième chance. Pas à une troisième.",
        "Il peut revenir avec un lien. S'il ose.",
    ],
    "unmute": [
        "Tu peux reparler. Choisis bien tes mots (évite « quoi »).",
        "Le micro est rallumé 🔊",
        "Liberté d'expression restaurée. Ne la gâche pas.",
    ],
    "not_admin": [
        "🤡 T'as cru t'étais admin ? Retourne jouer.",
        "⛔️ Bien essayé. Mais non.",
        "Tu n'as pas le pouvoir. Ni le charisme, d'ailleurs.",
        "Commande réservée à l'équipe. Toi, tu peux faire /flocko, c'est déjà pas mal.",
        "Je vais faire comme si j'avais rien vu. 👀",
        "Erreur 403 : t'es pas admin. Quoi ? Feur.",
    ],
}


def quip(kind: str) -> str:
    return draw(f"quip:{kind}", QUIPS[kind])


ROULETTE_SAFE = ["Clic. Tu vis.", "Clic. Ouf.", "Clic. Ta mère peut dormir tranquille.", "Clic. Le barillet t'aime bien. Lui."]
ROULETTE_DEAD = [
    "PAN ! {mention} est mort. 1 minute de silence.",
    "PAN ! {mention} a perdu. On se recueille 1 minute.",
    "PAN ! {mention} rejoint le cimetière des bavards pour 1 minute.",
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
    "Tu lis tout, tu dis rien. Les meubles font pareil, mais ils servent.",
    "Ton silence, c'est ce que tu as écrit de mieux.",
    "Le groupe a une plante verte. Elle participe plus que toi.",
    "On t'a cru parti. Personne n'a vérifié.",
    "À ce stade c'est plus de la discrétion, c'est de la poussière.",
    "Ton dernier message est au musée, entre les dinosaures et la politesse.",
    "Même tes fautes d'orthographe nous manquent. Un peu.",
]


def insult() -> str:
    """Insulte vieille France, quand l'IA n'est pas là pour faire mieux."""
    return f"espèce de {random.choice(INSULT_NOUNS)} {random.choice(INSULT_ADJECTIVES)}."
