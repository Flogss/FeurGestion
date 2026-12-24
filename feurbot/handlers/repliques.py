"""/replique : une bonne phrase du groupe devient une réponse du bot à « quoi ». L'équipe choisit, l'admin voit tout passer."""

import hashlib
import unicodedata
from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .. import moteur
from ..config import Config
from ..db import Database
from ..filters import IsStaff, is_staff
from ..premium import only_ours
from ..targets import Target
from ..univers import fold
from ..utils import LINK_RE, PREFIXES, edit, send_log, whisper

router = Router(name="repliques")

LONGEST, MOST = 80, 30  # une bonne réplique est courte ; et la liste doit tenir dans un message


async def load(db: Database) -> None:
    """Au démarrage et à chaque changement : le moteur garde les répliques du groupe sous la main."""
    moteur.set_house([row["text"] for row in await db.list_snippets("replique")])


async def view(db: Database, admin: bool) -> tuple[str, InlineKeyboardMarkup | None]:
    rows = await db.list_snippets("replique")
    lines = "\n".join(f"{number}. {row['text']}" for number, row in enumerate(rows, 1))
    text = "<b>✏️ Vos répliques</b>\n" + (lines or "Réponds /replique à une bonne phrase.")
    remove = [InlineKeyboardButton(text=f"🗑 {number}", callback_data=f"rep:{row['name']}") for number, row in enumerate(rows, 1)]
    keyboard = [remove[i : i + 5] for i in range(0, len(remove), 5)]
    if admin:
        keyboard.append([InlineKeyboardButton(text="Retour", callback_data="set:auto")])
    return text, InlineKeyboardMarkup(inline_keyboard=keyboard) if keyboard else None


@router.message(Command("replique", "réplique", "repliques", "répliques", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_line(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    reply = message.reply_to_message
    text = only_ours(" ".join((command.args or (reply and (reply.text or reply.caption)) or "").split())).strip()
    text = "".join(ch for ch in text if ch == "\u200d" or unicodedata.category(ch) != "Cf")  # ni caractère invisible, ni texte à l'envers
    if not text:
        await whisper(message, *await view(db, message.from_user.id in cfg.admin_ids))
        return
    key, known = hashlib.sha1(fold(text).encode()).hexdigest()[:10], await db.list_snippets("replique")
    refusal = (
        "Il faut au moins un mot." if not any(map(str.isalpha, text))
        else f"Trop long : {LONGEST} signes au plus." if len(text) > LONGEST
        else "Ni lien, ni @." if LINK_RE.search(text) or "@" in text
        else "Déjà dans la liste." if any(row["name"] == key for row in known)
        else f"{MOST} répliques, c'est plein." if len(known) >= MOST
        else None
    )
    if refusal:
        await whisper(message, refusal)
        return
    await db.save_snippet("replique", key, escape(text), None, None, message.from_user.id)
    await load(db)
    await whisper(message, f"✏️ Retenue : {escape(text)}", InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🗑 Retirer", callback_data=f"rep:{key}"), InlineKeyboardButton(text="Toutes", callback_data="rep:liste"),
    ]]))
    await send_log(bot, cfg, f"✏️ Nouvelle réplique : {escape(text)}\n🛡 {Target.from_user(message.from_user).label}")


@router.callback_query(F.data.startswith("rep:"))
async def on_line(callback: CallbackQuery, db: Database, cfg: Config) -> None:
    if not await is_staff(callback.from_user.id, cfg, db):
        await callback.answer("⛔️ Réservé à l'équipe.", show_alert=True)
        return
    choice = callback.data.removeprefix("rep:")
    if choice != "liste":
        await db.delete_snippet("replique", choice)
        await load(db)
    await callback.answer()
    await edit(callback, *await view(db, callback.from_user.id in cfg.admin_ids))
