"""Sanctions de l'équipe : une commande suffit, des boutons permettent d'ajuster ou d'annuler ensuite."""

import logging
import time
from html import escape

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    CallbackQuery,
    ChatPermissions,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    ReplyParameters,
    User,
)

from ..config import Config
from ..db import Database
from ..filters import IsStaff, is_staff
from ..jokes import quip
from ..targets import Target, reply_error, resolve_target, target_from_id
from ..utils import (
    ACTION_LABELS,
    MAX_DURATION,
    MIN_DURATION,
    PREFIXES,
    drop,
    edit,
    format_date,
    format_duration,
    in_chat,
    message_link,
    on_cooldown,
    send_log,
    split_duration,
    whisper,
)

log = logging.getLogger(__name__)

router = Router(name="moderation")
router.message.filter(IsStaff())

MUTED = ChatPermissions(**{field: False for field in ChatPermissions.model_fields})
ALL_ALLOWED = ChatPermissions(**{field: True for field in ChatPermissions.model_fields})

USAGE = {
    "ban": "/ban @pseudo [durée] [raison]",
    "unban": "/deban @pseudo",
    "mute": "/mute @pseudo [durée] [raison]",
    "unmute": "/demute @pseudo",
    "kick": "/kick @pseudo [raison]",
}
ALIASES = {"deban": "unban", "demute": "unmute"}
PUNISHMENTS = ("ban", "mute", "kick", "warn")
UNDO = {"ban": "unban", "mute": "unmute"}
DAY = 86400
WARN_LIMIT = 3  # le 3e warn mute 24 h et remet le compteur à zéro

silenced: dict[int, float] = {}  # tout juste muté ou banni : on efface ses messages déjà en route (antiflood.check)
_undone: set[int] = set()  # sanctions déjà annulées : un double clic ne compte qu'une fois

# Gestes des fiches (/info) et des alertes (/report, videur) : libellé, couleur du bouton
GESTURES = {
    "mute24": ("🔇 Mute 24 h", None),
    "mute": ("🔇 Mute", None),
    "ban": ("⛔️ Bannir", "danger"),
    "warn": ("⚠️ Warn", None),
    "free": ("🆓 Libérer", "success"),
    "del": ("🗑 Supprimer", None),
    "ok": ("✅ Ignorer", "success"),
}


def gestures(user_id: int, *rows: tuple[str, ...], message_id: int = 0) -> InlineKeyboardMarkup:
    """Boutons d'action sur une personne, une ligne par tuple."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=GESTURES[g][0], style=GESTURES[g][1], callback_data=f"act:{g}:{user_id}:{message_id}")
            for g in row
        ]
        for row in rows
    ])


def undo_keyboard(action_id: int, action: str = "mute") -> InlineKeyboardMarkup:
    undo = InlineKeyboardButton(text="🆓 Annuler", callback_data=f"undo:{action_id}")
    if action != "mute":
        return InlineKeyboardMarkup(inline_keyboard=[[undo]])
    durations = [
        InlineKeyboardButton(text=label, callback_data=f"dur:{action_id}:{seconds}")
        for label, seconds in (("1 h", 3600), ("24 h", DAY), ("7 j", 7 * DAY))
    ]
    return InlineKeyboardMarkup(inline_keyboard=[durations, [undo]])


async def check_target(action: str, target: Target, admin_id: int, bot: Bot, cfg: Config, db: Database) -> str | None:
    if target.id == bot.id:
        return "🤖 Me sanctionner, moi ? Jamais."
    if target.id == admin_id and admin_id not in cfg.admin_ids and action not in PUNISHMENTS:
        return "❌ Demande à un admin."  # un modo ne lève pas sa propre sanction
    if action in PUNISHMENTS:
        if target.id == admin_id:
            return "❓ Te sanctionner toi-même ?"
        if target.id in cfg.admin_ids:
            return "❌ C'est un admin du bot."
        if admin_id not in cfg.admin_ids and await db.is_mod(target.id):
            return "❌ C'est un modo, demande à un admin."

    try:
        member = await bot.get_chat_member(cfg.chat_id, target.id)
    except TelegramAPIError:
        return None  # Telegram ne le connaît pas dans ce groupe : on tente quand même

    if action in PUNISHMENTS and member.status in (ChatMemberStatus.CREATOR, ChatMemberStatus.ADMINISTRATOR):
        return "❌ C'est un admin du groupe."
    if action == "kick" and not in_chat(member):
        return "ℹ️ Pas dans le groupe."
    if action == "unban" and member.status != ChatMemberStatus.KICKED:
        return "ℹ️ Pas banni."
    if action == "unmute" and not (member.status == ChatMemberStatus.RESTRICTED and not member.can_send_messages):
        return "ℹ️ Pas mute."
    return None


async def apply_sanction(action: str, user_id: int, until: int | None, bot: Bot, cfg: Config) -> None:
    if action in UNDO:
        silenced[user_id] = time.monotonic() + 10
    else:
        silenced.pop(user_id, None)
    if action == "ban":
        await bot.ban_chat_member(cfg.chat_id, user_id, until_date=until)
    elif action == "kick":
        # Ban puis unban immédiat : expulsé mais peut revenir avec un lien
        await bot.ban_chat_member(cfg.chat_id, user_id)
        await bot.unban_chat_member(cfg.chat_id, user_id, only_if_banned=True)
    elif action == "unban":
        await bot.unban_chat_member(cfg.chat_id, user_id, only_if_banned=True)
    elif action == "mute":
        await bot.restrict_chat_member(cfg.chat_id, user_id, MUTED, until_date=until, use_independent_chat_permissions=True)
    elif action == "unmute":
        # On rend les droits par défaut du groupe, pas plus
        chat = await bot.get_chat(cfg.chat_id)
        await bot.restrict_chat_member(
            cfg.chat_id, user_id, chat.permissions or ALL_ALLOWED, use_independent_chat_permissions=True
        )


async def sanction(
    action: str, target: Target, staff: User, bot: Bot, db: Database, cfg: Config,
    duration: int | None = None, reason: str | None = None, evidence: int | None = None,
) -> tuple[str | None, int]:
    """Vérifie, applique, enregistre et prévient les logs. Retourne (erreur ou None, numéro de la sanction).

    `evidence` : message visé, transféré dans les logs (donc avant qu'on l'efface).
    """
    problem = await check_target(action, target, staff.id, bot, cfg, db)
    if problem:
        return problem, 0
    until = int(time.time()) + duration if duration else None
    try:
        await apply_sanction(action, target.id, until, bot, cfg)
    except TelegramAPIError as exc:
        log.warning("%s de %s refusé : %s", action, target.id, exc)
        return f"❌ Telegram : {escape(exc.message)}", 0
    log.info("%s %s par %s (durée=%s, raison=%s)", action, target.id, staff.id, duration, reason)
    action_id = await db.add_action(action, target.id, staff.id, reason, duration, until)

    details = []
    if action in UNDO:
        details.append(f"⏱ {format_duration(duration)}" + (f" (jusqu'au {format_date(until, cfg)})" if until else ""))
    if reason:
        details.append(f"✏️ {escape(reason)}")
    if evidence:
        details.append(f"🔗 {message_link(cfg.chat_id, evidence)}")
    await log_action(action, target, staff, bot, cfg, *details, evidence=(cfg.chat_id, evidence) if evidence else None)
    return None, action_id


async def log_action(action: str, target: Target, staff: User, bot: Bot, cfg: Config, *details: str, evidence=None) -> None:
    lines = [f"#{action.upper()} #id{target.id}", f"👤 {target.label}", *details, f"🛡 {Target.from_user(staff).label}"]
    await send_log(bot, cfg, "\n".join(lines), evidence=evidence)


def _text(action: str, target: Target, duration: int | None, reason: str | None) -> str:
    text = f"<b>{ACTION_LABELS[action]}</b>"
    if action in UNDO:
        text += f" · {format_duration(duration)}"
    text += f" — {target.mention}"
    return text + (f"\n✏️ {escape(reason)}" if reason else "")


@router.message(Command(*USAGE, *ALIASES, prefix=PREFIXES, ignore_case=True))
async def cmd_sanction(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    action = ALIASES.get(command.command.lower(), command.command.lower())
    target, rest, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error or target is None:
        await reply_error(message, error, f"Réponds à un message, ou <code>{escape(USAGE[action])}</code>")
        return
    duration = None
    if action in UNDO:
        duration, rest = split_duration(rest)
        if duration is not None and not MIN_DURATION <= duration <= MAX_DURATION:
            await whisper(message, "❌ Durée : entre 30s et 366j.")
            return
    reason = rest.strip() or None

    in_group = message.chat.type != ChatType.PRIVATE
    reply = message.reply_to_message if in_group else None
    error, action_id = await sanction(
        action, target, message.from_user, bot, db, cfg, duration, reason, reply.message_id if reply else None
    )
    if error:
        await whisper(message, error)
        return

    if in_group:
        to_delete = [message.message_id]
        if action in UNDO and reply and reply.from_user and reply.from_user.id == target.id:
            to_delete.append(reply.message_id)  # le message visé part avec la sanction
        try:
            await bot.delete_messages(cfg.chat_id, to_delete)
        except TelegramAPIError as exc:
            log.warning("Suppression des messages %s impossible : %s", to_delete, exc)
    await bot.send_message(
        message.chat.id, f"{_text(action, target, duration, reason)}\n<i>{quip(action)}</i>",
        reply_markup=undo_keyboard(action_id, action) if action in UNDO else None,
    )


async def _staff_only(callback: CallbackQuery, db: Database, cfg: Config) -> bool:
    if await is_staff(callback.from_user.id, cfg, db):
        return True
    await callback.answer("⛔️ Réservé à l'équipe.", show_alert=True)
    return False


async def _own_case(callback: CallbackQuery, user_id: int) -> bool:
    """Un modo muet peut encore toucher les boutons : pas ceux de sa propre sanction."""
    if callback.from_user.id != user_id:
        return False
    await callback.answer("❌ Demande à un admin.", show_alert=True)
    return True


@router.callback_query(F.data.startswith("dur:"))
async def on_duration(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    """Boutons 1 h / 24 h / 7 j sous un mute : la durée repart de maintenant."""
    if not await _staff_only(callback, db, cfg):
        return
    _, action_id, seconds = callback.data.split(":")
    row = await db.get_action(int(action_id))
    if row is None or row["action"] != "mute" or row["id"] in _undone:
        await callback.answer("❌ Ce mute n'existe plus.", show_alert=True)
        return
    if await _own_case(callback, row["user_id"]):
        return
    until = int(time.time()) + int(seconds)
    try:
        await apply_sanction("mute", row["user_id"], until, bot, cfg)
    except TelegramAPIError as exc:
        await callback.answer(f"❌ {exc.message}"[:200], show_alert=True)
        return
    await db.set_duration(row["id"], int(seconds), until)
    target = await target_from_id(row["user_id"], bot, db, cfg)
    await callback.answer(f"⏱ {format_duration(int(seconds))}")
    await edit(callback, _text("mute", target, int(seconds), row["reason"]), undo_keyboard(row["id"]))


@router.callback_query(F.data.startswith("undo:"))
async def on_undo(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not await _staff_only(callback, db, cfg):
        return
    row = await db.get_action(int(callback.data.removeprefix("undo:")))
    if row is None or row["action"] not in UNDO or row["id"] in _undone:
        await callback.answer("❌ Déjà annulé.", show_alert=True)
        return
    _undone.add(row["id"])
    undo, target = UNDO[row["action"]], await target_from_id(row["user_id"], bot, db, cfg)
    reason = f"annulation du {row['action']} du {format_date(row['created_at'], cfg)}"
    error, _ = await sanction(undo, target, callback.from_user, bot, db, cfg, reason=reason)
    if error:
        _undone.discard(row["id"])
        await callback.answer(error[:200], show_alert=True)
        return
    await callback.answer("🆓 Annulé")
    await edit(callback, f"<b>{ACTION_LABELS[undo]}</b> — {target.mention}")


# --- Warns ---


async def warn(
    target: Target, staff: User, bot: Bot, db: Database, cfg: Config,
    reason: str | None = None, reply_to: int | None = None,
) -> str | None:
    """Avertit, dans le groupe pour que la personne le sache. Retourne une erreur, ou None."""
    problem = await check_target("warn", target, staff.id, bot, cfg, db)
    if problem:
        return problem
    warn_id = await db.add_warn(target.id, staff.id, reason)
    await db.add_action("warn", target.id, staff.id, reason)
    warns = await db.user_warns(target.id)
    why = f"✏️ {escape(reason)}" if reason else None
    await log_action("warn", target, staff, bot, cfg, f"⚠️ {len(warns)}/{WARN_LIMIT}", *filter(None, [why]))

    lines = [f"<b>⚠️ Warn {len(warns)}/{WARN_LIMIT}</b> — {target.mention}", why]
    buttons = [[InlineKeyboardButton(text="🗑 Retirer", callback_data=f"unwarn:{warn_id}")]]
    if len(warns) >= WARN_LIMIT:
        error, _ = await sanction("mute", target, staff, bot, db, cfg, DAY, f"{WARN_LIMIT} warns")
        lines.append(error or _text("mute", target, DAY, None))
        if not error:
            buttons = []
            for row in warns:
                await db.remove_warn(row["id"])
    await bot.send_message(
        cfg.chat_id, "\n".join(filter(None, lines)), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons) if buttons else None,
        reply_parameters=ReplyParameters(message_id=reply_to, allow_sending_without_reply=True) if reply_to else None,
    )
    return None


@router.message(Command("warn", prefix=PREFIXES, ignore_case=True))
async def cmd_warn(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    target, rest, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error or target is None:
        await reply_error(message, error, "Réponds à un message, ou <code>/warn @pseudo [raison]</code>")
        return
    in_group = message.chat.type != ChatType.PRIVATE
    reply = message.reply_to_message if in_group else None
    error = await warn(target, message.from_user, bot, db, cfg, rest.strip() or None, reply.message_id if reply else None)
    if error or not in_group:
        await whisper(message, error or "⚠️ Warn envoyé dans le groupe")
    else:
        await drop(message)


@router.callback_query(F.data.startswith("unwarn:"))
async def on_unwarn(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not await _staff_only(callback, db, cfg):
        return
    row = await db.get_warn(int(callback.data.removeprefix("unwarn:")))
    if row and await _own_case(callback, row["user_id"]):
        return
    if row is None or not await db.remove_warn(row["id"]):
        await callback.answer("❌ Déjà retiré.", show_alert=True)
        return
    await db.add_action("unwarn", row["user_id"], callback.from_user.id, f"annulation du warn #{row['id']}")
    target = await target_from_id(row["user_id"], bot, db, cfg)
    await callback.answer("🗑 Warn retiré")
    await edit(callback, f"<b>{ACTION_LABELS['unwarn']}</b> — {target.mention}")


# --- Boutons des fiches et des alertes ---


@router.callback_query(F.data.startswith("act:"))
async def on_gesture(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not await _staff_only(callback, db, cfg):
        return
    if on_cooldown(callback.data, 5):  # double clic, ou deux modos à la fois : un seul warn
        await callback.answer()
        return
    _, gesture, user_id, message_id = callback.data.split(":")
    staff, target = callback.from_user, await target_from_id(int(user_id), bot, db, cfg)
    error, done = None, GESTURES[gesture][0]
    if gesture == "del":
        try:
            await bot.delete_message(cfg.chat_id, int(message_id))
            done = "🗑 Message supprimé"
        except TelegramAPIError:
            error = "❌ Déjà effacé, ou trop vieux."
    elif gesture == "free":
        error, _ = await sanction("unmute", target, staff, bot, db, cfg)
        if error:
            error, _ = await sanction("unban", target, staff, bot, db, cfg)
        done = "🆓 Libéré"
    elif gesture == "warn":
        error = await warn(target, staff, bot, db, cfg)
    elif gesture != "ok":
        action, duration = ("mute", DAY) if gesture == "mute24" else (gesture, None)
        error, _ = await sanction(action, target, staff, bot, db, cfg, duration)
        done = _text(action, target, duration, None)
    if error:
        await callback.answer(error[:200], show_alert=True)
        return
    await callback.answer()
    if isinstance(callback.message, Message):  # trop vieux : Telegram ne donne plus son contenu
        await edit(callback, f"{callback.message.html_text}\n\n{done} · {Target.from_user(staff).mention}")
