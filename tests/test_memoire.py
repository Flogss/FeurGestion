"""La mémoire du groupe, les rendez-vous de 18 h qui s'en servent, et ce que l'IA sait avant de répondre."""

import json
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from types import SimpleNamespace

from outils import BOSS, DAY, brain, bubbles, luck, raises, shorter

from feurbot import ai, moteur, utils
from feurbot.handlers import evenements, memoire, rendezvous


async def fresh(w):
    """Mémoire vide, réglages par défaut."""
    await w.db.erase_memory()
    for key, start in (("rappels", []), ("sans_memoire", []), ("quiz_posés", []), ("memoire", True), ("memoire_seuil", 3)):
        await w.db.set_setting(key, start)


async def famous(w, author, text, days=5, score=4):
    """Un souvenir déjà en base, vieux de `days` jours."""
    said = w.message(author, text)
    await w.db.remember("moment", text, score, author["id"], author["first_name"], said["message_id"], int(time.time()) - days * DAY)
    return said


# ---------------------------------------------------------------- Entrer en mémoire


async def test_memoire_reactions(w):
    """Trois personnes réagissent : le message entre en mémoire. Soi-même, un retrait ou un changement d'emoji ne comptent pas."""
    await fresh(w)
    author, *fans = [await w.person(name) for name in ("Autrice", "F1", "F2", "F3", "F4")]
    said = await w.say(author, "le micro-ondes c'est le sauna du pauvre")
    await w.react(author, said)
    await w.react(fans[0], said)
    await w.react(fans[0], said, now=("😁",), before=("🔥",))
    await w.react(fans[1], said)
    await w.react(fans[1], said, now=(), before=("🔥",))
    await w.react(fans[2], said)
    assert not await w.db.souvenirs("moment"), "deux personnes seulement"
    await w.react(fans[1], said)
    row, = await w.db.souvenirs("moment", author["id"])
    assert row["score"] == 3 and row["name"] == "Autrice" and "Mémorable" in w.whispers(author)[0], "un succès pour son auteur"
    await w.react(fans[3], said)
    row, = await w.db.souvenirs("moment")
    assert row["score"] == 4 and await w.db.bumped(author["id"], "memorable") == 1, "plus applaudi : il monte, sans compter deux fois"

    for secret in ("mon numéro 06 12 34 56 78", "écris à moi@exemple.fr", "regardez https://exemple.fr", "mon grand-père est mort cette nuit"):
        said = await w.say(author, secret)
        moteur.pulse.quiet_until = float("-inf")
        for fan in fans:
            await w.react(fan, said)
    assert len(await w.db.souvenirs("moment")) == 1, "ni numéro, ni adresse, ni lien, ni sujet grave"
    await w.react(fans[0], w.message(author, "un message d'avant-hier"))

    await w.db.set_setting("memoire", False)
    said = await w.say(author, "encore une phrase immortelle")
    for fan in fans:
        await w.react(fan, said)
    assert len(await w.db.souvenirs("moment")) == 1, "mémoire coupée : rien n'entre"
    await w.say(author, "/souvenir")
    assert "coupée" in w.whispers(author)[0]
    await fresh(w)


async def test_souvenir(w):
    """/souvenir se lit seul ; « Le ressortir » le montre à tous, deux fois par jour et pas plus souvent que toutes les dix minutes."""
    await fresh(w)
    author, reader, other = await w.person("Vieux <b>"), await w.person("Lectrice"), await w.person("Autre")
    await w.say(reader, "/souvenir")
    assert "Rien pour l'instant" in w.whispers(reader)[0] and "3 personnes" in w.whispers(reader)[0] and not w.public()
    await famous(w, author, "j'ai jamais fini un seul puzzle", days=5)
    await famous(w, author, "le fromage devrait voter & payer", days=70)
    await w.say(reader, "/souvenir")
    seen = [w.whispers(reader)[0]]
    await w.press(reader, "Un autre")
    seen.append(w.of("EditEphemeralMessageText")[0].text)
    assert {"puzzle" in text for text in seen} == {True, False}, "jamais deux fois le même à la suite"
    assert "il y a 5 jours" in "".join(seen) and "il y a 2 mois" in "".join(seen) and "voter &amp; payer" in "".join(seen)
    links = [b.url for row in list(w.session.shown.values())[-1][2].inline_keyboard for b in row if b.url]
    assert re.fullmatch(r"https://t\.me/c/1234567890/\d+", links[0])

    await w.press(reader, "Le ressortir")
    assert "Lectrice" in w.public()[0] and "Vieux &lt;b&gt;" in w.public()[0] and bubbles(w) == ["C'est dans le groupe"]
    await w.press(other, "Le ressortir")
    assert not w.public() and "respirer" in bubbles(w)[0]
    utils._cooldowns.clear()
    await w.press(reader, "Le ressortir")
    utils._cooldowns.clear()
    await w.press(reader, "Le ressortir")
    assert not w.public() and "nostalgie" in bubbles(w)[0], "deux par jour"
    await w.db.erase_memory()
    await w.press(other, "Le ressortir")
    assert bubbles(w) == ["Je ne l'ai plus."]


async def test_oublie_moi(w):
    """« Mes données » dit ce qui est gardé ; « M'oublier » efface tout de suite, et pour la suite."""
    await fresh(w)
    shy = await w.person("Discrète")
    await w.say(shy, "je dis un truc")
    await famous(w, shy, "ma phrase la plus célèbre")
    await w.db.remember("blague", "Discrète et son vélo volé")
    await w.db.remember("blague", "Le débat sur les pâtes")
    await w.click(shy, "mem:moi")
    text = w.of("EditMessageText")[0].text
    assert "l'IA : 1" in text and "réagir le groupe : 1" in text and "Groq" in text
    await w.press(shy, "M'oublier")
    assert "Je ne garde ni tes messages" in w.of("EditMessageText")[0].text and bubbles(w) == ["Oublié."]
    assert not await w.db.souvenirs("moment") and [row["text"] for row in await w.db.souvenirs("blague")] == ["Le débat sur les pâtes"]
    said = await w.say(shy, "et ça, tu le gardes")
    assert not any(row["user_id"] == shy["id"] for row in await w.db.chat_lines()), "plus rien n'est gardé de ses messages"
    for _ in range(4):
        await w.react(await w.person(), said)
    assert not await w.db.souvenirs("moment")
    assert await w.db.bumped(shy["id"], "points") >= 1, "ses points restent"
    await w.click(shy, "mem:garde")
    await w.say(shy, "me revoilà")
    assert any(row["user_id"] == shy["id"] for row in await w.db.chat_lines())


async def test_souvenir_spontane(w):
    """Un vieux souvenir resurgit tout seul, une fois ; les plus vieux que le réglage disparaissent."""
    await fresh(w)
    author = await w.person("Ancien")
    await famous(w, author, "bientôt je me couche tôt", days=1)
    assert not await memoire.old(w.db), "un jour, ce n'est pas un souvenir"
    await famous(w, author, "je commence le sport lundi", days=20)
    w.session.calls.clear()
    await memoire.recall(w.bot, w.db, w.cfg)
    assert "le sport lundi" in w.public()[0] and "il y a 20 jours" in w.public()[0] and "Ancien" in w.public()[0]
    await memoire.recall(w.bot, w.db, w.cfg)
    assert len(w.public()) == 1 and not await memoire.old(w.db), "il ne radote pas"
    await famous(w, author, "je me remets au dessin", days=100)
    kinds = []

    async def nothing(bot, db, cfg):
        pass

    def spy(names, weights):
        kinds.extend(names)
        return [nothing]

    moteur.pulse.said.clear()
    with shorter(evenements.random, choices=spy), luck(0):
        for i in range(24):
            moteur.pulse.hear(i % 3)
        await w.db.conn.execute("UPDATE usage SET count = 0")
        await w.say(author, "quelle ambiance")
    assert memoire.recall in kinds, "les souvenirs font partie de ce qui peut arriver"
    await memoire.tidy(w.db)
    assert {row["text"] for row in await w.db.souvenirs("moment")} == {"bientôt je me couche tôt", "je commence le sport lundi"}, "90 jours par défaut"


async def test_blagues_retenues(w):
    """Chaque soir, l'IA note les blagues qui ont pris ; elles nourrissent ses réponses. En panne, elle ne casse rien."""
    await fresh(w)
    with brain(json.dumps({"blagues": ["Léo et sa trottinette maudite", "Le numéro 06 12 34 56 78", "Une troisième, de trop"]})) as asked:
        await memoire.learn("10:00 Léo: ma trottinette a encore lâché", w.db)
        assert "trottinette a encore" in asked.asked[0][1]["content"] and "(aucune)" in asked.asked[0][1]["content"]
        await memoire.learn("suite", w.db)
        assert "Léo et sa trottinette" in asked.asked[1][1]["content"], "il sait ce qu'il connaît déjà"
    assert [row["text"] for row in await w.db.souvenirs("blague")] == ["Léo et sa trottinette maudite"], "une seule fois, et sans numéro"
    for answer in (ai.AIError("quota"), "rien de JSON", "{}", '{"blagues": null}', '{"blagues": []}'):
        with brain(answer):
            await memoire.learn("texte", w.db)
    assert len(await w.db.souvenirs("blague")) == 1
    assert "trottinette maudite" in await memoire.digest(w.db)
    await w.db.set_setting("memoire", False)
    with brain("{}") as asked:
        await memoire.learn("texte", w.db)
        assert not asked.asked and await memoire.digest(w.db) == ""
    await fresh(w)


# ---------------------------------------------------------------- Ce que l'IA sait, et quand elle répond


class Groq:
    """Groq en miniature. `models` : pour chaque modèle, sa réponse (None : il refuse) et le nombre de demandes qu'il lui reste."""

    closed = False

    def __init__(self, models):
        self.models, self.asked = models, []

    @asynccontextmanager
    async def post(self, url, headers, json):
        self.asked.append(json)
        text, left = self.models[json["model"]]

        async def body(content_type=None):
            return {"choices": [{"message": {"content": text}}]} if text else {"error": {"message": "quota"}}

        yield SimpleNamespace(status=200 if text else 429, headers={"x-ratelimit-remaining-requests": str(left)}, json=body)


async def test_choix_du_modele(w):
    """Qwen bavarde, les autres prennent le relais, et il lui reste toujours de quoi juger les nouveaux pour le videur."""
    qwen, big, small = ai.CHAT_MODELS
    groq = Groq({qwen: ("Moi.", ai.JUDGE_SHARE + 1), big: ("Le grand 🥶 🔥 @quelquun 👩\u200d👧", 90), small: ("Le petit.", 90)})

    async def ask(models, **options):
        groq.asked.clear()
        said = await ai.complete([{"role": "user", "content": "yo"}], 50, models, **options)
        return said, [body["model"] for body in groq.asked]

    os.environ["GROQ_API_KEY"] = "test"
    try:
        with shorter(ai, _session=groq):
            assert await ask(ai.CHAT_MODELS) == ("Moi.", [qwen]) and groq.asked[0]["reasoning_effort"] == "none"
            groq.models[qwen] = ("Moi.", ai.JUDGE_SHARE)
            assert (await ask(ai.CHAT_MODELS))[1] == [qwen]
            assert await ask(ai.CHAT_MODELS) == ("Le grand 🔥 quelquun", [big]), "la suite est pour le videur ; ni @, ni emoji qui n'est pas à nous"
            assert await ask(ai.JUDGE_MODELS) == ("Moi.", [qwen])
            ai._left[qwen] = (0, time.monotonic() - 3601)
            assert (await ask(ai.CHAT_MODELS))[1] == [qwen], "le quota se recharge : on revérifie toutes les heures"
            assert groq.asked[0]["temperature"] == 0.8 and (await ask(ai.WRITE_MODELS))[1] == [big]
            assert groq.asked[0]["reasoning_effort"] == "low"
            await ask(ai.WRITE_MODELS, reasoning_effort="medium", temperature=0.1)
            assert groq.asked[0]["reasoning_effort"] == "medium" and groq.asked[0]["temperature"] == 0.1

            groq.models[big] = (None, 0)
            assert (await ask(ai.WRITE_MODELS)) == ("Le petit.", [big, small]), "à sec : le suivant"
            groq.models[small] = (None, 0)
            with raises(ai.AIError):
                await ask(ai.WRITE_MODELS)
    finally:
        del os.environ["GROQ_API_KEY"]


async def test_ia_contexte(w):
    """Une réponse à n'importe laquelle de ses phrases vaut conversation, mais il ne s'incruste pas."""
    await fresh(w)
    member = await w.person("Habituée", messages=200)
    await famous(w, member, "le lundi devrait être illégal")
    await w.db.conn.execute("INSERT INTO feur_stats(user_id, count) VALUES (?, 12)", (member["id"],))
    line = w.message({"id": w.bot.id, "is_bot": True, "first_name": "FeurBot"}, "Feur. Un point pour moi.")

    with brain("Tu m'en veux, c'est normal.") as ask:
        await w.say(member, "t'es vraiment relou", reply_to=line)
        assert w.public() == ["Tu m'en veux, c'est normal."]
        persona, scene, *talk = ask.asked[0]
        assert persona["content"] == ai.PERSONA and [m["content"] for m in talk] == ["Feur. Un point pour moi.", "t'es vraiment relou"]
        assert "Habituée, titre « Bavard »" in scene["content"] and "avoir 12 fois" in scene["content"] and "lundi devrait" in scene["content"]

        def quiet():
            return len(ask.asked) == 1 and not w.public()

        await w.say(member, "ah ouais", reply_to=line)
        assert quiet() and not w.whispers(member), "trop tôt : il se tait, sans explication puisqu'on ne lui a rien demandé"
        utils._cooldowns.clear()
        await w.say(member, "mdr", reply_to=line)
        assert quiet(), "un mot n'appelle pas de réponse"
        await w.say(member, "je clique où", reply_to={**line, "reply_markup": {"inline_keyboard": [[{"text": "Tirer", "callback_data": "x"}]]}})
        assert quiet(), "sous un jeu, on parle du jeu"
        moteur.pulse.hush(60)
        await w.say(member, "t'es où là", reply_to=line)
        assert quiet(), "silence demandé : il ne répond que si on l'appelle"
        await w.say(member, "feurbot reviens")
        assert len(ask.asked) == 2 and w.public()
        moteur.pulse.quiet_until = float("-inf")

        utils._cooldowns.clear()
        await w.db.set_setting("animations", False)
        await w.say(member, "feurbot tu fais quoi")
        assert len(ask.asked) == 2 and w.public(), "il n'y a qu'une bonne réponse, et elle est gratuite"
        await w.db.set_setting("animations", True)
        utils._cooldowns.clear()
        await w.say(member, "feurbot dis-moi franchement ce que tu penses de cette histoire de pâtes sinon je vais encore me demander quoi")
        assert len(ask.asked) == 3, "une vraie question, même si elle finit mal"
        utils._cooldowns.clear()
        await w.say(member, "feurbot ma grand-mère est à l'hôpital")
        assert "aucune blague" in ask.asked[-1][1]["content"]
        moteur.pulse.quiet_until = float("-inf")

        await w.db.conn.execute("UPDATE compteurs SET count = 99 WHERE user_id = ? AND name = 'ia'", (member["id"],))
        utils._cooldowns.clear()
        before = len(ask.asked)
        await w.say(member, "encore une question", reply_to=line)
        assert not w.whispers(member) and len(ask.asked) == before, "quota vidé : silence s'il n'a pas été appelé"
        utils._cooldowns.clear()
        await w.say(member, "feurbot encore une question")
        assert "À demain" in w.whispers(member)[0]
        await w.db.set_setting("ia", False)
        utils._cooldowns.clear()
        await w.say(member, "feurbot tu dors")
        assert len(ask.asked) == before and not w.whispers(member), "IA coupée : muet"
        await w.db.set_setting("ia", True)
    await fresh(w)


# ---------------------------------------------------------------- 18 h


async def test_quiz(w):
    """« Qui a dit ça ? » : une vraie phrase, son auteur parmi les réponses, trois points pour ceux qui savaient."""
    await fresh(w)
    await w.db.conn.execute("DELETE FROM activity")
    assert not await rendezvous.post_quiz(w.bot, w.db, w.cfg), "personne, rien à citer"
    people = [await w.person(name) for name in ("Alix", "Bruno", "Cléo", "Dany", "Emma")]
    for someone in people:
        await w.say(someone, "salut")
    alix, bruno, cleo, *_ = people
    await famous(w, alix, "Bruno a encore perdu ses clés")
    await famous(w, bruno, "mdr non")
    assert not await rendezvous.post_quiz(w.bot, w.db, w.cfg), "ni prénom dans la phrase, ni trois lettres"
    await famous(w, cleo, "je préfère dormir que d'avoir raison")
    w.session.calls.clear()
    assert await rendezvous.post_quiz(w.bot, w.db, w.cfg)
    quiz = w.of("SendPoll")[0]
    names = [option.text for option in quiz.options]
    assert "dormir que d'avoir raison" in quiz.question and names[quiz.correct_option_ids[0]] == "Cléo" and len(set(names)) == 4
    assert quiz.type == "quiz" and quiz.is_anonymous is False and "Cléo" in quiz.explanation
    poll = await w.db.get_setting("quiz")
    before = [await w.db.bumped(user["id"], "points") for user in (alix, bruno)]
    await w.vote(alix, poll["poll"], poll["right"])
    await w.vote(bruno, poll["poll"], (poll["right"] + 1) % 4)
    await w.vote(bruno, "un vieux sondage", poll["right"])
    assert [await w.db.bumped(user["id"], "points") for user in (alix, bruno)] == [before[0] + 3, before[1]]
    assert not await rendezvous.post_quiz(w.bot, w.db, w.cfg), "jamais deux fois la même phrase"


async def test_palmares(w):
    """Cinq lignes au plus, dix points par ligne, et rien si la semaine a été vide."""
    await fresh(w)
    await w.db.conn.execute("DELETE FROM compteurs")
    assert not await rendezvous.post_awards(w.bot, w.db, w.cfg)
    fast, victim = await w.person("Rapide"), await w.person("Victime & Co")
    await w.db.add_points(fast["id"], 40)
    await w.db.bump(w.bot.id, "feur", 500)
    await w.db.bump(fast["id"], "feur", 12)
    await w.db.bump(victim["id"], "victime", 9)
    await w.db.bump(victim["id"], "duel", 1)
    await famous(w, victim, "je suis sûr de moi à cent pour cent", days=2)
    w.session.calls.clear()
    assert await rendezvous.post_awards(w.bot, w.db, w.cfg)
    text = w.public()[0]
    assert "Rapide</a>, 40 points" in text and "Rapide</a>, 12 feur" in text and "Victime &amp; Co</a>, 9 « quoi »" in text
    assert "duel" not in text and "500 feur" not in text and "sûr de moi" in text, "ni le bot, ni un exploit trop petit"
    assert await w.db.bumped(fast["id"], "points") == 60 and await w.db.bumped(victim["id"], "points") == 10


async def test_rendez_vous_de_18h(w):
    """Le dimanche le palmarès, sinon quiz et sondage à tour de rôle ; le sondage remplace ce qui n'a pas de matière."""
    monday = datetime(2026, 12, 21, tzinfo=w.cfg.tz)
    plans = [rendezvous._menu_of(monday + timedelta(days=i)) for i in range(7)]
    assert plans[6][0] == "palmares" and {plan[0] for plan in plans[:6]} == {"quiz", "sondage"} and all(plan[-1] == "sondage" for plan in plans)
    assert all(a[0] != b[0] for a, b in zip(plans[:6], plans[1:6]))
    done = []

    def kind(name, result):
        async def post(bot, db, cfg):
            done.append(name)
            return result
        return post

    async def meet(plan, **results):
        done.clear()
        with shorter(rendezvous, KINDS={name: kind(name, result) for name, result in results.items()}, _menu_of=lambda day: plan):
            await rendezvous.meet(w.bot, w.db, w.cfg)
        return done

    assert await meet(["quiz", "sondage"], sondage=True, quiz=True) == ["quiz"]
    assert await meet(["palmares", "sondage"], palmares=False, sondage=True) == ["palmares", "sondage"]

    member = await w.person()
    await w.say(member, "/quiz")
    assert not w.of("SendPoll")
    with shorter(rendezvous, KINDS={"quiz": kind("quiz", False)}):
        await w.say(BOSS, "/quiz")
    assert "Pas encore de quoi" in w.whispers(BOSS)[0]
