import Box from "@mui/material/Box";
import type { GameCaseLook } from "../api/types";
import { slipcaseWallPx } from "../utils/caseSpine";
import CaseSpine from "./CaseSpine";

interface SlipcaseSpineProps {
  // The whole slipcase, its cardboard included (see slipcaseSize).
  width: number;
  height: number;
  look: GameCaseLook;
  fallbackLabel: string;
  title?: string;
  spineImageUrl?: string | null;
}

// A slipcase seen from its closed side: one printed card box around the case or cases inside. The
// print runs edge to edge: the platform's logo band across the top and the name below it, both the
// size they are on one of the platform's own cases and centred, however wide the box. Square
// corners and a light card edge set it apart from a plastic case. The copy's own spine, when it has
// one, covers the whole box under lighter shading. Purely visual, like CaseSpine:
// the shelf wraps it in its own button.
const SlipcaseSpine = ({ width, height, look, fallbackLabel, title, spineImageUrl }: SlipcaseSpineProps) => {
  const caseHeight = Math.max(1, height - 2 * slipcaseWallPx(height, look.heightMm));
  return (
    <Box
      aria-hidden
      data-testid="slipcase-spine"
      sx={{
        // px strings: MUI reads a number of 1 or less as a percentage.
        width: `${width}px`,
        height: `${height}px`,
        flexShrink: 0,
        overflow: "hidden",
        position: "relative",
        // Over the print: the card's edge, and light falling from the left.
        "&::after": {
          content: '""',
          position: "absolute",
          inset: 0,
          zIndex: 2,
          pointerEvents: "none",
          border: `1px solid rgba(255,255,255,${spineImageUrl ? 0.15 : 0.4})`,
          background: spineImageUrl
            ? "linear-gradient(90deg, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0) 15%, rgba(0,0,0,0) 85%, rgba(0,0,0,0.18) 100%)"
            : "linear-gradient(90deg, rgba(255,255,255,0.14) 0%, rgba(255,255,255,0) 25%, rgba(0,0,0,0) 70%, rgba(0,0,0,0.28) 100%)",
        },
      }}
    >
      <CaseSpine
        width={width}
        height={height}
        look={look}
        fallbackLabel={fallbackLabel}
        title={title}
        spineImageUrl={spineImageUrl}
        printedLike={{ width: Math.max(4, (caseHeight * look.spineMm) / look.heightMm), height: caseHeight }}
      />
    </Box>
  );
};

export default SlipcaseSpine;
