// The demonstration. Runs live when the service is there, or plays a saved run when it is not.
import { $, api, count, h } from "./lib.js";
import { blankCopies, threeCopies } from "./copies.js";

const copies = $("#copies"), message = $("#message"), button = $("#send"), choices = $("#choices");
const seen = { updates: 0, steps: 0, messages: 0 };
let playing = 0;

function show(run) {
  if (!run.requests.length) return;
  const r = run.requests[run.requests.length - 1];   // the second reporter, when there are two
  const extra = run.scenario === "cancelled" && run.finished
    ? h("p", { class: "public-file" }, "In Toronto’s public request file, this request would say “Cancelled” and nothing else. ",
      h("a", { href: "outcomes.html" }, "51,669 requests in the 2025 file end that way."))
    : run.scenario === "duplicate" && run.requests.length < 2
      ? h("p", { class: "public-file" }, "This is the first report. A second person is about to report the same problem.") : null;
  if (copies.dataset.reference !== r.reference) Object.assign(seen, { updates: 0, steps: 0, messages: 0 });
  copies.dataset.reference = r.reference;
  copies.replaceChildren(...threeCopies(r, { extra, seen: { ...seen } }));
  Object.assign(seen, { updates: r.resident.updates.length, steps: r.process.steps.length, messages: r.system.messages.length });
}

const wait = (ms) => new Promise((done) => setTimeout(done, ms));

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

async function recorded(scenario, turn) {
  const run = await (await fetch(`assets/recordings/${scenario}.json`)).json();
  message.textContent = `Saved run, recorded from the real service on ${run.recorded_on}. The live version needs the service running.`;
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

$("#report").addEventListener("submit", async (event) => {
  event.preventDefault();
  const scenario = new FormData(event.target).get("scenario"), turn = ++playing;
  button.disabled = true;
  message.textContent = "Sending the report.";
  copies.replaceChildren(...blankCopies());
  delete copies.dataset.reference;
  count("DEMO_STARTED");
  try {
    if (document.documentElement.dataset.mode === "saved") await recorded(scenario, turn);
    else await live(scenario, turn);
  } catch (error) {
    if (error.status === 429) { message.textContent = error.message; button.disabled = false; return; }
    await recorded(scenario, turn).catch(() => { message.textContent = error.message; button.disabled = false; });
  }
});

choices.addEventListener("change", () => { button.disabled = false; });
const tabs = document.querySelectorAll("[data-tab]");
tabs.forEach((tab) => tab.addEventListener("click", () => {
  copies.dataset.show = tab.dataset.tab;
  tabs.forEach((t) => t.setAttribute("aria-selected", t === tab));
  count(`VIEW_${tab.dataset.tab.toUpperCase()}`);
}));

copies.replaceChildren(...blankCopies());
const asked = new URLSearchParams(location.search).get("scenario");
if (asked && $(`input[value="${CSS.escape(asked)}"]`)) $(`input[value="${CSS.escape(asked)}"]`).checked = true;
count("VISIT");
