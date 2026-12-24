"""Deux pages de /reglages. Données : ce qui sert, ce qui casse, publier, sauvegarder, oublier. Membres : l'équipe, et libérer un muet."""

import logging
from datetime import datetime
from html import escape

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from .. import ai
from ..config import Config
from ..db import Database, full_name
from ..targets import target_from_id
from ..utils import background, edit, explain, format_date, shorten
from . import chasse, evenements, rendezvous
from .backup import send_backup
from .erreurs import recent
from .moderation import sanction
from .reglages import admins_only
from .resume import post_summary
from .videur import AI_PER_DAY

log = logging.getLogger(__name__)

router = Router(name="controle")

DAYS = 30
SHOWN = 8  # muets montrés : un appel à Telegram chacun


def _menu(*rows: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=data) for text, data in row] for row in rows])


BUTTONS = _menu(
    [("👋 Un personnage", "don:perso"), ("❓ QUOI", "don:quoi"), ("🕵️ L'intrus", "don:intrus")],
    [("📰 Résumé", "don:resume"), ("🗳 Sondage", "don:sondage")],
    [("❓ Qui a dit ça ?", "don:quiz"), ("🏆 Palmarès", "don:palmares")],
    [("💾 Sauvegarde", "don:sauvegarde"), ("🗑 Effacer la mémoire", "don:oubli")],
    [("Retour", "set:accueil")],
)
SURE = _menu([("🗑 Oui, tout oublier", "don:oublier")], [("Non", "don:voir")])


async def _numbers(db: Database, cfg: Config) -> str:
    uses, today = await db.uses(DAYS), await db.uses(1)
    commands = [f"{name} {n}" for name, n in uses.items() if name.startswith("/")]
    messages, people = await db.day_activity()
    thrown, wrong = await db.bouncer_record()
    return "\n".join([
        "<b>📊 Données</b>",
        f"Aujourd'hui : {messages} messages, {people} personnes",
        f"IA {min(today.get('ia', 0), ai.PER_DAY)}/{ai.PER_DAY} · videur {min(today.get('ia:videur', 0), AI_PER_DAY)}/{AI_PER_DAY}",
        f"Videur, {DAYS} jours : mutes {thrown} · erreurs {wrong}",
        " · ".join(commands[:6]),
        *(f"⚠️ {datetime.fromtimestamp(at, cfg.tz):%H:%M} {escape(what)}" for at, what in list(recent)[-2:]),
    ])


async def _members(bot: Bot, db: Database, cfg: Config) -> tuple[str, InlineKeyboardMarkup]:
    """L'équipe, la semaine, et un bouton par personne muette pour lui rendre la parole."""
    week, silent = await db.moves(7), []
    for row in (await db.muted_now())[:SHOWN]:
        try:
            member = await bot.get_chat_member(cfg.chat_id, row["user_id"])
        except TelegramAPIError:
            continue
        if member.status == ChatMemberStatus.RESTRICTED and not member.can_send_messages:  # la parole a pu lui être rendue à la main
            name = shorten(full_name(member.user.first_name, member.user.last_name), 16)
            silent.append([(f"🆓 {name} · {format_date(row['until'], cfg) if row['until'] else 'définitif'}", f"don:libre:{row['user_id']}")])
    team = [(await target_from_id(user_id, bot, db, cfg)).mention for user_id in sorted(db.mod_ids())]
    text = (
        f"<b>👤 Membres</b>\n🛡 {', '.join(team) or 'Aucun modo'}\n"
        f"7 jours : {week.get('join', 0)} arrivées, {week.get('leave', 0)} départs, {week.get('ban', 0)} bans, {week.get('mute', 0)} mutes"
    )
    return text, _menu(*silent, [("Retour", "set:accueil")])


@router.callback_query(F.data.startswith("don:"))
async def on_control(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not await admins_only(callback, cfg):
        return
    choice = callback.data.removeprefix("don:")
    if choice == "oubli":
        await callback.answer()
        await edit(callback, "Effacer les souvenirs et les messages gardés ? C'est définitif.", SURE)
        return
    if choice.startswith(("gens", "libre")):
        error = None
        if choice != "gens":
            error, _ = await sanction("unmute", await target_from_id(int(choice.partition(":")[2]), bot, db, cfg), callback.from_user, bot, db, cfg)
        await callback.answer(error)
        await edit(callback, *await _members(bot, db, cfg))
        return
    said = await _do(choice, callback, bot, db, cfg)
    await callback.answer(said)
    await edit(callback, await _numbers(db, cfg), BUTTONS)


async def _do(choice: str, callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> str | None:
    """Fait ce que demande le bouton, et dit quoi répondre."""
    events = {"perso": evenements.wild, "quoi": chasse.arrival, "intrus": evenements.intruder}
    if choice in events:
        background(events[choice](bot, db, cfg))
        return "C'est parti."
    try:
        if choice == "sauvegarde":
            await send_backup(bot, db, cfg, callback.from_user.id, silent=False)
            return "Envoyée en privé"
        if choice == "resume" or choice in rendezvous.KINDS:
            publish = post_summary if choice == "resume" else rendezvous.KINDS[choice]
            return "Publié" if await publish(bot, db, cfg) else "Pas encore assez de matière."
    except ai.AIError:
        return "L'IA fait la sieste." if ai.enabled() else "Pas de clé d'IA."
    except TelegramAPIError as exc:
        return explain(exc)[:190]
    if choice == "oublier":
        await db.erase_memory()
        log.warning("Mémoire du groupe effacée par %s", callback.from_user.id)
        return "Oublié"
    return None
