import { renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { SeasonId } from "../../utils/seasons";
import { useBrandFavicon, useBrandIcon } from "../useBrandIcon";

let season: SeasonId | null = null;
vi.mock("../useSeasonalTheme", () => ({ useSeasonalTheme: () => ({ season }) }));

const favicon = () => document.querySelector("link")?.getAttribute("href");

describe("the app's icon", () => {
  beforeEach(() => {
    document.head.innerHTML = '<link rel="icon" href="/icon-master.svg" type="image/svg+xml" />';
  });
  afterEach(() => {
    document.head.innerHTML = "";
  });

  it("is dressed up only during an event", () => {
    season = null;
    const { result, rerender } = renderHook(() => useBrandIcon());
    expect(result.current).toBe("/icon-master.svg");
    for (const [id, icon] of [
      ["christmas", "/icon-christmas.svg"],
      ["newYear", "/icon-new-year.svg"],
      ["halloween", "/icon-halloween.svg"],
    ] as const) {
      season = id;
      rerender();
      expect(result.current).toBe(icon);
    }
  });

  it("changes the browser tab's icon too, and puts it back", () => {
    season = "christmas";
    const { rerender, unmount } = renderHook(() => useBrandFavicon());
    expect(favicon()).toBe("/icon-christmas.svg");
    season = null;
    rerender();
    expect(favicon()).toBe("/icon-master.svg");
    season = "halloween";
    rerender();
    expect(favicon()).toBe("/icon-halloween.svg");
    unmount();
    expect(favicon()).toBe("/icon-master.svg");
  });
});
