import { useRef, useState } from "react";
import { isAxiosError } from "axios";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import LoginIcon from "@mui/icons-material/Login";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { Trans, useTranslation } from "react-i18next";
import { Link as RouterLink } from "react-router-dom";
import { toast } from "react-toastify";
import {
  useConnectEpic,
  useDisconnectEpic,
  useEpicStatus,
  useResetEpicImport,
} from "../hooks/useIntegrations";
import EpicIcon from "../icons/EpicIcon";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import ConfirmDialog from "./ConfirmDialog";
import { SettingRow, SettingsGroup } from "./SettingsLayout";

const POPUP_FEATURES = "popup,width=520,height=760";

// Like GOG, Epic only sends its sign-in back to the Epic launcher's own page, never to VGT.
// That page shows a small JSON document with an authorizationCode: the user copies it all and
// pastes it here. A paste with the code in it connects straight away and closes the popup.
const hasCode = (value: string) => /"authorizationCode"\s*:\s*"[^"]+"/.test(value);

const EpicConnectSection = () => {
  const { t } = useTranslation();
  const { data: status } = useEpicStatus();
  const connect = useConnectEpic();
  const disconnect = useDisconnectEpic();
  const resetEpic = useResetEpicImport();
  const popupRef = useRef<Window | null>(null);
  const [signingIn, setSigningIn] = useState(false);
  const [pasted, setPasted] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [confirmDisconnect, setConfirmDisconnect] = useState(false);
  const [confirmResetImport, setConfirmResetImport] = useState(false);
  const handleResetImport = async () => {
    try {
      const result = await resetEpic.mutateAsync();
      toast.success(
        t("settings.integrations.resetEpicImportSuccess", { count: result.cleared }),
        TOAST_OPTIONS
      );
    } catch (err) {
      console.error("Error resetting Epic import:", err);
      toast.error(t("settings.integrations.resetEpicImportError"), TOAST_OPTIONS);
    } finally {
      setConfirmResetImport(false);
    }
  };

  const handleSignIn = () => {
    if (!status) return;
    popupRef.current = window.open(status.loginUrl, "vgt-epic-login", POPUP_FEATURES);
    setSigningIn(true);
    setError(null);
  };

  const handleConnect = async (value: string) => {
    const trimmed = value.trim();
    if (!trimmed || connect.isPending) return;
    setError(null);
    try {
      const updated = await connect.mutateAsync(trimmed);
      popupRef.current?.close();
      popupRef.current = null;
      setSigningIn(false);
      setPasted("");
      toast.success(
        updated.displayName
          ? t("settings.integrations.epicConnectedToast", { username: updated.displayName })
          : t("settings.integrations.epicConnectedToastNoName"),
        TOAST_OPTIONS
      );
    } catch (err) {
      console.error("Error connecting Epic:", err);
      setError(
        isAxiosError(err) && err.response?.status === 422
          ? t("settings.integrations.epicConnectRejected")
          : t("settings.integrations.epicConnectError")
      );
    }
  };

  const handleChange = (value: string) => {
    setPasted(value);
    setError(null);
    if (hasCode(value)) void handleConnect(value);
  };

  const handleDisconnect = async () => {
    try {
      await disconnect.mutateAsync();
      toast.success(t("settings.integrations.epicDisconnectedToast"), TOAST_OPTIONS);
    } catch (err) {
      console.error("Error disconnecting Epic:", err);
      toast.error(t("settings.integrations.epicDisconnectError"), TOAST_OPTIONS);
    } finally {
      setConfirmDisconnect(false);
    }
  };

  const connected = status?.connected ?? false;

  return (
    <SettingsGroup
      title={
        <Stack direction="row" spacing={1.25} component="span" sx={{ alignItems: "center" }}>
          <EpicIcon sx={{ fontSize: 28 }} />
          <span>{t("settings.integrations.epicHeading")}</span>
        </Stack>
      }
      aside={
        status ? (
          <Chip
            size="small"
            label={
              connected
                ? t("settings.integrations.epicConnectedLabel")
                : t("settings.integrations.epicNotConnectedLabel")
            }
            color={connected ? "success" : "default"}
            variant={connected ? "filled" : "outlined"}
          />
        ) : null
      }
    >
      <SettingRow stacked>
        <Typography variant="body2" component="div" sx={{ color: "text.secondary" }}>
          <Trans
            i18nKey="settings.integrations.epicDescription"
            components={{ 1: <Link component={RouterLink} to="/settings/epic-sync" /> }}
          />
        </Typography>
      </SettingRow>

      {connected ? (
        <SettingRow
          name={
            <Stack direction="row" spacing={1} component="span" sx={{ alignItems: "center" }}>
              <CheckCircleIcon color="success" fontSize="small" />
              <span>
                {status?.displayName
                  ? t("settings.integrations.epicConnectedAs", { username: status.displayName })
                  : t("settings.integrations.epicConnectedNoName")}
              </span>
            </Stack>
          }
          description={t("settings.integrations.epicConnectedHelperText")}
        >
          <Button
            color="error"
            onClick={() => setConfirmDisconnect(true)}
            disabled={disconnect.isPending}
          >
            {t("settings.integrations.epicDisconnectButton")}
          </Button>
        </SettingRow>
      ) : (
        <SettingRow stacked>
          <Stack spacing={1.5}>
            <Box>
              <Button
                variant="contained"
                startIcon={<LoginIcon />}
                onClick={handleSignIn}
                disabled={!status || connect.isPending}
              >
                {t("settings.integrations.epicSignInButton")}
              </Button>
            </Box>
            {signingIn && (
              <>
                <Typography
                  variant="body2"
                  component="ol"
                  sx={{ m: 0, pl: 2.5, "& li": { mb: 0.5 } }}
                >
                  <li>
                    <Trans
                      i18nKey="settings.integrations.epicStepSignIn"
                      components={{
                        1: (
                          <Link
                            href={status?.loginUrl}
                            target="vgt-epic-login"
                            rel="noopener noreferrer"
                          />
                        ),
                      }}
                    />
                  </li>
                  <li>{t("settings.integrations.epicStepCopy")}</li>
                  <li>{t("settings.integrations.epicStepPaste")}</li>
                </Typography>
                <Box sx={{ display: "flex", alignItems: "flex-start", gap: 1, flexWrap: "wrap" }}>
                  <TextField
                    label={t("settings.integrations.epicPasteLabel")}
                    placeholder='{"redirectUrl": …, "authorizationCode": "…"}'
                    value={pasted}
                    onChange={(event) => handleChange(event.target.value)}
                    error={error !== null}
                    helperText={error ?? t("settings.integrations.epicPasteHelperText")}
                    disabled={connect.isPending}
                    autoComplete="off"
                    sx={{ flex: "1 1 320px" }}
                  />
                  <Button
                    variant="outlined"
                    onClick={() => void handleConnect(pasted)}
                    disabled={connect.isPending || pasted.trim() === ""}
                    sx={{ mt: 1 }}
                  >
                    {connect.isPending
                      ? t("settings.integrations.epicConnecting")
                      : t("settings.integrations.epicConnectButton")}
                  </Button>
                </Box>
              </>
            )}
          </Stack>
        </SettingRow>
      )}

      <SettingRow
        name={t("settings.integrations.resetEpicImportButton")}
        description={t("settings.integrations.resetEpicImportConfirmText")}
      >
        <Button
          variant="outlined"
          color="error"
          onClick={() => setConfirmResetImport(true)}
          disabled={resetEpic.isPending}
        >
          {t("settings.integrations.resetEpicImportButton")}
        </Button>
      </SettingRow>

      <ConfirmDialog
        open={confirmDisconnect}
        title={t("settings.integrations.epicDisconnectConfirmTitle")}
        description={t("settings.integrations.epicDisconnectConfirmDescription")}
        confirmLabel={t("settings.integrations.epicDisconnectButton")}
        confirmColor="error"
        busy={disconnect.isPending}
        onClose={() => setConfirmDisconnect(false)}
        onConfirm={() => void handleDisconnect()}
      />

      <ConfirmDialog
        open={confirmResetImport}
        title={t("settings.integrations.resetEpicImportConfirmTitle")}
        description={t("settings.integrations.resetEpicImportConfirmText")}
        confirmLabel={t("settings.integrations.resetEpicImportButton")}
        confirmColor="error"
        busy={resetEpic.isPending}
        onClose={() => setConfirmResetImport(false)}
        onConfirm={() => void handleResetImport()}
      />
    </SettingsGroup>
  );
};

export default EpicConnectSection;
