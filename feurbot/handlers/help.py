"""Le menu : /start, /help et /menu ouvrent la même page, des boutons mènent au reste. `/help duel` explique une commande."""

from aiogram import Bot, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsAnonymousAdmin, IsMember, is_staff
from ..jokes import quip
from ..univers import CREATIONS, FEUR, duo
from ..utils import PREFIXES, edit, on_cooldown, whisper
from .emojis import menu as shop

router = Router(name="help")

# Commandes de l'équipe (les autres sont publiques)
STAFF_ONLY = (
    "ban", "unban", "deban", "mute", "unmute", "demute", "kick", "warn", "info", "logs",
    "purge", "del", "suppr", "pin", "epingle", "unpin", "desepingle",
    "reglages", "réglages", "settings", "mod", "modo", "promote", "unmod", "unmodo", "demod", "demote",
    "save", "note", "clear", "delnote", "welcome", "bienvenue", "resume", "résumé", "recap", "sondage", "quiz",
    "palmares", "palmarès",
    "backup", "sauvegarde", "restore", "restaurer",
)

MUSIC = (
    "<b>🎵 Musique</b>\n"
    "Écris <code>@{bot} titre</code> <b>sans envoyer</b>, puis touche une musique. Marche dans tous tes chats."
)
# page -> (titre du bouton, visage, texte, boutons en plus)
PAGES = {
    "jouer": ("Jouer", "bonk", (
        "<b>Jouer</b>\n\n"
        "Quelqu'un dit « quoi » ? Réponds <b>feur</b> avant moi : le point est à toi.\n\n"
        "/code — quatre personnages à trouver, un code par jour\n"
        "/duel <i>@pseudo</i> — au mot FEU, le plus rapide gagne\n"
        "/roulette — une balle, six coups\n"
        "/proces <i>en réponse</i> — le groupe juge son message\n"
        "/imposteur — qui n'a pas le même mot ? À trois ou plus\n"
        "/flocko — ton taux, toutes les 12 h\n\n"
        "Et si vous êtes trois, écrivez F, E, U, R, une lettre par message."
    ), (("Le code du jour", "code:jouer"),)),
    "univers": ("Univers FEUR", "feur", (
        "<b>Univers FEUR</b>\n\n"
        "/collection — les personnages que tu as attrapés\n"
        "/donner <i>en réponse</i> — offrir un double\n"
        f"/emojis — {len(CREATIONS)} stickers, en deux touches\n"
        "/mega — le mot, en géant"
    ), (("Ma collection", "col:voir"), ("Les stickers", "emo:menu"))),
    "moi": ("Moi", "star", (
        "<b>Moi</b>\n\n"
        "/profil — ta carte, ou celle de quelqu'un\n"
        "/top — les classements\n\n"
        "Des points se gagnent en jouant, en attrapant des personnages et en étant là. Écrire pour rien n'en rapporte pas."
    ), (("Ma carte", "profil:moi"), ("Mes succès", "col:succes"))),
    "ia": ("Me parler", "nerd", (
        "<b>Me parler</b>\n\n"
        "Écris « feurbot » dans ta phrase, ou réponds à n'importe lequel de mes messages.\n"
        "/clash <i>@pseudo</i> — une vanne sur mesure, avec droit de réponse\n"
        "/quoi — ce que tu as raté, rien que pour toi"
    ), ()),
    "groupe": ("Le groupe", "coeur", (
        "<b>Le groupe</b>\n\n"
        "/souvenir — les phrases qui ont fait réagir\n"
        "/report <i>en réponse</i> — prévenir l'équipe, discrètement\n"
        "<code>@admin</code> — l'appeler, même sans répondre à personne\n"
        f"/notes — les notes du groupe\n\n{MUSIC}"
    ), (("Un souvenir", "mem:autre:0"), ("Mes données", "mem:moi"))),
}
STAFF = (
    "<b>🛡 Équipe</b>\nEn réponse, ou avec <i>@pseudo</i>\n\n"
    "/mute · /ban <i>[1h] [raison]</i> — /demute · /deban\n"
    "/warn · /kick <i>[raison]</i> — 3 warns en un mois : mute 24 h\n"
    "/info — la fiche · /logs — les sanctions\n"
    "/del · /purge · /pin · /unpin\n\n"
    "Les alertes arrivent en privé, chez toute l'équipe : le premier qui tranche les ferme.\n"
    "Le bot ne mute jamais quelqu'un sur le seul avis de l'IA. S'il hésite, il te demande."
)
ADMIN = (
    "\n\n<b>👑 Admin</b>\n"
    "/reglages — tout activer, doser ou couper\n"
    "/mod · /unmod <i>@pseudo</i>\n"
    "/save <i>nom texte</i> · /clear <i>nom</i> — les notes <code>#nom</code>\n"
    "/welcome · /backup\n"
    "/resume · /sondage · /quiz · /palmares — publier maintenant"
)
# /help <commande> : ce que le menu n'a pas la place de dire
DETAILS = {
    "code": "Quatre personnages cachés parmi huit, les mêmes pour tout le monde, cinq essais. 🎯 bien placé, 👀 mal placé, ❌ absent. Personne ne te voit jouer. Le premier du groupe qui trouve gagne un rare.",
    "duel": "Réponds à quelqu'un avec /duel. S'il accepte, ne tire qu'au mot FEU : avant, c'est perdu. L'autre se tait 1 min. Le vainqueur prend la couronne si elle est en jeu, et la perd s'il fuit ou ne se bat plus pendant trois jours.",
    "roulette": "Un seul barillet pour tout le groupe : six coups, une balle. Plus il se vide, plus c'est risqué, et survivre à la fin rapporte un personnage.",
    "proces": "Réponds à un message avec /proces, et un motif si tu veux. QUOI défend, FEUR accuse, vous votez. Coupable : un clown sur ses cinq prochains messages. Innocent : c'est toi qui le prends.",
    "imposteur": "De 3 à 10. Tout le monde reçoit le même mot, sauf une personne, qui ne le sait pas. Un indice d'un mot chacun à son tour, puis vous votez.",
    "flocko": "Un tirage de 0 à 100 % toutes les 12 h. Ton record reste à vie.",
    "collection": "40 personnages, dont 6 rares, plus le Mega FEUR. Ils passent dans le groupe, se gagnent en jouant, ou s'échangent avec /donner.",
    "donner": "Réponds à quelqu'un avec /donner et choisis un double. Cinq par jour, et tu gardes toujours ton dernier exemplaire.",
    "emojis": "Choisis une famille, touche un sticker : il part dans le chat. Les emojis animés, eux, demandent Telegram Premium.",
    "mega": "Le mot en géant. <code>/mega persos</code>, <code>/mega film</code> ou <code>/mega fixe</code> pour les autres versions.",
    "profil": "Ta carte. En réponse à quelqu'un, ou avec @pseudo : la sienne. Tes personnages attrapés s'y installent, et le cadre change avec ton titre.",
    "top": "Les classements. Le premier repart de zéro chaque jour qui passe : seuls les sept derniers comptent.",
    "quoi": "Qui t'a répondu et ce qui s'est dit depuis ton dernier message, pour toi seul.",
    "souvenir": "Un message qui fait réagir plusieurs personnes entre ici et peut revenir plus tard. « Mes données » montre ce que je garde de toi, et l'efface.",
    "ia": "Le plus simple : écris « feurbot » dans ta phrase, ou réponds à un de mes messages. <code>/ia question</code> marche aussi.",
    "clash": "Réponds à quelqu'un avec /clash. Je lis ses derniers messages et je fais le reste. La cible a droit à une réplique.",
    "report": "Réponds au message avec /report (ou @admin). L'équipe le reçoit en privé. Si trois habitués signalent le même message, il part tout de suite.",
    "notes": "Écris <code>#nom</code> pour sortir une note.",
}


def _button(text: str, data: str, face: str | None = None, **style) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, icon_custom_emoji_id=CREATIONS[face]["emoji"] if face else None, callback_data=data, **style)


async def _home(user_id: int, cfg: Config, db: Database) -> tuple[str, InlineKeyboardMarkup]:
    pages = [_button(title, f"menu:{page}", face) for page, (title, face, *_) in PAGES.items()]
    rows = [pages[i : i + 2] for i in range(0, len(pages), 2)]
    if await is_staff(user_id, cfg, db):
        rows.append([_button("🛡 Équipe", "menu:equipe")])
    if user_id in cfg.admin_ids:
        rows[-1].append(_button("⚙️ Réglages", "set:accueil"))
    return f"{FEUR}\n\n{duo('Tu sais faire quoi ?', 'Feur. Et deux ou trois autres trucs.')}", InlineKeyboardMarkup(inline_keyboard=rows)


async def _page(page: str, user_id: int, bot: Bot, cfg: Config, db: Database) -> tuple[str, InlineKeyboardMarkup]:
    back = [_button("Retour", "menu:accueil")]
    if page == "equipe" and await is_staff(user_id, cfg, db):
        return STAFF + (ADMIN if user_id in cfg.admin_ids else ""), InlineKeyboardMarkup(inline_keyboard=[back])
    if page not in PAGES:
        return await _home(user_id, cfg, db)
    _, _, text, more = PAGES[page]
    rows = [[_button(title, data) for title, data in more], back] if more else [back]
    return text.replace("{bot}", (await bot.me()).username), InlineKeyboardMarkup(inline_keyboard=rows)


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
async def cmd_help(message: Message, command: CommandObject, cfg: Config, db: Database) -> None:
    asked = (command.args or "").strip().lstrip(PREFIXES).lower()
    if asked in DETAILS:
        await whisper(message, f"<b>/{asked}</b>\n{DETAILS[asked]}")
        return
    await whisper(message, *await _home(message.from_user.id, cfg, db))


@router.callback_query(F.data.startswith("menu:"))
async def on_menu(callback: CallbackQuery, bot: Bot, cfg: Config, db: Database) -> None:
    await callback.answer()
    await edit(callback, *await _page(callback.data.removeprefix("menu:"), callback.from_user.id, bot, cfg, db))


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
