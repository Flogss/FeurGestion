"""Outils : signalement à l'équipe, ménage (purge / del), épingles."""

import logging
from html import escape

from aiogram import Bot, Router
from aiogram.enums import ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..config import Config
from ..db import Database
from ..filters import IsMember, IsStaff
from ..targets import Target
from ..utils import PREFIXES, delete_later, drop, message_link, notify_staff, on_cooldown, send_log, whisper
from .moderation import gestures

log = logging.getLogger(__name__)

router = Router(name="tools")

PURGE_MAX = 1000


async def report(message: Message, bot: Bot, db: Database, cfg: Config) -> bool:
    """Transmet le message visé à l'équipe, en privé et avec des boutons pour agir. False si rien n'est parti."""
    reply = message.reply_to_message
    if message.chat.id != cfg.chat_id or not reply or not reply.from_user:
        return False
    if on_cooldown(f"report:{message.from_user.id}", 60):
        return False
    await notify_staff(
        bot, cfg, db,
        f"<b>🚨 Signalement</b> · <a href=\"{message_link(cfg.chat_id, reply.message_id)}\">voir</a>\n"
        f"👤 {Target.from_user(reply.from_user).label}\n🔔 par {Target.from_user(message.from_user).label}",
        gestures(reply.from_user.id, ("del", "mute24"), ("ban", "ok"), message_id=reply.message_id),
        evidence=(cfg.chat_id, reply.message_id),
    )
    return True


@router.message(Command("report", "signaler", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_report(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    if message.reply_to_message is None:
        await whisper(message, "🚨 Réponds au message à signaler.")
    elif await report(message, bot, db, cfg):
        await whisper(message, "🚨 L'équipe est prévenue. Personne d'autre ne le sait.")
    else:
        await whisper(message, "⏳ Un signalement par minute.")


@router.message(Command("purge", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_purge(message: Message, bot: Bot, cfg: Config) -> None:
    reply = message.reply_to_message
    if message.chat.type == ChatType.PRIVATE or reply is None:
        await whisper(message, "🗑 Réponds au premier message à effacer.")
        return
    first = max(reply.message_id, message.message_id - PURGE_MAX + 1)
    ids = list(range(first, message.message_id + 1))
    for start in range(0, len(ids), 100):
        try:
            await bot.delete_messages(message.chat.id, ids[start : start + 100])
        except TelegramAPIError as exc:
            log.warning("Purge partielle : %s", exc)
    log.info("Purge de %s messages par %s", len(ids), message.from_user.id)
    await send_log(bot, cfg, f"#PURGE\n🗑 {len(ids) - 1} messages\n🛡 {Target.from_user(message.from_user).label}")
    notice = await bot.send_message(message.chat.id, f"🗑 {len(ids) - 1} messages supprimés.")
    delete_later(bot, notice.chat.id, notice.message_id, 8)


@router.message(Command("del", "suppr", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_del(message: Message, bot: Bot) -> None:
    reply = message.reply_to_message
    if message.chat.type == ChatType.PRIVATE or reply is None:
        await whisper(message, "🗑 Réponds au message à supprimer.")
        return
    try:
        await bot.delete_messages(message.chat.id, [reply.message_id, message.message_id])
    except TelegramAPIError as exc:
        await whisper(message, f"❌ Telegram : {escape(exc.message)}")


@router.message(Command("pin", "epingle", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_pin(message: Message, command: CommandObject, bot: Bot) -> None:
    reply = message.reply_to_message
    if message.chat.type == ChatType.PRIVATE or reply is None:
        await whisper(message, "📌 Réponds au message à épingler.")
        return
    silent = (command.args or "").strip().lower() in ("silence", "silent", "chut")
    try:
        await bot.pin_chat_message(message.chat.id, reply.message_id, disable_notification=silent)
    except TelegramAPIError as exc:
        await whisper(message, f"❌ Telegram : {escape(exc.message)}")
        return
    await drop(message)  # Telegram annonce déjà l'épinglage


@router.message(Command("unpin", "desepingle", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_unpin(message: Message, bot: Bot) -> None:
    reply = message.reply_to_message
    try:
        await bot.unpin_chat_message(message.chat.id, message_id=reply.message_id if reply else None)
    except TelegramAPIError as exc:
        await whisper(message, f"❌ Telegram : {escape(exc.message)}")
        return
    await whisper(message, "📌 Désépinglé.")
