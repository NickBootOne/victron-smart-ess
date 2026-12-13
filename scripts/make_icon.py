"""Draw the original integration icon. Needs Pillow.

A white home battery with a lightning bolt, circled by an arrow that runs from green
(cheap energy) to orange (expensive energy), on a soft blue rounded tile. The design
was sketched with ChatGPT and redrawn here as clean shapes, so it stays sharp and can be
regenerated. No Victron or Home Assistant logos.

Writes icon.png (256 px) and icon@2x.png (512 px) to the integration's local brand folder
(shown by Home Assistant >= 2026.3) and to the repository root brand folder (README/HACS).
Pass a folder to write a preview there instead.
"""

import itertools
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUTS = [ROOT / "custom_components" / "victron_smart_ess" / "brand", ROOT / "brand"]

# design grid: 1024 x 1024
TILE_TOP = (74, 138, 222)  # soft blue
TILE_BOTTOM = (46, 106, 196)
BOLT = (52, 114, 204)
WHITE = (255, 255, 255)
ARROW_STOPS = [(0.0, (46, 204, 113)), (0.58, (247, 208, 46)), (1.0, (255, 126, 40))]
ARROW_WIDTH = 64  # stroke width of the arrow body
GAP = 14  # blue gap between the arrow and the battery


def _lerp(a: tuple[int, ...], b: tuple[int, ...], t: float) -> tuple[int, ...]:
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b, strict=True))


def _arrow_colour(t: float) -> tuple[int, ...]:
    for (t0, c0), (t1, c1) in itertools.pairwise(ARROW_STOPS):
        if t <= t1:
            return _lerp(c0, c1, (t - t0) / (t1 - t0))
    return ARROW_STOPS[-1][1]


def _bezier(p0, p1, p2, p3, n: int) -> list[tuple[float, float]]:
    pts = []
    for i in range(n):
        t = i / (n - 1)
        m = 1 - t
        pts.append(
            (
                m**3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t**3 * p3[0],
                m**3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t**3 * p3[1],
            )
        )
    return pts


def _arrow_path() -> list[tuple[float, float]]:
    """Loop that starts behind the battery's left side and rises to the upper right."""
    a = _bezier((420, 640), (110, 700), (100, 890), (380, 872), 260)
    b = _bezier((380, 870), (600, 862), (780, 740), (860, 560), 260)
    return a + b[1:]


def draw(size: int) -> Image.Image:
    s = 4 * size  # supersample
    k = s / 1024
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    # rounded tile with a soft vertical gradient
    grad = Image.new("RGBA", (1, s))
    for y in range(s):
        grad.putpixel((0, y), (*_lerp(TILE_TOP, TILE_BOTTOM, y / (s - 1)), 255))
    grad = grad.resize((s, s))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), radius=200 * k, fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)

    def box(x0: float, y0: float, x1: float, y1: float) -> tuple[float, ...]:
        return (x0 * k, y0 * k, x1 * k, y1 * k)

    path = _arrow_path()
    # the loop starts behind the battery and comes out on its left side
    hidden = next(i for i, (x, _) in enumerate(path) if x < 300 - ARROW_WIDTH)

    def stroke(points, width: float, colour_at) -> None:
        """Stamp round dabs along indexed path points; colour depends on position."""
        r = width / 2 * k
        n = len(path)
        for i, (x, y) in points:
            c = colour_at(i / (n - 1))
            d.ellipse((x * k - r, y * k - r, x * k + r, y * k + r), fill=(*c, 255))

    indexed = list(enumerate(path))
    # part of the loop that passes behind the battery
    stroke(indexed[: hidden + 1], ARROW_WIDTH, _arrow_colour)

    # battery: body and terminal
    d.rounded_rectangle(box(300, 220, 724, 900), radius=78 * k, fill=(*WHITE, 255))
    d.rounded_rectangle(box(420, 140, 604, 236), radius=34 * k, fill=(*WHITE, 255))

    # lightning bolt
    bolt = [(560, 300), (420, 540), (505, 540), (455, 760), (608, 488), (520, 488)]
    d.polygon([(x * k, y * k) for x, y in bolt], fill=(*BOLT, 255))

    # arrow in front of the battery: blue gap first, then the colour
    front = indexed[hidden:]
    # the blue gap only where the arrow crosses the battery (after the loop's left end)
    leftmost = min(range(len(path)), key=lambda i: path[i][0])
    stroke(
        front[leftmost - hidden :],
        ARROW_WIDTH + 2 * GAP,
        lambda t: _lerp(TILE_TOP, TILE_BOTTOM, 0.7),
    )
    stroke(front, ARROW_WIDTH, _arrow_colour)

    # arrow head along the final direction
    (x1, y1), (x2, y2) = path[-12], path[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux
    tip = (x2 + ux * 140, y2 + uy * 140)
    half = 88
    base_l = (x2 + px * half - ux * 10, y2 + py * half - uy * 10)
    base_r = (x2 - px * half - ux * 10, y2 - py * half - uy * 10)
    head = [tip, base_l, base_r]
    d.polygon([(x * k, y * k) for x, y in head], fill=(*ARROW_STOPS[-1][1], 255))

    return img.resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    targets = [Path(sys.argv[1])] if len(sys.argv) > 1 else OUTS
    for out in targets:
        out.mkdir(parents=True, exist_ok=True)
        draw(256).save(out / "icon.png", optimize=True)
        draw(512).save(out / "icon@2x.png", optimize=True)
        print(out)
