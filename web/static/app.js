async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || res.statusText || "request failed");
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

function el(id) {
  return document.getElementById(id);
}

function showMsg(text, cls) {
  const m = el("form-msg");
  if (!m) return;
  m.hidden = !text;
  m.textContent = text || "";
  m.className = "msg" + (cls ? " " + cls : "");
}

function syncKindUI() {
  const kind = el("kind")?.value;
  const packWrap = el("pack-wrap");
  const targetWrap = el("target-wrap");
  if (!kind) return;
  const needsPack = kind === "cybercrime";
  const needsTarget = kind !== "cybercrime";
  packWrap?.classList.toggle("hidden", !needsPack);
  targetWrap?.classList.toggle("hidden", !needsTarget);
}

async function refreshHealth() {
  const box = el("health");
  if (!box) return;
  try {
    const h = await api("/api/health");
    const s = h.session_storage || {};
    box.textContent = JSON.stringify(
      {
        tool: h.tool,
        version: h.version,
        canonical_kib: ((s.canonical_bytes || 0) / 1024).toFixed(1),
        run_kib: ((s.run_bytes || 0) / 1024).toFixed(1),
        run_files: s.run_files,
      },
      null,
      2
    );
  } catch (e) {
    box.textContent = String(e.message || e);
  }
}

async function refreshJobs() {
  const box = el("jobs");
  if (!box) return;
  try {
    const data = await api("/api/jobs");
    const jobs = data.jobs || [];
    if (!jobs.length) {
      box.textContent = "Nessun job ancora.";
      return;
    }
    box.innerHTML = jobs
      .map((j) => {
        const st = j.status || "?";
        return `<a class="job-card" href="/jobs/${j.id}">
          <div>
            <strong>${j.kind}</strong>
            <div class="meta">${j.id} · ${j.created_at || ""}</div>
          </div>
          <div class="status-${st}">${st}</div>
        </a>`;
      })
      .join("");
  } catch (e) {
    box.textContent = String(e.message || e);
  }
}

function bootDashboard() {
  syncKindUI();
  el("kind")?.addEventListener("change", syncKindUI);
  el("refresh-jobs")?.addEventListener("click", refreshJobs);
  el("reclaim")?.addEventListener("click", async () => {
    try {
      const r = await api("/api/session/reclaim", { method: "POST", body: "{}" });
      showMsg(
        `Reclaim OK · freed ${(r.stats?.freed_bytes || 0) / 1024} KiB`,
        "ok"
      );
      refreshHealth();
    } catch (e) {
      showMsg(e.message, "bad");
    }
  });
  el("validate")?.addEventListener("click", async () => {
    try {
      const target = el("target")?.value || "";
      const r = await api("/api/run/validate-target", {
        method: "POST",
        body: JSON.stringify({ target }),
      });
      showMsg(`Target OK: ${r.target}`, "ok");
    } catch (e) {
      showMsg(e.data?.error || e.message, "bad");
    }
  });
  el("run-form")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const kind = el("kind").value;
    const body = {
      target: el("target")?.value,
      pack: el("pack")?.value,
      join_invite: !!el("join")?.checked,
      deep: !!el("deep")?.checked,
      alphabet: false,
      advanced: false,
      max_queries: 4,
      limit: 80,
      max_members: 40,
    };
    showMsg("Avvio…");
    try {
      const r = await api(`/api/run/${kind}`, {
        method: "POST",
        body: JSON.stringify(body),
      });
      if (r.blocked) {
        showMsg(r.error || "input bloccato", "bad");
        return;
      }
      showMsg(`Job ${r.job.id} → ${r.job.status}`, "ok");
      location.href = `/jobs/${r.job.id}`;
    } catch (e) {
      showMsg(e.data?.error || e.message, "bad");
    }
  });
  refreshHealth();
  refreshJobs();
  setInterval(refreshJobs, 4000);
  setInterval(refreshHealth, 15000);
}

async function bootJob(jobId) {
  const status = el("status");
  const log = el("log");
  const result = el("result");
  async function tick() {
    try {
      const j = await api(`/api/jobs/${jobId}`);
      status.textContent = `${j.status}${j.error ? " · " + j.error : ""}`;
      status.className = "msg status-" + (j.status || "");
      log.textContent = (j.log || []).join("\n") || "(no log)";
      result.textContent = j.result
        ? JSON.stringify(j.result, null, 2)
        : j.error || "…";
      if (j.status === "queued" || j.status === "running") {
        setTimeout(tick, 1500);
      }
    } catch (e) {
      status.textContent = e.message;
      status.className = "msg bad";
    }
  }
  tick();
}

async function bootCases() {
  const box = el("cases");
  try {
    const data = await api("/api/cases");
    const cases = data.cases || [];
    if (!cases.length) {
      box.textContent = "Nessun caso in output/cases/.";
      return;
    }
    box.innerHTML = cases
      .map(
        (c) => `<div class="job-card">
        <div>
          <strong>${c.slug}</strong>
          <div class="meta">${c.kind || "?"} · ${c.target || "-"} · ${c.created_at || ""}</div>
          <div class="meta">${c.path}</div>
        </div>
        <div class="meta">${c.has_dossier ? "dossier" : ""} ${c.has_graph ? "graph" : ""}</div>
      </div>`
      )
      .join("");
  } catch (e) {
    box.textContent = String(e.message || e);
  }
}
