"""Modos : nommés par les admins du bot, ils peuvent sanctionner mais pas configurer le bot."""

import logging

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..commands import set_mod_commands
from ..config import Config
from ..db import Database
from ..filters import IsAdmin
from ..targets import reply_error, resolve_target
from ..utils import PREFIXES, whisper
from .moderation import log_action

log = logging.getLogger(__name__)

router = Router(name="mods")


async def _target(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config, usage: str):
    target, _, error = await resolve_target(message, command.args or "", bot, db, cfg)
    if error or target is None:
        await reply_error(message, error, f"Réponds à un message, ou <code>{usage}</code>")
        return None
    return target


@router.message(Command("mod", "modo", "promote", prefix=PREFIXES, ignore_case=True), IsAdmin())
async def cmd_mod(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    target = await _target(message, command, bot, db, cfg, "/mod @pseudo")
    if target is None:
        return
    if target.id == bot.id:
        await whisper(message, "🤖 J'ai déjà un travail.")
        return
    if target.id in cfg.admin_ids:
        await whisper(message, f"👑 {target.mention} est déjà admin.")
        return
    if not await db.add_mod(target.id, message.from_user.id):
        await whisper(message, f"ℹ️ {target.mention} est déjà modo.")
        return

    await db.add_action("mod", target.id, message.from_user.id)
    await set_mod_commands(bot, cfg, target.id, True)
    log.info("%s nommé modo par %s", target.id, message.from_user.id)
    await message.reply(
        f"🛡 {target.mention} est modo.\n<i>Pour recevoir les alertes : ouvre une conversation avec moi et envoie /start.</i>"
    )
    await log_action("mod", target, message.from_user, bot, cfg)


@router.message(Command("unmod", "unmodo", "demod", "demote", prefix=PREFIXES, ignore_case=True), IsAdmin())
async def cmd_unmod(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Config) -> None:
    target = await _target(message, command, bot, db, cfg, "/unmod @pseudo")
    if target is None:
        return
    if not await db.remove_mod(target.id):
        await whisper(message, f"ℹ️ {target.mention} n'est pas modo.")
        return

    await db.add_action("unmod", target.id, message.from_user.id)
    await set_mod_commands(bot, cfg, target.id, False)
    log.info("%s n'est plus modo (par %s)", target.id, message.from_user.id)
    await message.reply(f"🛡 {target.mention} n'est plus modo.")
    await log_action("unmod", target, message.from_user, bot, cfg)
