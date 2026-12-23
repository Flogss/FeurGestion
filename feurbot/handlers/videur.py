"""Le videur : les 5 premiers messages d'un nouveau sont vérifiés, ensuite on lui fait confiance.

- lien, transfert, contact, story ou message d'un autre bot : retiré, avec une explication que lui seul voit ;
- pub, arnaque ou vente repérée par l'IA : retiré, mute 24 h, et l'équipe reçoit l'alerte avec des boutons ;
- dans le doute, ou si l'IA est en panne : le message passe.
"""

import asyncio
import json
import logging
import time
from html import escape

from aiogram import Bot, Router
from aiogram.enums import MessageEntityType
from aiogram.exceptions import TelegramAPIError
from aiogram.types import Message

from .. import ai
from ..config import Config
from ..db import Database
from ..filters import InManagedChat
from ..targets import Target
from ..utils import LINK_RE, drop, group_admin_ids, is_command, notify_staff, on_cooldown, shorten, whisper
from .moderation import DAY, apply_sanction, gestures, silenced
from .reglages import is_on

log = logging.getLogger(__name__)

router = Router(name="videur")

FIRST_MESSAGES = 5
AI_PER_DAY = 80
SURE = 80  # en dessous, on laisse passer
CATEGORIES = ("pub", "arnaque", "vente")
POLICY = """Tu filtres les PREMIERS messages des nouveaux d'un groupe Telegram francophone de discussion entre amis.
Classe le message dans UNE catégorie :
- "pub" : promotion d'un canal, groupe, bot, site, service ou compte ; recrutement ; appel à venir en privé pour vendre ou gagner de l'argent.
- "arnaque" : promesse de gains, faux cadeau, crypto ou investissement miracle, demande de code, de mot de passe ou de clé, extension ou fichier à installer.
- "vente" : vente ou recherche de produits illicites, livraison de drogue, comptes ou cartes volés, « dispo ? » de vendeur.
- "ok" : tout le reste. Salutations, questions (même sur un service), blagues, insultes entre amis, avis, liens vers une vidéo ou un article partagés pour en parler.
Dans le doute, réponds "ok" : mieux vaut laisser passer que couper quelqu'un de normal.
Réponds uniquement en JSON : {"categorie": "...", "sur": 0-100}"""


def _foreign(message: Message, bot: Bot) -> str | None:
    """Ce qui vient d'ailleurs, donc de la pub possible sans même avoir à lire."""
    if message.forward_origin:
        return "les transferts"
    if message.contact:
        return "les contacts"
    if message.story:
        return "les stories"
    if message.external_reply:
        return "les citations d'un autre chat"
    if message.via_bot and message.via_bot.id != bot.id:
        return "les autres bots"
    links = (MessageEntityType.URL, MessageEntityType.TEXT_LINK)
    if any(entity.type in links for entity in message.entities or message.caption_entities or []):
        return "les liens"
    return "les liens" if LINK_RE.search(message.text or message.caption or "") else None


async def _judge(text: str) -> str | None:
    """Catégorie repérée par l'IA, ou None : message normal, doute, panne ou quota du jour fini."""
    if not ai.enabled() or not ai.spend("videur", AI_PER_DAY):
        return None
    messages = [{"role": "system", "content": POLICY}, {"role": "user", "content": text[:1500]}]
    try:
        raw = await asyncio.wait_for(
            ai.complete(messages, 400, ai.JUDGE_MODELS, temperature=0, response_format={"type": "json_object"}), 6
        )
        verdict = json.loads(raw)
        category, sure = verdict["categorie"], int(verdict["sur"])
    except (ai.AIError, TimeoutError, ValueError, KeyError, TypeError) as exc:
        log.warning("Videur : pas d'avis de l'IA (%s)", exc)
        return None
    return category if category in CATEGORIES and sure >= SURE else None


async def check(message: Message, bot: Bot, db: Database, cfg: Config) -> bool:
    """Appelé pour chaque message du groupe. Retourne True si le message a été retiré."""
    if not await is_on(db, "videur"):
        return False
    if message.sender_chat:
        return await _check_channel(message, bot, cfg)
    user, written = message.from_user, db.messages_of(message.from_user.id)
    if user.is_bot or written is None or written >= FIRST_MESSAGES:
        return False
    text = message.text or message.caption or ""
    foreign = _foreign(message, bot)
    if not foreign and (not text or is_command(message)):
        return False
    if user.id in await group_admin_ids(bot, cfg) or await db.is_mod(user.id):
        return False

    if foreign:
        await drop(message)
        await whisper(message, f"⏳ Tu viens d'arriver : {foreign}, c'est après tes {FIRST_MESSAGES} premiers messages.")
        log.info("Videur : message de %s retiré (%s)", user.id, foreign)
        return True

    if await db.last_action(user.id, "unmute"):
        return False  # l'équipe l'a déjà libéré une fois : on lui fait confiance
    category = await _judge(text)
    if category is None:
        return False
    await drop(message)
    if not on_cooldown(f"videur:{user.id}", 60):  # une rafale ne donne qu'une alerte
        await _throw_out(message, text, category, bot, db, cfg)
    return True


async def _throw_out(message: Message, text: str, category: str, bot: Bot, db: Database, cfg: Config) -> None:
    user = message.from_user
    until = int(time.time()) + DAY
    silenced[user.id] = time.monotonic() + 10
    outcome = "🔇 24 h"
    try:
        await apply_sanction("mute", user.id, until, bot, cfg)
        await db.add_action("mute", user.id, None, f"videur : {category}", DAY, until)
        await whisper(message, "🔇 Ton message ressemble à de la pub. L'équipe est prévenue, elle te libère si c'est une erreur.")
    except TelegramAPIError as exc:
        log.warning("Videur : mute de %s impossible (%s)", user.id, exc)
        outcome = "⚠️ Message retiré, mais mute impossible"
    log.info("Videur : %s muté (%s)", user.id, category)
    await notify_staff(
        bot, cfg, db,
        f"<b>🕵️ Videur</b> · {category}\n👤 {Target.from_user(user).label}\n"
        f"<blockquote>{escape(shorten(text, 500))}</blockquote>\n{outcome}",
        gestures(user.id, ("ban", "free")),
    )


async def _check_channel(message: Message, bot: Bot, cfg: Config) -> bool:
    """Un canal qui parle à la place de quelqu'un ne peut ni gagner la confiance ni être muté : jamais de pub."""
    if message.is_automatic_forward or message.sender_chat.id == cfg.chat_id or not _foreign(message, bot):
        return False
    if message.sender_chat.id == (await bot.get_chat(cfg.chat_id)).linked_chat_id:
        return False  # le canal du groupe
    await drop(message)
    return True


@router.edited_message(InManagedChat())
async def on_edit(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    """Ruse classique : écrire « salut », puis modifier le message pour y mettre la pub."""
    if message.from_user and not message.sender_chat:
        await db.track_user(message.from_user, active=False)
    await check(message, bot, db, cfg)
