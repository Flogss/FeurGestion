"""Tous les messages qui ne sont pas des commandes : titres, IA qu'on appelle, #notes, @admin et « quoi → feur »."""

import logging
import re

from aiogram import Bot, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import Message, ReactionTypeEmoji

from ..config import Config
from ..db import Database
from ..filters import InManagedChat
from ..jokes import FEUR_TITLES, analyze
from ..targets import Target
from ..utils import on_cooldown
from .emojis import answer_quoi
from .ia import answer_call, continue_thread, is_ai_reply, is_called
from .notes import send_note
from .profil import update_title
from .reglages import is_on
from .tools import report

log = logging.getLogger(__name__)

router = Router(name="passive")

NOTE_TAG = re.compile(r"^#([\w-]{1,32})\b")
ADMIN_CALL = re.compile(r"(?<!\w)@admins?\b", re.I)


async def _react(message: Message, emoji: str) -> None:
    try:
        await message.react([ReactionTypeEmoji(emoji=emoji)])
    except TelegramAPIError as exc:
        log.debug("Réaction impossible : %s", exc)


@router.message(InManagedChat())
async def on_message(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    if not message.from_user or message.from_user.is_bot or message.sender_chat:
        return
    if await is_on(db, "titres"):
        await update_title(message, bot, db, cfg)
    text = message.text or message.caption
    if not text:
        return

    if is_ai_reply(message, bot):
        await continue_thread(message, bot, db)
        return
    tag = NOTE_TAG.match(text)
    row = await db.get_snippet("note", tag.group(1)) if tag else None
    if row:
        await send_note(message, row, bot, cfg)
        return
    if ADMIN_CALL.search(text) and message.reply_to_message:
        if await report(message, bot, db, cfg):
            await _react(message, "🫡")
        return
    if await is_called(text, bot):
        await answer_call(message, bot, db)
        return
    await _feur(message, text, db)


async def _feur(message: Message, text: str, db: Database) -> None:
    """Réaction, réplique « feur » et titres des victimes."""
    result = analyze(text)
    count = await db.add_feur(message.from_user.id) if result.is_quoi else 0
    if not await is_on(db, "feur"):
        return
    if result.reaction:
        await _react(message, result.reaction)
    if count in FEUR_TITLES:
        await message.reply(
            f"🎖 {Target.from_user(message.from_user).mention} devient <b>{FEUR_TITLES[count]}</b> · {count} « quoi »"
        )
    elif result.answer and not on_cooldown(f"feur:{message.chat.id}", 10):
        if result.is_quoi:
            await answer_quoi(message, result.answer)
        else:
            await message.reply(result.answer)
