import { describe, expect, it } from "vitest";
import { COLOR_COUNT, createShow, MAX_SPARKS, MIN_WAIT, stepShow } from "../fireworks";

// A small seeded generator, so every run is the same show.
function seeded(seed = 7) {
  let state = seed;
  return () => {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  };
}

const STEP = 1 / 30;

describe("fireworks", () => {
  it.each([
    [1600, 900],
    [375, 700],
  ])("bursts in the upper part of a %i x %i screen, a few seconds apart", (width, height) => {
    const random = seeded();
    const show = createShow(width, height);
    const bursts: { at: number; y: number }[] = [];
    let most = 0;
    for (let at = 0; at < 60; at += STEP) {
      const rockets = [...show.rockets];
      stepShow(show, STEP, random);
      for (const rocket of rockets) if (!show.rockets.includes(rocket)) bursts.push({ at, y: rocket.y });
      most = Math.max(most, show.sparks.length);
    }

    expect(bursts.length).toBeGreaterThan(10);
    expect(bursts.length).toBeLessThanOrEqual(60 / MIN_WAIT + 1);
    for (const { y } of bursts) {
      expect(y).toBeGreaterThan(height * 0.1);
      expect(y).toBeLessThan(height * 0.5);
    }
    expect(most).toBeGreaterThan(0);
    expect(most).toBeLessThanOrEqual(MAX_SPARKS);
    expect(show.sparks.every(({ color }) => color >= 0 && color < COLOR_COUNT)).toBe(true);
  });

  it("burns every spark out", () => {
    const random = seeded();
    const show = createShow(1200, 800);
    while (show.sparks.length === 0) stepShow(show, STEP, random);
    show.rockets = [];
    show.wait = Infinity;
    for (let at = 0; at < 3; at += STEP) stepShow(show, STEP, random);
    expect(show.sparks).toHaveLength(0);
  });

  it("carries on after a long pause instead of jumping", () => {
    const random = seeded();
    const show = createShow(1200, 800);
    while (show.rockets.length === 0) stepShow(show, STEP, random);
    const before = show.rockets[0].y;
    stepShow(show, 3600, random);
    expect(Math.abs(show.rockets[0].y - before)).toBeLessThan(40);
  });
});
