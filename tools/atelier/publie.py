"""Publie l'univers FEUR sur Telegram, puis note tous les identifiants dans feurbot/assets/univers.json.

    .venv/bin/python tools/atelier/publie.py                                                  (montre ce qui partirait)
    railway run --service FeurGestion -- .venv/bin/python tools/atelier/publie.py --publier   (publie)
    railway run --service FeurGestion -- .venv/bin/python tools/atelier/publie.py --profil    (photo, puis vidéo de profil du bot)

Relançable sans risque : un pack en ligne n'est jamais refait, seules les créations ajoutées à la fin du catalogue partent.
Les deux premiers packs (feurbot et grandfeur, icônes fixes) restent en ligne : ce script n'y touche pas.
"""

import asyncio
import hashlib
import json
import os
import sys
from pathlib import Path

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import FSInputFile, InputProfilePhotoAnimated, InputProfilePhotoStatic, InputSticker

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalogue import ACTEURS, BUILD, FAMILLES, LETTRES, MEGA, OBJETS, PERSOS, ROOT, verifie  # noqa: E402

UNIVERS = ROOT / "feurbot" / "assets" / "univers.json"
FILM = BUILD / "mega" / "mega-feur-720.mp4"
ENVOIS = BUILD / "envois.json"  # fichier déjà reçu par Telegram -> son identifiant
PROFIL = BUILD / "profil"
CASES = [f"{rang}{colonne}" for rang in range(6) for colonne in range(8)]


def packs():
    """clé -> (nom court, titre, type, [(création, fichier, format, emojis, mots-clés)]), dans l'ordre d'envoi."""
    perso = {nom: (nom, BUILD / "feur" / f"{nom}.tgs", "animated", emojis.split(), mots.split()) for nom, (_, emojis, mots, _) in PERSOS.items()}
    mega = {nom: (nom, BUILD / "mega" / fichier, forme, MEGA[nom][1].split(), MEGA[nom][2].split())
            for nom, fichier, forme in (("mega", "mega-sticker.webm", "video"), ("megafixe", "mega-sticker.webp", "static"))}
    return {
        "persos": ("feur", "FEUR : les personnages", "custom_emoji", list(perso.values())),
        "objets": ("objetsfeur", "FEUR : les objets vivants", "custom_emoji", [
            *((nom, BUILD / "feur" / f"{nom}.tgs", "animated", [emoji], [nom]) for nom, emoji in OBJETS.items()),
            *((nom, BUILD / "feur" / f"{nom}.tgs", "animated", ["🔥"], ["lettre", lettre]) for nom, lettre in LETTRES.items()),
            ("vide", BUILD / "mega" / "vide.png", "static", ["⬛"], ["vide"]),
        ]),
        "mega": ("megafeur", "MEGA FEUR animé", "custom_emoji", [(c, BUILD / "mega" / f"m{c}.tgs", "animated", ["🟥"], []) for c in CASES]),
        "megafixe": ("megafixe", "MEGA FEUR fixe", "custom_emoji", [(c, BUILD / "mega" / f"m{c}.png", "static", ["🟥"], []) for c in CASES]),
        "stickers": ("stickersfeur", "FEUR : les stickers", "regular", [perso.pop("feur"), *mega.values(), *perso.values()]),
    }


async def insiste(appel):
    """Telegram demande parfois d'attendre entre deux envois."""
    while True:
        try:
            return await appel()
        except TelegramRetryAfter as exc:
            print(f"   Telegram demande {exc.retry_after} s de pause", flush=True)
            await asyncio.sleep(exc.retry_after + 1)


async def publie(bot, proprietaire):
    # Telegram n'accepte que 10 fichiers toutes les 5 minutes : chaque envoi réussi est noté, une relance reprend où ça s'est arrêté
    file_ids = json.loads(ENVOIS.read_text()) if ENVOIS.exists() else {}

    async def sticker(creation):
        """Envoie le fichier seul (quarante dans une même demande, Telegram les refuse), puis le décrit."""
        _, fichier, forme, emojis, mots = creation
        cle = f"{fichier.relative_to(BUILD)}:{hashlib.sha1(fichier.read_bytes()).hexdigest()}"
        if cle not in file_ids:
            recu = await insiste(lambda: bot.upload_sticker_file(proprietaire, FSInputFile(fichier), forme))
            file_ids[cle] = recu.file_id
            ENVOIS.write_text(json.dumps(file_ids, indent=1))
            print(f"   {len(file_ids)} fichiers envoyés", flush=True)
        return InputSticker(sticker=file_ids[cle], format=forme, emoji_list=emojis, keywords=mots or None)

    en_ligne, liens = {}, {}
    for cle, (court, titre, genre, creations) in packs().items():
        nom = f"{court}_by_{(await bot.me()).username}"
        try:
            deja = len((await bot.get_sticker_set(nom)).stickers)
        except TelegramBadRequest:
            deja = min(50, len(creations))  # création : 50 au plus d'un coup, le reste s'ajoute ensuite
            prets = [await sticker(c) for c in creations[:deja]]
            await insiste(lambda: bot.create_new_sticker_set(proprietaire, nom, titre, prets, sticker_type=genre))
        for creation in creations[deja:]:
            pret = await sticker(creation)
            await insiste(lambda: bot.add_sticker_to_set(proprietaire, nom, pret))
        recus = (await bot.get_sticker_set(nom)).stickers
        assert len(recus) == len(creations), f"{nom} : {len(recus)} en ligne pour {len(creations)} dans le catalogue"
        en_ligne[cle] = dict(zip((c[0] for c in creations), recus))
        liens[cle] = f"https://t.me/{'addstickers' if genre == 'regular' else 'addemoji'}/{nom}"
        print(f"{liens[cle]} : {len(recus)}", flush=True)

    ancien = json.loads(UNIVERS.read_text()) if UNIVERS.exists() else {}
    film = ancien.get("film")
    if not film:
        envoi = await insiste(lambda: bot.send_animation(proprietaire, FSInputFile(FILM), width=1280, height=720, duration=6))
        film = envoi.animation.file_id
    persos, objets, stickers = en_ligne["persos"], en_ligne["objets"], en_ligne["stickers"]

    def rangees(cle):
        ids = [s.custom_emoji_id for s in en_ligne[cle].values()]
        return [ids[n:n + 8] for n in range(0, len(ids), 8)]

    UNIVERS.write_text(json.dumps({
        "packs": liens,
        "icones": {**{emoji: objets[nom].custom_emoji_id for nom, emoji in OBJETS.items()},
                   **{emoji: persos[nom].custom_emoji_id for emoji, nom in ACTEURS.items()}},
        "lettres": [objets[nom].custom_emoji_id for nom in LETTRES],
        "mega": rangees("mega"), "megafixe": rangees("megafixe"), "vide": objets["vide"].custom_emoji_id, "film": film,
        "familles": {cle: {"titre": titre, "visage": visage, "noms": noms.split()} for cle, (titre, visage, noms) in FAMILLES.items()},
        "creations": {nom: {"titre": titre, "emojis": emojis, "mots": mots, "lot": lot, "sticker": stickers[nom].file_id,
                            "emoji": persos[nom].custom_emoji_id if nom in persos else None}
                      for nom, (titre, emojis, mots, lot) in {**PERSOS, **MEGA}.items()},
    }, ensure_ascii=False, indent=1) + "\n")
    print("Identifiants notés dans", UNIVERS.relative_to(ROOT))


async def profil(bot):
    """La photo, puis la vidéo par-dessus. La photo d'avant est gardée dans build/profil/ancienne.jpg."""
    moi, ancienne = (await bot.me()).id, PROFIL / "ancienne.jpg"
    photos = (await bot.get_user_profile_photos(moi)).photos
    if photos and not ancienne.exists():
        await bot.download(photos[0][-1], ancienne)
    await bot.set_my_profile_photo(InputProfilePhotoStatic(photo=FSInputFile(PROFIL / "profil.jpg")))
    await bot.set_my_profile_photo(InputProfilePhotoAnimated(animation=FSInputFile(PROFIL / "profil.mp4")))
    print("Photos de profil en ligne :", (await bot.get_user_profile_photos(moi)).total_count)


async def main():
    verifie()
    for court, titre, genre, creations in packs().values():
        manquants = [str(c[1]) for c in creations if not c[1].exists()]
        assert not manquants, f"à fabriquer d'abord : {manquants}"
        poids = sum(c[1].stat().st_size for c in creations) // 1024
        print(f"{titre} ({court}, {genre}) : {len(creations)} créations, {poids} Ko")
    assert FILM.exists(), f"film à fabriquer d'abord : {FILM}"
    if {"--publier", "--profil"} & set(sys.argv):
        async with Bot(os.environ["BOT_TOKEN"], session=AiohttpSession(timeout=300)) as bot:
            if "--publier" in sys.argv:
                await publie(bot, int(os.environ["ADMIN_IDS"].split(",")[0]))
            if "--profil" in sys.argv:
                await profil(bot)


if __name__ == "__main__":
    asyncio.run(main())
