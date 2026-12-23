"""Ce qui arrive sans qu'on le demande : un personnage passe, QUOI débarque, un intrus se cache, un souvenir revient, un cadeau tombe.

Jamais dans un groupe endormi (trois personnes en dix minutes), jamais deux à la suite (deux heures d'écart), et le nombre par
jour se règle dans /reglages. Rien ne dérange : ces messages arrivent sans notification et s'effacent s'ils n'ont servi à personne.
"""

import asyncio
import logging
import random
from dataclasses import dataclass, field
from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .. import moteur
from ..config import Config
from ..db import Database
from ..moteur import pulse
from ..targets import Target
from ..univers import CREATIONS, duo, emoji, mega
from ..utils import background, drop, on_cooldown, react, shorten, whisper_to
from . import chasse, memoire
from .recompenses import RARES, allowed, award, describe, offer, pick, progress
from .reglages import is_on, value

log = logging.getLogger(__name__)

router = Router(name="evenements")

CROWD = 3  # personnes en dix minutes : en dessous, le groupe dort
GAP = 7200  # secondes entre deux apparitions
CHANCE = {"rares": 1 / 40, "normales": 1 / 15, "souvent": 1 / 6}  # à chaque message, quand tout le reste est réuni
PER_DAY = {"rares": 1, "normales": 3, "souvent": 6}
WILD_STAYS = 900
LOOK = 7  # secondes pour retenir les six personnages
THINK = 120
CHAIN_POINTS = 5


def _one(text: str, data: str, **style) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=data, **style)]])


async def maybe(message: Message, text: str, bot: Bot, db: Database, cfg: Config) -> None:
    """Après un message ordinaire auquel le bot n'a pas répondu."""
    if pulse.hushed() or await _chain(message, text, bot, db, cfg):
        return
    if await is_on(db, "evenements"):
        await _present(bot, db, cfg)
    often = await value(db, "apparitions")
    if often not in CHANCE or random.random() > CHANCE[often] or pulse.talkers(600) < CROWD or not pulse.may_speak():
        return
    if on_cooldown("apparition", GAP) or await db.count_use("événement:apparition") > PER_DAY[often]:
        return
    kinds = {wild: 6, chasse.arrival: 3, intruder: 2} | ({memoire.recall: 3} if await memoire.old(db) else {})
    kind = random.choices(list(kinds), list(kinds.values()))[0]
    background(kind(bot, db, cfg))


# --- Un personnage sauvage : le premier qui touche le bouton l'attrape, s'il ne lui file pas entre les doigts ---

_wild: dict[int, set[int]] = {}  # message -> ceux à qui il a déjà échappé
_caught: set[int] = set()


async def wild(bot: Bot, db: Database, cfg: Config) -> None:
    name = await pick(None, db)
    pulse.spoke()
    sent = await bot.send_sticker(
        cfg.chat_id, CREATIONS[name]["sticker"], reply_markup=_one("Attraper", f"prise:{name}", style="success"), disable_notification=True
    )
    _wild[sent.message_id] = set()
    await asyncio.sleep(WILD_STAYS)
    if _wild.pop(sent.message_id, None) is not None:
        await drop(sent)


@router.callback_query(F.data.startswith("prise:"))
async def on_catch(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    name, message, user = callback.data.removeprefix("prise:"), callback.message, callback.from_user
    if message.message_id in _caught:
        await callback.answer("Trop tard, quelqu'un l'a eu.")
        return
    missed = _wild.get(message.message_id)
    if missed is None or name not in CREATIONS:  # le bot a redémarré entre-temps
        await callback.answer("Il est déjà parti.")
        if isinstance(message, Message):
            await drop(message)
        return
    if user.id in missed:
        await callback.answer("Il se méfie de toi, maintenant.")
        return
    if random.random() < (0.5 if name == "mega" else 0.4 if name in RARES else 0.25):
        missed.add(user.id)
        await callback.answer("Raté ! Il t'a filé entre les doigts. Les autres ont encore une chance.", show_alert=True)
        return
    _caught.add(message.message_id)  # avant toute attente : un seul gagnant
    del _wild[message.message_id]
    new = await award(user.id, name, db)
    await callback.answer(f"Attrapé : {CREATIONS[name]['titre']}{'' if new else ' (en double)'}. Il est dans /collection.")
    await bot.edit_message_reply_markup(
        chat_id=message.chat.id, message_id=message.message_id, reply_markup=_one(f"Attrapé par {shorten(user.first_name, 24)}", "col:voir")
    )
    target = Target.from_user(user)
    if name == "mega":
        await bot.send_message(cfg.chat_id, f"{target.mention} attrape le <b>Mega FEUR</b>. Une chance sur soixante.\n\n{mega()}")
    await progress(target, bot, db, cfg)


# --- L'intrus : six personnages pendant quelques secondes, puis « qui n'était pas là ? » ---


@dataclass
class Riddle:
    choices: list[str]
    odd: str
    tried: set[int] = field(default_factory=set)


_riddles: dict[int, Riddle] = {}


async def intruder(bot: Bot, db: Database, cfg: Config) -> None:
    names = await allowed(db)
    if len(names) < 7:
        return
    *shown, odd = random.sample(names, 7)
    pulse.spoke()
    sent = await bot.send_message(
        cfg.chat_id, "<b>Retiens-les, vite.</b>\n\n" + "\n".join("  ".join(emoji(name) for name in shown[i : i + 3]) for i in (0, 3)),
        disable_notification=True,
    )
    await asyncio.sleep(LOOK)
    choices = random.sample([*random.sample(shown, 3), odd], 4)
    riddle = _riddles[sent.message_id] = Riddle(choices, odd)
    buttons = [
        InlineKeyboardButton(text=CREATIONS[name]["titre"], icon_custom_emoji_id=CREATIONS[name]["emoji"], callback_data=f"intrus:{i}")
        for i, name in enumerate(choices)
    ]
    try:
        await sent.edit_text(
            "<b>Qui n'était pas là ?</b>\nUn seul essai chacun. Le premier qui trouve le garde.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[buttons[:2], buttons[2:]]),
        )
        await asyncio.sleep(THINK)
    finally:
        unsolved = _riddles.pop(sent.message_id, None) is riddle
    if unsolved:
        await sent.edit_text(f"C'était {describe(odd, True)}. Il est reparti tout seul.")


@router.callback_query(F.data.startswith("intrus:"))
async def on_guess(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    riddle, user = _riddles.get(callback.message.message_id), callback.from_user
    if riddle is None:
        await callback.answer("Trop tard.")
        return
    if user.id in riddle.tried:
        await callback.answer("Un seul essai. Tu l'as déjà grillé.")
        return
    riddle.tried.add(user.id)
    if riddle.choices[int(callback.data.split(":")[1])] != riddle.odd:
        await callback.answer("Si, il était là. Raté.", show_alert=True)
        return
    del _riddles[callback.message.message_id]
    new = await award(user.id, riddle.odd, db)
    await callback.answer("Bien vu !")
    target = Target.from_user(user)
    await callback.message.edit_text(f"{target.mention} a l'œil : c'était {describe(riddle.odd, new)}", reply_markup=_one("Ma collection", "col:voir"))
    await progress(target, bot, db, cfg)


# --- La chaîne : F, E, U, R, une lettre par message, à trois au moins ---

_letters: list[int] = []  # qui a écrit chaque lettre


async def _chain(message: Message, text: str, bot: Bot, db: Database, cfg: Config) -> bool:
    letter, user = text.strip().lower(), message.from_user.id
    if letter == "f":
        _letters[:] = [user]
        return False
    if not _letters or letter != "feur"[len(_letters)] or _letters[-1] == user:
        _letters.clear()
        return False
    _letters.append(user)
    if len(_letters) < 4:
        await react(message, "👀")
        return True
    team = set(_letters)
    _letters.clear()
    if len(team) < CROWD or on_cooldown("chaine", 3600):
        await react(message, "🔥")
        return True
    await db.count_use("événement:chaîne")
    for member in team:
        await db.add_points(member, CHAIN_POINTS)
    pulse.spoke()
    await message.reply(f"Vous l'avez écrit à {len(team)}. <b>+{CHAIN_POINTS} points</b> chacun.\n\n{mega()}")
    return True


# --- Les jours spéciaux : un message, un cadeau par personne ---

PRESENTS = {
    "noel": ("C'est quoi, sous le sapin ?", "Un cadeau chacun. Même toi."),
    "reveillon": ("On fait quoi ce soir ?", "Feur. Et un dernier cadeau avant minuit."),
    "nouvel_an": ("Nouvelle année, nouveau quoi ?", "Toujours feur. Tiens, un cadeau."),
    "valentin": ("Tu m'offres quoi ?", "Feur. Et un personnage. Me remercie pas."),
    "halloween": ("Des bonbons ou quoi ?", "Ou feur. Sers-toi."),
    "vendredi13": ("Il va se passer quoi ?", "Feur. Et une boîte sur deux est vide."),
}
PRESENT_HOUR = 9


async def _present(bot: Bot, db: Database, cfg: Config) -> None:
    now = datetime.now(cfg.tz)
    lines = PRESENTS.get(moteur.special_day(now.date()))
    if not lines or now.hour < PRESENT_HOUR or on_cooldown(f"cadeau:{db.today()}", 86400) or await db.count_use("événement:cadeau") > 1:
        return
    pulse.spoke()
    await bot.send_message(cfg.chat_id, duo(*lines), reply_markup=_one("Ouvrir mon cadeau", "cadeau", style="danger"))


@router.callback_query(F.data == "cadeau")
async def on_present(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    user, day = callback.from_user, moteur.special_day(datetime.now(cfg.tz).date())
    if day not in PRESENTS:
        await callback.answer("La fête est finie. À la prochaine.", show_alert=True)
        return
    if await db.bump(user.id, "cadeau") > 1:
        await callback.answer("Un par personne. Tu l'as déjà ouvert.", show_alert=True)
        return
    opened = await db.count_use("cadeau ouvert")
    if day == "vendredi13" and random.random() < 0.5:
        await callback.answer("Vide. C'est vendredi 13, je t'avais prévenu.", show_alert=True)
    else:
        name, new = await offer(user.id, db, rare=db.today().endswith("12-25"))
        rarity = "Un rare : " if name in RARES or name == "mega" else ""
        await callback.answer(f"{rarity}{CREATIONS[name]['titre']}{'' if new else ', en double'}.\nIl t'attend dans /collection.", show_alert=True)
    if not on_cooldown(f"cadeaux:{callback.message.message_id}", 10):  # le compteur monte, mais pas à chaque clic
        try:
            await bot.edit_message_reply_markup(
                chat_id=callback.message.chat.id, message_id=callback.message.message_id,
                reply_markup=_one(f"Ouvrir mon cadeau · {opened} déjà ouvert{'s' if opened > 1 else ''}", "cadeau", style="danger"),
            )
        except TelegramAPIError as exc:
            log.info("Compteur de cadeaux non mis à jour : %s", exc)
    await progress(Target.from_user(user), bot, db, cfg)


# --- La légende du jour : sans raison, et plutôt quelqu'un de discret ---


async def legend(message: Message, bot: Bot, db: Database) -> None:
    """Au premier message du jour d'une personne : très rarement, le bot décide qu'il est fan d'elle."""
    user = message.from_user.id
    if not await is_on(db, "evenements") or random.random() > (0.06 if await db.bumped(user, "points", 7) < 30 else 0.02):
        return
    if await db.count_use("événement:légende") == 1:
        moteur.give_aura(user, "🔥", 5, 3 * 3600)
        await whisper_to(bot, message.chat.id, user, f"{emoji('star')} Aujourd'hui, tu es ma légende. Cherche pas, c'est comme ça.")

