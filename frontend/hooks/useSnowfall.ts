import { useEffect, useState, useSyncExternalStore } from "react";
import useMediaQuery from "@mui/material/useMediaQuery";
import { isChristmasDay, isSnowSeason } from "../utils/snowfall";

const STORAGE_KEY = "vgt.snowfall";

// Shared, so the switch in Settings starts and stops the snow in the app shell straight away.
const listeners = new Set<() => void>();
// What was chosen on this visit, for when storage can't keep it (private mode).
let chosen: boolean | null = null;

function readChoice(): boolean | null {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return stored === "on" ? true : stored === "off" ? false : chosen;
  } catch {
    return chosen;
  }
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  window.addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
}

function setEnabled(enabled: boolean) {
  chosen = enabled;
  try {
    window.localStorage.setItem(STORAGE_KEY, enabled ? "on" : "off");
  } catch {
    // It still applies until the page is closed.
  }
  listeners.forEach((listener) => listener());
}

// Whether today passes a check (in the snow season, Christmas Day), looked at again at midnight and when the app is returned to,
// so an app left open starts and stops on the right day.
function useToday(passes: (date: Date) => boolean): boolean {
  const [today, setToday] = useState(() => passes(new Date()));
  useEffect(() => {
    let timer: number;
    const check = () => {
      const now = new Date();
      setToday(passes(now));
      window.clearTimeout(timer);
      const midnight = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
      timer = window.setTimeout(check, midnight.getTime() - now.getTime() + 1000);
    };
    check();
    document.addEventListener("visibilitychange", check);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", check);
    };
  }, [passes]);
  return today;
}

// The Christmas theme: the snowfall, and the logo's hat (useBrandIcon.ts). In Settings → Display,
// December 20 to January 6. On unless it's been turned off in this browser, or the device asks for
// less motion and it hasn't been turned on.
export function useSnowfall() {
  const inSeason = useToday(isSnowSeason);
  const christmasDay = useToday(isChristmasDay);
  const choice = useSyncExternalStore(subscribe, readChoice);
  const reducedMotion = useMediaQuery("(prefers-reduced-motion: reduce)");
  const enabled = choice ?? !reducedMotion;
  return { inSeason, enabled, active: inSeason && enabled, christmasDay, turnedOff: choice === false, setEnabled };
}
