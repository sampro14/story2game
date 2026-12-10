// Parity tests: the JS runtime must reproduce the Python engine's golden routes.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  SaveStore, applyChoice, createState, evaluate, pickEnding, playRoute, resolve,
} from "../../runtime/engine.js";

const load = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const game = load("../../examples/pay-by-friday/game.json");
const golden = load("../fixtures/golden_routes.json");

test("golden routes match the Python engine", () => {
  assert.ok(golden.length >= 10);
  for (const expected of golden) {
    assert.deepEqual(playRoute(game, expected.picks), expected);
  }
});

test("condition language", () => {
  const st = createState(game);
  st.flags.a = true;
  assert.equal(evaluate(undefined, st), true);
  assert.equal(evaluate({ f: "a" }, st), true);
  assert.equal(evaluate({ f: "b" }, st), false);
  assert.equal(evaluate({ rel: ["kavya", 60] }, st), true);
  assert.equal(evaluate({ rel: ["kavya", 61] }, st), false);
  assert.equal(evaluate({ any: [{ f: "b" }, { f: "a" }] }, st), true);
  assert.equal(evaluate({ all: [{ f: "b" }, { f: "a" }] }, st), false);
});

test("variant-only beats are skipped when nothing matches", () => {
  const beat = { s: "kavya", v: [{ if: { f: "x" }, t: "only" }] };
  assert.equal(resolve(beat, createState(game)), null);
});

test("trust is clamped and applyChoice is pure", () => {
  const st = createState(game);
  let next = st;
  for (let i = 0; i < 5; i++) next = applyChoice(next, { fx: { kavya: 15, vikram: -15 }, set: ["x"] });
  assert.equal(next.rel.kavya, 100);
  assert.equal(next.rel.vikram, 0);
  assert.equal(st.rel.kavya, 60);
});

test("last ending is the fallback", () => {
  assert.equal(pickEnding(game, createState(game)).id, "broken");
});

test("save store round-trips", () => {
  const mem = new Map();
  const storage = { getItem: (k) => mem.get(k) ?? null, setItem: (k, v) => mem.set(k, v), removeItem: (k) => mem.delete(k) };
  const store = new SaveStore(storage, "t");
  store.save(4, createState(game));
  assert.equal(store.load().sceneIndex, 4);
  store.clear();
  assert.equal(store.load(), null);
});
