"""/collection : les personnages attrapés, les succès, et les doubles à donner (/donner, en réponse à quelqu'un)."""

import logging

from aiogram import Bot, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsMember
from ..progression import BADGES
from ..targets import Target, reply_error, resolve_target, target_from_id
from ..univers import CREATIONS, UNIVERS, duo, emoji, tag
from ..utils import PREFIXES, edit, on_cooldown, whisper, whisper_to
from .recompenses import PERSOS, RARES, describe, offer, progress

log = logging.getLogger(__name__)

router = Router(name="collection")

ORDER = [name for name in PERSOS if name not in RARES] + RARES  # les six rares ferment la dernière rangée
ROW = 8
GIFTS_PER_DAY = 5
HOW = "Un personnage passe de temps en temps dans le groupe. Le code du jour, les jeux et la chasse au feur en donnent aussi."


def _buttons(*rows: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=data) for text, data in row] for row in rows if row])


async def album(user_id: int, db: Database) -> tuple[str, InlineKeyboardMarkup]:
    owned = await db.owned(user_id)
    kept = [name for name in ORDER if name in owned]
    if not owned:
        text = f"{duo('Elle est où, ma collection ?', 'Nulle part. Mais le premier est pour moi.')}\n\n{HOW}"
        return text, _buttons([("Prendre mon premier personnage", "col:premier")], [("Mes succès", "col:succes"), ("Menu", "menu:accueil")])
    missing = tag(UNIVERS["vide"], "⬛")
    cells = [emoji(name) if name in owned else missing for name in ORDER]
    grid = "\n".join("".join(cells[i : i + ROW]) for i in range(0, len(cells), ROW))
    doubles = sum(count - 1 for count in owned.values())
    facts = [f"Rares {sum(name in owned for name in RARES)}/{len(RARES)}", f"Le groupe {len(await db.found() & set(PERSOS))}/{len(PERSOS)}"]
    if doubles:
        facts.insert(1, f"Doubles {doubles}")
    if "mega" in owned:
        facts.append(f"Mega FEUR ×{owned['mega']}")
    text = f"<b>Ta collection</b> · {len(kept)}/{len(PERSOS)}\n\n{grid}\n\n{' · '.join(facts)}"
    return text, _buttons([("Mes succès", "col:succes")], [*([("Donner un double", "col:donner")] if doubles else []), ("Menu", "menu:accueil")])


async def first(user_id: int, db: Database) -> str:
    """Le premier personnage est offert, une seule fois. Retourne ce qu'il faut dire à la personne."""
    if on_cooldown(f"premier:{user_id}", 10) or await db.owned(user_id):  # un double clic n'en donne pas deux
        return "Tu as déjà le tien. Les autres s'attrapent."
    name, _ = await offer(user_id, db)
    return f"Pour toi : {CREATIONS[name]['titre']}. Plus que {len(PERSOS) - (name in PERSOS)}."


async def badges(user_id: int, db: Database) -> tuple[str, InlineKeyboardMarkup]:
    won, stats = await db.badges(user_id), await db.record(user_id)
    lines = [f"<b>Tes succès</b> · {len(won)}/{len(BADGES)}"]
    if won:
        lines.append("".join(emoji(BADGES[name].face) for name in won if name in BADGES))
    # Les plus proches d'abord : c'est là qu'on a envie d'aller
    close = sorted((b for name, b in BADGES.items() if name not in won), key=lambda b: -min(stats.get(b.stat, 0) / b.goal, 1))
    if close:
        lines.append("\n<b>À ta portée</b>")
        lines += [f"{emoji(b.face)} <b>{b.title}</b> — {b.how.lower()} <i>({min(stats.get(b.stat, 0), b.goal)}/{b.goal})</i>" for b in close[:5]]
    return "\n".join(lines), _buttons([("Ma collection", "col:voir"), ("Menu", "menu:accueil")])


@router.message(Command("collection", "persos", "album", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_collection(message: Message, db: Database) -> None:
    await whisper(message, *await album(message.from_user.id, db))


@router.message(Command("donner", "offrir", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_give(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    target, _, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error or target is None:
        await reply_error(message, error, "Réponds à quelqu'un, ou <code>/donner @pseudo</code>")
        return
    if target.id == message.from_user.id or target.id == bot.id:
        await whisper(message, "J'ai déjà tout le monde, merci." if target.id == bot.id else "Te l'offrir à toi-même ? Triste.")
        return
    owned = await db.owned(message.from_user.id)
    doubles = [name for name in ORDER if owned.get(name, 0) > 1]
    if not doubles:
        await whisper(message, "Pas de double à donner. Tu gardes toujours le dernier exemplaire.")
        return
    buttons = [
        InlineKeyboardButton(text=f"×{owned[name] - 1}", icon_custom_emoji_id=CREATIONS[name]["emoji"], callback_data=f"don2:{name}:{target.id}")
        for name in doubles[:40]
    ]
    await whisper(message, f"Quel double pour {target.mention} ?", InlineKeyboardMarkup(inline_keyboard=[buttons[i : i + 5] for i in range(0, len(buttons), 5)]))


@router.callback_query(F.data.startswith("don2:"))
async def on_give(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    _, name, receiver = callback.data.split(":")
    giver, target = Target.from_user(callback.from_user), await target_from_id(int(receiver), bot, db, cfg)
    if name not in CREATIONS or target.id == giver.id or on_cooldown(f"don:{giver.id}", 2):  # une rafale d'appuis ne compte qu'une fois
        await callback.answer()
        return
    if await db.bumped(giver.id, "don") >= GIFTS_PER_DAY:
        await callback.answer(f"{GIFTS_PER_DAY} cadeaux par jour, pas plus. Même toi.", show_alert=True)
        return
    if not await db.give(giver.id, target.id, name):
        await callback.answer("Tu n'as plus ce double.", show_alert=True)
        return
    await db.bump(giver.id, "don")
    await callback.answer("Donné")
    await edit(callback, f"Donné à {target.mention} : {describe(name, True)}")
    await bot.send_message(cfg.chat_id, f"{giver.mention} offre {describe(name, True)} à {target.mention}")
    await progress(giver, bot, db, cfg)
    await progress(target, bot, db, cfg)


@router.callback_query(F.data.startswith("col:"))
async def on_album(callback: CallbackQuery, bot: Bot, db: Database) -> None:
    """Depuis son propre message privé, on tourne la page ; depuis un message public, chacun ouvre le sien."""
    choice, message = callback.data.removeprefix("col:"), callback.message
    if choice == "donner":
        await callback.answer("Réponds au message de quelqu'un avec /donner : tu choisiras le double.", show_alert=True)
        return
    if choice == "premier":
        await callback.answer(await first(callback.from_user.id, db), show_alert=True)
    view = await (badges if choice == "succes" else album)(callback.from_user.id, db)
    if choice != "premier":
        await callback.answer()
    if isinstance(message, Message) and not message.ephemeral_message_id and message.chat.type != ChatType.PRIVATE:
        await whisper_to(bot, message.chat.id, callback.from_user.id, *view)
    else:
        await edit(callback, *view)
