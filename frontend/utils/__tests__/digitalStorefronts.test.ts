import { describe, expect, it } from "vitest";
import type { PlatformResponse } from "../../api/types";
import { SALES_TRACKING_ELIGIBLE_PLATFORM_SLUGS } from "../platformFamilies";
import { ALL_KNOWN_STOREFRONTS, resolveStorefront, storefrontChoices } from "../digitalStorefronts";

const platform = (slug: string): PlatformResponse => ({ id: 1, igdbId: 1, name: slug, slug, abbreviation: null });

describe("resolveStorefront", () => {
  it("offers each PC platform the stores that have games for it", () => {
    const windows = resolveStorefront(platform("win"), true).digitalStorefrontOptions;
    const mac = resolveStorefront(platform("mac"), true).digitalStorefrontOptions;

    expect(windows).toEqual(expect.arrayContaining(["Amazon Games", "Humble Bundle", "Rockstar Games", "Steam"]));
    expect(windows).not.toContain("Mac App Store");
    expect(mac).toContain("Mac App Store");
    expect(mac).not.toContain("Amazon Games");
  });

  it("offers the regional and visual novel stores", () => {
    const windows = resolveStorefront(platform("win"), true).digitalStorefrontOptions;
    const linux = resolveStorefront(platform("linux"), true).digitalStorefrontOptions;

    expect(windows).toEqual(expect.arrayContaining(["DLsite", "DMM Games Store", "FANZA GAMES", "STOVE", "WeGame"]));
    expect(linux).toContain("MangaGamer");
    expect(linux).not.toContain("FANZA GAMES");
  });

  it("keeps offering stores that have shut down", () => {
    const windows = resolveStorefront(platform("win"), true).digitalStorefrontOptions;

    expect(windows).toEqual(expect.arrayContaining(["Desura", "Legacy Games", "Origin", "Robot Cache"]));
  });

  it("lets mobile copies pick a store, starting on the usual one", () => {
    const android = resolveStorefront(platform("android"), true);
    const ios = resolveStorefront(platform("ios"), true);

    expect(android).toMatchObject({ showEditableStorefront: true, defaultStorefront: "Google Play" });
    expect(android.fixedStorefront).toBeUndefined();
    expect(android.digitalStorefrontOptions).toEqual(expect.arrayContaining(["F-Droid", "Google Play", "itch.io"]));
    expect(android.digitalStorefrontOptions).not.toContain("Steam");
    expect(ios).toMatchObject({ showEditableStorefront: true, defaultStorefront: "App Store" });
    expect(ios.digitalStorefrontOptions).toEqual(expect.arrayContaining(["AltStore PAL", "App Store"]));
    expect(ios.digitalStorefrontOptions).not.toContain("Google Play");
    expect(resolveStorefront(platform("android"), false).showEditableStorefront).toBe(false);
  });

  it("groups the PC platforms, and keeps each mobile platform apart", () => {
    const group = (slug: string) => resolveStorefront(platform(slug), true).storefrontGroup;

    expect(group("win")).toBe(group("mac"));
    expect(new Set([group("win"), group("android"), group("ios"), group("switch"), group("nes")]).size).toBe(5);
  });

  it("locks Nintendo digital copies to the eShop", () => {
    expect(resolveStorefront(platform("switch"), true).fixedStorefront).toBe("Nintendo eShop");
    expect(resolveStorefront(platform("switch"), false).fixedStorefront).toBeUndefined();
    // IGDB's slug for the New 3DS, and the one older libraries can have.
    expect(resolveStorefront(platform("new-3ds"), true).fixedStorefront).toBe("Nintendo eShop");
    expect(resolveStorefront(platform("new-nintendo-3ds"), true).fixedStorefront).toBe("Nintendo eShop");
  });
});

it.each(["ps4", "ps4--1"])("treats %s as a PlayStation 4", (slug) => {
  expect(resolveStorefront(platform(slug), true).fixedStorefront).toBe("PlayStation Store");
  expect(SALES_TRACKING_ELIGIBLE_PLATFORM_SLUGS.has(slug)).toBe(true);
});

describe("storefrontChoices", () => {
  it("keeps a copy's own store when it isn't on the list", () => {
    expect(storefrontChoices(["GOG", "Steam"], "", "My Store")).toEqual(["GOG", "My Store", "Steam"]);
  });

  it("adds nothing for a known or empty store", () => {
    expect(storefrontChoices(["GOG", "Steam"], "Steam", "Xbox Store")).toEqual(["GOG", "Steam"]);
    expect(storefrontChoices(["GOG", "Steam"], null, undefined)).toEqual(["GOG", "Steam"]);
  });
});

it("knows every store once", () => {
  expect(new Set(ALL_KNOWN_STOREFRONTS).size).toBe(ALL_KNOWN_STOREFRONTS.length);
  expect(ALL_KNOWN_STOREFRONTS).toEqual(expect.arrayContaining(["Nintendo eShop", "PlayStation Store", "Steam"]));
});
