"""Le caractère de FEUR : comprendre un message, trouver la réplique, et savoir se taire.

Rien ici ne parle à Telegram ni à la base : tout se teste seul. Trois règles :
- aucune réplique ne revient avant que les autres soient sorties (`draw`) ;
- au plus un message spontané pour douze du groupe (`Pulse.may_speak`) ;
- silence quand le sujet est grave (`Reading.serious`).
"""

import random
import re
import time
from collections import deque
from dataclasses import dataclass
from datetime import date

from .univers import FEUR, duo, emoji

# --- Comprendre un message ---

_WORD = re.compile(r"[a-zàâçéèêëîïôûùüÿœæ]+")
_QUOI = re.compile(r"(?:q+u+o+i+|k+o+i+|k+w+a+|q+u+o+a+|k+o+a+|q+w+a+)")
_FEUR = re.compile(r"(?:coif+)?f+e+u+r+e?")
# « quoi (pas de feur) », « quoi sans feur » : les petits malins
_ANTI = re.compile(r"\b(?:pas|sans|no|anti|stop|interdit)\s+(?:de\s+|d'|le\s+)?feur", re.I)
_LAUGH = re.compile(r"\b(?:mdr+|ptdr+|xptdr+|lol+|jpp+|mort de rire|pété de rire)\b|😂|🤣", re.I)
_FAMILY = (
    r"(?:p[èe]re|m[èe]re|papa|maman|fr[èe]re|s(?:œ|oe)ur|grands?[- ]?(?:p[èe]re|m[èe]re)|pap[iy]|mamie|onclet?|tante|cousine?"
    r"|ami|amie|pote|copain|copine|chien|chienne|chat|chatte|fils|fille)"
)
_SERIOUS = re.compile(
    r"\b(?:d[ée]c[èe]s|d[ée]c[ée]d[ée]e?s?|enterrement|obs[èe]ques|condol[ée]ances|fun[ée]railles|en deuil|suicid\w*|cancer|chimio\w*"
    r"|aux urgences|[àa] l'h[ôo]pital|hospitalis\w+|d[ée]pressi(?:on|f|ve)|agress(?:[ée]e?s?|er|ion)|viol(?:[ée]e?s?|er)?|harc[èe]l\w+|fausse couche"
    r"|(?:envie de|veux|voudrais) (?:mourir|crever|en finir|dispara[îi]tre)|(?:me|se) tuer|plus envie de vivre"
    rf"|{_FAMILY} (?:est|vient de) (?:morte?|mourir))\b",
    re.I,
)
# Ce qui se dit -> la réaction qui va avec (seulement des réactions que Telegram permet à tout le monde)
_MOODS = (
    (_LAUGH, "🤣"),
    (re.compile(r"\b(?:gg|bravo|f[ée]licitations|bien jou[ée])\b", re.I), "👏"),
    (re.compile(r"\b(?:bonne nuit|au lit|vais dormir|dodo)\b", re.I), "😴"),
    (re.compile(r"\b(?:joyeux|bon) anniv", re.I), "🍾"),
    (re.compile(r"\b(?:wtf|choqu[ée]e?|chokbar|c'est abus[ée]|incroyable)\b", re.I), "🤯"),
    (re.compile(r"\b(?:flemme|crev[ée]e?|claqu[ée]e? au sol)\b", re.I), "🥱"),
    (re.compile(r"\b(?:techniquement|scientifiquement|pour [êe]tre pr[ée]cis)\b", re.I), "🤓"),
    (re.compile(r"\b(?:jsp|je sais pas|aucune id[ée]e|ch[ée]pa)\b", re.I), "🤷"),
    (re.compile(r"\b(?:mytho|menteu(?:r|se)|mensonge)\b", re.I), "🤨"),
    (re.compile(r"\b(?:kebab|pizza|tacos|raclette|j'ai faim)\b", re.I), "🌭"),
    (re.compile(r"\b(?:je t'aime|jtm|je vous aime)\b", re.I), "😘"),
)

# Mot juste avant le « quoi » : il se reprend tel quel (« avec quoi » -> « Avec feur. »)
_ECHOED = {
    "de", "à", "en", "sur", "avec", "pour", "ou", "et", "comme", "sinon", "voilà", "enfin", "bref", "genre", "sans", "par", "vers",
    "contre", "dans", "donc", "alors", "bah", "ben", "hein",
}
_ECHOES = {
    "importe": "N'importe feur.", "est": "C'est feur.", "c": "C'est feur.", "a": "À feur.", "dire": "Ça veut dire feur.", "dis": "J'ai dit feur.",
    "dit": "J'ai dit feur.", "fais": "Feur. Et toi ?", "fait": "Du feur.", "faites": "Du feur. Et vous ?", "manges": "Un feur, bien cuit.",
    "mange": "Un feur, bien cuit.", "attends": "J'attends que ça : feur.", "attend": "J'attendais que ça : feur.", "pas": "Moi je sais : feur.",
    "tu": "Moi ? Feur.", "il": "Lui ? Feur.", "elle": "Elle ? Feur.",
}


@dataclass
class Reading:
    """Ce qu'on a compris d'un message."""

    quoi: bool = False
    echo: str | None = None  # la réplique que la tournure appelle (« n'importe quoi », « quoiiii »)
    strong: bool = False  # elle est trop belle pour en choisir une autre
    feur: bool = False  # répond « feur » à quelqu'un
    pun: list[str] | None = None  # autre mot piégé en fin de phrase courte (« hein », « oui »…)
    mood: str | None = None
    serious: bool = False
    words: int = 0


def read(text: str) -> Reading:
    lowered = text.lower().replace("’", "'")
    words = _WORD.findall(lowered)
    if _SERIOUS.search(lowered) and not _LAUGH.search(lowered):
        return Reading(serious=True, words=len(words))
    reading = Reading(mood=next((face for pattern, face in _MOODS if pattern.search(lowered)), None), words=len(words))
    if not words:
        return reading
    if _QUOI.fullmatch(words[-1]) or "quoicoubeh" in words[-1] or (_ANTI.search(lowered) and any(_QUOI.fullmatch(word) for word in words)):
        reading.quoi = True
        reading.echo, reading.strong = _echo(text, lowered, words)
    elif len(words) <= 4 and any(_FEUR.fullmatch(word) for word in words):
        reading.feur = True
    elif len(words) <= 6:
        reading.pun = next((answers for pattern, answers in PUNS if pattern.fullmatch(words[-1])), None)
    return reading


def _echo(text: str, lowered: str, words: list[str]) -> tuple[str | None, bool]:
    """(réplique que la tournure appelle, incontournable ou non)."""
    if _ANTI.search(lowered):
        return draw("anti", ["Bien essayé. Feur.", "Interdiction bien reçue. Feur.", "Ton avocat t'a mal conseillé. Feur."]), True
    if "quoicoubeh" in lowered:
        return draw("coubeh", ["2023 a appelé, elle voudrait sa blague. Feur.", "Quoicoubeh. D'accord papi. Feur."]), True
    last = words[-1]
    repeated = next((n for n, word in enumerate(reversed(words)) if not _QUOI.fullmatch(word)), len(words))
    if repeated > 1:
        return " ".join(["Feur", *["feur"] * (min(repeated, 6) - 1)]) + ".", True
    stretched = len(last) - len(last.rstrip(last[-1]))
    if stretched > 2:
        return f"Feu{'u' * min(stretched, 25)}r.", True
    if len(text) > 4 and text.upper() == text:
        return draw("crie", ["<b>FEUR.</b>", "Pas besoin de crier. Feur.", "<b>FEUR. FEUR. FEUR.</b>"]), True
    before = words[-2] if len(words) > 1 else ""
    return _ECHOES.get(before) or (f"{before.capitalize()} feur." if before in _ECHOED else None), False


# --- Trouver la réplique ---

_decks: dict[str, list[str]] = {}
_drawn: dict[str, str] = {}


def draw(name: str, cards: list[str]) -> str:
    """Une pioche : rien ne revient avant que tout soit sorti."""
    deck = _decks.get(name)
    if not deck:
        deck = _decks[name] = random.sample(cards, len(cards))
        if len(deck) > 1 and deck[-1] == _drawn.get(name):
            deck.insert(0, deck.pop())
    _drawn[name] = deck.pop()
    return _drawn[name]


ANSWERS = [
    FEUR, FEUR, FEUR, FEUR, FEUR, FEUR,
    duo("Quoi ?", "Feur."),
    f"coif<b>feur</b> {emoji('coiffe')}",
    f"{emoji('quoi')} → {emoji('bonk')}",
    "feur. Désolé, c'est plus fort que moi.",
    "Feur. Un point pour moi.",
    "Personne ? Bon. Feur.",
    "Je vous ai laissé votre chance. Feur.",
    "On m'a réveillé pour ça. Feur.",
    "Feur. C'est pas moi, c'est la grammaire.",
    "Mon avocat me dit de ne rien répondre. Feur.",
    "J'avais promis d'arrêter. Feur.",
    "Feur. Et le coiffeur te passe le bonjour.",
    "Le prix du « quoi » a encore augmenté. Feur.",
    "C'était dans ton horoscope : feur.",
    "Objection. Feur.",
    "Feur. Je peux te l'imprimer, si tu veux.",
]
_FIRST = ["Ton premier « quoi » ici. Ça se fête. Feur.", "Premier « quoi ». Bienvenue pour de vrai. Feur.", "Il l'a dit. Son tout premier. Feur."]
_AGAIN = ["Encore ? Feur.", "Deux fois. Tu le fais exprès. Feur.", "Rechute. Feur.", "T'as pris un abonnement ? Feur."]
_NIGHT = ["Il est {h} h. Même à cette heure : feur.", "{h} h du matin, et ça dit encore « quoi ». Feur.", "Va dormir. Feur."]
_LONG = ["Tout ce texte pour finir par « quoi ». Feur.", "J'ai lu jusqu'au bout. J'aurais pas dû. Feur."]
# Un membre a été plus rapide que lui
SULK = [
    "Je l'avais sur le bout de la langue.", "J'allais le dire.", "Volé. En plein jour.", "OK. Le prochain est pour moi.",
    "Je note ton nom. Je n'oublie rien.", "J'ai glissé. Ça compte pas.", "Qui a débranché mon clavier ?",
]
# « feur » dit dans le vide, sans « quoi » à qui répondre
ALONE = ["Tu fais mon travail maintenant ?", "J'ai rien dit, moi.", "Feur ? Mais y'avait même pas de « quoi ».", "Dis-le plus fort, il est sourd."]
# Le 1er avril, QUOI a pris les commandes
SWAPPED = ["Quoi ?", "Quoi quoi ?", "Attends. Quoi ?", "Comment ça, quoi ?"]

# Autres mots piégés, en fin de phrase courte
PUNS = [
    (re.compile(r"pourquoi+"), ["Pour feur."]),
    (re.compile(r"oui+"), ["stiti"]),
    (re.compile(r"ouai+s?"), ["stern"]),
    (re.compile(r"non+"), ["bril", "chalant"]),
    (re.compile(r"hei+n+"), ["deux", "apagnan"]),
    (re.compile(r"comment"), ["dant Cousteau"]),
    (re.compile(r"qui+"), ["rikou", "wi"]),
    (re.compile(r"quand"), ["dide", "gourou"]),
    (re.compile(r"moi"), ["sissure", "ssonneuse-batteuse"]),
    (re.compile(r"toi"), ["lette", "ture"]),
    (re.compile(r"[çcs]a"), ["pristi", "lami"]),
    (re.compile(r"mais"), ["zon"]),
    (re.compile(r"a+h+"), ["bricot"]),
    (re.compile(r"si+"), ["trouille", "rène"]),
    (re.compile(r"hier"), ["archie"]),
    (re.compile(r"tout"), ["tankhamon"]),
    (re.compile(r"trop"), ["ttinette", "ical"]),
    (re.compile(r"vite"), ["amine"]),
    (re.compile(r"pas"), ["stèque", "lourde"]),
    (re.compile(r"bah+"), ["nane"]),
    (re.compile(r"l[àa]"), ["vabo", "pin"]),
    (re.compile(r"o+h+"), ["rangina"]),
    (re.compile(r"bro"), ["coli"]),
    (re.compile(r"go"), ["rille"]),
    (re.compile(r"car"), ["amel"]),
    (re.compile(r"ok"), ["api"]),
    (re.compile(r"mec"), ["anicien"]),
]


_house: list[str] = []  # les répliques du groupe, ajoutées avec /replique


def set_house(lines: list[str]) -> None:
    _house[:] = lines
    _decks.pop("maison", None)  # une réplique retirée ne doit plus sortir de la pioche en cours


def answer(reading: Reading, hour: int, first: bool = False, again: int = 0) -> str:
    """La réplique à un « quoi ». `again` : combien de fois la même personne vient déjà de se faire avoir."""
    if reading.strong:
        return reading.echo
    if first:
        return draw("premier", _FIRST)
    if again:
        return draw("encore", _AGAIN)
    if hour < 6 and random.random() < 0.5:
        return draw("nuit", _NIGHT).format(h=hour or "minuit").replace("minuit h", "minuit")
    if reading.words > 25:
        return draw("long", _LONG)
    if _house and random.random() < 1 / 3:
        return draw("maison", _house)
    if reading.echo and random.random() < 0.6:
        return reading.echo
    return draw("quoi", ANSWERS)


# --- Savoir se taire ---


class Pulse:
    """Le pouls du groupe sur une heure : qui parle, et combien le bot s'est déjà permis."""

    def __init__(self) -> None:
        self.heard: deque[tuple[float, int]] = deque()
        self.said: deque[float] = deque()
        self.quiet_until = float("-inf")

    def _forget(self, now: float) -> None:
        while self.heard and now - self.heard[0][0] > 3600:
            self.heard.popleft()
        while self.said and now - self.said[0] > 3600:
            self.said.popleft()

    def hear(self, user_id: int, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self._forget(now)
        self.heard.append((now, user_id))

    def talkers(self, seconds: float, now: float | None = None) -> int:
        """Combien de personnes ont parlé dans les `seconds` dernières secondes."""
        now = time.monotonic() if now is None else now
        return len({user for at, user in self.heard if now - at <= seconds})

    def hush(self, seconds: float, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self.quiet_until = max(self.quiet_until, now + seconds)

    def hushed(self, now: float | None = None) -> bool:
        return (time.monotonic() if now is None else now) < self.quiet_until

    def may_speak(self, now: float | None = None) -> bool:
        """Un message spontané pour douze du groupe, et jamais deux en deux minutes."""
        now = time.monotonic() if now is None else now
        self._forget(now)
        return not self.hushed(now) and len(self.said) <= len(self.heard) // 12 and (not self.said or now - self.said[-1] >= 120)

    def spoke(self, now: float | None = None) -> None:
        self.said.append(time.monotonic() if now is None else now)


pulse = Pulse()

# --- Auras : pendant quelques messages, le bot salue tout ce que dit quelqu'un (condamné, légende du moment…) ---

_auras: dict[int, list] = {}  # user_id -> [réaction, messages restants, fin]


def give_aura(user_id: int, reaction: str, messages: int, seconds: float) -> None:
    _auras[user_id] = [reaction, messages, time.monotonic() + seconds]


def aura(user_id: int) -> str | None:
    """La réaction due au message que cette personne vient d'écrire, s'il lui en reste."""
    due = _auras.get(user_id)
    if due is None:
        return None
    due[1] -= 1
    if due[1] <= 0 or time.monotonic() > due[2]:
        del _auras[user_id]
    return due[0] if time.monotonic() <= due[2] else None


# --- Jours spéciaux ---

_DAYS = {"12-24": "noel", "12-25": "noel", "12-31": "reveillon", "01-01": "nouvel_an", "02-14": "valentin", "04-01": "avril", "10-31": "halloween"}


def special_day(day: date) -> str | None:
    return "vendredi13" if day.day == 13 and day.weekday() == 4 else _DAYS.get(f"{day:%m-%d}")
