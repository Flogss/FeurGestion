"""Petit moteur d'animation vectorielle : une scène écrite en Python devient un fichier .tgs de Telegram.

Une scène est un arbre de groupes (G) et de formes (P), du fond vers l'avant. Chaque réglage (position, taille,
rotation, contour, couleur...) est soit fixe, soit une fonction du temps t, de 0 à 1. Tout ce qui revient à sa
valeur de départ en t = 1 boucle parfaitement. À l'export, chaque mouvement est échantillonné à 60 images par
seconde, puis réduit aux seules images clés utiles.

Règles de Telegram (core.telegram.org/stickers) : 512 × 512, 3 s et 64 Ko au plus, 60 images par seconde, en boucle,
sans masque, image, texte, effet, répéteur ni contour en dégradé.
"""

import gzip
import json
import math
import re

import numpy as np

TAU = math.tau
KAPPA = 0.5523


# ---------------------------------------------------------------- Contours : (fermé, [[x, y, xi, yi, xo, yo], ...])


def D(d):
    """Contour écrit comme en SVG, coordonnées absolues : M, L, C, Z."""
    points, closed, cursor = [], False, 0
    tokens = re.findall(r"[MLCZ]|-?\d*\.?\d+", d)
    while cursor < len(tokens):
        order = tokens[cursor]
        cursor += 1
        if order == "Z":
            closed = True
            continue
        while cursor < len(tokens) and tokens[cursor] not in "MLCZ":
            count = 6 if order == "C" else 2
            v = [float(x) for x in tokens[cursor:cursor + count]]
            cursor += count
            if order == "C":
                points[-1][4:] = v[:2]
                points.append([v[4], v[5], v[2], v[3], v[4], v[5]])
            else:
                points.append([v[0], v[1]] * 3)
    if closed and len(points) > 1 and math.dist(points[0][:2], points[-1][:2]) < 0.01:
        points[0][2:4] = points.pop()[2:4]
    return closed, points


def coupe(a, b):
    """La partie de a qui se trouve dans b : une ombre qui ne dépasse jamais du corps, sans masque Telegram."""
    import skia

    def chemin(contour):
        points = contour[1]
        path = skia.Path()
        path.moveTo(*points[0][:2])
        for p, q in zip(points, points[1:] + points[:1]):
            path.cubicTo(p[4], p[5], q[2], q[3], q[0], q[1])
        path.close()
        return path

    d = ""
    for verbe, pts in skia.Op(chemin(a), chemin(b), skia.PathOp.kIntersect_PathOp):
        lettre = {skia.Path.kMove_Verb: "M", skia.Path.kLine_Verb: "L", skia.Path.kCubic_Verb: "C", skia.Path.kClose_Verb: "Z"}[verbe]
        d += lettre + " ".join(f"{p.x():.2f} {p.y():.2f}" for p in (pts[1:] if lettre in "LC" else pts if lettre == "M" else ()))
    return D(d)


def ell(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    kx, ky = rx * KAPPA, ry * KAPPA
    return True, [
        [cx, cy - ry, cx - kx, cy - ry, cx + kx, cy - ry], [cx + rx, cy, cx + rx, cy - ky, cx + rx, cy + ky],
        [cx, cy + ry, cx + kx, cy + ry, cx - kx, cy + ry], [cx - rx, cy, cx - rx, cy + ky, cx - rx, cy - ky],
    ]


def smooth(points, closed=True, tension=0.36, sharp=()):
    """Courbe souple qui passe par tous les points ; les numéros de `sharp` restent des pointes."""
    n, out = len(points), []
    for i, (x, y) in enumerate(points):
        before = points[(i - 1) % n] if closed or i else points[i]
        after = points[(i + 1) % n] if closed or i < n - 1 else points[i]
        if i in sharp:
            out.append([x, y, x, y, x, y])
            continue
        dx, dy = after[0] - before[0], after[1] - before[1]
        size = math.hypot(dx, dy) or 1
        a, b = math.dist((x, y), before) * tension / size, math.dist((x, y), after) * tension / size
        out.append([x, y, x - dx * a, y - dy * a, x + dx * b, y + dy * b])
    return closed, out


def capsule(x1, y1, x2, y2, r, r2=None):
    """Doigt, bâton, goutte : un trait épais aux bouts ronds, de rayon r puis r2."""
    r2 = r if r2 is None else r2
    angle = math.atan2(y2 - y1, x2 - x1)
    c, s, k = math.cos(angle), math.sin(angle), KAPPA

    def at(x, y, r, u, v):
        return x + r * (u * c - v * s), y + r * (u * s + v * c)

    pts = []
    for x, y, r_, arc in ((x1, y1, r, ((0, 1), (-1, 0), (0, -1))), (x2, y2, r2, ((0, -1), (1, 0), (0, 1)))):
        for i, (u, v) in enumerate(arc):
            tu, tv = (-v, u) if (u, v) != (0, 0) else (0, 0)
            p = at(x, y, r_, u, v)
            hin = at(x, y, r_, u - tu * k, v - tv * k) if i else p
            hout = at(x, y, r_, u + tu * k, v + tv * k) if i < 2 else p
            pts.append([*p, *hin, *hout])
    return True, pts


def warp(path, f):
    """Applique une déformation (x, y) → (x, y) à tout le contour."""
    closed, pts = path
    return closed, [[*f(p[0], p[1]), *f(p[2], p[3]), *f(p[4], p[5])] for p in pts]


def move(path, dx=0, dy=0, sx=1, sy=None, r=0):
    sy = sx if sy is None else sy
    c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
    return warp(path, lambda x, y: (dx + x * sx * c - y * sy * s, dy + x * sx * s + y * sy * c))


# ---------------------------------------------------------------- Mouvement


def osc(t, k=1, phase=0):
    return math.sin(TAU * (k * t + phase))


def ease(x, kind="io"):
    x = min(max(x, 0), 1)
    if kind == "io":
        return x * x * x * (x * (6 * x - 15) + 10)
    if kind == "in":
        return x * x * x
    if kind == "out":
        return 1 - (1 - x) ** 3
    if kind == "back":  # dépasse un peu, puis revient
        return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2
    if kind == "spring":  # rebondit autour de l'arrivée
        return 1 - math.exp(-6 * x) * math.cos(TAU * 1.6 * x) * (1 - x)
    if kind == "hold":
        return float(x >= 1)
    return x


def keys(t, *steps):
    """Images clés [(instant, valeur, transition)], en boucle. Valeur : nombre ou liste de nombres."""
    t %= 1
    steps = [(*s, "io")[:3] for s in steps]
    first, last = steps[0], steps[-1]
    around = [(last[0] - 1, *last[1:]), *steps, (first[0] + 1, *first[1:])]
    for (t0, a, _), (t1, b, kind) in zip(around, around[1:]):
        if t0 <= t < t1:
            x = ease((t - t0) / (t1 - t0), kind)
            if isinstance(a, (int, float)):
                return a + (b - a) * x
            return [u + (v - u) * x for u, v in zip(a, b)]
    return first[1]


def follow(f, seconds, freq=2.4, damp=0.3):
    """Ce qui est attaché à f et suit avec du retard et du rebond : cheveux, bourrelets, accessoires."""
    steps = max(int(seconds * 240), 60)
    target = [np.atleast_1d(np.asarray(f(i / steps), float)) for i in range(steps)]
    w, dt = TAU * freq, seconds / steps
    x, v = target[0].copy(), np.zeros_like(target[0])
    for turn in range(6):  # quelques tours à vide : le mouvement se met en régime et boucle
        track = []
        for goal in target:
            v += ((goal - x) * w * w - 2 * damp * w * v) * dt
            x = x + v * dt
            track.append(x.copy())

    def value(t):
        at = (t % 1) * steps
        i = int(at)
        r = track[i % steps] + (track[(i + 1) % steps] - track[i % steps]) * (at - i)
        return float(r[0]) if len(r) == 1 else [float(c) for c in r]

    return value


# ---------------------------------------------------------------- Couleurs


def rgb(color):
    return [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def mix(a, b, x):
    return "#" + "".join(f"{round(255 * (u + (v - u) * x)):02x}" for u, v in zip(rgb(a), rgb(b)))


class Grad:
    """Dégradé, droit de (x1, y1) à (x2, y2) ou rond (centre, puis un point du bord). Arrêts : (place, couleur[, opacité])."""

    def __init__(self, x1, y1, x2, y2, *stops, round_=False):
        if not round_:  # rlottie abîme les dégradés parfaitement droits sur certains processeurs : on les penche un peu
            x2, y2 = (x2 + abs(y2 - y1) * 0.03 if x1 == x2 else x2), (y2 + abs(x2 - x1) * 0.03 if y1 == y2 else y2)
        self.a, self.b, self.round = (x1, y1), (x2, y2), round_
        self.stops = [(*s, 1)[:3] for s in stops]

    def json(self):
        colors = [round(v, 3) for at, color, _ in self.stops for v in (at, *rgb(color))]
        if any(alpha < 1 for *_, alpha in self.stops):
            colors += [round(v, 3) for at, _, alpha in self.stops for v in (at, alpha)]
        return {
            "g": {"p": len(self.stops), "k": {"a": 0, "k": colors}}, "t": 2 if self.round else 1,
            "s": {"a": 0, "k": [num(v) for v in self.a]}, "e": {"a": 0, "k": [num(v) for v in self.b]},
            **({"h": {"a": 0, "k": 0}, "a": {"a": 0, "k": 0}} if self.round else {}),
        }


def vertical(y1, y2, *colors):
    return Grad(0, y1, 0, y2, *((i / (len(colors) - 1), c) for i, c in enumerate(colors)))


# ---------------------------------------------------------------- Arbre de la scène


class G:
    """Groupe : enfants du fond vers l'avant. p position, a point d'ancrage, s taille, r rotation (degrés), o opacité."""

    def __init__(self, *kids, p=(0, 0), a=(0, 0), s=1, r=0, o=1):
        self.kids, self.p, self.a, self.s, self.r, self.o = [k for k in kids if k], p, a, s, r, o


class P:
    """Une ou plusieurs formes peintes ensemble : le contour foncé ne passe qu'autour de l'ensemble."""

    def __init__(self, *shapes, fill=None, line=None, w=0, o=1, trim=None, butt=False, tol=0.9):
        self.shapes, self.fill, self.line, self.w, self.o, self.trim, self.butt, self.tol = shapes, fill, line, w, o, trim, butt, tol


def num(v, digits=1):
    v = round(float(v), digits)
    return int(v) if v == int(v) else v


def _thin(samples, tolerance):
    """Images clés à garder pour que la ligne droite entre deux clés ne s'écarte jamais de plus de `tolerance`."""
    keep, todo = {0, len(samples) - 1}, [(0, len(samples) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        x = (np.arange(a + 1, b) - a)[:, None] / (b - a)
        error = np.abs(samples[a + 1:b] - (samples[a] + (samples[b] - samples[a]) * x)).max(axis=1)
        worst = int(error.argmax())
        if error[worst] > tolerance:
            middle = a + 1 + worst
            keep.add(middle)
            todo += [(a, middle), (middle, b)]
    return sorted(keep)


class Export:
    def __init__(self, frames, start=0.0):
        self.frames, self.start = frames, start

    def _keyframes(self, samples, tolerance, encode, scalar):
        samples = np.asarray(samples, float)
        if np.abs(samples - samples[0]).max() <= tolerance / 2:
            return {"a": 0, "k": encode(samples[0], False)}
        handles = ({"i": {"x": 1, "y": 1}, "o": {"x": 0, "y": 0}} if scalar else
                   {"i": {"x": [1], "y": [1]}, "o": {"x": [0], "y": [0]}})
        kept = _thin(samples, tolerance)
        out = [{"t": i, "s": encode(samples[i], True), **handles} for i in kept[:-1]]
        return {"a": 1, "k": [*out, {"t": kept[-1], "s": encode(samples[kept[-1]], True)}]}

    def _times(self):
        return [((i / self.frames) + self.start) % 1 for i in range(self.frames)] + [self.start % 1]

    def value(self, v, tolerance, digits=1, factor=1, size=1):
        def flat(x):
            x = [x] * size if isinstance(x, (int, float)) else list(x)
            return [c * factor for c in x]

        def encode(row, keyframe):
            row = [num(c, digits) for c in row]
            return row if keyframe or len(row) > 1 else row[0]

        if not callable(v):
            return {"a": 0, "k": encode(flat(v), False)}
        return self._keyframes([flat(v(t)) for t in self._times()], tolerance, encode, False)

    def path(self, shape, tolerance):
        fixed = not callable(shape)
        closed, _ = shape if fixed else shape(0)
        digits = 1 if fixed else 0  # une forme qui bouge n'a pas besoin de dixièmes de pixel, et ça allège beaucoup

        def encode(row, keyframe):
            p = np.asarray(row).reshape(-1, 6)
            data = {
                "i": [[num(b - a, digits), num(d - c, digits)] for a, c, b, d in p[:, [0, 1, 2, 3]]],
                "o": [[num(b - a, digits), num(d - c, digits)] for a, c, b, d in p[:, [0, 1, 4, 5]]],
                "v": [[num(a, digits), num(b, digits)] for a, b in p[:, :2]], "c": closed,
            }
            return [data] if keyframe else data

        if fixed:
            return {"a": 0, "k": encode(np.ravel(shape[1]), False)}
        return self._keyframes([np.ravel(shape(t)[1]) for t in self._times()], tolerance, encode, True)

    def paint(self, node):
        """Le premier de la liste est au-dessus : le remplissage cache la moitié intérieure du contour."""
        out = []
        if node.fill is not None:
            if isinstance(node.fill, Grad):
                out.append({"ty": "gf", "o": self.value(node.o, 1, 0, 100), "r": 1, **node.fill.json()})
            else:
                out.append({"ty": "fl", "c": self.color(node.fill), "o": self.value(node.o, 1, 0, 100), "r": 1})
        if node.line is not None:
            out.append({"ty": "st", "c": self.color(node.line), "o": self.value(node.o, 1, 0, 100),
                        "w": self.value(node.w, 0.3), "lc": 1 if node.butt else 2, "lj": 2})
        return out

    def color(self, c):
        if callable(c):
            return self.value(lambda t: [*rgb(c(t)), 1], 0.01, 3)
        return {"a": 0, "k": [*(num(v, 3) for v in rgb(c)), 1]}

    def node(self, node):
        if isinstance(node, P):
            items = [{"ty": "sh", "ks": self.path(s, node.tol)} for s in node.shapes]
            if node.trim:
                begin, end, *offset = node.trim
                items.append({"ty": "tm", "s": self.value(begin, 0.5, 1, 100), "e": self.value(end, 0.5, 1, 100),
                              "o": self.value(offset[0] if offset else 0, 0.5, 1, 360), "m": 1})
            items += self.paint(node)
            transform = {"p": (0, 0), "a": (0, 0), "s": 1, "r": 0, "o": 1}
        else:
            items = [self.node(k) for k in reversed(node.kids)]
            transform = {k: getattr(node, k) for k in "pasro"}
        items.append({
            "ty": "tr", "p": self.value(transform["p"], 0.35), "a": self.value(transform["a"], 0.35),
            "s": self.value(transform["s"], 0.25, 1, 100, 2), "r": self.value(transform["r"], 0.25),
            "o": self.value(transform["o"], 1, 0, 100),
        })
        return {"ty": "gr", "it": items}


def _limites(node, t, m=(1, 0, 0, 1, 0, 0), visible=1.0):
    """Points extrêmes (x, y) de tout ce qui se voit à l'instant t, contours compris."""
    def v(x):
        return x(t) if callable(x) else x

    if isinstance(node, P):
        if v(node.o) * visible < 0.05:
            return
        a, b, c, d, e, f = m
        half = v(node.w) / 2 * math.sqrt(abs(a * d - b * c)) if node.line else 0
        for shape in node.shapes:
            closed, pts = v(shape)
            for p, q in zip(pts, pts[1:] + pts[:1] if closed else pts[1:]):
                for k in (0, 0.25, 0.5, 0.75):
                    x, y = ((1 - k) ** 3 * p[i] + 3 * (1 - k) ** 2 * k * p[4 + i] + 3 * (1 - k) * k * k * q[2 + i] + k ** 3 * q[i] for i in (0, 1))
                    X, Y = a * x + c * y + e, b * x + d * y + f
                    yield X - half, Y - half
                    yield X + half, Y + half
        return
    visible *= v(node.o)
    s = v(node.s)
    sx, sy = (s, s) if isinstance(s, (int, float)) else s
    if visible < 0.05 or min(abs(sx), abs(sy)) < 0.01:
        return
    r, (px, py), (ax, ay) = math.radians(v(node.r)), v(node.p), v(node.a)
    A, B, C, E = math.cos(r) * sx, math.sin(r) * sx, -math.sin(r) * sy, math.cos(r) * sy
    X, Y = px - A * ax - C * ay, py - B * ax - E * ay
    a, b, c, d, e, f = m
    m = (a * A + c * B, b * A + d * B, a * C + c * E, b * C + d * E, a * X + c * Y + e, b * X + d * Y + f)
    for kid in node.kids:
        yield from _limites(kid, t, m, visible)


def cadre(layers, marge=9, plafond=1.2):
    """Agrandit ou réduit la scène pour qu'elle remplisse l'image sans jamais en sortir."""
    points = [p for layer in layers for n in (layer[1] if isinstance(layer, tuple) else layer) if n for i in range(180) for p in _limites(n, i / 180)]
    (x0, y0), (x1, y1) = (min(p[i] for p in points) for i in (0, 1)), (max(p[i] for p in points) for i in (0, 1))
    k = min((512 - 2 * marge) / (x1 - x0), (512 - 2 * marge) / (y1 - y0), plafond)
    place = {"p": (256 - k * (x0 + x1) / 2, 256 - k * (y0 + y1) / 2), "s": k}

    def range_(nodes):
        return [G(*nodes, **place)]

    return [(x[0], *map(range_, x[1:])) if isinstance(x, tuple) else range_(x) for x in layers]


def build(name, layers, seconds, start=0.0, limite=3):
    """Scène complète. Un calque est une liste de nœuds ; ("masque", nœuds, nœuds visibles) ne montre que ce qui est dedans."""
    frames = round(seconds * 60)
    if not 1 <= frames <= limite * 60:
        raise ValueError(f"{name} : {seconds} s, Telegram accepte {limite} s au plus")
    export, out = Export(frames, start), []

    def layer(nodes, **extra):
        shapes = [export.node(n) for n in reversed(nodes) if n]
        still = {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [0, 0, 0]},
                 "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}}
        return {"ddd": 0, "ind": len(out) + 1, "ty": 4, "nm": f"c{len(out) + 1}", "sr": 1, "ks": still, "ao": 0,
                "shapes": shapes, "ip": 0, "op": frames, "st": 0, "bm": 0, **extra}

    for item in reversed(layers):  # en Lottie, le premier calque est au-dessus
        if isinstance(item, tuple) and item[0] == "masque":
            out.append(layer(item[1], td=1))
            out.append(layer(item[2], tt=1))
        else:
            out.append(layer(item))
    return {"tgs": 1, "v": "5.5.2", "fr": 60, "ip": 0, "op": frames, "w": 512, "h": 512, "nm": name, "ddd": 0,
            "assets": [], "layers": out}


def tgs(scene):
    return gzip.compress(json.dumps(scene, separators=(",", ":")).encode(), 9, mtime=0)
