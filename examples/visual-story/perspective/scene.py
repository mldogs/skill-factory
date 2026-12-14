"""The same two carriers seen along the beam and across it."""

from math import cos, pi, sin, tau


def draw(g, t, config):
    w, h = config["video"]["width"], config["video"]["height"]
    colors, labels, motion = config["palette"], config["labels"], config["motion"]
    start, end = motion["turn_start"], motion["turn_end"]
    p = min(1, max(0, (t - start) / (end - start)))
    angle = p * p * (3 - 2 * p) * pi / 2
    top, bottom = labels["result" if p == 1 else "question"]
    g.text(w / 2, h * 0.16, top, w * 0.1, colors["ink"], w * 0.85)
    g.text(w / 2, h * 0.235, bottom, w * 0.1, colors["far"] if p == 1 else colors["ink"], w * 0.85)

    unit = min(w, h * 0.6)
    floor = h * 0.69
    y = floor - unit * (0.17 + 0.009 * sin(tau * motion["sway_hz"] * t))
    offset = 0.25 * unit * sin(angle)
    g.box(w / 2, floor, w * 0.83, unit * 0.013, colors["rail"])
    for x, color in [(w / 2 + offset, colors["far"]), (w / 2 - offset, colors["near"])]:
        hip, foot = floor - 0.078 * unit, floor - 0.016 * unit
        g.line(x, hip, x, y, color, unit * 0.023)
        g.dot(x, y - unit * 0.052, unit * 0.035, color)
        for side in (-1, 1):
            dx = unit * side
            ankle, hand = x + dx * 0.037, x + dx * 0.067
            g.line(x, hip, ankle, foot, color, unit * 0.02)
            g.line(ankle, foot, ankle + dx * 0.023, foot, color, unit * 0.02)
            g.line(x, y, hand, y - unit * 0.062, color, unit * 0.019)
            g.line(hand, y - unit * 0.062, hand, y - unit * 0.15, color, unit * 0.019)
            g.dot(hand, y - unit * 0.062, unit * 0.0095, color)
    # Orthographic projection of the beam's end face and long face.
    cap, span = 0.22 * unit * cos(angle), 0.74 * unit * sin(angle)
    g.box(w / 2, y - 0.22 * unit, cap + span, unit * 0.15, colors["beam"])
    if cap >= 1:
        g.box(w / 2 - span / 2, y - 0.22 * unit, cap, unit * 0.15, colors["soft"])
    g.box(w / 2, y - 0.29 * unit, cap + span, unit * 0.012, colors["ink"])
    if p in (0, 1):
        g.text(
            w / 2,
            h * 0.79,
            labels["front" if p == 0 else "side"],
            w * 0.054,
            colors["soft"],
            w * 0.8,
        )
