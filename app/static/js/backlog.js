let items = [];
async function init() {
  try {
    const [projects, sprints] = await Promise.all([api("/api/projects"), api("/api/sprints")]);
    $("bProject").innerHTML += projects.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
    $("sprintPick").innerHTML += sprints.filter(s => s.status !== "Completed").map(s => `<option value="${s.id}">${esc(s.name)} (${s.status})</option>`).join("");
  } catch (e) { toast(e.message); }
  load();
}
$("bProject").onchange = () => load();
async function load() {
  try { items = await api("/api/backlog" + ($("bProject").value ? "?project_id=" + $("bProject").value : "")); } catch (e) { return toast(e.message); }
  $("checkAll").checked = false;
  $("backlogRows").innerHTML = items.map(i => `<tr><td><input type="checkbox" class="pick" value="${i.id}"></td>
    <td><a class="issue-id" href="/issues?open=${i.id}">${bugId(i.id)}</a><br>${esc(i.title)}</td>
    <td><select onchange="patch(${i.id},{priority:this.value})">${["P1", "P2", "P3", "P4"].map(p => `<option ${p === i.priority ? "selected" : ""}>${p}</option>`).join("")}</select></td>
    <td>${pill(i.severity)}</td><td>${esc(i.module)}</td>
    <td><input type="number" class="pts" min="0" max="100" value="${i.story_points}" onchange="patch(${i.id},{story_points:+this.value})"></td><td>${esc(i.assignee || "Unassigned")}</td></tr>`).join("") || `<tr><td colspan="7">Backlog is empty. Everything is planned or resolved. 🎉</td></tr>`;
  $("backlogTotal").textContent = `${items.length} issue(s) · ${items.reduce((n, i) => n + (i.story_points || 0), 0)} estimated points`;
}
const toggleAll = on => document.querySelectorAll(".pick").forEach(c => c.checked = on);
async function patch(id, body) { if (!requireLogin()) return load(); await act(() => api(`/api/issues/${id}`, { method: "PATCH", body }), "Saved"); load(); }
async function assignSelected() {
  if (!requireLogin()) return;
  const ids = [...document.querySelectorAll(".pick:checked")].map(c => +c.value), sprint = $("sprintPick").value;
  if (!ids.length) return toast("Select at least one issue.");
  if (!sprint) return toast("Choose a sprint first.");
  if (await act(() => api("/api/backlog/assign", { method: "POST", body: { issue_ids: ids, sprint_id: +sprint } }), `${ids.length} issue(s) added to sprint`)) load();
}
init();
