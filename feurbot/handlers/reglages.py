"""/reglages : tout ce qui s'active, se dose ou se coupe, rangé par pages. Un toucher change la valeur."""

import logging
from dataclasses import dataclass, field

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .. import utils
from ..config import Config
from ..db import Database
from ..filters import IsAdmin
from ..moteur import pulse
from ..univers import CREATIONS, FEUR
from ..utils import PREFIXES, edit, whisper
from .antiflood import DEFAULT_MODE, MODES

log = logging.getLogger(__name__)

router = Router(name="reglages")


@dataclass(frozen=True)
class Switch:
    label: str
    default: object = True
    choices: dict = field(default_factory=dict)  # valeur -> mot affiché ; vide : activé ou coupé


OFTEN = {"jamais": "jamais", "rares": "rares", "normales": "normales", "souvent": "souvent"}
PACES = {"courte": 0.5, "normale": 1.0, "longue": 3.0}
PAGES = {
    "auto": ("🔥 Ce qu'il dit seul", {
        "feur": Switch("🤡 Quoi → feur"),
        "chasse": Switch("⏱ Avance des membres", 8, {0: "aucune", 5: "5 s", 8: "8 s", 15: "15 s"}),
        "repliques": Switch("💬 Hein, oui, non…", "rares", OFTEN),
        "reactions": Switch("👀 Réactions"),
        "animations": Switch("🎬 Stickers et Mega"),
        "titres": Switch("🎖 Titres"),
        "accueil": Switch("👋 Cadeau d'accueil"),
    }),
    "jeux": ("🎮 Jeux, événements", {
        "jeux": Switch("⚔️ Jeux"),
        "apparitions": Switch("👋 Personnages", "normales", OFTEN),
        "evenements": Switch("🎉 Événements"),
        "sondage": Switch("🗳 Rendez-vous de 18 h"),
        "rythme": Switch("⏳ Attente entre commandes", "normale", {name: name for name in PACES}),
    }),
    "ia": ("🤖 IA", {
        "ia": Switch("💬 Discuter"),
        "clash": Switch("🔥 Vannes"),
        "quoi_ia": Switch("👀 Résumé de /quoi"),
        "resume": Switch("📰 Résumé de 23 h"),
        "ia_quota": Switch("👤 Demandes par jour", 15, {5: "5", 15: "15", 30: "30"}),
    }),
    "modo": ("🛡 Modération", {
        "videur": Switch("🕵️ Videur"),
        "videur_ia": Switch("🤖 Avis de l'IA"),
        "videur_niveau": Switch("🎯 Sévérité", "normale", {"douce": "douce", "normale": "normale", "forte": "forte"}),
        "liens": Switch("🔗 Liens dangereux"),
        "raid": Switch("🚨 Anti-raid"),
        "antiflood": Switch("🌊 Anti-flood", DEFAULT_MODE, {mode: mode for mode in MODES}),
    }),
    "memoire": ("🧠 Mémoire", {
        "memoire": Switch("🧠 Se souvenir"),
        "memoire_jours": Switch("⏳ Garder", 90, {30: "30 jours", 90: "90 jours", 365: "un an"}),
        "memoire_seuil": Switch("👀 À partir de", 3, {2: "2 réactions", 3: "3 réactions", 5: "5 réactions"}),
    }),
    "essai": ("🧪 À l'essai", {
        "proces": Switch("⚖ Procès"),
        "legende": Switch("🔥 Légende du jour"),
        "resurgir": Switch("🧠 Vieux souvenirs"),
        "sangmata": Switch("👤 Changements de nom", False),
    }),
}
SWITCHES = {key: switch for _, switches in PAGES.values() for key, switch in switches.items()}
OFF = (False, 0, "off", "jamais")


async def value(db: Database, key: str):
    """Le réglage en base, ou sa valeur par défaut s'il n'a jamais été touché (ou n'existe plus sous ce nom)."""
    switch = SWITCHES[key]
    stored = await db.get_setting(key, switch.default)
    return stored if stored in (switch.choices or (True, False)) else switch.default


async def is_on(db: Database, key: str) -> bool:
    return await value(db, key) not in OFF


async def load(db: Database) -> None:
    """Au démarrage : les réglages que le code garde sous la main."""
    utils.pace["factor"] = PACES[await value(db, "rythme")]


def _button(text: str, data: str, on: bool | None = None) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, style=None if on is None else "success" if on else "danger", callback_data=data)


def _home() -> tuple[str, InlineKeyboardMarkup]:
    pages = [_button(title, f"set:{page}") for page, (title, _) in PAGES.items()] + [_button("🤡 Personnages", "set:persos")]
    silence = _button("🔊 Reprendre la parole", "set:parle", False) if pulse.hushed() else _button("🔇 Silence pendant 1 h", "set:silence")
    return f"{FEUR}\n<b>Réglages</b>", InlineKeyboardMarkup(inline_keyboard=[
        *(pages[i : i + 2] for i in range(0, len(pages), 2)), [_button("👤 Membres", "don:gens"), _button("📊 Données", "don:voir")],
        [silence], [_button("Menu", "menu:accueil")],
    ])


async def _page(page: str, db: Database) -> tuple[str, InlineKeyboardMarkup]:
    title, switches = PAGES[page]
    buttons = []
    for key, switch in switches.items():
        current = await value(db, key)
        text = f"{switch.label} : {switch.choices[current]}" if switch.choices else switch.label
        buttons.append(_button(text, f"set:{page}:{key}", current not in OFF))
    wide = [[button] for button in buttons if ":" in button.text]  # les réglages à plusieurs valeurs ont besoin de place
    short = [button for button in buttons if ":" not in button.text]
    lines = [[_button("✏️ Vos répliques", "rep:liste")]] if page == "auto" else []
    return f"<b>{title}</b>", InlineKeyboardMarkup(inline_keyboard=[
        *(short[i : i + 2] for i in range(0, len(short), 2)), *wide, *lines, [_button("Retour", "set:accueil")],
    ])


async def _characters(db: Database) -> tuple[str, InlineKeyboardMarkup]:
    hidden = await db.get_setting("persos_caches", [])
    buttons = [
        InlineKeyboardButton(
            text="off" if name in hidden else "ok", icon_custom_emoji_id=item["emoji"],
            style="danger" if name in hidden else None, callback_data=f"set:persos:{name}",
        )
        for name, item in CREATIONS.items() if item["emoji"]
    ]
    return "<b>🤡 Personnages</b>\nRouge : n'apparaît plus.", InlineKeyboardMarkup(
        inline_keyboard=[*(buttons[i : i + 5] for i in range(0, len(buttons), 5)), [_button("Retour", "set:accueil")]]
    )


@router.message(Command("reglages", "réglages", "settings", prefix=PREFIXES, ignore_case=True), IsAdmin())
async def cmd_reglages(message: Message) -> None:
    await whisper(message, *_home())


async def admins_only(callback: CallbackQuery, cfg: Config) -> bool:
    if callback.from_user.id in cfg.admin_ids:
        return True
    await callback.answer("⛔️ Réservé aux admins.", show_alert=True)
    return False


@router.callback_query(F.data.startswith("set:"))
async def on_switch(callback: CallbackQuery, bot: Bot, db: Database, cfg: Config) -> None:
    if not await admins_only(callback, cfg):
        return
    _, page, *rest = callback.data.split(":")
    key = rest[0] if rest else None
    if page == "persos":
        if key:
            hidden = await db.get_setting("persos_caches", [])
            await db.set_setting("persos_caches", [name for name in hidden if name != key] if key in hidden else [*hidden, key])
        view = await _characters(db)
    elif page in PAGES:
        if key:
            await _change(key, db, callback.from_user.id)
        view = await _page(page, db)
    else:
        if page == "silence":
            pulse.hush(3600)
        elif page == "parle":
            pulse.quiet_until = float("-inf")
        view = _home()
    await callback.answer()
    await edit(callback, *view)


async def _change(key: str, db: Database, by: int) -> None:
    """Valeur suivante : activé ↔ coupé, ou le choix d'après."""
    current, choices = await value(db, key), list(SWITCHES[key].choices)
    new = choices[(choices.index(current) + 1) % len(choices)] if choices else not current
    await db.set_setting(key, new)
    await load(db)
    log.info("Réglage %s = %s par %s", key, new, by)
