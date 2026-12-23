"""/flocko, /profil, /top, et les titres affichés à côté du nom de chacun."""

import asyncio
import logging
import math
import random
import time
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
)

from ..config import Config
from ..db import Database, full_name
from ..filters import IsMember
from ..moteur import give_aura
from ..progression import CROWNED, TITLES, title_of
from ..targets import Target, reply_error, resolve_target
from ..univers import CREATIONS
from ..utils import PREFIXES, format_duration, on_cooldown, too_fast, whisper
from .games import crown, settle_crown
from .recompenses import gift, progress
from .reglages import is_on

log = logging.getLogger(__name__)

router = Router(name="profil")

ROLL_EVERY = 12 * 3600
PER_PAGE = 10
AVATAR_TTL = 24 * 3600
AVATAR_WAIT = 2.0  # au-delà, on dessine l'initiale plutôt que d'attendre la photo

# Onglets de /top : classement en base -> bouton, titre de l'image, unité, « joueurs »
TABS = {
    "semaine": ("Semaine", "TOP DE LA SEMAINE", " pts", "personnes en 7 jours"),
    "chasseurs": ("Chasseurs", "TOP CHASSEURS", "", "chasseurs de feur"),
    "victimes": ("Victimes", "TOP VICTIMES", "", "victimes du feur"),
    "flocko": ("Flocko", "TOP FLOCKO", " %", "joueurs"),
    "collection": ("Collection", "TOP COLLECTION", "/40", "collectionneurs"),
    "regne": ("Couronne", "TOP COURONNE", " min", "têtes couronnées"),
}

_tagged: dict[int, str] = {}  # titre déjà vérifié pour chacun depuis le démarrage
_avatars: dict[int, tuple[float, bytes | None]] = {}
_sent: dict[tuple, str] = {}  # image déjà envoyée pour un contenu donné : on renvoie le même fichier, sans rien recalculer


# --- Flocko ---


# Les tirages qui méritent plus qu'un nombre : (visage du sticker ou rien, phrase)
SPECIAL = {
    0: ("vent", "Zéro. Même le hasard ne veut pas de toi."),
    1: (None, "Un. C'est peu, mais c'est honnête."),
    42: (None, "La réponse à tout. Sauf à « quoi »."),
    50: (None, "Pile au milieu. Quel courage."),
    67: (None, "Six. Seven."),
    69: (None, "Nice."),
    99: ("chargement", "Ça bloque à 99 depuis 2019."),
    100: ("legende", "Le maximum. Prends une capture, ça n'arrivera plus."),
}


@router.message(Command("flocko", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_flocko(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    user, value = message.from_user, random.randint(0, 100)
    before, best = await db.get_flocko(user.id), await db.board("flocko", 0, 1)
    if not await db.save_flocko(user.id, value, ROLL_EVERY):
        row = await db.get_flocko(user.id)
        remaining = format_duration(max(1, row["last_at"] + ROLL_EVERY - int(time.time())))
        await message.reply(f"🎯 <b>{row['last']} %</b> · ⏳ {remaining}")
        return
    note = ""
    if best and value > best[0]["value"]:
        note = " · 👑 record du groupe"
    elif before and value > before["best"]:
        note = " · 📈 ton record"
    face, phrase = SPECIAL.get(value, (None, None))
    twin = None if phrase else await db.same_flocko(user.id, value)
    if twin:
        phrase = f"Comme {escape(twin)} aujourd'hui. Vous êtes liés, maintenant."
    await message.reply(f"🎯 <b>{value} %</b>{note}" + (f"\n{phrase}" if phrase else ""))
    if face and await is_on(db, "animations"):
        await message.answer_sticker(CREATIONS[face]["sticker"])
    if value == 100:
        give_aura(user.id, "🏆", 10, 24 * 3600)
        await gift(user.id, "100 % au /flocko.", bot, db, cfg, rare=True)
    elif value == 0:
        await db.bump(user.id, "flocko0")
    await progress(Target.from_user(user), bot, db, cfg)


# --- Titres ---


async def update_title(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    """Affiche le titre à côté du nom. Une étiquette mise à la main n'est jamais remplacée."""
    user, points = message.from_user, db.points_of(message.from_user.id) or 0
    earned, _ = title_of(points)
    crowned = (await crown(db) or {}).get("id") == user.id
    title = CROWNED if crowned else earned
    known = _tagged.get(user.id)
    if known == title:
        return
    _tagged[user.id] = title  # avant toute attente : deux messages collés n'annoncent pas deux fois le même titre
    if message.sender_tag != title and (message.sender_tag or "") in ("", CROWNED, *TITLES.values()):
        try:
            await bot.set_chat_member_tag(cfg.chat_id, user.id, title)
        except TelegramAPIError as exc:
            log.debug("Titre de %s non affiché : %s", user.id, exc)  # admins : Telegram le réserve à leur titre
    # Le titre annoncé se garde en base : ni une couronne perdue ni un redémarrage ne le font annoncer deux fois
    if points > 1 and not crowned and await db.reach_title(user.id, earned):
        await message.reply(f"🎖 {Target.from_user(user).mention} devient <b>{earned}</b>")


# --- Images ---


async def _avatar(bot: Bot, user_id: int) -> bytes | None:
    cached = _avatars.get(user_id)
    if cached and time.monotonic() - cached[0] < AVATAR_TTL:
        return cached[1]
    data = None
    try:
        photos = await asyncio.wait_for(bot.get_user_profile_photos(user_id, limit=1), 5)
        if photos.total_count and photos.photos:
            sizes = photos.photos[0]  # la plus petite qui reste nette dans /profil
            size = next((photo for photo in sizes if photo.width >= 212), sizes[-1])
            buffer = await asyncio.wait_for(bot.download(size.file_id), 5)
            data = buffer.read() if buffer else None
    except (TelegramAPIError, asyncio.TimeoutError, OSError) as exc:
        log.debug("Photo de profil de %s indisponible : %s", user_id, exc)
    if len(_avatars) > 200:
        _avatars.clear()
    _avatars[user_id] = (time.monotonic(), data)
    return data


async def _avatars_for(bot: Bot, user_ids: list[int]) -> list[bytes | None]:
    tasks = [asyncio.ensure_future(_avatar(bot, user_id)) for user_id in user_ids]
    await asyncio.wait(tasks, timeout=AVATAR_WAIT)  # les retardataires finissent en fond et rempliront le cache
    return [task.result() if task.done() and not task.exception() else None for task in tasks]


def _file(image: bytes | str) -> BufferedInputFile | str:
    return image if isinstance(image, str) else BufferedInputFile(image, "feurbot.jpg")


def _remember(signature: tuple, sent: Message | None) -> None:
    if isinstance(sent, Message) and sent.photo:
        if len(_sent) > 200:
            _sent.clear()
        _sent[signature] = sent.photo[-1].file_id


def _number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def _name(row) -> str:
    return full_name(row["first_name"], row["last_name"]) if row["first_name"] else str(row["user_id"])


# --- /profil ---


@router.message(Command("profil", "profile", "carte", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_profil(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    target, _, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error:
        await reply_error(message, error)
        return
    target = target or Target.from_user(message.from_user)
    if await too_fast(message, f"profil:{message.from_user.id}", 5):
        return
    row = await db.get_user(target.id)
    messages, points = (row["message_count"], row["points"]) if row else (0, 0)
    title, following = title_of(points)
    places = {tab: await db.board_place(tab, target.id) for tab in TABS}
    signature = ("profil", target.id, target.name, messages, points, *places.values())
    image = _sent.get(signature)
    if image is None:
        from ..images import Stat, render_profile  # Pillow n'est chargé qu'à la première image

        floor = max((step for step in TITLES if step <= points), default=0)
        progress = (points - floor) / (following - floor) if following else 1
        caption = f"{TITLES[following]} dans {_number(following - points)} points" if following else "Plus rien au-dessus."
        flocko, feur, week = places["flocko"], places["victimes"], places["semaine"]
        stats = [
            Stat(_number(messages), "messages", week and week[1]),
            Stat(f"{flocko[0]} %" if flocko else "—", "flocko", flocko and flocko[1]),
            Stat(_number(feur[0]) if feur else "0", "quoi", feur and feur[1]),
        ]
        avatar = (await _avatars_for(bot, [target.id]))[0]
        image = await asyncio.to_thread(render_profile, target.name, title, progress, caption, stats, avatar)
    _remember(signature, await message.reply_photo(_file(image)))


# --- /top ---


async def _keyboard(tab: str, page: int, pages: int, db: Database) -> InlineKeyboardMarkup:
    tabs = [
        InlineKeyboardButton(text=label, style="danger" if key == tab else None, callback_data=f"top:{key}:1")
        for key, (label, *_) in TABS.items() if key == tab or await db.board_size(key)  # un classement vide ne se montre pas
    ]
    # Comme demandé : flèche de gauche = page suivante, flèche de droite = page précédente
    arrows = []
    if page < pages:
        arrows.append(InlineKeyboardButton(text="‹ Suivant", callback_data=f"top:{tab}:{page + 1}"))
    if page > 1:
        arrows.append(InlineKeyboardButton(text="Précédent ›", callback_data=f"top:{tab}:{page - 1}"))
    return InlineKeyboardMarkup(inline_keyboard=[row for row in (tabs[:3], tabs[3:], arrows) if row])


async def _board(tab: str, page: int, bot: Bot, db: Database) -> tuple[bytes | str, InlineKeyboardMarkup, tuple] | None:
    """(image ou file_id déjà envoyé, boutons, signature), ou None si le classement est vide."""
    await settle_crown(db)
    size = await db.board_size(tab)
    if not size:
        return None
    pages = math.ceil(size / PER_PAGE)
    page = max(1, min(page, pages))
    rows = await db.board(tab, (page - 1) * PER_PAGE, PER_PAGE)
    keyboard = await _keyboard(tab, page, pages, db)
    signature = ("top", tab, page, size, *((row["user_id"], row["value"], _name(row)) for row in rows))
    if signature in _sent:
        return _sent[signature], keyboard, signature

    from ..images import Player, render_board  # Pillow n'est chargé qu'à la première image

    _, title, unit, people = TABS[tab]
    best = 100 if tab == "flocko" else (await db.board(tab, 0, 1))[0]["value"]
    avatars = await _avatars_for(bot, [row["user_id"] for row in rows])
    players = [
        Player((page - 1) * PER_PAGE + index, _name(row), f"{_number(row['value'])}{unit}", row["value"] / best, avatar)
        for index, (row, avatar) in enumerate(zip(rows, avatars), 1)
    ]
    subtitle = f"{size} {people}" + (f" · page {page}/{pages}" if pages > 1 else "")
    return await asyncio.to_thread(render_board, title, subtitle, players), keyboard, signature


@router.message(
    Command("top", "topflocko", "flockotop", "feurboard", "classement", prefix=PREFIXES, ignore_case=True), IsMember()
)
async def cmd_top(message: Message, command: CommandObject, bot: Bot, db: Database) -> None:
    if await too_fast(message, f"top:{message.chat.id}", 5):
        return
    name = command.command.lower()
    board = await _board("flocko" if "flocko" in name else "victimes" if "feur" in name else "semaine", 1, bot, db)
    if board is None:
        await whisper(message, "🏆 Personne au classement pour l'instant.")
        return
    image, keyboard, signature = board
    _remember(signature, await message.reply_photo(_file(image), reply_markup=keyboard))


@router.callback_query(F.data.startswith("top:"))
async def on_top(callback: CallbackQuery, bot: Bot, db: Database) -> None:
    _, tab, page = callback.data.split(":")
    if not isinstance(callback.message, Message) or on_cooldown(f"toppage:{callback.message.message_id}", 1):
        await callback.answer()
        return
    board = await _board(tab, int(page), bot, db)
    if board is None:
        await callback.answer("Personne au classement pour l'instant.")
        return
    await callback.answer()
    image, keyboard, signature = board
    try:
        _remember(signature, await callback.message.edit_media(InputMediaPhoto(media=_file(image)), reply_markup=keyboard))
    except TelegramAPIError as exc:
        if "not modified" not in str(exc):
            raise
