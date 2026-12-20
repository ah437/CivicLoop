// Real public data. Uses the service, or saved figures when the service is not there.
import { $, api, h, icon, number, percent, saved, svg } from "./lib.js";

async function load(city) {
  if (!saved()) {
    try { return await api(`public/v1/open-data/${city}?top=50`); } catch { /* use the saved figures */ }
  }
  return (await fetch(`assets/recordings/${city}.json`)).json();
}

function bars(rows, total, { mark, label = (r) => `${number(r.requests)} (${percent(r.requests, total)})` } = {}) {
  const most = Math.max(...rows.map((r) => r.size ?? r.requests));
  return h("ul", { class: "bars" }, rows.map((r) => {
    const bar = h("span", { class: "bar" });
    bar.style.width = `${(62 * (r.size ?? r.requests)) / most}%`;
    return h("li", { class: mark === r.name ? "mark" : "", title: `${r.name}: ${label(r)}` },
      h("span", {}, r.name || "Not given"), h("span", { class: "run" }, bar, h("span", { class: "value" }, label(r))));
  }));
}

const RAMP = ["#dde3f5", "#b9c4e8", "#8f9fd6", "#6377c2", "#3f56b0", "#27387f"], LOW = 0.08, HIGH = 0.13;
const shade = (share) => RAMP[Math.min(5, Math.max(0, Math.floor(((share - LOW) / (HIGH - LOW)) * 6)))];

function map(data) {
  const detail = h("output", {});
  const tell = (w) => detail.replaceChildren(h("b", {}, w.name), `Ward ${w.no}`, h("br"), `${number(w.cancelled)} of ${number(w.requests)} cancelled`, h("br"), percent(w.cancelled, w.requests));
  const most = [...data.wards].sort((a, b) => b.cancelled / b.requests - a.cancelled / a.requests);
  tell(most[0]);
  const shapes = data.wards.map((w) => svg("path", { d: w.path, fill: shade(w.cancelled / w.requests), tabindex: "0", role: "img",
    "aria-label": `${w.name}: ${percent(w.cancelled, w.requests)} cancelled`, onmouseenter: () => tell(w), onfocus: () => tell(w) }));
  const scale = h("div", { class: "legend", "aria-hidden": "true" }, RAMP.map((color) => { const i = h("i"); i.style.background = color; return i; }));
  return h("section", { class: "sheet" }, h("h2", {}, icon("map-pin"), "It happens in every ward"),
    h("p", {}, `The share of requests cancelled runs from ${percent(most.at(-1).cancelled, most.at(-1).requests)} in ${most.at(-1).name} to ${percent(most[0].cancelled, most[0].requests)} in ${most[0].name}. The file doesn’t say what explains the difference.`),
    h("div", { class: "map" }, svg("svg", { viewBox: `0 0 ${data.size.join(" ")}`, role: "group", "aria-label": "Map of Toronto’s 25 wards" }, shapes),
      h("div", {}, detail, scale, h("div", { class: "legend-ends" }, h("span", {}, "8%"), h("span", {}, "13%")))),
    h("details", {}, h("summary", {}, "See the figures as a table"), h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ["Ward", "Requests", "Cancelled", "Share"].map((x) => h("th", { scope: "col" }, x)))),
      h("tbody", {}, most.map((w) => h("tr", {}, h("td", {}, w.name), h("td", {}, number(w.requests)), h("td", {}, number(w.cancelled)), h("td", {}, percent(w.cancelled, w.requests)))))))),
    h("p", { class: "source" }, `${data.source} ${data.no_ward.requests} requests have no ward.`));
}

const source = (s) => h("p", { class: "source" }, `Source: ${s.file_name}, ${number(s.row_count)} rows. ${s.provenance}`);

try {
  const t = await load("toronto"), total = t.source.row_count;
  const cancelled = t.by_status.find((s) => s.name === "Cancelled").requests;
  const types = t.by_type.filter((r) => r.requests >= 2000).map((r) => ({ ...r, size: r.cancelled / r.requests }))
    .sort((a, b) => b.size - a.size).slice(0, 10);
  $("#toronto").replaceChildren(h("div", { class: "two" },
    h("section", { class: "sheet" }, h("h2", {}, icon("circle-x"), `${number(cancelled)} of Toronto’s 2025 requests were cancelled, with no reason given`),
      h("p", {}, `That is ${percent(cancelled, total)} of ${number(total)} requests residents made. The file has no column for a reason.`),
      bars(t.by_status, total, { mark: "Cancelled" }), source(t.source)),
    h("section", { class: "sheet" }, h("h2", {}, icon("chart-no-axes-column"), "Where cancelling is most common"),
      h("p", {}, "Share cancelled, among the most-used request types with at least 2,000 requests. A high share is not proof of a problem: some reports are duplicates, and some get fixed first. The file does not say which."),
      bars(types, total, { label: (r) => `${percent(r.cancelled, r.requests)} of ${number(r.requests)}` }))));
} catch {
  $("#toronto").replaceChildren(h("p", { class: "sheet" }, "Toronto’s figures did not load. Reload the page to try again."));
}
try {
  $("#wards").replaceChildren(map(await (await fetch("assets/wards.json")).json()));
} catch { /* the figures above stand on their own */ }
try {
  const v = await load("vancouver");
  $("#vancouver").replaceChildren(h("section", { class: "sheet" }, h("h2", {}, icon("badge-check"), "Vancouver publishes a reason"),
    h("p", {}, "So a Canadian city can do it. These are the closing reasons in a sample of Vancouver’s file. The sample shows which reasons exist. It is too small a slice to say how common each one is across the city."),
    bars(v.by_reason.filter((r) => !["", "Unknown", "N/A"].includes(r.name)), v.source.row_count, { label: (r) => number(r.requests) }), source(v.source)));
} catch { /* the Toronto section stands on its own */ }
