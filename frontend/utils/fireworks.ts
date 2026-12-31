// The New Year's fireworks. Pure (time and randomness are passed in), so it's unit-tested apart
// from the canvas that draws it (components/Fireworks.tsx).

export interface Rocket {
  x: number;
  y: number;
  vx: number;
  vy: number;
}

export interface Spark {
  x: number;
  y: number;
  vx: number;
  vy: number;
  age: number;
  life: number;
  size: number;
  // Which of the drawn colors, out of COLOR_COUNT.
  color: number;
}

export interface Show {
  width: number;
  height: number;
  rockets: Rocket[];
  sparks: Spark[];
  // Seconds until the next rocket.
  wait: number;
}

type Random = () => number;

export const COLOR_COUNT = 6;
// A calm show: a rocket every few seconds, never a barrage of flashes.
export const MIN_WAIT = 1.4;
const MAX_WAIT = 3.4;
export const MAX_SPARKS = 600;
const ROCKET_GRAVITY = 240;
const SPARK_GRAVITY = 42;
// How quickly the air slows a spark down, per second.
const DRAG = 1.9;
// A rocket bursts once it has slowed to this (px per second), just short of its highest point.
const BURST_SPEED = 45;
// A longer pause (a hidden tab, a stall) carries on from where it was instead of jumping.
const MAX_STEP = 0.05;

const between = (from: number, to: number, random: Random) => from + (to - from) * random();

export const createShow = (width: number, height: number): Show => ({
  width,
  height,
  rockets: [],
  sparks: [],
  wait: 0.5,
});

function launch(show: Show, random: Random) {
  const y = show.height + 8;
  // Bursting in the upper part of the screen, whatever its height.
  const rise = y - show.height * between(0.14, 0.42, random);
  show.rockets.push({
    x: show.width * between(0.12, 0.88, random),
    y,
    vx: between(-22, 22, random),
    vy: -Math.sqrt(2 * ROCKET_GRAVITY * rise),
  });
}

function burst(show: Show, { x, y }: Rocket, random: Random) {
  const radius = Math.min(190, Math.max(80, Math.min(show.width, show.height) * between(0.15, 0.24, random)));
  const color = Math.floor(random() * COLOR_COUNT);
  const second = Math.floor(random() * COLOR_COUNT);
  const ring = random() < 0.3;
  const count = Math.min(Math.round(between(70, 110, random)), MAX_SPARKS - show.sparks.length);
  for (let index = 0; index < count; index += 1) {
    const angle = (index / count) * Math.PI * 2 + between(-0.06, 0.06, random);
    // The square root spreads them evenly over the disc instead of crowding the middle.
    const reach = ring ? between(0.92, 1, random) : Math.sqrt(between(0.06, 1, random));
    // Drag stops a spark after speed / DRAG px.
    const speed = radius * reach * DRAG;
    show.sparks.push({
      x,
      y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      age: 0,
      life: between(1.3, 2.3, random),
      size: between(1.8, 3, random),
      color: index % 3 === 0 ? second : color,
    });
  }
}

// Moves everything on by dt seconds, changing `show` in place (this runs every frame).
export function stepShow(show: Show, seconds: number, random: Random = Math.random) {
  const dt = Math.min(MAX_STEP, Math.max(0, seconds));
  show.wait -= dt;
  if (show.wait <= 0) {
    launch(show, random);
    show.wait = between(MIN_WAIT, MAX_WAIT, random);
  }

  show.rockets = show.rockets.filter((rocket) => {
    rocket.vy += ROCKET_GRAVITY * dt;
    rocket.x += rocket.vx * dt;
    rocket.y += rocket.vy * dt;
    if (rocket.vy < -BURST_SPEED) return true;
    burst(show, rocket, random);
    return false;
  });

  const slowing = Math.exp(-DRAG * dt);
  show.sparks = show.sparks.filter((spark) => {
    spark.age += dt;
    spark.vx *= slowing;
    spark.vy = spark.vy * slowing + SPARK_GRAVITY * dt;
    spark.x += spark.vx * dt;
    spark.y += spark.vy * dt;
    return spark.age < spark.life;
  });
}
