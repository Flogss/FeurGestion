"""Tous les messages qui ne sont pas des commandes : titres, IA qu'on appelle, #notes, @admin, et la chasse au feur."""

import logging
import re
from datetime import datetime

from aiogram import Bot, Router
from aiogram.types import Message

from .. import moteur
from ..config import Config
from ..db import Database
from ..filters import InManagedChat
from ..targets import Target
from ..utils import on_cooldown, react
from . import chasse, evenements, imposteur
from .ia import answer_call, continue_thread, is_ai_reply, is_called
from .notes import send_note
from .profil import update_title
from .recompenses import progress
from .reglages import is_on
from .tools import report

log = logging.getLogger(__name__)

router = Router(name="passive")

NOTE_TAG = re.compile(r"^#([\w-]{1,32})\b")
ADMIN_CALL = re.compile(r"(?<!\w)@admins?\b", re.I)


@router.message(InManagedChat())
async def on_message(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    if not message.from_user or message.from_user.is_bot or message.sender_chat:
        return
    await _presence(message, bot, db, cfg)
    text = message.text or message.caption
    if not text or await imposteur.on_clue(message, text):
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
            await react(message, "🫡")
        return
    if await is_called(text, bot):
        await answer_call(message, bot, db)
        return
    if not await chasse.on_text(message, text, bot, db, cfg) and not imposteur.playing(message.chat.id):
        await evenements.maybe(message, text, bot, db, cfg)


async def _presence(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    """Ce que vaut le simple fait d'être là : titre, aura en cours, tout premier message, nuits blanches."""
    user = message.from_user
    if await is_on(db, "titres"):
        await update_title(message, bot, db, cfg)
    aura = moteur.aura(user.id)
    if aura:
        await react(message, aura)
    elif db.messages_of(user.id) == 1 and await is_on(db, "reactions"):
        await react(message, "🤗")
    if 2 <= datetime.now(cfg.tz).hour < 5 and not await db.bumped(user.id, "nuit"):
        await db.bump(user.id, "nuit")
    if not on_cooldown(f"present:{user.id}:{db.today()}", 86400):
        await progress(Target.from_user(user), bot, db, cfg)
        await evenements.legend(message, bot, db)
