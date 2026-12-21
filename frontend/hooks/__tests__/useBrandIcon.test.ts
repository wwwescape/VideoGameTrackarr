import { renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useBrandFavicon, useBrandIcon } from "../useBrandIcon";

let active = false;
vi.mock("../useSnowfall", () => ({ useSnowfall: () => ({ active }) }));

const favicon = () => document.querySelector('link[type="image/svg+xml"]')?.getAttribute("href");

describe("the app's icon", () => {
  beforeEach(() => {
    document.head.innerHTML = '<link rel="icon" href="/icon-master.svg" type="image/svg+xml" />';
  });
  afterEach(() => {
    document.head.innerHTML = "";
  });

  it("wears a hat only while the Christmas theme is on", () => {
    active = false;
    const { result, rerender } = renderHook(() => useBrandIcon());
    expect(result.current).toBe("/icon-master.svg");
    active = true;
    rerender();
    expect(result.current).toBe("/icon-christmas.svg");
  });

  it("changes the browser tab's icon too, and puts it back", () => {
    active = true;
    const { rerender, unmount } = renderHook(() => useBrandFavicon());
    expect(favicon()).toBe("/icon-christmas.svg");
    active = false;
    rerender();
    expect(favicon()).toBe("/icon-master.svg");
    active = true;
    rerender();
    unmount();
    expect(favicon()).toBe("/icon-master.svg");
  });
});
