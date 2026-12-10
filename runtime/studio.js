// Studio: upload scripts, watch the build graph, review, play.

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const TERMINAL = new Set(["done", "failed", "rejected", "awaiting_review"]);
let polling = null;

async function api(path, options = {}) {
  const res = await fetch(path, options);
  const body = res.headers.get("content-type")?.includes("json") ? await res.json() : null;
  if (!res.ok) throw new Error(body?.detail ?? `${res.status} ${res.statusText}`);
  return body;
}

$("files").addEventListener("change", () => {
  const files = [...$("files").files];
  $("submit").disabled = !files.length;
  $("hint").textContent = files.length
    ? `Episodes in order: ${files.map((f) => f.name).sort().join(", ")}`
    : "Files are ordered by name: ep1.txt, ep2.txt, …";
});

$("submit").addEventListener("click", async () => {
  const form = new FormData();
  for (const f of $("files").files) form.append("files", f);
  $("submit").disabled = true;
  try {
    const build = await api("/builds", { method: "POST", body: form });
    watch(build.id);
  } catch (err) {
    alert(`Upload failed: ${err.message}`);
  } finally {
    $("submit").disabled = false;
  }
});

async function review(approved) {
  const id = $("bid").textContent;
  await api(`/builds/${id}/approve`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ approved, note: approved ? "approved in studio" : "rejected in studio" }),
  });
  watch(id);
}
$("approve").addEventListener("click", () => review(true));
$("reject").addEventListener("click", () => review(false));

function render(build) {
  $("current").hidden = false;
  $("bid").textContent = build.id;
  $("status").textContent = build.status.replace("_", " ");
  $("status").className = `status ${build.status}`;
  $("title").textContent = build.title ? `· ${build.title}` : "";
  const seen = new Set();
  $("timeline").innerHTML = build.nodes
    .map((n) => {
      const retry = seen.has(n);
      seen.add(n);
      return `<span class="${retry ? "retry" : ""}">${retry ? "↻ " : ""}${esc(n)}</span>`;
    })
    .join("");
  $("issues").innerHTML = [
    build.error ? `<div class="issue">${esc(build.error)}</div>` : "",
    ...build.errors.map((e) => `<div class="issue">[${esc(e.owner)}] ${esc(e.code)} ${esc(e.scene ?? "")} ${esc(e.msg)}</div>`),
  ].join("");
  $("review").hidden = build.status !== "awaiting_review";
  $("links").innerHTML = [
    build.links.play ? `<a class="btn primary" href="${build.links.play}">Play</a>` : "",
    build.links.game ? `<a class="btn" href="${build.links.game}">Download zip</a>` : "",
  ].join("");
}

async function showReport(id) {
  try {
    const r = await api(`/builds/${id}/report`);
    const sim = r.simulation;
    if (!sim) return;
    const rows = sim.endings
      .map((e) => `<tr><td>${esc(e.title)}</td><td>${(e.share * 100).toFixed(1)}%</td><td>${e.paths}</td>
        <td style="width:40%"><div class="bar" style="width:${e.share * 100}%"></div></td></tr>`)
      .join("");
    const judge = (r.judge ?? []).length
      ? `<p class="muted">Judge (voice / recall / drama): ${r.judge.map((s) => `${s.scene} ${s.voice}/${s.recall}/${s.drama}`).join(" · ")}</p>`
      : "";
    $("report").innerHTML = `<h2 style="margin-top:18px">Report</h2>
      <p>${sim.paths.toLocaleString()} paths simulated · ${sim.stuck_paths} stuck · ${sim.avg_recalls} memories recalled per path · retries ${esc(JSON.stringify(r.attempts ?? {}))}</p>
      <table><tr><th>Ending</th><th>Share</th><th>Paths</th><th></th></tr>${rows}</table>${judge}`;
  } catch {
    $("report").innerHTML = "";
  }
}

function watch(id) {
  clearInterval(polling);
  const tick = async () => {
    try {
      const build = await api(`/builds/${id}`);
      render(build);
      if (TERMINAL.has(build.status)) {
        clearInterval(polling);
        showReport(id);
        loadBuilds();
      }
    } catch (err) {
      clearInterval(polling);
      $("issues").innerHTML = `<div class="issue">${esc(err.message)}</div>`;
    }
  };
  tick();
  polling = setInterval(tick, 1000);
}

async function loadBuilds() {
  const builds = await api("/builds").catch(() => []);
  if (!builds.length) return;
  $("builds").innerHTML = builds
    .slice(0, 15)
    .map((b) => `<li><a href="#" data-id="${esc(b.id)}">${esc(b.id)}</a>
      <span>${esc(b.title ?? "")}</span><span class="status ${esc(b.status)}">${esc(b.status)}</span>
      <span class="muted">${esc(b.created_at)}</span></li>`)
    .join("");
  for (const a of $("builds").querySelectorAll("a[data-id]")) {
    a.addEventListener("click", (e) => {
      e.preventDefault();
      watch(a.dataset.id);
    });
  }
}

loadBuilds();
