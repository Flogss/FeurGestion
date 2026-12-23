"""L'univers FEUR publié sur Telegram : créations, familles, Mega FEUR (assets/univers.json, écrit par tools/atelier/publie.py)."""

import json
import random
import unicodedata
from pathlib import Path

UNIVERS = json.loads((Path(__file__).parent / "assets" / "univers.json").read_text())
CREATIONS: dict[str, dict] = UNIVERS["creations"]
FAMILIES: dict[str, dict] = UNIVERS["familles"]
LATEST = [name for name, item in CREATIONS.items() if item["lot"] == max(i["lot"] for i in CREATIONS.values())]

_PIXELS = {
    "F": ("###", "#..", "##.", "#..", "#.."),
    "E": ("###", "#..", "##.", "#..", "###"),
    "U": ("#.#", "#.#", "#.#", "#.#", "###"),
    "R": ("##.", "#.#", "##.", "#.#", "#.#"),
}


# Ce que l'IA a le droit d'employer : un emoji par personnage, remplacé à l'envoi par sa version FEUR.
EMOJIS = " ".join(item["emojis"].split()[0] for name, item in CREATIONS.items() if name not in ("mega", "megafixe", "doigt"))


def tag(emoji_id: str, fallback: str) -> str:
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'


def emoji(name: str) -> str:
    return tag(CREATIONS[name]["emoji"], CREATIONS[name]["emojis"].split()[0])


FEUR = "".join(tag(emoji_id, "🔥") for emoji_id in UNIVERS["lettres"])  # le mot en quatre lettres vivantes


def duo(quoi: str, feur: str) -> str:
    """QUOI demande, FEUR répond : la signature du bot."""
    return f"{emoji('quoi')} {quoi}\n{emoji('feur')} {feur}"


def mega(version: str = "mega") -> str:
    """Le mot en géant : 8 × 6 emojis collés (« mega » animé, « megafixe » immobile)."""
    return "\n".join("".join(tag(emoji_id, "🟥") for emoji_id in row) for row in UNIVERS[version])


def crowd() -> str:
    """FEUR écrit avec des personnages tirés au sort : FE au-dessus de UR, 7 cases de large pour tenir sur un téléphone."""
    blocks = [[f"{_PIXELS[a][i]}.{_PIXELS[b][i]}" for i in range(5)] for a, b in ("FE", "UR")]
    names = [name for name, item in CREATIONS.items() if item["emoji"]]
    faces = iter(random.sample(names, sum(row.count("#") for block in blocks for row in block)))
    empty = tag(UNIVERS["vide"], "⬛")
    return "\n\n".join("\n".join("".join(emoji(next(faces)) if dot == "#" else empty for dot in row) for row in block) for block in blocks)


def _fold(text: str) -> str:
    """Minuscules, sans accents ni variantes d'emoji : « Énervé » et « enerve » se valent."""
    return "".join(ch for ch in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(ch) and ch != "\ufe0f")


_INDEX = {name: _fold(f"{name} {item['titre']} {item['mots']} {item['emojis']}").split() for name, item in CREATIONS.items()}


def find(text: str) -> list[str]:
    """Créations qui répondent à la recherche : une famille (« memes »), puis un nom, un mot-clé ou un emoji."""
    words = _fold(text).split()
    family = [name for key, item in FAMILIES.items() if words and len(words[0]) > 2 and key.startswith(words[0]) for name in item["noms"]]
    hits = [name for name, index in _INDEX.items() if all(any(known.startswith(word) for known in index) for word in words)]
    return list(dict.fromkeys(family + hits))
