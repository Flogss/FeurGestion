"""Le catalogue de l'univers FEUR : ce que raconte chaque création, ses emojis, ses mots de recherche, sa famille.

L'ordre des dictionnaires est l'ordre des packs publiés : on ajoute toujours à la fin, on ne réordonne jamais.
Règles Telegram : 1 à 20 emojis par création, 64 caractères de mots-clés au total.

    build/atelier/bin/python tools/atelier/catalogue.py    (écrit le tableau des créations dans docs/univers-feur.md)
"""

import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"

# nom : (titre, emojis (le premier s'affiche si l'animation ne peut pas l'être), mots-clés, lot de sortie)
PERSOS = {
    "feur": ("La signature", "🔥 😎 😉", "feur coiffeur banane classe", 1),
    "rire": ("Mort de rire", "😂 🤣 😆", "mdr ptdr rire lol", 1),
    "rage": ("Crash out", "😡 🤬 😤", "rage colère énervé crash", 1),
    "star": ("Aura infinie", "💅 💁 😌", "star aura rizz stylé cheveux", 1),
    "danse": ("Disco", "🕺 💃 🪩", "danse disco soirée afro", 1),
    "choc": ("Chokbar", "😱 🤯 😮", "choc chokbar choqué wtf", 1),
    "pleure": ("Les grandes eaux", "😭 😢 🥲", "pleure triste larmes snif", 1),
    "feu": ("Banger", "❤️‍🔥 🔥", "feu banger incendie lourd", 1),
    "cheh": ("CHEH", "🫵 😝 😏", "cheh bienfait tiens karma", 1),
    "bravo": ("Bravo champion", "👏 🙄", "bravo gg applaudir ironie", 1),
    "perche": ("Perché", "😵‍💫 🥴 🤪", "perché délire espace canard", 1),
    "juge": ("Coupable", "⚖️ 👨‍⚖️", "juge coupable tribunal ban", 1),
    "dodo": ("Dodo", "😴 💤 🥱", "dodo nuit sommeil ennui", 1),
    "fete": ("La fête", "🥳 🎉 🎊", "fête anniv confettis joyeux", 1),
    "panique": ("Chauve", "😰 😨 🫨", "panique chauve stress secours", 1),
    "doigt": ("À la manivelle", "🖕", "doigt dégage manivelle", 1),
    "legende": ("FEUR en or", "👑 🤩 🌟", "légende or rare roi goat", 1),
    "coiffe": ("Le coif-feur", "💇 ✂️ 💈", "coiffeur coupe ciseaux", 1),
    "vent": ("Le bide", "🍃 🦗 😶", "vent bide silence malaise", 1),
    "coeur": ("Coup de foudre", "😍 ❤️ 🥰", "amour coeur love crush", 1),
    "quoi": ("QUOI ?", "❓ 🤔 😯", "quoi hein question", 1),
    "toutvabien": ("Tout va bien", "🙃 ☕ 😅", "toutvabien fine calme café", 1),
    "nerd": ("Euh… techniquement", "🤓 ☝️", "nerd techniquement intello", 1),
    "popcorn": ("Il se régale", "🍿 🎬", "popcorn drama clash embrouille", 1),
    "chargement": ("Bloqué à 99 %", "⏳ 🧠 ⌛", "chargement lag cerveau 99", 1),
    "bonk": ("BONK", "🔨 😵 🤕", "bonk batte tape chut", 1),
    "chouette": ("Le malaise", "👀 🦉 😬", "malaise gênant regard chouette", 1),
    "clown": ("Le clown, c'est moi", "🤡 🎪", "clown guignol honte", 1),
    "pnj": ("PNJ", "😐 😶", "pnj npc vide passant", 1),
    "rateau": ("Le râteau", "🥀 💔 💐", "râteau recalé friendzone fleurs", 1),
    "chat": ("T'inquiète, ça va", "👍 😿 🥺", "chat çava pouce triste", 1),
    "pigeon": ("Bof", "🤷 🐦 🥖", "pigeon bof jsp osef paris", 1),
    "moai": ("Le moaï", "🗿", "moai sigma silence basse", 1),
    "carre": ("C'est carré", "👌 📐 🟥", "carré ok validé propre", 1),
    "mort": ("Je suis mort", "💀 ☠️", "mort crâne squelette dead", 1),
    "rouleau": ("Au bout du rouleau", "🧻 😩 😮‍💨", "rouleau fatigué fini épuisé", 1),
    "seum": ("Le seum", "😒 🌧 ☹️", "seum dégoûté nuage boude", 1),
    "facepalm": ("Non mais sérieux", "🤦", "facepalm sérieux honte abusé", 1),
    "mytho": ("Mytho", "🤥", "mytho menteur nez pinocchio", 1),
    "greve": ("En grève", "✊ 🪧 🙅", "grève non refus jamais", 1),
}

# Stickers seulement (ils sont plus larges qu'un emoji)
MEGA = {
    "mega": ("Mega FEUR animé", "💥 🔥", "mega feur géant énorme", 1),
    "megafixe": ("Mega FEUR", "🧱 🔥", "mega feur géant fixe", 1),
}

# famille : (titre, visage du bouton, créations de la plus à la moins demandée)
FAMILLES = {
    "feur": ("FEUR", "feur", "feur star feu cheh doigt coiffe coeur danse juge fete greve carre bravo dodo vent legende"),
    "memes": ("Memes", "moai", "toutvabien moai chouette pnj chat nerd clown bonk popcorn pigeon rateau chargement mytho rouleau vent quoi carre"),
    "reactions": ("Réactions", "choc", "rire choc rage pleure mort seum facepalm panique bravo cheh coeur popcorn doigt dodo fete"),
    "rares": ("Rares", "legende", "legende perche mort danse coiffe moai mega megafixe"),
}

# Objets vivants : ils remplacent les icônes dans les messages du bot. nom : emoji remplacé
OBJETS = {
    "check": "✅", "croix": "❌", "interdit": "⛔", "muet": "🔇", "son": "🔊", "botte": "👢", "alerte": "⚠", "bouclier": "🛡",
    "couronne": "👑", "chrono": "⏱", "crayon": "✏", "poubelle": "🗑", "vague": "🌊", "sirene": "🚨", "profil": "👤", "barres": "📊",
    "trophee": "🏆", "fiole": "🧪", "pistolet": "🔫", "epees": "⚔", "robot": "🤖", "journal": "📰", "note": "🎵", "disquette": "💾",
    "engrenage": "⚙", "salut": "👋", "detective": "🕵", "punaise": "📌", "interro": "❓", "boum": "💥", "bulle": "💬", "cadenas": "🔒",
    "libre": "🆓", "manette": "🎮", "medaille": "🎖", "premier": "🥇", "deuxieme": "🥈", "troisieme": "🥉", "etincelles": "✨",
    "cloche": "🔔", "urne": "🗳", "porte": "📥", "info": "ℹ", "lien": "🔗", "sablier": "⏳", "cible": "🎯", "courbe": "📈", "loupe": "🔍",
    "trombone": "📎",
}
LETTRES = {"lettre_f": "F", "lettre_e": "E", "lettre_u": "U", "lettre_r": "R"}
# Dans les messages du bot, ces emojis-là sont joués par un personnage
ACTEURS = {"🤡": "clown", "👀": "chouette", "🔥": "feu"}


def verifie():
    """Le catalogue respecte les règles de Telegram et ne parle que de créations qui existent."""
    for nom, (_, emojis, mots, _) in {**PERSOS, **MEGA}.items():
        assert 1 <= len(emojis.split()) <= 20 and len(mots.replace(" ", "")) <= 64 and len(mots.split()) <= 20, nom
    for famille, (_, visage, noms) in FAMILLES.items():
        noms = noms.split()
        assert visage in PERSOS and len(noms) == len(set(noms)) and set(noms) <= {*PERSOS, *MEGA}, famille
    ranges = {nom for _, _, noms in FAMILLES.values() for nom in noms.split()}
    assert ranges == {*PERSOS, *MEGA}, f"sans famille : {({*PERSOS, *MEGA}) - ranges}"
    assert len(set(OBJETS.values())) == len(OBJETS) and not set(OBJETS.values()) & set(ACTEURS)


def _tgs(fichier):
    scene = json.loads(gzip.decompress(fichier.read_bytes()))
    return f"{(scene['op'] - scene['ip']) / scene['fr']:.1f} s".replace(".", ","), f"{fichier.stat().st_size / 1024:.0f} Ko"


def tableau():
    """Une ligne par création : ce que c'est, son format final, sa durée, son poids."""
    lignes = ["| Création | Nom | Familles | Durée | Poids |", "|---|---|---|---|---|"]
    for nom, (titre, emojis, _, _) in PERSOS.items():
        familles = ", ".join(t for t, _, noms in FAMILLES.values() if nom in noms.split())
        lignes.append(f"| {emojis.split()[0]} **{titre}** | `{nom}` | {familles} | " + " | ".join(_tgs(BUILD / "feur" / f"{nom}.tgs")) + " |")
    lignes += ["", "| Objet vivant | Remplace | Durée | Poids |", "|---|---|---|---|"]
    for nom, emoji in {**OBJETS, **LETTRES}.items():
        lignes.append(f"| `{nom}` | {emoji} | " + " | ".join(_tgs(BUILD / "feur" / f"{nom}.tgs")) + " |")
    return "\n".join(lignes)


if __name__ == "__main__":
    verifie()
    page = ROOT / "docs" / "univers-feur.md"
    debut, fin = "<!-- tableau -->", "<!-- fin du tableau -->"
    page.write_text(re.sub(f"{debut}.*{fin}", lambda _: f"{debut}\n{tableau()}\n{fin}", page.read_text(), flags=re.S))
    print(f"{len(PERSOS)} personnages, {len(OBJETS)} objets et {len(LETTRES)} lettres décrits dans {page.relative_to(ROOT)}")
