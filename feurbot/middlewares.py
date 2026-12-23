import asyncio
import logging
from collections.abc import Awaitable, Callable
from html import escape
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.exceptions import TelegramRetryAfter, TelegramServerError
from aiogram.filters import Command
from aiogram.methods import GetUpdates
from aiogram.types import CallbackQuery, Message

from .commands import ADMIN, PUBLIC, STAFF
from .config import Config
from .db import Database, full_name
from .handlers import antiflood, memoire, videur
from .handlers.reglages import is_on
from .moteur import pulse
from .targets import Target
from .utils import is_command

log = logging.getLogger(__name__)

MENU = {name for group in (PUBLIC, STAFF, ADMIN) for name, _ in group}


class RetryMiddleware(BaseRequestMiddleware):
    """Un ban ne doit pas se perdre : si Telegram demande d'attendre un peu, on attend et on renvoie, une fois.

    Panne passagère (« Bad Gateway ») : on renvoie aussi, sauf les envois de messages, qui pourraient partir en double.
    """

    async def __call__(self, make_request, bot, method):
        try:
            return await make_request(bot, method)
        except TelegramRetryAfter as exc:
            if isinstance(method, GetUpdates) or exc.retry_after > 20:
                raise
            await asyncio.sleep(exc.retry_after)
        except TelegramServerError:
            if isinstance(method, GetUpdates) or type(method).__name__.startswith("Send"):
                raise
            await asyncio.sleep(1)
        return await make_request(bot, method)


class GenuineButtons(BaseMiddleware):
    """Un Telegram bricolé peut envoyer n'importe quel texte de bouton : on n'accepte que ceux affichés sous le message."""

    async def __call__(self, handler: Callable, event: CallbackQuery, data: dict[str, Any]) -> Any:
        message = event.message
        if isinstance(message, Message) and (message.reply_markup or not message.ephemeral_message_id):
            rows = message.reply_markup.inline_keyboard if message.reply_markup else []
            if not any(button.callback_data == event.data for row in rows for button in row):
                log.info("Bouton refusé : %s, pressé par %s", event.data, event.from_user.id)
                await event.answer()  # aussi un double clic : le message a déjà changé
                return None
        return await handler(event, data)


class Usage(BaseMiddleware):
    """Compte ce qui sert, sans dire à qui : les choix de demain se feront sur des nombres (/reglages, page Données)."""

    def __init__(self, db: Database) -> None:
        self.db = db

    async def __call__(self, handler: Callable, event: Message | CallbackQuery, data: dict[str, Any]) -> Any:
        try:
            name = self._name(event, data)
            if name:
                await self.db.count_use(name)
        except Exception:
            log.exception("Usage non compté")
        return await handler(event, data)

    @staticmethod
    def _name(event: Message | CallbackQuery, data: dict[str, Any]) -> str | None:
        if isinstance(event, CallbackQuery):
            return f"bouton:{(event.data or '').split(':')[0]}"
        called, chosen = data.get("command"), data["handler"]
        if called is None or chosen.callback.__name__ == "not_staff":
            return None
        names = next((rule.callback.commands for rule in chosen.filters or [] if isinstance(rule.callback, Command)), [called.command])
        typed = called.command.lower()
        return f"/{typed if typed in MENU else names[0]}"  # « /sticker » et « /boutique » : la même commande sous deux noms


Handler = Callable[[Message, dict[str, Any]], Awaitable[Any]]


def _journal_line(message: Message) -> str | None:
    """Ce qu'on garde d'un message pour le résumé du soir : le texte, ou une petite étiquette pour les médias."""
    if message.sticker:
        label = f"[sticker {message.sticker.emoji or ''}]".replace(" ]", "]")
    elif message.photo:
        label = "[photo]"
    elif message.animation:
        label = "[GIF]"
    elif message.video or message.video_note:
        label = "[vidéo]"
    elif message.voice:
        label = "[vocal]"
    else:
        label = ""
    content = f"{label} {message.text or message.caption or ''}".strip()
    return content[:400] or None


class GroupMiddleware(BaseMiddleware):
    """Avant les commandes, pour chaque message du groupe : qui parle, a-t-il le droit, puis on compte son message.

    Un message retiré (flood, pub) n'est ni compté ni gardé : cinq pubs ne font pas un habitué.
    """

    def __init__(self, db: Database, cfg: Config) -> None:
        self.db = db
        self.cfg = cfg

    async def __call__(self, handler: Handler, event: Message, data: dict[str, Any]) -> Any:
        if event.chat.id == self.cfg.chat_id and event.from_user and not event.ephemeral_message_id:
            bot = data["bot"]
            # Une panne ici (base occupée, Telegram qui tousse) ne doit jamais couper les commandes
            try:
                await self._identify(event, bot)
                if await self._removed(event, bot):
                    return None
                await self._count(event)
            except Exception:
                log.exception("Échec du suivi d'un message")
        return await handler(event, data)

    async def _identify(self, message: Message, bot: Bot) -> None:
        """Mémorise toutes les personnes vues (pseudo -> ID, anciens noms) : `/ban @pseudo` en dépend."""
        if not message.sender_chat:
            change = await self.db.track_user(message.from_user, active=False)
            if change and await is_on(self.db, "sangmata"):
                await self._announce(message, change, bot)

        reply = message.reply_to_message
        if reply and reply.from_user and not reply.sender_chat:
            await self.db.track_user(reply.from_user, active=False)
        for entity in message.entities or message.caption_entities or []:
            if entity.user:
                await self.db.track_user(entity.user, active=False)
        for user in message.new_chat_members or []:
            await self.db.track_user(user, active=False)

    async def _removed(self, message: Message, bot: Bot) -> bool:
        if not message.sender_chat and await antiflood.check(message, bot, self.db, self.cfg):
            return True
        return await videur.check(message, bot, self.db, self.cfg)

    async def _count(self, message: Message) -> None:
        user = message.from_user
        if message.sender_chat or message.new_chat_members or message.left_chat_member or is_command(message):
            return
        await self.db.track_user(user, active=True)
        if user.is_bot:
            return
        pulse.hear(user.id)
        line, reply = _journal_line(message), message.reply_to_message
        if line and user.id not in await memoire.forgotten(self.db):
            to = reply.from_user.id if reply and reply.from_user else None
            await self.db.add_chat_line(user.id, user.first_name, line, message.message_id, to)

    async def _announce(self, message: Message, change: tuple[str | None, str], bot: Bot) -> None:
        user = message.from_user
        old_username, old_name = change
        lines = [f"👤 {Target.from_user(user).mention} a changé d'identité"]
        if old_username != user.username:
            before = f"@{escape(old_username)}" if old_username else "sans pseudo"
            after = f"@{escape(user.username)}" if user.username else "sans pseudo"
            lines.append(f"{before} → {after}")
        new_name = full_name(user.first_name, user.last_name)
        if old_name != new_name:
            lines.append(f"{escape(old_name)} → {escape(new_name)}")
        await bot.send_message(message.chat.id, "\n".join(lines))
