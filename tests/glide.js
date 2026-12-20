// Just enough of ServiceNow's server-side objects to run the two scripts in integrations/servicenow.
// Reads {user, changes, http} from stdin, plays each change, then runs the sender once per entry in `http`.
const fs = require("fs"), path = require("path");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const folder = path.join(__dirname, "..", "integrations", "servicenow");
const events = [], sent = [];
let clock = 0, statuses = [];

class GlideRecord {
  constructor(table, row = null) { this.table = table; this.row = row ?? {}; this.filter = {}; this.at = -1; }
  initialize() { this.row = {}; }
  setValue(k, v) { this.row[k] = v === null || v === undefined ? null : String(v); }   // every value is text in ServiceNow
  getValue(k) { return this.row[k] ?? null; }
  getUniqueValue() { return this.row.sys_id; }
  insert() { events.push({ sys_id: `e${events.length}`, sys_created_on: ++clock, ...this.row }); }
  addQuery(k, v) { this.filter[k] = v; }
  orderBy(k) { this.sort = k; }
  setLimit(n) { this.limit = n; }
  query() { this.found = events.filter((e) => Object.entries(this.filter).every(([k, v]) => e[k] === v)).sort((a, b) => a[this.sort] - b[this.sort]).slice(0, this.limit); }
  next() { this.row = this.found[++this.at]; return Boolean(this.row); }
  update() {}
}
class GlideDateTime { getValue() { return "2026-12-20 15:04:05"; } }
const gs = { getUserName: () => input.user, error: () => {} };
const sn_ws = { RESTMessageV2: class {
  constructor(name, method) { if (name !== "CivicLoop" || method !== "work_order_event") throw new Error("unknown message"); }
  setRequestBody(b) { this.body = b; } setHttpTimeout() {}
  execute() { const status = statuses.shift() ?? 200; if (!status) throw new Error("no route"); sent.push(this.body); return { getStatusCode: () => status }; }
} };
const run = (file, names, values) => new Function(...names, fs.readFileSync(path.join(folder, file), "utf8"))(...values);
const element = (now, before) => ({ changes: () => now !== before, nil: () => now === null || now === undefined || now === "",
  changesTo: (v) => now !== before && now === (typeof v === "boolean" ? (v ? "1" : "0") : v) });

let previous = { sys_id: "a".repeat(32), correlation_id: "CL-2026-001001-1", state: "1", u_accepted: "0", sys_mod_count: "0" };
for (const change of input.changes) {
  const row = { ...previous, ...change, sys_mod_count: String(Number(previous.sys_mod_count) + 1) };
  const current = new GlideRecord("u_civicloop_work_order", row);
  for (const k of ["state", "u_accepted", "u_outcome_code", "u_note", "u_target_division", "u_move_reason"]) current[k] = element(row[k], previous[k]);
  run("queue-event.js", ["current", "previous", "gs", "GlideRecord", "GlideDateTime"], [current, previous, gs, GlideRecord, GlideDateTime]);
  previous = row;
}
for (const answers of input.http) {
  statuses = [...answers];
  run("send-events.js", ["gs", "GlideRecord", "sn_ws"], [gs, GlideRecord, sn_ws]);
}
console.log(JSON.stringify({ events: events.map((e) => ({ ...e, u_body: JSON.parse(e.u_body) })), sent: sent.map((b) => JSON.parse(b)) }));
