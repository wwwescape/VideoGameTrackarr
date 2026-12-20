import type { PlatformResponse } from "../api/types";
import {
  ANDROID_PLATFORM_SLUGS,
  APPLE_PLATFORM_SLUGS,
  NINTENDO_ESHOP_PLATFORM_SLUGS,
  PC_FAMILY_PLATFORM_SLUGS,
  PLAYSTATION_FAMILY_PLATFORM_SLUGS,
  XBOX_FAMILY_PLATFORM_SLUGS,
} from "./platformFamilies";

// Shared by LibraryItemDialog.tsx and BulkAddDialog.tsx's Step 3 (both let the user pick a
// Digital Storefront for a Platform+Format combination) — extracted here so the two forms
// can't drift out of sync on which storefronts exist for which platforms.

// PC-family platforms are the only ones with more than one realistic digital storefront —
// consoles are tied to their manufacturer's own store, so this list only needs to cover
// win/mac/linux, each store under the platforms it has games for. A fixed list: the forms only
// let you pick from it, so a store that's missing is added here. Shops that only sell keys for
// another store (Fanatical, Green Man Gaming) don't belong: those are Purchased from.
export const DIGITAL_STOREFRONT_PLATFORM_SLUGS: Record<string, ReadonlySet<string>> = {
  Steam: new Set(["win", "mac", "linux"]),
  GOG: new Set(["win", "mac", "linux"]),
  "Epic Games Store": new Set(["win", "mac"]),
  "Ubisoft Connect": new Set(["win"]),
  "EA App": new Set(["win"]),
  "Battle.net": new Set(["win", "mac"]),
  "Microsoft Store": new Set(["win"]),
  "itch.io": new Set(["win", "mac", "linux"]),
  "Amazon Games": new Set(["win"]),
  "Big Fish Games": new Set(["win", "mac"]),
  "Game Jolt": new Set(["win", "mac", "linux"]),
  "Humble Bundle": new Set(["win", "mac", "linux"]),
  IndieGala: new Set(["win"]),
  "Legacy Games": new Set(["win"]),
  "Mac App Store": new Set(["mac"]),
  "Riot Games": new Set(["win", "mac"]),
  "Rockstar Games": new Set(["win"]),
  "ZOOM Platform": new Set(["win", "mac", "linux"]),
};

// Everything outside the PC family only ever has one real digital storefront — shown as a
// disabled/readonly dropdown (rather than pickable, like the PC list above) since there's
// nothing for the user to actually choose.
export const FIXED_DIGITAL_STOREFRONTS: { slugs: ReadonlySet<string>; storefront: string }[] = [
  { slugs: PLAYSTATION_FAMILY_PLATFORM_SLUGS, storefront: "PlayStation Store" },
  { slugs: XBOX_FAMILY_PLATFORM_SLUGS, storefront: "Xbox Store" },
  { slugs: NINTENDO_ESHOP_PLATFORM_SLUGS, storefront: "Nintendo eShop" },
  { slugs: ANDROID_PLATFORM_SLUGS, storefront: "Google Play" },
  { slugs: APPLE_PLATFORM_SLUGS, storefront: "App Store" },
];

// Every digital storefront this app knows about. Makes the Games list's Storefront filter and
// the connector form always offer the full set — e.g. PlayStation Store/Xbox Store — even before
// any digital copy using it has been added.
export const ALL_KNOWN_STOREFRONTS: readonly string[] = [
  ...Object.keys(DIGITAL_STOREFRONT_PLATFORM_SLUGS),
  ...FIXED_DIGITAL_STOREFRONTS.map((entry) => entry.storefront),
].sort((a, b) => a.localeCompare(b));

export interface StorefrontResolution {
  // PC-family: a dropdown of digitalStorefrontOptions.
  showEditableStorefront: boolean;
  // Non-PC digital platform with exactly one real storefront (e.g. Xbox -> "Xbox Store").
  fixedStorefront: string | undefined;
  digitalStorefrontOptions: string[];
}

export function resolveStorefront(
  platform: PlatformResponse | undefined,
  isDigital: boolean
): StorefrontResolution {
  const slug = platform?.slug;
  const showEditableStorefront = isDigital && slug != null && PC_FAMILY_PLATFORM_SLUGS.has(slug);
  const fixedStorefront = isDigital
    ? FIXED_DIGITAL_STOREFRONTS.find((entry) => slug != null && entry.slugs.has(slug))?.storefront
    : undefined;
  const digitalStorefrontOptions = Object.entries(DIGITAL_STOREFRONT_PLATFORM_SLUGS)
    .filter(([, slugs]) => slug != null && slugs.has(slug))
    .map(([storefront]) => storefront)
    .sort((a, b) => a.localeCompare(b));
  return { showEditableStorefront, fixedStorefront, digitalStorefrontOptions };
}

// The options for a copy's storefront dropdown. Copies can hold a store that isn't on the
// platform's list (typed in before the list was fixed, or set by a connector or a restore), so
// the copy's saved store, when it isn't one VGT knows, and the current value are offered too:
// editing such a copy must never lose its store.
export function storefrontChoices(options: string[], current?: string | null, saved?: string | null): string[] {
  const extras = [current, saved && !ALL_KNOWN_STOREFRONTS.includes(saved) ? saved : null];
  return Array.from(new Set([...options, ...extras.filter((name): name is string => Boolean(name))])).sort((a, b) =>
    a.localeCompare(b)
  );
}
