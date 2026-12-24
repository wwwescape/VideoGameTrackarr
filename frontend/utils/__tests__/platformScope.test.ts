import type { TFunction } from "i18next";
import { describe, expect, it } from "vitest";
import { DIGITAL_STOREFRONT_PLATFORM_SLUGS } from "../digitalStorefronts";
import {
  parsePlatformScope,
  platformDisplayName,
  platformScopeQuery,
  storefrontLogoSlug,
  storefrontLogoUrl,
} from "../platformScope";

const t = ((key: string) => ({ "games.library.formatPhysical": "Physical", "games.library.formatDigital": "Digital" })[
  key
] ?? key) as unknown as TFunction;

const pc = { name: "PC (Microsoft Windows)", abbreviation: "PC" };

describe("parsePlatformScope", () => {
  it("reads a digital storefront scope", () => {
    expect(parsePlatformScope(new URLSearchParams("format=digital&storefront=Steam"))).toEqual({
      format: "digital",
      storefront: "Steam",
    });
  });

  it("ignores a storefront on a non-digital format, and an unknown format", () => {
    expect(parsePlatformScope(new URLSearchParams("format=physical&storefront=Steam"))).toEqual({
      format: "physical",
      storefront: undefined,
    });
    expect(parsePlatformScope(new URLSearchParams("format=vinyl"))).toEqual({});
    expect(parsePlatformScope(new URLSearchParams(""))).toEqual({});
  });
});

describe("platformScopeQuery", () => {
  it("round-trips through parsePlatformScope", () => {
    const scope = { format: "digital" as const, storefront: "Epic Games Store" };
    const query = platformScopeQuery(scope);

    expect(parsePlatformScope(new URLSearchParams(query))).toEqual(scope);
    expect(platformScopeQuery({})).toBe("");
  });
});

describe("platformDisplayName", () => {
  it("names a scoped card after its storefront or format", () => {
    expect(platformDisplayName(pc, { format: "digital", storefront: "Steam" }, t)).toBe("PC · Steam");
    expect(platformDisplayName(pc, { format: "digital" }, t)).toBe("PC · Digital");
    expect(platformDisplayName(pc, { format: "physical" }, t)).toBe("PC · Physical");
  });

  it("uses the platform's own name without a scope", () => {
    expect(platformDisplayName(pc, {}, t)).toBe("PC (Microsoft Windows)");
  });
});

describe("storefrontLogoUrl", () => {
  it("uses a storefront's dark logo in dark mode, else its regular one", () => {
    expect(storefrontLogoUrl("GOG", "dark")).toMatch(/gog-dark\.png/);
    expect(storefrontLogoUrl("GOG")).not.toMatch(/-dark/);
    // Steam's logo reads on both themes, so it has no dark version.
    expect(storefrontLogoUrl("Steam", "dark")).toBe(storefrontLogoUrl("Steam"));
    expect(storefrontLogoUrl("Itch", "dark")).toBeUndefined();
    expect(storefrontLogoUrl(undefined)).toBeUndefined();
  });

  it("finds a bundled logo by the storefront's name", () => {
    expect(storefrontLogoUrl("Battle.net")).toMatch(/battle-net\.png/);
    expect(storefrontLogoUrl("FANZA GAMES", "dark")).toMatch(/fanza-games\.png/);
    expect(storefrontLogoUrl("itch.io", "dark")).toMatch(/itch-io-dark\.png/);
  });

  it("has no logo file that isn't named after a known storefront", () => {
    const known = new Set(Object.keys(DIGITAL_STOREFRONT_PLATFORM_SLUGS).map(storefrontLogoSlug));
    const files = Object.keys(import.meta.glob("../../assets/storefronts/*.png")).map((path) =>
      path.replace(/^.*\//, "").replace(/(-dark)?\.png$/, "")
    );

    expect(files.length).toBeGreaterThan(0);
    expect(files.filter((name) => !known.has(name))).toEqual([]);
  });
});
