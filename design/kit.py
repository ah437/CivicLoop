"""Colours, type and drawing helpers shared by every CivicLoop graphic.

Text is drawn as outlines, so a graphic looks the same on GitHub, in the app and
on a machine without the font. Each letter is stored once per file and reused.
"""

import json
import pathlib
import re
from functools import cache
from html import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent

NAVY, INK, SOFT, LINE, MIST, WHITE = "#141c4a", "#1d2758", "#56608a", "#c9d0e6", "#f4f6fb", "#ffffff"
AMBER, CANARY, ROSE, PINK = "#f0b429", "#fff1b3", "#ef7f95", "#fbdde4"
RED, GREEN, BLUE = "#b81f2d", "#176b3a", "#3f56b0"


@cache
def font(weight: int, mono: bool = False) -> TTFont:
    file = "overpass-mono-latin-wght-normal.woff2" if mono else "overpass-latin-wght-normal.woff2"
    return instantiateVariableFont(TTFont(HERE / "fonts" / file), {"wght": weight})


@cache
def glyph(char: str, weight: int, mono: bool) -> tuple[str, int, int]:
    f = font(weight, mono)
    name = f.getBestCmap().get(ord(char))
    if not name:
        raise ValueError(f"the font has no {char!r}")
    pen = SVGPathPen(f.getGlyphSet(), ntos=lambda v: f"{v:.0f}")
    f.getGlyphSet()[name].draw(pen)
    return pen.getCommands(), f["hmtx"][name][0], f["head"].unitsPerEm


def width(text: str, size: float, weight: int = 400, mono: bool = False) -> float:
    return sum(glyph(c, weight, mono)[1] * size / glyph(c, weight, mono)[2] for c in text)


class Canvas:
    def __init__(self, w: int, h: int, title: str, background: str | None = MIST, radius: int = 16, border: str | None = LINE):
        self.w, self.h, self.radius, self.title, self.body, self.glyphs = w, h, radius, title, [], {}
        if background:
            edge = f' stroke="{border}" stroke-width="1.5"' if border else ""
            self.add(f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{radius}" fill="{background}"{edge}/>')

    def add(self, svg: str) -> None:
        self.body.append(svg)

    def text(self, x: float, y: float, text: str, size: float = 18, weight: int = 400, fill: str = INK,
             anchor: str = "start", mono: bool = False) -> float:
        """Draw one line with its baseline at y. Returns the x where it ends."""
        total = width(text, size, weight, mono)
        x -= {"start": 0, "middle": total / 2, "end": total}[anchor]
        out = []
        for c in text:
            d, advance, em = glyph(c, weight, mono)
            if d:
                key = self.glyphs.setdefault((d, em), f"g{len(self.glyphs)}")
                out.append(f'<use href="#{key}" transform="translate({x:.1f} {y:.1f}) scale({size / em:.5f} {-size / em:.5f})"/>')
            x += advance * size / em
        self.add(f'<g fill="{fill}">{"".join(out)}</g>')
        return x

    def para(self, x: float, y: float, text: str, size: float = 18, weight: int = 400, fill: str = INK,
             wrap: float = 400, leading: float = 1.4, anchor: str = "start") -> float:
        """Draw wrapped text. Returns the baseline for the next line."""
        line = ""
        for word in [*text.split(), None]:
            test = f"{line} {word}".strip() if word else ""
            if word and width(test, size, weight) <= wrap:
                line = test
                continue
            self.text(x, y, line, size, weight, fill, anchor)
            y += size * leading
            line = word or ""
        return y

    def rect(self, x: float, y: float, w: float, h: float, fill: str = WHITE, stroke: str | None = LINE, r: float = 10,
             dash: str = "", sw: float = 1.5) -> None:
        edge = f' stroke="{stroke}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") if stroke else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"{edge}/>')

    def icon(self, name: str, x: float, y: float, size: float = 24, color: str = INK, sw: float = 1.8) -> None:
        raw = (HERE / "icons" / f"{name}.svg").read_text(encoding="utf-8")
        inner = re.search(r"<svg.*?>(.*)</svg>", raw, re.S)[1]
        inner = re.sub(r"\s+", " ", inner).strip()
        self.add(f'<g transform="translate({x} {y}) scale({size / 24:.4f})" fill="none" stroke="{color}" stroke-width="{sw}" '
                 f'stroke-linecap="round" stroke-linejoin="round">{inner}</g>')

    def badge(self, name: str, cx: float, cy: float, r: float = 28, fill: str = NAVY, color: str = WHITE) -> None:
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>')
        self.icon(name, cx - r * .55, cy - r * .55, r * 1.1, color)

    def arrow(self, d: str, color: str = INK, dash: str = "", sw: float = 2.2, head: bool = True) -> None:
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round"'
                 + (f' stroke-dasharray="{dash}"' if dash else "") + (f' marker-end="url(#a{color[1:]})"' if head else "") + "/>")
        if head:
            self.heads = getattr(self, "heads", set()) | {color}

    def pill(self, x: float, y: float, text: str, fill: str, color: str, size: float = 15, anchor: str = "start") -> float:
        w = width(text, size, 600) + size * 1.4
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        self.rect(x, y - size * 1.22, w, size * 1.75, fill, None, size)
        self.text(x + size * .7, y, text, size, 600, color)
        return x + w

    def mark(self, x: float, y: float, size: float, ring: str = NAVY) -> None:
        self.add(f'<g transform="translate({x} {y}) scale({size / 64:.4f})">{mark(ring)}</g>')

    def wordmark(self, x: float, y: float, size: float, fill: str = NAVY) -> float:
        return self.text(x, y, "CivicLoop", size, 800, fill)

    def wards(self, x: float, y: float, w: float, fill: str, stroke: str, opacity: float = 1, sw: float = 1.5) -> None:
        data = json.loads((ROOT / "web/assets/wards.json").read_text(encoding="utf-8"))
        s = w / data["size"][0]
        paths = "".join(f'<path d="{p["path"]}"/>' for p in data["wards"])
        self.add(f'<g clip-path="url(#card)"><g transform="translate({x} {y}) scale({s:.4f})" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="{sw / s:.2f}" stroke-linejoin="round" opacity="{opacity}">{paths}</g></g>')

    def svg(self) -> str:
        defs = f'<clipPath id="card"><rect x=".75" y=".75" width="{self.w - 1.5}" height="{self.h - 1.5}" rx="{self.radius}"/></clipPath>'
        defs += "".join(f'<path id="{k}" d="{d}"/>' for (d, _), k in self.glyphs.items())
        defs += "".join(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="8.500" refY="5" markerWidth="6.500" markerHeight="6.500" '
                        f'orient="auto"><path d="M0 .5 9.500 5 0 9.500z" fill="{c}"/></marker>' for c in sorted(getattr(self, "heads", ())))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img">'
                f"<title>{escape(self.title)}</title><defs>{defs}</defs>{''.join(self.body)}</svg>\n")

    def save(self, path: str) -> None:
        target = ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.svg(), encoding="utf-8")
        print(f"{path}  {len(self.svg()) / 1024:.0f} KB")


def mark(ring: str = NAVY) -> str:
    """The loop: one segment for each copy of the request, closed by the tick."""
    return (f'<path d="M14.46 15.75A24 24 0 0 1 46.860 12.750" fill="none" stroke="{ring}" stroke-width="8"/>'
            f'<path d="M11.390 44.100A24 24 0 0 1 11.820 19.240" fill="none" stroke="{ROSE}" stroke-width="8"/>'
            f'<path d="M50.970 46.750A24 24 0 0 1 14.170 47.950" fill="none" stroke="{AMBER}" stroke-width="8"/>'
            f'<path d="M21 31.500l9.500 9.800L55.500 15" fill="none" stroke="{ring}" stroke-width="8"/>')
