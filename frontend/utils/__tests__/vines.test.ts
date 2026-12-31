import { describe, expect, it } from "vitest";
import { createVines, VINES_HEIGHT } from "../vines";

describe("createVines", () => {
  it.each([320, 1280, 2560])("runs several vines the whole %i px, with leaves, inside their height", (width) => {
    const vines = createVines(width);
    expect(vines.length).toBeGreaterThan(1);
    for (const { path, leaves } of vines) {
      expect(path).toMatch(/^M0 /);
      expect(path).toMatch(new RegExp(`L${width} [\\d.]+$`));
      expect(leaves.length).toBeGreaterThan(0);
      for (const { x, y } of leaves) {
        expect(x).toBeLessThan(width);
        expect(y).toBeGreaterThan(0);
        expect(y).toBeLessThan(VINES_HEIGHT);
      }
    }
  });

  it("draws the same vines for the same width", () => {
    expect(createVines(900)).toEqual(createVines(900));
  });

  it("copes with no room at all", () => {
    expect(() => createVines(0)).not.toThrow();
  });
});
