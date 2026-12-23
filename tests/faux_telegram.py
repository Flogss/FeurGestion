"""Un faux Telegram, sans réseau : il répond comme l'API et garde tout ce que le bot a envoyé."""

import time
from html.parser import HTMLParser

from aiogram.client.session.base import BaseSession
from aiogram.types import (
    ChatFullInfo,
    ChatMemberAdministrator,
    ChatMemberBanned,
    ChatMemberLeft,
    ChatMemberMember,
    ChatMemberRestricted,
    Message,
    Update,
    User,
    UserProfilePhotos,
)

CHAT = -1001234567890
BOT_ID = 2222222222
KINDS = {"member": ChatMemberMember, "administrator": ChatMemberAdministrator, "restricted": ChatMemberRestricted,
         "kicked": ChatMemberBanned, "left": ChatMemberLeft}
TAGS = {"b", "i", "u", "s", "a", "code", "pre", "tg-emoji", "blockquote"}


class _StrictHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []

    def handle_starttag(self, tag, attrs):
        assert tag in TAGS, f"balise interdite <{tag}>"
        self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack and self.stack.pop() == tag, f"balise mal fermée </{tag}>"


def check_html(text):
    """Telegram accepterait-il ce HTML (balises connues et bien fermées) ?"""
    parser = _StrictHTML()
    parser.feed(text)
    parser.close()
    assert not parser.stack, f"balises non fermées : {parser.stack} dans {text!r}"


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls, self.shown = [], {}
        self.status, self.users, self.last_id = {}, {}, 100_000
        self.linked = None
        self.fail = None  # fonction (méthode) -> exception à lever, pour simuler les pannes

    async def close(self):
        pass

    async def stream_content(self, *args, **kwargs):
        raise NotImplementedError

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
        error = self.fail(method) if self.fail else None
        if error:
            raise error
        result = self._respond(method)
        return result.as_(bot) if isinstance(result, Message) else result

    def _respond(self, method):
        name = type(method).__name__
        check_html(getattr(method, "text", None) or getattr(method, "caption", None) or "") if name != "AnswerCallbackQuery" else None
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
            return UserProfilePhotos(total_count=0, photos=[])
        if name == "SendAudio":
            return self._message(method, audio={"file_id": "AUDIO_FILE_ID", "file_unique_id": "a", "duration": 30})
        if name == "SendPhoto" or (name == "EditMessageMedia" and not method.inline_message_id):
            photo = [{"file_id": f"PHOTO_{self.last_id}", "file_unique_id": "b", "width": 900, "height": 1400}]
            return self._message(method, getattr(method, "message_id", None), photo=photo)
        if name == "EditMessageText":
            return self._message(method, method.message_id, text=method.text)
        if name == "EditEphemeralMessageText":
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
            await self.db.conn.execute("UPDATE users SET message_count = ? WHERE user_id = ?", (messages, user["id"]))
            self.db._messages[user["id"]] = messages
        return user

    # --- Ce qu'ils font ---

    async def feed(self, **update):
        await self.dp.feed_update(self.bot, Update(update_id=next(self._ids), **update))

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
        return [c.reaction[0].emoji for c in self.of("SetMessageReaction") if c.reaction]
