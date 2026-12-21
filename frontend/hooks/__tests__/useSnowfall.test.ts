import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

let reducedMotion = false;
vi.mock("@mui/material/useMediaQuery", () => ({ default: () => reducedMotion }));

// Fresh each time: the hook remembers this visit's choice.
async function load() {
  vi.resetModules();
  return (await import("../useSnowfall")).useSnowfall;
}

describe("useSnowfall", () => {
  const items = new Map<string, string>();

  beforeEach(() => {
    items.clear();
    reducedMotion = false;
    vi.stubGlobal("localStorage", {
      getItem: (key: string) => items.get(key) ?? null,
      setItem: (key: string, value: string) => void items.set(key, value),
    });
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2026, 11, 24, 12));
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("is on by default in season, and a choice reaches everything using it and is remembered", async () => {
    const useSnowfall = await load();
    const shell = renderHook(() => useSnowfall());
    const settings = renderHook(() => useSnowfall());
    expect(shell.result.current.active).toBe(true);

    act(() => settings.result.current.setEnabled(false));

    expect(shell.result.current.active).toBe(false);
    expect(items.get("vgt.snowfall")).toBe("off");
  });

  it("starts off when the device asks for less motion, unless turned on", async () => {
    reducedMotion = true;
    const useSnowfall = await load();
    const { result } = renderHook(() => useSnowfall());
    expect(result.current).toMatchObject({ inSeason: true, active: false });

    act(() => result.current.setEnabled(true));
    expect(result.current.active).toBe(true);
  });

  it("ends by itself after January 6, in an app left open", async () => {
    vi.setSystemTime(new Date(2027, 0, 6, 23, 59));
    const useSnowfall = await load();
    const { result } = renderHook(() => useSnowfall());
    expect(result.current.active).toBe(true);

    act(() => void vi.advanceTimersByTime(2 * 60_000));
    expect(result.current).toMatchObject({ inSeason: false, active: false });
  });
});
