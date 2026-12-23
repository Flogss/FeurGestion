"""Notes du groupe : /save nom, puis #nom pour l'afficher. /rules affiche la note « regles »."""

import re
from html import escape

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..config import Config
from ..content import extract_media, html_args, render, send_content
from ..db import Database
from ..filters import IsAdmin, IsMember
from ..utils import PREFIXES, whisper

router = Router(name="notes")

NOTE_NAME = re.compile(r"[\w-]{1,32}")


def _name(command: CommandObject) -> str:
    return ((command.args or "").split() or [""])[0].lower().lstrip("#")


async def send_note(message: Message, row, bot: Bot, cfg: Config) -> None:
    text = await render(row["text"], message.from_user, bot, cfg) if row["text"] else None
    reply_to = message.reply_to_message.message_id if message.reply_to_message else message.message_id
    await send_content(bot, message.chat.id, text, row["media_type"], row["file_id"], reply_to=reply_to)


@router.message(Command("save", "note", prefix=PREFIXES, ignore_case=True), IsAdmin())
async def cmd_save(message: Message, command: CommandObject, db: Database) -> None:
    name = _name(command)
    # Le contenu : dans la commande elle-même, ou dans le message auquel on répond
    text = html_args(message, 2) or None
    media_type, file_id = extract_media(message)
    reply = message.reply_to_message
    if reply:
        if not media_type:
            media_type, file_id = extract_media(reply)
        text = text or (reply.html_text if reply.text or reply.caption else None)
    if not NOTE_NAME.fullmatch(name) or not (text or media_type):
        await whisper(message, "<code>/save nom texte</code>, ou <code>/save nom</code> en réponse à un message")
        return
    await db.save_snippet("note", name, text, media_type, file_id, message.from_user.id)
    await whisper(message, f"📌 <code>#{escape(name)}</code> enregistrée")


@router.message(Command("clear", "delnote", prefix=PREFIXES, ignore_case=True), IsAdmin())
async def cmd_clear(message: Message, command: CommandObject, db: Database) -> None:
    name = _name(command)
    deleted = bool(name) and await db.delete_snippet("note", name)
    await whisper(message, f"🗑 <code>#{escape(name)}</code> supprimée" if deleted else "❌ Note introuvable.")


@router.message(Command("notes", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_notes(message: Message, db: Database) -> None:
    names = " ".join(f"<code>#{escape(row['name'])}</code>" for row in await db.list_snippets("note"))
    await whisper(message, f"<b>📌 Notes</b> — écris le nom pour l'afficher\n{names}" if names else "📌 Aucune note.")


@router.message(Command("rules", "regles", "règles", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_rules(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    row = await db.get_snippet("note", "regles")
    if row:
        await send_note(message, row, bot, cfg)
    else:
        await whisper(message, "📌 Pas de règles écrites. Sois sympa.")
