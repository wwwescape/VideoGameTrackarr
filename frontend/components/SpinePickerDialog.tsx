import { useEffect, useLayoutEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { useTranslation } from "react-i18next";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTheme } from "@mui/material/styles";
import useMediaQuery from "@mui/material/useMediaQuery";
import ZoomInIcon from "@mui/icons-material/ZoomIn";
import ZoomOutIcon from "@mui/icons-material/ZoomOut";
import { resolveAssetUrl } from "../api/client";
import { SLIPCASE_SPINE_MAX_GAP, SPINE_MAX_GAP, SPINE_MIN_GAP } from "../utils/copyCover";

// The scan is shown this tall (times the zoom), scrolling sideways; the preview this tall.
const VIEW_HEIGHT = 380;
const VIEW_HEIGHT_SMALL = 260;
const PREVIEW_HEIGHT = 300;
const ZOOMS = [1, 2, 3];
// Arrow keys move the focused edge by this share of the scan's width (Shift: ten times more).
const STEP = 0.001;

type Edge = "left" | "right";

const clamp = (value: number, min: number, max: number) => Math.min(Math.max(value, min), max);
const round = (value: number) => Math.round(value * 10000) / 10000;

interface SpinePickerDialogProps {
  open: boolean;
  scanUrl: string;
  left: number;
  right: number;
  // A slipcase's cover: the spine can be wider, and the shelf draws the box as wide as it.
  slipcase?: boolean;
  saving?: boolean;
  onClose: () => void;
  onSave: (left: number, right: number) => void;
}

// Game Shelf lab: where the spine is on a wrap-around insert scan. The scan with the spine
// strip between two edges (drag them, or focus one and use the arrow keys), and the spine as
// the shelf will show it beside it. Starts from the copy's saved edges (the server's centred
// guess right after an upload); Reset goes back to them.
const SpinePickerDialog = ({
  open,
  scanUrl,
  left,
  right,
  slipcase = false,
  saving = false,
  onClose,
  onSave,
}: SpinePickerDialogProps) => {
  const maxGap = slipcase ? SLIPCASE_SPINE_MAX_GAP : SPINE_MAX_GAP;
  const { t } = useTranslation();
  const theme = useTheme();
  const fullScreen = useMediaQuery(theme.breakpoints.down("sm"));
  const [edges, setEdges] = useState({ left, right });
  const [zoom, setZoom] = useState(2);
  const [natural, setNatural] = useState<{ width: number; height: number } | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const imageBoxRef = useRef<HTMLDivElement>(null);
  const dragging = useRef<Edge | null>(null);
  const src = resolveAssetUrl(scanUrl) ?? scanUrl;

  useEffect(() => {
    if (open) {
      setEdges({ left, right });
      setZoom(2);
    }
  }, [open, left, right]);

  const viewHeight = (fullScreen ? VIEW_HEIGHT_SMALL : VIEW_HEIGHT) * zoom;
  const aspect = natural ? natural.width / natural.height : 1.7;
  const viewWidth = viewHeight * aspect;

  // Keep the spine in the middle of the view when it opens or the zoom changes.
  useLayoutEffect(() => {
    const scroller = scrollRef.current;
    if (!open || !scroller || !natural) return;
    const centre = ((edges.left + edges.right) / 2) * viewWidth;
    scroller.scrollLeft = centre - scroller.clientWidth / 2;
    // Zoomed in, the scan is taller than the view too: start halfway down, where the edges'
    // grips are.
    scroller.scrollTop = (viewHeight - scroller.clientHeight) / 2;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, natural, zoom]);

  // Moves one edge, keeping the other where it is and the spine as wide as the server allows.
  const move = (edge: Edge, value: number) =>
    setEdges((current) =>
      edge === "left"
        ? { ...current, left: round(clamp(value, Math.max(0, current.right - maxGap), current.right - SPINE_MIN_GAP)) }
        : { ...current, right: round(clamp(value, current.left + SPINE_MIN_GAP, Math.min(1, current.left + maxGap))) }
    );

  const fractionAt = (clientX: number) => {
    const box = imageBoxRef.current?.getBoundingClientRect();
    return box && box.width > 0 ? (clientX - box.left) / box.width : 0;
  };

  const handlePointerDown = (edge: Edge) => (event: PointerEvent<HTMLDivElement>) => {
    dragging.current = edge;
    event.currentTarget.setPointerCapture?.(event.pointerId);
    event.currentTarget.focus();
  };
  const handlePointerMove = (event: PointerEvent<HTMLDivElement>) => {
    if (dragging.current) move(dragging.current, fractionAt(event.clientX));
  };
  const handlePointerUp = () => {
    dragging.current = null;
  };
  const handleKeyDown = (edge: Edge) => (event: KeyboardEvent<HTMLDivElement>) => {
    const step = event.shiftKey ? STEP * 10 : STEP;
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      move(edge, edges[edge] + (event.key === "ArrowLeft" ? -step : step));
    }
  };

  const handle = (edge: Edge) => (
    <Box
      role="slider"
      tabIndex={0}
      aria-label={t(edge === "left" ? "dialogs.caseSpine.picker.leftEdge" : "dialogs.caseSpine.picker.rightEdge")}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(edges[edge] * 1000) / 10}
      aria-valuetext={`${(edges[edge] * 100).toFixed(1)}%`}
      onPointerDown={handlePointerDown(edge)}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerUp}
      onKeyDown={handleKeyDown(edge)}
      sx={{
        position: "absolute",
        top: 0,
        bottom: 0,
        left: `${edges[edge] * 100}%`,
        width: 24,
        transform: "translateX(-50%)",
        cursor: "ew-resize",
        touchAction: "none",
        display: "flex",
        justifyContent: "center",
        outline: "none",
        "&::before": {
          content: '""',
          width: 2,
          height: "100%",
          bgcolor: "primary.main",
          boxShadow: "0 0 0 1px rgba(0,0,0,0.5)",
        },
        "&:focus-visible::before": { width: 4 },
        "&::after": {
          content: '""',
          position: "absolute",
          top: "50%",
          width: 14,
          height: 36,
          transform: "translateY(-50%)",
          borderRadius: 1,
          bgcolor: "primary.main",
          border: "2px solid",
          borderColor: "background.paper",
        },
      }}
    />
  );

  const previewWidth = (edges.right - edges.left) * aspect * PREVIEW_HEIGHT;
  const shade = { position: "absolute", top: 0, bottom: 0, bgcolor: "rgba(0,0,0,0.55)", pointerEvents: "none" };

  return (
    <Dialog open={open} onClose={saving ? undefined : onClose} fullWidth maxWidth="lg" fullScreen={fullScreen}>
      <DialogTitle>{t("dialogs.caseSpine.picker.title")}</DialogTitle>
      <DialogContent>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          {t("dialogs.caseSpine.picker.description")}
          {slipcase ? ` ${t("dialogs.caseSpine.picker.slipcaseDescription")}` : null}
        </Typography>
        <Stack direction={{ xs: "column", md: "row" }} spacing={2} sx={{ alignItems: { md: "flex-start" } }}>
          <Box
            ref={scrollRef}
            sx={{
              flex: 1,
              minWidth: 0,
              overflow: "auto",
              maxHeight: (fullScreen ? VIEW_HEIGHT_SMALL : VIEW_HEIGHT) + 16,
              bgcolor: "action.hover",
              borderRadius: 1,
            }}
          >
            <Box
              ref={imageBoxRef}
              sx={{ position: "relative", width: viewWidth, height: viewHeight, userSelect: "none" }}
              onPointerMove={handlePointerMove}
              onPointerUp={handlePointerUp}
            >
              <Box
                component="img"
                src={src}
                alt={t("dialogs.caseSpine.picker.scanAlt")}
                draggable={false}
                onLoad={(event) =>
                  setNatural({ width: event.currentTarget.naturalWidth, height: event.currentTarget.naturalHeight })
                }
                sx={{ display: "block", width: "100%", height: "100%" }}
              />
              <Box sx={{ ...shade, left: 0, width: `${edges.left * 100}%` }} />
              <Box sx={{ ...shade, left: `${edges.right * 100}%`, right: 0 }} />
              {handle("left")}
              {handle("right")}
            </Box>
          </Box>
          <Stack spacing={1} sx={{ alignItems: "center", flexShrink: 0 }}>
            <Typography variant="caption" color="text.secondary">
              {t("dialogs.caseSpine.picker.preview")}
            </Typography>
            <Box
              role="img"
              aria-label={t("dialogs.caseSpine.previewAlt")}
              sx={{
                height: PREVIEW_HEIGHT,
                width: Math.max(previewWidth, 1),
                backgroundImage: `url("${src}")`,
                backgroundRepeat: "no-repeat",
                backgroundSize: `${aspect * PREVIEW_HEIGHT}px ${PREVIEW_HEIGHT}px`,
                backgroundPosition: `${-edges.left * aspect * PREVIEW_HEIGHT}px 0`,
                borderRadius: 0.5,
                boxShadow: 2,
              }}
            />
          </Stack>
        </Stack>
      </DialogContent>
      <DialogActions sx={{ flexWrap: "wrap", gap: 1 }}>
        <Button
          startIcon={<ZoomOutIcon />}
          disabled={zoom === ZOOMS[0]}
          onClick={() => setZoom((current) => ZOOMS[Math.max(ZOOMS.indexOf(current) - 1, 0)])}
        >
          {t("dialogs.caseSpine.picker.zoomOut")}
        </Button>
        <Button
          startIcon={<ZoomInIcon />}
          disabled={zoom === ZOOMS[ZOOMS.length - 1]}
          onClick={() => setZoom((current) => ZOOMS[Math.min(ZOOMS.indexOf(current) + 1, ZOOMS.length - 1)])}
        >
          {t("dialogs.caseSpine.picker.zoomIn")}
        </Button>
        <Button onClick={() => setEdges({ left, right })} disabled={saving}>
          {t("dialogs.caseSpine.picker.reset")}
        </Button>
        <Box sx={{ flex: 1 }} />
        <Button onClick={onClose} disabled={saving}>
          {t("common.cancel")}
        </Button>
        <Button variant="contained" disabled={saving} onClick={() => onSave(edges.left, edges.right)}>
          {t("common.save")}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default SpinePickerDialog;
