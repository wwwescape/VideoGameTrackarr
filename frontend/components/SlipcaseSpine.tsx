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

// A box set's slipcase seen from its closed side: one printed card box around the cases inside,
// in the platform's title colour, with its logo band across the top and the set's name in
// letters that grow with the box. Square corners and a light card edge set it apart from a
// plastic case. Purely visual, like CaseSpine: the shelf wraps it in its own button.
const SlipcaseSpine = ({ width, height, look, fallbackLabel, title, spineImageUrl }: SlipcaseSpineProps) => {
  const wall = slipcaseWallPx(height, look.heightMm);
  return (
    <Box
      aria-hidden
      data-testid="slipcase-spine"
      sx={{
        // px strings: MUI reads a number of 1 or less as a percentage.
        width: `${width}px`,
        height: `${height}px`,
        flexShrink: 0,
        boxSizing: "border-box",
        p: `${wall}px`,
        overflow: "hidden",
        position: "relative",
        backgroundColor: look.titleBandColor,
        // Over the print: the card's edge, and light falling from the left.
        "&::after": {
          content: '""',
          position: "absolute",
          inset: 0,
          zIndex: 2,
          pointerEvents: "none",
          border: "1px solid rgba(255,255,255,0.4)",
          background:
            "linear-gradient(90deg, rgba(255,255,255,0.14) 0%, rgba(255,255,255,0) 25%, rgba(0,0,0,0) 70%, rgba(0,0,0,0.28) 100%)",
        },
      }}
    >
      <CaseSpine
        width={Math.max(1, width - 2 * wall)}
        height={Math.max(1, height - 2 * wall)}
        look={look}
        fallbackLabel={fallbackLabel}
        title={title}
        titleFontSize={Math.max(7, Math.min(22, width * 0.4))}
        spineImageUrl={spineImageUrl}
        hideCase
      />
    </Box>
  );
};

export default SlipcaseSpine;
