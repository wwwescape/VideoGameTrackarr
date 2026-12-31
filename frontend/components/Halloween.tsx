import { useEffect, useMemo, useRef, useState } from "react";
import Box from "@mui/material/Box";
import { keyframes } from "@mui/material/styles";
import { OVERLAY_SX } from "../utils/overlayCanvas";
import { createVines, VINES_HEIGHT } from "../utils/vines";

// Each pumpkin's width (and height) in px, on phones and on anything larger.
export const PUMPKIN_WIDTH = { xs: 68, sm: 104 };
// The color of the pumpkin's stem.
const STEM_GREEN = "#68AA00";
// With the mouse this close to a pumpkin or the vines, they fade so what's under it can be read.
const REVEAL_DISTANCE = 40;
const REVEALED_OPACITY = 0.12;

const crossing = keyframes`
  from { transform: translateX(-120px); }
  to { transform: translateX(calc(100vw + 120px)); }
`;
const bobbing = keyframes`
  from { transform: translateY(-18px) rotate(-5deg); }
  to { transform: translateY(18px) rotate(5deg); }
`;

// Drawn from its stalk up, pointing straight up: rotated and placed along the vine.
const LEAF = "M0 0C-3 -5 -12 -4 -14 -10C-10 -11 -11 -15 -13 -18C-8 -18 -6 -20 -5 -24C-3 -23 -1 -25 0 -29C1 -25 3 -23 5 -24C6 -20 8 -18 13 -18C11 -15 10 -11 14 -10C12 -4 3 -5 0 0Z";

const windowWidth = () => document.documentElement.clientWidth || window.innerWidth;

// Several vines winding along the bottom of the screen, from one pumpkin to the other.
const Vines = ({ faded }: { faded: boolean }) => {
  const [width, setWidth] = useState(windowWidth);
  useEffect(() => {
    const measure = () => setWidth(windowWidth());
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, []);
  // Ending inside the pumpkins, which are in front.
  const inset = 30;
  const vines = useMemo(() => createVines(Math.max(0, width - 2 * inset)), [width]);
  return (
    <Box
      component="svg"
      data-testid="vines"
      width={width - 2 * inset}
      height={VINES_HEIGHT}
      fill="none"
      stroke={STEM_GREEN}
      strokeLinecap="round"
      style={{ opacity: faded ? REVEALED_OPACITY : 1 }}
      sx={{ position: "absolute", bottom: 0, left: inset, overflow: "visible", transition: "opacity 200ms" }}
    >
      {vines.map(({ path, tendrils, thickness, leaves }) => (
        <g key={thickness}>
          <path d={path} strokeWidth={thickness} />
          <path d={tendrils} strokeWidth={1.8} />
          {leaves.map(({ x, y, angle, scale }) => (
            <path
              key={x}
              d={LEAF}
              fill={STEM_GREEN}
              stroke="none"
              transform={`translate(${x} ${y}) rotate(${angle}) scale(${scale})`}
            />
          ))}
        </g>
      ))}
    </Box>
  );
};

interface GhostProps {
  width: number;
  opacity: number;
  // Seconds to cross the screen, and before the first crossing.
  crossingTime: number;
  delay: number;
  leftwards?: boolean;
}

// Different sizes, speeds and starts, so they never fly in step. The smaller, fainter and slower
// ones look further away.
const GHOSTS: GhostProps[] = [
  { width: 58, opacity: 0.6, crossingTime: 27, delay: 1 },
  { width: 38, opacity: 0.4, crossingTime: 41, delay: 6, leftwards: true },
  { width: 48, opacity: 0.5, crossingTime: 34, delay: 15, leftwards: true },
  { width: 30, opacity: 0.32, crossingTime: 52, delay: 11 },
];

// In % of the screen's height, clear of the header and the pumpkins.
const randomHeight = () => 12 + Math.random() * 58;

const Ghost = ({ width, opacity, crossingTime, delay, leftwards = false }: GhostProps) => {
  const [height, setHeight] = useState(randomHeight);
  return (
    <Box
      data-testid="ghost"
      // Each crossing at another height, changed while it's off the screen. The bobbing inside
      // sends the same event, so only this element's own counts.
      onAnimationIteration={(event) => {
        if (event.target === event.currentTarget) setHeight(randomHeight());
      }}
      style={{ top: `${height}%` }}
      sx={{
        position: "absolute",
        left: 0,
        width,
        opacity,
        animation: `${crossing} ${crossingTime}s linear ${delay}s infinite ${leftwards ? "reverse" : "normal"} backwards`,
      }}
    >
      <Box sx={{ animation: `${bobbing} 2.6s ease-in-out infinite alternate` }}>
        <Box
          component="svg"
          viewBox="0 0 100 120"
          sx={{ display: "block", width: "100%", transform: leftwards ? "scaleX(-1)" : "none" }}
        >
          <path
            d="M12 104C4 112 0 106 4 98C12 82 12 66 14 48C16 22 32 6 54 6C78 6 92 24 92 50V104C92 114 82 114 77 106C72 98 66 98 62 106C57 116 48 116 44 106C40 98 34 98 30 106C25 114 16 112 12 104Z"
            fill="#F5F8FC"
            stroke="#8C9BB0"
            strokeWidth={4}
            strokeLinejoin="round"
          />
          <ellipse cx="50" cy="46" rx="6" ry="9" fill="#0D2240" />
          <ellipse cx="74" cy="46" rx="6" ry="9" fill="#0D2240" />
          <ellipse cx="63" cy="68" rx="7" ry="9" fill="#0D2240" />
        </Box>
      </Box>
    </Box>
  );
};

// Halloween over the app: a pumpkin in each bottom corner with vines between them, and ghosts
// flying by.
const Halloween = () => {
  const leftRef = useRef<HTMLDivElement>(null);
  const rightRef = useRef<HTMLDivElement>(null);
  const [revealed, setRevealed] = useState<"left" | "right" | "vines" | null>(null);

  useEffect(() => {
    const near = (event: PointerEvent, pumpkin: HTMLElement | null) => {
      if (!pumpkin) return false;
      const { left, right, top } = pumpkin.getBoundingClientRect();
      return (
        event.clientX > left - REVEAL_DISTANCE &&
        event.clientX < right + REVEAL_DISTANCE &&
        event.clientY > top - REVEAL_DISTANCE
      );
    };
    const followPointer = (event: PointerEvent) => {
      if (event.pointerType !== "mouse") return;
      const overVines = event.clientY > window.innerHeight - VINES_HEIGHT - REVEAL_DISTANCE / 2;
      if (near(event, leftRef.current)) setRevealed("left");
      else if (near(event, rightRef.current)) setRevealed("right");
      else setRevealed(overVines ? "vines" : null);
    };
    const forgetPointer = () => setRevealed(null);
    window.addEventListener("pointermove", followPointer, { passive: true });
    document.documentElement.addEventListener("pointerleave", forgetPointer);
    return () => {
      window.removeEventListener("pointermove", followPointer);
      document.documentElement.removeEventListener("pointerleave", forgetPointer);
    };
  }, []);

  return (
    <Box aria-hidden data-testid="halloween" sx={{ ...OVERLAY_SX, overflow: "hidden" }}>
      {GHOSTS.map((ghost) => (
        <Ghost key={ghost.width} {...ghost} />
      ))}
      <Vines faded={revealed !== null} />
      {(["left", "right"] as const).map((side) => (
        <Box
          key={side}
          ref={side === "left" ? leftRef : rightRef}
          data-testid={`pumpkin-${side}`}
          style={{ opacity: revealed === side ? REVEALED_OPACITY : 1 }}
          sx={{
            position: "absolute",
            bottom: 4,
            [side]: 6,
            width: PUMPKIN_WIDTH,
            transition: "opacity 200ms",
            // Facing each other.
            transform: side === "right" ? "scaleX(-1)" : "none",
          }}
        >
          {/* The same pumpkin as on the logo during Halloween. */}
          <Box component="img" src="/pumpkin.png" alt="" sx={{ display: "block", width: "100%" }} />
        </Box>
      ))}
    </Box>
  );
};

export default Halloween;
