// The pumpkin vines along the bottom of the screen at Halloween (components/Halloween.tsx): the same
// ones for the same width, so they only change when the window does. Pure, so it's unit-tested.

export interface Leaf {
  x: number;
  y: number;
  // Degrees, with 0 pointing up.
  angle: number;
  scale: number;
}

export interface Vine {
  // SVG path data, from the bottom left corner's pumpkin to the right one's.
  path: string;
  // The curly shoots off it, also as path data.
  tendrils: string;
  thickness: number;
  leaves: Leaf[];
}

// The tallest a vine or its leaves get, in px.
export const VINES_HEIGHT = 64;

const STEP = 12;
// How far from a pumpkin a vine takes to come down to the ground.
const DESCENT = 110;

// Heights are px above the bottom of the screen; `leave` is where it leaves the pumpkin's side.
const VINES = [
  { thickness: 5, ground: 11, wave: 6, length: 210, phase: 0.4, leave: 34, leafEvery: 118, tendrilEvery: 260 },
  { thickness: 3.5, ground: 17, wave: 10, length: 290, phase: 2.6, leave: 44, leafEvery: 146, tendrilEvery: 330 },
  { thickness: 2.5, ground: 20, wave: 13, length: 170, phase: 4.4, leave: 24, leafEvery: 176, tendrilEvery: 230 },
];

const round = (value: number) => Math.round(value * 10) / 10;

export function createVines(width: number): Vine[] {
  return VINES.map(({ thickness, ground, wave, length, phase, leave, leafEvery, tendrilEvery }, index) => {
    const heightAt = (x: number) => {
      const rolling =
        ground + wave * (0.75 * Math.sin((x / length) * Math.PI * 2 + phase) + 0.25 * Math.sin(x / 47 + phase * 3));
      const fromPumpkin = Math.max(0, 1 - Math.min(x, width - x) / DESCENT);
      const drape = fromPumpkin * fromPumpkin * (3 - 2 * fromPumpkin);
      return Math.max(thickness / 2, rolling * (1 - drape) + leave * drape);
    };
    const yAt = (x: number) => VINES_HEIGHT - heightAt(x);

    // A smooth line: a curve through the middle of each pair of points.
    let path = `M0 ${round(yAt(0))}`;
    for (let x = STEP; x < width; x += STEP) {
      const next = Math.min(width, x + STEP);
      path += `Q${x} ${round(yAt(x))} ${round((x + next) / 2)} ${round((yAt(x) + yAt(next)) / 2)}`;
    }
    path += `L${width} ${round(yAt(width))}`;

    const leaves: Leaf[] = [];
    for (let x = leafEvery * (0.55 + index * 0.2); x < width - leafEvery * 0.4; x += leafEvery) {
      const count = leaves.length;
      leaves.push({
        x: round(x),
        y: round(yAt(x)),
        angle: (count % 2 ? 1 : -1) * (24 + ((count * 17 + index * 11) % 30)),
        scale: round(0.8 + ((count * 7 + index * 3) % 5) * 0.09),
      });
    }

    let tendrils = "";
    for (let x = tendrilEvery * (0.35 + index * 0.25), side = 1; x < width - 40; x += tendrilEvery, side = -side) {
      const y = round(yAt(x));
      // Up and over, then curling in on itself.
      tendrils += `M${round(x)} ${y}q${4 * side} -14 ${14 * side} -17q${11 * side} -1 ${9 * side} 8q${-4 * side} 7 ${-9 * side} 1q${-1 * side} -4 ${4 * side} -4`;
    }
    return { path, tendrils, thickness, leaves };
  });
}
