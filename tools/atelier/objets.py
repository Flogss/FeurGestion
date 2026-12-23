"""Les objets de l'univers FEUR : ils servent d'icônes au bot, et ils sont tous un peu vivants.

Même format que feur.py. Le nom de chaque objet est relié à son emoji ordinaire dans EMOJI.
"""

import math

from effets import EAU, OR, boum, cligne, etoile, goutte, lettre, mot, scintille, vole
from lottie import TAU, D, G, Grad, P, capsule, ell, follow, keys, move, osc, smooth
from mega import humeur
from rig import BLANC, BLEU, ENCRE, ROUGE, bouche, cheveux, corps, main, sourcils, yeux

E, SEC = ENCRE, 3.0
METAL = Grad(-90, -110, 90, 120, (0, "#ffffff"), (0.5, "#c9d3e2"), (1, "#8391a8"))
FER = Grad(-120, -120, 120, 130, (0, "#6b7690"), (1, "#2c3348"))
BOIS = Grad(-80, -60, 80, 60, (0, "#f0b878"), (0.5, "#c9854a"), (1, "#86502a"))
DORE = Grad(-130, -140, 130, 150, (0, "#fff6b8"), (0.45, "#ffc93c"), (1, "#d07a10"))
ROUGE_ = Grad(-140, -140, 140, 150, (0, "#ff8a7a"), (0.45, "#ef4444"), (1, "#a3123a"))
VERT = Grad(-140, -140, 140, 150, (0, "#b6f78a"), (0.45, "#4cc95a"), (1, "#16794a"))
CIEL = Grad(-140, -140, 140, 150, (0, "#c4f0ff"), (0.45, "#4fb8f5"), (1, "#1f5fc4"))
VIOLET = Grad(-140, -140, 140, 150, (0, "#d9b8ff"), (0.45, "#9a6bff"), (1, "#5426b8"))


def pal(paupiere):
    return {**ROUGE, "paupiere": paupiere}


def tete(nom, x=0, y=0, k=0.6, d=0.0, paupiere=None):
    return G(humeur(nom, d, pal(paupiere) if paupiere else ROUGE), p=(x, y), s=k)


def o(*kids, fixe=0.0, sec=SEC, **mouvement):
    """Un objet centré dans l'image."""
    p = mouvement.pop("p", (0, 0))
    place = (lambda t: (256 + p(t)[0], 256 + p(t)[1])) if callable(p) else (256 + p[0], 256 + p[1])
    return [[G(*kids, p=place, **mouvement)]], sec, fixe


def reflet(d, w=14, op=0.8):
    return P(D(d), line="#ffffff", w=w, o=op)


def saute(t, t0=0.1, h=1.0):
    """Un petit bond avec écrasement : (hauteur, taille)."""
    x = keys(t, (0, 0), (t0, 0), (t0 + 0.05, -0.25), (t0 + 0.13, 1, "out"), (t0 + 0.21, 0, "in"), (t0 + 0.25, -0.2), (t0 + 0.31, 0), (1, 0))
    return -34 * h * max(0, x), (1 - 0.10 * x, 1 + 0.12 * x)


# ---------------------------------------------------------------- Réponses et sanctions


def check():
    f = D("M-168 14C-182 -8 -138 -58 -112 -40L-46 26L104 -140C126 -164 178 -118 158 -90L-14 118C-32 138 -58 138 -76 118Z")
    return o(P(move(f, 8, 14), fill="#0b4a30", line=E, w=26), P(f, fill=VERT, line=E, w=26), reflet("M-140 -8C-134 -20 -126 -26 -118 -26"), reflet("M20 -26L104 -122"), tete("rire", -44, 66, 0.36, 0.1),
             s=lambda t: saute(t)[1], p=lambda t: (0, saute(t)[0]), r=lambda t: 4 * osc(t, 1))


def croix():
    f = D("M-150 -92C-168 -114 -114 -168 -92 -150L0 -62L92 -150C114 -168 168 -114 150 -92L62 0L150 92C168 114 114 168 92 150L0 62L-92 150C-114 168 -168 114 -150 92L-62 0Z")
    secoue = lambda t: 9 * osc(t, 12) * keys(t, (0, 0), (0.1, 0), (0.14, 1), (0.36, 1), (0.42, 0), (1, 0))
    return o(P(move(f, 8, 14), fill="#5a0a26", line=E, w=26), P(f, fill=ROUGE_, line=E, w=26), reflet("M-128 -100C-124 -118 -112 -126 -102 -128"), reflet("M74 -110L98 -132"), tete("rage", 0, -2, 0.62), p=lambda t: (secoue(t), 0))


def interdit():
    barre = D("M-118 6C-130 6 -132 18 -132 32C-132 48 -130 60 -118 60L118 60C130 60 132 48 132 32C132 18 130 6 118 6Z")
    return o(P(ell(7, 12, 186), fill="#5a0a26", line=E, w=26), P(ell(0, 0, 186), fill=ROUGE_, line=E, w=26), P(ell(0, 0, 164), line="#ffffff", w=9, o=0.55), reflet("M-140 -62C-122 -104 -92 -128 -60 -140"),
             yeux(ouvert=lambda t: 0.62 * cligne(t, 0.3, 0.8), pente=0.4, y=-62, ecart=56, regard=lambda t: (14 * osc(t, 1), 4)), sourcils(r=20, y=-126, s=1.1), P(barre, fill="#ffffff", line=E, w=22),
             P(*[D(f"M{x} 12L{x} 54") for x in (-80, -40, 0, 40, 80)], line=E, w=8), r=lambda t: 3 * osc(t, 2))


def muet():
    """QUOI, réduit au silence par deux bouts de scotch."""
    parle = lambda t: abs(osc(t, 9)) * keys(t, (0, 0), (0.12, 1), (0.46, 1), (0.54, 0), (1, 0))
    bande = lambda r: G(P(D("M-92 -21L84 -21L94 -12L86 -2L94 8L84 21L-92 21L-84 11L-94 2L-84 -9Z"), fill=Grad(0, -20, 0, 20, (0, "#ff8a7a"), (1, "#dc2626")), line=BLEU["encre"], w=17), P(D("M-70 -9L60 -9"), line="#ffffff", w=6, o=0.6), r=r)
    return o(
        corps(BLEU, miroir=True), yeux(BLEU, ecart=62, y=-34, rx=45, ry=50, pupille=lambda t: 0.8 - 0.2 * parle(t), regard=lambda t: (12 * osc(t, 2), -4)), sourcils(BLEU, ecart=66, y=-104, r=lambda t: -14 - 12 * parle(t), s=0.85),
        G(P(lambda t: ell(0, 0, 40 + 16 * parle(t), 18 + 16 * parle(t)), fill="#c4dcfa", o=0.6), bande(22), bande(-22), p=(0, 58), s=lambda t: 1 + 0.10 * parle(t)), p=lambda t: (4 * osc(t, 14) * parle(t), -6), s=1.14,
    )


def son():
    onde = lambda i: G(P(D(f"M0 {-52 - 34 * i}C{34 + 16 * i} {-20 - 14 * i} {34 + 16 * i} {20 + 14 * i} 0 {52 + 34 * i}"), line=E, w=38), P(D(f"M0 {-52 - 34 * i}C{34 + 16 * i} {-20 - 14 * i} {34 + 16 * i} {20 + 14 * i} 0 {52 + 34 * i}"), line=("#ffd23c", "#ff8a1a")[i], w=17),
                       p=(96 + 44 * i, 0), s=lambda t, i=i: 0.94 + 0.12 * max(0, osc(t, 5, -0.12 * i)))
    return o(onde(1), onde(0), P(D("M-176 -56C-188 -56 -194 -48 -194 -38L-194 38C-194 48 -188 56 -176 56L-120 56L-120 -56Z"), fill=FER, line=E, w=26),
             P(D("M-124 -56L2 -150C16 -160 34 -152 34 -132L34 132C34 152 16 160 2 150L-124 56Z"), fill=ROUGE_, line=E, w=26), reflet("M-84 -74L-10 -130"), tete("crie", -38, 4, 0.50), p=(14, 0), s=lambda t: 1 + 0.03 * osc(t, 5))


def botte():
    """Le coup de pied, avec élan."""
    tape = lambda t: keys(t, (0, 0), (0.12, 0), (0.28, 1, "io"), (0.36, -1, "in"), (0.50, -0.7), (0.66, 0, "io"), (1, 0))
    b = G(
        P(D("M-74 -166C-74 -182 60 -182 60 -166L54 20C70 44 140 44 164 74C178 92 178 118 172 134L-84 134C-92 60 -66 0 -74 -166Z"), fill=Grad(-80, -160, 120, 140, (0, "#e39a5a"), (0.5, "#a85a2a"), (1, "#5f2c16")), line=E, w=26),
        P(D("M-86 128L176 128C178 146 174 160 164 164L42 164L34 150L4 150L-2 168L-80 168C-90 160 -90 140 -86 128Z"), fill=FER, line=E, w=22), P(D("M-74 -166C-74 -182 60 -182 60 -166L58 -124C20 -110 -40 -110 -76 -124Z"), fill="#ffe0b0", line=E, w=20),
        reflet("M-44 -84C-42 -30 -46 20 -52 70", 13, 0.45), *[P(D(f"M20 {y}L62 {y - 8}"), line="#ffe0b0", w=11) for y in (-60, -26, 8)], a=(0, -160), p=(0, -160), r=lambda t: 34 * tape(t))
    choc = G(boum(66, 9), p=(168, 60), s=lambda t: 1.1 if 0.35 < t < 0.47 else 0.001, r=12)
    return o(b, choc, p=(-26, 0), fixe=0.40)


def alerte():
    f = smooth([(0, -172), (34, -146), (176, 108), (166, 150), (128, 164), (-128, 164), (-166, 150), (-176, 108), (-34, -146)], tension=0.30)
    secoue = lambda t: keys(t, (0, 0), (0.08, 0), (0.12, 1), (0.34, 1), (0.42, 0), (1, 0))
    return o(P(move(f, 7, 13), fill="#7a3a05", line=E, w=26), P(f, fill=Grad(-100, -160, 100, 170, (0, "#fff27a"), (0.5, "#ffc21f"), (1, "#f08a10")), line=E, w=26), reflet("M-128 92L-46 -62"),
             P(D("M-20 -74C-24 -96 24 -96 20 -74L13 44C11 58 -11 58 -13 44Z"), fill=E), P(ell(0, 98, 20), fill=E), P(ell(-6, -72, 5, 9), fill="#ffffff", o=0.7),
             r=lambda t: 7 * osc(t, 12) * secoue(t), s=lambda t: 1 + 0.06 * secoue(t))


def bouclier():
    f = D("M0 -186C40 -160 100 -146 158 -146C168 -146 174 -140 174 -130C174 20 130 128 0 188C-130 128 -174 20 -174 -130C-174 -140 -168 -146 -158 -146C-100 -146 -40 -160 0 -186Z")
    return [[G(P(move(f, 7, 12), fill="#5a0a26", line=E, w=26), P(f, fill=DORE, line=E, w=26), P(move(f, 0, -2, 0.80), fill=ROUGE_, line=E, w=16), P(D("M0 -146C30 -128 80 -118 130 -117C130 10 96 96 0 148Z"), fill="#5a0a26", o=0.28),
               reflet("M-142 -112C-140 -60 -132 -14 -118 26"), tete("dedain", 0, -14, 0.72), p=lambda t: (256, 256 + saute(t, 0.3, 0.5)[0]), s=lambda t: saute(t, 0.3)[1]), scintille(392, 110, 0.10, 0.22, 60), scintille(126, 372, 0.62, 0.2, 40)]], SEC, 0.02


# ---------------------------------------------------------------- Le quotidien du bot


def couronne():
    f = D("M-150 96L-182 -72C-184 -90 -164 -98 -152 -86L-86 -24L-16 -138C-8 -150 8 -150 16 -138L86 -24L152 -86C164 -98 184 -90 182 -72L150 96C100 124 -100 124 -150 96Z")
    joyau = lambda x, y, c, r=17: G(P(ell(x, y, r), fill=c, line=E, w=16), P(ell(x - r * 0.3, y - r * 0.35, r * 0.3), fill="#ffffff"))
    return [[G(P(move(f, 6, 13), fill="#7a3a05", line=E, w=26), P(f, fill=DORE, line=E, w=26), P(D("M-152 88C-100 116 100 116 152 88L146 122C96 150 -96 150 -146 122Z"), fill=ROUGE_, line=E, w=20), joyau(-168, -86, "#4fd6ff"), joyau(0, -154, "#ff5ab8", 20), joyau(168, -86, "#4fd6ff"),
               reflet("M-134 -34L-118 52"), tete("dedain", 0, 38, 0.56, 0.2, "#efa524"), p=lambda t: (256, 262 + saute(t, 0.45, 0.7)[0]), s=lambda t: saute(t, 0.45)[1], r=lambda t: 4 * osc(t, 1)), scintille(110, 96, 0.08, 0.2, 46), scintille(410, 300, 0.75, 0.2, 52)]], SEC, 0.12


def chrono():
    tic = lambda t: 360 * t
    return o(P(capsule(0, -196, 0, -150, 20), fill=METAL, line=E, w=24), P(capsule(-30, -196, 30, -196, 17), fill=ROUGE_, line=E, w=22), G(P(capsule(0, -176, 0, -150, 15), fill=METAL, line=E, w=22), r=42),
             P(ell(6, 24, 166), fill="#5a0a26", line=E, w=26), P(ell(0, 14, 166), fill=ROUGE_, line=E, w=26), P(ell(0, 14, 128), fill=BLANC, line=E, w=16), *[P(capsule(112 * math.cos(a), 14 + 112 * math.sin(a), 98 * math.cos(a), 14 + 98 * math.sin(a), 5), fill="#b9a9b0") for a in [TAU * i / 12 for i in range(12)]],
             P(lambda t: (True, [[0, 14] * 3] + [[116 * math.sin(math.radians(x)), 14 - 116 * math.cos(math.radians(x))] * 3 for x in [tic(t) * i / 12 for i in range(13)]]), fill="#ffb0a8", o=0.55), tete("feur", 0, 24, 0.50, 0.0, "#e9d5d8"),
             G(P(capsule(0, 0, 0, -92, 9), fill="#dc2626", line=E, w=13), p=(0, 14), r=tic), P(ell(0, 14, 13), fill=E), p=(0, 6), r=lambda t: 3 * osc(t, 6), fixe=0.12)


def crayon():
    trait = lambda t: keys(t, (0, 0), (0.08, 0), (0.62, 1, "io"), (0.86, 1), (0.94, 0), (1, 0))
    c = G(P(D("M-34 -190L34 -190L34 86L0 164L-34 86Z"), fill=Grad(-34, 0, 34, 0, (0, "#ffe25a"), (0.5, "#ffb81f"), (1, "#e08a10")), line=E, w=26), P(D("M-34 86L34 86L0 164Z"), fill="#ffe3c2", line=E, w=16), P(D("M-13 134L13 134L0 164Z"), fill=E),
          P(D("M-34 -190C-34 -214 34 -214 34 -190L34 -160L-34 -160Z"), fill="#ff8ab0", line=E, w=22), P(D("M-34 -164L34 -164L34 -138L-34 -138Z"), fill=METAL, line=E, w=16), P(D("M-10 -130L-10 78"), line="#ffffff", w=10, o=0.6), tete("feur", 0, -34, 0.29, 0.2, "#efa524"))
    ecrit = lambda t: (-120 + 230 * trait(t), 150 + 26 * math.sin(TAU * 3 * trait(t)))
    ligne = lambda t: smooth([(-120 + 230 * max(0.01, trait(t)) * i / 18, 150 + 26 * math.sin(TAU * 3 * trait(t) * i / 18)) for i in range(19)], closed=False)
    return o(P(ligne, line=E, w=36), P(ligne, line="#ff5a5a", w=17), G(c, a=(0, 164), p=ecrit, r=lambda t: 26 + 6 * osc(t, 6) * (1 if 0.08 < t < 0.62 else 0), s=0.94), p=(0, 14), fixe=0.60)


def poubelle():
    """Elle mange."""
    ouvre = lambda t: keys(t, (0, 0), (0.10, 0), (0.18, 1, "back"), (0.42, 1), (0.47, 0, "in"), (0.53, 0.25), (0.58, 0), (0.64, 0.2), (0.70, 0), (1, 0))
    tombe = lambda t: min(max((t - 0.16) / 0.28, 0), 1)
    cuve = D("M-122 -70L122 -70L100 164C98 180 88 188 72 188L-72 188C-88 188 -98 180 -100 164Z")
    boulette = G(P(smooth([(0, -34), (30, -22), (36, 8), (14, 34), (-20, 32), (-36, 4), (-26, -24)]), fill="#ffffff", line=E, w=20), P(D("M-14 -14L6 -4L-8 12"), D("M12 8L22 -6"), line="#b9a9b0", w=7), p=lambda t: (-120 + 120 * tombe(t), -196 + 140 * tombe(t) ** 2), r=lambda t: 260 * tombe(t), o=lambda t: 1 if 0.12 < t < 0.44 else 0)
    couvercle = G(P(D("M-140 0C-140 -30 -60 -50 0 -50C60 -50 140 -30 140 0Z"), D("M-150 -4L150 -4C158 -4 158 20 150 20L-150 20C-158 20 -158 -4 -150 -4Z"), fill=METAL, line=E, w=26), P(D("M-30 -50C-30 -76 30 -76 30 -50"), line=E, w=20), a=(140, 10), p=lambda t: (140, -76), r=lambda t: 44 * ouvre(t))
    return o(P(D("M-116 -66L116 -66L110 -30L-110 -30Z"), fill="#1c2233", line=E, w=22), boulette, P(cuve, fill=METAL, line=E, w=26), P(*[D(f"M{x} -40L{x * 0.86} 160") for x in (-78, 78)], line="#8391a8", w=14), tete("rire", 0, 60, 0.62, 0.0, "#aeb9cc"), couvercle,
             s=lambda t: (1 + 0.05 * (0.25 - ouvre(t)) * (1 if 0.46 < t < 0.72 else 0) * 2, 1), p=(0, 14), fixe=0.30)


def vague():
    b = lambda t: 10 * osc(t, 1)
    corps_ = lambda t: smooth([(-210, 150), (-190, 40), (-130, -60), (-30, -130 + 0.6 * b(t)), (70, -140 + b(t)), (134, -96 + b(t)), (150, -30 + b(t)), (112, 6 + b(t)), (72, -16 + b(t)), (84, -52 + b(t)), (40, -40), (14, 20), (60, 90), (150, 110), (210, 150)], sharp=(0, 14), tension=0.34)
    ecume = [G(P(ell(0, 0, r), fill="#ffffff", line=E, w=18), p=lambda t, x=x, y=y, i=i: (x, y + b(t) + 4 * osc(t, 3, 0.2 * i))) for i, (x, y, r) in enumerate(((-34, -132, 26), (12, -152, 32), (66, -150, 34), (118, -122, 32), (152, -78, 28), (160, -34, 22)))]
    return o(*ecume, P(corps_, fill=CIEL, line=E, w=26), P(lambda t: smooth([(-160, 120), (-130, 20), (-60, -60), (20, -84 + 0.6 * b(t))], closed=False), line="#eafaff", w=17, o=0.8), P(D("M-200 150C-120 118 40 126 210 150Z"), fill="#1f5fc4", o=0.5), tete("feur", -56, 58, 0.52, 0.1, "#3f9ee0"),
             *[vole(goutte(0.9, line=E, w=12), 150, -60, 40 + 20 * i, -60, 0.2 + 0.3 * i, 0.3, g=160, fondu=0.3) for i in range(3)], p=lambda t: (8 * osc(t, 1, 0.25), 6), fixe=0.2)


def sirene():
    tour = lambda t: (t * 3) % 1
    faisceau = lambda s: P(D(f"M0 0L{s * 250} -96L{s * 250} 60Z"), fill=Grad(0, 0, s * 250, 0, (0, "#ff5a3a", 0.75), (1, "#ff5a3a", 0)), o=lambda t: 0.5 + 0.5 * math.cos(TAU * tour(t) + (0 if s > 0 else math.pi)))
    dome = D("M-116 76L-116 -16C-116 -170 116 -170 116 -16L116 76Z")
    return o(faisceau(-1), faisceau(1), P(dome, fill=ROUGE_, line=E, w=26), P(dome, fill="#ffd9a0", o=lambda t: 0.45 * max(0, math.cos(2 * TAU * tour(t)))), reflet("M-80 20L-80 -16C-80 -66 -56 -96 -26 -106"), tete("choc", 0, 2, 0.58),
             P(D("M-146 70L146 70C158 70 160 80 160 92L168 142C168 156 160 162 148 162L-148 162C-160 162 -168 156 -168 142L-160 92C-160 80 -158 70 -146 70Z"), fill=FER, line=E, w=26), P(capsule(-116, 116, 116, 116, 7), fill="#ffd23c"), s=lambda t: 1 + 0.025 * osc(t, 6), fixe=0.02)


def profil():
    """La carte de membre, avec la photo ratée."""
    return o(P(D("M-196 -122L196 -122C210 -122 216 -114 216 -102L216 116C216 130 208 136 196 136L-196 136C-210 136 -216 130 -216 116L-216 -102C-216 -114 -210 -122 -196 -122Z"), fill=Grad(-200, -120, 200, 140, (0, "#ffffff"), (1, "#eadfe4")), line=E, w=26), P(D("M-196 -122L196 -122C210 -122 216 -114 216 -102L216 -74L-216 -74L-216 -102C-216 -114 -210 -122 -196 -122Z"), fill=ROUGE_), P(capsule(-40, -100, 40, -100, 8), fill="#ffffff"),
             P(D("M-190 -50L-24 -50L-24 112L-190 112Z"), fill="#ffd9a0", line=E, w=16), G(cheveux(tours=3), corps(), tete("clin", 0, 8, 1.0), p=(-106, 44), s=0.46), *[P(capsule(12, y, x, y, 9), fill=c) for y, x, c in ((-34, 180, "#2b0710"), (4, 150, "#b9a9b0"), (38, 172, "#b9a9b0"))],
             G(etoile(24, 0.45, 5, OR, E, 12), p=(40, 86), r=lambda t: 20 * osc(t, 1)), G(etoile(24, 0.45, 5, OR, E, 12), p=(100, 86), r=lambda t: 20 * osc(t, 1, 0.2)), G(etoile(24, 0.45, 5, "#d9cdd2", E, 12), p=(160, 86)), r=lambda t: 3.5 * osc(t, 1), fixe=0.1)


def barres():
    b = lambda x, h, c, nom, d: G(P(lambda t: D(f"M{x - 52} 168L{x - 52} {168 - h(t) + 18}C{x - 52} {168 - h(t)} {x - 44} {168 - h(t) - 8} {x - 34} {168 - h(t) - 8}L{x + 34} {168 - h(t) - 8}C{x + 44} {168 - h(t) - 8} {x + 52} {168 - h(t)} {x + 52} {168 - h(t) + 18}L{x + 52} 168Z"), fill=c, line=E, w=24), G(tete(nom, 0, 0, 0.44, d), p=lambda t: (x, 168 - h(t) + 50)))
    return o(b(-128, lambda t: 128 + 22 * osc(t, 2), CIEL, "choc", 0.1), b(0, lambda t: 214 + 26 * osc(t, 2, 0.3), Grad(-50, -60, 50, 170, (0, "#ffe98a"), (1, "#f08a10")), "feur", 0.3), b(128, lambda t: 312 + 24 * osc(t, 2, 0.6), ROUGE_, "rire", 0.5), P(capsule(-196, 172, 196, 172, 12), fill=E))


def trophee():
    anse = lambda s: (P(D(f"M{s * 104} -118C{s * 200} -128 {s * 196} 0 {s * 78} 26"), line=E, w=46), P(D(f"M{s * 104} -118C{s * 200} -128 {s * 196} 0 {s * 78} 26"), line="#ffc93c", w=20))
    coupe = D("M-122 -156L122 -156C122 -30 92 46 0 58C-92 46 -122 -30 -122 -156Z")
    return [[G(*[x for s in (-1, 1) for x in anse(s)], P(D("M-24 48L24 48L30 116L-30 116Z"), fill=DORE, line=E, w=24), P(D("M-84 112L84 112C94 112 98 120 98 130L98 172L-98 172L-98 130C-98 120 -94 112 -84 112Z"), fill=ROUGE_, line=E, w=26), P(capsule(-44, 144, 44, 144, 9), fill="#ffd23c"),
               P(coupe, fill=DORE, line=E, w=26), P(ell(0, -156, 122, 22), fill="#fff3b8", line=E, w=20), P(ell(0, -154, 96, 13), fill="#c4700c"), G(cheveux(tours=5, y=0), p=(0, -150), s=0.54), P(D("M-110 -146C-60 -128 60 -128 110 -146L112 -120C60 -106 -60 -106 -112 -120Z"), fill="#ffd96a"), reflet("M-92 -104C-90 -62 -78 -30 -58 -6"),
               tete("etoiles", 0, -48, 0.60, 0.0, "#efa524"), p=(256, 290), r=lambda t: 5 * osc(t, 2)), scintille(120, 150, 0.12, 0.2, 48), scintille(400, 210, 0.6, 0.2, 54)]], SEC, 0.0


def fiole():
    niveau = lambda t: 34 + 6 * osc(t, 2)
    verre = D("M-46 -176L46 -176L46 -60L134 118C148 150 130 178 98 178L-98 178C-130 178 -148 150 -134 118L-46 -60Z")
    liquide = lambda t: D(f"M{-86 + 0.2 * niveau(t)} {niveau(t)}C-40 {niveau(t) - 14 * osc(t, 2, 0.2)} 40 {niveau(t) + 14 * osc(t, 2, 0.2)} {86 - 0.2 * niveau(t)} {niveau(t)}L120 124C132 148 118 164 96 164L-96 164C-118 164 -132 148 -120 124Z")
    bulles = [vole(P(ell(0, 0, 13 - 3 * (i % 3)), fill="#e6ffd0", line="#2f9a4a", w=6), -50 + 36 * i, 120, 6 * (-1) ** i, -210 - 30 * (i % 2), i / 4, 0.5, fondu=0.3) for i in range(4)]
    return o(P(verre, fill="#eaf6ff", o=0.9, line=E, w=28), P(liquide, fill=Grad(0, 20, 0, 170, (0, "#a6f76a"), (1, "#27a95a"))), *bulles, tete("langue", 0, 104, 0.56, 0.2, "#4cc95a"), P(verre, line=E, w=14), reflet("M-92 112L-34 -10"), P(capsule(-58, -178, 58, -178, 15), fill=METAL, line=E, w=24), r=lambda t: 5 * osc(t, 2), p=(0, 2))


def pistolet():
    """Un pistolet à eau : les duels restent bon enfant."""
    tir = lambda t: 1 if 0.14 < (t * 2) % 1 < 0.40 else 0
    recul = follow(tir, SEC, 3.6, 0.3)
    corps_ = D("M-150 -74C-150 -92 -140 -100 -124 -100L98 -100C112 -100 118 -92 118 -80L118 -36C118 -22 112 -16 98 -16L18 -16C10 -16 6 -12 2 -2C-6 22 -18 34 -44 36L-58 118C-62 134 -70 140 -84 140L-128 140C-142 140 -148 130 -146 116Z")
    eau = [vole(goutte(1.1, line=E, w=13), 176, -58, 150 + 10 * (i % 3), -14 + 10 * (i % 3), (0.07 + 0.045 * (i % 4) + 0.5 * (i // 4)) % 1, 0.16, g=60, r=(90, 110), s=(0.8, 1.0), fondu=0.3) for i in range(8)]
    return o(*eau, G(P(D("M-60 -132C-60 -160 60 -160 60 -132L60 -98L-60 -98Z"), fill=EAU, line=E, w=24), P(D("M118 -80L152 -72L152 -44L118 -36Z"), fill="#ffd23c", line=E, w=22), P(D("M-28 30C-20 62 14 58 16 14"), line=E, w=20), P(corps_, fill=Grad(-140, -100, 100, 130, (0, "#7df0dc"), (0.5, "#25c3b0"), (1, "#0d7f86")), line=E, w=26),
             reflet("M-120 -76L70 -76"), tete("rage", -62, -44, 0.40, 0, "#1fa89a"), r=lambda t: -9 * recul(t), a=(-100, 60), p=lambda t: (-100 - 14 * recul(t), 60)), p=(-26, 0), fixe=0.11)


def epees():
    clac = lambda t: keys(t, (0, 0), (0.10, 0), (0.22, 1, "io"), (0.30, 0, "in"), (0.36, 0.2, "out"), (0.42, 0), (0.55, 0), (0.67, 1, "io"), (0.75, 0, "in"), (0.81, 0.2, "out"), (0.87, 0), (1, 0))
    lame = lambda s: G(P(D("M-19 96L-19 -150L0 -186L19 -150L19 96Z"), fill=Grad(-19, 0, 19, 0, (0, "#ffffff"), (0.5, "#dbe4f0"), (1, "#8f9db5")), line=E, w=24), P(D("M0 -150L0 88"), line="#a7b3c9", w=7), P(capsule(-54, 98, 54, 98, 13), fill=DORE, line=E, w=22), P(capsule(0, 118, 0, 160, 13), fill="#8a3a1e", line=E, w=20), P(ell(0, 178, 17), fill=("#ef4444", "#4fb8f5")[s > 0], line=E, w=18),
                       a=(0, 60), p=(s * 34, 44), r=lambda t: s * (43 - 30 * clac(t)))
    etincelle = [G(etoile(74, 0.24, 8, "#ffe25a", E, 12), p=(0, -28), s=lambda t, d=d: 1.0 - 5 * abs(t - d - 0.03) if d < t < d + 0.11 else 0.001, r=20) for d in (0.29, 0.74)]
    return o(lame(-1), lame(1), *etincelle, fixe=0.34)


def robot():
    """Le bot : un FEUR en tôle, antenne en flamme."""
    led = lambda c: G(P(ell(0, 0, 33, 37), fill="#10131f", line=E, w=16), P(ell(0, 0, 21, 25), fill=Grad(0, 0, 22, 0, (0, "#e8fbff"), (0.5, "#58e0ff"), (1, "#1f8cff"), round_=True), o=lambda t: 1 if cligne(t, 0.32, 0.40, 0.84) > 0.5 else 0.15), p=lambda t: (c * 58 + 4 * osc(t, 1), -18))
    dents = [D(f"M{x} 56L{x} 92") for x in (-36, -12, 12, 36)]
    return o(P(capsule(0, -150, 0, -112, 9), fill=METAL, line=E, w=20), G(cheveux(((0, 20, 60, 84, 0, 12, 0.0), (-16, 22, 34, 46, -10, 0, 0.5)), y=0, tours=5), p=(0, -148)), *[P(capsule(s * 176, -26, s * 176, 30, 20), fill=METAL, line=E, w=24) for s in (-1, 1)],
             P(D("M-124 -118L124 -118C152 -118 166 -104 166 -76L166 98C166 126 152 140 124 140L-124 140C-152 140 -166 126 -166 98L-166 -76C-166 -104 -152 -118 -124 -118Z"), fill=ROUGE_, line=E, w=28), P(D("M-104 -78L104 -78C122 -78 130 -70 130 -52L130 18C130 34 122 42 104 42L-104 42C-122 42 -130 34 -130 18L-130 -52C-130 -70 -122 -78 -104 -78Z"), fill="#3a0d22", line=E, w=14), led(-1), led(1),
             P(D("M-62 56L62 56C70 56 74 60 74 68L74 82C74 90 70 94 62 94L-62 94C-70 94 -74 90 -74 82L-74 68C-74 60 -70 56 -62 56Z"), fill=METAL, line=E, w=14), P(*dents, line=E, w=7), *[P(ell(s * 142, y, 7), fill="#ffd0c8") for s in (-1, 1) for y in (-94, 116)], reflet("M-146 40L-146 -60"), r=lambda t: 4 * osc(t, 1), p=lambda t: (0, 22 + 4 * osc(t, 2)))


def journal():
    lit = lambda t: 4 * osc(t, 1)
    lignes = [P(capsule(x0, y, x1, y, 7), fill="#b9a9b0") for x0, x1, y in ((22, 128, -40), (22, 112, -12), (22, 128, 16), (-128, 128, 100), (-128, 88, 130))]
    return o(P(D("M150 -120L186 -104C196 -100 200 -94 200 -84L200 128C200 156 184 172 158 172L120 172Z"), fill="#d9cdd4", line=E, w=24), P(D("M-172 -172L148 -172C158 -172 164 -166 164 -156L164 140C164 160 170 172 184 172L-140 172C-162 172 -176 160 -176 138L-176 -156C-176 -166 -182 -172 -172 -172Z"), fill=Grad(-170, -170, 170, 170, (0, "#ffffff"), (1, "#eee3e8")), line=E, w=26),
             P(D("M-146 -146L136 -146L136 -78L-146 -78Z"), fill=ROUGE_), G(mot("FEUR", 74, fill="#ffffff", line="#ffffff", w=2, serre=1.0), p=(-5, -86)), P(D("M-142 -56L-6 -56L-6 74L-142 74Z"), fill="#ffd9a0", line=E, w=15), G(cheveux(tours=3), corps(), humeur("choc", 0.2), p=(-72, 26), s=0.36), *lignes, r=lambda t: -5 + lit(t), s=lambda t: 1 + 0.02 * osc(t, 2))


def note():
    f = P(D("M-84 -128C-84 -140 -78 -146 -66 -150L128 -192C144 -196 154 -186 154 -172L154 94C154 128 126 150 92 150C60 150 40 130 40 106C40 80 64 60 96 60C102 60 106 60 110 62L110 -66L-40 -32L-40 138C-40 172 -68 194 -102 194C-134 194 -154 174 -154 150C-154 124 -130 104 -98 104C-92 104 -88 104 -84 106Z"), fill=VIOLET, line=E, w=28)
    return o(f, reflet("M-50 -122L120 -160", 13), tete("rire", -98, 148, 0.34, 0.0, "#9a6bff"), tete("feur", 96, 104, 0.34, 0.3, "#9a6bff"), r=lambda t: 9 * osc(t, 2), p=lambda t: (0, -16 * abs(osc(t, 2))), s=lambda t: (1 + 0.03 * osc(t, 4), 1 - 0.03 * osc(t, 4)))


def disquette():
    f = D("M-166 -176L118 -176C126 -176 132 -174 138 -168L170 -136C176 -130 178 -124 178 -116L178 160C178 172 172 178 160 178L-160 178C-172 178 -178 172 -178 160L-178 -164C-178 -172 -174 -176 -166 -176Z")
    glisse = lambda t: 26 * keys(t, (0, 0), (0.12, 0), (0.20, 1, "back"), (0.34, 1), (0.42, 0, "back"), (1, 0))
    return o(P(move(f, 6, 12), fill="#1b2a6b", line=E, w=26), P(f, fill=Grad(-170, -170, 170, 170, (0, "#8fb4ff"), (0.5, "#4a6bef"), (1, "#2436a8")), line=E, w=26), P(D("M-104 -172L92 -172L92 -78C92 -70 88 -66 80 -66L-92 -66C-100 -66 -104 -70 -104 -78Z"), fill="#1d2b75", line=E, w=16),
             G(P(D("M-72 -170L76 -170L76 -82L-72 -82Z"), fill=METAL, line=E, w=16), P(D("M32 -156L58 -156L58 -96L32 -96Z"), fill="#1d2b75"), p=lambda t: (glisse(t), 0)), P(D("M-134 -34L134 -34C142 -34 146 -30 146 -22L146 174L-146 174L-146 -22C-146 -30 -142 -34 -134 -34Z"), fill=BLANC, line=E, w=16), P(D("M-146 -22C-146 -30 -142 -34 -134 -34L134 -34C142 -34 146 -30 146 -22L146 -4L-146 -4Z"), fill="#ef4444"),
             tete("feur", 0, 84, 0.62, 0.1, "#e9d5d8"), s=lambda t: saute(t, 0.5, 0.5)[1], p=lambda t: (0, saute(t, 0.5, 0.5)[0]))


def engrenage():
    dents = []
    for i in range(8):
        for r, d in ((150, -0.27), (190, -0.17), (190, 0.17), (150, 0.27)):
            dents.append((r * math.cos(TAU * i / 8 + d), r * math.sin(TAU * i / 8 + d)))
    roue = smooth(dents, tension=0.12)
    return o(G(P(roue, fill="#1c2233", line=E, w=26), p=(6, 12), r=lambda t: 90 * t), G(P(roue, fill=Grad(0, 0, 192, 0, (0, "#ffffff"), (0.62, "#e2e9f2"), (1, "#8391a8"), round_=True), line=E, w=26), r=lambda t: 90 * t), P(ell(0, 0, 118), fill=ROUGE_, line=E, w=20), reflet("M-86 -34C-76 -64 -54 -82 -28 -90"), tete("louche", 0, 4, 0.72))


def salut():
    agite = lambda t: 20 * osc(t, 5) * keys(t, (0, 1), (0.5, 1), (0.62, 0), (0.9, 0), (1, 1))
    traits = [P(D(f"M{s * 128} {y}C{s * 150} {y - 16} {s * 152} {y - 40} {s * 142} {y - 60}"), line="#ffd23c", w=13, o=lambda t: 1 if t < 0.56 or t > 0.94 else 0) for s, y in ((-1, 10), (1, -30))]
    return o(*traits, G(main("ouverte", 1, s=2.0), a=(0, 90), p=(0, 90), r=lambda t: 8 + agite(t)), p=(0, 6), fixe=0.05)


def detective():
    cherche = lambda t: 60 * osc(t, 1)
    grosoeil = lambda t: (6 * osc(t, 1), 0)
    chapeau = G(P(D("M-96 -8C-92 -92 -70 -104 -40 -96C-14 -88 14 -88 40 -96C70 -104 92 -92 96 -8Z"), fill=Grad(-90, -90, 90, 0, (0, "#c98d55"), (1, "#7a4a26")), line=E, w=24), P(D("M-97 -34C-50 -22 50 -22 97 -34L98 -6L-98 -6Z"), fill="#3a0d22"), P(D("M-164 4C-176 -14 -140 -18 -104 -12C-40 -2 40 -2 104 -12C140 -18 176 -14 164 4C130 34 -130 34 -164 4Z"), fill=Grad(-160, -10, 160, 30, (0, "#d99a60"), (1, "#8a5530")), line=E, w=24))
    loupe_ = lambda t: (52 + 0.75 * cherche(t), 26 + 8 * osc(t, 2))
    return o(corps(), yeux(regard=lambda t: (0.24 * cherche(t), 6), ouvert=0.66, pente=0.2), sourcils(r=12, y=-78), P(D("M-36 82C-10 74 16 76 38 84"), line=E, w=13), G(chapeau, p=(0, -104), r=lambda t: -5 + 2 * osc(t, 1)),
             G(P(capsule(48, 52, 112, 122, 14), fill=BOIS, line=E, w=22), P(ell(0, 0, 66), fill="#dff6ff", line=E, w=40), P(ell(0, 0, 66), line="#ffd23c", w=17), G(P(ell(0, 0, 38, 42), fill="#ffffff"), P(lambda t: ell(grosoeil(t)[0], 0, 22, 24), fill="#f0900f"), P(lambda t: ell(grosoeil(t)[0], 0, 13, 15), fill=E), P(lambda t: ell(grosoeil(t)[0] - 7, -8, 6), fill="#ffffff")), reflet("M-44 -20C-38 -36 -28 -44 -14 -48", 10), p=loupe_, r=6), p=(-8, 24), fixe=0.12)


def punaise():
    plante = lambda t: keys(t, (0, 0), (0.12, 0), (0.24, 1, "out"), (0.30, 0, "in"), (0.35, 0.12), (0.40, 0), (1, 0))
    return o(G(P(D("M-13 60L13 60L4 176L-4 176Z"), fill=METAL, line=E, w=20), P(D("M-62 -58L62 -58L78 36L-78 36Z"), fill=ROUGE_, line=E, w=26), P(D("M-108 30C-108 14 108 14 108 30L108 52C108 68 -108 68 -108 52Z"), fill=ROUGE_, line=E, w=26), P(D("M-88 -92C-88 -110 88 -110 88 -92L88 -66C88 -48 -88 -48 -88 -66Z"), fill=ROUGE_, line=E, w=26), reflet("M-64 -84L30 -84"), tete("rire", 0, -4, 0.44),
               a=(0, 176), p=lambda t: (-30 + 30 * plante(t), 150 - 74 * plante(t)), r=lambda t: 26 - 10 * plante(t)), P(ell(-30, 164, 60, 12), fill="#000000", o=0.18), p=(0, 14))


def interro():
    f = lettre("?", 470)[0]
    return o(*[P(*[move(c, dx, dy) for c in f], fill=c_, line=E, w=28) for dx, dy, c_ in ((8, 178, "#2a1a6b"), (0, 166, VIOLET))], tete("louche", 6, 134, 0.36, 0.0, "#9a6bff"), r=lambda t: 9 * osc(t, 1) + 3 * osc(t, 2), p=lambda t: (0, 6 * osc(t, 2)))


def boum_():
    bat = lambda t: keys(t, (0, 0), (0.08, 0), (0.16, 1, "back"), (0.32, 0), (0.58, 0), (0.66, 1, "back"), (0.82, 0), (1, 0))
    return o(G(boum(196, 12, "#ff5a2a", w=28, creux=0.70), r=lambda t: 6 * osc(t, 1), s=lambda t: 1 + 0.05 * bat(t)), G(boum(150, 12, "#ffd23c", line="#ffd23c", w=2, creux=0.72), r=lambda t: 12 - 8 * osc(t, 1), s=lambda t: 1 + 0.10 * bat(t)), tete("crie", 0, 6, 0.86, 0.1), s=lambda t: 1 + 0.04 * bat(t))


def bulle():
    point = lambda i: P(ell(-44 + 44 * i, 0, 16), fill="#ffffff", o=lambda t: 0.45 + 0.55 * max(0, osc(t, 2, -0.13 * i)))
    pas = lambda i: G(point(i), p=lambda t: (0, -12 * max(0, osc(t, 2, -0.13 * i))))
    return o(G(corps(BLEU, miroir=True), G(yeux(BLEU, ecart=50, y=-8, ouvert=lambda t: cligne(t, 0.4), regard=(-10, 8)), P(D("M-22 62C-8 72 8 72 22 62"), line=BLEU["encre"], w=12)), p=(74, 66), s=0.86), G(corps(), pas(0), pas(1), pas(2), p=lambda t: (-66, -62 + 4 * osc(t, 1)), s=0.90))


def _cadenas(ouvert):
    tourne = (lambda t: keys(t, (0, 1), (0.10, 0.86), (0.20, 1, "back"), (1, 1))) if ouvert else (lambda t: keys(t, (0, 0), (0.46, 0), (0.52, 0.10), (0.58, 0), (0.64, 0.10), (0.70, 0), (1, 0)))
    anse = D("M-78 -10L-78 -78C-78 -190 78 -190 78 -78L78 -10")
    couleur, ombre_, pau = (VERT, "#0b4a30", "#4cc95a") if ouvert else (DORE, "#7a3a05", "#efa524")
    return o(G(P(anse, line=E, w=66), P(anse, line="#c9d3e2", w=40), reflet("M-66 -84C-62 -130 -34 -150 -4 -152", 9), a=(78, -10), p=lambda t: (78, -10 - 40 * tourne(t)), r=lambda t: (18 if ouvert else 0) * tourne(t)),
             P(D("M-128 -34L128 -34C150 -34 160 -24 160 -2L160 140C160 166 148 178 122 178L-122 178C-148 178 -160 166 -160 140L-160 -2C-160 -24 -150 -34 -128 -34Z"), fill=ombre_, line=E, w=26), P(D("M-128 -42L128 -42C150 -42 160 -32 160 -10L160 128C160 154 148 166 122 166L-122 166C-148 166 -160 154 -160 128L-160 -10C-160 -32 -150 -42 -128 -42Z"), fill=couleur, line=E, w=26),
             reflet("M-134 74L-134 6C-134 -8 -126 -14 -114 -14"), tete("rire" if ouvert else "dedain", 0, 62, 0.72, 0.1, pau), p=lambda t: (0 if ouvert else 4 * osc(t, 20) * tourne(t) * 10, saute(t, 0.05, 0.6)[0] if ouvert else 0), fixe=0.32)


def cadenas():
    return _cadenas(False)


def libre():
    return _cadenas(True)


def manette():
    appuie = lambda i: (lambda t: 1 - 0.22 * (1 if ((t * 5 + 0.25 * i) % 1) < 0.35 else 0))
    f = D("M-118 -88C-70 -100 70 -100 118 -88C176 -76 206 40 206 104C206 146 164 158 134 128C112 106 96 82 70 82L-70 82C-96 82 -112 106 -134 128C-164 158 -206 146 -206 104C-206 40 -176 -76 -118 -88Z")
    boutons = [G(P(ell(0, 0, 18), fill=c, line=E, w=14), p=(x, y), s=appuie(i)) for i, (x, y, c) in enumerate(((122, -52, "#ffd23c"), (152, -20, "#ff5a5a"), (122, 12, "#4cc95a"), (92, -20, "#4fb8f5")))]
    return o(P(move(f, 5, 13), fill="#5a0a26", line=E, w=26), P(f, fill=ROUGE_, line=E, w=26), reflet("M-150 -30C-140 -52 -126 -64 -108 -68"), P(D("M-138 -46L-106 -46L-106 -34L-94 -34L-94 -4L-106 -4L-106 10L-138 10L-138 -4L-150 -4L-150 -34L-138 -34Z"), fill=E), *boutons, tete("rire", 0, 6, 0.52, 0.2), r=lambda t: 7 * osc(t, 2), p=lambda t: (0, 4 + 5 * osc(t, 4)))


def _medaille(couleur, chiffre, ombre_, humeur_, pau):
    rub = lambda s: G(P(D("M-46 -190L46 -190L64 0L-28 0Z") if s > 0 else D("M-46 -190L46 -190L28 0L-64 0Z"), fill=ROUGE_ if s < 0 else Grad(0, -190, 0, 0, (0, "#5f9bff"), (1, "#2747c4")), line=E, w=24), p=(-s * 52, 0))
    contenu = [P(*[move(c, 0, 118) for c in lettre(chiffre, 190)[0]], fill=ombre_), P(*[move(c, 0, 112) for c in lettre(chiffre, 190)[0]], fill="#ffffff", line=E, w=20)] if chiffre else [tete(humeur_, 0, 50, 0.74, 0.0, pau)]
    return [[G(rub(1), rub(-1), P(ell(0, 60, 128), fill=ombre_, line=E, w=26), P(ell(0, 50, 128), fill=couleur, line=E, w=26), P(ell(0, 50, 104), line="#ffffff", w=8, o=0.55), *contenu, reflet("M-92 18C-82 -10 -62 -30 -36 -40"), p=(256, 66), a=(0, -190), r=lambda t: 7 * osc(t, 1)), scintille(344, 262, 0.1, 0.22, 50), scintille(190, 380, 0.62, 0.2, 38)]], SEC, 0.02


def medaille():
    return _medaille(DORE, None, "#8a4a08", "dedain", "#efa524")


def premier():
    return _medaille(DORE, "1", "#8a4a08", None, None)


def deuxieme():
    return _medaille(Grad(-130, -80, 130, 180, (0, "#ffffff"), (0.45, "#cfd8e6"), (1, "#8391a8")), "2", "#5b6680", None, None)


def troisieme():
    return _medaille(Grad(-130, -80, 130, 180, (0, "#ffd9b0"), (0.45, "#e0924e"), (1, "#8f4a1e")), "3", "#6b3412", None, None)


def etincelles():
    e_ = lambda x, y, r, d, c, nom=None: G(P(smooth([(0, -r), (0.24 * r, -0.24 * r), (r, 0), (0.24 * r, 0.24 * r), (0, r), (-0.24 * r, 0.24 * r), (-r, 0), (-0.24 * r, -0.24 * r)], sharp=(0, 2, 4, 6), tension=0.22), fill=c, line=E, w=24), tete(nom, 0, 0, 0.42, 0.0, "#efa524") if nom else None, p=(x, y), s=lambda t: 0.90 + 0.14 * osc(t, 2, d), r=lambda t: 8 * osc(t, 1, d))
    return o(e_(-28, 28, 176, 0.0, DORE, "etoiles"), e_(140, -120, 70, 0.35, Grad(-50, -50, 50, 60, (0, "#ffd0e6"), (1, "#ff4fa8"))), e_(136, 146, 48, 0.65, Grad(-40, -40, 40, 40, (0, "#d8f6ff"), (1, "#3fa8f5"))))


def cloche():
    sonne = lambda t: 22 * osc(t, 6) * keys(t, (0, 0), (0.06, 1), (0.40, 0.25), (0.56, 0), (1, 0))
    battant = follow(sonne, SEC, 3.2, 0.2)
    f = D("M0 -168C80 -168 116 -110 120 -34C124 40 140 64 164 88C178 102 172 124 152 124L-152 124C-172 124 -178 102 -164 88C-140 64 -124 40 -120 -34C-116 -110 -80 -168 0 -168Z")
    ondes = [P(D(f"M{s * 168} -110C{s * 196} -84 {s * 206} -50 {s * 202} -14"), line="#ffd23c", w=14, o=lambda t: 1 if 0.05 < t < 0.44 else 0) for s in (-1, 1)]
    return o(*ondes, G(G(P(ell(0, 40, 34), fill="#c4700c", line=E, w=22), p=(0, 104), r=lambda t: -1.2 * battant(t)), P(ell(0, -176, 24), fill=DORE, line=E, w=22), P(f, fill=DORE, line=E, w=28), P(D("M-164 88C-60 104 60 104 164 88C178 102 172 124 152 124L-152 124C-172 124 -178 102 -164 88Z"), fill="#c4620a", o=0.45), reflet("M-84 -20C-84 -76 -66 -112 -36 -128"), tete("crie", 0, -4, 0.62, 0.0, "#efa524"), a=(0, -176), p=(0, -176), r=sonne), p=(0, 10), fixe=0.075)


def urne():
    glisse = lambda t: keys(t, (0, 0), (0.12, 0), (0.42, 1, "io"), (0.90, 1), (0.901, 0, "hold"), (1, 0))
    boite = D("M-164 -20L164 -20C172 -20 176 -16 176 -8L176 160C176 172 170 178 158 178L-158 178C-170 178 -176 172 -176 160L-176 -8C-176 -16 -172 -20 -164 -20Z")
    bulletin = G(P(D("M-74 -96L74 -96L74 90L-74 90Z"), fill="#ffffff", line=E, w=24), G(mot("FEUR", 48, fill="#dc2626", line="#dc2626", w=2), p=(0, -48)), P(D("M-30 6L-6 32L38 -22"), line="#25a95a", w=19), p=lambda t: (0, -104 + 190 * glisse(t)), r=lambda t: -7 + 7 * glisse(t))
    return o(P(D("M-150 -56L150 -56L176 -14L-176 -14Z"), fill="#3a0d22", line=E, w=24), bulletin, P(boite, fill=Grad(-170, -20, 170, 180, (0, "#7fb0ff"), (0.5, "#3f6be0"), (1, "#22369a")), line=E, w=28), P(D("M-176 -12L176 -12L176 14L-176 14Z"), fill="#ffffff", o=0.22), tete("feur", 0, 92, 0.64, 0.2, "#4a6bef"), p=(0, 20), fixe=0.08)


def porte():
    """Une arrivée : QUOI passe la tête."""
    ouvre = lambda t: keys(t, (0, 1), (0.60, 1), (0.70, 0, "in"), (0.80, 0), (0.92, 1, "back"), (1, 1))
    salut_ = lambda t: 14 * osc(t, 5)
    battant = lambda t: D(f"M-116 -172L{-116 + 232 - 176 * ouvre(t)} {-172 - 22 * ouvre(t)}L{-116 + 232 - 176 * ouvre(t)} {172 + 22 * ouvre(t)}L-116 172Z")
    return o(P(D("M-140 -196L140 -196L140 176L-140 176Z"), fill=BOIS, line=E, w=28), P(D("M-116 -172L116 -172L116 172L-116 172Z"), fill="#2a0410"), P(D("M-116 -172L116 -172L116 172L-116 172Z"), fill=Grad(0, 0, 160, 0, (0, "#ffe9a8", 0.95), (1, "#ff8a1a", 0.55), round_=True)),
             G(corps(BLEU, miroir=True), yeux(BLEU, ecart=52, y=-16, rx=42, ry=48, regard=(10, 0), ouvert=lambda t: cligne(t, 0.3)), sourcils(BLEU, ecart=56, y=-88, r=-12, s=0.8), bouche(BLEU, x=0, y=44, w=42, sourire=14, ouvre=26, dents=0.3, langue=0.4, croc=0), p=lambda t: (30 + 90 * (1 - ouvre(t)), 78), s=lambda t: 0.62 * max(0.01, ouvre(t))),
             G(main("ouverte", 1, encre=BLEU["encre"], s=0.66), p=lambda t: (100, 150 - 6 * ouvre(t)), r=lambda t: 14 + salut_(t), s=lambda t: max(0.01, ouvre(t))), P(battant, fill=ROUGE_, line=E, w=24), P(lambda t: ell(-116 + (232 - 176 * ouvre(t)) * 0.80, 8, 10), fill="#ffd23c", line=E, w=11), p=(6, 8), fixe=0.1)


def info():
    return o(P(ell(7, 12, 180), fill="#1b2a6b", line=E, w=26), P(ell(0, 0, 180), fill=CIEL, line=E, w=26), P(ell(0, 0, 156), line="#ffffff", w=8, o=0.5), reflet("M-134 -60C-116 -100 -88 -122 -58 -134"), P(D("M-52 -14C-58 -14 -60 -8 -60 4C-60 16 -58 22 -52 22L-24 22L-24 84L-50 84C-56 84 -60 90 -60 102C-60 114 -56 120 -50 120L52 120C58 120 60 114 60 102C60 90 58 84 52 84L26 84L26 -2C26 -10 22 -14 14 -14Z"), fill="#ffffff", line=E, w=20),
             G(P(ell(0, 0, 34), fill="#ffffff", line=E, w=20), P(lambda t: ell(7 * osc(t, 1), 3, 15), fill=E), P(lambda t: ell(7 * osc(t, 1) - 5, -3, 5), fill="#ffffff"), p=(0, -74), s=lambda t: (1, 0.2 + 0.8 * cligne(t, 0.42, 0.86))), s=lambda t: saute(t, 0.55, 0.5)[1], p=lambda t: (0, saute(t, 0.55, 0.5)[0]))


def lien():
    maillon = D("M-96 -46L96 -46C158 -46 158 46 96 46L-96 46C-158 46 -158 -46 -96 -46Z")
    tire = lambda t: 10 * abs(osc(t, 2))
    m = lambda c, haut: G(P(maillon, line=E, w=62), P(maillon, line=c, w=34), P(D("M-92 -46L60 -46"), line=haut, w=9, o=0.8))
    return o(G(m("#ef4444", "#ffc0b8"), p=lambda t: (-62 - tire(t), 62 + tire(t)), s=0.86), G(m("#4fb8f5", "#e2f7ff"), p=lambda t: (62 + tire(t), -62 - tire(t)), s=0.86),
             G(P(D("M-16 -46L64 -46"), line=E, w=62), P(D("M-20 -46L68 -46"), line="#ef4444", w=34), P(D("M-20 -46L60 -46"), line="#ffc0b8", w=9, o=0.8), p=lambda t: (-62 - tire(t), 62 + tire(t)), s=0.86), r=-42)


def sablier():
    retourne = lambda t: keys(t, (0, 0), (0.84, 0), (0.98, 1, "back"), (1, 1))
    vide = lambda t: min(1, max(0, (t - 0.02) / 0.78))
    verre = D("M-100 -150L100 -150C100 -74 28 -34 16 0C28 34 100 74 100 150L-100 150C-100 74 -28 34 -16 0C-28 -34 -100 -74 -100 -150Z")
    haut = lambda t: D(f"M{-86 + 62 * vide(t)} {-126 + 96 * vide(t)}C-30 {-134 + 98 * vide(t) + 10 * vide(t)} 30 {-134 + 98 * vide(t) + 10 * vide(t)} {86 - 62 * vide(t)} {-126 + 96 * vide(t)}C{70 - 44 * vide(t)} {-70 + 46 * vide(t)} 22 -36 8 -8L-8 -8C-22 -36 {-70 + 44 * vide(t)} {-70 + 46 * vide(t)} {-86 + 62 * vide(t)} {-126 + 96 * vide(t)}Z")
    bas = lambda t: D(f"M-88 138C-60 {138 - 40 * vide(t)} -24 {130 - 74 * vide(t)} 0 {128 - 84 * vide(t)}C24 {130 - 74 * vide(t)} 60 {138 - 40 * vide(t)} 88 138Z")
    sable = Grad(0, -130, 0, 140, (0, "#ffe98a"), (1, "#f0a01f"))
    bout = lambda y: P(D(f"M-118 {y - 17}L118 {y - 17}C130 {y - 17} 130 {y + 17} 118 {y + 17}L-118 {y + 17}C-130 {y + 17} -130 {y - 17} -118 {y - 17}Z"), fill=ROUGE_, line=E, w=26)
    return o(P(verre, fill="#e6f6ff", o=0.92, line=E, w=28), P(haut, fill=sable, o=lambda t: 1 if vide(t) < 0.97 else 0), P(bas, fill=sable, o=lambda t: 1 if vide(t) > 0.03 else 0), P(capsule(0, -4, 0, 118, 3.5), fill="#f0a01f", o=lambda t: 1 if 0.02 < vide(t) < 0.98 else 0), tete("feur", 0, -92, 0.40, 0.0, "#bfe0f2"), P(verre, line=E, w=14), reflet("M-76 -116C-72 -86 -56 -64 -40 -46"), bout(-166), bout(166), r=lambda t: 180 * retourne(t), fixe=0.30)


def cible():
    vol = lambda t: min(max((t - 0.10) / 0.10, 0), 1)
    vibre = lambda t: 12 * math.exp(-max(0, t - 0.20) * 16) * osc(t, 14) if t > 0.20 else 0
    fleche = G(P(capsule(0, 0, 186, 0, 7), fill="#8a5530", line=E, w=20), P(D("M150 0L186 -34L226 -34L196 0L226 34L186 34Z"), fill="#4fb8f5", line=E, w=20), r=lambda t: -42 + vibre(t), p=lambda t: (150 * (1 - vol(t)), -136 * (1 - vol(t))), o=lambda t: 1 if 0.115 < t < 0.92 else 0)
    return o(P(ell(6, 12, 186), fill="#5a0a26", line=E, w=26), *[P(ell(0, 0, r), fill=c, line=E, w=26 if r > 180 else 11) for r, c in ((186, ROUGE_), (140, BLANC), (94, ROUGE_))], G(tete("etoiles", 0, 0, 0.78, 0.0), o=lambda t: 1 if 0.20 < t < 0.92 else 0), G(tete("choc", 0, 0, 0.72, 0.0), o=lambda t: 0 if 0.20 < t < 0.92 else 1), G(fleche, p=(20, -72)),
             s=lambda t: 1 - 0.06 * math.exp(-max(0, t - 0.20) * 30) * (1 if t > 0.20 else 0), fixe=0.40)


def courbe():
    monte = lambda t: keys(t, (0, 0.02), (0.06, 0.02), (0.52, 1, "io"), (0.90, 1), (0.98, 0.02), (1, 0.02))
    pts = [(-150, 110), (-80, 30), (-20, 66), (60, -40), (108, -10), (166, -124)]
    long = [math.dist(a, b) for a, b in zip(pts, pts[1:])]

    def bout(k):
        reste = k * sum(long)
        for (a, b), d in zip(zip(pts, pts[1:]), long):
            if reste <= d:
                return a[0] + (b[0] - a[0]) * reste / d, a[1] + (b[1] - a[1]) * reste / d, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            reste -= d
        return (*pts[-1], math.degrees(math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])))

    ligne = D("M" + "L".join(f"{x} {y}" for x, y in pts))
    return o(P(D("M-176 -176L176 -176C186 -176 190 -172 190 -162L190 162C190 172 186 176 176 176L-176 176C-186 176 -190 172 -190 162L-190 -162C-190 -172 -186 -176 -176 -176Z"), fill=Grad(-180, -180, 180, 180, (0, "#ffffff"), (1, "#e6dbe2")), line=E, w=28), P(*[D(f"M-172 {y}L172 {y}") for y in (-100, -32, 36, 104)], line="#d9cdd4", w=6),
             P(ligne, line=E, w=46, trim=(0, monte)), P(ligne, line="#27b35a", w=24, trim=(0, monte)), G(P(D("M34 0L-22 -38L-22 38Z"), fill="#27b35a", line=E, w=24), p=lambda t: bout(monte(t))[:2], r=lambda t: bout(monte(t))[2]), tete("rire", -96, -96, 0.50, 0.1, "#e9d5d8"), fixe=0.60)


def loupe():
    va = lambda t: (30 * osc(t, 1), 14 * osc(t, 2))
    return o(G(P(capsule(92, 96, 172, 180, 25), fill=BOIS, line=E, w=26), P(ell(-20, -20, 132), fill="#dff6ff", line=E, w=62), P(ell(-20, -20, 132), line="#ffd23c", w=28), P(ell(-20, -20, 114), fill=Grad(-90, -90, 80, 90, (0, "#f4feff"), (1, "#a9e2ff"))),
               G(tete("louche", 0, 0, 1.0, 0.0, "#8fd6f5"), p=lambda t: (-20 + 0.2 * va(t)[0], -18)), reflet("M-108 -52C-98 -84 -76 -104 -48 -112", 15), p=va, r=lambda t: 5 * osc(t, 1)))


def trombone():
    f = D("M70 -96L70 74C70 158 -70 158 -70 74L-70 -84C-70 -150 26 -150 26 -84L26 62C26 92 -26 92 -26 62L-26 -58")
    return o(P(f, line=E, w=58), P(f, line="#9fb0ca", w=31), P(D("M-70 60L-70 -84C-70 -124 -34 -140 -4 -132"), line="#ffffff", w=9, o=0.8), G(yeux(pal("#9fb0ca"), ecart=50, y=0, rx=44, ry=50, regard=lambda t: (12 * osc(t, 1), 4), ouvert=lambda t: cligne(t, 0.35)), sourcils(ecart=52, y=-72, r=lambda t: -10, dy=lambda t: -8 * max(0, osc(t, 2))), p=(0, -34)),
             r=lambda t: 14 + 6 * osc(t, 1), s=lambda t: saute(t, 0.6, 0.6)[1], p=lambda t: (0, 14 + saute(t, 0.6, 0.6)[0]))


# ---------------------------------------------------------------- Les quatre lettres du mot


def _lettre(c, nom, d, degrade, yeux_, k=0.62):
    contours, _ = lettre(c, 560)
    danse_ = lambda t: osc(t, 2, d)
    force = lambda t: 1 + 0.10 * osc(t, 2, d)
    corps_ = [move(x, 0, 196) for x in contours]
    flamme = tuple((x * 1.02, 30, 74, h, x * 0.12, 14, (0.21 * i + d) % 1) for i, (x, h) in enumerate(((-126, 84), (-88, 138), (88, 150), (126, 92)) if c == "U" else ((-112, 92), (-58, 138), (0, 112), (56, 150), (108, 96))))
    return [[G(cheveux(flamme, tours=4, p=(0, -186), y=0, force=force, s=0.96), P(*[move(x, 9, 13) for x in corps_], fill="#5a0a26", line=E, w=26), P(*corps_, fill=degrade, line=E, w=26), tete(nom, *yeux_, k, d),
               a=(0, 196), p=lambda t: (256, 456 - 14 * abs(osc(t, 1, d))), r=lambda t: 4 * danse_(t), s=lambda t: (1 + 0.03 * danse_(t), 1 - 0.03 * danse_(t)))]], SEC, 0.10


def lettre_f():
    return _lettre("F", "feur", 0.00, Grad(-140, -190, 140, 190, (0, "#ff9a8a"), (1, "#ef4444")), (-58, -140), 0.50)


def lettre_e():
    return _lettre("E", "rire", 0.25, Grad(-140, -190, 140, 190, (0, "#ff7a7a"), (1, "#dc2626")), (-50, -140), 0.50)


def lettre_u():
    return _lettre("U", "langue", 0.50, Grad(-140, -190, 140, 190, (0, "#f55353"), (1, "#c01f3a")), (0, 140), 0.52)


def lettre_r():
    return _lettre("R", "clin", 0.75, Grad(-140, -190, 140, 190, (0, "#e83a44"), (1, "#9f1239")), (-50, -140), 0.50)


OBJETS = {f.__name__.strip("_"): f for f in (
    check, croix, interdit, muet, son, botte, alerte, bouclier, couronne, chrono, crayon, poubelle, vague, sirene, profil, barres, trophee, fiole, pistolet, epees, robot,
    journal, note, disquette, engrenage, salut, detective, punaise, interro, boum_, bulle, cadenas, libre, manette, medaille, premier, deuxieme, troisieme, etincelles, cloche,
    urne, porte, info, lien, sablier, cible, courbe, loupe, trombone, lettre_f, lettre_e, lettre_u, lettre_r,
)}
