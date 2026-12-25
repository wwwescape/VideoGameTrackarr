import { describe, expect, it } from "vitest";
import { coverKind, coverProblem, hasSlipcaseCover } from "../copyCover";

const jpeg = { type: "image/jpeg", size: 500_000 };

describe("copyCover", () => {
  it("tells a full cover from a front cover", () => {
    // The GTA VI PS5 insert found online.
    expect(coverKind(2000, 1187)).toBe("full");
    expect(coverKind(750, 1000)).toBe("front");
    // A spine on its own, an in-between shape, a panorama.
    expect(coverKind(100, 1400)).toBeNull();
    expect(coverKind(1300, 1050)).toBeNull();
    expect(coverKind(3000, 1000)).toBeNull();
  });

  it("gives a slipcase's cover room for a wider spine", () => {
    expect(coverKind(2500, 1000)).toBeNull();
    expect(coverKind(2500, 1000, true)).toBe("full");
    expect(coverKind(3200, 1000, true)).toBeNull();
    expect(coverProblem(jpeg, { width: 2500, height: 1000 }, true)).toBeNull();
    expect(coverProblem(jpeg, { width: 200, height: 1200 }, true)).toBe("shape");
    // On a copy that isn't a slipcase, it says so rather than asking for a full cover.
    expect(coverProblem(jpeg, { width: 2500, height: 1000 })).toBe("slipcaseShape");
    expect(coverProblem(jpeg, { width: 3200, height: 1000 })).toBe("shape");

    expect(hasSlipcaseCover({ caseType: "slipcase" })).toBe(true);
    expect(hasSlipcaseCover({ caseType: "standard", outerSlipcase: true })).toBe(true);
    expect(hasSlipcaseCover({ caseType: "steelbook", outerSlipcase: false })).toBe(false);
    expect(hasSlipcaseCover(null)).toBe(false);
  });

  it("names what the server would refuse", () => {
    expect(coverProblem(jpeg, { width: 2000, height: 1187 })).toBeNull();
    expect(coverProblem(jpeg, { width: 750, height: 1000 })).toBeNull();
    expect(coverProblem({ type: "image/svg+xml", size: 10 }, { width: 2000, height: 1187 })).toBe("unsupported");
    expect(coverProblem(jpeg, null)).toBe("unsupported");
    expect(coverProblem({ type: "image/png", size: 51 * 1024 * 1024 }, { width: 2000, height: 1187 })).toBe(
      "tooLarge"
    );
    expect(coverProblem(jpeg, { width: 1600, height: 900 })).toBe("tooSmall");
    expect(coverProblem(jpeg, { width: 100, height: 1400 })).toBe("shape");
  });
});
