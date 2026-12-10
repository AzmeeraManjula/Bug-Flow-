let sprints = [], selected = null, editingId = null;
async function init() {
  try { const projects = await api("/api/projects"); $("sprintForm").project_id.innerHTML += projects.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join(""); } catch (e) { }
  await load();
}
async function load() {
  try { sprints = await api("/api/sprints"); } catch (e) { return toast(e.message); }
  $("sprintList").innerHTML = sprints.map(s => `<article class="panel sprint ${selected === s.id ? "sel" : ""}"><div class="panel-head"><div><h2>${esc(s.name)}</h2><p>${fmtDate(s.start_date)} → ${fmtDate(s.end_date)}</p></div>${pill(s.status, "sp-" + s.status)}</div>
    <p class="small">${esc(s.goal || "No goal set")}</p><div class="progress"><span style="width:${s.progress}%"></span></div>
    <p class="small">${s.done_issues}/${s.total_issues} issues · ${s.done_points}/${s.total_points} points</p>
    <div class="actions"><button class="light" onclick="openBoard(${s.id})">Board</button>
    ${s.status === "Planned" ? `<button class="primary" onclick="sprintAction(${s.id},'start')">Start</button>` : ""}${s.status === "Active" ? `<button class="primary" onclick="sprintAction(${s.id},'complete')">Complete</button>` : ""}
    <button class="light" onclick="editSprint(${s.id})">Edit</button><button class="light danger" onclick="removeSprint(${s.id})">Delete</button></div></article>`).join("")
    || empty("No sprints yet. Create one, then add issues from the Backlog.");
  if (selected && sprints.some(s => s.id === selected)) openBoard(selected, false); else { $("boardPanel").hidden = $("burnPanel").hidden = true; }
}
function newSprint() { if (!requireLogin()) return; editingId = null; $("sprintFormTitle").textContent = "New sprint"; $("sprintForm").reset(); openModal("sprintModal"); }
function editSprint(id) {
  if (!requireLogin()) return; const s = sprints.find(x => x.id === id); editingId = id; const f = $("sprintForm");
  $("sprintFormTitle").textContent = "Edit sprint"; f.name.value = s.name; f.goal.value = s.goal; f.start_date.value = s.start_date || ""; f.end_date.value = s.end_date || ""; f.project_id.value = s.project_id ?? ""; openModal("sprintModal");
}
$("sprintForm").onsubmit = async e => {
  e.preventDefault(); if (!requireLogin()) return; const d = Object.fromEntries(new FormData(e.target));
  d.start_date = d.start_date || null; d.end_date = d.end_date || null; d.project_id = d.project_id ? +d.project_id : null;
  if (await act(() => api(editingId ? `/api/sprints/${editingId}` : "/api/sprints", { method: editingId ? "PATCH" : "POST", body: d }), "Sprint saved")) { closeModal("sprintModal"); load(); }
};
async function sprintAction(id, action) {
  if (!requireLogin()) return;
  let msg; if (await act(async () => { msg = (await api(`/api/sprints/${id}/${action}`, { method: "POST" })).message; })) { toast(msg); load(); }
}
async function removeSprint(id) { if (!requireLogin() || !confirm("Delete this sprint? Its issues return to the backlog.")) return; if (selected === id) selected = null; if (await act(() => api(`/api/sprints/${id}`, { method: "DELETE" }), "Sprint deleted")) load(); }

async function openBoard(id, scroll = true) {
  selected = id; let data;
  try { data = await api(`/api/sprints/${id}/board`); } catch (e) { return toast(e.message); }
  const s = data.sprint;
  $("boardPanel").hidden = $("burnPanel").hidden = false;
  $("boardTitle").textContent = `${s.name} board`; $("boardMeta").textContent = `${s.status} · ${s.done_issues}/${s.total_issues} issues done · drag cards between columns`;
  $("board").innerHTML = STATUSES.map(st => `<div class="col" data-status="${st}" ondragover="event.preventDefault();this.classList.add('over')" ondragleave="this.classList.remove('over')" ondrop="dropCard(event,'${st}')">
    <h4>${st} <span>${data.columns[st].length}</span></h4>${data.columns[st].map(i => `<div class="card-issue" draggable="true" ondragstart="event.dataTransfer.setData('text/plain',${i.id})">
    <a class="issue-id" href="/issues?open=${i.id}">${bugId(i.id)}</a><p>${esc(i.title)}</p><div class="row-between">${pill(i.severity)}<small>${i.story_points || 1} pt · ${esc(i.assignee || "—")}</small></div></div>`).join("")}</div>`).join("");
  const b = data.burndown;
  chart("burnChart", "line", b.labels.map(d => d.slice(5)), [{ label: "Ideal", data: b.ideal, borderDash: [6, 4], borderColor: "#9aa7bd", pointRadius: 0, backgroundColor: "transparent" },
    { label: "Remaining", data: b.actual, borderColor: "#2878ed", backgroundColor: "rgba(40,120,237,.1)", fill: true }]);
  if (scroll) $("boardPanel").scrollIntoView({ behavior: "smooth" });
}
async function dropCard(e, status) {
  e.preventDefault(); e.currentTarget.classList.remove("over"); if (!requireLogin()) return;
  const id = +e.dataTransfer.getData("text/plain"); if (!id) return;
  if (await act(() => api(`/api/issues/${id}`, { method: "PATCH", body: { status } }))) load();
}
init();
