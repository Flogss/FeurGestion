"""/imposteur : tout le monde reçoit le même mot, sauf une personne qui en a un voisin, et qui ne le sait pas.

Chacun donne à son tour un indice d'un seul mot, puis on vote. Un seul message du bot à la fois : il descend avec la partie.
La partie vit en mémoire : un redémarrage l'annule.
"""

import asyncio
import logging
import random
from collections import Counter
from dataclasses import dataclass, field
from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import Database
from ..filters import IsMember
from ..targets import Target
from ..univers import duo, emoji, fold
from ..utils import PREFIXES, background, drop, edit, mention, react, shorten, whisper
from .games import closed
from .recompenses import gift, progress

log = logging.getLogger(__name__)

router = Router(name="imposteur")

FEWEST, MOST = 3, 10
LOBBY, TURN, BALLOT = 300, 90, 90  # secondes
PAID_GAMES = 3  # parties payées par jour et par personne
WORDS = [
    ("Coiffeur", "Barbier"), ("Kebab", "Tacos"), ("Pizza", "Burger"), ("Croissant", "Chocolatine"), ("Raclette", "Fondue"), ("Netflix", "YouTube"),
    ("TikTok", "Instagram"), ("Discord", "Telegram"), ("Chat", "Chien"), ("Lion", "Tigre"), ("Piscine", "Plage"), ("Ski", "Luge"),
    ("Mariage", "Enterrement"), ("Dentiste", "Médecin"), ("Police", "Pompiers"), ("École", "Prison"), ("Prof", "Surveillant"), ("Bus", "Métro"),
    ("Train", "Avion"), ("Vélo", "Trottinette"), ("Uber", "Taxi"), ("Café", "Thé"), ("Noël", "Anniversaire"), ("Batman", "Spider-Man"),
    ("Mario", "Sonic"), ("Fortnite", "Minecraft"), ("Harry Potter", "Gandalf"), ("Vampire", "Zombie"), ("Fantôme", "Démon"), ("Pirate", "Viking"),
    ("Football", "Rugby"), ("Tennis", "Ping-pong"), ("Boxe", "Catch"), ("Guitare", "Piano"), ("Rap", "Rock"), ("Concert", "Boîte de nuit"),
    ("Cinéma", "Théâtre"), ("Lune", "Soleil"), ("Pluie", "Neige"), ("Canapé", "Lit"), ("Douche", "Bain"), ("Chaussette", "Gant"),
    ("Casquette", "Bonnet"), ("Moustache", "Barbe"), ("Crocs", "Claquettes"), ("Ketchup", "Mayonnaise"), ("Nutella", "Confiture"),
    ("Frites", "Chips"), ("Glace", "Yaourt"), ("Citron", "Orange"), ("Oignon", "Ail"), ("Araignée", "Cafard"), ("Moustique", "Guêpe"),
    ("Pigeon", "Mouette"), ("Requin", "Dauphin"), ("Licorne", "Dragon"), ("Réveil", "Klaxon"), ("Lundi", "Dimanche"), ("Impôts", "Amende"),
    ("Mot de passe", "Code PIN"), ("Appel", "Vocal"), ("Ex", "Crush"), ("Belle-mère", "Voisin"), ("Sieste", "Nuit blanche"), ("Régime", "Sport"),
    ("Parapluie", "Parasol"), ("Ascenseur", "Escalier"), ("Horoscope", "Météo"), ("Tatouage", "Cicatrice"), ("Barbecue", "Pique-nique"),
]


@dataclass
class Game:
    players: dict[int, str]  # identifiant -> prénom ; le premier a ouvert la partie
    board: Message | None = None
    words: dict[int, str] = field(default_factory=dict)
    impostor: int = 0
    turn: int = 0  # à qui de parler ; 0 : on n'attend aucun indice
    voting: bool = False
    clues: dict[int, list[str]] = field(default_factory=dict)
    votes: dict[int, int] = field(default_factory=dict)
    step: asyncio.Event = field(default_factory=asyncio.Event)  # ce qu'on attendait est arrivé

    async def wait(self, seconds: float) -> None:
        try:
            await asyncio.wait_for(self.step.wait(), seconds)
        except TimeoutError:
            pass


_games: dict[int, Game] = {}  # conversation -> partie en cours


def _rows(buttons: list[InlineKeyboardButton]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[buttons[i : i + 2] for i in range(0, len(buttons), 2)])


def _button(text: str, data: str, **style) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=f"imp:{data}", **style)


MY_WORD = _button("Mon mot", "mot", style="success")


def _lobby(game: Game) -> tuple[str, InlineKeyboardMarkup]:
    text = (
        f"{emoji('mytho')} <b>L'imposteur</b>\nTout le monde reçoit le même mot, sauf une personne. Elle ne le sait pas.\n"
        f"Un indice d'un mot chacun, puis on vote.\n\nIls jouent : {', '.join(escape(name) for name in game.players.values())}\n"
        f"<i>Départ dans {LOBBY // 60} min, à partir de {FEWEST} joueurs.</i>"
    )
    return text, _rows([_button(f"Je joue · {len(game.players)}", "joue", style="success"), _button("Lancer", "lance")])


def _said(game: Game) -> str:
    return "\n".join(f"{escape(name)} : <b>{escape(', '.join(game.clues[player]) or '…')}</b>" for player, name in game.players.items())


async def _show(game: Game, bot: Bot, cfg: Config, text: str, markup: InlineKeyboardMarkup | None = None) -> None:
    """Le message de la partie redescend en bas de la conversation ; l'ancien disparaît."""
    old, game.board = game.board, await bot.send_message(cfg.chat_id, text, reply_markup=markup)
    if old:
        await drop(old)


@router.message(Command("imposteur", "undercover", prefix=PREFIXES, ignore_case=True), IsMember())
async def cmd_impostor(message: Message, bot: Bot, db: Database, cfg: Config) -> None:
    if await closed(message, db):
        return
    if message.chat.id in _games:
        await whisper(message, "Une partie est déjà en cours.")
        return
    game = _games[message.chat.id] = Game({message.from_user.id: message.from_user.first_name})
    background(_play(game, bot, db, cfg))


async def _play(game: Game, bot: Bot, db: Database, cfg: Config) -> None:
    try:
        await _show(game, bot, cfg, *_lobby(game))
        await game.wait(LOBBY)
        if len(game.players) < FEWEST:
            await _show(game, bot, cfg, f"{emoji('rateau')} Pas assez de monde pour trouver un imposteur. Une autre fois.")
            return
        _deal(game)
        await _turns(game, bot, cfg)
        await _ballot(game, bot, cfg)
        await _reveal(game, bot, db, cfg)
    finally:
        _games.pop(cfg.chat_id, None)


def _deal(game: Game) -> None:
    order = random.sample(list(game.players), len(game.players))
    game.players = {player: game.players[player] for player in order}
    common, odd = random.sample(random.choice(WORDS), 2)
    game.impostor = random.choice(order)
    game.words = {player: odd if player == game.impostor else common for player in order}
    game.clues = {player: [] for player in order}


async def _turns(game: Game, bot: Bot, cfg: Config) -> None:
    """Deux tours de table, un seul au-delà de cinq joueurs. Celui qui a laissé passer son tour n'est plus attendu."""
    asleep = set()
    for _ in range(2 if len(game.players) <= 5 else 1):
        for player, name in game.players.items():
            if player in asleep:
                continue
            game.step.clear()
            game.turn = player
            await _show(
                game, bot, cfg,
                f"À toi, {mention(player, name)}. <b>Un seul mot</b> qui fait penser au tien, sans le dire.\n\n{_said(game)}", _rows([MY_WORD]),
            )
            await game.wait(TURN)
            if game.turn:
                game.turn = 0
                asleep.add(player)


async def on_clue(message: Message, text: str) -> bool:
    """Le message de celui dont c'est le tour. True s'il a été pris (ou refusé) comme indice."""
    game, player = _games.get(message.chat.id), message.from_user.id
    if game is None or game.turn != player:
        return False
    clue, mine = text.strip(' .,!?…"«»'), fold(game.words[player])
    said = {fold(word) for clues in game.clues.values() for word in clues}
    if len(clue.split()) != 1 or len(clue) > 30:
        await whisper(message, "Un seul mot, c'est ton indice.")
    elif fold(clue) in mine or mine in fold(clue):
        await drop(message)
        await whisper(message, "Ça, c'est ton mot. Trouve autre chose, vite.")
    elif fold(clue) in said:
        await whisper(message, "Déjà dit. Trouve autre chose.")
    else:
        game.turn = 0
        game.clues[player].append(clue)
        game.step.set()
        await react(message, "👌")
    return True


def playing(chat_id: int) -> bool:
    return chat_id in _games


def _booth(game: Game) -> tuple[str, InlineKeyboardMarkup]:
    text = (
        f"{emoji('juge')} <b>Qui est l'imposteur ?</b>\n\n{_said(game)}\n\n"
        f"<i>{len(game.votes)} vote{'s' if len(game.votes) > 1 else ''} sur {len(game.players)}. Personne ne voit le tien.</i>"
    )
    return text, _rows([*(_button(shorten(name, 24), f"vote:{player}") for player, name in game.players.items()), MY_WORD])


async def _ballot(game: Game, bot: Bot, cfg: Config) -> None:
    game.step.clear()
    game.voting = True
    await _show(game, bot, cfg, *_booth(game))
    await game.wait(BALLOT)
    game.voting = False


async def _reveal(game: Game, bot: Bot, db: Database, cfg: Config) -> None:
    votes = Counter(game.votes.values())
    against = votes.pop(game.impostor, 0)
    caught = against > max(votes.values(), default=0)
    liar = mention(game.impostor, game.players[game.impostor])
    common = next(word for player, word in game.words.items() if player != game.impostor)
    lines = duo(f"C'était {liar} ou quoi ?", f"Feur. Et oui : {against} voix, c'est plié." if caught else "Feur. Et oui. Vous n'avez rien vu.")
    await _show(
        game, bot, cfg,
        f"{lines}\n\nSon mot : <b>{game.words[game.impostor]}</b>\nLe vôtre : <b>{common}</b>\n\n"
        + ("Les autres gagnent <b>5 points</b>." if caught else "L'imposteur gagne <b>10 points</b> et un personnage."),
    )
    log.info("Imposteur : %s joueurs, %s", len(game.players), "démasqué" if caught else "passé inaperçu")
    await db.count_use("partie:imposteur")
    for player, name in game.players.items():
        won = (player == game.impostor) != caught
        if not won or not game.clues[player]:  # n'avoir rien dit de la partie ne rapporte rien
            continue
        paid = await db.bump(player, "partie") <= PAID_GAMES
        if paid:
            await db.add_points(player, 5 if caught else 10)
        if player == game.impostor:
            await db.bump(player, "imposteur")
            if paid:
                await gift(player, "Personne ne t'a vu.", bot, db, cfg)
        await progress(Target(player, name), bot, db, cfg)


@router.callback_query(F.data.startswith("imp:"))
async def on_impostor(callback: CallbackQuery, bot: Bot) -> None:
    game, user = _games.get(callback.message.chat.id), callback.from_user
    _, choice, *rest = callback.data.split(":")
    if game is None or game.board is None or game.board.message_id != callback.message.message_id:
        await callback.answer("Cette partie est finie.")
        return
    if choice == "joue":
        if user.id in game.players:
            await callback.answer("Tu y es déjà.")
            return
        if game.words or len(game.players) >= MOST:
            await callback.answer("C'est complet.")
            return
        game.players[user.id] = user.first_name
        if len(game.players) >= MOST:
            game.step.set()  # avant toute attente, comme « Lancer » : plus tard, ce serait le tour du premier joueur qui sauterait
        await callback.answer("Tu joues. Reste dans le coin.")
        if not game.words:
            await edit(callback, *_lobby(game))
        return
    if user.id not in game.players:
        await callback.answer("Tu ne joues pas dans cette partie.", show_alert=True)
        return
    if choice == "lance":
        if game.words:
            await callback.answer()  # double appui : c'est déjà parti
        elif len(game.players) < FEWEST:
            await callback.answer(f"Il faut être {FEWEST}. Appelle du monde.", show_alert=True)
        elif user.id != next(iter(game.players)):
            await callback.answer("C'est à la personne qui a ouvert la partie de lancer.")
        else:
            game.step.set()
            await callback.answer()
    elif choice == "mot":
        await callback.answer(f"Ton mot : {game.words[user.id]}\n\nGarde-le pour toi.", show_alert=True)
    elif choice == "vote" and game.voting:
        chosen = int(rest[0])
        if chosen == user.id:
            await callback.answer("Voter contre soi-même, c'est noble. Mais non.")
            return
        first = user.id not in game.votes
        game.votes[user.id] = chosen
        await callback.answer(f"Noté : {game.players[chosen]}")
        if len(game.votes) == len(game.players):
            game.step.set()
        elif first:
            await edit(callback, *_booth(game))
