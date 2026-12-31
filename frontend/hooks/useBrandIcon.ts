import { useEffect } from "react";
import { SEASONS } from "../utils/seasons";
import { useSeasonalTheme } from "./useSeasonalTheme";

export const BRAND_ICON = "/icon-master.svg";

// The app's logo: dressed up during an event while the Seasonal theme is on.
export function useBrandIcon(): string {
  const { season } = useSeasonalTheme();
  return season ? SEASONS[season].icon : BRAND_ICON;
}

// The same for the browser tab's icon. Put back when the page using it goes away, so the share
// pages, whose visitors have no switch, keep the plain one.
export function useBrandFavicon() {
  const icon = useBrandIcon();
  useEffect(() => {
    const link = document.querySelector('link[rel="icon"][type="image/svg+xml"]');
    link?.setAttribute("href", icon);
    return () => link?.setAttribute("href", BRAND_ICON);
  }, [icon]);
}
