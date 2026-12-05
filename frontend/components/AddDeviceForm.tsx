import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { toast } from "react-toastify";
import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import InputAdornment from "@mui/material/InputAdornment";
import Paper from "@mui/material/Paper";
import TextField from "@mui/material/TextField";
import type { CopyCondition, LibraryStatus, RatingBoard } from "../api/types";
import { useCreateDevice } from "../hooks/useDevice";
import { useColors, useStorageVariants } from "../hooks/useHardwareLookups";
import { useCurrency } from "../theme/CurrencyProvider";
import { getCurrencySymbol } from "../utils/currency";
import { RATING_BOARD_LABELS } from "../utils/hardwareLabels";
import { CONDITIONS, conditionLabelKey } from "../utils/conditions";
import WhereaboutsFields, {
  EMPTY_WHEREABOUTS,
  whereaboutsInput,
  type WhereaboutsValue,
} from "./WhereaboutsFields";
import { hardwareIdentifier } from "../utils/identifiers";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import AutocompleteSelect from "./AutocompleteSelect";
import DevicePredefinedFields, { type DevicePredefinedValues } from "./DevicePredefinedFields";
import FreeSoloLookupField from "./FreeSoloLookupField";

const EMPTY_PREDEFINED: DevicePredefinedValues = {
  manufacturer: "",
  deviceType: "",
  hardwarePlatform: "",
  suggestedOfficialName: "",
  hardwareReferenceEntryId: null,
};

interface StatusOption {
  value: LibraryStatus;
  label: string;
}

interface ConditionOption {
  value: CopyCondition;
  labelKey: string;
}

const CONDITION_OPTIONS: ConditionOption[] = CONDITIONS.map((value) => ({ value, labelKey: conditionLabelKey(value) }));

interface RatingBoardOption {
  value: RatingBoard | null;
  label: string;
}

const AddDeviceForm = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const createDevice = useCreateDevice();
  const { data: storageVariants } = useStorageVariants();
  const { data: colors } = useColors();
  const { currency } = useCurrency();

  const [predefined, setPredefined] = useState<DevicePredefinedValues>(EMPTY_PREDEFINED);
  const [officialName, setOfficialName] = useState("");
  const [nameTouched, setNameTouched] = useState(false);
  const [model, setModel] = useState("");
  const [revision, setRevision] = useState("");
  const [storageVariant, setStorageVariant] = useState("");
  const [ratingBoard, setRatingBoard] = useState<RatingBoard | null>(null);
  const [color, setColor] = useState("");
  const [serialNumber, setSerialNumber] = useState("");
  const [price, setPrice] = useState("");
  const [status, setStatus] = useState<LibraryStatus>("owned");
  const [condition, setCondition] = useState<CopyCondition | null>(null);
  // Where the copy is (owned only): loaned, sold, traded or lost, and the details.
  const [whereaboutsValue, setWhereaboutsValue] = useState<WhereaboutsValue>(EMPTY_WHEREABOUTS);
  const [notes, setNotes] = useState("");

  const STATUS_OPTIONS: StatusOption[] = [
    { value: "owned", label: t("hardware.deviceForm.statusOwned") },
    { value: "wishlist", label: t("hardware.deviceForm.statusWishlist") },
  ];

  const RATING_BOARD_OPTIONS: RatingBoardOption[] = [
    { value: null, label: t("common.none") },
    ...Object.entries(RATING_BOARD_LABELS).map(([value, label]) => ({ value: value as RatingBoard, label })),
  ];

  useEffect(() => {
    if (!nameTouched) {
      setOfficialName(predefined.suggestedOfficialName);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [predefined.suggestedOfficialName]);

  const handleSubmit = async () => {
    if (
      !predefined.manufacturer.trim() ||
      !predefined.hardwarePlatform.trim() ||
      !predefined.deviceType.trim() ||
      !officialName.trim()
    ) {
      toast.error(t("hardware.addDevice.validationError"), TOAST_OPTIONS);
      return;
    }
    try {
      const device = await createDevice.mutateAsync({
        manufacturer: predefined.manufacturer.trim(),
        deviceType: predefined.deviceType.trim(),
        hardwarePlatform: predefined.hardwarePlatform.trim() || null,
        officialName: officialName.trim(),
        model: model.trim() || null,
        revision: revision.trim() || null,
        storageVariant: storageVariant.trim() || null,
        color: color.trim() || null,
        ratingBoard,
        hardwareReferenceEntryId: predefined.hardwareReferenceEntryId,
        ownership: {
          status,
          condition,
          ...(status === "owned" ? whereaboutsInput(whereaboutsValue) : {}),
          serialNumber: serialNumber.trim() || null,
          purchasePrice: price.trim() ? Number(price) : null,
          notes: notes.trim() || null,
        },
      });
      toast.success(t("hardware.addDevice.addedSuccess"), TOAST_OPTIONS);
      navigate(`/hardware/device/${hardwareIdentifier(device.officialName, device.uuid)}`, { replace: true });
    } catch (error) {
      console.error("Error adding device:", error);
      toast.error(t("hardware.addDevice.addError"), TOAST_OPTIONS);
    }
  };

  return (
    <Paper sx={{ p: { xs: 1.5, sm: 2 }, borderRadius: 2 }}>
      <Grid container spacing={2.5}>
        <Grid size={12}>
          <DevicePredefinedFields
            onChange={(values) => {
              setPredefined(values);
              setNameTouched(false);
            }}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <TextField
            label={t("hardware.deviceForm.officialNameLabel")}
            required
            fullWidth
            value={officialName}
            onChange={(event) => {
              setOfficialName(event.target.value);
              setNameTouched(true);
            }}
            helperText={t("hardware.addDevice.officialNameHelperText")}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <TextField
            label={t("hardware.deviceForm.editionLabel")}
            fullWidth
            disabled
            value=""
            helperText={t("hardware.deviceForm.comingSoonHelperText")}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <TextField
            label={t("hardware.deviceForm.modelNumberLabel")}
            fullWidth
            value={model}
            onChange={(event) => setModel(event.target.value)}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <TextField
            label={t("hardware.deviceForm.serialNumberLabel")}
            fullWidth
            value={serialNumber}
            onChange={(event) => setSerialNumber(event.target.value)}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <FreeSoloLookupField
            label={t("hardware.deviceForm.colorLabel")}
            options={colors ?? []}
            value={color}
            onChange={setColor}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <FreeSoloLookupField
            label={t("hardware.deviceForm.storageLabel")}
            options={storageVariants ?? []}
            value={storageVariant}
            onChange={setStorageVariant}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <TextField
            label={t("hardware.deviceForm.revisionLabel")}
            fullWidth
            value={revision}
            onChange={(event) => setRevision(event.target.value)}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <AutocompleteSelect<RatingBoardOption>
            label={t("hardware.deviceForm.ratingsBoardLabel")}
            fullWidth
            options={RATING_BOARD_OPTIONS}
            value={RATING_BOARD_OPTIONS.find((option) => option.value === ratingBoard) ?? null}
            getOptionLabel={(option) => option.label}
            isOptionEqualToValue={(option, val) => option.value === val.value}
            disableClearable
            onChange={(newValue) => setRatingBoard(newValue?.value ?? null)}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <TextField
            type="number"
            label={t("hardware.deviceForm.priceLabel")}
            fullWidth
            value={price}
            onChange={(event) => setPrice(event.target.value)}
            slotProps={{
              input: { startAdornment: <InputAdornment position="start">{getCurrencySymbol(currency)}</InputAdornment> },
            }}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }} />
        <Grid size={{ xs: 12, sm: 6 }}>
          <AutocompleteSelect<StatusOption>
            label={t("hardware.deviceForm.statusLabel")}
            fullWidth
            options={STATUS_OPTIONS}
            value={STATUS_OPTIONS.find((option) => option.value === status) ?? null}
            getOptionLabel={(option) => option.label}
            isOptionEqualToValue={(option, val) => option.value === val.value}
            disableClearable
            onChange={(newValue) => {
              const newStatus = newValue!.value;
              setStatus(newStatus);
              if (newStatus !== "owned") {
                setCondition(null);
              }
            }}
          />
        </Grid>
        {status === "owned" ? (
          <Grid size={{ xs: 12, sm: 6 }}>
            <AutocompleteSelect<ConditionOption>
              label={t("hardware.deviceForm.conditionLabel")}
              fullWidth
              options={CONDITION_OPTIONS}
              value={CONDITION_OPTIONS.find((option) => option.value === condition) ?? null}
              getOptionLabel={(option) => t(option.labelKey)}
              isOptionEqualToValue={(option, val) => option.value === val.value}
              onChange={(newValue) => setCondition(newValue?.value ?? null)}
            />
          </Grid>
        ) : (
          <Grid size={{ xs: 12, sm: 6 }} />
        )}
        {status === "owned" ? (
          <Grid size={12}>
            <WhereaboutsFields
              value={whereaboutsValue}
              onChange={(patch) => setWhereaboutsValue((current) => ({ ...current, ...patch }))}
            />
          </Grid>
        ) : null}
        <Grid size={12}>
          <TextField
            label={t("hardware.deviceForm.notesLabel")}
            fullWidth
            multiline
            minRows={3}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
          />
        </Grid>
        <Grid size={12}>
          <Button variant="contained" onClick={() => void handleSubmit()} disabled={createDevice.isPending}>
            {t("hardware.addDevice.submitButton")}
          </Button>
        </Grid>
      </Grid>
    </Paper>
  );
};

export default AddDeviceForm;
