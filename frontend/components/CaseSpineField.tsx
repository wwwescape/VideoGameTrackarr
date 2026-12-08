import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { isAxiosError } from "axios";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import FormHelperText from "@mui/material/FormHelperText";
import FormLabel from "@mui/material/FormLabel";
import LinearProgress from "@mui/material/LinearProgress";
import Stack from "@mui/material/Stack";
import CropIcon from "@mui/icons-material/Crop";
import DeleteOutlineOutlinedIcon from "@mui/icons-material/DeleteOutlineOutlined";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import { resolveAssetUrl } from "../api/client";
import type { LibraryItem } from "../api/types";
import { useRemoveSpineScan, useSetSpineEdges, useUploadSpineScan } from "../hooks/useCopySpine";
import {
  SPINE_SCAN_ACCEPT,
  SPINE_SCAN_MAX_MB,
  SPINE_SCAN_MIN_HEIGHT,
  readImageSize,
  spineScanKind,
  spineScanProblem,
} from "../utils/caseSpineScan";
import SpinePickerDialog from "./SpinePickerDialog";

interface CaseSpineFieldProps {
  gameId: number;
  // The saved copy, kept current as the library refetches; null while adding a copy, or when
  // the saved copy isn't physical yet (the scan needs a saved physical copy to attach to).
  copy: LibraryItem | null;
  disabled?: boolean;
}

// Game Shelf lab, in the copy dialog: the copy's real case spine. Unlike the rest of the form
// it saves straight away, like a cover upload: the scan belongs to the saved copy.
const CaseSpineField = ({ gameId, copy, disabled = false }: CaseSpineFieldProps) => {
  const { t } = useTranslation();
  const upload = useUploadSpineScan(gameId);
  const setEdges = useSetSpineEdges(gameId);
  const remove = useRemoveSpineScan(gameId);
  const inputRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  const busy = upload.isPending || setEdges.isPending || remove.isPending;

  const serverError = (cause: unknown) => {
    const detail = isAxiosError(cause) ? (cause.response?.data as { detail?: unknown } | undefined)?.detail : null;
    setError(typeof detail === "string" ? detail : t("dialogs.caseSpine.errors.failed"));
  };

  const handleFile = async (file: File | undefined) => {
    if (!file || !copy) return;
    setError(null);
    const size = await readImageSize(file);
    const problem = spineScanProblem(file, size);
    if (problem) {
      setError(
        t(`dialogs.caseSpine.errors.${problem}`, {
          min: SPINE_SCAN_MIN_HEIGHT,
          height: size?.height ?? 0,
          max: SPINE_SCAN_MAX_MB,
        })
      );
      return;
    }
    upload.mutate(
      { itemId: copy.id, file },
      {
        // A wrap-around scan opens the picker so the guessed spine can be checked.
        onSuccess: () => {
          if (size && spineScanKind(size.width, size.height) === "wrap") setPickerOpen(true);
        },
        onError: serverError,
      }
    );
  };

  const spineUrl = resolveAssetUrl(copy?.spineImageUrl ?? null);

  return (
    <Box sx={{ margin: "0 0 20px 0" }}>
      <FormLabel component="div" sx={{ fontSize: "0.875rem", mb: 1 }}>
        {t("dialogs.caseSpine.label")}
      </FormLabel>
      {copy == null ? (
        <FormHelperText sx={{ mx: 0 }}>{t("dialogs.caseSpine.saveFirst")}</FormHelperText>
      ) : (
        <Stack direction="row" spacing={2} sx={{ alignItems: "flex-start" }}>
          {spineUrl ? (
            <Box
              component="img"
              src={spineUrl}
              alt={t("dialogs.caseSpine.previewAlt")}
              sx={{ height: 140, width: "auto", maxWidth: 40, objectFit: "fill", borderRadius: 0.5, flexShrink: 0 }}
            />
          ) : null}
          <Stack spacing={1} sx={{ minWidth: 0, flex: 1 }}>
            <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
              <Button
                variant="outlined"
                size="small"
                startIcon={<UploadFileIcon />}
                disabled={disabled || busy}
                onClick={() => inputRef.current?.click()}
              >
                {spineUrl ? t("dialogs.caseSpine.replace") : t("dialogs.caseSpine.add")}
              </Button>
              {copy.spineScanUrl ? (
                <Button
                  variant="outlined"
                  size="small"
                  startIcon={<CropIcon />}
                  disabled={disabled || busy}
                  onClick={() => setPickerOpen(true)}
                >
                  {t("dialogs.caseSpine.adjust")}
                </Button>
              ) : null}
              {spineUrl ? (
                <Button
                  variant="outlined"
                  size="small"
                  color="error"
                  startIcon={<DeleteOutlineOutlinedIcon />}
                  disabled={disabled || busy}
                  onClick={() => {
                    setError(null);
                    remove.mutate(copy.id, { onError: serverError });
                  }}
                >
                  {t("common.remove")}
                </Button>
              ) : null}
            </Stack>
            <FormHelperText sx={{ mx: 0 }}>
              {t("dialogs.caseSpine.helperText", { min: SPINE_SCAN_MIN_HEIGHT })}
            </FormHelperText>
            {busy ? <LinearProgress aria-label={t("dialogs.caseSpine.working")} /> : null}
            {error ? (
              <Alert severity="error" onClose={() => setError(null)}>
                {error}
              </Alert>
            ) : null}
          </Stack>
        </Stack>
      )}
      <input
        ref={inputRef}
        type="file"
        hidden
        accept={SPINE_SCAN_ACCEPT}
        data-testid="case-spine-input"
        onChange={(event) => {
          void handleFile(event.target.files?.[0]);
          event.target.value = "";
        }}
      />
      {copy?.spineScanUrl ? (
        <SpinePickerDialog
          open={pickerOpen}
          scanUrl={copy.spineScanUrl}
          left={copy.spineLeft ?? 0.48}
          right={copy.spineRight ?? 0.52}
          saving={setEdges.isPending}
          onClose={() => setPickerOpen(false)}
          onSave={(left, right) =>
            setEdges.mutate(
              { itemId: copy.id, left, right },
              {
                onSuccess: () => setPickerOpen(false),
                onError: (cause) => {
                  setPickerOpen(false);
                  serverError(cause);
                },
              }
            )
          }
        />
      ) : null}
    </Box>
  );
};

export default CaseSpineField;
