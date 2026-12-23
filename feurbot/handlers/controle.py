"""La page Données de /reglages : ce qui sert, ce qui casse, et les gestes de l'admin (publier, faire apparaître, sauvegarder, oublier)."""

import logging
from datetime import datetime
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from .. import ai
from ..commands import PUBLIC
from ..config import Config
from ..db import Database
from ..utils import background, edit, expandable, explain
from . import chasse, evenements, rendezvous
from .backup import send_backup
from .erreurs import recent
from .reglages import admins_only
from .resume import post_summary
from .videur import AI_PER_DAY

log = logging.getLogger(__name__)

router = Router(name="controle")

DAYS = 30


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
    commands = {name: n for name, n in uses.items() if name.startswith("/")}
    asleep = [f"/{name}" for name, _ in PUBLIC if f"/{name}" not in commands]
    others = [f"{name.partition(':')[2]} {n}" for name, n in uses.items() if name.startswith(("bouton:", "événement:"))]
    messages, people = await db.day_activity()
    thrown, wrong = await db.bouncer_record()
    lines = [
        "<b>📊 Données</b>",
        f"Aujourd'hui : {messages} messages, {people} personnes",
        f"IA : {min(today.get('ia', 0), ai.PER_DAY)}/{ai.PER_DAY} demandes · videur {min(today.get('ia:videur', 0), AI_PER_DAY)}/{AI_PER_DAY}",
        f"Videur, 30 jours : {thrown} mutes, {wrong} personnes innocentées par l'équipe",
        f"Pannes depuis le démarrage : {len(recent) or 'aucune'}",
    ]
    details = [f"<b>Commandes, {DAYS} jours</b>", " · ".join(f"{name} {n}" for name, n in commands.items()) or "rien encore"]
    if asleep:
        details += ["<b>Jamais utilisées</b>", " ".join(asleep)]
    if others:
        details += ["<b>Boutons et événements</b>", " · ".join(others)]
    if recent:
        details += ["<b>Dernières pannes</b>", *(f"{datetime.fromtimestamp(at, cfg.tz):%d/%m %H:%M} {escape(what)}" for at, what in reversed(recent))]
    return "\n".join(lines) + "\n" + expandable(details)


@router.callback_query(F.data.startswith("don:"))
async def on_control(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not await admins_only(callback, cfg):
        return
    choice = callback.data.removeprefix("don:")
    if choice == "oubli":
        await callback.answer()
        await edit(callback, "Effacer les souvenirs du groupe et les conversations gardées 48 h ? C'est définitif.\nLes points, succès, collections et sanctions restent.", SURE)
        return
    said = await _do(choice, callback, bot, db, cfg)
    await callback.answer(said)
    await edit(callback, await _numbers(db, cfg), BUTTONS)


async def _do(choice: str, callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> str | None:
    """Fait ce que demande le bouton, et dit quoi répondre."""
    events = {"perso": evenements.wild, "quoi": chasse.arrival, "intrus": evenements.intruder}
    if choice in events:
        background(events[choice](bot, db, cfg))
        return "C'est parti, regarde le groupe."
    try:
        if choice == "sauvegarde":
            await send_backup(bot, db, cfg, callback.from_user.id, silent=False)
            return "Envoyée en privé"
        if choice == "resume" or choice in rendezvous.KINDS:
            publish = post_summary if choice == "resume" else rendezvous.KINDS[choice]
            return "Publié" if await publish(bot, db, cfg) else "Pas encore de quoi en faire un."
    except ai.AIError:
        return "L'IA fait la sieste, réessaie dans un instant." if ai.enabled() else "Pas de clé d'IA."
    except TelegramAPIError as exc:
        return explain(exc)[:190]
    if choice == "oublier":
        await db.erase_memory()
        log.warning("Mémoire du groupe effacée par %s", callback.from_user.id)
        return "Oublié"
    return None
