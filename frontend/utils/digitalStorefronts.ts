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

// PC and mobile platforms are the only ones with more than one realistic digital storefront —
// consoles are tied to their manufacturer's own store, so this list only needs to cover
// win/mac/linux/android/ios, each store under the platforms it has (or had) games for. A fixed
// list: the forms only let you pick from it, so a store that's missing is added here, and one
// that shuts down stays. Shops that only sell keys for another store (Fanatical, Green Man
// Gaming) don't belong: those are Purchased from.
export const DIGITAL_STOREFRONT_PLATFORM_SLUGS: Record<string, ReadonlySet<string>> = {
  Steam: new Set(["win", "mac", "linux"]),
  GOG: new Set(["win", "mac", "linux"]),
  "Epic Games Store": new Set(["win", "mac", "android", "ios"]),
  "Ubisoft Connect": new Set(["win"]),
  "EA App": new Set(["win"]),
  "Battle.net": new Set(["win", "mac"]),
  "Microsoft Store": new Set(["win"]),
  "itch.io": new Set(["win", "mac", "linux", "android"]),
  "Amazon Games": new Set(["win"]),
  "Big Fish Games": new Set(["win", "mac"]),
  "Game Jolt": new Set(["win", "mac", "linux", "android"]),
  "Humble Bundle": new Set(["win", "mac", "linux", "android"]),
  IndieGala: new Set(["win"]),
  "Legacy Games": new Set(["win"]),
  "Mac App Store": new Set(["mac"]),
  "Riot Games": new Set(["win", "mac"]),
  "Rockstar Games": new Set(["win"]),
  "ZOOM Platform": new Set(["win", "mac", "linux"]),
  "Arc Games": new Set(["win"]),
  "FireFlower Games": new Set(["win", "mac", "linux"]),
  GameHouse: new Set(["win"]),
  GamersGate: new Set(["win", "mac", "linux"]),
  iWin: new Set(["win"]),
  MacGameStore: new Set(["mac"]),
  "Meta Horizon Store": new Set(["win"]),
  Viveport: new Set(["win"]),
  WildTangent: new Set(["win"]),
  GameTop: new Set(["win"]),
  WinGameStore: new Set(["win"]),
  // Publishers' own launchers.
  HoYoPlay: new Set(["win"]),
  "NC PURPLE": new Set(["win"]),
  "Nexon Launcher": new Set(["win"]),
  "Plarium Play": new Set(["win", "mac"]),
  "Wargaming Game Center": new Set(["win"]),
  // Linux app stores.
  Flathub: new Set(["linux"]),
  "Snap Store": new Set(["linux"]),
  // Mobile stores.
  "AltStore PAL": new Set(["ios"]),
  "Amazon Appstore": new Set(["android"]),
  APKPure: new Set(["android"]),
  "App Store": new Set(["ios"]),
  Aptoide: new Set(["android", "ios"]),
  "F-Droid": new Set(["android"]),
  "Google Play": new Set(["android"]),
  "Huawei AppGallery": new Set(["android"]),
  "ONE Store": new Set(["android"]),
  Onside: new Set(["ios"]),
  QooApp: new Set(["android"]),
  RuStore: new Set(["android"]),
  "Samsung Galaxy Store": new Set(["android"]),
  Skich: new Set(["android", "ios"]),
  TapTap: new Set(["android"]),
  Uptodown: new Set(["android"]),
  "Xiaomi GetApps": new Set(["android"]),
  // Regional stores: Japan, Korea, China and Russia.
  "DMM Games Store": new Set(["win", "mac", "android"]),
  STOVE: new Set(["win"]),
  "VK Play": new Set(["win"]),
  WeGame: new Set(["win"]),
  // Visual novel, doujin and adult stores.
  Denpasoft: new Set(["win", "mac", "linux"]),
  "DL.Getchu": new Set(["win"]),
  DLsite: new Set(["win", "mac", "android"]),
  FAKKU: new Set(["win", "mac", "linux"]),
  "FANZA GAMES": new Set(["win", "mac", "android"]),
  "JAST USA": new Set(["win", "mac", "linux"]),
  Johren: new Set(["win", "android"]),
  "Kagura Games": new Set(["win"]),
  MangaGamer: new Set(["win", "mac", "linux"]),
  Nutaku: new Set(["win", "android"]),
  // Stores that have shut down or been replaced: copies bought there still need their store.
  "Bethesda.net": new Set(["win"]),
  Desura: new Set(["win", "mac", "linux"]),
  Direct2Drive: new Set(["win", "mac"]),
  "Discord Store": new Set(["win"]),
  DotEmu: new Set(["win", "mac", "linux"]),
  "GameFly Digital": new Set(["win", "mac"]),
  Gameolith: new Set(["linux"]),
  "Games for Windows Live": new Set(["win"]),
  GameTap: new Set(["win", "mac"]),
  "GameTree Mac": new Set(["mac"]),
  Greenhouse: new Set(["win", "mac", "linux"]),
  Groupees: new Set(["win", "mac", "linux"]),
  Impulse: new Set(["win"]),
  IndieGameStand: new Set(["win", "mac", "linux"]),
  Kartridge: new Set(["win", "mac"]),
  "My.Games Store": new Set(["win"]),
  Origin: new Set(["win", "mac"]),
  "PLAYISM Store": new Set(["win", "mac", "linux"]),
  "Robot Cache": new Set(["win"]),
  "Setapp Mobile": new Set(["ios"]),
  ShinyLoot: new Set(["win", "mac", "linux"]),
  "Ubuntu Software Center": new Set(["linux"]),
};

// The store nearly every copy on a mobile platform comes from: picked for you, and changeable.
const DEFAULT_DIGITAL_STOREFRONTS: { slugs: ReadonlySet<string>; storefront: string }[] = [
  { slugs: ANDROID_PLATFORM_SLUGS, storefront: "Google Play" },
  { slugs: APPLE_PLATFORM_SLUGS, storefront: "App Store" },
];

// Consoles only ever have one real digital storefront — shown as a disabled/readonly dropdown
// (rather than pickable, like the list above) since there's nothing for the user to actually
// choose.
export const FIXED_DIGITAL_STOREFRONTS: { slugs: ReadonlySet<string>; storefront: string }[] = [
  { slugs: PLAYSTATION_FAMILY_PLATFORM_SLUGS, storefront: "PlayStation Store" },
  { slugs: XBOX_FAMILY_PLATFORM_SLUGS, storefront: "Xbox Store" },
  { slugs: NINTENDO_ESHOP_PLATFORM_SLUGS, storefront: "Nintendo eShop" },
];

// Every digital storefront this app knows about. Makes the Games list's Storefront filter and
// the connector form always offer the full set — e.g. PlayStation Store/Xbox Store — even before
// any digital copy using it has been added.
export const ALL_KNOWN_STOREFRONTS: readonly string[] = [
  ...Object.keys(DIGITAL_STOREFRONT_PLATFORM_SLUGS),
  ...FIXED_DIGITAL_STOREFRONTS.map((entry) => entry.storefront),
].sort((a, b) => a.localeCompare(b));

export interface StorefrontResolution {
  // PC-family and mobile: a dropdown of digitalStorefrontOptions.
  showEditableStorefront: boolean;
  // Console with exactly one real storefront (e.g. Xbox -> "Xbox Store").
  fixedStorefront: string | undefined;
  // The store a mobile platform starts on (e.g. Android -> "Google Play").
  defaultStorefront: string | undefined;
  // Platforms that share their stores: a pick is kept within a group (Windows -> Mac) and reset
  // when it changes (Windows -> Android).
  storefrontGroup: string;
  digitalStorefrontOptions: string[];
}

export function resolveStorefront(
  platform: PlatformResponse | undefined,
  isDigital: boolean
): StorefrontResolution {
  const slug = platform?.slug;
  const defaultStorefront = isDigital
    ? DEFAULT_DIGITAL_STOREFRONTS.find((entry) => slug != null && entry.slugs.has(slug))?.storefront
    : undefined;
  const isPcFamily = isDigital && slug != null && PC_FAMILY_PLATFORM_SLUGS.has(slug);
  const showEditableStorefront = isPcFamily || defaultStorefront != null;
  const fixedStorefront = isDigital
    ? FIXED_DIGITAL_STOREFRONTS.find((entry) => slug != null && entry.slugs.has(slug))?.storefront
    : undefined;
  const digitalStorefrontOptions = Object.entries(DIGITAL_STOREFRONT_PLATFORM_SLUGS)
    .filter(([, slugs]) => slug != null && slugs.has(slug))
    .map(([storefront]) => storefront)
    .sort((a, b) => a.localeCompare(b));
  const storefrontGroup = isPcFamily ? "pc" : (fixedStorefront ?? defaultStorefront ?? "none");
  return {
    showEditableStorefront,
    fixedStorefront,
    defaultStorefront,
    storefrontGroup,
    digitalStorefrontOptions,
  };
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
