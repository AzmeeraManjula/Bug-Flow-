/* Shared helpers for every BugFlow page */
const S = {
  token: localStorage.getItem("bugflow_token") || "",
  user: localStorage.getItem("bugflow_user") || "",
  role: localStorage.getItem("bugflow_role") || "",
};
const palette = ["#2878ed", "#29bd79", "#f2a536", "#a65be8", "#e45e68", "#18a6b7", "#7b8794"];
const STATUSES = ["Open", "In Progress", "Testing", "Resolved", "Closed"];
const isManager = () => ["ADMIN", "MANAGER"].includes(S.role);

function esc(v) { return String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
const $ = id => document.getElementById(id);
const fmtDate = v => v ? new Date(v).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "—";
const fmtDateTime = v => v ? new Date(v).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "—";
const bugId = id => "BUG-" + String(id).padStart(4, "0");
const pill = (text, cls = "") => `<span class="pill ${esc(cls || text)}">${esc(text)}</span>`;
const empty = msg => `<div class="empty">${esc(msg)}</div>`;

function toast(msg) { const el = $("toast"); el.textContent = msg; el.classList.add("show"); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove("show"), 3000); }

async function api(path, opts = {}) {
  const headers = { ...(S.token ? { Authorization: `Bearer ${S.token}` } : {}), ...(opts.headers || {}) };
  let body = opts.body;
  if (body && typeof body === "object" && !(body instanceof FormData)) { body = JSON.stringify(body); headers["Content-Type"] = "application/json"; }
  const res = await fetch(path, { ...opts, headers, body });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : (j.detail || []).map(d => d.msg).join("; ") || msg; } catch { }
    if (res.status === 401) { msg = S.token ? "Session expired. Please sign in again." : "Please sign in to do that."; if (S.token) logout(false); }
    throw new Error(msg);
  }
  return res.status === 204 ? null : res.json();
}
/* Run an async action; show errors as a toast. Returns true on success. */
async function act(fn, okMsg) { try { await fn(); if (okMsg) toast(okMsg); return true; } catch (e) { toast(e.message); return false; } }
function requireLogin() { if (S.token) return true; toast("Please sign in first."); setTimeout(() => location.href = "/login?next=" + encodeURIComponent(location.pathname + location.search), 900); return false; }
function logout(redirect = true) { ["bugflow_token", "bugflow_user", "bugflow_role"].forEach(k => localStorage.removeItem(k)); S.token = S.user = S.role = ""; if (redirect) location.href = "/login"; }

function openModal(id) { $(id).classList.add("show"); }
function closeModal(id) { $(id).classList.remove("show"); }
document.addEventListener("keydown", e => { if (e.key === "Escape") document.querySelectorAll(".modal-backdrop.show").forEach(m => m.classList.remove("show")); });
document.addEventListener("click", e => { if (e.target.classList?.contains("modal-backdrop")) e.target.classList.remove("show"); });

const charts = {};
function chart(id, type, labels, datasets, extra = {}) {
  if (charts[id]) charts[id].destroy();
  const circular = type === "doughnut" || type === "pie";
  datasets = datasets.map((d, i) => ({
    borderWidth: 2, tension: .35, pointRadius: 3,
    backgroundColor: circular ? palette : (type === "line" ? "rgba(40,120,237,.10)" : palette[i % palette.length]),
    borderColor: circular ? palette : palette[i % palette.length], ...d,
  }));
  charts[id] = new Chart($(id), {
    type, data: { labels, datasets },
    options: {
      responsive: true, maintainAspectRatio: false, spanGaps: false,
      plugins: { legend: { display: circular || datasets.length > 1, position: "bottom", labels: { boxWidth: 8, font: { size: 10 } } } },
      scales: circular ? {} : { y: { beginAtZero: true, grid: { color: "#eef1f6" }, ticks: { font: { size: 9 }, precision: 0 }, ...(extra.stacked ? { stacked: true } : {}) },
        x: { grid: { display: false }, ticks: { font: { size: 9 } }, ...(extra.stacked ? { stacked: true } : {}) } },
    },
  });
}

async function downloadCsv(kind) {
  const res = await fetch(`/api/reports/export/${kind}.csv`);
  if (!res.ok) return toast("Export failed");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await res.blob()); a.download = `bugflow-${kind}.csv`; a.click(); URL.revokeObjectURL(a.href);
}

function initShell() {
  if (S.user) { $("userLabel").textContent = `${S.user} · ${S.role}`; $("avatar").textContent = S.user.slice(0, 2).toUpperCase(); $("authLink").textContent = "Sign out"; $("authLink").onclick = e => { e.preventDefault(); logout(); }; }
  else $("authLink").href = "/login?next=" + encodeURIComponent(location.pathname);
  const search = $("search"), onIssues = location.pathname === "/issues";
  const q = new URLSearchParams(location.search).get("q"); if (q) search.value = q;
  search.addEventListener("keydown", e => { if (e.key === "Enter" && !onIssues) location.href = "/issues?q=" + encodeURIComponent(search.value); });
}
initShell();
