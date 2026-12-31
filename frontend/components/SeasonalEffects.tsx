import type { ComponentType } from "react";
import { BANK_MAX_HEIGHT } from "../utils/snowfall";
import type { SeasonId } from "../utils/seasons";
import Fireworks from "./Fireworks";
import Halloween, { PUMPKIN_WIDTH } from "./Halloween";
import Snowfall from "./Snowfall";

const EFFECTS: Record<SeasonId, ComponentType> = {
  christmas: Snowfall,
  newYear: Fireworks,
  halloween: Halloween,
};

// Room below a page, so its end can be scrolled clear of what sits at the bottom of the screen.
export const SEASON_CLEARANCE: Record<SeasonId, 0 | string | { xs: string; sm: string }> = {
  christmas: `${BANK_MAX_HEIGHT}px`,
  newYear: 0,
  halloween: { xs: `${PUMPKIN_WIDTH.xs}px`, sm: `${PUMPKIN_WIDTH.sm}px` },
};

// The Seasonal theme's effect over the app during an event (see useSeasonalTheme for when).
const SeasonalEffects = ({ season }: { season: SeasonId }) => {
  const Effect = EFFECTS[season];
  return <Effect />;
};

export default SeasonalEffects;
