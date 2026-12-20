// Draws the three copies of one request. Used by the demo and the operations page.
import { clock, h, icon, pill } from "./lib.js";

const MESSAGE = {
  "case.created": "Salesforce: new report", "case.withdrawn": "Salesforce: report withdrawn",
  "order.accepted": "ServiceNow: accepted", "order.started": "ServiceNow: started", "order.completed": "ServiceNow: completed",
  "order.cancelled": "ServiceNow: cancelled", "order.wrong_division": "ServiceNow: wrong team",
  create_order: "Create work order in ServiceNow", cancel_order: "Cancel work order in ServiceNow", update_case: "Update case in Salesforce",
};
const RESULT = {
  APPLIED: ["ok", "Applied"], SENT: ["ok", "Sent"], IGNORED: ["", "Not applied"], WAITING: ["info", "Waiting"],
  RETRY: ["warn", "Failed, will retry"], PARKED: ["bad", "Stopped"], REJECTED: ["bad", "Refused"],
};
const STAGES = ["Reported", "With a team", "Work started", "Closed"];
const REACHED = { RECEIVED: 1, LINKED: 2, ASSIGNED: 2, IN_PROGRESS: 3, CLOSED: 4 };

function copy(kind, title, about, serial, foot, ...body) {
  return h("article", { class: `copy ${kind}`, "aria-label": title },
    h("header", {}, h("h2", {}, title), serial && h("span", { class: "serial" }, serial), h("p", {}, about)),
    h("div", { class: "body" }, ...body), h("p", { class: "foot" }, foot));
}

const fresh = (index, before) => (index >= before ? "fresh" : "");

function resident(r, extra, seen) {
  const v = r.resident, reached = REACHED[r.status] ?? 1;
  const field = (symbol, name, value) => h("div", {}, icon(symbol), h("dt", {}, name), h("dd", {}, value));
  return copy("resident", "Resident copy", "What the person who reported it reads", r.reference, "White copy: resident",
    h("ol", { class: "stages", "aria-label": `Progress: ${STAGES[reached - 1]}` }, STAGES.map((name, i) => h("li", { class: i < reached ? "done" : "" }, name))),
    h("p", { class: "headline", role: "status" }, v.headline),
    h("dl", { class: "fields" }, field("message-square-text", "Reported", v.problem), field("search", "What happened", v.what_happened),
      v.note && field("clipboard-list", "Note from the team", v.note), field("lightbulb", "What to do next", v.next_step), field("circle-alert", "Help", v.contact)),
    h("ol", { class: "updates", "aria-label": "Updates" },
      v.updates.map((u, i) => h("li", { class: fresh(i, seen.updates) }, h("time", {}, clock(u.at)), h("span", {}, u.text)))),
    extra);
}

function process(r, seen) {
  const p = r.process;
  const note = p.linked_to ? `Joined to ${p.linked_to}. One job, so no second work order.`
    : p.handovers ? `Moved ${p.handovers === 1 ? "once" : `${p.handovers} times`}. The reference number never changed.` : null;
  return copy("process", "Team copy", "What the rules decided, step by step", r.reference, "Canary copy: team",
    h("ol", { class: "steps" }, p.steps.map((s, i, all) => h("li", { class: `${fresh(i, seen.steps)}${s.applied ? "" : " late"}` },
      h("div", {}, h("b", {}, s.step), s.rule && h("span", { class: "rule" }, s.rule)),
      h("div", { class: "detail" }, s.applied ? s.detail : `Kept but not applied. ${s.detail}.`),
      (i === 0 || s.status !== all[i - 1].status || s.division !== all[i - 1].division)
        && h("div", { class: "now" }, `Now: ${s.status}, ${s.division}`)))),
    note && h("p", { class: "linked-note" }, note));
}

function messageLine(m) {
  const [tone, result] = RESULT[m.result], incoming = m.direction === "IN";
  const facts = [clock(m.at), (m.attempt > 1 || m.result === "RETRY") && `try ${m.attempt}`, m.http_status && `HTTP ${m.http_status}`,
    m.duration_ms !== null && `${m.duration_ms} ms`].filter(Boolean).join(", ");
  return [icon(incoming ? "arrow-down-left" : "arrow-up-right"),
    h("div", { class: "what" }, `${incoming ? "In" : "Out"}: ${MESSAGE[m.message] ?? m.message}`), pill(tone, result),
    h("div", { class: "why" }, facts),
    m.repeats > 0 && h("div", { class: "why" }, `Arrived ${m.repeats + 1} times. Applied once.`),
    m.detail && !["APPLIED", "SENT"].includes(m.result) && h("div", { class: "why" }, m.detail)];
}

function system(r, seen) {
  return copy("system", "System copy", "What the software received and sent", r.reference, "Pink copy: system",
    h("ol", { class: "messages" }, r.system.messages.map((m, i) => h("li", { class: fresh(i, seen.messages) }, messageLine(m)))),
    h("p", { class: "trace" }, "Trace ID, the same in all three systems: ", h("code", {}, r.trace_id)));
}

const ALL_SEEN = { updates: Infinity, steps: Infinity, messages: Infinity };
export const threeCopies = (r, { extra = null, seen = ALL_SEEN } = {}) => [resident(r, extra, seen), process(r, seen), system(r, seen)];

export function blankCopies() {
  const empty = (text) => h("p", { class: "empty" }, text);
  return [
    copy("resident", "Resident copy", "What the person who reported it reads", null, "White copy: resident", empty("Waiting for the first message.")),
    copy("process", "Team copy", "What the rules decided, step by step", null, "Canary copy: team", empty("Each step shows the rule behind it.")),
    copy("system", "System copy", "What the software received and sent", null, "Pink copy: system", empty("Each message shows whether it arrived.")),
  ];
}
