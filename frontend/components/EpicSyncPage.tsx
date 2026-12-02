import { useEffect, useMemo, useRef, useState } from "react";
import { alpha, useTheme } from "@mui/material/styles";
import { useQueryClient } from "@tanstack/react-query";
import AddIcon from "@mui/icons-material/Add";
import BlockIcon from "@mui/icons-material/Block";
import LinkIcon from "@mui/icons-material/Link";
import LinkOffIcon from "@mui/icons-material/LinkOff";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import RestoreIcon from "@mui/icons-material/Restore";
import SyncIcon from "@mui/icons-material/Sync";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import Chip from "@mui/material/Chip";
import FormControlLabel from "@mui/material/FormControlLabel";
import IconButton from "@mui/material/IconButton";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Switch from "@mui/material/Switch";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TablePagination from "@mui/material/TablePagination";
import TableRow from "@mui/material/TableRow";
import Toolbar from "@mui/material/Toolbar";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { Trans, useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import { resolveImageUrl } from "../api/client";
import { getEpicStoreDetails, type EpicEntry } from "../api/integrations";
import {
  useEpicEntries,
  useEpicStatus,
  useIgnoreEpicEntries,
  useIgnoreEpicEntry,
  useSyncEpicEntries,
  useUnignoreEpicEntry,
  useUnlinkEpicEntry,
} from "../hooks/useIntegrations";
import { useJobsList, useRunJob } from "../hooks/useJobs";
import { useListSort } from "../hooks/useListSort";
import { useSessionState } from "../hooks/useSessionState";
import { sortRows, type SortField } from "../utils/listSort";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import ConfirmDialog from "./ConfirmDialog";
import { SortHeaderCell } from "./ListControls";
import { ToolbarButton } from "./Page";
import RelinkEpicEntryDialog from "./RelinkEpicEntryDialog";
import SettingsFrame from "./SettingsFrame";

const EPIC_IMPORT_JOB_ID = "epic_import";

const rowKey = (entry: EpicEntry) => entry.epicCatalogItemId;
const rowName = (entry: EpicEntry) => entry.gameName ?? entry.epicName;
const isRowActionable = (entry: EpicEntry) => entry.status === "new";
// What "Hide synced" hides. No catalog match stays visible: it may still need "Add as custom game".
const isRowDone = (entry: EpicEntry) => entry.status === "up_to_date" || entry.status === "ignored";

const STATUS_CHIP: Record<
  EpicEntry["status"],
  { color: "default" | "info" | "success"; labelKey: string }
> = {
  no_match: { color: "default", labelKey: "insights.epicSync.status.noMatch" },
  new: { color: "info", labelKey: "insights.epicSync.status.new" },
  up_to_date: { color: "success", labelKey: "insights.epicSync.status.upToDate" },
  ignored: { color: "default", labelKey: "insights.epicSync.status.ignored" },
};

type SyncSort = "name" | "platform" | "vgt_status";

// The Epic counterpart of GOG Sync: the same table, selection, Import, Sync, Ignore, Relink and
// "Add as custom game", for owned games only. The Epic import leaves DLC out, so there is no
// nesting, and Epic offers no installers.
const EpicSyncPage = () => {
  const { t } = useTranslation();
  const theme = useTheme();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data: epicStatus } = useEpicStatus();
  const { data: entries } = useEpicEntries();
  const syncEntries = useSyncEpicEntries();
  const ignoreEntry = useIgnoreEpicEntry();
  const ignoreEntries = useIgnoreEpicEntries();
  const unignoreEntry = useUnignoreEpicEntry();
  const unlinkEntry = useUnlinkEpicEntry();
  const { data: jobs } = useJobsList();
  const runJob = useRunJob();

  const [selected, setSelected] = useState<string[]>([]);
  const selectedSet = useMemo(() => new Set(selected), [selected]);
  const [lastClickedKey, setLastClickedKey] = useState<string | null>(null);
  const [confirmTarget, setConfirmTarget] = useState<EpicEntry[] | null>(null);
  const [relinkTarget, setRelinkTarget] = useState<EpicEntry | null>(null);
  const [unlinkTarget, setUnlinkTarget] = useState<EpicEntry | null>(null);
  const [ignoreTarget, setIgnoreTarget] = useState<EpicEntry[] | null>(null);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(25);
  const [hideSynced, setHideSynced] = useSessionState("epicSync.hideSynced", true);
  const [ignoredOnly, setIgnoredOnly] = useSessionState("epicSync.ignoredOnly", false);

  const isImporting = jobs?.find((job) => job.id === EPIC_IMPORT_JOB_ID)?.run.status === "running";
  const connected = epicStatus?.connected ?? false;

  // Refresh the table when an Import finishes, so newly matched games show up without a reload.
  const wasImporting = useRef(false);
  useEffect(() => {
    if (wasImporting.current && !isImporting) {
      void queryClient.invalidateQueries({ queryKey: ["epic-entries"] });
    }
    wasImporting.current = isImporting;
  }, [isImporting, queryClient]);

  const sortFields: SortField<SyncSort>[] = [
    { field: "name", label: t("insights.epicSync.columnName") },
    { field: "platform", label: t("insights.epicSync.columnPlatform") },
    { field: "vgt_status", label: t("insights.epicSync.columnVgtStatus") },
  ];
  const sort = useListSort("epicSync.sortBy", sortFields, { field: "name", direction: "asc" });

  const rows = useMemo(
    () =>
      sortRows(
        entries ?? [],
        sort.sort,
        {
          name: rowName,
          platform: (entry) => entry.platformName ?? "",
          vgt_status: (entry) => t(STATUS_CHIP[entry.status].labelKey),
        },
        rowName
      ),
    [entries, sort.sort, t]
  );
  const header = (field: SyncSort) => (
    <SortHeaderCell
      field={field}
      sort={sort.sort}
      onSort={(next) => {
        sort.clickHeader(next);
        setPage(0);
      }}
    >
      {sortFields.find((option) => option.field === field)?.label}
    </SortHeaderCell>
  );

  // "Ignored only" takes precedence over "Hide synced" (which normally hides ignored
  // rows): only ignored rows show, paged normally.
  const displayedRows = useMemo(
    () =>
      ignoredOnly
        ? rows.filter((entry) => entry.status === "ignored")
        : hideSynced
          ? rows.filter((entry) => !isRowDone(entry))
          : rows,
    [rows, hideSynced, ignoredOnly]
  );
  const lastPage = Math.max(0, Math.ceil(displayedRows.length / rowsPerPage) - 1);
  const currentPage = Math.min(page, lastPage);
  const visibleRows = displayedRows.slice(
    currentPage * rowsPerPage,
    currentPage * rowsPerPage + rowsPerPage
  );

  // Selection works exactly like GOG Sync's: per page with the header checkbox, across pages
  // with "Select all N games", shift-click ranges over what's on screen.
  const allActionableKeys = useMemo(() => rows.filter(isRowActionable).map(rowKey), [rows]);
  const actionableRows = useMemo(() => rows.filter(isRowActionable), [rows]);
  const selectedRows = rows.filter(
    (entry) => selectedSet.has(rowKey(entry)) && isRowActionable(entry)
  );
  const allActionableSelected =
    allActionableKeys.length > 0 && selectedRows.length === allActionableKeys.length;
  const actionableCurrentPageRows = visibleRows.filter(isRowActionable);
  const selectedOnCurrentPage = actionableCurrentPageRows.filter((entry) =>
    selectedSet.has(rowKey(entry))
  );
  const currentPageFullySelected =
    actionableCurrentPageRows.length > 0 &&
    selectedOnCurrentPage.length === actionableCurrentPageRows.length;
  const showSelectAllNotice =
    currentPageFullySelected && allActionableKeys.length > actionableCurrentPageRows.length;
  const showNothingOnPageNotice =
    !allActionableSelected &&
    actionableCurrentPageRows.length === 0 &&
    allActionableKeys.length > 0;

  const handleRowCheckboxClick = (entry: EpicEntry, event: React.MouseEvent) => {
    const key = rowKey(entry);
    if (event.shiftKey && lastClickedKey) {
      const orderedKeys = actionableCurrentPageRows.map(rowKey);
      const anchorIndex = orderedKeys.indexOf(lastClickedKey);
      const targetIndex = orderedKeys.indexOf(key);
      if (anchorIndex !== -1 && targetIndex !== -1) {
        const [start, end] =
          anchorIndex < targetIndex ? [anchorIndex, targetIndex] : [targetIndex, anchorIndex];
        const rangeKeys = orderedKeys.slice(start, end + 1);
        const shouldSelect = !selectedSet.has(key);
        setSelected((prev) => {
          const withoutRange = prev.filter((k) => !rangeKeys.includes(k));
          return shouldSelect ? [...withoutRange, ...rangeKeys] : withoutRange;
        });
        setLastClickedKey(key);
        return;
      }
    }
    setSelected((prev) => (prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]));
    setLastClickedKey(key);
  };

  const toggleSelectAll = () => {
    if (allActionableSelected) {
      setSelected([]);
      return;
    }
    const pageKeys = actionableCurrentPageRows.map(rowKey);
    setSelected((prev) =>
      currentPageFullySelected
        ? prev.filter((k) => !pageKeys.includes(k))
        : [...new Set([...prev, ...pageKeys])]
    );
  };

  const handleRunImport = async () => {
    try {
      await runJob.mutateAsync(EPIC_IMPORT_JOB_ID);
    } catch (error) {
      console.error("Error running Epic import:", error);
      toast.error(t("insights.epicSync.importErrorToast"), TOAST_OPTIONS);
    }
  };

  const handleConfirmSync = async () => {
    if (!confirmTarget) return;
    try {
      const result = await syncEntries.mutateAsync(confirmTarget.map(rowKey));
      if (result.failed > 0) {
        toast.error(
          t("insights.epicSync.syncPartialErrorToast", { failed: result.failed }),
          TOAST_OPTIONS
        );
      } else {
        toast.success(
          t("insights.epicSync.syncSuccessToast", { count: result.synced }),
          TOAST_OPTIONS
        );
      }
      setSelected([]);
    } catch (error) {
      console.error("Error syncing Epic entries:", error);
      toast.error(t("insights.epicSync.syncErrorToast"), TOAST_OPTIONS);
    } finally {
      setConfirmTarget(null);
    }
  };

  const handleIgnore = async (entry: EpicEntry) => {
    try {
      await ignoreEntry.mutateAsync(entry.epicCatalogItemId);
    } catch (error) {
      console.error(`Error ignoring Epic game ${entry.epicCatalogItemId}:`, error);
      toast.error(t("insights.epicSync.ignoreErrorToast"), TOAST_OPTIONS);
    }
  };

  // An entry ignored before IGDB matched it comes back as No catalog match until the next Import.
  const handleUnignore = async (entry: EpicEntry) => {
    try {
      const updated = await unignoreEntry.mutateAsync(entry.epicCatalogItemId);
      if (updated.status === "no_match")
        toast.info(t("insights.epicSync.unignoreNoMatchToast"), TOAST_OPTIONS);
    } catch (error) {
      console.error(`Error un-ignoring Epic game ${entry.epicCatalogItemId}:`, error);
      toast.error(t("insights.epicSync.unignoreErrorToast"), TOAST_OPTIONS);
    }
  };

  const handleConfirmBulkIgnore = async () => {
    if (!ignoreTarget) return;
    try {
      const result = await ignoreEntries.mutateAsync(ignoreTarget.map(rowKey));
      if (result.failed > 0) {
        toast.error(
          t("insights.epicSync.ignorePartialErrorToast", { failed: result.failed }),
          TOAST_OPTIONS
        );
      } else {
        toast.success(
          t("insights.epicSync.ignoreSuccessToast", { count: result.ignored }),
          TOAST_OPTIONS
        );
      }
      setSelected([]);
    } catch (error) {
      console.error("Error ignoring Epic entries:", error);
      toast.error(t("insights.epicSync.ignoreBulkErrorToast"), TOAST_OPTIONS);
    } finally {
      setIgnoreTarget(null);
    }
  };

  const handleConfirmUnlink = async () => {
    if (!unlinkTarget) return;
    try {
      await unlinkEntry.mutateAsync(unlinkTarget.epicCatalogItemId);
      toast.success(t("insights.epicSync.unlinkSuccessToast"), TOAST_OPTIONS);
    } catch (error) {
      console.error(`Error unlinking Epic game ${unlinkTarget.epicCatalogItemId}:`, error);
      toast.error(t("insights.epicSync.unlinkErrorToast"), TOAST_OPTIONS);
    } finally {
      setUnlinkTarget(null);
    }
  };

  const handleAddAsCustomGame = async (entry: EpicEntry) => {
    try {
      const details = await getEpicStoreDetails(entry.epicCatalogItemId);
      navigate("/games/add", {
        state: {
          epicPrefill: {
            epicCatalogItemId: entry.epicCatalogItemId,
            name: details.name,
            coverUrl: details.coverUrl ?? undefined,
            summary: details.summary ?? undefined,
          },
        },
      });
    } catch (error) {
      console.error(`Error fetching Epic details for ${entry.epicCatalogItemId}:`, error);
      toast.error(t("insights.epicSync.storeDetailsErrorToast"), TOAST_OPTIONS);
    }
  };

  const confirmDescription = (() => {
    if (!confirmTarget) return "";
    if (confirmTarget.length === 1)
      return t("insights.epicSync.confirmAddDescription", { name: rowName(confirmTarget[0]) });
    return t("insights.epicSync.confirmBulkDescription", { count: confirmTarget.length });
  })();

  const renderActions = (entry: EpicEntry) => (
    <Stack direction="row" spacing={0.5} sx={{ justifyContent: "flex-end" }}>
      {isRowActionable(entry) && (
        <Tooltip title={t("insights.epicSync.syncButton")}>
          <IconButton size="small" onClick={() => setConfirmTarget([entry])}>
            <SyncIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      )}
      {entry.status === "no_match" && (
        <Tooltip title={t("insights.epicSync.addCustomButton")}>
          <IconButton size="small" onClick={() => void handleAddAsCustomGame(entry)}>
            <AddIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      )}
      <Tooltip title={t("insights.epicSync.relinkButton")}>
        <IconButton size="small" onClick={() => setRelinkTarget(entry)}>
          <LinkIcon fontSize="small" />
        </IconButton>
      </Tooltip>
      {entry.gameId !== null && (
        <Tooltip title={t("insights.epicSync.unlinkButton")}>
          <IconButton size="small" onClick={() => setUnlinkTarget(entry)}>
            <LinkOffIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      )}
      {entry.status === "ignored" ? (
        <Tooltip title={t("insights.epicSync.unignoreButton")}>
          <IconButton size="small" onClick={() => void handleUnignore(entry)}>
            <RestoreIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      ) : (
        <Tooltip title={t("insights.epicSync.ignoreButton")}>
          <IconButton size="small" onClick={() => void handleIgnore(entry)}>
            <BlockIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      )}
    </Stack>
  );

  const renderRow = (entry: EpicEntry) => {
    const key = rowKey(entry);
    const chip = STATUS_CHIP[entry.status];
    const cover = entry.gameCoverUrl
      ? resolveImageUrl(entry.gameCoverUrl, "t_cover_small")
      : entry.epicCoverUrl;
    return (
      <TableRow key={key} hover selected={selectedSet.has(key)}>
        <TableCell padding="checkbox">
          <Checkbox
            checked={selectedSet.has(key)}
            onClick={(event) => handleRowCheckboxClick(entry, event)}
            onChange={() => {}}
            disabled={!isRowActionable(entry)}
            slotProps={{ input: { "aria-label": rowName(entry) } }}
          />
        </TableCell>
        <TableCell>
          <Avatar
            slotProps={{ img: { loading: "lazy" } }}
            variant="rounded"
            src={cover ?? undefined}
            sx={{ width: 32, height: 44 }}
          >
            {entry.epicName.charAt(0)}
          </Avatar>
        </TableCell>
        <TableCell>
          {entry.gameSlug ? (
            <Link to={`/game/${entry.gameSlug}`}>{entry.gameName}</Link>
          ) : (
            entry.epicName
          )}
        </TableCell>
        {/* Where Sync puts the copy: the Android, iOS or Mac row Epic's library says, else PC. */}
        <TableCell>{entry.platformName}</TableCell>
        <TableCell>
          <Chip size="small" color={chip.color} label={t(chip.labelKey)} />
        </TableCell>
        <TableCell align="right">{renderActions(entry)}</TableCell>
      </TableRow>
    );
  };

  const emptyMessage = !connected ? (
    <Trans
      i18nKey="insights.epicSync.notConnectedState"
      components={{ 1: <Link to="/settings/integrations" /> }}
    />
  ) : (
    t("insights.epicSync.emptyState")
  );

  return (
    <SettingsFrame
      description={t("insights.epicSync.description")}
      toolbarEnd={
        <ToolbarButton
          primary
          icon={<PlayArrowIcon />}
          label={
            isImporting
              ? t("insights.epicSync.importRunning")
              : t("insights.epicSync.runImportButton")
          }
          onClick={() => void handleRunImport()}
          disabled={isImporting || !connected}
        />
      }
    >
      <Paper sx={{ width: "100%", overflow: "hidden", borderRadius: 2 }}>
        <Toolbar
          sx={{
            pl: 2,
            pr: 1,
            flexWrap: "wrap",
            ...(selected.length > 0 && {
              bgcolor: alpha(theme.palette.primary.main, theme.palette.action.activatedOpacity),
            }),
          }}
        >
          <Typography
            sx={{ flex: { xs: "1 1 auto", sm: "0 0 auto" } }}
            color="inherit"
            variant={selected.length > 0 ? "subtitle1" : "h6"}
          >
            {selected.length > 0
              ? t("insights.epicSync.selectedCount", { count: selected.length })
              : t("insights.epicSync.tableHeading")}
          </Typography>
          <Box
            sx={{
              flex: "1 1 auto",
              order: { xs: 1, sm: 0 },
              flexBasis: { xs: "100%", sm: "auto" },
              pb: { xs: 1, sm: 0 },
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "center",
              columnGap: 0.5,
              px: 1,
              textAlign: "center",
            }}
          >
            {allActionableSelected &&
            allActionableKeys.length > actionableCurrentPageRows.length ? (
              <>
                <Typography variant="body2">
                  {t("insights.epicSync.allSelectedNotice", { count: allActionableKeys.length })}
                </Typography>
                <Button size="small" onClick={() => setSelected([])}>
                  {t("insights.epicSync.clearSelectionButton")}
                </Button>
              </>
            ) : showSelectAllNotice || showNothingOnPageNotice ? (
              <>
                <Typography variant="body2">
                  {showSelectAllNotice
                    ? t("insights.epicSync.pageSelectedNotice", {
                        count: actionableCurrentPageRows.length,
                      })
                    : t("insights.epicSync.nothingOnPageNotice")}
                </Typography>
                <Button size="small" onClick={() => setSelected(allActionableKeys)}>
                  {t("insights.epicSync.selectAllAcrossPagesButton", {
                    count: allActionableKeys.length,
                  })}
                </Button>
              </>
            ) : null}
          </Box>
          {selected.length > 0 ? (
            <Stack direction="row" spacing={1} sx={{ flexShrink: 0 }}>
              <Button
                startIcon={<BlockIcon />}
                onClick={() => setIgnoreTarget(selectedRows)}
                disabled={selectedRows.length === 0 || ignoreEntries.isPending}
              >
                {t("insights.epicSync.ignoreSelectedButton")}
              </Button>
              <Button
                startIcon={<SyncIcon />}
                onClick={() => setConfirmTarget(selectedRows)}
                disabled={selectedRows.length === 0 || syncEntries.isPending}
              >
                {t("insights.epicSync.syncSelectedButton")}
              </Button>
            </Stack>
          ) : (
            <Stack direction="row" spacing={0.5} sx={{ flexShrink: 0, alignItems: "center" }}>
              <Tooltip title={t("insights.epicSync.hideSyncedTooltip")} describeChild>
                <FormControlLabel
                  control={
                    <Switch
                      checked={hideSynced}
                      onChange={(event) => {
                        setHideSynced(event.target.checked);
                        setPage(0);
                      }}
                    />
                  }
                  label={t("insights.epicSync.hideSyncedLabel")}
                  sx={{ flexShrink: 0, mr: 0 }}
                />
              </Tooltip>
              <FormControlLabel
                control={
                  <Checkbox
                    checked={ignoredOnly}
                    onChange={(event) => {
                      setIgnoredOnly(event.target.checked);
                      setPage(0);
                    }}
                  />
                }
                label={t("insights.epicSync.ignoredOnlyLabel")}
                sx={{ flexShrink: 0, mr: 0 }}
              />
            </Stack>
          )}
          <Button
            startIcon={<SyncIcon />}
            onClick={() => setConfirmTarget(actionableRows)}
            disabled={actionableRows.length === 0 || syncEntries.isPending}
            sx={{ flexShrink: 0 }}
          >
            {t("insights.epicSync.syncAllButton")}
          </Button>
        </Toolbar>

        {rows.length === 0 ? (
          <Box sx={{ p: 3, textAlign: "center", color: "text.secondary" }}>{emptyMessage}</Box>
        ) : displayedRows.length === 0 ? (
          <Box sx={{ p: 3, textAlign: "center", color: "text.secondary" }}>
            {ignoredOnly
              ? t("insights.epicSync.ignoredEmptyState")
              : t("insights.epicSync.allSyncedState")}
          </Box>
        ) : (
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell padding="checkbox">
                    {/* Same span-wrapped header checkbox as Steam and GOG Sync. */}
                    <Tooltip title={t("insights.epicSync.selectAllTooltip")}>
                      <span>
                        <Checkbox
                          indeterminate={
                            selectedOnCurrentPage.length > 0 && !currentPageFullySelected
                          }
                          checked={currentPageFullySelected}
                          onChange={toggleSelectAll}
                          disabled={actionableCurrentPageRows.length === 0}
                          sx={{ padding: 0 }}
                        />
                      </span>
                    </Tooltip>
                  </TableCell>
                  <TableCell />
                  {header("name")}
                  {header("platform")}
                  {header("vgt_status")}
                  <TableCell align="right">{t("insights.epicSync.columnActions")}</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>{visibleRows.map(renderRow)}</TableBody>
            </Table>
          </TableContainer>
        )}
        <TablePagination
          component="div"
          count={displayedRows.length}
          page={currentPage}
          onPageChange={(_event, newPage) => setPage(newPage)}
          rowsPerPage={rowsPerPage}
          onRowsPerPageChange={(event) => {
            setRowsPerPage(parseInt(event.target.value, 10));
            setPage(0);
          }}
          rowsPerPageOptions={[10, 25, 50]}
        />
      </Paper>

      <ConfirmDialog
        open={confirmTarget !== null}
        title={
          confirmTarget && confirmTarget.length === 1
            ? t("insights.epicSync.confirmSingleTitle", { name: rowName(confirmTarget[0]) })
            : t("insights.epicSync.confirmBulkTitle", { count: confirmTarget?.length ?? 0 })
        }
        description={confirmDescription}
        confirmLabel={t("insights.epicSync.syncButton")}
        busy={syncEntries.isPending}
        onClose={() => setConfirmTarget(null)}
        onConfirm={() => void handleConfirmSync()}
      />

      <ConfirmDialog
        open={ignoreTarget !== null}
        title={t("insights.epicSync.ignoreConfirmTitle", { count: ignoreTarget?.length ?? 0 })}
        description={t("insights.epicSync.ignoreConfirmDescription")}
        confirmLabel={t("insights.epicSync.ignoreButton")}
        busy={ignoreEntries.isPending}
        onClose={() => setIgnoreTarget(null)}
        onConfirm={() => void handleConfirmBulkIgnore()}
      />

      <RelinkEpicEntryDialog target={relinkTarget} onClose={() => setRelinkTarget(null)} />

      <ConfirmDialog
        open={unlinkTarget !== null}
        title={
          unlinkTarget
            ? t("insights.epicSync.unlinkConfirmTitle", { name: unlinkTarget.gameName })
            : ""
        }
        description={
          unlinkTarget
            ? t("insights.epicSync.unlinkConfirmDescription", { name: unlinkTarget.gameName })
            : ""
        }
        confirmLabel={t("insights.epicSync.unlinkButton")}
        confirmDisabled={unlinkEntry.isPending}
        onClose={() => setUnlinkTarget(null)}
        onConfirm={() => void handleConfirmUnlink()}
      />
    </SettingsFrame>
  );
};

export default EpicSyncPage;
