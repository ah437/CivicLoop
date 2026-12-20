// The operations page: find what is stuck, see why, and put it right.
import { $, ApiError, api, h, icon, number, pill, when } from "./lib.js";
import { threeCopies } from "./copies.js";

const app = $("#app"), dialog = $("#ask"), base = "console/v1/";
let user = null, timer = 0;

function ask(title, fields, confirm) {
  const form = $("form", dialog);
  $("h2", dialog).textContent = title;
  form.replaceChildren(...fields, h("div", { class: "row-actions" }, h("button", { value: "ok" }, confirm),
    h("button", { class: "quiet", value: "", formnovalidate: true }, "Keep as it is")));
  dialog.returnValue = "";
  dialog.showModal();
  return new Promise((done) => dialog.addEventListener("close", () => done(dialog.returnValue ? Object.fromEntries(new FormData(form)) : null), { once: true }));
}

const textField = (label, name, hint) => h("label", {}, label, h("input", { type: "text", name, required: true, minlength: 5, maxlength: 300, placeholder: hint }));

async function act(work) {
  const line = $("#result");
  try { line.textContent = await work(); line.className = "ok"; } catch (e) { line.textContent = e.message; line.className = "problem"; }
  await dashboard(true);
}

function table(head, rows, empty) {
  if (!rows.length) return h("p", { class: "empty" }, empty);
  return h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, head.map((c) => h("th", { scope: "col" }, c)))),
    h("tbody", {}, rows.map((cells) => h("tr", {}, cells.map((c) => h("td", {}, c ?? "")))))));
}

const open = (reference) => (reference ? h("a", { href: `#${reference}` }, reference) : "unknown");

function parkedRow(p) {
  const url = `${base}parked/${p.id}/`;
  return [open(p.reference), `${p.target === "CRM" ? "Salesforce" : "ServiceNow"}: ${p.operation.replace("_", " ")}`, p.last_error,
    `${p.attempts === 1 ? "1 try" : `${p.attempts} tries`}, ${p.behind} waiting behind`,
    user.role === "operator" ? h("div", { class: "row-actions" },
      h("button", { class: "small", onclick: () => act(async () => { await api(`${url}replay`, { method: "POST" }); return `Message ${p.id} will be sent again now.`; }) }, icon("rotate-ccw"), "Send again"),
      h("button", { class: "small quiet", onclick: async () => {
        const answer = await ask("Skip this message?", [h("p", {}, "It will never be sent. The messages behind it will go. This cannot be undone."), textField("Why is it safe to skip?", "reason", "A newer update follows")], "Skip message");
        if (answer) act(async () => { await api(`${url}skip`, { method: "POST", body: answer }); return `Message ${p.id} was skipped.`; });
      } }, "Skip")) : "Look only"];
}

async function review(r, rules) {
  const pick = h("select", { name: "division" }, rules.divisions.map((d) => h("option", { value: d.code }, d.name)));
  const answer = await ask(`Choose a team for ${r.reference}`, [h("label", {}, "Team", pick), textField("Why this team?", "reason", "Site visit confirmed a leak")], "Assign team");
  if (answer) act(async () => { await api(`${base}requests/${r.reference}/assign`, { method: "POST", body: answer }); return `${r.reference} has a team.`; });
}

async function dashboard(keepLine = false) {
  const [s, parked, refused, recent, rules] = await Promise.all([api(`${base}summary`), api(`${base}parked`), api(`${base}refused`), api(`${base}recent`), api("public/v1/rules")]);
  const line = keepLine && $("#result") ? $("#result") : h("p", { id: "result", role: "status" });
  const down = s.health.filter((x) => !x.healthy), faults = s.reconciliation.flatMap((r) => r.differences.map((d) => ({ ...d, system: r.system })));
  const stat = (symbol, label, value, alert) => h("div", { class: alert ? "alert" : "" }, h("dt", {}, label), icon(symbol), h("dd", {}, value));
  app.replaceChildren(...[
    h("div", { class: "bar-top" }, h("p", {}, `Signed in as ${user.username}. ${user.role === "operator" ? "You can make changes." : "You can look, but not change anything."}`),
      h("button", { class: "small quiet", onclick: () => dashboard() }, icon("refresh-cw"), "Refresh"),
      h("button", { class: "small quiet", onclick: async () => { await api(`${base}session`, { method: "DELETE" }); user = null; signIn(); } }, icon("log-out"), "Sign out")),
    h("dl", { class: "answer" },
      stat("triangle-alert", "Stopped, need you", number(s.messages.parked), s.messages.parked > 0), stat("server", "Systems down", down.length ? down.map((d) => d.component).join(", ") : "None", down.length > 0),
      stat("clock-3", "Sent within 60 seconds, last 24 hours", s.messages.sent_24h ? `${number(s.messages.on_time_24h)} of ${number(s.messages.sent_24h)}` : "Nothing sent"),
      stat("inbox", "Waiting to be sent", number(s.messages.waiting))),
    line,
    h("section", { class: "sheet" }, h("h2", {}, icon("triangle-alert"), "Stopped messages"), table(["Request", "Message", "What went wrong", "State", "Action"], parked.map(parkedRow), "Nothing is stopped.")),
    s.reviews.length > 0 && h("section", { class: "sheet" }, h("h2", {}, icon("scale"), "Requests waiting for a supervisor"), table(["Request", "Problem", "Last team", "Action"],
      s.reviews.map((r) => [open(r.reference), r.problem, r.division, user.role === "operator" ? h("button", { class: "small", onclick: () => review(r, rules) }, "Choose a team") : "Look only"]), "")),
    h("section", { class: "sheet" }, h("h2", {}, icon("search"), "Find a request"),
      h("form", { class: "inline", onsubmit: find }, h("label", {}, "Reference, trace number, case or work order", h("input", { type: "search", name: "q", required: true, minlength: 3 })), h("button", {}, "Find")),
      h("div", { id: "found" }, requests(recent))),
    h("div", { class: "two" },
      h("section", { class: "sheet" }, h("h2", {}, icon("activity"), "Systems"), table(["System", "State", "Last check", "Answered in"], s.health.map((x) => [x.component, x.healthy ? pill("ok", "Up", "circle-check") : pill("bad", "Down", "circle-x"), x.healthy ? when(x.checked_at) : x.detail, `${x.latency_ms} ms`]), "The worker has not checked yet. Is it running?")),
      h("section", { class: "sheet" }, h("h2", {}, icon("scale"), "Do the systems agree?"), table(["System", "Match", "On the way", "Faults"], s.reconciliation.map((r) => [r.system === "CRM" ? "Salesforce" : "ServiceNow", `${number(r.matched)} of ${number(Math.max(r.ours, r.theirs))}`, r.in_flight, r.differences.length ? pill("bad", r.differences.length, "circle-x") : pill("ok", "None", "circle-check")]), "Not compared yet."),
        faults.length > 0 && h("ul", { class: "faults" }, faults.slice(0, 10).map((f) => h("li", { class: "bad" }, `${f.key}: ${f.problem}`))))),
    h("section", { class: "sheet" }, h("h2", {}, icon("circle-x"), "Refused messages"), h("p", {}, "The sender broke a rule. Fix the cause there, and the same message can be sent again."),
      table(["Request", "From", "Message", "Reason", "Received"], refused.map((m) => [open(m.reference), m.source === "CRM" ? "Salesforce" : "ServiceNow", h("code", {}, m.kind), m.reason, when(m.received_at)]), "Nothing was refused."))].filter(Boolean));
  clearTimeout(timer);
  timer = setTimeout(() => { if (user && !location.hash && !dialog.open && !document.hidden && !$("input[name=q]")?.value) dashboard(true).catch(failed); }, 15000);
}

const requests = (rows) => table(["Request", "Status", "Reported", "Salesforce case", "Trace number"], rows.map((r) => [open(r.reference), pill({ Closed: "ok", Received: "" }[r.status] ?? "info", r.status), when(r.created_at), h("code", {}, r.crm_case_id), h("code", {}, r.trace_id)]), "No request matches. Check the number and try again.");

async function find(event) {
  event.preventDefault();
  try { $("#found").replaceChildren(requests(await api(`${base}search?${new URLSearchParams(new FormData(event.target))}`))); } catch (e) { failed(e); }
}

async function detail(reference) {
  clearTimeout(timer);
  const r = await api(`${base}requests/${encodeURIComponent(reference)}`);
  app.replaceChildren(h("a", { class: "back", href: "#" }, icon("rotate-ccw"), "Back to all messages"), h("section", { class: "copies", "data-show": "system" }, threeCopies(r)));
}

function signIn(problem = "") {
  clearTimeout(timer);
  const line = h("p", { class: "problem", role: "alert" }, problem);
  app.replaceChildren(h("form", { class: "panel signin", onsubmit: async (event) => {
      event.preventDefault();
      try { user = await api(`${base}session`, { method: "POST", body: Object.fromEntries(new FormData(event.target)) }); await route(); } catch (e) { line.textContent = e.message; }
    } }, h("label", {}, "Name", h("input", { type: "text", name: "username", autocomplete: "username", required: true })),
    h("label", {}, "Password", h("input", { type: "password", name: "password", autocomplete: "current-password", required: true })), h("button", {}, icon("lock"), "Sign in"), line, h("p", { class: "empty" }, "You don’t need an account for the demo.")));
}

function failed(e) {
  if (e instanceof ApiError && e.status === 401) { user = null; return signIn("Your session ended. Sign in again."); }
  app.replaceChildren(h("p", { class: "problem" }, e.message), h("button", { onclick: () => route().catch(failed) }, "Try again"));
}

const route = () => (location.hash.length > 1 ? detail(location.hash.slice(1)) : dashboard());
addEventListener("hashchange", () => { if (user) route().catch(failed); });

try {
  user = await api(`${base}session`);
  await route();
} catch (e) {
  if (e.status === 401) signIn();
  else app.replaceChildren(h("p", { class: "sheet" }, "This page needs the service running. Here’s what it looks like."),
    h("figure", { class: "figure" }, h("img", { src: "assets/operations.png", alt: "The operations page with one stopped message, the reason it stopped, and buttons to send it again or skip it." })));
}
