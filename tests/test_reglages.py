"""/reglages, page par page, et la page Données."""

import asyncio

from outils import BOSS, brain, luck

from feurbot import moteur, utils
from feurbot.handlers import antiflood, controle, erreurs, evenements, recompenses, reglages, repliques


async def test_reglages_acces(w):
    member = await w.person()
    await w.say(member, "/reglages")
    assert not w.of("SendMessage") or not w.buttons()
    for data in ("set:auto:feur", "don:sauvegarde", "don:oublier", "set:silence", "set:persos:rire"):
        await w.click(member, data)
        assert w.alerts() and not w.of("SendDocument"), data
    assert await reglages.is_on(w.db, "feur") and not await w.db.get_setting("persos_caches", []) and not moteur.pulse.hushed()


async def test_reglages_pages(w):
    """Chaque réglage de chaque page se change d'un toucher, et revient à son départ en faisant le tour."""
    await w.say(BOSS, "/reglages")
    assert not w.public(), "les réglages ne regardent que l'admin"
    for page, (title, switches) in reglages.PAGES.items():
        await w.press(BOSS, title)
        for key, switch in switches.items():
            before, seen = await reglages.value(w.db, key), []
            for _ in range(len(switch.choices) or 2):
                await w.press(BOSS, switch.label)
                now = await reglages.value(w.db, key)
                seen.append(now)
                shown = next(style for text, style in w.buttons().items() if text.startswith(switch.label))
                assert shown == ("danger" if now in reglages.OFF else "success"), (key, now, shown)
            assert seen[-1] == before and len(set(seen)) == len(seen), (key, seen)
        await w.press(BOSS, "Retour")
    assert w.of("EditEphemeralMessageText"), "tout se passe dans le même message"
    await w.db.set_setting("videur_niveau", "valeur d'une vieille version")
    assert await reglages.value(w.db, "videur_niveau") == "normale", "une valeur inconnue retombe sur le défaut"


async def test_reglages_effets(w):
    member = await w.person("Membre")
    await w.say(BOSS, "/reglages")
    await w.press(BOSS, "Ce qu'il dit seul")
    await w.press(BOSS, "Quoi → feur")
    await w.say(member, "quoi")
    assert not w.public() and not w.reactions()
    await w.press(BOSS, "Quoi → feur")
    await w.click(BOSS, "set:essai")
    await w.press(BOSS, "Changements de nom")
    await w.say({**member, "first_name": "Autre nom"}, "coucou")
    assert "Membre → Autre nom" in w.public()[0]
    await w.press(BOSS, "Changements de nom")
    for page, switch, command in (("jeux", "Jeux", "/roulette"), ("ia", "Discuter", "/ia salut")):
        utils._cooldowns.clear()
        await w.click(BOSS, f"set:{page}")
        await w.press(BOSS, switch)
        await w.say(member, command)
        assert "coup" in w.whispers(member)[0], (switch, w.whispers(member))
        await w.press(BOSS, switch)
    await w.click(BOSS, "set:modo")
    for mode in ("doux", "normal", "strict", "off"):
        await w.press(BOSS, "Anti-flood")
        assert await antiflood.get_mode(w.db) == mode
    await w.click(BOSS, "set:jeux")
    await w.press(BOSS, "Attente entre commandes")
    assert utils.pace["factor"] == 3.0
    utils.pace["factor"] = 1.0
    await reglages.load(w.db)
    assert utils.pace["factor"] == 3.0, "retrouvé après un redémarrage"
    for _ in range(2):
        await w.press(BOSS, "Attente entre commandes")
    assert utils.pace["factor"] == 1.0


async def test_reglages_silence_et_personnages(w):
    member = await w.person()
    await w.say(BOSS, "/reglages")
    await w.press(BOSS, "Silence")
    assert "🔊 Reprendre la parole" in w.buttons()
    await w.say(member, "quoi")
    assert not w.public() and not w.reactions()
    await w.press(BOSS, "Reprendre")
    with luck(0.9):
        await w.say(member, "quoi")
    assert w.public()
    await w.press(BOSS, "Personnages")
    assert sum(text in ("ok", "off") for text in [b.text for row in list(w.session.shown.values())[-1][2].inline_keyboard for b in row]) == 40
    await w.click(BOSS, "set:persos:rire")
    assert "rire" not in await recompenses.allowed(w.db)
    await w.click(BOSS, "set:persos:rire")
    assert "rire" in await recompenses.allowed(w.db)


async def test_donnees(w):
    """Ce qui sert, ce qui casse, et les gestes de l'admin."""
    member = await w.person("Client")
    await w.db.conn.execute("DELETE FROM usage")
    for command in ("/topflocko", "/classement", "/ban", "/boutique"):
        utils._cooldowns.clear()
        await w.say(member, command)
    uses = await w.db.uses(30)
    assert uses["/top"] == 2 and uses["/emojis"] == 1 and "/ban" not in uses, uses
    await w.press(member, "Menu")
    assert (await w.db.uses(30))["bouton:menu"] == 1

    await w.say(BOSS, "/reglages")
    await w.press(BOSS, "Données")
    text = w.of("EditEphemeralMessageText")[0].text
    assert "/top 2" in text and "⚠️" not in text and text.count("\n") <= 5, text
    await w.press(BOSS, "Sauvegarde")
    assert w.of("SendDocument")[0].chat_id == BOSS["id"]
    with brain("Un frigo vide, tu fais quoi ?\nRien\nTout"):
        await w.press(BOSS, "Sondage")
        assert w.of("SendPoll")
    await w.press(BOSS, "Résumé")
    assert "Pas " in w.of("AnswerCallbackQuery")[0].text, "sans clé, ou sans rien à résumer : il le dit"
    called = []

    async def fake(*_):
        called.append(1)

    real, evenements.wild = evenements.wild, fake
    try:
        await w.press(BOSS, "Un personnage")
        await asyncio.sleep(0)
        assert called and "parti" in w.of("AnswerCallbackQuery")[0].text
    finally:
        evenements.wild = real

    await w.db.remember("moment", "une phrase culte", 5, member["id"], "Client", 4242)
    await w.press(BOSS, "Effacer la mémoire")
    assert await w.db.souvenirs() and "définitif" in w.of("EditEphemeralMessageText")[0].text, "on demande avant d'effacer"
    await w.press(BOSS, "Oui, tout oublier")
    assert not await w.db.souvenirs() and not await w.db.chat_lines() and await w.db.get_user(member["id"])


async def test_membres(w):
    """La page Membres : l'équipe, la semaine, et la parole rendue d'un toucher."""
    member, loud = await w.person("Curieux"), await w.person("Bruyant")
    await w.db.conn.execute("UPDATE actions SET until = 1 WHERE action = 'mute'")
    await w.say(BOSS, "/mute 1h", reply_to=await w.say(loud, "blabla"))
    w.session.status[loud["id"]] = "restricted"
    await w.click(member, f"don:libre:{loud['id']}")
    assert w.alerts() and not w.of("RestrictChatMember"), "réservé aux admins"
    await w.click(BOSS, "don:gens")
    assert "mutes" in w.of("EditMessageText")[0].text
    await w.press(BOSS, "🆓 Bruyant")
    assert w.of("RestrictChatMember")[0].permissions.can_send_messages
    w.session.status[loud["id"]] = "member"
    await w.click(BOSS, "don:gens")
    assert not any(text.startswith("🆓") for text in w.buttons())


async def test_repliques(w):
    """Une phrase du groupe devient une réponse à « quoi », et s'en va d'un toucher."""
    modo, member = await w.person("Modo"), await w.person("Drôle")
    await w.db.add_mod(modo["id"], BOSS["id"])
    await w.say(member, "/replique coucou")
    assert not await w.db.list_snippets("replique"), "réservé à l'équipe"
    await w.say(modo, "/replique")
    assert "Réponds /replique" in w.whispers(modo)[0]
    for line, answer in (
        ("Feur, <b>évidemment</b>", "Retenue"), ("feur, <b>evi\u202edemment</b>", "Déjà"), ("a" * (repliques.LONGEST + 1), "Trop long"),
        ("va sur exemple.fr", "Ni lien"), ("salut @quelqu", "Ni lien"), ("9-9 😂", "un mot"),
    ):
        await w.say(modo, f"/replique {line}")
        assert answer in w.whispers(modo)[0], line
    assert [row["text"] for row in await w.db.list_snippets("replique")] == ["Feur, &lt;b&gt;évidemment&lt;/b&gt;"]
    with luck(0.3):
        assert moteur.answer(moteur.read("quoi"), 12) == "Feur, &lt;b&gt;évidemment&lt;/b&gt;"
    with luck(0.9):
        assert moteur.answer(moteur.read("quoi"), 12) != "Feur, &lt;b&gt;évidemment&lt;/b&gt;"
    moteur.set_house([])
    await repliques.load(w.db)
    assert moteur._house, "retrouvée après un redémarrage"
    await w.say(modo, "/repliques")
    await w.click(member, "rep:liste")
    assert w.alerts() and moteur._house
    await w.say(modo, "/repliques")
    await w.press(modo, "🗑 1")
    assert not moteur._house and not await w.db.list_snippets("replique")


async def test_pannes(w):
    """Un bouton ou une commande qui casse : la personne le sait, l'admin aussi (une fois par heure), et le bot continue."""
    w.may_break = True
    member = await w.person("Malchanceux")

    async def broken(*_, **__):
        raise RuntimeError("panne <volontaire> du test")

    w.db.save_flocko = broken
    try:
        await w.say(member, "/flocko")
        assert "Raté" in w.whispers(member)[0]
        assert any("Panne" in text and "/flocko" in text for text in w.whispers(BOSS))
        await w.say(member, "/flocko")
        assert "Raté" in w.whispers(member)[0] and not w.whispers(BOSS), "une alerte par heure et par panne"
    finally:
        del w.db.save_flocko  # la vraie méthode, celle de la classe, reprend sa place
    assert len(erreurs.recent) == 2
    await w.click(BOSS, "don:voir")
    assert "/flocko · RuntimeError" in w.of("EditMessageText")[0].text and "&lt;volontaire&gt;" in w.of("EditMessageText")[0].text
    assert controle.DAYS == 30
