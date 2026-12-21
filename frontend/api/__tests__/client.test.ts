import { afterEach, describe, expect, it, vi } from "vitest";
import { API_BASE_URL, apiClient, resolveImageUrl } from "../client";

describe("resolveImageUrl", () => {
  it("asks IGDB for the given size instead of the stored one", () => {
    expect(
      resolveImageUrl("https://images.igdb.com/igdb/image/upload/t_720p/co6qqa.jpg", "t_cover_big")
    ).toBe("https://images.igdb.com/igdb/image/upload/t_cover_big/co6qqa.jpg");
    expect(
      resolveImageUrl(
        "https://images.igdb.com/igdb/image/upload/t_1080p/el176.png",
        "t_screenshot_big"
      )
    ).toBe("https://images.igdb.com/igdb/image/upload/t_screenshot_big/el176.png");
  });

  it("replaces whatever size an older library stored", () => {
    expect(
      resolveImageUrl(
        "https://images.igdb.com/igdb/image/upload/t_cover_big/co1.jpg",
        "t_cover_small"
      )
    ).toBe("https://images.igdb.com/igdb/image/upload/t_cover_small/co1.jpg");
    expect(
      resolveImageUrl("http://images.igdb.com/igdb/image/upload/t_thumb/co1.jpg", "t_cover_big")
    ).toBe("http://images.igdb.com/igdb/image/upload/t_cover_big/co1.jpg");
  });

  it("leaves uploaded covers and other sites' images alone", () => {
    expect(resolveImageUrl("/uploads/covers/abc.jpg", "t_cover_big")).toBe(
      `${API_BASE_URL}/uploads/covers/abc.jpg`
    );
    const wikimedia = "https://upload.wikimedia.org/wikipedia/en/t_720p/cover.jpg";
    expect(resolveImageUrl(wikimedia, "t_cover_big")).toBe(wikimedia);
    const unsized = "https://images.igdb.com/igdb/image/upload/co1.jpg";
    expect(resolveImageUrl(unsized, "t_cover_big")).toBe(unsized);
  });

  it("passes no image through", () => {
    expect(resolveImageUrl(null, "t_cover_big")).toBeNull();
    expect(resolveImageUrl("", "t_cover_big")).toBe("");
  });
});

describe("requests made while the page is going away", () => {
  afterEach(() => {
    window.dispatchEvent(new Event("pageshow"));
    vi.unstubAllGlobals();
  });

  it("are sent with keepalive, so a reload doesn't drop them", async () => {
    vi.stubGlobal("localStorage", { getItem: () => null });
    // axios keeps the fetch it's given rather than the global one stubbed later.
    const fetchMock = vi.fn(async (_input: unknown, _init?: RequestInit) => new Response(null, { status: 204 }));

    window.dispatchEvent(new Event("pagehide"));
    await apiClient.delete("/api/library/7", { env: { fetch: fetchMock } });

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [input, init] = fetchMock.mock.calls[0];
    expect((input as Request).keepalive || init?.keepalive).toBe(true);
  });
});
