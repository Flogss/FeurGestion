"""Titres et succès : ce qu'on gagne en participant, jamais en écrivant pour rien.

Les points viennent des messages (20 par jour au plus) et surtout du reste : feur placés, jeux, personnages attrapés.
"""

from dataclasses import dataclass

# Points -> titre affiché à côté du nom (16 caractères au plus, sans emoji : règle Telegram)
TITLES = {
    1: "Touriste", 10: "Curieux", 50: "Habitué", 150: "Bavard", 400: "Pilier", 1000: "Légende", 2500: "Feur Suprême",
}
CROWNED = "Tête couronnée"  # remplace le titre de celui qui porte la couronne


def title_of(points: int) -> tuple[str, int | None]:
    """(titre, points du titre suivant ou None)."""
    title, following = "Fantôme", None
    for threshold, name in TITLES.items():
        if points < threshold:
            following = threshold
            break
        title = name
    return title, following


@dataclass(frozen=True)
class Badge:
    title: str
    how: str
    face: str  # le personnage qui le représente
    stat: str  # le compteur regardé (Database.record)
    goal: int
    rare: bool = False  # annoncé à tout le groupe


BADGES = {
    "victime": Badge("Première victime", "Dire « quoi »", "quoi", "quoi", 1),
    "abonne": Badge("Abonné au feur", "Dire « quoi » 15 fois", "cheh", "quoi", 15),
    "incarne": Badge("Le quoi incarné", "Dire « quoi » 60 fois", "facepalm", "quoi", 60, True),
    "premier": Badge("Plus vite que FEUR", "Répondre « feur » avant lui", "feur", "feur", 1),
    "chasseur": Badge("Chasseur", "Le battre 10 fois", "star", "feur", 10),
    "cauchemar": Badge("Son cauchemar", "Le battre 50 fois", "feu", "feur", 50, True),
    "dresseur": Badge("Dresseur", "10 personnages différents", "chat", "persos", 10),
    "musee": Badge("Conservateur", "25 personnages différents", "pigeon", "persos", 25),
    "complet": Badge("Collection complète", "Les 40 personnages", "legende", "persos", 40, True),
    "cent": Badge("Cent pour cent", "Tirer 100 % au /flocko", "danse", "flocko", 100, True),
    "zero": Badge("Zéro pointé", "Tirer 0 % au /flocko", "vent", "flocko0", 1, True),
    "code": Badge("Casseur de code", "Trouver le code du jour", "nerd", "codes", 1),
    "codes": Badge("Obsédé du code", "Trouver 10 codes", "chargement", "codes", 10),
    "voyant": Badge("Voyant", "Trouver le code en 2 essais", "chouette", "code2", 1, True),
    "gachette": Badge("Gâchette", "Gagner 5 duels", "bonk", "duel", 5),
    "majeste": Badge("Sa Majesté", "Porter la couronne", "bravo", "couronne", 1),
    "miracule": Badge("Miraculé", "Survivre 10 fois à la roulette", "mort", "survie", 10),
    "casier": Badge("Casier judiciaire", "Être jugé coupable", "juge", "coupable", 1),
    "menteur": Badge("Menteur professionnel", "Gagner en imposteur", "mytho", "imposteur", 1),
    "accueil": Badge("Comité d'accueil", "Saluer 10 nouveaux", "coeur", "salut", 10),
    "seigneur": Badge("Grand seigneur", "Donner 3 doubles", "fete", "don", 3),
    "memorable": Badge("Mémorable", "Faire réagir le groupe", "popcorn", "memorable", 1),
    "insomnie": Badge("Insomniaque", "Écrire entre 2 h et 5 h, 3 nuits", "dodo", "nuit", 3),
    "meuble": Badge("Fait partie des meubles", "30 jours de présence", "moai", "jours", 30),
}


def earned(stats: dict[str, int]) -> list[str]:
    """Les succès mérités avec ces nombres."""
    return [name for name, badge in BADGES.items() if stats.get(badge.stat, 0) >= badge.goal]
