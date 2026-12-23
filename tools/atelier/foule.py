"""Le Mega FEUR en film : quatre lettres faites d'une foule de personnages, et QUOI qui pose la question.

python tools/atelier/foule.py            film (MP4) et image fixe (PNG) dans build/mega
python tools/atelier/foule.py 0 2.4 3.1  seulement ces instants, en images de contrôle (/tmp/foule-*.png)
"""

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

from lottie import TAU, D, P, build, cadre, ease, rgb, tgs  # noqa: E402
from rig import BLEU, bouche, dents_lapin, main, pose, quoi, sourcils  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
FEUR, SORTIE = RACINE / "build" / "feur", RACINE / "build" / "mega"
L, H, IPS, T = 1920, 1080, 30, 6.0
GRAINES = 12  # tirages essayés pour bien remplir les lettres
NOIR, ROUGE, SANG = "#080505", "#ef4444", "#9f1239"

# Lettres dessinées au trait épais, dans une boîte de 620 de haut
TRAITS = {
    "F": (459, ["M80 540L80 80L380 80", "M80 316L330 316"]),
    "E": (459, ["M380 80L80 80L80 540L380 540", "M80 310L340 310"]),
    "U": (440, ["M80 80L80 360C80 600 360 600 360 360L360 80"]),
    "R": (452, ["M80 540L80 80L230 80C400 80 400 326 230 326L80 326", "M220 326L356 540"]),
}
EPAIS, ECHELLE, ECART, CENTRE_Y = 158, 0.89, 46, 440

# Qui a sa place dans la foule : (nom, poids). Les scènes trop larges ou trop bavardes restent dehors.
FOULE = {"feur": 3, "rire": 3, "choc": 3, "rage": 3, "bravo": 3, "coeur": 2, "panique": 2, "vent": 2, "pleure": 2, "dodo": 2, "star": 2, "fete": 2, "doigt": 2, "perche": 2,
         "danse": 2, "juge": 1, "popcorn": 2, "feu": 2, "legende": 1, "carre": 1, "chouette": 1, "clown": 1, "chat": 2, "pigeon": 1, "moai": 1, "mort": 2, "nerd": 1}


def couleur(c, a=1.0):
    r, g, b = (round(x * 255) if x <= 1 else round(x) for x in rgb(c)[:3])
    return skia.Color(r, g, b, max(0, min(255, round(255 * a))))


def lettres():
    """Les quatre contours, placés : [(chemin, centre x)]."""
    largeur = sum(TRAITS[c][0] for c in "FEUR") + 3 * ECART
    x, out = (L - largeur * ECHELLE) / 2, []
    stylo = skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=EPAIS, StrokeJoin=skia.Paint.kMiter_Join, StrokeCap=skia.Paint.kSquare_Cap)
    for c in "FEUR":
        total = skia.Path()
        for d in TRAITS[c][1]:
            trait = skia.Path()
            stylo.getFillPath(_svg(d), trait)
            total = skia.Op(total, trait, skia.PathOp.kUnion_PathOp)
        rond = skia.Path()
        skia.Paint(PathEffect=skia.CornerPathEffect.Make(46)).getFillPath(total, rond)
        rond.transform(skia.Matrix().setTranslate(x, CENTRE_Y - 310).preScale(ECHELLE, ECHELLE))
        out.append((rond, x + TRAITS[c][0] / 2 * ECHELLE))
        x += (TRAITS[c][0] + ECART) * ECHELLE
    return out


def _svg(d):
    import re

    path, jetons, i = skia.Path(), re.findall(r"[MLC]|-?\d+\.?\d*", d), 0
    while i < len(jetons):
        ordre, i = jetons[i], i + 1
        while i < len(jetons) and jetons[i] not in "MLC":
            n = 6 if ordre == "C" else 2
            v, i = [float(a) for a in jetons[i:i + n]], i + n
            {"M": path.moveTo, "L": path.lineTo, "C": path.cubicTo}[ordre](*v)
    return path


def place(formes, graine):
    """Remplit chaque lettre de têtes, des plus grosses aux plus petites, sans qu'elles sortent ni ne se cachent."""
    alea, tetes = random.Random(graine), []
    for rang, (chemin, _) in enumerate(formes):
        surface = skia.Surface(L, H)
        surface.getCanvas().drawPath(chemin, skia.Paint(Color=skia.ColorWHITE))
        plein = surface.toarray()[..., 0] > 127
        bord = plein & ~(np.roll(plein, 2, 0) & np.roll(plein, -2, 0) & np.roll(plein, 2, 1) & np.roll(plein, -2, 1))
        by, bx = (a[::3].astype(float) for a in np.nonzero(bord))
        ys, xs = np.nonzero(plein)
        mien = []
        for r, essais in ((74, 260), (62, 320), (51, 420), (42, 700), (34, 1200), (27, 2000)):
            for _ in range(essais):
                i = alea.randrange(len(xs))
                x, y = float(xs[i]), float(ys[i])
                if any(math.hypot(x - a, y - b) < (r + c) * 0.90 for a, b, c in mien):
                    continue
                if np.min((bx - x) ** 2 + (by - y) ** 2) < (r * 0.84) ** 2:
                    continue
                mien.append((x, y, r))
        tetes += [(x, y, r, rang) for x, y, r in mien]
    return tetes


def distribue(tetes, graine):
    """Donne un rôle à chaque tête : jamais deux voisins pareils, les plus beaux rôles aux plus grosses."""
    alea, roles, compte = random.Random(graine), {}, dict.fromkeys(FOULE, 0)
    for i in sorted(range(len(tetes)), key=lambda i: -tetes[i][2]):
        x, y, r, _ = tetes[i]
        voisins = {roles[j] for j in roles if math.hypot(tetes[j][0] - x, tetes[j][1] - y) < 230}
        libres = [n for n in FOULE if n not in voisins] or list(FOULE)
        roles[i] = min(libres, key=lambda n: (compte[n] + alea.random() * 1.2) / FOULE[n])
        compte[roles[i]] += 1
    return [(*tetes[i], roles[i], alea.random()) for i in range(len(tetes))]


# ---------------------------------------------------------------- Le film

ARRIVE, BOUM = 0.85, 2.15  # QUOI entre, QUOI regrette
CRIS = (2.80, 3.02, 3.24, 3.46)  # F, E, U, R
TOUS = 3.95


def bosse(t, t0, monte=0.10, tombe=0.42):
    """0 → 1 → 0 autour de t0, montée sèche et retombée élastique."""
    d = t - t0
    if d < 0 or d > monte + tombe:
        return 0.0
    if d < monte:
        return ease(d / monte, "out")
    x = (d - monte) / tombe
    return (1 - x) ** 2 * math.cos(x * TAU * 0.75)


_films = {}


def envol():
    """QUOI au moment où il comprend : ne sert qu'au film."""
    nuit = BLEU["encre"]
    croix = [P(D(f"M{60 * c - 26} -40L{60 * c + 26} 6"), D(f"M{60 * c + 26} -40L{60 * c - 26} 6"), line=nuit, w=16) for c in (-1, 1)]
    return [[pose(
        quoi(*croix, sourcils(BLEU, ecart=66, y=-96, r=-22, s=0.85), bouche(BLEU, x=0, y=44, w=46, sourire=-10, ouvre=66, dents=0, langue=0.55, croc=0), dents_lapin(0, 44, 0.75)),
        main("ouverte", -1, encre=nuit, p=(-182, -30), r=-30, s=0.9), main("ouverte", 1, encre=nuit, p=(182, -30), r=30, s=0.9), y=390,
    )]]


def tete_image(nom, taille, tour):
    if nom not in _films:
        film = LottieAnimation.from_tgs(str(FEUR / f"{nom}.tgs"))
        _films[nom] = film, film.lottie_animation_get_totalframe() - 1, film.lottie_animation_get_duration()
    film, total, duree = _films[nom]
    cycles = max(1, round(T / duree))
    brut = film.lottie_animation_render(frame_num=int((tour * cycles) % 1 * total) % total, width=taille, height=taille)
    image = np.frombuffer(brut, np.uint8).reshape(taille, taille, 4)
    return skia.Image.fromarray(image, colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


def radial(x, y, r, *arrets):
    return skia.GradientShader.MakeRadial((x, y), r, [couleur(c, a) for _, c, a in arrets], [p for p, _, _ in arrets])


def fond(toile, t):
    toile.clear(couleur(NOIR))
    souffle = 0.5 + 0.5 * math.sin(TAU * t / T * 2)
    coup = bosse(t, BOUM, 0.08, 0.9)
    for x, y, r, c, a in ((330 + 60 * math.sin(TAU * t / T), 170, 900, "#dc2626", 0.42), (1620, 900 + 50 * math.cos(TAU * t / T), 860, SANG, 0.40)):
        toile.drawPaint(skia.Paint(Shader=radial(x, y, r, (0, c, a * (0.72 + 0.28 * souffle) + 0.25 * max(0, coup)), (1, c, 0)), BlendMode=skia.BlendMode.kPlus))
    grille = skia.Paint(Color=skia.Color(255, 255, 255, 10), StrokeWidth=2)
    glisse = (t / T * 64) % 64
    for x in range(-64, L + 64, 64):
        toile.drawLine(x + glisse, 0, x + glisse, H, grille)
    for y in range(-64, H + 64, 64):
        toile.drawLine(0, y + glisse, L, y + glisse, grille)


def braises(toile, t, devant):
    alea = random.Random(7 + devant)
    for _ in range(26 if devant else 60):
        x0, y0, cycles, ph, k = alea.uniform(60, L - 60), alea.uniform(300, H), alea.choice((1, 2)), alea.random(), alea.uniform(2.5, 8 if devant else 5)
        a = (t / T * cycles + ph) % 1
        c = alea.choice(("#ffd23c", "#ff8a1a", "#ff5a3a", "#ff7a7a"))
        x, y = x0 + 60 * math.sin(TAU * (a + ph)), y0 - 620 * a
        toile.drawCircle(x, y, k * (1 - 0.6 * a), skia.Paint(Color=couleur(c, 0.9 * math.sin(math.pi * a)), AntiAlias=True, BlendMode=skia.BlendMode.kPlus,
                                                             MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.2 if k < 5 else 2.4)))


def cadrage(t):
    """La caméra : les lettres au centre, puis plus haut le temps que QUOI pose sa question."""
    descend = ease(min(1, max(0, (t - 0.55) / 0.55)), "io") - ease(min(1, max(0, (t - 2.95) / 0.8)), "io")
    return 100 - 128 * descend


def pousse(x, y, t):
    """Le souffle de l'explosion : chaque tête est chassée, puis revient à sa place."""
    ex, ey = L / 2, 930
    d = math.hypot(x - ex, y - ey)
    a = bosse(t, BOUM + d / 5200, 0.09, 0.80)
    force = 150 * math.exp(-d / 760)
    return (x - ex) / d * force * a, (y - ey) / d * force * a, a


def image(t, scene, transparent=False):
    formes, tetes = scene
    surface = skia.Surface(L, H)
    toile = surface.getCanvas()
    if transparent:
        toile.clear(0)
    else:
        fond(toile, t)
        braises(toile, t, 0)
    secousse = 16 * math.exp(-(t - BOUM) * 5) * math.sin((t - BOUM) * 60) if t > BOUM else 0
    toile.save()
    zoom = 1 + 0.012 * math.sin(TAU * t / T) + 0.035 * max(0, bosse(t, BOUM, 0.08, 0.7)) + 0.03 * max(0, bosse(t, TOUS, 0.09, 0.5))
    toile.translate(L / 2 + secousse, H / 2 + secousse * 0.6)
    toile.scale(zoom, zoom)
    toile.translate(-L / 2, -H / 2 + cadrage(t))

    cri = [bosse(t, c) + 0.75 * bosse(t, TOUS) for c in CRIS]
    # Le socle des lettres : néon, puis plaque sombre au dégradé du site
    for (chemin, cx), k in zip(formes, cri):
        toile.save()
        toile.translate(cx, CENTRE_Y)
        toile.scale(1 + 0.11 * k, 1 + 0.11 * k)
        toile.translate(-cx, -CENTRE_Y)
        if not transparent:
            lueur = 0.42 + 0.10 * math.sin(TAU * t / T * 2) + 0.5 * max(0, k) + 0.4 * max(0, bosse(t, BOUM, 0.08, 0.8))
            for flou, a in ((60, 0.75), (22, 0.7)):
                toile.drawPath(chemin, skia.Paint(Color=couleur("#ff2f3e", min(1, lueur * a)), AntiAlias=True, BlendMode=skia.BlendMode.kPlus, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, flou)))
        toile.save()
        toile.translate(9, 13)
        toile.drawPath(chemin, skia.Paint(Color=couleur("#2a0410"), AntiAlias=True))
        toile.drawPath(chemin, skia.Paint(Color=couleur("#2a0410"), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=26))
        toile.restore()
        degrade = skia.GradientShader.MakeLinear([(120, 120), (1800, 820)], [couleur("#ff7a7a"), couleur(ROUGE), couleur("#c01f3a")], [0, 0.4, 1])
        toile.drawPath(chemin, skia.Paint(Shader=degrade, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=26))
        plaque = skia.GradientShader.MakeLinear([(120, 120), (1800, 820)], [couleur("#a3203a"), couleur("#7d1030"), couleur("#4c0a22")], [0, 0.45, 1])
        toile.drawPath(chemin, skia.Paint(Shader=plaque, AntiAlias=True))
        toile.restore()

    # La foule, dessinée de haut en bas pour que les rangs se chevauchent comme dans des gradins.
    # Un reflet la traverse tête par tête pendant l'accalmie, et chaque cri éclaire sa lettre.
    for x, y, r, rang, nom, h in sorted(tetes, key=lambda v: v[1]):
        cx, k = formes[rang][1], cri[rang]
        dx, dy, a = pousse(x, y, t)
        ola = max(0.0, math.cos(TAU * (t / T * 2 - x / 2600 - 0.06))) ** 14  # la vague passe deux fois
        saut = 0.55 * ola + max(0, k) * (0.7 + 0.5 * h)
        X = cx + (x - cx) * (1 + 0.11 * k) + dx
        Y = CENTRE_Y + (y - CENTRE_Y) * (1 + 0.11 * k) + dy - 20 * saut + 3 * math.sin(TAU * (t / T * 3 + h))
        cote = 2 * r / 0.60 * (1 + 0.14 * saut)
        angle = 4 * math.sin(TAU * (t / T * 2 + h)) + 26 * a * (h - 0.5)
        vue = tete_image(nom, max(48, round(2 * r / 0.60 * 1.12)), t / T + h)
        toile.save()
        toile.translate(X, Y)
        toile.rotate(angle)
        balaye = math.exp(-((X + 0.35 * Y - (-300 + 3000 * (t - 4.45) / 1.25)) / 150) ** 2)
        clair = 0.34 * max(0, k) + 0.42 * balaye + 0.30 * max(0, a)
        encre = skia.Paint(ColorFilter=skia.ColorFilters.Matrix([1, 0, 0, 0, 0.75 * clair, 0, 1, 0, 0, 0.47 * clair, 0, 0, 1, 0, 0.2 * clair, 0, 0, 0, 1, 0])) if clair > 0.02 else skia.Paint()
        toile.drawImageRect(vue, skia.Rect.MakeXYWH(-cote / 2, -cote * 0.54, cote, cote), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), encre)
        toile.restore()
    if not transparent:
        victime(toile, t)
        braises(toile, t, 1)
    toile.restore()
    eclair = max(0, bosse(t, BOUM, 0.05, 0.28))
    if eclair and not transparent:
        toile.drawPaint(skia.Paint(Shader=radial(L / 2, 930, 1500, (0, "#fff6d8", 0.85 * eclair), (1, "#ff5a3a", 0)), BlendMode=skia.BlendMode.kPlus))
    return surface.toarray(colorType=skia.kRGBA_8888_ColorType)


def victime(toile, t):
    """QUOI entre, pose sa question, et repart plus vite que prévu."""
    sol = 930
    if ARRIVE < t < BOUM:
        x = min(1, (t - ARRIVE) / 0.42)
        y = sol + 330 * (1 - ease(x, "back"))
        tasse = max(0, 1 - abs(t - BOUM + 0.04) / 0.10)
        toile.save()
        toile.translate(L / 2, y + 150)
        toile.scale(1 + 0.16 * tasse, 1 - 0.22 * tasse)
        cote = 440
        tete_image("quoi", cote, 0)
        film, total, _ = _films["quoi"]
        vue = _quoi_cale(film, total, cote, (t - ARRIVE - 0.12) / 2.4)
        toile.drawImageRect(vue, skia.Rect.MakeXYWH(-cote / 2, -cote + 24, cote, cote), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
        toile.restore()
    if BOUM - 0.02 < t < BOUM + 0.9:
        a = (t - BOUM) / 0.9
        for i, (d, w) in enumerate(((0.0, 46), (0.12, 24))):  # ondes de choc
            b = (a - d) / (1 - d)
            if 0 < b < 1:
                toile.drawCircle(L / 2, sol, 80 + 1500 * ease(b, "out"), skia.Paint(Color=couleur(("#ffe25a", "#ff7a7a")[i], 0.8 * (1 - b) ** 1.6), Style=skia.Paint.kStroke_Style, StrokeWidth=w * (1 - b) + 2, AntiAlias=True, BlendMode=skia.BlendMode.kPlus, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7)))
        alea = random.Random(3)
        for _ in range(46):  # éclats
            ang, v, k, c = alea.uniform(-math.pi, 0), alea.uniform(300, 1150), alea.uniform(7, 17), alea.choice(("#ffd23c", "#ff8a1a", "#58c7ff", "#ffffff", "#ff5a5a"))
            q = ease(max(0, a), "out")
            x, y = L / 2 + v * math.cos(ang) * q, sol + v * math.sin(ang) * q + 520 * max(0, a) ** 2
            toile.save()
            toile.translate(x, y)
            toile.rotate(math.degrees(ang) + 700 * a * (1 if v > 700 else -1))
            toile.drawRoundRect(skia.Rect.MakeXYWH(-k, -k * 0.6, 2 * k, 1.2 * k), 4, 4, skia.Paint(Color=couleur(c, max(0, min(1, 1.6 * (1 - a)))), AntiAlias=True))
            toile.restore()
    if BOUM <= t < BOUM + 0.75:  # il s'envole en tournoyant
        a = (t - BOUM) / 0.75
        cote = 330 * (1 - 0.62 * a)
        vue = tete_image("envol", 330, 0.3)
        toile.save()
        toile.translate(L / 2 + 1080 * a, sol - 40 - 1500 * a + 560 * a * a)
        toile.rotate(900 * a)
        toile.drawImageRect(vue, skia.Rect.MakeXYWH(-cote / 2, -cote / 2, cote, cote), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
        toile.restore()


def _quoi_cale(film, total, cote, x):
    """La scène « quoi » jouée une seule fois, à partir de son début (l'image fixe est décalée de 30 %)."""
    n = int(((min(max(x, 0), 0.72) - 0.30) % 1) * total) % total
    brut = np.frombuffer(film.lottie_animation_render(frame_num=n, width=cote, height=cote), np.uint8).reshape(cote, cote, 4)
    return skia.Image.fromarray(brut, colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


_scene = None


def scene():
    global _scene
    if _scene is None:
        formes = lettres()
        _scene = formes, distribue(max((place(formes, g) for g in range(GRAINES)), key=lambda p: sum(r * r for _, _, r, _ in p) + 900 * len(p)), 5)
    return _scene


def rend(n):
    return image(n / IPS, scene())[..., :3].tobytes()


if __name__ == "__main__":
    SORTIE.mkdir(parents=True, exist_ok=True)
    (FEUR / "envol.tgs").write_bytes(tgs(build("envol", cadre(envol()), 1)))
    instants = [float(a) for a in sys.argv[1:]]
    if instants:
        from PIL import Image

        print(len(scene()[1]), "personnages")
        for t in instants:
            Image.fromarray(image(t, scene())).convert("RGB").save(f"/tmp/foule-{t:g}.png")
        sys.exit()
    film = SORTIE / "mega-feur.mp4"
    ffmpeg = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(film)], stdin=subprocess.PIPE)
    with ProcessPoolExecutor() as equipe:
        for vue in equipe.map(rend, range(round(T * IPS)), chunksize=4):
            ffmpeg.stdin.write(vue)
    ffmpeg.stdin.close()
    ffmpeg.wait()
    from PIL import Image

    Image.fromarray(image(0, scene())).convert("RGB").save(SORTIE / "mega-feur.png")
    print(film, film.stat().st_size // 1024, "Ko")
