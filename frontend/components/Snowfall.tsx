import { useEffect, useRef } from "react";
import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import {
  BANK_MAX_HEIGHT,
  bankHeight,
  COLUMN_WIDTH,
  createSnow,
  LANDING_DEPTH,
  resizeSnow,
  stepSnow,
  type Flake,
  type Snow,
} from "../utils/snowfall";

// White on dark; on light, where white wouldn't show, a cool grey-blue with a shaded bank.
const COLORS = {
  dark: {
    flake: "255, 255, 255",
    behind: "rgba(196, 207, 222, 0.5)",
    top: "rgba(248, 250, 253, 0.97)",
    bottom: "rgba(214, 223, 235, 0.97)",
    edge: "rgba(255, 255, 255, 0.6)",
  },
  light: {
    flake: "140, 166, 200",
    behind: "rgba(203, 213, 226, 0.6)",
    top: "rgba(255, 255, 255, 0.97)",
    bottom: "rgba(228, 234, 242, 0.97)",
    edge: "rgba(172, 186, 205, 0.7)",
  },
};
type Colors = (typeof COLORS)["dark"];

const SPRITE_SIZE = 32;
// Enough for crisp flakes without filling every pixel of a very dense screen 60 times a second.
const MAX_PIXEL_RATIO = 1.5;
// With the mouse this close above the snowbank, the bank fades so what's under it can be read.
const REVEAL_DISTANCE = 40;
const REVEALED_OPACITY = 0.12;

// One soft flake, drawn once and then stamped at every size. The nearest are a little out of
// focus, like snow right in front of a camera.
function makeSprite(color: string, core: number): HTMLCanvasElement {
  const sprite = document.createElement("canvas");
  sprite.width = SPRITE_SIZE;
  sprite.height = SPRITE_SIZE;
  const context = sprite.getContext("2d");
  if (context) {
    const middle = SPRITE_SIZE / 2;
    const glow = context.createRadialGradient(middle, middle, 0, middle, middle, middle);
    glow.addColorStop(0, `rgba(${color}, 1)`);
    glow.addColorStop(core, `rgba(${color}, 0.85)`);
    glow.addColorStop(1, `rgba(${color}, 0)`);
    context.fillStyle = glow;
    context.fillRect(0, 0, SPRITE_SIZE, SPRITE_SIZE);
  }
  return sprite;
}

function drawFlakes(
  context: CanvasRenderingContext2D,
  flakes: Flake[],
  sprites: { sharp: HTMLCanvasElement; soft: HTMLCanvasElement },
  near: boolean
) {
  for (const { x, y, depth, radius } of flakes) {
    if (depth > LANDING_DEPTH !== near) continue;
    const soft = depth > 0.85;
    // The sprite fades out towards its edge, so it's stamped larger than the flake.
    const size = radius * (soft ? 3.6 : 2.8);
    context.globalAlpha = soft ? 0.6 : 0.3 + 0.6 * depth;
    context.drawImage(soft ? sprites.soft : sprites.sharp, x - size / 2, y - size / 2, size, size);
  }
  context.globalAlpha = 1;
}

// The bank's surface as one smooth line: a curve through the middle of each pair of columns.
function traceSurface(context: CanvasRenderingContext2D, snow: Snow, heightAt: (x: number) => number) {
  const { width, height } = snow;
  context.moveTo(-1, height - heightAt(0));
  for (let x = 0; x < width + COLUMN_WIDTH; x += COLUMN_WIDTH) {
    const next = x + COLUMN_WIDTH;
    context.quadraticCurveTo(
      x,
      height - heightAt(x),
      x + COLUMN_WIDTH / 2,
      height - (heightAt(x) + heightAt(next)) / 2
    );
  }
}

function fillBank(context: CanvasRenderingContext2D, snow: Snow, heightAt: (x: number) => number) {
  context.beginPath();
  traceSurface(context, snow, heightAt);
  context.lineTo(snow.width + COLUMN_WIDTH, snow.height + 1);
  context.lineTo(-1, snow.height + 1);
  context.closePath();
  context.fill();
}

function drawBank(context: CanvasRenderingContext2D, snow: Snow, colors: Colors, opacity: number) {
  context.globalAlpha = opacity;
  // A second drift behind: the same snow further along and a little higher, in shadow.
  const wrap = snow.width || 1;
  context.fillStyle = colors.behind;
  fillBank(context, snow, (x) => {
    // Mirrored, so it doesn't follow the front one's shape.
    const mirrored = bankHeight(snow, wrap - Math.min(wrap, x));
    return mirrored * 1.05 + Math.min(3, bankHeight(snow, x) * 0.2);
  });

  const front = (x: number) => bankHeight(snow, x);
  const shade = context.createLinearGradient(0, snow.height - BANK_MAX_HEIGHT, 0, snow.height);
  shade.addColorStop(0, colors.top);
  shade.addColorStop(1, colors.bottom);
  context.fillStyle = shade;
  fillBank(context, snow, front);

  // The light catching its edge, coming in with the first snow rather than as a line on the floor.
  context.globalAlpha = opacity * Math.min(1, bankHeight(snow, wrap / 2) / 6);
  context.strokeStyle = colors.edge;
  context.lineWidth = 1;
  context.beginPath();
  traceSurface(context, snow, front);
  context.stroke();
  context.globalAlpha = 1;
}

// The Christmas snowfall over the app (see useSnowfall for when). Decoration only: hidden from
// screen readers, never in the way of a click, and under the header, menus and dialogs. The
// browser pauses it by itself while the tab is hidden.
const Snowfall = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const colors = COLORS[useTheme().palette.mode];
  // Kept apart from the drawing loop, so switching to light or dark mode keeps the snow.
  const colorsRef = useRef(colors);
  const spritesRef = useRef<{ sharp: HTMLCanvasElement; soft: HTMLCanvasElement } | null>(null);

  useEffect(() => {
    colorsRef.current = colors;
    spritesRef.current = { sharp: makeSprite(colors.flake, 0.35), soft: makeSprite(colors.flake, 0.1) };
  }, [colors]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) return;

    let snow: Snow | null = null;
    let frame = 0;
    let last: number | null = null;
    let pointerY = 0;
    let bankOpacity = 1;

    const fit = () => {
      const { clientWidth: width, clientHeight: height } = canvas;
      if (!width || !height) return;
      const ratio = Math.min(MAX_PIXEL_RATIO, window.devicePixelRatio || 1);
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      snow = snow ? resizeSnow(snow, width, height) : createSnow(width, height);
    };
    const followPointer = (event: PointerEvent) => {
      if (event.pointerType === "mouse") pointerY = event.clientY;
    };
    const forgetPointer = () => {
      pointerY = 0;
    };

    const draw = (now: number) => {
      frame = window.requestAnimationFrame(draw);
      const dt = last === null ? 0 : (now - last) / 1000;
      last = now;
      const sprites = spritesRef.current;
      if (!snow || !sprites) return;
      stepSnow(snow, dt);
      const near = pointerY > snow.height - BANK_MAX_HEIGHT - REVEAL_DISTANCE;
      bankOpacity += ((near ? REVEALED_OPACITY : 1) - bankOpacity) * Math.min(1, dt * 6);

      context.clearRect(0, 0, snow.width, snow.height);
      drawFlakes(context, snow.flakes, sprites, false);
      drawBank(context, snow, colorsRef.current, bankOpacity);
      drawFlakes(context, snow.flakes, sprites, true);
    };

    fit();
    frame = window.requestAnimationFrame(draw);
    window.addEventListener("resize", fit);
    window.addEventListener("pointermove", followPointer, { passive: true });
    document.documentElement.addEventListener("pointerleave", forgetPointer);
    return () => {
      window.cancelAnimationFrame(frame);
      window.removeEventListener("resize", fit);
      window.removeEventListener("pointermove", followPointer);
      document.documentElement.removeEventListener("pointerleave", forgetPointer);
    };
  }, []);

  return (
    <Box
      component="canvas"
      ref={canvasRef}
      aria-hidden
      data-testid="snowfall"
      sx={{
        position: "fixed",
        inset: 0,
        width: "100%",
        height: "100%",
        pointerEvents: "none",
        zIndex: (theme) => theme.zIndex.mobileStepper,
        "@media print": { display: "none" },
      }}
    />
  );
};

export default Snowfall;
