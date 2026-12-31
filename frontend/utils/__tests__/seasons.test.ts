import { describe, expect, it } from "vitest";
import { greetingOn, seasonOn } from "../seasons";

describe("seasonOn", () => {
  it.each([
    [new Date(2026, 9, 30, 23, 59), null],
    [new Date(2026, 9, 31, 0, 0), "halloween"],
    [new Date(2026, 9, 31, 23, 59), "halloween"],
    [new Date(2026, 10, 1, 0, 0), null],
    [new Date(2026, 11, 24, 23, 59), null],
    [new Date(2026, 11, 25, 0, 0), "christmas"],
    [new Date(2026, 11, 31, 23, 59), "christmas"],
    [new Date(2027, 0, 1, 0, 0), "newYear"],
    [new Date(2027, 0, 1, 23, 59), "newYear"],
    [new Date(2027, 0, 2, 0, 0), null],
    // Every year.
    [new Date(2030, 11, 25), "christmas"],
  ])("%s: %s", (date, expected) => {
    expect(seasonOn(date)).toBe(expected);
  });
});

describe("greetingOn", () => {
  it.each([
    [new Date(2026, 11, 24, 23, 59), null],
    [new Date(2026, 11, 25, 0, 0), "christmas"],
    // The rest of Christmas has its effect, but no greeting.
    [new Date(2026, 11, 26, 0, 0), null],
    [new Date(2027, 0, 1, 0, 0), "newYear"],
    [new Date(2027, 0, 2, 0, 0), null],
    [new Date(2027, 9, 31, 12, 0), "halloween"],
  ])("%s: %s", (date, expected) => {
    expect(greetingOn(date)).toBe(expected);
  });
});
