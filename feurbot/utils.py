import asyncio
import logging
import re
import time
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from html import escape

from aiogram import Bot
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.types import CallbackQuery, EphemeralMessageParameters, InlineKeyboardMarkup, Message

from .config import Config
from .db import Database

log = logging.getLogger(__name__)

# Préfixes acceptés pour les commandes : .ban, !ban, /ban
PREFIXES = ".!/"

# Liens que Telegram rendrait cliquables, même écrits sans https://
LINK_RE = re.compile(
    r"(?:https?://|tg://|www\.|t\.me/|telegram\.(?:me|dog)/|\b[\w-]+\.(?:com|fr|net|org|io|gg|xyz|link|ly|shop|store|ru|top|vip"
    r"|bet|info|biz|online|site|club|app|dev|co|me|tv|cc|pro|live|win)\b)\S*",
    re.I,
)

ACTION_LABELS = {
    "ban": "⛔️ Ban",
    "unban": "🆓 Déban",
    "mute": "🔇 Mute",
    "unmute": "🔊 Démute",
    "kick": "👢 Kick",
    "warn": "⚠️ Warn",
    "unwarn": "🗑 Warn retiré",
    "jail": "🎮 Mute de jeu",
    "mod": "🛡 Nommé modo",
    "unmod": "🛡 Plus modo",
    "join": "📥 Arrivée",
    "leave": "👢 Départ",
}

_cooldowns: dict[str, float] = {}
_admin_cache: dict[str, object] = {"ids": frozenset(), "at": float("-inf")}


def on_cooldown(key: str, seconds: float) -> bool:
    """True si `key` a déjà servi il y a moins de `seconds` secondes (sinon on démarre le chrono)."""
    now = time.monotonic()
    if now - _cooldowns.get(key, -seconds) < seconds:
        return True
    if len(_cooldowns) > 5000:
        _cooldowns.clear()  # shortcut: quelques délais repartent à zéro, à revoir si le groupe dépasse 5 000 actifs
    _cooldowns[key] = now
    return False


def is_command(message: Message) -> bool:
    text = message.text or message.caption or ""
    return len(text) > 1 and text[0] in PREFIXES and text[1].isalpha()


async def drop(message: Message) -> None:
    """Efface un message, sans rien dire si c'est impossible."""
    try:
        await message.delete()
    except TelegramAPIError:
        pass


async def whisper(message: Message, text: str, reply_markup: InlineKeyboardMarkup | None = None) -> None:
    """Réponse que seule la personne voit : message éphémère dans le groupe, message normal en privé.

    Sa commande publique est effacée aussi : le chat reste aux conversations.
    """
    if message.chat.type == ChatType.PRIVATE:
        await message.answer(text, reply_markup=reply_markup)
        return
    if is_command(message) and not message.ephemeral_message_id:
        await drop(message)
    try:
        await message.bot.send_message(
            message.chat.id, text, reply_markup=reply_markup,
            ephemeral_message_parameters=EphemeralMessageParameters(receiver_user_id=message.from_user.id),
        )
    except TelegramBadRequest as exc:
        log.info("Réponse privée refusée (%s) : réponse publique de 20 s", exc.message)
        sent = await message.bot.send_message(message.chat.id, text, reply_markup=reply_markup)
        delete_later(message.bot, sent.chat.id, sent.message_id, 20)


async def too_fast(message: Message, key: str, seconds: float) -> bool:
    """Délai entre deux usages d'une commande. On le dit à la personne, et à elle seule : un bot muet passe pour cassé."""
    if not on_cooldown(key, seconds):
        return False
    await whisper(message, "⏳ Doucement, réessaie dans un instant.")
    return True


async def edit(callback: CallbackQuery, text: str, reply_markup: InlineKeyboardMarkup | None = None) -> None:
    """Modifie le message d'un bouton, éphémère ou non. Le même contenu deux fois (double clic) ne fait rien."""
    message = callback.message
    if not isinstance(message, Message):
        return
    try:
        if message.ephemeral_message_id:
            await callback.bot.edit_ephemeral_message_text(
                text=text, chat_id=message.chat.id, receiver_user_id=callback.from_user.id,
                ephemeral_message_id=message.ephemeral_message_id, reply_markup=reply_markup,
            )
        else:
            await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        if "not modified" not in exc.message:
            raise


async def notify_staff(
    bot: Bot, cfg: Config, db: Database, text: str,
    reply_markup: InlineKeyboardMarkup | None = None, evidence: tuple[int, int] | None = None,
) -> None:
    """Alerte à traiter : en privé à chaque admin et modo, avec les boutons (et le message en cause, transféré)."""
    for user_id in {*cfg.admin_ids, *db.mod_ids()}:
        try:
            if evidence:
                await bot.forward_message(user_id, *evidence)
        except TelegramAPIError:
            pass  # message déjà effacé : la carte suffit
        try:
            await bot.send_message(user_id, text, reply_markup=reply_markup)
        except TelegramAPIError:
            log.info("Alerte non reçue par %s (n'a jamais ouvert le bot en privé)", user_id)


async def group_admin_ids(bot: Bot, cfg: Config) -> frozenset[int]:
    """Admins du groupe + admins du bot (liste Telegram gardée 10 minutes en mémoire)."""
    if time.monotonic() - _admin_cache["at"] > 600:
        try:
            admins = await bot.get_chat_administrators(cfg.chat_id)
            _admin_cache["ids"] = frozenset(member.user.id for member in admins)
            _admin_cache["at"] = time.monotonic()
        except TelegramAPIError as exc:
            log.warning("Liste des admins indisponible : %s", exc)
    return _admin_cache["ids"] | cfg.admin_ids


def forget_admins() -> None:
    """Un admin vient d'être nommé ou retiré : la liste sera relue à la prochaine question."""
    _admin_cache["at"] = float("-inf")


_background: set[asyncio.Task] = set()


async def _delete_later(bot: Bot, chat_id: int, message_id: int, delay: float) -> None:
    await asyncio.sleep(delay)
    try:
        await bot.delete_message(chat_id, message_id)
    except TelegramAPIError:
        pass


def delete_later(bot: Bot, chat_id: int, message_id: int, delay: float) -> None:
    """Supprime un message après `delay` secondes, sans bloquer."""
    task = asyncio.create_task(_delete_later(bot, chat_id, message_id, delay))
    _background.add(task)
    task.add_done_callback(_background.discard)


async def every_day(hour: int, cfg: Config, job: Callable[[], Awaitable]) -> None:
    """Tourne en fond : lance `job` chaque jour à `hour` h (heure du groupe). Une erreur n'arrête jamais la boucle."""
    now = datetime.now(cfg.tz)
    next_run = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if next_run <= now:
        next_run += timedelta(days=1)
    while True:
        await asyncio.sleep(next_run.timestamp() - time.time())  # en secondes réelles : juste aussi au changement d'heure
        try:
            await job()
        except Exception:
            log.exception("Tâche de %s h : échec", hour)
        next_run += timedelta(days=1)  # à partir de l'heure prévue : un réveil en avance ne publie pas deux fois


def in_chat(member) -> bool:
    """La personne fait-elle partie du groupe (même restreinte) ?"""
    if member.status == ChatMemberStatus.RESTRICTED:
        return bool(member.is_member)
    return member.status in (
        ChatMemberStatus.CREATOR,
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.MEMBER,
    )


MIN_DURATION = 30  # Telegram considère < 30 s comme définitif
MAX_DURATION = 366 * 86400  # et > 366 jours aussi

_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "j": 86400, "w": 604800}
_DURATION_RE = re.compile(r"(?:\d+[smhdjw])+", re.IGNORECASE)
_PART_RE = re.compile(r"(\d+)([smhdjw])", re.IGNORECASE)


def parse_duration(token: str) -> int | None:
    """'1m' -> 60, '1h30m' -> 5400, '2d' / '2j' -> 172800. None si ce n'est pas une durée."""
    if not _DURATION_RE.fullmatch(token):
        return None
    return sum(int(n) * _UNITS[unit.lower()] for n, unit in _PART_RE.findall(token))


def split_duration(args: str) -> tuple[int | None, str]:
    parts = args.split(maxsplit=1)
    if parts:
        seconds = parse_duration(parts[0])
        if seconds is not None:
            return seconds, parts[1] if len(parts) > 1 else ""
    return None, args


def format_duration(seconds: int | None) -> str:
    if not seconds:
        return "définitif"
    out = []
    for label, size in (("sem", 604800), ("j", 86400), ("h", 3600), ("min", 60), ("s", 1)):
        value, seconds = divmod(seconds, size)
        if value:
            out.append(f"{value}{label}")
    return " ".join(out)


def format_date(ts: int | float | datetime | None, cfg: Config) -> str:
    if ts is None:
        return "—"
    if isinstance(ts, datetime):
        ts = ts.timestamp()
    return datetime.fromtimestamp(ts, cfg.tz).strftime("%d/%m/%Y %H:%M")


def shorten(text: str | None, size: int = 80) -> str:
    if not text:
        return ""
    return text if len(text) <= size else text[: size - 1] + "…"


def expandable(lines: list[str], limit: int = 3500) -> str:
    """Détails repliés (« Afficher plus » dans Telegram) : le message reste court dans le chat.
    Au-delà de `limit` caractères, les dernières lignes sont coupées (une citation ne se découpe pas en plusieurs messages)."""
    kept, size = [], 0
    for line in lines:
        if size + len(line) + 1 > limit:
            kept.append("…")
            break
        kept.append(line)
        size += len(line) + 1
    return "<blockquote expandable>" + "\n".join(kept).strip("\n") + "</blockquote>"


def mention(user_id: int, name: str) -> str:
    return f'<a href="tg://user?id={user_id}">{escape(name)}</a>'


def message_link(chat_id: int, message_id: int) -> str:
    return f"https://t.me/c/{str(chat_id).removeprefix('-100')}/{message_id}"


async def send_log(bot: Bot, cfg: Config, text: str, evidence: tuple[int, int] | None = None) -> None:
    """Envoie un log dans le chat de logs ; `evidence` = (chat_id, message_id) à transférer comme preuve."""
    if cfg.log_chat_id is None:
        return
    try:
        await bot.send_message(cfg.log_chat_id, text)
        if evidence:
            await bot.forward_message(cfg.log_chat_id, evidence[0], evidence[1])
    except TelegramAPIError as exc:
        # Le plus souvent : l'admin n'a jamais fait /start en privé avec le bot
        log.warning("Impossible d'envoyer le log à %s : %s", cfg.log_chat_id, exc)
