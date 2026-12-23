"""Fabrique les emojis FeurBot aux couleurs de la marque, puis les publie sur Telegram.

    .venv/bin/pip install fonttools
    .venv/bin/python tools/emoji_pack.py              # dessine tout dans build/emoji/ (+ planche.png à regarder)
    BOT_TOKEN=... ADMIN_IDS=... .venv/bin/python tools/emoji_pack.py --publier

Deux packs : les icônes du bot (pavé rouge, icône blanche) et le grand FEUR, 24 tuiles à coller sur 3 lignes de 8.
Icônes : Lucide (licence ISC, voir lucide-LICENSE). Police : Geist (licence OFL).
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "emoji"
IDS = ROOT / "feurbot" / "assets" / "emoji.json"
FONT = str(ROOT / "feurbot" / "assets" / "Geist-Black.ttf")

NOIR, BLANC = (8, 5, 5), (247, 241, 241)
ROUGE_CLAIR, ROUGE, ROUGE_VIF, BORDEAUX = (255, 122, 122), (239, 68, 68), (220, 38, 38), (159, 18, 57)
TILE, SS = 100, 8  # emoji Telegram : 100 × 100, dessiné 8 fois plus grand puis réduit
COLS, ROWS = 8, 3  # 8 = largeur du clavier d'emojis : le mot y apparaît déjà assemblé


def diagonal(size, *stops):
    """Dégradé à 135° (haut gauche -> bas droite)."""
    vertical = Image.linear_gradient("L").resize(size)
    horizontal = Image.linear_gradient("L").rotate(90).resize(size)
    return ImageOps.colorize(Image.blend(vertical, horizontal, 0.5), *stops)


def rounded(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def _points(path):
    """Tracé SVG -> lignes brisées (les courbes sont découpées en 24 petits segments)."""
    pen, lines = RecordingPen(), []
    parse_path(path, pen)
    for op, args in pen.value:
        if op == "moveTo":
            lines.append([args[0]])
        elif op == "lineTo":
            lines[-1].append(args[0])
        elif op in ("curveTo", "qCurveTo"):
            p = [lines[-1][-1], *args]
            for i in range(1, 25):
                t, q = i / 24, p
                while len(q) > 1:
                    q = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(q, q[1:])]
                lines[-1].append(q[0])
        elif op == "closePath":
            lines[-1].append(lines[-1][0])
    return lines


def _shape(kind, a):
    """Formes simples de Lucide -> tracé SVG."""
    n = {k: float(v) for k, v in a.items() if k != "d"}
    if kind == "path":
        return a["d"]
    if kind == "line":
        return f"M{n['x1']} {n['y1']}L{n['x2']} {n['y2']}"
    if kind == "circle":
        x, y, r = n["cx"], n["cy"], n["r"]
        return f"M{x - r} {y}A{r} {r} 0 1 0 {x + r} {y}A{r} {r} 0 1 0 {x - r} {y}Z"
    x, y, w, h, r = n["x"], n["y"], n["width"], n["height"], n.get("rx", n.get("ry", 0))
    return (f"M{x + r} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}A{r} {r} 0 0 1 {x + w - r} {y + h}"
            f"H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z")


def pave():
    """Le pavé de la marque : dégradé rouge, léger reflet en haut."""
    side = TILE * SS
    tile = diagonal((side, side), ROUGE, BORDEAUX).convert("RGBA")
    light = Image.new("L", (side, side), 0)
    light.paste(ImageOps.invert(Image.linear_gradient("L").resize((side, side // 2))).point(lambda v: v * 46 // 255), (0, 0))
    tile.paste(Image.new("RGBA", tile.size, (*BLANC, 255)), (0, 0), light)
    tile.putalpha(rounded((side, side), side * 0.26))
    return tile


def icon(node):
    tile, side = pave(), TILE * SS
    scale, shift, width = side * 0.66 / 24, side * 0.17, side * 0.66 / 24 * 2.3
    draw = ImageDraw.Draw(tile)
    for kind, attrs in node:
        for line in _points(_shape(kind, attrs)):
            pts = [(x * scale + shift, y * scale + shift) for x, y in line]
            draw.line(pts, fill=BLANC, width=round(width))
            for x, y in pts:
                draw.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=BLANC)
    return tile.resize((TILE, TILE), Image.LANCZOS)


def texte(text, width, height):
    """Le texte en Geist Black, agrandi pour remplir la boîte (masque)."""
    font = ImageFont.truetype(FONT, 1000)
    box = font.getbbox(text)
    mask = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
    ImageDraw.Draw(mask).text((-box[0], -box[1]), text, font=font, fill=255)
    ratio = min(width / mask.width, height / mask.height)
    return mask.resize((round(mask.width * ratio), round(mask.height * ratio)), Image.LANCZOS)


def pastille(*lines):
    """Pavé rouge avec un texte blanc (FE / UR, ou un numéro)."""
    tile, side = pave(), TILE * SS
    masks = [texte(line, side * 0.74, side * (0.36 if len(lines) > 1 else 0.56)) for line in lines]
    gap = side * 0.06
    y = (side - sum(m.height for m in masks) - gap * (len(masks) - 1)) / 2
    for mask in masks:
        tile.paste(Image.new("RGBA", mask.size, (*BLANC, 255)), (round((side - mask.width) / 2), round(y)), mask)
        y += mask.height + gap
    return tile.resize((TILE, TILE), Image.LANCZOS)


def halo(size, center, radius, color, alpha):
    """Lueur ronde qui s'éteint en douceur (sans bord visible)."""
    glow = ImageOps.invert(Image.radial_gradient("L")).point(lambda v: round(255 * alpha * (v / 255) ** 2))
    mask = Image.new("L", size, 0)
    mask.paste(glow.resize((radius * 2, radius * 2), Image.BICUBIC), (center[0] - radius, center[1] - radius))
    layer = Image.new("RGBA", size, (*color, 255))
    layer.putalpha(mask)
    return layer


def panneau(cols, rows, mots, marge):
    """Fond de la marque (noir, quadrillage, halos) et le mot en géant, prêt à découper en tuiles."""
    k = 4
    size = (cols * TILE * k, rows * TILE * k)
    image = Image.new("RGBA", size, (*NOIR, 255))
    grid = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(grid)
    for x in range(0, size[0], 25 * k):
        draw.line((x, 0, x, size[1]), fill=(255, 255, 255, 14), width=k // 2)
    for y in range(0, size[1], 25 * k):
        draw.line((0, y, size[0], y), fill=(255, 255, 255, 14), width=k // 2)
    image.alpha_composite(grid)
    image.alpha_composite(halo(size, (size[0] // 3, 0), round(size[0] * 0.62), ROUGE_VIF, 0.42))
    image.alpha_composite(halo(size, (size[0], size[1]), round(size[0] * 0.62), BORDEAUX, 0.42))

    layer = Image.new("L", size, 0)
    if len(mots) == 1:
        mask = texte(mots[0], size[0] - 2 * marge * k, size[1] - 2 * marge * k)
        layer.paste(mask, ((size[0] - mask.width) // 2, (size[1] - mask.height) // 2))
    else:  # une lettre bien centrée par tuile
        for i, mot in enumerate(mots):
            mask = texte(mot, (TILE - 2 * marge) * k, (TILE - 2 * marge) * k)
            layer.paste(mask, (round((i + 0.5) * TILE * k - mask.width / 2), (size[1] - mask.height) // 2))
    glow = Image.new("RGBA", size, (*ROUGE_VIF, 255))
    glow.putalpha(layer.filter(ImageFilter.GaussianBlur(9 * k)).point(lambda v: v * 150 // 255))
    image.alpha_composite(glow)

    _, top, _, bottom = layer.getbbox()
    fill = Image.new("RGB", size, BORDEAUX)
    ramp = Image.linear_gradient("L").resize((size[0], bottom - top))
    fill.paste(ImageOps.colorize(ramp, ROUGE_CLAIR, BORDEAUX, mid=ROUGE, midpoint=95), (0, top))
    letters = fill.convert("RGBA")
    letters.putalpha(layer)
    image.alpha_composite(letters)
    edge = ImageChops.subtract(layer, ImageChops.offset(layer, 0, k))  # fin reflet sur le haut des lettres
    shine = Image.new("RGBA", size, (*BLANC, 255))
    shine.putalpha(edge.point(lambda v: v * 150 // 255))
    image.alpha_composite(shine)
    image.putalpha(rounded(size, 26 * k))
    return image.resize((cols * TILE, rows * TILE), Image.LANCZOS)


def tuiles(image):
    return [image.crop((x, y, x + TILE, y + TILE)) for y in range(0, image.height, TILE) for x in range(0, image.width, TILE)]


def dessiner():
    """[(pack, emoji de repli, mot-clé, image)] dans l'ordre d'envoi."""
    icons = json.loads((ROOT / "tools" / "lucide.json").read_text())
    items = [("icones", "🤡", "feur", pastille("FE", "UR"))]
    items += [("icones", emoji, i["name"], icon(i["node"])) for emoji, i in icons.items()]
    items += [("icones", e, f"numero {n}", pastille(n)) for e, n in (("🥇", "1"), ("🥈", "2"), ("🥉", "3"))]
    items += [("icones", "🟥", f"feur {c}", t) for c, t in zip("FEUR", tuiles(panneau(4, 1, "FEUR", 8)))]
    grand = panneau(COLS, ROWS, ["FEUR"], 34)
    items += [("grand", "🟥", f"feur {n // COLS + 1}-{n % COLS + 1}", t) for n, t in enumerate(tuiles(grand))]
    return items, grand


def planche(items, grand):
    """Tout sur une image : taille réelle, petite taille sur fond sombre et clair, et les mots assemblés."""
    icones = [i for i in items if i[0] == "icones"]
    sheet = Image.new("RGB", (1300, 1120), (24, 34, 45))
    ImageDraw.Draw(sheet).rectangle((650, 660, 1300, 790), fill=(255, 255, 255))
    for n, (_, _, _, image) in enumerate(icones[:-4]):
        x, y = n % 12, n // 12
        sheet.paste(image, (20 + x * 106, 20 + y * 106), image)
        small = image.resize((26, 26), Image.LANCZOS)
        for ox in (20, 670):
            sheet.paste(small, (ox + n % 20 * 31, 672 + n // 20 * 34), small)
    for n, (_, _, _, image) in enumerate(icones[-4:]):
        sheet.paste(image, (860 + n * 100, 820), image)
    for n, tile in enumerate(tuiles(grand)):  # avec l'interligne réel de Telegram
        sheet.paste(tile, (20 + n % COLS * 100, 800 + n // COLS * 103), tile)
    return sheet


async def publier(items):
    from aiogram import Bot
    from aiogram.types import BufferedInputFile, InputSticker
    import io

    owner = int(os.environ["ADMIN_IDS"].split(",")[0])
    async with Bot(os.environ["BOT_TOKEN"]) as bot:
        suffix = f"_by_{(await bot.me()).username}"
        ids = {}
        for pack, name, title in (("icones", f"feurbot{suffix}", "FeurBot"), ("grand", f"grandfeur{suffix}", "Le grand FEUR")):
            stickers = []
            for _, emoji, keyword, image in (i for i in items if i[0] == pack):
                data = io.BytesIO()
                image.save(data, "PNG", optimize=True)
                stickers.append(InputSticker(sticker=BufferedInputFile(data.getvalue(), "emoji.png"), format="static",
                                             emoji_list=[emoji], keywords=keyword.split()))
            await bot.create_new_sticker_set(owner, name, title, stickers[:50], sticker_type="custom_emoji")
            for sticker in stickers[50:]:
                await bot.add_sticker_to_set(owner, name, sticker)
            ids[pack] = [s.custom_emoji_id for s in (await bot.get_sticker_set(name)).stickers]
            print(f"https://t.me/addemoji/{name} : {len(ids[pack])} emojis")
    names = [emoji for pack, emoji, _, _ in items if pack == "icones"]
    IDS.write_text(json.dumps({
        "icones": dict(zip(names[:-4], ids["icones"][:-4])),
        "lettres": ids["icones"][-4:],
        "grand": [ids["grand"][r * COLS:(r + 1) * COLS] for r in range(ROWS)],
    }, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    emojis, mosaic = dessiner()
    OUT.mkdir(parents=True, exist_ok=True)
    for number, (kind, _, label, picture) in enumerate(emojis):
        picture.save(OUT / f"{number:02}-{kind}-{label.replace(' ', '-')}.png")
    planche(emojis, mosaic).save(OUT / "planche.png")
    print(len(emojis), "emojis dessinés dans", OUT.relative_to(ROOT))
    if "--publier" in sys.argv:
        asyncio.run(publier(emojis))
