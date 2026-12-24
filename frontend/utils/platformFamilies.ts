// Platform-family slugs, verified live against the real IGDB API (Platform has no "family"
// column to group these itself). PlayStation 4's live slug is "ps4--1" (an IGDB dedup
// artifact), but a platform from before the app linked platforms to IGDB can still have "ps4",
// so anything that checks for the PS4 needs both.
export const PC_FAMILY_PLATFORM_SLUGS = new Set(["win", "mac", "linux"]);
export const XBOX_FAMILY_PLATFORM_SLUGS = new Set(["xbox", "xbox360", "xboxone", "series-x-s"]);
export const PLAYSTATION_FAMILY_PLATFORM_SLUGS = new Set([
  "ps",
  "ps2",
  "ps3",
  "ps4",
  "ps4--1",
  "ps5",
  "psvita",
  "psp",
]);
// The Nintendo platforms that have (or had) the eShop. IGDB's slug for the New 3DS is "new-3ds";
// older libraries can have it as "new-nintendo-3ds".
export const NINTENDO_ESHOP_PLATFORM_SLUGS = new Set([
  "switch",
  "switch-2",
  "3ds",
  "new-3ds",
  "new-nintendo-3ds",
  "wiiu",
]);
export const ANDROID_PLATFORM_SLUGS = new Set(["android"]);
export const APPLE_PLATFORM_SLUGS = new Set(["ios"]);
// Platforms whose wishlisted digital copies can be tracked for sales. Must stay in sync with the
// backend's ITAD_ELIGIBLE_PLATFORM_SLUGS (app/services/itad_service.py) and
// PLATPRICES_ELIGIBLE_PLATFORM_SLUGS (app/repositories/platprices_repository.py) — one set, since
// the form only needs to know whether either can track a copy, not which.
export const SALES_TRACKING_ELIGIBLE_PLATFORM_SLUGS = new Set([
  "win",
  "linux",
  "mac",
  "android",
  "ps4",
  "ps4--1",
  "ps5",
]);
