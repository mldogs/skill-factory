"""Compare two elapsed times and replay the same motion with its arithmetic visible."""


def draw(g, t, config):
    w, h = config["video"]["width"], config["video"]["height"]
    colors, labels, timing = (
        config["palette"],
        config["labels"][config["language"]],
        config["timing"],
    )
    lanes = config["lanes"]
    a, b = totals = [lane["run"] + lane["rest"] for lane in lanes]
    replay = t >= timing["replay"]
    elapsed = t - timing["replay" if replay else "start"]
    title, accent = labels["question"], colors["ink"]
    footer = labels["choose"] if elapsed < 0 else ""
    if replay:
        title, accent = labels["again"], colors["stop"]
        footer = labels["total"].format(a=a, b=b) if elapsed >= max(totals) else labels["replay"]
    elif elapsed >= min(totals):
        winner = totals.index(min(totals))
        title = labels["tie"] if a == b else labels["result"]
        title = [line.format(winner=labels["names"][winner]) for line in title]
        if a != b:
            accent = lanes[winner]["color"]

    g.text(w / 2, h * 0.16, title[0], w * 0.105, colors["ink"], w * 0.84)
    g.text(w / 2, h * 0.235, title[1], w * 0.105, accent, w * 0.84)
    for i, lane in enumerate(lanes):
        y = h * (0.435 + 0.205 * i)
        color, rest, at = lane["color"], lane["rest"], lane["pause_at"]
        if not (0 <= at < lane["run"] and rest >= 0):
            raise ValueError("Each pause must start during the run and have a non-negative length.")
        progress = (elapsed - min(rest, max(0, elapsed - at))) / lane["run"]
        left, right = w * 0.135, w * 0.865
        x = left + (right - left) * max(0, min(1, progress))
        g.text(left, y - h * 0.065, labels["names"][i], w * 0.068, color)
        if replay:
            detail = labels["formula" if rest else "steady"].format(**lane)
            g.text(w * 0.585, y - h * 0.065, detail, w * 0.047, color, w * 0.62)
        g.box(w / 2, y, w * 0.81, w * 0.037, colors["rail"], w * 0.018)
        g.line(right, y - w * 0.073, right, y + w * 0.073, colors["ink"], w * 0.006)
        g.line(left, y, x, y, color, w * 0.013)
        g.dot(x, y, w * 0.046, color)
        if at <= elapsed < at + rest:
            for dx in (-0.012, 0.012):
                g.line(
                    x + w * dx,
                    y - w * 0.02,
                    x + w * dx,
                    y + w * 0.02,
                    config["background"],
                    w * 0.009,
                )
        else:
            g.dot(x - w * 0.012, y - w * 0.015, w * 0.009, colors["ink"])
    if footer:
        g.text(w / 2, h * 0.786, footer, w * 0.055, colors["soft"], w * 0.84)
