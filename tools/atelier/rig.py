"""Les personnages : FEUR, la bulle de réponse coiffée d'une banane en feu, et QUOI, la bulle chauve qui pose la question.

Tout est dessiné autour de (0, 0), le centre du corps, sur 330 × 264. `pose` place ensuite le personnage dans l'image.
Chaque réglage accepte une valeur fixe ou une fonction du temps (0 à 1).
"""

import math

from lottie import KAPPA, TAU, D, G, Grad, P, capsule, ell, move, smooth, vertical, warp

ENCRE = "#2b0710"
BLANC = "#fffaf6"
BAS, HAUT = 132, -132  # pied et sommet du corps
SOL = 440  # hauteur du pied dans l'image

ROUGE = {
    "encre": ENCRE, "peau": Grad(-120, -120, 120, 130, (0, "#ff7466"), (0.45, "#ef4444"), (1, "#b3163f")),
    "ombre": "#7d0d36", "reflet": "#ffd3cc", "paupiere": "#d5303c", "joue": "#ff9c8c",
    "iris": Grad(0, -34, 0, 34, (0, "#ffd24a"), (1, "#f0700f")), "bouche": "#4c0718", "langue": "#ff6f80",
}
BLEU = {
    "encre": "#14203f", "peau": Grad(-120, -120, 120, 130, (0, "#dcefff"), (0.45, "#a9cdf7"), (1, "#6d8fdc")),
    "ombre": "#4a63b8", "reflet": "#ffffff", "paupiere": "#8db3ea", "joue": "#ffb3c4",
    "iris": Grad(0, -34, 0, 34, (0, "#6fd0ff"), (1, "#2a6fd6")), "bouche": "#1c2450", "langue": "#ff8fa0",
}

CORPS_FEUR = D(
    "M0 -132C96 -132 168 -84 168 -2C168 82 104 132 6 132C-14 132 -32 131 -48 127"
    "C-66 148 -100 164 -142 160C-122 144 -114 122 -116 96C-148 72 -166 38 -166 -2C-166 -84 -96 -132 0 -132Z"
)
OMBRE_FEUR = D(
    "M167 10C160 86 102 132 6 132C-14 132 -32 131 -48 127C-66 148 -100 164 -142 160C-126 148 -118 130 -115 106"
    "C-60 122 24 116 78 86C122 62 152 38 167 10Z"
)
REFLET = D(
    "M-146 -34C-140 -74 -106 -102 -66 -112C-54 -115 -51 -103 -61 -98C-94 -86 -118 -62 -127 -30C-131 -18 -149 -20 -146 -34Z"
)


# QUOI : bulle de question, la queue de l'autre côté, un seul cheveu
CORPS_QUOI = D(
    "M0 -130C88 -130 148 -84 156 -6C161 44 150 82 118 104C122 128 132 146 156 160"
    "C112 164 74 148 56 126C40 130 22 132 0 132C-100 132 -166 88 -160 -2C-154 -84 -88 -130 0 -130Z"
)
OMBRE_QUOI = D(
    "M157 10C158 52 146 84 118 104C122 128 132 146 156 160C112 164 74 148 56 126C40 130 22 132 0 132"
    "C-60 132 -110 116 -138 82C-70 116 10 110 70 80C112 58 142 36 157 10Z"
)


def val(v, t):
    return v(t) if callable(v) else v


def anime(f, *reglages):
    """f(t) si l'un des réglages bouge, sinon le résultat fixe : une forme immobile ne coûte rien."""
    return f if any(callable(r) for r in reglages) else f(0)


# ---------------------------------------------------------------- Corps


def plie(x, y, b):
    """Le corps se plie comme un arc de cercle ancré au pied ; b = angle du sommet, en radians."""
    if abs(b) < 1e-4:
        return x, y
    k = b / (BAS - HAUT)
    angle = k * (BAS - y)
    return (1 - math.cos(angle)) / k + x * math.cos(angle), BAS - math.sin(angle) / k + x * math.sin(angle)


def accroche(*kids, y, b=0, dx=0, dy=0, **reglages):
    """Attache des éléments au corps, à la hauteur y : ils suivent la pliure."""
    p = anime(lambda t: (lambda q: (q[0] + val(dx, t), q[1] + val(dy, t)))(plie(0, y, val(b, t))), b, dx, dy)
    r = anime(lambda t: math.degrees(val(b, t) * (BAS - y) / (BAS - HAUT)), b)
    return G(*kids, a=(0, y), p=p, r=r, **reglages)


def corps(pal=ROUGE, b=0, forme=CORPS_FEUR, ombre=OMBRE_FEUR, reflet=REFLET, miroir=False):
    sens = -1 if miroir else 1

    def plier(path):
        path = move(path, sx=sens, sy=1)
        return anime(lambda t: warp(path, lambda x, y: plie(x, y, val(b, t))), b)

    return G(
        P(plier(forme), fill=pal["peau"], line=pal["encre"], w=26),
        P(plier(ombre), fill=pal["ombre"], o=0.42),
        P(plier(reflet if not miroir else move(reflet, sx=-1, sy=1)), fill=pal["reflet"], o=0.75),
        P(plier(ell(-137 * sens, 0, 7, 10)), fill=pal["reflet"], o=0.75),
    )


# ---------------------------------------------------------------- Yeux


def _arc(a, b, debut, fin, n=4):
    pas = (fin - debut) / n
    k = 4 / 3 * math.tan(pas / 4)
    out = []
    for i in range(n + 1):
        f = debut + pas * i
        x, y, dx, dy = a * math.cos(f), b * math.sin(f), -a * math.sin(f) * k, b * math.cos(f) * k
        out.append([x, y, x - dx, y - dy, x + dx, y + dy])
    return out


def _paupiere(a, b, ouvert, pente, galbe):
    """Morceau de l'œil caché par la paupière du haut : tout ce qui est au-dessus du bord."""
    y = -b + 2 * b * (1 - min(max(ouvert, 0), 1))
    r = math.hypot(b, pente * a)
    d, s = math.atan2(pente * a, b), math.asin(min(max(y / r, -1), 1))
    arc = _arc(a, b, d - math.pi - s, d + s)
    (x0, y0), (x1, y1) = arc[0][:2], arc[-1][:2]
    creux = galbe * (x1 - x0) / (2 * a) * b
    arc[-1][4:] = [x1 - (x1 - x0) * 0.33, y1 - (y1 - y0) * 0.33 + creux]
    arc[0][2:4] = [x0 + (x1 - x0) * 0.33, y0 + (y1 - y0) * 0.33 + creux]
    return True, arc


def oeil(x, y, pal=ROUGE, rx=47, ry=57, ouvert=1, pente=0, bas=0, regard=(0, 0), pupille=1, galbe=0.16, blanc=None):
    """ouvert : 0 fermé, 1 grand ouvert. bas : la joue qui remonte (rire, dédain). regard : décalage de la pupille."""
    encre = pal["encre"]
    haut = anime(lambda t: _paupiere(rx, ry, val(ouvert, t), val(pente, t), galbe), ouvert, pente)
    calques = [
        P(ell(0, 0, rx, ry), fill=blanc or vertical(-ry, ry, "#e8d9e2", BLANC, "#ffffff")),
        G(
            P(ell(0, 0, 32, 38), fill=pal["iris"], line=encre, w=5),
            P(ell(0, 0, 21, 26), fill="#1a060c"),
            P(ell(-10, -13, 11, 12), fill="#ffffff"),
            P(ell(10, 13, 5.5), fill="#ffffff", o=0.9),
            p=regard, s=pupille,
        ),
        P(haut, fill=pal["paupiere"], line=encre, w=9) if callable(ouvert) or ouvert < 1 else None,
    ]
    if callable(bas) or bas > 0:
        joue = anime(lambda t: move(_paupiere(rx, ry, 1 - val(bas, t), 0, galbe), sy=-1), bas)
        calques.append(P(joue, fill=pal["paupiere"], line=encre, w=8))
    calques.append(P(ell(0, 0, rx, ry), line=encre, w=11))
    if not callable(ouvert):
        return G(*calques, p=(x, y))
    ferme = lambda t: ouvert(t) < 0.07  # tout à fait clos : un simple trait, plus lisible qu'une pastille
    trait = P(D(f"M{-rx * 0.8} {ry * 0.1}C{-rx * 0.5} {ry * 0.62} {rx * 0.5} {ry * 0.62} {rx * 0.8} {ry * 0.1}"), line=encre, w=16)
    return G(G(*calques, o=lambda t: 0 if ferme(t) else 1), G(trait, o=lambda t: 1 if ferme(t) else 0), p=(x, y))


def yeux(pal=ROUGE, ecart=57, y=-14, pente=0, ouvert=1, ouvert2=None, **reglages):
    """Les deux yeux ; `pente` est symétrique (positive = méchant)."""
    ouvert2 = ouvert if ouvert2 is None else ouvert2
    contraire = anime(lambda t: -val(pente, t), pente)
    return G(oeil(-ecart, y, pal, ouvert=ouvert, pente=pente, **reglages),
             oeil(ecart, y, pal, ouvert=ouvert2, pente=contraire, **reglages))


def yeux_fermes(pal=ROUGE, ecart=57, y=-10, genre="rire"):
    """Paupières closes d'un trait : « rire » ∩ ∩, « serre » > <, « dodo » ‿ ‿."""
    trait = {
        "rire": "M-38 16C-28 -22 28 -22 38 16", "dodo": "M-38 -6C-26 22 26 22 38 -6",
        "serre": "M-34 -26L26 2L-34 28",
    }[genre]
    droit = move(D(trait), sx=-1, sy=1) if genre == "serre" else D(trait)
    return G(P(move(D(trait), -ecart, y), move(droit, ecart, y), line=pal["encre"], w=17))


def sourcils(pal=ROUGE, ecart=60, y=-88, r=0, r2=None, dy=0, dy2=None, s=1):
    """r : rotation symétrique, positive = froncés. r2, dy2 : sourcil droit à part (scepticisme)."""
    forme = D("M-44 5C-30 -14 4 -21 38 -12C48 -8 48 9 38 11C8 3 -18 5 -37 14C-45 16 -50 10 -44 5Z")
    r2, dy2 = r if r2 is None else r2, dy if dy2 is None else dy2
    return G(
        G(P(forme, fill=pal["encre"]), p=anime(lambda t: (-ecart, y + val(dy, t)), dy), r=r, s=s),
        G(P(move(forme, sx=-1, sy=1), fill=pal["encre"]), p=anime(lambda t: (ecart, y + val(dy2, t)), dy2),
          r=anime(lambda t: -val(r2, t), r2), s=s),
    )


# ---------------------------------------------------------------- Bouche


def _coupe(p, x):
    """Coupe une courbe de Bézier en x : (début, fin)."""
    def m(a, b):
        return a[0] + (b[0] - a[0]) * x, a[1] + (b[1] - a[1]) * x
    a, b, c = m(p[0], p[1]), m(p[1], p[2]), m(p[2], p[3])
    d, e = m(a, b), m(b, c)
    f = m(d, e)
    return (p[0], a, d, f), (f, e, c, p[3])


def bouche(pal=ROUGE, x=6, y=62, w=62, sourire=16, ouvre=56, biais=0, dents=0.34, langue=0.5, croc=1, ligne=11):
    """sourire : creux de la lèvre du haut (négatif = moue). ouvre : hauteur. dents, langue : part de l'ouverture."""
    reglages = (w, sourire, ouvre, biais, dents, langue)

    def lignes(t):
        w_, u, h, k, dd, ll = (val(v, t) for v in reglages)
        d = u + max(h, 0.5)
        g, dr = (-w_, k), (w_, -k)
        haut = [g, (-w_ * 0.9, k + (u - k) * KAPPA * 1.1), (-w_ * 0.55, u), (0, u)], [(0, u), (w_ * 0.55, u), (w_ * 0.9, -k + (u + k) * KAPPA * 1.1), dr]
        fond = [dr, (w_, -k + (d + k) * KAPPA), (w_ * 0.6, d), (0, d)], [(0, d), (-w_ * 0.6, d), (-w_, k + (d - k) * KAPPA), g]
        return haut, fond, u, d, h * dd, h * ll, w_

    def ferme(*segments):
        pts = []
        for i, s in enumerate(segments):
            avant = segments[i - 1]
            pts.append([*s[0], *avant[2], *s[1]])
        return True, pts

    def trou(t):
        haut, fond, *_ = lignes(t)
        return ferme(*haut, *fond)

    def rangee(t):
        haut, _, u, d, e, _, w_ = lignes(t)
        m = u + e
        g, dr = haut[0][0], haut[1][3]
        bas1 = [dr, (w_ * 0.93, dr[1] + (m - dr[1]) * KAPPA), (w_ * 0.58, m), (0, m)]
        bas2 = [(0, m), (-w_ * 0.58, m), (-w_ * 0.93, g[1] + (m - g[1]) * KAPPA), g]
        return ferme(*haut, bas1, bas2)

    def muscle(t):
        _, fond, _, d, _, e, w_ = lignes(t)
        droite, gauche = _coupe(fond[0], 0.42)[1], _coupe(fond[1], 0.58)[0]
        a, b, sommet = gauche[3], droite[0], (w_ * 0.08, d - e)
        dos1 = [a, (a[0] + w_ * 0.12, a[1] - e * 0.55), (sommet[0] - w_ * 0.3, sommet[1]), sommet]
        dos2 = [sommet, (sommet[0] + w_ * 0.3, sommet[1]), (b[0] - w_ * 0.1, b[1] - e * 0.55), b]
        return ferme(droite, gauche, dos1, dos2)

    def canine(t):
        _, _, u, _, e, _, w_ = lignes(t)
        cx, cy = -w_ * 0.52, u + e * 0.82
        k = min(1, max(e, 0) / 16)
        return smooth([(cx - 11 * k, cy - 5 * k), (cx + 11 * k, cy - 2 * k), (cx - 1, cy + 19 * k)], sharp=(0, 1, 2))

    formes = [P(anime(trou, *reglages), fill=pal["bouche"], line=pal["encre"], w=ligne * 2 if ligne < 9 else ligne + 5)]
    if callable(langue) or langue > 0:
        formes.append(P(anime(muscle, *reglages), fill=pal["langue"]))
    if callable(dents) or dents > 0:
        formes.append(P(anime(rangee, *reglages), *([anime(canine, *reglages)] if croc else []), fill=BLANC))
    formes.append(P(anime(trou, *reglages), line=pal["encre"], w=ligne))
    return G(*formes, p=(x, y))


# ---------------------------------------------------------------- Cheveux en feu


FEU = [
    vertical(-150, 30, "#ff3d1f", "#ff6a1c", "#ff9a24"),
    vertical(-120, 30, "#ff8a1a", "#ffb52a", "#ffd23c"),
    vertical(-80, 30, "#ffd84a", "#fff0a8", "#fffbe0"),
]
BANANE = (  # x, y du pied, largeur, hauteur, inclinaison, courbure, décalage
    (-96, 34, 74, 104, -34, -10, 0.10), (-52, 24, 104, 160, -26, 34, 0.35),
    (96, 34, 84, 116, 26, 44, 0.60), (18, 20, 150, 186, -20, 128, 0.0),
)


def meche(t, x, y, w, h, penche, courbe, phase, vent=1, battement=1, tours=2, taille=1.0, maigre=1.0):
    """Une flamme : une colonne dont l'ondulation monte du pied vers la pointe."""
    n, gauche, droite = 4, [], []
    h = h * taille * (1 + 0.07 * battement * math.sin(TAU * (tours * t + phase * 1.7)))

    def axe(s):
        onde = 0.12 * h * vent * s ** 1.4 * math.sin(TAU * (tours * t - 0.75 * s + phase))
        return x + penche * taille * s + courbe * taille * s * s + onde, y - h * s

    for i in range(n):
        s = i / n
        (x0, y0), (x1, y1) = axe(s), axe(s + 0.01)
        long = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / long, (x1 - x0) / long
        profil = (0.62 + 1.75 * s) * (1 - s) ** 1.15
        gonfle = 1 + 0.10 * battement * math.sin(TAU * (tours * t - 1.1 * s + phase + 0.3))
        r = w * maigre / 2 * profil * gonfle
        gauche.append((x0 - nx * r, y0 - ny * r))
        droite.append((x0 + nx * r, y0 + ny * r))
    pointe = axe(1)
    return smooth([*gauche, pointe, *reversed(droite)], sharp=(n,), tension=0.38)


def cheveux(meches=BANANE, couleurs=FEU, encre=ENCRE, y=-118, force=1, vent=1, tours=2, etages=((1, 1), (0.7, 0.66), (0.42, 0.36)), **groupe):
    """Trois couches de flammes, de la plus rouge à la plus claire. force (fonction possible) étire toute la coiffure.

    Le vacillement se répète `tours` fois à l'identique : le fichier reste léger si la durée tombe sur un nombre rond d'images.
    """
    couches = []
    for niveau, ((taille, maigre), couleur) in enumerate(zip(etages, couleurs)):
        formes = [
            (lambda t, m=m, taille=taille, maigre=maigre, d=niveau: meche(
                (t * tours) % 1, m[0], m[1] - 2 * d, m[2], m[3], m[4], m[5], m[6] - 0.07 * d,
                vent=vent, tours=1, taille=taille, maigre=maigre))
            for m in meches
        ]
        couches.append(P(*formes, fill=couleur, **({"line": encre, "w": 26} if niveau == 0 and encre else {})))
    etire = anime(lambda t: (max(val(force, t), 0.05) ** -0.3, max(val(force, t), 0.05)), force)
    return G(G(*couches, s=etire, a=(0, 26), p=(0, 26)), p=groupe.pop("p", (0, y)), **groupe)


def cheveu(t, y=-124, long=74, plie_=0.0, tours=1, boucle=1.0):
    """L'unique cheveu de QUOI : une tige qui finit en boucle et se balance."""
    base = plie_ + 0.16 * math.sin(TAU * tours * t)
    points, x, h, a = [(0, y)], 0.0, float(y), base
    for i in range(7):
        a += (0.10 if i < 3 else 1.05 * boucle) + 0.05 * math.sin(TAU * (tours * t - 0.1 * i))
        pas = long / 3.6 if i < 3 else long / 5.2
        x, h = x + pas * math.sin(a), h - pas * math.cos(a)
        points.append((x, h))
    return smooth(points, closed=False)


def quoi(*kids, b=0, pal=BLEU, tete=True, **cheveu_):
    """Le corps de QUOI et son cheveu ; `kids` est son visage."""
    brin = lambda t: cheveu(t, **cheveu_)
    tige = G(P(brin, line=pal["encre"], w=25), P(brin, line=pal["paupiere"], w=9)) if tete else None
    return G(accroche(tige, y=-124, b=b) if tige else None, corps(pal, b=b, forme=CORPS_QUOI, ombre=OMBRE_QUOI), accroche(*kids, y=0, b=b))


def yeux_quoi(pal=BLEU, **reglages):
    """Des yeux trop écartés, aux pupilles trop petites."""
    return yeux(**{"pal": pal, "ecart": 62, "y": -18, "rx": 45, "ry": 52, "pupille": 0.72, **reglages})


def dents_lapin(x=0, y=0, k=1.0, pal=BLEU):
    """Les deux grandes dents de devant."""
    dent = lambda s: smooth([(s * 2, 0), (s * 21, 0), (s * 21, 24), (s * 16, 31), (s * 6, 31), (s * 2, 24)], sharp=(0, 1), tension=0.3)
    return G(P(dent(-1), dent(1), fill=BLANC, line=pal["encre"], w=9), p=(x, y), s=k)


# ---------------------------------------------------------------- Mains


MAINS = {  # couches du fond vers l'avant : (doigts et paume soudés, plis)
    "ouverte": [([(-26, -20, -46, -62, 14), (3, -24, 3, -78, 15), (31, -18, 50, -56, 14), (-34, 14, -72, -6, 14)], [])],
    "plate": [([(-22, -14, -23, -58, 13), (3, -18, 3, -70, 14), (28, -14, 29, -56, 13), (-32, 14, -54, -20, 13)],
               [(-10, -48, -10, -18), (16, -50, 16, -18)])],
    "poing": [([(-24, -14, -24, 6, 16), (3, -18, 3, 6, 17), (30, -13, 30, 4, 15)], [(-10, -26, -10, 0), (17, -26, 17, 0)]),
              ([(-26, 18, 8, 20, 12)], [])],
    "index": [([(-24, -14, -28, -82, 16), (5, -16, 5, 6, 16), (31, -11, 31, 4, 14)], [(-9, -16, -9, 0), (18, -20, 18, 0)]),
              ([(-22, 19, 12, 20, 12)], [])],
    "pouce": [([(-14, -10, -22, -72, 17), (6, -14, 34, -14, 13), (6, 10, 38, 10, 13), (4, 32, 32, 33, 12)],
               [(8, -2, 40, -2), (8, 22, 40, 22)])],
    "honneur": [([(-26, -10, -26, 6, 15), (2, -14, 2, -90, 17), (31, -10, 31, 4, 15)], [(-11, -18, -11, 0), (16, -18, 16, 0)]),
                ([(-28, 18, 6, 21, 12)], [])],
    "deux": [([(-24, -14, -40, -76, 15), (5, -16, 20, -80, 15), (31, -9, 31, 6, 14)], [(18, -10, 18, 2)]),
             ([(-20, 19, 14, 19, 12)], [])],
}


def main(geste="poing", cote=1, encre=ENCRE, couleur=None, manchette=True, **groupe):
    """Gant blanc centré sur la paume, doigts vers le haut. cote 1 : pouce à gauche, -1 : pouce à droite."""
    peinture = couleur or Grad(-40, -70, 30, 50, (0, "#ffffff"), (0.55, "#fff2ec"), (1, "#dfc0c8"))
    dessin = [P(capsule(-19, 47, 21, 47, 11), fill=peinture, line=encre, w=22)] if manchette else []
    for rang, (doigts, plis) in enumerate(MAINS[geste]):
        formes = [capsule(*d) for d in doigts] + ([ell(3, 9, 43, 36)] if rang == 0 else [])
        dessin.append(P(*formes, fill=peinture, line=encre, w=22))
        dessin += [P(D(f"M{a} {b}L{c} {d}"), line=encre, w=8) for a, b, c, d in plis]
    s = groupe.pop("s", 1)
    return G(*dessin, s=anime(lambda t: [val(s, t) * cote, val(s, t)], s), **groupe)


# ---------------------------------------------------------------- Mise en place


def pose(*kids, x=256, y=SOL, dx=0, dy=0, ecrase=0, r=0, s=1):
    """Pose le personnage au sol. ecrase : positif = aplati et élargi, négatif = étiré (le volume est gardé)."""
    def taille(t):
        e, k = val(ecrase, t), val(s, t)
        return [k * (1 + e * 0.8), k * (1 - e)]

    return G(*kids, a=(0, BAS), p=anime(lambda t: (x + val(dx, t), y + val(dy, t)), dx, dy), s=anime(taille, ecrase, s), r=r)


def ombre_sol(x=256, y=SOL + 26, w=130, k=1):
    """Ombre portée, qui rétrécit quand le personnage saute."""
    return G(P(ell(0, 0, w, 13), fill="#000000", o=0.22), p=(x, y), s=k)
