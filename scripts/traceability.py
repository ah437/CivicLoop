"""Lists which test proves which requirement. Fails if one has no test.

    python scripts/traceability.py           writes docs/business/traceability.md
    python scripts/traceability.py --check   fails if that file is out of date
"""

import ast
import pathlib
import re
import sys

root = pathlib.Path(__file__).parents[1]
target = root / "docs/business/traceability.md"
text = (root / "docs/business/requirements.md").read_text(encoding="utf-8")
requirements = re.findall(r"^\| ((?:FR|NFR)-\d\d) \| (.+?) \|", text, re.M)
proof: dict[str, list[str]] = {r: [] for r, _ in requirements}
# Checked by a script in the build instead of a Python test.
proof.get("NFR-03", []).append("`scripts/load_test.py`, in the *containers* job")
proof.get("NFR-08", []).append("`scripts/backup.sh` and `scripts/restore.sh`, in the *containers* job")

for path in sorted((root / "tests").glob("test_*.py")):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            for mark in node.decorator_list:
                if isinstance(mark, ast.Call) and ast.unparse(mark.func) == "pytest.mark.req":
                    for arg in mark.args:
                        if arg.value not in proof:  # type: ignore[attr-defined]
                            sys.exit(f"{path.name}: {node.name} names an unknown requirement {arg.value}")  # type: ignore[attr-defined]
                        proof[arg.value].append(f"[{node.name.removeprefix('test_').replace('_', ' ')}](../../tests/{path.name}#L{node.lineno})")  # type: ignore[attr-defined]

missing = [r for r, tests in proof.items() if not tests]
if missing:
    sys.exit(f"no test for: {', '.join(missing)}")
lines = ["# Traceability", "", "Written by `scripts/traceability.py` from the marks on the tests. Do not edit.", "",
         f"{len(requirements)} requirements, all with at least one test.", "", "| Requirement | Proved by |", "|---|---|"]
lines += [f"| **{r}** {title} | {'<br>'.join(proof[r])} |" for r, title in requirements]
new = "\n".join(lines) + "\n"
if "--check" in sys.argv:
    if target.read_text(encoding="utf-8") != new:
        sys.exit("docs/business/traceability.md is out of date; run: python scripts/traceability.py")
else:
    target.write_text(new, encoding="utf-8")
print(f"{len(requirements)} requirements, all with a test")
