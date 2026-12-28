// How many ways the story can still end, found by playing every remaining choice
// through the real engine. Same method as the Python path simulator, minus merging.
import { applyChoice, pickEnding } from "./play/engine.js";

export function endingOdds(game, state, fromScene, { applyChoice: apply, pickEnding: end } = { applyChoice, pickEnding }) {
  const counts = Object.fromEntries(game.endings.map((e) => [e.id, 0]));
  let paths = 0;
  const walk = (i, st) => {
    while (i < game.scenes.length && !game.scenes[i].choices?.length) i += 1;
    if (i >= game.scenes.length) {
      paths += 1;
      const ending = end(game, st);
      if (ending) counts[ending.id] += 1;
      return;
    }
    for (const choice of game.scenes[i].choices) walk(i + 1, apply(st, choice));
  };
  walk(fromScene, state);
  return { paths, counts };
}
