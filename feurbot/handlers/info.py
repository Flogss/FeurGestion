from html import escape

from aiogram import Bot, Router
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..config import Config
from ..db import Database, full_name
from ..filters import IsAdmin, IsStaff
from ..targets import Target, reply_error, resolve_target
from ..utils import (
    ACTION_LABELS,
    PREFIXES,
    expandable,
    format_date,
    format_duration,
    mention,
    shorten,
)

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
        return "🏠 Pas dans le groupe"

    until = member.until_date
    end = " définitivement" if until is None or until.timestamp() <= 0 else f" jusqu'au {format_date(until, cfg)}"
    if status == ChatMemberStatus.KICKED:
        return f"⛔️ Banni{end}"
    text = ("🤫 Mute" if not member.can_send_messages else "⚠️ Restreint") + end
    if not member.is_member:
        text += " (pas dans le groupe)"
    return text


async def _admin_names(db: Database, rows) -> dict[int, str]:
    names = {}
    for admin_id in {row["admin_id"] for row in rows if row["admin_id"]}:
        user = await db.get_user(admin_id)
        names[admin_id] = full_name(user["first_name"], user["last_name"]) if user else str(admin_id)
    return names


def _entry(row, cfg: Config, admins: dict[int, str]) -> list[str]:
    parts = [format_date(row["created_at"], cfg), ACTION_LABELS.get(row["action"], row["action"])]
    if row["action"] in ("ban", "mute"):
        parts.append(format_duration(row["duration"]))
    if row["reason"]:
        parts.append(escape(shorten(row["reason"])))
    by = row["admin_id"]
    if by and by != row["user_id"]:
        parts.append(f"par {escape(admins.get(by, str(by)))}")
    return parts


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


def _period_lines(periods, render, cfg: Config) -> list[str]:
    lines = []
    for value, start, end in reversed(periods):
        when = (
            f"actuel, vu depuis le {format_date(start, cfg)}"
            if end is None
            else f"du {format_date(start, cfg)} au {format_date(end, cfg)}"
        )
        lines.append(f"• {render(value)} — {when}")
    return lines


@router.message(Command("info", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_info(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    target, _, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error:
        await reply_error(message, error)
        return
    if target is None:
        target = Target.from_user(message.from_user)

    status = "❔ Inconnu"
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

    # 4 lignes visibles ; le détail (historique, pseudos) reste replié sous « Afficher plus ».
    role = "👑 Admin du bot" if target.id in cfg.admin_ids else "🛡 Modo" if await db.is_mod(target.id) else None
    pseudo = f"@{escape(target.username)}" if target.username else "sans pseudo"
    summary = [
        f"<b>🙂 {target.mention}</b> · {pseudo} · <code>{target.id}</code>",
        " · ".join(part for part in ("🖥 Bot" if is_bot else None, role, status) if part),
        f"💬 Messages : <b>{row['message_count'] if row else 0}</b> · dernier : {format_date(row['last_seen'], cfg) if row else '—'}",
        f"⛔️ Bans : <b>{counts.get('ban', 0)}</b> · 🤫 Mutes : <b>{counts.get('mute', 0)}</b> · "
        f"🚫 Kicks : <b>{counts.get('kick', 0)}</b> · ⚠️ Warns : <b>{warns}</b>",
    ]
    details = [
        f"Vu la 1re fois : {format_date(row['first_seen'], cfg) if row else '—'}",
        f"Dernière arrivée : {format_date(last_join['created_at'], cfg) if last_join else '—'}",
        f"Warns reçus au total : {counts.get('warn', 0)}",
    ]
    if history:
        details += ["", "<b>⌛ Historique</b>"]
        details += ["• " + " — ".join(_entry(entry, cfg, admins)) for entry in history]
    if names:
        details += ["", "<b>✏️ Historique des pseudos</b>"]
        details += _period_lines(
            _periods(names, "username"), lambda u: f"@{escape(u)}" if u else "<i>sans pseudo</i>", cfg
        )
        name_periods = _periods(names, "full_name")
        if len(name_periods) > 1:
            details += ["", "<b>🚫 Historique des noms</b>"]
            details += _period_lines(name_periods, escape, cfg)

    await message.reply("\n".join(summary) + "\n" + expandable(details))


@router.message(Command("logs", prefix=PREFIXES, ignore_case=True), IsStaff())
async def cmd_logs(message: Message, command: CommandObject, db: Database, cfg: Config) -> None:
    arg = (command.args or "").strip()
    limit = max(1, min(int(arg), 100)) if arg.isdigit() else 15
    rows = await db.recent_sanctions(limit)
    if not rows:
        await message.reply("✉️ Aucune sanction.")
        return

    admins = await _admin_names(db, rows)
    lines = []
    for row in rows:
        who = mention(row["user_id"], full_name(row["first_name"], row["last_name"]) if row["first_name"] else str(row["user_id"]))
        entry = _entry(row, cfg, admins)
        entry.insert(2, f"{who} (<code>{row['user_id']}</code>)")
        lines.append("• " + " — ".join(entry))
    await message.reply(f"<b>🔖 Dernières sanctions</b> · {len(rows)}\n" + expandable(lines))


@router.message(Command("sangmata", prefix=PREFIXES, ignore_case=True), IsAdmin())
async def cmd_sangmata(message: Message, command: CommandObject, db: Database) -> None:
    arg = (command.args or "").strip().lower()
    if arg in ("on", "off"):
        await db.set_setting("sangmata", arg == "on")
        await message.reply(
            "🔍 Annonces de pseudo activées" if arg == "on" else "🤫 Annonces de pseudo désactivées"
        )
        return
    state = "activées ✅" if await db.get_setting("sangmata", False) else "désactivées ⛔️"
    await message.reply(
        f"🔍 Annonces de pseudo : {state}"
    )
