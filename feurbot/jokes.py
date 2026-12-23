"""Blagues, répliques au second degré et l'art ancestral du « quoi → feur »."""

import random
import re

from .univers import FEUR, emoji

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

# Dernier mot du message -> chute. Le « quoi » répond toujours, le reste une fois sur quatre.
QUOI_ANSWERS = [
    FEUR, FEUR, FEUR, FEUR, "feur. Désolé, c'est plus fort que moi.",
    f"{emoji('quoi')} → {emoji('bonk')}", f"coif<b>feur</b> {emoji('coiffe')}",
]
FEUR_RULES = [
    (re.compile(r"(?:quoi+|koi+|kwa+|quoa+|koa+)"), QUOI_ANSWERS),
    (re.compile(r"pourquoi+"), ["pour feur"]),
    (re.compile(r"oui+"), ["stiti 🤡"]),
    (re.compile(r"ouai+s?"), ["stern"]),
    (re.compile(r"non+"), ["bril"]),
    (re.compile(r"hei+n+"), ["deux", "apagnan"]),
    (re.compile(r"comment"), ["dant 🛡"]),
    (re.compile(r"qui+"), ["rikou"]),
    (re.compile(r"quand"), ["dide"]),
    (re.compile(r"moi"), ["sissure ✨"]),
    (re.compile(r"toi"), ["lette 🗑"]),
    (re.compile(r"[çcs]a"), ["pristi"]),
    (re.compile(r"mais"), ["zon"]),
    (re.compile(r"a+h+"), ["bricot 🔥"]),
]
_WORD = re.compile(r"[a-zàâçéèêëîïôûùüÿœæ]+")
_QUOI = FEUR_RULES[0][0]
# « quoi (pas de feur) », « quoi sans feur »... : les petits malins
_ANTI_FEUR = re.compile(r"\b(?:pas|sans|no|anti|stop|interdit)\s+(?:de\s+|d'|le\s+)?feur", re.I)
_LAUGH = re.compile(r"\b(?:mdr+|ptdr+|xptdr+|lol+|mort de rire|jpp+)\b", re.I)


class FeurResult:
    def __init__(self, answer: str | None = None, is_quoi: bool = False, reaction: str | None = None) -> None:
        self.answer = answer
        self.is_quoi = is_quoi
        self.reaction = reaction


def analyze(text: str) -> FeurResult:
    """Ce que le bot répond (et la réaction qu'il met) à un message ordinaire."""
    lowered = text.lower()
    words = _WORD.findall(lowered)
    laugh = "🤣" if _LAUGH.search(lowered) else None
    if not words:
        return FeurResult(reaction=laugh)
    last = words[-1]

    if _ANTI_FEUR.search(lowered) and any(_QUOI.fullmatch(word) for word in words):
        return FeurResult("Bien essayé. Feur.", is_quoi=True, reaction="🤡")
    if last == "feur":
        return FeurResult("Tu fais mon travail maintenant ? 💥", reaction=laugh)
    for index, (pattern, answers) in enumerate(FEUR_RULES):
        if pattern.fullmatch(last):
            if index == 0:
                return FeurResult(random.choice(answers), is_quoi=True, reaction="🤡")
            if random.random() < 0.25:
                return FeurResult(random.choice(answers), reaction=laugh)
            break
    return FeurResult(reaction=laugh)


def quip(kind: str) -> str:
    return random.choice(QUIPS[kind])


# Nombre de « quoi » -> titre (record du groupe avant la refonte : 7)
FEUR_TITLES = {
    3: "Victime certifiée",
    7: "Client fidèle du feur",
    15: "Abonné au feur",
    30: "Légende du quoi",
    60: "Le quoi incarné",
}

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


def insult() -> str:
    """Insulte vieille France, quand l'IA n'est pas là pour faire mieux."""
    return f"espèce de {random.choice(INSULT_NOUNS)} {random.choice(INSULT_ADJECTIVES)}."
