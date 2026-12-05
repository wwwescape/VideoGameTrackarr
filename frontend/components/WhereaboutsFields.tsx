import Autocomplete from "@mui/material/Autocomplete";
import InputAdornment from "@mui/material/InputAdornment";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import { useTranslation } from "react-i18next";
import type { Whereabouts } from "../api/types";
import { useCopyValues } from "../hooks/useLibrary";
import { useCurrency } from "../theme/CurrencyProvider";
import { getCurrencySymbol } from "../utils/currency";
import {
  WHEREABOUTS,
  hasRecipient,
  hasSoldPrice,
  hasWhereaboutsDate,
  whereaboutsLabelKey,
} from "../utils/whereabouts";

export interface WhereaboutsValue {
  whereabouts: Whereabouts;
  whereaboutsTo: string;
  // yyyy-mm-dd, or "" when not set.
  whereaboutsDate: string;
  soldPrice: number | undefined;
}

export const EMPTY_WHEREABOUTS: WhereaboutsValue = {
  whereabouts: "in_collection",
  whereaboutsTo: "",
  whereaboutsDate: "",
  soldPrice: undefined,
};

// What a saved copy's fields look like in the form.
export function whereaboutsValueOf(copy: {
  whereabouts?: Whereabouts | null;
  whereaboutsTo?: string | null;
  whereaboutsDate?: string | null;
  soldPrice?: number | null;
}): WhereaboutsValue {
  return {
    whereabouts: copy.whereabouts ?? "in_collection",
    whereaboutsTo: copy.whereaboutsTo ?? "",
    whereaboutsDate: copy.whereaboutsDate ?? "",
    soldPrice: copy.soldPrice ?? undefined,
  };
}

// What to send: the extras that don't apply go as null, so an update clears them (the backend
// clears them too, WhereaboutsMixin).
export function whereaboutsInput(value: WhereaboutsValue) {
  return {
    whereabouts: value.whereabouts,
    whereaboutsTo: hasRecipient(value.whereabouts) ? value.whereaboutsTo.trim() || null : null,
    whereaboutsDate: hasWhereaboutsDate(value.whereabouts) ? value.whereaboutsDate || null : null,
    soldPrice: hasSoldPrice(value.whereabouts) ? (value.soldPrice ?? null) : null,
  };
}

interface WhereaboutsFieldsProps {
  value: WhereaboutsValue;
  onChange: (patch: Partial<WhereaboutsValue>) => void;
}

// Where an owned game copy, console or accessory is, and the extras that value takes: To (a
// person or store, suggested from names used before) for Loaned/Sold/Traded, a date for all but
// In collection, and Sold for on Sold.
const WhereaboutsFields = ({ value, onChange }: WhereaboutsFieldsProps) => {
  const { t } = useTranslation();
  const { currency } = useCurrency();
  const { data: copyValues } = useCopyValues();
  const { whereabouts } = value;

  return (
    <Stack spacing={2.5} sx={{ margin: "10px 0 20px 0" }}>
      <TextField
        select
        fullWidth
        label={t("dialogs.whereabouts.label")}
        helperText={t("dialogs.whereabouts.helperText")}
        value={whereabouts}
        onChange={(event) => onChange({ whereabouts: event.target.value as Whereabouts })}
      >
        {WHEREABOUTS.map((option) => (
          <MenuItem key={option} value={option}>
            {t(whereaboutsLabelKey(option))}
          </MenuItem>
        ))}
      </TextField>
      {hasRecipient(whereabouts) ? (
        <Autocomplete
          freeSolo
          options={copyValues?.whereaboutsTo ?? []}
          value={value.whereaboutsTo || null}
          inputValue={value.whereaboutsTo}
          onChange={(_event, next) => onChange({ whereaboutsTo: next ?? "" })}
          onInputChange={(_event, next, reason) => {
            if (reason === "input" || reason === "clear") onChange({ whereaboutsTo: next });
          }}
          renderInput={(params) => (
            <TextField
              {...params}
              fullWidth
              label={t(`dialogs.whereabouts.toLabel.${whereabouts}`)}
              helperText={t("dialogs.whereabouts.toHelperText")}
              slotProps={{ ...params.slotProps, htmlInput: { ...params.slotProps.htmlInput, maxLength: 255 } }}
            />
          )}
        />
      ) : null}
      {hasWhereaboutsDate(whereabouts) ? (
        <TextField
          fullWidth
          type="date"
          label={t(`dialogs.whereabouts.dateLabel.${whereabouts}`)}
          value={value.whereaboutsDate}
          onChange={(event) => onChange({ whereaboutsDate: event.target.value })}
          slotProps={{ inputLabel: { shrink: true } }}
        />
      ) : null}
      {hasSoldPrice(whereabouts) ? (
        <TextField
          fullWidth
          type="number"
          label={t("dialogs.whereabouts.soldPriceLabel")}
          value={value.soldPrice ?? ""}
          onChange={(event) =>
            onChange({ soldPrice: event.target.value === "" ? undefined : Number(event.target.value) })
          }
          slotProps={{
            htmlInput: { min: 0, step: "0.01" },
            input: { startAdornment: <InputAdornment position="start">{getCurrencySymbol(currency)}</InputAdornment> },
          }}
        />
      ) : null}
    </Stack>
  );
};

export default WhereaboutsFields;
