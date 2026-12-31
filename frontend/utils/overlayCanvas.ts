import type { Theme } from "@mui/material/styles";

// What the seasonal effects drawn over the app share (Snowfall.tsx, Fireworks.tsx, Halloween.tsx).

// Decoration only: never in the way of a click, and under the header, menus and dialogs.
export const OVERLAY_SX = {
  position: "fixed",
  inset: 0,
  width: "100%",
  height: "100%",
  pointerEvents: "none",
  zIndex: (theme: Theme) => theme.zIndex.mobileStepper,
  "@media print": { display: "none" },
} as const;

// Enough for crisp shapes without filling every pixel of a very dense screen 60 times a second.
const MAX_PIXEL_RATIO = 1.5;

// Matches the canvas to its size on screen, so it's drawn on in CSS pixels. Null while it has none.
export function fitCanvas(canvas: HTMLCanvasElement, context: CanvasRenderingContext2D) {
  const { clientWidth: width, clientHeight: height } = canvas;
  if (!width || !height) return null;
  const ratio = Math.min(MAX_PIXEL_RATIO, window.devicePixelRatio || 1);
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  return { width, height };
}
