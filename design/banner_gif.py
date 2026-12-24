"""Draws the animated README banner:  python design/banner_gif.py

Needs what build.py needs, plus Pillow and rsvg-convert. The three copies slide in while
the loop in the logo closes. The first frame is the finished banner, so it still reads
well anywhere that shows a GIF as a still image.
"""

import io
import subprocess

from build import backdrop, sheet
from kit import AMBER, NAVY, ROOT, ROSE, WHITE, Canvas
from PIL import Image

FPS, H = 20, 480
OUT = "docs/images/banner.gif"
# The logo's strokes: path, colour, length, and when each one is drawn
STROKES = (("M11.820 19.240A24 24 0 0 0 11.390 44.100", ROSE, 26.3, 3.9),
           ("M14.170 47.950A24 24 0 0 0 50.970 46.750", AMBER, 42, 4.7),
           ("M46.860 12.750A24 24 0 0 0 14.460 15.750", WHITE, 35.7, 5.5),
           ("M21 31.500l9.500 9.800L55.500 15", WHITE, 50.2, 6.4))
ARRIVE = (3.9, 4.7, 5.5)   # system, team, resident
LEAVE, START, END = 3.2, 3.15, 7.05


def ease(t: float, start: float, length: float) -> float:
    p = min(1, max(0, (t - start) / length))
    return 1 - (1 - p) ** 3


def shown(t: float, start: float, length: float) -> float:
    """1 while the finished banner holds, 0 once it clears, then back up to 1."""
    return 1 - min(1, max(0, (t - LEAVE) / .4)) ** 2 if t < LEAVE + .5 else ease(t, start, length)


def frame(t: float) -> str:
    c = Canvas(1280, H, "CivicLoop", NAVY, 16, None)
    backdrop(c, H, logo=False)
    c.add(f'<g transform="translate(64 {H / 2 - 148}) scale({62 / 64:.4f})" fill="none" stroke-width="8">')
    for d, colour, length, start in STROKES:
        p = shown(t, start, .6)
        if p > 0:
            c.add(f'<path d="{d}" stroke="{colour}" stroke-dasharray="{length * p:.2f} 99"/>')
    c.add("</g>")
    c.add('<g clip-path="url(#card)">')
    for i, start in enumerate(ARRIVE):
        c.add(f'<g transform="translate({(1 - shown(t, start, .7)) * 560:.1f} 0)">')
        sheet(c, i, 762, H / 2 - 102)
        c.add("</g>")
    c.add("</g>")
    return c.svg()


def picture(t: float) -> Image.Image:
    png = subprocess.run(["rsvg-convert"], input=frame(t).encode(), capture_output=True, check=True).stdout  # noqa: S607
    return Image.open(io.BytesIO(png)).convert("RGBA")


if __name__ == "__main__":
    # Hold the finished banner, play the moving part, then hold again as it loops.
    moving = [picture(n / FPS) for n in range(int(FPS * START), int(FPS * END) + 1)]
    corners = moving[0].getchannel("A").point(lambda a: 255 if a < 128 else 0)
    sample = Image.new("RGB", (1280, H * 4))
    for n, at in enumerate((0, 20, 45, len(moving) - 1)):
        sample.paste(moving[at].convert("RGB"), (0, H * n))
    palette = sample.quantize(127, dither=Image.Dither.NONE)
    frames = []
    for rgba in moving:
        flat = Image.new("RGBA", rgba.size, NAVY)
        flat.alpha_composite(rgba)
        p = flat.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
        p.paste(127, mask=corners)
        frames.append(p)
    times = [3000] + [1000 // FPS] * (len(frames) - 2) + [2000]
    frames[0].save(ROOT / OUT, save_all=True, append_images=frames[1:], duration=times, loop=0,
                   transparency=127, disposal=1, optimize=False)
    print(f"{OUT}  {(ROOT / OUT).stat().st_size / 1024:.0f} KB")
