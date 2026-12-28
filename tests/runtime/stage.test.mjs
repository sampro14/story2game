import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

const dir = "examples/pay-by-friday";
const read = (f) => JSON.parse(readFileSync(`${dir}/${f}`, "utf8"));
const game = read("game.json");
const stage = read("stage.json");

test("every location and expression in the example has 3D art", () => {
  const people = new Set(game.characters.map((c) => c.id));
  for (const scene of game.scenes) {
    const world = stage.worlds[scene.bg];
    assert.ok(world, `no world for ${scene.bg}`);
    for (const id of scene.cast) assert.ok(stage.cast[`${id}:neutral:${world.light}`], `${id} in ${scene.id}`);
    const beats = [...scene.beats, ...(scene.choices ?? []).flatMap((c) => c.reply ?? [])];
    for (const b of beats) {
      if (!people.has(b.s) || !b.emotion || !scene.cast.includes(b.s)) continue;
      assert.ok(stage.cast[`${b.s}:${b.emotion}:${world.light}`], `${b.s} ${b.emotion} in ${scene.id}`);
    }
  }
});

test("every file stage.json names exists", () => {
  const files = [
    ...Object.values(stage.worlds).flatMap((w) => [w.file, w.depth]),
    ...Object.values(stage.cast).flatMap((c) => [c.file, c.blink.file]),
  ];
  for (const f of files) assert.ok(existsSync(`${dir}/${f}`), f);
});
