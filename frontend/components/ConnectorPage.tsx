import { useMemo, useState } from "react";
import ContentCopyIcon from "@mui/icons-material/ContentCopy";
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutlineOutlined";
import EditOutlinedIcon from "@mui/icons-material/EditOutlined";
import LinkOffIcon from "@mui/icons-material/LinkOff";
import PowerSettingsNewIcon from "@mui/icons-material/PowerSettingsNew";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import TablePagination from "@mui/material/TablePagination";
import TextField from "@mui/material/TextField";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { toast } from "react-toastify";
import type { Connector, ConnectorInput } from "../api/types";
import {
  useConnectorGames,
  useConnectors,
  useDeleteConnector,
  useImportConnectorGames,
  useRevokeConnectorDevice,
  useSetConnectorEnabled,
  useUpdateConnector,
} from "../hooks/useConnectors";
import { useJobStatus } from "../hooks/useIgdbImport";
import { usePlatforms } from "../hooks/usePlatforms";
import { gamesFromCsv } from "../utils/csv";
import { gameIdentifier } from "../utils/identifiers";
import { formatRelativeTime } from "../utils/relativeTime";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import ConfirmDialog from "./ConfirmDialog";
import ConnectorDialog from "./ConnectorDialog";
import { FORMAT_OPTIONS } from "./GameFilterDialog";
import { JobCard } from "./JobsSection";
import { withLab } from "./LabGate";
import { ToolbarButton } from "./Page";
import SettingsFrame from "./SettingsFrame";
import { SettingRow, SettingsColumn, SettingsGroup } from "./SettingsLayout";

const NINTENDO_TITLEDB_JOB_ID = "nintendo_titledb";
const GAMES_PER_PAGE = 25;

const codeBlockSx = {
  m: 0,
  p: 1.5,
  borderRadius: 1.5,
  bgcolor: "action.hover",
  fontSize: 12.5,
  overflowX: "auto",
  whiteSpace: "pre",
} as const;

const connectsByDevice = (connector: Connector) => connector.kind !== "csv";

// Overview: where devices talk to it, the defaults its copies get, and its last sync.
const OverviewSection = ({ connector }: { connector: Connector }) => {
  const { t, i18n } = useTranslation();
  const { data: platforms = [] } = usePlatforms();
  const address = `${window.location.origin}/api/connect/${connector.slug}`;
  const platform = platforms.find((entry) => entry.id === connector.platformId);
  const format = FORMAT_OPTIONS.find((option) => option.value === connector.mediaFormat)?.label;
  const notSet = t("connectors.page.notSet");
  const result = connector.lastSyncResult;

  const copyAddress = async () => {
    try {
      await navigator.clipboard.writeText(address);
      toast.success(t("connectors.page.addressCopied"), TOAST_OPTIONS);
    } catch {
      toast.error(t("connectors.page.copyError"), TOAST_OPTIONS);
    }
  };

  return (
    <SettingsGroup title={t("connectors.page.overview")}>
      {connectsByDevice(connector) ? (
        <SettingRow
          name={t("connectors.dialog.slug")}
          description={t("connectors.page.addressHelp")}
        >
          <Box sx={{ display: "flex", alignItems: "center", gap: 0.5, minWidth: 0 }}>
            <Typography variant="body2" sx={{ wordBreak: "break-all", fontFamily: "monospace" }}>
              {address}
            </Typography>
            <Tooltip title={t("connectors.page.copyAddress")}>
              <IconButton size="small" onClick={() => void copyAddress()}>
                <ContentCopyIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>
        </SettingRow>
      ) : null}
      <SettingRow name={t("connectors.dialog.platform")}>
        <Typography variant="body2">{platform?.name ?? notSet}</Typography>
      </SettingRow>
      <SettingRow name={t("connectors.dialog.format")}>
        <Typography variant="body2">
          {[format, connector.mediaFormat === "digital" ? connector.digitalStorefront : null]
            .filter(Boolean)
            .join(" · ") || notSet}
        </Typography>
      </SettingRow>
      <SettingRow name={t("connectors.page.addsTo")}>
        <Typography variant="body2">
          {connector.wishlist ? t("connectors.page.wishlist") : t("connectors.page.owned")}
        </Typography>
      </SettingRow>
      <SettingRow name={t("connectors.dialog.absentMode")}>
        <Typography variant="body2">
          {t(`connectors.absentModes.${connector.absentMode}`)}
        </Typography>
      </SettingRow>
      <SettingRow name={t("connectors.page.lastSync")}>
        <Typography variant="body2">
          {connector.lastSyncAt && result
            ? t("connectors.page.lastSyncResult", {
                when: formatRelativeTime(connector.lastSyncAt, i18n.language),
                added: result.added,
                existing: result.existing,
                absent: result.absent,
              })
            : t("connectors.neverSynced")}
        </Typography>
      </SettingRow>
    </SettingsGroup>
  );
};

// Devices: the paired ones (unpair any), and a way in for a code typed off a device's screen.
const DevicesSection = ({ connector }: { connector: Connector }) => {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const revoke = useRevokeConnectorDevice();
  const [code, setCode] = useState("");
  const formatDate = (value: string) =>
    new Intl.DateTimeFormat(i18n.language, { dateStyle: "medium", timeStyle: "short" }).format(
      new Date(value)
    );

  return (
    <SettingsGroup title={t("connectors.page.devices")}>
      {connector.devices.length === 0 ? (
        <SettingRow stacked>
          <Typography variant="body2" color="text.secondary">
            {t("connectors.noDevices")}
          </Typography>
        </SettingRow>
      ) : (
        connector.devices.map((device) => (
          <SettingRow
            key={device.id}
            name={device.name}
            description={
              device.lastSeenAt
                ? t("connectors.deviceLastSeen", { date: formatDate(device.lastSeenAt) })
                : t("connectors.deviceNeverSeen")
            }
          >
            <Box>
              <Button
                size="small"
                color="error"
                startIcon={<LinkOffIcon />}
                onClick={() =>
                  revoke.mutate(
                    { connectorId: connector.id, deviceId: device.id },
                    { onError: () => toast.error(t("connectors.revokeError"), TOAST_OPTIONS) }
                  )
                }
              >
                {t("connectors.revoke")}
              </Button>
            </Box>
          </SettingRow>
        ))
      )}
      <SettingRow
        name={t("connectors.page.approveCode")}
        description={t("connectors.approve.codeHelp")}
      >
        <Box sx={{ display: "flex", gap: 1, alignItems: "center" }}>
          <TextField
            size="small"
            label={t("connectors.approve.codeLabel")}
            value={code}
            onChange={(event) => setCode(event.target.value.toUpperCase())}
            slotProps={{ htmlInput: { maxLength: 9 } }}
            sx={{ flex: 1 }}
          />
          <Button
            variant="outlined"
            disabled={code.trim().length === 0}
            onClick={() => navigate(`/connectors/approve?code=${encodeURIComponent(code.trim())}`)}
          >
            {t("connectors.approve.check")}
          </Button>
        </Box>
      </SettingRow>
    </SettingsGroup>
  );
};

type GamesFilter = "all" | "present" | "absent";

// Games: what it reported, each with the library game it became; paged, filterable by whether
// it's still reported.
const GamesSection = ({ connector }: { connector: Connector }) => {
  const { t } = useTranslation();
  const { data: games = [], isLoading } = useConnectorGames(connector.id);
  const [filter, setFilter] = useState<GamesFilter>("all");
  const [page, setPage] = useState(0);
  const shown = useMemo(
    () => games.filter((game) => filter === "all" || (filter === "present") === game.present),
    [games, filter]
  );
  const lastPage = Math.max(0, Math.ceil(shown.length / GAMES_PER_PAGE) - 1);
  const current = Math.min(page, lastPage);
  const visible = shown.slice(current * GAMES_PER_PAGE, (current + 1) * GAMES_PER_PAGE);

  return (
    <SettingsGroup
      title={t("connectors.page.games")}
      aside={
        <ToggleButtonGroup
          size="small"
          exclusive
          value={filter}
          onChange={(_event, next: GamesFilter | null) => {
            if (next) {
              setFilter(next);
              setPage(0);
            }
          }}
          sx={{ ml: "auto" }}
        >
          <ToggleButton value="all">
            {t("connectors.page.filterAll", { count: games.length })}
          </ToggleButton>
          <ToggleButton value="present">{t("connectors.page.filterPresent")}</ToggleButton>
          <ToggleButton value="absent">{t("connectors.page.filterAbsent")}</ToggleButton>
        </ToggleButtonGroup>
      }
    >
      {!isLoading && shown.length === 0 ? (
        <SettingRow stacked>
          <Typography variant="body2" color="text.secondary">
            {games.length === 0 ? t("connectors.page.noGames") : t("connectors.page.noGamesHere")}
          </Typography>
        </SettingRow>
      ) : (
        visible.map((game) => (
          <SettingRow
            key={game.externalId}
            name={
              game.gameUuid ? (
                <Link
                  to={`/game/${gameIdentifier({ slug: game.gameSlug, uuid: game.gameUuid, name: game.gameName ?? game.name })}`}
                >
                  {game.gameName ?? game.name}
                </Link>
              ) : (
                game.name
              )
            }
            description={game.gameUuid ? null : t("connectors.page.notInLibrary")}
          >
            <Box>
              <Chip
                size="small"
                color={game.present ? "success" : "default"}
                variant={game.present ? "filled" : "outlined"}
                label={
                  game.present
                    ? t("connectors.page.reported")
                    : t("connectors.page.noLongerReported")
                }
              />
            </Box>
          </SettingRow>
        ))
      )}
      {shown.length > GAMES_PER_PAGE ? (
        <TablePagination
          component="div"
          count={shown.length}
          page={current}
          onPageChange={(_event, next) => setPage(next)}
          rowsPerPage={GAMES_PER_PAGE}
          rowsPerPageOptions={[GAMES_PER_PAGE]}
        />
      ) : null}
    </SettingsGroup>
  );
};

// How a device talks to it, with its own address filled in; collapsed until asked for.
const HowToConnectSection = ({ connector }: { connector: Connector }) => {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const base = `${window.location.origin}/api/connect/${connector.slug}`;
  const nx = connector.kind === "nx_remote_launcher";
  const exampleGames = nx
    ? `[{ "id": "0100EA6014BB8000" }, { "id": "01004EA00DF70000" }]`
    : `[{ "id": "hades", "name": "Hades" }, { "id": "1145360", "name": "Hades II", "igdbId": 270484, "players": 1 }]`;
  return (
    <SettingsGroup
      title={t("connectors.page.howToConnect")}
      aside={
        <Button size="small" onClick={() => setOpen((shown) => !shown)} sx={{ ml: "auto" }}>
          {open ? t("connectors.help.hide") : t("connectors.help.show")}
        </Button>
      }
    >
      {open ? (
        <SettingRow stacked>
          <Stack spacing={1.25}>
            <Typography variant="body2" color="text.secondary">
              {t("connectors.help.pair")}
            </Typography>
            <Box component="pre" sx={codeBlockSx}>
              {`POST ${base}/pair\n{ "deviceName": "My device" }\n→ { "code": "ABCD-EF23", "pollToken": "…", "approveUrl": "…" }\n\nPOST ${base}/pair/poll\n{ "pollToken": "…" }\n→ { "status": "pending" | "approved" | "expired", "token": "…" }`}
            </Box>
            <Typography variant="body2" color="text.secondary">
              {nx ? t("connectors.help.syncNx") : t("connectors.help.sync")}
            </Typography>
            <Box component="pre" sx={codeBlockSx}>
              {`POST ${base}/sync\nAuthorization: Bearer <token>\n{ "complete": true, "games": ${exampleGames} }\n→ { "added": 1, "existing": 1, "absent": 0, "unknown": [] }`}
            </Box>
            <Typography variant="body2" color="text.secondary">
              {t("connectors.help.complete")}
            </Typography>
          </Stack>
        </SettingRow>
      ) : (
        <SettingRow stacked>
          <Typography variant="body2" color="text.secondary">
            {t("connectors.page.howToConnectCollapsed")}
          </Typography>
        </SettingRow>
      )}
    </SettingsGroup>
  );
};

// Nintendo Switch: the title list it names title IDs with. Never downloaded on its own: the job's
// Run now does it, the first time too, and it can be put on a schedule here.
const TitleListSection = ({ connector }: { connector: Connector }) => {
  const { t } = useTranslation();
  const { data: job } = useJobStatus(NINTENDO_TITLEDB_JOB_ID);
  return (
    <Box>
      <Alert severity={connector.titleListReady ? "success" : "info"} sx={{ mb: 1.5 }}>
        {connector.titleListReady
          ? t("connectors.page.titleListReady")
          : t("connectors.page.titleListMissing")}
      </Alert>
      {job ? <JobCard job={job} /> : null}
    </Box>
  );
};

// CSV: pick a file; its games are added with the connector's defaults (nothing is removed).
const CsvSection = ({ connector }: { connector: Connector }) => {
  const { t } = useTranslation();
  const importGames = useImportConnectorGames();
  const pick = async (file: File | undefined) => {
    if (!file) return;
    const games = gamesFromCsv(await file.text());
    if (!games.length) {
      toast.error(t("connectors.csv.empty"), TOAST_OPTIONS);
      return;
    }
    importGames.mutate(
      { id: connector.id, games },
      {
        onSuccess: (result) =>
          toast.success(
            t("connectors.csv.done", { added: result.added, existing: result.existing }),
            TOAST_OPTIONS
          ),
        onError: () => toast.error(t("connectors.csv.error"), TOAST_OPTIONS),
      }
    );
  };
  return (
    <SettingsGroup title={t("connectors.page.csv")}>
      <SettingRow description={t("connectors.csv.format")}>
        <Box>
          <Button
            component="label"
            variant="outlined"
            startIcon={<UploadFileIcon />}
            disabled={importGames.isPending}
          >
            {t("connectors.csv.pick")}
            <input
              hidden
              type="file"
              accept=".csv,text/csv"
              onChange={(event) => {
                void pick(event.target.files?.[0]);
                event.target.value = "";
              }}
            />
          </Button>
        </Box>
      </SettingRow>
    </SettingsGroup>
  );
};

// Settings → Connectors → a connector: everything about one connector in one place. Only for an
// enabled one; a disabled or unknown connector sends you back to the list.
const ConnectorPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { connectorId } = useParams();
  const { data: connectors, isLoading } = useConnectors();
  const update = useUpdateConnector();
  const remove = useDeleteConnector();
  const setEnabled = useSetConnectorEnabled();
  const [editing, setEditing] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const connector = connectors?.find((entry) => String(entry.id) === connectorId);

  if (isLoading) return null;
  if (!connector || !connector.enabled) return <Navigate to="/settings/connectors" replace />;
  const builtIn = connector.kind === "nx_remote_launcher";

  const save = (input: ConnectorInput) =>
    update.mutate(
      { id: connector.id, input },
      {
        onSuccess: () => setEditing(false),
        onError: () => toast.error(t("connectors.saveError"), TOAST_OPTIONS),
      }
    );

  const turnOff = () =>
    setEnabled.mutate(
      { id: connector.id, enabled: false },
      {
        onSuccess: () => {
          toast.success(t("connectors.page.turnedOff", { name: connector.name }), TOAST_OPTIONS);
          navigate("/settings/connectors");
        },
        onError: () => toast.error(t("connectors.list.toggleError"), TOAST_OPTIONS),
      }
    );

  return (
    <SettingsFrame
      description={
        <Box sx={{ display: "flex", alignItems: "center", gap: 1, flexWrap: "wrap" }}>
          <Typography variant="h5" component="h1" sx={{ color: "text.primary", fontSize: 22 }}>
            {connector.name}
          </Typography>
          <Chip
            size="small"
            variant="outlined"
            label={t(`connectors.kinds.${connector.kind}.name`)}
          />
          {builtIn ? <Chip size="small" label={t("connectors.builtIn")} /> : null}
        </Box>
      }
      toolbarEnd={
        <>
          <ToolbarButton
            icon={<EditOutlinedIcon />}
            label={t("connectors.page.edit")}
            onClick={() => setEditing(true)}
          />
          <ToolbarButton
            icon={<PowerSettingsNewIcon />}
            label={t("connectors.page.turnOff")}
            onClick={turnOff}
            disabled={setEnabled.isPending}
          />
          {builtIn ? null : (
            <ToolbarButton
              danger
              icon={<DeleteOutlineIcon />}
              label={t("common.delete")}
              onClick={() => setDeleting(true)}
            />
          )}
        </>
      }
    >
      <SettingsColumn>
        <OverviewSection connector={connector} />
        {connector.kind === "nx_remote_launcher" ? (
          <SettingsGroup
            title={t("connectors.page.titleList")}
            lead={t("connectors.page.titleListHelp")}
          >
            <SettingRow stacked>
              <TitleListSection connector={connector} />
            </SettingRow>
          </SettingsGroup>
        ) : null}
        {connector.kind === "csv" ? <CsvSection connector={connector} /> : null}
        {connectsByDevice(connector) ? <DevicesSection connector={connector} /> : null}
        <GamesSection connector={connector} />
        {connectsByDevice(connector) ? <HowToConnectSection connector={connector} /> : null}
      </SettingsColumn>

      {editing ? (
        <ConnectorDialog
          connector={connector}
          saving={update.isPending}
          onClose={() => setEditing(false)}
          onSave={save}
        />
      ) : null}
      <ConfirmDialog
        open={deleting}
        title={t("connectors.deleteTitle", { name: connector.name })}
        description={t("connectors.deleteDescription")}
        confirmLabel={t("common.delete")}
        confirmColor="error"
        busy={remove.isPending}
        onClose={() => setDeleting(false)}
        onConfirm={() =>
          remove.mutate(connector.id, {
            onSuccess: () => navigate("/settings/connectors"),
            onError: () => toast.error(t("connectors.deleteError"), TOAST_OPTIONS),
          })
        }
      />
    </SettingsFrame>
  );
};

export default withLab("connectors", ConnectorPage);
