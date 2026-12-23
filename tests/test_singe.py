"""Un singe devant le bot : n'importe quelle commande, n'importe quel bouton, par n'importe qui, n'importe quand.

Rien n'est attendu de précis, sauf l'essentiel : aucune panne, et un bot qui marche encore après.
Plus long, pour chercher : SINGE=20000 python tests/smoke.py singe
"""

import asyncio
import os
import random
import time

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramNetworkError
from aiogram.filters import Command
from outils import BOSS, brain, complaints, hurry, reset, shorter

from feurbot import utils
from feurbot.handlers import erreurs, evenements, games, imposteur, proces

STEPS = int(os.getenv("SINGE", 500))
ARGS = ["", "", "", "@cible", "@inconnu", "1h", "2j trop drôle", "@cible 1h", "-1", "0", "99999999999999999999", "<b>", "&", "abc", "add coucou {mention}", "del 99", "del 1",
        "nomedia", "persos", "fixe", "film", "silence", "nom un texte", "10", "🔥", "é" * 300, "\u202e\u200d", "1-3", "reset", "on", "off"]
WORDS = ["quoi", "tu fais quoi", "QUOI ???", "feur", "feur !", "hein", "non", "pourquoi", "mdr 😂", "feurbot t'es qui", "@admin", "@admin venez", "#nom", "f", "e", "u", "r",
         "https://exemple.fr", "https://steamcommunlty.com/x", "écris moi en mp, livraison rapide", "a" * 4000, "\u200d", "zinzin", "deux mots", "<script>", "%s {} \\", "salut tout le monde",
         "je suis au bout du rouleau", "c'est l'heure du kebab", "🔥" * 60]
GAMES = ["duel", "duel", "proces", "imposteur", "roulette", "code", "quiadit", "debat"]
REFUSALS = (
    lambda method: TelegramBadRequest(method=method, message="Bad Request: not enough rights"),
    lambda method: TelegramBadRequest(method=method, message="Bad Request: message to be replied not found"),
    lambda method: TelegramBadRequest(method=method, message="Bad Request: quelque chose que personne n'a prévu"),
    lambda method: TelegramForbiddenError(method=method, message="Forbidden: bot was blocked by the user"),
    lambda method: TelegramNetworkError(method=method, message="ServerDisconnectedError"),
)


async def play(w, steps, refuse=0.0):
    """Le singe joue `steps` coups ; Telegram refuse une part `refuse` des actions. Retourne les pannes imprévues."""
    commands = sorted({
        name for router in w.dp.sub_routers for handler in router.message.handlers for flt in handler.filters
        for name in (flt.callback.commands if isinstance(flt.callback, Command) else ())
    } - {"restore"})
    modo = await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    crew = [BOSS, modo, await w.person("Chef", status="administrator"), *[await w.person(name, messages=80) for name in ("Ana", "Bob", "Cléo")],
            await w.person("Cible", username="cible"), await w.person("Neuf", messages=0), await w.person("Récent", messages=2, id=w.db._newest - 5)]
    heard = [w.message(BOSS, "premier message")]
    w.session.lag = lambda: random.choice((0, 0, 0.001, 0.003))
    w.session.fail = lambda method: random.choice(REFUSALS)(method) if random.random() < refuse else None
    broken = []
    for step in range(steps):
        who, move = random.choice(crew), random.random()
        extra = {"reply_to": random.choice(heard[-12:])} if random.random() < 0.4 else {}
        if random.random() < 0.15:
            extra["chat"] = who["id"]
        utils._cooldowns.clear() if random.random() < 0.3 else None
        what = ""
        try:
            if move < 0.4:
                name = random.choice(GAMES if random.random() < 0.3 else commands)
                what = f"{random.choice('/.')}{name} {random.choice(ARGS) if random.random() < 0.6 else ''}".strip()
                heard.append(await w.say(who, what, **extra))
            elif move < 0.62:
                what = random.choice(WORDS)
                heard.append(await w.say(who, what, **extra))
            elif move < 0.87 and w.session.shown:
                recent = [(data, text, markup) for data, text, markup in w.session.shown.values() if markup and any(b.callback_data for row in markup.inline_keyboard for b in row)]
                if recent:  # le plus souvent un des derniers messages, et parfois plusieurs personnes au même instant
                    data, text, markup = random.choice(recent[-3:] if random.random() < 0.7 else recent)
                    shown = {**data, "text": text or "carte", "reply_markup": markup.model_dump(exclude_none=True)}
                    buttons = [button.callback_data for row in markup.inline_keyboard for button in row if button.callback_data]
                    what = f"bouton {random.choice(buttons)}"
                    crowd = random.sample(crew, random.randint(3, len(crew))) if random.random() < 0.4 else [who]
                    await asyncio.gather(*(w.click(person, what[7:], shown) for person in crowd))
            elif move < 0.88:
                event = random.choice((evenements.wild, evenements.intruder, evenements._present))
                what = f"événement {event.__name__}"
                utils.background(event(w.bot, w.db, w.cfg))
            elif move < 0.91:
                what = "réaction"
                await w.react(who, random.choice(heard), now=random.choice((("🔥",), ("😂", "❤"), ())))
            elif move < 0.94:
                what = "arrivée ou départ"
                someone = await w.person("Passant", messages=None)
                before, after, by = random.choice((("left", "member", someone), ("member", "left", someone), ("member", "kicked", BOSS), ("member", "restricted", BOSS)))
                await w.change(someone, before, after, by=by)
            elif move < 0.97:
                what = "message modifié"
                await w.feed(edited_message=w.message(who, random.choice(WORDS), edit_date=int(time.time())))
            else:
                what = "média"
                heard.append(await w.say(who, **random.choice((
                    {"photo": [{"file_id": "P", "file_unique_id": "p", "width": 9, "height": 9}], "caption": "quoi"},
                    {"sticker": {"file_id": "S", "file_unique_id": "s", "type": "regular", "width": 9, "height": 9, "is_animated": False, "is_video": False, "emoji": "🔥"}},
                    {"voice": {"file_id": "V", "file_unique_id": "v", "duration": 3}}, {"contact": {"phone_number": "+33", "first_name": "X"}},
                ))))
        except Exception as error:  # noqa: BLE001 : tout ce qui remonte jusqu'ici aurait arrêté le bot
            broken.append(f"coup {step}, {who['first_name']}, « {what[:60]} » : {type(error).__name__} {str(error)[:200]}")
        broken += [f"coup {step}, {who['first_name']}, « {what[:60]} » : {line}" for _, line in erreurs.recent if refuse == 0 or "Telegram" not in line]
        erreurs.recent.clear()
        if len(w.session.shown) > 60:
            for key in list(w.session.shown)[:30]:
                del w.session.shown[key]
        await asyncio.sleep(0)
    w.session.fail, w.session.lag = None, lambda: 0
    await w.db.remove_mod(modo["id"])
    return broken


async def quick(w, steps, refuse=0.0):
    """Les attentes des jeux passent en un clin d'œil, et à la fin plus rien ne doit traîner."""
    before = set(utils._background)
    with hurry(), shorter(imposteur, LOBBY=0.03, TURN=0.03, BALLOT=0.03), brain('{"categorie": "ok", "sur": 10, "defense": "non", "accusation": "si"}'):
        broken = await play(w, steps, refuse)
        for _ in range(3000):
            if utils._background <= before:
                break
            await asyncio.sleep(1)
    stuck = {"imposteur": imposteur._games, "duel": games._duels, "procès": proces._case, "en fond": utils._background - before}
    return broken + [f"resté coincé après coup, {name} : {str(left)[:300]}" for name, left in stuck.items() if left]


async def still_fine(w):
    """Rien n'est resté coincé : on parle, on joue, on sanctionne, comme si de rien n'était."""
    settings = {row["key"] for row in await w.db.conn.execute_fetchall("SELECT key FROM settings")}
    for key in settings - {"antiflood", "chasse"}:
        await w.db.set_setting(key, None)  # le singe a pu tout couper dans /reglages
    await w.db.set_setting("antiflood", "off")
    await w.db.set_setting("chasse", 0)
    reset(w)
    one, two = await w.person("Un"), await w.person("Deux")
    await w.say(one, "/flocko")
    assert "%" in w.public()[0]
    word = await w.say(two, "bonjour")
    await w.say(one, "/duel", reply_to=word)
    assert "défie" in w.public()[0] or "duel" in w.public()[0].lower(), w.public()
    await w.say(one, "/proces", reply_to=word)
    assert any("Coupable" in label for label in w.buttons()), w.public()
    await w.say(one, "/imposteur")
    await asyncio.sleep(0.01)
    assert any("Je joue" in label for label in w.buttons())
    await w.say(BOSS, f"/mute {two['id']} 1h test")
    assert w.of("RestrictChatMember") and "Mute" in w.public()[0]


async def test_singe(w):
    """Sans panne de Telegram : la moindre erreur est la nôtre."""
    random.seed(int(os.getenv("GRAINE", 7)))
    broken = await quick(w, STEPS)
    assert not broken, "\n" + "\n".join(broken[:12])
    await still_fine(w)


async def test_singe_et_telegram_refuse(w):
    """Un refus sur cinq actions : ce que Telegram refuse n'est pas notre faute, mais rien ne doit se coincer."""
    w.may_break = True
    random.seed(int(os.getenv("GRAINE", 11)))
    broken = await quick(w, STEPS, refuse=0.2)
    assert not broken, "\n" + "\n".join(broken[:12])
    assert not [line for line in complaints.heard if "Telegram" not in line and "Panne sur" not in line], complaints.heard[:5]
    await still_fine(w)
    w.may_break = True
