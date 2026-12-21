import { useEffect, useRef, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { Controller, useForm, useWatch } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { z } from "zod";
import Alert from "@mui/material/Alert";
import Autocomplete, {
  type AutocompleteRenderInputParams,
  createFilterOptions,
} from "@mui/material/Autocomplete";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import Chip from "@mui/material/Chip";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import FormControl from "@mui/material/FormControl";
import FormControlLabel from "@mui/material/FormControlLabel";
import FormLabel from "@mui/material/FormLabel";
import FormHelperText from "@mui/material/FormHelperText";
import InputAdornment from "@mui/material/InputAdornment";
import LinearProgress from "@mui/material/LinearProgress";
import MenuItem from "@mui/material/MenuItem";
import Radio from "@mui/material/Radio";
import RadioGroup from "@mui/material/RadioGroup";
import Stack from "@mui/material/Stack";
import Switch from "@mui/material/Switch";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import DownloadIcon from "@mui/icons-material/Download";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import { isAxiosError } from "axios";
import { toast } from "react-toastify";
import { resolveAssetUrl } from "../api/client";
import { CONDITIONS, conditionLabelKey } from "../utils/conditions";
import AutocompleteSelect from "./AutocompleteSelect";
import WhereaboutsFields, { whereaboutsInput, whereaboutsValueOf } from "./WhereaboutsFields";
import { createRomDownloadLink } from "../api/library";
import type {
  CaseType,
  CopyCondition,
  GameCategory,
  LibraryItem,
  LibraryStatus,
  MediaFormat,
  PhysicalContents,
  PlatformResponse,
  RatingBoard,
  RegionResponse,
  RomFileSummary,
} from "../api/types";
import { useCopyValues, useEmulationConfig } from "../hooks/useLibrary";
import { useCurrency } from "../theme/CurrencyProvider";
import { getCurrencySymbol } from "../utils/currency";
import { resolveStorefront, storefrontChoices } from "../utils/digitalStorefronts";
import { GogInstallersList } from "./GogInstallersDialog";
import CopyCoverField from "./CopyCoverField";
import SlipcaseFields from "./SlipcaseFields";

const GOG_STOREFRONT = "GOG";
import { RATING_BOARD_LABELS } from "../utils/hardwareLabels";
import { downloadFromUrl } from "../utils/download";
import { canHoldRom, fileExtension, formatFileSize } from "../utils/roms";
import { TOAST_OPTIONS } from "../utils/toastOptions";

const formSchema = z.object({
  platformId: z.number({ message: "Platform is required" }),
  // Clearable fields hold null once cleared: react-hook-form shows a field's default value
  // again when it is set to undefined, so picking None on a copy being edited would snap back.
  regionId: z.number().nullable().optional(),
  format: z.enum(["physical", "digital", "iso", "rom", "abandonware", "other"]),
  digitalStorefront: z.string().optional(),
  ratingBoard: z
    .enum(["esrb", "pegi", "cero", "usk", "grac", "classind", "acb", "iarc"])
    .nullable()
    .optional(),
  edition: z.string().optional(),
  price: z.number().optional(),
  // Owned copies only in the form: the day it was bought or received (a YYYY-MM-DD string).
  acquiredAt: z.string().nullable().optional(),
  targetPrice: z.number().optional(),
  trackForSales: z.boolean().optional(),
  caseType: z.enum(["standard", "steelbook", "standard_and_steelbook", "slipcase"]).optional(),
  // The copy's own case came in a cardboard sleeve; never on a slipcase itself.
  outerSlipcase: z.boolean().optional(),
  // Game Shelf lab, owned physical copies: the slipcase this copy is kept in, or the copies kept
  // in it when it is one (saved by a request of its own, like ROMs).
  slipcaseCopyId: z.number().nullable().optional(),
  slipcaseContentIds: z.array(z.number()).optional(),
  condition: z.enum(["sealed", "mint", "like_new", "very_good", "good", "fair", "poor", "damaged"]).nullable().optional(),
  physicalContents: z
    .enum(["disc", "cartridge", "floppy_disk", "cassette", "game_key_card", "code_in_box"])
    .nullable()
    .optional(),
  mediaCount: z.number().int().min(1).max(99).nullable().optional(),
  formatOther: z.string().max(100).optional(),
  // Owned copies only in the form; lengths match the library_items columns.
  purchasedFrom: z.string().max(100).optional(),
  productCode: z.string().max(64).optional(),
  location: z.string().max(255).optional(),
  // Owned copies only in the form: where the copy is (WhereaboutsFields).
  whereabouts: z.enum(["in_collection", "loaned", "sold", "traded", "lost"]).optional(),
  whereaboutsTo: z.string().max(255).nullable().optional(),
  whereaboutsDate: z.string().nullable().optional(),
  soldPrice: z.number().min(0).nullable().optional(),
  notes: z.string().optional(),
});

// The owned-only free-text fields shown after Price, in order, with their column lengths.
const COPY_TEXT_FIELDS = [
  { name: "purchasedFrom", labelKey: "purchasedFromLabel", helperKey: "purchasedFromHelperText", maxLength: 100 },
  { name: "productCode", labelKey: "productCodeLabel", helperKey: "productCodeHelperText", maxLength: 64 },
  { name: "location", labelKey: "locationLabel", helperKey: "locationHelperText", maxLength: 255 },
] as const;

export type LibraryItemFormValues = z.infer<typeof formSchema>;

// What to do with this copy's ROMs once the copy itself is saved — each ROM is a separate
// request (uploads are multipart), so the caller applies these after the create/update call
// returns an id.
export interface RomChanges {
  added: { file: File; label: string | null }[];
  replaced: { romId: number; file: File }[];
  relabelled: { romId: number; label: string | null }[];
  removed: number[];
}

export const NO_ROM_CHANGES: RomChanges = { added: [], replaced: [], relabelled: [], removed: [] };

interface ExistingRomDraft {
  remove: boolean;
  replacement: File | null;
  label: string;
}

interface NewRomDraft {
  key: number;
  file: File;
  label: string;
}

const ROM_LABEL_MAX_LENGTH = 100;

// DLC/Addon, Expansion, and Pack are always sold digitally — never boxed/cartridge — so the
// Format field is locked to "digital" rather than left editable for these. Mirrors the
// backend's HIERARCHICAL_ADDON_CATEGORIES (game_service.py) and this app's other
// ADDON_TYPE_CATEGORIES definitions (AddGame.tsx, ManualGameForm.tsx, LinkToIgdbDialog.tsx) —
// deliberately narrower than the generic isAddon() util (utils.ts), which also counts
// Bundle/Remake/Remaster/Standalone Expansion as "addons" for display purposes even though
// those are routinely sold physically too.
const ALWAYS_DIGITAL_CATEGORIES: GameCategory[] = ["dlc_addon", "expansion", "pack"];

const FORMAT_OPTIONS: { value: MediaFormat; labelKey: string }[] = [
  { value: "physical", labelKey: "dialogs.libraryItem.formatPhysical" },
  { value: "digital", labelKey: "dialogs.libraryItem.formatDigital" },
  { value: "iso", labelKey: "dialogs.libraryItem.formatIso" },
  { value: "rom", labelKey: "dialogs.libraryItem.formatRom" },
  { value: "abandonware", labelKey: "dialogs.libraryItem.formatAbandonware" },
  { value: "other", labelKey: "dialogs.libraryItem.formatOther" },
];

// What's inside a physical copy's case; optional, with a None entry first like Region.
const PHYSICAL_CONTENTS_OPTIONS: { value: PhysicalContents; labelKey: string }[] = [
  { value: "disc", labelKey: "games.library.contents.disc" },
  { value: "cartridge", labelKey: "games.library.contents.cartridge" },
  { value: "floppy_disk", labelKey: "games.library.contents.floppy_disk" },
  { value: "cassette", labelKey: "games.library.contents.cassette" },
  { value: "game_key_card", labelKey: "games.library.contents.game_key_card" },
  { value: "code_in_box", labelKey: "games.library.contents.code_in_box" },
];

// Which case a physical copy came in; Standard case is the default, so there's no None.
const CASE_TYPE_OPTIONS: { value: CaseType; labelKey: string }[] = [
  { value: "standard", labelKey: "games.library.caseType.standard" },
  { value: "steelbook", labelKey: "games.library.caseType.steelbook" },
  { value: "standard_and_steelbook", labelKey: "games.library.caseType.standard_and_steelbook" },
  { value: "slipcase", labelKey: "games.library.caseType.slipcase" },
];

// A physical copy's condition, best first (the scale shared with hardware); optional, with a
// None entry first like Contents.
const CONDITION_OPTIONS = CONDITIONS.map((value) => ({ value, labelKey: conditionLabelKey(value) }));

// The contents that come in a countable number of pieces (the copy's mediaCount).
const COUNTABLE_CONTENTS: PhysicalContents[] = ["disc", "floppy_disk", "cassette"];

// Must stay in sync with the backend's ITAD_ELIGIBLE_PLATFORM_SLUGS
// (app/services/itad_service.py) and PLATPRICES_ELIGIBLE_PLATFORM_SLUGS
// (app/services/platprices_service.py) — combined into one set since this dialog only needs
// to know "is either provider able to track this row at all," not which one.
const SALES_TRACKING_ELIGIBLE_PLATFORM_SLUGS = new Set([
  "win",
  "linux",
  "mac",
  "android",
  "ps4",
  "ps5",
]);

interface SelectOption {
  value: number | undefined;
  label: string;
  abbreviation?: string | null;
}

const platformFilterOptions = createFilterOptions<SelectOption>({
  stringify: (option) => `${option.label} ${option.abbreviation ?? ""}`,
});

interface RatingBoardOption {
  value: RatingBoard | undefined;
  label: string;
}

function storefrontModeFor(platform: PlatformResponse | undefined, isDigital: boolean) {
  const { showEditableStorefront, fixedStorefront } = resolveStorefront(platform, isDigital);
  return fixedStorefront != null ? "fixed" : showEditableStorefront ? "editable" : "none";
}

interface LibraryItemDialogProps {
  open: boolean;
  title: string;
  status: LibraryStatus;
  platforms: PlatformResponse[];
  regions: RegionResponse[];
  gameCategory?: GameCategory | null;
  defaultValues?: Partial<LibraryItemFormValues>;
  existingRoms?: RomFileSummary[];
  // Set to show a physical copy's Cover row (owned copies only).
  coverGameId?: number;
  // The saved copy the cover belongs to; null while adding one.
  coverCopy?: LibraryItem | null;
  // Game Shelf lab on: a Case spine row under the Cover, cut from a full cover, and the
  // slipcase fields.
  gameShelf?: boolean;
  // 0..1 while a ROM upload is in flight (shows a progress bar and locks the dialog), else null.
  uploadProgress?: number | null;
  // Which upload of how many is in flight, when several ROMs are being sent.
  uploadStep?: { current: number; total: number } | null;
  onClose: () => void;
  onSubmit: (values: LibraryItemFormValues, romChanges: RomChanges) => void;
  submitLabel: string;
  // Set when editing an owned GOG copy while a GOG account is connected: the dialog then
  // lists the game's offline installers, the way a ROM copy lists its ROM files.
  gogInstallersGameId?: number;
}

const LibraryItemDialog = ({
  open,
  title,
  status,
  platforms,
  regions,
  gameCategory,
  defaultValues,
  existingRoms = [],
  coverGameId,
  coverCopy = null,
  gameShelf = false,
  uploadProgress = null,
  uploadStep = null,
  onClose,
  onSubmit,
  submitLabel,
  gogInstallersGameId,
}: LibraryItemDialogProps) => {
  const { t } = useTranslation();
  const { data: emulationConfig } = useEmulationConfig();
  // Values already used on owned copies, suggested for Purchased from and Location so the same
  // shop or shelf isn't spelled three ways. Only fetched while the dialog is open.
  const { data: copyValues } = useCopyValues(open);
  const copyFieldSuggestions: Partial<Record<(typeof COPY_TEXT_FIELDS)[number]["name"], string[]>> = {
    purchasedFrom: copyValues?.purchasedFrom ?? [],
    location: copyValues?.locations ?? [],
  };
  const [romDrafts, setRomDrafts] = useState<Record<number, ExistingRomDraft>>({});
  const [newRoms, setNewRoms] = useState<NewRomDraft[]>([]);
  const nextNewRomKey = useRef(0);
  // What the shared hidden file input is picking for: new ROMs, or a replacement for one.
  const pickTarget = useRef<number | "new">("new");
  const romInputRef = useRef<HTMLInputElement>(null);
  const isUploading = uploadProgress != null;
  const { currency } = useCurrency();
  const lockFormatToDigital = gameCategory != null && ALWAYS_DIGITAL_CATEGORIES.includes(gameCategory);
  const {
    control,
    handleSubmit,
    reset,
    setValue,
    formState: { errors },
  } = useForm<LibraryItemFormValues>({
    resolver: zodResolver(formSchema),
    defaultValues: { format: lockFormatToDigital ? "digital" : "physical", ...defaultValues },
  });

  useEffect(() => {
    if (open) {
      setRomDrafts({});
      setNewRoms([]);
      const values: Partial<LibraryItemFormValues> = {
        format: "physical",
        ...defaultValues,
        ...(lockFormatToDigital ? { format: "digital" } : {}),
      };
      // The dialog stays mounted while closed, so opening it on a digital PC copy would
      // otherwise look like a switch into the editable storefront field, and the effect
      // below would clear the copy's saved storefront (its "Steam" or "GOG").
      previousStorefrontMode.current = storefrontModeFor(
        platforms.find((platform) => platform.id === values.platformId),
        values.format === "digital"
      );
      reset(values);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  // A real, selectable "None" entry rather than relying on the clear (x) button — value
  // matches field.value's "nothing selected" state (undefined), so look-ups by value find it
  // automatically and don't need a separate sentinel id.
  const noneOption: SelectOption = { value: undefined, label: t("common.none") };
  const ratingBoardOptions: RatingBoardOption[] = [
    { value: undefined, label: t("common.none") },
    ...(Object.entries(RATING_BOARD_LABELS) as [RatingBoard, string][])
      .map(([value, label]) => ({ value, label }))
      .sort((a, b) => a.label.localeCompare(b.label)),
  ];

  // Platform/region already come back alphabetically sorted from the API (Platform.name /
  // Region.name order_by) — "None" is deliberately pinned first on Region rather than sorted
  // into the alphabet, a standard UX convention for a "no selection" entry.
  const platformOptions: SelectOption[] = platforms.map((platform) => ({
    value: platform.id,
    label: platform.name,
    abbreviation: platform.abbreviation,
  }));
  const regionOptions: SelectOption[] = [
    noneOption,
    ...regions.map((region) => ({ value: region.id, label: region.name })),
  ];

  const watchedFormat = useWatch({ control, name: "format" });
  const watchedPlatformId = useWatch({ control, name: "platformId" });
  const [watchedCaseType, watchedSlipcaseCopyId, watchedSlipcaseContentIds, watchedOuterSlipcase] = useWatch({
    control,
    name: ["caseType", "slipcaseCopyId", "slipcaseContentIds", "outerSlipcase"],
  });
  const slipcaseFieldsApply = gameShelf && status === "owned" && watchedFormat === "physical";
  const selectedPlatform = platforms.find((platform) => platform.id === watchedPlatformId);
  const isDigital = watchedFormat === "digital";
  const { showEditableStorefront, fixedStorefront, digitalStorefrontOptions } = resolveStorefront(
    selectedPlatform,
    isDigital
  );
  const showTrackForSales =
    watchedFormat === "digital" &&
    selectedPlatform?.slug != null &&
    SALES_TRACKING_ELIGIBLE_PLATFORM_SLUGS.has(selectedPlatform.slug);
  const watchedTrackForSales = useWatch({ control, name: "trackForSales" });
  const watchedStorefront = useWatch({ control, name: "digitalStorefront" });
  // Only while the form still describes an owned Digital GOG copy: switch the store or the
  // format and the installers make way, like the ROM files do.
  const showGogInstallers =
    gogInstallersGameId != null && status === "owned" && isDigital && watchedStorefront === GOG_STOREFRONT;

  // "fixed" (a locked single-choice store, e.g. Xbox Store), "editable" (the PC-family
  // dropdown), or "none" (field hidden). Tracked so a value only ever gets cleared on
  // a genuine mode *transition* — switching between PC-family platforms while "editable"
  // the whole time (Windows -> Mac) should keep whatever the user already picked,
  // but switching away from a "fixed" platform (Xbox -> PC) must not leave that platform's
  // locked store name sitting in the field as if the user had chosen it themselves.
  const storefrontMode = storefrontModeFor(selectedPlatform, isDigital);
  const previousStorefrontMode = useRef(storefrontMode);
  useEffect(() => {
    if (storefrontMode === "fixed") {
      setValue("digitalStorefront", fixedStorefront);
    } else if (previousStorefrontMode.current !== storefrontMode) {
      // Empty string, not undefined — react-hook-form's setValue does not reliably
      // propagate `undefined` to an already-mounted Controller (confirmed empirically: the
      // MUI Autocomplete kept showing the previous platform's fixed store name even though
      // this effect had run). onSubmit below treats "" the same as "not set".
      setValue("digitalStorefront", "");
    }
    previousStorefrontMode.current = storefrontMode;
  }, [storefrontMode, fixedStorefront, setValue]);

  useEffect(() => {
    if (!showTrackForSales) {
      setValue("trackForSales", false);
      setValue("targetPrice", undefined);
    }
  }, [showTrackForSales, setValue]);

  // The case type only means anything for a physical copy — cleared the same way trackForSales
  // is cleared above when its own gating condition stops holding, rather than leaving a
  // stale true value sitting unseen behind a hidden checkbox.
  // Contents and the custom Other text are cleared the same way when their format goes.
  useEffect(() => {
    if (watchedFormat !== "physical") {
      setValue("caseType", "standard");
      setValue("outerSlipcase", false);
      setValue("condition", null);
      setValue("physicalContents", null);
    }
    if (watchedFormat !== "other") {
      setValue("formatOther", "");
    }
  }, [watchedFormat, setValue]);

  // How many discs, floppy disks or cassettes: optional (empty means one), and cleared when
  // the contents change to something that isn't counted.
  const watchedContents = useWatch({ control, name: "physicalContents" });
  const countedContents =
    watchedFormat === "physical" && watchedContents && COUNTABLE_CONTENTS.includes(watchedContents)
      ? watchedContents
      : null;
  useEffect(() => {
    if (!countedContents) setValue("mediaCount", null);
  }, [countedContents, setValue]);

  // The "" digitalStorefront sentinel above (see that effect) is purely a workaround for
  // react-hook-form/MUI Autocomplete's display sync — callers should still only ever see
  // "not set" as undefined, never a literal empty string reaching the API.
  const romAllowed = canHoldRom(status, watchedFormat);
  // ROMs can only be uploaded for platforms a bundled core plays (the backend refuses the
  // rest). ROMs already stored on the copy stay listed, so they can still be downloaded or
  // removed. Until the config has loaded, don't second-guess the backend.
  const platformSupported =
    emulationConfig == null ||
    (selectedPlatform?.slug != null && emulationConfig.supportedPlatformSlugs.includes(selectedPlatform.slug));
  const allowedRomExtensions = (watchedFormat && emulationConfig?.allowedUploadExtensions[watchedFormat]) ?? [];
  const fileError = (file: File): string | null => {
    if (!emulationConfig) return null;
    if (!allowedRomExtensions.includes(fileExtension(file.name))) {
      return t("dialogs.libraryItem.romInvalidType", {
        extensions: allowedRomExtensions.map((ext) => `.${ext}`).join(", "),
      });
    }
    if (file.size > emulationConfig.maxUploadMb * 1024 * 1024) {
      return t("dialogs.libraryItem.romTooLarge", { limit: emulationConfig.maxUploadMb });
    }
    return null;
  };
  const draftFor = (rom: RomFileSummary): ExistingRomDraft =>
    romDrafts[rom.id] ?? { remove: false, replacement: null, label: rom.label ?? "" };
  const updateDraft = (rom: RomFileSummary, patch: Partial<ExistingRomDraft>) =>
    setRomDrafts((drafts) => ({ ...drafts, [rom.id]: { ...draftFor(rom), ...patch } }));
  const hasFileError =
    romAllowed &&
    platformSupported &&
    (newRoms.some((draft) => fileError(draft.file) != null) ||
      existingRoms.some((rom) => {
        const draft = draftFor(rom);
        return !draft.remove && draft.replacement != null && fileError(draft.replacement) != null;
      }));
  // The backend deletes every ROM when a copy stops being an owned ROM/Abandonware/ISO copy
  // (library_service.update_library_item) — warn before that happens, not after.
  const romsWillBeRemoved = existingRoms.length > 0 && !romAllowed;
  // Save states / an in-game save only fit the exact file they were made on, so the backend
  // deletes a ROM's saves whenever that ROM is replaced or removed.
  const romsLosingSaves = existingRoms.filter((rom) => {
    const draft = draftFor(rom);
    const replacing = draft.replacement != null && platformSupported;
    return (!romAllowed || draft.remove || replacing) && (rom.saveStateCount > 0 || rom.hasInGameSave);
  });
  const [watchedWhereabouts, watchedWhereaboutsTo, watchedWhereaboutsDate, watchedSoldPrice] = useWatch({
    control,
    name: ["whereabouts", "whereaboutsTo", "whereaboutsDate", "soldPrice"],
  });
  const whereaboutsValue = whereaboutsValueOf({
    whereabouts: watchedWhereabouts,
    whereaboutsTo: watchedWhereaboutsTo,
    whereaboutsDate: watchedWhereaboutsDate,
    soldPrice: watchedSoldPrice,
  });
  const lostSaveStates = romsLosingSaves.reduce((total, rom) => total + rom.saveStateCount, 0);
  const losesInGameSave = romsLosingSaves.some((rom) => rom.hasInGameSave);

  const handleFormSubmit = (values: LibraryItemFormValues) => {
    if (hasFileError) return;
    const changes: RomChanges = { added: [], replaced: [], relabelled: [], removed: [] };
    if (romAllowed) {
      for (const rom of existingRoms) {
        const draft = draftFor(rom);
        if (draft.remove) {
          changes.removed.push(rom.id);
          continue;
        }
        if (draft.replacement && platformSupported) changes.replaced.push({ romId: rom.id, file: draft.replacement });
        const label = draft.label.trim() || null;
        if (label !== (rom.label ?? null)) changes.relabelled.push({ romId: rom.id, label });
      }
      if (platformSupported) {
        changes.added = newRoms.map((draft) => ({ file: draft.file, label: draft.label.trim() || null }));
      }
    }
    onSubmit(
      {
        ...values,
        digitalStorefront: values.digitalStorefront || undefined,
        // Cleared goes as null, so an update clears it too.
        acquiredAt: values.acquiredAt || null,
        mediaCount: countedContents ? values.mediaCount : null,
        formatOther: values.formatOther?.trim() || undefined,
        // Kept even while hidden (Wishlist), so switching back to Owned loses nothing.
        purchasedFrom: values.purchasedFrom?.trim() || undefined,
        productCode: values.productCode?.trim() || undefined,
        location: values.location?.trim() || undefined,
        outerSlipcase:
          values.format === "physical" && values.caseType !== "slipcase" && Boolean(values.outerSlipcase),
        // Left out when the fields aren't shown, so saving never touches the links then.
        slipcaseCopyId: slipcaseFieldsApply
          ? values.caseType === "slipcase"
            ? null
            : (values.slipcaseCopyId ?? null)
          : undefined,
        slipcaseContentIds:
          slipcaseFieldsApply && values.caseType === "slipcase" ? (values.slipcaseContentIds ?? []) : undefined,
        // Extras that don't apply to the Whereabouts go as null, so an update clears them.
        ...whereaboutsInput(whereaboutsValue),
      },
      changes
    );
  };

  const [downloadingRomId, setDownloadingRomId] = useState<number | null>(null);
  const handleDownload = async (rom: RomFileSummary) => {
    setDownloadingRomId(rom.id);
    try {
      const url = await createRomDownloadLink(rom.id);
      downloadFromUrl(resolveAssetUrl(url) ?? url);
    } catch (error) {
      console.error("Error downloading ROM:", error);
      const detail = isAxiosError<{ detail?: string }>(error) ? error.response?.data?.detail : undefined;
      toast.error(typeof detail === "string" ? detail : t("dialogs.libraryItem.romDownloadError"), TOAST_OPTIONS);
    } finally {
      setDownloadingRomId(null);
    }
  };

  const pickFiles = (target: number | "new") => {
    pickTarget.current = target;
    romInputRef.current?.click();
  };

  const romUnplayableReasonLabel = (rom: RomFileSummary) =>
    rom.unplayableReason === "unsupported_platform"
      ? t("dialogs.libraryItem.romUnsupportedPlatform")
      : rom.unplayableReason === "missing_bios"
        ? t("dialogs.libraryItem.romMissingBios")
        : t("dialogs.libraryItem.romUnsupportedFileType");

  const labelField = (value: string, onChange: (value: string) => void, disabled = false) => (
    <TextField
      size="small"
      label={t("dialogs.libraryItem.romItemLabel")}
      placeholder={t("dialogs.libraryItem.romItemLabelPlaceholder")}
      value={value}
      disabled={disabled || isUploading}
      onChange={(event) => onChange(event.target.value)}
      slotProps={{ htmlInput: { maxLength: ROM_LABEL_MAX_LENGTH } }}
      sx={{ minWidth: 220, flex: 1 }}
    />
  );

  return (
    <Dialog open={open} onClose={isUploading ? undefined : onClose} fullWidth maxWidth="md">
      <DialogTitle>{title}</DialogTitle>
      <DialogContent>
        <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
          <Controller
            name="platformId"
            control={control}
            render={({ field }) => (
              <Autocomplete<SelectOption>
                options={platformOptions}
                autoFocus
                filterOptions={platformFilterOptions}
                getOptionLabel={(option) => option.label}
                isOptionEqualToValue={(option, value) => option.value === value.value}
                value={platformOptions.find((option) => option.value === field.value) ?? null}
                onChange={(_event, option) => {
                  field.onChange(option?.value ?? null);
                  // A slipcase only holds copies on its own platform.
                  setValue("slipcaseCopyId", null);
                  setValue("slipcaseContentIds", []);
                }}
                renderInput={(params: AutocompleteRenderInputParams) => (
                  <TextField
                    {...params}
                    label={t("dialogs.libraryItem.platformLabel")}
                    required
                    error={Boolean(errors.platformId)}
                    helperText={errors.platformId?.message ?? t("common.required")}
                  />
                )}
              />
            )}
          />
        </FormControl>
        <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
          <FormLabel id="format">{t("dialogs.libraryItem.formatLabel")}</FormLabel>
          {lockFormatToDigital ? (
            // Addons (DLC/Expansion/Pack) are always digital — same "locked, nothing to
            // choose" treatment as the Digital Storefront field below for a non-PC platform,
            // rather than an editable RadioGroup where every other option would be wrong.
            <TextField disabled value={t("dialogs.libraryItem.formatDigital")} sx={{ mt: 1 }} />
          ) : (
            <Controller
              name="format"
              control={control}
              render={({ field }) => (
                <RadioGroup row aria-label="format" {...field}>
                  {FORMAT_OPTIONS.map((option) => (
                    <FormControlLabel
                      key={option.value}
                      value={option.value}
                      control={<Radio />}
                      label={t(option.labelKey)}
                    />
                  ))}
                </RadioGroup>
              )}
            />
          )}
        </FormControl>
        {watchedFormat === "other" ? (
          <FormControl fullWidth sx={{ margin: "-10px 0 20px 0" }}>
            <Controller
              name="formatOther"
              control={control}
              render={({ field }) => (
                <TextField
                  fullWidth
                  label={t("dialogs.libraryItem.formatOtherLabel")}
                  helperText={t("dialogs.libraryItem.formatOtherHelperText")}
                  value={field.value ?? ""}
                  onChange={(event) => field.onChange(event.target.value)}
                  slotProps={{ htmlInput: { maxLength: 100 } }}
                />
              )}
            />
          </FormControl>
        ) : null}
        {watchedFormat === "physical" ? (
          <FormControl fullWidth sx={{ margin: "-10px 0 10px 0" }}>
            <Controller
              name="physicalContents"
              control={control}
              render={({ field }) => (
                <TextField
                  select
                  fullWidth
                  label={t("dialogs.libraryItem.contentsLabel")}
                  helperText={t("dialogs.libraryItem.contentsHelperText")}
                  value={field.value ?? ""}
                  onChange={(event) =>
                    field.onChange(event.target.value === "" ? null : (event.target.value as PhysicalContents))
                  }
                >
                  <MenuItem value="">
                    <em>{t("common.none")}</em>
                  </MenuItem>
                  {PHYSICAL_CONTENTS_OPTIONS.map((option) => (
                    <MenuItem key={option.value} value={option.value}>
                      {t(option.labelKey)}
                    </MenuItem>
                  ))}
                </TextField>
              )}
            />
          </FormControl>
        ) : null}
        {countedContents ? (
          <FormControl fullWidth sx={{ margin: "10px 0 10px 0" }}>
            <Controller
              name="mediaCount"
              control={control}
              render={({ field }) => (
                <TextField
                  fullWidth
                  type="number"
                  label={t(`dialogs.libraryItem.mediaCountLabel.${countedContents}`)}
                  value={field.value ?? ""}
                  onChange={(event) => {
                    const digits = event.target.value.replace(/\D/g, "");
                    field.onChange(digits === "" ? null : Number(digits));
                  }}
                  error={Boolean(errors.mediaCount)}
                  helperText={
                    errors.mediaCount
                      ? t("dialogs.libraryItem.mediaCountError")
                      : t("dialogs.libraryItem.mediaCountHelperText")
                  }
                  slotProps={{ htmlInput: { min: 1, max: 99, step: 1, inputMode: "numeric" } }}
                />
              )}
            />
          </FormControl>
        ) : null}
        {watchedFormat === "physical" ? (
          <FormControl fullWidth sx={{ margin: "0 0 20px 0" }}>
            <Controller
              name="caseType"
              control={control}
              render={({ field }) => (
                <TextField
                  select
                  fullWidth
                  label={t("dialogs.libraryItem.caseTypeLabel")}
                  helperText={t("dialogs.libraryItem.caseTypeHelperText")}
                  value={field.value ?? "standard"}
                  onChange={(event) => field.onChange(event.target.value as CaseType)}
                >
                  {CASE_TYPE_OPTIONS.map((option) => (
                    <MenuItem key={option.value} value={option.value}>
                      {t(option.labelKey)}
                    </MenuItem>
                  ))}
                </TextField>
              )}
            />
          </FormControl>
        ) : null}
        {watchedFormat === "physical" && watchedCaseType !== "slipcase" ? (
          <FormControl fullWidth sx={{ margin: "0 0 20px 0" }}>
            <Controller
              name="outerSlipcase"
              control={control}
              render={({ field }) => (
                <FormControlLabel
                  control={
                    <Switch
                      checked={Boolean(field.value)}
                      onChange={(event) => field.onChange(event.target.checked)}
                      slotProps={{ input: { "aria-describedby": "outer-slipcase-help" } }}
                    />
                  }
                  label={t("dialogs.libraryItem.outerSlipcaseLabel")}
                />
              )}
            />
            <FormHelperText id="outer-slipcase-help" sx={{ mx: 0 }}>
              {t("dialogs.libraryItem.outerSlipcaseHelperText")}
            </FormHelperText>
          </FormControl>
        ) : null}
        {slipcaseFieldsApply && watchedPlatformId ? (
          <SlipcaseFields
            platformId={watchedPlatformId}
            copyId={coverCopy?.id ?? null}
            isSlipcase={watchedCaseType === "slipcase"}
            slipcaseCopyId={watchedSlipcaseCopyId ?? null}
            onSlipcaseChange={(copyId) => setValue("slipcaseCopyId", copyId)}
            contentIds={watchedSlipcaseContentIds ?? []}
            onContentsChange={(copyIds) => setValue("slipcaseContentIds", copyIds)}
            current={[
              ...(coverCopy?.slipcase ? [coverCopy.slipcase] : []),
              ...(coverCopy?.slipcaseContents ?? []),
            ]}
          />
        ) : null}
        {watchedFormat === "physical" && coverGameId != null ? (
          <CopyCoverField
            gameId={coverGameId}
            // Only a copy saved as physical has somewhere to keep a cover.
            copy={coverCopy?.format === "physical" ? coverCopy : null}
            gameShelf={gameShelf}
            slipcaseChosen={watchedCaseType === "slipcase" || Boolean(watchedOuterSlipcase)}
            disabled={isUploading}
          />
        ) : null}
        {watchedFormat === "physical" ? (
          <FormControl fullWidth sx={{ margin: "0 0 20px 0" }}>
            <Controller
              name="condition"
              control={control}
              render={({ field }) => (
                <TextField
                  select
                  fullWidth
                  label={t("dialogs.libraryItem.conditionLabel")}
                  helperText={t("dialogs.libraryItem.conditionHelperText")}
                  value={field.value ?? ""}
                  onChange={(event) =>
                    field.onChange(event.target.value === "" ? null : (event.target.value as CopyCondition))
                  }
                  // Show "None" when unset, rather than an empty box under the label.
                  slotProps={{ select: { displayEmpty: true }, inputLabel: { shrink: true } }}
                >
                  <MenuItem value="">
                    <em>{t("common.none")}</em>
                  </MenuItem>
                  {CONDITION_OPTIONS.map((option) => (
                    <MenuItem key={option.value} value={option.value}>
                      {t(option.labelKey)}
                    </MenuItem>
                  ))}
                </TextField>
              )}
            />
          </FormControl>
        ) : null}
        {romAllowed ? (
          <FormControl fullWidth sx={{ margin: "0 0 20px 0" }}>
            <FormLabel>{t("dialogs.libraryItem.romLabel")}</FormLabel>
            <Stack spacing={1} sx={{ mt: 1 }}>
              {existingRoms.map((rom) => {
                const draft = draftFor(rom);
                const replacementError = draft.replacement ? fileError(draft.replacement) : null;
                return (
                  <Box
                    key={rom.id}
                    data-testid={`rom-row-${rom.id}`}
                    sx={{ border: 1, borderColor: "divider", borderRadius: 1, p: 1 }}
                  >
                    <Stack direction="row" spacing={1} useFlexGap sx={{ alignItems: "center", flexWrap: "wrap" }}>
                      <Typography
                        variant="body2"
                        sx={{ wordBreak: "break-all", textDecoration: draft.remove ? "line-through" : undefined }}
                      >
                        {rom.originalFilename} ({formatFileSize(rom.sizeBytes)})
                      </Typography>
                      {rom.playable ? (
                        <Chip size="small" color="success" label={t("dialogs.libraryItem.romPlayable")} />
                      ) : (
                        <Chip
                          size="small"
                          variant="outlined"
                          label={`${t("dialogs.libraryItem.romNotPlayable")}: ${romUnplayableReasonLabel(rom)}`}
                        />
                      )}
                    </Stack>
                    {draft.replacement && !draft.remove && platformSupported ? (
                      <Typography variant="body2" sx={{ mt: 1, wordBreak: "break-all" }}>
                        {t("dialogs.libraryItem.romReplacing", {
                          name: draft.replacement.name,
                          size: formatFileSize(draft.replacement.size),
                        })}
                      </Typography>
                    ) : null}
                    {draft.remove ? (
                      <Typography variant="body2" color="warning.main" sx={{ mt: 1 }}>
                        {t("dialogs.libraryItem.romWillBeRemoved")}
                      </Typography>
                    ) : null}
                    <Stack direction="row" spacing={1} useFlexGap sx={{ mt: 1, alignItems: "center", flexWrap: "wrap" }}>
                      {labelField(draft.label, (label) => updateDraft(rom, { label }), draft.remove)}
                      {draft.remove ? (
                        <Button size="small" disabled={isUploading} onClick={() => updateDraft(rom, { remove: false })}>
                          {t("dialogs.libraryItem.romUndoRemoveButton")}
                        </Button>
                      ) : (
                        <>
                          {!platformSupported ? null : draft.replacement ? (
                            <Button
                              size="small"
                              disabled={isUploading}
                              onClick={() => updateDraft(rom, { replacement: null })}
                            >
                              {t("common.cancel")}
                            </Button>
                          ) : (
                            <Button
                              size="small"
                              startIcon={<UploadFileIcon />}
                              disabled={isUploading}
                              onClick={() => pickFiles(rom.id)}
                            >
                              {t("dialogs.libraryItem.romReplaceButton")}
                            </Button>
                          )}
                          <Button
                            size="small"
                            startIcon={<DownloadIcon />}
                            disabled={isUploading || downloadingRomId === rom.id}
                            onClick={() => void handleDownload(rom)}
                          >
                            {t("dialogs.libraryItem.romDownloadButton")}
                          </Button>
                          <Button
                            size="small"
                            color="error"
                            disabled={isUploading}
                            onClick={() => updateDraft(rom, { remove: true, replacement: null })}
                          >
                            {t("dialogs.libraryItem.romRemoveButton")}
                          </Button>
                        </>
                      )}
                    </Stack>
                    {replacementError && !draft.remove && platformSupported ? (
                      <FormHelperText error>{replacementError}</FormHelperText>
                    ) : null}
                  </Box>
                );
              })}
              {(platformSupported ? newRoms : []).map((draft) => {
                const error = fileError(draft.file);
                return (
                  <Box key={draft.key} sx={{ border: 1, borderColor: "divider", borderRadius: 1, p: 1 }}>
                    <Typography variant="body2" sx={{ wordBreak: "break-all" }}>
                      {t("dialogs.libraryItem.romSelected", {
                        name: draft.file.name,
                        size: formatFileSize(draft.file.size),
                      })}
                    </Typography>
                    <Stack direction="row" spacing={1} useFlexGap sx={{ mt: 1, alignItems: "center", flexWrap: "wrap" }}>
                      {labelField(draft.label, (label) =>
                        setNewRoms((roms) => roms.map((r) => (r.key === draft.key ? { ...r, label } : r)))
                      )}
                      <Button
                        size="small"
                        disabled={isUploading}
                        onClick={() => setNewRoms((roms) => roms.filter((r) => r.key !== draft.key))}
                      >
                        {t("common.cancel")}
                      </Button>
                    </Stack>
                    {error ? <FormHelperText error>{error}</FormHelperText> : null}
                  </Box>
                );
              })}
            </Stack>
            {platformSupported ? (
              <Box sx={{ display: "flex", gap: 1, mt: 1, flexWrap: "wrap" }}>
                <Button
                  variant="outlined"
                  size="small"
                  startIcon={<UploadFileIcon />}
                  disabled={isUploading}
                  onClick={() => pickFiles("new")}
                >
                  {existingRoms.length > 0 || newRoms.length > 0
                    ? t("dialogs.libraryItem.romAddButton")
                    : t("dialogs.libraryItem.romChooseButton")}
                </Button>
              </Box>
            ) : (
              <Alert severity="info" sx={{ mt: 1 }}>
                {selectedPlatform
                  ? t("dialogs.libraryItem.romUnsupportedPlatformNote", { platform: selectedPlatform.name })
                  : t("dialogs.libraryItem.romChoosePlatformNote")}
              </Alert>
            )}
            <input
              ref={romInputRef}
              type="file"
              hidden
              multiple
              data-testid="rom-file-input"
              accept={allowedRomExtensions.map((ext) => `.${ext}`).join(",")}
              onChange={(event) => {
                const files = Array.from(event.target.files ?? []);
                const target = pickTarget.current;
                pickTarget.current = "new";
                // Reset so picking the same file again still fires onChange.
                event.target.value = "";
                if (files.length === 0) return;
                if (target === "new") {
                  setNewRoms((roms) => [
                    ...roms,
                    ...files.map((file) => ({ key: nextNewRomKey.current++, file, label: "" })),
                  ]);
                } else {
                  const rom = existingRoms.find((candidate) => candidate.id === target);
                  if (rom) updateDraft(rom, { replacement: files[0] });
                }
              }}
            />
            {platformSupported ? <FormHelperText>{t("dialogs.libraryItem.romHelperText")}</FormHelperText> : null}
            {isUploading ? (
              <Box sx={{ mt: 1 }}>
                <LinearProgress variant="determinate" value={Math.round(uploadProgress * 100)} />
                <Typography variant="caption">
                  {uploadStep && uploadStep.total > 1
                    ? t("dialogs.libraryItem.romUploadingOf", {
                        current: uploadStep.current,
                        total: uploadStep.total,
                        percent: Math.round(uploadProgress * 100),
                      })
                    : t("dialogs.libraryItem.romUploading", { percent: Math.round(uploadProgress * 100) })}
                </Typography>
              </Box>
            ) : null}
          </FormControl>
        ) : null}
        {romsWillBeRemoved ? (
          <Alert severity="warning" sx={{ mb: 2 }}>
            {t("dialogs.libraryItem.romFormatChangeWarning", {
              count: existingRoms.length,
              name: existingRoms.map((rom) => rom.originalFilename).join(", "),
            })}
          </Alert>
        ) : null}
        {lostSaveStates > 0 || losesInGameSave ? (
          <Alert severity="warning" sx={{ mb: 2 }}>
            {t("dialogs.libraryItem.romSavesWillBeDeleted", {
              details: [
                lostSaveStates > 0 ? t("dialogs.libraryItem.romSaveStateCount", { count: lostSaveStates }) : null,
                losesInGameSave ? t("dialogs.libraryItem.romInGameSave") : null,
              ]
                .filter(Boolean)
                .join(t("dialogs.libraryItem.romSavesJoiner")),
            })}
          </Alert>
        ) : null}
        {showEditableStorefront ? (
          <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
            <Controller
              name="digitalStorefront"
              control={control}
              render={({ field }) => (
                <AutocompleteSelect<string>
                  label={t("dialogs.libraryItem.digitalStorefrontLabel")}
                  options={storefrontChoices(digitalStorefrontOptions, field.value, defaultValues?.digitalStorefront)}
                  value={field.value || null}
                  onChange={(value) => field.onChange(value ?? "")}
                  getOptionLabel={(value) => value}
                />
              )}
            />
          </FormControl>
        ) : fixedStorefront != null ? (
          // Every non-PC-family digital platform has exactly one real storefront — shown
          // as a disabled dropdown rather than editable, since there's nothing to choose.
          <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
            <Autocomplete
              disabled
              options={[fixedStorefront]}
              value={fixedStorefront}
              renderInput={(params) => (
                <TextField {...params} label={t("dialogs.libraryItem.digitalStorefrontLabel")} />
              )}
            />
          </FormControl>
        ) : null}
        {showGogInstallers && gogInstallersGameId != null ? (
          <FormControl fullWidth sx={{ margin: "0 0 20px 0" }}>
            <FormLabel>{t("dialogs.libraryItem.gogInstallersLabel")}</FormLabel>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5, mb: 1.5 }}>
              {t("dialogs.libraryItem.gogInstallersHelperText")}
            </Typography>
            <GogInstallersList gameId={gogInstallersGameId} enabled={open} />
          </FormControl>
        ) : null}
        <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
          <Controller
            name="edition"
            control={control}
            render={({ field }) => (
              <TextField
                fullWidth
                label={t("dialogs.libraryItem.editionLabel")}
                helperText={t("dialogs.libraryItem.editionHelperText")}
                value={field.value ?? ""}
                onChange={(event) => field.onChange(event.target.value)}
              />
            )}
          />
        </FormControl>
        {status === "owned" ? (
          <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
            <Controller
              name="price"
              control={control}
              render={({ field }) => (
                <TextField
                  fullWidth
                  type="number"
                  label={t("dialogs.libraryItem.priceLabel")}
                  value={field.value ?? ""}
                  onChange={(event) =>
                    field.onChange(event.target.value === "" ? undefined : Number(event.target.value))
                  }
                  slotProps={{
                    input: {
                      startAdornment: <InputAdornment position="start">{getCurrencySymbol(currency)}</InputAdornment>,
                    },
                  }}
                />
              )}
            />
          </FormControl>
        ) : null}
        {status === "owned" ? (
          <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
            <Controller
              name="acquiredAt"
              control={control}
              render={({ field }) => (
                <TextField
                  fullWidth
                  type="date"
                  label={t("dialogs.libraryItem.acquiredAtLabel")}
                  helperText={t("dialogs.libraryItem.acquiredAtHelperText")}
                  value={field.value ?? ""}
                  onChange={(event) => field.onChange(event.target.value)}
                  slotProps={{ inputLabel: { shrink: true } }}
                />
              )}
            />
          </FormControl>
        ) : null}
        {status === "owned"
          ? COPY_TEXT_FIELDS.map(({ name, labelKey, helperKey, maxLength }) => (
              <FormControl key={name} fullWidth sx={{ margin: "10px 0 20px 0" }}>
                <Controller
                  name={name}
                  control={control}
                  render={({ field }) => {
                    const suggestions = copyFieldSuggestions[name];
                    const fieldProps = {
                      fullWidth: true,
                      label: t(`dialogs.libraryItem.${labelKey}`),
                      error: Boolean(errors[name]),
                      helperText: errors[name]
                        ? t("dialogs.libraryItem.textTooLong", { max: maxLength })
                        : t(`dialogs.libraryItem.${helperKey}`),
                    };
                    if (!suggestions) {
                      return (
                        <TextField
                          {...fieldProps}
                          value={field.value ?? ""}
                          onChange={(event) => field.onChange(event.target.value)}
                          slotProps={{ htmlInput: { maxLength } }}
                        />
                      );
                    }
                    // Free text with suggestions (the values used before), with inputValue controlled so the typed text and the form value never drift.
                    return (
                      <Autocomplete
                        freeSolo
                        options={suggestions}
                        value={field.value || null}
                        inputValue={field.value ?? ""}
                        onChange={(_event, value) => field.onChange(value ?? "")}
                        onInputChange={(_event, value, reason) => {
                          if (reason === "input" || reason === "clear") field.onChange(value);
                        }}
                        renderInput={(params) => (
                          <TextField
                            {...params}
                            {...fieldProps}
                            slotProps={{ ...params.slotProps, htmlInput: { ...params.slotProps.htmlInput, maxLength } }}
                          />
                        )}
                      />
                    );
                  }}
                />
              </FormControl>
            ))
          : null}
        {status === "owned" ? (
          <WhereaboutsFields
            value={whereaboutsValue}
            onChange={(patch) => {
              if (patch.whereabouts !== undefined) setValue("whereabouts", patch.whereabouts, { shouldDirty: true });
              if (patch.whereaboutsTo !== undefined) setValue("whereaboutsTo", patch.whereaboutsTo, { shouldDirty: true });
              if (patch.whereaboutsDate !== undefined)
                setValue("whereaboutsDate", patch.whereaboutsDate, { shouldDirty: true });
              if ("soldPrice" in patch) setValue("soldPrice", patch.soldPrice, { shouldDirty: true });
            }}
          />
        ) : null}
        {status === "wishlist" && showTrackForSales ? (
          <FormControl fullWidth sx={{ margin: "10px 0 0 0" }}>
            <Controller
              name="trackForSales"
              control={control}
              render={({ field }) => (
                <FormControlLabel
                  control={
                    <Checkbox checked={field.value ?? false} onChange={(event) => field.onChange(event.target.checked)} />
                  }
                  label={t("dialogs.libraryItem.trackForSalesLabel")}
                />
              )}
            />
          </FormControl>
        ) : null}
        {status === "wishlist" && showTrackForSales && watchedTrackForSales ? (
          <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
            <Controller
              name="targetPrice"
              control={control}
              render={({ field }) => (
                <TextField
                  fullWidth
                  type="number"
                  label={t("dialogs.libraryItem.targetPriceLabel")}
                  helperText={t("dialogs.libraryItem.targetPriceHelperText")}
                  value={field.value ?? ""}
                  onChange={(event) =>
                    field.onChange(
                      event.target.value === "" ? undefined : Number(event.target.value)
                    )
                  }
                  slotProps={{
                    input: {
                      startAdornment: <InputAdornment position="start">{getCurrencySymbol(currency)}</InputAdornment>,
                    },
                  }}
                />
              )}
            />
          </FormControl>
        ) : null}
        <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
          <Controller
            name="regionId"
            control={control}
            render={({ field }) => (
              <Autocomplete<SelectOption>
                options={regionOptions}
                getOptionLabel={(option) => option.label}
                isOptionEqualToValue={(option, value) => option.value === value.value}
                value={regionOptions.find((option) => option.value === field.value) ?? noneOption}
                onChange={(_event, option) => field.onChange(option?.value ?? null)}
                renderInput={(params: AutocompleteRenderInputParams) => (
                  <TextField {...params} label={t("dialogs.libraryItem.regionLabel")} />
                )}
              />
            )}
          />
        </FormControl>
        <FormControl fullWidth sx={{ margin: "10px 0 20px 0" }}>
          <Controller
            name="ratingBoard"
            control={control}
            render={({ field }) => (
              <Autocomplete<RatingBoardOption>
                options={ratingBoardOptions}
                getOptionLabel={(option) => option.label}
                isOptionEqualToValue={(option, value) => option.value === value.value}
                value={
                  ratingBoardOptions.find((option) => option.value === field.value) ??
                  ratingBoardOptions[0]
                }
                onChange={(_event, option) => field.onChange(option?.value ?? null)}
                renderInput={(params: AutocompleteRenderInputParams) => (
                  <TextField {...params} label={t("dialogs.libraryItem.ratingBoardLabel")} />
                )}
              />
            )}
          />
        </FormControl>
        <FormControl fullWidth sx={{ margin: "10px 0 0 0" }}>
          <Controller
            name="notes"
            control={control}
            render={({ field }) => (
              <TextField
                fullWidth
                multiline
                minRows={2}
                label={t("dialogs.libraryItem.notesLabel")}
                value={field.value ?? ""}
                onChange={(event) => field.onChange(event.target.value)}
              />
            )}
          />
        </FormControl>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} color="primary" disabled={isUploading}>
          {t("common.cancel")}
        </Button>
        <Button
          onClick={handleSubmit(handleFormSubmit)}
          color="primary"
          disabled={isUploading || hasFileError}
        >
          {submitLabel}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default LibraryItemDialog;
