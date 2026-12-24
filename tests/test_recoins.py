"""Ce qui n'arrive presque jamais, donc un soir de grande affluence : deux appuis au même instant, Telegram qui refuse,
une journée trop longue, des droits perdus. Et ce que font les tâches planifiées quand leur heure arrive."""

import asyncio
import os
import random
import time
from io import BytesIO

import aiohttp
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import ChatMemberAdministrator, ChatMemberBanned, ChatMemberLeft, ChatMemberOwner, ChatMemberRestricted
from faux_telegram import BOT_ID, CHAT
from outils import BOSS, brain, bubbles, complaints, hurry, raises, shorter
from PIL import Image

from feurbot import ai, site, utils
from feurbot.config import load_config
from feurbot.content import send_content
from feurbot.handlers import backup, chasse, collection, events, imposteur, info, proces, profil, raid, rendezvous, resume, welcome

BOT = {"id": BOT_ID, "is_bot": True, "first_name": "FeurBot"}


def refuse(names, reason, where=None):
    """Telegram refuse ces actions-là (dans la conversation `where`, si elle est donnée)."""
    names = (names,) if isinstance(names, str) else names
    return lambda method: TelegramBadRequest(method=method, message=f"Bad Request: {reason}") if (
        type(method).__name__ in names and where in (None, getattr(method, "chat_id", None))) else None


async def together(w, *actions, lag=lambda: random.uniform(0.002, 0.015)):
    """Tout part au même instant, sur un réseau qui prend son temps : c'est là que deux appuis se croisent."""
    w.session.lag = lag
    await asyncio.gather(*actions)
    w.session.lag = lambda: 0


async def later(seconds, action):
    await asyncio.sleep(seconds)
    await action


async def test_lancer_deux_fois(w):
    """Un double appui sur « Lancer » ne fait pas sauter le tour du premier joueur."""
    people = [await w.person(name) for name in ("Anna", "Bilal", "Chloé")]
    await w.say(people[0], "/imposteur")
    await asyncio.sleep(0.01)
    for someone in people[1:]:
        await w.press(someone, "Je joue")

    await together(w, w.press(people[0], "Lancer"), later(0.01, w.press(people[0], "Lancer")), lag=lambda: 0.02)
    await asyncio.sleep(0.05)
    game = imposteur._games[CHAT]
    assert game.turn == next(iter(game.players)), "le premier joueur a encore la parole"


async def test_dixieme_joueur(w):
    """La partie se lance pendant que le dernier s'inscrit : personne ne perd son tour."""
    people = [await w.person(f"Joueur {number}") for number in range(imposteur.MOST)]
    await w.say(people[0], "/imposteur")
    await asyncio.sleep(0.01)
    for someone in people[1:-1]:
        await w.press(someone, "Je joue")
    await together(w, w.press(people[-1], "Je joue"), w.press(people[0], "Lancer"))
    await asyncio.sleep(0.05)
    game = imposteur._games[CHAT]
    assert game.turn == next(iter(game.players))


async def test_verdict_et_vote_au_meme_instant(w):
    accuser, accused, *jury = [await w.person(name) for name in ("Accusateur", "Accusé", *(f"Juré {number}" for number in range(9)))]
    utils._cooldowns.clear()
    await w.say(accuser, "/proces", reply_to=w.message(accused, "je mets du yaourt dans mes pâtes"))
    bench = w.message(BOT, "procès", message_id=proces._case["message"])
    await together(w, *(w.click(juror, "proces:guilty", bench) for juror in jury))
    assert not complaints.heard, complaints.heard[:2]
    verdicts = [call.text for call in w.of("EditMessageText") if "Coupable" in (call.text or "")]
    assert len(verdicts) == 1 and "7 à 0" in verdicts[0] and not proces._case, verdicts
    assert await w.db.bumped(accused["id"], "coupable") == 1 and await w.db.get_setting("proces_en_cours") is None


async def test_donner_en_rafale(w):
    """Huit appuis d'un coup : le nombre de cadeaux par jour tient quand même."""
    giver, friend = await w.person("Pressé"), await w.person("Gâté")
    for _ in range(12):
        await w.db.catch(giver["id"], "rire")
    await together(w, *(w.click(giver, f"don2:rire:{friend['id']}") for _ in range(8)))
    assert (await w.db.owned(friend["id"]))["rire"] <= collection.GIFTS_PER_DAY
    assert await w.db.bumped(giver["id"], "don") == (await w.db.owned(friend["id"]))["rire"]


async def test_quoi_debarque_pendant_un_quoi(w):
    """Quelqu'un dit « quoi » à l'instant où QUOI débarque : le plus rapide gagne quand même son personnage."""
    fallen, hunter = await w.person("Tombé"), await w.person("Chasseur")
    await w.db.set_setting("chasse", 0)
    with shorter(chasse, ARRIVAL=1):
        for wait in (0, 0.005, 0.01, 0.015):  # le « quoi » tombe pendant que QUOI est en route, un peu plus tard à chaque fois
            collected = sum((await w.db.owned(hunter["id"])).values())
            chasse._falls.clear()
            await together(w, chasse.arrival(w.bot, w.db, w.cfg), later(wait, w.say(fallen, "tu fais quoi")), later(0.2, w.say(hunter, "feur")), lag=lambda: 0.02)
            assert sum((await w.db.owned(hunter["id"])).values()) > collected, f"« quoi » {wait} s après : la chasse de QUOI a été fermée par l'autre"


# --- Ce que chaque tâche planifiée fait vraiment, quand son heure arrive ---


async def test_taches_du_jour(w):
    ran = []

    async def now(name, hour, bot, db, cfg, job):
        ran.append((name, hour))
        await job()

    with shorter(backup, every_day=now), shorter(rendezvous, every_day=now), shorter(resume, every_day=now):
        await backup.backup_loop(w.bot, w.db, w.cfg)
        copy = w.of("SendDocument")[0]
        assert copy.chat_id == w.cfg.log_chat_id and copy.disable_notification and copy.document.data.startswith(b"SQLite format 3"), "de nuit, sans bruit"

        w.session.calls.clear()
        await w.db.set_setting("sondage", False)
        await rendezvous.meeting_loop(w.bot, w.db, w.cfg)
        assert not w.session.calls, "coupé dans /reglages : rien ne part"
        await w.db.set_setting("sondage", None)
        await rendezvous.meeting_loop(w.bot, w.db, w.cfg)
        assert w.of("SendPoll") or w.public(), "à 18 h, un rendez-vous"

        chatty = await w.person("Bavard")
        await w.db.forget_old_lines(hours=-1)
        for number in range(resume.MIN_MESSAGES + 1):
            await w.db.add_chat_line(chatty["id"], "Bavard", f"message {number}", 900_000 + number)
        await w.db.conn.execute("UPDATE chat_log SET at = at - 3 * 86400 WHERE message_id = 900000")
        with brain("• Une belle journée"):
            w.session.calls.clear()
            await w.db.set_setting("resume", False)
            await resume.summary_loop(w.bot, w.db, w.cfg)
            assert not w.public() and len(await w.db.chat_lines()) == resume.MIN_MESSAGES, "coupé : pas de résumé, mais les vieux messages partent quand même"
            await w.db.set_setting("resume", None)
            await w.db.set_setting("resume_last_id", 0)
            await resume.summary_loop(w.bot, w.db, w.cfg)
            assert "belle journée" in w.public()[0]
    assert ran == [("Sauvegarde", 4), ("Sondage", 18), ("Sondage", 18), ("Résumé", 23), ("Résumé", 23)], ran


async def test_longue_journee(w):
    """Trop de messages pour une seule question à l'IA : elle lit par morceaux, et pas un message ne se perd."""
    chatty = await w.person("Bavard")
    await w.db.forget_old_lines(hours=-1)
    for number in range(120):
        await w.db.add_chat_line(chatty["id"], "Bavard", f"n°{number}. " + "blabla " * 50, 800_000 + number)
    await w.db.set_setting("resume_last_id", 0)
    with hurry(), brain("• De tout") as ask:
        assert await resume.post_summary(w.bot, w.db, w.cfg)
    *notes, final = [messages for messages in ask.asked if messages[0]["content"] in (resume.NOTES, resume.SYSTEM)]
    assert len(notes) > 1 and all(len(messages[1]["content"]) <= resume.CHUNK_CHARS + 500 for messages in notes)
    read = "".join(messages[1]["content"] for messages in notes)
    assert all(f"n°{number}. " in read for number in range(120))
    assert final[0]["content"] == resume.SYSTEM and "Notes prises au fil de la journée" in final[1]["content"]


async def test_resume_qui_rate(w):
    """L'IA en panne, ou Telegram : l'admin sait pourquoi, et la même journée pourra se résumer plus tard."""
    chatty = await w.person("Bavard")
    for number in range(resume.MIN_MESSAGES + 1):
        await w.db.add_chat_line(chatty["id"], "Bavard", f"message {number}", 700_000 + number)
    await w.db.set_setting("resume_last_id", 0)
    await w.say(BOSS, "/resume")
    assert "Pas de clé" in w.whispers(BOSS)[0]
    with brain(ai.AIError("panne")):
        await w.say(BOSS, "/resume")
        assert "sieste" in w.whispers(BOSS)[0] and not w.public()
    w.may_break = True
    with brain("• Une belle journée"):
        w.session.fail = lambda method: refuse("SendMessage", "not enough rights")(method) if "résumé du jour" in (getattr(method, "text", "") or "") else None
        await w.say(BOSS, "/resume")
        w.session.fail = None
    assert w.whispers(BOSS)[0].startswith("❌") and await w.db.get_setting("resume_last_id") == 0


# --- Droits perdus, refus de Telegram ---


async def test_droits_perdus(w):
    """Le bot dit ce qu'il ne peut plus faire, en route comme au démarrage."""
    full = w.session.member((await w.person("Chef", status="administrator"))["id"]).model_dump()

    async def becomes(status):
        await w.feed(my_chat_member={
            "chat": {"id": CHAT, "type": "supergroup", "title": "feurchat"}, "from": BOSS, "date": int(time.time()),
            "old_chat_member": {"status": "member", "user": BOT}, "new_chat_member": {**status, "user": BOT},
        })
        return w.whispers(BOSS)[-1]

    lame = await becomes({**full, "can_restrict_members": False, "can_delete_messages": False})
    assert "Bannir des utilisateurs" in lame and "Supprimer des messages" in lame
    assert "ne suis plus admin" in await becomes({"status": "member"})
    assert "retiré du groupe" in await becomes({"status": "left"})

    async def starts(**answer):
        w.session.calls.clear()
        w.session.member = lambda user_id: ChatMemberAdministrator.model_validate({**full, "user": BOT, **answer})
        try:
            await events.check_bot_rights(w.bot, w.cfg)
        finally:
            del w.session.member
        return w.whispers(BOSS)

    assert not await starts(), "tous les droits : rien à dire"
    assert "Supprimer des messages" in (await starts(can_delete_messages=False))[0]
    assert "Bannir" in (await starts(can_restrict_members=False))[0]
    w.may_break = True
    w.session.fail = refuse("GetChatMember", "chat not found")
    assert "Groupe introuvable" in (await starts())[0]


async def test_telegram_refuse_une_sanction(w):
    """Un refus de Telegram se dit en français, et rien n'est noté comme fait."""
    w.may_break = True
    target, rights = await w.person("Coriace"), "not enough rights to restrict/unrestrict chat member"
    w.session.fail = refuse(("BanChatMember", "RestrictChatMember", "UnbanChatMember"), rights)
    for command in ("/ban", "/mute", "/kick"):
        await w.say(BOSS, f"{command} {target['id']}")
        assert w.whispers(BOSS)[0].startswith("❌") and not w.public(), command
    assert not await w.db.last_action(target["id"], "ban") and not await w.db.last_action(target["id"], "mute")

    flooder = await w.person("Mitraillette", messages=0)
    for _ in range(12):
        await w.say(flooder, "spam")
    assert not await w.db.last_action(flooder["id"], "mute"), "mute refusé : pas noté"

    w.session.fail = None
    await w.say(BOSS, f"/mute {target['id']} 1h")
    mute = (await w.db.last_action(target["id"], "mute"))["id"]
    w.session.status[target["id"]] = "restricted"
    w.session.fail = refuse("RestrictChatMember", rights)
    await w.click(BOSS, f"dur:{mute}:86400")
    assert w.alerts()[0].startswith("❌") and (await w.db.get_action(mute))["duration"] == 3600, "la durée n'a pas changé"
    await w.click(BOSS, f"undo:{mute}")
    assert w.alerts()[0].startswith("❌")
    w.session.fail = None
    await w.click(BOSS, f"undo:{mute}")
    assert "Annulé" in bubbles(w)[0], "un essai raté ne bloque pas le suivant"


async def test_raid_et_refus(w):
    """Un compte que Telegram refuse de retenir n'empêche pas de retenir les autres."""
    w.may_break = True
    await w.db.set_setting("raid_en_cours", None)
    raiders = [await w.person(f"Assaut {number}", messages=None) for number in range(raid.CROWD)]
    stubborn, no = raiders[2]["id"], refuse(("RestrictChatMember", "BanChatMember"), "user is an administrator of the chat")
    w.session.fail = lambda method: no(method) if getattr(method, "user_id", 0) == stubborn else None
    for person in raiders:
        await w.join(person)
    assert {call.user_id for call in w.of("RestrictChatMember")} == {person["id"] for person in raiders} and "Raid ?" in w.whispers(BOSS)[-1]
    await w.press(BOSS, "Les bannir")
    await w.press(BOSS, "Oui, tous")
    await asyncio.sleep(0.05 * len(raiders) + 0.3)
    banned = [person["id"] for person in raiders if await w.db.last_action(person["id"], "ban")]
    assert len(banned) == len(raiders) - 1 and stubborn not in banned, "seuls les bannis sont notés bannis"


# --- Les petites phrases que l'équipe verra un jour ---


async def test_sans_cible(w):
    """Une commande d'équipe mal posée explique comment faire, et ne fait rien."""
    member, modo = await w.person("Membre"), await w.person("Déjà modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    for command, expected in (
        ("/mod", "Réponds à un message"), (f"/mod {BOT_ID}", "déjà un travail"), (f"/mod {BOSS['id']}", "déjà admin"), (f"/mod {modo['id']}", "déjà modo"),
        ("/unmod", "Réponds à un message"), (f"/unmod {member['id']}", "n'est pas modo"), ("/warn", "Réponds à un message"), ("/purge", "Réponds au premier"),
        ("/ban", "Réponds"), ("/mute", "Réponds"), (f"/unmute {member['id']}", "Pas mute"), (f"/unban {member['id']}", "Pas banni"),
        (f"/ban {BOSS['id']}", "toi-même"), ("/report", "Réponds au message"),
    ):
        utils._cooldowns.clear()
        await w.say(BOSS, command)
        assert w.whispers(BOSS) and expected in w.whispers(BOSS)[0] and not w.public(), (command, w.whispers(BOSS), w.public())
    await w.say(modo, f"/ban {BOSS['id']}")
    assert "admin du bot" in w.whispers(modo)[0]
    await w.db.remove_mod(modo["id"])


async def test_statuts(w):
    """/info dit où en est la personne, quel que soit son statut."""
    user, soon = {"id": 5, "is_bot": False, "first_name": "X"}, int(time.time()) + 3600
    closed = {name: False for name in ChatMemberRestricted.model_fields if name.startswith("can_")}
    for member, expected in (
        (ChatMemberOwner(user=user, is_anonymous=False), "Créateur"), (ChatMemberLeft(user=user), "Parti"),
        (ChatMemberBanned(user=user, until_date=0), "Banni"), (ChatMemberBanned(user=user, until_date=soon), "Banni jusqu'au"),
        (ChatMemberRestricted(user=user, is_member=True, until_date=soon, **closed), "Mute jusqu'au"),
        (ChatMemberRestricted(user=user, is_member=False, until_date=0, **{**closed, "can_send_messages": True}), "Restreint, parti"),
    ):
        assert expected in info.describe_status(member, w.cfg), (expected, info.describe_status(member, w.cfg))


async def test_changement_de_pseudo(w):
    someone = await w.person("Ancien Nom", username="avant")
    await w.db.set_setting("sangmata", True)
    renamed = {**someone, "username": "apres", "first_name": "Nouveau <b>"}
    await w.say(renamed, "salut")
    assert "@avant → @apres" in w.public()[0] and "Ancien Nom → Nouveau &lt;b&gt;" in w.public()[0], w.public()
    await w.say({key: value for key, value in renamed.items() if key != "username"}, "resalut")
    assert "@apres → sans pseudo" in w.public()[0]
    await w.db.set_setting("sangmata", None)


async def test_gestes_perimes(w):
    """Une vieille carte touchée trop tard : l'équipe sait pourquoi rien ne se passe."""
    w.may_break = True
    someone = await w.person("Concerné")
    w.session.fail = refuse("DeleteMessage", "message can't be deleted")
    await w.click(BOSS, f"act:del:{someone['id']}:4242")
    assert "Déjà effacé" in w.alerts()[0]
    w.session.fail = None
    w.session.status[someone["id"]] = "kicked"
    await w.click(BOSS, f"act:free:{someone['id']}:0")
    assert w.of("UnbanChatMember") and not w.alerts(), "« Libérer » sait aussi débannir"
    w.session.status[someone["id"]] = "left"
    await w.say(BOSS, f"/kick {someone['id']}")
    assert "Pas dans le groupe" in w.whispers(BOSS)[0] and not w.of("BanChatMember")
    w.session.status[someone["id"]] = "member"
    warn = await w.db.add_warn(someone["id"], BOSS["id"], "test")
    await together(w, *(w.click(BOSS, f"unwarn:{warn}") for _ in range(3)))
    assert len([text for text in w.alerts() if "Déjà retiré" in text]) == 2 and not await w.db.user_warns(someone["id"]), "trois appuis, un seul retrait"


# --- Images, médias, réseau ---


async def test_accueil_du_site(w):
    """Ce que le site renvoie n'est jamais pris tel quel : un champ absent ou abîmé ne casse pas l'accueil."""
    real, answer = site.get_json, None

    async def fake(path):
        return answer

    site.get_json = fake
    try:
        for answer, expected in (
            (None, None), ({"texts": []}, None), ({"enabled": True}, None),
            ({"enabled": 1, "texts": ["Salut", "", None, 3], "keyboard": "abîmé"}, {"enabled": True, "texts": ["Salut", "3"], "keyboard": []}),
        ):
            assert await welcome._fetch_site() == expected, answer
        # Les textes d'origine du site partent en version courte, avec leur emoji ; ceux que l'admin a réécrits partent tels quels
        face, old = '<tg-emoji emoji-id="1">👋</tg-emoji>', "Toc toc ? C'est {mention} ! Entre, essuie tes pieds, et surtout ne dis jamais « quoi »."
        answer = {"texts": [f"{face} {old}", f"👋 {old} Bisous."]}
        assert (await welcome._fetch_site())["texts"] == [f"{face} Toc toc ? C'est {{mention}}.", f"👋 {old} Bisous."]
    finally:
        site.get_json = real


async def test_photo_de_profil(w):
    """La plus petite photo qui reste nette, téléchargée une seule fois ; une photo illisible n'empêche pas la carte."""
    fan = await w.person("Photogénique")

    async def card():
        utils._cooldowns.clear()
        profil._sent.clear()
        await w.say(fan, "/profil")
        return Image.open(BytesIO(w.of("SendPhoto")[0].photo.data)).convert("RGB")

    green = BytesIO()
    Image.new("RGB", (320, 320), (0, 200, 0)).save(green, "JPEG")
    w.session.photo = green.getvalue()
    try:
        colours = (await card()).getcolors(10_000_000)
        assert [call.file_id for call in w.of("GetFile")] == ["P320"]
        assert sum(count for count, (red, lime, blue) in colours if lime > 150 and red < 60 and blue < 60) > 5000, "sa photo est sur la carte"
        await card()
        assert not w.of("GetFile"), "gardée en mémoire"
        profil._avatars.clear()
        w.session.photo = b"pas une image"
        await card()
    finally:
        w.session.photo = None


async def test_accueil_avec_media(w):
    try:
        await w.say(BOSS, "/welcome reset")
        await w.say(BOSS, "/welcome Bienvenue {name}", reply_to=w.message(BOSS, photo=[{"file_id": "PHOTO", "file_unique_id": "p", "width": 9, "height": 9}]))
        assert w.of("SendPhoto")[0].photo == "PHOTO" and "Bienvenue" in w.of("SendPhoto")[0].caption
        await w.join(await w.person("Petit nouveau", messages=None))
        assert w.of("SendPhoto")[0].caption == "Bienvenue Petit nouveau"
        await w.say(BOSS, "/welcome")
        assert "activée" in w.public()[0] and "Média" in w.public()[0]
        await w.say(BOSS, "/welcome list")
        assert "Variantes" in w.public()[0] and "Bienvenue" in w.public()[0]
        for command, expected in (("del", "Usage"), ("del 9", "Usage"), ("del 1", "Dernière variante"), ("add", "Usage")):
            await w.say(BOSS, f"/welcome {command}")
            assert expected in w.public()[0], command
        await w.say(BOSS, "/welcome nomedia")
        assert (await w.db.get_setting("welcome"))["media_id"] is None
    finally:
        await w.say(BOSS, "/welcome reset")
    w.may_break = True
    w.session.fail = lambda method: refuse("SendPhoto", "message caption is too long")(method) if len(getattr(method, "caption", "") or "") > 1024 else None
    assert len(await send_content(w.bot, CHAT, "a" * 1500, "photo", "PHOTO")) == 2, "trop long pour une légende : la photo, puis le texte"
    assert len(await send_content(w.bot, CHAT, "un mot", "sticker", "STICKER")) == 2, "un sticker n'a pas de légende : le texte suit"


async def test_ia_injoignable(w):
    """Sans clé ou sans réseau : chaque modèle est essayé, puis une erreur propre."""
    tried = []

    class Broken:
        closed = False

        def post(self, url, headers, json):
            tried.append(json["model"])
            raise aiohttp.ClientConnectionError("réseau coupé")

        async def close(self):
            self.closed = True

    with raises(ai.AIError):
        await ai.complete([], 10)
    os.environ["GROQ_API_KEY"] = "test"
    real, ai._session = ai._session, Broken()
    try:
        with raises(ai.AIError):
            await ai.complete([{"role": "user", "content": "x"}], 10)
        assert tried == list(ai.WRITE_MODELS)
        await ai.close()
        assert ai._session.closed
    finally:
        ai._session = real
        del os.environ["GROQ_API_KEY"]


async def test_variables_du_serveur(w):
    """Une faute dans les variables se voit au démarrage, pas trois jours après."""
    real = dict(os.environ)
    try:
        os.environ.update(BOT_TOKEN=" 1:x ", CHAT_ID="-1001", ADMIN_IDS="5, 3")
        for value, expected in (("", 3), ("off", None), ("0", None), ("-100777", -100777)):
            os.environ["LOG_CHAT_ID"] = value
            assert load_config().log_chat_id == expected
        assert load_config().token == "1:x" and load_config().admin_ids == {3, 5}
        os.environ["ADMIN_IDS"] = " "
        with raises(RuntimeError):
            load_config()
    finally:
        os.environ.clear()
        os.environ.update(real)
