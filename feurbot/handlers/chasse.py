"""La chasse au feur : quelqu'un dit « quoi », les membres ont quelques secondes pour répondre avant le bot.

Un membre le devance : c'est lui qui marque, et le bot se contente de réagir. Personne : le bot marque, le plus souvent d'une
ligne, parfois d'un sticker, rarement d'un rare, presque jamais du Mega FEUR. Dire « quoi » en boucle ne donne plus rien.
"""

import asyncio
import random
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, User

from .. import moteur
from ..config import Config
from ..db import Database
from ..moteur import pulse
from ..targets import Target
from ..univers import CREATIONS, crowd, emoji, mega
from ..utils import on_cooldown, react, whisper_to
from .recompenses import RARES, allowed, gift, progress
from .reglages import is_on, value

ANSWERS = ("feur", "coiffe", "cheh", "bonk", "rire", "star", "danse")  # les personnages qui savent répondre à un « quoi »
PUN_CHANCE = {"jamais": 0, "rares": 0.12, "normales": 0.25, "souvent": 0.5}
PAID_PER_DAY = 10  # feur payés en points par jour et par personne
RELAPSE = 600  # secondes : au-delà, un nouveau « quoi » repart de zéro


ARRIVAL = 120  # secondes pour répondre à QUOI quand il débarque


@dataclass
class Hunt:
    message: Message
    winner: User | None = None
    prize: bool = False  # QUOI en personne : un personnage à gagner


_hunts: dict[int, Hunt] = {}  # conversation -> chasse en cours
_answered: dict[int, float] = {}  # conversation -> instant de la dernière réponse du bot
_falls: dict[int, deque] = {}  # personne -> ses derniers « quoi »
_victims: deque[tuple[float, int]] = deque(maxlen=20)


def _close(chat: int, hunt: Hunt) -> None:
    if _hunts.get(chat) is hunt:  # QUOI a pu débarquer entre-temps : on ne ferme que la sienne
        del _hunts[chat]


async def on_text(message: Message, reading: moteur.Reading, bot: Bot, db: Database, cfg: Config) -> bool:
    """Tout message ordinaire du groupe. True si le bot y a répondu (ou compte le faire)."""
    if reading.serious:
        pulse.hush(1800)
        return False
    if reading.quoi:
        await _quoi(message, reading, bot, db, cfg)
        return True
    if not await is_on(db, "feur") or pulse.hushed():
        return False
    if reading.feur:
        return await _claim(message, bot, db, cfg)
    if reading.pun and random.random() < PUN_CHANCE[await value(db, "repliques")] and pulse.may_speak():
        pulse.spoke()
        await message.reply(moteur.draw(f"mot:{reading.pun[0]}", reading.pun))
        return True
    if reading.mood and await is_on(db, "reactions") and random.random() < 0.25 and not on_cooldown(f"humeur:{reading.mood}", 900):
        await react(message, reading.mood)
    return False


async def _quoi(message: Message, reading: moteur.Reading, bot: Bot, db: Database, cfg: Config) -> None:
    user, chat = message.from_user, message.chat.id
    total = await db.add_feur(user.id)
    await db.bump(user.id, "victime")  # par jour, pour le palmarès de la semaine
    if not await is_on(db, "feur") or pulse.hushed():
        return
    now = time.monotonic()
    falls = _falls.setdefault(user.id, deque())
    while falls and now - falls[0] > RELAPSE:
        falls.popleft()
    again = len(falls)
    falls.append(now)
    if again >= 3:  # il le fait exprès : un bâillement, puis plus rien
        if again == 3:
            await react(message, "🥱")
        return
    if chat in _hunts:
        await react(message, "🤡")
        return

    head_start = await value(db, "chasse")
    hunt = _hunts[chat] = Hunt(message)
    try:
        await react(message, "👀" if head_start else "🤡")
        await asyncio.sleep(head_start * random.uniform(0.7, 1.2))
    finally:
        _close(chat, hunt)
    if hunt.winner is None:
        _answered[chat] = time.monotonic()
        await _answer(message, reading, total == 1, again, bot, db, cfg)
        await db.bump(bot.id, "feur")
    await progress(Target.from_user(user), bot, db, cfg)
    await _epidemic(user.id, bot, db, cfg)


async def arrival(bot: Bot, db: Database, cfg: Config) -> None:
    """QUOI débarque sans rien dire d'autre. Le premier qui lui répond « feur » gagne un personnage ; personne : FEUR s'en charge."""
    chat = cfg.chat_id
    if chat in _hunts:
        return
    pulse.spoke()
    hunt = _hunts[chat] = Hunt(await bot.send_sticker(chat, CREATIONS["quoi"]["sticker"], disable_notification=True), prize=True)
    try:
        for _ in range(ARRIVAL):
            await asyncio.sleep(1)
            if hunt.winner:
                return
    finally:
        _close(chat, hunt)
    await db.bump(bot.id, "feur")
    await hunt.message.reply_sticker(CREATIONS["feur"]["sticker"], disable_notification=True)


async def _claim(message: Message, bot: Bot, db: Database, cfg: Config) -> bool:
    """« feur » : trop fort si une chasse est ouverte, trop tard si le bot vient de répondre."""
    user, chat = message.from_user, message.chat.id
    hunt = _hunts.get(chat)
    if hunt and hunt.winner is None and user.id != hunt.message.from_user.id:
        hunt.winner = user  # avant toute attente : un seul gagnant
        await react(message, "🏆")
        await react(hunt.message, "🤡")
        today = await db.bump(user.id, "feur")
        if today <= PAID_PER_DAY:
            await db.add_points(user.id, 5)
        if hunt.prize:
            await gift(user.id, "Premier à répondre à QUOI.", bot, db, cfg)
        elif await db.bumped(user.id, "feur", 3650) == 1:
            await whisper_to(bot, chat, user.id, f"{emoji('feur')} Tu as été plus rapide que moi. Un point pour toi.\nLe score se joue dans /top.")
        elif today <= PAID_PER_DAY and random.random() < 0.2:
            await gift(user.id, "Plus rapide que moi.", bot, db, cfg)
        elif random.random() < 0.2:
            await message.reply(moteur.draw("boude", moteur.SULK))
        await progress(Target.from_user(user), bot, db, cfg)
        return True
    if hunt or time.monotonic() - _answered.get(chat, float("-inf")) < 30:
        await react(message, "🥱" if hunt is None else "🤡")
        return True
    if random.random() < 0.3 and pulse.may_speak():
        pulse.spoke()
        await message.reply(moteur.draw("seul", moteur.ALONE))
        return True
    return False


async def _answer(message: Message, reading: moteur.Reading, first: bool, again: int, bot: Bot, db: Database, cfg: Config) -> None:
    now = datetime.now(cfg.tz)
    if moteur.special_day(now.date()) == "avril":
        await message.reply(f"{emoji('quoi')} {moteur.draw('avril', moteur.SWAPPED)}")
        return
    luck = random.random() if await is_on(db, "animations") and not reading.strong else 1
    if luck < 0.01:
        await message.reply(mega(), reply_markup=_luck("Légendaire · 1 chance sur 100", "mega"))
    elif luck < 0.05:
        name = random.choice([name for name in RARES if name in await allowed(db)] or RARES)
        await message.reply_sticker(CREATIONS[name]["sticker"], reply_markup=_luck("Rare · 1 chance sur 25", "rares"))
    elif luck < 0.4:
        await message.reply_sticker(CREATIONS[random.choice(ANSWERS)]["sticker"])
    elif luck < 0.5:
        await message.reply(await _score(bot, db))
    else:
        await message.reply(moteur.answer(reading, now.hour, first, again))


async def _score(bot: Bot, db: Database) -> str:
    """Le score de la semaine : de quoi piquer le groupe au vif."""
    rows = {row["user_id"]: row["value"] for row in await db.leaders("feur", 7, 1000)}
    mine = rows.pop(bot.id, 0) + 1
    yours = sum(rows.values())
    if mine > yours:
        return f"Feur. <b>{mine} à {yours}</b> pour moi cette semaine."
    return f"Feur. Vous menez <b>{yours} à {mine}</b>. Profitez."


def _luck(text: str, query: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text=text, icon_custom_emoji_id=CREATIONS["legende"]["emoji"], switch_inline_query_current_chat=f".{query}"
    )]])


async def _epidemic(user_id: int, bot: Bot, db: Database, cfg: Config) -> None:
    """Trois victimes différentes en dix minutes : ça se propage. Une fois par jour au plus."""
    now = time.monotonic()
    _victims.append((now, user_id))
    if len({victim for at, victim in _victims if now - at < RELAPSE}) < 3 or not await is_on(db, "evenements"):
        return
    _victims.clear()
    if await db.count_use("événement:épidémie") == 1:
        pulse.spoke()
        await bot.send_message(cfg.chat_id, f"<b>Épidémie de « quoi »</b>\nTrois victimes en dix minutes. Restez chez vous.\n\n{crowd()}")
