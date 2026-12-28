import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";

const site = join(mkdtempSync(join(tmpdir(), "s2g-demo-")), "site");
execFileSync("python3", ["scripts/build_demo.py", site]);
const load = (p) => import(pathToFileURL(join(site, p)).href);
const { endingOdds } = await load("odds.js");
const { applyChoice, createState } = await load("play/engine.js");
const game = JSON.parse(readFileSync(join(site, "examples/pay-by-friday/game.json"), "utf8"));
const report = JSON.parse(readFileSync("examples/pay-by-friday/report.json", "utf8"));

test("odds before the first choice match the Python path simulator", () => {
  const { paths, counts } = endingOdds(game, createState(game), 0);
  assert.equal(paths, report.simulation.paths);
  for (const e of report.simulation.endings) assert.equal(counts[e.id], e.paths);
});

test("one choice cuts the remaining paths to a third, and the last leaves one ending", () => {
  let st = createState(game);
  game.scenes.forEach((scene, i) => {
    if (scene.choices?.length) st = applyChoice(st, scene.choices[0]);
    if (i === 0) assert.equal(endingOdds(game, st, 1).paths, report.simulation.paths / 3);
  });
  const { paths, counts } = endingOdds(game, st, game.scenes.length);
  assert.equal(paths, 1);
  assert.equal(Object.values(counts).reduce((a, b) => a + b), 1);
});
