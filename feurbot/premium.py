"""Emojis de la marque dans tous les messages du bot.

Chaque emoji ordinaire qui a son objet ou son personnage FEUR (assets/univers.json) ou, à défaut, un équivalent dans le
catalogue du site part en <tg-emoji>, dans le texte, les légendes et les sondages (pas dans le code ni les liens).
Boutons : l'emoji du début devient leur icône. Petites bulles d'alerte : Telegram n'y permet que des emojis ordinaires,
donc aucun. Si Telegram refuse le message converti, il repart aussitôt avec les emojis ordinaires.
"""

import asyncio
import logging
import re
import time
from html import escape

from aiogram import Bot
from aiogram.client.default import Default
from aiogram.client.session.middlewares.base import BaseRequestMiddleware, NextRequestMiddlewareType
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import AnswerCallbackQuery, SendPoll, TelegramMethod
from aiogram.methods.base import TelegramType
from aiogram.types import InlineKeyboardMarkup, InputPollOption, Message

from . import site
from .univers import CREATIONS, UNIVERS, tag

log = logging.getLogger(__name__)

MAX_PER_MESSAGE = 40  # Telegram limite le nombre d'entités par message
VS16 = "\ufe0f"
_TAG = re.compile(r"(<[^>]*>)")
_TAG_NAME = re.compile(r"</?\s*([a-zA-Z-]+)")
_SKIP = {"code", "pre", "a", "tg-emoji"}
_ANY = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u23E9-\u23FF\u2139\ufe0f\u200d]+")
# Les 40 personnages remplacent les emojis qu'ils jouent (😂, 😭, 💀, 🗿…). Un emoji joué deux fois : le premier gagne.
_FACES = {e.replace(VS16, ""): item["emoji"] for item in reversed(CREATIONS.values()) for e in item["emojis"].split()}
_state: dict = {"at": float("-inf"), "map": {}, "pattern": None, "task": None}


def set_map(site_map: dict[str, str]) -> None:
    """Emoji ordinaire (sans U+FE0F) → identifiant d'emoji premium. Objets, puis personnages FEUR, puis ceux du site."""
    mapping = _state["map"] = {**site_map, **_FACES, **UNIVERS["icones"]}
    keys = sorted(mapping, key=len, reverse=True)
    # U+FE0F facultatif après chaque caractère ; jamais un morceau de séquence (ZWJ, couleur de peau).
    alternatives = "|".join("".join(re.escape(ch) + "\ufe0f?" for ch in key) for key in keys)
    _state["pattern"] = re.compile(rf"(?<!\u200d)(?:{alternatives})(?![\u200d\U0001F3FB-\U0001F3FF])")


def custom_id(emoji: str) -> str | None:
    """L'identifiant de notre version de cet emoji, s'il en a une."""
    return _state["map"].get(emoji.replace(VS16, ""))


def only_ours(text: str) -> str:
    """Retire les emojis qui n'ont pas de version FEUR (l'IA en invente malgré la consigne)."""
    pattern = _state["pattern"]
    if not pattern:
        return text
    return re.sub(rf"({pattern.pattern})| ?(?!{pattern.pattern}){_ANY.pattern[:-1]}", lambda match: match.group(1) or "", text)


def convert(html: str) -> tuple[str, int]:
    """Remplace les emoji connus hors code, liens et emoji déjà premium. Renvoie le texte et le nombre de remplacements."""
    pattern = _state["pattern"]
    if not pattern or not html:
        return html, 0
    out: list[str] = []
    depth = count = 0

    def premium(match: re.Match) -> str:
        nonlocal count
        if count >= MAX_PER_MESSAGE:
            return match.group(0)
        count += 1
        return tag(_state["map"][match.group(0).replace(VS16, "")], match.group(0))

    for token in _TAG.split(html):
        if token.startswith("<") and token.endswith(">"):
            name = _TAG_NAME.match(token)
            if name and name.group(1).lower() in _SKIP:
                depth = max(0, depth + (-1 if token.startswith("</") else 1))
            out.append(token)
        else:
            out.append(token if depth else pattern.sub(premium, token))
    return "".join(out), count


async def _refresh() -> None:
    data = await site.get_json("/api/gestion/emoji")
    mapping = data.get("map") if data else None
    if isinstance(mapping, dict):
        set_map({str(k): str(v) for k, v in mapping.items() if k and str(v).isdigit()})


set_map({})


def _maybe_refresh() -> None:
    if not site.configured() or time.monotonic() - _state["at"] < 3600:
        return
    if _state["task"] and not _state["task"].done():
        return
    _state["at"] = time.monotonic()  # un seul essai par heure, même si le site ne répond pas
    _state["task"] = asyncio.get_running_loop().create_task(_refresh())


def _premium_buttons(markup: InlineKeyboardMarkup) -> InlineKeyboardMarkup | None:
    """« 🎉 Texte » → icône premium 🎉 + « Texte ». None si aucun bouton ne change."""
    pattern = _state["pattern"]
    if not pattern:
        return None
    changed = False
    rows = []
    for row in markup.inline_keyboard:
        new_row = []
        for button in row:
            match = pattern.match(button.text)
            rest = button.text[match.end():].strip() if match else ""
            if match and rest and not button.icon_custom_emoji_id:
                emoji_id = _state["map"][match.group(0).replace(VS16, "")]
                new_row.append(button.model_copy(update={"text": rest, "icon_custom_emoji_id": emoji_id}))
                changed = True
            else:
                new_row.append(button)
        rows.append(new_row)
    return InlineKeyboardMarkup(inline_keyboard=rows) if changed else None


def _converted(bot: Bot, method: TelegramMethod) -> TelegramMethod | None:
    if isinstance(method, AnswerCallbackQuery):
        plain = _ANY.sub("", method.text or "").strip()
        return method.model_copy(update={"text": plain}) if plain and plain != method.text else None
    if isinstance(method, SendPoll):
        return _converted_poll(method)
    update: dict = {}
    for field, entities in (("text", "entities"), ("caption", "caption_entities")):
        value = getattr(method, field, None)
        if not isinstance(value, str) or getattr(method, entities, None):
            continue
        mode = getattr(method, "parse_mode", None)
        if isinstance(mode, Default):
            mode = bot.default[mode.name]
        if mode == "HTML":
            new, count = convert(value)
            if count:
                update[field] = new
        break
    markup = getattr(method, "reply_markup", None)
    if isinstance(markup, InlineKeyboardMarkup):
        buttons = _premium_buttons(markup)
        if buttons:
            update["reply_markup"] = buttons
    return method.model_copy(update=update) if update else None


def _converted_poll(method: SendPoll) -> SendPoll | None:
    """La question et les réponses d'un sondage n'acceptent qu'une mise en forme : les emojis personnalisés."""
    question, total = convert(escape(method.question))
    options = []
    for option in method.options:
        text, count = convert(escape(getattr(option, "text", option)))
        total += count
        options.append(InputPollOption(text=text, text_parse_mode="HTML"))
    return method.model_copy(update={"question": question, "question_parse_mode": "HTML", "options": options}) if total else None


def _stripped(sent: TelegramMethod, result) -> bool:
    """Vrai si Telegram a accepté le message mais effacé nos emojis (propriétaire du bot sans Premium, par exemple)."""
    if not isinstance(result, Message) or "<tg-emoji" not in str(getattr(sent, "text", None) or getattr(sent, "caption", None)):
        return False
    return not any(entity.type == "custom_emoji" for entity in result.entities or result.caption_entities or [])


class PremiumEmojiMiddleware(BaseRequestMiddleware):
    async def __call__(self, make_request: NextRequestMiddlewareType[TelegramType], bot: Bot, method: TelegramMethod[TelegramType]):
        _maybe_refresh()
        converted = _converted(bot, method)
        if converted is None:
            return await make_request(bot, method)
        try:
            result = await make_request(bot, converted)
            if _stripped(converted, result):
                log.warning("Telegram a retiré nos emojis d'un message (%s)", result.chat.type)
            return result
        except TelegramBadRequest as exc:
            if "not modified" in exc.message:
                raise  # rien n'a changé : le renvoyer « sans » remplacerait les emoji pour rien
            # Message refusé, donc pas envoyé : on le renvoie avec les emoji ordinaires.
            log.warning("Emoji premium refusés (%s) : message envoyé sans", exc.message)
            return await make_request(bot, method)
