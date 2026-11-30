import { useEffect, useState } from "react";
import CancelIcon from "@mui/icons-material/Cancel";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import ExpandLessIcon from "@mui/icons-material/ExpandLess";
import HourglassTopIcon from "@mui/icons-material/HourglassTop";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import ReceiptLongIcon from "@mui/icons-material/ReceiptLong";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Collapse from "@mui/material/Collapse";
import FormControlLabel from "@mui/material/FormControlLabel";
import IconButton from "@mui/material/IconButton";
import LinearProgress from "@mui/material/LinearProgress";
import Stack from "@mui/material/Stack";
import Switch from "@mui/material/Switch";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useTranslation } from "react-i18next";
import { toast } from "react-toastify";
import type { ChipProps } from "@mui/material/Chip";
import type { JobRunLogStatus, JobRunStatus, JobSummary, ResyncJobResult } from "../api/types";
import {
  useAcknowledgeJobStatus,
  useJobsList,
  useRunJob,
  useUpdateJobSchedule,
} from "../hooks/useJobs";
import JobLogsDialog from "./JobLogsDialog";
import { SettingRow, SettingsColumn, SettingsGroup } from "./SettingsLayout";
import { TOAST_OPTIONS } from "../utils/toastOptions";

// Registering a future job means adding one entry here — job ids on their own aren't good
// UI copy, so a small static display-name lookup is the one manual step the "reusable
// registry" design accepts (see backend/app/services/job_definitions.py's docstring).
const JOB_DISPLAY_KEYS: Record<string, { nameKey: string; descriptionKey: string }> = {
  resync_all: {
    nameKey: "settings.jobs.jobs.resyncAll.name",
    descriptionKey: "settings.jobs.jobs.resyncAll.description",
  },
  resync_games: {
    nameKey: "settings.jobs.jobs.resyncGames.name",
    descriptionKey: "settings.jobs.jobs.resyncGames.description",
  },
  resync_collections: {
    nameKey: "settings.jobs.jobs.resyncCollections.name",
    descriptionKey: "settings.jobs.jobs.resyncCollections.description",
  },
  resync_series: {
    nameKey: "settings.jobs.jobs.resyncSeries.name",
    descriptionKey: "settings.jobs.jobs.resyncSeries.description",
  },
  alternative_names: {
    nameKey: "settings.jobs.jobs.alternativeNames.name",
    descriptionKey: "settings.jobs.jobs.alternativeNames.description",
  },
  players_fill: {
    nameKey: "settings.jobs.jobs.playersFill.name",
    descriptionKey: "settings.jobs.jobs.playersFill.description",
  },
  nintendo_titledb: {
    nameKey: "settings.jobs.jobs.nintendoTitledb.name",
    descriptionKey: "settings.jobs.jobs.nintendoTitledb.description",
  },
  igdb_match: {
    nameKey: "settings.jobs.jobs.igdbMatch.name",
    descriptionKey: "settings.jobs.jobs.igdbMatch.description",
  },
  steam_import: {
    nameKey: "settings.jobs.jobs.steamImport.name",
    descriptionKey: "settings.jobs.jobs.steamImport.description",
  },
  gog_import: {
    nameKey: "settings.jobs.jobs.gogImport.name",
    descriptionKey: "settings.jobs.jobs.gogImport.description",
  },
  epic_import: {
    nameKey: "settings.jobs.jobs.epicImport.name",
    descriptionKey: "settings.jobs.jobs.epicImport.description",
  },
  itad_refresh: {
    nameKey: "settings.jobs.jobs.itadRefresh.name",
    descriptionKey: "settings.jobs.jobs.itadRefresh.description",
  },
  platprices_refresh: {
    nameKey: "settings.jobs.jobs.platpricesRefresh.name",
    descriptionKey: "settings.jobs.jobs.platpricesRefresh.description",
  },
  events_sync: {
    nameKey: "settings.jobs.jobs.eventsSync.name",
    descriptionKey: "settings.jobs.jobs.eventsSync.description",
  },
};

const STATUS_CHIP_COLOR: Record<JobRunStatus, ChipProps["color"]> = {
  idle: "default",
  running: "info",
  completed: "success",
  failed: "error",
};

// A tick or cross for the newest logged run (an hourglass while it's still going), labelled
// for screen readers since the colour alone carries the outcome.
function PreviousRunIcon({ status }: { status: JobRunLogStatus }) {
  const { t } = useTranslation();
  const label = t(`settings.jobs.logs.status.${status}`);
  const sx = { fontSize: 18, flexShrink: 0 };
  if (status === "completed") return <CheckCircleIcon color="success" titleAccess={label} sx={sx} />;
  if (status === "failed") return <CancelIcon color="error" titleAccess={label} sx={sx} />;
  return <HourglassTopIcon color="info" titleAccess={label} sx={sx} />;
}

// Also used on its own, for a job that lives on its feature's page (Settings → Local Player Counts).
// A job's result is free-form; only one with the usual counts gets the summary and failure
// list, so a job that returns something else (the title list job before 2.19.1: { titles })
// can't break the card.
function isResyncJobResult(
  result: Record<string, unknown> | null
): result is ResyncJobResult & Record<string, unknown> {
  return (
    result !== null &&
    typeof result.total === "number" &&
    typeof result.succeeded === "number" &&
    typeof result.failed === "number" &&
    Array.isArray(result.failures)
  );
}

export function JobCard({ job }: { job: JobSummary }) {
  const { t } = useTranslation();
  const runJob = useRunJob();
  const acknowledge = useAcknowledgeJobStatus();
  const updateSchedule = useUpdateJobSchedule();

  const displayKeys = JOB_DISPLAY_KEYS[job.id];
  const [scheduleEnabled, setScheduleEnabled] = useState(job.schedule.enabled);
  const [cronExpression, setCronExpression] = useState(job.schedule.cronExpression ?? "");
  const [showFailures, setShowFailures] = useState(false);
  const [logsOpen, setLogsOpen] = useState(false);
  const jobName = displayKeys ? t(displayKeys.nameKey) : job.id;

  useEffect(() => {
    setScheduleEnabled(job.schedule.enabled);
    setCronExpression(job.schedule.cronExpression ?? "");
  }, [job.schedule.enabled, job.schedule.cronExpression]);

  const isRunning = job.run.status === "running";
  const result = isResyncJobResult(job.run.result) ? job.run.result : null;

  const handleRun = async () => {
    try {
      await runJob.mutateAsync(job.id);
    } catch (error) {
      console.error(`Error running job ${job.id}:`, error);
      toast.error(t("settings.jobs.runError"), TOAST_OPTIONS);
    }
  };

  const handleDismiss = async () => {
    try {
      await acknowledge.mutateAsync(job.id);
    } catch (error) {
      console.error(`Error dismissing job ${job.id} status:`, error);
    }
  };

  const handleSaveSchedule = async () => {
    try {
      await updateSchedule.mutateAsync({
        jobId: job.id,
        enabled: scheduleEnabled,
        cronExpression: scheduleEnabled ? cronExpression.trim() : null,
      });
    } catch (error) {
      console.error(`Error saving schedule for job ${job.id}:`, error);
      toast.error(t("settings.jobs.scheduleSaveError"), TOAST_OPTIONS);
    }
  };

  const hasRunStatus = isRunning || Boolean(result) || job.run.status === "failed";

  return (
    <SettingsGroup
      title={jobName}
      lead={displayKeys ? t(displayKeys.descriptionKey) : undefined}
      aside={<Chip size="small" color={STATUS_CHIP_COLOR[job.run.status]} label={t(`settings.jobs.status.${job.run.status}`)} />}
    >
      <SettingRow
        name={t("settings.jobs.runHeading")}
        description={t("settings.jobs.runHelp")}
      >
        <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: "wrap" }}>
          <Button variant="outlined" startIcon={<ReceiptLongIcon />} onClick={() => setLogsOpen(true)}>
            {t("settings.jobs.logs.open")}
          </Button>
          <Button variant="outlined" startIcon={<PlayArrowIcon />} disabled={isRunning} onClick={handleRun}>
            {t("settings.jobs.runNow")}
          </Button>
        </Stack>
        <JobLogsDialog jobId={job.id} jobName={jobName} open={logsOpen} onClose={() => setLogsOpen(false)} />
      </SettingRow>
      {hasRunStatus ? (
        <SettingRow stacked>
          <Box sx={{ "& > :first-of-type": { mt: 0 } }}>
            {isRunning && (
              <Box sx={{ mt: 1.5 }}>
                <LinearProgress
                  variant={job.run.progress ? "determinate" : "indeterminate"}
                  value={
                    job.run.progress && job.run.progress.total > 0
                      ? (job.run.progress.current / job.run.progress.total) * 100
                      : undefined
                  }
                />
                {job.run.progress && (
                  <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 0.5 }}>
                    {t("settings.jobs.progress", {
                      current: job.run.progress.current,
                      total: job.run.progress.total,
                    })}
                  </Typography>
                )}
              </Box>
            )}

            {result && (
              <Box sx={{ mt: 1.5 }}>
                <Alert
                  severity={
                    job.run.status === "failed" ? "error" : result.failed > 0 ? "warning" : "success"
                  }
                  action={
                    <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                      {result.failed > 0 && (
                        <IconButton size="small" onClick={() => setShowFailures((prev) => !prev)}>
                          {showFailures ? (
                            <ExpandLessIcon fontSize="small" />
                          ) : (
                            <ExpandMoreIcon fontSize="small" />
                          )}
                        </IconButton>
                      )}
                      <Button size="small" onClick={handleDismiss}>
                        {t("settings.jobs.dismiss")}
                      </Button>
                    </Stack>
                  }
                >
                  {t("settings.jobs.resultSummary", {
                    succeeded: result.succeeded,
                    failed: result.failed,
                    total: result.total,
                  })}
                </Alert>
                <Collapse in={showFailures}>
                  <Stack spacing={0.5} sx={{ mt: 1, pl: 2 }}>
                    {result.failures.map((failure) => (
                      <Typography key={failure.gameId} variant="body2" color="text.secondary">
                        {failure.gameName}: {failure.error}
                      </Typography>
                    ))}
                  </Stack>
                </Collapse>
              </Box>
            )}
            {job.run.status === "failed" && !result && (
              <Alert
                severity="error"
                sx={{ mt: 1.5 }}
                action={
                  <Button size="small" onClick={handleDismiss}>
                    {t("settings.jobs.dismiss")}
                  </Button>
                }
              >
                {job.run.error}
              </Alert>
            )}
          </Box>
        </SettingRow>
      ) : null}
      <SettingRow
        name={t("settings.jobs.scheduleHeading")}
        description={
          <>
            {job.schedule.nextRunAt
              ? t("settings.jobs.nextRun", { date: new Date(job.schedule.nextRunAt).toLocaleString() })
              : t("settings.jobs.neverScheduled")}
            {job.lastRun && (
              <Box component="span" data-testid="previous-run" sx={{ display: "block", mt: 0.5 }}>
                <Box component="span" sx={{ display: "inline-flex", alignItems: "center", flexWrap: "wrap", columnGap: 0.5 }}>
                  {t("settings.jobs.previousRun", { date: new Date(job.lastRun.startedAt).toLocaleString() })}
                  <PreviousRunIcon status={job.lastRun.status} />
                </Box>
                <Box component="span" sx={{ display: "block", fontSize: "0.75rem", mt: 0.25 }}>
                  {t(`settings.jobs.logs.trigger.${job.lastRun.trigger}`)}
                </Box>
              </Box>
            )}
          </>
        }
      >
        <Stack spacing={1.5} sx={{ alignItems: { xs: "flex-start", md: "flex-end" } }}>
          <FormControlLabel
            control={<Switch checked={scheduleEnabled} onChange={(event) => setScheduleEnabled(event.target.checked)} />}
            label={t("settings.jobs.scheduleEnabledLabel")}
            sx={{ mr: 0 }}
          />
          <Stack direction="row" spacing={1} sx={{ alignItems: "flex-start" }}>
            <TextField
              size="small"
              label={t("settings.jobs.cronExpressionLabel")}
              helperText={`${t("settings.jobs.cronExpressionHelp")} ${t("settings.jobs.timezoneHelp", { timezone: job.schedule.timezone })}`}
              value={cronExpression}
              disabled={!scheduleEnabled}
              onChange={(event) => setCronExpression(event.target.value)}
              sx={{ width: { xs: 200, sm: 260 } }}
            />
            <Button variant="outlined" onClick={handleSaveSchedule} disabled={updateSchedule.isPending} sx={{ mt: 0.25 }}>
              {t("settings.jobs.saveSchedule")}
            </Button>
          </Stack>
        </Stack>
      </SettingRow>
    </SettingsGroup>
  );
}

const JobsSection = () => {
  const { data: jobs } = useJobsList();

  if (!jobs || jobs.length === 0) return null;

  return (
    <SettingsColumn>
      {jobs.map((job) => (
        <JobCard key={job.id} job={job} />
      ))}
    </SettingsColumn>
  );
};

export default JobsSection;
