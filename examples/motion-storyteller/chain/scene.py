"""Propagate a pulse along a serpentine path, then restore the missing segment."""

from itertools import pairwise


def draw(g, t, config):
    w, h = config["video"]["width"], config["video"]["height"]
    colors, labels, timing = (
        config["palette"],
        config["labels"][config["language"]],
        config["timing"],
    )
    grid = config["grid"]
    cols, rows, gap = grid["columns"], grid["rows"], grid["gap_after"]
    total = cols * rows
    if min(cols, rows) < 2 or not 0 < gap < total:
        raise ValueError("Use a grid of at least 2×2 with an interior gap.")
    dx, dy = w * 0.7 / (cols - 1), h * 0.3 / (rows - 1)
    radius = min(dx, dy) * 0.24
    points = []
    for row in range(rows):
        xs = range(cols) if row % 2 == 0 else reversed(range(cols))
        points.extend((w * 0.15 + x * dx, h * 0.365 + row * dy) for x in xs)

    restored = t >= timing["restart"]
    elapsed = t - timing["start"] - (timing["restart"] if restored else 0)
    reach = elapsed / timing["step"] + 1e-9
    lit = min(total if restored else gap, max(0, int(reach) + 1)) if elapsed >= 0 else 0
    label = "question" if not restored else "result" if lit == total else "change"
    top, bottom = labels[label]
    g.text(w / 2, h * 0.135, top, w * 0.1, colors["ink"], w * 0.85)
    g.text(w / 2, h * 0.21, bottom, w * 0.1, colors["on"] if restored else colors["ink"], w * 0.85)

    for i, ((x, y), (u, v)) in enumerate(pairwise(points)):
        if not restored and i == gap - 1:
            continue
        g.line(x, y, u, v, colors["rail"], radius * 0.25)
        if i < lit:
            p = min(1, reach - i)
            g.line(x, y, x + (u - x) * p, y + (v - y) * p, colors["on"], radius * 0.22)

    for i, (x, y) in enumerate(points):
        color = colors["on"] if i < lit else colors["rail"]
        if i == gap - 1 and lit == gap and not restored:
            color = colors["stop"]
        pulse = max(0, 1 - abs(i - reach) * 2) if i < lit else 0
        g.dot(x, y, radius * (1 + 0.28 * pulse), color)
        g.dot(x, y, radius * 0.54, config["background"])
        g.dot(x, y, radius * 0.23, color)
    g.text(w / 2, h * 0.778, labels["count"], w * 0.046, colors["soft"], w * 0.8)
    g.text(
        w / 2,
        h * 0.842,
        labels["fraction"].format(lit=lit, total=total),
        w * 0.08,
        colors["on"] if restored else colors["ink"],
        w * 0.8,
    )
