"""La photo et la vidéo de profil du bot : FEUR sur le fond du site, puis la blague entière en six secondes.

python tools/atelier/profil.py            photo (JPG) et vidéo (MP4) dans build/profil
python tools/atelier/profil.py 0 1.6 2.9  seulement ces instants, en images de contrôle (/tmp/profil.png)

Telegram recadre en rond : tout ce qui compte tient dans le cercle. Vidéo : carrée, 800 × 800, sans son.
"""

import json
import math
import random
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import skia
from rlottie_python import LottieAnimation

sys.path.insert(0, str(Path(__file__).resolve().parent))

from effets import cligne, mot, peigne, scintille  # noqa: E402
from foule import NOIR, SANG, couleur, radial  # noqa: E402
from lottie import TAU, D, G, Grad, P, build, ell, follow, keys, osc  # noqa: E402
from rig import BLEU, accroche, bouche, cheveux, corps, dents_lapin, plie, pose, quoi, sourcils, yeux, yeux_quoi  # noqa: E402

SORTIE = Path(__file__).resolve().parents[2] / "build" / "profil"
S, IPS, COTE = 6.0, 30, 800
QUESTION, CRI, FIN = 0.95, 2.70, 4.35  # secondes : QUOI arrive, FEUR répond, le mot s'en va
NUIT = BLEU["encre"]


def s(t, *pas):
    """`keys`, mais avec des instants en secondes."""
    return keys(t, *((instant / S, *reste) for instant, *reste in pas))


def secousse(t):
    """Le tremblement du cri, qui s'éteint."""
    a = t * S - CRI
    return math.exp(-a * 3.2) * math.sin(a * 58) if a > 0 else 0


def feur():
    """Fier de lui, une oreille pour la question, un sourire en coin, et la réponse à pleins poumons."""
    crie = lambda t: s(t, (0, 0), (2.62, 0), (2.74, 1, "back"), (4.0, 0.92), (4.4, 0), (6, 0))
    tenu = lambda t: crie(t) * (1 + 0.05 * osc(t, 46))
    malin = lambda t: s(t, (0, 1), (1.0, 1), (1.18, 0.1), (1.95, 0.1), (2.2, 0.62), (2.6, 0.7), (2.7, 1), (6, 1))
    b = lambda t: 0.03 * osc(t, 2) + 0.03 * secousse(t) + s(t, (0, 0), (0.95, 0), (1.25, 0.13, "back"), (2.0, 0.13), (2.62, 0.2, "in"), (2.76, -0.1, "back"), (3.2, 0), (6, 0))
    tangue = follow(lambda t: 42 * b(t), S, 2.2, 0.3)
    force = follow(lambda t: s(t, (0, 1), (2.2, 1), (2.6, 0.74), (2.72, 1.75, "out"), (3.1, 1.36), (4.2, 1.28), (4.7, 1), (6, 1)), S, 3.2, 0.26)
    ouvert = lambda t: min(cligne(t, 0.5 / S, d=0.018), s(t, (0, 0.88), (1.0, 0.88), (1.2, 1), (1.95, 1), (2.15, 0.52), (2.6, 0.46), (2.72, 1, "out"), (4.3, 1), (4.7, 0.88), (6, 0.88)))
    clin = lambda t: min(ouvert(t), s(t, (0, 1), (5.02, 1), (5.12, 0), (5.42, 0), (5.54, 1), (6, 1)))
    regard = lambda t: s(t, (0, (5, 3)), (0.98, (5, 3)), (1.16, (-17, 19)), (1.9, (-17, 19)), (2.12, (4, 4)), (2.6, (4, 4)), (2.72, (0, -4)), (4.3, (0, -4)), (4.6, (5, 3)), (6, (5, 3)))
    visage = accroche(
        yeux(regard=regard, ouvert=ouvert, ouvert2=clin, pente=lambda t: 0.12 - 0.12 * crie(t), pupille=lambda t: 1 - 0.14 * crie(t)),
        sourcils(
            r=lambda t: s(t, (0, 9), (1.0, 9), (1.2, -10), (1.95, -10), (2.2, 15), (2.6, 17), (2.74, -12), (4.3, -12), (4.7, 9), (6, 9)),
            dy=lambda t: s(t, (0, 0), (1.0, 0), (1.2, -8), (1.95, -8), (2.2, 5), (2.6, 7), (2.74, -20, "back"), (4.3, -18), (4.7, 0), (6, 0)),
            r2=lambda t: s(t, (0, -12), (5.02, -12), (5.12, 6), (5.42, 6), (5.6, -12), (6, -12)),
            dy2=lambda t: s(t, (0, -12), (1.0, -12), (1.2, -24, "back"), (4.3, -20), (4.7, -12), (5.02, -12), (5.12, 10), (5.42, 10), (5.6, -12), (6, -12))),
        G(bouche(x=0, y=0, w=lambda t: 40 + 30 * malin(t) + 14 * tenu(t), sourire=lambda t: 14 - 6 * crie(t), ouvre=lambda t: 8 + 38 * malin(t) + 62 * tenu(t),
                 biais=lambda t: 9 * (1 - crie(t)) + 5 * (1 - malin(t)), dents=lambda t: 0.36 - 0.12 * crie(t)), p=lambda t: (6, 62 - 22 * crie(t))),
        y=0, b=b)
    return pose(
        cheveux(p=lambda t: plie(0, -118, b(t)), r=tangue, force=force, tours=8, vent=1.1),
        accroche(G(peigne(), p=lambda t: (78, -188 - 40 * (force(t) - 1)), r=lambda t: 62 + 1.2 * tangue(t), s=0.62), y=0, b=b),
        corps(b=b), visage,
        x=262, y=427,
        dx=lambda t: 5 * secousse(t) + s(t, (0, 0), (0.95, 0), (1.25, 42, "back"), (2.6, 46), (2.74, 0, "back"), (6, 0)),
        dy=lambda t: s(t, (0, 0), (2.62, 0), (2.76, -84, "back"), (4.05, -82), (4.55, 0, "back"), (6, 0)),
        s=lambda t: s(t, (0, 0.92), (2.62, 0.92), (2.76, 0.86, "back"), (4.05, 0.86), (4.55, 0.92, "back"), (6, 0.92)),
        ecrase=lambda t: 0.012 * osc(t, 4) + s(t, (0, 0), (0.95, 0), (1.12, 0.05), (1.35, 0), (2.2, 0), (2.6, 0.15), (2.73, -0.15, "out"), (2.95, 0.05), (3.15, 0), (4.4, 0), (4.6, 0.07), (4.85, 0), (6, 0)))


def curieux():
    """QUOI passe la tête, pose sa question, et regrette aussitôt."""
    monte = lambda t: s(t, (0, 0), (QUESTION, 0), (QUESTION + 0.3, 1, "back"), (6, 1))
    touche = lambda t: s(t, (0, 0), (CRI - 0.02, 0), (CRI + 0.05, 1), (6, 1))
    penche = lambda t: s(t, (0, 0), (1.1, 0), (1.4, 1, "back"), (1.9, 1), (2.15, -0.7, "io"), (6, -0.7))
    parle = lambda t: abs(osc(t, 14)) if 1.15 < t * S < 1.75 else 0
    part = lambda t: s(t, (0, 0), (CRI, 0), (CRI + 0.6, 1, "out"), (6, 1))
    croix = [P(D(f"M{60 * c - 26} -40L{60 * c + 26} 6"), D(f"M{60 * c + 26} -40L{60 * c - 26} 6"), line=NUIT, w=16) for c in (-1, 1)]
    calme = G(
        yeux_quoi(ouvert=lambda t: cligne(t, 2.0 / S, d=0.018), regard=lambda t: (13, -12), pupille=0.86),
        sourcils(BLEU, ecart=66, y=-94, r=-10, r2=-24, dy=-6, dy2=-20, s=0.85),
        P(ell(-112, 40, 24, 14), ell(112, 40, 24, 14), fill="#ffb3c4", o=0.8),
        bouche(BLEU, x=0, y=56, w=lambda t: 34 + 6 * parle(t), sourire=6, ouvre=lambda t: 12 + 34 * parle(t), dents=0, croc=0), dents_lapin(0, 58, 0.62),
        o=lambda t: 1 - touche(t))
    sonne = G(*croix, bouche(BLEU, x=0, y=44, w=46, sourire=-10, ouvre=66, dents=0, langue=0.55, croc=0), dents_lapin(0, 44, 0.75), o=touche)
    tete = G(
        quoi(calme, sonne, b=lambda t: 0.12 * penche(t), tours=6),
        p=lambda t: (126 - 260 * part(t), 418 + 190 * (1 - monte(t)) + 60 * part(t)), r=lambda t: 8 + 7 * penche(t) - 430 * part(t), s=0.42)
    lettres = lambda i, x: {"s": lambda t: max(0.001, s(t, (0, 0), (1.12 + 0.06 * i, 0), (1.32 + 0.06 * i, 1, "back"), (CRI - 0.06, 1), (CRI + 0.02, 0, "in"), (6, 0))), "r": lambda t: 4 * osc(t, 6, 0.12 * i)}
    question = G(mot("QUOI ?", 118, fill=Grad(0, -86, 0, 0, (0, "#ffffff"), (1, "#a9d3ff")), line=NUIT, w=34, bouge=lettres), p=lambda t: (118, 326 + 4 * osc(t, 4)), r=-7, s=0.43)
    return G(tete, question, o=lambda t: 0 if t * S > CRI + 0.62 or t * S < QUESTION else 1)


def reponse():
    """F, E, U, R : une lettre par secousse, en arc le long du cercle."""
    rayon, or_ = 172, Grad(0, -134, 0, 0, (0, "#fffbe0"), (0.45, "#ffd23c"), (1, "#ff7a1a"))
    kids = []
    for i, (c, angle) in enumerate(zip("FEUR", (-50, -17, 17, 50))):
        t0, a = CRI + 0.07 * i, math.radians(angle)
        taille = lambda t, t0=t0, i=i: max(0.001, s(t, (0, 0), (t0, 0), (t0 + 0.16, 1.25, "out"), (t0 + 0.34, 1), (FIN + 0.05 * i, 1), (FIN + 0.24 + 0.05 * i, 0, "in"), (6, 0)) * (1 + 0.03 * osc(t, 12, 0.2 * i)))
        depart = lambda t, t0=t0: s(t, (0, 0), (t0, 0), (t0 + 0.2, 1, "back"), (6, 1))
        kids.append(G(G(mot(c, 170, fill=or_, line="#3b0716", w=38), p=(0, 60)),
                      p=lambda t, a=a, d=depart: (256 + rayon * math.sin(a) * d(t), 300 + (rayon * math.cos(a) - 38) * d(t)),
                      r=lambda t, angle=angle, i=i: -angle * 0.62 + 5 * osc(t, 6, 0.21 * i), s=taille))
    return kids


def ondes():
    """Les anneaux de choc du cri."""
    def anneau(retard, teinte, w):
        age = lambda t: min(1, max(0, (t * S - CRI - retard) / 0.7))
        return G(P(ell(0, 0, 100), line=teinte, w=w), p=(262, 300), s=lambda t: 0.3 + 3.2 * (1 - (1 - age(t)) ** 3), o=lambda t: 0.9 * (1 - age(t)) ** 1.5 if 0 < age(t) < 1 else 0)
    return [anneau(0, "#ffe25a", 22), anneau(0.12, "#ff7a7a", 13)]


def scene():
    dent = scintille(203, 372, 5.16 / S, 0.5 / S, 46)
    return build("profil", [[*ondes(), feur(), dent, curieux(), *reponse()]], S, limite=S)


# ---------------------------------------------------------------- Fond, assemblage


def fond(toile, t, cote):
    """Noir, halos et quadrillage du site ; le halo respire, et s'embrase au moment du cri."""
    k, u = cote / 512, t / S
    a = t - CRI
    coup = math.exp(-a * 2.2) if a > 0 else 0
    souffle = 0.5 + 0.5 * math.sin(TAU * u * 2)
    toile.clear(couleur(NOIR))
    for x, y, r, c, force in ((256, 196, 310, "#dc2626", 0.54 + 0.08 * souffle + 0.5 * coup), (440, 490, 320, SANG, 0.55), (256, 205, 180, "#ff6a1c", 0.24 + 0.05 * souffle + 0.4 * coup)):
        toile.drawPaint(skia.Paint(Shader=radial(x * k, y * k, r * k, (0, c, force), (1, c, 0)), BlendMode=skia.BlendMode.kPlus))
    grille = skia.Paint(Color=skia.Color(255, 255, 255, 13), StrokeWidth=1.2 * k)
    for n in range(-1, 18):
        x = (n + u * 2 % 1) * 32 * k
        toile.drawLine(x, 0, x, cote, grille)
        toile.drawLine(0, x, cote, x, grille)
    alea = random.Random(11)
    for _ in range(34):  # braises : elles montent en boucle
        x0, y0, cycles, ph, taille = alea.uniform(20, 492), alea.uniform(200, 540), alea.choice((1, 2, 3)), alea.random(), alea.uniform(1.4, 4.2)
        v = (u * cycles + ph) % 1
        x, y = x0 + 22 * math.sin(TAU * (v + ph)), y0 - 300 * v
        toile.drawCircle(x * k, y * k, taille * k * (1 - 0.6 * v), skia.Paint(Color=couleur(alea.choice(("#ffd23c", "#ff8a1a", "#ff5a3a")), 0.85 * math.sin(math.pi * v)), AntiAlias=True,
                                                                             BlendMode=skia.BlendMode.kPlus, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.9 * k)))


_film = None


def image(t, cote=COTE):
    global _film
    if _film is None:
        _film = LottieAnimation.from_data(json.dumps(scene()))
    surface = skia.Surface(cote, cote)
    toile = surface.getCanvas()
    toile.save()
    a = t - CRI
    if a > 0:  # la caméra encaisse
        toile.translate(9 * cote / 512 * math.exp(-a * 5) * math.sin(a * 60), 7 * cote / 512 * math.exp(-a * 5) * math.cos(a * 47))
    fond(toile, t, cote)
    total = _film.lottie_animation_get_totalframe() - 1
    brut = np.frombuffer(_film.lottie_animation_render(frame_num=round(t * 60) % total, width=cote, height=cote), np.uint8).reshape(cote, cote, 4)
    toile.drawImage(skia.Image.fromarray(brut, colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType), 0, 0)
    toile.restore()
    if 0 <= a < 0.22:
        toile.drawPaint(skia.Paint(Shader=radial(cote / 2, cote * 0.62, cote, (0, "#fff6d8", 0.8 * (1 - a / 0.22)), (1, "#ff5a3a", 0)), BlendMode=skia.BlendMode.kPlus))
    return surface.toarray(colorType=skia.kRGBA_8888_ColorType)


def rend(n):
    return image(n / IPS)[..., :3].tobytes()


if __name__ == "__main__":
    from PIL import Image, ImageDraw

    SORTIE.mkdir(parents=True, exist_ok=True)
    instants = [float(a) for a in sys.argv[1:]]
    if instants:  # planche de contrôle, avec le recadrage rond de Telegram
        rond = Image.new("L", (400, 400), 0)
        ImageDraw.Draw(rond).ellipse((0, 0, 399, 399), fill=255)
        planche = Image.new("RGB", (400 * min(4, len(instants)), 400 * -(-len(instants) // 4)), (23, 33, 43))
        for n, t in enumerate(instants):
            planche.paste(Image.fromarray(image(t, 400)).convert("RGB"), (n % 4 * 400, n // 4 * 400), rond)
        planche.save("/tmp/profil.png")
        sys.exit()
    photo = SORTIE / "profil.jpg"
    Image.fromarray(image(0, 1024)).convert("RGB").save(photo, quality=95, subsampling=0)
    film = SORTIE / "profil.mp4"
    ffmpeg = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{COTE}x{COTE}", "-r", str(IPS), "-i", "-", "-an",
                               "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(film)], stdin=subprocess.PIPE)
    with ProcessPoolExecutor() as equipe:
        for vue in equipe.map(rend, range(round(S * IPS)), chunksize=6):
            ffmpeg.stdin.write(vue)
    ffmpeg.stdin.close()
    ffmpeg.wait()
    print(f"{photo.name} {photo.stat().st_size // 1024} Ko, {film.name} {film.stat().st_size // 1024} Ko")
