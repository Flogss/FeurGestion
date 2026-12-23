"""Jeux qui piquent un peu : la roulette, avec un seul barillet pour tout le groupe, et le duel au réflexe."""

import asyncio
import logging
import random
import time

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsMember
from ..jokes import ROULETTE_DEAD, ROULETTE_SAFE
from ..targets import Target, reply_error, resolve_target, target_from_id
from ..utils import PREFIXES, edit, group_admin_ids, in_chat, too_fast, whisper
from .moderation import apply_sanction
from .reglages import is_on

log = logging.getLogger(__name__)

router = Router(name="games")

GAME_MUTE = 60  # secondes
ACCEPT_WITHIN = 300
SUSPENSE = (2, 6)  # secondes avant le signal
SHOOT_WITHIN = 15

_barrel: list[bool] = []  # coups restants, dont un seul est une balle
_duels: dict[int, float] = {}  # message du duel en cours -> instant du signal (0 tant qu'il n'est pas donné)


async def _closed(message: Message, db: Database) -> bool:
    if message.chat.type == ChatType.PRIVATE:
        await whisper(message, "⚔️ Seulement dans le groupe.")
    elif not await is_on(db, "jeux"):
        await whisper(message, "⚔️ Jeux coupés.")
    else:
        return False
    return True


async def _game_mute(user_id: int, reason: str, bot: Bot, db: Database, cfg: Config) -> bool:
    """Mute de jeu d'une minute. False si la personne est admin Telegram (intouchable)."""
    if user_id in await group_admin_ids(bot, cfg):
        return False
    until = int(time.time()) + GAME_MUTE
    try:
        member = await bot.get_chat_member(cfg.chat_id, user_id)
        if not in_chat(member) or (member.status == ChatMemberStatus.RESTRICTED and not member.can_send_messages):
            return True  # déjà muet ou banni : perdre un duel ne remplace pas sa vraie sanction par une minute
        await apply_sanction("mute", user_id, until, bot, cfg)
    except TelegramAPIError as exc:
        log.warning("Mute de jeu impossible pour %s : %s", user_id, exc)
        return False
    await db.add_action("jail", user_id, None, reason, GAME_MUTE, until)
    return True


# --- Roulette : le danger monte à chaque coup ---


@router.message(Command("roulette", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_roulette(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    if await _closed(message, db) or await too_fast(message, f"roulette:{message.from_user.id}", 10):
        return
    if not _barrel:
        _barrel.extend(random.sample([True] + [False] * 5, 6))
    if not _barrel.pop():
        risk = f"1 chance sur {len(_barrel)}" if len(_barrel) > 1 else "le prochain y passe"
        await message.reply(f"🔫 {random.choice(ROULETTE_SAFE)}\n<i>Coup suivant : {risk}</i>")
        return
    _barrel.clear()
    who = Target.from_user(message.from_user).mention
    if await _game_mute(message.from_user.id, "roulette", bot, db, cfg):
        await message.reply(f"💥 {random.choice(ROULETTE_DEAD).format(mention=who)}")
    else:
        await message.reply(f"💥 PAN ! {who} est admin : gilet pare-balles.")


# --- Duel : au signal, le premier qui tire gagne ---


@router.message(Command("duel", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_duel(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    if await _closed(message, db):
        return
    target, _, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error or target is None:
        await reply_error(message, error, "Réponds à quelqu'un, ou <code>/duel @pseudo</code>")
        return
    if target.id in (message.from_user.id, bot.id):
        await whisper(message, "⚔️ Contre moi ? Non." if target.id == bot.id else "⚔️ Contre toi-même ?")
        return
    if await too_fast(message, f"duel:{message.from_user.id}", 30):
        return
    data = f"{message.from_user.id}:{target.id}:{int(time.time())}"
    await message.reply(
        f"⚔️ {Target.from_user(message.from_user).mention} défie {target.mention}\n"
        "Au signal, le premier qui tire gagne. L'autre se tait 1 min.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="⚔️ J'accepte", style="success", callback_data=f"duel:ok:{data}"),
            InlineKeyboardButton(text="👢 Je fuis", style="danger", callback_data=f"duel:no:{data}"),
        ]]),
    )


@router.callback_query(F.data.startswith("duel:"))
async def on_duel(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not isinstance(callback.message, Message) or callback.message.ephemeral_message_id:
        await callback.answer("⏳ Duel expiré.", show_alert=True)  # un duel se joue devant tout le monde
        return
    _, choice, challenger, opponent, created = callback.data.split(":")
    challenger, opponent = int(challenger), int(opponent)
    players = (challenger, opponent) if choice == "shoot" else (opponent,)
    if callback.from_user.id not in players:
        await callback.answer("👀 Pas ton duel.", show_alert=True)
        return
    if choice == "shoot":
        await _shoot(callback, challenger, opponent, bot, db, cfg)
        return

    key = callback.message.message_id
    if key in _duels:
        await callback.answer()  # double clic : le duel est déjà lancé
        return
    a = (await target_from_id(challenger, bot, db, cfg)).mention
    b = Target.from_user(callback.from_user).mention
    await callback.answer()
    if time.time() - int(created) > ACCEPT_WITHIN:
        await edit(callback, "⏳ Duel expiré.")
    elif choice == "no":
        await edit(callback, f"👢 {b} <b>fuit</b> devant {a}. 🤡")
    elif key not in _duels:
        await _fight(callback, f"⚔️ {a} contre {b}", f"duel:shoot:{challenger}:{opponent}:{created}")


async def _fight(callback: CallbackQuery, title: str, shoot: str) -> None:
    key = callback.message.message_id
    _duels[key] = 0.0
    try:
        await edit(callback, f"{title}\n<i>Main sur l'arme…</i>")
        await asyncio.sleep(random.uniform(*SUSPENSE))
        trigger = InlineKeyboardButton(text="🔫 Tirer", style="danger", callback_data=shoot)
        await edit(callback, f"{title}\n<b>🔥 FEU !</b>", InlineKeyboardMarkup(inline_keyboard=[[trigger]]))
        if key in _duels:  # sinon quelqu'un a déjà tiré, le temps que Telegram nous confirme l'envoi du signal
            _duels[key] = time.monotonic()
            await asyncio.sleep(SHOOT_WITHIN)
    finally:
        unfinished = _duels.pop(key, None)
    if unfinished is not None:
        await edit(callback, f"{title}\n🤡 Personne n'a tiré. Deux lâches.")


async def _shoot(callback: CallbackQuery, challenger: int, opponent: int, bot: Bot, db: Database, cfg: Config) -> None:
    signal = _duels.pop(callback.message.message_id, None)  # le premier arrivé le retire : l'autre a perdu
    if signal is None:
        await callback.answer("💥 Trop tard.")
        return
    await callback.answer("🎯 Touché !")
    winner = Target.from_user(callback.from_user)
    loser = await target_from_id(opponent if winner.id == challenger else challenger, bot, db, cfg)
    delay = f" en {time.monotonic() - signal:.2f} s".replace(".", ",") if signal else ""
    muted = await _game_mute(loser.id, "duel", bot, db, cfg)
    outcome = f"💥 {loser.mention} se tait 1 min" if muted else f"🛡 {loser.mention} est admin : aucun effet"
    await edit(callback, f"🏆 {winner.mention} a tiré{delay}\n{outcome}")
