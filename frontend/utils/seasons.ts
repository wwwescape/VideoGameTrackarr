// The Seasonal theme's events: when each one is on, and the logo it brings. Its effect over the app
// is in components/SeasonalEffects.tsx, and its name and greeting in the translations
// (settings.display.seasons, seasonalGreeting).
// Pure (the date is passed in), so it's unit-tested apart from the clock (hooks/useSeasonalTheme.ts).

export type SeasonId = "christmas" | "newYear" | "halloween";

interface Season {
  icon: string;
  // First and last day, both included, as [month, day] with January as 1. An event over the end of
  // the year needs two entries.
  from: [number, number];
  to: [number, number];
}

export const SEASONS: Record<SeasonId, Season> = {
  newYear: { icon: "/icon-new-year.svg", from: [1, 1], to: [1, 1] },
  halloween: { icon: "/icon-halloween.svg", from: [10, 31], to: [10, 31] },
  christmas: { icon: "/icon-christmas.svg", from: [12, 25], to: [12, 31] },
};

const dayNumber = ([month, day]: [number, number]) => month * 100 + day;

// The event on a day, every year, by this device's own clock.
export function seasonOn(date: Date): SeasonId | null {
  const today = dayNumber([date.getMonth() + 1, date.getDate()]);
  const ids = Object.keys(SEASONS) as SeasonId[];
  return ids.find((id) => today >= dayNumber(SEASONS[id].from) && today <= dayNumber(SEASONS[id].to)) ?? null;
}

// The event with a greeting on a day: its first day alone (Christmas Day, New Year's Day).
export function greetingOn(date: Date): SeasonId | null {
  const id = seasonOn(date);
  return id && dayNumber(SEASONS[id].from) === dayNumber([date.getMonth() + 1, date.getDate()]) ? id : null;
}
