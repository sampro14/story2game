// story2game runtime engine: interpreter + memory store.
// Pure functions only (no DOM), so it runs in the browser and in `node --test`.
// Semantics must match src/story2game/engine/interpreter.py (parity-tested).

export const TRUST_MIN = 0;
export const TRUST_MAX = 100;

const clamp = (n) => Math.max(TRUST_MIN, Math.min(TRUST_MAX, n));

export function createState(game) {
  return {
    rel: Object.fromEntries(game.characters.map((c) => [c.id, c.start_trust])),
    flags: {},
    mem: [],
    recalls: [],
  };
}

export function evaluate(cond, st) {
  const test = (c) =>
    !c ? true
      : c.f != null ? !!st.flags[c.f]
      : c.rel ? (st.rel[c.rel[0]] ?? 0) >= c.rel[1]
      : c.any ? c.any.some(test)
      : c.all ? c.all.every(test)
      : true;
  return test(cond);
}

// First variant whose condition passes, else the default line; null = skip the beat.
export function resolve(beat, st) {
  if (beat.v) {
    for (const [i, x] of beat.v.entries()) {
      if (evaluate(x.if, st)) return { ...beat, t: x.t, r: x.r ?? null, variant: i };
    }
  }
  return beat.t != null ? { ...beat, r: null, variant: null } : null;
}

export const lineId = (ref, resolved) =>
  `${ref}.${resolved.variant == null ? "d" : `v${resolved.variant}`}`;

export const beatRef = (sceneId, beatIdx, choiceIdx = null) =>
  choiceIdx == null ? `${sceneId}.b${beatIdx}` : `${sceneId}.c${choiceIdx}.r${beatIdx}`;

// Count a recall only if the memory exists; returns false for an unbacked recall.
export function noteRecall(st, resolved) {
  if (!resolved.r) return true;
  if (!st.mem.includes(resolved.r)) return false;
  st.recalls.push(resolved.r);
  return true;
}

export function applyChoice(st, choice) {
  const next = {
    rel: { ...st.rel },
    flags: { ...st.flags },
    mem: [...st.mem],
    recalls: [...st.recalls],
  };
  for (const [id, delta] of Object.entries(choice.fx ?? {})) {
    next.rel[id] = clamp((next.rel[id] ?? 0) + delta);
  }
  for (const flag of choice.set ?? []) next.flags[flag] = true;
  if (choice.mem && !next.mem.includes(choice.mem.id)) next.mem.push(choice.mem.id);
  return next;
}

export const pickEnding = (game, st) => game.endings.find((e) => evaluate(e.if, st)) ?? null;

export function memoryIndex(game) {
  const out = {};
  for (const scene of game.scenes) {
    for (const choice of scene.choices ?? []) if (choice.mem) out[choice.mem.id] = choice.mem;
  }
  return out;
}

// Headless playthrough used by tests and by the "skip to ending" debug hook.
export function playRoute(game, picks) {
  let st = createState(game);
  const lines = [];
  const queue = [...picks];
  const show = (beats, refs) => {
    beats.forEach((beat, i) => {
      const resolved = resolve(beat, st);
      if (!resolved) return;
      lines.push(lineId(refs[i], resolved));
      noteRecall(st, resolved);
    });
  };
  for (const scene of game.scenes) {
    show(scene.beats, scene.beats.map((_, i) => beatRef(scene.id, i)));
    if (scene.choices?.length) {
      const k = queue.shift();
      const choice = scene.choices[k];
      st = applyChoice(st, choice);
      show(choice.reply ?? [], (choice.reply ?? []).map((_, j) => beatRef(scene.id, j, k)));
    }
  }
  const ending = pickEnding(game, st);
  return {
    picks,
    ending: ending ? ending.id : null,
    recalls: st.recalls,
    rel: st.rel,
    flags: Object.keys(st.flags).filter((f) => st.flags[f]).sort(),
    lines,
  };
}

// Progress is saved at scene boundaries so a player can come back for the next episode.
export class SaveStore {
  constructor(storage, title) {
    this.storage = storage;
    this.key = `s2g:${title}`;
  }
  load() {
    try {
      const raw = this.storage?.getItem(this.key);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }
  save(sceneIndex, state) {
    this.storage?.setItem(this.key, JSON.stringify({ sceneIndex, state, at: Date.now() }));
  }
  clear() {
    this.storage?.removeItem(this.key);
  }
}
