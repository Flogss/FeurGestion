"""Les memes, dernière série : les expressions d'ici. Même format que feur.py."""

import math

from effets import age, boum, cligne, etoile, fumee, goutte, mot, scintille, vole
from lottie import TAU, D, G, Grad, P, capsule, ease, ell, follow, keys, move, osc, smooth, vertical
from rig import (BANANE, BAS, BLANC, BLEU, ENCRE, ROUGE, SOL, accroche, bouche, cheveux, corps, dents_lapin, main, ombre_sol, plie, pose, quoi,
                 sourcils, yeux, yeux_fermes, yeux_quoi)

NUIT = BLEU["encre"]


def _rond_carre(k, rx=150, ry=128):
    """k = 0 : bulle ronde, k = 1 : carré net."""
    n = 2.1 + 9 * k * k
    pts = []
    for i in range(16):
        a = TAU * i / 16
        c, s = math.cos(a), math.sin(a)
        r = (abs(c) ** n + abs(s) ** n) ** (-1 / n)
        pts.append((r * c * (rx + (132 - rx) * k), r * s * (ry + (132 - ry) * k)))
    return smooth(pts, tension=0.36 - 0.04 * k)


def carre():
    """« C'est carré. » Une bulle, un clac, et tout est droit."""
    sec = 2.4
    net = lambda t: keys(t, (0, 0), (0.20, 0), (0.26, -0.12), (0.32, 1, "in"), (0.80, 1), (0.90, 0, "io"), (1, 0))
    k = lambda t: min(max(net(t), 0), 1)
    choc = follow(lambda t: 1 if 0.32 < t < 0.42 else 0, sec, 4.0, 0.25)
    fier = lambda t: keys(t, (0.36, 0), (0.44, 1, "back"), (0.78, 1), (0.86, 0), (1, 0))
    queue = lambda t: D(f"M{-44 + 10 * k(t)} 112C-70 150 -108 162 -150 160C-122 144 -112 112 {-120 - 10 * k(t)} {78 - 10 * k(t)}Z")  # même sens que le corps, sinon un trou
    plats = [D(f"M{-118 + 47 * i} 8L{-118 + 47 * i} {-52 - 12 * (i % 2)}L{-74 + 47 * i} {-52 - 12 * (i % 2)}L{-74 + 47 * i} 8Z") for i in range(5)]
    perso = pose(
        G(cheveux(tours=4), o=lambda t: 1 if k(t) < 0.5 else 0),
        G(P(*plats, fill=vertical(-70, 8, "#ff3d1f", "#ff7a1c", "#ffb52a"), line=ENCRE, w=22), P(*[move(x, 0, 6, 1, 0.55) for x in plats], fill="#ffd23c"), p=(0, -124), s=lambda t: (1, 0.9 + 0.35 * choc(t)), o=lambda t: 0 if k(t) < 0.5 else 1),
        P(lambda t: _rond_carre(k(t)), queue, fill=ROUGE["peau"], line=ENCRE, w=24),
        P(lambda t: D(f"M{-150 + 22 * k(t)} 56C-60 {110 - 26 * k(t)} 60 {110 - 26 * k(t)} {150 - 22 * k(t)} 40L{130 - 4 * k(t)} {92 + 26 * k(t)}C60 {124 + 4 * k(t)} -60 {124 + 4 * k(t)} {-126 + 2 * k(t)} {92 + 26 * k(t)}Z"), fill=ROUGE["ombre"], o=0.30),
        P(lambda t: smooth([(-124 + 12 * k(t), -38), (-112 + 2 * k(t), -78 - 16 * k(t)), (-66, -104 - 4 * k(t))], closed=False), line=ROUGE["reflet"], w=17, o=0.9),
        yeux(ouvert=lambda t: 0.90 - 0.34 * fier(t) - 0.5 * (1 if 0.24 < t < 0.31 else 0), pente=0.10, bas=lambda t: 0.16 * fier(t), regard=lambda t: (8 * fier(t), 2)),
        sourcils(r=lambda t: 4 + 6 * fier(t), r2=lambda t: 4 - 22 * fier(t), dy2=lambda t: -14 * fier(t)),
        bouche(x=4, y=62, w=60, sourire=18, ouvre=lambda t: 10 + 26 * fier(t), biais=10, dents=0.9, langue=0),
        x=226, ecrase=lambda t: keys(t, (0, 0), (0.22, 0), (0.29, 0.16), (0.33, -0.10, "in"), (0.42, 0.03), (0.50, 0), (1, 0)), s=0.95,
    )
    pouce = main("pouce", 1, p=lambda t: (418, 372 - 20 * fier(t)), r=lambda t: 26 - 20 * fier(t), s=lambda t: 0.98 + 0.14 * fier(t))
    equerre = G(
        P(D("M-60 70L-60 -86C-60 -96 -50 -98 -44 -90L74 56C80 64 76 70 68 70Z"), fill=Grad(-60, -80, 60, 70, (0, "#ffe98a"), (1, "#ffab1f")), line=ENCRE, w=22), P(D("M-32 44L-32 -20L18 44Z"), fill="#17212b", line=ENCRE, w=12),
        P(*[D(f"M-60 {y}L-46 {y}") for y in range(-56, 60, 24)], *[D(f"M{x} 70L{x} 57") for x in range(-34, 60, 24)], line=ENCRE, w=7), main("poing", -1, p=(-64, 26), r=8, s=0.72),
        p=lambda t: (66 - 4 * choc(t), 250 - 16 * keys(t, (0, 0), (0.26, 1), (0.32, 0, "in"), (1, 0))), r=lambda t: -12 + 12 * k(t), s=0.9,
    )
    eclairs = G(P(*[capsule(x * 158, y * 148, x * 186, y * 176, 7) for x, y in ((-1, -1), (1, -1), (1, 1))], fill="#ffe25a", line=ENCRE, w=12), p=(226, 314), o=lambda t: 1 if 0.32 < t < 0.46 else 0, s=lambda t: 0.92 + 1.2 * max(0, t - 0.32))
    return [[ombre_sol(226), eclairs, perso, equerre, pouce, scintille(456, 262, 0.46, 0.24, 48)]], sec, 0.58


def mort():
    """Mort de rire, littéralement : le crâne à la banane bleue se décroche la mâchoire."""
    sec = 2.0
    e = "#141b33"
    os_ = Grad(-120, -150, 120, 120, (0, "#ffffff"), (0.55, "#efe6dc"), (1, "#bfaeb8"))
    rit = lambda t: 1 if t < 0.72 else 0
    clac = lambda t: (0.5 + 0.5 * osc(t, 8)) * keys(t, (0, 1), (0.68, 1), (0.74, 0), (0.94, 0), (1, 1))
    recul = lambda t: keys(t, (0, -8), (0.16, -15), (0.36, 10), (0.56, -13), (0.72, 0), (1, -8))
    tangue = follow(recul, sec, 2.6, 0.24)
    tombe = lambda t: keys(t, (0.74, 0), (0.80, 1, "in"), (0.83, 0.86, "out"), (0.86, 1, "in"), (0.90, 1), (0.95, 0, "back"), (1, 0))
    gel = [vertical(-150, 30, "#2a3cff", "#1f8cff", "#2fd6ff"), vertical(-120, 30, "#22b8ff", "#5ae6ff", "#a8fff0"), vertical(-80, 30, "#c8fbff", "#ffffff", "#ffffff")]
    crane = smooth([(0, -128), (92, -112), (146, -44), (140, 24), (106, 62), (84, 82), (0, 88), (-84, 82), (-106, 62), (-140, 24), (-146, -44), (-92, -112)])
    machoire = smooth([(-82, 0), (-40, 10), (0, 12), (40, 10), (82, 0), (78, 44), (44, 66), (0, 72), (-44, 66), (-78, 44)], sharp=(0, 4))
    dents = lambda y, h, n: [D(f"M{x - 13} {y}L{x + 13} {y}L{x + 12} {y + h}C{x + 10} {y + h + 6} {x - 10} {y + h + 6} {x - 12} {y + h}Z") for x in [(i - (n - 1) / 2) * 27 for i in range(n)]]
    orbite = lambda c: G(P(smooth([(0, -46), (36, -34), (44, 6), (22, 38), (-16, 40), (-42, 12), (-36, -32)]), fill=e), G(P(ell(0, 4, 17, 19), fill=Grad(0, 4, 19, 4, (0, "#ffffff"), (0.5, "#5ae6ff"), (1, "#1f8cff"), round_=True)), s=lambda t: (1, 1 - 0.62 * rit(t) * (0.5 + 0.5 * osc(t, 8)))), p=(c * 60, -20), s=(c, 1))
    bas = G(P(machoire, fill=os_, line=e, w=22), P(*dents(4, 18, 5), fill="#ffffff", line=e, w=9), P(D("M-26 52C-10 60 10 60 26 52"), line="#b9a9b6", w=9),
            p=lambda t: (6 * osc(t, 3) * tombe(t), 86 + 40 * clac(t) + 62 * tombe(t)), r=lambda t: 10 * tombe(t))
    perso = pose(
        cheveux(BANANE, gel, encre=e, tours=4, vent=1.4, y=-112, r=lambda t: 0.4 * tangue(t)),
        P(lambda t: smooth([(-70, 60), (70, 60), (66, 96 + 40 * clac(t)), (0, 112 + 40 * clac(t)), (-66, 96 + 40 * clac(t))]), fill="#3a0d22", line=e, w=20, o=lambda t: 1 if tombe(t) < 0.1 else 0), bas,
        P(crane, fill=os_, line=e, w=24), P(D("M-138 26C-120 52 -104 60 -84 82L84 82C104 60 120 52 138 26C110 50 60 64 0 64C-60 64 -110 50 -138 26Z"), fill="#8f7d95", o=0.32),
        P(D("M-122 -46C-112 -78 -90 -98 -64 -106"), line="#ffffff", w=16), P(D("M96 -84L82 -66L94 -52L84 -38"), line="#a898a8", w=8), orbite(-1), orbite(1),
        P(D("M0 16C10 28 18 44 12 50C6 54 2 50 0 44C-2 50 -6 54 -12 50C-18 44 -10 28 0 16Z"), fill=e), P(*dents(68, 20, 6), fill="#ffffff", line=e, w=9),
        y=404, r=recul, dy=lambda t: -10 * abs(osc(t, 4)) * rit(t), s=0.96,
    )
    larmes = [vole(goutte(0.95, line="#1f5fa8", w=9), 256 + c * 128, 268, c * 92, -76, d, 0.30, g=160, r=(c * 50, c * 110), fondu=0.35) for c, d in ((-1, 0.04), (1, 0.16), (-1, 0.30), (1, 0.42), (-1, 0.54))]
    osselet = lambda: P(capsule(-30, 0, 30, 0, 9), ell(-34, -10, 12), ell(-34, 10, 12), ell(34, -10, 12), ell(34, 10, 12), fill=os_, line=e, w=18)
    mains_ = [G(osselet(), p=lambda t, c=c: (256 + c * 176, 420 - 34 * max(0, osc(t, 4, 0.25 + 0.12 * c)) * rit(t)), r=lambda t, c=c: c * (26 + 20 * osc(t, 4) * rit(t))) for c in (-1, 1)]
    return [[ombre_sol(y=470, w=120), *mains_, perso, *larmes]], sec, 0.06


def rouleau():
    """Au bout du rouleau. Il se déroule, il se déroule… et voilà."""
    sec = 3.0
    e = "#2b2338"
    vide = lambda t: keys(t, (0, 0.0), (0.06, 0.0), (0.62, 1, "lin"), (0.90, 1), (0.95, 0, "back"), (1, 0))
    las = lambda t: keys(t, (0, 0), (0.62, 1, "lin"), (0.90, 1), (0.94, 0), (1, 0))
    soupir = lambda t: keys(t, (0.64, 0), (0.72, 1, "io"), (0.82, 0), (1, 0))
    tremble = lambda t: 2.5 * osc(t, 20) * (1 if 0.06 < t < 0.62 else 0)
    r = lambda t: 126 - 70 * vide(t)  # demi-largeur du rouleau
    papier = Grad(-130, 0, 130, 0, (0, "#ffffff"), (0.6, "#f3eef6"), (1, "#c3b8d2"))
    tube = Grad(-56, 0, 56, 0, (0, "#e2b078"), (0.5, "#c08a52"), (1, "#7d5230"))
    cote = lambda t: D(f"M{-r(t)} -108C{-r(t)} -76 {r(t)} -76 {r(t)} -108L{r(t)} 104C{r(t)} 142 {-r(t)} 142 {-r(t)} 104Z")
    dessus = lambda t: ell(0, -108, r(t), 0.30 * r(t))
    points = [(x, y) for y in (-44, 82) for x in (-0.72, 0.0, 0.72)]
    feuille = lambda t: smooth([(r(t) - 6, -60), (r(t) + 26, -46), (r(t) + 34 + 5 * osc(t, 3), 20), (r(t) + 28 + 5 * osc(t, 3, 0.2), 88), (r(t) + 52, 128), (r(t) + 112 - 20 * vide(t), 136),
                                (r(t) + 112 - 20 * vide(t), 154), (r(t) + 30, 150), (r(t) - 6, 104)], sharp=(0, 5, 6, 8), tension=0.32)
    pal = {**BLEU, "encre": e, "paupiere": "#d3c6e2", "iris": e}
    visage = G(
        yeux(pal, ecart=38, y=0, rx=33, ry=39, ouvert=lambda t: 0.98 * cligne(t, 0.02) - 0.52 * las(t), pente=0, regard=lambda t: (5 * osc(t, 2) * (1 - las(t)), 12 * las(t)), pupille=0.8),
        P(lambda t: smooth([(-64, 34), (-40, 46 + 2 * las(t)), (-16, 36)], closed=False), lambda t: smooth([(16, 36), (40, 46 + 2 * las(t)), (64, 34)], closed=False), line="#a994bd", w=8, o=las),
        *[G(P(D("M-26 4C-16 -8 10 -10 26 -2C28 6 22 8 14 6C0 4 -10 6 -20 12C-28 12 -30 8 -26 4Z"), fill=e), p=lambda t, c=c: (c * 40, -56 + 6 * las(t)), r=lambda t, c=c: c * (6 + 18 * las(t))) for c in (-1, 1)],
        P(lambda t: smooth([(-24, 66 + 12 * las(t)), (0, 78 - 14 * las(t) - 4 * soupir(t)), (24, 66 + 12 * las(t))], closed=False), line=e, w=12), s=lambda t: 1.12 - 0.40 * vide(t),
    )
    perso = pose(
        P(feuille, fill=Grad(60, 0, 220, 60, (0, "#ffffff"), (1, "#d2c7de")), line=e, w=20, o=lambda t: 1 if 0.02 < t < 0.625 or t > 0.93 else 0),
        P(cote, dessus, fill=papier, line=e, w=24), P(dessus, fill="#fbf8fd", line=e, w=9), P(lambda t: ell(0, -108, 0.70 * r(t), 0.21 * r(t)), line="#d9cfe4", w=6, o=lambda t: 1 - vide(t)),
        *[P(lambda t, x=x, y=y: ell(x * r(t), y + 10 * (1 - x * x), 5, 5), fill="#cbbedb") for x, y in points],
        G(P(D("M-56 -108C-56 -90 56 -90 56 -108L56 104C56 124 -56 124 -56 104Z"), fill=tube), P(D("M-56 -40C-30 -28 30 -28 56 -46"), D("M-56 34C-30 46 30 46 56 28"), line="#8f6238", w=7, o=0.7), o=lambda t: 1 if vide(t) > 0.97 else 0),
        P(ell(0, -108, 54, 16), fill=tube, line=e, w=13), P(ell(0, -106, 36, 9), fill="#3b2418"), visage,
        y=434, dx=tremble, ecrase=lambda t: 0.05 * las(t) + 0.05 * soupir(t), s=1.0,
        r=lambda t: 3 * osc(t, 1) * (1 - vide(t)), x=236,
    )
    tas = G(P(lambda t: smooth([(-70, 12), (-40, -8 - 14 * vide(t)), (0, -2 - 26 * vide(t)), (44, -10 - 14 * vide(t)), (76, 12), (0, 20)]), fill="#ffffff", line=e, w=20), P(lambda t: smooth([(-40, 6), (-6, -2 - 14 * vide(t)), (34, 6)], closed=False), line="#c3b8d2", w=8), p=(408, 446), o=lambda t: 1 if 0.22 < t < 0.90 else 0, s=lambda t: 0.5 + 0.5 * min(1, vide(t) * 1.3))
    souffle = vole(fumee(0.7, fill="#ffffff"), 300, 356, 60, -10, 0.70, 0.18, s=(0.4, 1.3), fondu=0.7)
    pouf = [vole(fumee(1.0, fill="#ffffff", line=e, w=16), 236 + 90 * math.cos(a), 330 + 80 * math.sin(a), 70 * math.cos(a), 60 * math.sin(a), 0.915, 0.10, s=(0.9, 0.3), fondu=0.2) for a in [TAU * i / 7 for i in range(7)]]
    return [[ombre_sol(250, 460, 130), tas, perso, souffle, *pouf]], sec, 0.80


def seum():
    """Le seum : un nuage personnel, rien que pour lui, et sa flamme qui fume."""
    sec = 2.4
    lourd = lambda t: 0.5 + 0.5 * osc(t, 1)
    b = lambda t: 0.05 * osc(t, 1, 0.2)
    eclair = lambda t: 1 if 0.50 < t < 0.545 or 0.575 < t < 0.63 else 0
    sursaut = follow(eclair, sec, 3.6, 0.3)
    trempe = tuple((x, y, w * 0.92, h * 0.36, p * 1.5, c * 0.9, d) for x, y, w, h, p, c, d in BANANE)
    mouille = [vertical(-60, 30, "#8c2a2f", "#a83a2c", "#c4552a"), vertical(-46, 30, "#c4552a", "#d9803a", "#e8a04a"), vertical(-30, 30, "#f0b86a", "#ffe0a8", "#fff3d0")]
    perso = pose(
        cheveux(trempe, mouille, p=lambda t: plie(0, -118, b(t)), y=0, tours=3, vent=0.5), corps(b=b),
        accroche(
            yeux(ouvert=lambda t: 0.44 + 0.34 * sursaut(t), pente=0.34, bas=0.16, regard=lambda t: keys(t, (0, (-14, 6)), (0.46, (-14, 6)), (0.51, (0, -16)), (0.66, (0, -16)), (0.76, (-14, 6)), (1, (-14, 6))), pupille=0.86),
            sourcils(r=20, y=-78, dy=lambda t: -10 * sursaut(t), s=1.1),
            P(lambda t: smooth([(-52, 82), (-26, 62 - 3 * osc(t, 8)), (0, 58 + 3 * osc(t, 8)), (26, 62 - 3 * osc(t, 8)), (52, 82)], closed=False), line=ENCRE, w=14),
            P(D("M-30 98C-10 90 10 90 30 98"), line=ROUGE["ombre"], w=8, o=0.7), y=0, b=b,
        ),
        main("poing", -1, p=lambda t: (-92, 118 - 3 * lourd(t)), r=64, s=0.84), main("poing", 1, p=lambda t: (92, 118 - 3 * lourd(t)), r=-64, s=0.84),
        y=456, s=0.86, ecrase=lambda t: 0.05 + 0.03 * lourd(t) - 0.06 * sursaut(t), dx=lambda t: 5 * sursaut(t) * osc(t, 24),
    )
    boules = [(-112, 6, 46), (-62, -30, 58), (4, -44, 66), (70, -26, 56), (118, 8, 44), (0, 18, 60), (-58, 20, 44), (62, 22, 44)]
    nuage = G(
        P(*[ell(x, y, r) for x, y, r in boules], fill=Grad(-60, -100, 60, 60, (0, "#9aa3c4"), (0.6, "#5d6488"), (1, "#363b5c")), line="#171a30", w=24), P(*[ell(x - 12, y - 16, r * 0.42, r * 0.26) for x, y, r in boules[1:4]], fill="#c5cce4", o=0.55),
        P(*[ell(x, y, r) for x, y, r in boules], fill="#fff6c8", o=lambda t: 0.75 * eclair(t)),
        G(yeux({**BLEU, "encre": "#171a30", "paupiere": "#4a5074", "iris": "#171a30"}, ecart=34, y=-8, rx=21, ry=24, ouvert=0.62, pente=0.35, regard=(0, 9), pupille=0.6), P(D("M-18 34C-6 26 10 26 20 32"), line="#171a30", w=9)),
        p=lambda t: (256 + 10 * osc(t, 1), 112 + 5 * osc(t, 2) - 6 * sursaut(t)), s=lambda t: (1 + 0.05 * sursaut(t), 1 - 0.05 * sursaut(t)),
    )
    pluie = [vole(P(capsule(0, -17, -4, 17, 4.5), fill="#8fd6ff", line="#2a5fa8", w=6), 142 + (i * 67) % 232, 168, -14, 170 + 60 * ((i * 0.37) % 1) if 60 < (i * 67) % 232 < 176 else 262, (i * 0.137) % 1, 0.24, fondu=0.2) for i in range(14)]
    flaques = [G(P(ell(0, 0, 20, 6), line="#8fd6ff", w=6), p=(x, 462), s=lambda t, d=d: 0.3 + 1.0 * (age(t, d, 0.2) or 0), o=lambda t, d=d: 1 - age(t, d, 0.2) if age(t, d, 0.2) is not None else 0) for x, d in ((108, 0.1), (404, 0.35), (92, 0.6), (420, 0.8))]
    foudre = G(P(D("M18 -62L-26 8L0 8L-16 62L34 -14L6 -14L26 -62Z"), fill=Grad(0, -60, 0, 60, (0, "#fffbe0"), (1, "#ffc21f")), line=ENCRE, w=16), p=(388, 206), r=-14, o=eclair, s=1.05)
    fume = [vole(fumee(0.6, fill="#c9c3d4"), 300, 234, 26 * (-1) ** i, -40, d, 0.24, s=(0.4, 1.2), fondu=0.7) for i, d in enumerate((0.05, 0.40, 0.75))]
    return [[ombre_sol(y=470), *flaques, *fume, perso, *pluie, foudre, nuage]], sec, 0.10


def facepalm():
    """La main dans la figure. Il l'a relu trois fois, et c'est toujours aussi bête."""
    sec = 2.8
    clac = 0.30
    va = lambda t: keys(t, (0, 0), (0.12, 0), (0.22, -0.16, "io"), (clac, 1, "in"), (0.78, 1), (0.92, 0, "io"), (1, 0))
    glisse = lambda t: keys(t, (0.42, 0), (0.74, 1, "io"), (0.80, 1), (0.90, 0), (1, 0))
    coup = follow(lambda t: 1 if clac < t < clac + 0.07 else 0, sec, 3.8, 0.24)
    dessous = lambda t: 1 if clac - 0.01 < t < 0.82 else 0
    non = lambda t: osc(t, 6) * keys(t, (0.44, 0), (0.5, 1), (0.74, 1), (0.80, 0), (1, 0))
    b = lambda t: -0.12 * coup(t) + 0.07 * non(t) - 0.05 * dessous(t)
    perso = pose(
        quoi(
            G(yeux_quoi(ouvert=lambda t: 0.62 * cligne(t, 0.08), regard=(0, 8), pente=0), o=lambda t: 1 - dessous(t)),
            G(*[P(lambda t, c=c: smooth([(c * 62 - 34, -14 + 10 * glisse(t)), (c * 62, -2 + 26 * glisse(t)), (c * 62 + 34, -14 + 10 * glisse(t))], closed=False), line=NUIT, w=14) for c in (-1, 1)],
              P(lambda t: smooth([(28, 4 + 12 * glisse(t)), (62, 16 + 34 * glisse(t)), (98, 2 + 12 * glisse(t)), (62, 30 + 44 * glisse(t))]), fill="#e2647e", line=NUIT, w=9, o=lambda t: 1 if glisse(t) > 0.35 else 0), o=dessous),
            sourcils(BLEU, ecart=66, y=-88, r=lambda t: 6 - 22 * dessous(t), dy=lambda t: 8 * glisse(t), s=0.9),
            P(lambda t: smooth([(-40, 70 + 6 * glisse(t)), (0, 58 + 4 * glisse(t)), (40, 70 + 6 * glisse(t))], closed=False), line=NUIT, w=13), b=b, plie_=0.1,
        ),
        main("poing", -1, encre=NUIT, p=(-164, 108), r=22, s=0.84),
        G(main("ouverte", 1, encre=NUIT, s=1.42), p=lambda t: (196 - 178 * va(t) + 4 * coup(t), 96 - 92 * va(t) + 46 * glisse(t) + 90 * va(t) * (1 - va(t))), r=lambda t: 30 - 46 * va(t) + 6 * non(t)),
        ecrase=lambda t: 0.09 * coup(t) + 0.03 * glisse(t), s=0.96,
    )
    eclat = G(P(*[capsule(118 * math.cos(a), 118 * math.sin(a), 152 * math.cos(a), 152 * math.sin(a), 7.5) for a in (-2.7, -2.15, -1.57, -1.0, -0.45)], fill="#ffe25a", line=ENCRE, w=12), p=(262, 300), o=lambda t: 1 if clac < t < clac + 0.10 else 0, s=lambda t: 0.94 + 1.6 * max(0, t - clac))
    soupir = vole(fumee(0.8, fill="#dfe8f7"), 210, 402, -66, 8, 0.56, 0.22, s=(0.4, 1.3), fondu=0.7)
    return [[ombre_sol(), eclat, perso, soupir]], sec, 0.36


def mytho():
    """Le mytho. Le nez pousse à chaque phrase, un oiseau s'y est installé."""
    sec = 3.0
    pousse = lambda t: keys(t, (0, 0), (0.08, 0), (0.15, 0.30, "back"), (0.24, 0.30), (0.31, 0.62, "back"), (0.40, 0.62), (0.47, 1, "back"), (0.88, 1), (0.94, 0, "in"), (1, 0))
    parle = lambda t: abs(osc(t, 9)) * (1 if 0.06 < t < 0.50 else 0)
    suit = follow(pousse, sec, 3.2, 0.24)
    pris = lambda t: 1 if 0.56 < t < 0.90 else 0
    b = lambda t: -0.03 * osc(t, 2) - 0.05 * suit(t)
    long = lambda t: 30 + 226 * suit(t)
    bois = Grad(0, -20, 0, 22, (0, "#b9d6fb"), (1, "#6a8bd8"))
    nez = G(
        P(lambda t: smooth([(0, -20), (long(t) * 0.5, -17), (long(t), -15), (long(t) + 15, 0), (long(t), 15), (long(t) * 0.5, 17), (0, 20)], sharp=(0, 6)), fill=bois, line=NUIT, w=22), P(lambda t: capsule(14, -9, max(16, long(t) - 14), -7, 3), fill="#ffffff", o=0.8),
        G(P(D("M0 0C6 -18 20 -30 38 -34C40 -16 26 2 0 0Z"), fill="#5fcf5a", line=NUIT, w=15), P(D("M6 -4L26 -22"), line="#2f8f3a", w=5), p=lambda t: (long(t) * 0.52, -14), s=lambda t: max(0.001, min(1, (suit(t) - 0.55) / 0.35))),
        p=(8, 40), r=lambda t: -7 - 5 * suit(t) + 1.5 * osc(t, 6) * suit(t),
    )
    perso = pose(
        quoi(
            yeux_quoi(y=-32, ouvert=lambda t: 0.96 * cligne(t, 0.60, 0.68), regard=lambda t: (keys(t, (0, 0), (0.06, -14), (0.24, 14, "hold"), (0.40, -14, "hold"), (0.52, 20), (0.86, 20), (0.92, 0), (1, 0)), 2 + 8 * suit(t)), pupille=lambda t: 0.76 - 0.24 * pris(t)),
            sourcils(BLEU, ecart=66, y=-102, r=lambda t: -10 - 14 * pris(t), dy=lambda t: -10 * parle(t) - 8 * pris(t), s=0.85), P(ell(-110, 36, 24, 14), fill="#ffb3c4", o=0.8),
            G(bouche(BLEU, x=-14, y=78, w=46, sourire=12, ouvre=lambda t: 8 + 28 * parle(t), dents=0, langue=0.5, croc=0), o=lambda t: 1 - pris(t)),
            G(P(lambda t: smooth([(-58, 86), (-36, 94), (-14, 84), (8, 94), (30, 86)], closed=False), line=NUIT, w=13), o=pris), nez, b=b,
        ),
        main("ouverte", -1, encre=NUIT, p=lambda t: (-160, 86 - 34 * parle(t)), r=lambda t: -22 - 14 * parle(t), s=0.86),
        x=176, s=0.92,
    )
    bout = lambda t: (176 + 0.92 * (8 + (long(t) - 14) * math.cos(math.radians(7 + 5 * suit(t)))), SOL - 0.92 * BAS + 0.92 * (40 - (long(t) - 14) * math.sin(math.radians(7 + 5 * suit(t))) - 18))
    present = lambda t: keys(t, (0.52, 0), (0.60, 1, "out"), (0.87, 1), (0.93, 0, "in"), (1, 0))
    oiseau = G(
        P(*[capsule(x, 26, x, 40, 3.5) for x in (-7, 9)], fill="#ff8a1f", line=ENCRE, w=9),
        P(D("M-36 6L-66 -8L-60 14Z"), fill="#e8a010", line=ENCRE, w=16), P(ell(0, 0, 38, 33), fill=Grad(-20, -26, 24, 30, (0, "#fff27a"), (1, "#ffb01f")), line=ENCRE, w=19),
        P(D("M34 -10L58 -2L34 8Z"), fill="#ff7a1f", line=ENCRE, w=12), P(ell(14, -9, 6.5, 7.5), fill=ENCRE), P(ell(16, -12, 2.4), fill="#ffffff"),
        G(P(D("M-20 -4C-12 14 6 18 16 6C8 -4 -6 -8 -20 -4Z"), fill="#e8a010", line=ENCRE, w=11), r=lambda t: 26 * osc(t, 10) * (1 if t < 0.62 or t > 0.86 else 0), a=(-16, 0), p=(-16, 0)),
        p=lambda t: (bout(t)[0] + 10 * (1 - present(t)), bout(t)[1] - 34 - 90 * (1 - present(t)) - 5 * abs(osc(t, 5)) * (1 if 0.64 < t < 0.84 else 0)), s=lambda t: 0.86 * present(t) + 0.001,
    )
    return [[ombre_sol(176), perso, oiseau]], sec, 0.72


def greve():
    """En grève. C'est non, et il le fait savoir."""
    sec = 2.0
    crie = lambda t: 1 if (t * 4) % 1 < 0.62 else 0
    onde = lambda t: max(0.0, osc(t, 4)) ** 0.7
    ressort = follow(lambda t: onde(t), sec, 5.0, 0.35)
    agite = lambda t: osc(t, 2)
    suit = follow(agite, sec, 2.4, 0.25)
    b = lambda t: 0.06 * osc(t, 2) - 0.05 * ressort(t)
    pancarte = G(
        P(capsule(0, 20, 0, 206, 10), fill=Grad(-10, 0, 10, 0, (0, "#f2c07a"), (1, "#a8692e")), line=ENCRE, w=20),
        P(D("M-108 -66L104 -74C112 -74 116 -70 116 -62L118 44C118 52 114 56 106 56L-104 62C-112 62 -116 58 -116 50L-118 -58C-118 -64 -114 -66 -108 -66Z"), fill=Grad(0, -70, 0, 60, (0, "#ffffff"), (1, "#eadfe4")), line=ENCRE, w=24),
        G(mot("NON", 104, fill="#dc2626", line="#dc2626", w=5), p=(0, 32), r=-2), a=(0, 180), p=(104, 386), r=lambda t: -7 + 7 * suit(t), s=0.98,
    )
    perso = pose(
        cheveux(p=lambda t: plie(0, -118, b(t)), y=0, tours=4, force=lambda t: 1 + 0.12 * ressort(t)), corps(b=b),
        accroche(
            yeux(ouvert=lambda t: 0.60 + 0.14 * ressort(t), pente=0.46, regard=(12, 2), pupille=0.86), sourcils(r=22, y=-78, dy=lambda t: -8 * ressort(t), s=1.12),
            bouche(x=6, y=52, w=lambda t: 50 + 8 * ressort(t), sourire=-10, ouvre=lambda t: 14 + 52 * ressort(t), dents=0.3, langue=0.5), y=0, b=b,
        ), x=308, s=0.82, y=446, ecrase=lambda t: -0.03 * ressort(t),
    )
    megaphone = G(
        P(D("M-52 -20L-52 20L-34 24L-34 -24Z"), fill="#fff6f0", line=ENCRE, w=18), P(D("M-34 -24L48 -68L48 68L-34 24Z"), fill=Grad(0, -60, 0, 60, (0, "#ffffff"), (1, "#d9cfe0")), line=ENCRE, w=20), P(D("M4 -44.5L24 -55L24 55L4 44.5Z"), fill="#ef4444"),
        P(ell(48, 0, 17, 68), fill="#7d0d36", line=ENCRE, w=18), P(ell(46, 0, 9, 42), fill="#ef4444", o=0.9), main("poing", 1, p=(-8, 34), r=10, s=0.74), p=lambda t: (410 + 6 * ressort(t), 382 - 4 * ressort(t)), r=lambda t: -12 - 4 * ressort(t), s=lambda t: 0.94 + 0.08 * ressort(t),
    )
    sons = [G(P(lambda t: smooth([(0, -34), (18, 0), (0, 34)], closed=False), line="#ffe25a", w=13), p=lambda t, d=d: (478 + 36 * (age(t, d, 0.2) or 0), 366 - 9 * (age(t, d, 0.2) or 0)), r=-12, s=lambda t, d=d: 0.6 + 0.75 * (age(t, d, 0.2) or 0), o=lambda t, d=d: 1 - age(t, d, 0.2) ** 2 if age(t, d, 0.2) is not None else 0) for d in (0.0, 0.08, 0.25, 0.33, 0.5, 0.58, 0.75, 0.83)]
    fumigene = [vole(fumee(1.25, fill=c), 440, 470, -60 + 22 * (i % 4), -230, i / 9, 0.6, s=(0.5, 1.6), fondu=0.6) for i, c in enumerate(("#ff5a5a", "#ff8a7a", "#ef4444") * 3)]
    return [[*fumigene, ombre_sol(308, 466, 118), perso, pancarte, G(main("poing", -1, s=0.86), p=(106, 386), r=lambda t: -7 + 7 * suit(t)), *sons, megaphone]], sec, 0.06


SCENES = {"carre": carre, "mort": mort, "rouleau": rouleau, "seum": seum, "facepalm": facepalm, "mytho": mytho, "greve": greve}
