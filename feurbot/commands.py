"""Le menu « / » de Telegram : chacun voit les commandes de son rôle quand il tape /."""

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import (
    BotCommand,
    BotCommandScopeAllGroupChats,
    BotCommandScopeChat,
    BotCommandScopeChatMember,
    BotCommandScopeDefault,
)

from .config import Config
from .db import Database

log = logging.getLogger(__name__)

PUBLIC = [
    ("menu", "Tout ce que je sais faire"),
    ("flocko", "Ton taux de flocko, toutes les 12 h"),
    ("code", "Quatre personnages à trouver, un code par jour"),
    ("duel", "Défier quelqu'un : le plus lent se tait 1 min"),
    ("roulette", "Une balle, six coups"),
    ("proces", "En réponse : le groupe juge son message"),
    ("imposteur", "Qui n'a pas le même mot ? À trois ou plus"),
    ("collection", "Tes personnages FEUR"),
    ("donner", "En réponse : offrir un double"),
    ("emojis", "Les emojis et stickers FEUR, animés"),
    ("mega", "Le Mega FEUR, en géant"),
    ("profil", "Ta carte : titre, records, succès"),
    ("top", "Les classements"),
    ("quoi", "Ce que tu as raté, rien que pour toi"),
    ("souvenir", "Ce qui a fait réagir le groupe"),
    ("ia", "Parler à l'IA"),
    ("clash", "Une vanne sur mesure pour quelqu'un"),
    ("notes", "Les notes du groupe"),
    ("report", "En réponse : prévenir l'équipe"),
    ("help", "L'aide, ou /help duel pour une commande"),
]
STAFF = [
    ("mute", "Rendre muet [durée] [raison]"),
    ("ban", "Bannir [durée] [raison]"),
    ("kick", "Expulser [raison]"),
    ("warn", "Avertir [raison] : 3 warns = mute 24 h"),
    ("demute", "Rendre la parole"),
    ("deban", "Débannir"),
    ("info", "La fiche de quelqu'un"),
    ("logs", "Les dernières sanctions"),
    ("del", "En réponse : supprimer le message"),
    ("purge", "En réponse : tout effacer jusqu'ici"),
    ("pin", "En réponse : épingler"),
    ("unpin", "Désépingler"),
]
ADMIN = [
    ("reglages", "Tout activer ou couper"),
    ("mod", "Nommer un modo"),
    ("unmod", "Retirer un modo"),
    ("save", "Créer une note"),
    ("clear", "Supprimer une note"),
    ("welcome", "Le message de bienvenue"),
    ("resume", "Publier le résumé maintenant"),
    ("sondage", "Publier un sondage maintenant"),
    ("quiz", "Publier « Qui a dit ça ? » maintenant"),
    ("palmares", "Publier le palmarès de la semaine"),
    ("backup", "Recevoir une sauvegarde"),
]
# Telegram n'affiche ces commandes qu'à la personne qui les tape. Pas celles qui s'utilisent en réponse à un message.
PRIVATE = {"menu", "code", "collection", "emojis", "quoi", "souvenir", "notes", "help", "logs", "reglages"}


def _commands(*groups) -> list[BotCommand]:
    return [
        BotCommand(command=name, description=text, is_ephemeral=name in PRIVATE or None)
        for group in groups for name, text in group
    ]


async def _set(bot: Bot, commands: list[BotCommand], scope) -> None:
    try:
        await bot.set_my_commands(commands, scope=scope)
    except TelegramAPIError as exc:
        log.warning("Menu de commandes non mis à jour (%s) : %s", type(scope).__name__, exc)


async def set_mod_commands(bot: Bot, cfg: Config, user_id: int, is_mod: bool) -> None:
    scope = BotCommandScopeChatMember(chat_id=cfg.chat_id, user_id=user_id)
    if is_mod:
        await _set(bot, _commands(PUBLIC, STAFF), scope)
        return
    try:
        await bot.delete_my_commands(scope=scope)
    except TelegramAPIError as exc:
        log.warning("Menu de commandes du modo %s non retiré : %s", user_id, exc)


async def sync_commands(bot: Bot, cfg: Config, db: Database) -> None:
    """Au démarrage : menu public pour tous, menu complet pour les admins, menu de l'équipe pour les modos."""
    await _set(bot, _commands(PUBLIC), BotCommandScopeDefault())
    await _set(bot, _commands(PUBLIC), BotCommandScopeAllGroupChats())
    everything = _commands(PUBLIC, STAFF, ADMIN)
    for admin_id in cfg.admin_ids:
        await _set(bot, everything, BotCommandScopeChatMember(chat_id=cfg.chat_id, user_id=admin_id))
        await _set(bot, everything, BotCommandScopeChat(chat_id=admin_id))
    for user_id in db.mod_ids():
        await set_mod_commands(bot, cfg, user_id, True)
