"""Simulated look, choose, move loop for the offline demo, and the animation that shows it.

Every round draws the current scene, measures it again with the published perception code and picks one arrow.
The pick is a short written rule, not an AI model, and an arrow only moves inside the drawn scene.
"""
from claudia_server import vision_marks, vision_paths

WIDTH, HEIGHT = 900, 700
BACKGROUND = (45, 31, 30)  # colours are BGR, as OpenCV stores them
LINE = (235, 175, 170)
MARK = "#EA580C"
WHITE, GREY, DIM = (245, 240, 238), (190, 175, 172), (170, 109, 109)
PANEL, ACTIVE = (66, 48, 46), (12, 88, 234)
FREE, ONE, MORE = (94, 197, 34), (246, 130, 59), (48, 48, 235)  # nothing in front, one arrow, two or more
SETTINGS = {**vision_marks.DEFAULTS, "ocr": False}
# Start of the line, middle of the head's base, direction.
ARROWS = [((120, 130), (560, 130), (1, 0)), ((560, 250), (130, 250), (-1, 0)),
          ((120, 370), (400, 370), (1, 0)), ((300, 630), (300, 480), (0, -1)),
          ((500, 630), (500, 480), (0, -1)), ((650, 500), (650, 300), (0, -1)),
          ((860, 560), (640, 560), (-1, 0)), ((820, 190), (820, 300), (0, 1))]


def scene(arrows, thickness=9):
    """The picture of these arrows."""
    import cv2
    import numpy as np
    image = np.full((HEIGHT, WIDTH, 3), BACKGROUND, np.uint8)
    size = thickness * 3
    for start, head, (dx, dy) in arrows:
        cv2.line(image, start, head, LINE, thickness)
        x, y = head
        points = [(x + dx*size, y + dy*size),
                  (x - dy*size*2//3, y + dx*size*2//3),
                  (x + dy*size*2//3, y - dx*size*2//3)]
        cv2.fillPoly(image, [np.array(points, np.int32)], LINE)
    return image


def png(image):
    import cv2
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError("Could not encode the synthetic scene")
    return encoded.tobytes()


def look(raw, known=None):
    """The arrows measured in this picture, as (number, element). An arrow that was numbered in an earlier
    look (`known`: number -> tap point) keeps its number, so a viewer can follow it."""
    found = [f for f in vision_marks.find(raw, [], SETTINGS) if f.arrow]
    if known is None:
        marks = list(enumerate(found, 1))
    else:
        marks = sorted(((min(known, key=lambda n: abs(known[n][0] - f.tap_x) + abs(known[n][1] - f.tap_y)), f)
                        for f in found), key=lambda mark: mark[0])
    vision_marks.name_paths(marks)
    return marks


def _way(f):
    """The direction of a level or upright arrow as whole steps."""
    return tuple(int(round(v)) for v in f.arrow.direction)


def _crossing(f, other):
    """The point where the way of arrow `f` meets the arrow `other`."""
    return (other.arrow.tip[0], f.arrow.tip[1]) if _way(f)[0] else (f.arrow.tip[0], other.arrow.tip[1])


def in_front(marks):
    """Arrow -> every arrow that stands in its way, nearest first. The perception code names the first one;
    the demo counts all of them from the measured places. For the level and upright arrows of this scene."""
    result = {}
    for n, f in marks:
        (dx, dy), (x, y) = _way(f), f.arrow.tip
        met = []
        for m, g in marks:
            cx, cy = _crossing(f, g)
            ahead = (cx - x) * dx + (cy - y) * dy
            if m != n and ahead > 0 and g.x <= cx < g.x + g.w and g.y <= cy < g.y + g.h:
                met.append((ahead, m))
        result[n] = [m for _, m in sorted(met)]
    return result


def choose(marks):
    """The arrow to move now and why, or None when no path is free. Only a free arrow may move; the one that
    stands in the way of most others goes first, then the lowest number."""
    # One arrow moves at a time, so two free paths that cross are no obstacle to each other.
    free = [n for n, f in marks if f.arrow.path == vision_paths.FREE]
    if not free:
        return None
    waiting = in_front(marks)
    held = {n: [other for other, met in waiting.items() if n in met] for n in free}
    number = min(free, key=lambda n: (-len(held[n]), n))
    if held[number]:
        return number, f"free, and in the way of {', '.join(map(str, held[number]))}"
    return number, "free, lowest number"


def play(arrows=ARROWS):
    """Yields one round at a time, each from a new look at the picture: the arrows on it, the measured marks, the choice."""
    arrows, known = list(arrows), None
    while arrows:
        raw = png(scene(arrows))
        marks = look(raw, known)
        picked = choose(marks)
        if picked is None:
            raise RuntimeError("No arrow has a free path")
        number, reason = picked
        known = {n: (f.tap_x, f.tap_y) for n, f in marks}
        x, y = known[number]
        # The tap point lies on the head: the arrow whose head is nearest is the one that was pressed.
        moving = min(arrows, key=lambda a: abs(a[1][0] - x) + abs(a[1][1] - y))
        yield {"arrows": list(arrows), "raw": raw, "marks": marks, "number": number, "reason": reason,
               "tap": (x, y), "moving": moving}
        arrows.remove(moving)


def describe(marks):
    """One short line for each arrow: number, direction, state."""
    waiting = in_front(marks)
    return [(n, f.arrow.heading, f"{len(waiting[n])} in front: {', '.join(map(str, waiting[n]))}"
             if waiting[n] else "free") for n, f in marks]


# --- the annotated picture -----------------------------------------------------------------------------------

ZOOM = 2  # pictures are drawn at twice the size and reduced, so that lines and text are smooth


def _color(count):
    return FREE if count == 0 else ONE if count == 1 else MORE


def _at(x, y):
    return int(x * ZOOM), int(y * ZOOM)


def _enlarged(raw):
    import cv2
    import numpy as np
    return cv2.resize(cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR), None, fx=ZOOM, fy=ZOOM,
                      interpolation=cv2.INTER_CUBIC)


def _centered(image, value, x, y, color, size, weight):
    import cv2
    width = cv2.getTextSize(value, cv2.FONT_HERSHEY_SIMPLEX, size, 1)[0][0]
    cv2.putText(image, value, _at(x - width / 2, y), cv2.FONT_HERSHEY_SIMPLEX, size * ZOOM, color, weight * ZOOM,
                cv2.LINE_AA)


def _tail(f):
    """The end of the arrow without the head."""
    dx, dy = _way(f)
    return (f.x if dx > 0 else f.x + f.w if dx else f.x + f.w / 2,
            f.y if dy > 0 else f.y + f.h if dy else f.y + f.h / 2)


def _number(image, n, place, size):
    import cv2
    cv2.circle(image, _at(*place), int(17 * size * ZOOM), WHITE, -1, cv2.LINE_AA)
    _centered(image, str(n), place[0], place[1] + 7 * size, BACKGROUND, 0.65 * size, 2)


def annotate(raw, marks, size=1.0, chosen=None):
    """The picture at ZOOM times its size, with every arrow's number, its way and what stands in it: green with
    nothing in front, blue with one arrow, red with more; a ring on each arrow in the way, and the count beside
    the head. The dot is the point to press, and a white circle marks the chosen arrow."""
    import cv2
    base = _enlarged(raw)
    waiting, by_number = in_front(marks), dict(marks)
    layer = base.copy()
    for n, f in sorted(marks, key=lambda mark: -len(waiting[mark[0]])):
        (dx, dy), (x, y) = _way(f), f.arrow.tip
        end = _crossing(f, by_number[waiting[n][-1]]) if waiting[n] else (x + dx * WIDTH, y + dy * HEIGHT)
        cv2.line(layer, _at(x, y), _at(*end), _color(len(waiting[n])), 10 * ZOOM, cv2.LINE_AA)
    image = cv2.addWeighted(layer, 0.85, base, 0.15, 0)
    arrows = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY) > 90
    image[arrows] = base[arrows]  # the ways lie under the arrows
    for n, f in marks:
        for m in waiting[n]:
            cv2.circle(image, _at(*_crossing(f, by_number[m])), 13 * ZOOM, _color(len(waiting[n])), 4 * ZOOM, cv2.LINE_AA)
    if chosen is not None:
        f = by_number[chosen]
        cv2.circle(image, _at(f.tap_x, f.tap_y), 34 * ZOOM, (255, 255, 255), 4 * ZOOM, cv2.LINE_AA)
    for n, f in marks:
        dx, dy = _way(f)
        # The number at the tail, the point to press on the head, the state beside the head.
        _number(image, n, _tail(f), size)
        cv2.circle(image, _at(f.tap_x, f.tap_y), 5 * ZOOM, BACKGROUND, -1, cv2.LINE_AA)
        count = len(waiting[n])
        state = f"{count} in front" if count else "free"
        half = cv2.getTextSize(state, cv2.FONT_HERSHEY_SIMPLEX, 0.55 * size, 1)[0][0] / 2
        if dx:
            x, y = f.tap_x - dx * (half + 16), f.tap_y + (34 if f.tap_y > HEIGHT * 0.7 else -24) * size
        else:
            x, y = f.tap_x + (-1 if f.tap_x > WIDTH * 0.85 else 1) * (half + 22 * size), f.tap_y + 8 - dy * 22
        cv2.rectangle(image, _at(x - half - 7, y - 15 * size), _at(x + half + 7, y + 7 * size), _color(count), -1)
        _centered(image, state, x, y + 1, (255, 255, 255) if count else BACKGROUND, 0.55 * size, 1)
    return image


def overlay(raw, marks):
    """The annotated picture with a line under it that says what its colours mean."""
    import cv2
    import numpy as np
    strip = np.full((56 * ZOOM, WIDTH * ZOOM, 3), PANEL, np.uint8)

    def text(value, x):
        cv2.putText(strip, value, _at(x, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.55 * ZOOM, WHITE, ZOOM, cv2.LINE_AA)

    for x, color, meaning in ((24, FREE, "free: can leave now"), (270, ONE, "1 arrow in front"),
                              (485, MORE, "2 or more in front")):
        cv2.rectangle(strip, _at(x, 18), _at(x + 20, 38), color, -1)
        text(meaning, x + 30)
    cv2.circle(strip, _at(740, 28), 9 * ZOOM, WHITE, 3 * ZOOM, cv2.LINE_AA)
    text("in the way", 758)
    return cv2.resize(np.vstack([annotate(raw, marks), strip]), (WIDTH, HEIGHT + 56), interpolation=cv2.INTER_AREA)


# --- the animation -------------------------------------------------------------------------------------------

STAGES = ("LOOK", "CHECK PATHS", "CHOOSE", "MOVE")


def _frame(picture, stage, lines=(), decision=(), order=()):
    """One 960 x 500 frame from a picture at ZOOM times its size."""
    import cv2
    import numpy as np
    canvas = np.full((1000, 1920, 3), (30, 20, 19), np.uint8)
    # The part of the scene that holds the arrows, so that their numbers stay readable.
    part = picture[30 * ZOOM:675 * ZOOM, 60 * ZOOM:890 * ZOOM]
    canvas[32:968, 32:1236] = cv2.resize(part, (1204, 936), interpolation=cv2.INTER_AREA)
    cv2.rectangle(canvas, (1268, 32), (1888, 968), PANEL, -1)

    def text(value, x, y, color=WHITE, size=1.0, weight=2):
        cv2.putText(canvas, value, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, weight, cv2.LINE_AA)

    for i, name in enumerate(STAGES):
        y = 52 + i * 58
        if i == stage:
            cv2.rectangle(canvas, (1292, y), (1864, y + 50), ACTIVE, -1)
        text(f"{i + 1}  {name}", 1312, y + 36, WHITE if i == stage else DIM)
    for i, (n, heading, state) in enumerate(lines):
        y = 334 + i * 46
        cv2.rectangle(canvas, (1300, y - 24), (1326, y + 2),
                      _color(0 if state == "free" else int(state.split()[0])), -1)
        text(f"{n}  {heading}", 1344, y, WHITE, 0.9)
        text(state, 1484, y, WHITE, 0.9)
    for i, value in enumerate(decision):
        text(value, 1300, 726 + i * 44, WHITE if i == 0 else GREY, 1.15 if i == 0 else 0.9)
    if order:
        text("Order: " + " > ".join(map(str, order)), 1300, 868, WHITE, 0.9)
    text("Simulation. A written rule", 1300, 914, GREY, 0.8)
    text("chooses, not an AI model.", 1300, 946, GREY, 0.8)
    return cv2.resize(canvas, (960, 500), interpolation=cv2.INTER_AREA)


def frames(arrows=ARROWS):
    """The whole loop as (frame, milliseconds) pairs. The first round is shown longest."""
    shown, order = [], []
    for turn in play(arrows):
        first = not order
        raw, marks = turn["raw"], turn["marks"]
        lines = describe(marks)
        why = turn["reason"].split(", ", 1)
        decision = [f"Move {turn['number']}", f"Why: {why[0]},", why[1]]
        shown.append((_frame(_enlarged(raw), 0, order=order), 1200 if first else 400))
        shown.append((_frame(annotate(raw, marks, 1.15), 1, lines, order=order), 5000 if first else 1500))
        shown.append((_frame(annotate(raw, marks, 1.15, turn["number"]), 2, lines, decision, order),
                      3000 if first else 1400))
        order.append(turn["number"])
        others = [a for a in turn["arrows"] if a is not turn["moving"]]
        start, head, (dx, dy) = turn["moving"]
        for step in range(1, 9):
            by = int(1000 * (step / 8) ** 2)
            moved = ((start[0] + dx*by, start[1] + dy*by), (head[0] + dx*by, head[1] + dy*by), (dx, dy))
            picture = _enlarged(png(scene([*others, moved])))
            for n, f in marks:
                x, y = _tail(f)
                _number(picture, n, (x + dx*by, y + dy*by) if n == turn["number"] else (x, y), 1.15)
            shown.append((_frame(picture, 3, decision=decision, order=order), 60))
    shown.append((_frame(_enlarged(png(scene([]))), -1, decision=["All arrows are out"], order=order), 3000))
    return shown


def save_gif(path, arrows=ARROWS):
    """Writes the animation. False when this OpenCV build cannot write GIF files."""
    import cv2
    if not hasattr(cv2, "imwriteanimation"):
        return False
    shown = frames(arrows)
    animation = cv2.Animation()
    animation.frames = [frame for frame, _ in shown]
    animation.durations = [ms for _, ms in shown]
    animation.loop_count = 0
    # The lowest quality step uses plain colours without a dot pattern: right for this drawing, and far smaller.
    return bool(cv2.imwriteanimation(str(path), animation, [cv2.IMWRITE_GIF_QUALITY, 1]))
