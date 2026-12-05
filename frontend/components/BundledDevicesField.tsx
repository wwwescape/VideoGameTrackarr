import Box from "@mui/material/Box";
import Checkbox from "@mui/material/Checkbox";
import FormControlLabel from "@mui/material/FormControlLabel";
import FormHelperText from "@mui/material/FormHelperText";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTranslation } from "react-i18next";

interface BundledDevicesFieldProps {
  // The devices currently picked in Linked devices, in the order they were picked.
  devices: { id: number; officialName: string }[];
  value: number[];
  onChange: (bundledDeviceIds: number[]) => void;
}

// Under Linked devices on the Add/Edit/Duplicate Accessory forms: which of those devices the
// accessory came bundled with (e.g. the controller in a console's box). Hidden until a device
// is linked, since only a linked device can be marked.
const BundledDevicesField = ({ devices, value, onChange }: BundledDevicesFieldProps) => {
  const { t } = useTranslation();
  if (devices.length === 0) return null;
  return (
    <Box sx={{ mt: 1 }}>
      <Typography variant="body2" color="text.secondary">
        {t("hardware.accessoryForm.bundledWithLabel")}
      </Typography>
      <Stack direction={{ xs: "column", sm: "row" }} sx={{ flexWrap: "wrap", columnGap: 2 }}>
        {devices.map((device) => (
          <FormControlLabel
            key={device.id}
            control={
              <Checkbox
                checked={value.includes(device.id)}
                onChange={(event) =>
                  onChange(
                    event.target.checked ? [...value, device.id] : value.filter((id) => id !== device.id)
                  )
                }
              />
            }
            label={device.officialName}
          />
        ))}
      </Stack>
      <FormHelperText sx={{ mt: 0 }}>{t("hardware.accessoryForm.bundledWithHelperText")}</FormHelperText>
    </Box>
  );
};

export default BundledDevicesField;
