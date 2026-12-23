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
    explain,
    format_date,
    format_duration,
    in_chat,
    message_link,
    notify_staff,
    on_cooldown,
    said,
    send_log,
    split_duration,
    whisper,
    whisper_to,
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
MOD_LIMIT = 8  # personnes qu'un modo peut sortir en dix minutes : au-delà, c'est peut-être son compte qu'on lui a volé
REASONS = {"spam": "Spam", "insultes": "Insultes", "pub": "Pub", "troll": "Provocation", "choquant": "Contenu choquant"}
LESSONS = 200  # messages que l'équipe a jugés être de la pub, et que le videur reconnaîtra seul

silenced: dict[int, float] = {}  # tout juste muté ou banni : on efface ses messages déjà en route (antiflood.check)
_undone: set[int] = set()  # sanctions déjà annulées : un double clic ne compte qu'une fois
_cards: dict[tuple[int, int], tuple[str, list]] = {}  # (personne, message) -> le texte de l'alerte, et chez qui elle est affichée
suspects: dict[int, str] = {}  # personne -> le message que l'équipe doit juger (videur)
witnesses: dict[int, set[int]] = {}  # message -> ceux qui l'ont signalé (tools.report)

# Gestes des fiches (/info) et des alertes (/report, videur) : libellé, couleur du bouton
GESTURES = {
    "mute24": ("🔇 Mute 24 h", None),
    "mute": ("🔇 Mute", None),
    "ban": ("⛔️ Bannir", "danger"),
    "warn": ("⚠️ Warn", None),
    "free": ("🆓 Libérer", "success"),
    "trust": ("✅ C'est bon", "success"),
    "del": ("🗑 Supprimer", None),
    "ok": ("✅ Ignorer", "success"),
    "refuse": ("❌ Refuser", None),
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


async def alert(
    text: str, user_id: int, message_id: int, buttons: tuple[tuple[str, ...], ...], bot: Bot, db: Database, cfg: Config, evidence: bool = False,
) -> None:
    """Une carte à trancher chez chaque membre de l'équipe. Le premier qui répond la ferme chez tous les autres."""
    keyboard = gestures(user_id, *buttons, message_id=message_id)
    cards = await notify_staff(bot, cfg, db, text, keyboard, (cfg.chat_id, message_id) if evidence else None)
    if len(_cards) > 300:
        _cards.clear()  # shortcut: les vieilles cartes ne se ferment plus que chez celui qui répond
    _cards[user_id, message_id] = (text, cards)


async def rewrite_cards(user_id: int, message_id: int, add: str, buttons: tuple[tuple[str, ...], ...], bot: Bot) -> bool:
    """Complète une alerte partout où elle est affichée. False si on ne sait plus où."""
    text, cards = _cards.get((user_id, message_id), ("", []))
    for chat_id, card_id in cards:
        try:
            await bot.edit_message_text(
                f"{text}\n{add}", chat_id=chat_id, message_id=card_id,
                reply_markup=gestures(user_id, *buttons, message_id=message_id) if buttons else None,
            )
        except TelegramAPIError as exc:
            log.info("Alerte non mise à jour chez %s : %s", chat_id, exc)
    return bool(cards)


def appeal(action_id: int) -> InlineKeyboardMarkup:
    """Sous une sanction automatique : de quoi dire à l'équipe que le bot s'est trompé."""
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💬 C'est une erreur", callback_data=f"appel:{action_id}")]])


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
    duration: int | None = None, reason: str | None = None, evidence: int | None = None, proof: str | None = None,
) -> tuple[str | None, int]:
    """Vérifie, applique, enregistre et prévient les logs. Retourne (erreur ou None, numéro de la sanction).

    `evidence` : message visé, transféré dans les logs (donc avant qu'on l'efface). `proof` : ce qu'il disait, gardé avec la sanction.
    """
    problem = await check_target(action, target, staff.id, bot, cfg, db)
    if problem:
        return problem, 0
    if action in ("ban", "kick") and staff.id not in cfg.admin_ids and await db.deeds(staff.id, 600) >= MOD_LIMIT:
        if not on_cooldown(f"excès:{staff.id}", 3600):
            log.warning("%s a sorti %s personnes en dix minutes : bloqué", staff.id, MOD_LIMIT)
            await send_log(
                bot, cfg, f"🚨 {Target.from_user(staff).label} vient de sortir {MOD_LIMIT} personnes en dix minutes. J'ai bloqué la suite.\n"
                f"Compte volé ? <code>/unmod {staff.id}</code>",
            )
        return "❌ Trop de monde dehors d'un coup. Demande à un admin.", 0
    until = int(time.time()) + duration if duration else None
    try:
        await apply_sanction(action, target.id, until, bot, cfg)
    except TelegramAPIError as exc:
        log.warning("%s de %s refusé : %s", action, target.id, exc)
        return explain(exc), 0
    log.info("%s %s par %s (durée=%s, raison=%s)", action, target.id, staff.id, duration, reason)
    action_id = await db.add_action(action, target.id, staff.id, reason, duration, until, proof)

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
        action, target, message.from_user, bot, db, cfg, duration, reason, reply.message_id if reply else None,
        said(reply) if reply and reply.from_user and reply.from_user.id == target.id else None,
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
    notice = await bot.send_message(
        message.chat.id, f"{_text(action, target, duration, reason)}\n<i>{quip(action)}</i>",
        reply_markup=undo_keyboard(action_id, action) if action in UNDO else None,
    )
    if action in PUNISHMENTS and not reason:
        buttons = [InlineKeyboardButton(text=label, callback_data=f"why:{action_id}:{notice.message_id}:{key}") for key, label in REASONS.items()]
        await whisper(message, "✏️ Pour quelle raison ?", InlineKeyboardMarkup(inline_keyboard=[buttons[:3], buttons[3:]]))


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
        await callback.answer(explain(exc)[:200], show_alert=True)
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


@router.callback_query(F.data.startswith("why:"))
async def on_reason(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    """La raison d'un toucher, juste après une sanction qui n'en avait pas."""
    if not await _staff_only(callback, db, cfg):
        return
    _, action_id, notice_id, key = callback.data.split(":")
    row = await db.get_action(int(action_id))
    await callback.answer()
    if row is None:
        return
    reason, target = REASONS[key], await target_from_id(row["user_id"], bot, db, cfg)
    await db.set_reason(row["id"], reason)
    await edit(callback, f"✏️ {reason}")
    if row["id"] in _undone:
        return
    try:
        await bot.edit_message_text(
            _text(row["action"], target, row["duration"], reason), chat_id=callback.message.chat.id, message_id=int(notice_id),
            reply_markup=undo_keyboard(row["id"], row["action"]) if row["action"] in UNDO else None,
        )
    except TelegramAPIError as exc:
        log.info("Annonce de la sanction non complétée : %s", exc)
    await send_log(bot, cfg, f"#{row['action'].upper()} #id{row['user_id']}\n✏️ {reason}")


@router.callback_query(F.data.startswith("appel:"))
async def on_appeal(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    """« C'est une erreur » : la personne sanctionnée par le bot seul demande à l'équipe de regarder. Une fois par sanction."""
    row = await db.get_action(int(callback.data.removeprefix("appel:")))
    if row is None or row["user_id"] != callback.from_user.id:
        await callback.answer()
        return
    if on_cooldown(f"appel:{row['id']}", DAY):
        await callback.answer("C'est déjà transmis. L'équipe regarde.", show_alert=True)
        return
    proof = f"\n<blockquote>{escape(row['proof'])}</blockquote>" if row["proof"] else ""
    await alert(
        f"<b>💬 Il conteste sa sanction</b>\n👤 {Target.from_user(callback.from_user).label}\n"
        f"{ACTION_LABELS[row['action']]} · {format_duration(row['duration'])} · {escape(row['reason'] or 'sans raison')}{proof}",
        row["user_id"], 0, (("free", "refuse"),), bot, db, cfg,
    )
    await callback.answer("Transmis à l'équipe. Elle te répondra ici.", show_alert=True)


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


async def _erase(message_id: int, bot: Bot, cfg: Config) -> bool:
    try:
        return await bot.delete_message(cfg.chat_id, message_id)
    except TelegramAPIError:
        return False


@router.callback_query(F.data.startswith("act:"))
async def on_gesture(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not await _staff_only(callback, db, cfg):
        return
    if on_cooldown(callback.data, 5):  # double clic, ou deux modos à la fois : un seul warn
        await callback.answer()
        return
    _, gesture, *ids = callback.data.split(":")
    user_id, message_id = map(int, ids)
    staff, target = callback.from_user, await target_from_id(user_id, bot, db, cfg)
    error, done, punished = None, GESTURES[gesture][0], gesture in ("mute24", "mute", "ban", "warn", "del")
    if gesture == "del":
        done = "🗑 Message supprimé"
        if not await _erase(message_id, bot, cfg):
            error = "❌ Déjà effacé, ou trop vieux."
    elif gesture == "free":
        error, _ = await sanction("unmute", target, staff, bot, db, cfg)
        if error:
            error, _ = await sanction("unban", target, staff, bot, db, cfg)
        done = "🆓 Libéré"
    elif gesture == "warn":
        error = await warn(target, staff, bot, db, cfg)
    elif punished:
        action, duration = ("mute", DAY) if gesture == "mute24" else (gesture, None)
        proof = suspects.get(user_id) or (await db.said_in(message_id) if message_id else None)
        error, _ = await sanction(action, target, staff, bot, db, cfg, duration, proof=proof)
        done = _text(action, target, duration, None)
    if error:
        await callback.answer(error[:200], show_alert=True)
        return
    await callback.answer()
    if punished and message_id and gesture != "del":
        await _erase(message_id, bot, cfg)  # le message en cause part avec la sanction
    await _follow_up(gesture, punished, user_id, message_id, staff, bot, db, cfg)
    outcome = f"\n{done} · {Target.from_user(staff).mention}"
    if await rewrite_cards(user_id, message_id, outcome, (), bot):
        del _cards[user_id, message_id]
    elif isinstance(callback.message, Message):  # trop vieux : Telegram ne donne plus son contenu
        await edit(callback, f"{callback.message.html_text}\n{outcome}")


async def _follow_up(
    gesture: str, punished: bool, user_id: int, message_id: int, staff: User, bot: Bot, db: Database, cfg: Config,
) -> None:
    """Ce que la décision de l'équipe apprend au videur, et ce qu'on répond à ceux qui l'attendaient."""
    doubtful = suspects.pop(user_id, None)
    if doubtful and punished:
        await db.set_setting("pubs", [*await db.get_setting("pubs", []), doubtful][-LESSONS:])
    if gesture == "trust" or (doubtful and gesture == "free"):
        await db.add_action("trust", user_id, staff.id)
    if gesture == "trust":
        await whisper_to(bot, cfg.chat_id, user_id, "✅ L'équipe a vérifié : tout est bon. Tu peux écrire normalement.")
    elif gesture == "refuse":
        await whisper_to(bot, cfg.chat_id, user_id, "💬 L'équipe a regardé. La sanction reste.")
    for witness in witnesses.pop(message_id, ()):
        await whisper_to(
            bot, cfg.chat_id, witness, "🚨 Ton signalement : l'équipe a agi. Merci." if punished else "🚨 Ton signalement : l'équipe a regardé, rien de grave."
        )
