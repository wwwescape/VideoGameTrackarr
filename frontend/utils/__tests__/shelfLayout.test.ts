import { describe, expect, it } from "vitest";
import type { CaseType, ShelfCaseEntry } from "../../api/types";
import { shelfPlatform } from "../../test/shelfFixtures";
import { buildShelfItems, packRows, platformCaseSize, type ShelfItem } from "../shelfLayout";

const PS5 = shelfPlatform(1, "PlayStation 5", 171, 12);
const SWITCH = shelfPlatform(2, "Nintendo Switch", 170, 10.5);

const shelfCase = (
  gameId: number,
  name: string,
  platformId: number,
  steelbook = false
): ShelfCaseEntry => ({
  gameId,
  name,
  platformId,
  steelbook,
});

describe("platformCaseSize", () => {
  it("draws a platform's case at the scale", () => {
    expect(platformCaseSize(PS5, 0.4)).toEqual({ width: 18, height: 259 });
  });

  it("draws a Steelbook as tall as the case, a steel rim wider on each side", () => {
    // 1.5mm rims at 259px for 171mm: 2px each side.
    expect(platformCaseSize(PS5, 0.4, true)).toEqual({ width: 22, height: 259 });
    expect(platformCaseSize(SWITCH, 0.4, true)).toEqual({ width: 20, height: 257 });
  });
});

describe("buildShelfItems", () => {
  const cases = [
    shelfCase(1, "Astro Bot", 1),
    shelfCase(2, "Bayonetta 3", 2),
    shelfCase(3, "Celeste", 2),
  ];

  it("keeps the requested order, platforms mixed", () => {
    expect(buildShelfItems(cases, [PS5, SWITCH], 0.4).map((item) => item.case.name)).toEqual([
      "Astro Bot",
      "Bayonetta 3",
      "Celeste",
    ]);
  });

  it("sizes each case from its platform's case", () => {
    const [astro, bayonetta] = buildShelfItems(cases, [PS5, SWITCH], 0.4);
    expect([astro.width, astro.height]).toEqual([18, 259]);
    expect([bayonetta.width, bayonetta.height]).toEqual([16, 257]);
  });

  it("makes a slipcase as wide as the cases inside, plus its cardboard", () => {
    const slipcase = (...caseTypes: CaseType[]): ShelfCaseEntry => ({
      ...shelfCase(1, "Trilogy", 1),
      slipcase: true,
      contents: caseTypes.map((caseType, index) => ({ gameId: index + 2, name: "Game", caseType })),
    });
    const width = (...caseTypes: CaseType[]) => buildShelfItems([slipcase(...caseTypes)], [PS5], 0.4)[0].width;

    // A case is 18px, a Steelbook 22px, the card 3px a side.
    expect(width("standard", "standard", "standard")).toBe(3 * 18 + 6);
    expect(width("standard", "steelbook")).toBe(18 + 22 + 6);
    expect(width("standard_and_steelbook")).toBe(18 + 22 + 6);
    expect(width()).toBe(18 + 6);

    const [box, standard] = buildShelfItems([slipcase(), shelfCase(1, "Trilogy", 1)], [PS5], 0.4);
    expect([box.key, standard.key]).toEqual(["1:1:b", "1:1:c"]);
    expect(box.height).toBe(259 + 6);
  });

  it("makes a slipcase with a cover as wide as its spine, within reason", () => {
    const boxed = (spineAspect: number | null, slipcase = true): ShelfCaseEntry => ({
      ...shelfCase(1, "Anniversary", 1),
      slipcase,
      caseType: "standard_and_steelbook",
      spineAspect,
      contents: [],
    });
    const width = (entry: ShelfCaseEntry) => buildShelfItems([entry], [PS5], 0.4)[0].width;

    // 265px tall; 46px wide worked out from what's inside.
    expect(width(boxed(0.2))).toBe(53);
    expect(width(boxed(null))).toBe(46);
    expect(width(boxed(1.4))).toBe(3 * 46);
    // A plain case keeps its own width.
    expect(width(boxed(0.2, false))).toBe(18);
    // Inside a set without a cover, a boxed copy counts as wide as its own cover makes it.
    const contents = [{ gameId: 2, name: "Boxed", caseType: "standard" as const, outerSlipcase: true, spineAspect: 0.2 }];
    expect(width({ ...boxed(null), caseType: "slipcase", contents })).toBe(53 + 6);
  });

  it("makes one copy's own slipcase as wide as its own case or cases", () => {
    const boxed = (caseType: CaseType): ShelfCaseEntry => ({
      ...shelfCase(1, "Anniversary", 1),
      slipcase: true,
      caseType,
      contents: [],
    });
    const width = (entry: ShelfCaseEntry) => buildShelfItems([entry], [PS5], 0.4)[0].width;

    expect(width(boxed("standard"))).toBe(18 + 6);
    expect(width(boxed("steelbook"))).toBe(22 + 6);
    expect(width(boxed("standard_and_steelbook"))).toBe(18 + 22 + 6);
    // Inside a box set it takes its own box's width.
    const contents = [
      { gameId: 2, name: "Boxed", caseType: "standard_and_steelbook" as const, outerSlipcase: true },
      { gameId: 3, name: "Plain", caseType: "standard" as const },
    ];
    expect(width({ ...boxed("slipcase"), contents })).toBe(46 + 18 + 6);
  });

  it("keeps a game's case and Steelbook on one platform apart, each at its own size", () => {
    const [standard, steel] = buildShelfItems(
      [shelfCase(1, "Astro Bot", 1), shelfCase(1, "Astro Bot", 1, true)],
      [PS5],
      0.4
    );
    expect([standard.key, steel.key]).toEqual(["1:1:c", "1:1:s"]);
    expect([standard.width, standard.height]).toEqual([18, 259]);
    expect([steel.width, steel.height]).toEqual([22, 259]);
  });

  it("gives two copies of one game on one platform keys of their own", () => {
    const keys = buildShelfItems(
      [shelfCase(1, "Astro Bot", 1), shelfCase(1, "Astro Bot", 1), shelfCase(1, "Astro Bot", 1, true)],
      [PS5],
      0.4
    ).map((item) => item.key);
    expect(keys).toEqual(["1:1:c", "1:1:c:1", "1:1:s"]);
  });

  it("skips a case whose platform isn't in the payload", () => {
    expect(buildShelfItems(cases, [PS5], 0.4).map((item) => item.case.name)).toEqual(["Astro Bot"]);
  });

  it("scales every case", () => {
    const [small] = buildShelfItems([cases[0]], [PS5], 0.25);
    const [large] = buildShelfItems([cases[0]], [PS5], 0.7);
    expect(large.height).toBeGreaterThan(small.height * 2.5);
  });
});

describe("packRows", () => {
  const item = (key: string, width: number): ShelfItem =>
    ({ key, width, height: width * 10, platform: PS5, case: shelfCase(1, key, 1) }) as ShelfItem;

  it("fills a row, then starts the next, losing nothing", () => {
    const rows = packRows([item("a", 20), item("b", 20), item("c", 20)], 45, 3);
    expect(rows.map((row) => row.items.map((entry) => entry.key))).toEqual([["a", "b"], ["c"]]);
    expect(rows[0].height).toBe(200);
  });

  it("gives a case wider than the shelf a row of its own", () => {
    const rows = packRows([item("wide", 100), item("b", 10)], 50, 3);
    expect(rows.map((row) => row.items.map((entry) => entry.key))).toEqual([["wide"], ["b"]]);
  });

  it("handles an empty shelf", () => {
    expect(packRows([], 500)).toEqual([]);
  });
});
