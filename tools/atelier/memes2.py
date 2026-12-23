"""Les memes, la suite : chaque blague a son propre personnage. Même format que feur.py."""

import math

from effets import EAU, OR, age, boum, cligne, etoile, fumee, goutte, mot, scintille, sueur, vole
from lottie import TAU, D, G, Grad, P, capsule, ease, ell, follow, keys, move, osc, smooth, vertical
from rig import (BANANE, BAS, BLANC, BLEU, ENCRE, SOL, accroche, bouche, cheveux, corps, dents_lapin, main, oeil, ombre_sol, plie, pose, quoi,
                 sourcils, yeux, yeux_quoi)

NUIT = BLEU["encre"]
HIBOU = {"encre": "#2c1710", "peau": Grad(-110, -150, 110, 170, (0, "#c98a5c"), (0.5, "#9a5f3c"), (1, "#5f3422")), "ombre": "#3f1f14", "reflet": "#ffe0c2",
         "paupiere": "#a86c46", "joue": "#ff9c8c", "iris": Grad(0, -44, 0, 44, (0, "#ffe25a"), (1, "#ff9a1f")), "bouche": "#4c1a10", "langue": "#ff8f8a"}


def chouette():
    """Le malaise. Une chouette qui regarde partout, sauf vers toi."""
    sec = 3.0
    e = HIBOU["encre"]
    cote = lambda t: keys(t, (0, -1), (0.26, -1), (0.33, 0), (0.42, 0), (0.50, 1), (0.80, 1), (0.88, 0), (0.92, 0), (1, -1))  # où il regarde
    gene = lambda t: abs(cote(t))
    suit = follow(cote, sec, 2.0, 0.35)
    enfonce = follow(gene, sec, 2.4, 0.3)
    aigrette = lambda c: G(P(D("M-34 28C-52 -16 -46 -62 -30 -92C2 -78 34 -50 48 -16Z"), fill="#7d4a2e", line=e, w=22), P(D("M-22 6C-30 -20 -28 -44 -20 -62C-4 -50 10 -34 18 -14Z"), fill="#e8b58a"),
                           p=lambda t: (c * 92 + 8 * suit(t), -140), s=(c * -1 * -1 if c < 0 else -1, 1), r=lambda t: c * (4 + 26 * enfonce(t)))
    plumes = [D(f"M{x - 13} {y}C{x - 8} {y + 14} {x + 8} {y + 14} {x + 13} {y}") for x, y in ((-40, 84), (0, 84), (40, 84), (-20, 110), (20, 110), (0, 136))]
    masque = lambda c: P(ell(c * 72, -34, 86, 88), fill=Grad(-120, -110, 120, 60, (0, "#fff0d8"), (1, "#e6c096")), line=e, w=18)
    oeil_ = lambda c: oeil(c * 70, -34, HIBOU, rx=62, ry=62, ouvert=lambda t: 0.97 * cligne(t, 0.375, 0.90), regard=lambda t: (34 * cote(t), 6 * gene(t)), pupille=lambda t: 1.16 - 0.34 * gene(t), pente=0)
    aile = lambda c: G(P(D("M0 0C-34 40 -38 112 -10 162C22 140 34 70 22 6Z"), fill="#7d4a2e", line=e, w=22), P(D("M-10 60C-6 84 -4 104 -8 128"), D("M8 56C10 80 10 96 6 116"), line=e, w=8, o=0.5),
                       p=(c * 134, -8), s=(-1 * c * -1 if c < 0 else -1, 1), r=lambda t: c * -6 * enfonce(t))
    pattes = P(*[capsule(c * 44 + d * 17, 166, c * 44 + d * 22, 182, 10) for c in (-1, 1) for d in (-1, 0, 1)], fill="#ff9a1f", line=e, w=18)
    tete = G(
        masque(-1), masque(1), oeil_(-1), oeil_(1),
        P(D("M0 -8C20 -4 24 22 0 50C-24 22 -20 -4 0 -8Z"), fill=Grad(-10, -8, 10, 50, (0, "#ffc83c"), (1, "#f07a1c")), line=e, w=17),
        *[G(P(D("M-46 4C-26 -14 16 -16 44 2C46 10 40 14 32 12C8 4 -16 4 -36 14C-46 16 -50 10 -46 4Z"), fill=e), p=lambda t, c=c: (c * 74, -136 - 6 * gene(t)), r=lambda t, c=c: c * (14 - 4 * gene(t)), s=1.05) for c in (-1, 1)],
        p=lambda t: (13 * suit(t), 8 * enfonce(t)),
    )
    perso = pose(
        pattes, aigrette(-1), aigrette(1),
        P(smooth([(0, -172), (98, -150), (150, -70), (156, 50), (112, 146), (0, 174), (-112, 146), (-156, 50), (-150, -70), (-98, -150)]), fill=HIBOU["peau"], line=e, w=24),
        P(smooth([(0, 40), (74, 62), (84, 116), (50, 154), (0, 162), (-50, 154), (-84, 116), (-74, 62)]), fill="#f3d3a8"), P(*plumes, line="#b07a50", w=9), aile(-1), aile(1), tete,
        y=400, ecrase=lambda t: 0.05 * enfonce(t), r=lambda t: -3 * suit(t),
    )
    return [[ombre_sol(y=456, w=120), perso, sueur(146, 150, 0.04, 0.24, 90, 1.0), sueur(372, 150, 0.54, 0.24, 90, 1.0), sueur(396, 206, 0.64, 0.18, 60, 0.7)]], sec, 0.10


def clown():
    """« Le clown, c'est moi. » Il se klaxonne le nez tout seul."""
    sec = 2.0
    appui = lambda t: keys(t, (0, 0), (0.12, 0), (0.20, 1, "in"), (0.27, 1), (0.33, 0, "out"), (0.40, 0), (0.48, 1, "in"), (0.55, 1), (0.62, 0, "out"), (1, 0))
    saut = follow(appui, sec, 3.4, 0.22)
    teintes = ("#ff4b4b", "#ffb52a", "#ffe25a", "#5fd96a", "#4fb4ff", "#a978ff")
    b = lambda t: 0.04 * osc(t, 1)

    def touffe(c):
        boules = [(c * 146, -96, 44), (c * 184, -40, 42), (c * 176, 22, 38), (c * 128, -146, 40)]
        return G(P(*[ell(x, y, r) for x, y, r in boules], line=ENCRE, w=24), *[P(ell(x, y, r), fill=teintes[(i + (3 if c > 0 else 0)) % 6]) for i, (x, y, r) in enumerate(boules)],
                 *[P(ell(x - 12, y - 14, r * 0.26, r * 0.18), fill="#ffffff", o=0.75) for x, y, r in boules], s=lambda t: 1 + 0.10 * saut(t), a=(c * 120, -40), p=(c * 120, -40), r=lambda t: c * 7 * saut(t))

    nez = G(P(ell(0, 0, 38), fill=Grad(-12, -14, 34, 26, (0, "#ff8a7a"), (0.4, "#ff2a2a"), (1, "#b3083f"), round_=True), line=ENCRE, w=20), P(ell(-12, -14, 9, 6), fill="#ffffff"),
            p=(0, 16), s=lambda t: (1 + 0.24 * saut(t), 1 - 0.34 * saut(t)))
    triangles = [D(f"M{c * 60 - 14} {y}L{c * 60 + 14} {y}L{c * 60} {y + d}Z") for c in (-1, 1) for y, d in ((-88, -34), (44, 34))]
    perso = pose(
        touffe(-1), touffe(1),
        quoi(
            P(ell(0, 62, 96, 50), fill="#fffaf6"), P(*triangles, fill="#ef4444"),
            yeux_quoi(ouvert=lambda t: 0.66 * cligne(t, 0.80) + 0.30 * appui(t), regard=lambda t: (0, 4 + 14 * appui(t)), pupille=lambda t: 0.76 - 0.2 * appui(t)),
            P(lambda t: smooth([(-66, 62), (-34, 74), (0, 78 + 5 * saut(t)), (34, 74), (66, 62), (52, 92), (0, 104 + 8 * saut(t)), (-52, 92)]), fill="#ff3b4a", line=NUIT, w=16),
            P(lambda t: smooth([(-46, 78), (0, 88 + 5 * saut(t)), (46, 78)], closed=False), line=NUIT, w=9), nez, b=b, tete=False,
        ),
        G(P(D("M-54 10C-36 24 36 24 54 10L36 -58L-36 -58Z"), fill=Grad(-40, -60, 40, 10, (0, "#4fd0ff"), (1, "#2456d6")), line=ENCRE, w=20), P(D("M-52 2C-30 16 30 16 52 2L47 -18C30 -6 -30 -6 -47 -18Z"), fill="#ffe25a"),
          P(D("M-84 14C-50 40 50 40 84 14C90 4 80 0 70 4C40 18 -40 18 -70 4C-80 0 -90 4 -84 14Z"), fill="#2456d6", line=ENCRE, w=18), P(D("M10 -58C10 -84 24 -92 34 -96"), line="#3f9a3a", w=8),
          G(P(*[ell(13 * math.cos(TAU * i / 5), 13 * math.sin(TAU * i / 5), 10) for i in range(5)], fill="#ff8ac2", line=ENCRE, w=11), P(ell(0, 0, 8), fill="#ffe25a"), p=(38, -102), r=lambda t: 40 * osc(t, 1)),
          p=lambda t: (-14, -136 - 26 * saut(t)), r=lambda t: -9 + 5 * osc(t, 1), s=0.92),
        s=0.9, ecrase=lambda t: 0.04 * saut(t),
    )
    bras = main("poing", 1, encre=NUIT, p=lambda t: (322 - 50 * appui(t), 392 - 32 * appui(t)), r=lambda t: -26 - 16 * appui(t), s=lambda t: 0.90 - 0.06 * appui(t))
    pouet = [G(P(*[capsule(70 * math.cos(a), 70 * math.sin(a), 100 * math.cos(a), 100 * math.sin(a), 7) for a in (-2.6, -2.1, -1.05, -0.55, 0.0, 3.1)], fill="#ffe25a", line=ENCRE, w=11), p=(256, 334), o=lambda t, d=d: 1 if d < t < d + 0.11 else 0, s=lambda t, d=d: 0.85 + 2.2 * max(0, t - d)) for d in (0.195, 0.475)]
    return [[ombre_sol(), perso, *pouet, bras]], sec, 0.24


GRIS = {"encre": "#23272f", "peau": Grad(-120, -120, 120, 130, (0, "#eef1f4"), (0.45, "#b9c0c9"), (1, "#858e9b")), "ombre": "#4c5563", "reflet": "#ffffff",
        "paupiere": "#a3abb6", "joue": "#c9cfd6", "iris": "#23272f", "bouche": "#23272f", "langue": "#8f97a3"}


def pnj():
    """Le PNJ. Il dit toujours la même phrase, il marche contre un mur, il n'a pas d'avis."""
    sec = 2.4
    e = GRIS["encre"]
    pas = lambda t: (int(t * 8) % 2) * 2 - 1  # raide : deux poses, aucun arrondi
    cran = lambda t: pas(t) if (t * 8) % 1 > 0.18 else -pas(t) + 2 * pas(t) * ((t * 8) % 1) / 0.18
    perso = pose(
        quoi(
            P(ell(-50, -20, 15, 21), ell(50, -20, 15, 21), fill=e, o=lambda t: 1 if cligne(t, 0.62) > 0.5 else 0), P(capsule(-66, -20, -34, -20, 5), capsule(34, -20, 66, -20, 5), fill=e, o=lambda t: 0 if cligne(t, 0.62) > 0.5 else 1),
            P(capsule(-32, 48, 32, 48, 6.5), fill=e, o=lambda t: 1 if int(t * 12) % 2 or t > 0.55 else 0), P(ell(0, 50, 24, 15), fill=e, o=lambda t: 0 if int(t * 12) % 2 or t > 0.55 else 1),
            pal=GRIS, tours=2,
        ),
        main("plate", -1, encre=e, p=lambda t: (-176, 54 + 20 * cran(t)), r=lambda t: -8 + 16 * cran(t), s=0.8), main("plate", 1, encre=e, p=lambda t: (176, 54 - 20 * cran(t)), r=lambda t: 8 + 16 * cran(t), s=0.8),
        y=342, s=0.84, r=lambda t: 5 * cran(t), dy=lambda t: -8 * abs(cran(t)), dx=lambda t: 4 * cran(t),
    )
    alerte = G(P(D("M-19 -62C-19 -78 19 -78 19 -62L12 12C10 22 -10 22 -12 12Z"), ell(0, 48, 17), fill=Grad(0, -70, 0, 64, (0, "#fff27a"), (1, "#ffae1f")), line=e, w=22), P(capsule(-6, -58, -4, -10, 3.5), fill="#ffffff", o=0.9),
               p=lambda t: (256, 76 - 10 * abs(osc(t, 1.5))), s=lambda t: (0.94 * (0.24 + 0.76 * abs(math.cos(TAU * t * 0.5 * 2))), 0.94))
    ligne = lambda x0, x1, y, d: P(lambda t: capsule(x0, y, x0 + max(1, (x1 - x0) * min(1, max(0, (t - d) / 0.16))), y, 7.5), fill="#5b6472", o=lambda t: 1 if t > d else 0)
    cadre_ = G(
        P(D("M-216 -52C-216 -62 -210 -68 -200 -68L200 -68C210 -68 216 -62 216 -52L216 52C216 62 210 68 200 68L-200 68C-210 68 -216 62 -216 52Z"), fill="#f7f1f1", line=e, w=24), P(D("M-196 -48L196 -48L196 48L-196 48Z"), line="#ef4444", w=9),
        ligne(-168, 120, -20, 0.04), ligne(-168, 40, 14, 0.24), P(D("M150 16L178 16L164 34Z"), fill="#dc2626", o=lambda t: 1 if t > 0.46 and int(t * 10) % 2 else 0), p=(256, 424),
    )
    return [[perso, alerte, cadre_]], sec, 0.50


def rateau():
    """Se prendre un râteau, au sens propre : il arrivait avec des fleurs."""
    sec = 2.6
    e = NUIT
    frappe = 0.30
    leve = lambda t: keys(t, (0, 0), (0.20, 0), (frappe, 1, "in"), (0.36, 0.88, "out"), (0.42, 1, "in"), (0.62, 1), (0.76, 0, "in"), (0.80, 0.06, "out"), (0.84, 0, "in"), (1, 0))
    sonne = lambda t: 1 if frappe < t < 0.80 else 0
    recul = follow(lambda t: 1 if frappe < t < 0.46 else 0, sec, 2.6, 0.26)
    b = lambda t: -0.20 * recul(t) + 0.05 * osc(t, 3) * sonne(t)
    fleurs = [(-20, -58, "#ff4b6a"), (18, -70, "#ffd23c"), (46, -46, "#ff8ac2")]
    bouquet = G(
        P(*[D(f"M8 30C6 0 {x * 0.7} -20 {x} {y}") for x, y, _ in fleurs], line=e, w=22), P(*[D(f"M8 30C6 0 {x * 0.7} -20 {x} {y}") for x, y, _ in fleurs], line="#49b84f", w=9),
        *[G(P(*[ell(13 * math.cos(TAU * i / 5), 13 * math.sin(TAU * i / 5), 11) for i in range(5)], fill=c, line=e, w=13), P(ell(0, 0, 9), fill="#fff3b8"), p=(x, y)) for x, y, c in fleurs],
        P(D("M-22 6L42 2L18 60L-2 60Z"), fill=Grad(-20, 0, 40, 60, (0, "#fff6e8"), (1, "#e8c9a0")), line=e, w=18),
    )
    perso = pose(
        quoi(
            G(yeux_quoi(ouvert=1, regard=(12, 6), pupille=0.86), o=lambda t: 1 - sonne(t)),
            G(*[P(D(f"M{60 * c - 26} -40L{60 * c + 26} 6"), D(f"M{60 * c + 26} -40L{60 * c - 26} 6"), line=e, w=15) for c in (-1, 1)], o=sonne),
            sourcils(BLEU, ecart=66, y=-94, r=lambda t: -12 - 10 * sonne(t), s=0.85),
            P(ell(-108, 36, 24, 14), ell(112, 36, 24, 14), fill="#ffb3c4", o=0.85),
            G(bouche(BLEU, x=0, y=48, w=52, sourire=22, ouvre=30, dents=0, langue=0.5, croc=0), dents_lapin(0, 52, 0.72), o=lambda t: 1 - sonne(t)),
            P(lambda t: smooth([(-46, 62 + 5 * osc(t, 4)), (-16, 54 - 5 * osc(t, 4)), (16, 66 + 5 * osc(t, 4)), (46, 56 - 5 * osc(t, 4))], closed=False), line=e, w=13, o=sonne),
            b=b, tours=3,
        ),
        G(bouquet, main("poing", -1, encre=e, p=(8, 34), s=0.8), p=lambda t: (-160 - 10 * recul(t), 64 + 14 * recul(t)), r=lambda t: -14 - 20 * recul(t)),
        x=232, y=430, dy=lambda t: keys(t, (0, 0), (0.10, -18, "out"), (0.20, 0, "in"), (1, 0)), ecrase=lambda t: 0.06 * recul(t), s=0.94,
    )
    fer = Grad(-60, 0, 60, 20, (0, "#ff7a5a"), (1, "#c4242c"))
    outil = G(
        P(capsule(0, -10, 0, -306, 11), fill=Grad(-10, 0, 12, 0, (0, "#f2c07a"), (1, "#b3743a")), line=e, w=20),
        P(*[capsule(x, 4, x, 40, 6) for x in range(-60, 61, 24)], capsule(-66, 0, 66, 0, 11), fill=fer, line=e, w=18), P(capsule(-54, -3, 40, -3, 2.5), fill="#ffd0bc"),
        a=(0, 14), p=lambda t: (250, 446), r=lambda t: 86 * (1 - leve(t)), s=lambda t: (0.42 + 0.58 * abs(math.cos(math.radians(60 * (1 - leve(t))))), 0.86),
    )
    choc_ = G(boum(98, 11), p=(250, 196), s=lambda t: ease(min(1, max(0, t - frappe + 0.005) / 0.05), "out"), o=lambda t: 1 if frappe - 0.004 < t < 0.40 else 0, r=10)
    etoiles = [G(etoile(24, 0.42, 5, fill="#ffd23c", line=e, w=13), p=lambda t, i=i: (232 + 128 * math.cos(TAU * (2 * t + i / 3)), 172 + 26 * math.sin(TAU * (2 * t + i / 3))), s=lambda t, i=i: 0.9 + 0.2 * math.sin(TAU * (2 * t + i / 3)), o=lambda t: 1 if 0.40 < t < 0.78 else 0) for i in range(3)]
    petales = [vole(P(ell(0, 0, 13, 8), fill=c, line=e, w=8), 90, 300, vx, -90, frappe + 0.01 * i, 0.40, g=230, r=(0, 200 * (-1) ** i), fondu=0.4) for i, (c, vx) in enumerate((("#ff4b6a", -44), ("#ffd23c", 30), ("#ff8ac2", 70), ("#ff4b6a", 6)))]
    return [[ombre_sol(232, 452), perso, *petales, choc_, outil, *etoiles]], sec, 0.44


CHAT = {"encre": "#2a1f2b", "peau": Grad(-130, -130, 130, 140, (0, "#ffffff"), (0.5, "#ece2e4"), (1, "#b9a5b4")), "ombre": "#6b5468", "reflet": "#ffffff",
        "paupiere": "#d9cbd2", "joue": "#ffb3c4", "iris": Grad(0, -50, 0, 50, (0, "#2b3f7a"), (1, "#5fb8ff")), "bouche": "#4c1424", "langue": "#ff8fa0"}


def chat():
    """« T'inquiète, ça va. » Le chat qui pleure en levant le pouce."""
    sec = 2.4
    e = CHAT["encre"]
    tremble = lambda t: osc(t, 16)
    sanglot = lambda t: max(0.0, osc(t, 2)) ** 2
    ressort = follow(sanglot, sec, 3.0, 0.3)
    pouce = lambda t: keys(t, (0, 0), (0.30, 0), (0.38, 1, "back"), (0.62, 0.86), (0.70, 1, "back"), (1, 0))
    oreille = lambda c: G(P(D("M-54 40C-52 -20 -30 -76 -8 -100C22 -76 50 -30 58 20Z"), fill=CHAT["peau"], line=e, w=24), P(D("M-30 22C-28 -14 -16 -46 -6 -62C10 -44 28 -16 34 10Z"), fill="#ff9fb0"),
                          p=(c * 92, -104), s=(1 if c < 0 else -1, 1), r=lambda t: c * (10 + 7 * ressort(t)))
    tete = smooth([(0, -138), (84, -128), (146, -70), (164, 10), (132, 84), (62, 122), (0, 128), (-62, 122), (-132, 84), (-164, 10), (-146, -70), (-84, -128)])
    tigre = [D("M-12 -134C-10 -108 -6 -92 0 -84C6 -92 10 -108 12 -134Z"), D("M-52 -130C-46 -108 -38 -96 -30 -90C-28 -104 -30 -120 -34 -134Z"), D("M52 -130C46 -108 38 -96 30 -90C28 -104 30 -120 34 -134Z")]

    def oeil_(c):
        niveau = lambda t: 24 + 3 * osc(t, 3, 0.2 * c)
        return G(
            P(ell(0, 0, 52, 58), fill="#1b1426", line=e, w=20), P(D("M-46 14C-30 60 30 60 46 14C26 34 -26 34 -46 14Z"), fill="#3f6fd6"), P(D("M-34 34C-18 54 18 54 34 34C16 44 -16 44 -34 34Z"), fill="#8fd6ff"),
            P(lambda t: ell(-16 + 1.5 * tremble(t), -20, 18, 20), fill="#ffffff"), P(lambda t: ell(18 - 1.5 * tremble(t), 6, 10, 11), ell(-22, 16, 6, 6), fill="#ffffff"),
            P(lambda t: smooth([(-50, 26), (-26, niveau(t) + 6), (0, niveau(t) + 2), (26, niveau(t) + 6), (50, 26), (34, 56), (0, 66), (-34, 56)], sharp=(0, 4)), fill="#bfeaff", o=0.85),
            p=(c * 72, -14),
        )

    fleuve = lambda c: P(lambda t: smooth([(c * 92 - 13, 34), (c * 98 - 15 + 2 * osc(t, 4), 70), (c * 94 - 14, 112), (c * 94 + 12, 114), (c * 102 + 13 + 2 * osc(t, 4, 0.3), 72), (c * 92 + 14, 34)], sharp=(0, 2, 3, 5)), fill=Grad(0, 30, 0, 120, (0, "#d8f4ff"), (1, "#58c0ff")), line="#2a6fa8", w=9)
    perso = pose(
        oreille(-1), oreille(1), P(tete, fill=CHAT["peau"], line=e, w=24), P(*tigre, fill="#a08a9c"),
        P(D("M-164 20C-150 90 -90 128 0 128C90 128 150 90 164 20C130 70 60 96 0 96C-60 96 -130 70 -164 20Z"), fill=CHAT["ombre"], o=0.28), P(D("M-132 -56C-122 -92 -96 -112 -70 -118"), line="#ffffff", w=15, o=0.9),
        P(*[capsule(c * 128, y, c * 186, y + d, 3) for c in (-1, 1) for y, d in ((40, -10), (56, 4), (72, 20))], fill=e, line=e, w=3),
        oeil_(-1), oeil_(1),
        *[G(P(D("M-34 8C-18 -10 14 -14 34 -4C36 4 30 8 22 6C4 2 -12 6 -26 16C-34 18 -38 12 -34 8Z"), fill=e), p=lambda t, c=c: (c * 74, -96 - 8 * ressort(t)), r=lambda t, c=c: c * (22 + 8 * ressort(t)), s=(1 if c < 0 else -1, 1)) for c in (-1, 1)],
        fleuve(-1), fleuve(1),
        P(D("M-13 34C-6 28 6 28 13 34C12 44 4 48 0 50C-4 48 -12 44 -13 34Z"), fill="#ff8fa8", line=e, w=11),
        P(lambda t: smooth([(-42, 76 + 2 * tremble(t)), (-26, 64 - 2 * tremble(t)), (-10, 74 + 2 * tremble(t)), (0, 62), (10, 74 - 2 * tremble(t)), (26, 64 + 2 * tremble(t)), (42, 76 - 2 * tremble(t))], closed=False, tension=0.42), line=e, w=12),
        x=236, y=420, dy=lambda t: -7 * ressort(t), ecrase=lambda t: -0.03 * ressort(t),
    )
    patte = main("pouce", 1, encre=e, couleur=Grad(-40, -70, 30, 50, (0, "#ffffff"), (0.55, "#f3e9ea"), (1, "#c9b5c2")), manchette=False,
                 p=lambda t: (404, 398 - 18 * pouce(t) + 1.6 * tremble(t)), r=lambda t: 10 - 12 * pouce(t), s=lambda t: 1.18 + 0.16 * pouce(t))
    gouttes = [vole(goutte(0.8, line="#2a6fa8", w=8), 236 + c * 98, 398, c * 26, 6, d, 0.2, g=52, fondu=0.4) for c, d in ((-1, 0.1), (1, 0.32), (-1, 0.55), (1, 0.78))]
    return [[ombre_sol(236, 462, 124), perso, *gouttes, patte]], sec, 0.42


PIGEON = {"encre": "#232838", "peau": Grad(-110, -150, 120, 160, (0, "#d3dcec"), (0.5, "#9aa8c4"), (1, "#5f6c8e")), "ombre": "#39415c", "reflet": "#ffffff",
          "paupiere": "#8792b0", "joue": "#ff9c8c", "iris": Grad(0, -34, 0, 34, (0, "#ffb52a"), (1, "#ef4444")), "bouche": "#2b2030", "langue": "#ff8fa0"}


def pigeon():
    """« Bof. » Le pigeon parisien hausse les ailes, béret vissé, baguette sous le bras."""
    sec = 2.4
    e = PIGEON["encre"]
    bof = lambda t: keys(t, (0, 0), (0.18, 0), (0.24, -0.15), (0.34, 1, "back"), (0.60, 1), (0.72, 0, "io"), (1, 0))
    suit = follow(bof, sec, 2.6, 0.3)
    hoche = lambda t: keys(t, (0.74, 0), (0.79, 1), (0.84, 0), (0.89, 1), (0.95, 0), (1, 0)) + keys(t, (0, 0), (0.05, 1), (0.10, 0), (1, 0))
    corps_ = smooth([(0, -30), (62, -8), (128, 60), (140, 120), (96, 170), (0, 182), (-96, 170), (-140, 120), (-128, 60), (-62, -8)])
    raies = [D(f"M{-w} {y}C{-w * 0.4} {y + 15} {w * 0.4} {y + 15} {w} {y}") for w, y in ((92, 74), (108, 104), (104, 134))]
    def aile(c):
        return G(P(D("M-10 -20C36 -34 74 0 92 60C100 96 92 128 76 146C66 142 62 132 60 124C52 136 42 140 34 136C30 128 30 118 30 110C18 114 8 108 4 96C-8 60 -28 10 -10 -20Z"), fill=Grad(0, -30, 60, 140, (0, "#aebbd6"), (1, "#56628a")), line=e, w=22),
                 P(D("M22 40C38 58 48 82 52 104"), D("M44 26C62 48 74 80 76 112"), line=e, w=8, o=0.55), p=lambda t: (c * (100 + 8 * suit(t)), 34 - 22 * suit(t)), s=(c, 1), r=lambda t: -c * (6 + 100 * suit(t)))
    baguette = G(P(capsule(-118, 0, 118, 0, 25), fill=Grad(0, -26, 0, 26, (0, "#ffd890"), (0.5, "#e8a04a"), (1, "#a85f22")), line=e, w=22), P(*[D(f"M{x - 13} 14C{x - 6} 0 {x + 4} -10 {x + 15} -16") for x in (-78, -36, 6, 48, 88)], line="#fff0cf", w=10))
    tete = G(
        P(smooth([(0, -104), (56, -88), (84, -36), (76, 28), (50, 74), (0, 88), (-50, 74), (-76, 28), (-84, -36), (-56, -88)]), fill=PIGEON["peau"], line=e, w=24),
        P(D("M-74 34C-40 58 40 58 74 34L62 72C30 92 -30 92 -62 72Z"), fill=Grad(-70, 40, 70, 80, (0, "#2fc7a0"), (0.5, "#7a5cff"), (1, "#e0468f"))),
        yeux(PIGEON, ecart=40, y=-26, rx=35, ry=38, ouvert=lambda t: 0.52 * cligne(t, 0.12, 0.80) + 0.1 * suit(t), pente=-0.05, bas=0.06, regard=lambda t: (16 * suit(t), -14 * suit(t) + 4), pupille=0.78),
        P(D("M-19 2C-14 -10 14 -10 19 2C17 12 9 15 0 15C-9 15 -17 12 -19 2Z"), fill="#ffffff", line=e, w=13), P(lambda t: smooth([(-15, 13), (0, 10), (15, 13), (8, 38 + 6 * suit(t)), (0, 50 + 8 * suit(t)), (-8, 38 + 6 * suit(t))], sharp=(0, 2, 4)), fill="#6d5a68", line=e, w=13),
        G(P(D("M-88 6C-110 -18 -84 -62 -10 -66C62 -70 116 -50 108 -14C104 6 80 10 60 8C20 2 -40 2 -88 6Z"), fill=Grad(-80, -60, 90, 10, (0, "#ff5a5a"), (0.6, "#dc2626"), (1, "#8f1030")), line=e, w=22),
          P(capsule(-4, -66, 2, -84, 6), fill=e, line=e, w=6), P(D("M-66 -28C-56 -44 -34 -52 -14 -54"), line="#ffc0b8", w=11, o=0.8), p=lambda t: (4, -84 - 5 * suit(t)), r=lambda t: -8 - 5 * suit(t)),
        p=lambda t: (13 * hoche(t) * 0.4, -86 - 9 * suit(t) + 12 * hoche(t)), r=lambda t: 13 * suit(t),
    )
    pattes = P(*[capsule(c * 42, 172, c * 42, 194, 7) for c in (-1, 1)], *[capsule(c * 42, 194, c * 42 + d * 24, 204, 7) for c in (-1, 1) for d in (-1, 0, 1)], fill="#ff7a7a", line=e, w=14)
    perso = G(
        pattes, G(baguette, p=lambda t: (92 + 4 * suit(t), 60 - 6 * suit(t)), r=-58), P(corps_, fill=PIGEON["peau"], line=e, w=24),
        P(smooth([(0, 40), (80, 56), (118, 104), (90, 156), (0, 170), (-90, 156), (-118, 104), (-80, 56)]), fill="#fffaf6"), P(*raies, line="#2456d6", w=13),
        P(D("M-128 150C-80 176 80 176 128 150C110 178 50 184 0 184C-50 184 -110 178 -128 150Z"), fill=e, o=0.25),
        G(P(D("M-70 -8C-30 18 30 18 70 -8C82 8 78 26 62 32C24 46 -24 46 -62 32C-78 26 -82 8 -70 -8Z"), D("M34 24C54 40 60 70 54 98L24 92C26 68 24 46 12 34Z"), fill=Grad(-60, 0, 60, 60, (0, "#ff6a5a"), (1, "#b3163f")), line=e, w=20), p=(0, 6)),
        aile(-1), aile(1), tete, p=lambda t: (256, 262 - 8 * suit(t)),
    )
    return [[ombre_sol(y=470, w=112), perso]], sec, 0.46


def moai():
    """Le moaï. Un silence, un sourcil, et la basse qui tombe."""
    sec = 2.6
    e = "#20262e"
    leve = lambda t: keys(t, (0, 0), (0.24, 0), (0.52, 1, "io"), (0.86, 1), (0.94, 0), (1, 0))
    basse = lambda t: max(0.0, 1 - ((t - 0.54) % 1) / 0.22)
    zoom = follow(lambda t: 1 if 0.54 < t < 0.88 else 0, sec, 3.4, 0.3)
    pierre = Grad(-130, -170, 130, 190, (0, "#dfe6ea"), (0.45, "#a4b0b9"), (1, "#5d6a76"))
    face = smooth([(-96, -168), (0, -182), (92, -168), (116, -90), (108, -20), (124, 60), (112, 136), (62, 184), (-40, 190), (-104, 150), (-124, 70), (-112, -20), (-122, -90)], tension=0.30)
    arcade = lambda t: smooth([(-128, -66), (-70, -88), (-8, -74), (40, -84 - 26 * leve(t)), (88, -92 - 34 * leve(t)), (122, -70 - 20 * leve(t)), (112, -44 - 18 * leve(t)), (60, -56 - 16 * leve(t)), (18, -44), (-12, -40), (-66, -52), (-118, -38)], tension=0.30)
    orbite = lambda t: smooth([(26, -48), (58, -58 - 12 * leve(t)), (102, -46 - 14 * leve(t)), (98, -14), (60, -6), (28, -16)])
    fixe_ = smooth([(-104, -40), (-62, -54), (-24, -40), (-26, -14), (-62, -4), (-98, -16)])
    nez = D("M-20 -52C-26 -10 -40 40 -44 58C-48 82 -16 90 6 88C32 90 52 80 46 56C36 30 22 -10 18 -52Z")
    lueur = [G(etoile(26, 0.18, fill="#ffffff"), P(ell(0, 0, 8), fill="#ff4b4b"), p=(x, y), s=lambda t: 1.25 * basse(t) ** 0.6 + 0.001, r=lambda t: 60 * t) for x, y in ((-60, -28), (66, -32))]
    perso = pose(
        cheveux(tuple((x * 0.9, y, w * 0.86, h * 0.74, p, c, d) for x, y, w, h, p, c, d in BANANE), p=(0, -160), y=0, tours=4, force=lambda t: 0.72 + 0.34 * zoom(t)),
        P(D("M-112 -40C-146 -44 -150 60 -118 66Z"), D("M112 -40C146 -44 150 60 116 66Z"), fill="#7d8a95", line=e, w=22),
        P(face, fill=pierre, line=e, w=26), P(D("M112 136C100 172 72 186 0 190C-60 190 -100 164 -112 130C-60 158 60 158 112 136Z"), fill="#3a4550", o=0.35),
        P(orbite, fixe_, fill="#2f3943"), P(ell(-58, -24, 9, 7), ell(66, -28, 9, 7), fill="#e8eef2"),
        P(nez, fill=Grad(-40, -40, 50, 90, (0, "#e8eef1"), (1, "#8a97a2")), line=e, w=17), P(ell(-20, 72, 9, 7), ell(24, 72, 9, 7), fill="#4a5661"),
        P(arcade, fill=Grad(0, -100, 0, -40, (0, "#eef3f5"), (1, "#98a5af")), line=e, w=17),
        P(D("M-58 118C-20 104 30 104 66 118C74 128 66 138 54 138C20 134 -14 134 -46 138C-60 138 -66 126 -58 118Z"), fill="#8a97a2", line=e, w=15), P(D("M-50 126C-14 120 22 120 58 126"), line=e, w=7),
        P(D("M-88 -132L-66 -116L-74 -100"), D("M84 96L96 112L88 128"), line="#5d6a76", w=9), P(ell(-86, 96, 20, 12), ell(-66, 106, 13, 8), ell(80, -128, 15, 9), fill="#7fb069", o=0.9), *lueur,
        y=434, s=lambda t: 0.90 + 0.10 * zoom(t), dx=lambda t: 7 * basse(t) * osc(t, 30),
    )
    ondes = [G(P(ell(0, 0, 150, 160), line="#ff5a3a", w=lambda t, d=d: 14 * (1 - (age(t, d, 0.24) or 0)) + 0.5), p=(256, 262), s=lambda t, d=d: 0.9 + 0.62 * (age(t, d, 0.24) or 0), o=lambda t, d=d: 0.75 * (1 - age(t, d, 0.24)) if age(t, d, 0.24) is not None else 0) for d in (0.54, 0.62)]
    gravats = [vole(P(D("M-9 -5L3 -10L10 2L0 9Z"), fill="#a4b0b9", line=e, w=8), 316 + 13 * i, 196, 14 * (-1) ** i, -20, 0.27 + 0.06 * i, 0.20, g=190, r=(0, 160), fondu=0.3) for i in range(4)]
    return [[ombre_sol(y=452, w=120), *ondes, perso, *gravats]], sec, 0.60


SCENES = {"chouette": chouette, "clown": clown, "pnj": pnj, "rateau": rateau, "chat": chat, "pigeon": pigeon, "moai": moai}
