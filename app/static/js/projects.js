let projects = [], editingId = null;
async function load() {
  try { projects = await api("/api/projects"); } catch (e) { return toast(e.message); }
  $("projectGrid").innerHTML = projects.map(p => `<article class="panel"><div class="panel-head"><div><h2>${esc(p.name)}</h2><p>${esc(p.description || "No description")}</p></div></div>
    <div class="stats"><div><b>${p.issue_count}</b><span>Issues</span></div><div><b>${p.open_count}</b><span>Open</span></div><div><b>${p.issue_count - p.open_count}</b><span>Done</span></div></div>
    <div class="actions"><a class="light linkbtn" href="/issues?project_id=${p.id}">View issues</a><button class="light" onclick="editProject(${p.id})">Edit</button><button class="light danger" onclick="removeProject(${p.id})">Delete</button></div></article>`).join("") || empty("No projects yet. Create your first project.");
}
function newProject() { if (!requireLogin()) return; editingId = null; $("projectTitle").textContent = "New project"; $("projectForm").reset(); openModal("projectModal"); }
function editProject(id) { if (!requireLogin()) return; const p = projects.find(x => x.id === id); editingId = id; $("projectTitle").textContent = "Edit project"; $("projectForm").name.value = p.name; $("projectForm").description.value = p.description; openModal("projectModal"); }
$("projectForm").onsubmit = async e => {
  e.preventDefault(); const data = Object.fromEntries(new FormData(e.target));
  if (await act(() => api(editingId ? `/api/projects/${editingId}` : "/api/projects", { method: editingId ? "PATCH" : "POST", body: data }), "Project saved")) { closeModal("projectModal"); load(); }
};
async function removeProject(id) {
  if (!requireLogin() || !confirm("Delete this project? This only works when it has no issues.")) return;
  if (await act(() => api(`/api/projects/${id}`, { method: "DELETE" }), "Project deleted")) load();
}
load();
