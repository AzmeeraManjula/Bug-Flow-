async function load() {
  api("/api/github/status").then(st => {
    $("ghStatus").innerHTML = !st.connected ? `<div class="row-between"><div><h2>Demo mode: GitHub not connected</h2><p class="small">Commits and pull requests below are demo entries built from your issues. To show your real repository, add <span class="mono">GITHUB_REPOSITORY=owner/repo</span> (and <span class="mono">GITHUB_TOKEN</span> for private repos) to <span class="mono">.env</span>, then restart the server.</p></div>${pill("Demo data", "Medium")}</div>`
      : st.error ? `<div class="row-between"><div><h2>${esc(st.repository)}</h2><p class="small">${esc(st.error)}</p></div>${pill("Error", "High")}</div>`
      : `<div class="row-between"><div><h2><a href="${esc(st.url)}" target="_blank" rel="noreferrer">${esc(st.repository)} ↗</a></h2><p class="small">${esc(st.description)} · default branch <span class="mono">${esc(st.default_branch)}</span> · ★ ${st.stars} · ${st.open_issues} open on GitHub · ${st.private ? "private" : "public"}</p></div>${pill("Connected", "Low")}</div>`;
  }).catch(e => $("ghStatus").textContent = e.message);
  api("/api/github/commits?limit=15").then(d => {
    $("commitList").innerHTML = d.commits.length ? d.commits.map(c => `<div class="activity-row"><b>${esc(c.message)}</b><small>${esc(c.author)} · <span class="mono">${esc(c.short_sha)}</span> · ${fmtDate(c.date)} · ${c.url ? `<a href="${esc(c.url)}" target="_blank" rel="noreferrer">View ↗</a> · ` : ""}<a href="#" onclick="openLink('${esc(c.sha)}');return false">Link to issue</a></small></div>`).join("") : esc(d.message || "No recent commits");
  }).catch(() => $("commitList").textContent = "GitHub is not configured or could not be reached.");
  api("/api/github/pulls?limit=12").then(d => {
    $("prList").innerHTML = d.pulls.length ? d.pulls.map(p => `<div class="activity-row"><b>#${p.number} ${esc(p.title)}</b><small>${esc(p.author)} · ${pill(p.state, "status")} · ${p.url ? `<a href="${esc(p.url)}" target="_blank" rel="noreferrer">View ↗</a>` : ""}</small></div>`).join("") : "No pull requests (or GitHub is not configured).";
  }).catch(() => $("prList").textContent = "GitHub is not configured or could not be reached.");
  loadLinks();
}
async function loadLinks() {
  try { const rows = await api("/api/github/links");
    $("linkRows").innerHTML = rows.map(r => `<tr><td><a class="issue-id" href="/issues?open=${r.issue_id}">${bugId(r.issue_id)}</a><br>${esc(r.title)}</td><td>${pill(r.status, "status")}</td>
      <td class="mono">${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noreferrer">${esc(r.commit.slice(0, 7))} ↗</a>` : esc(r.commit.slice(0, 7))}</td><td><button class="light danger" onclick="unlink(${r.issue_id})">Unlink</button></td></tr>`).join("") || `<tr><td colspan="4">No issues are linked to commits yet.</td></tr>`;
  } catch (e) { toast(e.message); }
}
async function openLink(sha) {
  if (!requireLogin()) return;
  const issues = await api("/api/issues").catch(() => []);
  $("linkIssue").innerHTML = issues.map(i => `<option value="${i.id}">${bugId(i.id)} · ${esc(i.title)}</option>`).join("");
  if (!issues.length) return toast("Create an issue first.");
  $("linkSha").value = sha; openModal("linkModal");
}
$("linkForm").onsubmit = async e => {
  e.preventDefault(); const d = Object.fromEntries(new FormData(e.target));
  if (await act(() => api(`/api/issues/${d.issue_id}/github-commit`, { method: "POST", body: { commit_sha: d.commit_sha } }), "Commit linked")) { closeModal("linkModal"); loadLinks(); }
};
async function unlink(id) { if (!requireLogin()) return; if (await act(() => api(`/api/issues/${id}/github-commit`, { method: "DELETE" }), "Commit unlinked")) loadLinks(); }
load();
