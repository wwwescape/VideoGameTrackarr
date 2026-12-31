import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

let reducedMotion = false;
vi.mock("@mui/material/useMediaQuery", () => ({ default: () => reducedMotion }));

// Fresh each time: the hook remembers this visit's choice.
async function load() {
  vi.resetModules();
  return (await import("../useSeasonalTheme")).useSeasonalTheme;
}

describe("useSeasonalTheme", () => {
  const items = new Map<string, string>();

  beforeEach(() => {
    items.clear();
    reducedMotion = false;
    vi.stubGlobal("localStorage", {
      getItem: (key: string) => items.get(key) ?? null,
      setItem: (key: string, value: string) => void items.set(key, value),
    });
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2026, 11, 26, 12));
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("is on by default, and a choice reaches everything using it and is remembered", async () => {
    const useSeasonalTheme = await load();
    const shell = renderHook(() => useSeasonalTheme());
    const settings = renderHook(() => useSeasonalTheme());
    expect(shell.result.current.season).toBe("christmas");

    act(() => settings.result.current.setEnabled(false));

    expect(shell.result.current.season).toBeNull();
    expect(items.get("vgt.snowfall")).toBe("off");
  });

  it("starts off when the device asks for less motion, unless turned on", async () => {
    reducedMotion = true;
    const useSeasonalTheme = await load();
    const { result } = renderHook(() => useSeasonalTheme());
    expect(result.current).toMatchObject({ season: null, enabled: false });

    act(() => result.current.setEnabled(true));
    expect(result.current.season).toBe("christmas");
  });

  it("moves on to the next event by itself, in an app left open", async () => {
    vi.setSystemTime(new Date(2026, 11, 31, 23, 59));
    const useSeasonalTheme = await load();
    const { result } = renderHook(() => useSeasonalTheme());
    expect(result.current.season).toBe("christmas");

    act(() => void vi.advanceTimersByTime(2 * 60_000));
    expect(result.current.season).toBe("newYear");

    act(() => void vi.advanceTimersByTime(24 * 60 * 60_000));
    expect(result.current).toMatchObject({ season: null, enabled: true });
  });

  it("greets on the day itself, with less motion too, but not once turned off", async () => {
    vi.setSystemTime(new Date(2027, 0, 1, 9));
    reducedMotion = true;
    const useSeasonalTheme = await load();
    const { result } = renderHook(() => useSeasonalTheme());
    expect(result.current).toMatchObject({ season: null, greeting: "newYear" });

    act(() => result.current.setEnabled(false));
    expect(result.current.greeting).toBeNull();
  });
});
