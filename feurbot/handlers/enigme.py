"""/code : quatre personnages cachés par jour, les mêmes pour tout le groupe, cinq essais. Chacun joue sans que les autres voient."""

import asyncio
import random

from aiogram import Bot, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsMember
from ..targets import Target
from ..univers import CREATIONS, UNIVERS, emoji, tag
from ..utils import PREFIXES, edit, on_cooldown, whisper, whisper_to
from .recompenses import PERSOS, allowed, gift, progress
from .reglages import is_on

router = Router(name="enigme")

CAST, SIZE, TRIES = 8, 4, 5  # simulé : 86 % de réussite en jouant distrait, 100 % en jouant juste
MARKS = {"o": "🎯", "~": "👀", "x": "❌"}
BLANK = "\u2800"  # Telegram exige un texte de bouton : celui-ci ne se voit pas, seul le personnage reste
_lock = asyncio.Lock()


async def _today(db: Database) -> dict:
    """Le tirage du jour, gardé en base : le code du bot est public, il ne doit pas permettre de le deviner."""
    async with _lock:
        code = await db.get_setting("code", {})
        if code.get("day") != db.today():
            names = await allowed(db)
            cast = random.sample(names if len(names) >= CAST else PERSOS, CAST)
            code = {"day": db.today(), "cast": cast, "secret": "".join(random.sample("01234567", SIZE))}
            await db.set_setting("code", code)
        return code


def marks(guess: str, secret: str) -> str:
    """« o » bien placé, « ~ » présent ailleurs, « x » absent. Aucun personnage n'est en double."""
    return "".join("o" if mine == theirs else "~" if mine in secret else "x" for mine, theirs in zip(guess, secret))


def _grid(tries: list[str], secret: str) -> list[str]:
    return ["".join(MARKS[mark] for mark in marks(guess, secret)) for guess in tries]


def _button(text: str, data: str, **more) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=f"code:{data}", **more)


async def view(user_id: int, db: Database, picked: str = "") -> tuple[str, InlineKeyboardMarkup]:
    code = await _today(db)
    cast, secret, day = code["cast"], code["secret"], code["day"]
    tries, solved = await db.code_of(user_id, day)

    def faces(guess: str) -> str:
        return "".join(emoji(cast[int(i)]) for i in guess)

    lines = [f"{faces(guess)}  {row}" for guess, row in zip(tries, _grid(tries, secret))]
    menu = InlineKeyboardButton(text="Menu", callback_data="menu:accueil")
    if solved or len(tries) >= TRIES:
        streak = await db.code_streak(user_id)
        end = f"Trouvé en {len(tries)}." + (f" {streak} jours d'affilée." if streak > 1 else "") if solved else f"Raté. C'était {faces(secret)}"
        text = "<b>Code du jour</b>\n\n" + "\n".join(lines) + f"\n\n{end}\nLe prochain arrive à minuit."
        return text, InlineKeyboardMarkup(inline_keyboard=[[_button("Montrer ma grille", "partage", style="success"), menu]])

    known = {face: mark for guess in tries for face, mark in zip(guess, marks(guess, secret))}
    empty = tag(UNIVERS["vide"], "⬛")
    lines.append(faces(picked) + empty * (SIZE - len(picked)))
    text = (
        f"<b>Code du jour</b> · essai {len(tries) + 1} sur {TRIES}\n"
        "Quatre personnages différents. Lesquels, et dans quel ordre ?\n\n" + "\n".join(lines) +
        "\n\n<i>🎯 bien placé · 👀 mal placé · ❌ absent</i>"
    )
    buttons = [
        _button("·", f"choix:{day}:{picked}") if str(i) in picked else _button(
            BLANK, f"choix:{day}:{picked}{i}", icon_custom_emoji_id=CREATIONS[name]["emoji"],
            style={"x": "danger", None: None}.get(known.get(str(i)), "success"),
        )
        for i, name in enumerate(cast)
    ]
    last = [_button("Effacer", f"choix:{day}:"), menu] if picked else [menu]
    return text, InlineKeyboardMarkup(inline_keyboard=[buttons[:4], buttons[4:], last])


@router.message(Command("code", "enigme", "énigme", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_code(message: Message, db: Database) -> None:
    if not await is_on(db, "jeux"):
        await whisper(message, "⚔️ Jeux coupés.")
        return
    await whisper(message, *await view(message.from_user.id, db))


@router.callback_query(F.data.startswith("code:"))
async def on_code(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    _, choice, *rest = callback.data.split(":")
    user, message = callback.from_user, callback.message
    if choice == "partage":
        await _share(callback, bot, db, cfg)
        return
    if choice == "jouer":
        await callback.answer()
        screen = await view(user.id, db)
        if isinstance(message, Message) and not message.ephemeral_message_id and message.chat.type != ChatType.PRIVATE:
            await whisper_to(bot, message.chat.id, user.id, *screen)  # sous la grille d'un autre : chacun ouvre la sienne
        else:
            await edit(callback, *screen)
        return

    day, picked = rest
    said = None
    if day != db.today():
        said, picked = "Minuit est passé : nouveau code.", ""
    elif len(picked) == SIZE:
        said, picked = await _try(user.id, picked, bot, db, cfg), ""
    await callback.answer(said)
    await edit(callback, *await view(user.id, db, picked))
    if said == "Trouvé !":
        await progress(Target.from_user(user), bot, db, cfg)


async def _try(user_id: int, guess: str, bot: Bot, db: Database, cfg: Config) -> str | None:
    """Un essai complet. Retourne ce qu'il faut dire à la personne."""
    code = await _today(db)
    tries, solved = await db.code_of(user_id, code["day"])
    if solved or len(tries) >= TRIES or on_cooldown(f"code:{user_id}:{guess}", 3):  # double clic
        return None
    if guess in tries:
        return "Déjà essayé."
    tries.append(guess)
    solved = guess == code["secret"]
    await db.save_code(user_id, code["day"], tries, solved)
    if not solved:
        return "Raté pour aujourd'hui." if len(tries) >= TRIES else None
    await db.add_points(user_id, 12 - 2 * len(tries))
    if len(tries) <= 2:
        await db.bump(user_id, "code2")
    first = await db.solvers(code["day"]) == 1
    await gift(user_id, "Code trouvé, et avant tout le monde." if first else "Code trouvé.", bot, db, cfg, rare=first)
    return "Trouvé !"


async def _share(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    code, user = await _today(db), callback.from_user
    tries, solved = await db.code_of(user.id, code["day"])
    if not solved and len(tries) < TRIES:
        await callback.answer("Finis d'abord celui du jour.")
        return
    if await db.bump(user.id, "partage") > 1:
        await callback.answer("Déjà montré.")
        return
    await callback.answer("C'est dans le groupe")
    score = f"{len(tries) if solved else 'X'}/{TRIES}"
    await bot.send_message(
        cfg.chat_id, f"<b>Code du jour</b> · {Target.from_user(user).mention} {score}\n" + "\n".join(_grid(tries, code["secret"])),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[_button("À moi", "jouer", style="success")]]),
    )
