"""Fabrique les fichiers .tgs et leurs planches de contrôle dans build/feur.

python tools/atelier/fabrique.py            (tout)
python tools/atelier/fabrique.py rire rage  (seulement ces scènes)
"""

import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import feur  # noqa: E402
import feur2  # noqa: E402
import memes  # noqa: E402
import memes2  # noqa: E402
import memes3  # noqa: E402
import objets  # noqa: E402
import rendu  # noqa: E402
from lottie import build, cadre, tgs  # noqa: E402

SORTIE = Path(__file__).resolve().parents[2] / "build" / "feur"
PERSONNAGES = {**feur.SCENES, **feur2.SCENES, **memes.SCENES, **memes2.SCENES, **memes3.SCENES}
SCENES = {**PERSONNAGES, **objets.OBJETS}


def fabrique(nom):
    calques, secondes, fixe = SCENES[nom]()
    fichier = SORTIE / f"{nom}.tgs"
    contenu = tgs(build(nom, cadre(calques), secondes, fixe))
    fichier.write_bytes(contenu)
    return nom, len(contenu), secondes


if __name__ == "__main__":
    SORTIE.mkdir(parents=True, exist_ok=True)
    noms, debut = sys.argv[1:] or list(SCENES), time.time()
    with ProcessPoolExecutor() as equipe:
        for nom, poids, secondes in equipe.map(fabrique, noms):
            print(f"{'❌' if poids > 64 * 1024 else '✅'} {nom:14} {poids / 1024:5.1f} Ko  {secondes} s")
    rendu.planche([SORTIE / f"{n}.tgs" for n in noms], SORTIE / "planche.png")
    print(f"{time.time() - debut:.1f} s")
