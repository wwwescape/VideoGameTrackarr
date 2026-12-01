import { useEffect, useState } from "react";
import { isAxiosError } from "axios";
import AddIcon from "@mui/icons-material/Add";
import LinkIcon from "@mui/icons-material/Link";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useTranslation } from "react-i18next";
import { toast } from "react-toastify";
import type { EpicEntry } from "../api/integrations";
import type { GameDetail } from "../api/types";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { useGames } from "../hooks/useGames";
import { useRelinkEpicEntry } from "../hooks/useIntegrations";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import GameCard from "./GameCard";
import ManualGameForm from "./ManualGameForm";

const MIN_SEARCH_LENGTH = 2;

interface RelinkEpicEntryDialogProps {
  target: EpicEntry | null;
  onClose: () => void;
}

// Searches VGT's own library, not IGDB: relinking points an Epic match at a game already
// in VGT, or creates one by hand ("Create a new game" swaps this dialog to the manual-add
// form, then relinks the entry to the new game). Same dialog as GOG Sync's.
const RelinkEpicEntryDialog = ({ target, onClose }: RelinkEpicEntryDialogProps) => {
  const { t } = useTranslation();
  const [query, setQuery] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const relinkEntry = useRelinkEpicEntry();
  const isPending = relinkEntry.isPending;

  useEffect(() => {
    if (target) {
      setQuery(target.gameName ?? target.epicName);
      setShowCreate(false);
    }
  }, [target]);

  const debouncedQuery = useDebouncedValue(query.trim(), 500);
  const isSearchActive = debouncedQuery.length >= MIN_SEARCH_LENGTH;
  const { data: results, isFetching } = useGames(
    { search: debouncedQuery },
    { enabled: isSearchActive }
  );

  // Shared by picking an existing game and by creating one by hand: point the entry
  // at the game, toast the same success, and close. A freshly created manual game
  // (igdb_id NULL) is accepted — relink only requires the game to exist and not
  // already be linked to another Epic entry. The link is made here, not via the
  // form's epic link-on-create, so the dialog owns the whole create-then-link step.
  const relinkToGame = async (gameId: number) => {
    if (!target) return;
    try {
      await relinkEntry.mutateAsync({ epicCatalogItemId: target.epicCatalogItemId, gameId });
      toast.success(t("insights.epicSync.relinkSuccessToast"), TOAST_OPTIONS);
      onClose();
    } catch (error) {
      console.error(`Error relinking Epic game ${target.epicCatalogItemId}:`, error);
      const message =
        isAxiosError(error) && error.response?.status === 409
          ? t("insights.epicSync.relinkConflictError")
          : t("insights.epicSync.relinkErrorToast");
      toast.error(message, TOAST_OPTIONS);
    }
  };

  const handlePick = (gameId: number) => void relinkToGame(gameId);

  const handleCreated = (game: GameDetail) => void relinkToGame(game.id);

  return (
    <Dialog open={target !== null} onClose={onClose} fullWidth maxWidth={showCreate ? "md" : "sm"}>
      <DialogTitle>
        {showCreate
          ? t("insights.epicSync.relinkCreateButton")
          : t("insights.epicSync.relinkDialogTitle")}
      </DialogTitle>
      {showCreate && target ? (
        <DialogContent>
          <ManualGameForm
            initialValues={{ name: target.gameName ?? target.epicName }}
            onCreated={handleCreated}
          />
        </DialogContent>
      ) : (
        <DialogContent sx={{ display: "flex", flexDirection: "column", overflow: "hidden" }}>
          <TextField
            label={t("insights.epicSync.relinkSearchLabel")}
            fullWidth
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            disabled={isPending}
            // The shrunk floating label sits ~9px above the input's top border, and
            // MUI zeroes DialogContent's top padding when it follows a DialogTitle
            // (`.MuiDialogTitle-root + & { paddingTop: 0 }`) — with this content's
            // `overflow: hidden` that overhang was clipped at the content's top
            // edge, cutting the label off from the first (prefilled, so already
            // shrunk) render. The top margin gives the label room inside the
            // clipped area instead.
            sx={{ flexShrink: 0, mb: 2, mt: 2 }}
          />
        <Box sx={{ flexGrow: 1, flexShrink: 1, minHeight: 0, maxHeight: 420, overflowY: "auto" }}>
          {isFetching ? (
            <Box sx={{ display: "flex", justifyContent: "center", py: 2 }}>
              <CircularProgress size={28} />
            </Box>
          ) : !isSearchActive ? (
            <Typography color="text.secondary">
              {t("insights.epicSync.relinkKeepTyping")}
            </Typography>
          ) : results && results.length === 0 ? (
            <Typography color="text.secondary">
              {t("insights.epicSync.relinkEmptyState")}
            </Typography>
          ) : (
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: { xs: "1fr", sm: "repeat(2, 1fr)" },
                gap: 1.5,
              }}
            >
              {(results ?? []).map((game) => (
                <GameCard
                  key={game.id}
                  game={game}
                  context="add"
                  contextFunction={() => void handlePick(game.id)}
                  actionLabel={t("insights.epicSync.relinkPickButton")}
                  actionIcon={<LinkIcon />}
                />
              ))}
            </Box>
          )}
        </Box>
        </DialogContent>
      )}
      <DialogActions>
        {showCreate ? (
          <Button onClick={() => setShowCreate(false)} disabled={isPending}>
            {t("common.back")}
          </Button>
        ) : (
          <Button
            startIcon={<AddIcon />}
            onClick={() => setShowCreate(true)}
            disabled={isPending}
          >
            {t("insights.epicSync.relinkCreateButton")}
          </Button>
        )}
        <Button onClick={onClose} disabled={isPending}>
          {t("common.cancel")}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default RelinkEpicEntryDialog;
