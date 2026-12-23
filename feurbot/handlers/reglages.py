"""/reglages : tout ce qui s'active ou se coupe, sur un seul panneau de boutons."""

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsAdmin
from ..utils import PREFIXES, edit, whisper
from .antiflood import MODES, get_mode

log = logging.getLogger(__name__)

router = Router(name="reglages")

# Clé du réglage en base -> (bouton, activé par défaut)
SWITCHES = {
    "videur": ("🕵️ Videur", True),
    "feur": ("🤡 Quoi → feur", True),
    "jeux": ("⚔️ Jeux", True),
    "titres": ("🎖 Titres", True),
    "ia": ("🤖 IA", True),
    "sondage": ("🗳 Sondage 18 h", True),
    "resume": ("📰 Résumé 23 h", True),
    "sangmata": ("👤 Changements de nom", False),
}
TITLE = "<b>⚙️ Réglages</b>\nVert : activé. Rouge : coupé."


async def is_on(db: Database, key: str) -> bool:
    return await db.get_setting(key, SWITCHES[key][1])


async def _panel(db: Database) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(text=label, style="success" if await is_on(db, key) else "danger", callback_data=f"set:{key}")
        for key, (label, _) in SWITCHES.items()
    ]
    mode = await get_mode(db)
    flood = InlineKeyboardButton(
        text=f"🌊 Anti-flood : {mode}", style="danger" if mode == "off" else "success", callback_data="set:antiflood"
    )
    return InlineKeyboardMarkup(inline_keyboard=[*(buttons[i : i + 2] for i in range(0, len(buttons), 2)), [flood]])


@router.message(Command("reglages", "réglages", "settings", prefix=PREFIXES, ignore_case=True), IsAdmin())
async def cmd_reglages(message: Message, db: Database) -> None:
    await whisper(message, TITLE, await _panel(db))


@router.callback_query(F.data.startswith("set:"))
async def on_switch(callback: CallbackQuery, db: Database, cfg: Config) -> None:
    if callback.from_user.id not in cfg.admin_ids:
        await callback.answer("⛔️ Réservé aux admins.", show_alert=True)
        return
    key = callback.data.removeprefix("set:")
    if key == "antiflood":
        modes = list(MODES)
        value = modes[(modes.index(await get_mode(db)) + 1) % len(modes)]
    else:
        value = not await is_on(db, key)
    await db.set_setting(key, value)
    log.info("Réglage %s = %s par %s", key, value, callback.from_user.id)
    await callback.answer()
    await edit(callback, TITLE, await _panel(db))
