"""L'aide tient sur un écran, /start, et les répliques quand un membre joue au chef."""

from aiogram import Bot, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsAnonymousAdmin, IsMember, is_staff
from ..jokes import quip
from ..univers import CREATIONS, FEUR
from ..utils import PREFIXES, on_cooldown, whisper
from .emojis import menu

router = Router(name="help")

# Commandes de l'équipe (les autres sont publiques)
STAFF_ONLY = (
    "ban", "unban", "deban", "mute", "unmute", "demute", "kick", "warn", "info", "logs",
    "purge", "del", "suppr", "pin", "epingle", "unpin", "desepingle",
    "reglages", "réglages", "settings", "mod", "modo", "promote", "unmod", "unmodo", "demod", "demote",
    "save", "note", "clear", "delnote", "welcome", "bienvenue", "resume", "résumé", "recap", "sondage",
    "backup", "sauvegarde", "restore", "restaurer",
)

MUSIC = (
    "<b>🎵 Musique</b>\n"
    "Écris <code>@{bot} titre</code> <b>sans envoyer</b>, puis touche une musique. Marche dans tous tes chats."
)
MEMBERS = (
    "<b>🔥 Emojis FEUR</b>\n"
    f"/emojis — {len(CREATIONS)} stickers, en deux touches\n"
    "/mega — le mot, en géant\n\n"
    "<b>🎮 Jouer</b>\n"
    "/flocko — ton taux, toutes les 12 h\n"
    "/duel <i>@pseudo</i> — le plus lent se tait 1 min\n"
    "/roulette — une balle, six coups\n"
    "/profil · /top — ta carte et les classements\n\n"
    "<b>🤖 IA</b>\n"
    "/ia <i>question</i> — ou écris « feurbot » dans ta phrase\n"
    "/clash <i>@pseudo</i> — une vanne sur mesure\n"
    "/quoi — ce que tu as raté\n\n"
    f"{MUSIC}\n\n"
    "📌 /notes · 🚨 /report <i>en réponse</i>"
)
STAFF = (
    "\n\n<b>🛡 Équipe</b> — en réponse, ou avec <i>@pseudo</i>\n"
    "/mute · /ban <i>[1h] [raison]</i> — /demute · /deban\n"
    "/warn · /kick <i>[raison]</i> — 3 warns : mute 24 h\n"
    "/info — la fiche · /logs — les sanctions\n"
    "/del · /purge · /pin · /unpin"
)
ADMIN = (
    "\n\n<b>👑 Admin</b>\n"
    "/reglages — tout activer ou couper\n"
    "/mod · /unmod <i>@pseudo</i>\n"
    "/save <i>nom texte</i> · /clear <i>nom</i> — les notes <code>#nom</code>\n"
    "/welcome · /resume · /sondage · /backup"
)

SHOP = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔥 Les emojis FEUR", style="danger", callback_data="emo:menu")]])


async def _help(user_id: int, bot: Bot, cfg: Config, db: Database) -> str:
    text = f"{FEUR}\n\n" + MEMBERS.format(bot=(await bot.me()).username)
    if await is_staff(user_id, cfg, db):
        text += STAFF
    return text + (ADMIN if user_id in cfg.admin_ids else "")


@router.message(CommandStart(), F.chat.type == ChatType.PRIVATE)
async def cmd_start(message: Message, command: CommandObject, bot: Bot, cfg: Config, db: Database) -> None:
    if command.args == "musique":
        await message.answer(MUSIC.format(bot=(await bot.me()).username))
        return
    if command.args == "emojis":
        text, buttons = menu(private=True)
        await message.answer(text, reply_markup=buttons)
        return
    if await is_staff(message.from_user.id, cfg, db):
        await message.answer("🔔 Les alertes arriveront ici.")
    await message.answer(await _help(message.from_user.id, bot, cfg, db), reply_markup=SHOP)


@router.message(Command("help", "aide", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_help(message: Message, bot: Bot, cfg: Config, db: Database) -> None:
    await whisper(message, await _help(message.from_user.id, bot, cfg, db), SHOP)


@router.message(Command(*STAFF_ONLY, prefix=PREFIXES, ignore_case=True), IsAnonymousAdmin())
async def anonymous_admin(message: Message) -> None:
    await message.reply("⚠️ Désactive « Rester anonyme » pour utiliser mes commandes.")


@router.message(Command(*STAFF_ONLY, prefix=PREFIXES, ignore_case=True), F.from_user)
async def not_staff(message: Message, cfg: Config, db: Database) -> None:
    if message.from_user.id in cfg.admin_ids or message.chat.id != cfg.chat_id:
        return
    if on_cooldown(f"taunt:{message.from_user.id}", 60):
        return
    if await db.is_mod(message.from_user.id):
        await whisper(message, "🔒 Réservé aux admins.")
    elif message.ephemeral_message_id:
        await whisper(message, quip("not_admin"))
    else:
        await message.reply(quip("not_admin"))
