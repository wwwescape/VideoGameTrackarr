import type { TFunction } from "i18next";
import amiiboLogo from "../assets/toys-to-life/amiibo.svg";
import disneyInfinityLogo from "../assets/toys-to-life/disney-infinity.png";
import legoDimensionsLogo from "../assets/toys-to-life/lego-dimensions.png";
import skylandersLogo from "../assets/toys-to-life/skylanders.png";
import type {
  ToysToLifeItemSummary,
  ToysToLifeParentGame,
  ToysToLifeWorksWithGame,
} from "../api/types";
import { gameIdentifier, slugify } from "./identifiers";

// Each line's full-color logo, for its card on the Toys to Life page.
export const LINE_LOGOS: Record<string, string> = {
  "lego-dimensions": legoDimensionsLogo,
  "disney-infinity": disneyInfinityLogo,
  amiibo: amiiboLogo,
  skylanders: skylandersLogo,
};

// The well behind a line's logo on its card, in light and dark mode alike: dark unless the logo
// is made for light backgrounds (Disney Infinity's and amiibo's black lettering).
export const LINE_LOGO_BACKGROUNDS: Record<string, string> = {
  "disney-infinity": "#f4f5f7",
  amiibo: "#f4f5f7",
};
export const DEFAULT_LOGO_BACKGROUND = "#101318";

// What a pack's contents are called on its page: LEGO Dimensions boxes hold minifigures,
// Disney Infinity ones figures, play sets and discs.
export function contentsLabel(line: string, t: TFunction): string {
  return line === "lego-dimensions" ? t("toysToLife.pack.minifiguresLabel") : t("toysToLife.pack.contentsLabel");
}

// What the model number is called: an amiibo's is its amiibo ID, a Skylander's its toy ID
// (what it tells the Portal of Power).
export function modelNumberLabel(line: string, t: TFunction): string {
  if (line === "amiibo") return t("toysToLife.pack.amiiboIdLabel");
  if (line === "skylanders") return t("toysToLife.pack.toyIdLabel");
  return t("toysToLife.pack.modelNumberLabel");
}

// Skylanders' elements in the games' own order, then Kaos (the villains'); anything else the
// CSV brings goes after them.
export const ELEMENT_ORDER = ["Air", "Earth", "Fire", "Water", "Life", "Undead", "Magic", "Tech", "Light", "Dark", "Kaos"];

// A line's own notice on its page (the trademark holder), if it has one.
export const LINE_NOTICE_KEYS: Record<string, string> = {
  "disney-infinity": "toysToLife.notices.disneyInfinity",
  amiibo: "toysToLife.notices.amiibo",
  skylanders: "toysToLife.notices.skylanders",
};

// A pack's address: its set number, then its name for a readable link ("71203-portal-2-level-pack").
// The backend looks a pack up by set number alone, so only the part before the first dash counts.
export function toyIdentifier(item: Pick<ToysToLifeItemSummary, "setNumber" | "name">): string {
  return `${item.setNumber}-${slugify(item.name)}`;
}

export function setNumberFromIdentifier(identifier: string | undefined): string | undefined {
  return identifier?.split("-")[0] || undefined;
}

export function toyPath(item: Pick<ToysToLifeItemSummary, "line" | "setNumber" | "name">): string {
  return `/toys-to-life/${item.line}/${toyIdentifier(item)}`;
}

// The line's game: its page when it's in your library, otherwise IGDB's preview of it.
export function parentGamePath(parent: ToysToLifeParentGame): string {
  return parent.slug !== null || parent.uuid !== null
    ? `/game/${gameIdentifier({ slug: parent.slug, uuid: parent.uuid ?? "", name: parent.name })}`
    : `/games/add/igdb/${parent.igdbId}`;
}

// A game an amiibo works with: its page when it's in your library, IGDB's preview of it when
// IGDB knows it, else nowhere (null).
export function worksWithGamePath(game: ToysToLifeWorksWithGame): string | null {
  if (game.slug !== null || game.uuid !== null) {
    return `/game/${gameIdentifier({ slug: game.slug, uuid: game.uuid ?? "", name: game.name })}`;
  }
  return game.igdbId !== null ? `/games/add/igdb/${game.igdbId}` : null;
}

// Pack types are the CSV's English names; the known ones are translated. LEGO Dimensions' first,
// then Disney Infinity's (Starter Pack is shared), then amiibo's (Figure is shared), then
// Skylanders'.
const PACK_TYPE_KEYS: Record<string, string> = {
  "Starter Pack": "toysToLife.packTypes.starterPack",
  "Level Pack": "toysToLife.packTypes.levelPack",
  "Team Pack": "toysToLife.packTypes.teamPack",
  "Fun Pack": "toysToLife.packTypes.funPack",
  "Story Pack": "toysToLife.packTypes.storyPack",
  "Polybag / Promo": "toysToLife.packTypes.polybag",
  "Play Set Pack": "toysToLife.packTypes.playSetPack",
  "Toy Box Pack": "toysToLife.packTypes.toyBoxPack",
  "Figure Pack": "toysToLife.packTypes.figurePack",
  "Power Disc Pack": "toysToLife.packTypes.powerDiscPack",
  "Play Set": "toysToLife.packTypes.playSet",
  "Toy Box Game": "toysToLife.packTypes.toyBoxGame",
  Figure: "toysToLife.packTypes.figure",
  "Crystal Figure": "toysToLife.packTypes.crystalFigure",
  "Light FX Figure": "toysToLife.packTypes.lightFxFigure",
  "Power Disc (Round)": "toysToLife.packTypes.powerDiscRound",
  "Power Disc (Hexagonal)": "toysToLife.packTypes.powerDiscHexagonal",
  "Exclusive / Promo": "toysToLife.packTypes.exclusivePromo",
  Card: "toysToLife.packTypes.card",
  Yarn: "toysToLife.packTypes.yarn",
  Band: "toysToLife.packTypes.band",
  Block: "toysToLife.packTypes.block",
  "Adventure Pack": "toysToLife.packTypes.adventurePack",
  "Battle Pack": "toysToLife.packTypes.battlePack",
  Skylander: "toysToLife.packTypes.skylander",
  Giant: "toysToLife.packTypes.giant",
  Swapper: "toysToLife.packTypes.swapper",
  LightCore: "toysToLife.packTypes.lightCore",
  "Trap Master": "toysToLife.packTypes.trapMaster",
  Trap: "toysToLife.packTypes.trap",
  SuperCharger: "toysToLife.packTypes.superCharger",
  Vehicle: "toysToLife.packTypes.vehicle",
  Sensei: "toysToLife.packTypes.sensei",
  "Creation Crystal": "toysToLife.packTypes.creationCrystal",
  "Magic Item": "toysToLife.packTypes.magicItem",
  Mini: "toysToLife.packTypes.mini",
  Trophy: "toysToLife.packTypes.trophy",
};

// The order pack types are offered in, biggest boxes first.
export const PACK_TYPE_ORDER = Object.keys(PACK_TYPE_KEYS);

export function packTypeLabel(packType: string, t: TFunction): string {
  const key = PACK_TYPE_KEYS[packType];
  return key ? t(key) : packType;
}

// "Owned", "Wishlisted", both ("Owned · Wishlisted"), or "Not owned".
export function statusLabel(item: Pick<ToysToLifeItemSummary, "owned" | "wishlisted">, t: TFunction): string {
  const parts = [item.owned ? t("toysToLife.statusOwned") : null, item.wishlisted ? t("toysToLife.statusWishlist") : null];
  return parts.filter(Boolean).join(" · ") || t("toysToLife.statusNotOwned");
}
