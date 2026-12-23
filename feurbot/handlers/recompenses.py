"""Les récompenses : points, personnages, succès. Un seul endroit décide ce qu'on gagne et à qui on le dit."""

import logging
import random

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ..config import Config
from ..db import Database
from ..moteur import pulse
from ..progression import BADGES, earned
from ..targets import Target
from ..univers import CREATIONS, FAMILIES, emoji, mega
from ..utils import whisper_to

log = logging.getLogger(__name__)

PERSOS = [name for name, item in CREATIONS.items() if item["emoji"]]  # les 40 ; le Mega FEUR se gagne en plus
RARES = [name for name in FAMILIES["rares"]["noms"] if name in PERSOS]
BADGE_POINTS = 10
ALBUM = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Ma collection", callback_data="col:voir")]])


async def allowed(db: Database) -> list[str]:
    """Les personnages que les admins laissent sortir."""
    hidden = await db.get_setting("persos_caches", [])
    return [name for name in PERSOS if name not in hidden] or PERSOS


async def pick(user_id: int | None, db: Database, rare: bool = False) -> str:
    """Tire un personnage : un rare une fois sur huit, le Mega FEUR une fois sur soixante, et plutôt un qui manque encore."""
    names = await allowed(db)
    if random.random() < 1 / 60:
        return "mega"
    pool = [name for name in names if (name in RARES) == (rare or random.random() < 1 / 8)] or names
    if user_id and random.random() < 0.65:
        owned = await db.owned(user_id)
        pool = [name for name in pool if name not in owned] or pool
    return random.choice(pool)


def face(name: str) -> str:
    """Le personnage en un emoji. Le Mega FEUR, lui, prend l'écran."""
    return emoji("feu") if name == "mega" else emoji(name)


async def award(user_id: int, name: str, db: Database) -> bool:
    """Donne ce personnage et ses points. True si cette personne ne l'avait pas."""
    new = await db.catch(user_id, name)
    await db.add_points(user_id, 3 if new else 1)
    return new


async def offer(user_id: int, db: Database, rare: bool = False) -> tuple[str, bool]:
    """Offre un personnage tiré au sort. Retourne (son nom, nouveau pour cette personne ou non)."""
    name = await pick(user_id, db, rare)
    return name, await award(user_id, name, db)


def describe(name: str, new: bool) -> str:
    """« 🤡 Le clown, c'est moi · nouveau », pour toutes les annonces de personnage."""
    rarity = " · légendaire" if name == "mega" else " · rare" if name in RARES else ""
    return f"{face(name)} <b>{CREATIONS[name]['titre']}</b>{rarity}{'' if new else ' · en double'}"


async def gift(user_id: int, why: str, bot: Bot, db: Database, cfg: Config, rare: bool = False) -> None:
    """Un personnage gagné, annoncé à la seule personne concernée."""
    name, new = await offer(user_id, db, rare)
    big = f"\n\n{mega()}" if name == "mega" else ""
    await whisper_to(bot, cfg.chat_id, user_id, f"{why}\nPour toi : {describe(name, new)}{big}", ALBUM)


async def progress(target: Target, bot: Bot, db: Database, cfg: Config) -> None:
    """Nouveaux succès ? À appeler après tout ce qui se compte. Un rare s'annonce à tous, le reste à la personne seule."""
    known = await db.badges(target.id)
    fresh = [name for name in earned(await db.record(target.id)) if name not in known and await db.add_badge(target.id, name)]
    if not fresh:
        return
    await db.add_points(target.id, BADGE_POINTS * len(fresh))
    log.info("Succès de %s : %s", target.id, ", ".join(fresh))
    lines = [f"{emoji(BADGES[name].face)} <b>{BADGES[name].title}</b> — {BADGES[name].how.lower()}" for name in fresh]
    if len(fresh) == 1 and BADGES[fresh[0]].rare:
        pulse.spoke()
        try:
            await bot.send_message(cfg.chat_id, f"{target.mention} débloque un succès rare\n{lines[0]}")
        except TelegramAPIError as exc:
            log.warning("Succès non annoncé : %s", exc)
        return
    title = "Succès débloqué" if len(fresh) == 1 else f"{len(fresh)} succès débloqués"
    badges = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Mes succès", callback_data="col:succes")]])
    await whisper_to(bot, cfg.chat_id, target.id, f"<b>{title}</b> · +{BADGE_POINTS * len(fresh)} points\n" + "\n".join(lines), badges)
