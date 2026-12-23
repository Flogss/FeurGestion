"""FEUR, la suite : les états rares et les situations absurdes. Même format que feur.py."""

import math

from effets import EAU, OR, age, boum, cligne, etoile, fumee, goutte, peigne, scintille, sueur, vole
from lottie import TAU, D, G, Grad, P, capsule, ease, ell, follow, keys, mix, move, osc, smooth, vertical
from rig import (BANANE, BAS, BLANC, BLEU, ENCRE, FEU, ROUGE, SOL, accroche, bouche, cheveu, cheveux, corps, dents_lapin, main, oeil, ombre_sol, plie, pose,
                 quoi, sourcils, yeux, yeux_fermes, yeux_quoi)


def spirale(rayon, tours=2.6, sens=1, n=22):
    """Une spirale ouverte, du centre vers le bord."""
    return smooth([(rayon * i / n * math.cos(sens * TAU * tours * i / n), rayon * i / n * math.sin(sens * TAU * tours * i / n)) for i in range(1, n + 1)], closed=False, tension=0.4)


def canard():
    """Un canard de bain, seul dans l'espace."""
    e = ENCRE
    return G(
        P(D("M-50 -4C-66 -14 -74 -4 -66 10C-58 44 40 48 50 14C56 -8 30 -16 12 -10C24 -24 22 -56 -6 -58C-32 -60 -44 -34 -32 -14C-38 -8 -44 -4 -50 -4Z"), fill=Grad(-40, -50, 30, 40, (0, "#fff27a"), (1, "#ffb81f")), line=e, w=18),
        P(D("M12 -40C30 -46 40 -38 40 -32C34 -24 20 -24 10 -28Z"), fill="#ff7a1f", line=e, w=12),
        P(ell(-6, -40, 6), fill=e), P(D("M-30 8C-14 22 12 20 22 4"), line="#e08a10", w=8),
    )


def donut():
    """Un donut qui a croisé sa route."""
    grains = [capsule(34 * math.cos(a), 30 * math.sin(a), 34 * math.cos(a) + 9 * math.cos(a * 3), 30 * math.sin(a) + 9 * math.sin(a * 3), 3.6) for a in [TAU * i / 8 + 0.2 for i in range(8)]]
    return G(
        P(ell(0, 0, 52, 46), fill="#e8a45a", line=ENCRE, w=18), P(ell(0, -4, 47, 39), fill=Grad(-30, -30, 30, 40, (0, "#ff9ad0"), (1, "#f0468f"))),
        P(*grains[::2], fill="#fff6c8"), P(*grains[1::2], fill="#6fe3ff"), P(ell(0, -2, 15, 11), fill=ENCRE),
    )


def perche():
    """Complètement perché : il flotte, les yeux en spirale, avec un canard et un donut en orbite."""
    sec = 3.0
    b = lambda t: 0.20 * osc(t) + 0.10 * osc(t, 2, 0.2)
    tangue = follow(lambda t: 60 * b(t), sec, 1.6, 0.2)
    acide = ([vertical(-150, 30, "#7a2cff", "#c93bff", "#ff5ab8"), vertical(-120, 30, "#ff4fa8", "#ff8ac2", "#ffc24a"), vertical(-80, 30, "#ffe25a", "#fff6b8", "#ffffff")],
             [vertical(-150, 30, "#0a8cff", "#16d0ff", "#5af0d0"), vertical(-120, 30, "#2ce0f0", "#8af5d8", "#f4f06a"), vertical(-80, 30, "#f0ff9a", "#ffffff", "#ffffff")])
    sommet = lambda t: plie(0, -118, b(t))

    def globe(cote):
        x = 60 * cote
        r = lambda t: 1 + 0.10 * osc(t, 2, 0.25 * cote)
        return G(P(ell(0, 0, 53, 56), fill=BLANC, line=ENCRE, w=20), G(P(spirale(45, sens=cote), line="#8a2be2" if cote < 0 else "#e0218a", w=10), r=lambda t: 360 * cote * ((2 * t) % 1)), p=(x, -16), s=r)

    langue = lambda t: smooth([(4, 60), (32, 58), (38 + 5 * osc(t, 3), 98), (22 + 8 * osc(t, 3), 124), (4 + 5 * osc(t, 3), 100)])
    perso = pose(
        cheveux(BANANE, acide[0], p=sommet, r=tangue, y=0, tours=3, vent=1.8),
        cheveux(BANANE, acide[1], p=sommet, r=tangue, y=0, tours=3, vent=1.8, o=lambda t: 0.5 - 0.5 * osc(t, 1, 0.21)),
        corps(b=b),
        accroche(
            globe(-1), globe(1), sourcils(r=-14, dy=lambda t: -10 + 8 * osc(t, 1), dy2=lambda t: -10 - 8 * osc(t, 1)),
            P(lambda t: smooth([(-64, 48 + 6 * osc(t, 2)), (-34, 66 - 8 * osc(t, 2)), (0, 56 + 8 * osc(t, 2)), (36, 66 - 8 * osc(t, 2)), (68, 44 + 6 * osc(t, 2))], closed=False), line=ENCRE, w=13),
            P(langue, fill="#ff6f80", line=ENCRE, w=13), P(lambda t: capsule(21, 74, 23 + 5 * osc(t, 3), 98, 2.5), fill="#c93a56"),
            P(ell(-116, 34, 24, 13), ell(116, 34, 24, 13), fill="#ff9ad0", o=0.75), y=0, b=b,
        ),
        main("ouverte", -1, p=lambda t: (-192 + 10 * osc(t, 1), 20 + 26 * osc(t, 1, 0.1)), r=lambda t: -34 + 16 * osc(t, 2), s=0.84),
        main("ouverte", 1, p=lambda t: (192 + 10 * osc(t, 1), 20 - 26 * osc(t, 1, 0.1)), r=lambda t: 34 + 16 * osc(t, 2), s=0.84),
        y=400, dy=lambda t: 16 * osc(t, 1, 0.3), r=lambda t: 7 * osc(t, 1, 0.6), ecrase=lambda t: 0.05 * osc(t, 2), s=0.92,
    )

    def orbite(forme, phase, devant):
        a = lambda t: TAU * (t + phase)
        return G(forme, p=lambda t: (256 + 218 * math.cos(a(t)), 262 + 92 * math.sin(a(t))), s=lambda t: 0.82 + 0.26 * math.sin(a(t)), r=lambda t: 360 * ((t + phase) % 1),
                 o=lambda t: 1 if (math.sin(a(t)) >= 0) == devant else 0)

    halo = [P(ell(256, 262, 226 - 44 * i, 214 - 42 * i), fill=c, o=lambda t, i=i: 0.20 + 0.12 * osc(t, 1, 0.25 * i)) for i, c in enumerate(("#7a2cff", "#ff4fa8", "#ffc24a"))]
    etoiles = [G(etoile(15, 0.25, fill=c), p=(x, y), s=lambda t, i=i: 0.65 + 0.45 * osc(t, 2, 0.27 * i)) for i, (x, y, c) in enumerate(((60, 90, "#ffe25a"), (452, 96, "#7df0dc"), (430, 440, "#ff9ad0"), (76, 430, "#a98aff")))]
    return [[*halo, *etoiles, orbite(canard(), 0, False), orbite(donut(), 0.5, False), perso, orbite(canard(), 0, True), orbite(donut(), 0.5, True)]], sec, 0.04


def juge():
    """Coupable. Le marteau tombe, la perruque sursaute, l'affaire est classée."""
    sec = 2.4
    lilas = "#8f7fa8"
    leve = lambda t: keys(t, (0, 0), (0.30, 1, "io"), (0.40, 1.12, "io"), (0.47, 0, "in"), (0.53, 0.16, "out"), (0.59, 0, "in"), (1, 0))  # 0 : posé, 1 : levé
    impact = lambda t: max(0.0, 1 - ((t - 0.47) % 1) / 0.16)
    saute = follow(lambda t: 34 * impact(t) ** 2, sec, 3.0, 0.22)
    b = lambda t: keys(t, (0, 0.02), (0.36, -0.10), (0.47, 0.16, "in"), (0.66, 0.02, "back"), (1, 0.02))
    boucles = [(-118, -104, 30), (-84, -140, 34), (-36, -160, 36), (16, -164, 36), (66, -150, 35), (108, -116, 31)]
    rouleaux = [(s * (146 + 4 * (i % 2)), -62 + 46 * i, 30) for s in (-1, 1) for i in range(3)]
    perruque = G(
        P(*[ell(x, y, r) for x, y, r in boucles + rouleaux], D("M-120 -100C-100 -150 100 -150 120 -100L112 -78C60 -108 -60 -108 -112 -78Z"), fill=Grad(-120, -180, 120, 60, (0, "#ffffff"), (1, "#d9cfe8")), line=ENCRE, w=22),
        P(*[D(f"M{x - r * 0.45} {y + 4}C{x - r * 0.4} {y - r * 0.55} {x + r * 0.5} {y - r * 0.5} {x + r * 0.42} {y + 6}C{x + r * 0.3} {y + r * 0.42} {x - r * 0.1} {y + r * 0.36} {x - 2} {y + 4}") for x, y, r in boucles + rouleaux], line=lilas, w=6, o=0.75),
    )
    perso = pose(
        cheveux(((-6, 30, 84, 104, -10, 38, 0.0), (28, 26, 56, 66, 8, -8, 0.4), (-40, 26, 50, 56, -10, 6, 0.7)), p=lambda t: (plie(0, -184, b(t))[0], plie(0, -184, b(t))[1] - saute(t)), y=0, tours=4),
        corps(b=b),
        accroche(
            yeux(ouvert=lambda t: 0.40 + 0.34 * impact(t) + 0.10 * leve(t), pente=0.30, bas=0.10, regard=lambda t: (keys(t, (0, -14), (0.12, -14), (0.2, 14), (0.34, 10), (0.44, 0), (0.7, 0), (0.8, -14), (1, -14)), 6)),
            sourcils(r=lambda t: 15 + 9 * impact(t), y=-74, dy=lambda t: -8 * leve(t), s=1.08),
            bouche(x=0, y=62, w=52, sourire=-16, ouvre=lambda t: 6 + 40 * impact(t), dents=0.4, langue=0.3, croc=0), y=0, b=b,
        ),
        G(accroche(perruque, y=-20, b=b), p=lambda t: (0, -saute(t))),
        main("poing", -1, p=lambda t: (-178, 104 - 8 * impact(t)), r=26, s=0.86),
        x=206, s=0.90, dy=lambda t: -12 * saute(t) / 34,
    )
    bois = Grad(-60, -40, 60, 50, (0, "#d98a4a"), (0.5, "#a85a26"), (1, "#6d3214"))
    marteau = G(
        P(capsule(0, 8, 0, 132, 13), fill=bois, line=ENCRE, w=20),
        P(D("M-70 -42L70 -42C80 -42 80 38 70 38L-70 38C-80 38 -80 -42 -70 -42Z"), fill=bois, line=ENCRE, w=22),
        P(D("M-50 -40L-30 -40L-30 36L-50 36Z"), D("M30 -40L50 -40L50 36L30 36Z"), fill="#ffc83c"), P(D("M-62 -26L62 -26"), line="#f2b27a", w=8, o=0.8),
        main("poing", 1, p=(0, 118), r=4, s=0.86),
    )
    bras = G(G(marteau, p=(-138, -4), r=-90, s=0.94), p=lambda t: (540 - 26 * leve(t), 372 - 60 * leve(t)), r=lambda t: 62 * leve(t))
    socle = G(P(D("M-74 -14C-74 -26 74 -26 74 -14L82 18L-82 18Z"), fill=bois, line=ENCRE, w=20), p=(404, 446), s=lambda t: (1 + 0.05 * impact(t), 1 - 0.14 * impact(t)))
    choc_ = G(boum(74, 11), p=(404, 404), s=lambda t: ease(min(1, ((t - 0.465) % 1) / 0.05), "out") * 1.05, o=lambda t: 1 if 0.465 <= t < 0.58 else 0, r=8)
    poussiere = [vole(fumee(0.8, fill="#f0e2da"), 404 + c * 70, 440, c * 60, -14, 0.475, 0.26, s=(0.5, 1.2), fondu=0.6) for c in (-1, 1)]
    return [[ombre_sol(206, w=118), perso, socle, choc_, *poussiere, bras]], sec, 0.36


def dodo():
    """Il dort : bulle au nez, bonnet de nuit, et sa flamme en veilleuse au bout du bonnet."""
    sec = 3.0
    souffle = lambda t: 0.5 + 0.5 * osc(t, 1, -0.25)  # 0 vide, 1 plein
    b = lambda t: 0.10 + 0.05 * souffle(t)
    balance = follow(lambda t: 26 * souffle(t), sec, 1.3, 0.2)
    bonnet = lambda t: smooth([(-116, -104), (-84, -168), (-10, -206), (74, -196), (138 + 0.5 * balance(t), -146 + 0.3 * balance(t)), (178 + balance(t), -76 + 0.4 * balance(t)),
                               (150 + balance(t), -70 + 0.4 * balance(t)), (112 + 0.4 * balance(t), -112), (104, -84), (0, -112)], tension=0.36, sharp=(0, 8))
    raies = [lambda t, k=k: smooth([(-96 + 62 * k, -146 - 26 * math.sin(math.pi * (k + 0.6) / 3.4)), (-74 + 62 * k, -122 - 10 * math.sin(math.pi * k / 3)), (-66 + 62 * k, -100)], closed=False) for k in range(3)]
    perso = pose(
        corps(b=b),
        accroche(
            yeux_fermes(genre="dodo", y=-8), sourcils(r=-14, y=-70, dy=lambda t: -4 * souffle(t), s=0.9),
            P(lambda t: ell(-6, 56, 14 + 7 * souffle(t), 9 + 10 * souffle(t)), fill=ROUGE["bouche"], line=ENCRE, w=12),
            P(ell(-112, 36, 24, 13), ell(108, 36, 24, 13), fill="#ff9c8c", o=0.6),
            P(bonnet, fill=Grad(-110, -200, 170, -80, (0, "#7df0dc"), (0.5, "#25c3b0"), (1, "#0d7f86")), line=ENCRE, w=22),
            P(*raies, line="#eafffb", w=13, o=0.9),
            P(D("M-128 -116C-90 -90 -40 -84 0 -84C44 -84 88 -90 122 -112C136 -120 146 -96 132 -86C96 -60 40 -54 0 -54C-44 -54 -96 -62 -134 -88C-148 -98 -140 -124 -128 -116Z"), fill=Grad(-120, -110, 120, -60, (0, "#ffffff"), (1, "#d6cfe6")), line=ENCRE, w=20),
            G(cheveux(((0, 18, 44, 62, 4, 12, 0.0), (-10, 18, 26, 34, -8, 0, 0.5)), y=0, tours=3), p=lambda t: (166 + balance(t), -52 + 0.4 * balance(t)), r=170, s=0.95), y=0, b=b,
        ),
        main("plate", -1, p=lambda t: (-150, 92 - 4 * souffle(t)), r=74, s=0.8),
        ecrase=lambda t: 0.07 - 0.07 * souffle(t), r=5, x=236,
    )
    grosse = lambda t: 0.30 + 0.70 * souffle(t)
    bulle = G(P(ell(0, 0, 58), fill=Grad(-20, -24, 60, 50, (0, "#f4feff", 0.75), (1, "#6fd0ff", 0.65)), line="#2a6fa8", w=7), P(ell(-20, -24, 14, 9), fill="#ffffff"), P(D("M18 40C32 34 40 22 42 8"), line="#ffffff", w=7, o=0.8),
              p=lambda t: (300 + 50 * grosse(t), 344 + 26 * grosse(t)), s=grosse)
    zed = lambda k: P(D("M-20 -22L20 -22L20 -10L-4 14L20 14L20 26L-22 26L-22 14L2 -10L-20 -10Z"), fill=k, line=ENCRE, w=17)
    zzz = [vole(zed(c), 396, 180, 46, -128, i / 3, 0.62, r=(-14, 16), s=(0.5, 1.2), fondu=0.35) for i, c in enumerate(("#ffffff", "#7df0dc", "#ffd23c"))]
    return [[ombre_sol(240), perso, bulle, *zzz]], sec, 0.5


def fete():
    """La fête : il souffle dans sa langue de belle-mère, et les confettis partent."""
    sec = 2.0
    souffle = lambda t: keys(t, (0, 0), (0.08, -0.16), (0.17, 1, "out"), (0.40, 1), (0.52, 0, "in"), (0.58, -0.16), (0.66, 1, "out"), (0.84, 1), (0.95, 0, "in"), (1, 0))
    b = lambda t: -0.14 * max(0, souffle(t)) + 0.16 * max(0, -souffle(t)) / 0.16
    tangue = follow(lambda t: 46 * b(t), sec, 2.6, 0.24)
    serpentins = [vertical(-150, 30, "#ff3d1f", "#ff6a1c", "#ff9a24"), vertical(-120, 30, "#ff8a1a", "#ffb52a", "#ffd23c"), vertical(-80, 30, "#ffd84a", "#fff0a8", "#fffbe0")]

    def langue(t):  # se déroule tout droit, la pointe reste enroulée
        long = 26 + 176 * max(0, souffle(t))
        reste = 1 - 0.72 * max(0, souffle(t))
        droit = [(long * i / 4, 3 * math.sin(TAU * (6 * t + i / 4)) * max(0, souffle(t)) * i / 4) for i in range(5)]
        rayon, tour = 12 + 26 * reste, 1.15 + 0.7 * reste
        rond = [(long + rayon * (1 - 0.55 * i / 10) * math.sin(TAU * tour * i / 10), -rayon + rayon * (1 - 0.55 * i / 10) * math.cos(TAU * tour * i / 10)) for i in range(1, 11)]
        return smooth(droit + rond, closed=False, tension=0.34)

    chapeau = G(
        P(D("M-52 0C-20 16 20 16 52 0L4 -132Z"), fill=Grad(-40, -100, 50, 10, (0, "#4fd6ff"), (1, "#2456d6")), line=ENCRE, w=20),
        P(D("M-40 -28C-10 -12 22 -14 43 -26L36 -46C14 -34 -12 -34 -31 -50Z"), D("M-21 -76C-8 -64 14 -66 25 -74L18 -94C8 -86 -4 -86 -13 -98Z"), fill="#ffe25a"),
        G(P(*[ell(17 * math.cos(TAU * i / 6), 17 * math.sin(TAU * i / 6), 12) for i in range(6)], ell(0, 0, 14), fill="#ff4fa8", line=ENCRE, w=13), p=(4, -138), s=lambda t: 1 + 0.16 * max(0, souffle(t))),
    )
    perso = pose(
        cheveux(((-104, 34, 70, 86, -26, -14, 0.1), (-66, 24, 84, 118, -20, 0, 0.35), (96, 34, 80, 104, 24, 20, 0.6), (52, 22, 90, 124, 14, 24, 0.0)), serpentins, p=lambda t: plie(0, -118, b(t)), y=0, r=tangue, tours=4),
        corps(b=b),
        accroche(
            G(chapeau, p=(-8, -122), r=lambda t: -10 + 0.5 * tangue(t), s=0.98),
            G(yeux_fermes(genre="rire", y=-16), o=lambda t: 1 if souffle(t) > 0.35 else 0), G(yeux(ouvert=0.94, regard=(12, 4)), o=lambda t: 0 if souffle(t) > 0.35 else 1),
            sourcils(r=-10, dy=lambda t: -10 * max(0, souffle(t))),
            P(lambda t: ell(-94, 36, 30 + 10 * max(0, souffle(t)), 20 + 8 * max(0, souffle(t))), lambda t: ell(104, 30, 26 + 8 * max(0, souffle(t)), 18 + 7 * max(0, souffle(t))), fill="#ff9c8c", o=0.75), y=0, b=b,
        ),
        main("ouverte", -1, p=lambda t: (-190, 6 - 60 * max(0, souffle(t))), r=lambda t: -24 - 10 * osc(t, 4) * max(0, souffle(t)), s=0.86),
        x=204, ecrase=lambda t: 0.10 * max(0, -souffle(t)) / 0.16 - 0.05 * max(0, souffle(t)), s=0.94,
    )
    trompe = G(
        P(langue, line=ENCRE, w=50), P(langue, line="#ffd23c", w=30), P(langue, line="#ff4fa8", w=11),
        P(D("M-46 -13L6 -21L6 21L-46 13Z"), fill="#fff6f0", line=ENCRE, w=18), P(D("M-28 -15L-16 -17L-16 17L-28 15Z"), fill="#ef4444"),
        p=lambda t: (252 - 10 * souffle(t), 372 - 6 * souffle(t)), r=lambda t: -10 - 8 * max(0, souffle(t)), s=0.98,
    )
    palette = ("#ffd23c", "#4fd6ff", "#ff4fa8", "#7ee06a", "#ffffff", "#a98aff")
    papiers = []
    for i in range(20):
        a, depart = -0.18 - 2.7 * ((i * 0.618) % 1), 0.10 if i % 2 else 0.60
        forme = P(D("M-16 -10L16 -10L16 10L-16 10Z"), fill=palette[i % 6]) if i % 3 else P(ell(0, 0, 11), fill=palette[i % 6])
        papiers.append(vole(forme, 250, 262, 250 * math.cos(a) * (0.7 + 0.3 * ((i * 0.37) % 1)), -330 + 250 * math.sin(a), depart + 0.010 * (i % 5), 0.48, g=430, r=(40 * i, 40 * i + 330 * (-1) ** i), fondu=0.25))
    return [[ombre_sol(204), *papiers[::2], perso, trompe, *papiers[1::2]]], sec, 0.30


def panique():
    """La panique : sa coiffure saute, il est chauve, tout le monde l'a vu."""
    sec = 2.4
    pop, pose_ = 0.16, 0.86  # la coiffure part, puis revient
    vol = lambda t: min(max((t - pop) / (pose_ - pop), 0), 1)
    haut = lambda t: 4 * vol(t) * (1 - vol(t))
    nu = lambda t: 1 if pop < t < pose_ else 0
    b = lambda t: keys(t, (0, 0), (0.10, 0), (0.16, 0.05), (0.30, 0.16), (0.44, -0.16), (0.58, 0.16), (0.72, -0.12), (0.86, 0.0), (1, 0))
    tremble = lambda t: 5 * osc(t, 24) * nu(t)
    regard = lambda t: keys(t, (0, (0, 0)), (0.16, (0, -18)), (0.24, (0, -18)), (0.32, (20, 0), "hold"), (0.44, (-20, 0), "hold"), (0.58, (20, 0), "hold"), (0.72, (0, -20)), (0.86, (0, -16)), (0.94, (0, 0)), (1, (0, 0)))
    crane = G(  # trois poils et un reflet
        P(*[lambda t, x=x, k=k: smooth([(x, -128), (x + 5 * k + 5 * osc(t, 6, 0.2 * k), -148), (x + 14 * k + 9 * osc(t, 6, 0.2 * k), -160)], closed=False) for x, k in ((-20, -1), (0, 0.3), (20, 1.2))], line=ENCRE, w=9),
        P(D("M34 -112C64 -106 88 -92 100 -72"), line="#ffe6e0", w=14, o=0.85), o=nu,
    )
    perso = pose(
        corps(b=b), G(accroche(crane, y=0, b=b)),
        accroche(
            G(yeux(ecart=60, ouvert=1, regard=regard, pupille=lambda t: 0.42 + 0.5 * (1 - nu(t))), s=lambda t: 1 + 0.10 * nu(t), a=(0, -14), p=(0, -14)),
            sourcils(r=-24, dy=lambda t: -12 - 14 * nu(t)),
            G(bouche(x=0, y=66, w=44, sourire=16, ouvre=26), o=lambda t: 1 - nu(t)),
            G(bouche(x=0, y=48, w=lambda t: 50 + 5 * osc(t, 12), sourire=-14, ouvre=lambda t: 74 + 10 * osc(t, 12, 0.25), dents=0.2, langue=0.55, croc=0), o=nu), y=0, b=b,
        ),
        main("ouverte", -1, p=lambda t: (-168 - 18 * nu(t), 40 - 118 * nu(t) - 16 * osc(t, 8) * nu(t)), r=lambda t: -20 + 24 * osc(t, 8) * nu(t), s=0.9),
        main("ouverte", 1, p=lambda t: (168 + 18 * nu(t), 40 - 118 * nu(t) + 16 * osc(t, 8) * nu(t)), r=lambda t: 20 + 24 * osc(t, 8) * nu(t), s=0.9),
        dx=tremble, ecrase=lambda t: keys(t, (0, 0), (0.08, 0.12), (0.17, -0.10), (0.26, 0), (0.84, 0), (0.89, 0.10), (1, 0)),
        dy=lambda t: -16 * abs(osc(t, 4)) * nu(t),
    )
    coiffure = G(
        cheveux(tours=4, y=0), P(D("M-126 14C-90 44 90 44 126 14C120 -10 70 0 0 0C-70 0 -120 -10 -126 14Z"), fill=Grad(0, -6, 0, 38, (0, "#ffd23c"), (1, "#ff7a1c")), line=ENCRE, w=20, o=nu),
        p=lambda t: (256 + 30 * math.sin(math.pi * vol(t)), SOL - BAS - 118 - 118 * haut(t) + 8 * (1 - nu(t)) * keys(t, (0, 0), (0.08, 1), (0.16, 0), (0.86, 0), (0.90, 1), (1, 0))),
        r=lambda t: 360 * ease(vol(t), "io"), s=lambda t: 1 - 0.22 * haut(t),
    )
    gouttes = [vole(goutte(0.8, line=ENCRE, w=10), 256 + c * 120, 250, c * 100, -90, 0.2 + 0.105 * i, 0.2, g=110, r=(c * 40, c * 90), fondu=0.4) for i in range(6) for c in ((-1, 1) if i % 2 else (1,))]
    traits = G(P(*[capsule(150 * math.cos(a), 60 * math.sin(a), 186 * math.cos(a), 84 * math.sin(a), 7) for a in (-2.5, -2.0, -1.14, -0.64)], fill="#ffe25a", line=ENCRE, w=11), p=(256, 214), o=lambda t: 1 if 0.16 < t < 0.27 else 0, s=lambda t: 0.8 + 2 * max(0, t - 0.16))
    return [[ombre_sol(), perso, coiffure, traits, *gouttes]], sec, 0.42


def doigt():
    """La manivelle : il tourne, il tourne, et le doigt monte cran par cran."""
    sec = 2.8
    monte = lambda t: keys(t, (0, 0), (0.10, 0), (0.18, 0.18, "out"), (0.24, 0.18), (0.31, 0.42, "out"), (0.37, 0.42), (0.44, 0.70, "out"), (0.50, 0.70), (0.575, 1, "back"), (0.90, 1), (0.95, 0, "in"), (1, 0))
    tour = lambda t: 360 * 3 * keys(t, (0, 0), (0.08, 0), (0.575, 1, "lin"), (0.99, 1), (1, 1))
    fier = lambda t: keys(t, (0.55, 0), (0.62, 1, "back"), (0.90, 1), (0.95, 0), (1, 0))
    crete = [vertical(-170, 20, "#7a1cff", "#e0218a", "#ff4b8a"), vertical(-130, 20, "#ff4fa8", "#ff8ac2", "#ffb0d8"), vertical(-90, 20, "#ffd8ec", "#ffffff", "#ffffff")]
    pointes = ((-78, 40, 62, 92, -34, -10, 0.1), (-42, 24, 72, 138, -20, -8, 0.4), (0, 18, 78, 172, 0, 0, 0.7), (42, 24, 72, 138, 20, 8, 0.2), (78, 40, 62, 92, 34, 10, 0.55))
    rebond = follow(fier, sec, 3.0, 0.3)
    b = lambda t: 0.05 * osc(t, 3) * (1 - fier(t)) - 0.10 * rebond(t)
    perso = pose(
        cheveux(pointes, crete, p=lambda t: plie(0, -114, b(t)), y=0, tours=4, vent=0.7, force=lambda t: 0.92 + 0.18 * rebond(t)),
        corps(b=b),
        accroche(
            yeux(ouvert=lambda t: 0.62 - 0.16 * fier(t), pente=0.22, bas=lambda t: 0.10 + 0.14 * fier(t), regard=lambda t: keys(t, (0, (12, 12)), (0.52, (12, 12)), (0.60, (0, 0)), (0.90, (0, 0)), (0.97, (12, 12)), (1, (12, 12)))),
            sourcils(r=16, r2=lambda t: 16 - 34 * fier(t), dy2=lambda t: -20 * fier(t)),
            G(bouche(x=0, y=62, w=40, sourire=-6, ouvre=8, dents=0, langue=0, croc=0, ligne=13), P(D("M22 66C34 70 40 78 38 88C32 98 18 96 14 84C12 76 16 68 22 66Z"), fill="#ff6f80", line=ENCRE, w=11), o=lambda t: 1 if fier(t) < 0.4 else 0),
            G(bouche(x=4, y=60, w=64, sourire=22, ouvre=34, biais=14, dents=1, langue=0), o=lambda t: 1 if fier(t) >= 0.4 else 0),
            P(ell(-116, -12, 9), line="#ffd23c", w=9), y=0, b=b,
        ),
        x=196, s=0.92,
    )
    gant = Grad(-40, -70, 30, 50, (0, "#ffffff"), (0.55, "#fff2ec"), (1, "#dfc0c8"))
    poing = G(
        P(lambda t: capsule(2, 10, 2, 4 - 98 * monte(t), 18), fill=gant, line=ENCRE, w=22),
        P(lambda t: move(D("M-6 0C0 -4 6 -4 11 0"), 0, 26 - 78 * monte(t)), line="#d9a9b4", w=6),
        main("poing", 1), p=lambda t: (352, 306 + 2 * osc(t, 12) * (1 - fier(t))), s=lambda t: 1.34 + 0.12 * rebond(t), r=lambda t: 4 * rebond(t),
    )
    centre = (462, 350)
    angle = lambda t: math.radians(tour(t) - 90)
    axe = lambda t: (centre[0] + 44 * math.cos(angle(t)), centre[1] + 44 * math.sin(angle(t)))
    manivelle = G(
        P(D("M380 346L462 350"), line=ENCRE, w=30), P(D("M380 346L462 350"), line="#9aa4bd", w=13),
        P(lambda t: (False, [[*centre] * 3, [*axe(t)] * 3]), line=ENCRE, w=32), P(lambda t: (False, [[*centre] * 3, [*axe(t)] * 3]), line="#c8d0e2", w=14),
        P(ell(*centre, 11), fill="#ffd23c", line=ENCRE, w=10), main("poing", -1, p=lambda t: (axe(t)[0] + 4, axe(t)[1] + 4), r=70, s=0.72),
    )
    return [[ombre_sol(196, w=122), perso, manivelle, poing, scintille(360, 160, 0.60, 0.22, 56), scintille(312, 200, 0.72, 0.18, 34)]], sec, 0.66


DORE = {
    "encre": "#3b1405", "peau": Grad(-120, -120, 120, 130, (0, "#fff8cf"), (0.42, "#ffcb3d"), (1, "#c4620a")),
    "ombre": "#8a3206", "reflet": "#ffffff", "paupiere": "#efa524", "joue": "#ff9f7a",
    "iris": Grad(0, -34, 0, 34, (0, "#ff7ae0"), (1, "#6a4dff")), "bouche": "#4c1a08", "langue": "#ff8fa0",
}


def legende():
    """L'ultra rare : un FEUR en or, en lévitation, qui ouvre des yeux de lumière."""
    sec = 3.0
    e = DORE["encre"]
    eveil = lambda t: keys(t, (0.30, 0), (0.38, 1, "back"), (0.80, 1), (0.88, 0), (1, 0))
    flash = lambda t: max(0.0, 1 - ((t - 0.34) % 1) / 0.30)
    vole_ = lambda t: 12 * osc(t, 1)
    prisme = ("#ff5ab8", "#ffd23c", "#4fd6ff", "#a98aff")
    coin = lambda k, r: D(f"M0 0L{r * math.cos(TAU * (k - 0.27) / 12):.1f} {r * math.sin(TAU * (k - 0.27) / 12):.1f}L{r * math.cos(TAU * (k + 0.27) / 12):.1f} {r * math.sin(TAU * (k + 0.27) / 12):.1f}Z")
    rayons = G(*[P(*[coin(k, 250) for k in range(i, 12, 4)], fill=Grad(0, 0, 250, 0, (0, c, 1), (0.72, c, 0.9), (1, c, 0), round_=True)) for i, c in enumerate(prisme)],
               p=(256, 262), r=lambda t: 120 * t, s=lambda t: 0.92 + 0.10 * eveil(t) + 0.02 * osc(t, 4))
    halo = P(ell(256, 262, 190), fill=Grad(256, 262, 446, 262, (0, "#fff6c8", 0.95), (0.5, "#ffcb3d", 0.55), (1, "#ff8a1a", 0), round_=True), o=lambda t: 0.62 + 0.38 * flash(t))
    anneau = P(ell(0, 0, 100), line="#ffffff", w=lambda t: 16 * flash(t) + 0.5, o=flash)
    feu_or = [vertical(-170, 20, "#ff5ab8", "#ff8a4a", "#ffb52a"), vertical(-130, 20, "#ffd23c", "#ffe88a", "#fff3b8"), vertical(-90, 20, "#ffffff", "#ffffff", "#fff8d8")]
    grande = tuple((x * 1.02, y, w * 1.04, h * 1.12, p, c, d) for x, y, w, h, p, c, d in BANANE)
    couronne = G(
        P(D("M-74 26L-88 -44L-46 -12L0 -66L46 -12L88 -44L74 26C30 42 -30 42 -74 26Z"), fill=Grad(-60, -60, 60, 40, (0, "#fff6b8"), (0.5, "#ffc21f"), (1, "#d9780c")), line=e, w=20),
        P(ell(-88, -48, 10), ell(0, -72, 12), ell(88, -48, 10), fill="#ff4b6a", line=e, w=13), P(ell(0, 8, 13, 15), fill="#4fd6ff", line=e, w=9), P(ell(-42, 4, 9, 11), ell(42, 4, 9, 11), fill="#ff5ab8", line=e, w=8),
    )
    suit = follow(vole_, sec, 1.5, 0.25)
    y0 = 412
    perso = lambda *kids, **k: pose(*kids, y=y0, dy=vole_, s=0.88, **k)
    regard_dieu = G(
        yeux(DORE, ouvert=0.96, pente=0.10, pupille=0.92, regard=(0, 2)),
        *[G(etoile(30, 0.22, fill="#ffffff"), r=lambda t: 90 * t, s=lambda t: 0.75 + 0.25 * osc(t, 3), p=(57 * c - 8, -26)) for c in (-1, 1)],
        *[P(ell(57 * c, -14, 47, 55), fill="#fffdf0", o=lambda t: min(1, 1.6 * flash(t))) for c in (-1, 1)],
        o=lambda t: 1 if eveil(t) > 0.5 else 0,
    )
    corps_ = perso(
        cheveux(grande, feu_or, encre=e, tours=4, force=lambda t: 1 + 0.16 * eveil(t)), corps(DORE),
        accroche(
            G(yeux_fermes(DORE, genre="dodo", y=-12), o=lambda t: 0 if eveil(t) > 0.5 else 1), regard_dieu,
            sourcils(DORE, r=lambda t: -8 + 14 * eveil(t), dy=lambda t: -10 * eveil(t)), bouche(DORE, x=4, y=62, w=52, sourire=20, ouvre=lambda t: 8 + 26 * eveil(t), biais=8, dents=0.6, langue=0.3), y=0,
        ),
        main("ouverte", -1, encre=e, p=lambda t: (-198, 44 - 24 * eveil(t)), r=lambda t: -46 + 10 * eveil(t), s=0.82), main("ouverte", 1, encre=e, p=lambda t: (198, 44 - 24 * eveil(t)), r=lambda t: 46 - 10 * eveil(t), s=0.82),
    )
    lame = perso(P(lambda t: move(D("M-60 -190L10 -190L-60 190L-130 190Z"), -280 + 620 * min(1, max(0, ((t - 0.46) % 1) / 0.24)), 0), fill="#ffffff", o=0.62))
    diademe = G(couronne, p=lambda t: (232, y0 - 236 + suit(t)), r=lambda t: -11 + 4 * osc(t, 1, 0.2), s=0.80)
    eclats = [scintille(x, y, d, 0.26, r, c) for x, y, d, r, c in ((70, 120, 0.05, 40, "#ffffff"), (446, 150, 0.22, 46, "#ffffff"), (420, 410, 0.50, 36, "#fff6c8"), (86, 396, 0.66, 44, "#ffffff"), (330, 60, 0.80, 34, "#ffffff"))]
    return [[rayons, halo, G(anneau, p=(256, 262), s=lambda t: 1.0 + 1.35 * (1 - flash(t))), corps_], ("masque", [lame], [perso(P(D("M0 -122C90 -122 158 -78 158 -2C158 76 100 122 6 122C-100 122 -156 74 -156 -2C-156 -78 -90 -122 0 -122Z"), fill="#ffffff"))]), [diademe, *eclats]], sec, 0.64


def ciseaux(ouvre):
    """Ciseaux de coiffeur, pointes en haut ; ouvre(t) : angle de chaque lame."""
    acier = Grad(-10, -90, 14, 0, (0, "#ffffff"), (1, "#9fb0c8"))
    moitie = lambda s: G(
        P(ell(s * 24, 62, 18, 24), line=ENCRE, w=30), P(ell(s * 24, 62, 18, 24), line="#ef4444", w=12),
        P(D(f"M{-s * 7} -4L{-s * 3} -92C{s * 2} -104 {s * 10} -92 {s * 11} -78L{s * 11} 6L{s * 20} 38L{s * 6} 42Z"), fill=acier, line=ENCRE, w=16), r=lambda t: s * -1 * ouvre(t),
    )
    return G(moitie(-1), moitie(1), P(ell(0, 0, 7), fill="#ffd23c", line=ENCRE, w=8))


def coiffe():
    """Le coif-feur. QUOI n'avait qu'un cheveu."""
    sec = 2.8
    coupe_, repousse = 0.40, 0.86
    vers = lambda t: keys(t, (0.10, 0), (0.24, 1, "io"), (0.44, 1), (0.58, 0, "io"), (1, 0))
    ouvre = lambda t: 5 + 17 * abs(math.sin(TAU * 4 * t)) if t < 0.10 or t > 0.60 else keys(t, (0.10, 5), (0.24, 26), (0.36, 26), (0.40, 0, "in"), (0.60, 5), (1, 5))
    drame = lambda t: keys(t, (0.42, 0), (0.50, 1, "back"), (0.84, 1), (0.92, 0), (1, 0))
    long = lambda t: keys(t, (0, 74), (coupe_, 74), (coupe_ + 0.001, 15, "hold"), (repousse, 15), (0.95, 74, "back"), (1, 74))
    b = lambda t: 0.03 * osc(t, 2) + 0.05 * drame(t) * osc(t, 14)
    brin = lambda t: cheveu(t, long=long(t), boucle=1 if long(t) > 40 else 0.1)
    meche_ = lambda t: move(cheveu(coupe_, long=60), 0, 124)
    chute = lambda t: min(max((t - coupe_) / 0.36, 0), 1)
    quoi_ = pose(
        accroche(G(P(brin, line=BLEU["encre"], w=25), P(brin, line=BLEU["paupiere"], w=9)), y=-124, b=b),
        quoi(
            yeux_quoi(ouvert=lambda t: cligne(t, 0.06, 0.70), regard=lambda t: (keys(t, (0, 14), (0.12, 14), (0.24, 0), (0.62, 0), (0.70, 0), (1, 14)), keys(t, (0, 4), (0.24, -20), (0.46, -20), (0.56, 0), (0.66, 0), (0.72, -20), (0.86, -20), (1, 4))), pupille=lambda t: 0.74 - 0.34 * drame(t)),
            sourcils(BLEU, ecart=66, y=-92, r=lambda t: -14 - 14 * drame(t), dy=lambda t: -12 * drame(t), s=0.85),
            G(bouche(BLEU, x=0, y=54, w=44, sourire=16, ouvre=12, dents=0, langue=0, croc=0), o=lambda t: 1 if drame(t) < 0.4 else 0),
            G(bouche(BLEU, x=0, y=50, w=lambda t: 38 + 3 * osc(t, 14), sourire=-12, ouvre=48, dents=0, langue=0.5, croc=0), dents_lapin(0, 48, 0.7), o=lambda t: 0 if drame(t) < 0.4 else 1), b=b, tete=False,
        ),
        P(D("M-112 74C-60 104 60 104 112 74C150 96 178 132 186 150C120 176 -120 176 -186 150C-178 132 -150 96 -112 74Z"), fill=Grad(0, 70, 0, 170, (0, "#ffffff"), (1, "#d8def0")), line=BLEU["encre"], w=22),
        P(D("M-74 92L-104 160"), D("M-26 98L-36 167"), D("M26 98L36 167"), D("M74 92L104 160"), line="#ef4444", w=13),
        P(D("M-110 74C-60 100 60 100 110 74"), line=BLEU["encre"], w=30), P(D("M-108 74C-60 99 60 99 108 74"), line="#ff7a7a", w=12),
        x=188, y=446, s=0.86,
    )
    rire_ = lambda t: drame(t) * abs(osc(t, 5))
    feur_ = pose(
        cheveux(tours=4), corps(),
        accroche(
            G(yeux(regard=lambda t: (-18, 8), ouvert=0.72, pente=0.16), o=lambda t: 1 if drame(t) < 0.4 else 0), G(yeux_fermes(genre="rire", y=-14), o=lambda t: 0 if drame(t) < 0.4 else 1),
            sourcils(r=lambda t: 10 - 22 * drame(t)), bouche(x=-6, y=60, w=62, sourire=18, ouvre=lambda t: 30 + 34 * rire_(t)), y=0,
        ),
        x=384, y=386, s=0.70, dy=lambda t: -10 * rire_(t),
    )
    haut = (188, 446 - (BAS + 124) * 0.86)  # racine du cheveu
    outil = G(G(ciseaux(ouvre), main("poing", -1, p=(0, 74), r=-6, s=0.82), r=-74, s=0.82),
              p=lambda t: (392 - 116 * vers(t), 326 - 124 * vers(t) + 3 * osc(t, 8)), r=lambda t: 26 - 34 * vers(t))
    tombe = G(P(meche_, line=BLEU["encre"], w=25), P(meche_, line=BLEU["paupiere"], w=9), s=0.86, o=lambda t: 1 if coupe_ < t < repousse - 0.06 else 0,
              p=lambda t: (haut[0] - 104 * chute(t) + 16 * osc(chute(t), 1.5), haut[1] - 14 + 226 * ease(chute(t), "in")), r=lambda t: -150 * chute(t))
    clac = G(P(*[capsule(34 * math.cos(a), 34 * math.sin(a), 56 * math.cos(a), 56 * math.sin(a), 6) for a in [TAU * i / 7 for i in range(7)]], fill="#ffe25a", line=ENCRE, w=10), p=(haut[0], haut[1] - 26), o=lambda t: 1 if 0.395 < t < 0.47 else 0, s=lambda t: 0.8 + 6 * max(0, t - 0.395))
    return [[ombre_sol(388, 420, 84), ombre_sol(188, 462, 134), feur_, quoi_, outil, clac, tombe]], sec, 0.29


def virevoltant():
    """La boule d'herbes sèches des westerns, quand plus personne ne parle."""
    tiges = [smooth([(r * math.cos(a0 + 1.15 * k) * (1 + 0.16 * (-1) ** k), r * math.sin(a0 + 1.15 * k) * (1 - 0.12 * (-1) ** k)) for k in range(5)], closed=False) for r, a0 in ((52, 0.2), (50, 2.4), (46, 4.3), (34, 1.0), (30, 3.6), (18, 5.2))]
    brins = [capsule(48 * math.cos(a), 48 * math.sin(a), 64 * math.cos(a + 0.3), 64 * math.sin(a + 0.3), 2.5) for a in [TAU * i / 9 for i in range(9)]]
    return G(P(*tiges, line="#4a2510", w=20), P(*brins, fill="#4a2510", line="#4a2510", w=8), P(ell(0, 0, 40), fill="#a8713a", o=0.35), P(*tiges, line="#d9a05a", w=8), P(*brins, fill="#d9a05a"))


def vent():
    """Le bide. Il attend les rires, un virevoltant passe."""
    sec = 3.0
    joie = lambda t: keys(t, (0, 1), (0.12, 1), (0.44, 0), (0.88, 0), (0.95, 1, "back"), (1, 1))
    passe = lambda t: min(max((t - 0.20) / 0.62, 0), 1)
    souffle = follow(lambda t: 0.25 + 0.75 * (1 if 0.16 < t < 0.84 else 0), sec, 1.4, 0.35)
    x = lambda t: 34 + 444 * passe(t)
    regard = lambda t: (keys(t, (0, 0), (0.18, 0), (0.26, -20), (0.76, 20), (0.86, 0), (1, 0), ) if t < 0.26 or t > 0.76 else -20 + 40 * (t - 0.26) / 0.5, 2 + 12 * (1 - joie(t)))
    b = lambda t: 0.05 + 0.10 * souffle(t) - 0.12 * joie(t)
    couche = tuple((x_, y, w, h * 0.92, p + 34, c + 54, d) for x_, y, w, h, p, c, d in BANANE)
    perso = pose(
        G(cheveux(couche, p=lambda t: plie(0, -118, b(t)), y=0, tours=5, vent=1.7, r=lambda t: 4 + 12 * souffle(t))),
        corps(b=b),
        accroche(
            yeux(ouvert=lambda t: 0.94 * cligne(t, 0.34, 0.41, 0.80) - 0.24 * (1 - joie(t)), regard=regard),
            sourcils(r=lambda t: -14 + 2 * joie(t), dy=lambda t: -14 * joie(t) + 4),
            bouche(x=4, y=64, w=lambda t: 48 + 22 * joie(t), sourire=lambda t: -8 + 26 * joie(t), ouvre=lambda t: 5 + 50 * joie(t), dents=0.36, langue=0.5, croc=1), y=0, b=b,
        ),
        main("ouverte", -1, p=lambda t: (-176 - 12 * joie(t), 78 - 74 * joie(t)), r=lambda t: -14 - 26 * joie(t), s=0.9),
        main("ouverte", 1, p=lambda t: (176 + 12 * joie(t), 78 - 74 * joie(t)), r=lambda t: 14 + 26 * joie(t), s=0.9),
        ecrase=lambda t: 0.05 * (1 - joie(t)), s=0.94, y=426,
    )
    boule = G(G(virevoltant(), r=lambda t: 900 * passe(t)), p=lambda t: (x(t), 424 - 74 * abs(math.sin(math.pi * 3.5 * passe(t)))), s=lambda t: 0.92 * min(1, passe(t) / 0.10, (1 - passe(t)) / 0.10))
    rafales = []
    for i, (y, long, d) in enumerate(((120, 90, 0.20), (196, 70, 0.34), (300, 84, 0.47), (150, 76, 0.58), (386, 70, 0.28))):
        trait = lambda t, long=long: smooth([(-long, 0), (-long * 0.3, -7), (long * 0.4, 5), (long * 0.86, -4), (long, -20), (long * 0.82, -26)], closed=False)
        rafales.append(vole(P(trait(0), line="#cfe6ff", w=9, o=0.75), 110, y, 290, 0, d, 0.22, fondu=0.5))
    poussiere = [vole(fumee(0.5, fill="#d9b48a"), 90 + 100 * i, 452, 40, -18, 0.26 + 0.14 * i, 0.16, s=(0.5, 1.3), fondu=0.6) for i in range(4)]
    return [[ombre_sol(y=452), *rafales[:3], perso, *rafales[3:], *poussiere, boule, sueur(372, 250, 0.66, 0.24)]], sec, 0.64


def coeur_forme(k=1.0, y=0):
    return move(D("M0 64C-34 38 -78 8 -78 -30C-78 -62 -54 -78 -34 -78C-16 -78 -4 -66 0 -52C4 -66 16 -78 34 -78C54 -78 78 -62 78 -30C78 8 34 38 0 64Z"), 0, y, k)


def coeur():
    """Le coup de foudre : son cœur sort de sa poitrine, comme dans un vieux dessin animé."""
    sec = 1.8
    bat = lambda t: max(0.0, math.sin(TAU * 2 * t)) ** 1.6  # deux battements
    ressort = follow(bat, sec, 4.2, 0.3)
    rose = [vertical(-150, 30, "#ff2d7e", "#ff5a9e", "#ff8ab8"), vertical(-120, 30, "#ff7ab0", "#ffa9cc", "#ffd0e2"), vertical(-80, 30, "#ffe3ee", "#ffffff", "#ffffff")]
    b = lambda t: -0.07 * ressort(t) + 0.03 * osc(t, 1)
    flamme_coeur = lambda t: smooth([(0, -14), (-62, -44), (-104, -104), (-96 + 4 * osc(t, 2), -166), (-54, -190 - 6 * osc(t, 2, 0.2)), (-14, -164), (2 + 2 * osc(t, 2), -138), (22, -168), (62, -198 - 6 * osc(t, 2, 0.5)), (104 + 4 * osc(t, 2, 0.4), -168), (106, -104), (62, -44)], sharp=(6,), tension=0.38)
    petit = lambda t: move(flamme_coeur(t), 0, -24, 0.66)
    mini = lambda t: move(flamme_coeur(t), 0, -34, 0.34)
    perso = pose(
        G(P(flamme_coeur, fill=vertical(-190, 0, "#ff2d7e", "#ff5a7e", "#ff8a4a"), line=ENCRE, w=22), P(petit, fill=vertical(-150, -30, "#ff7ab0", "#ffb0c4", "#ffd09a")), P(mini, fill="#fff3ee"), p=lambda t: (plie(0, -112, b(t))[0], plie(0, -112, b(t))[1] + 22), s=lambda t: (1 + 0.03 * ressort(t), 0.90 + 0.10 * ressort(t))),
        corps(b=b),
        accroche(
            *[G(P(coeur_forme(0.80, 4), fill=Grad(-40, -50, 40, 50, (0, "#ff9ac8"), (1, "#f01e6e")), line=ENCRE, w=20), P(D("M-38 -40C-40 -50 -30 -56 -22 -54"), line="#ffffff", w=10, o=0.9), p=(60 * c, -34), s=lambda t: 0.72 + 0.20 * ressort(t), r=6 * c) for c in (-1, 1)],
            sourcils(r=-16, y=-102, dy=lambda t: -8 * ressort(t), s=0.9),
            P(ell(-124, 14, 20, 12), ell(122, 14, 20, 12), fill="#ffb0c4", o=0.8),
            bouche(x=0, y=30, w=54, sourire=16, ouvre=26, dents=0.36, langue=0.5), y=0, b=b,
        ),
        main("ouverte", -1, p=lambda t: (-188 - 8 * ressort(t), 10 - 14 * ressort(t)), r=lambda t: -30 - 10 * ressort(t), s=0.88),
        main("ouverte", 1, p=lambda t: (188 + 8 * ressort(t), 10 - 14 * ressort(t)), r=lambda t: 30 + 10 * ressort(t), s=0.88),
        ecrase=lambda t: -0.03 * ressort(t),
    )
    accordeon = G(*[P(ell(0, 34 + 9 * i, 50 + 3 * i, 13), fill="#ffb0c4" if i % 2 else "#e0457e", line=ENCRE, w=11, o=lambda t: 1 if ressort(t) > 0.12 else 0) for i in range(3)])
    gros = G(P(coeur_forme(), fill=Grad(-60, -60, 60, 60, (0, "#ff6a8a"), (0.5, "#ff1f5a"), (1, "#b3083f")), line=ENCRE, w=24), P(D("M-52 -34C-54 -52 -40 -62 -28 -60"), line="#ffffff", w=14, o=0.9))
    poitrine = G(accordeon, G(gros, p=lambda t: (0, 50 + 20 * ressort(t)), s=lambda t: 0.40 + 0.50 * ressort(t)), p=lambda t: (256, SOL - 64))
    ondes = [G(P(coeur_forme(), line="#ff7ab0", w=lambda t, d=d: 12 * (1 - (age(t, d, 0.36) or 0))), p=(256, SOL - 26), s=lambda t, d=d: 0.8 + 1.5 * (age(t, d, 0.36) or 0), o=lambda t, d=d: 0.8 * (1 - age(t, d, 0.36)) if age(t, d, 0.36) is not None else 0) for d in (0.12, 0.62)]
    petits = [vole(P(coeur_forme(0.26), fill=c, line=ENCRE, w=11), 256 + sx * 90, 250, sx * 96, -170, d, 0.5, r=(-12 * sx, 16 * sx), s=(0.6, 1.1), fondu=0.4) for sx, d, c in ((-1, 0.05, "#ff5a9e"), (1, 0.30, "#ff9ac8"), (-1, 0.55, "#ffd0e2"), (1, 0.80, "#ff5a9e"))]
    return [[ombre_sol(), *petits, perso, *ondes, poitrine]], sec, 0.16


SCENES = {
    "perche": perche, "juge": juge, "dodo": dodo, "fete": fete, "panique": panique, "doigt": doigt, "legende": legende, "coiffe": coiffe,
    "vent": vent, "coeur": coeur,
}
