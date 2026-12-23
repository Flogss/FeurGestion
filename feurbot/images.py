"""Images de /profil et /top aux couleurs de la marque : noir, quadrillage, halos rouges, police Geist.

/profil est une carte à collectionner : les personnages attrapés s'y rassemblent autour de la photo, les autres attendent dans l'ombre.
Le fond est calculé une fois par taille puis réutilisé ; les images partent en JPEG.
"""

import io
import math
import os
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

from .univers import CREATIONS

NOIR, CARTE = (8, 5, 5), (24, 13, 14)
CLAIR, ROUGE, VIF, BORDEAUX = (255, 122, 122), (239, 68, 68), (220, 38, 38), (159, 18, 57)
BLANC, ROSE, GRIS = (247, 241, 241), (252, 165, 165), (163, 141, 142)
BLEU, OMBRE = (126, 163, 242), (44, 15, 21)  # QUOI ; un personnage qu'on n'a pas encore

ASSETS = Path(__file__).parent / "assets"
FONTS = {"black": [ASSETS / "Geist-Black.ttf"], "bold": [ASSETS / "Geist-Bold.ttf"]}
# Geist ne connaît que l'alphabet latin : pour les autres (cyrillique, arabe…), la police du système
OTHER_FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"]
MARGIN = 44


@dataclass
class Player:
    rank: int
    name: str
    value: str
    share: float  # 0 à 1, longueur de la barre
    avatar: bytes | None = None


@dataclass(frozen=True)
class Tile:
    value: str
    label: str
    face: str  # le personnage dessiné dans le coin
    rank: int | None = None


@dataclass(frozen=True)
class Card:
    """Tout ce que montre /profil. Deux cartes égales font la même image : elle n'est dessinée qu'une fois."""

    name: str
    title: str
    points: str
    progress: float  # vers le titre suivant, de 0 à 1
    caption: str
    quoi: int
    feur: int
    tiles: tuple[Tile, ...]
    days: tuple[int, ...]  # messages par jour, d'il y a un mois à aujourd'hui
    activity: str
    place: str
    crowd: tuple[str, ...]  # ses personnages, les plus beaux d'abord
    badges: tuple[str, ...]  # le personnage de chaque succès, les plus beaux d'abord
    goals: int  # succès possibles
    crowned: bool = False


# --- Texte ---


@lru_cache(maxsize=64)
def _font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    for path in FONTS.get(weight, OTHER_FONTS):
        if os.path.exists(path):
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size)


@lru_cache(maxsize=8192)
def _drawable(char: str, weight: str) -> bool:
    """La police a-t-elle un vrai dessin pour ce caractère (et pas le carré « inconnu ») ?"""

    def glyph(c: str) -> bytes:
        canvas = Image.new("L", (64, 64))
        ImageDraw.Draw(canvas).text((8, 8), c, font=_font(weight, 30), fill=255)
        return canvas.tobytes()

    return char.isspace() or glyph(char) != glyph("\U0010fffd")


def _replacement(char: str) -> str:
    """Lettres stylisées (ᴘᴇᴛɪᴛᴇꜱ ᴄᴀᴘɪᴛᴀʟᴇꜱ, 𝐠𝐫𝐚𝐬…) -> lettre normale quand la police ne les connaît pas."""
    if _drawable(char, "black"):
        return char
    plain = unicodedata.normalize("NFKD", char)
    if plain != char and all(_drawable(c, "black") for c in plain):
        return plain
    name = unicodedata.name(char, "")
    letter = name.split()[-1] if "SMALL CAPITAL" in name or "LETTER" in name else ""
    if len(letter) == 1 and letter.isalpha() and ("CAPITAL" in name or "LATIN" in name):
        return letter
    return char if _drawable(char, "other") else ""


def clean_name(name: str) -> str:
    """Retire les emojis et symboles que les polices ne savent pas dessiner (sinon : des carrés), et les ratures (F̶l̶o̶)."""
    kept = [
        _replacement(char) for char in unicodedata.normalize("NFC", name)
        if char not in "\u200d\ufe0f" and unicodedata.category(char) not in ("So", "Sk", "Cs", "Co", "Cn", "Cf", "Mn", "Me")
    ]
    return " ".join("".join(kept).split()) or "Anonyme"


def _text(draw: ImageDraw.ImageDraw, xy, text: str, size: int, fill=BLANC, anchor="ls", weight="black", width: float = 0) -> float:
    """Écrit `text`, coupé avec « … » au-delà de `width`. Retourne sa largeur."""
    if not all(_drawable(char, weight) for char in text):
        weight = "other"
    font = _font(weight, size)
    if width and draw.textlength(text, font=font) > width:
        while text and draw.textlength(text + "…", font=font) > width:
            text = text[:-1]
        text = text.rstrip() + "…"
    draw.text(xy, text, font=font, fill=fill, anchor=anchor)
    return draw.textlength(text, font=font)


def _fit(text: str, size: int, width: float) -> int:
    """La taille qui fait tenir ce texte dans `width`, sans descendre sous les deux tiers."""
    low = size * 2 // 3
    while size > low and _font("black", size).getlength(text) > width:
        size -= 2
    return size


# --- Formes ---


@lru_cache(maxsize=32)
def _gradient(size: tuple[int, int], start=ROUGE, end=BORDEAUX, vertical: bool = False) -> Image.Image:
    """Le dégradé de la marque, à 135° (ou de haut en bas)."""
    down = Image.linear_gradient("L")
    ramp = down if vertical else Image.blend(down, down.transpose(Image.Transpose.TRANSPOSE), 0.5)
    return ImageOps.colorize(ramp.resize(size, Image.Resampling.BILINEAR), start, end)


@lru_cache(maxsize=64)
def _mask(size: tuple[int, int], radius: int) -> Image.Image:
    """Rectangle arrondi (ou rond) aux bords lisses."""
    big = Image.new("L", (size[0] * 4, size[1] * 4))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, big.width - 1, big.height - 1), radius * 4, fill=255)
    return big.resize(size, Image.Resampling.LANCZOS)


def _shape(image: Image.Image, box, radius: int, fill) -> None:
    """Pose un rectangle arrondi rempli d'une couleur, ou du dégradé si `fill` est None."""
    x0, y0, x1, y1 = (round(v) for v in box)
    size = (x1 - x0, y1 - y0)
    if min(size) > 0:
        image.paste(fill or _gradient(size), (x0, y0, x1, y1), _mask(size, min(radius, min(size) // 2)))


def _panel(image: Image.Image, box, radius: int = 24, edge=(58, 28, 31)) -> None:
    x0, y0, x1, y1 = box
    _shape(image, box, radius, edge)
    _shape(image, (x0 + 2, y0 + 2, x1 - 2, y1 - 2), radius - 2, CARTE)


def _halo(image: Image.Image, center, radius: int, color, strength: float) -> None:
    glow = ImageChops.invert(Image.radial_gradient("L")).resize((radius * 2, radius * 2), Image.Resampling.BICUBIC)
    image.paste(color, (center[0] - radius, center[1] - radius), glow.point(lambda v: int(max(0, v - 74) / 181 * 255 * strength)))


@lru_cache(maxsize=12)
def _background(size: tuple[int, int]) -> Image.Image:
    width, height = size
    image = Image.new("RGB", size, NOIR)
    _halo(image, (width // 2, -60), int(width * 0.62), VIF, 0.42)
    _halo(image, (width - 40, height), int(width * 0.5), BORDEAUX, 0.32)
    grid = Image.new("L", size)
    draw = ImageDraw.Draw(grid)
    for x in range(0, width, 50):
        draw.line((x, 0, x, height), fill=9)
    for y in range(0, height, 50):
        draw.line((0, y, width, y), fill=9)
    image.paste(BLANC, mask=grid)
    return image


def _brand_text(image: Image.Image, xy, text: str, size: int) -> None:
    """Gros titre : reflet clair en haut des lettres, rouge vif en bas."""
    font = _font("black", size)
    x0, y0, x1, y1 = font.getbbox(text, anchor="ls")
    mask = Image.new("L", (x1 - x0, y1 - y0))
    ImageDraw.Draw(mask).text((-x0, -y0), text, font=font, fill=255, anchor="ls")
    image.paste(_gradient(mask.size, CLAIR, VIF, vertical=True), (xy[0] + x0, xy[1] + y0), mask)


def _avatar(image: Image.Image, data: bytes | None, name: str, center, size: int, ring: int = 4) -> None:
    x, y = round(center[0] - size / 2), round(center[1] - size / 2)
    _shape(image, (x - ring, y - ring, x + size + ring, y + size + ring), size, None)
    if data:
        try:
            photo = Image.open(io.BytesIO(data)).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
            image.paste(photo, (x, y), _mask((size, size), size // 2))
            return
        except OSError:
            pass
    _shape(image, (x, y, x + size, y + size), size, (58, 12, 20))
    name = clean_name(name)
    letter = next((char for char in name if char.isalnum()), name[0])
    _text(ImageDraw.Draw(image), center, letter.upper()[0], int(size * 0.46), ROSE, "mm")


def _bar(image: Image.Image, box, share: float, back=(52, 26, 29), fill=None) -> None:
    x0, y0, x1, y1 = box
    radius = round((y1 - y0) / 2)
    _shape(image, box, radius, back)
    if share > 0:
        _shape(image, (x0, y0, x0 + max(y1 - y0, (x1 - x0) * min(share, 1)), y1), radius, fill)


def _jpeg(image: Image.Image) -> bytes:
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90, subsampling=0)
    return out.getvalue()


# --- /top ---


def render_board(title: str, subtitle: str, players: list[Player], face: str) -> bytes:
    """Un classement : le premier de la page en grand sur le dégradé s'il est n°1, les autres en lignes. `face` est assis dessus."""
    width, top, gap = 900, 176, 12
    heights = [124 if player.rank == 1 else 82 for player in players]
    image = _background((width, top + sum(heights) + gap * (len(players) - 1) + MARGIN)).copy()
    draw = ImageDraw.Draw(image)
    _brand_text(image, (MARGIN, 104), title, _fit(title, 68, width - 2 * MARGIN - 180))
    _text(draw, (MARGIN + 2, 142), subtitle, 24, GRIS, weight="bold")

    y = top
    for player, height in zip(players, heights):
        first, middle = player.rank == 1, y + height / 2
        box = (MARGIN, y, width - MARGIN, y + height)
        if first:
            _shape(image, box, 28, None)
        else:
            _panel(image, box, 22, (120, 32, 40) if player.rank <= 3 else (52, 26, 29))
        _text(draw, (MARGIN + 46, middle), str(player.rank), 46 if first else 30, BLANC if player.rank <= 3 else GRIS, "mm")
        size = 84 if first else 54
        _avatar(image, player.avatar, player.name, (MARGIN + 92 + size / 2, middle), size, 4 if first else 3)
        left = MARGIN + 92 + size + 24
        value = draw.textlength(player.value, font=_font("black", 52 if first else 34))
        room = width - MARGIN - 30 - value - 24 - left
        name_size = 40 if first else 29
        _text(draw, (left, middle - (2 if first else 0)), clean_name(player.name), name_size, BLANC, "ls", "bold", room)
        bar = middle + (20 if first else 14)
        thick = 10 if first else 7
        _bar(image, (left, bar, left + room, bar + thick), player.share, (190, 40, 62) if first else (52, 26, 29), BLANC if first else None)
        _text(draw, (width - MARGIN - 30, middle), player.value, 52 if first else 34, BLANC, "rm")
        y += height + gap
    _put(image, face, 150, width - MARGIN - 172, top - 144)
    return _jpeg(image)


# --- /profil ---

CELL, COLUMNS = 208, 7  # la planche de tools/atelier/vignettes.py
FACES = [name for name in CREATIONS if not name.startswith("mega")]  # dans l'ordre de ses cases
DORE = ((255, 224, 130), (196, 96, 22))
FRAMES = {  # le cadre s'embellit avec le titre
    "Curieux": ((130, 52, 62), (90, 34, 44)), "Habitué": ((190, 44, 80), BORDEAUX), "Bavard": (ROUGE, BORDEAUX), "Pilier": (CLAIR, VIF),
    "Légende": DORE, "Feur Suprême": DORE,
}
PLAIN = ((92, 66, 68), (58, 40, 42))
GROUND = (17, 8, 9)
WIDTH, HEIGHT, STAGE = 800, 1212, 420
# Où se tient la foule autour de la photo : (milieu, sol, taille), du premier rang au fond de la salle
SPOTS = [
    (262, 426, 150), (538, 426, 150), (116, 426, 164), (684, 426, 164), (206, 300, 122), (594, 300, 122), (76, 300, 126), (724, 300, 126),
    (242, 188, 98), (558, 188, 98), (142, 188, 98), (658, 188, 98), (46, 190, 98), (754, 190, 98),
    (292, 100, 76), (508, 100, 76), (206, 100, 78), (594, 100, 78), (118, 102, 78), (682, 102, 78),
]
MEDALS = 8


@lru_cache(maxsize=1)
def _sheet() -> Image.Image:
    return Image.open(ASSETS / "personnages.webp").convert("RGBA")


@lru_cache(maxsize=128)
def _face(name: str, size: int, caught: bool = True) -> Image.Image:
    """Un personnage, ou seulement son ombre."""
    y, x = divmod(FACES.index(name), COLUMNS)
    face = _sheet().crop((x * CELL, y * CELL, (x + 1) * CELL, (y + 1) * CELL)).resize((size, size), Image.Resampling.LANCZOS)
    if not caught:
        shadow = Image.new("RGBA", face.size, OMBRE)
        shadow.putalpha(face.getchannel("A"))
        return shadow
    return face


def _put(image: Image.Image, name: str, size: int, x: float, y: float, caught: bool = True) -> None:
    face = _face(name, size, caught)
    image.paste(face, (round(x), round(y)), face)


@lru_cache(maxsize=2)
def _scene(grand: bool) -> Image.Image:
    """Le décor derrière la foule : des rayons, un halo, et le sol qui se perd dans le noir."""
    scene = ImageOps.colorize(Image.linear_gradient("L").resize((WIDTH, STAGE)), (92, 14, 32), GROUND)
    rays = Image.new("L", (WIDTH * 2, STAGE * 2))
    draw = ImageDraw.Draw(rays)
    for turn in range(0, 360, 18):
        tips = [(WIDTH + 2000 * math.cos(math.radians(turn + side)), STAGE + 2000 * math.sin(math.radians(turn + side))) for side in (2, 10)]
        draw.polygon([(WIDTH, STAGE), *tips], fill=26 if grand else 14)
    scene.paste(CLAIR, mask=rays.resize((WIDTH, STAGE), Image.Resampling.LANCZOS))
    _halo(scene, (WIDTH // 2, STAGE // 2 + 16), 330, VIF, 0.85 if grand else 0.55)
    scene.paste(GROUND, (0, STAGE - 150), Image.linear_gradient("L").resize((WIDTH, 150)))
    return scene


@lru_cache(maxsize=1)
def _crown() -> Image.Image:
    points = [(8, 26), (36, 52), (64, 10), (92, 52), (120, 26), (108, 92), (20, 92)]
    big = Image.new("RGBA", (512, 416))
    draw = ImageDraw.Draw(big)
    outline = [(x * 4, y * 4) for x, y in points]
    draw.polygon(outline, fill=(48, 14, 6))
    draw.line([*outline, *outline[:2]], fill=(48, 14, 6), width=36, joint="curve")
    gold = Image.new("L", big.size)
    ImageDraw.Draw(gold).polygon(outline, fill=255)
    for x, y in (points[0], points[2], points[4]):
        draw.ellipse((x * 4 - 34, y * 4 - 34, x * 4 + 34, y * 4 + 34), fill=(48, 14, 6))
        ImageDraw.Draw(gold).ellipse((x * 4 - 20, y * 4 - 20, x * 4 + 20, y * 4 + 20), fill=255)
    big.paste(_gradient(big.size, *DORE, vertical=True), (0, 0), gold)
    for x in (40, 64, 88):
        draw.ellipse((x * 4 - 16, 296, x * 4 + 16, 328), fill=(200, 30, 60))
    return big.resize((128, 104), Image.Resampling.LANCZOS)


def _versus(image: Image.Image, box, quoi: int, feur: int) -> None:
    """QUOI contre FEUR : les fois où cette personne s'est fait avoir, face à celles où elle a eu quelqu'un."""
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(image)
    _panel(image, box, 28)
    _put(image, "quoi", 112, x0 + 10, y0 + 8)
    _put(image, "feur", 112, x1 - 122, y0 + 8)
    left, right, line = x0 + 136, x1 - 136, y0 + 58
    end = _text(draw, (left, line), str(quoi), 50, BLEU)
    _text(draw, (left + end + 10, line), "quoi", 27, GRIS, weight="bold")
    end = _text(draw, (right, line), str(feur), 50, CLAIR, "rs")
    _text(draw, (right - end - 10, line), "feur", 27, GRIS, "rs", "bold")
    _shape(image, (left, y0 + 78, right, y0 + 96), 9, (52, 26, 29))
    cut = left + (right - left) * quoi / max(quoi + feur, 1)
    if quoi:
        _shape(image, (left, y0 + 78, max(left + 18, cut - 3 if feur else cut), y0 + 96), 9, BLEU)
    if feur:
        _shape(image, (min(right - 18, cut + 3 if quoi else cut), y0 + 78, right, y0 + 96), 9, None)


def _strip(image: Image.Image, x0: float, x1: float, floor: float, days: tuple[int, ...]) -> None:
    """Une barre par jour, d'autant plus haute et plus vive que la personne a parlé."""
    step, most = (x1 - x0 + 6) / len(days), max(max(days), 1)
    for index, count in enumerate(days):
        x, force = x0 + index * step, (count / most) ** 0.6
        color = tuple(round(low + (high - low) * force) for low, high in zip((120, 24, 40), (255, 96, 96))) if count else (52, 26, 29)
        _shape(image, (x, floor - (12 + 48 * force if count else 8), x + step - 6, floor), 6, color)


def render_profile(card: Card, avatar: bytes | None = None) -> bytes:
    image = Image.new("RGB", (WIDTH, HEIGHT), NOIR)
    edge, inner = 14, 21
    grand = card.crowned or card.title in ("Légende", "Feur Suprême")
    size = (WIDTH - 2 * edge, HEIGHT - 2 * edge)
    image.paste(_gradient(size, *(DORE if card.crowned else FRAMES.get(card.title, PLAIN))), (edge, edge), _mask(size, 46))

    body = Image.new("RGB", (WIDTH, HEIGHT), GROUND)
    _halo(body, (WIDTH // 2, HEIGHT + 40), 560, BORDEAUX, 0.45)
    body.paste(_scene(grand), (0, inner))
    caught = card.crowd[: len(SPOTS)]
    cast = [*caught, *(name for name in FACES if name not in card.crowd)]
    for index, (x, floor, tall) in reversed(list(enumerate(SPOTS))):  # le fond de la salle d'abord
        _put(body, cast[index], tall, x - tall / 2, floor + 14 - tall, index < len(caught))
    size = (WIDTH - 2 * inner, HEIGHT - 2 * inner)
    image.paste(body.crop((inner, inner, WIDTH - inner, HEIGHT - inner)), (inner, inner), _mask(size, 40))

    draw, middle, left, right = ImageDraw.Draw(image), WIDTH / 2, 48, WIDTH - 48
    _avatar(image, avatar, card.name, (middle, 236), 232, 8)
    if card.crowned:
        image.paste(_crown(), (WIDTH // 2 - 64, 32), _crown())
    name = clean_name(card.name)
    _text(draw, (middle, 484), name, _fit(name, 66, 700), BLANC, "ms", width=700)
    pill = _font("black", 28).getlength(card.title.upper()) + 48
    x = middle - (pill + 18 + _font("black", 28).getlength(card.points)) / 2
    _shape(image, (x, 506, x + pill, 554), 24, None)
    _text(draw, (x + pill / 2, 531), card.title.upper(), 28, BLANC, "mm")
    _text(draw, (x + pill + 18, 531), card.points, 28, ROSE, "lm")
    _bar(image, (150, 576, 650, 588), card.progress)
    _text(draw, (middle, 622), card.caption, 25, GRIS, "ms", "bold")

    _versus(image, (left, 646, right, 774), card.quoi, card.feur)
    gap = 14
    wide = (right - left - gap * (len(card.tiles) - 1)) / len(card.tiles)
    for index, tile in enumerate(card.tiles):
        x = left + index * (wide + gap)
        _panel(image, (x, 790, x + wide, 914), 26)
        _put(image, tile.face, 62, x + wide - 72, 800)
        _text(draw, (x + 22, 856), tile.value, _fit(tile.value, 48, wide - 98), BLANC, width=wide - 98)
        end = _text(draw, (x + 22, 892), tile.label, 25, GRIS, weight="bold", width=wide - 40)
        if tile.rank:
            _text(draw, (x + 32 + end, 892), f"n° {tile.rank}", 25, ROUGE, weight="bold")

    _strip(image, left, right, 994, card.days)
    _text(draw, (left, 1030), card.activity, 25, GRIS, weight="bold")
    _text(draw, (right, 1030), card.place, 25, ROUGE, "rs", "bold")
    for index in range(MEDALS):
        x, won = left + index * (right - left - 72) / (MEDALS - 1), index < len(card.badges)
        _shape(image, (x, 1048, x + 72, 1120), 36, (120, 32, 40) if won else (40, 20, 23))
        _shape(image, (x + 3, 1051, x + 69, 1117), 33, (44, 18, 22) if won else (22, 11, 13))
        if won:
            _put(image, card.badges[index], 54, x + 9, 1057)
    _text(draw, (left, 1154), f"{len(card.badges)} succès sur {card.goals}", 25, GRIS, weight="bold")
    _text(draw, (right, 1154), f"{len(card.crowd)} personnage{'s' if len(card.crowd) > 1 else ''} sur {len(FACES)}", 25, GRIS, "rs", "bold")
    return _jpeg(image)
