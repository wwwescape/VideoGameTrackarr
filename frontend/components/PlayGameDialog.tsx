import { Fragment, useState } from "react";
import OpenInNewIcon from "@mui/icons-material/OpenInNew";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import ReplayIcon from "@mui/icons-material/Replay";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemText from "@mui/material/ListItemText";
import ListSubheader from "@mui/material/ListSubheader";
import MuiLink from "@mui/material/Link";
import Tooltip from "@mui/material/Tooltip";
import { useTranslation } from "react-i18next";
import { Link as RouterLink } from "react-router-dom";
import { toast } from "react-toastify";
import { createPlaySession } from "../api/library";
import type { EmulatorSession, LibraryItem, RomFileSummary, SaveState } from "../api/types";
import { formatFileSize, isolatedPlayerUrl } from "../utils/roms";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import EmulatorPlayerDialog from "./EmulatorPlayerDialog";
import { SaveStateGrid } from "./SaveStatePickerDialog";

interface PlayGameDialogProps {
  open: boolean;
  gameName: string;
  // Undefined while they load.
  libraryItems: LibraryItem[] | undefined;
  onClose: () => void;
}

interface RomRow {
  item: LibraryItem;
  rom: RomFileSummary;
}

interface ActiveSession {
  session: EmulatorSession;
  title: string;
  romId: number;
  resumeStateId: number | null;
}

// Every ROM uploaded for this title, grouped by platform (a game can have a different ROM
// per platform copy), each with its own Play button. One with server-side save states says
// Start over instead, with those states below it, each with a Resume button. Same size as the Filters & More and bulk Tags dialogs.
const PlayGameDialog = ({ open, gameName, libraryItems, onClose }: PlayGameDialogProps) => {
  const { t } = useTranslation();
  const [startingRomId, setStartingRomId] = useState<number | null>(null);
  const [session, setSession] = useState<ActiveSession | null>(null);
  // Set after a DOS/PSP ROM was opened in its own tab — with that tab's URL, in case a popup
  // blocker swallowed it.
  const [openedTabUrl, setOpenedTabUrl] = useState<string | null>(null);

  const groups = new Map<string, RomRow[]>();
  for (const item of libraryItems ?? []) {
    if (item.status !== "owned" || item.roms.length === 0) continue;
    const platform = item.platformName ?? t("games.play.unknownPlatform");
    groups.set(platform, [...(groups.get(platform) ?? []), ...item.roms.map((rom) => ({ item, rom }))]);
  }
  const sortedGroups = [...groups.entries()].sort(([a], [b]) => a.localeCompare(b));

  const typeLabel = (rom: RomFileSummary) =>
    rom.isArchive && rom.extension !== "zip"
      ? `ZIP (${rom.extension.toUpperCase()})`
      : rom.extension.toUpperCase();

  const unplayableLabel = (rom: RomFileSummary) =>
    rom.unplayableReason === "unsupported_platform"
      ? t("games.play.unsupportedPlatform")
      : rom.unplayableReason === "missing_bios"
        ? t("games.play.missingBios")
        : t("games.play.unsupportedFileType");

  const romName = (rom: RomFileSummary) => rom.label ?? rom.originalFilename;

  const savesLabel = (rom: RomFileSummary) =>
    [
      rom.saveStateCount > 0 ? t("games.play.saveStateCount", { count: rom.saveStateCount }) : null,
      rom.hasInGameSave ? t("games.play.hasInGameSave") : null,
    ]
      .filter(Boolean)
      .join(" · ");

  const sessionTitle = ({ item, rom }: RomRow) => {
    const base = item.platformName ? `${gameName} (${item.platformName})` : gameName;
    return rom.label ? `${base} — ${rom.label}` : base;
  };

  const handlePlay = async (row: RomRow, resumeFrom: SaveState | null = null) => {
    const { rom } = row;
    if (rom.isolated) {
      // DOS/PSP cores need SharedArrayBuffer, which only a cross-origin-isolated page gets —
      // so they play in their own tab (player-isolated.html), which starts its own session.
      // Opened synchronously from the click so popup blockers let it through.
      const url = isolatedPlayerUrl(rom.id, resumeFrom?.id ?? null, sessionTitle(row));
      window.open(url, "_blank");
      setOpenedTabUrl(url);
      return;
    }
    setStartingRomId(rom.id);
    try {
      const playSession = await createPlaySession(rom.id);
      setSession({
        session: playSession,
        title: sessionTitle(row),
        romId: rom.id,
        resumeStateId: resumeFrom?.id ?? null,
      });
    } catch (error) {
      console.error("Error starting play session:", error);
      toast.error(t("games.play.startErrorToast"), TOAST_OPTIONS);
    } finally {
      setStartingRomId(null);
    }
  };

  return (
    <>
      <Dialog open={open} onClose={onClose} fullWidth maxWidth="md">
        <DialogTitle>{t("games.play.dialogTitle", { name: gameName })}</DialogTitle>
        <DialogContent dividers>
          {openedTabUrl ? (
            <Alert severity="info" sx={{ mb: 2 }} onClose={() => setOpenedTabUrl(null)}>
              {t("games.play.openedInNewTab")}{" "}
              <MuiLink href={openedTabUrl} target="_blank" rel="noopener">
                {t("games.play.openTabAgain")}
              </MuiLink>
            </Alert>
          ) : null}
          {!libraryItems ? (
            <Box sx={{ display: "flex", justifyContent: "center", py: 4 }}>
              <CircularProgress />
            </Box>
          ) : sortedGroups.length === 0 ? (
            <Box sx={{ py: 2 }}>{t("games.play.noRoms")}</Box>
          ) : (
            <List disablePadding>
              {sortedGroups.map(([platform, rows]) => (
                <li key={platform}>
                  <ul style={{ padding: 0 }}>
                    <ListSubheader disableSticky sx={{ px: 0 }}>
                      {platform}
                    </ListSubheader>
                    {rows.map((row) => (
                      <Fragment key={row.rom.id}>
                        <ListItem
                          disableGutters
                          secondaryAction={
                            row.rom.playable ? (
                              <Button
                                variant={row.rom.saveStateCount > 0 ? "outlined" : "contained"}
                                size="small"
                                startIcon={
                                  row.rom.isolated ? (
                                    <OpenInNewIcon />
                                  ) : row.rom.saveStateCount > 0 ? (
                                    <ReplayIcon />
                                  ) : (
                                    <PlayArrowIcon />
                                  )
                                }
                                disabled={startingRomId != null}
                                onClick={() => void handlePlay(row)}
                                aria-label={t(
                                  row.rom.saveStateCount > 0
                                    ? "games.play.startOverRomAria"
                                    : "games.play.playRomAria",
                                  { name: romName(row.rom) }
                                )}
                              >
                                {t(
                                  row.rom.saveStateCount > 0
                                    ? "games.play.startOverButton"
                                    : "games.play.playButton"
                                )}
                              </Button>
                            ) : (
                              <Tooltip title={unplayableLabel(row.rom)}>
                                {/* span: a disabled button doesn't fire hover events itself */}
                                <span>
                                  <Button
                                    variant="contained"
                                    size="small"
                                    startIcon={<PlayArrowIcon />}
                                    disabled
                                  >
                                    {t("games.play.playButton")}
                                  </Button>
                                </span>
                              </Tooltip>
                            )
                          }
                          sx={{ pr: row.rom.playable && row.rom.saveStateCount > 0 ? 20 : 14 }}
                        >
                          <ListItemText
                            primary={romName(row.rom)}
                            secondary={
                              <>
                                {[
                                  row.rom.label ? row.rom.originalFilename : null,
                                  formatFileSize(row.rom.sizeBytes),
                                  typeLabel(row.rom),
                                  row.rom.playable ? null : unplayableLabel(row.rom),
                                  row.rom.playable && row.rom.isolated ? t("games.play.opensInNewTab") : null,
                                  savesLabel(row.rom) || null,
                                ]
                                  .filter(Boolean)
                                  .join(" · ")}
                                {row.rom.unplayableReason === "missing_bios" ? (
                                  <>
                                    {" · "}
                                    <MuiLink component={RouterLink} to="/settings/emulation" onClick={onClose}>
                                      {t("games.play.addBiosLink")}
                                    </MuiLink>
                                  </>
                                ) : null}
                              </>
                            }
                            slotProps={{ primary: { sx: { wordBreak: "break-all" } } }}
                          />
                        </ListItem>
                        {row.rom.playable && row.rom.saveStateCount > 0 ? (
                          <Box component="li" sx={{ listStyle: "none", pt: 1, pb: 2 }}>
                            <SaveStateGrid
                              romId={row.rom.id}
                              loadLabel={t("games.play.resumeButton")}
                              onLoad={(state) => void handlePlay(row, state)}
                              disabled={startingRomId != null}
                            />
                          </Box>
                        ) : null}
                      </Fragment>
                    ))}
                  </ul>
                </li>
              ))}
            </List>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={onClose}>{t("common.close")}</Button>
        </DialogActions>
      </Dialog>
      <EmulatorPlayerDialog
        open={session != null}
        title={session?.title ?? ""}
        session={session?.session ?? null}
        romId={session?.romId ?? null}
        resumeStateId={session?.resumeStateId ?? null}
        onClose={() => setSession(null)}
      />
    </>
  );
};

export default PlayGameDialog;
