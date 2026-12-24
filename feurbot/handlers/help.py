"""Le menu : /start, /help et /menu ouvrent la même page, des boutons mènent au reste."""

from aiogram import Bot, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsAnonymousAdmin, IsMember, is_staff
from ..jokes import quip
from ..univers import CREATIONS, FEUR
from ..utils import PREFIXES, edit, on_cooldown, whisper
from .emojis import menu as shop

router = Router(name="help")

# Commandes de l'équipe (les autres sont publiques)
STAFF_ONLY = (
    "ban", "unban", "deban", "mute", "unmute", "demute", "kick", "warn", "info", "logs",
    "purge", "del", "suppr", "pin", "epingle", "unpin", "desepingle",
    "reglages", "réglages", "settings", "mod", "modo", "promote", "unmod", "unmodo", "demod", "demote",
    "save", "note", "clear", "delnote", "welcome", "bienvenue", "resume", "résumé", "recap", "sondage", "quiz",
    "palmares", "palmarès", "replique", "réplique", "repliques", "répliques",
    "backup", "sauvegarde", "restore", "restaurer",
)

MUSIC = "🎵 Écris <code>@{bot} titre</code>, puis touche une musique."
# page -> (titre, visage du bouton, texte, boutons en plus)
PAGES = {
    "jouer": ("Jouer", "bonk", (
        "<b>feur</b> — après un « quoi », avant moi\n"
        "/code — quatre personnages à trouver\n"
        "/duel — le plus rapide gagne\n"
        "/roulette — une balle, six coups\n"
        "/proces — juger un message\n"
        "/imposteur — dès trois joueurs\n"
        "/flocko — ton taux, toutes les 12 h"
    ), (("Le code du jour", "code:jouer"),)),
    "univers": ("Univers FEUR", "feur", (
        "/collection — tes personnages\n"
        "/donner — offrir un double\n"
        f"/emojis — {len(CREATIONS)} stickers\n"
        "/mega — le mot, en géant"
    ), (("Ma collection", "col:voir"), ("Les stickers", "emo:menu"))),
    "moi": ("Moi", "star", (
        "/profil — ta carte\n"
        "/top — les classements"
    ), (("Ma carte", "profil:moi"), ("Mes succès", "col:succes"))),
    "ia": ("Me parler", "nerd", (
        "Écris « feurbot », ou réponds-moi.\n\n"
        "/clash — une vanne sur quelqu'un\n"
        "/quoi — ce que tu as raté"
    ), ()),
    "groupe": ("Le groupe", "coeur", (
        "/souvenir — ce qui a fait réagir\n"
        "/report — prévenir l'équipe\n"
        f"/notes — les notes\n\n{MUSIC}"
    ), (("Un souvenir", "mem:autre:0"), ("Mes données", "mem:moi"))),
}
STAFF = (
    "<b>🛡 Équipe</b>\n\n"
    "/mute · /ban <i>[1h] [raison]</i>\n"
    "/demute · /deban\n"
    "/warn · /kick <i>[raison]</i>\n"
    "/info · /logs\n"
    "/del · /purge · /pin · /unpin\n"
    "/replique — garder une phrase"
)
ADMIN = (
    "\n\n<b>👑 Admin</b>\n\n"
    "/reglages · /welcome · /backup\n"
    "/mod · /unmod\n"
    "/save <i>nom texte</i> · /clear <i>nom</i>\n"
    "/resume · /sondage · /quiz · /palmares"
)


def _button(text: str, data: str, face: str | None = None, **style) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, icon_custom_emoji_id=CREATIONS[face]["emoji"] if face else None, callback_data=data, **style)


async def _home(user_id: int, cfg: Config, db: Database) -> tuple[str, InlineKeyboardMarkup]:
    pages = [_button(title, f"menu:{page}", face) for page, (title, face, *_) in PAGES.items()]
    rows = [pages[i : i + 2] for i in range(0, len(pages), 2)]
    if await is_staff(user_id, cfg, db):
        rows.append([_button("🛡 Équipe", "menu:equipe")])
    if user_id in cfg.admin_ids:
        rows[-1].append(_button("⚙️ Réglages", "set:accueil"))
    return FEUR, InlineKeyboardMarkup(inline_keyboard=rows)


async def _page(page: str, user_id: int, bot: Bot, cfg: Config, db: Database) -> tuple[str, InlineKeyboardMarkup]:
    back = [_button("Retour", "menu:accueil")]
    if page == "equipe" and await is_staff(user_id, cfg, db):
        return STAFF + (ADMIN if user_id in cfg.admin_ids else ""), InlineKeyboardMarkup(inline_keyboard=[back])
    if page not in PAGES:
        return await _home(user_id, cfg, db)
    title, _, text, more = PAGES[page]
    rows = [[_button(name, data) for name, data in more], back] if more else [back]
    return f"<b>{title}</b>\n\n{text}".replace("{bot}", (await bot.me()).username), InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(CommandStart(), F.chat.type == ChatType.PRIVATE)
async def cmd_start(message: Message, command: CommandObject, bot: Bot, cfg: Config, db: Database) -> None:
    if command.args == "musique":
        await message.answer(MUSIC.replace("{bot}", (await bot.me()).username))
        return
    if command.args == "emojis":
        text, buttons = shop(private=True)
        await message.answer(text, reply_markup=buttons)
        return
    if await is_staff(message.from_user.id, cfg, db):
        await message.answer("🔔 Les alertes arriveront ici.")
    text, buttons = await _home(message.from_user.id, cfg, db)
    await message.answer(text, reply_markup=buttons)


@router.message(Command("help", "aide", "menu", "start", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_help(message: Message, cfg: Config, db: Database) -> None:
    await whisper(message, *await _home(message.from_user.id, cfg, db))


@router.callback_query(F.data.startswith("menu:"))
async def on_menu(callback: CallbackQuery, bot: Bot, cfg: Config, db: Database) -> None:
    await callback.answer()
    await edit(callback, *await _page(callback.data.removeprefix("menu:"), callback.from_user.id, bot, cfg, db))


@router.message(Command(*STAFF_ONLY, prefix=PREFIXES, ignore_case=True), IsAnonymousAdmin())
async def anonymous_admin(message: Message) -> None:
    await message.reply("⚠️ Désactive « Rester anonyme ».")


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
