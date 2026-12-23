"""Un faux Telegram, sans réseau : il répond comme l'API et garde tout ce que le bot a envoyé."""

import time
from asyncio import sleep as network  # la vraie, même quand un test remplace asyncio.sleep
from html.parser import HTMLParser

from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    ChatFullInfo,
    ChatMemberAdministrator,
    ChatMemberBanned,
    ChatMemberLeft,
    ChatMemberMember,
    ChatMemberRestricted,
    File,
    Message,
    PhotoSize,
    Update,
    User,
    UserProfilePhotos,
)

from feurbot.handlers import erreurs

CHAT = -1001234567890
BOT_ID = 2222222222
KINDS = {"member": ChatMemberMember, "administrator": ChatMemberAdministrator, "restricted": ChatMemberRestricted,
         "kicked": ChatMemberBanned, "left": ChatMemberLeft}
TAGS = {"b", "i", "u", "s", "a", "code", "pre", "tg-emoji", "blockquote"}
# Les seules réactions qu'un bot peut mettre (documentation de ReactionTypeEmoji)
REACTIONS = set(
    "❤ 👍 👎 🔥 🥰 👏 😁 🤔 🤯 😱 🤬 😢 🎉 🤩 🤮 💩 🙏 👌 🕊 🤡 🥱 🥴 😍 🐳 ❤‍🔥 🌚 🌭 💯 🤣 ⚡ 🍌 🏆 💔 🤨 😐 🍓 🍾 💋 🖕 😈 😴 😭 🤓 👻 👨‍💻 👀 🎃 🙈 😇 😨 🤝 ✍ 🤗 "
    "🫡 🎅 🎄 ☃ 💅 🤪 🗿 🆒 💘 🙉 🦄 😘 💊 🙊 😎 👾 🤷‍♂ 🤷 🤷‍♀ 😡".split()
)


class _StrictHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.length, self.entities = [], 0, 0

    def handle_starttag(self, tag, attrs):
        assert tag in TAGS, f"balise interdite <{tag}>"
        self.stack.append(tag)
        self.entities += 1

    def handle_data(self, data):
        self.length += len(data.encode("utf-16-le")) // 2  # Telegram compte en unités UTF-16

    def handle_endtag(self, tag):
        assert self.stack and self.stack.pop() == tag, f"balise mal fermée </{tag}>"


def check_html(text, limit=4096):
    """Telegram accepterait-il ce HTML (balises connues et bien fermées, taille, 100 mises en forme au plus) ?"""
    parser = _StrictHTML()
    parser.feed(text)
    parser.close()
    assert not parser.stack, f"balises non fermées : {parser.stack} dans {text!r}"
    assert parser.length <= limit, f"texte trop long ({parser.length} > {limit}) : {text[:80]!r}"
    assert parser.entities <= 100, f"{parser.entities} mises en forme : Telegram en ignore au-delà de 100"


def check_buttons(markup):
    """Les limites de Telegram sur les boutons : 64 octets de données, un texte, 8 par rangée, 100 en tout."""
    rows = getattr(markup, "inline_keyboard", None) or []
    assert sum(map(len, rows)) <= 100, "plus de 100 boutons"
    for row in rows:
        assert 1 <= len(row) <= 8, f"{len(row)} boutons sur une rangée"
        for button in row:
            assert button.text.strip(), f"bouton sans texte : {button}"
            assert len((button.callback_data or "x").encode()) <= 64, f"données trop longues : {button.callback_data}"


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls, self.shown = [], {}
        self.status, self.users, self.last_id = {}, {}, 100_000
        self.linked, self.photo = None, None  # chat lié ; photo de profil de tout le monde (des octets)
        self.fail = None  # fonction (méthode) -> exception à lever, pour simuler les pannes
        self.own_reactions = False  # le groupe permet-il les réactions avec nos emojis ?
        self.lag = lambda: 0  # secondes de réseau à chaque appel : c'est pendant ce temps que deux appuis se croisent

    async def close(self):
        pass

    async def stream_content(self, *args, **kwargs):
        yield self.photo

    def member(self, user_id):
        status = self.status.get(user_id, "member")
        data = {"status": status, "user": self.users.get(user_id) or {"id": user_id, "is_bot": user_id == BOT_ID, "first_name": f"U{user_id}"}}
        if status == "administrator":
            data.update({name: True for name, field in ChatMemberAdministrator.model_fields.items()
                         if field.is_required() and name not in data})
        if status == "restricted":
            data.update({k: False for k in ChatMemberRestricted.model_fields if k.startswith("can_")}, is_member=True)
        if status in ("restricted", "kicked"):
            data["until_date"] = 0
        return KINDS[status].model_validate(data)

    def _message(self, method, message_id=None, **content):
        self.last_id += 1
        ephemeral = getattr(method, "ephemeral_message_parameters", None)
        chat_id = method.chat_id
        data = {"message_id": 0 if ephemeral else message_id or self.last_id, "date": int(time.time()),
                "chat": {"id": chat_id, "type": "supergroup" if chat_id == CHAT else "private"},
                "from": {"id": BOT_ID, "is_bot": True, "first_name": "FeurBot"}, **(content or {"text": "ok"})}
        if ephemeral:
            data["ephemeral_message_id"] = self.last_id
        self._show(data, method)
        return Message.model_validate(data)

    def _show(self, data, method):
        """L'état actuel de chaque message du bot, le plus récemment touché en dernier."""
        key = (data["chat"]["id"], data["message_id"], data.get("ephemeral_message_id"))
        self.shown.pop(key, None)
        self.shown[key] = (data, getattr(method, "text", None), getattr(method, "reply_markup", None))

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        await network(self.lag())
        error = self.fail(method) if self.fail else None
        if error:
            raise error
        result = self._respond(method)
        return result.as_(bot) if isinstance(result, Message) else result

    def _respond(self, method):
        name = type(method).__name__
        if name == "AnswerCallbackQuery":
            assert len(method.text or "") <= 200, f"bulle trop longue : {method.text}"
        else:
            check_html(getattr(method, "text", None) or "")
            check_html(getattr(method, "caption", None) or "", 1024)
        check_buttons(getattr(method, "reply_markup", None))
        if name == "SetMessageReaction" and method.reaction:
            if method.reaction[0].type == "custom_emoji" and not self.own_reactions:
                raise TelegramBadRequest(method=method, message="Bad Request: REACTION_INVALID")
            assert method.reaction[0].type == "custom_emoji" or method.reaction[0].emoji in REACTIONS, f"réaction refusée : {method.reaction[0]}"
        if name == "SendPoll":
            assert 1 <= len(method.question) <= 300 and 2 <= len(method.options) <= 12
            assert all(1 <= len(option.text) <= 100 for option in method.options), method.options
            if method.type == "quiz":
                assert method.correct_option_ids and max(method.correct_option_ids) < len(method.options)
                assert len(method.explanation or "") <= 200 and (method.explanation or "").count("\n") <= 2
            return self._message(method, poll={
                "id": f"POLL{self.last_id}", "question": method.question, "total_voter_count": 0, "is_closed": False,
                "options": [{"persistent_id": str(i), "text": option.text, "voter_count": 0} for i, option in enumerate(method.options)],
                "is_anonymous": bool(method.is_anonymous), "type": method.type or "regular", "allows_multiple_answers": False,
                "allows_revoting": False, "members_only": False,
            })
        if name == "GetMe":
            return User(id=BOT_ID, is_bot=True, first_name="FeurBot", username="feurzizibot")
        if name == "GetChatMember":
            return self.member(method.user_id)
        if name == "GetChatAdministrators":
            return [self.member(uid) for uid, status in self.status.items() if status == "administrator"]
        if name == "GetChat":
            return ChatFullInfo(
                id=CHAT, type="supergroup", title="ꜰᴇᴜʀᴄʜᴀᴛ", accent_color_id=6, max_reaction_count=11, linked_chat_id=self.linked,
                accepted_gift_types={"unlimited_gifts": False, "limited_gifts": False, "unique_gifts": False,
                                     "premium_subscription": False, "gifts_from_channels": False},
                permissions={"can_send_messages": True, "can_send_photos": True},
            )
        if name == "GetChatMemberCount":
            return 42
        if name == "GetUserProfilePhotos":
            sizes = [PhotoSize(file_id=f"P{side}", file_unique_id=f"p{side}", width=side, height=side) for side in (160, 320, 640)]
            return UserProfilePhotos(total_count=1, photos=[sizes]) if self.photo else UserProfilePhotos(total_count=0, photos=[])
        if name == "GetFile":
            return File(file_id=method.file_id, file_unique_id="f", file_path=f"photos/{method.file_id}.jpg")
        if name == "SendAudio":
            return self._message(method, audio={"file_id": "AUDIO_FILE_ID", "file_unique_id": "a", "duration": 30})
        if name == "SendPhoto" or (name == "EditMessageMedia" and not method.inline_message_id):
            photo = [{"file_id": f"PHOTO_{self.last_id}", "file_unique_id": "b", "width": 900, "height": 1400}]
            return self._message(method, getattr(method, "message_id", None), photo=photo)
        if name in ("EditMessageText", "EditMessageReplyMarkup"):
            return self._message(method, method.message_id, text=getattr(method, "text", None) or "ok")
        if name in ("EditEphemeralMessageText", "EditEphemeralMessageReplyMarkup"):
            self._show({"message_id": 0, "ephemeral_message_id": method.ephemeral_message_id, "date": int(time.time()),
                        "chat": {"id": method.chat_id, "type": "supergroup"}}, method)
            return True
        if name in ("SendChatAction",):
            return True
        if name.startswith("Send") or name == "ForwardMessage":
            return self._message(method, text=getattr(method, "text", None) or "ok")
        if name == "BanChatMember":
            self.status[method.user_id] = "kicked"
        elif name == "UnbanChatMember" and self.status.get(method.user_id) == "kicked":
            self.status[method.user_id] = "left"
        elif name == "RestrictChatMember":
            self.status[method.user_id] = "member" if method.permissions.can_send_messages else "restricted"
        elif name not in (
            "UnbanChatMember", "DeleteMessage", "DeleteMessages", "AnswerCallbackQuery", "SetMessageReaction", "SetMyCommands",
            "DeleteMyCommands", "AnswerInlineQuery", "PinChatMessage", "UnpinChatMessage", "SetChatMemberTag", "EditMessageMedia",
        ):
            raise AssertionError(f"appel API inattendu : {name}")
        return True


class World:
    """Le groupe de test : des gens qui parlent, cliquent, arrivent, et ce que chacun voit."""

    def __init__(self, dp, bot, db, session):
        self.dp, self.bot, self.db, self.session = dp, bot, db, session
        self.may_break = False  # un test qui casse le bot exprès le dit ici
        self._ids = iter(range(1, 1_000_000))
        self._people = iter(range(5_000_000, 6_000_000))

    # --- Les gens ---

    async def person(self, name="Membre", messages=50, status="member", **extra):
        """Quelqu'un du groupe, avec un passé (`messages` déjà écrits) pour ne pas être pris pour un nouveau."""
        user = {"id": next(self._people), "is_bot": False, "first_name": name, **extra}
        self.session.users[user["id"]] = user
        self.session.status[user["id"]] = status
        if messages is not None:
            await self.db.track_user(User(**user), active=False)
            await self.db.conn.execute("UPDATE users SET message_count = ?, points = ? WHERE user_id = ?", (messages, messages, user["id"]))
            self.db._messages[user["id"]] = self.db._points[user["id"]] = messages
        return user

    # --- Ce qu'ils font ---

    async def feed(self, **update):
        await self.dp.feed_update(self.bot, Update(update_id=next(self._ids), **update))
        if erreurs.recent and not self.may_break:
            raise AssertionError(f"panne pendant ce geste : {erreurs.recent[-1][1]}")

    def message(self, user, text=None, chat=CHAT, reply_to=None, **extra):
        data = {"message_id": next(self._ids), "date": int(time.time()), "from": user,
                "chat": {"id": chat, "type": "supergroup" if chat == CHAT else "private", "title": "feurchat"}, **extra}
        if text is not None:
            data["text"] = text
        if reply_to:
            data["reply_to_message"] = reply_to
        return data

    async def say(self, user, text=None, **extra):
        data = self.message(user, text, **extra)
        self.session.calls.clear()
        await self.feed(message=data)
        return data

    async def dm(self, user, text=None, **extra):
        return await self.say(user, text, chat=user["id"], **extra)

    async def press(self, user, label):
        """Appuie sur le bouton `label`, dans le message du bot touché le plus récemment qui en a un."""
        for data, text, markup in reversed(self.session.shown.values()):
            for button in sum(markup.inline_keyboard, []) if markup else []:
                if label in button.text and button.callback_data:
                    shown = {**data, "text": text or "carte", "reply_markup": markup.model_dump(exclude_none=True)}
                    return await self.click(user, button.callback_data, shown)
        raise AssertionError(f"pas de bouton « {label} »")

    async def click(self, user, data, message=None, forged=False):
        """Appuie sur le bouton qui porte `data`. `forged` : aucun bouton ne le porte, un Telegram bricolé l'a inventé."""
        message = message or self.message({"id": BOT_ID, "is_bot": True, "first_name": "FeurBot"}, "carte")
        if not forged:
            message = {"reply_markup": {"inline_keyboard": [[{"text": "bouton", "callback_data": data}]]}, **message}
        self.session.calls.clear()
        await self.feed(callback_query={"id": str(next(self._ids)), "from": user, "chat_instance": "ci", "data": data, "message": message})

    async def react(self, user, message, now=("🔥",), before=()):
        """`user` met la réaction `now` sous `message` (rien : il la retire)."""
        self.session.calls.clear()
        old, new = ([{"type": "emoji", "emoji": face} for face in faces] for faces in (before, now))
        await self.feed(message_reaction={"chat": message["chat"], "message_id": message["message_id"], "date": int(time.time()), "user": user,
                                          "old_reaction": old, "new_reaction": new})

    async def vote(self, user, poll_id, option):
        self.session.calls.clear()
        await self.feed(poll_answer={"poll_id": poll_id, "user": user, "option_ids": [option], "option_persistent_ids": [str(option)]})

    async def change(self, user, before, after, by=None, **extra):
        """Changement de statut dans le groupe : arrivée, départ, ban à la main…"""
        self.session.calls.clear()
        self.session.users[user["id"]] = user
        members = {}
        for key, status in (("old_chat_member", before), ("new_chat_member", after)):
            self.session.status[user["id"]] = status
            members[key] = self.session.member(user["id"])
        await self.feed(chat_member={
            "chat": {"id": CHAT, "type": "supergroup", "title": "feurchat"}, "from": by or user, "date": int(time.time()), **members, **extra,
        })

    async def join(self, user, by=None, **extra):
        await self.change(user, "left", "member", by, **extra)

    # --- Ce qu'on voit ---

    def of(self, name):
        return [call for call in self.session.calls if type(call).__name__ == name]

    def public(self):
        """Textes visibles par tout le groupe."""
        return [c.text for c in self.of("SendMessage") if c.chat_id == CHAT and not c.ephemeral_message_parameters]

    def whispers(self, user):
        """Textes que seule cette personne voit : messages éphémères du groupe et conversation privée."""
        return [c.text for c in self.of("SendMessage") if c.chat_id == user["id"] or (
            c.ephemeral_message_parameters and c.ephemeral_message_parameters.receiver_user_id == user["id"])]

    def alerts(self):
        return [c.text for c in self.of("AnswerCallbackQuery") if c.show_alert]

    def deleted(self):
        return {c.message_id for c in self.of("DeleteMessage")} | {i for c in self.of("DeleteMessages") for i in c.message_ids}

    def buttons(self):
        """Boutons du dernier message du bot : texte -> style."""
        _, _, markup = list(self.session.shown.values())[-1]
        return {button.text: button.style for row in (markup.inline_keyboard if markup else []) for button in row}

    def reactions(self):
        return [c.reaction[0].emoji for c in self.of("SetMessageReaction") if c.reaction and c.reaction[0].type == "emoji"]
