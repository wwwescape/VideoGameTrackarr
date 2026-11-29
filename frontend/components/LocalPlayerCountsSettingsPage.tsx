import { useTranslation } from "react-i18next";
import { useJobStatus } from "../hooks/useIgdbImport";
import { JobCard } from "./JobsSection";
import { withLab } from "./LabGate";
import SettingsFrame from "./SettingsFrame";
import { SettingsColumn } from "./SettingsLayout";

const PLAYERS_FILL_JOB_ID = "players_fill";

// Settings → Local Player Counts (Local Player Counts lab): where the Players filter's count
// comes from, and the job that fills in the ones IGDB doesn't have. The job lives here rather
// than on Settings → Jobs, so it's only there while the lab is on.
const LocalPlayerCountsSettingsPage = () => {
  const { t } = useTranslation();
  const { data: job } = useJobStatus(PLAYERS_FILL_JOB_ID);

  return (
    <SettingsFrame description={t("settings.localPlayerCounts.description")}>
      <SettingsColumn>{job && <JobCard job={job} />}</SettingsColumn>
    </SettingsFrame>
  );
};

export default withLab("local_player_counts", LocalPlayerCountsSettingsPage);
