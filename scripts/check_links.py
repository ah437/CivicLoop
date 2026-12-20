"""Fails if a document links to a file, or a heading, that does not exist."""

import pathlib
import re
import sys

root = pathlib.Path(__file__).parents[1]
pages = [p for p in root.rglob("*.md") if not {".venv", "node_modules", ".git"} & set(p.parts)]


def anchors(path: pathlib.Path) -> set[str]:
    heads = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-") for h in heads}


bad = []
for page in pages:
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
    for link in re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:src|href)="([^"]+)"', text):
        if re.match(r"[a-z]+:", link):
            continue
        name, _, anchor = link.partition("#")
        target = (page.parent / name).resolve() if name else page
        if not target.exists():
            bad.append(f"{page.relative_to(root)}: {link} does not exist")
        elif anchor and target.suffix == ".md" and anchor not in anchors(target):
            bad.append(f"{page.relative_to(root)}: no heading for {link}")
print("\n".join(bad) or f"{len(pages)} documents, every link works")
sys.exit(1 if bad else 0)
