"""Draws every CivicLoop graphic:  python design/build.py

Needs fonttools and brotli. Change a colour in kit.py and run this again to change it everywhere.
"""

import json

from kit import AMBER, BLUE, CANARY, GREEN, INK, LINE, MIST, NAVY, PINK, RED, ROOT, SOFT, WHITE, Canvas, mark, width


def logos() -> None:
    for name, ring in (("mark", NAVY), ("mark-light", WHITE)):
        (ROOT / f"web/assets/brand/{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><title>CivicLoop</title>{mark(ring)}</svg>\n', encoding="utf-8")
    for name, ring in (("logo", NAVY), ("logo-light", WHITE)):
        c = Canvas(round(78 + width("CivicLoop", 44, 800)), 64, "CivicLoop", None)
        c.mark(0, 0, 64, ring)
        c.wordmark(76, 47, 44, ring)
        c.save(f"web/assets/brand/{name}.svg")


COPIES = ((PINK, "System copy"), (CANARY, "Team copy"), (WHITE, "Resident copy"))


def sheet(c: Canvas, i: int, x: float, y: float, w: float = 360, h: float = 290) -> None:
    """One of the three copies. The resident's is in front, with the answer on it."""
    fill, label = COPIES[i]
    dx, dy = (2 - i) * 44, (2 - i) * -40
    c.rect(x + dx, y + dy, w, h, fill, INK, 6, sw=1.5)
    c.text(x + dx + 20, y + dy + 27, label, 17, 800)
    c.text(x + dx + w - 18, y + dy + 27, "CL-2026-001001", 14, 700, RED, "end", mono=True)
    if i < 2:
        return
    c.add(f'<path d="M{x} {y + 42}H{x + w}" stroke="{INK}" stroke-width="1.2"/>')
    bottom = c.para(x + 20, y + 78, "Closed. The work was not done", 23, 800, wrap=w - 40, leading=1.12)
    for head, body in (("What happened", "A crew visited but could not find the problem."),
                       ("What to do next", "Report it again with a nearby address or landmark.")):
        c.text(x + 20, bottom + 10, head, 13.5, 400, SOFT)
        bottom = c.para(x + 20, bottom + 31, body, 16, 400, wrap=w - 40, leading=1.3)


def backdrop(c: Canvas, h: int, logo: bool = True) -> None:
    """Everything on the banner except the three copies. The animated banner draws its own logo."""
    c.wards(420, h / 2 - 290, 1010, "#1b2560", "#34407f", 1, 1.4)
    top = h / 2 - 148
    if logo:
        c.mark(64, top, 62, WHITE)
    c.wordmark(140, top + 45, 43, WHITE)
    y = c.para(64, top + 132, "When a 311 request closes, the resident should know why.", 41, 800, WHITE, 590, 1.14)
    c.para(64, y + 2, "One request, followed across two enterprise systems, with a clear answer at the end.", 20, 400, "#c3cbea", 540, 1.4)
    c.text(64, h - 34, "Independent portfolio project. Not affiliated with the City of Toronto.", 15, 400, "#98a3cf")


def banner(path: str, h: int) -> None:
    c = Canvas(1280, h, "CivicLoop: when a 311 request closes, the resident should know why", NAVY, 16, None)
    backdrop(c, h)
    for i in range(3):
        sheet(c, i, 762, h / 2 - 102)
    c.save(path)


def journey() -> None:
    c = Canvas(1280, 282, "The journey of one request, in four steps")
    steps = (("message-square-text", "Report", "Salesforce", "A resident reports a missed bin. An agent opens a case."),
             ("route", "Route", "CivicLoop", "Checks for duplicates, picks the team and issues one reference number."),
             ("hard-hat", "Work", "ServiceNow", "The crew gets a work order, and closes it with a reason."),
             ("circle-check", "Answer", "CivicLoop to Salesforce", "The resident reads what happened, why, and what to do next."))
    for i, (icon, name, system, body) in enumerate(steps):
        x = 30 + i * 309
        ours = i in (1, 3)
        c.rect(x, 30, 293, 222, WHITE, INK if ours else LINE, 12, sw=2 if ours else 1.5)
        c.badge(icon, x + 50, 82, 28, NAVY if ours else "#e6eaf6", WHITE if ours else INK)
        c.text(x + 94, 77, name, 26, 800)
        c.text(x + 94, 100, system, 15.5, 400, SOFT)
        c.para(x + 24, 156, body, 19, 400, wrap=248, leading=1.42)
    for i in range(3):
        x = 30 + i * 309 + 301
        c.add(f'<circle cx="{x}" cy="82" r="17" fill="{AMBER}"/>')
        c.icon("arrow-right", x - 11, 71, 22, NAVY, 2.4)
    c.save("docs/images/journey.svg")


def problem() -> None:
    c = Canvas(1280, 420, "The same closed request: what the public record shows, and what CivicLoop shows")
    c.text(40, 54, "What the public record shows", 23, 800)
    c.rect(40, 76, 500, 304, WHITE, LINE, 10)
    for i, (k, v) in enumerate((("Type", "Garbage bin not picked up"), ("Division", "Solid Waste Management"), ("Status", "Cancelled"), ("Reason", ""))):
        y = 122 + i * 72
        c.text(66, y, k, 17, 400, SOFT)
        if v:
            c.text(190, y, v, 21, 800 if k == "Status" else 400)
        else:
            c.rect(188, y - 27, 322, 40, "#fff5f6", RED, 8, "6 5")
            c.text(204, y, "The file has no such column", 18, 600, RED)
        if i < 3:
            c.add(f'<path d="M66 {y + 26}H514" stroke="{LINE}"/>')
    c.add(f'<circle cx="590" cy="228" r="26" fill="{AMBER}"/>')
    c.icon("arrow-right", 573, 211, 34, NAVY, 2.4)
    c.text(640, 54, "What CivicLoop shows", 23, 800)
    c.rect(640, 76, 600, 304, WHITE, INK, 10, sw=2)
    c.text(1214, 112, "CL-2026-001001", 17, 700, RED, "end", mono=True)
    c.text(666, 150, "Closed. The work was not done", 29, 800)
    y = 192
    for icon, head, body in (("search-x", "What happened", "A crew visited but could not find the problem."),
                             ("message-square-text", "Note from the team", "Checked both sides of the street and the lane."),
                             ("lightbulb", "What to do next", "Report it again with a nearby address or landmark.")):
        c.icon(icon, 668, y - 5, 28, BLUE, 1.9)
        c.text(714, y + 4, head, 15, 400, SOFT)
        c.text(714, y + 28, body, 19.5, 600)
        y += 64
    c.save("docs/images/problem.svg")


def box(c: Canvas, x: float, y: float, w: float, h: float, icon: str, name: str, lines: list[str], fill: str = WHITE, stroke: str = LINE) -> None:
    c.rect(x, y, w, h, fill, stroke, 10, sw=1.8)
    c.icon(icon, x + 18, y + 17, 28, INK, 1.8)
    c.text(x + 56, y + 39, name, 22, 800)
    for i, line in enumerate(lines):
        c.text(x + 20, y + 72 + i * 24, line, 16.5, 400, INK)


def step(c: Canvas, x: float, y: float, n: int) -> None:
    c.add(f'<circle cx="{x}" cy="{y}" r="14" fill="{AMBER}"/>')
    c.text(x, y + 5.6, str(n), 16, 800, NAVY, "middle")


def architecture() -> None:
    c = Canvas(1280, 726, "Architecture: Salesforce, the CivicLoop API, PostgreSQL, the worker and ServiceNow")
    c.rect(330, 92, 620, 470, "#e9edf8", INK, 14, "8 6", 1.6)
    c.mark(350, 106, 34)
    c.text(394, 131, "CivicLoop", 22, 800, NAVY)
    box(c, 36, 226, 220, 136, "message-square-text", "Salesforce", ["The resident's case", "Simulated in this repo"])
    box(c, 1024, 226, 220, 136, "hard-hat", "ServiceNow", ["The crew's work order", "Simulated in this repo"], CANARY, "#e2c65a")
    box(c, 358, 226, 262, 150, "shield-check", "API", ["Checks who is calling", "Applies the business rules", "Refuses bad updates"])
    box(c, 660, 226, 262, 150, "send", "Worker", ["Delivers in order", "Retries with backoff", "Compares both systems"])
    box(c, 358, 438, 564, 104, "database", "PostgreSQL", ["Requests, history, inbox and outbox, saved in one transaction"], PINK, "#e3a3b1")
    box(c, 36, 604, 300, 94, "monitor", "Web UI", ["Demo, real data, operations"])
    box(c, 490, 604, 300, 94, "chart-no-axes-column", "Power BI", ["Reads reporting views only"])
    box(c, 944, 604, 300, 94, "box", "Simulators", ["Stand in for both products"])
    c.arrow("M256 294H352")
    step(c, 302, 270, 1)
    c.arrow("M489 376V432")
    c.arrow("M791 438V382")
    c.arrow("M922 294H1018")
    step(c, 982, 270, 2)
    c.arrow("M1134 226V62H566V220")
    step(c, 1134, 142, 3)
    c.add('<path d="M791 226V180H146" stroke="#e9edf8" stroke-width="9" fill="none"/>')
    c.arrow("M791 226V180H146V220")
    step(c, 280, 180, 4)
    c.arrow("M640 542V598")
    c.arrow("M296 604V346H352", SOFT, "5 5")
    x = 354
    for n, label in ((1, "New report"), (2, "Work order"), (3, "Crew updates"), (4, "Status and reason")):
        step(c, x, 30, n)
        x = c.text(x + 22, 36, label, 17, 600) + 34
    c.save("web/assets/architecture.svg")


def outage() -> None:
    frames = json.loads((ROOT / "web/assets/recordings/system-down.json").read_text(encoding="utf-8"))["frames"]
    messages = [m for m in frames[-1]["run"]["requests"][0]["system"]["messages"] if m["message"] == "create_order"]
    import datetime as dt
    at = [dt.datetime.fromisoformat(m["at"]) for m in messages]
    seconds = [(t - at[0]).total_seconds() for t in at]
    c = Canvas(1280, 372, "What happens when ServiceNow is down: three failed tries, then one that works")
    c.text(40, 54, "ServiceNow goes down while CivicLoop is sending a work order", 23, 800)
    c.text(40, 82, "Timings from a recorded run. The wait roughly doubles after each failure.", 17, 400, SOFT)
    x0, scale = 110, 1000 / seconds[-1]
    last = x0 + seconds[2] * scale
    c.rect(x0 - 50, 112, last - x0 + 150, 120, "#fdecee", None, 12)
    c.text(x0 - 34, 138, "ServiceNow answers 503", 16, 600, RED)
    c.add(f'<path d="M{x0} 186H{x0 + 1000}" stroke="{LINE}" stroke-width="4"/>')
    for i, (s, m) in enumerate(zip(seconds, messages, strict=True)):
        x, ok = x0 + s * scale, m["result"] == "SENT"
        c.badge("circle-check" if ok else "circle-x", x, 186, 21, GREEN if ok else RED)
        c.text(x, 258, f"Try {i + 1}", 18, 800, INK, "middle")
        c.text(x, 280, f"Sent at {s:.1f} s" if ok else f"{s:.1f} s", 16, 400, SOFT, "middle")
    c.icon("inbox", 40, 314, 26, BLUE, 1.9)
    c.text(78, 333, "The message sits in the outbox the whole time, so nothing is lost. Each try checks first, so only one work order is made.", 17.5, 400)
    c.save("docs/images/outage.svg")


def results() -> None:
    c = Canvas(1280, 366, "Requests left in the wrong state, out of 2,000: a simple design against CivicLoop")
    c.text(40, 54, "Requests left in the wrong state, out of 2,000", 23, 800)
    c.text(40, 82, "Messages repeated and shuffled, 30% of calls failing. Three runs of the same test for each design.", 17, 400, SOFT)
    y = 112
    for name, values, color in (("Simple design", (419, 438, 452), SOFT), ("CivicLoop", (0, 0, 0), BLUE)):
        c.text(40, y + 60, name, 21, 800)
        for i, v in enumerate(values):
            yy = y + i * 36
            c.text(232, yy + 22, f"Run {i + 1}", 15.5, 400, SOFT)
            c.rect(296, yy + 3, max(v / 452 * 860, 4), 26, color, None, 4)
            c.text(296 + max(v / 452 * 860, 4) + 12, yy + 23, str(v), 19, 800)
        y += 124
    c.save("web/assets/results.svg")


def ward_color(share: float, low: float = .08, high: float = .13) -> str:
    ramp = ["#dde3f5", "#b9c4e8", "#8f9fd6", "#6377c2", "#3f56b0", "#27387f"]
    return ramp[min(5, max(0, int((share - low) / (high - low) * 6)))]


def ward_map() -> None:
    data = json.loads((ROOT / "web/assets/wards.json").read_text(encoding="utf-8"))
    c = Canvas(1280, 668, "Share of 2025 requests that were cancelled, by ward")
    s, ox, oy = 1.0, 240, 100
    c.add(f'<g transform="translate({ox} {oy}) scale({s})" stroke="{MIST}" stroke-width="2.500" stroke-linejoin="round">'
          + "".join(f'<path d="{w["path"]}" fill="{ward_color(w["cancelled"] / w["requests"])}"/>' for w in data["wards"]) + "</g>")
    for w in data["wards"]:
        share = w["cancelled"] / w["requests"]
        c.text(ox + w["label"][0] * s, oy + w["label"][1] * s + 6, f"{100 * share:.0f}%", 16, 800, WHITE if share > .104 else INK, "middle")
    c.text(40, 54, "Share of 2025 requests that were cancelled, by ward", 23, 800)
    c.text(40, 590, "8%", 15, 400, SOFT)
    for i in range(6):
        c.rect(70 + i * 30, 576, 30, 18, ward_color(.08 + (i + .5) * .05 / 6), None, 0)
    c.text(258, 590, "13%", 15, 400, SOFT)
    c.text(40, 636, "Contains information licensed under the Open Government Licence – Toronto.", 14.5, 400, SOFT)
    c.save("docs/images/cancelled-by-ward.svg")


def app_assets() -> None:
    """Icons for the app in one file, and the tab icon."""
    import re
    symbols = []
    for path in sorted((ROOT / "design/icons").glob("*.svg")):
        inner = re.search(r"<svg.*?>(.*)</svg>", path.read_text(encoding="utf-8"), re.S)[1]
        symbols.append(f'<symbol id="{path.stem}" viewBox="0 0 24 24">{re.sub(chr(92) + "s+", " ", inner).strip()}</symbol>')
    (ROOT / "web/assets/icons.svg").write_text(
        "<!-- Lucide icons, ISC licence. See design/icons/LICENSE -->\n"
        f'<svg xmlns="http://www.w3.org/2000/svg">{"".join(symbols)}</svg>\n', encoding="utf-8")
    (ROOT / "web/assets/icon.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="{NAVY}"/>'
        f'<g transform="translate(9 9) scale(.72)">{mark(WHITE)}</g></svg>\n', encoding="utf-8")
    for color in (NAVY, BLUE, AMBER, CANARY, PINK, RED, GREEN):     # swatches for docs/brand.md
        (ROOT / f"docs/images/colour-{color[1:]}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><rect x=".5" y=".5" width="39" height="19" rx="4" '
            f'fill="{color}" stroke="{LINE}"/></svg>\n', encoding="utf-8")
    c = Canvas(1440, 420, "", None)
    c.wards(150, -150, 1500, "#1b2560", "#34407f", 1, 1.3)
    (ROOT / "web/assets/brand/city.svg").write_text(c.svg().replace("<title></title>", "").replace(' clip-path="url(#card)"', ""), encoding="utf-8")


def lanes(c: Canvas, names: list[tuple[str, str]], top: int, h: int) -> None:
    for i, (icon, name) in enumerate(names):
        y = top + i * h
        c.rect(24, y, c.w - 48, h - 10, WHITE if i % 2 == 0 else "#eceffa", LINE, 8)
        c.icon(icon, 42, y + h / 2 - 34, 26, BLUE)
        c.para(42, y + h / 2 + 16, name, 16, 800, wrap=110, leading=1.15)


def node(c: Canvas, cx: float, cy: float, text: str, kind: str = "do", w: int = 148, h: int = 74) -> None:
    """kind: do = a step, ask = a decision, good / bad = how it ends for the resident."""
    fill, stroke = {"do": (WHITE, INK), "ask": (CANARY, "#c9a93f"), "good": ("#e3f4ea", GREEN), "bad": ("#fdecee", RED)}[kind]
    c.rect(cx - w / 2, cy - h / 2, w, h, fill, stroke, 37 if kind in ("good", "bad") else 8, sw=1.8)
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if width(test, 15.5, 600) > w - 20 and line:
            lines.append(line)
            line = word
        else:
            line = test
    lines.append(line)
    for i, text_line in enumerate(lines):
        c.text(cx, cy + 5.5 + (i - (len(lines) - 1) / 2) * 19, text_line, 15.5, 600, INK, "middle")


def label(c: Canvas, x: float, y: float, text: str) -> None:
    w = width(text, 14.5, 800) + 12
    c.rect(x - w / 2, y - 15, w, 20, WHITE, None, 5)
    c.text(x, y, text, 14.5, 800, SOFT, "middle")


def process_today() -> None:
    c = Canvas(1280, 500, "How a request is handled today: duplicates and misdirected requests are often cancelled")
    lanes(c, [("user", "Resident"), ("message-square-text", "311"), ("hard-hat", "Division")], 24, 152)
    r, a, d = 96, 248, 400
    c.arrow("M236 133V248H270")
    c.arrow("M350 285V400H392")
    c.arrow("M548 400H612")
    c.arrow("M768 400H832")
    c.arrow("M988 400H1052", GREEN)
    c.arrow("M1130 363V139", GREEN)
    c.arrow("M470 363V318H700V270", RED)
    c.arrow("M910 363V318H780V270", RED)
    c.arrow("M740 211V139", RED)
    c.arrow("M662 96H318", RED, "5 5")
    node(c, 236, r, "Reports a problem")
    node(c, 740, r, "Sees Cancelled, and wonders why", "bad", 170)
    node(c, 1130, r, "Sees Completed", "good")
    node(c, 350, a, "Opens a request")
    node(c, 740, a - 8, "Request cancelled", "do", 170, 58)
    node(c, 470, d, "Already reported?", "ask")
    node(c, 690, d, "Our work?", "ask")
    node(c, 910, d, "Could the crew do it?", "ask")
    node(c, 1130, d, "Does the work")
    label(c, 578, 394, "no")
    label(c, 798, 394, "yes")
    label(c, 1018, 394, "yes")
    label(c, 560, 324, "yes")
    label(c, 862, 324, "no")
    c.arrow("M660 437V462H720V443", SOFT)
    c.text(742, 466, "If not, it's passed on, often without telling the resident", 14.5, 400, SOFT)
    label(c, 490, 90, "reports it again")
    c.save("docs/images/process-today.svg")


def process_proposed() -> None:
    c = Canvas(1280, 652, "The proposed process: one reference number, and a reason for every closing")
    lanes(c, [("user", "Resident"), ("route", "CivicLoop"), ("hard-hat", "Division"), ("scale", "Supervisor")], 24, 152)
    r, s, d, v = 96, 248, 400, 552
    c.arrow("M236 133V211")
    c.arrow("M314 248H392", GREEN)
    c.arrow("M470 211V96H989", GREEN)
    c.arrow("M236 285V400H392")
    c.arrow("M548 400H992")
    c.arrow("M470 437V470H600V275", SOFT, head=False)
    c.arrow("M600 290V248H632")
    c.arrow("M710 211V180H860V211")
    c.arrow("M860 285V330H500V363")
    c.arrow("M710 285V515")
    c.arrow("M632 552H440V443")
    c.arrow("M1040 363V285")
    c.arrow("M1070 211V139", GREEN)
    c.arrow("M1118 248H1200V400H1154", RED)
    node(c, 236, r, "Reports a problem")
    node(c, 1120, r, "Reads what happened, why, and what to do next", "good", 250)
    node(c, 236, s, "Same problem, same place, last 14 days?", "ask", 156, 78)
    node(c, 470, s, "Link the reports. One job")
    node(c, 710, s, "Moved twice already?", "ask")
    node(c, 860 + 14, s, "Same number, new work order", "do", 140)
    node(c, 1040, s, "Reason given?", "ask", 156)
    node(c, 470, d, "Our work?", "ask")
    node(c, 1076, d, "Closes it with an outcome", "do", 156)
    node(c, 710, v, "Chooses the team")
    label(c, 352, 242, "yes")
    label(c, 236, 330, "no")
    label(c, 830, 394, "yes")
    label(c, 540, 476, "no")
    label(c, 785, 186, "no")
    label(c, 710, 306, "yes")
    label(c, 1070, 178, "yes")
    label(c, 1186, 300, "no")
    c.save("docs/images/process-proposed.svg")


def sections() -> None:
    for name, icon, title, line in (
            ("architecture", "layers", "Architecture", "How the service is built, and why it's built that way"),
            ("integrations", "workflow", "Integrations", "How CivicLoop talks to Salesforce and ServiceNow"),
            ("operations", "activity", "Operations", "Running it, fixing it and keeping it secure"),
            ("product", "target", "Product", "Who it's for, what it should do, and what comes next"),
            ("business", "clipboard-list", "Business analysis", "The problem, the rules and the requirements"),
            ("docs", "file-text", "Documentation", "Everything about CivicLoop, in reading order")):
        c = Canvas(1280, 190, f"CivicLoop: {title}", NAVY, 14, None)
        c.wards(560, -190, 960, "#1b2560", "#34407f", 1, 1.4)
        c.badge(icon, 92, 95, 40, AMBER, NAVY)
        c.text(158, 92, title, 42, 800, WHITE)
        c.text(158, 126, line, 20, 400, "#c3cbea")
        c.mark(1166, 70, 50, WHITE)
        c.save(f"docs/images/section-{name}.svg")


if __name__ == "__main__":
    logos()
    app_assets()
    banner("docs/images/banner.svg", 480)
    banner("design/social-preview.svg", 640)   # saved as docs/images/social-preview.png by hand
    journey()
    problem()
    architecture()
    outage()
    results()
    ward_map()
    process_today()
    process_proposed()
    sections()
