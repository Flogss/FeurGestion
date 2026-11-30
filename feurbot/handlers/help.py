"""Aide à boutons, /start, et répliques quand un non-admin joue au chef."""

import re
from html import escape

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsAnonymousAdmin, IsMember
from ..jokes import quip
from ..utils import PREFIXES, on_cooldown

router = Router(name="help")

# Commandes réservées aux admins (les autres sont publiques)
ADMIN_ONLY = (
    "ban", "unban", "deban", "mute", "unmute", "demute", "kick",
    "warn", "unwarn", "rmwarn", "resetwarns", "warnlimit", "warnaction",
    "info", "logs", "sangmata", "welcome", "bienvenue",
    "save", "note", "clear", "delnote", "filter", "filtre", "stop", "delfilter", "setrules", "setregles",
    "lock", "verrou", "unlock", "deverrou", "locks", "verrous",
    "purge", "del", "suppr", "pin", "epingle", "unpin", "desepingle", "feur",
    "mod", "modo", "promote", "unmod", "unmodo", "demod", "demote", "jeux", "delcitation", "uncite",
    "backup", "sauvegarde", "restore", "restaurer", "antiflood", "flood", "resume", "résumé", "recap",
)

ALL, STAFF, ADMIN = "all", "staff", "admin"

# Clé -> (bouton, public, texte). Les /commandes sont cliquables dans Telegram.
SECTIONS = {
    "jeux": (
        "🎮 Jeux",
        ALL,
        "<b>🎮 Jeux</b>\n"
        "/flocko — ton taux de flocko <i>(toutes les 12 h)</i>\n"
        "/topflocko — le classement\n"
        "/roulette — 1 chance sur 6 : <b>1 min de mute</b>\n"
        "/duel <i>@pseudo</i> — le perdant prend <b>1 min de mute</b>\n"
        "/motinterdit — le mot secret du jour 💥\n"
        "/feurboard — les victimes du feur",
    ),
    "fun": (
        "🎉 Fun",
        ALL,
        "<b>🎉 Fun</b>\n"
        "/blague · /couple · /elu · /quoi\n"
        "/love <i>@a @b</i> · /qi · /hack · /clash <i>@pseudo</i>\n"
        "/moqueur — en réponse, en mOdE mOqUeUr\n"
        "/boule <i>question</i> — la boule magique\n"
        "/pileouface · /de · /dard · /slot · /foot · /basket · /bowling\n"
        "<i>quoi → <b>feur</b>, oui → stiti, non → bril…</i>",
    ),
    "memoire": (
        "🔖 Mémoire",
        ALL,
        "<b>🔖 Mémoire</b>\n"
        "/citer — en réponse : au <b>livre d'or</b>\n"
        "/citation <i>[@pseudo|n°]</i> — une perle\n"
        "/top — les bavards de la semaine\n"
        "/anniv <i>JJ/MM</i> · /anniversaires",
    ),
    "ia": (
        "🖥 IA",
        ALL,
        "<b>🖥 IA</b>\n"
        "/ia <i>question</i> — ou en réponse à un message\n"
        "Réponds à l'IA pour continuer.\n"
        "📣 Résumé drôle chaque soir à <b>23 h</b>\n"
        "👑 /resume <i>[on|off]</i> · /ia <i>on|off</i>",
    ),
    "musique": (
        "🎵 Musique",
        ALL,
        "<b>🎵 Musique</b> — partout\n"
        "Tape <code>@feurzizibot titre</code> <b>sans Entrée</b>, puis touche une musique : "
        "extrait de <b>30 s</b> avec sa pochette.",
    ),
    "pratique": (
        "🗣 Pratique",
        ALL,
        "<b>🗣 Pratique</b>\n"
        "/rules · /notes · /mods · /warns · /id · /ping\n"
        "/afk <i>[raison]</i> — t'absenter <i>(ou « brb »)</i>\n"
        "/report — en réponse : prévenir les admins",
    ),
    "moderation": (
        "⛔️ Modération",
        STAFF,
        "<b>⛔️ Modération</b> — en réponse, ou <i>@pseudo</i> / ID\n"
        "/ban · /mute <i>[durée] [raison]</i> — sans durée : <b>définitif</b>\n"
        "/deban · /demute · /kick <i>[raison]</i>\n"
        "Durées : <code>30s</code> <code>10m</code> <code>1h</code> <code>1j</code> <code>1w</code> · <code>1h30m</code>",
    ),
    "warns": (
        "⚠️ Warns",
        STAFF,
        "<b>⚠️ Warns</b> — en réponse, ou <i>@pseudo</i> / ID\n"
        "/warn <i>[raison]</i> · /unwarn · /resetwarns · /warns\n"
        "👑 /warnlimit <i>3</i> · /warnaction <i>mute|ban|kick</i>\n"
        "<i>À la limite : <b>sanction automatique</b>.</i>",
    ),
    "outils": (
        "🔎 Infos & outils",
        STAFF,
        "<b>🔎 Outils</b>\n"
        "/info <i>[@pseudo|ID]</i> — la fiche\n"
        "/logs <i>[nombre]</i> — dernières sanctions\n"
        "/purge · /del — en réponse : effacer\n"
        "/pin <i>[silence]</i> · /unpin · /delcitation <i>n°</i>",
    ),
    "notes": (
        "✏️ Notes & filtres",
        ADMIN,
        "<b>✏️ Notes et filtres</b>\n"
        "/save <i>nom texte</i> · /clear <i>nom</i>\n"
        "/filter <i>mot réponse</i> · /filters · /stop <i>mot</i>\n"
        "/setrules <i>texte</i>\n"
        "Variables : <code>{mention}</code> <code>{name}</code> <code>{username}</code> <code>{id}</code> "
        "<code>{chat}</code> <code>{count}</code>",
    ),
    "bienvenue": (
        "✨ Bienvenue",
        ADMIN,
        "<b>✨ Bienvenue</b> — une variante au hasard\n"
        "/welcome — aperçu · <i>list · add · del n° · on|off · reset</i>\n"
        "Média : photo ou GIF avec la légende <i>/welcome</i> · <i>/welcome nomedia</i>\n"
        "<i>Relié au site : textes et boutons dans <b>son admin</b>.</i>",
    ),
    "verrous": (
        "🔒 Verrous",
        ADMIN,
        "<b>🔒 Verrous</b> — /lock · /unlock <i>type</i> · /locks\n"
        "<code>liens</code> · <code>transferts</code> — <b>supprimés</b>\n"
        "<code>medias</code> · <code>stickers</code> · <code>sondages</code> · <code>apercus</code> · "
        "<code>tout</code> — droits coupés\n"
        "/antiflood <i>doux|normal|strict|off</i>",
    ),
    "modos": (
        "🛡 Modos",
        ADMIN,
        "<b>🛡 Modos</b>\n"
        "/mod <i>@pseudo</i> · /unmod · /mods\n"
        "Un modo sanctionne et nettoie, mais <b>ne configure rien</b> et ne touche ni aux admins ni aux autres modos.",
    ),
    "reglages": (
        "⚙️ Réglages",
        ADMIN,
        "<b>⚙️ Réglages</b> — <i>on</i> / <i>off</i>\n"
        "/feur · /jeux · /motinterdit · /sangmata\n"
        "/warnlimit · /warnaction\n"
        "/backup — sauvegarde en privé <i>(auto à 4 h)</i> · /restore",
    ),
}
MUSIC_HELP = SECTIONS["musique"][2]
AUDIENCES = {ALL: (ALL,), STAFF: (ALL, STAFF), ADMIN: (ALL, STAFF, ADMIN)}
ROLES = {ALL: "🙂 membre", STAFF: "🛡 modo", ADMIN: "👑 admin du bot"}


async def _role(user_id: int, cfg: Config, db: Database) -> str:
    if user_id in cfg.admin_ids:
        return ADMIN
    return STAFF if await db.is_mod(user_id) else ALL


def _visible(role: str) -> list[str]:
    return [key for key, (_, audience, _) in SECTIONS.items() if audience in AUDIENCES[role]]


def _menu(role: str) -> tuple[str, InlineKeyboardMarkup]:
    text = f"<b>🖥 FeurBot</b> · {ROLES[role]}"
    if role != ALL:
        text += " · 👑 = admins"
    buttons = [InlineKeyboardButton(text=SECTIONS[key][0], callback_data=f"help:{key}") for key in _visible(role)]
    return text, InlineKeyboardMarkup(inline_keyboard=[buttons[i : i + 2] for i in range(0, len(buttons), 2)])


def _search(command: str, role: str) -> list[str]:
    token = re.compile(rf"(?<![\w/])/{re.escape(command)}(?!\w)", re.I)
    return [
        line
        for key in _visible(role)
        for line in SECTIONS[key][2].split("\n")[1:]
        if token.search(line)
    ]


BACK = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Retour au menu", callback_data="help:menu")]])


async def send_help(message: Message, cfg: Config, db: Database) -> None:
    role = await _role(message.from_user.id, cfg, db)
    text, keyboard = _menu(role)
    await message.answer(text, reply_markup=keyboard)


@router.message(CommandStart(), F.chat.type == ChatType.PRIVATE)
async def cmd_start(message: Message, command: CommandObject, cfg: Config, db: Database) -> None:
    if command.args == "musique":
        await message.answer(MUSIC_HELP)
        return
    if message.from_user.id in cfg.admin_ids:
        await message.answer("✅ Logs activés ici.")
    await send_help(message, cfg, db)


@router.message(Command("help", "aide", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_help(message: Message, command: CommandObject, cfg: Config, db: Database) -> None:
    wanted = (command.args or "").strip().lstrip("./!").split("@")[0].lower()
    if not wanted:
        await send_help(message, cfg, db)
        return
    lines = _search(wanted, await _role(message.from_user.id, cfg, db))
    if lines:
        await message.reply(f"🔎 <b>Aide pour /{escape(wanted)}</b>\n" + "\n".join(lines))
    else:
        await message.reply(f"❓ /{escape(wanted)} inconnue.")


@router.callback_query(F.data.startswith("help:"))
async def on_help(callback: CallbackQuery, cfg: Config, db: Database) -> None:
    key = callback.data.removeprefix("help:")
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    role = await _role(callback.from_user.id, cfg, db)
    if key == "menu":
        text, keyboard = _menu(role)
        await callback.message.edit_text(text, reply_markup=keyboard)
    elif key in SECTIONS:
        if key not in _visible(role):
            await callback.answer("🔒 Cette rubrique est réservée à l'équipe. Joli essai.", show_alert=True)
            return
        await callback.message.edit_text(SECTIONS[key][2], reply_markup=BACK)
    await callback.answer()


@router.message(Command(*ADMIN_ONLY, prefix=PREFIXES, ignore_case=True), IsAnonymousAdmin())
async def anonymous_admin(message: Message) -> None:
    await message.reply(
        "⚠️ Désactive « Rester anonyme » pour utiliser mes commandes."
    )


@router.message(Command(*ADMIN_ONLY, prefix=PREFIXES, ignore_case=True), F.from_user)
async def not_admin(message: Message, cfg: Config, db: Database) -> None:
    if message.from_user.id in cfg.admin_ids or message.chat.id != cfg.chat_id:
        return
    if on_cooldown(f"taunt:{message.from_user.id}", 60):
        return
    if await db.is_mod(message.from_user.id):
        await message.reply("🔒 Réservé aux admins.")
    else:
        await message.reply(quip("not_admin"))
