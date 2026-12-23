"""Accessoires et effets partagés : étincelles, larmes, fumée, éclats, notes, lettres."""

import math
from functools import lru_cache
from pathlib import Path

from lottie import D, G, Grad, P, ell, move, smooth
from rig import BLANC, ENCRE

EAU = Grad(-14, -20, 14, 24, (0, "#e6fbff"), (0.5, "#7fd4ff"), (1, "#2f8fe8"))
OR = Grad(-60, -60, 60, 60, (0, "#fff6b8"), (0.4, "#ffd23c"), (1, "#f08a12"))


def cligne(t, *moments, d=0.035):
    """Ouverture des yeux : 1, et 0 le temps d'un battement autour de chaque instant."""
    ouvert = 1.0
    for m in moments:
        ecart = abs((t - m + 0.5) % 1 - 0.5)
        ouvert = min(ouvert, max(0.0, min(1.0, (ecart / d) ** 2)))
    return ouvert


def age(t, naissance, duree):
    """Âge d'une particule, de 0 à 1, ou None quand elle n'existe pas."""
    a = ((t - naissance) % 1) / duree
    return a if a <= 1 else None


def vole(forme, x, y, vx, vy, naissance, duree, g=0, s=(1, 1), r=(0, 0), fondu=0.3, pousse=0.15):
    """Une particule : part de (x, y), retombe avec g, grandit au départ et s'efface à la fin."""
    def p(t):
        a = age(t, naissance, duree) or 0
        return x + vx * a, y + vy * a + g * a * a

    def taille(t):
        a = age(t, naissance, duree)
        return 0.001 if a is None else max(0.001, min(1, a / pousse) * (s[0] + (s[1] - s[0]) * a))

    def opacite(t):
        a = age(t, naissance, duree)
        return 0 if a is None else min(1, (1 - a) / fondu) if fondu else 1

    def angle(t):
        return r[0] + (r[1] - r[0]) * (age(t, naissance, duree) or 0)

    return G(forme, p=p, s=taille, o=opacite, r=angle if r[0] != r[1] else r[0])


def etoile(rayon=40, creux=0.2, branches=4, fill="#ffffff", line=None, w=0, tourne=0):
    """Étincelle à quatre branches (ou étoile de BD avec plus de branches)."""
    pts = []
    for i in range(branches * 2):
        a, r = math.pi * i / branches - math.pi / 2 + tourne, rayon if i % 2 == 0 else rayon * creux
        pts.append((r * math.cos(a), r * math.sin(a)))
    return P(smooth(pts, sharp=range(branches * 2)), fill=fill, line=line, w=w)


def scintille(x, y, t0, duree=0.3, rayon=44, fill="#ffffff"):
    """Éclat de lumière qui s'ouvre, tourne et disparaît."""
    def s(t):
        a = age(t, t0, duree)
        return 0.001 if a is None else max(0.001, math.sin(math.pi * a) ** 0.8)

    return G(etoile(rayon, 0.14, fill=fill), p=(x, y), s=s, r=lambda t: 70 * (age(t, t0, duree) or 0))


def goutte(k=1, line=None, w=0, fill=EAU):
    forme = move(D("M0 -26C6 -12 19 0 19 14C19 26 10 34 0 34C-10 34 -19 26 -19 14C-19 0 -6 -12 0 -26Z"), sx=k)
    return G(P(forme, fill=fill, line=line, w=w), P(move(ell(-7, 15, 4, 7), sx=k), fill="#ffffff", o=0.85))


def fumee(k=1, fill="#ffffff", o=1, line=None, w=0):
    return P(*(ell(x * k, y * k, r * k) for x, y, r in ((0, 0, 20), (-18, 6, 14), (18, 5, 15), (4, -14, 14))), fill=fill, o=o, line=line, w=w)


def boum(rayon=90, branches=9, fill="#ffd23c", line=ENCRE, w=16, creux=0.6):
    """Éclat d'impact de bande dessinée, un peu irrégulier."""
    pts = []
    for i in range(branches * 2):
        a = math.pi * i / branches - math.pi / 2
        r = rayon * ((1 + 0.16 * math.sin(i * 2.4)) if i % 2 == 0 else creux)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return P(smooth(pts, sharp=range(branches * 2)), fill=fill, line=line, w=w)


@lru_cache
def _police():
    from fontTools.ttLib import TTFont

    return TTFont(Path(__file__).resolve().parents[2] / "feurbot/assets/Geist-Black.ttf")


def lettre(c, taille):
    """Contours d'une lettre de la police du site, centrée en largeur, posée sur y = 0. Renvoie (contours, largeur)."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen

    police = _police()
    glyphes, nom = police.getGlyphSet(), police.getBestCmap()[ord(c)]
    plume = DecomposingRecordingPen(glyphes)
    glyphes[nom].draw(plume)
    k, contours, pts = taille / police["head"].unitsPerEm, [], []
    largeur = glyphes[nom].width * k

    def q(p):
        return p[0] * k - largeur / 2, -p[1] * k

    for ordre, args in plume.value:
        if ordre == "moveTo":
            pts = [[*q(args[0])] * 3]
        elif ordre == "lineTo":
            pts.append([*q(args[0])] * 3)
        elif ordre == "curveTo":
            a, b, p = map(q, args)
            pts[-1][4:] = a
            pts.append([*p, *b, *p])
        elif ordre == "qCurveTo":
            points = [q(p) for p in args]
            milieu = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(points[:-1], points[1:-1])] + [points[-1]]
            for ctrl, fin in zip(points[:-1], milieu):
                debut = pts[-1][:2]
                pts[-1][4:] = [debut[i] + (ctrl[i] - debut[i]) * 2 / 3 for i in (0, 1)]
                pts.append([*fin, *(fin[i] + (ctrl[i] - fin[i]) * 2 / 3 for i in (0, 1)), *fin])
        else:
            if len(pts) > 1 and math.dist(pts[0][:2], pts[-1][:2]) < 0.01:
                pts[0][2:4] = pts.pop()[2:4]
            contours.append((True, pts))
    return contours, largeur


def mot(texte, taille, fill=BLANC, line=ENCRE, w=20, bouge=None, serre=0.92):
    """Un mot en lettres détachées. bouge(i) donne les réglages de groupe de la lettre i."""
    formes = [lettre(c, taille) for c in texte]
    x, kids = -sum(largeur for _, largeur in formes) * serre / 2, []
    for i, (contours, largeur) in enumerate(formes):
        x += largeur * serre / 2
        kids.append(G(G(P(*contours, fill=fill, line=line, w=w), p=(x, 0)), **(bouge(i, x) if bouge else {})))
        x += largeur * serre / 2
    return G(*kids)


def peigne(couleur=Grad(-90, -20, 90, 40, (0, "#7df0dc"), (0.5, "#25c3b0"), (1, "#0d7f86")), line=ENCRE):
    """Le peigne de FEUR, à l'horizontale, dents vers le bas."""
    dents = [D(f"M{x} -2L{x + 9} -2L{x + 7} 40L{x + 2} 40Z") for x in range(-84, 60, 15)]
    dos = smooth([(-96, -16), (-88, -26), (84, -26), (112, -16), (112, 2), (96, 8), (-88, 8), (-96, 0)], tension=0.3)
    return G(P(*dents, dos, fill=couleur, line=line, w=18), P(D("M-80 -14L70 -14"), line="#ffffff", w=6, o=0.6))


def sueur(x, y, t0, duree=0.35, chute=70, k=0.8):
    """Goutte de malaise qui perle puis glisse."""
    return vole(goutte(k, line=ENCRE, w=10), x, y, 4, chute * 0.2, t0, duree, g=chute * 0.8, fondu=0.25)


def lunettes_pixel(line="#f7f1f1"):
    """Lunettes noires en gros pixels, avec leurs reflets."""
    noir = "M-150 -22L150 -22L150 0L134 0L134 22L118 22L118 38L38 38L38 22L22 22L22 0L-22 0L-22 22L-38 22L-38 38L-118 38L-118 22L-134 22L-134 0L-150 0Z"
    carres = [D(f"M{x} {y}L{x + 16} {y}L{x + 16} {y + 11}L{x} {y + 11}Z") for x, y in ((-112, -8), (-96, 3), (-80, 14), (40, -8), (56, 3), (72, 14))]
    return G(P(D(noir), fill="#140a0d", line=line, w=8), P(*carres, fill="#ffffff"))

