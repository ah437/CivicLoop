// The demo. Runs live when the service is there, or plays a saved run when it is not.
import { $, api, count, h, icon, saved } from "./lib.js";
import { blankCopies, threeCopies } from "./copies.js";
import { resetRoute, showRoute } from "./route.js";

const copies = $("#copies"), message = $("#message"), button = $("#send"), form = $("#report");
const seen = { updates: 0, steps: 0, messages: 0 };
let playing = 0;

const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const chosen = () => new FormData(form).get("scenario");
const recording = async (scenario) => (await fetch(`assets/recordings/${scenario}.json`)).json();

function clear() {
  Object.assign(seen, { updates: 0, steps: 0, messages: 0 });
  delete copies.dataset.reference;
  resetRoute();
}

function show(run, { quiet = false } = {}) {
  if (!run.requests.length) return;
  const r = run.requests[run.requests.length - 1];   // the second reporter, when there are two
  const extra = run.scenario === "cancelled" && run.finished
    ? h("p", { class: "public-file" }, "In Toronto’s public request file, this request would show the status “Cancelled” and no reason. ",
      h("a", { href: "outcomes.html" }, "51,669 requests in the 2025 file end that way."))
    : run.scenario === "duplicate" && run.requests.length < 2
      ? h("p", { class: "public-file" }, "This is the first report. A second person is about to report the same problem.") : null;
  if (copies.dataset.reference !== r.reference) Object.assign(seen, { updates: 0, steps: 0, messages: 0 });
  copies.dataset.reference = r.reference;
  const shown = quiet ? undefined : { ...seen };
  // With two reports, the route shows the messages of both.
  const messages = run.requests.flatMap((x) => x.system.messages).sort((a, b) => a.at.localeCompare(b.at));
  copies.replaceChildren(...threeCopies(r, { extra, seen: shown }));
  showRoute(messages, quiet ? messages.length : seen.messages, run);
  Object.assign(seen, { updates: r.resident.updates.length, steps: r.process.steps.length, messages: messages.length });
}

async function example() {
  const scenario = chosen(), turn = ++playing;
  button.disabled = false;
  try {
    const run = await recording(scenario);
    if (turn !== playing) return;
    clear();
    show(run.frames.at(-1).run, { quiet: true });
    message.textContent = saved() ? "This is how it ends. Send the report to watch it happen, step by step."
      : "This is a saved example. Send the report to run it live, in about 10 seconds.";
  } catch { copies.replaceChildren(...blankCopies()); }
}

async function live(scenario, turn) {
  const { run_id } = await api("public/v1/demo-runs", { method: "POST", body: { scenario } });
  message.textContent = "Live run. Two simulated systems are exchanging real messages with the service.";
  let quiet = 0;
  for (let i = 0; i < 150 && turn === playing; i++) {
    await wait(600);
    const run = await api(`public/v1/demo-runs/${run_id}`);
    if (turn !== playing) return;
    show(run);
    if (run.finished && ++quiet > 4) return finished("Live run finished. Everything below came from the service’s own records.");
  }
  if (turn === playing) finished("The run is taking longer than expected. Send another report, or try again in a minute.");
}

async function replay(scenario, turn) {
  const run = await recording(scenario);
  message.textContent = `Saved run, recorded from the real service on ${run.recorded_on}.`;
  let before = 0;
  for (const frame of run.frames) {
    await wait(Math.min(frame.at - before, 2500));
    before = frame.at;
    if (turn !== playing) return;
    show(frame.run);
  }
  finished(`Saved run finished. It was recorded from the real service on ${run.recorded_on}.`);
}

function finished(text) {
  message.textContent = text;
  button.disabled = false;
  count("DEMO_FINISHED");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const scenario = chosen(), turn = ++playing;
  button.disabled = true;
  message.textContent = "Sending the report.";
  clear();
  copies.replaceChildren(...blankCopies());
  count("DEMO_STARTED");
  try {
    if (saved()) await replay(scenario, turn);
    else await live(scenario, turn);
  } catch (error) {
    if (error.status === 429) { message.textContent = error.message; button.disabled = false; return; }
    await replay(scenario, turn).catch(() => { message.textContent = error.message; button.disabled = false; });
  }
});

$("#choices").addEventListener("change", example);
const tabs = document.querySelectorAll("[data-tab]");
tabs.forEach((tab) => tab.addEventListener("click", () => {
  copies.dataset.show = tab.dataset.tab;
  tabs.forEach((t) => t.setAttribute("aria-selected", t === tab));
  count(`VIEW_${tab.dataset.tab.toUpperCase()}`);
}));

$("#send").prepend(icon("send"));
const asked = new URLSearchParams(location.search).get("scenario");
const option = asked && $(`input[value="${CSS.escape(asked)}"]`);
if (option) option.checked = true;
example();
count("VISIT");
