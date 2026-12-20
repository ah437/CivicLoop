// Draws the three copies of one request. Used by the demo and the operations page.
import { h, clock } from "./lib.js";

const MESSAGE = {
  "case.created": "Salesforce: new report", "case.withdrawn": "Salesforce: report withdrawn",
  "order.accepted": "ServiceNow: accepted", "order.started": "ServiceNow: started", "order.completed": "ServiceNow: completed",
  "order.cancelled": "ServiceNow: cancelled", "order.wrong_division": "ServiceNow: wrong team",
  create_order: "Create work order in ServiceNow", cancel_order: "Cancel work order in ServiceNow", update_case: "Update case in Salesforce",
};
const RESULT = {
  APPLIED: ["ok", "applied"], SENT: ["ok", "sent"], IGNORED: ["", "kept, not applied"], WAITING: ["", "waiting"],
  RETRY: ["bad", "failed, will try again"], PARKED: ["bad", "stopped, needs a person"], REJECTED: ["bad", "refused"],
};

function copy(kind, title, about, serial, foot, ...body) {
  return h("article", { class: `copy ${kind}`, "aria-label": title },
    h("header", {}, h("h2", {}, title), serial && h("span", { class: "serial" }, serial), h("p", {}, about)),
    h("div", { class: "body" }, ...body), h("p", { class: "foot" }, foot));
}

const fresh = (index, before) => (index >= before ? "fresh" : "");

function resident(r, extra, seen) {
  const v = r.resident;
  const field = (name, value) => h("div", {}, h("dt", {}, name), h("dd", {}, value));
  return copy("resident", "Resident copy", "What the person who reported it reads", r.reference, "White copy: resident",
    h("p", { class: "headline", role: "status" }, v.headline),
    h("dl", { class: "fields" }, field("Reported", v.problem), field("What happened", v.what_happened),
      v.note && field("Note from the team", v.note), field("What to do next", v.next_step), field("Help", v.contact)),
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
      h("div", {}, h("b", {}, s.step), s.rule && h("span", { class: "rule" }, ` (${s.rule})`)),
      h("div", { class: "detail" }, s.applied ? s.detail : `Kept but not applied. ${s.detail}.`),
      (i === 0 || s.status !== all[i - 1].status || s.division !== all[i - 1].division)
        && h("div", { class: "detail" }, `Now: ${s.status}, ${s.division}`)))),
    note && h("p", { class: "linked-note" }, note));
}

function messageLine(m) {
  const [tone, result] = RESULT[m.result];
  const facts = [(m.attempt > 1 || m.result === "RETRY") && `attempt ${m.attempt}`, m.http_status && `HTTP ${m.http_status}`,
    m.duration_ms !== null && `${m.duration_ms} ms`].filter(Boolean).join(", ");
  return [h("time", {}, clock(m.at)),
    h("div", {}, h("span", { class: "what" }, `${m.direction === "IN" ? "In" : "Out"}: ${MESSAGE[m.message] ?? m.message} `),
      h("span", { class: tone }, result), facts && ` (${facts})`),
    m.repeats > 0 && h("div", { class: "why" }, `Arrived ${m.repeats + 1} times. Applied once.`),
    m.detail && !["APPLIED", "SENT"].includes(m.result) && h("div", { class: "why" }, m.detail)];
}

function system(r, seen) {
  return copy("system", "System copy", "What the software received and sent", r.reference, "Pink copy: file",
    h("ol", { class: "messages" }, r.system.messages.map((m, i) => h("li", { class: fresh(i, seen.messages) }, messageLine(m)))),
    h("p", { class: "trace" }, "Trace number, the same in all three systems: ", h("code", {}, r.trace_id)));
}

const ALL_SEEN = { updates: Infinity, steps: Infinity, messages: Infinity };
export const threeCopies = (r, { extra = null, seen = ALL_SEEN } = {}) => [resident(r, extra, seen), process(r, seen), system(r, seen)];

export function blankCopies() {
  const empty = (text) => h("p", { class: "empty" }, text);
  return [
    copy("resident", "Resident copy", "What the person who reported it reads", null, "White copy: resident", empty("Send a report to fill in the three copies.")),
    copy("process", "Team copy", "What the rules decided, step by step", null, "Canary copy: team", empty("Each step shows the rule behind it.")),
    copy("system", "System copy", "What the software received and sent", null, "Pink copy: file", empty("Each message shows whether it arrived, and what happened if it did not.")),
  ];
}
