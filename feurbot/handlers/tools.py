"""Outils : signalement à l'équipe, ménage (purge / del), épingles."""

import logging
import time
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
from ..utils import (
    PREFIXES, delete_later, drop, explain, group_admin_ids, message_link, on_cooldown, said, send_log, shorten, whisper, whisper_to,
)
from .moderation import alert, appeal, apply_sanction, rewrite_cards, witnesses

log = logging.getLogger(__name__)

router = Router(name="tools")

PURGE_MAX = 1000
REGULAR = 50  # messages écrits : en dessous, un signalement prévient l'équipe mais ne pèse pas plus
TOGETHER = 3  # habitués qui signalent le même message : le bot le retire sans attendre l'équipe


async def report(message: Message, bot: Bot, db: Database, cfg: Config) -> bool:
    """Transmet le message visé à l'équipe, en privé et avec des boutons pour agir. False si rien n'est parti."""
    reply = message.reply_to_message
    if message.chat.id != cfg.chat_id or not reply or not reply.from_user:
        return False
    if on_cooldown(f"report:{message.from_user.id}", 60):
        return False
    author, spot = reply.from_user, reply.message_id
    if len(witnesses) > 200:
        witnesses.clear()
    voices = witnesses.setdefault(spot, set())
    first = not voices
    voices.add(message.from_user.id)
    by = Target.from_user(message.from_user).label
    buttons = (("del", "mute24"), ("ban", "ok"))
    if first or not await rewrite_cards(author.id, spot, f"🔔 {len(voices)} signalements, le dernier par {by}", buttons, bot):
        text = f"\n<blockquote>{escape(shorten(said(reply), 300))}</blockquote>" if said(reply) else ""
        await alert(
            f"<b>🚨 Signalement</b> · <a href=\"{message_link(cfg.chat_id, spot)}\">voir</a>\n"
            f"👤 {Target.from_user(author).label}{text}\n🔔 par {by}",
            author.id, spot, buttons, bot, db, cfg, evidence=True,
        )
    if sum((db.messages_of(voice) or 0) >= REGULAR for voice in voices) >= TOGETHER:
        await _together(reply, bot, db, cfg)
    return True


async def summon(message: Message, bot: Bot, db: Database, cfg: Config) -> bool:
    """« @admin » sans répondre à personne : l'équipe reçoit l'appel et le lien pour y aller. False si c'est trop tôt."""
    if on_cooldown(f"report:{message.from_user.id}", 60):
        return False
    await alert(
        f"<b>🔔 On t'appelle</b> · <a href=\"{message_link(cfg.chat_id, message.message_id)}\">voir</a>\n"
        f"👤 {Target.from_user(message.from_user).label}\n<blockquote>{escape(shorten(said(message), 300))}</blockquote>",
        message.from_user.id, message.message_id, (("ok",),), bot, db, cfg,
    )
    return True


async def _together(reply: Message, bot: Bot, db: Database, cfg: Config) -> None:
    """Trois habitués d'accord : le message part, et un auteur que personne ne connaît se tait une heure, le temps que l'équipe regarde."""
    author, outcome = reply.from_user, "🗑 Retiré : trois habitués l'ont signalé"
    if author.id in await group_admin_ids(bot, cfg) or await db.is_mod(author.id) or on_cooldown(f"ensemble:{reply.message_id}", 86400):
        return
    await drop(reply)
    if (db.messages_of(author.id) or 0) < REGULAR:
        until = int(time.time()) + 3600
        try:
            await apply_sanction("mute", author.id, until, bot, cfg)
        except TelegramAPIError as exc:
            log.warning("Mute de %s après trois signalements impossible : %s", author.id, exc)
        else:
            action_id = await db.add_action("mute", author.id, None, "trois signalements", 3600, until, said(reply))
            outcome += " · 🔇 1 h, en attendant ta décision"
            await whisper_to(bot, cfg.chat_id, author.id, "🔇 Plusieurs membres ont signalé ton message. L'équipe regarde.", appeal(action_id))
    await rewrite_cards(author.id, reply.message_id, outcome, (("ban", "mute24"), ("free", "ok")), bot)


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
        await whisper(message, explain(exc))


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
        await whisper(message, explain(exc))
        return
    await drop(message)  # Telegram annonce déjà l'épinglage


@router.message(Command("unpin", "desepingle", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_unpin(message: Message, bot: Bot) -> None:
    reply = message.reply_to_message
    try:
        await bot.unpin_chat_message(message.chat.id, message_id=reply.message_id if reply else None)
    except TelegramAPIError as exc:
        await whisper(message, explain(exc))
        return
    await whisper(message, "📌 Désépinglé.")
