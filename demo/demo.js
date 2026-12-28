// Shows the embedded game's live state. The game runs unmodified in the iframe and
// announces each step as an "s2g" event on its own window (see runtime/main.js).
import { createState, memoryIndex, SaveStore } from "./play/engine.js";
import { endingOdds } from "./odds.js";

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
};

const game = await (await fetch("examples/pay-by-friday/game.json")).json();
const memories = memoryIndex(game);
const names = Object.fromEntries(game.characters.map((c) => [c.id, c.name]));
const joined = (ids) => new Intl.ListFormat("en").format(ids.map((id) => names[id]));
let log = [];

function person(name, ids, recalls) {
  const row = el("div", "person");
  row.append(el("strong", "", name));
  if (!ids.length) row.append(el("span", "none", "Nothing yet"));
  else {
    const list = el("ul");
    for (const id of ids) {
      const again = recalls.includes(id);
      list.append(el("li", again ? "recalled" : "", memories[id].t + (again ? " (recalled)" : "")));
    }
    row.append(list);
  }
  return row;
}

function render(state, nextScene) {
  const cast = game.characters
    .filter((c) => Object.values(memories).some((m) => m.who.includes(c.id)))
    .map((c) => person(c.name, state.mem.filter((id) => memories[id].who.includes(c.id)), state.recalls));
  const unseen = state.mem.filter((id) => !memories[id].who.length);
  if (unseen.length) cast.push(person("Only you", unseen, state.recalls));
  $("cast").replaceChildren(...cast);

  const { paths, counts } = endingOdds(game, state, nextScene);
  $("paths").textContent = paths === 1
    ? "Your ending is decided."
    : `${paths.toLocaleString("en")} paths left from here.`;
  $("odds").replaceChildren(...game.endings.map((e) => {
    const share = Math.round((counts[e.id] / paths) * 100);
    const row = el("div", counts[e.id] ? "odd" : "odd gone");
    const track = el("div", "track");
    const fill = el("i");
    fill.style.width = `${share}%`;
    track.append(fill);
    row.append(el("span", "", e.title), track, el("b", "", `${share}%`));
    return row;
  }));
}

function note(text) {
  log = [text, ...log].slice(0, 4);
  $("log").replaceChildren(...log.map((t) => el("li", "", t)));
}

function onStep({ detail: d }) {
  if (d.kind === "start") { log = []; note("The story begins. Nobody has anything on you yet."); }
  if (d.kind === "resume") { log = []; note("Welcome back. Everyone still remembers."); }
  if (d.kind === "choice") {
    const who = d.choice.mem?.who ?? [];
    note(`You chose: “${d.choice.t}” ${who.length ? `${joined(who)} will remember.` : "Nobody saw."}`);
  }
  if (d.kind === "recall") {
    note(`${names[d.speaker] ?? "Someone"} brought up: ${memories[d.memory].t}`);
  }
  render(d.state, d.kind === "choice" ? d.sceneIndex + 1 : d.kind === "recall" ? afterRecall(d) : d.sceneIndex);
}

// A recall can land before or after its own scene's choice; the scene is settled once its choice is stored.
function afterRecall({ state, sceneIndex }) {
  const ids = (game.scenes[sceneIndex].choices ?? []).map((c) => c.mem?.id);
  return ids.some((id) => state.mem.includes(id)) ? sceneIndex + 1 : sceneIndex;
}

const frame = $("game");
let listening = null;
function attach() {
  const win = frame.contentWindow;
  if (!win || listening === win.document) return;
  listening = win.document;
  win.addEventListener("s2g", onStep);
}
frame.addEventListener("load", attach);
if (frame.contentDocument?.readyState === "complete") attach();

$("restart").addEventListener("click", () => {
  new SaveStore(window.localStorage, game.title).clear();
  log = [];
  note("Press Play to begin.");
  render(createState(game), 0);
  frame.contentWindow.location.reload();
});

render(createState(game), 0);
