import { useState } from "react";
import AddIcon from "@mui/icons-material/Add";
import ChevronRightIcon from "@mui/icons-material/ChevronRight";
import Box from "@mui/material/Box";
import ButtonBase from "@mui/material/ButtonBase";
import Chip from "@mui/material/Chip";
import Switch from "@mui/material/Switch";
import Typography from "@mui/material/Typography";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { toast } from "react-toastify";
import type { Connector, ConnectorInput } from "../api/types";
import { useConnectors, useCreateConnector, useSetConnectorEnabled } from "../hooks/useConnectors";
import { formatRelativeTime } from "../utils/relativeTime";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import ConnectorDialog from "./ConnectorDialog";
import { withLab } from "./LabGate";
import { ToolbarButton } from "./Page";
import SettingsFrame from "./SettingsFrame";
import { SettingRow, SettingsColumn, SettingsGroup } from "./SettingsLayout";

export const connectorPath = (connector: Pick<Connector, "id">) =>
  `/settings/connectors/${connector.id}`;

// One connector as a compact row: an enabled one opens its page; a disabled one is greyed out and
// goes nowhere, only its switch works (turn it on to open it).
const ConnectorRow = ({ connector }: { connector: Connector }) => {
  const { t, i18n } = useTranslation();
  const setEnabled = useSetConnectorEnabled();
  const builtIn = connector.kind === "nx_remote_launcher";
  const summary = [
    connector.lastSyncAt
      ? t("connectors.list.lastSync", {
          when: formatRelativeTime(connector.lastSyncAt, i18n.language),
        })
      : t("connectors.neverSynced"),
    t("connectors.list.games", { count: connector.presentCount }),
    connector.kind === "csv"
      ? null
      : t("connectors.list.devices", { count: connector.devices.length }),
  ]
    .filter(Boolean)
    .join(" · ");

  const body = (
    <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, minWidth: 0, flex: 1 }}>
      <Box sx={{ minWidth: 0, flex: 1 }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1, flexWrap: "wrap" }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
            {connector.name}
          </Typography>
          <Chip
            size="small"
            variant="outlined"
            label={t(`connectors.kinds.${connector.kind}.name`)}
          />
          {builtIn ? <Chip size="small" label={t("connectors.builtIn")} /> : null}
          {connector.enabled ? null : <Chip size="small" label={t("connectors.list.off")} />}
        </Box>
        <Typography variant="body2" color="text.secondary">
          {summary}
        </Typography>
      </Box>
      {connector.enabled ? <ChevronRightIcon sx={{ color: "text.secondary" }} /> : null}
    </Box>
  );

  return (
    <Box
      sx={{
        display: "flex",
        alignItems: "center",
        gap: 1,
        pr: { xs: 1, sm: 1.5 },
        opacity: connector.enabled ? 1 : 0.6,
      }}
    >
      {connector.enabled ? (
        <ButtonBase
          component={Link}
          to={connectorPath(connector)}
          sx={{
            flex: 1,
            minWidth: 0,
            justifyContent: "flex-start",
            textAlign: "left",
            px: { xs: 2, sm: 2.5 },
            py: 1.5,
          }}
        >
          {body}
        </ButtonBase>
      ) : (
        <Box sx={{ flex: 1, minWidth: 0, px: { xs: 2, sm: 2.5 }, py: 1.5 }}>{body}</Box>
      )}
      <Switch
        checked={connector.enabled}
        disabled={setEnabled.isPending}
        onChange={(event) =>
          setEnabled.mutate(
            { id: connector.id, enabled: event.target.checked },
            { onError: () => toast.error(t("connectors.list.toggleError"), TOAST_OPTIONS) }
          )
        }
        slotProps={{
          input: { "aria-label": t("connectors.list.toggleAria", { name: connector.name }) },
        }}
      />
    </Box>
  );
};

// Settings → Connectors (Connectors lab): a short list of connectors, each opening its own page,
// with Add a connector above it.
const ConnectorsSettingsPage = () => {
  const { t } = useTranslation();
  const { data: connectors = [], isLoading } = useConnectors();
  const create = useCreateConnector();
  const [adding, setAdding] = useState(false);

  const add = (input: ConnectorInput) =>
    create.mutate(input, {
      // Every connector starts off: it lands in the list, to be turned on when it's wanted.
      onSuccess: (connector) => {
        setAdding(false);
        toast.success(t("connectors.list.added", { name: connector.name }), TOAST_OPTIONS);
      },
      onError: () => toast.error(t("connectors.saveError"), TOAST_OPTIONS),
    });

  return (
    <SettingsFrame description={t("settings.connectors.description")}>
      <SettingsColumn>
        <SettingsGroup
          title={t("connectors.heading")}
          lead={t("connectors.description")}
          aside={
            <Box sx={{ ml: "auto" }}>
              <ToolbarButton
                primary
                icon={<AddIcon />}
                label={t("connectors.add")}
                onClick={() => setAdding(true)}
              />
            </Box>
          }
        >
          {connectors.map((connector) => (
            <ConnectorRow key={connector.id} connector={connector} />
          ))}
          {!isLoading && connectors.length === 0 ? (
            <SettingRow stacked>
              <Typography variant="body2" color="text.secondary">
                {t("connectors.list.empty")}
              </Typography>
            </SettingRow>
          ) : null}
        </SettingsGroup>
      </SettingsColumn>
      {adding ? (
        <ConnectorDialog saving={create.isPending} onClose={() => setAdding(false)} onSave={add} />
      ) : null}
    </SettingsFrame>
  );
};

export default withLab("connectors", ConnectorsSettingsPage);
