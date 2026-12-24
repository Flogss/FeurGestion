"""Tests de bout en bout, sans réseau : de faux membres parlent au vrai bot, face à un faux Telegram.

Lancer : python tests/smoke.py            (tout)
         python tests/smoke.py --vite     (tout, réparti sur le processeur)
         python tests/smoke.py duel top   (seulement les tests dont le nom contient un de ces mots)
"""

import ast
import asyncio
import importlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import datetime
from pathlib import Path

from outils import BOSS, DAY, HOUR, ROOT, brain, complaints, near, reset, verdict  # le premier : il prépare l'environnement

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter, TelegramServerError
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, InputPollOption, User
from faux_telegram import BOT_ID, CHAT, FakeSession, World, check_html
from PIL import Image

from feurbot import ai, commands, deezer, images, jokes, middlewares, premium, site, univers, utils
from feurbot.app import build_dispatcher
from feurbot.config import load_config
from feurbot.db import Database
from feurbot.handlers import emojis, events, games, help as help_module, profil, reglages, rendezvous, videur, welcome


# ---------------------------------------------------------------- Socle


async def test_durees(w):
    assert utils.parse_duration("1h30m") == 5400 and utils.parse_duration("1d") == utils.parse_duration("1j") == DAY
    assert utils.parse_duration("2W") == 14 * DAY and utils.parse_duration("spam") is None and utils.parse_duration("10") is None
    assert utils.format_duration(5400) == "1h 30min" and utils.format_duration(None) == "définitif"


async def test_panne_au_demarrage(w):
    """Jeton ou base illisible : le programme doit s'arrêter pour être relancé, pas rester ouvert sans rien faire."""
    broken = Path(tempfile.mkdtemp()) / "cassee.db"
    broken.write_text("pas une base " * 20)

    async def launch(**env):
        process = await asyncio.create_subprocess_exec(sys.executable, "-m", "feurbot", cwd=ROOT.parent, env={**os.environ, **env},
                                                       stderr=asyncio.subprocess.DEVNULL)
        try:
            return await asyncio.wait_for(process.wait(), 20)
        finally:
            if process.returncode is None:
                process.kill()

    assert await asyncio.gather(launch(BOT_TOKEN="nimportequoi"), launch(DB_PATH=str(broken))) == [1, 1]


async def test_boutons_inventes(w):
    """Un Telegram bricolé envoie le bouton qu'il veut : seuls ceux affichés sous le message comptent."""
    cheater, victim = await w.person("Tricheur"), await w.person("Victime")
    for data in (f"duel:ok:{victim['id']}:{cheater['id']}:{int(time.time())}", "top:flocko:1", "emo:anime", "duel:n'importe quoi"):
        await w.click(cheater, data, forged=True)
        assert [type(call).__name__ for call in w.session.calls] == ["AnswerCallbackQuery"], (data, w.session.calls)
    assert not games._duels


async def test_menu_et_commandes(w):
    """Chaque commande du menu a bien un code derrière, et celles de l'équipe sont toutes protégées."""
    handled = {
        name for router in w.dp.sub_routers for handler in router.message.handlers
        for flt in handler.filters for name in (flt.callback.commands if isinstance(flt.callback, Command) else ())
        if router.name != "help" or handler.callback.__name__ in ("cmd_help", "cmd_start")
    }
    menu = {name for group in (commands.PUBLIC, commands.STAFF, commands.ADMIN) for name, _ in group}
    assert menu <= handled, f"au menu mais sans code : {menu - handled}"
    reserved = {name for group in (commands.STAFF, commands.ADMIN) for name, _ in group}
    assert reserved <= set(help_module.STAFF_ONLY), reserved - set(help_module.STAFF_ONLY)
    assert not {name for name, _ in commands.PUBLIC} & set(help_module.STAFF_ONLY)

    modo = await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    w.session.calls.clear()
    await commands.sync_commands(w.bot, w.cfg, w.db)
    menus = {type(c.scope).__name__ + str(getattr(c.scope, "user_id", "")): {b.command: b.is_ephemeral for b in c.commands} for c in w.of("SetMyCommands")}
    public, team = menus["BotCommandScopeDefault"], menus[f"BotCommandScopeChatMember{modo['id']}"]
    everything = menus[f"BotCommandScopeChatMember{BOSS['id']}"]
    assert "ban" not in public and "ban" in team and "reglages" not in team and "reglages" in everything
    assert public["menu"] is True and public["flocko"] is None, "seules les réponses privées ont une commande invisible"


async def test_aide(w):
    member, modo = await w.person("Membre"), await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    asked = await w.say(member, "/help")
    assert not w.public() and asked["message_id"] in w.deleted(), "l'aide ne regarde que celui qui la demande"
    assert w.whispers(member) == [univers.FEUR] and not {"🛡 Équipe", "⚙️ Réglages"} & set(w.buttons())
    seen = ""
    for page, (title, *_) in help_module.PAGES.items():
        await w.press(member, title)
        text = w.of("EditEphemeralMessageText")[0].text
        assert "{" not in text and "/ban" not in text, page
        seen += text
        await w.press(member, "Retour")
    written = set(re.findall(r"(?<!<)/([a-z]+)", seen)) - {"b", "i"}
    menu = {name for name, _ in commands.PUBLIC}
    assert written <= menu, f"dans l'aide mais pas au menu : {written - menu}"
    assert menu - written <= {"menu", "ia"}, f"au menu mais pas dans l'aide : {menu - written}"
    assert "@feurzizibot" in seen
    await w.click(member, "menu:equipe")
    assert "/ban" not in w.of("EditMessageText")[0].text, "la page de l'équipe est pour l'équipe"

    await w.say(member, "/help duel")
    assert w.whispers(member) == [univers.FEUR]
    await w.say(modo, "/help")
    assert "🛡 Équipe" in w.buttons() and "⚙️ Réglages" not in w.buttons()
    await w.press(modo, "Équipe")
    assert "/ban" in w.of("EditEphemeralMessageText")[0].text and "/reglages" not in w.of("EditEphemeralMessageText")[0].text
    await w.dm(BOSS, "/start")
    assert "alertes" in w.whispers(BOSS)[0] and "⚙️ Réglages" in w.buttons()
    await w.press(BOSS, "Équipe")
    assert "/reglages" in w.of("EditMessageText")[0].text
    await w.dm(member, "/start musique")
    assert "puis touche une musique" in w.whispers(member)[0]


async def test_prive_reserve_aux_membres(w):
    stranger = await w.person("Inconnu", messages=None, status="left")
    with brain("salut") as asked:
        for command in ("/quoi", "/notes", "/ia raconte", "/top", "/profil", "/help"):
            await w.dm(stranger, command)
            assert not w.whispers(stranger) and not w.of("SendPhoto"), f"{command} marche pour un inconnu"
    assert not asked.asked, "un inconnu a consommé l'IA"


async def test_reponse_privee_de_secours(w):
    """Si Telegram refuse le message éphémère, la réponse passe en public puis s'efface."""
    member = await w.person()
    w.session.fail = lambda m: TelegramBadRequest(method=m, message="refusé") if getattr(m, "ephemeral_message_parameters", None) else None
    await w.say(member, "/help")
    assert w.public()


async def test_deuxieme_essai(w):
    """Telegram demande d'attendre, ou tousse : on réessaie une fois, mais jamais un envoi de message après une panne."""
    failures = []

    async def attempt(method_name, error):
        failures.append(0)

        async def request(bot, method):
            failures[-1] += 1
            if failures[-1] == 1:
                raise error(method)
            return "ok"

        method = type(method_name, (), {})()
        return await middlewares.RetryMiddleware()(request, w.bot, method)

    def wait(method):
        return TelegramRetryAfter(method=method, message="wait", retry_after=0)

    def down(method):
        return TelegramServerError(method=method, message="Bad Gateway")

    real, middlewares.asyncio.sleep = asyncio.sleep, lambda _: real(0)
    try:
        assert await attempt("BanChatMember", wait) == "ok" and await attempt("BanChatMember", down) == "ok"
        assert await attempt("SendMessage", wait) == "ok"
        try:
            await attempt("SendMessage", down)
        except TelegramServerError:
            pass
        else:
            raise AssertionError("un message pourrait partir en double")
    finally:
        middlewares.asyncio.sleep = real


# ---------------------------------------------------------------- Modération


async def test_ban_par_pseudo(w):
    victim, member = await w.person("Victime", username="victim"), await w.person("Membre")
    await w.say(member, ".ban @victim")
    assert not w.of("BanChatMember") and w.public()[0] in jokes.QUIPS["not_admin"], "un membre a pu bannir"

    command = await w.say(BOSS, ".ban @VICTIM 1h pub en masse")
    ban = w.of("BanChatMember")[0]
    assert ban.user_id == victim["id"] and near(ban.until_date, HOUR)
    assert "Ban" in w.public()[0] and "pub en masse" in w.public()[0] and "1h" in w.public()[0]
    assert w.whispers(BOSS)[0].startswith("#BAN") and f"#id{victim['id']} · 1h · pub en masse" in w.whispers(BOSS)[0], "pas de log"
    assert w.deleted() == {command["message_id"]} and list(w.buttons()) == ["🆓 Annuler"]

    await w.press(member, "Annuler")
    assert w.alerts() and not w.of("UnbanChatMember"), "un membre a annulé"
    await w.press(BOSS, "Annuler")
    assert w.of("UnbanChatMember") and "Déban" in w.of("EditMessageText")[0].text and not w.buttons()
    assert "annulation" in (await w.db.last_action(victim["id"], "unban"))["reason"]


async def test_mute_en_reponse(w):
    victim, other = await w.person("Victime", username="mutee"), await w.person("Autre")
    message = await w.say(victim, "du spam")
    command = await w.say(BOSS, "/mute 30m flood", reply_to=message)
    mute = w.of("RestrictChatMember")[0]
    assert mute.user_id == victim["id"] and near(mute.until_date, 1800) and not mute.permissions.can_send_messages
    names = [type(c).__name__ for c in w.session.calls]
    assert names.index("ForwardMessage") < names.index("DeleteMessages"), "la preuve doit partir avant la suppression"
    assert w.deleted() == {command["message_id"], message["message_id"]}

    late = await w.say(victim, "déjà en route")
    assert w.deleted() == {late["message_id"]}, "ce qui arrive juste après un mute s'efface aussi"

    innocent = await w.say(other, "message innocent")
    await w.say(BOSS, ".demute @mutee")
    assert w.of("RestrictChatMember")[0].permissions.can_send_messages
    command = await w.say(BOSS, ".mute @mutee 1h", reply_to=innocent)
    assert w.deleted() == {command["message_id"]}, "le message de quelqu'un d'autre a été effacé"
    await w.say(BOSS, ".MUTE Sans Pseudo 1h", entities=[{"type": "text_mention", "offset": 6, "length": 11, "user": other}])
    assert w.of("RestrictChatMember")[0].user_id == other["id"]


async def test_mute_boutons_de_duree(w):
    victim, member = await w.person("Victime"), await w.person("Membre")
    await w.say(BOSS, f".mute {victim['id']}")
    assert w.of("RestrictChatMember")[0].until_date is None and "définitif" in w.public()[0]
    notice = next(call for call in w.of("SendMessage") if call.chat_id == CHAT)
    assert [b.text for b in sum(notice.reply_markup.inline_keyboard, [])] == ["1 h", "24 h", "7 j", "🆓 Annuler"]
    await w.press(member, "24 h")
    assert w.alerts() and not w.of("RestrictChatMember"), "un membre a changé la durée"
    await w.press(BOSS, "24 h")
    assert near(w.of("RestrictChatMember")[0].until_date, DAY) and "1j" in w.of("EditMessageText")[0].text
    assert (await w.db.last_action(victim["id"], "mute"))["duration"] == DAY
    undo = next(b.callback_data for b in sum(list(w.session.shown.values())[-1][2].inline_keyboard, []) if "Annuler" in b.text)
    await asyncio.gather(w.click(BOSS, undo), w.click(BOSS, undo))
    assert len([a for a in await w.db.user_actions(victim["id"]) if a["action"] == "unmute"]) == 1, "double clic compté deux fois"
    await w.click(BOSS, undo.replace("undo", "dur") + ":3600")
    assert w.alerts() and not w.of("RestrictChatMember"), "un mute annulé ne doit pas revenir"


async def test_erreurs_de_sanction(w):
    group_admin = await w.person("Chef", status="administrator")
    await w.person("Victime", username="cible")
    for text, expected in ((f".ban {group_admin['id']}", "admin du groupe"), (".mute @cible 10s", "30s et 366j"),
                           (".demute @cible", "Pas mute"), (".deban @cible", "Pas banni"), (".ban", "Réponds à un message"),
                           (".mute @flo", "toi-même"), (f".kick {BOT_ID}", "Me sanctionner"),
                           (".ban ⁵⁵⁵⁵⁵⁵", "Réponds à un message"), (".ban 99999999999999999999", "Réponds à un message")):
        command = await w.say(BOSS, text)
        assert expected in w.whispers(BOSS)[0] and not w.public(), (text, w.whispers(BOSS), w.public())
        assert command["message_id"] in w.deleted() and not w.of("BanChatMember") and not w.of("RestrictChatMember")
    await w.say(BOSS, ".ban @inconnu")
    assert w.reactions() == ["🤷"] and not w.public() and not w.whispers(BOSS)


async def test_modos(w):
    modo, other, victim = await w.person("Modo"), await w.person("Autre modo"), await w.person("Victime")
    await w.say(victim, f"/mod {victim['id']}")
    assert not await w.db.is_mod(victim["id"]), "un membre s'est nommé modo"
    for someone in (modo, other):
        await w.say(BOSS, f"/mod {someone['id']}")
        assert await w.db.is_mod(someone["id"]) and w.of("SetMyCommands") and "/start" in w.public()[0]
    await w.say(modo, f"/kick {victim['id']} dehors")
    assert w.of("BanChatMember") and w.of("UnbanChatMember") and not w.buttons()
    for text in (f"/ban {other['id']}", f"/ban {BOSS['id']}", f"/mod {victim['id']}", "/reglages", "/backup"):
        await w.say(modo, text)
        assert not w.of("BanChatMember") and not w.of("SendDocument") and not w.public(), text
        utils._cooldowns.clear()
    await w.say(BOSS, f"/unmod {modo['id']}")
    assert not await w.db.is_mod(modo["id"]) and w.of("DeleteMyCommands")
    await w.say(modo, f"/ban {victim['id']}")
    assert not w.of("BanChatMember"), "un ancien modo peut encore bannir"
    await w.change(other, "member", "left")
    assert not await w.db.is_mod(other["id"]) and w.of("DeleteMyCommands"), "parti du groupe, il sanctionnerait encore en privé"
    assert "n'est plus modo" in w.whispers(BOSS)[0]


async def test_modos_au_demarrage(w):
    """Un modo parti pendant que le bot était éteint perd ses droits au démarrage ; une panne n'en retire à personne."""
    here, gone, unknown = await w.person("Présent"), await w.person("Parti", status="left"), await w.person("Inconnu")
    for someone in (here, gone, unknown):
        await w.db.add_mod(someone["id"], BOSS["id"])

    def refuse(message):
        return lambda m: TelegramBadRequest(method=m, message=message) if getattr(m, "user_id", 0) == unknown["id"] else None

    w.session.fail = refuse("Bad Request: chat not found")
    await events.check_mods(w.bot, w.db, w.cfg)
    assert await w.db.is_mod(here["id"]) and await w.db.is_mod(unknown["id"]) and not await w.db.is_mod(gone["id"])
    w.session.fail = refuse("Bad Request: USER_ID_INVALID")
    await events.check_mods(w.bot, w.db, w.cfg)
    assert await w.db.is_mod(here["id"]) and not await w.db.is_mod(unknown["id"])
    assert [text for text in w.whispers(BOSS) if "Parti" in text] and [text for text in w.whispers(BOSS) if "Inconnu" in text]


async def test_modo_puni(w):
    """Un modo ne touche pas à sa propre sanction : ni bouton, ni commande."""
    modo = await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    await w.say(BOSS, f"/warn {modo['id']}")
    await w.press(modo, "Retirer")
    assert w.alerts() and len(await w.db.user_warns(modo["id"])) == 1
    await w.say(BOSS, f"/mute {modo['id']}")
    for label in ("1 h", "Annuler"):
        await w.press(modo, label)
        assert w.alerts() and not w.of("RestrictChatMember"), label
    await w.dm(modo, f"/demute {modo['id']}")
    assert "Demande à un admin" in w.whispers(modo)[0] and not w.of("RestrictChatMember")
    await w.press(BOSS, "Annuler")
    assert w.of("RestrictChatMember")[0].permissions.can_send_messages


async def test_warns(w):
    victim, member = await w.person("Victime"), await w.person("Membre")
    message = await w.say(victim, "une bêtise")
    command = await w.say(BOSS, "/warn insultes", reply_to=message)
    sent = [c for c in w.of("SendMessage") if c.chat_id == CHAT][0]
    assert "Warn 1/3" in sent.text and "insultes" in sent.text and sent.reply_parameters.message_id == message["message_id"]
    assert w.deleted() == {command["message_id"]}
    await w.press(member, "Retirer")
    assert w.alerts() and len(await w.db.user_warns(victim["id"])) == 1
    await w.press(BOSS, "Retirer")
    assert not await w.db.user_warns(victim["id"])
    for count in (1, 2):
        await w.say(BOSS, f"/warn {victim['id']}")
        assert f"Warn {count}/3" in w.public()[0] and not w.of("RestrictChatMember")
    await w.say(BOSS, f"/warn {victim['id']}")
    assert near(w.of("RestrictChatMember")[0].until_date, DAY) and "1j" in w.public()[0]
    assert not await w.db.user_warns(victim["id"]), "le compteur doit repartir à zéro"


async def test_fiche_et_gestes(w):
    victim, member = await w.person("Victime", username="fichee"), await w.person("Membre")
    await w.say(victim, "bonjour")
    renamed = {**victim, "username": "fichee2", "first_name": "Nouveau nom"}
    w.session.users[victim["id"]] = renamed
    await w.say(renamed, "j'ai changé")
    assert not w.public(), "les changements de nom ne s'annoncent que si on l'active"
    await w.say(member, "/info @fichee2")
    assert not w.whispers(member), "un membre a lu une fiche"
    await w.say(BOSS, "/info @fichee")
    card = w.whispers(BOSS)[0]
    assert not w.public() and "@fichee2 · " in card and "@fichee (" in card and "Victime (" in card, card
    assert card.count("\n", 0, card.index("<blockquote")) <= 3 and "💬 52" in card
    await w.press(member, "Mute 24 h")
    assert w.alerts() and not w.of("RestrictChatMember"), "un membre a utilisé la fiche"
    await w.press(BOSS, "Mute 24 h")
    assert near(w.of("RestrictChatMember")[0].until_date, DAY) and not w.public()
    assert "Mute" in w.of("EditEphemeralMessageText")[0].text and w.whispers(BOSS)[0].startswith("#MUTE")
    await w.say(BOSS, "/info @fichee2")
    await w.press(BOSS, "Libérer")
    assert w.of("RestrictChatMember")[0].permissions.can_send_messages
    await w.say(BOSS, "/info @fichee2")
    await asyncio.gather(w.press(BOSS, "Warn"), w.press(BOSS, "Warn"))
    assert "Warn 1/3" in w.public()[0], "un warn sans prévenir la personne ne sert à rien"
    assert len(await w.db.user_warns(victim["id"])) == 1, "double clic : un seul warn"
    await w.say(BOSS, "/info @flo")
    assert not w.buttons(), "pas de boutons de sanction sur l'équipe"
    await w.say(BOSS, "/logs")
    assert "Sanctions" in w.whispers(BOSS)[0] and not w.public()


async def test_signalement(w):
    troll, member, modo = await w.person("Troll"), await w.person("Témoin"), await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    bad = await w.say(troll, "message horrible")
    await w.say(member, "/report")
    assert "Réponds au message" in w.whispers(member)[0]
    command = await w.say(member, "/report", reply_to=bad)
    assert "Signalé" in w.whispers(BOSS)[0] and "message horrible" in w.whispers(BOSS)[0] and "par <a" in w.whispers(modo)[0] and not w.public()
    assert not w.of("ForwardMessage"), "la carte cite déjà le message"
    assert command["message_id"] in w.deleted() and "prévenue" in w.whispers(member)[0]
    await w.say(member, "/report", reply_to=bad)
    assert not w.whispers(BOSS), "un signalement par minute"
    await w.press(modo, "Supprimer")
    assert w.deleted() == {bad["message_id"]}
    utils._cooldowns.clear()
    await w.say(member, "@admin regardez ça", reply_to=bad)
    assert w.whispers(BOSS) and w.reactions() == ["🫡"] and not w.deleted()
    await w.press(BOSS, "Bannir")
    assert w.of("BanChatMember")[0].user_id == troll["id"] and "Ban" in w.of("EditMessageText")[0].text


async def test_menage(w):
    member = await w.person()
    first = await w.say(member, "un")
    await w.say(member, "deux")
    await w.say(member, "/purge", reply_to=first)
    assert not w.of("DeleteMessages"), "un membre a purgé"
    last = await w.say(BOSS, "/purge", reply_to=first)
    assert w.deleted() == set(range(first["message_id"], last["message_id"] + 1)) and w.whispers(BOSS)[0].startswith("#PURGE")
    message = await w.say(member, "trois")
    command = await w.say(BOSS, "/del", reply_to=message)
    assert w.deleted() == {message["message_id"], command["message_id"]}
    command = await w.say(BOSS, "/pin", reply_to=message)
    assert w.of("PinChatMessage") and w.deleted() == {command["message_id"]} and not w.public()
    await w.say(BOSS, "/unpin")
    assert w.of("UnpinChatMessage") and not w.public()


async def test_sanctions_a_la_main(w):
    victim, chief = await w.person("Victime"), await w.person("Chef", status="administrator")
    await w.change(victim, "member", "kicked", by=chief)
    assert await w.db.last_action(victim["id"], "ban") and "à la main" in w.whispers(BOSS)[0]
    leaver = await w.person("Partant")
    await w.change(leaver, "member", "left")
    assert await w.db.last_action(leaver["id"], "leave") and not w.of("SendMessage")


async def test_admin_anonyme(w):
    await w.say({"id": 1087968824, "is_bot": True, "first_name": "Group", "username": "GroupAnonymousBot"}, ".ban @x",
                sender_chat={"id": CHAT, "type": "supergroup", "title": "feurchat"})
    assert "Rester anonyme" in w.public()[0]


# ---------------------------------------------------------------- Anti-flood et videur


async def _burst(w, user, texts):
    calls = []
    for text in texts:
        await w.say(user, text)
        calls += w.session.calls
    w.session.calls[:] = calls


async def test_antiflood(w):
    await w.db.set_setting("antiflood", "normal")
    try:
        fast, copier, chief = await w.person("Rapide"), await w.person("Copieur"), await w.person("Chef", status="administrator")
        await _burst(w, fast, [f"je parle vite {i}" for i in range(5)])
        assert not w.of("RestrictChatMember"), "5 messages rapides ne sont pas du flood"
        await _burst(w, fast, ["encore", "et encore", "toujours plus"])
        assert len(w.of("RestrictChatMember")) == 1 and near(w.of("RestrictChatMember")[0].until_date, 60)
        assert len(w.deleted()) == 8 and "flood" in w.public()[0]
        await w.say(fast, "je continue")
        assert w.deleted() and not w.of("RestrictChatMember"), "ce qui arrive encore est effacé, sans deuxième sanction"
        await w.press(BOSS, "Annuler")
        await w.say(fast, "merci")
        assert not w.deleted(), "mute annulé : ses messages doivent passer tout de suite"
        await _burst(w, fast, [f"re {i}" for i in range(8)])
        assert near(w.of("RestrictChatMember")[0].until_date, 600), "récidive : 10 min"

        await _burst(w, copier, ["ACHÈTE MES CRYPTOS", "achète  mes cryptos", "salut", "Achète mes cryptos"])
        assert not w.of("RestrictChatMember")
        await _burst(w, copier, ["achète mes cryptos"])
        assert w.of("RestrictChatMember"), "le même message 4 fois"
        await _burst(w, await w.person("Accro"), ["/flocko"] * 5)
        assert not w.of("RestrictChatMember"), "redemander une commande n'est pas un copier-coller"
        await _burst(w, chief, [f"annonce {i}" for i in range(12)])
        assert not w.of("RestrictChatMember"), "l'équipe n'est jamais concernée"

        album, muted = await w.person("Photographe"), []
        for i in range(10):
            await w.say(album, media_group_id="album1", photo=[{"file_id": f"P{i}", "file_unique_id": f"p{i}", "width": 9, "height": 9}])
            muted += w.of("RestrictChatMember")
        assert not muted, "un album n'est pas du flood"
    finally:
        await w.db.set_setting("antiflood", "off")


async def test_videur_regles_simples(w):
    newcomer = await w.person("Nouveau", messages=0)
    chan = {"id": -1001, "type": "channel", "title": "Pub"}
    traps = (
        {"text": "va voir https://pub.example"},
        {"text": "rejoins t.me/superpromo"},
        {"text": "clique ici", "entities": [{"type": "text_link", "offset": 0, "length": 7, "url": "https://pub.example"}]},
        {"text": "lis ça", "forward_origin": {"type": "channel", "date": 1, "chat": chan, "message_id": 5}},
        {"contact": {"phone_number": "+33", "first_name": "X"}},
        {"story": {"id": 1, "chat": chan}},
        {"text": "/ia va sur pub.com"},
    )
    for trap in traps:
        message = await w.say(newcomer, **trap)
        assert message["message_id"] in w.deleted() and "après 5 messages" in w.whispers(newcomer)[0], trap
        assert not w.of("RestrictChatMember") and not w.public(), "une explication, pas de sanction"
    assert w.db.messages_of(newcomer["id"]) == 0, "un message retiré ne compte pas : cinq pubs ne font pas un habitué"
    assert not [row for row in await w.db.chat_lines() if row["user_id"] == newcomer["id"]]
    for i in range(5):
        await w.say(newcomer, f"bonjour {i}")
        assert not w.deleted()
    await w.say(newcomer, "regardez https://youtu.be/x")
    assert not w.deleted(), "après 5 messages, on lui fait confiance"

    chief = await w.person("Chef", messages=0)
    await w.change(chief, "member", "administrator")
    await w.say(chief, "https://feurbox.example")
    assert not w.deleted(), "l'équipe n'est jamais vérifiée, même un admin nommé à l'instant"
    await w.change(chief, "administrator", "member")
    await w.say(chief, "https://feurbox.example")
    assert w.deleted(), "il n'est plus admin"
    await w.db.set_setting("videur", False)
    await w.say(await w.person("Autre", messages=0), "https://ok.example")
    assert not w.deleted()
    await w.db.set_setting("videur", True)


async def test_videur_message_modifie(w):
    sneaky = await w.person("Malin", messages=1)
    message = w.message(sneaky, "salut https://pub.example", edit_date=int(time.time()))
    w.session.calls.clear()
    await w.feed(edited_message=message)
    assert w.deleted() == {message["message_id"]}, "ajouter la pub après coup doit échouer"


async def test_videur_canal(w):
    """Un canal qui écrit dans le groupe : pas de pub, sauf le canal lié au groupe."""
    bot_user = {"id": 136817688, "is_bot": True, "first_name": "Channel"}
    channel = {"id": -100777, "type": "channel", "title": "Canal"}
    await w.say(bot_user, "https://pub.example", sender_chat=channel)
    assert w.deleted()
    await w.say(bot_user, "salut", sender_chat=channel)
    assert not w.deleted()
    w.session.linked = -100777
    await w.say(bot_user, "https://notre-site.example", sender_chat=channel)
    assert not w.deleted()


async def test_videur_ia(w):
    seller, modo = await w.person("Vendeur", messages=0), await w.person("Modo")
    await w.db.add_mod(modo["id"], BOSS["id"])
    with brain(verdict("vente")) as judge:
        await _burst(w, seller, ["weed livraison dispo en mp", "livraison rapide", "0", "/flocko"])
        assert len(w.of("RestrictChatMember")) == 1 and near(w.of("RestrictChatMember")[0].until_date, DAY)
        cards = [text for text in w.whispers(BOSS) if "🕵️" in text]
        assert len(cards) == 1 and "Vente" in cards[0] and "weed livraison" in cards[0], "une seule alerte par rafale"
        assert any("🕵️" in text for text in w.whispers(modo)) and "L'équipe vérifie" in w.whispers(seller)[0] and not w.public()
        assert w.db.messages_of(seller["id"]) == 0
        await w.press(modo, "Libérer")
        assert w.of("RestrictChatMember")[0].permissions.can_send_messages
        asked = len(judge.asked)
        await w.say(seller, "en fait je suis gentil")
        assert not w.deleted() and len(judge.asked) == asked, "libéré par l'équipe : on ne le revérifie plus"

    for answer in (verdict("ok"), verdict("pub", 60), "pas du json", ai.AIError("panne"), '{"categorie": "pub"}'):
        utils._cooldowns.clear()
        with brain(answer):
            await w.say(await w.person("Normal", messages=0), "wsh qui est chaud pour un five dimanche")
            assert not w.deleted() and not w.of("RestrictChatMember"), f"dans le doute, on laisse passer : {answer}"

    await w.db.conn.execute("INSERT INTO usage VALUES (?, 'ia:videur', ?) ON CONFLICT DO UPDATE SET count = excluded.count", (w.db.today(), videur.AI_PER_DAY))
    with brain(verdict("pub")) as judge:
        await w.say(await w.person("Tard", messages=0), "bonsoir")
        assert not judge.asked, "quota du jour dépassé"
        await w.say(await w.person("Ancien"), "rejoignez mon canal")
        assert not judge.asked, "les habitués ne passent pas devant l'IA"


async def test_bot_ajoute(w):
    member, chief = await w.person("Membre"), await w.person("Chef", status="administrator")
    anonymous = {"id": 1087968824, "is_bot": True, "first_name": "Group", "username": "GroupAnonymousBot"}
    for adder, banned in ((member, True), (chief, False), (anonymous, False)):
        await w.join({"id": 7_000_000 + adder["id"], "is_bot": True, "first_name": "PubBot"}, by=adder)
        assert bool(w.of("BanChatMember")) is banned
        assert not w.public(), "on ne souhaite pas la bienvenue à un bot"


# ---------------------------------------------------------------- Boutique d'emojis


async def test_univers(w):
    """Ce que publie l'atelier tient dans les règles de Telegram : 100 emojis au plus par message, HTML valide."""
    assert univers.FEUR.count("<tg-emoji") == 4 and len(univers.UNIVERS["icones"]) == 52
    for text, size in ((univers.mega(), 48), (univers.mega("megafixe"), 48), (univers.crowd(), 70), (emojis.menu(False)[0], 34)):
        check_html(text)
        assert text.count("<tg-emoji") == size <= 100, (size, text.count("<tg-emoji"))
    crowd = univers.crowd()
    shown = [crowd.count(f'"{item["emoji"]}"') for item in univers.CREATIONS.values() if item["emoji"]]
    assert sum(shown) == 39 and max(shown) == 1, "chaque lettre est faite de personnages tous différents"
    assert univers.find("mdr") == ["rire"] and univers.find("énervé") == univers.find("ENERVE") == ["rage"] and univers.find("🗿") == ["moai"]
    assert univers.find("meme")[:2] == univers.FAMILIES["memes"]["noms"][:2] and "carre" in univers.find("c'est carré") and not univers.find("xyz")


async def test_boutique(w):
    member = await w.person()
    asked = await w.say(member, "/emojis")
    assert not w.public() and asked["message_id"] in w.deleted() and list(w.buttons())[0] == "FEUR", "FEUR passe en premier"
    grid = {b.text: b.switch_inline_query_current_chat for row in list(w.session.shown.values())[-1][2].inline_keyboard for b in row}
    assert grid["FEUR"] == ".feur" and grid["Mes favoris"] == ".favoris" and grid["🔍 Chercher"] == "."
    await w.press(member, "MEGA FEUR")
    assert not w.public() and univers.mega() in w.of("EditEphemeralMessageText")[0].text, "l'aperçu ne regarde que lui"
    page = list(w.session.shown.values())[-1]
    for label, sent in (("Animé", univers.mega()), ("Immobile", univers.mega("megafixe")), ("persos", None), ("film", None)):
        utils._cooldowns.clear()
        w.session.shown.clear()
        w.session.shown["page"] = page
        await w.press(member, label)
        assert len(w.public()) == (label != "film") and len(w.of("SendAnimation")) == (label == "film"), label
        assert sent is None or w.public()[0] == sent
    w.session.shown.clear()
    w.session.shown["page"] = page
    await w.press(member, "Animé")
    assert not w.public() and "énorme" in w.of("AnswerCallbackQuery")[0].text, "pas deux Mega FEUR de suite"
    await w.press(member, "Retour")
    assert "MEGA FEUR" in w.buttons()

    utils._cooldowns.clear()
    await w.say(member, "/mega persos")
    assert w.public()[0].count("<tg-emoji") == 70
    await w.say(member, "/mega")
    assert not w.public() and w.whispers(member), "délai entre deux"
    await w.dm(member, "/emojis")
    buttons = sum(w.of("SendMessage")[0].reply_markup.inline_keyboard, [])
    assert buttons[0].switch_inline_query == ".feur", "en privé, on choisit d'abord à qui l'envoyer"
    await w.dm(member, "/start emojis")
    assert w.of("SendMessage")[0].reply_markup.inline_keyboard[0][0].text == "FEUR"
    await w.say(member, "/help")
    await w.press(member, "Univers FEUR")
    await w.press(member, "Les stickers")
    assert "Memes" in w.buttons(), "la boutique s'ouvre depuis l'aide"


async def test_grille(w):
    member, other = await w.person(), await w.person()

    async def grid(user, text):
        w.session.calls.clear()
        await w.feed(inline_query={"id": "1", "from": user, "query": text, "offset": ""})
        answer = w.of("AnswerInlineQuery")[0]
        names = [result.id.removeprefix("st:") for result in answer.results]
        assert len(names) == len(set(names)) <= 50 and all(result.sticker_file_id for result in answer.results) and answer.is_personal
        return names, answer.button and answer.button.text

    async def sent(user, name):
        await w.feed(chosen_inline_result={"result_id": f"st:{name}", "from": user, "query": "."})

    everything = list(univers.CREATIONS)
    assert await grid(member, ".") == (everything, None)
    assert (await grid(member, ".memes"))[0][0] == univers.FAMILIES["memes"]["noms"][0]
    assert await grid(member, ".mdr") == (["rire"], None) and (await grid(member, ".nouveautes"))[0] == univers.LATEST
    names, hint = await grid(member, ".zzz")
    assert names == everything and "Rien pour" in hint
    names, hint = await grid(member, ".favoris")
    assert names and "du groupe" in hint
    for name in ("moai", "pigeon", "moai", "inconnu"):
        await sent(member, name)
    await sent(other, "rire")
    assert await grid(member, ".favoris") == (["moai", "pigeon"], None), "ses favoris, du plus au moins envoyé"
    assert (await grid(member, "."))[0][:3] == ["moai", "pigeon", "feur"], "ses favoris d'abord"
    stranger = await w.person("Curieux")
    assert (await grid(stranger, ".favoris"))[0][0] == "moai", "sans favoris : ceux des autres"


async def test_titres(w):
    member, special = await w.person("Curieux", messages=8), await w.person("Spécial", messages=200)
    await w.say(member, "neuf")
    assert w.of("SetChatMemberTag")[0].tag == "Touriste" and not w.public()
    await w.say(member, "dix")
    assert w.of("SetChatMemberTag")[0].tag == "Curieux" and "devient <b>Curieux</b>" in w.public()[0]
    await w.say(member, "onze", sender_tag="Curieux")
    assert not w.of("SetChatMemberTag") and not w.public()
    hasty = await w.person("Pressé", messages=8)
    await w.say(hasty, "neuf")
    w.session.calls.clear()
    await asyncio.gather(*(w.feed(message=w.message(hasty, text)) for text in ("dix", "onze")))
    assert len(w.public()) == 1, "deux messages collés : un titre ne s'annonce qu'une fois"
    await w.say(special, "salut", sender_tag="Roi du kebab")
    assert not w.of("SetChatMemberTag"), "une étiquette mise à la main est sacrée"
    before = w.db.messages_of(special["id"])
    await w.say(special, "/flocko")
    assert w.db.messages_of(special["id"]) == before, "une commande n'est pas un message"
    assert profil.title_of(0) == ("Fantôme", 1) and profil.title_of(2500) == ("Feur Suprême", None)
    assert all(len(title) <= 16 for title in profil.TITLES.values()), "Telegram limite l'étiquette à 16 caractères"


async def test_flocko(w):
    member = await w.person()
    await w.say(member, "/flocko")
    first = await w.db.get_flocko(member["id"])
    await w.say(member, "/flocko")
    assert "⏳" in w.public()[0] and (await w.db.get_flocko(member["id"]))["rolls"] == 1, "un tirage toutes les 12 h"
    await w.db.conn.execute("UPDATE flocko SET last_at = last_at - 43201, best = 100 WHERE user_id = ?", (member["id"],))
    await w.say(member, "/flocko")
    after = await w.db.get_flocko(member["id"])
    assert after["rolls"] == 2 and after["best"] == 100 and first["best"] <= 100, "le record ne baisse jamais"
    hasty = await w.person("Pressé")
    await asyncio.gather(*(w.feed(message=w.message(hasty, "/flocko")) for _ in range(2)))
    assert (await w.db.get_flocko(hasty["id"]))["rolls"] == 1, "deux demandes en même temps : un seul tirage"


# ---------------------------------------------------------------- Classements et cartes


async def test_classements_en_base(w):
    for table in ("flocko", "feur_stats", "activity", "compteurs", "collection"):
        await w.db.conn.execute(f"DELETE FROM {table}")
    a, b, c = [await w.person(name) for name in "ABC"]
    for user, value, at in ((a, 50, 200), (b, 90, 300), (c, 50, 100)):
        await w.db.conn.execute("INSERT INTO flocko VALUES (?, ?, 1, ?, ?, 1)", (user["id"], value, value, at))
    order = [row["user_id"] for row in await w.db.board("flocko", 0, 10)]
    assert order == [b["id"], c["id"], a["id"]], "à égalité, le premier arrivé passe devant"
    assert [await w.db.board_place("flocko", user["id"]) for user in (b, c, a)] == [(90, 1), (50, 2), (50, 3)]
    assert await w.db.board_place("flocko", 1) is None and await w.db.board_size("flocko") == 3
    assert [row["user_id"] for row in await w.db.board("flocko", 1, 1)] == [c["id"]]
    for user, count in ((a, 3), (b, 1)):
        for _ in range(count):
            await w.db.track_user(User(**user), active=True)
            assert await w.db.add_feur(user["id"]) <= count
    await w.db.conn.execute("INSERT INTO compteurs VALUES (?, 'points', '2020-01-01', 500)", (c["id"],))
    assert [(r["user_id"], r["value"]) for r in await w.db.board("semaine", 0, 10)] == [(a["id"], 3), (b["id"], 1)], "7 jours seulement"
    assert await w.db.board_place("semaine", b["id"]) == (1, 2) and await w.db.board_place("victimes", a["id"]) == (3, 1)
    for _ in range(30):
        await w.db.track_user(User(**c), active=True)
    assert (await w.db.board_place("semaine", c["id"]))[0] == 20, "écrire ne rapporte plus rien après 20 messages dans la journée"
    await w.db.add_points(b["id"], 25)
    assert await w.db.board_place("semaine", b["id"]) == (26, 1), "jouer rapporte plus que parler"
    await w.db.catch(a["id"], "rire")
    await w.db.catch(a["id"], "mega")
    assert await w.db.board_place("collection", a["id"]) == (1, 1), "le Mega FEUR ne compte pas dans les 40"


async def test_top_et_profil(w):
    for table in ("flocko", "feur_stats"):
        await w.db.conn.execute(f"DELETE FROM {table}")
    member = await w.person("Joueur")
    await w.say(member, "salut")  # de quoi remplir le classement de la semaine
    await w.say(member, "/topflocko")
    assert "Personne au classement" in w.whispers(member)[0]
    for i in range(14):
        await w.db.save_flocko((await w.person(f"Joueur {i} 🔥"))["id"], i * 7, 0)
    utils._cooldowns.clear()
    await w.say(member, "/topflocko")
    photo = w.of("SendPhoto")[0]
    assert photo.photo.data.startswith(b"\xff\xd8") and not photo.caption
    shown = w.buttons()
    assert shown.pop("Flocko") == "danger" and "‹ Suivant" in shown and not any(shown.values()), shown
    await w.press(member, "Suivant")
    assert w.of("EditMessageMedia")[0].media.media.data.startswith(b"\xff\xd8") and "Précédent ›" in w.buttons()
    utils._cooldowns.clear()
    await w.say(member, "/topflocko")
    assert isinstance(w.of("SendPhoto")[0].photo, str), "rien n'a changé : la même image est renvoyée"
    await w.db.save_flocko(member["id"], 99, 0)
    utils._cooldowns.clear()
    await w.say(member, "/topflocko")
    assert not isinstance(w.of("SendPhoto")[0].photo, str), "un score a changé : il faut redessiner"
    utils._cooldowns.clear()
    assert "Victimes" not in w.buttons(), "un classement vide ne se montre pas"
    await w.click(member, "top:victimes:1")
    assert w.of("AnswerCallbackQuery")[0].text and not w.of("EditMessageMedia"), "resté affiché sur un vieux message"
    await w.say(member, "/topflocko")
    assert w.of("SendPhoto")
    utils._cooldowns.clear()
    await w.press(member, "Flocko")
    await w.press(member, "Semaine")
    assert not w.of("EditMessageMedia"), "pas plus d'une page par seconde"

    await w.say(member, "/profil @personne")
    assert w.reactions() == ["🤷"]


async def test_carte_de_profil(w):
    """La carte de quelqu'un dit la vérité, et la sienne se regarde sans la montrer."""
    star, ghost = await w.person("Vedette", messages=120), await w.person("Discret", messages=None)
    await w.db.conn.execute("DELETE FROM flocko")
    await w.db.save_flocko(star["id"], 100, 0)
    for name, times in (("chat", 3), ("feur", 1), ("moai", 1), ("mega", 1)):
        for _ in range(times):
            await w.db.catch(star["id"], name)
    for name, count in (("duel", 7), ("salut", 1), ("feur", 12)):
        await w.db.bump(star["id"], name, count)
    for name in ("premier", "cent", "gachette", "succès retiré du bot"):
        await w.db.add_badge(star["id"], name)
    await w.db.conn.execute("INSERT INTO activity VALUES (?, ?, 40), (?, ?, 9)", (star["id"], w.db.today(-29), star["id"], w.db.today(-45)))
    await w.db.set_setting("couronne", {"id": star["id"], "since": time.time(), "won": time.time()})
    card = await profil._card(profil.Target.from_user(User(**star)), w.db)
    assert (card.title, card.caption, card.quoi, card.feur) == ("Habitué", "Bavard dans 30 points", 0, 12) and card.crowned
    assert abs(card.progress - 0.7) < 0.01 and card.crowd == ("moai", "chat", "feur"), "les rares d'abord, puis ceux qu'on a en double ; le Mega à part"
    assert card.badges == ("danse", "bonk", "feur") and card.goals == 24, "les succès rares d'abord"
    assert [(tile.value, tile.label, tile.rank) for tile in card.tiles] == [("100 %", "flocko", 1), ("7", "duels gagnés", None), ("1", "accueil", None)]
    assert len(card.days) == 30 and card.days[0] == 40 and sum(card.days) == 40 and card.activity == "120 messages en 2 jours"

    await w.say(star, "/profil")
    sent = w.of("SendPhoto")[0]
    assert sent.photo.data.startswith(b"\xff\xd8") and not sent.ephemeral_message_parameters
    await w.press(ghost, "Et la mienne ?")
    sent = w.of("SendPhoto")[0]
    assert sent.ephemeral_message_parameters.receiver_user_id == ghost["id"] and sent.photo.data.startswith(b"\xff\xd8"), "lui seul la voit"
    await w.press(ghost, "Et la mienne ?")
    assert not w.of("SendPhoto"), "pas en rafale"
    utils._cooldowns.clear()
    await w.press(star, "Et la mienne ?")
    assert isinstance(w.of("SendPhoto")[0].photo, str), "rien n'a changé : la même image repart"
    await w.db.set_setting("couronne", None)


async def test_images(w):
    assert images.clean_name("ᴘᴇᴛɪᴛ ᴄʜᴀᴛ 🔥") == "PETIT CHAT" and images.clean_name("𝕸𝖆𝖝") == "Max"
    assert images.clean_name("🍕🍕") == "Anonyme" and images.clean_name("Émilie\u200d") == "Émilie"
    assert images.clean_name("F\u0336l\u0336o\u0336") == "Flo" and images.clean_name("E\u0301milie") == "Émilie", "ratures et accents séparés"
    assert Image.open(images.ASSETS / "personnages.webp").size == (images.CELL * images.COLUMNS, images.CELL * -(-len(images.FACES) // images.COLUMNS))
    for value, count, faces, crowned in (("0", 0, (), False), ("9 999 999", 9_999_999, tuple(images.FACES), True)):
        for title in ("Fantôme", *profil.TITLES.values()):
            shot = images.render_profile(images.Card(
                "W" * 80, title, value, 1, "Plus rien au-dessus.", count, count, (images.Tile(value, "condamnations", "juge", 1),) * 3,
                (count,) * 30, value, value, faces, faces, 24, crowned), b"pas une image")
            assert Image.open(io.BytesIO(shot)).size == (images.WIDTH, images.HEIGHT), title
    for _, title, unit, _, face in profil.TABS.values():
        images.render_board(title, "1 personne", [images.Player(1, "W" * 80, f"9 999 999{unit}", 1)], face)


# ---------------------------------------------------------------- IA


async def test_ia_conversation(w):
    member, other = await w.person("Curieux"), await w.person("Autre")
    await w.say(other, "les pâtes c'est surcoté")
    with brain("Va sur https://pub.example et demande à @arnaque **vite** <script>") as ask:
        question = await w.say(member, "/ia c'est quoi le débat ?")
        text = w.public()[0]
        assert "pub.example" not in text and "@arnaque" not in text and "<b>vite</b>" in text and "&lt;script&gt;" in text, text
        assert "les pâtes" in ask.asked[0][1]["content"] and "Curieux" in ask.asked[0][1]["content"], "l'IA sait qui parle, et de quoi"
        answer = {**list(w.session.shown.values())[-1][0]}
        await w.say(member, "/ia encore")
        assert not w.public() and "Doucement" in w.whispers(member)[0], "8 s entre deux questions"
        utils._cooldowns.clear()
        await w.say(member, "et la suite ?", reply_to=answer)
        assert [m["role"] for m in ask.asked[-1]] == ["system", "system", "user", "assistant", "user"]
        assert ask.asked[-1][0] == ask.asked[0][0], "le début ne change jamais : c'est lui que Groq garde en cache"
        utils._cooldowns.clear()
        await w.say(other, "t'en penses quoi FeurBot ?")
        assert ask.asked[-1][-1]["content"] == "t'en penses quoi FeurBot ?" and w.public()
        utils._cooldowns.clear()
        await w.say(other, "/ia", reply_to=await w.say(member, "la pizza ananas"))
        assert "la pizza ananas" in ask.asked[-1][-1]["content"] and question
        await w.say(other, "/ia")
        assert "/ia ta question" in w.whispers(other)[0]
    utils._cooldowns.clear()
    with brain(ai.AIError("panne")):
        await w.say(member, "/ia salut")
        assert "sieste" in w.whispers(member)[0] and not w.public()
    assert ai.to_html("*oui* et **non**") == "<i>oui</i> et <b>non</b>"
    for messy in ("**a *b** c*", "*a **b* c**", "***a** b*", "* a * b", "<b>*x</b>*"):
        check_html(ai.to_html(messy))


async def test_ia_budget(w):
    glutton, other = await w.person("Goulu"), await w.person("Autre")
    with brain("ok") as ask:
        await reglages._change("ia_quota", w.db, BOSS["id"])  # 15 -> 30
        await reglages._change("ia_quota", w.db, BOSS["id"])  # 30 -> 5
        await w.db.conn.execute("DELETE FROM usage")
        for _ in range(8):
            utils._cooldowns.clear()
            await w.say(glutton, "/ia encore")
        assert len(ask.asked) == 5 and "Assez parlé" in w.whispers(glutton)[0]
        utils._cooldowns.clear()
        await w.say(other, "/ia et moi ?")
        assert w.public(), "les autres peuvent encore"
        await w.db.conn.execute("UPDATE usage SET count = ? WHERE name = 'ia'", (ai.PER_DAY,))
        utils._cooldowns.clear()
        await w.say(other, "/ia et là ?")
        assert not w.public() and "Plus de batterie" in w.whispers(other)[0], "le reste du quota est gardé pour le résumé"
    await w.db.conn.execute("DELETE FROM usage")
    await w.db.set_setting("ia_quota", 15)


async def test_clash(w):
    member, target = await w.person("Moqueur"), await w.person("Cible")
    await w.say(target, "je suis le meilleur en cuisine")
    with brain("Tu cuisines comme tu écris : avec les pieds.") as ask:
        await w.say(member, f"/clash {target['id']}")
        assert "avec les pieds" in w.public()[0] and "le meilleur en cuisine" in ask.asked[0][-1]["content"]
        await w.press(member, "Répliquer")
        assert "Ce n'est pas toi" in w.alerts()[0] and len(ask.asked) == 1
        await w.press(target, "Répliquer")
        assert "Moqueur" in w.public()[0] and "Moqueur" in ask.asked[1][-1]["content"], "la vanne revient à l'envoyeur"
        assert "Déjà faites" in ask.asked[1][-1]["content"], "sous un autre angle"
        left = [b.text for *_, markup in w.session.shown.values() for row in (markup.inline_keyboard if markup else []) for b in row]
        assert "🔥 Répliquer" not in left, "une seule réplique"
        utils._cooldowns.pop(f"clash:{member['id']}")
        await w.say(member, "/clash")
        assert "Moqueur" in w.public()[0] and not w.buttons(), "sans cible, tu l'as cherché"
        utils._cooldowns.pop(f"clash:{member['id']}")
        await w.db.set_setting("clash", False)
        await w.say(member, f"/clash {target['id']}")
        assert not w.public() and "coupées" in w.whispers(member)[0]
        await w.db.set_setting("clash", True)
        utils._cooldowns[f"clash:{member['id']}"] = float("-inf")
        assert "origine" in ask.asked[0][0]["content"], "les limites de la vanne doivent être dites"
        utils._cooldowns.pop(f"clash:{member['id']}")
        await w.say(member, f"/clash {target['id']}")
        assert not w.public(), "pas d'acharnement : une vanne par minute sur la même personne"
    utils._cooldowns.clear()
    await w.say(member, f"/clash {target['id']}")
    assert "espèce de" in w.public()[0], "sans IA, l'insulte vieille France"
    silent = await w.person("Muette")
    with brain("x") as ask:
        utils._cooldowns.clear()
        await w.say(member, f"/clash {silent['id']}")
        assert not ask.asked and any(line in w.public()[0] for line in jokes.SILENT), "elle n'a rien dit : pas la peine de déranger l'IA"


async def test_quoi_de_neuf(w):
    absent, talker = await w.person("Absent"), await w.person("Pipelette")
    await w.say(absent, "je reviens")
    with brain("• 🍕 Débat : tout le monde a tort") as ask:
        await w.say(absent, "/quoi")
        assert "Rien de neuf" in w.whispers(absent)[0] and not ask.asked
        for i in range(6):
            await w.say(talker, f"nouvelle {i}")
        await w.say(absent, "/quoi")
        assert "6 messages ratés" in w.whispers(absent)[0] and "tout le monde a tort" in w.whispers(absent)[0] and not w.public()
        assert "je reviens" not in ask.asked[-1][-1]["content"], "seulement depuis son dernier message"
        await w.dm(absent, "/quoi")
        assert "6 messages ratés" in w.whispers(absent)[0], "marche aussi en privé pour un membre"
        await w.say(talker, "toi tu exagères <b>", reply_to=w.message(absent, "je reviens"))
        await w.say(absent, "/quoi")
        text = w.whispers(absent)[0]
        assert "Pipelette</b> <a" in text and "toi tu exagères &lt;b&gt;" in text and text.index("répondu") < text.index("tout le monde"), "d'abord qui t'a répondu"
        await w.db.set_setting("quoi_ia", False)
        asked = len(ask.asked)
        await w.say(absent, "/quoi")
        assert w.whispers(absent)[0].endswith("Pipelette") and len(ask.asked) == asked, "résumé coupé : les faits restent"
        await w.db.set_setting("quoi_ia", True)
    with brain(ai.AIError("panne")):
        await w.say(absent, "/quoi")
        assert w.whispers(absent)[0].endswith("Pipelette") and "t'a répondu" in w.whispers(absent)[0]


async def test_resume(w):
    member = await w.person("Victime")
    await w.db.conn.execute("DELETE FROM chat_log")
    await w.db.set_setting("resume_last_id", 0)
    for i in range(11):
        await w.say(member, f"on parle de pâtes {i}")
    await w.say(member, sticker={"file_id": "S", "file_unique_id": "s", "type": "regular", "width": 9, "height": 9,
                                 "is_animated": False, "is_video": False, "emoji": "😂"})
    await w.say(member, "/flocko")
    assert (await w.db.chat_lines())[-1]["text"] == "[sticker 😂]", "les commandes ne racontent rien"
    with brain("Grosse journée : **Victime** a parlé de pâtes.") as ask:
        await w.say(member, "/resume")
        assert not ask.asked, "un membre a lancé le résumé"
        await w.say(BOSS, "/resume")
        assert w.public()[0].startswith("<b>📰 Le résumé du jour</b>") and "<b>Victime</b>" in w.public()[0]
        assert "Victime: on parle de pâtes 3" in ask.asked[-1][-1]["content"]
        await w.say(BOSS, "/resume")
        assert "Rien à résumer" in w.whispers(BOSS)[0]
        await w.db.conn.execute("DELETE FROM activity")
        await w.db.conn.execute("INSERT INTO activity(user_id, day, count) VALUES (?, ?, 5)", (member["id"], w.db.today(-3)))
        for i in range(12):
            await w.say(member, f"encore des pâtes {i}")
        await w.say(BOSS, "/resume")
        assert "Record : <b>12 messages</b>" in w.public()[0], "le jour où le record tombe, et ce jour-là seulement"
    assert await w.db.chat_lines(), "gardés 48 h, pour /quoi"
    await w.db.conn.execute("UPDATE chat_log SET at = at - ?", (49 * HOUR,))
    await w.db.forget_old_lines()
    assert not await w.db.chat_lines(), "effacés au-delà de 48 h"


async def test_sondage(w):
    """Un sondage écrit à la main, jamais deux fois de suite le même ; l'IA ne sert qu'à trancher un vrai débat du jour."""
    polls = rendezvous.POLLS
    assert len(polls) > rendezvous.REST + 5 and len({poll[0] for poll in polls}) == len(polls), "il en reste toujours à tirer"
    assert all(3 <= len(set(poll)) == len(poll) <= 5 and len(poll[0]) <= 300 and max(map(len, poll[1:])) <= 100 for poll in polls)
    member = await w.person()
    await w.db.conn.execute("DELETE FROM chat_log")
    await w.db.set_setting("sondages", [])
    debate = {"question": "Ketchup sur les pâtes ?", "reponses": ["Crime", "Délice", " ", "Crime", "Que le dimanche"]}
    with brain(json.dumps(debate)) as ask:
        await w.say(member, "/sondage")
        assert not w.of("SendPoll")
        for _ in range(rendezvous.REST + 3):
            await w.say(BOSS, "/sondage")
            poll = w.of("SendPoll")[0]
            assert poll.chat_id == CHAT and poll.is_anonymous and [poll.question, *(o.text for o in poll.options)] in polls
        assert not ask.asked, "personne n'a parlé : pas de débat à chercher"
        asked = await w.db.get_setting("sondages")
        assert len(asked) == len(set(asked)) == rendezvous.REST

        for i in range(rendezvous.ENOUGH_SAID):
            await w.db.add_chat_line(member["id"], "Zoé", f"le ketchup c'est un crime {i}")
        await w.say(BOSS, "/sondage")
        poll = w.of("SendPoll")[0]
        assert poll.question == debate["question"] and [o.text for o in poll.options] == ["Crime", "Délice", "Que le dimanche"]
        assert "un crime 3" in ask.asked[0][1]["content"]
    for broken in (ai.AIError("panne"), "pas du JSON", '{"question": "", "reponses": []}', '{"question": "Seul ?", "reponses": ["oui"]}',
                   '{"question": "Tu veux mourir ?", "reponses": ["oui", "non"]}', '{"question": "Écris au 06 12 34 56 78 ?", "reponses": ["oui", "non"]}',
                   '{"question": "ZOÉ est nulle ?", "reponses": ["oui", "non"]}'):
        with brain(broken):
            await w.say(BOSS, "/sondage")
        assert w.of("SendPoll")[0].question in {poll[0] for poll in polls}, broken


async def test_rendez_vous(w):
    """Les boucles du jour : à l'heure dite, sans mourir si la tâche plante, et muettes si on les a coupées."""
    done = []

    async def job():
        done.append(1)
        raise RuntimeError("panne volontaire du test")

    waits, real = [], utils.asyncio.sleep

    async def fast(delay):
        waits.append(delay)
        if len(waits) > 6:
            raise asyncio.CancelledError
        await real(0)

    async def run():
        waits.clear()
        done.clear()
        utils.asyncio.sleep, utils.log.disabled = fast, True
        try:
            await utils.every_day("Essai", hour, w.bot, w.db, w.cfg, job)
        except asyncio.CancelledError:
            pass
        finally:
            utils.asyncio.sleep, utils.log.disabled = real, False

    now = datetime.now(w.cfg.tz)
    hour = (now.hour + 5) % 24
    await run()
    # Attente, essai, 10 min, essai, 10 min, essai : trois essais par jour, puis l'admin est prévenu
    assert len(done) == 6 and 0 < waits[0] <= DAY + HOUR and waits[1] == waits[2] == utils.RETRY_AFTER, (done, waits)
    assert abs(waits[3] - waits[0] - DAY) <= HOUR + 5, f"horloge arrêtée (réveil en avance) : le suivant reste un jour plus tard {waits}"
    assert sum("trois échecs" in text for text in w.whispers(BOSS)) == 2, "l'admin doit savoir qu'un rendez-vous a sauté"

    hour = now.hour  # l'heure est passée de quelques minutes pendant un redémarrage
    await w.db.set_setting("fait:Essai", w.db.today(-1))
    await run()
    assert waits[0] == 0 and done, "un redémarrage ne fait pas sauter le rendez-vous"
    await w.db.set_setting("fait:Essai", w.db.today())
    await run()
    assert waits[0] > DAY - 2 * HOUR, "déjà fait aujourd'hui : on attend demain"


# ---------------------------------------------------------------- Notes, accueil, sauvegardes, musique


async def test_notes(w):
    member = await w.person("Lecteur")
    await w.say(member, "/save pub texte")
    assert not await w.db.get_snippet("note", "pub"), "un membre a créé une note"
    await w.say(BOSS, "/save Regles Sois sympa {name}", entities=[{"type": "bold", "offset": 13, "length": 4}])
    assert "#regles" in w.whispers(BOSS)[0] and not w.public()
    for text in ("#regles", "/rules"):
        await w.say(member, text)
        assert w.public() == ["<b>Sois</b> sympa Lecteur"], w.public()
    await w.say(member, "/notes")
    assert "#regles" in w.whispers(member)[0] and not w.public()
    await w.say(BOSS, "/save", reply_to=None)
    assert "/save nom" in w.whispers(BOSS)[0]
    await w.say(BOSS, "/clear regles")
    await w.say(member, "#regles")
    assert not w.public()


async def test_accueil(w):
    await w.say(BOSS, "/welcome reset")
    await w.say(BOSS, "/welcome add Coucou {name}, on est {count} sur {chat} !")
    assert len((await welcome.get_welcome(w.db))["texts"]) == len(welcome.DEFAULT_TEXTS) + 1
    await w.say(BOSS, "/welcome del 1")
    texts = (await welcome.get_welcome(w.db))["texts"]
    picks = [welcome.pick_text(texts) for _ in range(30)]
    assert len(texts) == len(welcome.DEFAULT_TEXTS) and all(a != b for a, b in zip(picks, picks[1:])), "deux fois le même d'affilée"
    await w.say(BOSS, "/welcome Salut {name}")
    first, second = await w.person("Petit", messages=None), await w.person("Second", messages=None)
    link = {"invite_link": "https://t.me/+abc", "creator": BOSS, "creates_join_request": False, "is_primary": False,
            "is_revoked": False, "name": "Lien TikTok"}
    await w.join(first, invite_link=link)
    assert w.public() == ["Salut Petit"] and "Lien TikTok" in (await w.db.last_action(first["id"], "join"))["reason"]
    greeting = await w.db.get_setting("last_welcome")
    await w.join(second)
    assert w.public() == ["Salut Second"] and w.deleted() == set(greeting), "le nouvel accueil remplace le précédent"
    for service in ({"new_chat_members": [first]}, {"left_chat_member": first}):
        message = await w.say(first, **service)
        assert w.deleted() == {message["message_id"]}, "les messages « a rejoint / est parti » s'effacent"

    async def fake_site():
        return {"enabled": True, "texts": ["Coucou <b>{name}</b> du site"],
                "keyboard": [[{"text": "Le site", "url": "https://site.test", "style": "success"}]]}

    real, site.SITE_URL, site.SITE_API_KEY, welcome._fetch_site = welcome._fetch_site, "https://site.test", "cle", fake_site
    welcome._site.update(at=float("-inf"), data=None)
    try:
        await w.join(await w.person("Internaute", messages=None))
        assert w.public() == ["Coucou <b>Internaute</b> du site"] and w.buttons() == {"Le site": "success", "Mon premier personnage": None, "Saluer": None}
        await w.say(BOSS, "/welcome off")
        assert "site.test/admin/telegram/chat" in w.public()[0] and (await welcome.get_welcome(w.db))["enabled"]
    finally:
        site.SITE_URL = site.SITE_API_KEY = ""
        welcome._fetch_site = real
    await w.say(BOSS, "/welcome off")
    await w.join(await w.person("Discret", messages=None))
    assert not w.public()


async def test_statut_du_bot(w):
    w.session.calls.clear()
    bot_user = {"id": BOT_ID, "is_bot": True, "first_name": "FeurBot"}
    chief = await w.person("Chef", status="administrator")
    await w.feed(my_chat_member={
        "chat": {"id": CHAT, "type": "supergroup", "title": "feurchat"}, "from": BOSS, "date": int(time.time()),
        "old_chat_member": {"status": "member", "user": bot_user},
        "new_chat_member": {**w.session.member(chief["id"]).model_dump(), "user": bot_user},
    })
    assert "Je suis admin" in w.whispers(BOSS)[0]


async def test_sauvegarde(w):
    member = await w.person()
    await w.say(member, "/backup")
    assert not w.of("SendDocument"), "un membre a eu la base"
    await w.db.save_flocko(member["id"], 42, 0)
    await w.db.conn.execute("UPDATE flocko SET rolls = rolls")  # une écriture en cours ne doit pas empêcher la copie
    await w.say(BOSS, "/backup")
    upload = w.of("SendDocument")[0]
    assert upload.chat_id == BOSS["id"] and upload.document.data.startswith(b"SQLite format 3\x00") and not w.public()
    saved, before = upload.document.data, await w.db.stats()
    await w.db.save_flocko((await w.person())["id"], 1, 0)

    async def fake_download(file, destination=None, **kwargs):
        Path(destination).write_bytes(content)

    real = w.bot.download
    object.__setattr__(w.bot, "download", fake_download)
    try:
        document = w.message({"id": BOT_ID, "is_bot": True, "first_name": "FeurBot"}, chat=BOSS["id"],
                             document={"file_id": "D", "file_unique_id": "d", "file_name": "feurbot.db"})
        for content, expected in ((b"pas une base", "pas une sauvegarde valide"), (saved, "Base restaurée")):
            await w.dm(BOSS, "/restore", reply_to=document)
            assert expected in w.whispers(BOSS)[0]
        assert (await w.db.stats())["flocko"] == before["flocko"], "la base d'avant doit être revenue"
        assert Path(w.cfg.db_path).with_name("avant-restauration.db").exists()
    finally:
        object.__setattr__(w.bot, "download", real)


async def test_musique(w):
    member = await w.person()
    tracks = [
        deezer.Track(1, "Balance ton quoi", "Angèle", "Brol", 189, "https://cdn.example/p.mp3", "https://www.deezer.com/track/1",
                     "https://cdn.example/c250.jpg", "https://cdn.example/c500.jpg"),
        deezer.Track(2, "Titre <rare>", "Artiste & Co", "", 200, "", "https://www.deezer.com/track/2", "https://cdn.example/d250.jpg",
                     "https://cdn.example/d500.jpg"),
        deezer.Track(3, "Cassé", "X", "", 30, "https://cdn.example/broken.mp3", "https://www.deezer.com/track/3", "", ""),
    ]

    async def search(query, offset, limit):
        if query == "panne":
            raise deezer.DeezerError("timeout")
        return ([], False) if query == "zzzz" else (tracks[:2], True)

    async def top(offset, limit):
        return tracks[:1], False

    async def track(track_id):
        return next(t for t in tracks if t.id == track_id)

    async def download(url, max_bytes=5_000_000):
        if "broken" in url:
            raise deezer.DeezerError("404")
        return b"\xff\xd8\xffcover" if url.endswith(".jpg") else b"ID3audio"

    async def inline(query):
        w.session.calls.clear()
        await w.feed(inline_query={"id": f"iq{next(w._ids)}", "from": member, "query": query, "offset": ""})
        return w.of("AnswerInlineQuery")[0]

    async def chosen(result_id, inline_id):
        w.session.calls.clear()
        await w.feed(chosen_inline_result={"result_id": result_id, "from": member, "query": "x", "inline_message_id": inline_id})

    real = deezer.search, deezer.top_france, deezer.track, deezer.download
    deezer.search, deezer.top_france, deezer.track, deezer.download = search, top, track, download
    try:
        card, no_preview = (await inline("angele")).results
        assert card.title == "Balance ton quoi" and card.description == "Angèle" and card.thumbnail_url.endswith("c250.jpg")
        assert card.input_message_content.message_text == "🎵 <b>Balance ton quoi</b> — Angèle"
        assert len(sum(card.reply_markup.inline_keyboard, [])) == 1 and no_preview.reply_markup is None
        check_html(no_preview.input_message_content.message_text)
        assert "Top France" in (await inline("")).button.text and "Rien pour" in (await inline("zzzz")).button.text
        assert "sieste" in (await inline("panne")).button.text
        await chosen("dz1", "IM1")
        assert w.of("SendAudio")[0].chat_id == BOSS["id"] and w.of("DeleteMessage"), "l'envoi de préparation doit s'effacer"
        edited = w.of("EditMessageMedia")[0]
        assert edited.inline_message_id == "IM1" and edited.media.media == "AUDIO_FILE_ID" and edited.media.performer == "Angèle"
        await chosen("dz1", "IM2")
        assert not w.of("SendAudio") and w.of("EditMessageMedia"), "extrait déjà prêt : rien à renvoyer"
        await chosen("dz3", "IM3")
        assert w.of("EditMessageMedia")[0].media.media == "https://cdn.example/broken.mp3"
        await chosen("dz2", "IM4")
        assert not w.of("EditMessageMedia"), "pas d'extrait : on ne touche à rien"
    finally:
        deezer.search, deezer.top_france, deezer.track, deezer.download = real


async def test_emojis_de_la_marque(w):
    """Conversion, repli si Telegram refuse, et pas de renvoi pour un message identique."""
    middleware = premium.PremiumEmojiMiddleware()
    w.session.middleware(middleware)
    try:
        premium.set_map({"🚀": "777"})
        await w.bot.send_message(CHAT, "🚀 Fête <code>🚀</code> ⛔️")
        text = w.public()[-1]
        assert text.startswith('<tg-emoji emoji-id="777">🚀</tg-emoji> Fête <code>🚀</code> ')
        assert univers.UNIVERS["icones"]["⛔"] in text, "l'objet FEUR passe avant celui du site"
        await w.bot.send_message(CHAT, "x", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="🚀 Fête", callback_data="x"), InlineKeyboardButton(text="🚀", callback_data="y")]]))
        first, alone = w.of("SendMessage")[-1].reply_markup.inline_keyboard[0]
        assert (first.text, first.icon_custom_emoji_id) == ("Fête", "777") and alone.text == "🚀"
        sent = await w.bot.send_message(CHAT, "Mort de rire 😂 💀")
        assert premium._stripped(w.of("SendMessage")[-1], sent), "un message revenu sans nos emojis doit se voir dans les journaux"
        assert w.public()[-1].count("<tg-emoji") == 2, "les personnages remplacent les emojis qu'ils jouent"
        await w.bot.send_poll(CHAT, "Qui < quoi ? 🗿", [InputPollOption(text="Moi 😭"), InputPollOption(text="Toi")])
        poll = w.of("SendPoll")[-1]
        assert poll.question.startswith("Qui &lt; quoi ? <tg-emoji") and poll.question_parse_mode == "HTML"
        assert "<tg-emoji" in poll.options[0].text and poll.options[1].text == "Toi"
        await w.bot.answer_callback_query("1", text="⛔️ Réservé à l'équipe.")
        assert w.of("AnswerCallbackQuery")[-1].text == "Réservé à l'équipe.", "une bulle d'alerte n'accepte pas nos emojis"
        w.session.fail = lambda m: TelegramBadRequest(method=m, message="custom emoji refusé") if "tg-emoji" in (m.text or "") else None
        await w.bot.send_message(CHAT, "🚀 encore")
        assert w.public()[-1] == "🚀 encore"
        w.session.fail = lambda m: TelegramBadRequest(method=m, message="message is not modified")
        w.session.calls.clear()
        try:
            await w.bot.edit_message_text("🚀 pareil", chat_id=CHAT, message_id=5)
        except TelegramBadRequest:
            pass
        assert len(w.session.calls) == 1, "un double clic ferait perdre les emojis de la marque"
    finally:
        w.session.middleware.unregister(middleware)
        premium.set_map({})


async def test_aucun_emoji_ordinaire(w):
    """Chaque emoji écrit dans le code du bot a sa version FEUR. Seules les réactions restent ordinaires (règle Telegram)."""
    premium.set_map({})
    emoji = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u23E9-\u23FF]")
    missing = set()
    for path in (p for p in Path("feurbot").rglob("*.py") if p.name != "premium.py"):
        tree = ast.parse(path.read_text())
        docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                and n.body and isinstance(n.body[0], ast.Expr)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                left = re.sub(r"<tg-emoji.*?</tg-emoji>", "", premium.convert(node.value.replace("<code>", "").replace("</code>", ""))[0])
                missing |= {(path.name, char) for char in emoji.findall(left)}
    # Réactions (le groupe décide lesquelles existent), rires reconnus dans les messages des membres, et repli de la case vide
    fine = {("passive.py", "🫡"), ("passive.py", "🤗"), ("univers.py", "⬛"), ("collection.py", "⬛"), ("enigme.py", "⬛"), ("chasse.py", "🥱"), *(("moteur.py", char) for char in "😂🤣👏😴🍾🤯🥱🤓🤷🤨🌭😘")}
    assert missing <= fine, missing - fine


async def test_textes_courts(w):
    """Règle de la maison : aucune phrase du bot ne dépasse 70 signes, aucun écran neuf lignes."""
    orders = {"PERSONA", "POLICY", "CLASH", "MISSED", "SCRIPT", "LEARN", "DEBATE", "SYSTEM", "NOTES"}  # lues par l'IA, jamais montrées
    too_long = []
    for path in (p for p in Path("feurbot").rglob("*.py") if p.name not in ("db.py", "liens.py")):
        nodes, hidden = list(ast.walk(ast.parse(path.read_text()))), set()
        for node in nodes:
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body and isinstance(node.body[0], ast.Expr):
                hidden.add(id(node.body[0].value))
            elif isinstance(node, ast.JoinedStr):
                hidden |= {id(part) for part in node.values}
            elif (isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) in orders
                  or isinstance(node, ast.Call) and ast.unparse(node.func).startswith(("log.", "re.", "parts.", "material."))):
                hidden |= {id(part) for part in ast.walk(node)}
        for node in nodes:
            parts = node.values if isinstance(node, ast.JoinedStr) else [node]
            if id(node) in hidden or not isinstance(node, (ast.JoinedStr, ast.Constant)):
                continue
            text = "".join(str(part.value) if isinstance(part, ast.Constant) else "Bidule" for part in parts)
            lines = re.sub(r"<[^>]+>", "", text).split("\n")
            if (len(lines) > 9 or max(map(len, lines)) > 70) and "(?:" not in text:
                too_long.append(f"{path.name}:{node.lineno} {text[:90]}")
    assert not too_long, "\n".join(too_long)


# ---------------------------------------------------------------- Lancement


PART, PARTS = next((tuple(map(int, word[7:].split("/"))) for word in sys.argv if word.startswith("--part=")), (0, 1))


async def main() -> int:
    cfg = load_config()
    assert cfg.chat_id == CHAT and cfg.log_chat_id == BOSS["id"]
    db = Database(cfg.db_path, cfg.tz)
    await db.connect()
    session = FakeSession()
    bot = Bot("2222222222:TEST", session=session, default=DefaultBotProperties(parse_mode="HTML"))
    w = World(build_dispatcher(cfg, db), bot, db, session)
    w.cfg = cfg
    session.users[BOSS["id"]], session.status[BOSS["id"]] = BOSS, "administrator"
    await db.track_user(User(**BOSS), active=False)
    await db.set_setting("antiflood", "off")  # les tests envoient des rafales : il a son propre test
    await db.set_setting("chasse", 0)  # pas d'attente avant « feur », sauf dans les tests de la chasse

    wanted, failed = [word for word in sys.argv[1:] if not word.startswith("--")], 0
    modules = [sys.modules[__name__], *(importlib.import_module(path.stem) for path in sorted(ROOT.glob("test_*.py")))]
    everything = {name: test for module in modules for name, test in vars(module).items() if name.startswith("test_")}
    tests = [(name, test) for name, test in everything.items() if not wanted or any(k in name for k in wanted)][PART::PARTS]
    for name, test in tests:
        reset(w)
        await db.conn.execute("DELETE FROM usage")  # chaque test a sa journée : quotas intacts…
        await db.count_use("événement:légende")  # … et légende déjà tirée, pas de mot doux surprise en plein milieu
        complaints.heard.clear()
        try:
            await test(w)
            assert w.may_break or not complaints.heard, f"panne avalée en silence : {complaints.heard}"
        except Exception:
            failed += 1
            print(f"❌ {name}", flush=True)
            traceback.print_exc(limit=-2)
    print(f"{'❌' if failed else '✅'} {len(tests) - failed}/{len(tests)} tests passent")
    return failed


async def run() -> int:
    try:
        return await main()
    finally:
        for task in asyncio.all_tasks() - {asyncio.current_task()}:
            task.cancel()


if "--vite" in sys.argv:
    count = min(8, os.cpu_count() or 4)
    parts = [subprocess.Popen([sys.executable, __file__, f"--part={part}/{count}"]) for part in range(count)]
    sys.exit(max(part.wait() for part in parts))

# aiosqlite garde un thread ouvert si un test échoue : on force la sortie
exit_code = 1
try:
    exit_code = min(asyncio.run(run()), 1)
except BaseException:
    traceback.print_exc()
sys.stdout.flush()
sys.stderr.flush()
os._exit(exit_code)
