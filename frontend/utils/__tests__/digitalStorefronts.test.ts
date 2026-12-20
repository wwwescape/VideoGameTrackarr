import { describe, expect, it } from "vitest";
import type { PlatformResponse } from "../../api/types";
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

  it("locks Nintendo digital copies to the eShop", () => {
    expect(resolveStorefront(platform("switch"), true).fixedStorefront).toBe("Nintendo eShop");
    expect(resolveStorefront(platform("switch"), false).fixedStorefront).toBeUndefined();
  });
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
