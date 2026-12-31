import { useEffect, useState, useSyncExternalStore } from "react";
import useMediaQuery from "@mui/material/useMediaQuery";
import { greetingOn, seasonOn } from "../utils/seasons";

// From when the theme was only the Christmas snow; kept so a choice made then still holds.
const STORAGE_KEY = "vgt.snowfall";

// Shared, so the switch in Settings starts and stops the effects in the app shell straight away.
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

// Something about today (its event, its greeting), looked at again at midnight and when the app is
// returned to, so an app left open starts and stops on the right day.
function useToday<T extends string | null>(read: (date: Date) => T): T {
  const [today, setToday] = useState(() => read(new Date()));
  useEffect(() => {
    let timer: number;
    const check = () => {
      const now = new Date();
      setToday(read(now));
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
  }, [read]);
  return today;
}

// The Seasonal theme (Settings → Display): an effect over the app and another logo (useBrandIcon.ts)
// during the events in utils/seasons.ts. `season` is the one showing now, null between events and
// while it's turned off. On unless it's been turned off in this browser, or the device asks for less
// motion and it hasn't been turned on. `greeting` is the event to greet for today (SeasonalGreeting.tsx),
// null only once it's been turned off: a message is no motion.
export function useSeasonalTheme() {
  const today = useToday(seasonOn);
  const greeting = useToday(greetingOn);
  const choice = useSyncExternalStore(subscribe, readChoice);
  const reducedMotion = useMediaQuery("(prefers-reduced-motion: reduce)");
  const enabled = choice ?? !reducedMotion;
  return { season: enabled ? today : null, enabled, greeting: choice === false ? null : greeting, setEnabled };
}
