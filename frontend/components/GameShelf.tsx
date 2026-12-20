import { memo, useCallback, useLayoutEffect, useMemo, useRef, useState } from "react";
import Box from "@mui/material/Box";
import ButtonBase from "@mui/material/ButtonBase";
import Tooltip from "@mui/material/Tooltip";
import { useTheme } from "@mui/material/styles";
import { useTranslation } from "react-i18next";
import type { ShelfCaseEntry, SlipcaseContentOf } from "../api/types";
import { packRows, SHELF_GAP, type ShelfItem } from "../utils/shelfLayout";
import CaseSpine from "./CaseSpine";
import SlipcaseMenu from "./SlipcaseMenu";
import SlipcaseSpine from "./SlipcaseSpine";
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
  onOpen: (item: ShelfItem<C>, element: HTMLElement) => void;
}) {
  const { t } = useTranslation();
  const steelbook = item.case.steelbook;
  const slipcase = Boolean(item.case.slipcase);
  const contents = item.case.contents ?? [];
  // The copy is lent out: drawn faded with a small dot. Only the owner's shelf
  // knows who has it (loanedTo); the share page only gets onLoan.
  const onLoan = Boolean(item.case.onLoan);
  const loanedTo = (item.case as { loanedTo?: string | null }).loanedTo;
  const loanLine = onLoan
    ? loanedTo
      ? t("games.shelf.onLoanTo", { name: loanedTo })
      : t("games.shelf.onLoan")
    : null;
  // Only a game inside is lent out: the slipcase is still there, so it has the dot but isn't faded.
  const contentLoanLine = contents.some((content) => content.onLoan)
    ? t("games.shelf.contentOnLoan")
    : null;
  const slipcaseLine = slipcase
    ? contents.length
      ? `${t("games.shelf.slipcase")}, ${t("games.shelf.slipcaseCount", { count: contents.length })}`
      : t("games.shelf.slipcase")
    : null;
  const label = [
    t(steelbook ? "games.shelf.caseLabelSteelbook" : "games.shelf.caseLabel", {
      name: item.case.name,
      platform: item.platform.name,
    }),
    slipcaseLine,
    loanLine,
    contentLoanLine,
  ]
    .filter(Boolean)
    .join(", ");
  return (
    <Tooltip
      title={
        <>
          <Box sx={{ fontWeight: 600 }}>{item.case.name}</Box>
          <Box>{item.platform.name}</Box>
          {steelbook ? <Box>{t("games.shelf.steelbook")}</Box> : null}
          {slipcaseLine ? <Box>{slipcaseLine}</Box> : null}
          {loanLine ? <Box>{loanLine}</Box> : null}
          {contentLoanLine ? <Box>{contentLoanLine}</Box> : null}
        </>
      }
      placement="top"
      disableInteractive
    >
      <ButtonBase
        aria-label={label}
        aria-haspopup={contents.length ? "menu" : undefined}
        onClick={(event) => onOpen(item, event.currentTarget)}
        data-on-loan={onLoan || undefined}
        sx={{
          flexShrink: 0,
          position: "relative",
          opacity: onLoan ? 0.45 : 1,
          borderRadius: slipcase ? 0 : steelbook ? "2px" : "2px 2px 0 0",
          transition: "transform 120ms ease",
          "&:hover, &.Mui-focusVisible": { transform: "translateY(-6px)" },
          "&.Mui-focusVisible": {
            outline: "2px solid",
            outlineColor: "primary.main",
            outlineOffset: 2,
          },
        }}
      >
        {slipcase ? (
          <SlipcaseSpine
            width={item.width}
            height={item.height}
            look={item.platform.case}
            fallbackLabel={item.platform.abbreviation ?? item.platform.name}
            title={item.case.name}
            spineImageUrl={item.case.spineImageUrl}
          />
        ) : steelbook ? (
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
        {onLoan || contentLoanLine ? (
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
              // Above a slipcase's card shading.
              zIndex: 3,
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
  // A game picked from a slipcase's list.
  onOpenContent: (content: SlipcaseContentOf<C>) => void;
}

// The shelf: cases packed into rows as wide as the page, each row on a wooden board, platforms
// mixed in the requested sort. Only the rows near the screen are rendered.
function GameShelf<C extends ShelfCaseEntry>({ items, onOpenCase, onOpenContent }: GameShelfProps<C>) {
  const theme = useTheme();
  const [menu, setMenu] = useState<{ item: ShelfItem<C>; anchor: HTMLElement | null } | null>(null);
  // A slipcase with games inside lists them; anything else goes straight to its game.
  const openItem = useCallback(
    (item: ShelfItem<C>, anchor: HTMLElement) => {
      if (item.case.slipcase && item.case.contents?.length) setMenu({ item, anchor });
      else onOpenCase(item.case);
    },
    [onOpenCase]
  );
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
                  <CaseButton item={item} onOpen={openItem} />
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
      <SlipcaseMenu
        slipcase={menu?.item.case ?? null}
        platformName={menu?.item.platform.name ?? ""}
        anchor={menu?.anchor ?? null}
        onClose={() => setMenu((open) => open && { ...open, anchor: null })}
        onOpenCase={onOpenCase}
        onOpenContent={onOpenContent}
      />
    </Box>
  );
}

// Memoized: the page re-renders for its menus, which needn't redraw every case.
export default memo(GameShelf) as typeof GameShelf;
