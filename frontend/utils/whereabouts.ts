import type { Whereabouts } from "../api/types";

// Mirrors the backend's Whereabouts enum (backend/app/models/library.py): where an owned game
// copy, console or accessory is. In collection is the default.
export const WHEREABOUTS: Whereabouts[] = ["in_collection", "loaned", "sold", "traded", "lost"];

export const whereaboutsLabelKey = (whereabouts: Whereabouts): string => `common.whereabouts.${whereabouts}`;

// A loaned copy is still yours; sold, traded and lost ones no longer count as owned.
export const isInCollection = (whereabouts: Whereabouts | null | undefined): boolean =>
  !whereabouts || whereabouts === "in_collection" || whereabouts === "loaned";

// Loaned, sold or traded to someone: the To box applies.
export const hasRecipient = (whereabouts: Whereabouts | null | undefined): boolean =>
  whereabouts === "loaned" || whereabouts === "sold" || whereabouts === "traded";

// The extras a value shows, the same rule the backend clears by (WhereaboutsMixin).
export const hasWhereaboutsDate = (whereabouts: Whereabouts | null | undefined): boolean =>
  Boolean(whereabouts) && whereabouts !== "in_collection";
export const hasSoldPrice = (whereabouts: Whereabouts | null | undefined): boolean => whereabouts === "sold";

// The line a copy shows when it isn't simply in the collection: "Loaned to Sam · 3 Dec 2026",
// "Sold to CEX · 3 Dec 2026 · 12.00", "Lost". Translated through the given t.
export function whereaboutsLine(
  t: (key: string, options?: Record<string, unknown>) => string,
  copy: { whereabouts?: Whereabouts | null; whereaboutsTo?: string | null; whereaboutsDate?: string | null; soldPrice?: number | null },
  formatDate: (isoDate: string) => string,
  formatPrice: (amount: number) => string
): string | null {
  const whereabouts = copy.whereabouts;
  if (!whereabouts || whereabouts === "in_collection") return null;
  const head =
    hasRecipient(whereabouts) && copy.whereaboutsTo
      ? t(`common.whereaboutsTo.${whereabouts}`, { name: copy.whereaboutsTo })
      : t(whereaboutsLabelKey(whereabouts));
  const parts = [head];
  if (copy.whereaboutsDate) parts.push(formatDate(copy.whereaboutsDate));
  if (whereabouts === "sold" && copy.soldPrice != null) parts.push(formatPrice(copy.soldPrice));
  return parts.join(" · ");
}
