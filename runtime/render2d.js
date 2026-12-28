// 2.5D renderer: painted backgrounds, expression portraits, camera moves.
// render3d.js extends it for games that ship path-traced art.

export const el = (tag, cls, html) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (html != null) node.innerHTML = html;
  return node;
};

const escapeHtml = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const INTENT_LABEL = { open: "Open", guarded: "Guarded", bold: "Bold" };

export class Renderer2D {
  constructor(root, { game, manifest, baseUrl }) {
    this.game = game;
    this.baseUrl = baseUrl;
    this.names = Object.fromEntries(game.characters.map((c) => [c.id, c.name]));
    this.names[game.player.id] = game.player.name;
    this.bgFiles = Object.fromEntries((manifest?.backgrounds ?? []).map((b) => [b.id, b.file]));
    this.portraitFiles = Object.fromEntries(
      (manifest?.portraits ?? []).map((p) => [`${p.char}:${p.emotion}`, p.file]),
    );
    this.emotions = {};
    this.typing = null;

    root.innerHTML = "";
    this.stage = el("div", "stage cam-wide");
    this.camera = el("div", "camera");
    this.bg = el("div", "bg");
    this.cast = el("div", "cast");
    this.camera.append(this.bg, this.cast, el("div", "vignette"));
    this.hud = el("div", "hud", `<span class="place"></span>
      <span class="tools"><button data-act="mute" title="Sound">♪</button>
      <button data-act="trust" title="Relationships">♥</button></span>`);
    this.trust = el("div", "trust");
    this.trust.hidden = true;
    this.dialog = el("div", "dialog", `<div class="name"></div><div class="text"></div><div class="next">tap ▸</div>`);
    this.stage.append(this.camera, this.hud, this.trust, this.dialog);
    root.append(this.stage);

    this.hud.querySelector('[data-act="trust"]').addEventListener("click", (e) => {
      e.stopPropagation();
      this.trust.hidden = !this.trust.hidden;
    });
  }

  onMute(handler) {
    const btn = this.hud.querySelector('[data-act="mute"]');
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      btn.style.opacity = handler() ? 0.4 : 1;
    });
  }

  asset(file) {
    return file ? new URL(file, this.baseUrl).href : null;
  }

  setCam(cam) {
    for (const c of [...this.stage.classList]) if (c.startsWith("cam-")) this.stage.classList.remove(c);
    this.stage.classList.add(`cam-${cam || "wide"}`);
  }

  setScene(scene) {
    this.scene = scene;
    this.hud.querySelector(".place").textContent = scene.place;
    const bg = this.asset(this.bgFiles[scene.bg]);
    this.bg.style.backgroundImage = bg
      ? `url("${bg}")`
      : "linear-gradient(160deg, #4a2234, #1d0f16 60%, #120a0e)";
    this.cast.innerHTML = "";
    for (const id of scene.cast ?? []) {
      const slot = el("div", "portrait");
      slot.dataset.char = id;
      this.cast.append(slot);
      this.drawPortrait(id, this.emotions[id] ?? "neutral");
    }
    this.setCam("wide");
  }

  drawPortrait(id, emotion) {
    const slot = this.cast.querySelector(`[data-char="${id}"]`);
    if (!slot) return;
    const file = this.portraitFiles[`${id}:${emotion}`] ?? this.portraitFiles[`${id}:neutral`];
    if (file) {
      const src = this.asset(file);
      const img = slot.querySelector("img") ?? slot.appendChild(el("img"));
      img.alt = this.names[id] ?? id;
      if (img.getAttribute("src") !== src) img.src = src;
    } else if (!slot.firstChild) {
      slot.append(el("div", "fallback", escapeHtml((this.names[id] ?? id)[0])));
    }
  }

  // Show one resolved beat; resolves when the player taps to continue.
  showBeat(beat) {
    const speaker = beat.s;
    if (beat.emotion && this.names[speaker]) this.emotions[speaker] = beat.emotion;
    if (this.names[speaker]) this.drawPortrait(speaker, this.emotions[speaker] ?? "neutral");
    for (const slot of this.cast.children) {
      slot.classList.toggle("speaking", slot.dataset.char === speaker);
    }
    if (beat.cam) this.setCam(beat.cam);

    const kind = speaker === "narr" ? "narr" : speaker === "phone" ? "phone" : "char";
    this.dialog.className = `dialog ${kind}`;
    this.dialog.querySelector(".name").textContent =
      kind === "char" ? (this.names[speaker] ?? speaker) : kind === "phone" ? "Phone" : "";
    return this.type(beat.t);
  }

  type(text) {
    const box = this.dialog.querySelector(".text");
    box.textContent = "";
    return new Promise((resolve) => {
      let i = 0;
      let done = false;
      const timer = setInterval(() => {
        i += 2;
        box.textContent = text.slice(0, i);
        if (i >= text.length) finish();
      }, 22);
      const finish = () => {
        clearInterval(timer);
        box.textContent = text;
        done = true;
      };
      const onTap = (e) => {
        if (e.target.closest("button")) return;
        if (!done) return finish();
        this.stage.removeEventListener("click", onTap);
        document.removeEventListener("keydown", onKey);
        resolve();
      };
      const onKey = (e) => {
        if (![" ", "Enter", "ArrowRight"].includes(e.key) || e.target.closest?.("button")) return;
        e.preventDefault(); // otherwise the same key press also picks the first choice
        onTap(e);
      };
      this.stage.addEventListener("click", onTap);
      document.addEventListener("keydown", onKey);
    });
  }

  // Resolves with the index of the picked choice.
  showChoices(choices) {
    const wrap = el("div", "choices");
    this.dialog.querySelector(".next").style.visibility = "hidden";
    return new Promise((resolve) => {
      choices.forEach((choice, k) => {
        const btn = el(
          "button",
          null,
          `${escapeHtml(choice.t)}${choice.intent ? `<small>${INTENT_LABEL[choice.intent]}</small>` : ""}`,
        );
        btn.style.animationDelay = `${k * 90}ms`;
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          wrap.remove();
          this.stage.classList.remove("choosing");
          this.dialog.querySelector(".next").style.visibility = "";
          resolve(k);
        });
        wrap.append(btn);
      });
      this.stage.append(wrap);
      this.stage.classList.add("choosing");
      wrap.querySelector("button")?.focus({ preventScroll: true });
    });
  }

  toast(html, cls = "") {
    const node = el("div", `toast ${cls}`, html);
    this.stage.append(node);
    setTimeout(() => node.remove(), 4300);
  }

  showRecall(charId, memory) {
    this.toast(`<b>${escapeHtml(this.names[charId] ?? charId)} remembers:</b> ${escapeHtml(memory.t)}`);
  }

  showEffects(fx) {
    const parts = Object.entries(fx ?? {})
      .filter(([, d]) => d)
      .map(([id, d]) => `<span class="${d > 0 ? "up" : "down"}">${escapeHtml(this.names[id] ?? id)} ${d > 0 ? "▲" : "▼"}</span>`);
    if (parts.length) this.toast(parts.join(" &nbsp; "), "fx");
  }

  updateTrust(rel, castSeen) {
    this.trust.innerHTML = this.game.characters
      .filter((c) => castSeen.has(c.id))
      .map((c) => `<div class="row"><span>${escapeHtml(c.name)}</span>
        <span class="bar"><i style="width:${rel[c.id]}%"></i></span><span>${rel[c.id]}</span></div>`)
      .join("") || "<em>No one yet.</em>";
  }

  // Full-screen card. `actions` = [{label, secondary?}]; resolves with the picked index.
  card({ kicker = "", title = "", text = "", stats = "", actions = [{ label: "Continue" }] }) {
    const node = el("div", "card", `<div class="kicker">${escapeHtml(kicker)}</div>
      <h1>${escapeHtml(title)}</h1><p>${escapeHtml(text)}</p>
      ${stats ? `<div class="stats">${stats}</div>` : ""}<div class="actions"></div>`);
    return new Promise((resolve) => {
      actions.forEach((a, i) => {
        const btn = el("button", a.secondary ? "secondary" : "", escapeHtml(a.label));
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          node.remove();
          resolve(i);
        });
        node.querySelector(".actions").append(btn);
      });
      this.stage.append(node);
    });
  }
}
