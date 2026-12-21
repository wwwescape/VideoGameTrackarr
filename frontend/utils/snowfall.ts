// The Christmas snowfall: when it's on offer, and the snow itself. Pure (time and randomness are
// passed in), so it's unit-tested apart from the canvas that draws it (components/Snowfall.tsx).

// December 20 to the end of January 6, by this device's own clock, every year.
export function isSnowSeason(date: Date): boolean {
  const month = date.getMonth();
  const day = date.getDate();
  return (month === 11 && day >= 20) || (month === 0 && day <= 6);
}

export const isChristmasDay = (date: Date) => date.getMonth() === 11 && date.getDate() === 25;

export interface Flake {
  x: number;
  y: number;
  // 0 is far away, 1 is right in front: nearer flakes are bigger, brighter, faster and blown
  // further by the wind, which is what gives the snow its depth.
  depth: number;
  radius: number;
  speed: number;
  swayWidth: number;
  swayRate: number;
  phase: number;
}

export interface Snow {
  width: number;
  height: number;
  time: number;
  flakes: Flake[];
  // The snowbank: its height in px at each column, the most it grows to there, and snow that has
  // landed but not yet settled in, so a landing never makes the surface jump.
  bank: Float32Array;
  limit: Float32Array;
  landed: Float32Array;
  // How much a flake adds to the bank, per px² of its size.
  moundScale: number;
}

type Random = () => number;

export const COLUMN_WIDTH = 4;
export const BANK_MAX_HEIGHT = 34;
const BANK_MIN_HEIGHT = 18;
// The bank is about two thirds grown after this many seconds, whatever the size of the screen,
// and grows ever more slowly after.
const GROWTH_SECONDS = 150;
// Flakes nearer than this land on the bank; those further away pass behind it.
export const LANDING_DEPTH = 0.35;
const PX_PER_FLAKE = 14_000;
const MIN_FLAKES = 35;
const MAX_FLAKES = 150;
// How far past the edges a flake goes before it comes back.
const MARGIN = 16;
// A landing spreads over this many columns each side.
const MOUND_REACH = 7;
// Steeper than this (px between columns) and the snow slides down.
const STEEPEST = 1.6;
// A longer pause (a hidden tab, a stall) carries on from where it was instead of jumping.
const MAX_STEP = 0.05;

const flakeCount = (width: number, height: number) =>
  Math.round(Math.min(MAX_FLAKES, Math.max(MIN_FLAKES, (width * height) / PX_PER_FLAKE)));

function makeFlake(width: number, y: number, random: Random): Flake {
  // More of them far away than near, as in real snow.
  const depth = random() ** 1.5;
  return {
    x: random() * width,
    y,
    depth,
    radius: 0.7 + 2.6 * depth ** 2,
    speed: (16 + 52 * depth) * (0.85 + 0.3 * random()),
    swayWidth: 4 + 14 * depth * random(),
    swayRate: 0.4 + 0.8 * random(),
    phase: random() * Math.PI * 2,
  };
}

// The most the bank grows to along the screen: long uneven drifts (short even ones look like waves),
// lower on a short screen.
function makeLimit(width: number, height: number): Float32Array {
  const top = Math.min(BANK_MAX_HEIGHT, Math.max(BANK_MIN_HEIGHT, height * 0.045));
  const columns = Math.max(2, Math.ceil(width / COLUMN_WIDTH) + 1);
  return Float32Array.from({ length: columns }, (_, column) => {
    const x = column * COLUMN_WIDTH;
    return top * (0.74 + 0.14 * Math.sin(x / 233 + 0.6) + 0.08 * Math.sin(x / 131 + 2.1) + 0.04 * Math.sin(x / 71 + 4));
  });
}

const sum = (values: Float32Array) => values.reduce((total, value) => total + value, 0);

function measureMounds(flakes: Flake[], limit: Float32Array, height: number): number {
  // px² of flake landing per second, against what the bank needs per second.
  const landing = flakes.reduce(
    (total, flake) =>
      flake.depth > LANDING_DEPTH ? total + (flake.radius ** 2 * flake.speed) / (height + MARGIN) : total,
    0
  );
  return landing > 0 ? sum(limit) / (GROWTH_SECONDS * landing) : 0;
}

export function createSnow(width: number, height: number, random: Random = Math.random): Snow {
  const limit = makeLimit(width, height);
  // Starting above the screen, so the snow begins to fall rather than appearing.
  const flakes = Array.from({ length: flakeCount(width, height) }, () =>
    makeFlake(width, -random() * height, random)
  );
  return {
    width,
    height,
    time: 0,
    flakes,
    bank: new Float32Array(limit.length),
    limit,
    landed: new Float32Array(limit.length),
    moundScale: measureMounds(flakes, limit, height),
  };
}

// The same snow on a screen of another size: the bank is stretched to fit, never started over.
export function resizeSnow(snow: Snow, width: number, height: number, random: Random = Math.random): Snow {
  const limit = makeLimit(width, height);
  const bank = Float32Array.from(limit, (most, column) =>
    Math.min(most, bankHeight(snow, (column / (limit.length - 1)) * (snow.bank.length - 1) * COLUMN_WIDTH))
  );
  const flakes = snow.flakes
    .slice(0, flakeCount(width, height))
    .map((flake) => ({ ...flake, x: (flake.x / snow.width) * width }));
  while (flakes.length < flakeCount(width, height)) {
    flakes.push(makeFlake(width, -random() * height, random));
  }
  return {
    width,
    height,
    time: snow.time,
    flakes,
    bank,
    limit,
    landed: new Float32Array(limit.length),
    moundScale: measureMounds(flakes, limit, height),
  };
}

// The bank's height at any x, between its columns.
export function bankHeight({ bank }: Pick<Snow, "bank">, x: number): number {
  const at = Math.min(bank.length - 1, Math.max(0, x / COLUMN_WIDTH));
  const column = Math.min(bank.length - 2, Math.floor(at));
  return bank[column] + (bank[column + 1] - bank[column]) * (at - column);
}

// A slow breeze that comes and goes, and changes side: px per second for the nearest flakes.
export const windAt = (time: number) =>
  10 * Math.sin(time * 0.11) + 7 * Math.sin(time * 0.27 + 1.7) + 4 * Math.sin(time * 0.61 + 4);

// A rounded mound where a flake landed. The fuller the bank is there, the less it adds, so the
// bank levels off by itself instead of stopping short.
function land(snow: Snow, flake: Flake) {
  const centre = Math.round(flake.x / COLUMN_WIDTH);
  const shape = (offset: number) => (1 - (offset / (MOUND_REACH + 1)) ** 2) ** 2;
  let total = 0;
  for (let offset = -MOUND_REACH; offset <= MOUND_REACH; offset += 1) total += shape(offset);
  const amount = (snow.moundScale * flake.radius ** 2) / total;
  for (let offset = -MOUND_REACH; offset <= MOUND_REACH; offset += 1) {
    const column = centre + offset;
    if (column < 0 || column >= snow.bank.length) continue;
    const room = Math.max(0, 1 - (snow.bank[column] + snow.landed[column]) / snow.limit[column]);
    snow.landed[column] += amount * shape(offset) * room;
  }
}

function settle(snow: Snow, dt: number) {
  const { bank, landed } = snow;
  const sinking = 1 - Math.exp(-1.2 * dt);
  for (let column = 0; column < bank.length; column += 1) {
    const amount = landed[column] * sinking;
    landed[column] -= amount;
    bank[column] += amount;
  }
  // Snow moves to its lower neighbour: a little always, evening the surface out, and a lot where
  // it's too steep to hold. What one column loses the next one gains.
  const evening = Math.min(0.25, 0.5 * dt);
  const sliding = Math.min(0.25, 8 * dt);
  for (let column = 0; column < bank.length - 1; column += 1) {
    const drop = bank[column] - bank[column + 1];
    const excess = Math.sign(drop) * Math.max(0, Math.abs(drop) - STEEPEST);
    const moved = drop * evening + excess * sliding;
    bank[column] -= moved;
    bank[column + 1] += moved;
  }
}

// Moves everything on by dt seconds, changing `snow` in place (this runs every frame).
export function stepSnow(snow: Snow, seconds: number, random: Random = Math.random) {
  const dt = Math.min(MAX_STEP, Math.max(0, seconds));
  snow.time += dt;
  const wind = windAt(snow.time);
  snow.flakes.forEach((flake, index) => {
    const sway = flake.swayWidth * flake.swayRate * Math.cos(snow.time * flake.swayRate + flake.phase);
    flake.x += (wind * (0.25 + 0.75 * flake.depth) + sway) * dt;
    flake.y += flake.speed * dt;
    if (flake.x < -MARGIN) flake.x += snow.width + 2 * MARGIN;
    else if (flake.x > snow.width + MARGIN) flake.x -= snow.width + 2 * MARGIN;

    const lands = flake.depth > LANDING_DEPTH;
    const ground = snow.height - (lands ? bankHeight(snow, flake.x) : 0);
    if (flake.y < ground) return;
    if (lands) land(snow, flake);
    // The same depth again, so how much snow falls at each distance never drifts.
    snow.flakes[index] = { ...flake, x: random() * snow.width, y: -MARGIN * random() - flake.radius };
  });
  settle(snow, dt);
}
