const dur = s => s == null ? "—" : s >= 60 ? `${Math.floor(s / 60)}m ${s % 60}s` : `${s}s`;
const safeUrl = u => /^https?:\/\//i.test(u || "") ? u : "";
async function load() {
  try {
    const [sum, runs, wf] = await Promise.all([api("/api/cicd/summary"), api("/api/cicd/runs"), api("/api/cicd/workflow")]);
    $("cTotal").textContent = sum.total_runs; $("cRate").textContent = sum.success_rate == null ? "—" : sum.success_rate + "%"; $("cFail").textContent = sum.failed_runs;
    $("cDur").textContent = dur(sum.avg_duration_seconds); $("cLast").textContent = sum.last_run ? sum.last_run.status : "—"; $("cLastSub").textContent = sum.last_run ? fmtDateTime(sum.last_run.started_at) : "No runs yet";
    $("hookState").textContent = sum.webhook_configured ? "Webhook is enabled." : "Webhook is disabled until CICD_WEBHOOK_TOKEN is set.";
    $("wfPath").textContent = wf.path; $("wfBody").textContent = wf.content;
    $("runRows").innerHTML = runs.map(r => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.branch)}</td><td class="mono">${esc(r.short_sha || "—")}</td><td>${pill(r.status, "run-" + r.status)}</td><td>${dur(r.duration_seconds)}</td><td>${esc(r.source)}</td><td>${fmtDateTime(r.started_at)}</td>
      <td>${safeUrl(r.url) ? `<a href="${esc(safeUrl(r.url))}" target="_blank" rel="noreferrer">Open ↗</a> ` : ""}<button class="light danger" onclick="removeRun(${r.id})">✕</button></td></tr>`).join("") || `<tr><td colspan="8">No runs yet. Record one, sync GitHub Actions, or post to the webhook.</td></tr>`;
  } catch (e) { toast(e.message); }
}
function newRun() { if (!requireLogin()) return; $("runForm").reset(); openModal("runModal"); }
$("runForm").onsubmit = async e => {
  e.preventDefault(); const d = Object.fromEntries(new FormData(e.target)); d.duration_seconds = d.duration_seconds === "" ? null : +d.duration_seconds;
  if (await act(() => api("/api/cicd/runs", { method: "POST", body: d }), "Run recorded")) { closeModal("runModal"); load(); }
};
async function syncRuns() { if (!requireLogin()) return; let r; if (await act(async () => { r = await api("/api/cicd/sync", { method: "POST" }); })) { toast(`Synced: ${r.added} new, ${r.updated} updated`); load(); } }
async function removeRun(id) { if (!requireLogin() || !confirm("Delete this run record?")) return; if (await act(() => api(`/api/cicd/runs/${id}`, { method: "DELETE" }), "Run deleted")) load(); }
load();
