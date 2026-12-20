// The line of systems above the copies. Each new message travels along it, the way it really went.
import { $, h, icon } from "./lib.js";

const still = matchMedia("(prefers-reduced-motion: reduce)");

export function resetRoute() {
  document.querySelectorAll(".dot").forEach((d) => d.remove());
  $("#node-work").classList.remove("down");
  $("#node-crm span").textContent = "The resident's case";
  $("#node-work span").textContent = "The crew's work order";
  $("#tally").replaceChildren();
}

function travel(m, delay) {
  if (still.matches) return;
  const incoming = m.direction === "IN", failed = ["RETRY", "PARKED"].includes(m.result);
  // Both tracks run left to right, so Salesforce is at 0% of its track and ServiceNow at 100%.
  const outer = m.system === "CRM" ? 0 : 100, inner = 100 - outer;
  const from = incoming ? outer : inner, to = incoming ? inner : outer;
  const dot = h("i", { class: failed ? "dot fail" : "dot" });
  const stop = failed ? from + (to - from) * .86 : to;
  dot.style.left = `${from}%`;
  dot.style.opacity = 0;
  $(m.system === "CRM" ? "#track-crm" : "#track-work").append(dot);
  dot.animate([{ left: `${from}%`, opacity: 1 }, { left: `${stop}%`, opacity: 1, offset: .8 }, { left: `${failed ? from + (to - from) * .7 : stop}%`, opacity: 0 }],
    { duration: 900, delay, easing: "ease-in-out" }).finished.then(() => dot.remove(), () => dot.remove());
}

export function showRoute(messages, before, { finished }) {
  messages.slice(before).forEach((m, i) => travel(m, i * 190));
  const toWork = messages.filter((m) => m.system === "WORK"), last = toWork.filter((m) => m.direction === "OUT").at(-1);
  const down = last?.result === "RETRY";
  $("#node-work").classList.toggle("down", down);
  $("#node-work span").textContent = down ? `Not answering, try ${last.attempt}` : "The crew's work order";
  const failed = messages.filter((m) => m.result === "RETRY").length, late = messages.filter((m) => m.result === "IGNORED").length;
  const repeats = messages.reduce((n, m) => n + m.repeats, 0), orders = messages.filter((m) => m.message === "create_order" && m.result === "SENT").length;
  const item = (symbol, value, text) => h("li", {}, icon(symbol), h("span", {}, h("b", {}, value), ` ${text}`));
  $("#tally").replaceChildren(...[
    item("send", messages.length, "messages"),
    orders > 0 && item("clipboard-list", orders, orders === 1 ? "work order" : "work orders, one open at a time"),
    failed > 0 && item("refresh-cw", failed, finished ? "failed tries, all recovered" : "failed tries so far"),
    repeats > 0 && item("inbox", repeats, repeats === 1 ? "repeat, applied once" : "repeats, applied once"),
    late > 0 && item("clock-3", late, late === 1 ? "late message, kept but not applied" : "late messages, kept but not applied"),
  ].filter(Boolean));
}
