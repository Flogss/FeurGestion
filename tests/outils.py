"""Ce que tous les tests partagent : le vrai bot face au faux Telegram, une IA de test, et de quoi forcer le hasard."""

import asyncio
import json
import logging
import os
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT.parent), str(ROOT)]
os.environ.update(BOT_TOKEN="2222222222:TEST", CHAT_ID="1234567890", ADMIN_IDS="1111111111")
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.pop("GROQ_API_KEY", None)

from feurbot import ai, moteur, utils  # noqa: E402
from feurbot.handlers import (  # noqa: E402
    antiflood, chasse, erreurs, evenements, games, ia, imposteur, moderation, proces, profil, raid, videur, welcome,
)

BOSS = {"id": 1111111111, "is_bot": False, "first_name": "Flo", "username": "flo"}
HOUR, DAY = 3600, 86400


def reset(w):
    """Mémoire vive remise à neuf entre deux tests (la base, elle, garde tout : chaque test a ses propres gens)."""
    for state in (utils._cooldowns, antiflood._recent, antiflood._strikes, moderation.silenced, moderation._undone,
                  moderation._cards, moderation.suspects, moderation.witnesses, videur._pasted, raid._arrivals,
                  ia._threads, ia._burns, ai._left, games._barrel, games._duels, profil._tagged, profil._sent, profil._avatars, w.session.shown,
                  chasse._hunts, chasse._answered, chasse._falls, chasse._victims, moteur._decks, moteur._drawn, moteur._auras,
                  evenements._wild, evenements._caught, evenements._riddles, evenements._letters, welcome._greeted, proces._case, imposteur._games,
                  moteur.pulse.heard, moteur.pulse.said, erreurs.recent):
        state.clear()
    moteur.pulse.quiet_until = float("-inf")
    evenements.PRESENT_HOUR = 24  # lancés un jour de fête, les tests n'attendent pas de cadeau
    moteur.set_house([])
    utils._admin_cache.update(ids=frozenset(), at=float("-inf"))
    utils._own_reactions["allowed"] = True
    w.session.fail, w.session.own_reactions, w.may_break, w.session.lag = None, False, False, lambda: 0
    w.session.calls.clear()


class Brain:
    """L'IA de test : répond toujours pareil (ou plante si on lui donne une exception) et retient ce qu'on lui demande."""

    def __init__(self, answer):
        self.answer, self.asked = answer, []

    async def __call__(self, messages, max_tokens, models=ai.WRITE_MODELS, **options):
        self.asked.append(messages)
        if isinstance(self.answer, Exception):
            raise self.answer
        return ai._safe(self.answer)


@contextmanager
def brain(answer):
    real, ai.complete = ai.complete, Brain(answer)
    os.environ["GROQ_API_KEY"] = "test"
    try:
        yield ai.complete
    finally:
        ai.complete = real
        del os.environ["GROQ_API_KEY"]


def verdict(category, sure=95):
    return json.dumps({"categorie": category, "sur": sure})


def near(value, seconds):
    return value is not None and abs((value if isinstance(value, (int, float)) else value.timestamp()) - (time.time() + seconds)) < 5


class Complaints(logging.Handler):
    """Une panne avalée par un `except` se voit quand même : tout ce que le bot écrit en ERROR fait échouer le test."""

    def __init__(self):
        super().__init__(logging.ERROR)
        self.heard = []

    def emit(self, record):
        self.heard.append(record.getMessage() + (f" ({type(record.exc_info[1]).__name__} : {record.exc_info[1]})" if record.exc_info else ""))


complaints = Complaints()
logging.getLogger("feurbot").addHandler(complaints)


@contextmanager
def luck(value):
    """Force tous les tirages au sort du bot (`random.random()`)."""
    import random

    real, random.random = random.random, lambda: value
    try:
        yield
    finally:
        random.random = real


@contextmanager
def hurry():
    """Les attentes passent en un clin d'œil."""
    real, asyncio.sleep = asyncio.sleep, lambda seconds, result=None: real(min(seconds, 0.001), result)
    try:
        yield
    finally:
        asyncio.sleep = real


@contextmanager
def shorter(module, **values):
    """Le temps d'un test, des attentes plus courtes (ou d'autres réglages du module)."""
    real = {name: getattr(module, name) for name in values}
    vars(module).update(values)
    try:
        yield
    finally:
        vars(module).update(real)


@contextmanager
def raises(kind):
    """Ce qui suit doit échouer, et de cette façon-là."""
    try:
        yield
    except kind:
        return
    raise AssertionError(f"{kind.__name__} attendue")


def bubbles(w):
    """Les petites bulles qui répondent à un bouton."""
    return [call.text or "" for call in w.of("AnswerCallbackQuery")]


def free(w, *people):
    """Leur mute de jeu est terminé."""
    for someone in people:
        w.session.status[someone["id"]] = "member"
        moderation.silenced.pop(someone["id"], None)
