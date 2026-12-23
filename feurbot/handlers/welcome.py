import logging
import random
import time
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, User
from pydantic import ValidationError

from .. import site
from ..config import Config
from ..content import MEDIA_LABELS, extract_media, html_args, render, send_content
from ..db import Database
from ..filters import IsAdmin
from ..targets import Target
from ..univers import CREATIONS, duo
from ..utils import PREFIXES, expandable, on_cooldown, shorten, whisper_to
from .collection import first
from .recompenses import ALBUM, progress
from .reglages import is_on

router = Router(name="welcome")
log = logging.getLogger(__name__)

# Bienvenue réglée dans l'admin du site FeurBox (Telegram → Bienvenue du chat) quand le bot y est relié (site.py).
_site: dict = {"at": float("-inf"), "data": None}

# Une variante est tirée au hasard à chaque arrivée (jamais deux fois la même d'affilée)
DEFAULT_TEXTS = [
    "✨ Bienvenue {mention} sur <b>{chat}</b> ! Règle n°1 : ici on ne dit pas « quoi ». Tu sais très bien pourquoi. 😏",
    "👋 Toc toc ? C'est {mention} ! Entre, essuie tes pieds, et surtout ne dis jamais « quoi ».",
    "🎉 Un membre sauvage apparaît : {mention} ! Il utilise « Dire bonjour ». C'est super efficace. (Membre n°{count})",
    "💥 {mention} vient d'atterrir sur <b>{chat}</b>. Bagages : aucun. Blagues nulles : bientôt mille.",
    "🚨 Attention tout le monde, {mention} est là ! Faites semblant d'être normaux.",
    "🆓 {mention} a rejoint le groupe. Les pizzas sont pour les admins, désolé. Les blagues, elles, sont gratuites.",
    "🧪 Expérience n°{count} : on ajoute {mention} au groupe et on observe. Bonne chance.",
    "👀 {mention} est arrivé. Petit conseil de survie : si on te dit « quoi », réponds « feur ».",
    "🎬 Et voici {mention}, dans le rôle du petit nouveau. Membre n°{count}. Action !",
    "🛡 Bienvenue soldat {mention}. Ta mission : survivre aux blagues. Tes chances : faibles.",
    "🔔 Ding dong, {mention} est entré. Les admins t'ont à l'œil. Enfin, quand ils sont réveillés.",
    "🔥 {mention} débarque sur <b>{chat}</b> ! Tape <code>/flocko</code> pour connaître ton taux de flocko. C'est vital.",
]
# Ancien message unique : remplacé par les variantes s'il n'avait pas été personnalisé
OLD_DEFAULT = (
    "✨ Bienvenue {mention} sur <b>{chat}</b> !\n"
    "Règle n°1 : ici on ne dit pas « quoi ». Tu sais très bien pourquoi. 😏"
)
DEFAULT_WELCOME = {"enabled": True, "texts": DEFAULT_TEXTS, "media_type": None, "media_id": None}

_last_pick: dict[str, str | None] = {"text": None}


def site_managed() -> bool:
    return site.configured()


async def _fetch_site() -> dict | None:
    """Variantes du site, déjà en HTML Telegram ({mention}… remplacés ici), et boutons communs. None si indisponible."""
    data = await site.get_json("/api/gestion/welcome")
    if not data:
        return None
    texts = [str(text) for text in data.get("texts") or [] if text]
    keyboard = data.get("keyboard") if isinstance(data.get("keyboard"), list) else []
    return {"enabled": bool(data.get("enabled")), "texts": texts, "keyboard": keyboard} if texts else None


async def _site_welcome() -> dict | None:
    """Relue au plus une fois par minute ; si le site ne répond pas, la dernière version reçue continue de servir."""
    if not site_managed():
        return None
    if time.monotonic() - _site["at"] >= 60:
        _site["at"] = time.monotonic()
        _site["data"] = await _fetch_site() or _site["data"]
    return _site["data"]


async def get_welcome(db: Database) -> dict:
    stored = await db.get_setting("welcome", {})
    conf = {**DEFAULT_WELCOME, **stored}
    if "texts" not in stored:
        old = stored.get("text")
        conf["texts"] = list(DEFAULT_TEXTS) + ([old] if old and old != OLD_DEFAULT else [])
    conf.pop("text", None)
    conf["texts"] = list(conf["texts"])
    # Textes et activation viennent du site s'il est relié ; le média reste réglé ici (/welcome en légende).
    site = await _site_welcome()
    if site:
        conf.update(enabled=site["enabled"], texts=list(site["texts"]), keyboard=site["keyboard"])
    return conf


def _markup(conf: dict) -> InlineKeyboardMarkup | None:
    """Boutons communs à toutes les variantes (réglés sur le site : texte, lien, couleur, emoji premium)."""
    if not conf.get("keyboard"):
        return None
    try:
        return InlineKeyboardMarkup.model_validate({"inline_keyboard": conf["keyboard"]})
    except ValidationError as exc:
        log.warning("Boutons de bienvenue invalides : %s", exc)
        return None


def _with_gift(markup: InlineKeyboardMarkup | None, user_id: int, greetings: int = 0) -> InlineKeyboardMarkup:
    """Sous l'accueil, après les boutons du site : un personnage pour le nouveau, un salut pour les autres."""
    rows = [row for row in markup.inline_keyboard if not any((button.callback_data or "").startswith("salut:") for button in row)] if markup else []
    return InlineKeyboardMarkup(inline_keyboard=[*rows, [
        InlineKeyboardButton(text="Mon premier personnage", icon_custom_emoji_id=CREATIONS["fete"]["emoji"], callback_data=f"salut:cadeau:{user_id}"),
        InlineKeyboardButton(text=f"Saluer · {greetings}" if greetings else "Saluer", callback_data=f"salut:bonjour:{user_id}"),
    ]])


_greeted: dict[int, set[int]] = {}  # message d'accueil -> ceux qui ont déjà salué


@router.callback_query(F.data.startswith("salut:"))
async def on_greeting(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    _, choice, newcomer = callback.data.split(":")
    user, message, newcomer = callback.from_user, callback.message, int(newcomer)
    if choice == "cadeau":
        if user.id != newcomer:
            await callback.answer("C'est son cadeau. Toi, tu peux dire bonjour.")
            return
        await callback.answer(await first(user.id, db), show_alert=True)
        rules = duo("Et je fais quoi, moi ?", "Feur. Voilà, tu connais la règle : quand quelqu'un dit « quoi », sois plus rapide que moi.")
        await whisper_to(bot, message.chat.id, user.id, f"{rules}\n\nLe reste est dans /help, sans déranger personne.", ALBUM)
        return
    if user.id == newcomer:
        await callback.answer("Te saluer toi-même ? Ça commence fort.")
        return
    if len(_greeted) > 50:
        _greeted.clear()
    people = _greeted.setdefault(message.message_id, set())
    if user.id in people:
        await callback.answer("Tu as déjà dit bonjour.")
        return
    people.add(user.id)
    if await db.bump(user.id, "salut") <= 5:
        await db.add_points(user.id, 1)
    await callback.answer("Bonjour transmis")
    if not on_cooldown(f"saluts:{message.message_id}", 3):
        try:
            await bot.edit_message_reply_markup(
                chat_id=message.chat.id, message_id=message.message_id,
                reply_markup=_with_gift(getattr(message, "reply_markup", None), newcomer, len(people)),
            )
        except TelegramAPIError as exc:
            log.info("Compteur de saluts non mis à jour : %s", exc)
    await progress(Target.from_user(user), bot, db, cfg)


def pick_text(texts: list[str]) -> str:
    choices = [text for text in texts if text != _last_pick["text"]] or texts
    _last_pick["text"] = random.choice(choices)
    return _last_pick["text"]


async def greet(user: User, bot: Bot, db: Database, cfg: Config) -> None:
    conf = await get_welcome(db)
    if not conf["enabled"]:
        return
    text = await render(pick_text(conf["texts"]), user, bot, cfg)
    buttons = _with_gift(_markup(conf), user.id) if await is_on(db, "accueil") else _markup(conf)
    sent = await send_content(bot, cfg.chat_id, text, conf["media_type"], conf["media_id"], reply_markup=buttons)
    # Un seul accueil à la fois dans le chat : le nouveau remplace le précédent
    previous = await db.get_setting("last_welcome", [])
    await db.set_setting("last_welcome", [message.message_id for message in sent])
    if previous:
        try:
            await bot.delete_messages(cfg.chat_id, previous)
        except TelegramBadRequest as exc:
            log.info("Ancien accueil non effacé : %s", exc.message)


async def _preview(message: Message, conf: dict, text: str, bot: Bot, cfg: Config) -> None:
    rendered = await render(text, message.from_user, bot, cfg)
    await send_content(bot, message.chat.id, rendered, conf["media_type"], conf["media_id"], reply_markup=_markup(conf))


async def _save_with_preview(message: Message, conf: dict, text: str, bot: Bot, db: Database, cfg: Config) -> bool:
    try:
        await _preview(message, conf, text, bot, cfg)
    except TelegramBadRequest as exc:
        await message.reply(f"❌ Telegram : {escape(exc.message)}")
        return False
    await db.set_setting("welcome", conf)
    return True


@router.message(Command("welcome", "bienvenue", prefix=PREFIXES, ignore_case=True), IsAdmin())
async def cmd_welcome(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    conf = await get_welcome(db)
    args = (command.args or "").strip()
    keyword = args.split()[0].lower() if args else ""

    if site_managed() and keyword not in ("", "list", "liste", "nomedia"):
        await message.reply(
            "✏️ Les textes de bienvenue se règlent dans l'admin du site : "
            f"{escape(site.SITE_URL)}/admin/telegram/chat\n"
            "Ici : <code>/welcome</code> (aperçu), <code>/welcome list</code>, un média en légende de "
            "<code>/welcome</code>, <code>/welcome nomedia</code>."
        )
        return

    if keyword in ("on", "off") and len(args.split()) == 1:
        conf["enabled"] = keyword == "on"
        await db.set_setting("welcome", conf)
        await message.reply(
            "✅ Bienvenue activée" if conf["enabled"] else "⛔️ Bienvenue désactivée"
        )
        return

    if keyword in ("reset", "nomedia") and len(args.split()) == 1:
        if keyword == "reset":
            conf = {**DEFAULT_WELCOME, "texts": list(DEFAULT_TEXTS)}
        else:
            conf["media_type"] = conf["media_id"] = None
        await db.set_setting("welcome", conf)
        await _preview(message, conf, pick_text(conf["texts"]), bot, cfg)
        await message.reply("✅ Fait")
        return

    if keyword in ("list", "liste") and len(args.split()) == 1:
        lines = [f"<b>{index}.</b> {escape(shorten(text, 160))}" for index, text in enumerate(conf["texts"], 1)]
        await message.reply(f"<b>✨ Variantes</b> · {len(lines)}\n" + expandable(lines))
        return

    if keyword in ("del", "suppr"):
        number = args.split()[1] if len(args.split()) > 1 else ""
        if not number.isdigit() or not 1 <= int(number) <= len(conf["texts"]):
            await message.reply(f"Usage : <code>/welcome del 1-{len(conf['texts'])}</code>")
            return
        if len(conf["texts"]) == 1:
            await message.reply("❌ Dernière variante.")
            return
        conf["texts"].pop(int(number) - 1)
        await db.set_setting("welcome", conf)
        await message.reply(f"🗑 Variante {number} supprimée")
        return

    media_type, media_id = extract_media(message)
    if not media_type:
        media_type, media_id = extract_media(message.reply_to_message)
    if media_type:
        conf["media_type"], conf["media_id"] = media_type, media_id

    if keyword == "add":
        text = html_args(message, 2)
        if not text:
            await message.reply("Usage : <code>/welcome add texte</code>")
            return
        conf["texts"].append(text)
        if await _save_with_preview(message, conf, text, bot, db, cfg):
            await message.reply("✅ Variante ajoutée")
        return

    new_text = html_args(message)
    if not new_text and not media_type:
        state = "✅ activée" if conf["enabled"] else "⛔️ désactivée"
        await message.reply(
            f"<b>✨ Bienvenue</b> — {state} · {len(conf['texts'])} variantes\n"
            f"Média : {MEDIA_LABELS.get(conf['media_type'], 'aucun')}"
        )
        await _preview(message, conf, pick_text(conf["texts"]), bot, cfg)
        return

    if new_text:
        conf["texts"] = [new_text]
    if await _save_with_preview(message, conf, conf["texts"][0] if new_text else pick_text(conf["texts"]), bot, db, cfg):
        await message.reply("✅ Enregistré")
