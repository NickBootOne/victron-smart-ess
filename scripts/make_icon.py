"""Draw the original integration icon. Needs Pillow.

Writes icon.png (256 px) and icon@2x.png (512 px) to the integration's local brand folder
(shown by Home Assistant >= 2026.3) and to the repository root brand folder (README/HACS).
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUTS = [ROOT / "custom_components" / "victron_smart_ess" / "brand", ROOT / "brand"]


def draw(size: int) -> Image.Image:
    s = 4 * size  # supersample
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = s / 32
    # rounded tile
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=7 * u, fill=(21, 101, 192, 255))
    # price bars (cheap = green, expensive = orange)
    bars = [
        (4.5, 9, (102, 187, 106)),
        (8.3, 7, (102, 187, 106)),
        (21.5, 14, (255, 167, 38)),
        (25, 18, (255, 167, 38)),
    ]
    base = 28 * u
    for x, h, c in bars:
        d.rounded_rectangle(
            (x * u, base - h * u, (x + 2.6) * u, base), radius=0.8 * u, fill=(*c, 255)
        )
    # battery body + terminal
    d.rounded_rectangle(
        (12.5 * u, 6.5 * u, 19.5 * u, 26 * u), radius=1.6 * u, fill=(255, 255, 255, 255)
    )
    d.rounded_rectangle(
        (14.5 * u, 4.8 * u, 17.5 * u, 7 * u), radius=0.6 * u, fill=(255, 255, 255, 255)
    )
    # lightning bolt
    bolt = [(17.2, 9), (13.8, 16.6), (16, 16.6), (14.8, 23.5), (18.4, 14.6), (16.1, 14.6)]
    d.polygon([(x * u, y * u) for x, y in bolt], fill=(21, 101, 192, 255))
    return img.resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    for out in OUTS:
        out.mkdir(parents=True, exist_ok=True)
        draw(256).save(out / "icon.png", optimize=True)
        draw(512).save(out / "icon@2x.png", optimize=True)
        print(out)
