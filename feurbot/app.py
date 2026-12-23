from aiogram import Dispatcher

from .config import Config
from .db import Database
from .handlers import (
    backup,
    emojis,
    events,
    games,
    help,
    ia,
    info,
    moderation,
    mods,
    music,
    notes,
    passive,
    profil,
    reglages,
    resume,
    tools,
    videur,
    welcome,
)
from .middlewares import GenuineButtons, GroupMiddleware


def build_dispatcher(cfg: Config, db: Database) -> Dispatcher:
    dp = Dispatcher(cfg=cfg, db=db)
    dp.message.outer_middleware(GroupMiddleware(db, cfg))
    dp.callback_query.outer_middleware(GenuineButtons())
    # L'ordre compte : commandes d'abord, répliques aux non-admins ensuite, messages ordinaires en dernier
    dp.include_routers(
        moderation.router,
        videur.router,
        reglages.router,
        info.router,
        tools.router,
        games.router,
        profil.router,
        ia.router,
        resume.router,
        emojis.router,
        music.router,
        notes.router,
        welcome.router,
        mods.router,
        backup.router,
        help.router,
        events.router,
        passive.router,
    )
    return dp
