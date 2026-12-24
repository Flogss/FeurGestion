from aiogram import Dispatcher

from .config import Config
from .db import Database
from .handlers import (
    backup,
    collection,
    controle,
    emojis,
    enigme,
    erreurs,
    evenements,
    events,
    games,
    help,
    ia,
    imposteur,
    info,
    memoire,
    moderation,
    mods,
    music,
    notes,
    passive,
    proces,
    profil,
    raid,
    reglages,
    rendezvous,
    repliques,
    resume,
    tools,
    videur,
    welcome,
)
from .middlewares import GenuineButtons, GroupMiddleware, Usage


def build_dispatcher(cfg: Config, db: Database) -> Dispatcher:
    dp = Dispatcher(cfg=cfg, db=db)
    dp.message.outer_middleware(GroupMiddleware(db, cfg))
    dp.callback_query.outer_middleware(GenuineButtons())
    dp.message.middleware(Usage(db))
    dp.callback_query.middleware(Usage(db))
    # L'ordre compte : commandes d'abord, répliques aux non-admins ensuite, messages ordinaires en dernier
    dp.include_routers(
        erreurs.router,
        moderation.router,
        videur.router,
        raid.router,
        reglages.router,
        controle.router,
        repliques.router,
        info.router,
        tools.router,
        games.router,
        enigme.router,
        proces.router,
        imposteur.router,
        profil.router,
        collection.router,
        evenements.router,
        ia.router,
        resume.router,
        rendezvous.router,
        memoire.router,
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
