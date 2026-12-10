async function load() {
  try {
    const [monthly, sprints, s] = await Promise.all([api("/api/reports/monthly"), api("/api/reports/sprints"), api("/api/analytics/summary")]);
    $("monthlyList").innerHTML = monthly.map(x => `<div class="monthly-row"><span>▣ &nbsp;${esc(x.month)}</span><span>${x.issues} issues</span></div>`).join("") || empty("No monthly data available");
    chart("statusChart", "bar", Object.keys(s.by_status), [{ label: "Issues", data: Object.values(s.by_status), backgroundColor: palette }]);
    $("sprintRows").innerHTML = sprints.map(x => `<tr><td><b>${esc(x.name)}</b><br><small class="muted">${esc(x.goal)}</small></td><td>${pill(x.status, "sp-" + x.status)}</td><td>${fmtDate(x.start_date)} → ${fmtDate(x.end_date)}</td>
      <td>${x.done_issues}/${x.total_issues}</td><td>${x.done_points}/${x.total_points}</td><td><div class="progress sm"><span style="width:${x.progress}%"></span></div> ${x.progress}%</td></tr>`).join("") || `<tr><td colspan="6">No sprints yet.</td></tr>`;
  } catch (e) { toast(e.message); }
}
load();
