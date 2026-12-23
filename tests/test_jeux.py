"""Les jeux : roulette, duel et couronne, code du jour, procès, imposteur, et les tirages spéciaux du flocko."""

import asyncio
import json
import random
import time

from faux_telegram import BOT_ID, CHAT
from outils import DAY, brain, bubbles, free, luck, near, shorter

from feurbot import moteur, univers, utils
from feurbot.ai import AIError
from feurbot.handlers import enigme, games, imposteur, proces
from feurbot.targets import Target


async def points(w, user):
    return await w.db.bumped(user["id"], "points")


def last(w):
    """Le texte du message du bot touché en dernier."""
    return list(w.session.shown.values())[-1][1]


def shows(w, text):
    """Ce texte est-il encore visible quelque part, dans l'état actuel des messages du bot ?"""
    return any(text in (shown[1] or "") for shown in w.session.shown.values())


def edited(w):
    return w.of("EditMessageText")[-1].text


# ---------------------------------------------------------------- Roulette


async def test_roulette(w):
    member, chief = await w.person("Joueur"), await w.person("Chef", status="administrator")

    async def pull(who, *barrel):
        """Tire un coup ; le dernier du barillet donné part en premier."""
        if barrel:
            games._barrel[:] = barrel
        utils._cooldowns.clear()
        await w.say(who, "/roulette")

    await w.db.set_setting("roulette", {"serie": 0, "record": 0})
    await pull(member)
    assert len(games._barrel) in (5, 0), "un barillet neuf : six coups"
    free(w, member)

    await pull(member, True, False, False, False, False, False)
    assert "1 chance sur 5" in w.public()[0] and not any("Pour toi" in text for text in w.whispers(member)), "au début, rien à gagner"
    await pull(member, True, False, False)
    assert "1 chance sur 2" in w.public()[0] and "1 chance sur 3" in w.whispers(member)[0], "survivre à la fin rapporte un personnage"
    await pull(member)
    assert "rechargé" in w.public()[0] and not w.whispers(member), "plus que la balle : on recharge ; et un seul personnage par jour"
    await pull(member)
    assert len(games._barrel) in (5, 0), "personne ne tire un coup perdu d'avance"
    free(w, member)

    await w.db.set_setting("roulette", {"serie": 9, "record": 4})
    await pull(member, False, True)
    assert "9 clics" in w.public()[0] and near(w.of("RestrictChatMember")[0].until_date, 60) and not games._barrel
    assert await w.db.get_setting("roulette") == {"serie": 0, "record": 9}
    free(w, member)

    games._barrel[:] = [False, False, False]
    utils._cooldowns.clear()
    await w.say(member, "/roulette")
    await w.say(member, "/roulette")
    assert not w.public() and "Doucement" in w.whispers(member)[0], "trop vite : il faut le dire, pas se taire"
    await pull(chief, False, True)
    assert "gilet" in w.public()[0] and not w.of("RestrictChatMember")
    await w.dm(member, "/roulette")
    assert "Seulement dans le groupe" in w.whispers(member)[0]


# ---------------------------------------------------------------- Duel et couronne

FAST = {"SUSPENSE": (0, 0), "TEASE": (0, 0), "SHOOT_WITHIN": 0.2, "TOO_EARLY": 1e-9}


async def challenge(w, a, b):
    """`a` défie `b`. Retourne (le message du défi, les données du bouton « J'accepte »)."""
    free(w, a, b)
    utils._cooldowns.clear()
    await w.say(a, f"/duel {b['id']}")
    assert "défie" in w.public()[0]
    data, text, markup = list(w.session.shown.values())[-1]
    return {**data, "text": text}, markup.inline_keyboard[0][0].callback_data


async def beats(w, winner, loser):
    """Un duel entier : `winner` tire le premier après le signal. Retourne le résultat affiché."""
    message, accept = await challenge(w, winner, loser)
    fight = asyncio.create_task(w.click(loser, accept, message))
    while not (games._duels.get(message["message_id"]) or games.Duel()).signal:
        await asyncio.sleep(0.001)
    await asyncio.sleep(0.001)
    await w.click(winner, accept.replace("duel:ok", "duel:shoot"), message)
    result = edited(w)
    await fight
    return result


async def test_duel(w):
    a, b, other = await w.person("Alice"), await w.person("Bob"), await w.person("Curieux")
    with shorter(games, **FAST):
        message, accept = await challenge(w, a, b)
        await w.press(other, "J'accepte")
        assert w.alerts(), "quelqu'un d'autre a accepté"
        await w.press(a, "J'accepte")
        assert w.alerts(), "on n'accepte pas son propre défi"
        fights = [asyncio.create_task(w.click(b, accept, message)) for _ in range(2)]
        await asyncio.sleep(0.05)
        assert "🔫 Tirer" in w.buttons() and len(games._duels) == 1, "double clic : un seul duel"
        shoot = accept.replace("duel:ok", "duel:shoot")
        await w.click(other, shoot, message)
        assert w.alerts() and not w.of("RestrictChatMember")
        await asyncio.gather(w.click(a, shoot, message), w.click(b, shoot, message))
        assert {w.session.status[someone["id"]] for someone in (a, b)} == {"restricted", "member"}, "deux tirs en même temps : un seul gagnant"
        await asyncio.gather(*fights)
        assert shows(w, "🏆") and not shows(w, "FEU !") and not games._duels, "le résultat reste affiché"

        await challenge(w, a, other)
        await w.press(other, "J'accepte")
        assert "Deux lâches" in edited(w) and not w.of("RestrictChatMember")
        message, accept = await challenge(w, a, other)
        await w.click(other, accept.rsplit(":", 1)[0] + ":1000", message)
        assert "expiré" in edited(w)
    await w.say(a, f"/duel {a['id']}")
    assert "toi-même" in w.whispers(a)[0]
    w.session.calls.clear()
    for status in ("restricted", "kicked", "left"):
        w.session.status[b["id"]] = status
        assert await games._game_mute(b["id"], "duel", w.bot, w.db, w.cfg)
    assert not w.of("RestrictChatMember"), "perdre un duel ne raccourcit pas une vraie sanction"


async def test_duel_tir_trop_tot(w):
    """Le bouton est là dès le début : tirer avant « FEU », même sur une fausse alerte, c'est perdre."""
    a, b = await w.person("Pressé"), await w.person("Calme")
    with shorter(games, **{**FAST, "SUSPENSE": (0.05, 0.05), "FEINTS": ["FEUTRE !", "FAUX !"]}):
        message, accept = await challenge(w, a, b)
        fight = asyncio.create_task(w.click(b, accept, message))
        await asyncio.sleep(0.02)
        await w.click(a, accept.replace("duel:ok", "duel:shoot"), message)
        assert "avant le mot" in edited(w) and "Trop tôt !" in bubbles(w)
        assert w.session.status[a["id"]] == "restricted" and w.session.status[b["id"]] == "member"
        await fight
        assert shows(w, "avant le mot") and not shows(w, "FEU !"), "le signal ne recouvre pas le résultat"
    with shorter(games, **{**FAST, "TOO_EARLY": 5}):
        assert "avant le mot" in await beats(w, b, a), "trop rapide pour avoir lu : le tir était parti avant"


async def test_couronne(w):
    """Elle va au vainqueur, se perd en perdant ou en fuyant, tombe après trois jours sans duel, et le règne se compte."""
    king, rival, third = await w.person("Roi"), await w.person("Rival"), await w.person("Tiers")
    await w.db.set_setting("couronne", None)

    async def holder():
        held = await games.crown(w.db)
        return held and held["id"]

    async def age(**seconds):
        held = await w.db.get_setting("couronne")
        await w.db.set_setting("couronne", {**held, **{key: held[key] - value for key, value in seconds.items()}})

    with shorter(games, **FAST):
        assert "était à terre" in await beats(w, king, rival) and await holder() == king["id"]
        assert "👑" not in await beats(w, third, rival) and await holder() == king["id"], "battre quelqu'un d'autre ne la donne pas"
        assert "ne bouge pas" in await beats(w, king, rival)
        await age(since=600)
        assert "change de tête" in await beats(w, rival, king) and await holder() == rival["id"]
        assert await w.db.bumped(king["id"], "regne") == 10, "dix minutes de règne"
        assert await w.db.bumped(rival["id"], "couronne") == 1

        message, accept = await challenge(w, king, rival)
        assert "en jeu" in message["text"]
        await w.click(rival, accept.replace("duel:ok", "duel:no"), message)
        assert "fuit" in edited(w) and "change de tête" in edited(w) and await holder() == king["id"], "fuir la fait perdre"
        message, _ = await challenge(w, third, rival)
        assert "en jeu" not in message["text"]

        await age(since=300)
        await games.settle_crown(w.db)
        assert await w.db.bumped(king["id"], "regne") == 15, "le règne en cours compte dans le classement"
        await age(since=600)
        await asyncio.gather(games.settle_crown(w.db), games._claim_crown(rival["id"], king["id"], w.db))
        assert await holder() == rival["id"], "un classement demandé à l'instant où le duel finit ne rend pas la couronne à l'ancien"
        assert await w.db.bumped(king["id"], "regne") == 25, "et son règne n'est compté qu'une fois"
        await age(won=games.CROWN_HOLDS + 60)
        assert await holder() is None and await w.db.get_setting("couronne") is None, "trois jours sans duel gagné : elle tombe"

        await w.db.conn.execute("DELETE FROM compteurs WHERE user_id = ?", (third["id"],))
        await w.db.add_badge(third["id"], "majeste")
        for _ in range(4):
            await beats(w, third, rival)
        assert await points(w, third) == 5 * games.PAID_WINS, "au-delà de trois victoires par jour, plus de points"
        await w.db.set_setting("couronne", None)


# ---------------------------------------------------------------- Code du jour


async def play(w, user, guess):
    """Touche les quatre personnages de `guess` (leurs numéros), comme dans le message de la personne."""
    for digit in range(1, len(guess) + 1):
        data, text, markup = next(shown for shown in reversed(w.session.shown.values()) if "Code du jour" in (shown[1] or ""))
        wanted = f"code:choix:{w.db.today()}:{guess[:digit]}"
        assert wanted in [button.callback_data for row in markup.inline_keyboard for button in row], f"pas de bouton {wanted}"
        await w.click(user, wanted, {**data, "text": text})


def board(w):
    """La grille affichée, sans les personnages."""
    return next(call.text for call in reversed(w.of("EditEphemeralMessageText")))


async def test_code(w):
    first, second, clumsy = await w.person("Première"), await w.person("Deuxième"), await w.person("Maladroit")
    await w.db.conn.execute("DELETE FROM codes")
    await w.db.set_setting("code", {})
    codes = await asyncio.gather(*(enigme._today(w.db) for _ in range(5)))
    assert all(code == codes[0] for code in codes) and len(set(codes[0]["cast"])) == 8 and len(set(codes[0]["secret"])) == 4
    await w.db.set_setting("code", {**codes[0], "secret": "0123"})
    assert enigme.marks("0123", "0123") == "oooo" and enigme.marks("3210", "0123") == "~~~~" and enigme.marks("0456", "0123") == "oxxx"

    asked = await w.say(first, "/code")
    assert not w.public() and asked["message_id"] in w.deleted() and "essai 1 sur 5" in w.whispers(first)[0], "personne ne la voit jouer"
    await play(w, first, "0456")
    assert "essai 2 sur 5" in board(w) and "🎯❌❌❌" in board(w)
    styles = {b.callback_data[-1]: b.style for row in list(w.session.shown.values())[-1][2].inline_keyboard[:2] for b in row}
    assert styles["0"] == "success" and styles["4"] == "danger" and styles["7"] is None, "ce qu'on sait déjà se voit sur les boutons"
    utils._cooldowns.clear()
    await play(w, first, "0456")
    assert bubbles(w) == ["Déjà essayé."] and "essai 2 sur 5" in board(w), "un essai n'est pas perdu deux fois"
    before = await points(w, first)
    await play(w, first, "0123")
    assert bubbles(w) == ["Trouvé !"] and "Trouvé en 2" in board(w)
    said = "\n".join(w.whispers(first) + w.public())
    assert "avant tout le monde" in said and ("rare" in said or "légendaire" in said) and "Voyant" in said, said
    assert await points(w, first) >= before + 8 + 1 + 20, "huit points, un personnage, deux succès"

    await w.click(first, "code:partage")
    grid = w.public()[0]
    assert "2/5" in grid and "🎯❌❌❌\n🎯🎯🎯🎯" in grid and "tg-emoji" not in grid, "la grille ne montre pas la réponse"
    await w.click(first, "code:partage")
    assert not w.public() and bubbles(w) == ["Déjà montré."]

    await w.click(second, "code:jouer")
    assert "essai 1 sur 5" in w.whispers(second)[0], "sous la grille d'un autre, chacun ouvre la sienne"
    await w.click(second, "code:partage")
    assert not w.public() and "Finis" in bubbles(w)[0]
    await play(w, second, "0123")
    assert "avant tout le monde" not in "\n".join(w.whispers(second)) and "Trouvé en 1" in board(w)

    await w.say(clumsy, "/code")
    for guess in ("4567", "4576", "4657", "4675", "4756"):
        await play(w, clumsy, guess)
    assert "Raté. C'était" in board(w) and await w.db.code_of(clumsy["id"], w.db.today()) == (["4567", "4576", "4657", "4675", "4756"], False)
    await w.click(clumsy, f"code:choix:{w.db.today()}:0123")
    assert "Raté" in edited(w) and not (await w.db.code_of(clumsy["id"], w.db.today()))[1], "cinq essais, pas six"
    await w.click(clumsy, "code:choix:2020-01-01:0123")
    assert "Minuit est passé" in bubbles(w)[0]

    await w.db.set_setting("jeux", False)
    await w.say(clumsy, "/code")
    assert "coupés" in w.whispers(clumsy)[0]
    await w.db.set_setting("jeux", True)


# ---------------------------------------------------------------- Procès


async def sue(w, accuser, accused, text="j'ai mangé ton dernier yaourt", command="/proces"):
    """Un procès neuf, sans les délais entre deux."""
    utils._cooldowns.clear()
    await w.db.conn.execute("DELETE FROM compteurs WHERE name = 'jugé'")
    await w.say(accuser, command, reply_to=w.message(accused, text))


async def test_proces(w):
    accuser, accused, *jury = [await w.person(name) for name in ("Accusateur", "Accusé", "J1", "J2", "J3", "J4", "J5", "J6", "J7")]
    await sue(w, accuser, accused)
    trial = w.public()[0]
    assert "Accusé" in trial and "yaourt" in trial and proces._case["accused"] == accused["id"], "sans IA, des phrases toutes prêtes"
    for someone in (accuser, accused):
        await w.press(someone, "Coupable")
        assert "tu ne votes pas" in w.alerts()[0]
    await w.press(jury[0], "Innocent")
    assert list(w.buttons()) == ["Coupable · 0", "Innocent · 1"]
    await w.press(jury[0], "Coupable")
    assert list(w.buttons()) == ["Coupable · 1", "Innocent · 0"], "on peut changer d'avis"
    await w.press(jury[0], "Coupable")
    assert bubbles(w) == ["C'est déjà ton vote."]
    await w.say(accuser, "/proces", reply_to=w.message(jury[0], "coucou"))
    assert "à la fois" in w.whispers(accuser)[0]
    vote = proces._buttons(proces._case).inline_keyboard[0][0].callback_data
    bench = w.message({"id": BOT_ID, "is_bot": True, "first_name": "FeurBot"}, "procès", message_id=proces._case["message"])
    for juror in jury[1:]:
        await w.click(juror, vote, bench)
    assert "<b>Coupable</b>, 7 voix à 0" in edited(w) and not proces._case, "la septième voix ferme le procès"
    assert await w.db.bumped(accused["id"], "coupable") == 1 and "Casier" in "\n".join(w.whispers(accused))
    clowned = 0
    for i in range(7):
        await w.say(accused, f"message {i}")
        clowned += "🤡" in w.reactions()
    assert clowned == 5, "la peine : cinq messages"
    await w.click(jury[0], vote, bench)
    assert bubbles(w) == ["L'affaire est classée."]

    utils._cooldowns.clear()
    await w.say(accuser, "/proces", reply_to=w.message(accused, "encore moi"))
    assert "Déjà jugé" in w.whispers(accuser)[0]
    await sue(w, accuser, accuser)
    assert "Te dénoncer" in w.whispers(accuser)[0] and not proces._case
    await sue(w, accuser, accused, "mon grand-père est mort hier")
    assert "Pas là-dessus" in w.whispers(accuser)[0] and not proces._case
    await w.say(accuser, "/proces")
    assert "Réponds au message" in w.whispers(accuser)[0]


async def test_proces_fins(w):
    """Relaxe, trop peu de jurés, reprise après un redémarrage, procès du bot, avocats de l'IA."""
    accuser, accused, *jury = [await w.person(name) for name in ("Plaignant", "Prévenu", "J1", "J2", "J3")]
    with shorter(proces, LASTS=0.1):
        await sue(w, accuser, accused, command="/proces abus de majuscules")
        assert "abus de majuscules" in w.public()[0]
        for juror in jury:
            await w.press(juror, "Innocent")
        await asyncio.sleep(0.15)
        assert shows(w, "<b>Innocent</b>, 3 voix à 0") and shows(w, "Plaignant</a>, qui a dérangé")
        await w.say(accuser, "ah")
        assert "🤡" in w.reactions(), "le clown change de camp"
        await sue(w, accuser, accused)
        await asyncio.sleep(0.15)
        assert shows(w, "Classé sans suite") and await w.db.bumped(accused["id"], "coupable") == 0

    await sue(w, accuser, accused)
    await w.press(jury[0], "Coupable")
    case = json.loads(json.dumps(proces._case))
    proces._case.clear()  # redémarrage
    await w.db.set_setting("proces_en_cours", {**case, "until": int(time.time()) + 60})
    await proces.resume_trial(w.bot, w.db, w.cfg)
    assert proces._case["guilty"] == [jury[0]["id"]], "les votes d'avant comptent toujours"
    for juror in jury[1:]:
        await w.press(juror, "Coupable")
    await proces._verdict(w.bot, w.db, w.cfg)
    assert shows(w, "<b>Coupable</b>, 3 voix à 0") and await w.db.get_setting("proces_en_cours") is None

    robot = {"id": BOT_ID, "is_bot": True, "first_name": "FeurBot"}
    with brain(json.dumps({"defense": "Un bot, ça a des droits ou quoi ?", "accusation": "Non. <b>Coupable</b>."})) as ia:
        await sue(w, accuser, robot, "feur")
        assert "des droits ou quoi" in w.public()[0] and "&lt;b&gt;" in w.public()[0] and "Motif : feur" in ia.asked[0][1]["content"]
    for juror in jury:
        await w.press(juror, "Coupable")
    await proces._verdict(w.bot, w.db, w.cfg)
    assert shows(w, "Je me tais dix minutes") and moteur.pulse.hushed(), "le bot purge sa peine"
    moteur.pulse.quiet_until = float("-inf")
    for broken in (AIError("quota"), "pas du JSON", '{"defense": "seule"}'):
        with brain(broken):
            await sue(w, accuser, accused)
            assert "yaourt" in w.public()[0], "une IA en panne ne supprime pas le procès"
        proces._case.clear()
    await w.db.set_setting("proces", False)
    await sue(w, accuser, accused)
    assert "fermé" in w.whispers(accuser)[0] and not proces._case
    await w.db.set_setting("proces", True)


# ---------------------------------------------------------------- Imposteur


async def word_of(w, user):
    await w.press(user, "Mon mot")
    return w.alerts()[0].removeprefix("Ton mot : ").split("\n")[0]


async def table(w, *names):
    """Une partie ouverte par la première personne, rejointe par les autres."""
    people = [await w.person(name) for name in names]
    utils._cooldowns.clear()
    await w.say(people[0], "/imposteur")
    await asyncio.sleep(0.01)
    for someone in people[1:]:
        await w.press(someone, "Je joue")
    return people


async def clue(w, people, text):
    """La personne attendue écrit `text`. Retourne cette personne."""
    game = imposteur._games[CHAT]
    someone = next(user for user in people if user["id"] == game.turn)
    await w.say(someone, text)
    await asyncio.sleep(0.01)
    return someone


async def test_imposteur(w):
    people = await table(w, "Anna", "Bilal", "Chloé")
    anna, bilal, _ = people
    outsider = await w.person("Dehors")
    assert "Ils jouent : Anna, Bilal, Chloé" in last(w)
    await w.press(bilal, "Je joue")
    assert bubbles(w) == ["Tu y es déjà."]
    await w.press(bilal, "Lancer")
    assert "ouvert la partie" in bubbles(w)[0] and not imposteur._games[CHAT].words
    await w.press(anna, "Lancer")
    await asyncio.sleep(0.01)
    game = imposteur._games[CHAT]
    words = {user["id"]: await word_of(w, user) for user in people}
    common = [word for word in words.values() if list(words.values()).count(word) == 2]
    assert len(common) == 2 and words[game.impostor] != common[0], "deux ont le même mot, la troisième un voisin"
    await w.press(outsider, "Mon mot")
    assert "Tu ne joues pas" in w.alerts()[0]
    await w.say(outsider, "/imposteur")
    assert "déjà en cours" in w.whispers(outsider)[0]

    speaker = await clue(w, people, "deux mots")
    assert "Un seul mot" in w.whispers(speaker)[0] and game.turn == speaker["id"]
    leaked = await w.say(speaker, words[speaker["id"]].split()[0].upper())
    assert "ton mot" in w.whispers(speaker)[0] and leaked["message_id"] in w.deleted(), "son mot est effacé avant qu'on le lise"
    waiting = next(user for user in people if user["id"] != game.turn)
    await w.say(waiting, "hors-jeu")
    assert not w.whispers(waiting) and game.turn == speaker["id"], "les autres peuvent parler, ça ne compte pas"
    await clue(w, people, "zinzin")
    assert "👌" in w.reactions() and game.turn != speaker["id"] and "zinzin" in last(w)
    assert len(w.deleted()) == 1, "un seul message de la partie à la fois : le précédent s'en va"
    second = await clue(w, people, "Zinzin")
    assert "Déjà dit" in w.whispers(second)[0] and not game.clues[second["id"]], "pas deux fois le même indice"
    for i in range(5):
        await clue(w, people, f"indice{i}")
    assert game.voting and all(len(clues) == 2 for clues in game.clues.values()) and "Qui est l'imposteur" in last(w), "deux tours de table"

    liar = next(user for user in people if user["id"] == game.impostor)
    others = [user for user in people if user is not liar]
    await w.press(liar, liar["first_name"])
    assert not game.votes and "noble" in bubbles(w)[0]
    before = [await points(w, user) for user in others]
    await w.press(liar, others[0]["first_name"])
    assert "1 vote sur 3" in last(w)
    for user in others:
        await w.press(user, liar["first_name"])
    await asyncio.sleep(0.02)
    assert shows(w, "Et oui : 2 voix") and shows(w, f"Son mot : <b>{words[game.impostor]}</b>\nLe vôtre : <b>{common[0]}</b>") and not imposteur._games
    assert [await points(w, user) for user in others] == [n + 5 for n in before]
    await w.press(anna, "Mon mot")
    assert bubbles(w) == ["Cette partie est finie."]


async def test_imposteur_fins(w):
    """Pas assez de monde ; des absents ; l'imposteur qui passe inaperçu ; les limites."""
    with shorter(imposteur, LOBBY=0.03):
        await table(w, "Seule", "Deux")
        await asyncio.sleep(0.06)
        assert "Pas assez de monde" in last(w) and not imposteur._games
    with shorter(imposteur, TURN=0.03, BALLOT=0.03):
        people = await table(w, *(f"P{i}" for i in range(6)))
        await w.press(people[0], "Lancer")
        await asyncio.sleep(0.005)
        game = imposteur._games[CHAT]
        liar = next(user for user in people if user["id"] == game.impostor)
        spoken = 0
        for _ in range(400):  # un seul tour de table à six, et seul l'imposteur joue vraiment
            if game.turn == liar["id"]:
                await w.say(liar, "discret")
                spoken += 1
            if not imposteur._games:
                break
            await asyncio.sleep(0.002)
        await asyncio.sleep(0.02)
        assert spoken == 1 and shows(w, "Vous n'avez rien vu") and not imposteur._games
        assert await w.db.bumped(liar["id"], "imposteur") == 1 and await points(w, liar) >= 10
        quiet = next(user for user in people if user is not liar)
        assert await points(w, quiet) == 0, "n'avoir rien dit ne rapporte rien"
    crowd = await table(w, *(f"Q{i}" for i in range(imposteur.MOST)))
    await asyncio.sleep(0.01)
    assert imposteur._games[CHAT].words and len(crowd) == len(imposteur._games[CHAT].players), "dix joueurs : ça part tout seul"
    everything = [word for pair in imposteur.WORDS for word in pair]
    assert len(everything) == len(set(everything)) == 2 * len(imposteur.WORDS), "aucun mot en double"


# ---------------------------------------------------------------- Flocko


async def test_flocko_special(w):
    """Le tirage reste un simple nombre, sauf quand il se passe quelque chose."""
    real = random.randint

    async def roll(user, value):
        random.randint = lambda low, high: value
        try:
            await w.db.conn.execute("UPDATE flocko SET last_at = 0 WHERE user_id = ?", (user["id"],))
            await w.say(user, "/flocko")
        finally:
            random.randint = real
        return w.public()[0]

    await w.db.conn.execute("DELETE FROM flocko")
    await w.db.conn.execute("DELETE FROM tirages")
    a, b = await w.person("Ana"), await w.person("Ben <3")
    assert await roll(a, 33) == "🎯 <b>33 %</b>", "la plupart du temps, juste le nombre"
    assert await roll(a, 20) == "🎯 <b>20 %</b>"
    assert await roll(a, 40) == "🎯 <b>40 %</b> · 👑 record du groupe"
    assert "Comme Ana" in await roll(b, 40) and "record" not in w.public()[0], "égaler n'est pas battre"
    await roll(a, 61)
    assert "ton record" in await roll(b, 45)
    assert "Ben &lt;3" in await roll(a, 45)
    assert "Nice" in await roll(a, 69) and not w.of("SendSticker")
    assert "99" in await roll(a, 99) and w.of("SendSticker")[0].sticker == univers.CREATIONS["chargement"]["sticker"]
    await roll(a, 0)
    assert "Zéro pointé" in w.public()[-1], "un succès rare s'annonce à tous"
    assert "record du groupe" in await roll(b, 100) and w.of("SendSticker")
    assert any("100 %" in text and ("rare" in text or "légendaire" in text) for text in w.whispers(b)), "cent : un rare à coup sûr"
    await w.say(b, "coucou")
    assert "🏆" in w.reactions()
    await w.db.set_setting("animations", False)
    await roll(a, 100)
    assert not w.of("SendSticker"), "stickers coupés"
    await w.db.set_setting("animations", True)
    await w.db.conn.execute("UPDATE tirages SET at = at - ?", (2 * DAY,))
    assert await w.db.same_flocko(a["id"], 45) is None, "avant-hier ne compte plus"


async def test_aura(w):
    """Une aura s'arrête d'elle-même, par le nombre ou par le temps."""
    someone = await w.person("Aura")
    moteur.give_aura(someone["id"], "🔥", 2, 60)
    assert [moteur.aura(someone["id"]) for _ in range(3)] == ["🔥", "🔥", None]
    moteur.give_aura(someone["id"], "🔥", 5, -1)
    assert moteur.aura(someone["id"]) is None and Target(1).name == "Utilisateur 1"
    with luck(0.5):
        await w.say(someone, "salut")
    assert not w.reactions()
