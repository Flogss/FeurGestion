"""Ce qui arrive tout seul (personnages, QUOI, intrus, cadeaux) et la collection qui va avec."""

import asyncio
import random
import re
import time
from contextlib import contextmanager
from datetime import datetime

from faux_telegram import CHAT
from outils import BOSS, luck, near

from feurbot import moteur, progression, univers, utils
from feurbot.handlers import chasse, collection, evenements, recompenses


@contextmanager
def shorter(module, **values):
    """Le temps d'un test, des attentes plus courtes."""
    real = {name: getattr(module, name) for name in values}
    vars(module).update(values)
    try:
        yield
    finally:
        vars(module).update(real)


def bubbles(w):
    return [call.text or "" for call in w.of("AnswerCallbackQuery")]


async def crowd(w, size=3):
    """Assez de monde qui parle pour que le groupe soit réveillé."""
    people = [await w.person(f"Bavard {i}") for i in range(size)]
    for i in range(24):
        moteur.pulse.hear(people[i % size]["id"])
    return people


async def test_apparition_quand(w):
    """Jamais dans un groupe endormi, jamais deux à la suite, et pas plus que le réglage par jour."""
    started = []

    async def say(someone, text):
        await w.say(someone, text)
        await asyncio.sleep(0.001)  # l'apparition démarre en arrière-plan

    async def fake(bot, db, cfg):
        started.append(1)

    await w.db.conn.execute("DELETE FROM usage")
    await w.db.set_setting("evenements", False)
    with shorter(evenements, wild=fake, intruder=fake), shorter(chasse, arrival=fake):
        loner = await w.person("Seul")
        with luck(0):
            for _ in range(5):
                await say(loner, "il y a quelqu'un")
            assert not started, "une personne seule n'est pas un groupe"
            people = await crowd(w)
            await say(people[0], "salut tout le monde")
            assert len(started) == 1
            await say(people[1], "salut salut")
            assert len(started) == 1, "pas deux à la suite"
            for _ in range(4):
                utils._cooldowns.pop("apparition")
                await say(people[2], "re")
            assert len(started) == evenements.PER_DAY["normales"], "le nombre par jour est limité"
            await w.db.conn.execute("DELETE FROM usage")
            await w.db.set_setting("apparitions", "jamais")
            utils._cooldowns.clear()
            await say(people[0], "re")
            await w.db.set_setting("apparitions", "normales")
            moteur.pulse.hush(60)
            await say(people[0], "re")
            assert len(started) == 3, "coupées ou silence demandé : rien"
        moteur.pulse.quiet_until = float("-inf")
        with luck(0.99):
            await say(people[0], "re")
            assert len(started) == 3
    await w.db.set_setting("evenements", True)


async def test_personnage_sauvage(w):
    lucky, clumsy, late = await w.person("Chanceux"), await w.person("Maladroit"), await w.person("Tardif")
    with luck(0.5):  # ni Mega, ni rare
        task = asyncio.create_task(evenements.wild(w.bot, w.db, w.cfg))
        await asyncio.sleep(0.01)
    sticker = w.of("SendSticker")[-1]
    name = next(name for name, item in univers.CREATIONS.items() if item["sticker"] == sticker.sticker)
    assert sticker.disable_notification and name not in recompenses.RARES and w.buttons() == {"Attraper": "success"}
    with luck(0.1):
        await w.press(clumsy, "Attraper")
        assert "filé" in bubbles(w)[0] and not await w.db.owned(clumsy["id"])
        await w.press(clumsy, "Attraper")
        assert "méfie" in bubbles(w)[0], "un seul essai par personne"
    button, message = sticker.reply_markup.inline_keyboard[0][0].callback_data, list(w.session.shown.values())[-1][0]
    with luck(0.9):
        await asyncio.gather(w.click(lucky, button, {**message, "text": "x"}), w.click(late, button, {**message, "text": "x"}))
    owners = [someone for someone in (lucky, late) if await w.db.owned(someone["id"])]
    assert len(owners) == 1, "deux touchers en même temps : un seul gagnant"
    assert list(w.buttons()) == [f"Attrapé par {owners[0]['first_name']}"]
    await w.press(clumsy, "Attrapé par")
    assert "Nulle part" in w.whispers(clumsy)[0], "le bouton montre à chacun sa propre collection, pour lui seul"
    task.cancel()

    with shorter(evenements, WILD_STAYS=0.02):
        await evenements.wild(w.bot, w.db, w.cfg)
        assert w.of("DeleteMessage"), "personne n'en veut : il s'en va sans laisser de trace"
    await w.click(late, "prise:rire")
    assert "parti" in bubbles(w)[0] and w.of("DeleteMessage"), "un vieux personnage d'avant un redémarrage"


async def test_quoi_debarque(w):
    """QUOI arrive seul : le premier « feur » gagne un personnage ; sinon FEUR s'en charge."""
    hunter = await w.person("Chasseur")
    with shorter(chasse, ARRIVAL=1):
        task = asyncio.create_task(chasse.arrival(w.bot, w.db, w.cfg))
        await asyncio.sleep(0.02)
        assert w.of("SendSticker")[-1].sticker == univers.CREATIONS["quoi"]["sticker"]
        await w.say(hunter, "FEUR")
        assert "🏆" in w.reactions() and "Premier à répondre" in w.whispers(hunter)[0] and len(await w.db.owned(hunter["id"])) == 1
        await task
        assert not w.of("SendSticker"), "il a eu sa réponse"
        before = await w.db.bumped(w.bot.id, "feur")
        await chasse.arrival(w.bot, w.db, w.cfg)
        assert [c.sticker for c in w.of("SendSticker")] == [univers.CREATIONS["quoi"]["sticker"], univers.CREATIONS["feur"]["sticker"]]
        assert await w.db.bumped(w.bot.id, "feur") == before + 1


async def test_intrus(w):
    sharp, blind = await w.person("Attentif"), await w.person("Distrait")
    with shorter(evenements, LOOK=0.01, THINK=0.3):
        task = asyncio.create_task(evenements.intruder(w.bot, w.db, w.cfg))
        await asyncio.sleep(0.05)
        shown = re.findall(r'emoji-id="(\d+)"', w.of("SendMessage")[-1].text)
        buttons = w.of("EditMessageText")[-1].reply_markup.inline_keyboard
        asked = {button.text: button.icon_custom_emoji_id for row in buttons for button in row}
        odd = [text for text, face in asked.items() if face not in shown]
        assert len(shown) == 6 and len(asked) == 4 and len(odd) == 1, "trois étaient là, un seul n'y était pas"
        wrong = next(text for text in asked if text not in odd)
        await w.press(blind, wrong)
        assert "Raté" in bubbles(w)[0]
        await w.press(blind, odd[0])
        assert "déjà grillé" in bubbles(w)[0] and not await w.db.owned(blind["id"]), "un essai chacun"
        await w.press(sharp, odd[0])
        assert "l'œil" in w.of("EditMessageText")[0].text and len(await w.db.owned(sharp["id"])) == 1
        await task
        assert not evenements._riddles
        await evenements.intruder(w.bot, w.db, w.cfg)
        assert "reparti" in w.of("EditMessageText")[-1].text, "sans réponse, la solution s'affiche"
    await w.click(sharp, "intrus:0")
    assert "Trop tard" in bubbles(w)[0]


async def test_chaine(w):
    """F, E, U, R : une lettre par message, jamais deux de suite par la même personne, à trois au moins."""
    a, b, c = await w.person("A"), await w.person("B"), await w.person("C")
    points = {someone["id"]: w.db.points_of(someone["id"]) for someone in (a, b, c)}
    for who, letter in ((a, "F"), (b, "e"), (c, "U")):
        await w.say(who, letter)
        assert not w.public()
    assert w.reactions() == ["👀"]
    await w.say(a, "r")
    assert "à 3" in w.public()[0] and univers.mega() in w.public()[0]
    assert all(w.db.points_of(user) >= before + evenements.CHAIN_POINTS for user, before in points.items())
    for letters in (((a, "f"), (a, "e"), (b, "u"), (c, "r")), ((a, "f"), (b, "e"), (c, "attends"), (a, "u"), (b, "r")), ((a, "e"), (b, "u"), (c, "r"))):
        utils._cooldowns.clear()
        for who, letter in letters:
            await w.say(who, letter)
        assert not w.public(), f"chaîne cassée : {[letter for _, letter in letters]}"
    for who, letter in ((a, "f"), (b, "e"), (a, "u"), (b, "r")):
        await w.say(who, letter)
    assert not w.public(), "à deux, ça ne compte pas"


@contextmanager
def day(name):
    real, moteur.special_day = moteur.special_day, lambda date: name
    try:
        yield
    finally:
        moteur.special_day = real


async def test_cadeau(w):
    """Un message par jour de fête, un personnage par personne."""
    people = await crowd(w)
    await w.db.conn.execute("DELETE FROM usage")
    hour = datetime.now(w.cfg.tz).hour
    with day("noel"), luck(0.99), shorter(evenements, PRESENT_HOUR=min(hour + 1, 24)):
        await w.say(people[0], "joyeux noël")
        assert not w.public(), "trop tôt le matin"
    with day("noel"), luck(0.99), shorter(evenements, PRESENT_HOUR=0):
        await w.say(people[0], "joyeux noël")
        assert "sapin" in w.public()[0] and w.buttons() == {"Ouvrir mon cadeau": "danger"}
        utils._cooldowns.clear()
        await w.say(people[1], "joyeux noël à tous")
        assert not w.public(), "un seul message dans la journée, même après un redémarrage"
        moteur.pulse.said.clear()
        await w.press(people[0], "Ouvrir")
        assert w.alerts() and "collection" in w.alerts()[0] and len(await w.db.owned(people[0]["id"])) == 1
        assert "1 déjà ouvert" in next(iter(w.buttons()))
        await w.press(people[0], "Ouvrir")
        assert "déjà ouvert" in w.alerts()[0] and sum((await w.db.owned(people[0]["id"])).values()) == 1
    with day(None):
        await w.click(people[2], "cadeau")
        assert "finie" in w.alerts()[0] and not await w.db.owned(people[2]["id"])
    with day("vendredi13"), luck(0.1):
        await w.click(people[2], "cadeau")
        assert "Vide" in w.alerts()[0] and not await w.db.owned(people[2]["id"])
    assert all(len(line) < 60 for lines in evenements.PRESENTS.values() for line in lines)


async def test_legende_du_jour(w):
    await w.db.conn.execute("DELETE FROM usage")
    fan, other = await w.person("Discret"), await w.person("Autre")
    with luck(0.03):
        await w.say(fan, "bonjour")
        assert any("ma légende" in text for text in w.whispers(fan)) and not w.public()
        await w.say(other, "bonjour")
        assert not any("ma légende" in text for text in w.whispers(other)), "une seule par jour"
    await w.say(fan, "ça va")
    assert w.reactions() == ["🔥"]


# ---------------------------------------------------------------- Collection


async def test_collection(w):
    member, other = await w.person("Collectionneur"), await w.person("Autre")
    await w.say(member, "/collection")
    assert "Nulle part" in w.whispers(member)[0] and not w.public()
    await w.press(member, "premier personnage")
    assert "Pour toi" in w.alerts()[0] and sum((await w.db.owned(member["id"])).values()) == 1
    assert "1/40" in w.of("EditEphemeralMessageText")[-1].text or "0/40" in w.of("EditEphemeralMessageText")[-1].text
    assert "Tu as déjà" in await collection.first(member["id"], w.db), "le premier n'est offert qu'une fois"
    for name in recompenses.PERSOS:
        await w.db.catch(member["id"], name)
    await w.say(member, "/collection")
    text = w.whispers(member)[0]
    assert "40/40" in text and "Rares 6/6" in text and text.count("<tg-emoji") == 40
    await w.press(member, "Mes succès")
    assert "Tes succès" in w.of("EditEphemeralMessageText")[0].text
    await w.press(member, "Ma collection")
    await w.dm(other, "/collection")
    assert w.whispers(other), "marche aussi en privé"
    await w.say(await w.person("Nouveau", messages=0), "salut")
    assert w.reactions() == ["🤗"], "le tout premier message de quelqu'un est accueilli"


async def test_donner(w):
    giver, friend = await w.person("Généreux"), await w.person("Ami")
    await w.say(giver, "/donner")
    assert "Réponds à quelqu'un" in w.whispers(giver)[0]
    await w.db.catch(giver["id"], "rire")
    await w.say(giver, f"/donner {friend['id']}")
    assert "Pas de double" in w.whispers(giver)[0], "on ne donne jamais son dernier exemplaire"
    await w.say(giver, f"/donner {giver['id']}")
    assert "toi-même" in w.whispers(giver)[0]
    for _ in range(collection.GIFTS_PER_DAY + 2):
        await w.db.catch(giver["id"], "rire")
    await w.say(giver, "/donner", reply_to=w.message(friend, "salut"))
    assert "Quel double" in w.whispers(giver)[0] and list(w.buttons()) == [f"×{collection.GIFTS_PER_DAY + 2}"]
    data = f"don2:rire:{friend['id']}"
    for _ in range(collection.GIFTS_PER_DAY):
        await w.click(giver, data)
        assert "offre" in w.public()[0] and "Mort de rire" in w.public()[0]
    await w.click(giver, data)
    assert "par jour" in w.alerts()[0] and not w.public()
    assert (await w.db.owned(friend["id"]))["rire"] == collection.GIFTS_PER_DAY and (await w.db.owned(giver["id"]))["rire"] == 3
    assert "seigneur" in await w.db.badges(giver["id"])
    broke = await w.person("Fauché")
    await w.db.catch(broke["id"], "rire")
    await w.click(broke, data)
    assert "plus ce double" in w.alerts()[0] and not w.public()


async def test_progression(w):
    """Titres : les points d'avant la V3 sont repris, et chaque titre ne s'annonce qu'une fois."""
    assert progression.title_of(0) == ("Fantôme", 1) and progression.title_of(2500) == ("Feur Suprême", None)
    assert all(len(title) <= 16 for title in (*progression.TITLES.values(), progression.CROWNED)), "Telegram limite l'étiquette à 16 caractères"
    member = await w.person("Montant", messages=48)
    await w.say(member, "un")
    assert not w.public()
    await w.db.add_points(member["id"], 5)
    await w.say(member, "deux")
    assert "devient <b>Habitué</b>" in w.public()[0], "un titre gagné en jouant s'annonce au message suivant"
    from feurbot.handlers import profil
    profil._tagged.clear()  # redémarrage
    await w.say(member, "trois")
    assert not w.public(), "pas deux fois, même après un redémarrage"
    await w.db.set_setting("couronne", {"id": member["id"], "since": int(time.time())})
    await w.say(member, "quatre")
    assert w.of("SetChatMemberTag")[0].tag == progression.CROWNED and not w.public()
    await w.db.set_setting("couronne", None)
    await w.say(member, "cinq", sender_tag=progression.CROWNED)
    assert w.of("SetChatMemberTag")[0].tag == "Habitué" and not w.public(), "couronne perdue : le titre revient sans annonce"


async def test_accueil_cadeau(w):
    """Le nouveau reçoit son premier personnage et la règle du jeu, les autres le saluent."""
    await w.db.set_setting("welcome", {})  # un autre test a pu la couper
    newcomer, *others = [await w.person(name, messages=None) for name in ("Nouveau", "A", "B")]
    await w.join(newcomer)
    assert {"Mon premier personnage", "Saluer"} <= set(w.buttons())
    await w.press(others[0], "Mon premier personnage")
    assert "son cadeau" in bubbles(w)[0]
    await w.press(newcomer, "Saluer")
    assert "toi-même" in bubbles(w)[0]
    await w.press(others[0], "Saluer")
    assert "Saluer · 1" in w.buttons() and await w.db.bumped(others[0]["id"], "salut") == 1
    await w.press(others[0], "Saluer")
    assert "déjà dit bonjour" in bubbles(w)[0] and await w.db.bumped(others[0]["id"], "salut") == 1
    await w.press(newcomer, "Mon premier personnage")
    assert "Pour toi" in w.alerts()[0] and "plus rapide que moi" in w.whispers(newcomer)[0] and not w.public()
    await w.press(newcomer, "Mon premier personnage")
    assert "déjà le tien" in w.alerts()[0]
    await w.db.set_setting("accueil", False)
    await w.join(await w.person("Autre nouveau", messages=None))
    assert "Saluer" not in w.buttons()
    await w.db.set_setting("accueil", True)


async def test_tirage(w):
    """Un personnage caché par les admins ne sort plus ; ceux qui manquent sortent plus souvent."""
    member = await w.person("Joueur")
    await w.db.set_setting("persos_caches", [name for name in recompenses.PERSOS if name not in ("rire", "rage")])
    drawn = {await recompenses.pick(member["id"], w.db) for _ in range(80)}
    assert drawn <= {"rire", "rage", "mega"} and {"rire", "rage"} <= drawn
    await w.db.set_setting("persos_caches", [])
    for name in recompenses.PERSOS:
        if name != "danse":
            await w.db.catch(member["id"], name)
    drawn = [await recompenses.pick(member["id"], w.db) for _ in range(400)]
    assert drawn.count("danse") > 25, "le dernier qui manque finit par sortir"
    assert random.random() < 1 and near(time.time(), 0) and CHAT and BOSS
