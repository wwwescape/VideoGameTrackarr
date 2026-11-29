import RefreshIcon from "@mui/icons-material/Refresh";
import Button from "@mui/material/Button";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "react-toastify";
import { lookUpPlayerCountsAgain } from "../api/localPlayerCounts";
import { useJobStatus } from "../hooks/useIgdbImport";
import { jobsQueryKey } from "../hooks/useJobs";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import { JobCard } from "./JobsSection";
import { withLab } from "./LabGate";
import SettingsFrame from "./SettingsFrame";
import { SettingRow, SettingsColumn, SettingsGroup } from "./SettingsLayout";

const PLAYERS_FILL_JOB_ID = "players_fill";

// Settings → Local Player Counts (Local Player Counts lab): where the Players filter's count
// comes from, and the job that fills in the ones IGDB doesn't have. The job lives here rather
// than on Settings → Jobs, so it's only there while the lab is on.
const LocalPlayerCountsSettingsPage = () => {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const { data: job } = useJobStatus(PLAYERS_FILL_JOB_ID);
  const lookUpAgain = useMutation({
    mutationFn: lookUpPlayerCountsAgain,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: jobsQueryKey }),
    onError: (error) => {
      console.error("Error starting the player count lookup:", error);
      toast.error(t("settings.localPlayerCounts.lookUpAgainError"), TOAST_OPTIONS);
    },
  });
  const running = job?.run.status === "running";

  return (
    <SettingsFrame description={t("settings.localPlayerCounts.description")}>
      <SettingsColumn>
        {job && <JobCard job={job} />}
        {job && (
          <SettingsGroup title={t("settings.localPlayerCounts.lookUpAgainHeading")}>
            <SettingRow description={t("settings.localPlayerCounts.lookUpAgainHelp")}>
              <Button
                variant="outlined"
                startIcon={<RefreshIcon />}
                disabled={running || lookUpAgain.isPending}
                onClick={() => lookUpAgain.mutate()}
              >
                {t("settings.localPlayerCounts.lookUpAgain")}
              </Button>
            </SettingRow>
          </SettingsGroup>
        )}
      </SettingsColumn>
    </SettingsFrame>
  );
};

export default withLab("local_player_counts", LocalPlayerCountsSettingsPage);
