import { describe, expect, it } from "vitest";
import {
  BANK_MAX_HEIGHT,
  bankHeight,
  createSnow,
  isChristmasDay,
  isSnowSeason,
  LANDING_DEPTH,
  resizeSnow,
  stepSnow,
  type Snow,
} from "../snowfall";

// A small seeded generator, so every run is the same snow.
function seeded(seed = 7) {
  let state = seed;
  return () => {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  };
}

const STEP = 1 / 30;
function run(snow: Snow, seconds: number, random: () => number) {
  for (let step = 0; step < seconds / STEP; step += 1) stepSnow(snow, STEP, random);
}
const average = (values: Float32Array) => values.reduce((total, value) => total + value, 0) / values.length;
const steepest = ({ bank }: Snow) =>
  Math.max(...Array.from(bank.slice(1), (value, column) => Math.abs(value - bank[column])));

describe("isSnowSeason", () => {
  it.each([
    [new Date(2026, 11, 19, 23, 59), false],
    [new Date(2026, 11, 20, 0, 0), true],
    [new Date(2026, 11, 31, 23, 59), true],
    [new Date(2027, 0, 1), true],
    [new Date(2027, 0, 6, 23, 59), true],
    [new Date(2027, 0, 7, 0, 0), false],
    [new Date(2027, 6, 1), false],
    // Every year.
    [new Date(2030, 11, 25), true],
  ])("%s: %s", (date, expected) => {
    expect(isSnowSeason(date)).toBe(expected);
  });
});

describe("isChristmasDay", () => {
  it("is December 25 alone", () => {
    expect(isChristmasDay(new Date(2026, 11, 24, 23, 59))).toBe(false);
    expect(isChristmasDay(new Date(2026, 11, 25, 0, 0))).toBe(true);
    expect(isChristmasDay(new Date(2026, 11, 26, 0, 0))).toBe(false);
  });
});

describe("snow", () => {
  it("falls faster and larger the nearer it is", () => {
    const { flakes } = createSnow(1200, 800, seeded());
    const far = flakes.filter((flake) => flake.depth < 0.2);
    const near = flakes.filter((flake) => flake.depth > 0.7);
    expect(Math.min(...near.map((flake) => flake.speed))).toBeGreaterThan(Math.max(...far.map((flake) => flake.speed)));
    expect(Math.min(...near.map((flake) => flake.radius))).toBeGreaterThan(
      Math.max(...far.map((flake) => flake.radius))
    );
  });

  it("builds the bank up gradually, then levels off under its limit", () => {
    const random = seeded();
    const snow = createSnow(800, 600, random);
    expect(average(snow.bank)).toBe(0);

    run(snow, 90, random);
    const early = average(snow.bank);
    run(snow, 210, random);
    const later = average(snow.bank);
    run(snow, 600, random);
    const settled = average(snow.bank);

    expect(early).toBeGreaterThan(1);
    expect(later).toBeGreaterThan(early * 1.5);
    expect(settled).toBeGreaterThan(average(snow.limit) * 0.8);
    expect(Math.max(...snow.bank)).toBeLessThanOrEqual(BANK_MAX_HEIGHT);
    // The later snow adds far less per minute than the first.
    expect((settled - later) / 600).toBeLessThan((later - early) / 210);
    // No spikes: it's a smooth drift.
    expect(steepest(snow)).toBeLessThan(2);
  });

  it("lets a steep pile slide down without losing any", () => {
    const snow = { ...createSnow(400, 600, seeded()), flakes: [] };
    snow.bank[50] = 30;
    run(snow, 20, seeded());
    expect(steepest(snow)).toBeLessThan(2);
    expect(snow.bank.reduce((total, value) => total + value, 0)).toBeCloseTo(30, 2);
  });

  it("only lands the nearer flakes on the bank", () => {
    const random = seeded();
    const snow = createSnow(400, 300, random);
    snow.flakes = snow.flakes.filter((flake) => flake.depth <= LANDING_DEPTH);
    run(snow, 60, random);
    expect(average(snow.bank)).toBe(0);
  });

  it("carries on after a long pause instead of jumping", () => {
    const random = seeded();
    const snow = createSnow(400, 300, random);
    const before = snow.flakes.map((flake) => flake.y);
    stepSnow(snow, 3600, random);
    snow.flakes.forEach((flake, index) => expect(Math.abs(flake.y - before[index])).toBeLessThan(10));
  });

  it("keeps the bank when the window changes size", () => {
    const random = seeded();
    const snow = createSnow(800, 700, random);
    run(snow, 200, random);
    const wider = resizeSnow(snow, 1300, 700, random);
    expect(average(wider.bank)).toBeCloseTo(average(snow.bank), -1);
    expect(bankHeight(wider, 650)).toBeGreaterThan(0);
    expect(wider.flakes.length).toBeGreaterThan(snow.flakes.length);
  });
});
