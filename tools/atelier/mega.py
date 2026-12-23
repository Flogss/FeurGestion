"""Mega FEUR : le mot géant est un assemblage de petites créatures, une par emoji, collées bout à bout.

8 colonnes × 6 rangées = 48 emojis (Telegram en accepte 100 par message, et 8 de front tiennent sur tous les téléphones).
Chaque case se suffit à elle-même : son animation ne traverse jamais le bord, donc les petits espaces entre emojis
et les départs décalés d'un téléphone à l'autre ne cassent pas l'image. La vague de lumière, elle, suit la diagonale du mot.
"""

import math
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

from effets import EAU, OR, etoile, goutte, lunettes_pixel, vole
from lottie import KAPPA, TAU, D, G, Grad, P, build, capsule, coupe, ell, mix, move, osc, tgs, vertical
from rig import BLEU, ENCRE, ROUGE, bouche, cheveux, dents_lapin, oeil, quoi, sourcils, yeux, yeux_fermes, yeux_quoi

COLONNES, RANGEES, SECONDES = 8, 6, 3.0

# Une lettre = 2 colonnes × 5 rangées. h, b, g, d : côtés collés à une voisine (haut, bas, gauche, droite). « . » : case libre.
LETTRES = {
    "F": (("bd", "g"), ("hb", "."), ("hbd", "g"), ("hb", "."), ("h", ".")),
    "E": (("bd", "g"), ("hb", "."), ("hbd", "g"), ("hb", "."), ("hd", "g")),
    "U": (("b", "b"), ("hb", "hb"), ("hb", "hb"), ("hb", "hb"), ("hd", "hg")),
    "R": (("bd", "gb"), ("hb", "hb"), ("hbd", "hgb"), ("hb", "hb"), ("h", "h")),
}
# Humeurs avant et après la vague, lettre par lettre, de haut en bas
HUMEURS = {
    "F": (("feur", "rire"), ("regarde", "choc")), "F1": (("dodo", "choc"),), "F2": (("rage", "crie"), ("clin", "langue")), "F3": (("rire", "coeur"),), "F4": (("louche", "etoiles"),),
    "E": (("dedain", "crie"), ("rire", "clin")), "E1": (("coeur", "rire"),), "E2": (("langue", "rage"), ("dodo", "choc")), "E3": (("pleure", "rire"),), "E4": (("etoiles", "louche"), ("feur", "dedain")),
    "U": (("rire", "langue"), ("clin", "crie")), "U1": (("rage", "etoiles"), ("regarde", "coeur")), "U2": (("choc", "rire"), ("dodo", "rage")), "U3": (("feur", "crie"), ("louche", "clin")), "U4": (("dedain", "rire"), ("etoiles", "choc")),
    "R": (("crie", "feur"), ("rire", "dedain")), "R1": (("pleure", "coeur"), ("rage", "rire")), "R2": (("clin", "louche"), ("feur", "etoiles")), "R3": (("langue", "crie"), ("coeur", "regarde")), "R4": (("choc", "rire"), ("dedain", "feur")),
}


def bloc(x0, y0, x1, y1, r):
    """Rectangle aux quatre arrondis indépendants : haut gauche, haut droit, bas droit, bas gauche."""
    hg, hd, bd, bg = r
    k = 1 - KAPPA
    return True, [
        [x0 + hg, y0, x0 + hg * k, y0, x0 + hg, y0], [x1 - hd, y0, x1 - hd, y0, x1 - hd * k, y0],
        [x1, y0 + hd, x1, y0 + hd * k, x1, y0 + hd], [x1, y1 - bd, x1, y1 - bd, x1, y1 - bd * k],
        [x1 - bd, y1, x1 - bd * k, y1, x1 - bd, y1], [x0 + bg, y1, x0 + bg, y1, x0 + bg * k, y1],
        [x0, y1 - bg, x0, y1 - bg * k, x0, y1 - bg], [x0, y0 + hg, x0, y0 + hg, x0, y0 + hg * k],
    ]


# ---------------------------------------------------------------- Humeurs : un visage de 330 × 264 centré sur (0, 0)


def _coeur(k=1.0):
    return D(f"M0 {44 * k}C{-70 * k} {2 * k} {-54 * k} {-44 * k} {-26 * k} {-44 * k}C{-10 * k} {-44 * k} 0 {-32 * k} 0 {-22 * k}C0 {-32 * k} {10 * k} {-44 * k} {26 * k} {-44 * k}C{54 * k} {-44 * k} {70 * k} {2 * k} 0 {44 * k}Z")


def humeur(nom, d, pal=ROUGE):
    """d : décalage dans le temps, pour que deux voisins de même humeur ne bougent pas ensemble."""
    bat = lambda t: osc(t, 6, d)
    lent = lambda t: osc(t, 2, d)
    cils = lambda t: 0.0 if ((t * 2 + d) % 1) < 0.05 else 1.0
    tire = P(D("M-26 78C-28 118 -20 146 0 146C20 146 28 118 26 78Z"), fill="#ff6f80", line=pal["encre"], w=11)
    if nom == "feur":
        return G(yeux(pal, ouvert=lambda t: 0.84 * cils(t), pente=0.12, regard=lambda t: (8 * lent(t), 2)), sourcils(pal, r=10, r2=-12, dy2=-12), bouche(pal, w=66, sourire=14, ouvre=lambda t: 48 + 6 * bat(t), biais=9))
    if nom == "rire":
        return G(yeux_fermes(pal, genre="rire", y=-20), sourcils(pal, r=-10, dy=lambda t: -4 - 4 * bat(t)), bouche(pal, x=0, y=30, w=78, sourire=8, ouvre=lambda t: 72 + 14 * bat(t), langue=0.55, dents=0.26))
    if nom == "crie":
        return G(yeux_fermes(pal, genre="serre", y=-34), sourcils(pal, r=20, y=-96), bouche(pal, x=0, y=26, w=lambda t: 80 + 3 * bat(t), sourire=-10, ouvre=lambda t: 100 + 8 * bat(t), langue=0.45, dents=0.2))
    if nom == "rage":
        return G(yeux(pal, ouvert=0.62, pente=0.62, bas=0.12, pupille=0.72, regard=lambda t: (3 * osc(t, 20), 8)), sourcils(pal, y=-78, r=25, s=1.2),
                 bouche(pal, x=0, y=74, w=64, sourire=-34, ouvre=42, dents=1, langue=0, croc=0), P(D("M-34 46L-34 78"), D("M0 42L0 80"), D("M34 46L34 78"), line=pal["encre"], w=7))
    if nom == "choc":
        return G(yeux(pal, ecart=62, y=-24, rx=56, ry=66, pupille=0.40, regard=lambda t: (2 * osc(t, 18), 0)), bouche(pal, x=0, y=76, w=30, sourire=-24, ouvre=lambda t: 62 + 6 * bat(t), dents=0, langue=0.4, croc=0))
    if nom == "clin":
        return G(oeil(-57, -14, pal, ouvert=0.9, regard=(6, 2)), P(D("M20 -6C36 -40 80 -40 96 -6"), line=pal["encre"], w=17), sourcils(pal, r=-12, dy=-12, r2=8, dy2=lambda t: 6 + 4 * bat(t)),
                 bouche(pal, x=4, w=62, sourire=18, ouvre=lambda t: 44 + 6 * bat(t), biais=8))
    if nom == "langue":
        return G(yeux(pal, ouvert=0.72, bas=0.2, regard=lambda t: (10 * lent(t), -8)), sourcils(pal, r=-14, dy=-8), bouche(pal, x=0, y=50, w=66, sourire=14, ouvre=46, dents=0.4, langue=0), G(tire, s=lambda t: (1, 0.86 + 0.14 * bat(t)), a=(0, 78), p=(0, 74), r=lambda t: 6 * lent(t)))
    if nom == "dodo":
        bulle = G(P(ell(0, 0, 40, 40), fill=Grad(-28, -28, 28, 28, (0, "#f2fdff"), (1, "#9adcff")), line=pal["encre"], w=8), P(ell(-13, -14, 9), fill="#ffffff"), a=(-34, 30), p=(12, 38), s=lambda t: 0.45 + 0.55 * (0.5 + 0.5 * osc(t, 1, d)))
        return G(yeux_fermes(pal, genre="dodo", y=-14), sourcils(pal, r=-8, dy=lambda t: 3 * osc(t, 1, d)), bouche(pal, x=-6, y=70, w=lambda t: 24 + 4 * osc(t, 1, d), sourire=-10, ouvre=lambda t: 26 + 8 * osc(t, 1, d), dents=0, langue=0.5, croc=0), bulle)
    if nom == "coeur":
        coeurs = P(_coeur(1.25), fill=Grad(-40, -40, 40, 50, (0, "#ff9ac0"), (1, "#ff2f7a")), line=pal["encre"], w=11)
        eclat = P(ell(-26, -28, 11, 8), fill="#ffffff", o=0.9)
        return G(*(G(coeurs, eclat, p=(c * 62, -20), s=lambda t: 0.94 + 0.13 * bat(t), r=c * 8) for c in (-1, 1)), bouche(pal, x=0, y=60, w=58, sourire=14, ouvre=lambda t: 46 + 6 * bat(t), langue=0.6))
    if nom == "etoiles":
        return G(*(G(etoile(62, 0.5, 5, OR, pal["encre"], 11), p=(c * 62, -22), r=lambda t, c=c: c * 16 * lent(t), s=lambda t: 0.96 + 0.08 * bat(t)) for c in (-1, 1)), bouche(pal, x=0, y=50, w=72, sourire=8, ouvre=lambda t: 60 + 8 * bat(t), langue=0.5))
    if nom == "pleure":
        pluie = [vole(goutte(0.8, line=pal["encre"], w=9), c * 66, 16, c * 16, 60, (n + d) % 1, 0.24, g=50, fondu=0.2) for c in (-1, 1) for n in (0, 0.25, 0.5, 0.75)]
        return G(yeux(pal, ouvert=0.9, pente=-0.4, bas=0.16, regard=(0, 7), pupille=lambda t: 1.12 + 0.05 * bat(t)), sourcils(pal, r=-26, y=-84), bouche(pal, x=0, y=82, w=44, sourire=-22, ouvre=lambda t: 34 + 5 * bat(t), dents=0.2, langue=0.5, croc=0), *pluie)
    if nom == "louche":
        return G(yeux(pal, regard=(0, 0), pupille=0.001), *(G(P(ell(0, 0, 19, 22), fill="#1a060c"), P(ell(-7, -8, 7), fill="#ffffff"), p=lambda t, c=c: (c * (57 - 24 * math.cos(TAU * (t * 2 + d)) ), -14 + c * 20 * math.sin(TAU * (t * 2 + d)))) for c in (-1, 1)),
                 sourcils(pal, r=-12, dy=-8), bouche(pal, x=0, y=64, w=54, sourire=10, ouvre=lambda t: 40 + 5 * bat(t), dents=0.3, langue=0.6))
    if nom == "dedain":
        return G(yeux(pal, ouvert=0.44, bas=0.12, regard=lambda t: (13 * osc(t, 1, d), 8)), sourcils(pal, y=-76, r=2, r2=-14, dy2=-12), bouche(pal, x=8, y=70, w=46, sourire=6, ouvre=4, biais=10, dents=0, langue=0, croc=0, ligne=14))
    # « regarde » : curieux, il suit ce qui se passe autour
    return G(yeux(pal, regard=lambda t: (14 * osc(t, 1, d), 9 * osc(t, 2, d)), ouvert=lambda t: cils(t)), sourcils(pal, r=-6, dy=lambda t: -8 + 5 * lent(t)), bouche(pal, x=0, y=72, w=28, sourire=-8, ouvre=lambda t: 22 + 6 * lent(t), dents=0, langue=0.5, croc=0))


def accessoire(nom, d):
    """Le petit détail qui rend une créature unique, posé sur son visage."""
    e = ENCRE
    if nom == "moustache":
        return G(P(D("M0 34C-14 18 -46 16 -62 34C-72 46 -88 44 -92 32C-98 62 -58 78 -30 66C-14 60 -4 52 0 46C4 52 14 60 30 66C58 78 98 62 92 32C88 44 72 46 62 34C46 16 14 18 0 34Z"), fill="#5a2c14", line=e, w=9), a=(0, 40), p=(0, 40), r=lambda t: 3 * osc(t, 4, d))
    if nom == "pixels":
        return G(lunettes_pixel(e), p=lambda t: (0, -18 + 3 * osc(t, 4, d)), s=0.92)
    if nom == "pansement":
        return G(P(capsule(-34, 0, 34, 0, 17), fill="#f3c796", line=e, w=11), P(ell(-10, -5, 3), ell(10, -5, 3), ell(-10, 6, 3), ell(10, 6, 3), fill="#c98d55"), p=(86, -92), r=32)
    if nom == "noeud":
        return G(P(D("M0 0L-52 -30C-62 -30 -62 30 -52 30Z"), D("M0 0L52 -30C62 -30 62 30 52 30Z"), fill="#25c3b0", line=e, w=16), P(ell(0, 0, 13), fill="#7df0dc", line=e, w=9), p=(0, 150), r=lambda t: 5 * osc(t, 4, d))
    if nom == "monocle":
        return G(P(D("M40 34C52 90 78 110 70 150"), line="#ffd23c", w=6), P(ell(0, 0, 60, 68), line=e, w=22), P(ell(0, 0, 60, 68), line="#ffd23c", w=11), P(D("M-26 -30L-38 -4"), line="#ffffff", w=8, o=0.8), p=(57, -14))
    if nom == "fleur":
        petales = [ell(24 * math.cos(TAU * i / 5), 24 * math.sin(TAU * i / 5), 17) for i in range(5)]
        return G(P(*petales, fill="#ffd6ec", line=e, w=14), P(ell(0, 0, 13), fill="#ffd23c", line=e, w=6), p=(-104, -92), r=lambda t: 18 * osc(t, 2, d))
    if nom == "bandeau":
        return G(P(D("M-176 -118C-90 -98 90 -98 176 -118L176 -82C90 -62 -90 -62 -176 -82Z"), fill="#fffaf6", line=e, w=11), P(ell(0, -82, 15), fill="#ef4444"))
    raise ValueError(nom)


ACCESSOIRES = {  # (colonne, rangée) : détail
    (2, 1): "monocle", (0, 3): "pansement", (0, 4): "moustache", (4, 1): "bandeau", (5, 3): "fleur", (4, 4): "noeud",
    (6, 3): "moustache", (7, 2): "pansement", (3, 5): "noeud", (6, 1): "pansement", (1, 3): "noeud", (7, 5): "pixels",
}


# ---------------------------------------------------------------- Une case


def teinte(x, y):
    """Le dégradé du site, à 135° sur tout le mot : du rouge clair en haut à gauche au bordeaux en bas à droite."""
    k = min(max((x / COLONNES + (y - 1) / (RANGEES - 1)) / 2, 0), 1)
    return mix("#ff7565", "#ef3f43", k / 0.42) if k < 0.42 else mix("#ef3f43", "#9f1239", (k - 0.42) / 0.58)


def vague(col, ligne):
    """Instants où la lumière passe sur la case."""
    d = 0.045 * col + 0.022 * ligne
    return (0.08 + d) % 1, (0.58 + d) % 1


def _souffle(t, moments, d=0.07):
    """1 au passage de la vague, puis retombe."""
    return max(max(0.0, 1 - ((t - m) % 1) / d) ** 1.5 for m in moments)


def creature(col, ligne, cotes, humeurs):
    """Une brique vivante : elle remplit sa part de lettre, avec un bord net du côté libre et un joint du côté collé."""
    gauche, haut, bas = col % 2 == 0, "h" in cotes, "b" in cotes
    g, d = "g" in cotes, "d" in cotes
    x0 = 0 if g else (24 if gauche else 104)
    x1 = 512 if d else (398 if gauche else 470)
    if not gauche and g and not haut and not bas:
        x1 = 460  # bout de barre
    y0 = 0 if haut else (4 if ligne == 1 else 48 if ligne == 3 else 86)
    y1 = 512 if bas else (486 if ligne == RANGEES - 1 else 452 if ligne == 3 else 408)
    rond, joint = 150, 62
    coins = [rond if not a and not b else joint for a, b in ((haut, g), (haut, d), (bas, d), (bas, g))]
    if ligne == 1:  # les flammes poussent sur un sommet presque plat
        coins[0], coins[1] = (84 if not g else joint), (84 if not d else joint)
    lettre = "FEUR"[col // 2]
    if lettre == "R":  # la taille du R, entre la boucle et la jambe
        if (ligne, gauche) == (1, False):
            coins[1] = 190
        elif (ligne, gauche) == (2, False):
            coins[2] = 150
        elif (ligne, gauche) == (3, False):
            x1, coins[1], coins[2] = 416, 70, 90
        elif (ligne, gauche) == (4, False):
            coins[1] = 130
    if lettre == "U" and ligne == RANGEES - 1:
        coins[3 if gauche else 2] = 235
    moments = vague(col, ligne)
    choc = lambda t: _souffle(t, moments)
    m = 11  # le contour reste dans la case
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    corps = bloc(x0 + m, y0 + m, x1 - m, y1 - m, coins)
    u, v = col, ligne
    peau = Grad(0, 0, 512, 512, (0, teinte(u, v)), (1, teinte(u + 1, v + 1)))
    ombre = coupe(D(f"M{x0 - 40} {y1 - 150}C{x0 + 70} {y1 - 70} {cx + 20} {y1 - 62} {x1 - 90} {y1 - 112}C{x1 - 50} {y1 - 130} {x1 - m} {y1 - 170} {x1 + 40} {y1 - 230}L{x1 + 40} {y1 + 40}L{x0 - 40} {y1 + 40}Z"), corps)
    relief = move(corps, 13, 15)
    a, b = moments
    premiere = lambda t: 1 if ((t - a) % 1) < ((b - a) % 1) else 0
    phase = (col * 0.37 + ligne * 0.61) % 1
    k = min(x1 - x0, y1 - y0) / 330
    visage = lambda nom: G(humeur(nom, phase), p=(cx, cy + 4), s=lambda t: k * (0.97 + 0.17 * choc(t)))
    detail = ACCESSOIRES.get((col, ligne))
    pare = G(accessoire(detail, phase), p=(cx, cy + 4), s=lambda t: k * (0.97 + 0.17 * choc(t))) if detail else None
    return [
        P(relief, fill="#5a0a26", line=ENCRE, w=22) if not (d and bas) else None,
        P(corps, fill=peau, line=ENCRE, w=22),
        P(ombre, fill="#6d0a30", o=0.34),
        P(corps, fill=Grad(cx, cy, cx + 260, cy, (0, "#ffe98a"), (0.45, "#ff8a1f"), (1, "#ff2f3e"), round_=True), o=lambda t: min(1, 1.35 * choc(t))),
        P(D(f"M{x0 + 40} {y0 + 96}C{x0 + 42} {y0 + 62} {x0 + 62} {y0 + 42} {x0 + 96} {y0 + 40}"), line="#ffd3cc", w=17, o=0.75),
        P(corps, line=ENCRE, w=22),
        G(visage(humeurs[1]), o=premiere), G(visage(humeurs[0]), o=lambda t: 1 - premiere(t)), pare,
    ]


def flammes(col):
    """Rangée du haut : le mot brûle. Les pieds des flammes sont coupés net au bord, là où commence la lettre."""
    gauche, lettre = col % 2 == 0, "FEUR"[col // 2]
    x0, x1 = (24 if gauche else (104 if lettre == "U" else 0)), ((398 if lettre == "U" else 512) if gauche else 470)
    large = x1 - x0
    # Trois flammes par case ; celles des bords se penchent vers l'intérieur pour ne jamais être coupées
    tailles = ((250, 430, 300), (300, 400, 240), (230, 440, 280), (320, 420, 250))[col % 4]
    meches = [(x0 + large * f, 60, large * l, h, large * pli, large * courbe, (0.23 * i + 0.31 * col) % 1)
              for i, (f, l, h, pli, courbe) in enumerate(((0.21, 0.42, tailles[0], 0.02, 0.05), (0.52, 0.56, tailles[1], (-1) ** col * 0.05, (-1) ** col * 0.05), (0.79, 0.42, tailles[2], -0.02, -0.05)))]
    couleurs = [vertical(-430, 30, "#ff2a1a", "#ff5a1c", "#ff8a1f"), vertical(-300, 30, "#ff8a1a", "#ffb52a", "#ffd23c"), vertical(-180, 30, "#ffe05a", "#fff3b8", "#fffdf0")]
    braises = [vole(P(ell(0, 0, 11 - 2 * (i % 2)), fill=c), x0 + large * f, 300, 40 * (-1) ** i, -270, (0.13 * col + 0.27 * i) % 1, 0.4, fondu=0.5) for i, (f, c) in enumerate(((0.2, "#ffd23c"), (0.7, "#ff8a1a"), (0.45, "#fff0a8")))]
    moments = vague(col, 0)
    return [cheveux(meches, couleurs, tours=4, p=(0, 490), y=0, vent=0.75, force=lambda t: 1 + 0.10 * _souffle(t, moments, 0.16)), *braises]


def libre(col, ligne):
    """Cases vides du F et du E : des braises, et QUOI, coincé au pied du F."""
    if (col, ligne) == (1, 5):
        tremble = lambda t: 5 * osc(t, 24)
        peur = quoi(
            yeux_quoi(pupille=0.44, regard=lambda t: (10 * osc(t, 2), -14)), sourcils(BLEU, ecart=64, y=-92, r=-24, s=0.9),
            bouche(BLEU, x=0, y=70, w=lambda t: 34 + 3 * osc(t, 20), sourire=-14, ouvre=34, dents=0, langue=0.5, croc=0), dents_lapin(0, 62, 0.8), tours=6,
        )
        gouttes = [vole(goutte(0.9, line=BLEU["encre"], w=11, fill=EAU), 256 + c * 150, 190, c * 50, -20, n, 0.28, g=130) for c, n in ((-1, 0.1), (1, 0.4), (-1, 0.7))]
        return [G(peur, p=lambda t: (262 + tremble(t), 322), s=1.12), *gouttes]
    out = []
    for i in range(5):
        x, d = 90 + (i * 173 + col * 61 + ligne * 97) % 330, (i * 0.21 + 0.17 * ligne + 0.09 * col) % 1
        out.append(vole(P(ell(0, 0, 13 - 2 * (i % 3)), fill=("#ffd23c", "#ff8a1a", "#ff5a3a")[i % 3]), x, 430, 40 * (-1) ** i, -330, d, 0.55, fondu=0.6))
    if (col, ligne) == (1, 4):
        out = [vole(G(P(D("M-34 -34C-34 -74 38 -78 38 -32C38 0 0 0 0 34"), line=BLEU["encre"], w=52), P(ell(0, 84, 9), line=BLEU["encre"], w=52),
                        P(D("M-34 -34C-34 -74 38 -78 38 -32C38 0 0 0 0 34"), line="#dcefff", w=28), P(ell(0, 84, 9), line="#dcefff", w=22)), 250, 330, 20, -90, n, 0.42, r=(-14, 14), s=(1.0, 1.2)) for n in (0.05, 0.55)]
    return out


def cases():
    """Toutes les cases, de haut en bas et de gauche à droite : (nom, calques)."""
    out = [(f"m0{col}", [flammes(col)]) for col in range(COLONNES)]
    for rang in range(5):
        for col in range(COLONNES):
            nom = "FEUR"[col // 2]
            cotes = LETTRES[nom][rang][col % 2]
            if cotes == ".":
                out.append((f"m{rang + 1}{col}", [libre(col, rang + 1)]))
            else:
                paires = HUMEURS[nom + (str(rang) if rang else "")]
                out.append((f"m{rang + 1}{col}", [creature(col, rang + 1, cotes, paires[min(col % 2, len(paires) - 1)])]))
    return out



# ---------------------------------------------------------------- Fichiers

SORTIE = Path(__file__).resolve().parents[2] / "build" / "mega"
DEBUT = 14 / 180  # entre deux passages de lumière : la même image sert de pose fixe


def _case(i):
    """Une case : le .tgs animé, puis son image fixe de 100 × 100 pour le pack statique."""
    from rendu import images

    nom, calques = cases()[i]
    contenu = tgs(build(nom, calques, SECONDES, DEBUT))
    (SORTIE / f"{nom}.tgs").write_bytes(contenu)
    images(SORTIE / f"{nom}.tgs", [0], 400)[0].resize((100, 100), Image.LANCZOS).save(SORTIE / f"{nom}.png")
    return nom, len(contenu)


def _assemble(args):
    """Le mot entier à un instant donné, sur fond transparent."""
    from rendu import images

    numero, cote = args
    feuille = Image.new("RGBA", (COLONNES * cote, RANGEES * cote))
    for i in range(COLONNES * RANGEES):
        feuille.alpha_composite(images(SORTIE / f"m{i // COLONNES}{i % COLONNES}.tgs", [numero], cote)[0], ((i % COLONNES) * cote, (i // COLONNES) * cote))
    return feuille


if __name__ == "__main__":
    SORTIE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as equipe:
        poids = dict(equipe.map(_case, range(COLONNES * RANGEES)))
        print(f"{len(poids)} cases, {sum(poids.values()) // 1024} Ko, la plus lourde {max(poids.values()) / 1024:.1f} Ko")
        _assemble((0, 240)).save(SORTIE / "mega-statique.png")
        _assemble((0, 64)).save(SORTIE / "mega-sticker.webp", lossless=True)
        # La case vide du FEUR écrit avec des personnages : une braise éteinte, pour que les colonnes restent alignées
        braise = Image.new("RGBA", (800, 800), (159, 18, 57, 0))
        ImageDraw.Draw(braise).ellipse((345, 345, 455, 455), fill=(159, 18, 57, 120))
        braise.resize((100, 100), Image.LANCZOS).save(SORTIE / "vide.png")
        # Sticker vidéo : 512 de large, 30 images par seconde, 3 s au plus, 256 Ko au plus, sans son, fond transparent
        vues = b"".join(v.tobytes() for v in equipe.map(_assemble, [(2 * n, 64) for n in range(89)]))
    for debit in (440, 390, 340, 290):  # la transparence compte en plus : on baisse jusqu'à passer sous la limite
        commun = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{COLONNES * 64}x{RANGEES * 64}", "-r", "30", "-i", "-", "-an",
                  "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", f"{debit}k", "-row-mt", "1", "-passlogfile", "/tmp/mega-vp9"]
        subprocess.run([*commun, "-pass", "1", "-f", "null", "/dev/null"], input=vues, check=True)
        subprocess.run([*commun, "-pass", "2", str(SORTIE / "mega-sticker.webm")], input=vues, check=True)
        if (SORTIE / "mega-sticker.webm").stat().st_size < 254 * 1024:
            break
    print("sticker vidéo", (SORTIE / "mega-sticker.webm").stat().st_size // 1024, "Ko")
