"""FEUR : une émotion, une coupe de cheveux. Chaque scène renvoie (calques, durée en secondes, instant de la pose fixe)."""

import math

from effets import age, cligne, etoile, fumee, goutte, peigne, scintille, vole
from lottie import TAU, D, G, Grad, P, capsule, ease, ell, follow, keys, move, osc, smooth, vertical
from rig import BAS, BLANC, ENCRE, ROUGE, SOL, accroche, bouche, cheveux, corps, main, ombre_sol, plie, pose, sourcils, yeux, yeux_fermes


def feur():
    """La signature : un coup de peigne dans la banane, un clin d'œil, la canine qui brille."""
    sec = 2.8
    passe = lambda t: keys(t, (0.10, 0), (0.16, 0), (0.42, 1), (0.52, 1), (0.53, 0, "hold"))
    appui = lambda t: math.sin(math.pi * passe(t)) if 0.16 < t < 0.42 else 0
    b = lambda t: keys(t, (0, 0.03), (0.16, -0.10), (0.42, 0.13), (0.60, 0.02, "back"), (1, 0.03))
    force = follow(lambda t: 1 - 0.20 * appui(t) + (0.24 if 0.42 < t < 0.54 else 0), sec, 3, 0.25)
    tangue = follow(lambda t: 40 * b(t) + 16 * appui(t), sec, 2.2, 0.3)

    def bras(t):  # la main qui coiffe longe la banane, de la tempe à la pointe
        return keys(t, (0, (424, 300)), (0.16, (146, 196)), (0.27, (226, 128), "lin"), (0.42, (396, 122), "out"), (0.62, (424, 300)), (1, (424, 300)))

    clin = lambda t: keys(t, (0.52, 0.84), (0.57, 0), (0.70, 0), (0.76, 0.84))
    regard = lambda t: keys(t, (0, (6, 4)), (0.10, (6, 4)), (0.18, (-10, -16)), (0.40, (15, -16)), (0.52, (6, 4)), (1, (6, 4)))
    perso = pose(
        cheveux(p=lambda t: (plie(0, -118, b(t))[0], plie(0, -118, b(t))[1]), r=tangue, force=force, tours=4),
        corps(b=b),
        accroche(
            yeux(regard=regard, ouvert=lambda t: min(0.84, 1.1 * cligne(t, 0.13)), ouvert2=clin, pente=0.12),
            sourcils(r=9, dy=lambda t: -10 * appui(t), r2=-12, dy2=lambda t: keys(t, (0, -14), (0.52, -14), (0.57, 10), (0.70, 10), (0.76, -14), (1, -14))),
            bouche(w=68, sourire=14, ouvre=lambda t: keys(t, (0, 50), (0.2, 30), (0.42, 30), (0.55, 60, "back"), (0.8, 50)), biais=9),
            y=0, b=b,
        ),
        main("index", -1, p=lambda t: (-196 + 8 * osc(t), keys(t, (0, 40), (0.5, 48), (0.56, 14, "back"), (0.75, 40)) + 4 * osc(t, 2)), r=lambda t: keys(t, (0, -16), (0.5, -10), (0.56, -34, "back"), (0.78, -16)), s=0.92),
        ecrase=lambda t: keys(t, (0, 0), (0.14, 0.05), (0.42, -0.03), (0.50, 0.07), (0.60, -0.03), (0.72, 0)),
    )
    outil = G(
        G(peigne(), p=(-6, -40), r=lambda t: keys(t, (0, -78), (0.16, -52), (0.27, -16), (0.42, 26), (0.62, -78), (1, -78)), s=0.9),
        main("poing", 1, s=0.9), p=bras,
        r=lambda t: keys(t, (0, 12), (0.16, -6), (0.42, 18), (0.62, 12), (1, 12)),
    )
    braises = [vole(P(ell(0, 0, 9), fill=c), 200 + 46 * i, 96 - 8 * i, 40 + 14 * i, -60 - 12 * (i % 3), 0.22 + 0.045 * i, 0.24, g=30) for i, c in enumerate(("#ffd23c", "#ff8a1a", "#fff0a8", "#ff6a1c", "#ffd23c"))]
    return [[ombre_sol(), perso, outil, *braises, scintille(232, 392, 0.54, 0.26, 62)]], sec, 0


def rire():
    """Mort de rire : il part en arrière, se plie en deux, tape par terre, et ça repart."""
    sec = 2.0
    rafale = lambda t: 0.5 + 0.5 * osc(t, 10)
    b = lambda t: keys(t, (0, -0.22), (0.16, -0.26), (0.40, 0.62), (0.84, 0.56), (1, -0.22)) + 0.035 * osc(t, 10)
    tangue = follow(lambda t: 55 * b(t), sec, 2.4, 0.25)
    coup = lambda t: keys(t, (0.36, 0), (0.44, 1, "in"), (0.52, 0.1), (0.60, 1, "in"), (0.68, 0.1), (0.76, 1, "in"), (0.90, 0), (1, 0))
    perso = pose(
        cheveux(p=lambda t: plie(0, -118, b(t)), r=tangue, tours=4, vent=1.5),
        corps(b=b),
        accroche(
            G(yeux_fermes(genre="serre", y=-18), s=lambda t: (1, 0.9 + 0.12 * rafale(t)), a=(0, -18), p=(0, -18)),
            sourcils(r=-16, dy=lambda t: -8 - 8 * rafale(t)),
            bouche(x=0, y=36, w=lambda t: 74 + 6 * rafale(t), sourire=6, ouvre=lambda t: 62 + 24 * rafale(t), langue=0.55, dents=0.26),
            y=0, b=b, dy=lambda t: keys(t, (0, -10), (0.4, 14), (0.84, 14), (1, -10)),
        ),
        main("poing", -1, p=lambda t: (plie(-150, 60, b(t))[0] + 40, 96 + 6 * rafale(t)), r=40, s=0.88),
        main("plate", 1, p=lambda t: (212 + 20 * coup(t), 20 + 96 * coup(t) - 70 * keys(t, (0, 1), (0.36, 0.6), (0.44, 0), (0.9, 0.2), (1, 1))), r=lambda t: 24 + 58 * coup(t), s=0.92),
        ecrase=lambda t: 0.06 * osc(t, 10, 0.2) + keys(t, (0, -0.05), (0.40, 0.08), (0.84, 0.08), (1, -0.05)),
        dx=lambda t: keys(t, (0, 18), (0.40, -52), (0.84, -48), (1, 18)),
    )
    larmes = []
    for i in range(8):
        n, cote = i / 8, 1 if i % 2 else -1
        x, y = plie(cote * 104, -10, b(n))
        depart = keys(n, (0, 18), (0.40, -52), (0.84, -48), (1, 18))
        larmes.append(vole(goutte(0.7), 256 + depart + x, SOL - BAS + y, cote * (70 + 12 * (i % 3)), -110, n, 0.34, g=190, r=(cote * 40, cote * 130)))
    chocs = [G(P(D("M-34 6L-58 -4"), D("M-22 -14L-36 -34"), D("M22 -14L36 -34"), D("M34 6L58 -4"), line=BLANC, w=9), p=(456, 452),
               s=lambda t, m=m: 0.6 + 0.6 * (age(t, m, 0.09) or 0), o=lambda t, m=m: 0 if age(t, m, 0.09) is None else 1) for m in (0.44, 0.60, 0.76)]
    return [[ombre_sol(), perso, *larmes, *chocs]], sec, 0.08


def rage():
    """Énervé : il se tasse, tremble, puis explose. La mèche vire au chalumeau bleu."""
    sec = 2.4
    tension = lambda t: keys(t, (0, 1), (0.24, 1), (0.34, 0), (0.92, 0), (0.955, 1, "out"), (1, 1))  # 1 = en pleine explosion
    monte = lambda t: keys(t, (0.30, 0), (0.92, 1, "in"), (0.955, 0), (1, 0))  # 0 à 1 : la pression monte
    ressort = follow(tension, sec, 3.4, 0.28)
    dx = lambda t: (2 + 6 * monte(t) + 6 * tension(t)) * osc(t, 36)
    chalumeau = [
        vertical(-230, 20, "#2f3bff", "#7a5cff", "#ff4b6a"), vertical(-190, 20, "#4fc3ff", "#a9d8ff", "#ffa9c4"),
        vertical(-130, 20, "#e8fbff", "#ffffff", "#fff0b0"),
    ]
    pointes = ((-88, 30, 66, 96, -28, -8, 0.1), (-46, 20, 92, 150, -14, 8, 0.4), (88, 30, 70, 104, 26, 10, 0.65), (22, 18, 128, 190, 0, 10, 0))
    crie = lambda t: 1 if tension(t) > 0.3 else 0
    perso = pose(
        G(cheveux(pointes, chalumeau, force=lambda t: 0.5 + 0.55 * ressort(t), tours=12, vent=0.8), o=crie),
        G(cheveux(pointes, force=lambda t: 0.72 - 0.22 * monte(t), tours=12, vent=0.7), o=lambda t: 1 - crie(t)),
        corps(),
        G(P(ell(0, -10, 150, 118), fill=Grad(0, -10, 150, -10, (0, "#ff1f14", 0.8), (1, "#ff1f14", 0), round_=True)), o=lambda t: max(monte(t), tension(t))),
        accroche(
            yeux(ouvert=lambda t: 0.58 + 0.24 * ressort(t), pente=0.62, bas=0.14, pupille=lambda t: 0.74 - 0.18 * ressort(t), regard=lambda t: (2 * osc(t, 24), 8)),
            sourcils(y=-76, r=26, dy=lambda t: 12 - 8 * ressort(t), s=1.22),
            G(bouche(x=0, y=70, w=lambda t: 62 + 8 * monte(t), sourire=-40, ouvre=46, dents=1, langue=0, croc=0),
              P(D("M-34 36L-34 74"), D("M0 32L0 76"), D("M34 36L34 74"), D("M-60 56C-30 48 30 48 60 56"), line=ENCRE, w=7), o=lambda t: 1 - crie(t)),
            G(bouche(x=0, y=48, w=lambda t: 56 + 26 * ressort(t), sourire=lambda t: -18 - 8 * ressort(t), ouvre=lambda t: 36 + 66 * ressort(t), dents=0.24, langue=0.5), o=crie),
            y=0,
        ),
        main("poing", -1, p=lambda t: (-184 - 14 * ressort(t), 66 - 78 * ressort(t) + 12 * monte(t)), r=lambda t: -8 - 14 * ressort(t)),
        main("poing", 1, p=lambda t: (184 + 14 * ressort(t), 66 - 78 * ressort(t) + 12 * monte(t)), r=lambda t: 8 + 14 * ressort(t)),
        dx=dx, ecrase=lambda t: 0.19 * monte(t) - 0.08 * ressort(t), s=lambda t: 1 + 0.08 * ressort(t),
    )
    vapeur = [vole(fumee(0.9, fill="#fff4ee"), 256 + c * 158, 262, c * 74, -34 - 20 * (i % 2), 0.46 + 0.1 * i, 0.16, s=(0.5, 1.4), fondu=0.6) for i in range(4) for c in (-1, 1)]
    aura = G(P(ell(0, 0, 205), fill=Grad(0, 0, 205, 0, (0, "#ff5a1f", 1), (0.6, "#ff2a1a", 0.7), (1, "#ff1a1a", 0), round_=True)),
             p=(256, 290), o=lambda t: max(0, tension(t)), s=lambda t: 0.6 + 0.4 * ressort(t) + 0.03 * osc(t, 24))
    eclats = [vole(P(ell(0, 0, 11), fill=c), 256 + 120 * math.cos(a), 290 + 90 * math.sin(a), 120 * math.cos(a), 120 * math.sin(a), 0.94, 0.24) for a, c in zip([TAU * i / 9 + 0.3 for i in range(9)], ["#ffd23c", "#ff6a1c", "#58c7ff"] * 3)]
    return [[ombre_sol(), aura, *vapeur, perso, *eclats]], sec, 0.03


def choc():
    """Chokbar : il sursaute, les yeux doublent, la mâchoire tombe au sol, la mèche se hérisse."""
    sec = 2.2
    coup = lambda t: keys(t, (0, 1), (0.62, 1), (0.78, 0), (0.90, 0), (0.955, 1, "back"), (1, 1))
    tasse = lambda t: keys(t, (0, 0), (0.80, 0), (0.90, 1), (0.93, 0), (1, 0))
    ressort = follow(coup, sec, 3.2, 0.36)
    frisson = lambda t: 2.5 * coup(t) * osc(t, 30)
    herisse = tuple((x, 26, 62, 112 + 26 * (i % 2), x * 0.6, x * 0.15, 0.13 * i) for i, x in enumerate((-104, -62, -20, 22, 64, 106)))
    perso = pose(
        G(cheveux(herisse, force=lambda t: 0.2 + 0.8 * min(ressort(t), 1.15), vent=0.35, tours=6), o=lambda t: 1 if coup(t) > 0.3 else 0),
        G(cheveux(tours=4), o=lambda t: 0 if coup(t) > 0.3 else 1),
        corps(),
        accroche(
            G(yeux(ecart=60, pupille=lambda t: 1 - 0.66 * coup(t), regard=lambda t: (1.4 * frisson(t), -frisson(t)), ouvert=lambda t: min(1, 0.8 + 0.3 * coup(t)) * cligne(t, 0.74)), a=(0, -14), p=lambda t: (0, -14 - 20 * ressort(t)), s=lambda t: 1 + 0.30 * ressort(t)),
            sourcils(y=-88, r=-14, dy=lambda t: -74 * ressort(t), s=0.9),
            bouche(x=0, y=58, w=lambda t: 26 + 20 * ressort(t), sourire=lambda t: 4 - 22 * ressort(t), ouvre=lambda t: 6 + 104 * ressort(t), dents=lambda t: 0.16 * coup(t), langue=0.34, croc=0),
            y=0,
        ),
        main("ouverte", -1, p=lambda t: (-186 - 14 * ressort(t), 60 - 84 * ressort(t)), r=lambda t: -10 - 12 * ressort(t), s=0.95),
        main("ouverte", 1, p=lambda t: (186 + 14 * ressort(t), 60 - 84 * ressort(t)), r=lambda t: 10 + 12 * ressort(t), s=0.95),
        ecrase=lambda t: 0.20 * tasse(t) - 0.10 * ressort(t), dx=frisson,
        dy=lambda t: -16 * math.sin(math.pi * min(1, (age(t, 0.92, 0.16) or 0))),
    )
    traits = [P(D(f"M{256 + 236 * math.cos(a):.0f} {262 + 236 * math.sin(a):.0f}L{256 + 206 * math.cos(a):.0f} {262 + 206 * math.sin(a):.0f}"), line="#ffd23c", w=13, o=lambda t: keys(t, (0, 1), (0.14, 1), (0.26, 0), (0.93, 0), (0.95, 1), (1, 1))) for a in [math.radians(d) for d in (-160, -142, -38, -20, 200 - 40, 20)]]
    return [[ombre_sol(k=lambda t: 1 - 0.2 * math.sin(math.pi * min(1, (age(t, 0.92, 0.16) or 0)))), *traits, perso]], sec, 0.10


def pleure():
    """Il se retient, la lèvre tremble, puis les vannes s'ouvrent. La mèche s'éteint sous la pluie de larmes."""
    sec = 3.0
    lache = lambda t: keys(t, (0, 1), (0.52, 1), (0.64, 0), (0.86, 0), (0.93, 1), (1, 1))
    hoquet = lambda t: lache(t) * osc(t, 9)
    b = lambda t: 0.06 * osc(t, 1) * lache(t)
    mouille = [vertical(-60, 20, "#5b6478", "#7d6a72", "#c5653c"), vertical(-46, 20, "#8c93a6", "#e08a4a", "#ffb03c"), vertical(-30, 20, "#ffd23c", "#ffe58a", "#fff3c4")]
    meches = ((-70, 26, 62, 52, -46, -40, 0.1), (-20, 20, 70, 74, -30, -34, 0.4), (62, 26, 66, 58, 44, 44, 0.7), (24, 20, 74, 88, 14, 40, 0))
    ouvre_yeux = lambda t: 1 if lache(t) < 0.35 else 0

    def ruisseau(cote):
        def forme(t):
            o, k = osc(t, 6, 0.25 * cote), lache(t)
            l, h = 24 * k + 0.5, 148 * k + 2
            x = cote * 62
            return smooth([(x - l, 4), (x + l, 4), (x + l + cote * 12 + 4 * o, 4 + h * 0.5), (x + l * 1.5 + cote * 26 - 4 * o, 4 + h),
                           (x - l * 1.4 + cote * 22 + 4 * o, 4 + h), (x - l + cote * 8 - 4 * o, 4 + h * 0.5)], sharp=(0, 1, 3, 4))
        file = lambda t, d: ((t * 6 + d) % 1)
        reflets = [P(lambda t, d=d: move(D("M0 0L0 26"), cote * (62 + 18 * file(t, d)) + 7 * (-1) ** i, 14 + 120 * file(t, d)), line="#ffffff", w=9,
                     o=lambda t, d=d: 0.95 * lache(t) * math.sin(math.pi * file(t, d))) for i, d in enumerate((0, 0.5))]
        return G(P(forme, fill=vertical(4, 180, "#c9f1ff", "#6fcbff", "#3f9cf0"), line=ENCRE, w=10), *reflets)

    perso = pose(
        cheveux(meches, mouille, force=lambda t: 0.9 + 0.3 * (1 - lache(t)), tours=3, vent=0.8, p=lambda t: plie(0, -118, b(t))),
        corps(b=b),
        accroche(
            G(yeux(y=-16, bas=0.12, pente=-0.4, ouvert=0.92, regard=lambda t: (3 * osc(t, 8), 6), pupille=lambda t: 1.14 + 0.06 * osc(t, 12)), o=ouvre_yeux),
            G(ruisseau(-1), ruisseau(1), o=lambda t: 1 if lache(t) > 0.03 else 0),
            G(yeux_fermes(genre="rire", ecart=60, y=-2), s=lambda t: (1, 1 + 0.12 * osc(t, 9)), a=(0, -2), p=(0, -2), o=lambda t: 1 - ouvre_yeux(t)),
            sourcils(y=-72, r=lambda t: -24 - 6 * lache(t), dy=lambda t: 4 * hoquet(t) - 12 * ouvre_yeux(t)),
            bouche(x=0, y=70, w=lambda t: 30 + 22 * lache(t), sourire=lambda t: -14 - 10 * lache(t) + 3 * (1 - lache(t)) * osc(t, 24), ouvre=lambda t: 3 + 56 * lache(t) + 9 * hoquet(t), dents=lambda t: 0.2 * lache(t), langue=lambda t: 0.5 * lache(t), croc=0),
            y=0, b=b,
        ),
        main("poing", -1, p=lambda t: (-172 + 20 * (1 - lache(t)), 60 - 20 * (1 - lache(t)) + 9 * hoquet(t)), r=-24, s=0.84),
        main("poing", 1, p=lambda t: (172 - 20 * (1 - lache(t)), 60 - 20 * (1 - lache(t)) - 9 * hoquet(t)), r=24, s=0.84),
        ecrase=lambda t: 0.05 * hoquet(t) + 0.06 * (1 - lache(t)),
    )
    niveau = lambda t: 0.72 + 0.3 * keys(t, (0, 0.5), (0.52, 1), (0.93, 0.1), (1, 0.5))
    eau = Grad(-190, 0, 190, 0, (0, "#6fcbff"), (0.5, "#c9f1ff"), (1, "#3f9cf0"))
    flaque = G(P(ell(0, 0, 200, 30), fill=eau, line=ENCRE, w=12), p=(256, 452), s=niveau)
    devant = G(P(D("M-196 6C-120 22 120 22 196 6C170 40 -170 40 -196 6Z"), fill=eau), p=(256, 452), s=niveau)
    ronds = [G(P(ell(0, 0, 46, 11), line="#ffffff", w=6), p=(256 + c * 92, 456), s=lambda t, d=d: 0.3 + 0.9 * ((t * 6 + d) % 1), o=lambda t, d=d: lache(t) * (1 - (t * 6 + d) % 1)) for c in (-1, 1) for d in (0, 0.5)]
    eclabousse = [vole(goutte(0.55), 256 + c * 96, 446, c * (44 + 18 * (i % 2)), -86, (0.02 + 0.065 * i) % 1, 0.17, g=108) for i in range(8) for c in (-1, 1)]
    volute = [vole(fumee(0.8, fill="#9aa2b4"), 262, 176, 22 * (-1) ** i, -92, 0.1 + 0.2 * i, 0.34, s=(0.5, 1.2), fondu=0.6) for i in range(4)]
    return [[flaque, *volute, perso, devant, *ronds, *eclabousse]], sec, 0.2


def star():
    """Arrogant : « parce que je le vaux bien ». Des cheveux de feu interminables, au ralenti, comme dans une pub."""
    sec = 3.0
    cote = follow(lambda t: keys(t, (0, 1), (0.10, 1), (0.30, -1), (0.60, -1), (0.80, 1), (1, 1)), sec, 1.7, 0.55)
    tete = follow(lambda t: keys(t, (0, 0.5), (0.05, 0.5), (0.12, 1), (0.26, -1), (0.38, -0.5), (0.55, -0.5), (0.62, -1), (0.76, 1), (0.88, 0.5), (1, 0.5)), sec, 3, 0.55)
    b = lambda t: 0.13 * tete(t)

    def meche_longue(x, long, large, retard, taille=1.0, maigre=1.0, n=5):
        """Une flamme très longue, couchée par le vent, dont l'ondulation court de la racine à la pointe."""
        def forme(t):
            points, angles, k = [(x, 0.0014 * x * x)], [], x / 90
            for i in range(n):
                s = (i + 0.5) / n
                c = cote(t - retard - 0.10 * s)
                a = c * (0.62 + 0.30 * k * c + (1.35 + 0.25 * k * c) * s) + (0.10 + 0.50 * s) * osc(t, 2, -0.8 * s + 2.2 * retard)
                angles.append(a)
                points.append((points[-1][0] + long * taille / n * math.sin(a), points[-1][1] - long * taille / n * math.cos(a)))
            gauche, droite = [], []
            for i in range(n):
                a, s = (angles[max(0, i - 1)] + angles[i]) / 2, i / n
                r = large * maigre / 2 * (0.75 + 0.8 * s) * (1 - s) ** 0.95
                gauche.append((points[i][0] - r * math.cos(a), points[i][1] - r * math.sin(a)))
                droite.append((points[i][0] + r * math.cos(a), points[i][1] + r * math.sin(a)))
            return smooth([*gauche, points[-1], *reversed(droite)], sharp=(n,))
        return forme

    meches = ((-84, 250, 104, 0.0), (-34, 330, 118, 0.03), (22, 300, 112, 0.06), (78, 230, 96, 0.09))
    crin = G(
        P(*(meche_longue(*m) for m in meches), fill=vertical(-190, 120, "#ff3d1f", "#ff6a1c", "#ff8a1f"), line=ENCRE, w=26, tol=2),
        P(*(meche_longue(*m, 0.74, 0.6) for m in meches), fill=vertical(-150, 80, "#ff8a1a", "#ffb52a", "#ffc83c"), tol=2),
        P(*(meche_longue(*m, 0.46, 0.3) for m in meches[1:3]), fill="#fff0a8", tol=2),
        p=lambda t: plie(0, -112, b(t)), r=lambda t: math.degrees(b(t)),
    )
    dedain = lambda t: min(0.46, cligne(t, 0.2, 0.7, d=0.06))
    cils = P(*(D(f"M{c * 100} {y0}L{c * 122} {y1}") for c in (-1, 1) for y0, y1 in ((-34, -46), (-22, -28), (-10, -8))), line=ENCRE, w=9)
    perso = pose(
        crin, corps(b=b),
        accroche(
            yeux(ouvert=dedain, bas=0.10, regard=lambda t: (-13 * tete(t), 12)), cils,
            sourcils(y=-78, r=-9, dy=lambda t: -7 + 5 * tete(t), dy2=lambda t: -7 - 5 * tete(t), s=0.92),
            bouche(x=4, y=56, w=46, sourire=13, ouvre=5, biais=lambda t: 9 * tete(t), dents=0, langue=0, croc=0, ligne=13),
            P(ell(-104, 44, 24, 14), ell(108, 44, 24, 14), fill="#ff9c8c", o=0.55),
            y=0, b=b, dx=lambda t: 12 * tete(t),
        ),
        main("poing", -1, p=lambda t: (-172, 84 + 4 * osc(t, 2)), r=62, s=0.88),
        main("plate", 1, p=lambda t: (keys(t, (0, 184), (0.10, 176), (0.20, 118), (0.36, 190), (0.62, 184), (0.72, 150), (1, 184)), keys(t, (0, 40), (0.10, -40), (0.20, -122), (0.36, -30), (0.62, 40), (0.72, -20), (1, 40))),
             r=lambda t: keys(t, (0, 34), (0.10, -10), (0.20, -46), (0.36, 52), (0.62, 34), (1, 34)), s=0.9),
        ecrase=lambda t: 0.03 * osc(t, 2),
    )
    eclats = [scintille(x, y, t0, 0.22, r, c) for x, y, t0, r, c in ((66, 150, 0.36, 46, "#fff6b8"), (110, 60, 0.44, 30, "#ffffff"), (452, 150, 0.86, 46, "#fff6b8"), (404, 60, 0.94, 30, "#ffffff"), (256, 40, 0.24, 34, "#ffd23c"), (270, 36, 0.74, 34, "#ffd23c"))]
    return [[ombre_sol(), perso, *eclats]], sec, 0.93


def basket(couleur="#25c3b0"):
    return G(
        P(D("M-36 6L-36 -20C-36 -32 -14 -36 -4 -30L12 -16C30 -13 44 -6 46 8Z"), fill=couleur, line=ENCRE, w=20),
        P(capsule(-32, 12, 40, 12, 8), fill="#ffffff", line=ENCRE, w=14), P(D("M-10 -20L2 -8"), D("M-20 -18L-9 -5"), line="#ffffff", w=6),
    )


def danse():
    """Disco : afro en feu, lunettes étoiles, le doigt vers le ciel sur chaque temps, et la piste qui change de couleur."""
    sec = 2.0
    temps = lambda t: math.cos(TAU * 4 * t)  # 4 temps par boucle
    b = lambda t: 0.20 * osc(t, 1, 0.03)
    cote = lambda t: keys(t, (0, 1), (0.42, 1), (0.54, -1), (0.92, -1), (1.0, 1))
    houppe = follow(lambda t: 60 * b(t), sec, 2.6, 0.22)
    gonfle = follow(lambda t: 1 - 0.035 * temps(t), sec, 4, 0.3)
    boucles = [ell(104 * math.cos(a), -52 + 92 * math.sin(a), 46) for a in (math.radians(d) for d in range(150, 400, 27))]
    traits = [D(f"M{x - 12} {y + 4}C{x - 10} {y - 16} {x + 14} {y - 14} {x + 12} {y + 4}") for x, y in ((-72, -70), (-26, -108), (30, -102), (76, -62), (-34, -52), (30, -46), (0, -76))]
    afro = G(G(
        P(*boucles, ell(0, -50, 106, 92), fill=Grad(0, -40, 150, -40, (0, "#ffc83c"), (0.55, "#ff8a1c"), (1, "#ff4a1c"), round_=True), line=ENCRE, w=26),
        P(*traits, line="#fff0a8", w=8, o=0.85),
        G(peigne(), p=(76, -112), r=-122, s=0.5),
        s=lambda t: (2 - gonfle(t), gonfle(t)), a=(0, 0)), p=lambda t: plie(0, -96, b(t)), r=houppe)
    lunettes = G(
        P(D("M-20 -14L20 -14"), line=ENCRE, w=14),
        G(etoile(66, 0.56, 5, Grad(-50, -60, 50, 60, (0, "#ff7ad9"), (0.5, "#c14bff"), (1, "#5b3cff")), ENCRE, 13), p=(-58, -14), r=-8),
        G(etoile(66, 0.56, 5, Grad(-50, -60, 50, 60, (0, "#ff7ad9"), (0.5, "#c14bff"), (1, "#5b3cff")), ENCRE, 13), p=(58, -14), r=8),
        P(D("M-74 4L-46 -32"), D("M42 4L70 -32"), line="#ffffff", w=9, o=lambda t: 0.45 + 0.45 * osc(t, 2)),
    )
    leve = lambda t, s: max(0.0, s * cote(t))
    bras = lambda s: lambda t: (s * (178 + 30 * leve(t, s)), 74 - 196 * leve(t, s) + 16 * temps(t))
    perso = pose(
        afro, corps(b=b),
        accroche(lunettes, sourcils(y=-92, r=-6, dy=lambda t: -8 + 6 * temps(t), s=0.86), bouche(w=62, sourire=10, ouvre=lambda t: 46 + 10 * temps(t), biais=lambda t: 6 * cote(t)), y=0, b=b, dx=lambda t: 8 * osc(t)),
        main("index", 1, p=bras(1), r=lambda t: 24 + 10 * temps(t) * leve(t, 1) - 24 * (1 - leve(t, 1)), s=0.92),
        main("index", -1, p=bras(-1), r=lambda t: -24 - 10 * temps(t) * leve(t, -1) + 24 * (1 - leve(t, -1)), s=0.92),
        y=SOL - 34, dx=lambda t: 24 * osc(t), ecrase=lambda t: 0.055 * temps(t), dy=lambda t: 6 * temps(t),
    )
    pied = lambda s: G(basket(), p=lambda t: (256 + s * 64 + 14 * osc(t) + s * 10 * leve(t, s), 450 - 30 * leve(t, -s) * max(0.0, osc(t, 2, 0.12 if s < 0 else 0.62)) ** 0.8), s=(s, 1), r=lambda t: -s * 16 * leve(t, -s) * max(0.0, osc(t, 2, 0.12 if s < 0 else 0.62)))
    neons = ("#35d6ff", "#ff4fd8", "#ffd23c", "#7dff8a")
    piste = [P(D(f"M{256 + (i - 2.5) * 74:.0f} 452L{256 + (i - 1.5) * 74:.0f} 452L{256 + (i - 1.5) * 92:.0f} 496L{256 + (i - 2.5) * 92:.0f} 496Z"), fill=(lambda t, i=i: neons[(i + int(t * 4 + 1e-6)) % 4]), line=ENCRE, w=10) for i in range(5)]
    notes = [vole(G(P(D("M8 -30L8 8"), D("M8 -30L28 -22"), line=c, w=9), P(ell(-2, 10, 12, 9), fill=c)), 256 + s * 196, 220, s * 24, -130, n, 0.42, r=(-14 * s, 18 * s), s=(1.1, 1.3)) for s, n, c in ((1, 0.05, "#35d6ff"), (-1, 0.30, "#ff4fd8"), (1, 0.55, "#ffd23c"), (-1, 0.80, "#7dff8a"))]
    return [[*piste, pied(-1), pied(1), perso, *notes]], sec, 0.13


def feu():
    """En feu, au sens propre : l'incendie complet, et il adore ça."""
    sec = 2.0
    pompe = lambda t: osc(t, 4)
    ardent = {**ROUGE, "peau": Grad(-120, -120, 120, 130, (0, "#ffb04a"), (0.45, "#ff5a2a"), (1, "#c81e3a")), "ombre": "#a01232"}
    fond = [vertical(-400, 20, "#ff2a1a", "#ff4a1c", "#ff7a1c"), vertical(-320, 20, "#ff7a1a", "#ffa52a", "#ffc83c"), vertical(-220, 20, "#ffd23c", "#ffe88a", "#fffbe0")]
    brasier = ((-176, 30, 120, 236, -16, 44, 0.1), (-112, 24, 150, 356, -22, 26, 0.45), (116, 24, 150, 372, 26, -30, 0.7), (180, 30, 116, 250, 14, -40, 0.25), (0, 20, 210, 430, -10, 26, 0.0))
    avant = ((-166, 22, 84, 128, -8, 22, 0.3), (-96, 24, 80, 74, 10, -6, 0.62), (100, 24, 82, 82, -8, 8, 0.4), (168, 22, 84, 138, 8, -22, 0.8))
    b = lambda t: 0.09 * osc(t, 2)
    perso = pose(
        corps(ardent, b=b),
        accroche(
            yeux(ardent, ouvert=0.92, pente=0.26, pupille=lambda t: 1.0 + 0.05 * osc(t, 8)), sourcils(r=18, y=-84, dy=lambda t: 4 * pompe(t), s=1.05),
            bouche(x=0, y=50, w=76, sourire=8, ouvre=lambda t: 66 + 10 * pompe(t), langue=0.5, dents=0.28), y=0, b=b, dy=-4,
        ),
        main("poing", -1, p=lambda t: (-192, -20 - 46 * osc(t, 2)), r=lambda t: -12 - 8 * osc(t, 2)),
        main("poing", 1, p=lambda t: (192, -20 + 46 * osc(t, 2)), r=lambda t: 12 - 8 * osc(t, 2)),
        ecrase=lambda t: 0.06 * pompe(t), dy=lambda t: 5 * pompe(t), s=0.84, y=SOL + 4,
    )
    lueur = G(P(ell(0, 0, 240), fill=Grad(0, 0, 240, 0, (0, "#ffb02e", 0.85), (0.6, "#ff4a1c", 0.4), (1, "#ff2a1a", 0), round_=True)), p=(256, 280), s=lambda t: 0.98 + 0.05 * osc(t, 4))
    braises = [vole(P(ell(0, 0, 6 + 2 * (i % 3)), fill=c), 70 + (i * 97) % 380, 380 - 30 * (i % 4), 30 * (-1) ** i, -290 - 16 * (i % 3), i / 12, 0.5, fondu=0.5) for i, c in enumerate(("#ffd23c", "#ff8a1a", "#fff0a8") * 4)]
    return [[lueur, cheveux(brasier, fond, tours=4, p=(256, SOL)), perso, cheveux(avant, fond, tours=4, p=(256, SOL + 14), etages=((1, 1), (0.66, 0.62))), *braises]], sec, 0.06


def cheh():
    """« Cheh ! » : il te montre du doigt, plié de rire, lettre par lettre."""
    from effets import mot

    sec = 1.6
    pique = lambda t: max(0.0, osc(t, 2)) ** 0.7
    rit = lambda t: osc(t, 8)
    b = lambda t: -0.16 - 0.07 * pique(t)
    perso = pose(
        cheveux(p=lambda t: plie(0, -118, b(t)), r=follow(lambda t: 58 * b(t), sec, 2.6, 0.22), tours=2),
        corps(b=b),
        accroche(
            G(yeux(ouvert=0.62, bas=0.40, regard=(-13, 4)), p=(0, 0)), sourcils(r=14, r2=-6, dy=2, dy2=-10),
            bouche(x=-8, y=46, w=lambda t: 72 + 3 * rit(t), sourire=6, ouvre=lambda t: 56 + 14 * rit(t), langue=0.6, dents=0.28), y=0, b=b, dx=-14,
        ),
        main("plate", 1, p=lambda t: (120, 92 + 5 * rit(t)), r=-62, s=0.86),
        main("index", 1, p=lambda t: (-196 - 34 * pique(t), 26 + 4 * rit(t)), r=-84, s=1.02),
        ecrase=lambda t: 0.05 * rit(t), x=292, y=SOL - 74, s=0.94,
    )
    texte = G(mot("CHEH", 168, fill=vertical(-120, 0, "#fff3a8", "#ffd23c", "#ff9a24"), w=26, bouge=lambda i, x: {
        "a": (x, 0), "p": lambda t: (x, -30 * max(0.0, math.sin(TAU * (2 * t - 0.09 * i))) ** 1.2), "r": lambda t: (-1) ** i * 5 * math.cos(TAU * (2 * t - 0.09 * i))}), p=(256, 500))
    larmes = [vole(goutte(0.62), 292 + c * 104, 226, c * 74, -70, n, 0.4, g=150, r=(c * 40, c * 130)) for c, n in ((1, 0.0), (-1, 0.25), (1, 0.5), (-1, 0.75))]
    return [[perso, *larmes, texte]], sec, 0.12


def bravo():
    """L'applaudissement lent, celui qui veut dire l'inverse."""
    sec = 2.4
    frappe = lambda t: keys(t, (0, 1), (0.05, 0.94), (0.30, 0), (0.42, 0), (0.50, 1, "in"), (0.55, 0.94), (0.80, 0), (0.92, 0), (1, 1, "in"))
    choc_ = follow(lambda t: 1 if min(t % 0.5, 0.5 - t % 0.5) < 0.012 else 0, sec, 5, 0.3)
    b = lambda t: 0.05 * osc(t, 1, 0.1)
    perso = pose(
        cheveux(p=lambda t: plie(0, -118, b(t)), r=lambda t: 40 * b(t), tours=3),
        corps(b=b),
        accroche(
            yeux(ouvert=lambda t: min(0.42, cligne(t, 0.36, 0.86, d=0.05)), bas=0.14, regard=(12, 6)), sourcils(y=-74, r=2, r2=-16, dy2=-14),
            bouche(x=6, y=62, w=40, sourire=6, ouvre=4, biais=9, dents=0, langue=0, croc=0, ligne=13), y=0, b=b, dy=-20,
        ),
        main("plate", 1, p=lambda t: (-22 - 104 * (1 - frappe(t)), 152 - 26 * (1 - frappe(t))), r=lambda t: 16 + 10 * (1 - frappe(t)), s=1.0),
        main("plate", -1, p=lambda t: (32 + 104 * (1 - frappe(t)), 148 - 26 * (1 - frappe(t))), r=lambda t: -16 - 10 * (1 - frappe(t)), s=1.0),
        ecrase=lambda t: 0.16 * choc_(t),
    )
    vif = lambda t: (t % 0.5) / 0.09
    traits = [P(D(f"M{262 + 82 * math.cos(a):.0f} {430 + 82 * math.sin(a):.0f}L{262 + 110 * math.cos(a):.0f} {430 + 110 * math.sin(a):.0f}"), line="#ffd23c", w=12, o=lambda t: 1 if vif(t) < 1 else 0) for a in (math.radians(d) for d in (-164, -196, -16, 16, -128, -52))]
    return [[ombre_sol(), perso, *traits]], sec, 0


SCENES = {f.__name__: f for f in (feur, rire, rage, star, danse, choc, pleure, feu, cheh, bravo)}
