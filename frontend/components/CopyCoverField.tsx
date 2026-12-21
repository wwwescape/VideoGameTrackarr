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
import { useRemoveCopyCover, useSetCoverSpine, useUploadCopyCover } from "../hooks/useCopyCover";
import {
  COVER_ACCEPT,
  COVER_MAX_MB,
  COVER_MIN_HEIGHT,
  type CoverKind,
  coverKind,
  coverProblem,
  hasSlipcaseCover,
  readImageSize,
} from "../utils/copyCover";
import SpinePickerDialog from "./SpinePickerDialog";

interface CopyCoverFieldProps {
  gameId: number;
  // The saved copy, kept current as the library refetches; null while adding a copy, or when
  // the saved copy isn't physical yet (the cover needs a saved physical copy to attach to).
  copy: LibraryItem | null;
  // Game Shelf lab on: the Case spine row, cut from a full cover.
  gameShelf?: boolean;
  // The form says the copy is in a slipcase, saved or not. The cover saves straight away, so it
  // goes by the saved copy: until that agrees, a note asks to save it first.
  slipcaseChosen?: boolean;
  disabled?: boolean;
}

const fieldLabel = { fontSize: "0.875rem", mb: 1 };

// In the copy dialog, for a physical copy: its Cover (the full cover laid flat, or the front
// alone) and, with the Game Shelf lab on, the Case spine cut from a full one. Unlike the rest
// of the form these save straight away: they belong to the saved copy.
const CopyCoverField = ({
  gameId,
  copy,
  gameShelf = false,
  slipcaseChosen = false,
  disabled = false,
}: CopyCoverFieldProps) => {
  const slipcase = hasSlipcaseCover(copy);
  const { t, i18n } = useTranslation();
  const upload = useUploadCopyCover(gameId);
  const setSpine = useSetCoverSpine(gameId);
  const remove = useRemoveCopyCover(gameId);
  const inputRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  // The shown cover's shape, read off its thumbnail: a front cover has no spine.
  const [shown, setShown] = useState<{ url: string; kind: CoverKind | null } | null>(null);
  const busy = upload.isPending || setSpine.isPending || remove.isPending;
  const minHeight = COVER_MIN_HEIGHT.toLocaleString(i18n.language);

  const serverError = (cause: unknown) => {
    const detail = isAxiosError(cause) ? (cause.response?.data as { detail?: unknown } | undefined)?.detail : null;
    setError(typeof detail === "string" ? detail : t("dialogs.copyCover.errors.failed"));
  };

  const handleFile = async (file: File | undefined) => {
    if (!file || !copy) return;
    setError(null);
    const size = await readImageSize(file);
    const problem = coverProblem(file, size, slipcase);
    if (problem) {
      setError(
        t(`dialogs.copyCover.errors.${problem}`, {
          min: minHeight,
          height: (size?.height ?? 0).toLocaleString(i18n.language),
          max: COVER_MAX_MB,
        })
      );
      return;
    }
    upload.mutate(
      { itemId: copy.id, file },
      {
        // A full cover's spine is a centred guess: open the picker so it can be checked.
        onSuccess: (saved) => {
          if (gameShelf && saved?.spineImageUrl) setPickerOpen(true);
        },
        onError: serverError,
      }
    );
  };

  const coverUrl = resolveAssetUrl(copy?.spineScanUrl ?? null);
  const spineUrl = resolveAssetUrl(copy?.spineImageUrl ?? null);
  const shownKind = shown && shown.url === coverUrl ? shown.kind : undefined;

  return (
    <>
      <Box sx={{ margin: "0 0 20px 0" }}>
        <FormLabel component="div" sx={fieldLabel}>
          {t("dialogs.copyCover.label")}
        </FormLabel>
        {copy == null ? (
          <FormHelperText sx={{ mx: 0 }}>{t("dialogs.copyCover.saveFirst")}</FormHelperText>
        ) : (
          <Stack direction="row" spacing={2} sx={{ alignItems: "flex-start" }}>
            {coverUrl ? (
              <Box
                component="img"
                src={coverUrl}
                alt={t("dialogs.copyCover.alt")}
                onLoad={(event) => {
                  const image = event.currentTarget;
                  setShown({ url: coverUrl, kind: coverKind(image.naturalWidth, image.naturalHeight, slipcase) });
                }}
                sx={{ height: 120, width: "auto", maxWidth: 220, objectFit: "contain", borderRadius: 0.5, flexShrink: 0 }}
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
                  {coverUrl ? t("dialogs.copyCover.replace") : t("dialogs.copyCover.add")}
                </Button>
                {coverUrl ? (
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
                {slipcaseChosen && !slipcase
                  ? t("dialogs.copyCover.slipcaseSaveFirst")
                  : t(slipcase ? "dialogs.copyCover.slipcaseHelperText" : "dialogs.copyCover.helperText", {
                      min: minHeight,
                    })}
              </FormHelperText>
              {busy ? <LinearProgress aria-label={t("dialogs.copyCover.working")} /> : null}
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
          accept={COVER_ACCEPT}
          data-testid="copy-cover-input"
          onChange={(event) => {
            void handleFile(event.target.files?.[0]);
            event.target.value = "";
          }}
        />
      </Box>
      {gameShelf && copy?.spineScanUrl ? (
        <Box sx={{ margin: "0 0 20px 0" }}>
          <FormLabel component="div" sx={fieldLabel}>
            {t("dialogs.caseSpine.label")}
          </FormLabel>
          {spineUrl ? (
            <Stack direction="row" spacing={2} sx={{ alignItems: "flex-start" }}>
              <Box
                component="img"
                src={spineUrl}
                alt={t("dialogs.caseSpine.previewAlt")}
                sx={{ height: 120, width: "auto", maxWidth: 40, objectFit: "fill", borderRadius: 0.5, flexShrink: 0 }}
              />
              <Stack spacing={1} sx={{ minWidth: 0, flex: 1, alignItems: "flex-start" }}>
                <Button
                  variant="outlined"
                  size="small"
                  startIcon={<CropIcon />}
                  disabled={disabled || busy}
                  onClick={() => setPickerOpen(true)}
                >
                  {t("dialogs.caseSpine.adjust")}
                </Button>
                <FormHelperText sx={{ mx: 0 }}>{t("dialogs.caseSpine.helperText")}</FormHelperText>
              </Stack>
            </Stack>
          ) : shownKind === "front" ? (
            <FormHelperText sx={{ mx: 0 }}>{t("dialogs.caseSpine.frontOnly")}</FormHelperText>
          ) : shownKind === "full" ? (
            <FormHelperText sx={{ mx: 0 }}>{t("dialogs.caseSpine.noCase")}</FormHelperText>
          ) : null}
        </Box>
      ) : null}
      {gameShelf && copy?.spineScanUrl && copy.spineImageUrl ? (
        <SpinePickerDialog
          open={pickerOpen}
          scanUrl={copy.spineScanUrl}
          left={copy.spineLeft ?? 0.48}
          right={copy.spineRight ?? 0.52}
          slipcase={slipcase}
          saving={setSpine.isPending}
          onClose={() => setPickerOpen(false)}
          onSave={(left, right) =>
            setSpine.mutate(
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
    </>
  );
};

export default CopyCoverField;
