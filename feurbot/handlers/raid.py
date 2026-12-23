"""L'anti-raid : trop d'arrivées d'un coup, et les nouveaux attendent dehors que l'équipe ouvre. Les anciens ne remarquent rien.

Record du groupe au 23/12/2026 : trois arrivées en une minute. Il en faut huit pour fermer la porte.
"""

import asyncio
import logging
import time
from collections import deque

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, User

from ..config import Config
from ..db import Database
from ..filters import is_staff
from ..targets import Target
from ..utils import background, edit, notify_staff, send_log, whisper_to
from .moderation import apply_sanction
from .reglages import is_on

log = logging.getLogger(__name__)

router = Router(name="raid")

CROWD, WINDOW = 8, 60  # arrivées, secondes
KNOWN = 5  # messages déjà écrits ici : quelqu'un qui revient n'est pas un raid
QUIET = 600  # secondes sans arrivée : l'alerte est finie
HOLD = 3600  # au pire, la porte s'ouvre toute seule pour chacun au bout d'une heure

_arrivals: deque = deque(maxlen=CROWD)  # (quand, qui)


def _keyboard(sure: bool = False) -> InlineKeyboardMarkup:
    ban = InlineKeyboardButton(text="Oui, tous" if sure else "⛔️ Les bannir", callback_data="raid:sure" if sure else "raid:ban", style="danger")
    let = InlineKeyboardButton(text="🆓 Les laisser entrer", callback_data="raid:open", style="success")
    return InlineKeyboardMarkup(inline_keyboard=[[ban, let]])


async def arrival(user: User, bot: Bot, db: Database, cfg: Config) -> bool:
    """True si la porte est fermée : cette personne attend, et on ne lui souhaite pas la bienvenue."""
    if (db.messages_of(user.id) or 0) >= KNOWN or not await is_on(db, "raid"):
        return False
    now, raid = time.time(), await db.get_setting("raid_en_cours") or {}
    _arrivals.append((now, user.id))
    if raid and now - raid["last"] < QUIET:
        raid.update(ids=[*raid["ids"], user.id], last=now)
        await db.set_setting("raid_en_cours", raid)
        await _hold([user.id], bot, cfg)
        return True
    if len(_arrivals) < CROWD or now - _arrivals[0][0] > WINDOW:
        return False
    crowd = list(dict.fromkeys(user_id for _, user_id in _arrivals))
    if len(crowd) < CROWD:
        return False  # les mêmes qui entrent et sortent
    await db.set_setting("raid_en_cours", {"ids": crowd, "last": now})
    log.warning("Raid possible : %s arrivées en moins d'une minute", len(crowd))
    await _hold(crowd, bot, cfg)
    await notify_staff(
        bot, cfg, db,
        f"<b>🚨 Un raid ?</b>\n{len(crowd)} arrivées en moins d'une minute. Les nouveaux ne peuvent plus écrire pendant une heure. Les membres ne voient rien.",
        _keyboard(),
    )
    return True


async def _hold(people: list[int], bot: Bot, cfg: Config) -> None:
    for user_id in people:
        try:
            await apply_sanction("mute", user_id, int(time.time()) + HOLD, bot, cfg)
        except TelegramAPIError as exc:
            log.warning("Raid : %s n'a pas pu être mis en attente (%s)", user_id, exc)
            continue
        await whisper_to(bot, cfg.chat_id, user_id, "⏳ Beaucoup de monde arrive d'un coup. Tu pourras écrire dans un moment.")


@router.callback_query(F.data.startswith("raid:"))
async def on_raid(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not await is_staff(callback.from_user.id, cfg, db):
        await callback.answer("⛔️ Réservé à l'équipe.", show_alert=True)
        return
    raid, choice = await db.get_setting("raid_en_cours") or {}, callback.data.removeprefix("raid:")
    if not raid:
        await callback.answer("C'est déjà réglé.", show_alert=True)
        await edit(callback, "<b>🚨 Un raid ?</b>\nRéglé.")
        return
    if choice == "ban":
        await callback.answer()
        await edit(callback, f"<b>⛔️ Bannir les {len(raid['ids'])} comptes arrivés pendant l'alerte ?</b>", _keyboard(sure=True))
        return
    await db.set_setting("raid_en_cours", None)  # avant toute autre attente : deux ordres au même instant, un seul compte
    _arrivals.clear()
    await callback.answer()
    word = "bannis" if choice == "sure" else "libérés"
    staff = Target.from_user(callback.from_user)
    await edit(callback, f"<b>🚨 Raid</b>\n{len(raid['ids'])} comptes {word} · {staff.mention}")
    await send_log(bot, cfg, f"#RAID\n{len(raid['ids'])} comptes {word}\n🛡 {staff.label}")
    background(_settle(raid["ids"], "ban" if choice == "sure" else "unmute", callback.from_user.id, bot, db, cfg))


async def _settle(people: list[int], action: str, by: int, bot: Bot, db: Database, cfg: Config) -> None:
    for user_id in people:
        try:
            await apply_sanction(action, user_id, None, bot, cfg)
            if action == "ban":  # libérer n'est pas faire confiance : le videur continue de lire leurs premiers messages
                await db.add_action("ban", user_id, by, "raid")
            else:
                await whisper_to(bot, cfg.chat_id, user_id, "✅ C'est ouvert, tu peux écrire. Bienvenue.")
        except TelegramAPIError as exc:
            log.warning("Raid : %s de %s impossible (%s)", action, user_id, exc)
        await asyncio.sleep(0.05)  # Telegram refuse les rafales
