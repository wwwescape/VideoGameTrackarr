import { useTranslation } from "react-i18next";
import { useJobStatus } from "../hooks/useIgdbImport";
import ConnectorsSection from "./ConnectorsSection";
import { JobCard } from "./JobsSection";
import { withLab } from "./LabGate";
import SettingsFrame from "./SettingsFrame";
import { SettingsColumn } from "./SettingsLayout";

const NINTENDO_TITLEDB_JOB_ID = "nintendo_titledb";

// Settings → Connectors (Connectors lab): the connectors other software syncs games into, and
// the job that keeps the Nintendo title list the Switch connector reads. The job lives here
// rather than on Settings → Jobs, so it's only there while the lab is on.
const ConnectorsSettingsPage = () => {
  const { t } = useTranslation();
  const { data: titledbJob } = useJobStatus(NINTENDO_TITLEDB_JOB_ID);

  return (
    <SettingsFrame description={t("settings.connectors.description")}>
      <SettingsColumn>
        <ConnectorsSection />
        {titledbJob && <JobCard job={titledbJob} />}
      </SettingsColumn>
    </SettingsFrame>
  );
};

export default withLab("connectors", ConnectorsSettingsPage);
