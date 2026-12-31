import { useEffect, useRef } from "react";
import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import { createShow, stepShow, type Show } from "../utils/fireworks";
import { fitCanvas, OVERLAY_SX } from "../utils/overlayCanvas";

// One for each of the show's COLOR_COUNT: bright on dark, deeper on light, where pale ones wouldn't show.
const COLORS = {
  dark: {
    sparks: ["#FFC83D", "#FF5C93", "#4FE0D8", "#B08CFF", "#7BE36B", "#FFFFFF"],
    rocket: "#FFE3A3",
    opacity: 0.85,
  },
  light: {
    sparks: ["#E08A00", "#D81B60", "#00897B", "#6A3DE8", "#2E8B2E", "#1E6FD9"],
    rocket: "#C77700",
    opacity: 0.7,
  },
};
type Colors = (typeof COLORS)["dark"];

// How far back a streak reaches, in seconds of movement.
const SPARK_TRAIL = 0.13;
const ROCKET_TRAIL = 0.09;

function drawShow(context: CanvasRenderingContext2D, show: Show, colors: Colors) {
  context.clearRect(0, 0, show.width, show.height);
  context.lineCap = "round";

  context.strokeStyle = colors.rocket;
  context.lineWidth = 2;
  context.globalAlpha = colors.opacity * 0.7;
  for (const { x, y, vx, vy } of show.rockets) {
    context.beginPath();
    context.moveTo(x, y);
    context.lineTo(x - vx * ROCKET_TRAIL, y - vy * ROCKET_TRAIL);
    context.stroke();
  }

  for (const { x, y, vx, vy, age, life, size, color } of show.sparks) {
    context.strokeStyle = colors.sparks[color];
    context.lineWidth = size;
    // Bright at first, then dying away.
    context.globalAlpha = colors.opacity * (1 - (age / life) ** 2);
    context.beginPath();
    context.moveTo(x, y);
    context.lineTo(x - vx * SPARK_TRAIL, y - vy * SPARK_TRAIL);
    context.stroke();
  }
  context.globalAlpha = 1;
}

// The New Year's fireworks over the app. The browser pauses them by itself while the tab is hidden.
const Fireworks = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const colors = COLORS[useTheme().palette.mode];
  // Kept apart from the drawing loop, so switching to light or dark mode keeps the show going.
  const colorsRef = useRef(colors);
  useEffect(() => {
    colorsRef.current = colors;
  }, [colors]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) return;

    let show: Show | null = null;
    let frame = 0;
    let last: number | null = null;

    const fit = () => {
      const size = fitCanvas(canvas, context);
      if (size) show = show ? { ...show, ...size } : createShow(size.width, size.height);
    };
    const draw = (now: number) => {
      frame = window.requestAnimationFrame(draw);
      const dt = last === null ? 0 : (now - last) / 1000;
      last = now;
      if (!show) return;
      stepShow(show, dt);
      drawShow(context, show, colorsRef.current);
    };

    fit();
    frame = window.requestAnimationFrame(draw);
    window.addEventListener("resize", fit);
    return () => {
      window.cancelAnimationFrame(frame);
      window.removeEventListener("resize", fit);
    };
  }, []);

  return <Box component="canvas" ref={canvasRef} aria-hidden data-testid="fireworks" sx={OVERLAY_SX} />;
};

export default Fireworks;
