// Small helpers shared by every page. Text is always set as text, never as HTML.

export function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props ?? {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "class") el.className = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  el.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return el;
}

export const $ = (selector, root = document) => root.querySelector(selector);
export const number = (n) => Number(n).toLocaleString("en-CA");
export const percent = (part, whole) => (whole ? `${((100 * part) / whole).toFixed(1)}%` : "0%");
export const clock = (iso) => new Date(iso).toLocaleTimeString("en-CA", { hour12: false });
export const when = (iso) => new Date(iso).toLocaleString("en-CA", { dateStyle: "medium", timeStyle: "short", hour12: false });

export class ApiError extends Error {
  constructor(status, problem) {
    super(problem.detail ?? "The service did not answer");
    this.status = status;
    this.code = problem.code;
  }
}

export async function api(path, { method = "GET", body } = {}) {
  const headers = { "X-CivicLoop-Request": "1" };
  if (body) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(path, { method, headers, body: body && JSON.stringify(body), credentials: "same-origin" });
  } catch {
    throw new ApiError(0, { detail: "The service cannot be reached. Check your connection and try again." });
  }
  const isJson = (response.headers.get("content-type") ?? "").includes("json");
  if (!response.ok) throw new ApiError(response.status, isJson ? await response.json() : {});
  return isJson ? response.json() : null;
}

// Counts only. Nothing about the visitor is sent.
export const saved = () => document.documentElement.dataset.mode === "saved";
export const count = (event) => { if (!saved()) api("public/v1/page-counts", { method: "POST", body: { event } }).catch(() => {}); };
