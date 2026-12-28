// Loader + game loop. Usage: index.html?game=<url of game.json>
// The asset manifest is read from manifest.json next to game.json, if present.

import { AudioDirector } from "./audio.js";
import {
  SaveStore, applyChoice, beatRef, createState, lineId, memoryIndex, noteRecall, pickEnding, resolve,
} from "./engine.js";
import { Renderer2D } from "./render2d.js";
import { Renderer3D } from "./render3d.js";

const DEFAULT_GAME = "../examples/pay-by-friday/game.json";

async function loadJson(url, optional = false) {
  const res = await fetch(url);
  if (!res.ok) {
    if (optional) return null;
    throw new Error(`could not load ${url} (${res.status})`);
  }
  return res.json();
}

class Player {
  constructor(root, game, manifest, baseUrl, stage = null) {
    this.game = game;
    try {
      if (stage && Renderer3D.supported()) this.view = new Renderer3D(root, { game, manifest, baseUrl, stage });
    } catch (err) {
      console.warn("3D stage unavailable, using the 2D one:", err);
    }
    this.view ??= new Renderer2D(root, { game, manifest, baseUrl });
    this.audio = new AudioDirector(manifest, baseUrl);
    this.view.onMute(() => this.audio.toggleMute());
    this.memories = memoryIndex(game);
    this.store = new SaveStore(window.localStorage, game.title);
    this.castSeen = new Set();
  }

  // Lets a page that embeds the game (see demo/) follow along. Nothing here depends on a listener.
  announce(kind, detail = {}) {
    window.dispatchEvent(new CustomEvent("s2g", {
      detail: { kind, sceneIndex: this.index, state: structuredClone(this.st), ...detail },
    }));
  }

  async start() {
    const saved = this.store.load();
    const ep = this.game.episodes[0];
    let resume = false;
    if (saved && saved.sceneIndex > 0 && saved.sceneIndex < this.game.scenes.length) {
      const next = this.game.scenes[saved.sceneIndex];
      const pick = await this.view.card({
        kicker: this.game.title,
        title: "Welcome back",
        text: `Your choices are remembered. Continue from episode ${next.ep}?`,
        actions: [{ label: "Continue" }, { label: "Start over", secondary: true }],
      });
      resume = pick === 0;
    } else {
      await this.view.card({
        kicker: "An interactive microdrama",
        title: this.game.title,
        text: this.game.logline || `You are ${this.game.player.name}, ${this.game.player.role}.`,
        actions: [{ label: "Play" }],
      });
    }
    if (resume) {
      this.st = saved.state;
      this.index = saved.sceneIndex;
    } else {
      this.store.clear();
      this.st = createState(this.game);
      this.index = 0;
      this.announce("start");
      await this.episodeCard(ep);
    }
    if (resume) this.announce("resume");
    await this.loop();
  }

  episodeCard(ep) {
    return this.view.card({ kicker: `Episode ${ep.n}`, title: ep.title, text: "", actions: [{ label: "Begin" }] });
  }

  async loop() {
    const scenes = this.game.scenes;
    while (this.index < scenes.length) {
      const scene = scenes[this.index];
      if (this.index > 0 && scenes[this.index - 1].ep !== scene.ep && !this.justResumed) {
        await this.episodeCard(this.game.episodes.find((e) => e.n === scene.ep));
      }
      this.justResumed = false;
      await this.playScene(scene);
      this.index += 1;
      this.store.save(this.index, this.st);
      const next = scenes[this.index];
      if (next && next.ep !== scene.ep) await this.episodeEnd(scene.ep);
    }
    await this.ending();
  }

  async playScene(scene) {
    for (const id of scene.cast ?? []) this.castSeen.add(id);
    this.view.setScene(scene);
    this.view.updateTrust(this.st.rel, this.castSeen);
    this.audio.scene(scene);
    await this.playBeats(scene.beats, (i) => beatRef(scene.id, i));
    if (!scene.choices?.length) return;
    const k = await this.view.showChoices(scene.choices);
    const choice = scene.choices[k];
    this.st = applyChoice(this.st, choice);
    this.announce("choice", { choice, chosenIn: scene.id });
    this.view.showEffects(choice.fx);
    this.view.updateTrust(this.st.rel, this.castSeen);
    await this.playBeats(choice.reply ?? [], (j) => beatRef(scene.id, j, k));
  }

  async playBeats(beats, refOf) {
    for (const [i, beat] of beats.entries()) {
      const resolved = resolve(beat, this.st);
      if (!resolved) continue;
      if (resolved.r && noteRecall(this.st, resolved)) {
        this.view.showRecall(resolved.s, this.memories[resolved.r]);
        this.announce("recall", { speaker: resolved.s, memory: resolved.r });
      }
      this.audio.beat(resolved, lineId(refOf(i), resolved));
      await this.view.showBeat(resolved);
    }
  }

  async episodeEnd(n) {
    const ep = this.game.episodes.find((e) => e.n === n);
    const pick = await this.view.card({
      kicker: `End of episode ${n}`,
      title: ep?.title ?? "",
      text: ep?.cliffhanger ?? "",
      stats: "Progress saved. Everyone will remember what you did.",
      actions: [{ label: `Continue to episode ${n + 1}` }, { label: "Stop here", secondary: true }],
    });
    if (pick === 1) {
      await this.view.card({ kicker: "Saved", title: "See you next episode", text: "", actions: [{ label: "Resume now" }] });
    }
    this.justResumed = true;
    await this.episodeCard(this.game.episodes.find((e) => e.n === n + 1));
  }

  async ending() {
    const ending = pickEnding(this.game, this.st);
    this.audio.setMusic(ending?.music);
    const rel = this.game.characters
      .filter((c) => this.castSeen.has(c.id))
      .map((c) => `${c.name} ${this.st.rel[c.id]}`)
      .join(" · ");
    this.store.clear();
    await this.view.card({
      kicker: "Ending",
      title: ending?.title ?? "The end",
      text: ending?.text ?? "",
      stats: `Memories recalled: <b>${this.st.recalls.length}</b><br>Trust: ${rel}`,
      actions: [{ label: "Play again" }],
    });
    window.location.reload();
  }
}

async function main() {
  const root = document.getElementById("app");
  const params = new URLSearchParams(window.location.search);
  const gameUrl = new URL(params.get("game") ?? DEFAULT_GAME, window.location.href);
  try {
    const game = await loadJson(gameUrl);
    const manifest = await loadJson(new URL("manifest.json", gameUrl), true);
    const stage = await loadJson(new URL("stage.json", gameUrl), true);
    document.title = `${game.title} · story2game`;
    await new Player(root, game, manifest, gameUrl, stage).start();
  } catch (err) {
    root.innerHTML = `<div class="card"><h1>Could not start</h1><p class="error"></p></div>`;
    root.querySelector(".error").textContent = String(err.message ?? err);
    console.error(err);
  }
}

main();
