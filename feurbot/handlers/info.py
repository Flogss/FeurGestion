from html import escape

from aiogram import Bot, Router
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..config import Config
from ..db import Database, full_name
from ..filters import IsStaff, is_staff
from ..targets import Target, reply_error, resolve_target
from ..utils import (
    ACTION_LABELS,
    PREFIXES,
    expandable,
    format_date,
    format_duration,
    mention,
    shorten,
    whisper,
)
from .moderation import gestures

router = Router(name="info")


def describe_status(member, cfg: Config) -> str:
    status = member.status
    if status == ChatMemberStatus.CREATOR:
        return "👑 Créateur"
    if status == ChatMemberStatus.ADMINISTRATOR:
        return "🛡 Admin"
    if status == ChatMemberStatus.MEMBER:
        return "✅ Membre"
    if status == ChatMemberStatus.LEFT:
        return "👢 Parti"

    until = member.until_date
    end = "" if until is None or until.timestamp() <= 0 else f" jusqu'au {format_date(until, cfg)}"
    if status == ChatMemberStatus.KICKED:
        return f"⛔️ Banni{end}"
    text = ("🔇 Mute" if not member.can_send_messages else "⚠️ Restreint") + end
    if not member.is_member:
        text += ", parti"
    return text


async def _admin_names(db: Database, rows) -> dict[int, str]:
    names = {}
    for admin_id in {row["admin_id"] for row in rows if row["admin_id"]}:
        user = await db.get_user(admin_id)
        names[admin_id] = full_name(user["first_name"], user["last_name"]) if user else str(admin_id)
    return names


def _entry(row, cfg: Config, admins: dict[int, str], who: str = "") -> str:
    parts = [f"{ACTION_LABELS.get(row['action'], row['action'])} {who}".strip()]
    if row["action"] in ("ban", "mute"):
        parts.append(format_duration(row["duration"]))
    if row["reason"]:
        parts.append(escape(shorten(row["reason"], 40)))
    if row["proof"] and not who:  # sur la fiche : ce que la personne avait écrit
        parts.append(f"« {escape(shorten(row['proof'], 60))} »")
    if row["admin_id"] and row["admin_id"] != row["user_id"]:
        parts.append(escape(admins.get(row["admin_id"], str(row["admin_id"]))))
    return " · ".join([*parts, format_date(row["created_at"], cfg)])


def _periods(names, key: str) -> list[list]:
    """Regroupe l'historique en périodes [valeur, début, fin] (fin = None : valeur actuelle)."""
    periods = []
    for row in names:
        if periods and periods[-1][0] == row[key]:
            continue
        if periods:
            periods[-1][2] = row["seen_at"]
        periods.append([row[key], row["seen_at"], None])
    return periods


def _former(periods, render, cfg: Config) -> str:
    """Les anciennes valeurs, la plus récente d'abord, et quand chacune a disparu."""
    return ", ".join(f"{render(value)} ({format_date(end, cfg)})" for value, _, end in reversed(periods[:-1]))


@router.message(Command("info", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_info(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    target, _, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error:
        await reply_error(message, error)
        return
    if target is None:
        target = Target.from_user(message.from_user)

    status = "❓ Inconnu"
    is_bot = False
    try:
        member = await bot.get_chat_member(cfg.chat_id, target.id)
        target = Target.from_user(member.user)
        is_bot = member.user.is_bot
        status = describe_status(member, cfg)
        await db.track_user(member.user, active=False)
    except TelegramAPIError:
        pass

    row = await db.get_user(target.id)
    counts = await db.action_counts(target.id)
    warns = len(await db.user_warns(target.id))
    history = await db.user_actions(target.id, 10)
    names = await db.name_history(target.id)
    last_join = await db.last_action(target.id, "join")
    admins = await _admin_names(db, history)

    age = "🕵️ Compte récent" if db.is_recent(target.id) else None
    role = "👑 Admin du bot" if target.id in cfg.admin_ids else "🛡 Modo" if await db.is_mod(target.id) else None
    pseudo = f"@{escape(target.username)}" if target.username else None
    past = (("⛔️", counts.get("ban")), ("🔇", counts.get("mute")), ("👢", counts.get("kick")), ("⚠️", warns))
    summary = [
        (f"<b>👤 {target.mention}</b>", pseudo, f"<code>{target.id}</code>"),
        ("🤖 Bot" if is_bot else None, role, status, age),
        (f"💬 {row['message_count']}", f"vu {format_date(row['last_seen'], cfg)}" if row["last_seen"] else None) if row else (),
        [f"{face} {n}" for face, n in past if n],
    ]
    # Le reste est replié : l'arrivée, les sanctions, les anciens pseudos et noms
    details = [f"📥 {format_date(last_join['created_at'], cfg)}"] if last_join else []
    details += [_entry(entry, cfg, admins) for entry in history if entry["action"] != "join"]
    details += filter(None, (
        _former(_periods(names, "username"), lambda name: f"@{escape(name)}" if name else "sans pseudo", cfg),
        _former(_periods(names, "full_name"), escape, cfg),
    ))
    text = "\n".join(filter(None, (" · ".join(filter(None, parts)) for parts in summary)))

    keyboard = None
    if target.id != bot.id and not await is_staff(target.id, cfg, db):
        keyboard = gestures(target.id, ("warn", "mute24"), ("mute", "ban"), ("free",))
    await whisper(message, text + ("\n" + expandable(details) if details else ""), keyboard)


@router.message(Command("logs", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_logs(message: Message, command: CommandObject, db: Database, cfg: Config) -> None:
    arg = (command.args or "").strip()
    limit = max(1, min(int(arg), 100)) if arg.isdigit() else 8
    rows = await db.recent_sanctions(limit)
    if not rows:
        await whisper(message, "🛡 Aucune sanction.")
        return

    admins = await _admin_names(db, rows)
    lines = []
    for row in rows:
        who = mention(row["user_id"], full_name(row["first_name"], row["last_name"]) if row["first_name"] else str(row["user_id"]))
        lines.append(_entry(row, cfg, admins, f"{who} <code>{row['user_id']}</code>"))
    await whisper(message, "<b>🛡 Sanctions</b>\n" + expandable(lines))
