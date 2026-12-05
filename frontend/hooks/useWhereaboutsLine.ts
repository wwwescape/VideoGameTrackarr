import { useCallback } from "react";
import { useTranslation } from "react-i18next";
import type { Whereabouts } from "../api/types";
import { useCurrency } from "../theme/CurrencyProvider";
import { formatCurrency } from "../utils/currency";
import { whereaboutsLine } from "../utils/whereabouts";

type WhereaboutsCopy = {
  whereabouts?: Whereabouts | null;
  whereaboutsTo?: string | null;
  whereaboutsDate?: string | null;
  soldPrice?: number | null;
};

// A copy's Whereabouts line ("Loaned to Sam · 3 Dec 2026"), with the date in the UI language
// and the sold price in the display currency; null for a copy in the collection.
export function useWhereaboutsLine(): (copy: WhereaboutsCopy) => string | null {
  const { t, i18n } = useTranslation();
  const { currency } = useCurrency();
  return useCallback(
    (copy: WhereaboutsCopy) =>
      whereaboutsLine(
        t,
        copy,
        // A plain date with no time: read in UTC so it never shows the day before.
        (isoDate) =>
          new Date(`${isoDate}T00:00:00Z`).toLocaleDateString(i18n.language, {
            day: "numeric",
            month: "short",
            year: "numeric",
            timeZone: "UTC",
          }),
        (amount) => formatCurrency(amount, currency)
      ),
    [t, i18n.language, currency]
  );
}
