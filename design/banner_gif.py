"""Films the README banner:  python design/banner_gif.py

The scene is banner.html, and this turns it into a GIF. Needs Playwright with Chromium, Pillow,
NumPy and gifsicle. Every movement in the scene repeats a whole number of times in 12 seconds,
so the last frame runs straight into the first. The film opens on the finished request, so it
still reads well anywhere that shows a GIF as a still image.
"""

import io
import json
import os
import re
import subprocess

import numpy as np
from kit import HERE, ROOT, mark
from PIL import Image
from playwright.sync_api import sync_playwright

SECONDS, DELAY, OPENS_AT = 12, 3, 10.2   # DELAY is in hundredths of a second: 3 is 33 frames a second
W, H, COLOURS = 1280, 640, 255
OUT = ROOT / "docs/images/banner.gif"
PINNED = ("141c4a", "1b2560", "3a478c", "34407f", "26317a", "3f56b0", "1d2758", "56608a", "c9d0e6", "edf0fa", "e6eaf6", "ffffff",
          "f0b429", "fff1b3", "e2c65a", "fbdde4", "e3a3b1", "b81f2d", "176b3a", "2c8a54", "e3f4ea", "6fc393", "ef7f95", "c3cbea", "98a3cf")


def data() -> str:
    inner = {f.stem: re.sub(r"\s+", " ", re.search(r"<svg.*?>(.*)</svg>", f.read_text(encoding="utf-8"), re.S)[1]).strip()
             for f in (HERE / "icons").glob("*.svg")}
    wards = json.loads((ROOT / "web/assets/wards.json").read_text(encoding="utf-8"))["wards"]
    logo = (ROOT / "web/assets/brand/logo-light.svg").read_text(encoding="utf-8")
    return "window.DATA = " + json.dumps({"icons": inner, "wards": wards, "logo": logo, "mark": mark()})


def film(times: list[float]) -> list[np.ndarray]:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME"))
        page = browser.new_page(viewport={"width": W, "height": H})
        page.add_init_script(data())
        page.goto((HERE / "banner.html").as_uri())
        page.evaluate("document.fonts.ready")
        frames = []
        for t in times:
            page.evaluate("t => draw(t)", t)
            frames.append(np.asarray(Image.open(io.BytesIO(page.screenshot())).convert("RGB")))
        browser.close()
    return frames


def palette(frames: list[np.ndarray]) -> np.ndarray:
    """The brand colours exactly, then the best fit for the edges and fades between them."""
    pinned = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in PINNED], np.float32)
    seen, count = np.unique(np.concatenate([f.reshape(-1, 3) for f in frames[::9]]), axis=0, return_counts=True)
    seen, weight = seen.astype(np.float32), np.sqrt(count)
    rest = seen[np.argsort(-weight)][len(pinned):][:: max(1, len(seen) // 4000)][:COLOURS - len(pinned)]
    for _ in range(14):
        every = np.concatenate([pinned, rest])
        near = nearest(seen, every)
        for i in range(len(rest)):
            mine = near == i + len(pinned)
            if mine.any():
                rest[i] = np.average(seen[mine], axis=0, weights=weight[mine])
            else:   # an unused colour moves to the worst-served one
                rest[i] = seen[np.argmax(((seen - every[near]) ** 2).sum(1) * weight * np.random.default_rng(i).random(len(seen)))]
    return np.concatenate([pinned, rest]).round().astype(np.uint8)


def nearest(colours: np.ndarray, table: np.ndarray) -> np.ndarray:
    table = table.astype(np.float32)
    return np.concatenate([((c[:, None] - table) ** 2).sum(2).argmin(1) for c in np.array_split(colours.astype(np.float32), len(colours) // 4096 + 1)])


def corners() -> np.ndarray:
    y, x = np.mgrid[:H, :W] + .5
    dx, dy = np.maximum(np.maximum(16 - x, x - W + 16), 0), np.maximum(np.maximum(16 - y, y - H + 16), 0)
    return dx ** 2 + dy ** 2 > 16 ** 2


if __name__ == "__main__":
    count = SECONDS * 100 // DELAY
    shots = film([OPENS_AT + n * SECONDS / count for n in range(count)])
    table, known, clear = palette(shots), {}, corners()
    flat = [*table.flatten().tolist(), *[0] * (768 - table.size)]
    images = []
    for shot in shots:
        code = shot.astype(np.uint32) @ np.array([65536, 256, 1], np.uint32)
        values, where = np.unique(code, return_inverse=True)
        new = np.array([v for v in values.tolist() if v not in known], np.uint32)
        if len(new):
            known.update(zip(new.tolist(), nearest(np.stack([new >> 16, new >> 8 & 255, new & 255], 1), table).tolist(), strict=True))
        index = np.array([known[v] for v in values.tolist()], np.uint8)[where].reshape(H, W)
        index[clear] = 255
        image = Image.fromarray(index, "P")
        image.putpalette(flat)
        images.append(image)
    images[0].save(OUT, save_all=True, append_images=images[1:], duration=DELAY * 10, loop=0, transparency=255, disposal=1, optimize=False)
    subprocess.run([os.environ.get("GIFSICLE", "gifsicle"), "-O3", "--batch", OUT], check=True)  # noqa: S603
    print(f"docs/images/banner.gif  {count} frames  {OUT.stat().st_size / 1024:.0f} KB")
