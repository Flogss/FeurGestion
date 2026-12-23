"""La boutique FEUR : /emojis montre l'univers, un bouton ouvre la grille de stickers, un toucher envoie. /mega le crie en géant.

La grille est le mode « inline » de Telegram : @bot, un point, un mot (« .memes », « .rire », « .😂 »). Le point évite la
recherche de musique, et le « : » aurait ouvert les suggestions d'emojis de Telegram.
Elle propose des stickers, que tout le monde peut envoyer ; les emojis des packs, eux, demandent Telegram Premium.
"""

import random

from aiogram import Bot, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    CallbackQuery,
    ChosenInlineResult,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultCachedSticker,
    InlineQueryResultsButton,
    Message,
    ReplyParameters,
)

from ..db import Database
from ..filters import IsMember
from ..univers import CREATIONS, FAMILIES, FEUR, LATEST, UNIVERS, crowd, emoji, find, mega
from ..utils import PREFIXES, edit, on_cooldown, whisper

router = Router(name="emojis")

SHOWN = 8  # emojis par rangée de la vitrine : la largeur sûre d'un téléphone
PAGE = 50  # shortcut: une page suffit (42 stickers), utiliser next_offset au-delà de 50
VERSIONS = ("anime", "fixe", "persos", "film")


def _button(text: str, face: str | None = None, **action) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, icon_custom_emoji_id=CREATIONS[face]["emoji"] if face else None, **action)


def _grid(private: bool, text: str, query: str, face: str | None = None, **style) -> InlineKeyboardButton:
    """Ouvre la grille sur une recherche. Dans le groupe, elle s'ouvre sur place ; en privé, on choisit d'abord à qui envoyer."""
    return _button(text, face, **{"switch_inline_query" if private else "switch_inline_query_current_chat": f".{query}"}, **style)


def menu(private: bool) -> tuple[str, InlineKeyboardMarkup]:
    """La vitrine : une rangée d'emojis par famille, et les boutons qui ouvrent la grille."""
    def family(key: str, **style) -> InlineKeyboardButton:
        return _grid(private, FAMILIES[key]["titre"], key, FAMILIES[key]["visage"], **style)

    rows, seen = [], set(FAMILIES["rares"]["noms"])  # un visage n'apparaît qu'une fois, les rares restent dans leur rangée
    for key, item in FAMILIES.items():
        faces = [name for name in item["noms"] if CREATIONS[name]["emoji"] and (key == "rares" or name not in seen)][:SHOWN]
        seen.update(faces)
        rows.append("".join(emoji(name) for name in faces))
    text = f"{FEUR}\n\n" + "\n".join(rows) + "\n\n<i>Choisis une famille, touche un sticker : il part.</i>"
    return text, InlineKeyboardMarkup(inline_keyboard=[
        [family("feur", style="danger")],
        [family("memes"), family("reactions")],
        [_button("MEGA FEUR", "feu", callback_data="emo:mega", style="danger")],
        [family("rares"), _grid(private, "Mes favoris", "favoris", "coeur")],
        [_grid(private, "Nouveautés", "nouveautes", "fete"), _grid(private, "🔍 Chercher", "")],
        [_button("Pack d'emojis", url=UNIVERS["packs"]["persos"]), _button("Pack de stickers", url=UNIVERS["packs"]["stickers"])],
    ])


def mega_menu(private: bool) -> tuple[str, InlineKeyboardMarkup]:
    return f"<b>MEGA FEUR</b>\n\n{mega()}\n\n<i>Un bouton, et il part dans le chat.</i>", InlineKeyboardMarkup(inline_keyboard=[
        [_button("Animé", "feu", callback_data="emo:anime", style="danger"), _button("Immobile", "moai", callback_data="emo:fixe")],
        [_button("Avec les persos", "fete", callback_data="emo:persos"), _button("Le film", "popcorn", callback_data="emo:film")],
        [_grid(private, "En sticker", "mega", "feur"), _button("Le pack", url=UNIVERS["packs"]["mega"])],
        [_button("Retour", callback_data="emo:menu")],
    ])


@router.message(Command("emojis", "emoji", "boutique", "stickers", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_emojis(message: Message) -> None:
    text, buttons = menu(message.chat.type == ChatType.PRIVATE)
    await whisper(message, text, buttons)


async def _send_mega(bot: Bot, chat_id: int, version: str, reply_to: int = 0) -> None:
    reply = ReplyParameters(message_id=reply_to, allow_sending_without_reply=True) if reply_to else None
    if version == "film":
        await bot.send_animation(chat_id, UNIVERS["film"], reply_parameters=reply)
        return
    text = crowd() if version == "persos" else mega("megafixe" if version == "fixe" else "mega")
    await bot.send_message(chat_id, text, reply_parameters=reply)


def _too_soon(chat_id: int) -> bool:
    """C'est très grand : un toutes les 45 s par conversation, qui que ce soit."""
    return on_cooldown(f"mega:{chat_id}", 45)


@router.message(Command("mega", "megafeur", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_mega(message: Message, command: CommandObject, bot: Bot) -> None:
    if _too_soon(message.chat.id):
        await whisper(message, "⏳ Doucement, il est énorme.")
        return
    wanted = (command.args or "").strip().lower()
    version = next((key for key in VERSIONS if wanted and key.startswith(wanted[:4])), "anime")
    await _send_mega(bot, message.chat.id, version, message.message_id)


@router.callback_query(F.data.startswith("emo:"))
async def on_shop(callback: CallbackQuery, bot: Bot) -> None:
    choice, chat = callback.data.removeprefix("emo:"), callback.message.chat
    private = chat.type == ChatType.PRIVATE
    if choice in VERSIONS:
        if _too_soon(chat.id):
            await callback.answer("⏳ Doucement, il est énorme.")
            return
        await callback.answer("💥 FEUR")
        await _send_mega(bot, chat.id, choice)
        return
    await callback.answer()
    await edit(callback, *(mega_menu if choice == "mega" else menu)(private))


# --- La grille ---


async def _wanted(text: str, user_id: int, db: Database) -> tuple[list[str], str | None]:
    """Les créations à montrer, et la phrase d'explication quand la recherche ne donne rien."""
    favorites = [name for name in await db.favorite_stickers(user_id) if name in CREATIONS]
    if text.startswith("fav"):
        if favorites:
            return favorites, None
        popular = [name for name in await db.favorite_stickers(None) if name in CREATIONS]
        return popular or list(CREATIONS), "Pas encore de favoris : voici ceux des autres"
    if text.startswith("nouv"):
        return LATEST, None
    if not text:
        return [*favorites[:SHOWN], *CREATIONS], None
    names = find(text)
    return (names, None) if names else (list(CREATIONS), f"Rien pour « {text[:30]} » : voici tout le reste")


@router.inline_query(F.query.startswith("."))
async def on_grid(query: InlineQuery, db: Database) -> None:
    names, hint = await _wanted(query.query[1:].strip().lower(), query.from_user.id, db)
    await query.answer(
        [InlineQueryResultCachedSticker(id=f"st:{name}", sticker_file_id=CREATIONS[name]["sticker"]) for name in dict.fromkeys(names)][:PAGE],
        cache_time=10, is_personal=True,
        button=InlineQueryResultsButton(text=hint, start_parameter="emojis") if hint else None,
    )


@router.chosen_inline_result(F.result_id.startswith("st:"))
async def on_sent(result: ChosenInlineResult, db: Database) -> None:
    name = result.result_id.removeprefix("st:")
    if name in CREATIONS:
        await db.add_sticker_use(result.from_user.id, name)


# --- La réponse à « quoi » ---

ANSWERS = ("feur", "coiffe", "cheh", "bonk", "rire", "star", "danse")  # ceux qui savent répondre à un « quoi »


async def answer_quoi(message: Message, text: str) -> None:
    """Le plus souvent une ligne, parfois un sticker, rarement un rare, presque jamais le Mega FEUR."""
    luck = random.random()
    if luck < 0.01:
        await message.reply(mega(), reply_markup=_luck_button("Légendaire · 1 chance sur 100", "mega"))
    elif luck < 0.05:
        name = random.choice([name for name in FAMILIES["rares"]["noms"] if CREATIONS[name]["emoji"]])
        await message.reply_sticker(CREATIONS[name]["sticker"], reply_markup=_luck_button("Rare · 1 chance sur 25", "rares"))
    elif luck < 0.45:
        await message.reply_sticker(CREATIONS[random.choice(ANSWERS)]["sticker"])
    else:
        await message.reply(text)


def _luck_button(text: str, query: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[_button(text, "legende", switch_inline_query_current_chat=f".{query}")]])
