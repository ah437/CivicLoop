// The online wording test. One message at a time: read it, hide it, then answer from memory.
import { $, api, h, saved } from "./lib.js";

const box = $("#test");
const show = (...children) => { box.replaceChildren(...children.filter(Boolean)); $("h2", box)?.focus(); };
const title = (text) => h("h2", { tabindex: "-1" }, text);
const fail = (error) => show(title("Something went wrong"), h("p", {}, error.message),
  h("div", { class: "actions" }, h("button", { onclick: () => location.reload() }, "Start again")));

const pick = (name, question, options) => h("fieldset", {}, h("legend", {}, question),
  options.map((o) => h("label", {}, h("input", { type: "radio", name, value: o.code, required: true }), h("span", {}, o.text))));

function card(c) {
  const line = (label, text) => text && [h("dt", {}, label), h("dd", {}, text)];
  return h("article", { class: "message-card" }, h("p", { class: "about" }, "About your report: ", h("b", {}, c.problem)),
    h("p", { class: "headline" }, c.headline),
    h("dl", {}, line("What happened", c.what_happened) ?? [], line("What to do next", c.next_step) ?? []));
}

function read(test, i) {
  const c = test.cards[i], start = performance.now();
  show(h("p", { class: "progress" }, `Message ${i + 1} of ${test.cards.length}`),
    title("Imagine you reported this problem, and later you see:"), card(c),
    h("div", { class: "actions" }, h("button", { class: "primary", onclick: () => ask(test, i, Math.round((performance.now() - start) / 1000)) }, "I’ve read it"),
      h("p", {}, "The message disappears when you continue. That’s on purpose.")));
}

function ask(test, i, seconds) {
  const form = h("form", { onsubmit: async (event) => {
    event.preventDefault();
    const button = $("button", form), values = Object.fromEntries(new FormData(form));
    button.disabled = true;
    try {
      await api("public/v1/wording-test/answers", { method: "POST",
        body: { token: test.token, scenario: test.cards[i].scenario, seconds: Math.min(seconds, 3600), ...values } });
      if (i + 1 < test.cards.length) read(test, i + 1); else last(test);
    } catch (error) { fail(error); }
  } },
  pick("happened", "What happened to your request?", test.happened),
  pick("next", "What would you do next?", test.next),
  pick("sure", "How sure are you?", test.sure),
  h("div", { class: "actions" }, h("button", {}, i + 1 < test.cards.length ? "Next message" : "Continue")));
  show(h("p", { class: "progress" }, `Message ${i + 1} of ${test.cards.length}`), title("Now, from memory"), form);
}

function last(test) {
  const yesNo = [{ code: "yes", text: "Yes" }, { code: "no", text: "No" }];
  const form = h("form", { onsubmit: async (event) => {
    event.preventDefault();
    const v = Object.fromEntries(new FormData(form));
    $("button", form).disabled = true;
    try {
      await api("public/v1/wording-test/end", { method: "POST",
        body: { token: test.token, reported_before: v.reported === "yes", seen_before: v.seen === "yes", comment: v.comment } });
      show(title("Done. Thank you!"), h("p", {}, "Your answers are saved. If they show a message that confuses people, it gets rewritten."),
        h("p", {}, h("a", { href: "index.html" }, "See what the project does")));
    } catch (error) { fail(error); }
  } },
  pick("reported", "Have you ever reported a problem to a city or a landlord?", yesNo),
  pick("seen", "Had you seen CivicLoop before today?", yesNo),
  h("label", { class: "comment" }, "Was there a word or sentence you’d change? (optional)",
    h("textarea", { name: "comment", rows: 3, maxlength: 500 }), h("small", {}, "Please don’t write names or addresses.")),
  h("div", { class: "actions" }, h("button", {}, "Finish")));
  show(title("Last questions"), form);
}

if (saved()) {
  show(title("The test isn’t running here"), h("p", {}, "This copy of the site has no server, so it can’t save answers."));
} else {
  show(title("Before you start"),
    h("ul", { class: "plain" }, ["I’m testing the wording, not you. You can stop at any time by closing the page.",
      "It doesn’t ask for your name or contact details. Your answers are saved under a random code, and only totals and comments are published.",
      "Please take part only if you’re 18 or older."].map((t) => h("li", {}, t))),
    h("div", { class: "actions" }, h("button", { class: "primary", onclick: async (event) => {
      event.target.disabled = true;
      try { read(await api("public/v1/wording-test", { method: "POST" }), 0); } catch (error) { fail(error); }
    } }, "Start")));
}
