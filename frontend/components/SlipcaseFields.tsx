import Autocomplete from "@mui/material/Autocomplete";
import Box from "@mui/material/Box";
import FormControl from "@mui/material/FormControl";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useTranslation } from "react-i18next";
import type { SlipcaseCopy } from "../api/types";
import { useSlipcaseCopies, useSlipcases } from "../hooks/useSlipcases";
import AutocompleteSelect from "./AutocompleteSelect";

interface SlipcaseFieldsProps {
  platformId: number;
  // The copy being edited, never offered to itself; null while adding one.
  copyId: number | null;
  isSlipcase: boolean;
  slipcaseCopyId: number | null;
  onSlipcaseChange: (copyId: number | null) => void;
  contentIds: number[];
  onContentsChange: (copyIds: number[]) => void;
  // What the saved copy is linked to now: the lists leave out sold, traded and lost copies, and
  // those must not drop out of a slipcase just because it was edited.
  current?: SlipcaseCopy[];
}

const copyName = (copy: SlipcaseCopy) =>
  copy.edition ? `${copy.game.name} (${copy.edition})` : copy.game.name;

function withCurrent(listed: SlipcaseCopy[] | undefined, current: SlipcaseCopy[], selfId: number | null) {
  const byId = new Map([...(listed ?? []), ...current].map((copy) => [copy.copyId, copy]));
  if (selfId != null) byId.delete(selfId);
  return [...byId.values()];
}

// In the copy form with the Game Shelf lab on, for an owned physical copy: the slipcase it's
// kept in (only once there's one on its platform) or, for a slipcase, the games inside.
const SlipcaseFields = ({
  platformId,
  copyId,
  isSlipcase,
  slipcaseCopyId,
  onSlipcaseChange,
  contentIds,
  onContentsChange,
  current = [],
}: SlipcaseFieldsProps) => {
  const { t } = useTranslation();
  const { data: slipcases } = useSlipcases(platformId);
  const { data: copies } = useSlipcaseCopies(platformId, isSlipcase);

  if (!isSlipcase) {
    const options = withCurrent(
      slipcases,
      current.filter((copy) => copy.copyId === slipcaseCopyId),
      copyId
    );
    if (options.length === 0) return null;
    return (
      <FormControl fullWidth sx={{ margin: "0 0 20px 0" }}>
        <AutocompleteSelect<SlipcaseCopy>
          label={t("dialogs.libraryItem.inSlipcaseLabel")}
          helperText={t("dialogs.libraryItem.inSlipcaseHelperText")}
          options={options}
          value={options.find((copy) => copy.copyId === slipcaseCopyId) ?? null}
          onChange={(copy) => onSlipcaseChange(copy?.copyId ?? null)}
          getOptionLabel={copyName}
          isOptionEqualToValue={(option, value) => option.copyId === value.copyId}
        />
      </FormControl>
    );
  }

  const options = withCurrent(
    copies,
    current.filter((copy) => contentIds.includes(copy.copyId)),
    copyId
  );
  const slipcaseNames = new Map((slipcases ?? []).map((copy) => [copy.copyId, copy.game.name]));
  return (
    <FormControl fullWidth sx={{ margin: "0 0 20px 0" }}>
      <Autocomplete<SlipcaseCopy, true>
        multiple
        disableCloseOnSelect
        options={options}
        value={options.filter((copy) => contentIds.includes(copy.copyId))}
        onChange={(_event, chosen) => onContentsChange(chosen.map((copy) => copy.copyId))}
        getOptionLabel={copyName}
        // Two copies of one game can share a name.
        getOptionKey={(copy) => copy.copyId}
        isOptionEqualToValue={(option, value) => option.copyId === value.copyId}
        noOptionsText={t("dialogs.libraryItem.slipcaseContentsEmpty")}
        renderOption={({ key, ...props }, copy) => {
          // In another slipcase: choosing it moves it.
          const elsewhere =
            copy.slipcaseCopyId != null && copy.slipcaseCopyId !== copyId
              ? slipcaseNames.get(copy.slipcaseCopyId)
              : undefined;
          return (
            <li key={key} {...props}>
              <Box>
                {copyName(copy)}
                {elsewhere ? (
                  <Typography variant="caption" color="text.secondary" component="div">
                    {t("games.library.inSlipcase", { name: elsewhere })}
                  </Typography>
                ) : null}
              </Box>
            </li>
          );
        }}
        renderInput={(params) => (
          <TextField
            {...params}
            label={t("dialogs.libraryItem.slipcaseContentsLabel")}
            helperText={t("dialogs.libraryItem.slipcaseContentsHelperText")}
          />
        )}
      />
    </FormControl>
  );
};

export default SlipcaseFields;
