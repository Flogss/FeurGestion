"""Images de /profil et /top aux couleurs de la marque : noir, quadrillage, halos rouges, police Geist.

Le fond est calculé une fois par taille puis réutilisé ; les images partent en JPEG.
"""

import io
import os
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

NOIR, CARTE = (8, 5, 5), (24, 13, 14)
CLAIR, ROUGE, VIF, BORDEAUX = (255, 122, 122), (239, 68, 68), (220, 38, 38), (159, 18, 57)
BLANC, ROSE, GRIS = (247, 241, 241), (252, 165, 165), (163, 141, 142)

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


@dataclass
class Stat:
    value: str
    label: str
    rank: int | None = None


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


# --- Les deux images ---


def render_board(title: str, subtitle: str, players: list[Player]) -> bytes:
    """Un classement : le premier de la page en grand sur le dégradé s'il est n°1, les autres en lignes."""
    width, top, gap = 900, 176, 12
    heights = [124 if player.rank == 1 else 82 for player in players]
    image = _background((width, top + sum(heights) + gap * (len(players) - 1) + MARGIN)).copy()
    draw = ImageDraw.Draw(image)
    _brand_text(image, (MARGIN, 104), title, 68)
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
    return _jpeg(image)


def render_profile(
    name: str, title: str, progress: float, caption: str, stats: list[Stat], avatar: bytes | None = None
) -> bytes:
    width, height = 1000, 520
    image = _background((width, height)).copy()
    draw = ImageDraw.Draw(image)
    _avatar(image, avatar, name, (MARGIN + 112, 160), 212, 7)

    left, right = MARGIN + 268, width - MARGIN
    _text(draw, (left, 116), clean_name(name), 60, BLANC, width=right - left)
    label = title.upper()
    pill = draw.textlength(label, font=_font("black", 26)) + 44
    _shape(image, (left, 142, left + pill, 188), 23, None)
    _text(draw, (left + pill / 2, 166), label, 26, BLANC, "mm")
    _bar(image, (left, 218, right, 234), progress)
    _text(draw, (left, 266), caption, 23, GRIS, weight="bold")

    gap = 18
    box_width = (width - 2 * MARGIN - gap * (len(stats) - 1)) / len(stats)
    for index, stat in enumerate(stats):
        x = MARGIN + index * (box_width + gap)
        _panel(image, (x, 320, x + box_width, height - MARGIN))
        _text(draw, (x + 28, 394), stat.value, 58, BLANC, width=box_width - 56)
        end = _text(draw, (x + 28, 438), stat.label, 23, GRIS, weight="bold")
        if stat.rank:
            _text(draw, (x + 28 + end + 12, 438), f"n° {stat.rank}", 23, ROUGE, weight="bold")
    return _jpeg(image)
