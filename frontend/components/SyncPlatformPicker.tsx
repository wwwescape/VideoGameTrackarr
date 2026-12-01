import { useId } from "react";
import FormControl from "@mui/material/FormControl";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Select from "@mui/material/Select";
import { usePlatforms } from "../hooks/usePlatforms";

interface SyncPlatformPickerProps {
  label: string;
  defaultLabel: string;
  value: number | null;
  onChange: (platformId: number | null) => void;
  disabled?: boolean;
}

// Which platform newly imported/synced games from one store land on. The first
// option is the store default (null) and the rest are the library's platforms,
// name-ordered by usePlatforms. Presentational only: the parent owns the value
// and saves it.
const SyncPlatformPicker = ({
  label,
  defaultLabel,
  value,
  onChange,
  disabled,
}: SyncPlatformPickerProps) => {
  const labelId = useId();
  const { data: platforms } = usePlatforms();

  return (
    <FormControl fullWidth>
      <InputLabel id={labelId}>{label}</InputLabel>
      <Select
        labelId={labelId}
        label={label}
        value={value ?? "default"}
        onChange={(event) => {
          const next = event.target.value;
          onChange(next === "default" ? null : Number(next));
        }}
        disabled={disabled}
      >
        <MenuItem value="default">{defaultLabel}</MenuItem>
        {(platforms ?? []).map((platform) => (
          <MenuItem key={platform.id} value={platform.id}>
            {platform.name}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
};

export default SyncPlatformPicker;
