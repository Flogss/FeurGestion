"""Quand quelque chose casse : la personne le sait, l'admin aussi, et le bot continue."""

import logging
import time
from collections import deque
from datetime import datetime
from html import escape

from aiogram import Bot, Router
from aiogram.exceptions import TelegramAPIError, TelegramNetworkError
from aiogram.types import ErrorEvent

from ..config import Config
from ..db import Database
from ..utils import is_command, on_cooldown, send_log, shorten, whisper

log = logging.getLogger(__name__)

router = Router(name="erreurs")

# Rien de cassé : le message a disparu ou la personne a bloqué le bot pendant qu'il répondait
HARMLESS = ("query is too old", "not found", "can't be edited", "not modified", "blocked by the user", "user is deactivated")

recent: deque[tuple[float, str]] = deque(maxlen=10)  # montrées dans /reglages, page Données


@router.error()
async def on_error(event: ErrorEvent, bot: Bot, db: Database, cfg: Config) -> None:
    error, message, callback = event.exception, event.update.message, event.update.callback_query
    command = is_command(message) if message else False
    # Jamais le texte d'un membre : seulement le nom de la commande ou du bouton
    where = callback.data.split(":")[0] if callback and callback.data else message.text.split()[0] if command and message.text else event.update.event_type
    if isinstance(error, TelegramNetworkError) or (isinstance(error, TelegramAPIError) and any(text in str(error) for text in HARMLESS)):
        log.info("Sans gravité (%s) : %s", where, error)
        return
    log.error("Panne sur %s", where, exc_info=error)
    what = f"{where} — {type(error).__name__} : {shorten(str(error), 200)}"
    recent.append((time.time(), what))
    if not on_cooldown(f"panne:{where}:{type(error).__name__}", 3600):
        await send_log(bot, cfg, f"⚠️ <b>Panne</b> à {datetime.now(cfg.tz):%H:%M}\n<code>{escape(what)}</code>")
    try:
        if callback:
            await callback.answer("Raté, c'est ma faute. Réessaie.")
        elif command:
            await whisper(message, "⚠️ Raté, c'est ma faute. C'est noté.")
    except TelegramAPIError:
        pass
