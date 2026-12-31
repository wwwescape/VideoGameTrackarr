import { useState } from "react";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import Typography from "@mui/material/Typography";
import { useTranslation } from "react-i18next";
import { useLocalPreference } from "../hooks/useLocalPreference";
import { useSeasonalTheme } from "../hooks/useSeasonalTheme";
import { useWhatsNew } from "../hooks/useVersion";
import { copyText } from "../utils/clipboard";
import { REPO_URL } from "../utils/repo";
import { SEASONS, type SeasonId } from "../utils/seasons";

const Greeting = ({ season }: { season: SeasonId }) => {
  const { t } = useTranslation();
  const { data: whatsNew, isLoading } = useWhatsNew();
  const [seenYear, setSeenYear] = useLocalPreference(`${season}GreetingSeen`, 0);
  const [copied, setCopied] = useState(false);

  const year = new Date().getFullYear();
  const whatsNewShown = whatsNew != null && (whatsNew.releases.length > 0 || whatsNew.notesUnavailable);
  const open = !isLoading && !whatsNewShown && seenYear !== year;
  const close = () => setSeenYear(year);

  const copyLink = async () => {
    try {
      await copyText(REPO_URL);
      setCopied(true);
    } catch {
      // The address is in the message too.
    }
  };

  return (
    <Dialog open={open} onClose={close} maxWidth="xs" fullWidth aria-labelledby="seasonal-greeting-title">
      <DialogContent sx={{ textAlign: "center", pt: 4 }}>
        <Box component="img" src={SEASONS[season].icon} alt="" sx={{ width: 112, height: 112 }} />
        <Typography id="seasonal-greeting-title" variant="h5" component="h2" sx={{ mt: 1.5, fontWeight: 650 }}>
          {t(`seasonalGreeting.${season}.title`)}
        </Typography>
        <Typography sx={{ mt: 1.5 }}>{t(`seasonalGreeting.${season}.message`)}</Typography>
        <Typography sx={{ mt: 1.5 }}>{t("seasonalGreeting.spread")}</Typography>
        <Typography variant="body2" sx={{ mt: 1.5, color: "text.secondary", overflowWrap: "anywhere" }}>
          {REPO_URL.replace("https://", "")}
        </Typography>
      </DialogContent>
      <DialogActions sx={{ justifyContent: "center", px: 3, pb: 3 }}>
        <Button onClick={() => void copyLink()}>
          {t(copied ? "seasonalGreeting.copied" : "seasonalGreeting.copyLink")}
        </Button>
        <Button variant="contained" onClick={close}>
          {t("seasonalGreeting.close")}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

// A greeting the first time the app is open on an event's first day (Christmas Day, New Year's Day,
// Halloween), once a year in each browser. Not for anyone who turned the Seasonal theme off, and
// after What's New when that has something to show.
const SeasonalGreeting = () => {
  const { greeting } = useSeasonalTheme();
  // Keyed, so each event looks up whether its own greeting has been seen.
  return greeting ? <Greeting key={greeting} season={greeting} /> : null;
};

export default SeasonalGreeting;
