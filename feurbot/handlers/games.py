"""Jeux qui piquent un peu : la roulette, avec un seul barillet pour tout le groupe, et le duel au réflexe, avec une couronne à prendre."""

import asyncio
import logging
import random
import time
from dataclasses import dataclass, field

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsMember
from ..jokes import ROULETTE_DEAD, ROULETTE_SAFE
from ..moteur import draw
from ..targets import Target, reply_error, resolve_target, target_from_id
from ..utils import PREFIXES, edit, group_admin_ids, in_chat, too_fast, whisper
from .moderation import apply_sanction
from .recompenses import gift, progress
from .reglages import is_on

log = logging.getLogger(__name__)

router = Router(name="games")

GAME_MUTE = 60  # secondes
ACCEPT_WITHIN = 300
SUSPENSE = (2, 5)  # secondes avant la première surprise
TEASE = (1, 2.5)  # secondes entre deux fausses alertes
SHOOT_WITHIN = 15
TOO_EARLY = 0.15  # personne ne lit et ne touche l'écran plus vite : le tir était parti avant le signal
PAID_WINS = 3  # duels gagnés payés en points par jour
CROWN_HOLDS = 72 * 3600  # sans duel gagné pendant ce temps, la couronne tombe
FEINTS = ["FEUILLE !", "FEUTRE !", "FEUR !", "FEUILLETÉ !", "FAUX !"]
SIGNAL = "🔥 <b>FEU !</b>"


async def closed(message: Message, db: Database) -> bool:
    """Un jeu ne se lance pas ici, ou pas maintenant : la personne sait pourquoi."""
    if message.chat.type == ChatType.PRIVATE:
        await whisper(message, "⚔️ Seulement dans le groupe.")
    elif not await is_on(db, "jeux"):
        await whisper(message, "⚔️ Jeux coupés.")
    else:
        return False
    return True


async def _game_mute(user_id: int, reason: str, bot: Bot, db: Database, cfg: Config) -> bool:
    """Mute de jeu d'une minute. False si la personne est admin Telegram (intouchable)."""
    if user_id in await group_admin_ids(bot, cfg):
        return False
    until = int(time.time()) + GAME_MUTE
    try:
        member = await bot.get_chat_member(cfg.chat_id, user_id)
        if not in_chat(member) or (member.status == ChatMemberStatus.RESTRICTED and not member.can_send_messages):
            return True  # déjà muet ou banni : perdre un duel ne remplace pas sa vraie sanction par une minute
        await apply_sanction("mute", user_id, until, bot, cfg)
    except TelegramAPIError as exc:
        log.warning("Mute de jeu impossible pour %s : %s", user_id, exc)
        return False
    await db.add_action("jail", user_id, None, reason, GAME_MUTE, until)
    return True


# --- Roulette : le danger monte à chaque coup, la récompense aussi ---

_barrel: list[bool] = []  # coups restants, dont un seul est une balle


@router.message(Command("roulette", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_roulette(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    if await closed(message, db) or await too_fast(message, f"roulette:{message.from_user.id}", 10):
        return
    if len(_barrel) < 2:  # neuf, ou plus que la balle : personne ne tirerait un coup perdu d'avance
        _barrel[:] = random.sample([True] + [False] * 5, 6)
    risk, dead = len(_barrel), _barrel.pop()
    player = Target.from_user(message.from_user)
    streak = await db.get_setting("roulette", {"serie": 0, "record": 0})
    if dead:
        _barrel.clear()
        await db.set_setting("roulette", {"serie": 0, "record": max(streak["record"], streak["serie"])})
        record = f"\nRecord du groupe : <b>{streak['serie']} clics</b> de suite." if streak["serie"] > max(streak["record"], 7) else ""
        if await _game_mute(player.id, "roulette", bot, db, cfg):
            await message.reply(f"💥 {draw('pan', ROULETTE_DEAD).format(mention=player.mention)}{record}")
        else:
            await message.reply(f"💥 PAN ! {player.mention} est admin : gilet pare-balles.{record}")
        return
    await db.set_setting("roulette", {**streak, "serie": streak["serie"] + 1})
    await db.bump(player.id, "survie")
    left = len(_barrel)
    if left < 2:
        after = "Il ne restait que la balle. Barillet rechargé."
    else:
        after = f"Coup suivant : 1 chance sur {left}" + (", et un personnage si tu survis" if left <= 3 else "")
    await message.reply(f"🔫 {draw('clic', ROULETTE_SAFE)}\n<i>{after}</i>")
    if risk <= 3 and await db.bump(player.id, "roulette payée") == 1:
        await gift(player.id, f"1 chance sur {risk} d'y passer, et tu es là.", bot, db, cfg)
    await progress(player, bot, db, cfg)


# --- La couronne : elle va au vainqueur, se perd en perdant, en fuyant, ou en ne se battant plus ---


async def crown(db: Database) -> dict | None:
    """{"id", "since", "won"} : qui la porte, règne compté jusqu'où, dernier duel gagné. None : elle est à terre."""
    held = await db.get_setting("couronne")
    if held and time.time() - held["won"] > CROWN_HOLDS:
        await _pass_crown(held, None, db)
        return None
    return held


async def _pass_crown(held: dict | None, now_held: dict | None, db: Database) -> None:
    """La couronne d'abord, le règne ensuite : un duel qui finit pendant qu'on compte ne se la fait pas reprendre."""
    await db.set_setting("couronne", now_held)
    minutes = int(time.time() - held["since"]) // 60 if held else 0
    if minutes > 0:
        await db.bump(held["id"], "regne", minutes)


async def settle_crown(db: Database) -> None:
    """Le règne en cours compte aussi : à appeler avant de montrer un classement."""
    held = await crown(db)
    whole = int(time.time() - held["since"]) // 60 * 60 if held else 0  # minutes entières : le reste comptera la prochaine fois
    if whole:
        await _pass_crown(held, {**held, "since": held["since"] + whole}, db)


async def _claim_crown(winner: int, loser: int, db: Database) -> str:
    """Après une victoire. Retourne la ligne à ajouter au résultat."""
    held, now = await crown(db), int(time.time())
    if held and held["id"] == winner:
        await db.set_setting("couronne", {**held, "won": now})
        return "\n👑 La couronne ne bouge pas."
    if held and held["id"] != loser:
        return ""
    await _pass_crown(held, {"id": winner, "since": now, "won": now}, db)
    await db.bump(winner, "couronne")
    return "\n👑 <b>La couronne change de tête.</b>" if held else "\n👑 <b>La couronne était à terre. Plus maintenant.</b>"


# --- Duel : au signal, le premier qui tire gagne. Tirer sur une fausse alerte, c'est perdre ---


@dataclass
class Duel:
    signal: float = 0.0  # instant du « FEU », 0 tant qu'il n'est pas donné
    over: bool = False
    screen: asyncio.Lock = field(default_factory=asyncio.Lock)  # un seul changement d'écran à la fois


_duels: dict[int, Duel] = {}  # message -> duel en cours


@router.message(Command("duel", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_duel(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    if await closed(message, db):
        return
    target, _, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error or target is None:
        await reply_error(message, error, "Réponds à quelqu'un, ou <code>/duel @pseudo</code>")
        return
    if target.id in (message.from_user.id, bot.id):
        await whisper(message, "⚔️ Contre moi ? Non." if target.id == bot.id else "⚔️ Contre toi-même ?")
        return
    if await too_fast(message, f"duel:{message.from_user.id}", 30):
        return
    data = f"{message.from_user.id}:{target.id}:{int(time.time())}"
    held = await crown(db)
    stake = "\n👑 La couronne est en jeu." if held is None or held["id"] in (target.id, message.from_user.id) else ""
    await message.reply(
        f"⚔️ {Target.from_user(message.from_user).mention} défie {target.mention}\n"
        f"Au mot FEU, le premier qui tire gagne. L'autre se tait 1 min.{stake}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="⚔️ J'accepte", style="success", callback_data=f"duel:ok:{data}"),
            InlineKeyboardButton(text="👢 Je fuis", style="danger", callback_data=f"duel:no:{data}"),
        ]]),
    )


@router.callback_query(F.data.startswith("duel:"))
async def on_duel(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not isinstance(callback.message, Message) or callback.message.ephemeral_message_id:
        await callback.answer("⏳ Duel expiré.", show_alert=True)  # un duel se joue devant tout le monde
        return
    _, choice, challenger, opponent, created = callback.data.split(":")
    challenger, opponent = int(challenger), int(opponent)
    players = (challenger, opponent) if choice == "shoot" else (opponent,)
    if callback.from_user.id not in players:
        await callback.answer("👀 Pas ton duel.", show_alert=True)
        return
    if choice == "shoot":
        await _shoot(callback, challenger, opponent, bot, db, cfg)
        return

    key = callback.message.message_id
    if key in _duels:
        await callback.answer()  # double clic : le duel est déjà lancé
        return
    a = await target_from_id(challenger, bot, db, cfg)
    b = Target.from_user(callback.from_user)
    await callback.answer()
    if time.time() - int(created) > ACCEPT_WITHIN:
        await edit(callback, "⏳ Duel expiré.")
    elif choice == "no":
        held = await crown(db)
        lost = await _claim_crown(a.id, b.id, db) if held and held["id"] == b.id else ""
        await edit(callback, f"👢 {b.mention} <b>fuit</b> devant {a.mention}. 🤡{lost}")
    elif key not in _duels:
        await _fight(callback, f"⚔️ {a.mention} contre {b.mention}", f"duel:shoot:{challenger}:{opponent}:{created}")


async def _fight(callback: CallbackQuery, title: str, shoot: str) -> None:
    key = callback.message.message_id
    duel = _duels[key] = Duel()
    trigger = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔫 Tirer", style="danger", callback_data=shoot)]])
    feints = random.sample(FEINTS, random.choice((0, 1, 1, 2)))
    screens = ["<i>Main sur l'arme. On tire au mot FEU, pas avant.</i>", *(f"<b>{feint}</b>" for feint in feints), SIGNAL]
    try:
        for step, text in enumerate(screens):
            async with duel.screen:
                if duel.over:
                    return
                if text == SIGNAL:
                    duel.signal = time.monotonic()
                await edit(callback, f"{title}\n{text}", trigger)
            await asyncio.sleep(SHOOT_WITHIN if text == SIGNAL else random.uniform(*(TEASE if step else SUSPENSE)))
        if not duel.over:
            duel.over = True
            await edit(callback, f"{title}\n🤡 Personne n'a tiré. Deux lâches.")
    finally:
        _duels.pop(key, None)


async def _shoot(callback: CallbackQuery, challenger: int, opponent: int, bot: Bot, db: Database, cfg: Config) -> None:
    now, duel = time.monotonic(), _duels.get(callback.message.message_id)
    if duel is None or duel.over:
        await callback.answer("💥 Trop tard.")
        return
    duel.over = True  # avant toute attente : un seul tir compte
    delay = now - duel.signal if duel.signal else 0
    early = delay < TOO_EARLY
    await callback.answer("Trop tôt !" if early else "🎯 Touché !")
    shooter = Target.from_user(callback.from_user)
    other = await target_from_id(opponent if shooter.id == challenger else challenger, bot, db, cfg)
    winner, loser = (other, shooter) if early else (shooter, other)
    if early:
        story = f"🏆 {winner.mention} n'a pas bougé. {loser.mention} a tiré avant le mot."
    else:
        seconds = f"{delay:.2f}".replace(".", ",")
        story = f"🏆 {winner.mention} a tiré en {seconds} s"
    if await db.bump(winner.id, "duel") <= PAID_WINS:
        await db.add_points(winner.id, 5)
    crowned = await _claim_crown(winner.id, loser.id, db)
    muted = await _game_mute(loser.id, "duel", bot, db, cfg)
    outcome = f"💥 {loser.mention} se tait 1 min" if muted else f"🛡 {loser.mention} est admin : aucun effet"
    async with duel.screen:  # un changement d'écran déjà parti ne doit pas recouvrir le résultat
        await edit(callback, f"{story}\n{outcome}{crowned}")
    await progress(winner, bot, db, cfg)
