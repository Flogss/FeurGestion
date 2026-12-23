"""Contrôle chaque .tgs contre les règles de Telegram : https://core.telegram.org/stickers/animation-requirements

python tools/atelier/verifie.py dossier [dossier…]   (sort en erreur au premier fichier refusable)
"""

import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rendu import images, nombre  # noqa: E402

INTERDITS = {"gs": "contour en dégradé", "rp": "répéteur", "mm": "fusion de tracés", "sr": "étoile paramétrique"}


def types(formes):
    for f in formes:
        yield f["ty"]
        yield from types(f.get("it", []))


def controle(fichier):
    """Liste des problèmes, vide si tout va bien."""
    brut = fichier.read_bytes()
    scene, soucis = json.loads(gzip.decompress(brut)), []
    if len(brut) > 64 * 1024:
        soucis.append(f"{len(brut) / 1024:.1f} Ko, 64 au plus")
    if (scene["w"], scene["h"]) != (512, 512):
        soucis.append("pas en 512 × 512")
    if scene["fr"] != 60 or scene["op"] - scene["ip"] > 180:
        soucis.append(f"{scene['fr']} images par seconde, {scene['op'] - scene['ip']} images")
    if scene.get("assets") or scene.get("tgs") != 1:
        soucis.append("image intégrée ou marque « tgs » absente")
    for calque in scene["layers"]:
        if calque["ty"] != 4 or calque.get("ddd") or calque.get("hasMask") or calque.get("ef") or calque.get("ao") or calque.get("tm") or calque.get("sr", 1) != 1:
            soucis.append(f"calque interdit : {calque['nm']}")
        soucis += [INTERDITS[t] for t in set(types(calque["shapes"])) & set(INTERDITS)]
    if '"x":"' in json.dumps(scene, separators=(",", ":")):
        soucis.append("expression")
    # Rien ne doit toucher le bord (les cases du Mega FEUR, elles, se touchent exprès), et la boucle doit se refermer
    total = nombre(fichier)
    vues = [np.asarray(v).astype(int) for v in images(fichier, [*range(0, total, 6), total - 1], 128)]
    if not fichier.stem[1:].isdigit():
        if max(v[..., 3][[0, -1]].max() for v in vues) > 60 or max(v[..., 3][:, [0, -1]].max() for v in vues) > 60:
            soucis.append("un objet sort du cadre")
    if not any(v[..., 3].any() for v in vues):
        soucis.append("image vide")
    pas = max(abs(a - b).mean() for a, b in zip(vues, vues[1:-1]))
    if abs(vues[-1] - vues[0]).mean() > max(pas, 1.5):
        soucis.append("la boucle saute")
    return soucis


if __name__ == "__main__":
    fichiers = [f for d in sys.argv[1:] for f in sorted(Path(d).glob("*.tgs"))]
    with ProcessPoolExecutor() as equipe:
        bilan = {f: s for f, s in zip(fichiers, equipe.map(controle, fichiers)) if s}
    for f, s in bilan.items():
        print("❌", f.stem, "—", ", ".join(s))
    print(f"{len(fichiers) - len(bilan)} fichiers conformes sur {len(fichiers)}")
    sys.exit(bool(bilan))
