"""Two workers, one beam. An orthographic turn reveals the second pair of hands."""

from functools import lru_cache
from math import cos, degrees, pi, sin, sqrt, tau

from PIL import Image, ImageDraw, ImageFilter


@lru_cache(maxsize=2)
def warehouse(size, unit, background, palette):
    """Cache the set and light shafts at export resolution."""
    c = dict(palette)
    image = Image.new("RGB", size, background)
    center, middle = size[0] / 2, size[1] / 2

    def point(x, y):
        return center + x * unit, middle + y * unit

    pen = ImageDraw.Draw(image)

    def line(x, y, u, v, tint, width):
        pen.line([point(x, y), point(u, v)], c[tint], max(1, round(width * unit)))

    for x in range(-280, 281, 80):
        line(x, -185, x, 250, "shadow", 6)
        line(x, -184, x + 40, -226, "rail", 5)
        line(x + 40, -226, x + 80, -184, "rail", 5)
    for y in (-226, -183, 85, 192):
        line(-285, y, 285, y, "rail", 5)
        line(-285, y + 4, 285, y + 4, "shadow", 3)
    for x in (-234, 234):
        line(x, -205, x, 251, "rail", 13)
        line(x - 5, -205, x - 5, 251, "steel", 2)
        for y in range(-168, 240, 55):
            line(x, y, x, y + 4, "steel", 4)

    light = Image.new("L", size)
    mask = ImageDraw.Draw(light)
    for x in (-158, 0, 158):
        mask.polygon(
            [point(x - 34, -174), point(x + 34, -174), point(x + 133, 251), point(x - 133, 251)], 45
        )
        line(x - 53, -183, x + 53, -183, "steel", 16)
        line(x - 44, -174, x + 44, -174, "lamp", 6)
        mask.ellipse([point(x - 51, -181), point(x + 51, -163)], 220)
    image.paste(c["rim"], (0, 0, *size), light.filter(ImageFilter.GaussianBlur(13 * unit)))
    for x in range(-320, 321, 64):
        line(x, 201, x * 1.8, 302, "rail", 2)
    for y in (203, 215, 232, 255, 294):
        line(-280, y, 280, y, "rail", 2)
    line(-280, 294, 280, 294, "steel", 2)
    return image


def stroke(g, a, b, width, tint):
    g.line(*a, *b, tint, width)
    for point in (a, b):
        g.dot(*point, width / 2, tint)


def carrier(g, x, floor, load, c, accent):
    """Keep soles planted and palms on the beam while the knees flex."""
    shoulder = load + 113
    hip = shoulder + 67
    ankle = floor - 10
    bend = sqrt(max(0, 52**2 - ((ankle - hip) / 2) ** 2))
    for side in (-1, 1):
        knee = (x + side * (19 + bend), (ankle + hip) / 2)
        heel = (x + side * 39, ankle)
        elbow = (x + side * 59, shoulder - 41)
        hand = (x + side * 57, load + 9)
        segments = [
            ((x, hip), knee),
            (knee, heel),
            (heel, (x + side * 54, ankle)),
            ((x, shoulder), elbow),
            (elbow, hand),
        ]
        for width, tint in [(22, c["shadow"]), (17, c["ink"])]:
            for a, b in segments:
                stroke(g, a, b, width, tint)
        g.box(*hand, 27, 25, accent, 7)
    stroke(g, (x, hip), (x, shoulder - 18), 21, c["ink"])
    g.dot(x, shoulder - 42, 35, c["shadow"])
    g.dot(x, shoulder - 42, 32, c["ink"])
    g.box(x, shoulder + 14, 28, 10, accent, 4)


def beam(g, x, bottom, angle, c):
    cap, span = 170 * cos(angle), 440 * sin(angle)
    width = cap + span
    g.box(x, bottom - 42, width, 84, c["shadow"], 3)
    g.box(x, bottom - 42, width - 6, 74, c["steel"])
    for y in (bottom - 74, bottom - 10):
        g.box(x, y, width, 14, c["rail"])
        g.box(x, y - 6, width, 3, c["rim"])
    for side in (-1, 1):
        g.box(x + side * span * 0.36, bottom - 42, 16 * sin(angle), 71, c["near"])
    # The end face narrows as the long face comes into view.
    if cap > 1:
        end = x - span / 2
        g.box(end, bottom - 42, cap, 80, c["rail"])
        for y in (bottom - 70, bottom - 14):
            g.box(end, y, cap, 13, c["near"])
        for side in (-1, 1):
            g.dot(end + side * cap * 0.35, bottom - 42, 4 * cos(angle), c["rim"])
    g.box(x, bottom - 83, width, 4, c["ink"])


def draw(g, t, config):
    c, motion = config["palette"], config["motion"]
    labels = config["labels"][config["language"]]
    # Work in design units and center the whole composition in the output frame.
    w, h = g.image.size
    g.scale = min(w / 540, h / 960)
    cx, cy = w / (2 * g.scale), h / (2 * g.scale)
    g.image.paste(warehouse((w, h), g.scale, config["background"], tuple(c.items())))
    start, end = motion["turn_start"], motion["turn_end"]
    if end <= start:
        raise ValueError("turn_end must be later than turn_start.")
    p = min(1, max(0, (t - start) / (end - start)))
    angle = p * p * (3 - 2 * p) * pi / 2
    offset = 132 * sin(angle)
    floor = cy + 249
    load = cy - 13 + 6 * sin(tau * motion["sway_hz"] * t)
    for x in (cx - offset, cx + offset):
        g.box(x, floor + 1, 150, 8, config["background"], 4)
    carrier(g, cx + offset, floor, load, c, c["far"])
    carrier(g, cx - offset, floor, load, c, c["near"])
    beam(g, cx, load, angle, c)

    top, bottom = labels["result" if p == 1 else "question"]
    g.text(cx, cy - 371, top, 43, c["ink"], 470)
    g.text(cx, cy - 300, bottom, 78, c["far" if p == 1 else "near"], 470)
    for tick in range(19):
        x = cx + (tick - 9) * 19
        color = c["near"] if tick * 5 <= degrees(angle) else c["steel"]
        g.box(x, cy + 330, 3, 17 if tick % 3 == 0 else 8, color)
    g.text(cx, cy + 376, f"{labels['view']}  {degrees(angle):.0f}°", 26, c["rim"], 430)
