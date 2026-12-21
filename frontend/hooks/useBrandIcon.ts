import { useEffect } from "react";
import { useSnowfall } from "./useSnowfall";

export const BRAND_ICON = "/icon-master.svg";
export const CHRISTMAS_ICON = "/icon-christmas.svg";

// The app's logo: with a Christmas hat while the Christmas theme is on.
export function useBrandIcon(): string {
  return useSnowfall().active ? CHRISTMAS_ICON : BRAND_ICON;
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
