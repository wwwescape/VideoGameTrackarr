import { memo, useLayoutEffect, useMemo, useRef, useState } from "react";
import Box from "@mui/material/Box";
import ButtonBase from "@mui/material/ButtonBase";
import Tooltip from "@mui/material/Tooltip";
import { useTheme } from "@mui/material/styles";
import { useTranslation } from "react-i18next";
import type { ShelfCaseEntry } from "../api/types";
import { packRows, SHELF_GAP, type ShelfItem } from "../utils/shelfLayout";
import CaseSpine from "./CaseSpine";
import SteelbookSpine from "./SteelbookSpine";
import VirtualList from "./VirtualList";

const BOARD_HEIGHT = 12;
// Room above the tallest case for the hover lift.
const ROW_TOP_SPACE = 8;
const ROW_GAP = 20;

// The shelf's own width, kept up to date as the window or sidebar changes.
function useElementWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) return;
    const update = () => setWidth(element.clientWidth);
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return [ref, width] as const;
}

function CaseButton<C extends ShelfCaseEntry>({
  item,
  onOpen,
}: {
  item: ShelfItem<C>;
  onOpen: (shelfCase: C) => void;
}) {
  const { t } = useTranslation();
  const steelbook = item.case.steelbook;
  // The copy is lent out: drawn faded with a small dot. Only the owner's shelf
  // knows who has it (loanedTo); the share page only gets onLoan.
  const onLoan = Boolean(item.case.onLoan);
  const loanedTo = (item.case as { loanedTo?: string | null }).loanedTo;
  const loanLine = onLoan
    ? loanedTo
      ? t("games.shelf.onLoanTo", { name: loanedTo })
      : t("games.shelf.onLoan")
    : null;
  const caseLabel = t(steelbook ? "games.shelf.caseLabelSteelbook" : "games.shelf.caseLabel", {
    name: item.case.name,
    platform: item.platform.name,
  });
  const label = loanLine ? `${caseLabel}, ${loanLine}` : caseLabel;
  return (
    <Tooltip
      title={
        <>
          <Box sx={{ fontWeight: 600 }}>{item.case.name}</Box>
          <Box>{item.platform.name}</Box>
          {steelbook ? <Box>{t("games.shelf.steelbook")}</Box> : null}
          {loanLine ? <Box>{loanLine}</Box> : null}
        </>
      }
      placement="top"
      disableInteractive
    >
      <ButtonBase
        aria-label={label}
        onClick={() => onOpen(item.case)}
        data-on-loan={onLoan || undefined}
        sx={{
          flexShrink: 0,
          position: "relative",
          opacity: onLoan ? 0.45 : 1,
          borderRadius: steelbook ? "2px" : "2px 2px 0 0",
          transition: "transform 120ms ease",
          "&:hover, &.Mui-focusVisible": { transform: "translateY(-6px)" },
          "&.Mui-focusVisible": {
            outline: "2px solid",
            outlineColor: "primary.main",
            outlineOffset: 2,
          },
        }}
      >
        {steelbook ? (
          <SteelbookSpine
            width={item.width}
            height={item.height}
            look={item.platform.case}
            fallbackLabel={item.platform.abbreviation ?? item.platform.name}
            title={item.case.name}
          />
        ) : (
          <CaseSpine
            width={item.width}
            height={item.height}
            look={item.platform.case}
            fallbackLabel={item.platform.abbreviation ?? item.platform.name}
            title={item.case.name}
            spineImageUrl={item.case.spineImageUrl}
          />
        )}
        {onLoan ? (
          <Box
            aria-hidden
            data-testid="on-loan-badge"
            sx={{
              position: "absolute",
              top: 3,
              left: "50%",
              transform: "translateX(-50%)",
              width: 6,
              height: 6,
              borderRadius: "50%",
              bgcolor: "warning.main",
              boxShadow: "0 0 0 1px rgba(0,0,0,0.5)",
            }}
          />
        ) : null}
      </ButtonBase>
    </Tooltip>
  );
}

interface GameShelfProps<C extends ShelfCaseEntry> {
  items: ShelfItem<C>[];
  onOpenCase: (shelfCase: C) => void;
}

// The shelf: cases packed into rows as wide as the page, each row on a wooden board, platforms
// mixed in the requested sort. Only the rows near the screen are rendered.
function GameShelf<C extends ShelfCaseEntry>({ items, onOpenCase }: GameShelfProps<C>) {
  const theme = useTheme();
  const [ref, width] = useElementWidth<HTMLDivElement>();
  const rows = useMemo(
    () => (width > 0 ? packRows(items, width - 16, SHELF_GAP) : []),
    [items, width]
  );
  const board =
    theme.palette.mode === "dark"
      ? "linear-gradient(180deg, #7a4f26 0%, #5e3b1b 55%, #4a2e15 100%)"
      : "linear-gradient(180deg, #b07a45 0%, #94622f 55%, #7a4f24 100%)";

  return (
    <Box ref={ref} sx={{ width: "100%" }}>
      <VirtualList
        items={rows}
        getKey={(row) => row.key}
        gap={ROW_GAP}
        estimateSize={() => 300}
        renderItem={(row) => (
          <Box role="list" sx={{ pt: `${ROW_TOP_SPACE}px` }}>
            <Box
              sx={{
                display: "flex",
                alignItems: "flex-end",
                gap: `${SHELF_GAP}px`,
                px: 1,
                height: row.height,
              }}
            >
              {row.items.map((item) => (
                <Box key={item.key} role="listitem" sx={{ display: "flex" }}>
                  <CaseButton item={item} onOpen={onOpenCase} />
                </Box>
              ))}
            </Box>
            <Box
              aria-hidden
              sx={{
                height: BOARD_HEIGHT,
                background: board,
                borderRadius: "0 0 4px 4px",
                boxShadow: "0 6px 10px rgba(0,0,0,0.3)",
              }}
            />
          </Box>
        )}
      />
    </Box>
  );
}

// Memoized: the page re-renders for its menus, which needn't redraw every case.
export default memo(GameShelf) as typeof GameShelf;
