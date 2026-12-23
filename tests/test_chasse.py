"""« quoi → feur » : comprendre, répondre, laisser une chance aux membres, et se taire quand il faut."""

import asyncio
from collections import Counter
from contextlib import asynccontextmanager
from datetime import date

from outils import luck

from feurbot import moteur, progression, univers
from feurbot.handlers import chasse, recompenses


async def test_moteur_lecture(w):
    """Ce qui est un « quoi », ce qui n'en est pas un, et les sujets où l'on ne plaisante pas."""
    for text in ("quoi", "tu fais quoi ?", "QUOI", "koi", "kwa", "quoiiiii", "quoi (pas de feur)", "quoicoubeh", "bah quoi ptdr quoi"):
        assert moteur.read(text).quoi, text
    for text in ("pourquoi", "quoi de neuf", "pourquoi pas", "quoique", "", "🍕", "un carquois"):
        assert not moteur.read(text).quoi, text
    for text in ("feur", "Feur !", "coiffeur", "bah feur", "feurrr"):
        assert moteur.read(text).feur, text
    assert not moteur.read("j'ai vu le coiffeur du coin de la rue hier").feur, "parler de son coiffeur n'est pas une réponse"
    for text in ("mon père est mort", "je suis à l'hôpital", "il a un cancer, tu veux que je dise quoi", "elle s'est fait agresser", "condoléances"):
        reading = moteur.read(text)
        assert reading.serious and not reading.quoi and not reading.mood, text
    assert not moteur.read("je suis mort mdr").serious and not moteur.read("on est morts de rire").serious
    assert moteur.read("j'ai plus envie de vivre").serious and moteur.read("franchement je veux mourir").serious
    assert not moteur.read("j'ai envie de mourir ptdrrr").serious
    assert moteur.read("mdrrr").mood == "🤣" and moteur.read("bonne nuit tout le monde").mood == "😴" and moteur.read("salut").mood is None


async def test_moteur_repliques(w):
    """La tournure appelle sa réplique, et rien ne revient avant que tout soit sorti."""
    def said(text, **more):
        return moteur.answer(moteur.read(text), 15, **more)

    assert said("quoiiiiiii") == "Feuuuuuuuur." and said("quoi quoi quoi") == "Feur feur feur."
    shout = said("TU FAIS QUOI")
    assert "FEUR" in shout or "crier" in shout
    assert "Feur" in said("quoi mais pas de feur stp")
    with luck(0.1):
        assert said("n'importe quoi") == "N'importe feur." and said("avec quoi") == "Avec feur." and said("c'est quoi") == "C'est feur."
    with luck(0.9):
        round_ = Counter(said("tu fais quoi") for _ in moteur.ANSWERS)
    assert round_ == Counter(moteur.ANSWERS), "une réplique est revenue avant que les autres soient sorties"
    assert "premier" in said("quoi", first=True).lower() or "tout premier" in said("quoi", first=True)
    assert said("quoi", again=1) != said("quoi", again=1)
    for hour in range(24):
        with luck(0.1):
            assert "{" not in moteur.answer(moteur.read("quoi"), hour), hour
    assert len({moteur.draw("essai", ["a", "b"]) for _ in range(2)}) == 2
    suite = [moteur.draw("suite", ["a", "b", "c"]) for _ in range(60)]
    assert all(one != two for one, two in zip(suite, suite[1:])), "jamais deux fois la même d'affilée, même en changeant de pioche"


async def test_moteur_retenue(w):
    """Un message spontané pour douze du groupe, deux minutes d'écart, et le silence quand on le demande."""
    pulse = moteur.Pulse()
    assert pulse.may_speak(0), "un groupe calme a droit à un premier message"
    pulse.spoke(0)
    assert not pulse.may_speak(500), "personne n'a parlé depuis : il se tait"
    for i in range(12):
        pulse.hear(i % 3, 500 + i)
    assert pulse.may_speak(600) and pulse.talkers(60, 520) == 3 and not pulse.talkers(60, 700)
    pulse.spoke(600)
    for i in range(30):
        pulse.hear(i, 600 + i)
    assert not pulse.may_speak(660), "jamais deux fois en deux minutes"
    assert pulse.may_speak(800)
    pulse.hush(60, 800)
    assert pulse.hushed(850) and not pulse.may_speak(850) and not pulse.hushed(861)
    pulse.hush(10, 800)
    assert pulse.hushed(850), "un petit silence n'en raccourcit pas un plus long"

    moteur.give_aura(1, "🤡", 2, 60)
    assert [moteur.aura(1) for _ in range(3)] == ["🤡", "🤡", None] and moteur.aura(2) is None
    days = {date(2026, 12, 25): "noel", date(2027, 4, 1): "avril", date(2026, 11, 13): "vendredi13", date(2026, 12, 23): None, date(2027, 1, 13): None}
    assert all(moteur.special_day(day) == name for day, name in days.items())


@asynccontextmanager
async def head_start(w, seconds):
    """Laisse `seconds` d'avance aux membres (les choix de /reglages sont en secondes entières : trop long pour un test)."""
    real, chasse.value = chasse.value, lambda db, key: real(db, key) if key != "chasse" else asyncio.sleep(0, seconds)
    try:
        yield
    finally:
        chasse.value = real


async def test_chasse_gagnee(w):
    """Un membre répond avant le bot : c'est lui qui marque, une seule fois, et jamais sur son propre « quoi »."""
    victim, hunter, late = await w.person("Victime"), await w.person("Chasseur"), await w.person("Tardif")
    async with head_start(w, 0.15):
        hunt = asyncio.create_task(w.say(victim, "tu fais quoi ?"))
        await asyncio.sleep(0.03)
        assert w.reactions() == ["👀"] and not w.public(), "le bot montre qu'il a vu, et attend"
        await w.feed(message=w.message(victim, "feur"))
        assert not await w.db.bumped(victim["id"], "feur"), "répondre à son propre « quoi » ne rapporte rien"
        await asyncio.gather(*(w.feed(message=w.message(someone, "feur !")) for someone in (hunter, late)))
        won = {someone["first_name"]: await w.db.bumped(someone["id"], "feur") for someone in (hunter, late)}
        assert sorted(won.values()) == [0, 1], won
        winner = hunter if won["Chasseur"] else late
        assert "🏆" in w.reactions() and "plus rapide" in w.whispers(winner)[0], "le premier point s'explique, à lui seul"
        await hunt
        assert not w.public() and not w.of("SendSticker"), "battu, le bot ne répond pas en plus"
    assert (await w.db.get_user(winner["id"]))["points"] >= 50 + 5
    assert any("Plus vite que FEUR" in text for text in w.whispers(winner)), "succès débloqué"
    assert "victime" in await w.db.badges(victim["id"])


async def test_chasse_perdue(w):
    """Personne ne répond : le bot marque, d'une ligne, d'un sticker, d'un rare ou du Mega FEUR selon le tirage."""
    await w.db.conn.execute("DELETE FROM compteurs WHERE name = 'feur'")
    tried = ((0.9, None, None), (0.3, True, None), (0.03, True, "Rare · 1 chance sur 25"), (0.005, False, "Légendaire · 1 chance sur 100"))
    for value, sticker, button in tried:
        with luck(value):
            await w.say(await w.person("Victime"), "tu fais quoi")
        assert w.reactions()[0] == "🤡" and bool(w.of("SendSticker")) is bool(sticker), value
        if button:
            markup = (w.of("SendSticker") or [c for c in w.of("SendMessage") if c.text == univers.mega()])[0].reply_markup
            assert markup.inline_keyboard[0][0].text == button
    assert await w.db.bumped(w.bot.id, "feur") == len(tried), "ses points comptent aussi dans /top"
    late = await w.person("Tardif")
    await w.say(late, "feur")
    assert w.reactions() == ["🥱"] and not await w.db.bumped(late["id"], "feur"), "trop tard"
    with luck(0.45):
        await w.say(await w.person("Autre"), "quoi")
        assert "pour moi cette semaine" in w.public()[0], w.public()


async def test_chasse_abus(w):
    """« quoi » en boucle : deux réponses, un bâillement, puis plus rien. Et la victime ne gagne pas de points avec."""
    spammer = await w.person("Farceur")
    seen = []
    with luck(0.9):
        for _ in range(6):
            await w.say(spammer, "quoi")
            seen.append((len(w.public()), w.reactions()))
    assert [public for public, _ in seen] == [1, 1, 1, 0, 0, 0] and seen[3][1] == ["🥱"] and not seen[4][1], seen
    hunter, victim = await w.person("Chasseur"), None
    before = (await w.db.get_user(hunter["id"]))["points"]
    async with head_start(w, 0.15):
        for _ in range(chasse.PAID_PER_DAY + 3):
            victim = await w.person("Victime")
            hunt = asyncio.create_task(w.feed(message=w.message(victim, "quoi")))
            await asyncio.sleep(0.02)
            await w.feed(message=w.message(hunter, "feur"))
            await hunt
    gained = (await w.db.get_user(hunter["id"]))["points"] - before
    assert await w.db.bumped(hunter["id"], "feur") == chasse.PAID_PER_DAY + 3
    assert gained <= chasse.PAID_PER_DAY * 5 + 13 + 5 * recompenses.BADGE_POINTS + 10 * 3, f"{gained} points : la chasse se paie dix fois par jour au plus"


async def test_chasse_silence(w):
    """Sujet grave, bot coupé ou silence demandé : rien, pas même une réaction."""
    member, other = await w.person("Membre"), await w.person("Autre")
    await w.say(member, "mon grand-père est décédé hier")
    await w.say(other, "oh non... tu vas faire quoi")
    assert not w.public() and not w.reactions(), "on ne plaisante pas juste après"
    moteur.pulse.quiet_until = float("-inf")
    await w.db.set_setting("feur", False)
    await w.say(other, "quoi")
    assert not w.public() and not w.reactions()
    await w.db.set_setting("feur", True)
    assert (await w.db.record(other["id"]))["quoi"] == 2, "les « quoi » se comptent quand même"
    with luck(0):
        for _ in range(3):
            await w.say(other, "oui")
        assert sum(bool(w.of(name)) for name in ("SendSticker",)) == 0, "les stickers répondent seulement à « quoi »"


async def test_epidemie(w):
    await w.db.conn.execute("DELETE FROM usage")
    with luck(0.9):
        for i in range(6):
            await w.say(await w.person(f"Victime {i}"), "quoi")
            found = [text for text in w.public() if "Épidémie" in text]
            assert bool(found) is (i == 2), f"une fois par jour, à la troisième victime ({i})"


async def test_premier_avril(w):
    """Le 1er avril, QUOI a pris les commandes."""
    real, moteur.special_day = moteur.special_day, lambda day: "avril"
    try:
        await w.say(await w.person("Victime"), "quoi")
        assert "quoi" in w.public()[0].lower() and "feur" not in w.public()[0].lower().replace("feurbot", ""), w.public()
    finally:
        moteur.special_day = real


async def test_reactions_a_nous(w):
    """Nos emojis en réaction si le groupe les permet ; sinon les ordinaires, sans réessayer à chaque fois."""
    member = await w.person("Victime")
    w.session.own_reactions = True
    await w.say(member, "quoi")
    assert w.of("SetMessageReaction")[0].reaction[0].type == "custom_emoji"
    w.session.own_reactions = False
    await w.say(await w.person("Autre"), "quoi")
    assert [c.reaction[0].type for c in w.of("SetMessageReaction")] == ["custom_emoji", "emoji"]
    await w.say(await w.person("Encore"), "quoi")
    assert [c.reaction[0].type for c in w.of("SetMessageReaction")] == ["emoji"], "le refus est retenu"


async def test_succes(w):
    """Chaque succès a son personnage et un compteur qui existe vraiment."""
    member = await w.person("Collectionneur")
    record = await w.db.record(member["id"])
    fed = {"feur", "code2", "duel", "couronne", "survie", "coupable", "imposteur", "salut", "don", "memorable", "nuit", "flocko0"}  # table compteurs
    for name, badge in progression.BADGES.items():
        assert badge.face in recompenses.PERSOS and badge.stat in {*record, *fed}, name
    assert not progression.earned({}) and "zero" in progression.earned({"flocko0": 1})
    assert len(recompenses.PERSOS) == 40 and len(recompenses.RARES) == 6
