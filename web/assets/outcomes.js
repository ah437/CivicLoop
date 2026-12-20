// Real public data. Uses the service, or saved figures when the service is not there.
import { $, api, h, number, percent } from "./lib.js";

async function load(city) {
  if (document.documentElement.dataset.mode !== "saved") {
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
      h("span", {}, r.name || "Not given"), h("span", { class: "track" }, bar, h("span", { class: "value" }, label(r))));
  }));
}

const source = (s) => h("p", { class: "source" }, `Source: ${s.file_name}, ${number(s.row_count)} rows. ${s.provenance}`);

try {
  const t = await load("toronto"), total = t.source.row_count;
  const cancelled = t.by_status.find((s) => s.name === "Cancelled").requests;
  const types = t.by_type.filter((r) => r.requests >= 2000).map((r) => ({ ...r, size: r.cancelled / r.requests }))
    .sort((a, b) => b.size - a.size).slice(0, 10);
  $("#toronto").replaceChildren(h("div", { class: "two" },
    h("section", { class: "sheet" }, h("h2", {}, `${number(cancelled)} of Toronto’s 2025 requests say only “Cancelled”`),
      h("p", {}, `That is ${percent(cancelled, total)} of ${number(total)} requests residents made. The file has no column that says why.`),
      bars(t.by_status, total, { mark: "Cancelled" }), source(t.source)),
    h("section", { class: "sheet" }, h("h2", {}, "Where cancelling is most common"),
      h("p", {}, "Share cancelled, among the most-used request types with at least 2,000 requests. A high share is not proof of a problem: some reports are duplicates, and some get fixed first. The file does not say which."),
      bars(types, total, { label: (r) => `${percent(r.cancelled, r.requests)} of ${number(r.requests)}` }))));
} catch {
  $("#toronto").replaceChildren(h("p", { class: "sheet" }, "Toronto’s figures did not load. Reload the page to try again."));
}
try {
  const v = await load("vancouver");
  $("#vancouver").replaceChildren(h("section", { class: "sheet" }, h("h2", {}, "Vancouver publishes a reason"),
    h("p", {}, "So a Canadian city can do it. These are the closing reasons in a sample of Vancouver’s file. The sample shows which reasons exist. It is too small a slice to say how common each one is across the city."),
    bars(v.by_reason.filter((r) => !["", "Unknown", "N/A"].includes(r.name)), v.source.row_count, { label: (r) => number(r.requests) }), source(v.source)));
} catch { /* the Toronto section stands on its own */ }
