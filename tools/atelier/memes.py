"""Les memes, joués par QUOI, FEUR et leurs voisins. Même format que feur.py : (calques, secondes, instant de la pose fixe)."""

import math

from effets import EAU, age, boum, cligne, etoile, fumee, mot, sueur, vole
from lottie import TAU, D, G, Grad, P, capsule, ell, follow, keys, osc, smooth, vertical
from rig import BLANC, BLEU, ENCRE, SOL, accroche, bouche, cheveux, corps, dents_lapin, main, ombre_sol, plie, pose, quoi, sourcils, yeux_quoi

NUIT = BLEU["encre"]


def toutvabien():
    """« Tout va bien. » Il boit son café dans l'incendie, avec le cheveu qui brûle comme une mèche de bougie."""
    sec = 3.0
    gorgee = lambda t: keys(t, (0.30, 0), (0.42, 1), (0.58, 1), (0.70, 0), (1, 0))
    b = lambda t: -0.10 * gorgee(t)
    tic = lambda t: 0.34 * max(0.0, 1 - abs((t - 0.16) / 0.03)) + 0.34 * max(0.0, 1 - abs((t - 0.24) / 0.03)) + 0.3 * max(0.0, 1 - abs((t - 0.84) / 0.03))
    flammes = [vertical(-330, 20, "#ff2a1a", "#ff4a1c", "#ff7a1c"), vertical(-260, 20, "#ff7a1a", "#ffa52a", "#ffc83c"), vertical(-180, 20, "#ffd23c", "#ffe88a", "#fffbe0")]
    fond = ((-206, 30, 120, 330, 10, 26, 0.1), (-120, 30, 130, 250, -10, 10, 0.5), (0, 30, 150, 380, -14, 30, 0.8), (118, 30, 130, 268, 12, -10, 0.3), (206, 30, 120, 350, -6, -30, 0.65))
    devant = ((-206, 20, 110, 130, -4, 20, 0.2), (-134, 22, 90, 76, 8, -4, 0.75), (206, 20, 110, 142, 4, -20, 0.45), (140, 22, 90, 84, -8, 6, 0.0))
    tasse = G(
        P(ell(56, 2, 28, 30), line=NUIT, w=34), P(ell(56, 2, 28, 30), line="#ffffff", w=13),
        P(D("M-56 -46C-56 -66 56 -66 56 -46L50 40C48 60 -48 60 -50 40Z"), fill=Grad(-56, -40, 56, 50, (0, "#ffffff"), (1, "#d5cfe4")), line=NUIT, w=22),
        P(ell(0, -47, 47, 12), fill="#6b3a1e", line="#b9b0cc", w=5),
        P(D("M0 38C-38 14 -28 -16 -11 -16C-4 -16 0 -11 0 -6C0 -11 4 -16 11 -16C28 -16 38 14 0 38Z"), fill="#ef4444"),
    )
    perso = pose(
        quoi(
            yeux_quoi(ouvert=lambda t: cligne(t, 0.5, d=0.05), bas=tic, regard=lambda t: (0, 4 * gorgee(t))),
            sourcils(BLEU, ecart=66, y=-92, r=-10, dy=lambda t: -14 * gorgee(t), s=0.8),
            G(bouche(BLEU, x=0, y=52, w=66, sourire=30, ouvre=4, dents=0, langue=0, croc=0, ligne=13), o=lambda t: 0 if gorgee(t) > 0.75 else 1),
            P(ell(-112, 40, 24, 14), ell(112, 40, 24, 14), fill="#ffb3c4", o=0.8), b=b, tours=2,
        ),
        main("poing", -1, encre=NUIT, p=(-150, 104), r=40, s=0.86),
        G(tasse, main("poing", 1, encre=NUIT, p=(84, 4), r=-6, s=0.8), p=lambda t: (104 - 84 * gorgee(t), 96 - 30 * gorgee(t)), r=lambda t: -24 * gorgee(t) + 2 * osc(t, 3)),
        s=0.92, y=SOL + 6,
    )
    meche_ = G(cheveux(((0, 22, 44, 66, 0, 8, 0.0), (-12, 24, 26, 36, -10, 0, 0.5)), [vertical(-60, 20, "#ff4a1c", "#ff8a1c"), vertical(-40, 20, "#ffa52a", "#ffd23c"), vertical(-20, 20, "#fff0a8", "#ffffff")], y=0, tours=6),
               p=lambda t: (256 + 6 * math.sin(TAU * 2 * t) + 76 * -b(t), 214 - 2 * math.cos(TAU * 2 * t)), s=0.85)
    vapeur = [vole(fumee(0.5), 344, 330, 14 * (-1) ** i, -70, 0.0 + 0.12 * i + 0.66, 0.2, s=(0.5, 1.2), fondu=0.6) for i in range(3)]
    braises = [vole(P(ell(0, 0, 6), fill=c), 60 + (i * 131) % 400, 340 - 40 * (i % 3), 24 * (-1) ** i, -240, i / 8, 0.45, fondu=0.5) for i, c in enumerate(("#ffd23c", "#fff0a8") * 4)]
    return [[cheveux(fond, flammes, tours=5, p=(256, SOL + 20)), perso, meche_, *vapeur, sueur(170, 250, 0.08), sueur(356, 236, 0.78), cheveux(devant, flammes, tours=5, p=(256, SOL + 34)), *braises]], sec, 0.02


def lunettes(cx=62, y=-16, r=60, line=NUIT, verre="#bfe6ff"):
    """Verres ronds épais, avec le reflet qui passe."""
    return G(
        P(D(f"M{-cx + r} {y}C{-8} {y - 12} 8 {y - 12} {cx - r} {y}"), D(f"M{-cx - r} {y}L{-cx - r - 22} {y - 10}"), D(f"M{cx + r} {y}L{cx + r + 22} {y - 10}"), line=line, w=14),
        P(ell(-cx, y, r), ell(cx, y, r), fill=verre, o=0.30), P(ell(-cx, y, r), ell(cx, y, r), line=line, w=17),
        P(ell(-cx, y, r - 6), ell(cx, y, r - 6), line="#7a4bd6", w=6),
    )


def nerd():
    """« Euh… techniquement ☝️ » : les lunettes glissent, il les remonte, et il repart de plus belle."""
    sec = 2.8
    glisse = lambda t: keys(t, (0, 0), (0.12, 0), (0.52, 1), (0.60, 1), (0.66, 0, "back"), (1, 0))
    parle = lambda t: (0.5 + 0.5 * osc(t, 11)) * keys(t, (0, 1), (0.50, 1), (0.56, 0), (0.70, 0), (0.76, 1), (1, 1))
    tape = lambda t: keys(t, (0.50, 0), (0.60, 1), (0.66, 1), (0.76, 0), (1, 0))
    b = lambda t: 0.07 * osc(t, 1, 0.1) + 0.05 * tape(t)
    index = lambda t: (190 - 118 * tape(t), keys(t, (0, 6), (0.08, -26, "back"), (0.18, 0), (0.30, -22, "back"), (0.42, 0), (0.60, -8), (0.66, -26), (0.80, 6), (0.88, -26, "back"), (1, 6)))
    perso = pose(
        quoi(
            yeux_quoi(ouvert=lambda t: min(0.72, cligne(t, 0.32, 0.9)), pupille=0.86, regard=lambda t: (4, 6 * glisse(t))),
            sourcils(BLEU, ecart=64, y=-98, r=-14, dy=lambda t: -12 * parle(t) - 6 * tape(t), s=0.84),
            bouche(BLEU, x=0, y=60, w=lambda t: 32 + 8 * parle(t), sourire=lambda t: 8 - 6 * parle(t), ouvre=lambda t: 8 + 30 * parle(t), dents=0, langue=0.4, croc=0),
            dents_lapin(0, 65, 0.86),
            G(lunettes(), p=lambda t: (0, 26 * glisse(t)), r=lambda t: 3.5 * glisse(t)),
            G(P(D("M-28 -46L-52 -10L-36 -10L-12 -46Z"), D("M0 -46L-24 -10L-18 -10L6 -46Z"), fill="#ffffff", o=0.9), p=lambda t: (-62 + 18 * age_(t), -14), o=lambda t: math.sin(math.pi * age_(t)) if age(t, 0.64, 0.16) is not None else 0),
            G(P(D("M-28 -46L-52 -10L-36 -10L-12 -46Z"), D("M0 -46L-24 -10L-18 -10L6 -46Z"), fill="#ffffff", o=0.9), p=lambda t: (62 + 18 * age_(t), -14), o=lambda t: math.sin(math.pi * age_(t)) if age(t, 0.64, 0.16) is not None else 0),
            P(ell(-112, 46, 20, 12), ell(112, 46, 20, 12), fill="#ffb3c4", o=0.8), b=b, tours=2,
        ),
        main("poing", -1, encre=NUIT, p=lambda t: (-168, 84 + 3 * osc(t, 3)), r=30, s=0.86),
        main("index", -1, encre=NUIT, p=index, r=lambda t: 6 - 34 * tape(t), s=1.02),
        ecrase=lambda t: 0.02 * osc(t, 4),
    )
    return [[ombre_sol(), perso]], sec, 0.09


def age_(t):
    return age(t, 0.64, 0.16) or 0


def popcorn():
    """Lunettes 3D sur le nez, il se régale du drame : il pioche, il croque, il ne perd pas une miette."""
    sec = 2.0
    prend = lambda t: keys(t % 0.5 * 2, (0, 0), (0.30, 0), (0.62, 1), (0.74, 1), (1, 0))  # deux poignées par boucle
    croque = lambda t: 0.5 + 0.5 * osc(t, 8)
    suit = lambda t: keys(t, (0, 13), (0.36, 13), (0.46, -13), (0.86, -13), (0.96, 13), (1, 13))
    b = lambda t: 0.05 * suit(t) / 13
    grain = lambda x, y, r=0, k=1.0: G(P(ell(-11, 2, 13), ell(9, -5, 14), ell(8, 11, 12), ell(-6, -11, 11), fill=Grad(-20, -20, 20, 20, (0, "#fffdf0"), (1, "#ffe08a")), line=ENCRE, w=12), P(D("M-4 0C0 6 8 4 9 -3"), line="#e8a53a", w=5), p=(x, y), r=r, s=k)
    seau = G(
        *(grain(x, y, x * 3) for x, y in ((-54, -62), (-18, -74), (20, -72), (56, -60), (-36, -52), (2, -56), (38, -50))),
        P(D("M-84 -44L84 -44L62 88L-62 88Z"), fill="#fffaf6", line=ENCRE, w=24),
        P(*(D(f"M{x0} -44L{x0 + 34} -44L{x0 * 0.74 + 25:.0f} 88L{x0 * 0.74:.0f} 88Z") for x0 in (-84, -17, 50)), fill=Grad(-80, 0, 80, 80, (0, "#ff5a52"), (1, "#c3173c"))),
        P(D("M-84 -44L84 -44L62 88L-62 88Z"), line=ENCRE, w=12),
    )
    verres = G(
        P(D("M-112 -52L-14 -50C-8 -50 8 -50 14 -50L112 -52L106 26C104 34 30 36 24 28L10 -4C4 -12 -4 -12 -10 -4L-24 28C-30 36 -104 34 -106 26Z"), fill="#ffffff", line=ENCRE, w=20),
        G(P(ell(-60, -10, 15, 17), ell(60, -10, 15, 17), fill="#1a060c"), P(ell(-65, -16, 5), ell(55, -16, 5), fill="#ffffff"), p=lambda t: (suit(t), 0)),
        P(D("M-98 -40L-20 -38L-32 20L-94 20Z"), fill=Grad(-98, -40, -30, 20, (0, "#ff5a6a"), (1, "#e01f4a")), o=0.55), P(D("M98 -40L20 -38L32 20L94 20Z"), fill=Grad(20, -40, 98, 20, (0, "#39e0ff"), (1, "#1683e8")), o=0.55),
        P(D("M-78 -30L-90 -6"), D("M-64 -30L-82 6"), D("M44 -30L32 -6"), D("M58 -30L40 6"), line="#ffffff", w=7, o=0.85), p=(0, -14),
    )
    ouvre = lambda t: keys(t % 0.5 * 2, (0, 0.2), (0.48, 0.2), (0.60, 1), (0.72, 1), (0.78, 0), (1, 0.2))
    machoire = lambda t: 8 + 46 * ouvre(t) + 10 * croque(t) * (1 - ouvre(t))
    perso = pose(
        cheveux(p=lambda t: plie(0, -118, b(t)), r=lambda t: 40 * b(t), tours=3), corps(b=b),
        accroche(
            verres, sourcils(y=-96, r=-8, dy=lambda t: -8 - 6 * ouvre(t)), bouche(x=0, y=48, w=lambda t: 40 + 4 * ouvre(t), sourire=6, ouvre=machoire, dents=0.3, langue=0.5), y=0, b=b, dy=-22,
        ),
        dy=lambda t: -3 * croque(t),
    )
    poignee = lambda t: (334 - 66 * prend(t), 410 - 100 * prend(t))
    bras = G(G(grain(-6, -36, 0, 0.9), grain(18, -30, 50, 0.7), o=lambda t: 1 if 0.28 < (t % 0.5) * 2 < 0.70 else 0), main("poing", 1, s=0.88), p=poignee, r=lambda t: -30 * prend(t))
    miettes = [vole(P(ell(0, 0, 6), fill="#ffe08a", line=ENCRE, w=5), 256 + 20 * c, 330, c * 60, -30, n, 0.2, g=120, fondu=0.2) for n in (0.37, 0.41, 0.87, 0.91) for c in (-1, 1)]
    saute = [vole(grain(0, 0, 0, 0.8), 232, 370, -44 - 20 * i, -150, n, 0.36, g=200, r=(0, -160), fondu=0.15) for i, n in enumerate((0.16, 0.62))]
    return [[ombre_sol(), perso, *miettes, *saute, G(seau, p=(248, 436), r=lambda t: 1.5 * osc(t, 4), s=0.92), main("poing", -1, p=(172, 456), r=62, s=0.86), bras]], sec, 0.10


def chargement():
    """Le cerveau charge. Son unique cheveu tourne comme un sablier, bloqué à 99 %."""
    sec = 2.4
    vide = lambda t: 0.5 + 0.5 * osc(t, 1)
    roue = []
    for i in range(10):
        a = TAU * i / 10
        roue.append(P(capsule(42 * math.sin(a), -42 * math.cos(a), 62 * math.sin(a), -62 * math.cos(a), 8), fill="#ffffff", o=lambda t, i=i: 0.18 + 0.82 * (1 - ((3 * t - i / 10) % 1)) ** 1.6))
    roue_fond = [P(*(capsule(42 * math.sin(TAU * i / 10), -42 * math.cos(TAU * i / 10), 62 * math.sin(TAU * i / 10), -62 * math.cos(TAU * i / 10), 8) for i in range(10)), fill="#54689c", line=NUIT, w=20)]
    perso = pose(
        quoi(
            G(yeux_quoi(regard=(0, 0), ouvert=1, pupille=0.001)),
            G(P(ell(0, 0, 17, 20), fill="#0f1730"), P(ell(-6, -8, 6), fill="#ffffff"), p=lambda t: (-62 - 14 * osc(t, 1), -18 - 12 * osc(t, 1, 0.25))),
            G(P(ell(0, 0, 17, 20), fill="#0f1730"), P(ell(-6, -8, 6), fill="#ffffff"), p=lambda t: (62 + 14 * osc(t, 1, 0.1), -18 + 14 * osc(t, 1, 0.35))),
            bouche(BLEU, x=4, y=66, w=lambda t: 34 + 2 * vide(t), sourire=0, ouvre=lambda t: 26 + 8 * vide(t), dents=0, langue=0.62, croc=0), dents_lapin(4, 66, 0.72),
            G(P(lambda t: capsule(34, 88, 34, 100 + 34 * keys(t, (0, 0.2), (0.7, 1), (0.8, 0), (1, 0.2)), 6, 9), fill=EAU, line=NUIT, w=8)),
            tete=False, b=lambda t: 0.05 * osc(t, 1),
        ),
        ecrase=lambda t: 0.02 * osc(t, 2), y=SOL - 58, s=0.9,
    )
    barre = G(
        P(capsule(-150, 0, 150, 0, 25), fill="#ffffff", line=NUIT, w=22),
        P(lambda t: capsule(-150, 0, 116 + 14 * keys(t, (0, 0), (0.4, 1), (0.46, 0), (0.82, 1), (0.88, 0), (1, 0)), 0, 16), fill=Grad(-150, 0, 150, 0, (0, "#ff8a1a"), (1, "#ef4444"))),
        P(D("M-140 -6L96 -6"), line="#ffffff", w=6, o=0.55), p=(256, 470),
    )
    return [[perso, G(*roue_fond, *roue, p=lambda t: (256 + 7 * osc(t, 1), 88)), barre]], sec, 0.05


def bonk():
    """BONK. La batte de FEUR, la tête de QUOI, les étoiles."""
    sec = 1.8
    frappe = lambda t: keys(t, (0, 1), (0.10, 1), (0.40, 0), (0.80, -0.22), (0.93, 1, "in"), (1, 1))
    impact = follow(lambda t: 1 if t > 0.93 or t < 0.10 else 0, sec, 3.6, 0.2)
    sonne = lambda t: keys(t, (0, 1), (0.62, 1), (0.80, 0), (0.93, 1), (1, 1))
    batte = G(
        P(D("M-16 150L16 150L18 40C22 0 40 -40 40 -110C40 -160 -40 -160 -40 -110C-40 -40 -22 0 -18 40Z"), fill=Grad(-40, 0, 40, 0, (0, "#ffcf8a"), (0.5, "#e59a4a"), (1, "#a65a22")), line=ENCRE, w=24),
        P(D("M-20 -112C-20 -80 -12 -40 -6 -10"), line="#ffeac4", w=11, o=0.8), P(D("M-16 96L16 90"), D("M-16 116L16 110"), D("M-16 136L16 130"), line="#7a3a14", w=8),
        P(capsule(-22, 156, 22, 156, 12), fill="#c8772e", line=ENCRE, w=18),
    )
    b = lambda t: 0.10 * osc(t, 3) * sonne(t)
    perso = pose(
        quoi(
            P(ell(-62, -18, 45, 52), ell(62, -18, 45, 52), fill=BLANC, line=NUIT, w=11),
            *(G(G(P(spirale(0, 0, 3, 34, 2.4), line=NUIT, w=9), r=lambda t, c=c: c * 720 * t), p=(c * 62, -18), o=lambda t: 1 if sonne(t) > 0.4 else 0) for c in (-1, 1)),
            *(G(P(ell(0, 0, 15, 18), fill="#0f1730"), P(ell(-5, -7, 5), fill="#ffffff"), p=lambda t, c=c: (c * 54, -30), o=lambda t: 0 if sonne(t) > 0.4 else 1) for c in (-1, 1)),
            sourcils(BLEU, ecart=66, y=-92, r=-18, dy=lambda t: 12 * impact(t), s=0.8),
            bouche(BLEU, x=0, y=58, w=lambda t: 30 + 22 * sonne(t), sourire=lambda t: -4 - 6 * sonne(t), ouvre=lambda t: 12 + 34 * sonne(t), dents=0, langue=0.6, croc=0), dents_lapin(0, 54, 0.78),
            b=b, tours=3,
        ),
        ecrase=lambda t: 0.19 * impact(t), x=206,
    )
    bosse = G(P(ell(0, 0, 34, 40), fill=Grad(-20, -30, 20, 30, (0, "#ffc2cc"), (1, "#ff6a80")), line=NUIT, w=20), P(ell(-10, -14, 7, 10), fill="#ffffff", o=0.8), p=lambda t: (246, 176 + 48 * impact(t)), s=lambda t: keys(t, (0, 0.2), (0.12, 0.3), (0.34, 1, "back"), (0.74, 1), (0.90, 0.2), (1, 0.2)))
    arme = G(batte, main("poing", -1, p=(6, 128), r=8, s=1.0), a=(0, 150), p=(438, 176), r=lambda t: 22 - 94 * frappe(t), s=0.82)
    clac = G(boum(104, 10, vertical(-90, 90, "#fff6b8", "#ffd23c", "#ff9a24"), w=18), G(mot("BONK", 74, fill="#ef4444", w=16), p=(0, 27)), p=(196, 96), s=lambda t: keys(t, (0, 1.25), (0.22, 1.2), (0.34, 0.001), (0.93, 0.001), (0.96, 1.4, "out"), (1, 1.25)), r=-8)
    etoiles = [G(etoile(24, 0.46, 5, "#ffd23c", ENCRE, 10), p=lambda t, i=i: (206 + 140 * math.cos(TAU * (t + i / 3)), 168 + 26 * math.sin(TAU * (t + i / 3)) + 40 * impact(t)), s=lambda t, i=i: 0.75 + 0.25 * math.sin(TAU * (t + i / 3)), o=lambda t: 1 if 0.30 < t < 0.88 else 0) for i in range(3)]
    return [[ombre_sol(x=206), perso, bosse, *etoiles, arme, clac]], sec, 0.03


def spirale(x, y, r0, r1, tours, sens=1, n=16):
    pts = [(x + sens * (r0 + (r1 - r0) * i / n) * math.cos(TAU * tours * i / n), y + (r0 + (r1 - r0) * i / n) * math.sin(TAU * tours * i / n)) for i in range(n + 1)]
    return smooth(pts, closed=False)


def question():
    """« Quoi ? » L'erreur de débutant : QUOI pose la question, en toute innocence."""
    sec = 2.4
    monte = lambda t: keys(t, (0, 0), (0.06, 0), (0.16, 1, "back"), (0.84, 1), (0.92, 0, "in"), (1, 0))
    penche = lambda t: keys(t, (0, 0), (0.08, 0), (0.20, 1, "back"), (0.46, 1), (0.56, -1, "io"), (0.82, -1), (0.94, 0), (1, 0))
    suit = follow(penche, sec, 2.6, 0.3)
    parle = lambda t: abs(osc(t, 5)) if 0.08 < t < 0.34 else 0
    perso = pose(
        quoi(
            yeux_quoi(ouvert=lambda t: cligne(t, 0.50, 0.90), regard=lambda t: (10 * suit(t), -8 - 6 * monte(t)), pupille=0.86),
            sourcils(BLEU, ecart=66, y=-94, r=lambda t: -10, r2=lambda t: -10 - 16 * monte(t), dy=lambda t: -6 * monte(t), dy2=lambda t: -20 * monte(t), s=0.85),
            P(ell(-112, 40, 24, 14), ell(112, 40, 24, 14), fill="#ffb3c4", o=0.8),
            bouche(BLEU, x=0, y=56, w=lambda t: 34 + 6 * parle(t), sourire=6, ouvre=lambda t: 12 + 34 * parle(t), dents=0, langue=0.5, croc=0), dents_lapin(0, 58, 0.62), b=lambda t: 0.10 * suit(t), tours=2,
        ),
        main("plate", -1, encre=NUIT, p=lambda t: (-172, 74 - 22 * monte(t)), r=lambda t: -20 - 18 * monte(t), s=0.86), main("plate", 1, encre=NUIT, p=lambda t: (172, 74 - 22 * monte(t)), r=lambda t: 20 + 18 * monte(t), s=0.86),
        r=lambda t: 7 * suit(t), y=446, s=0.94,
    )
    lettres = lambda i, x: {"s": lambda t: max(0.001, keys(t, (0, 0), (0.06 + 0.035 * i, 0), (0.15 + 0.035 * i, 1, "back"), (0.82, 1), (0.90, 0, "in"), (1, 0))), "p": lambda t: (x * 0, 7 * osc(t, 2, 0.12 * i)), "r": lambda t: 4 * osc(t, 2, 0.12 * i)}
    texte = G(mot("QUOI ?", 118, fill=Grad(0, -86, 0, 0, (0, "#ffffff"), (1, "#a9d3ff")), line=NUIT, w=30, bouge=lettres), p=(256, 128), r=-4)
    return [[ombre_sol(), perso, texte]], sec, 0.30


SCENES = {"quoi": question, "toutvabien": toutvabien, "nerd": nerd, "popcorn": popcorn, "chargement": chargement, "bonk": bonk}
