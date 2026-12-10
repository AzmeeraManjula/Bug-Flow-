async function load() {
  try {
    const [s, flow, vel, b] = await Promise.all([api("/api/analytics/summary"), api("/api/analytics/flow"), api("/api/analytics/velocity"), api("/api/analytics/breakdown")]);
    $("aTotal").textContent = s.total_issues; $("aRate").textContent = s.resolution_rate + "%"; $("aAvg").textContent = s.avg_resolution_days ?? "—";
    $("aCrit").textContent = b.critical_open; $("aBack").textContent = b.backlog;
    chart("flowChart", "line", flow.map(x => x.month), [{ label: "Created", data: flow.map(x => x.created), borderColor: palette[0], backgroundColor: "rgba(40,120,237,.08)", fill: true },
      { label: "Resolved", data: flow.map(x => x.resolved), borderColor: palette[1], backgroundColor: "rgba(41,189,121,.08)", fill: true }]);
    chart("velChart", "bar", vel.map(x => x.sprint), [{ label: "Committed", data: vel.map(x => x.committed_points), backgroundColor: "#c9d8f3" }, { label: "Completed", data: vel.map(x => x.completed_points), backgroundColor: palette[1] }]);
    chart("sevChart", "doughnut", Object.keys(s.by_severity), [{ data: Object.values(s.by_severity) }]);
    chart("typeChart", "doughnut", Object.keys(s.by_type), [{ data: Object.values(s.by_type) }]);
    chart("priChart", "bar", Object.keys(b.by_priority), [{ label: "Issues", data: Object.values(b.by_priority), backgroundColor: palette }]);
    chart("modChart", "bar", Object.keys(s.by_module), [{ label: "Issues", data: Object.values(s.by_module), backgroundColor: palette }]);
    const names = Object.keys(b.by_assignee);
    chart("asgChart", "bar", names, [{ label: "Open", data: names.map(n => b.by_assignee[n].open), backgroundColor: palette[2] }, { label: "Resolved", data: names.map(n => b.by_assignee[n].resolved), backgroundColor: palette[1] }], { stacked: true });
  } catch (e) { toast(e.message); }
}
load();
