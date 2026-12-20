"""Copies the website to a folder that works without the service, for GitHub Pages.

    python scripts/build_static_site.py _site
"""

import pathlib
import shutil
import sys

web, out = pathlib.Path(__file__).parents[1] / "web", pathlib.Path(sys.argv[1])
shutil.copytree(web, out, dirs_exist_ok=True)
for page in out.glob("*.html"):
    text = page.read_text(encoding="utf-8")
    page.write_text(text.replace('<html lang="en-CA">', '<html lang="en-CA" data-mode="saved">'), encoding="utf-8")
(out / ".nojekyll").touch()
print(f"built {out}")
