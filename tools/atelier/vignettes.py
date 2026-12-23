"""La planche des personnages pour les images du bot (/profil) : un seul fichier, une case par personnage, dans l'ordre de univers.json.

Lancer : build/atelier/bin/python tools/atelier/vignettes.py
"""

import json

from catalogue import BUILD, ROOT
from PIL import Image
from rendu import images

COTE, COLONNES = 208, 7
SORTIE = ROOT / "feurbot" / "assets" / "personnages.webp"


def vignette(image: Image.Image) -> Image.Image:
    """Le dessin seul, sans ses marges, posé au sol et centré : tous ont la même présence, quelle que soit leur taille dans le sticker."""
    image = image.crop(image.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())
    image.thumbnail((COTE - 8, COTE - 8), Image.Resampling.LANCZOS)
    case = Image.new("RGBA", (COTE, COTE))
    case.alpha_composite(image, ((COTE - image.width) // 2, COTE - 4 - image.height))
    return case


if __name__ == "__main__":
    noms = [nom for nom in json.loads((ROOT / "feurbot" / "assets" / "univers.json").read_text())["creations"] if not nom.startswith("mega")]
    cases = [vignette(images(BUILD / "feur" / f"{nom}.tgs", [0], 640)[0]) for nom in noms]
    planche = Image.new("RGBA", (COLONNES * COTE, -(-len(cases) // COLONNES) * COTE))
    for i, case in enumerate(cases):
        planche.alpha_composite(case, (i % COLONNES * COTE, i // COLONNES * COTE))
    planche.save(SORTIE, quality=88, method=6)
    print(len(noms), "personnages,", planche.size, SORTIE.stat().st_size // 1024, "Ko")
