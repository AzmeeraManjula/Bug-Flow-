$("today").textContent = new Date().toLocaleDateString(undefined, { weekday: "short", year: "numeric", month: "short", day: "numeric" });
async function seedDemo() {
  if (!requireLogin()) return;
  if (await act(() => api("/api/demo/seed", { method: "POST" }), "Demo data loaded")) load();
}
async function load() {
  try {
    const [s, trends, sprints, ci, issues] = await Promise.all([api("/api/analytics/summary"), api("/api/analytics/trends"), api("/api/sprints"), api("/api/cicd/summary"), api("/api/issues")]);
    $("total").textContent = s.total_issues; $("resolved").textContent = s.resolved_issues; $("open").textContent = s.open_issues;
    $("rate").textContent = s.resolution_rate + "%"; $("avgdays").textContent = s.avg_resolution_days ?? "—";
    $("demoBox").hidden = s.total_issues > 0;
    chart("trendChart", "line", trends.map(x => x.month), [{ label: "Created", data: trends.map(x => x.created), fill: true }]);
    chart("severityChart", "doughnut", Object.keys(s.by_severity), [{ label: "Issues", data: Object.values(s.by_severity) }]);
    const a = sprints.find(x => x.status === "Active");
    $("sprintBox").innerHTML = a ? `<b>${esc(a.name)}</b><p class="small">${esc(a.goal || "No goal set")} · ${fmtDate(a.start_date)} → ${fmtDate(a.end_date)}</p>
      <div class="progress"><span style="width:${a.progress}%"></span></div><p class="small">${a.done_issues}/${a.total_issues} issues · ${a.done_points}/${a.total_points} points · ${a.progress}% done</p>` : empty("No active sprint. Start one from Sprint Planning.");
    const r = ci.last_run;
    $("ciBox").innerHTML = r ? `<div class="row-between"><div><b>${esc(r.name)}</b><p class="small">${esc(r.branch)} · ${esc(r.short_sha || "no commit")} · ${fmtDateTime(r.started_at)}</p></div>${pill(r.status)}</div>
      <p class="small">Success rate ${ci.success_rate ?? "—"}% · ${ci.total_runs} runs recorded</p>` : empty("No pipeline runs yet.");
    $("recentRows").innerHTML = issues.slice(0, 6).map(i => `<tr><td><a class="issue-id" href="/issues?open=${i.id}">${bugId(i.id)}</a><br>${esc(i.title)}</td><td>${pill(i.severity)}</td><td>${esc(i.module)}</td><td>${pill(i.status, "status")}</td><td>${esc(i.assignee || "Unassigned")}</td></tr>`).join("") || `<tr><td colspan="5">No issues yet.</td></tr>`;
  } catch (e) { toast(e.message); }
}
load();
