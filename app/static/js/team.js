async function load() {
  let team; try { team = await api("/api/team"); } catch (e) { return toast(e.message); }
  const max = Math.max(1, ...team.map(t => t.open));
  $("tMembers").textContent = team.filter(t => t.has_account).length;
  $("tOpen").textContent = team.reduce((n, t) => n + t.open, 0); $("tDone").textContent = team.reduce((n, t) => n + t.resolved, 0);
  $("teamRows").innerHTML = team.map(t => `<tr><td><span class="avatar sm">${esc(t.username.slice(0, 2).toUpperCase())}</span> <b>${esc(t.username)}</b><br><small class="muted">${esc(t.email || (t.has_account ? "" : "no account"))}</small></td>
    <td>${t.has_account ? (S.role === "ADMIN" ? `<select onchange="setRole(${t.id},this.value)">${["ADMIN", "MANAGER", "DEVELOPER", "TESTER"].map(r => `<option ${r === t.role ? "selected" : ""}>${r}</option>`).join("")}</select>` : pill(t.role, "role")) : "—"}</td>
    <td>${t.open}</td><td>${t.resolved}</td><td>${t.reported}</td><td>${t.points}</td><td><div class="progress sm"><span style="width:${Math.round(t.open / max * 100)}%"></span></div></td></tr>`).join("") || `<tr><td colspan="7">No team members yet. Register accounts from the sign-in page.</td></tr>`;
}
async function setRole(id, role) { if (!requireLogin()) return load(); await act(() => api(`/api/team/${id}/role`, { method: "PATCH", body: { role } }), "Role updated"); load(); }
load();
