"""Lines with a head (arrows) among the shapes found in a picture, and what lies in front of each one.

A model that looks at a picture full of thin lines cannot say which line an arrowhead belongs to, where it points,
or whether anything stands in its way: at the size a model sees the picture, those are a few pixels. So the server
measures it and says it in words and in colour. Every shape that is a thin line with one wider end is an arrow; the
wider end is its head, and the way the line runs into the head is its direction. From the tip of the head a straight
path is followed to the edge of the figure: nothing on it means the path is free; otherwise the first thing on it is
named. A figure whose box runs into the edge of the picture may go on beyond it: a path out through that side is
unseen beyond it, and is said to be so. Into two sides or more, the figure is likely larger than the screen (zoomed
in) and may be hidden under a bar or a button on another side too: then no path that runs out of the seen part is
called free, and every arrow says which sides (`cut`), so the screen can be zoomed out first. Sides known to be the
figure's own edges (it was zoomed out as far as it goes: setting paths_final_sides) are neither.

The figure is the arrows of the usual thickness that lie on the picture's own background, the lines without a head
that lie with them, and the box around them all. A figure is drawn: its arrows run along the screen's grid (one of
the eight directions exactly) and are lines, several times longer than thick. A thing at any other angle, or a stub
with a wide end (a falling scrap of confetti, a tilted icon, a shape in a photo), is an arrow by name only. A sign on a button (a line with a head on another surface) is an
arrow by name only: no path is followed for it, and it is not part of the figure; a word elsewhere on the screen
is not part of it either.

What opens next is worked out too, in waves. A line whose path is free can leave along it: wave 1. With those
taken out, the paths that were blocked are followed again; the ones free then can go as soon as wave 1 has left:
wave 2. And so on, for as many waves as the settings ask. A path that meets something that stays, or that would
leave the picture, gets no wave.

Two ways out that cross cannot be taken at once: what leaves along one is in the other while it travels. So of
two free paths that cross, one goes in this wave and the other waits for the next, and says which one crosses it.

Nothing is remembered between two pictures: every observation is measured from its own pixels, so a path that was
blocked and has since been opened is free in the next one. Nothing here knows any app, game or site.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any

try:  # pragma: no cover - depends on the installed extras
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    cv2 = None
    np = None

DEFAULTS: dict[str, Any] = {
    # Look for lines with a head among the shapes, and for what is in front of each.
    "paths": True,
    # A head is at least this many times wider than its line.
    "head_ratio": 1.5,
    # Fewest arrows on the picture's background that make a figure whose paths are followed.
    "paths_min_arrows": 1,
    # An arrow of a figure runs along the screen's grid (one of the eight directions, within the snap of a few
    # degrees) and its line goes on past the head for at least this many head widths; others are arrows by name
    # only.
    "paths_grid_only": True,
    "paths_min_length": 0.5,
    # Colours of a free and a blocked path on the marked image, and how solid they are drawn (0-1).
    "path_free_color": "#22C55E",
    "path_blocked_color": "#EF4444",
    "path_opacity": 0.55,
    # Only a path that is free now is drawn all the way out. One that opens in a later wave, or is blocked, gets a
    # short mark in front of its head, at most this many line widths long, so it never covers a free path
    # (0: drawn as far as it goes).
    "path_mark_lengths": 6,
    # How many waves ahead are worked out: 1 is only what is free now, 2 adds what opens once those have left,
    # and so on. Every later wave has its own path colour (wave 2 first; the last one repeats).
    "paths_waves": 3,
    "path_wave_colors": ["#3B82F6", "#FF9F1C"],
    # A batch that acts on a path and then on one that was not free: the screen is left to come to rest first (for
    # at most this long; 0: no rest) and the paths are measured again. A path is the same one when its tap point
    # lies within this share of the display's longer side of where it was.
    "paths_rest_seconds": 5,
    # The look between two waves measures paths only, so it is taken at most this large (longer side, pixels):
    # smaller is sooner. 0: as large as the caller's own look.
    "paths_look_max_edge": 800,
    # A device that confirms its own clicks (act.confirm_moves) gets a batch on paths as one request: each click on
    # a path is clicked again there while the arrow has not moved, and between two waves the device only lets the
    # screen come to rest; no look is taken in between. False: measure again between waves anyway.
    "paths_confirm_taps": True,
    "paths_same_place_share": 0.008,
    # Draw the same paths on the device's own screen (devices that can: overlay.draw), for the person watching,
    # and for how long at most. The device clears them when it acts or the screen is touched.
    "paths_on_screen": True,
    "paths_on_screen_seconds": 30,
    # A figure that runs into the picture's edge on this many sides or more is larger than the screen: then no path
    # that runs out of the seen part is free (0: only paths out through such a side are unseen).
    "paths_cut_sides": 2,
    # The figure runs into a side of the picture when its box comes this close to it (a share of the picture's
    # width or height): a screen clips what it shows a little inside its own edge.
    "paths_edge_share": 0.015,
}

FREE = "free"
BLOCKED = "blocked"
UNSEEN = "unseen"

# Names of the eight directions, clockwise from "right", with y growing downward as in a picture.
_SIDES = ("left", "top", "right", "bottom")
_COMPASS = ("right", "down-right", "down", "down-left", "left", "up-left", "up", "up-right")
# An arrow this close (degrees) to one of the eight directions is drawn on it: screens are drawn on a pixel grid.
_SNAP_DEGREES = 5.0
_MAX_HEADS = 4


@dataclass
class Arrow:
    """One head of a line: where it is, where it points, and what its straight path meets. Image pixels."""
    index: int  # the label of the shape it belongs to
    head: tuple[int, int]  # the middle of the head: its widest part, and the safest place to touch
    tip: tuple[int, int]
    direction: tuple[float, float]  # unit vector, y downward
    stroke: float  # half the thickness of the line
    surface: int = 0  # the grey level right around the head: what the arrow is drawn on
    on_grid: bool = True  # its direction is one of the eight exactly: drawn on the screen's grid
    length: float = 0.0  # how far the line goes on past the head, in head widths
    path: str = ""  # FREE, BLOCKED, UNSEEN, or "" when the arrow stands alone and no path was followed
    blocked_by: int = 0  # label of the first shape on the path (its own label when it runs into itself)
    end: tuple[int, int] = (0, 0)  # where the path ends: the figure's edge, or the first thing on it
    wave: int = 0  # 1: it can leave now; 2: once the arrows of wave 1 have left; ...; 0: no wave
    way_out: tuple[int, int] = (0, 0)  # for an arrow with a wave: where its path ends once it is open
    crossed_by: int = 0  # label of the shape whose way out crosses this one's, so the two cannot leave at once
    cut: tuple[str, ...] = ()  # the picture's sides the figure runs into, when it is likely larger than the screen

    @property
    def heading(self) -> str:
        angle = math.degrees(math.atan2(self.direction[1], self.direction[0])) % 360
        return _COMPASS[int((angle + 22.5) // 45) % 8]


def _line_width(values: Any) -> float:
    """Half the thickness of a line from the distance of each of its pixels to its edge: across a line of width
    w those distances run 1, 2, .. w/2 .. 2, 1, so the middle of the line is at twice their mean, less one.
    The few far larger distances inside a head are left out."""
    usual = values[values <= 2.0 * float(np.median(values))]
    return max(1.0, 2.0 * float(usual.mean()) - 1.0)


def _on_grid(direction: tuple[float, float]) -> bool:
    """True when a direction is one of the eight exactly (as _direction snaps it)."""
    angle = math.degrees(math.atan2(direction[1], direction[0]))
    return abs(angle / 45.0 - round(angle / 45.0)) < 1e-6


def _direction(xs: Any, ys: Any, head: tuple[int, int], peak: float) -> tuple[float, float] | None:
    """The way a line runs into its head: the main axis of the pixels around the head, pointing from the line's
    side to the head. None when no line leaves the head, or lines leave it on two sides."""
    dx = xs - head[0]
    dy = ys - head[1]
    distance = np.hypot(dx, dy)
    near = distance <= 3.5 * peak
    stem = near & (distance > 1.8 * peak)
    if int(stem.sum()) < 3:
        return None
    sx, sy = float(dx[stem].mean()), float(dy[stem].mean())
    if math.hypot(sx, sy) < 1.5 * peak:  # lines on two sides: a knot in a line, not a head at its end
        return None
    points = np.stack([dx[near], dy[near]]).astype(np.float64)
    points -= points.mean(axis=1, keepdims=True)
    values, vectors = np.linalg.eigh(points @ points.T)
    ax, ay = (float(v) for v in vectors[:, int(np.argmax(values))])
    if ax * -sx + ay * -sy < 0:
        ax, ay = -ax, -ay
    angle = math.degrees(math.atan2(ay, ax))
    snapped = round(angle / 45.0) * 45.0
    if abs(angle - snapped) <= _SNAP_DEGREES:
        angle = snapped
    return math.cos(math.radians(angle)), math.sin(math.radians(angle))


def _stem(xs: Any, ys: Any, head: tuple[int, int], peak: float, stroke: float) -> float:
    """How far a line goes on past its head, in head widths: its pixels clear of the head (beyond two and a half
    head half-widths from its middle), as a length of line. A line with a head has a long even stem; a scrap that
    is only wider at one end (confetti) is nearly all head."""
    clear = int(np.count_nonzero(np.hypot(xs - head[0], ys - head[1]) > 2.5 * peak))
    return clear / (2.0 * stroke) / (2.0 * peak)


def _heads(distance: Any, own: Any, limit: float, most: float) -> list[tuple[int, int, float]]:
    """The wider places of one shape (x, y, half width), widest first; each one hides its surroundings."""
    field = np.where(own, distance, 0).astype(np.float32)
    heads: list[tuple[int, int, float]] = []
    while len(heads) < _MAX_HEADS:
        _, peak, _, (x, y) = cv2.minMaxLoc(field)
        if peak < limit:
            break
        if peak > most:  # a body with thin parts on it, not a line with a head
            return []
        heads.append((int(x), int(y), float(peak)))
        cv2.circle(field, (int(x), int(y)), int(peak * 4), 0, -1)
    return heads


def _surface(grey: Any, mask: Any, x: int, y: int, reach: int, fallback: int) -> int:
    """The usual grey level of what is not a shape within `reach` of a point: the surface a shape is drawn on."""
    H, W = mask.shape
    x0, y0, x1, y1 = max(0, x - reach), max(0, y - reach), min(W, x + reach + 1), min(H, y + reach + 1)
    around = grey[y0:y1, x0:x1][mask[y0:y1, x0:x1] == 0]
    return int(np.median(around)) if around.size else fallback


def find(mask: Any, labels: Any, stats: Any, kept: set[int], settings: dict[str, Any],
         grey: Any = None, background: int = 0, scraps: set[int] | frozenset[int] = frozenset()
         ) -> dict[int, list[Arrow]]:
    """The arrows among the shapes `kept` (labels of `labels`), by shape, with the path in front of each one.
    `mask` is 1 where the picture differs from its `background` grey level; everything in it can stand in a
    path. `grey` is the picture in grey levels (without it every shape counts as drawn on the background).
    `scraps` are shapes only partly seen: lines of a figure like the others, but no head of theirs is trusted."""
    if cv2 is None or not settings.get("paths", True) or not kept:
        return {}
    H, W = mask.shape
    distance = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    ratio = float(settings.get("head_ratio", DEFAULTS["head_ratio"]))
    arrows: dict[int, list[Arrow]] = {}
    lines: dict[int, tuple[float, int]] = {}  # label -> half thickness and surface, for every line (head or not)
    for index in sorted(kept):
        x, y, w, h, area = (int(v) for v in stats[index])
        own = labels[y:y + h, x:x + w] == index
        local = distance[y:y + h, x:x + w]
        stroke = _line_width(local[own])
        if area < 3 * (2 * stroke) ** 2:  # shorter than three times its thickness: a dot or a blob
            continue
        ys, xs = np.nonzero(own)
        for hx, hy, peak in ([] if index in scraps else _heads(local, own, ratio * stroke + 0.5, 6 * stroke)):
            direction = _direction(xs, ys, (hx, hy), peak)
            if direction is None:
                continue
            tx, ty = float(hx), float(hy)
            while True:  # the last pixel of the shape straight ahead of the head's middle
                nx, ny = tx + direction[0], ty + direction[1]
                ix, iy = int(round(nx)), int(round(ny))
                if not (0 <= ix < w and 0 <= iy < h) or not own[iy, ix]:
                    break
                tx, ty = nx, ny
            surface = background if grey is None else \
                _surface(grey, mask, x + hx, y + hy, int(3.5 * peak) + 2, background)
            arrows.setdefault(index, []).append(Arrow(index, (x + hx, y + hy), (x + int(round(tx)), y + int(round(ty))),
                                                      direction, stroke, surface, _on_grid(direction),
                                                      _stem(xs, ys, (hx, hy), peak, stroke)))
        if index in arrows:
            lines[index] = (stroke, arrows[index][0].surface)
        else:
            middle = (x + int(xs[len(xs) // 2]), y + int(ys[len(ys) // 2]))
            lines[index] = (stroke, background if grey is None else
                            _surface(grey, mask, middle[0], middle[1], int(6 * stroke) + 2, background))
    if not arrows:
        return {}
    # The figure: the arrows drawn on the picture's own background, and the lines of their usual thickness on it.
    # Paths are followed inside the box around them. A sign on a button is on another surface: not of the figure.
    near = max(4, int(settings.get("contrast", 40)) // 2)
    grid_only = bool(settings.get("paths_grid_only", DEFAULTS["paths_grid_only"]))
    shortest = float(settings.get("paths_min_length", DEFAULTS["paths_min_length"]))

    def drawn(a: Arrow) -> bool:  # a line of a drawn figure, not a scrap or a tilted sign
        return abs(a.surface - background) <= near and (a.on_grid or not grid_only) and a.length >= shortest

    own_surface = [a for group in arrows.values() for a in group if drawn(a)]
    if len(own_surface) < int(settings.get("paths_min_arrows", DEFAULTS["paths_min_arrows"])):
        return arrows
    usual = float(np.median([a.stroke for a in own_surface]))
    members = [i for i, (stroke, surface) in lines.items()
               if 0.7 * usual <= stroke <= 1.4 * usual and abs(surface - background) <= near]
    figure = [i for i in members if i in arrows and any(drawn(a) for a in arrows[i])]
    if not figure:
        return arrows
    x0 = min(int(stats[i][0]) for i in figure)
    y0 = min(int(stats[i][1]) for i in figure)
    x1 = max(int(stats[i][0] + stats[i][2]) for i in figure) - 1
    y1 = max(int(stats[i][1] + stats[i][3]) for i in figure) - 1
    # Lines without a head belong to the figure when they lie with its arrows (a wall beside them does, a word
    # at the top of the screen does not); each one taken in may bring the next within reach.
    reach = 10 * usual
    others = [i for i in members if i not in arrows]
    grown = True
    while grown and others:
        grown = False
        for i in list(others):
            x, y, w, h = (int(v) for v in stats[i][:4])
            if x - reach <= x1 and x + w + reach >= x0 and y - reach <= y1 and y + h + reach >= y0:
                x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x + w - 1), max(y1, y + h - 1)
                others.remove(i)
                grown = True
    solid = np.zeros(int(labels.max()) + 1, bool)  # shapes big enough to stand in a path (specks are not)
    smallest = max(4, int(usual * usual))
    for i in range(1, len(solid)):
        solid[i] = int(stats[i][4]) >= smallest
    box = (x0, y0, x1, y1)
    followed = [arrow for index in figure for arrow in arrows.get(index, []) if drawn(arrow)]
    # The sides of the picture the figure runs into, less those known to be its own edges; on enough of them it is
    # larger than the screen, and unseen all round.
    share = float(settings.get("paths_edge_share", DEFAULTS["paths_edge_share"]))
    mx, my = max(2.0, round(usual), share * W), max(2.0, round(usual), share * H)
    touched = tuple(side for side, touches in (("left", x0 <= mx), ("top", y0 <= my),
                                               ("right", x1 >= W - 1 - mx), ("bottom", y1 >= H - 1 - my)) if touches)
    # Known edges hold only while the figure runs into no other side: one more means the view moved (zoomed in).
    final = set(settings.get("paths_final_sides") or ())
    sides = () if set(touched) <= final else touched
    needed = int(settings.get("paths_cut_sides", DEFAULTS["paths_cut_sides"]))
    cut = sides if needed > 0 and len(sides) >= needed else ()
    # Cut: nothing out of the seen part is free. Otherwise a path that reaches the picture's own edge is unseen
    # beyond it, except on the sides known to be the figure's own edges.
    unseen = set(_SIDES) if cut else set()
    edges = set(_SIDES) - (final if not sides else set())
    for arrow in followed:
        arrow.cut = cut
        _follow(arrow, labels, solid, box, (W, H), unseen, edges)
    # Wave 1 is what is free now. For each wave after it the shapes of the wave before are taken out, and the
    # paths still blocked are followed again. Of two ways out that cross, only the first goes in a wave: the
    # other waits for the next one, because what leaves along the first is in its way while it travels.
    waves = max(1, int(settings.get("paths_waves", DEFAULTS["paths_waves"])))
    standing = solid.copy()
    waiting = [arrow for arrow in followed if arrow.path in (FREE, BLOCKED)]
    for wave in range(1, waves + 1):
        going: list[Arrow] = []
        for arrow in waiting:
            end = arrow.end
            if arrow.path == BLOCKED:
                ahead = replace(arrow)
                if wave > 1:
                    _follow(ahead, labels, standing, box, (W, H), unseen, edges)
                if ahead.path != FREE:
                    continue
                end = ahead.end
            across = next((g for g in going if g.index != arrow.index and _cross(arrow, end, g)), None)
            if across is not None:
                arrow.crossed_by = arrow.crossed_by or across.index
                continue
            arrow.wave, arrow.way_out = wave, end
            going.append(arrow)
        if not going:
            break
        standing[sorted({arrow.index for arrow in going})] = False
        waiting = [arrow for arrow in waiting if not arrow.wave]
    for arrow in waiting:  # free, and crossed in every wave worked out: it goes after them
        if arrow.path == FREE:
            arrow.wave, arrow.way_out = waves + 1, arrow.end
    return arrows


def _cross(arrow: Arrow, end: tuple[int, int], other: Arrow) -> bool:
    """True when the way out of `arrow` (from its tip to `end`) and the way out of `other` come so close that what
    travels along one would touch what travels along the other: nearer than a head's width."""
    reach = 2.5 * (arrow.stroke + other.stroke)
    a0, a1, b0, b1 = arrow.tip, end, other.tip, other.way_out
    return min(_distance(a0, b0, b1), _distance(a1, b0, b1), _distance(b0, a0, a1), _distance(b1, a0, a1)) <= reach \
        or (_side(a0, a1, b0) * _side(a0, a1, b1) < 0 and _side(b0, b1, a0) * _side(b0, b1, a1) < 0)


def _side(a: tuple[int, int], b: tuple[int, int], p: tuple[int, int]) -> float:
    """Which side of the line a-b the point lies on: the sign says the side, 0 is on the line."""
    return float((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]))


def _distance(p: tuple[int, int], a: tuple[int, int], b: tuple[int, int]) -> float:
    """From a point to the nearest point of the stretch a-b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    t = 0.0 if not length else min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _follow(arrow: Arrow, labels: Any, solid: Any, box: tuple[int, int, int, int], size: tuple[int, int],
            unseen: set[str] | frozenset[str] = frozenset(), edges: set[str] | frozenset[str] = frozenset(_SIDES)
            ) -> None:
    """Follows the straight path from an arrow's tip to the edge of the figure and records what it meets. A path
    that meets nothing and leaves the figure through one of the `unseen` sides runs on where nobody can see, and so
    does one that ends on the picture's own edge on one of the `edges` sides."""
    x0, y0, x1, y1 = box
    dx, dy = arrow.direction
    reach = int(math.hypot(x1 - x0, y1 - y0)) + 2
    gap = arrow.stroke + 2  # clear of the head's own soft edge
    steps = np.arange(gap, reach + gap, 1.0)
    side = max(1.0, round(arrow.stroke / 2))  # the path is as wide as half the line, so a near miss is a miss
    px = arrow.tip[0] + steps * dx
    py = arrow.tip[1] + steps * dy
    inside = (px >= x0) & (px <= x1) & (py >= y0) & (py <= y1)
    count = int(np.argmin(inside)) if not inside.all() else len(steps)
    arrow.path = FREE
    last = (arrow.tip[0], arrow.tip[1])
    if count:
        px, py = px[:count], py[:count]
        first = count
        hit = 0
        for offset in (0.0, side, -side):
            cx = np.clip(np.rint(px - dy * offset), 0, size[0] - 1).astype(np.intp)
            cy = np.clip(np.rint(py + dx * offset), 0, size[1] - 1).astype(np.intp)
            found = labels[cy, cx]
            where = np.nonzero(solid[found])[0]
            if len(where) and int(where[0]) < first:
                first = int(where[0])
                hit = int(found[first])
        if hit:
            arrow.path = BLOCKED
            arrow.blocked_by = hit
            arrow.end = (int(round(px[first])), int(round(py[first])))
            return
        last = (int(round(px[-1])), int(round(py[-1])))
    arrow.end = last
    # Out of the figure through a side it goes on beyond: what lies there was not seen.
    out = {side for side, leaves in (("left", dx < -0.3), ("top", dy < -0.3), ("right", dx > 0.3),
                                     ("bottom", dy > 0.3)) if leaves}
    on_edge = {side for side, at in (("left", last[0] <= 2), ("top", last[1] <= 2), ("right", last[0] >= size[0] - 3),
                                     ("bottom", last[1] >= size[1] - 3)) if at}
    if out & set(unseen) or out & on_edge & set(edges):
        arrow.path = UNSEEN
