import type { CaseType, ShelfCaseEntry, ShelfPlatform } from "../api/types";
import { caseSizeToPixels, slipcaseSize, steelbookSize, type PixelSize } from "./caseSpine";

// How the Game Shelf lays out its cases: one continuous run in the requested sort (platforms
// mixed, like a real shelf), each case sized from its platform's case at the chosen scale,
// then packed greedily into rows as wide as the shelf. Pure, so it's unit-tested apart from the
// page.

export const SHELF_GAP = 3;

export interface ShelfItem<C extends ShelfCaseEntry = ShelfCaseEntry> {
  key: string;
  case: C;
  platform: ShelfPlatform;
  width: number;
  height: number;
}

export interface ShelfRow<C extends ShelfCaseEntry = ShelfCaseEntry> {
  key: string;
  items: ShelfItem<C>[];
  // The tallest case's height, which the row's board sits under.
  height: number;
}

// A Steelbook is the platform's case in a steel case: as tall, a little wider.
export function platformCaseSize(
  platform: ShelfPlatform,
  scale: number,
  steelbook = false
): PixelSize {
  const size = caseSizeToPixels(platform.case.heightMm, platform.case.spineMm, scale);
  return steelbook ? steelbookSize(size, platform.case.heightMm) : size;
}

// A badly picked spine never makes a slipcase more than this many times as wide as what's inside.
const MAX_COVER_WIDTH = 3;

// What a shelf case takes up. A slipcase with its own spine is as wide as that. Without one it's as
// wide as the cases inside, or one case while it's empty; a copy with both a standard case and a
// Steelbook counts as two.
function shelfCaseSize(
  shelfCase: ShelfCaseEntry,
  platform: ShelfPlatform,
  size: { case: PixelSize; steelbook: PixelSize }
): PixelSize {
  if (shelfCase.steelbook) return size.steelbook;
  if (!shelfCase.slipcase) return size.case;
  const caseWidths = (caseType?: CaseType) => [
    ...(caseType === "steelbook" ? [] : [size.case.width]),
    ...(caseType === "steelbook" || caseType === "standard_and_steelbook" ? [size.steelbook.width] : []),
  ];
  const boxAround = (widths: number[], spineAspect?: number | null) => {
    const box = slipcaseSize(widths, size.case.height, platform.case.heightMm);
    if (!spineAspect) return box;
    const width = Math.min(Math.round(spineAspect * box.height), MAX_COVER_WIDTH * box.width);
    return { ...box, width: Math.max(4, width) };
  };
  const contents = shelfCase.contents ?? [];
  // One copy's own slipcase, around its own case or cases; an empty set is one case wide.
  if (!contents.length) return boxAround(caseWidths(shelfCase.caseType), shelfCase.spineAspect);
  return boxAround(
    contents.flatMap(({ caseType, outerSlipcase, spineAspect }) =>
      outerSlipcase ? [boxAround(caseWidths(caseType), spineAspect).width] : caseWidths(caseType)
    ),
    shelfCase.spineAspect
  );
}

// The shelf's cases in the requested order; a case whose platform isn't in the payload is
// skipped.
export function buildShelfItems<C extends ShelfCaseEntry>(
  cases: C[],
  platforms: ShelfPlatform[],
  scale: number
): ShelfItem<C>[] {
  const platformsById = new Map(platforms.map((platform) => [platform.id, platform]));
  const sizes = new Map(
    platforms.map((platform) => [
      platform.id,
      {
        case: platformCaseSize(platform, scale),
        steelbook: platformCaseSize(platform, scale, true),
      },
    ])
  );
  // Every copy is a case, so one game can have several of the same kind on one platform; the
  // share page gets no copy ids, so the nth such case is told apart by its place.
  const seen = new Map<string, number>();
  return cases.flatMap((shelfCase) => {
    const platform = platformsById.get(shelfCase.platformId);
    if (!platform) return [];
    const size = sizes.get(platform.id)!;
    const kind = shelfCase.slipcase ? "b" : shelfCase.steelbook ? "s" : "c";
    const base = `${shelfCase.gameId}:${shelfCase.platformId}:${kind}`;
    const nth = seen.get(base) ?? 0;
    seen.set(base, nth + 1);
    return [
      {
        key: nth ? `${base}:${nth}` : base,
        case: shelfCase,
        platform,
        ...shelfCaseSize(shelfCase, platform, size),
      },
    ];
  });
}

// Greedy rows no wider than maxWidth. A case wider than the shelf gets a row of its own.
export function packRows<C extends ShelfCaseEntry>(
  items: ShelfItem<C>[],
  maxWidth: number,
  gap = SHELF_GAP
): ShelfRow<C>[] {
  const rows: ShelfRow<C>[] = [];
  let current: ShelfItem<C>[] = [];
  let width = 0;
  const flush = () => {
    if (!current.length) return;
    rows.push({
      key: current[0].key,
      items: current,
      height: Math.max(...current.map((item) => item.height)),
    });
    current = [];
    width = 0;
  };
  for (const item of items) {
    if (current.length && width + gap + item.width > maxWidth) flush();
    width += (current.length ? gap : 0) + item.width;
    current.push(item);
  }
  flush();
  return rows;
}
