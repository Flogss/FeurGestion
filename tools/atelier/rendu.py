"""Planches de contrôle : ce que Telegram affichera vraiment, en grand, image par image et à la taille d'un message."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw
from rlottie_python import LottieAnimation

SOMBRE, CLAIR = (23, 33, 43, 255), (255, 255, 255, 255)


def images(tgs, numeros=None, taille=512):
    film = LottieAnimation.from_tgs(str(tgs))
    total = film.lottie_animation_get_totalframe() - 1
    vues = (film.render_pillow_frame(frame_num=n % total, width=taille, height=taille)
            for n in (range(total) if numeros is None else numeros))
    # rlottie multiplie déjà les couleurs par l'opacité : sans cette conversion, tout ce qui est transparent paraît gris
    return [Image.frombytes("RGBa", v.size, v.tobytes()).convert("RGBA") for v in vues]


def nombre(tgs):
    return LottieAnimation.from_tgs(str(tgs)).lottie_animation_get_totalframe() - 1


def planche(fichiers, sortie, poses=8, taille=150, fond=SOMBRE):
    """Une ligne par animation : `poses` instants, puis les tailles réelles d'un message sur fond sombre et clair."""
    petits = (64, 40, 24)
    largeur = poses * taille + 2 * (sum(petits) + 40)
    feuille = Image.new("RGBA", (largeur, len(fichiers) * taille), fond)
    trait = ImageDraw.Draw(feuille)
    trait.rectangle((poses * taille + sum(petits) + 40, 0, largeur, feuille.height), fill=CLAIR)
    for ligne, fichier in enumerate(fichiers):
        total = nombre(fichier)
        vues = images(fichier, [round(i * total / poses) for i in range(poses)])
        for i, vue in enumerate(vues):
            feuille.alpha_composite(vue.resize((taille, taille), Image.LANCZOS), (i * taille, ligne * taille))
        for cote in (0, 1):
            x = poses * taille + 10 + cote * (sum(petits) + 40)
            for t in petits:
                feuille.alpha_composite(vues[0].resize((t, t), Image.LANCZOS), (x, ligne * taille + (taille - t) // 2))
                x += t + 8
    feuille.convert("RGB").save(sortie)


if __name__ == "__main__":
    planche([Path(f) for f in sys.argv[2:]], sys.argv[1])
