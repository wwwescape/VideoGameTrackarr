import { describe, expect, it } from "vitest";
import { spineScanKind, spineScanProblem } from "../caseSpineScan";

const jpeg = { type: "image/jpeg", size: 500_000 };

describe("caseSpineScan", () => {
  it("tells a wrap-around scan from a spine on its own", () => {
    // The GTA VI PS5 insert found online.
    expect(spineScanKind(2000, 1187)).toBe("wrap");
    expect(spineScanKind(100, 1400)).toBe("spine");
    // A front cover, a square photo, a panorama.
    expect(spineScanKind(750, 1000)).toBeNull();
    expect(spineScanKind(1200, 1200)).toBeNull();
    expect(spineScanKind(3000, 1000)).toBeNull();
  });

  it("names what the server would refuse", () => {
    expect(spineScanProblem(jpeg, { width: 2000, height: 1187 })).toBeNull();
    expect(spineScanProblem({ type: "image/svg+xml", size: 10 }, { width: 2000, height: 1187 })).toBe("unsupported");
    expect(spineScanProblem(jpeg, null)).toBe("unsupported");
    expect(spineScanProblem({ type: "image/png", size: 51 * 1024 * 1024 }, { width: 2000, height: 1187 })).toBe(
      "tooLarge"
    );
    expect(spineScanProblem(jpeg, { width: 1600, height: 900 })).toBe("tooSmall");
    expect(spineScanProblem(jpeg, { width: 750, height: 1000 })).toBe("shape");
  });
});
