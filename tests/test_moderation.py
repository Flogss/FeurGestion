"""La modération : liens piégés, videur à deux clés, cartes partagées, signalements, contestations, limites et anti-raid."""

import asyncio
import json
import time

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message
from faux_telegram import CHAT
from outils import BOSS, DAY, HOUR, brain, free, near, verdict

from feurbot import ai, liens, utils
from feurbot.handlers import raid, videur

AD = "revenus passifs garantis dès demain, écris moi en mp pour les détails"

FAKE = """https://steamcommunlty.com/tradeoffer/new http://discord-nitro.gift/claim https://telegram-premium.xyz https://paypa1.com/login discörd.com
https://xn--discrd-zxa.com https://dicsord.com/gift http://www.paypal.com.secure-id.ru/x https://grabify.link/ABC https://iplogger.org/2x
http://185.22.14.9/login https://www.google.com@evil-site.ru/ https://colissimo-livraison.com ameli-remboursement.fr https://arnazon.com/deal
https://steam-gift.ru https://telegrarn.org https://аmаzоn.com vinted-paiement.fr https://netfliix.com https://leboncoin-securise.com
https://stеаmcommunity.com https://instagrarn.com http://free-telegram-premium.top""".split()
REAL = """https://www.youtube.com/watch?v=abc https://youtu.be/abc https://t.me/feurchat https://discord.gg/abcd https://support.discord.com/hc
https://store.steampowered.com/app/1 steamdb.info https://www.amazon.fr/dp/B0 https://amazon.it/x https://www.lemonde.fr/article
https://medium.com/@quelquun/x http://192.168.1.1 https://fr.wikipedia.org/wiki/Discorde discorde.fr https://laporte.fr https://finance.yahoo.com
https://café.fr https://россия.рф https://www.vinted.be/x https://open.spotify.com/track/1 https://github.com/x https://pineapple-login.com
https://letelegramme.fr https://steamgifts.com https://wa.me/33 https://www.impots.gouv.fr/accueil https://amelie.fr https://twitch.tv/x
https://x.com/a https://vm.tiktok.com/abc https://chat.whatsapp.com/abc https://bit.ly/abc https://winamax.fr tg://user?id=5""".split()


def link(url):
    """Un message fait d'un seul lien, comme Telegram le décrit."""
    return {"text": url, "entities": [{"type": "url", "offset": 0, "length": len(url)}]}


def hidden(shown, url):
    """Un texte cliquable qui mène à `url`."""
    return {"text": shown, "entities": [{"type": "text_link", "offset": 0, "length": len(shown), "url": url}]}


def file(name):
    return {"document": {"file_id": "D", "file_unique_id": "d", "file_name": name}}


# ---------------------------------------------------------------- Liens piégés


async def test_liens_reperes(w):
    someone = await w.person()

    def why(content, stranger=False):
        return liens.trap(Message.model_validate(w.message(someone, **content)), stranger)

    assert not [url for url in FAKE if not why(link(url))] and not [(url, why(link(url))) for url in REAL if why(link(url))]
    for shown, url, trapped in (
        ("https://telegram.org", "https://evil.ru", True), ("clique sur telegram.org vite", "https://abc.ru", True), ("lemonde.fr", "https://bit.ly/x", True),
        ("youtube.com", "https://youtu.be/x", False), ("discord.com", "https://discord.gg/x", False), ("google.fr", "https://google.com", False),
        ("ma vidéo", "https://bit.ly/x", False), ("regarde asp.net ici", "https://microsoft.com", False),
    ):
        assert bool(why(hidden(shown, url))) is trapped, (shown, url)
    for name, member, stranger in (("vacances.mp4.exe", True, True), ("photo.jpg .scr", True, True), ("mon-jeu.apk", False, True), ("cours.pdf", False, False)):
        assert (bool(why(file(name))), bool(why(file(name), True))) == (member, stranger), name


async def test_lien_piege_dans_le_groupe(w):
    regular, stranger = await w.person("Habitué"), await w.person("Inconnu", messages=0)
    sent = await w.say(regular, **link("https://steamcommunlty.com/tradeoffer"))
    assert w.deleted() == {sent["message_id"]} and not w.of("RestrictChatMember") and not w.public(), "un ancien s'est peut-être fait voler son compte"
    assert "imite Steam" in w.whispers(regular)[0] and "mot de passe" in w.whispers(regular)[0]
    assert "Lien piégé" in w.whispers(BOSS)[0] and "steamcommunlty" in w.whispers(BOSS)[0]
    await w.press(BOSS, "Mute 24 h")
    assert near(w.of("RestrictChatMember")[0].until_date, DAY)

    await w.say(stranger, **link("https://grabify.link/ABC"))
    assert w.deleted() and near(w.of("RestrictChatMember")[0].until_date, DAY) and "adresse IP" in w.whispers(stranger)[0]
    await w.say(BOSS, **link("https://grabify.link/ABC"))
    assert not w.deleted(), "l'équipe peut montrer un lien piégé"
    await w.db.set_setting("liens", False)
    await w.say(await w.person("Autre"), **link("https://grabify.link/ABC"))
    assert not w.deleted()
    await w.db.set_setting("liens", True)


# ---------------------------------------------------------------- Videur


async def test_videur_decide(w):
    clue = ["des mots de vendeur"]
    for category, sure, clues, level, expected in (
        ("pub", 95, clue, "normale", "mute"), ("pub", 100, [], "normale", "retire"), ("pub", 100, [], "forte", "retire"), ("pub", 75, clue, "normale", "signale"),
        ("pub", 50, clue, "normale", None), ("ok", 100, clue, "normale", None), ("inventée", 100, clue, "forte", None),
        (None, 0, clue, "normale", "signale"), (None, 0, [], "normale", None),
        ("pub", 95, clue, "douce", "signale"), ("pub", 79, clue, "douce", None), ("vente", 86, clue, "forte", "mute"), ("vente", 50, [], "forte", "signale"),
    ):
        assert videur.decide(category, sure, clues, level) == expected, (category, sure, clues, level)


async def test_videur_deguisements(w):
    assert videur.flat("G4gne de l'arg3nt") == "gagne de l'argent" and videur.flat("é c r i s moi") == "ecris moi" and videur.flat("сrурtо") == "crypto"
    assert videur.flat("j'ai 150 € en 2026") == "j'ai 150 € en 2026", "un vrai nombre reste un nombre"
    assert videur.alike(AD, AD.replace("garantis", "assurés").upper()) and not videur.alike(AD, "bonjour, vous avez vu le match hier soir ?")
    assert videur.alike("mp moi", "MP moi !") and not videur.alike("mp moi", "mp moi vite") and not videur.alike("😂", "🔥")
    for text, families in ((AD, 2), ("je vends ma console 150 €", 1), ("livraison rapide, menu en mp", 2), ("qui a le wifi de la fac", 0), ("je gagne tout le temps à fifa", 1)):
        assert videur._pitches(text) == families, (text, videur._pitches(text))


async def test_videur_deux_cles(w):
    quiet, doubtful = await w.person("Discret", messages=0), await w.person("Louche", messages=0)
    with brain(verdict("pub")) as judge:
        sent = await w.say(quiet, "venez découvrir mon univers, vous allez adorer")
        assert w.deleted() == {sent["message_id"]} and not w.of("RestrictChatMember"), "l'IA toute seule ne mute personne"
        assert "attend l'avis de l'équipe" in w.whispers(quiet)[0] and "sans sanction" in w.whispers(BOSS)[0] and not w.public()
        await w.press(BOSS, "C'est bon")
        assert "tout est bon" in w.whispers(quiet)[0] and await w.db.last_action(quiet["id"], "trust")
        asked = len(judge.asked)
        await w.say(quiet, "merci, j'ai eu peur")
        await w.say(quiet, "https://mon-univers.example")
        assert not w.deleted() and len(judge.asked) == asked, "vérifié par l'équipe : on ne lui refait pas le coup"
    with brain(verdict("arnaque", 70)):
        sent = await w.say(doubtful, "j'ai une méthode à vous montrer les amis")
        assert not w.deleted() and not w.whispers(doubtful) and "Laissé en place" in w.whispers(BOSS)[0], "un doute n'est pas une preuve"
        await w.press(BOSS, "Supprimer")
        assert w.deleted() == {sent["message_id"]} and "Message supprimé" in w.of("EditMessageText")[0].text


async def test_videur_indices(w):
    for name, texts, expected in (
        ("Crypto VIP", ["bonjour tout le monde"], "son nom fait de la pub"), ("Vendeur", [AD], "des mots de vendeur"),
        ("Bavard", ["coucou"], "il mentionne tout le monde"),
    ):
        utils._cooldowns.clear()
        entities = [{"type": "mention", "offset": 0, "length": 2}] * 5 if name == "Bavard" else None
        with brain(ai.AIError("panne")):
            for text in texts:
                await w.say(await w.person(name, messages=0), text, entities=entities)
        assert expected in w.whispers(BOSS)[0] and "sans avis de l'IA" in w.whispers(BOSS)[0] and not w.deleted(), name
    with brain(ai.AIError("panne")):
        await w.say(await w.person("Un", messages=0), "venez tous sur mon stream ce soir à vingt heures")
        assert not w.whispers(BOSS)
        await w.say(await w.person("Deux", messages=0), "venez tous sur mon stream ce soir vers vingt heures")
        assert "un autre compte a écrit la même chose" in w.whispers(BOSS)[0]


async def test_videur_apprend(w):
    await w.db.set_setting("pubs", [])
    with brain(verdict("pub")):
        await w.say(await w.person("Vendeur", messages=0), AD)
        assert w.of("RestrictChatMember")
        await w.press(BOSS, "Bannir")
    with brain(verdict("ok")) as judge:
        await w.say(await w.person("Copie", messages=0), AD.replace("garantis", "assurés"))
        assert w.of("RestrictChatMember") and w.deleted() and not judge.asked, "l'équipe a déjà jugé ce texte : pas besoin de l'IA"
    with brain(ai.AIError("panne")):
        await w.say(await w.person("Crypto VIP", messages=0), "bonjour tout le monde ça va")
        await w.press(BOSS, "Bannir")
    with brain(verdict("ok")):
        await w.say(await w.person("Poli", messages=0), "bonjour tout le monde, ça va ?")
        assert not w.deleted() and not w.of("RestrictChatMember") and not w.whispers(BOSS), "le bonjour d'un vendeur banni reste un bonjour"
    await w.db.set_setting("pubs", [])


async def test_ia_qui_cite_un_lien(w):
    answer = ai._safe('{"categorie": "pub", "sur": 95, "raison": "renvoie vers pub.com"}')
    assert json.loads(answer) == {"categorie": "pub", "sur": 95, "raison": "renvoie vers [lien retiré]"}, "retirer le lien ne casse pas le JSON"
    assert ai._safe("va sur https://pub.com/x, c'est bien @flo") == "va sur [lien retiré] c'est bien flo"


async def test_videur_juge_remplacant(w):
    async def courts(messages, max_tokens, models=ai.WRITE_MODELS, **options):
        if models == ai.JUDGE_MODELS:
            raise ai.AIError("plus de demandes aujourd'hui")
        return verdict("pub", 99)

    with brain(""):
        ai.complete = courts
        await w.say(await w.person("Vendeur", messages=0), AD)
    assert not w.deleted() and not w.of("RestrictChatMember") and "sûr à 80 %" in w.whispers(BOSS)[0], "il accuse des innocents : il ne punit pas"


async def test_compte_recent(w):
    young, old = await w.person("Tout neuf", messages=7, id=w.db._newest - 1000), await w.person("Vieux compte", messages=7)
    await w.say(young, **link("https://exemple.fr"))
    assert w.deleted() and "10 premiers messages" in w.whispers(young)[0]
    await w.say(old, **link("https://exemple.fr"))
    assert not w.deleted()
    await w.say(BOSS, f"/info {young['id']}")
    assert "Compte récent" in w.whispers(BOSS)[0]


async def test_faux_admin(w):
    """« Je suis l'admin, écris-moi » : même nom que quelqu'un de l'équipe, à l'arrivée ou après coup."""
    def warned():
        return any("Même nom que l'équipe" in text for text in w.whispers(BOSS))

    await w.join(await w.person("FLО", messages=None))
    assert warned(), "le O est une lettre russe"
    await w.join(await w.person("Flo Rian", messages=None))
    assert not warned(), "un nom qui commence pareil, ça arrive"
    member = await w.person("Discret")
    await w.say({**member, "first_name": "Flo"}, "coucou")
    assert warned() and not w.of("RestrictChatMember"), "l'équipe est prévenue, elle décide"


# ---------------------------------------------------------------- L'équipe


async def test_carte_fermee_partout(w):
    seller, modo = await w.person("Vendeur", messages=0), await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    with brain(verdict("pub")):
        await w.say(seller, AD)
    await w.press(modo, "Libérer")
    cards = {edit.chat_id: edit for edit in w.of("EditMessageText")}
    assert {BOSS["id"], modo["id"]} <= set(cards) and all("Libéré" in card.text and "Modo" in card.text and not card.reply_markup for card in cards.values())
    assert await w.db.last_action(seller["id"], "trust")
    await w.db.remove_mod(modo["id"])


async def test_signalements_ensemble(w):
    stranger, regular = await w.person("Inconnu", messages=6), await w.person("Ancien", messages=400)
    voices = [await w.person(name, messages=80) for name in ("Ana", "Bob", "Cléo")]
    bad = await w.say(stranger, "message horrible")
    await w.say(voices[0], "/report", reply_to=bad)
    assert w.of("ForwardMessage") and "message horrible" in w.whispers(BOSS)[0]
    await w.say(voices[1], "/report", reply_to=bad)
    assert not w.of("ForwardMessage") and "2 signalements" in w.of("EditMessageText")[0].text and bad["message_id"] not in w.deleted(), "une carte, pas deux"
    await w.say(voices[2], "/report", reply_to=bad)
    assert bad["message_id"] in w.deleted() and near(w.of("RestrictChatMember")[0].until_date, HOUR) and "Plusieurs membres" in w.whispers(stranger)[0]
    await w.press(BOSS, "Bannir")
    assert w.of("BanChatMember") and all("Merci" in w.whispers(voice)[0] for voice in voices)

    utils._cooldowns.clear()
    joke = await w.say(regular, "blague de mauvais goût")
    for voice in [await w.person(f"Nouveau{i}", messages=10) for i in range(3)]:
        await w.say(voice, "/report", reply_to=joke)
        assert joke["message_id"] not in w.deleted(), "trois nouveaux d'accord entre eux ne décident de rien"
    for voice in voices:
        await w.say(voice, "/report", reply_to=joke)
    assert joke["message_id"] in w.deleted() and not w.of("RestrictChatMember"), "un habitué n'est pas muté pour autant"
    await w.press(BOSS, "Ignorer")
    assert "rien de grave" in w.whispers(voices[0])[0]


async def test_appel_a_l_equipe(w):
    member = await w.person("Inquiet")
    sent = await w.say(member, "@admin venez voir svp")
    assert "On t'appelle" in w.whispers(BOSS)[0] and str(sent["message_id"]) in w.whispers(BOSS)[0] and w.reactions() == ["🫡"] and not w.public()
    await w.say(member, "@admin allô")
    assert not w.whispers(BOSS) and not w.reactions(), "un appel par minute"


async def test_contester(w):
    seller, other = await w.person("Vendeur", messages=0), await w.person("Autre")
    with brain(verdict("pub")):
        await w.say(seller, AD)
    await w.press(other, "C'est une erreur")
    assert not w.whispers(BOSS), "personne ne conteste à sa place"
    await w.press(seller, "C'est une erreur")
    assert "conteste" in w.whispers(BOSS)[0] and AD in w.whispers(BOSS)[0] and "Transmis" in w.alerts()[0]
    await w.press(seller, "C'est une erreur")
    assert not w.whispers(BOSS) and "déjà transmis" in w.alerts()[0]
    await w.press(BOSS, "Refuser")
    assert "La sanction reste" in w.whispers(seller)[0] and not w.of("RestrictChatMember")

    innocent = await w.person("Innocent", messages=0)
    with brain(verdict("pub")):
        await w.say(innocent, AD.replace("demain", "ce soir"))
    _, cleared = await w.db.bouncer_record()
    await w.press(innocent, "C'est une erreur")
    await w.press(BOSS, "Libérer")
    assert w.of("RestrictChatMember")[0].permissions.can_send_messages and (await w.db.bouncer_record())[1] == cleared + 1


async def test_antiflood_se_conteste(w):
    await w.db.set_setting("antiflood", "normal")
    try:
        fast = await w.person("Rapide")
        for seconds in (60, 600, HOUR):
            until = None
            for i in range(8):
                await w.say(fast, f"message {seconds} {i}")
                until = until or next((call.until_date for call in w.of("RestrictChatMember")), None)
            assert near(until, seconds)
            if seconds < HOUR:
                await w.press(BOSS, "Annuler")
                free(w, fast)
        await w.press(fast, "C'est une erreur")
        assert "conteste" in w.whispers(BOSS)[0] and "message 3600" in w.whispers(BOSS)[0]
    finally:
        await w.db.set_setting("antiflood", "off")


async def test_raison_d_un_toucher(w):
    victim, member = await w.person("Victime"), await w.person()
    await w.say(BOSS, f"/mute {victim['id']} 1h")
    assert "Pour quelle raison" in w.whispers(BOSS)[-1]
    await w.press(member, "Insultes")
    assert w.alerts() and not (await w.db.last_action(victim["id"], "mute"))["reason"]
    await w.press(BOSS, "Insultes")
    assert (await w.db.last_action(victim["id"], "mute"))["reason"] == "Insultes"
    notice = next(edit for edit in w.of("EditMessageText") if edit.chat_id == CHAT)
    assert "Insultes" in notice.text and "1h" in notice.text and notice.reply_markup, "l'annonce est complétée et garde ses boutons"
    await w.say(BOSS, f"/ban {victim['id']} pub en boucle")
    assert w.of("BanChatMember") and not any("Pour quelle raison" in text for text in w.whispers(BOSS)), "il l'a déjà dite"


async def test_preuve(w):
    rude, other = await w.person("Malpoli"), await w.person("Autre")
    insult = await w.say(rude, "vous êtes tous <b>nuls</b>")
    await w.say(BOSS, "/mute 1h insultes", reply_to=insult)
    assert (await w.db.last_action(rude["id"], "mute"))["proof"] == "vous êtes tous <b>nuls</b>"
    await w.say(BOSS, f"/info {rude['id']}")
    assert "vous êtes tous &lt;b&gt;nuls" in w.whispers(BOSS)[0]
    await w.say(BOSS, f"/mute {other['id']} 1h rien à voir", reply_to=insult)
    assert (await w.db.last_action(other["id"], "mute"))["proof"] is None, "le message d'un autre n'est pas une preuve"


async def test_modo_emballe(w):
    modo = await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    for i in range(8):
        await w.say(modo, f"/ban {(await w.person(f'Cible{i}'))['id']} spam")
        assert w.of("BanChatMember"), i
    last = await w.person("Dernier")
    await w.say(modo, f"/kick {last['id']} spam")
    assert not w.of("BanChatMember") and "Demande à un admin" in w.whispers(modo)[0] and "/unmod" in w.whispers(BOSS)[0]
    await w.say(modo, f"/ban {last['id']} spam")
    assert not w.of("BanChatMember") and not w.whispers(BOSS), "une seule alerte"
    await w.say(modo, f"/mute {last['id']} 1h spam")
    assert w.of("RestrictChatMember"), "il peut toujours calmer quelqu'un"
    await w.say(BOSS, f"/ban {last['id']} spam")
    assert w.of("BanChatMember")
    await w.db.remove_mod(modo["id"])


async def test_warns_oublies(w):
    member = await w.person("Assagi")
    for _ in range(2):
        await w.db.add_warn(member["id"], BOSS["id"], "vieux")
    await w.db.conn.execute("UPDATE warns SET created_at = created_at - 31 * 86400 WHERE user_id = ?", (member["id"],))
    await w.say(BOSS, f"/warn {member['id']} encore")
    assert "Warn 1/3" in w.public()[0] and not w.of("RestrictChatMember"), "deux warns du mois dernier ne valent plus rien"


async def test_erreurs_en_francais(w):
    victim = await w.person("Victime")
    w.session.fail = lambda method: TelegramBadRequest(
        method=method, message="Bad Request: not enough rights to restrict/unrestrict chat member") if type(method).__name__ == "RestrictChatMember" else None
    await w.say(BOSS, f"/mute {victim['id']} 1h spam")
    assert "Il me manque un droit d'admin" in w.whispers(BOSS)[0] and not w.public() and not await w.db.last_action(victim["id"], "mute")
    assert utils.explain(TelegramBadRequest(method=None, message="Bad Request: tout <nouveau>")) == "❌ Telegram : Bad Request: tout &lt;nouveau&gt;"


# ---------------------------------------------------------------- Anti-raid


async def crowd(w, count, name="Raideur"):
    """`count` comptes inconnus arrivent d'un coup. Retourne ces gens, et tout ce que le bot a fait pendant ce temps."""
    people, calls = [], []
    for i in range(count):
        people.append(await w.person(f"{name}{i}", messages=None))
        await w.join(people[-1])
        calls += w.session.calls
    w.session.calls[:] = calls
    return people


def held(w):
    return [call.user_id for call in w.of("RestrictChatMember") if not call.permissions.can_send_messages]


async def test_raid_banni(w):
    await w.db.set_setting("raid_en_cours", None)
    member, regular = await w.person("Membre"), await w.person("Ancien", messages=300)
    raiders = await crowd(w, raid.CROWD)
    assert sorted(held(w)) == [person["id"] for person in raiders], "les huit attendent, les premiers arrivés aussi"
    assert all(near(call.until_date, HOUR) for call in w.of("RestrictChatMember")) and "Tu pourras écrire" in w.whispers(raiders[0])[-1]
    assert sum("Un raid ?" in text for text in w.whispers(BOSS)) == 1 and len(w.public()) == raid.CROWD - 1, "une seule alerte, et plus un seul accueil"
    late = (await crowd(w, 1, "Retard"))[0]
    assert held(w) == [late["id"]] and not any("Un raid ?" in text for text in w.whispers(BOSS))
    await w.join(regular)
    assert not held(w), "quelqu'un qu'on connaît rentre chez lui"
    await w.press(member, "Les bannir")
    assert w.alerts() and not w.of("EditMessageText")
    await w.press(BOSS, "Les bannir")
    assert "Bannir les 9 comptes" in w.of("EditMessageText")[0].text and not w.of("BanChatMember"), "une confirmation avant"
    await w.press(BOSS, "Oui, tous")
    await asyncio.sleep(0.7)
    assert {call.user_id for call in w.of("BanChatMember")} == {person["id"] for person in [*raiders, late]}
    assert (await w.db.last_action(late["id"], "ban"))["reason"] == "raid"
    await w.click(BOSS, "raid:open")
    assert "déjà réglé" in w.alerts()[0]
    await crowd(w, 1, "Après")
    assert not held(w), "l'alerte est finie"


async def test_raid_d_un_seul_coup(w):
    """Vingt comptes dans la même seconde, puis deux personnes de l'équipe qui décident en même temps."""
    await w.db.set_setting("raid_en_cours", None)
    modo = await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    raiders = [await w.person(f"Vague {number}", messages=None) for number in range(20)]
    await asyncio.gather(*(w.join(person) for person in raiders))
    everyone = {person["id"] for person in raiders}
    assert set(held(w)) == everyone and set((await w.db.get_setting("raid_en_cours"))["ids"]) == everyone, "personne n'échappe à la liste"
    assert sum("Un raid ?" in text for text in w.whispers(BOSS)) == 1, "une seule alerte"
    await w.press(BOSS, "Les bannir")
    await asyncio.gather(w.press(BOSS, "Oui, tous"), w.press(modo, "Les laisser entrer"))
    await asyncio.sleep(1.3)
    freed = [call for call in w.of("RestrictChatMember") if call.permissions.can_send_messages]
    assert bool(w.of("BanChatMember")) != bool(freed), "deux ordres contraires : un seul compte"


async def test_raid_pour_rien(w):
    """Un lien partagé dans un autre groupe : du monde arrive, mais ce sont de vraies gens."""
    await w.db.set_setting("raid_en_cours", None)
    people = await crowd(w, raid.CROWD, "Curieux")
    await w.press(BOSS, "Les laisser entrer")
    await asyncio.sleep(0.6)
    assert {call.user_id for call in w.of("RestrictChatMember") if call.permissions.can_send_messages} == {person["id"] for person in people}
    assert "C'est ouvert" in w.whispers(people[0])[0] and not await w.db.last_action(people[0]["id"], "trust"), "libre d'écrire, mais encore surveillé"


async def test_pas_un_raid(w):
    await w.db.set_setting("raid_en_cours", None)
    await crowd(w, raid.CROWD - 1)
    assert not held(w), "sept arrivées, ce n'est pas un raid"
    raid._arrivals.clear()
    restless = await w.person("Indécis", messages=None)
    for _ in range(raid.CROWD + 2):
        await w.join(restless)
        assert not held(w), "la même personne qui entre et sort"
    raid._arrivals.clear()
    await crowd(w, raid.CROWD - 1)
    raid._arrivals[0] = (time.time() - raid.WINDOW - 5, raid._arrivals[0][1])
    await crowd(w, 1)
    assert not held(w), "huit arrivées étalées"
    raid._arrivals.clear()
    await w.db.set_setting("raid", False)
    await crowd(w, raid.CROWD + 1)
    assert not held(w) and not await w.db.get_setting("raid_en_cours")
    await w.db.set_setting("raid", True)
