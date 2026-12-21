import { useState } from "react";
import Box from "@mui/material/Box";
import { resolveAssetUrl } from "../api/client";
import type { GameCaseLook } from "../api/types";
import { contrastTextColor, gameCaseLogoUrl } from "../utils/caseSpine";

interface CaseSpineProps {
  width: number;
  height: number;
  look: GameCaseLook;
  // Shown in the logo band when the case has no logo file yet (the platform's short name).
  fallbackLabel: string;
  // The game's name, down the title band; omitted for a blank spine (previews).
  title?: string;
  // A cardboard box rather than a plastic case: nothing of the case is drawn, the print runs edge
  // to edge, and the logo and name are the size they are on a case this big.
  printedLike?: { width: number; height: number };
  // Leaves the case itself (its edges, top and foot) unpainted, so whatever is behind shows
  // through: a Steelbook's steel. The logo band, its line and the title band stay.
  hideCase?: boolean;
  // Game Shelf lab: the copy's real spine (cut from its insert scan), stretched over the logo
  // and title bands inside the case's edges, top and foot. The drawn bands show until it
  // loads, and stay if it can't.
  spineImageUrl?: string | null;
}

// The line under the logo band, in mm (scaled with the case; at least 1px).
const LOGO_LINE_MM = 1.5;

// One game case seen from its spine, as the curated case describes it: the case itself showing
// as a thin edge, a top (e.g. a PS3 case's clear top) and a foot, a logo band with the
// platform's spine logo and an optional line under it, and the title band with the game's
// name. Purely visual: the shelf wraps it in its own button.
const CaseSpine = ({
  width,
  height,
  look,
  fallbackLabel,
  title,
  printedLike,
  hideCase = false,
  spineImageUrl = null,
}: CaseSpineProps) => {
  const [spineState, setSpineState] = useState<{ url: string | null; status: "loading" | "loaded" | "failed" }>({
    url: null,
    status: "loading",
  });
  const spineSrc = resolveAssetUrl(spineImageUrl);
  // A new address (a re-cut spine) starts loading afresh.
  const status = spineState.url === spineSrc ? spineState.status : "loading";
  // The plastic case the print is made for: this one, or the one a box's print matches.
  const plastic = printedLike ?? { width, height };
  const pxPerMm = plastic.height / look.heightMm;
  const plasticEdge = Math.max(1, Math.round(plastic.width * 0.08));
  const plasticTop = Math.max(plasticEdge, Math.round(look.caseTopMm * pxPerMm));
  const plasticFoot = Math.max(2, Math.round(plastic.height * 0.025));
  const bandHeight = Math.round(
    ((plastic.height - plasticTop - plasticFoot) * look.logoBandHeightPct) / 100
  );
  const logoWidth = 0.9 * (plastic.width - 2 * plasticEdge);
  // How much of the case shows around the print: none on a box.
  const edge = printedLike ? 0 : plasticEdge;
  const top = printedLike ? 0 : plasticTop;
  const foot = printedLike ? 0 : plasticFoot;
  const inner = height - top - foot;
  const noCase = hideCase || printedLike !== undefined;
  const lineHeight = look.logoLineColor ? Math.max(1, Math.round(LOGO_LINE_MM * pxPerMm)) : 0;
  const logoSrc = gameCaseLogoUrl(look.logo);

  return (
    <Box
      aria-hidden
      data-testid="case-spine"
      sx={{
        // px strings: MUI reads a number of 1 or less as a percentage.
        width: `${width}px`,
        height: `${height}px`,
        flexShrink: 0,
        display: "flex",
        flexDirection: "column",
        boxSizing: "border-box",
        pt: `${top}px`,
        px: `${edge}px`,
        pb: `${foot}px`,
        borderRadius: printedLike ? 0 : "2px 2px 0 0",
        backgroundColor: noCase ? "transparent" : look.caseColor,
        boxShadow: noCase
          ? "none"
          : "inset -2px 0 3px rgba(0,0,0,0.3), inset 1px 0 2px rgba(255,255,255,0.15)",
        overflow: "hidden",
        position: "relative",
      }}
    >
      {spineSrc && status !== "failed" ? (
        <Box
          component="img"
          src={spineSrc}
          alt=""
          loading="lazy"
          decoding="async"
          draggable={false}
          data-testid="spine-image"
          onLoad={() => setSpineState({ url: spineSrc, status: "loaded" })}
          onError={() => setSpineState({ url: spineSrc, status: "failed" })}
          sx={{
            position: "absolute",
            top: `${top}px`,
            left: `${edge}px`,
            right: `${edge}px`,
            bottom: `${foot}px`,
            width: `calc(100% - ${edge * 2}px)`,
            height: `${inner}px`,
            // An insert's printed spine is a little wider than the case's: squeezed to fit
            // rather than cropped, so none of its text is lost.
            objectFit: "fill",
            display: "block",
            zIndex: 1,
            opacity: status === "loaded" ? 1 : 0,
          }}
        />
      ) : null}
      <Box
        data-testid="logo-band"
        sx={{
          height: `${bandHeight}px`,
          flexShrink: 0,
          backgroundColor: look.logoBandColor,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          overflow: "hidden",
        }}
      >
        {logoSrc ? (
          <Box
            component="img"
            src={logoSrc}
            alt=""
            draggable={false}
            sx={{
              maxWidth: printedLike ? `${logoWidth}px` : "90%",
              maxHeight: "90%",
              objectFit: "contain",
              display: "block",
              // A one-colour logo: the image's own pixels are pushed out of its box and the box
              // is painted in the colour through the image's shape (its alpha).
              ...(look.logoColor && {
                objectPosition: "-99999px 0",
                backgroundColor: look.logoColor,
                maskImage: `url("${logoSrc}")`,
                maskSize: "100% 100%",
                maskRepeat: "no-repeat",
                WebkitMaskImage: `url("${logoSrc}")`,
                WebkitMaskSize: "100% 100%",
                WebkitMaskRepeat: "no-repeat",
              }),
            }}
          />
        ) : (
          <Box
            component="span"
            sx={{
              writingMode: "vertical-rl",
              fontSize: Math.max(6, Math.min(10, plastic.width * 0.5)),
              fontWeight: 800,
              lineHeight: 1,
              whiteSpace: "nowrap",
              overflow: "hidden",
              maxHeight: "92%",
              color: contrastTextColor(look.logoBandColor),
            }}
          >
            {fallbackLabel}
          </Box>
        )}
      </Box>
      {lineHeight > 0 ? (
        <Box
          data-testid="logo-line"
          sx={{ height: `${lineHeight}px`, flexShrink: 0, backgroundColor: look.logoLineColor }}
        />
      ) : null}
      <Box
        data-testid="title-band"
        sx={{
          flex: 1,
          minHeight: 0,
          backgroundColor: look.titleBandColor,
          color: look.titleTextColor,
          display: "flex",
          justifyContent: "center",
          overflow: "hidden",
        }}
      >
        {title ? (
          <Box
            component="span"
            sx={{
              writingMode: "vertical-rl",
              py: 0.75,
              fontSize: Math.max(7, Math.min(11, plastic.width * 0.55)),
              fontWeight: 600,
              letterSpacing: 0.3,
              lineHeight: 1.15,
              whiteSpace: "nowrap",
              overflow: "hidden",
              textOverflow: "ellipsis",
              maxHeight: "100%",
            }}
          >
            {title}
          </Box>
        ) : null}
      </Box>
    </Box>
  );
};

export default CaseSpine;
