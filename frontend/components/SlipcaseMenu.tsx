import Divider from "@mui/material/Divider";
import ListItemText from "@mui/material/ListItemText";
import Menu from "@mui/material/Menu";
import MenuItem from "@mui/material/MenuItem";
import { useTranslation } from "react-i18next";
import type { ShelfCaseEntry, SlipcaseContentOf } from "../api/types";

interface SlipcaseMenuProps<C extends ShelfCaseEntry> {
  // The slipcase that was clicked, kept while the menu closes; null before the first click.
  slipcase: C | null;
  platformName: string;
  anchor: HTMLElement | null;
  onClose: () => void;
  onOpenCase: (slipcase: C) => void;
  onOpenContent: (content: SlipcaseContentOf<C>) => void;
}

// What a slipcase on the Game Shelf opens: the set itself, then the games inside, each going to
// its own page. A game on loan says so, and to whom on the owner's shelf.
function SlipcaseMenu<C extends ShelfCaseEntry>({
  slipcase,
  platformName,
  anchor,
  onClose,
  onOpenCase,
  onOpenContent,
}: SlipcaseMenuProps<C>) {
  const { t } = useTranslation();
  if (!slipcase) return null;
  const contents = (slipcase.contents ?? []) as SlipcaseContentOf<C>[];
  const loanLine = (content: SlipcaseContentOf<C>) => {
    if (!content.onLoan) return null;
    const loanedTo = (content as { loanedTo?: string | null }).loanedTo;
    return loanedTo ? t("games.shelf.onLoanTo", { name: loanedTo }) : t("games.shelf.onLoan");
  };
  return (
    <Menu
      anchorEl={anchor}
      open={anchor !== null}
      onClose={onClose}
      slotProps={{ list: { "aria-label": t("games.shelf.slipcaseMenuLabel", { name: slipcase.name }) } }}
    >
      <MenuItem
        onClick={() => {
          onClose();
          onOpenCase(slipcase);
        }}
      >
        <ListItemText
          primary={slipcase.name}
          secondary={`${t("games.shelf.slipcase")} · ${platformName}`}
          slotProps={{ primary: { sx: { fontWeight: 600 } } }}
        />
      </MenuItem>
      <Divider />
      {contents.map((content, index) => (
        // By position: two copies of one game can be in the same slipcase.
        <MenuItem
          key={index}
          onClick={() => {
            onClose();
            onOpenContent(content);
          }}
        >
          <ListItemText primary={content.name} secondary={loanLine(content)} />
        </MenuItem>
      ))}
    </Menu>
  );
}

export default SlipcaseMenu;
