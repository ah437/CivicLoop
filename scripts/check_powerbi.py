"""Checks the Power BI project without Power BI.

Every field a visual or measure uses must exist in the model, every column the
model loads must exist in the sample files, and visuals must fit and not overlap.
This cannot prove that Power BI draws the report well. Only opening it can.
"""

import csv
import json
import pathlib
import re
import sys

root = pathlib.Path(__file__).parents[1] / "powerbi"
problems: list[str] = []
fields: dict[str, set[str]] = {}
measures: set[str] = set()
RESERVED = {"measures"}     # Microsoft's schemas and library accept it, but Power BI Desktop will not open the file

for path in (root / "CivicLoop.SemanticModel/definition/tables").glob("*.tmdl"):
    text = path.read_text(encoding="utf-8")
    table = path.stem
    if table.lower() in RESERVED:
        problems.append(f"Power BI Desktop refuses to open a model with a table called {table}")
    fields[table] = {m.strip("'") for m in re.findall(r"^\tcolumn (.+)$", text, re.M)}
    if table == "Figures":
        measures = set(re.findall(r"^\tmeasure '(.+?)' =", text, re.M))
        fields[table] |= measures
    for view, pairs in re.findall(r'Load\("(\w+)", \{(.+)\}\)', text):
        wanted = re.findall(r'\{"(\w+)", [^,]+, "([^"]+)"\}', pairs)
        with open(root / "sample" / f"{view}.csv", encoding="utf-8", newline="") as f:
            have = next(csv.reader(f))
        problems += [f"{table}: {view}.csv has no column {c}" for c, _ in wanted if c not in have]
        if {name for _, name in wanted} != fields[table]:
            problems.append(f"{table}: the loaded columns and the model columns differ")

dax = (root / "CivicLoop.SemanticModel/definition/tables/Figures.tmdl").read_text(encoding="utf-8")
for expression in re.findall(r"^\tmeasure '.+?' = (.+)$", dax, re.M):
    for quoted, plain, name in re.findall(r"(?:'([^']+)'|(\w+))?\[([^\]]+)\]", expression):
        table = quoted or plain
        if name not in (fields.get(table, set()) if table else measures):
            problems.append(f"measure uses {table}[{name}], which does not exist")


def used(node: object) -> list[tuple[str, str]]:
    """Every (table, field) inside a visual."""
    if isinstance(node, list):
        return [x for n in node for x in used(n)]
    if not isinstance(node, dict):
        return []
    here = [(v["Expression"]["SourceRef"]["Entity"], v["Property"]) for k, v in node.items()
            if k in ("Column", "Measure") and isinstance(v, dict) and "Entity" in v.get("Expression", {}).get("SourceRef", {})]
    return here + [x for v in node.values() for x in used(v)]


count = 0
for page in sorted((root / "CivicLoop.Report/definition/pages").glob("*/page.json")):
    size = json.loads(page.read_text(encoding="utf-8"))
    boxes: list[tuple[str, int, int, int, int]] = []
    for path in sorted(page.parent.glob("visuals/*/visual.json")):
        v, name = json.loads(path.read_text(encoding="utf-8")), f"{page.parent.name}/{path.parent.name}"
        count += 1
        problems += [f"{name}: {t}.{f} is not in the model" for t, f in used(v) if f not in fields.get(t, set())]
        p = v["position"]
        box = (name, p["x"], p["y"], p["x"] + p["width"], p["y"] + p["height"])
        if box[3] > size["width"] or box[4] > size["height"]:
            problems.append(f"{name} does not fit on the page")
        problems += [f"{name} overlaps {b[0]}" for b in boxes if box[1] < b[3] and b[1] < box[3] and box[2] < b[4] and b[2] < box[4]]
        boxes.append(box)
        if not v["visual"]["visualContainerObjects"]["general"][0]["properties"]["altText"]:
            problems.append(f"{name} has no alternative text")

print("\n".join(problems) or f"{count} visuals, {len(measures)} measures, {len(fields)} tables: no problems")
sys.exit(1 if problems else 0)
