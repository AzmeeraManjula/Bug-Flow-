let issues = [], projects = [], sprints = [], editingId = null;
const params = new URLSearchParams(location.search);

async function init() {
  try {
    [projects, sprints] = await Promise.all([api("/api/projects"), api("/api/sprints")]);
    const team = await api("/api/team");
    $("fProject").innerHTML += projects.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
    $("fAssignee").innerHTML += team.map(t => `<option>${esc(t.username)}</option>`).join("");
    $("teamNames").innerHTML = team.map(t => `<option value="${esc(t.username)}">`).join("");
    const f = $("issueForm");
    f.project_id.innerHTML += projects.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
    f.sprint_id.innerHTML += sprints.filter(s => s.status !== "Completed").map(s => `<option value="${s.id}">${esc(s.name)} (${s.status})</option>`).join("");
  } catch (e) { toast(e.message); }
  if (params.get("project_id")) $("fProject").value = params.get("project_id");
  await load();
  if (params.get("new")) newIssue();
  if (params.get("open")) showIssue(+params.get("open"));
}
function resetFilters() { ["fStatus", "fSeverity", "fType", "fProject", "fAssignee"].forEach(id => $(id).value = ""); $("search").value = ""; load(); }

async function load() {
  const p = new URLSearchParams();
  [["status", "fStatus"], ["severity", "fSeverity"], ["issue_type", "fType"], ["project_id", "fProject"], ["assignee", "fAssignee"]].forEach(([k, id]) => $(id).value && p.set(k, $(id).value));
  if ($("search").value) p.set("q", $("search").value);
  try { issues = await api("/api/issues?" + p); } catch (e) { $("issueRows").innerHTML = `<tr><td colspan="9">${esc(e.message)}</td></tr>`; return; }
  const sprintName = id => sprints.find(s => s.id === id)?.name || "Backlog";
  $("issueRows").innerHTML = issues.map(i => `<tr class="click" onclick="showIssue(${i.id})"><td><span class="issue-id">${bugId(i.id)}</span><br>${esc(i.title)}</td><td>${esc(i.issue_type)}</td>
    <td>${pill(i.severity)}</td><td>${esc(i.priority)}</td><td>${esc(i.module)}</td><td>${pill(i.status, "status")}</td><td>${esc(i.assignee || "Unassigned")}</td>
    <td>${esc(sprintName(i.sprint_id))}</td><td>${i.github_commit ? `<span class="mono">${esc(i.github_commit.slice(0, 7))}</span>` : "—"}</td></tr>`).join("") || `<tr><td colspan="9">No issues found. Create your first issue.</td></tr>`;
}
$("search").addEventListener("input", () => { clearTimeout(load.t); load.t = setTimeout(load, 250); });

function newIssue() { if (!requireLogin()) return; editingId = null; $("issueFormTitle").textContent = "Create an issue"; $("issueForm").reset(); openModal("issueModal"); }
function editIssue(id) {
  const i = issues.find(x => x.id === id); editingId = id; closeModal("detailModal"); $("issueFormTitle").textContent = "Edit " + bugId(id);
  const f = $("issueForm"); ["title", "description", "issue_type", "severity", "priority", "status", "module", "story_points", "assignee"].forEach(k => f[k].value = i[k] ?? "");
  f.project_id.value = i.project_id ?? ""; f.sprint_id.value = i.sprint_id ?? ""; openModal("issueModal");
}
$("issueForm").onsubmit = async e => {
  e.preventDefault(); if (!requireLogin()) return;
  const d = Object.fromEntries(new FormData(e.target));
  d.story_points = +d.story_points || 0; d.project_id = d.project_id ? +d.project_id : null; d.sprint_id = d.sprint_id ? +d.sprint_id : null;
  if (await act(() => api(editingId ? `/api/issues/${editingId}` : "/api/issues", { method: editingId ? "PATCH" : "POST", body: d }), editingId ? "Issue updated" : "Issue created")) { closeModal("issueModal"); load(); }
};

async function showIssue(id) {
  let i, comments;
  try { [i, comments] = await Promise.all([api(`/api/issues/${id}`), api(`/api/issues/${id}/comments`)]); } catch (e) { return toast(e.message); }
  if (!issues.find(x => x.id === id)) issues.push(i);
  const sprint = sprints.find(s => s.id === i.sprint_id), project = projects.find(p => p.id === i.project_id);
  $("detailBody").innerHTML = `<div class="panel-head"><div><p class="eyebrow">${bugId(i.id)}</p><h2>${esc(i.title)}</h2></div><button class="close" onclick="closeModal('detailModal')">×</button></div>
   <p class="desc">${esc(i.description || "No description provided.")}</p>
   <div class="meta">${pill(i.severity)} ${pill(i.priority, "pri")} <span class="pill">${esc(i.issue_type)}</span> <span class="pill">${esc(i.module)}</span></div>
   <div class="detail-grid"><div><span>Status</span><select onchange="setStatus(${i.id},this.value)">${STATUSES.map(s => `<option ${s === i.status ? "selected" : ""}>${s}</option>`).join("")}</select></div>
    <div><span>Assignee</span><b>${esc(i.assignee || "Unassigned")}</b></div><div><span>Reporter</span><b>${esc(i.reporter)}</b></div>
    <div><span>Project</span><b>${esc(project?.name || "—")}</b></div><div><span>Sprint</span><b>${esc(sprint?.name || "Backlog")}</b></div><div><span>Story points</span><b>${i.story_points || "—"}</b></div>
    <div><span>Created</span><b>${fmtDate(i.created_at)}</b></div><div><span>Resolved</span><b>${fmtDate(i.resolved_at)}</b></div>
    <div><span>GitHub commit</span><b class="mono">${esc(i.github_commit ? i.github_commit.slice(0, 7) : "—")}</b></div></div>
   <h3>Comments (${comments.length})</h3><div class="comments">${comments.map(c => `<div class="comment"><b>${esc(c.author)}</b> <small>${fmtDateTime(c.created_at)}</small><p>${esc(c.body)}</p></div>`).join("") || '<p class="small">No comments yet.</p>'}</div>
   <form onsubmit="addComment(event,${i.id})" class="comment-form"><input name="body" required maxlength="2000" placeholder="Add a comment…"><button class="primary">Post</button></form>
   <div class="modal-actions"><button class="light danger" onclick="removeIssue(${i.id})">Delete</button><button class="primary" onclick="editIssue(${i.id})">Edit issue</button></div>`;
  openModal("detailModal");
}
async function setStatus(id, status) { if (!requireLogin()) return; if (await act(() => api(`/api/issues/${id}`, { method: "PATCH", body: { status } }), "Status updated")) load(); }
async function addComment(e, id) { e.preventDefault(); if (!requireLogin()) return; const body = e.target.body.value; if (await act(() => api(`/api/issues/${id}/comments`, { method: "POST", body: { body } }))) showIssue(id); }
async function removeIssue(id) { if (!requireLogin() || !confirm("Delete this issue permanently?")) return; if (await act(() => api(`/api/issues/${id}`, { method: "DELETE" }), "Issue deleted")) { closeModal("detailModal"); load(); } }
init();
