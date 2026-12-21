import { useState } from "react";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import Typography from "@mui/material/Typography";
import { useTranslation } from "react-i18next";
import { CHRISTMAS_ICON } from "../hooks/useBrandIcon";
import { useLocalPreference } from "../hooks/useLocalPreference";
import { useSnowfall } from "../hooks/useSnowfall";
import { useWhatsNew } from "../hooks/useVersion";
import { copyText } from "../utils/clipboard";
import { REPO_URL } from "../utils/repo";

// A greeting the first time the app is open on Christmas Day, once a year in each browser. Not
// for anyone who turned the Christmas theme off, and after What's New when that has something to
// show.
const ChristmasGreeting = () => {
  const { t } = useTranslation();
  const { christmasDay, turnedOff } = useSnowfall();
  const { data: whatsNew, isLoading } = useWhatsNew();
  const [seenYear, setSeenYear] = useLocalPreference("christmasGreetingSeen", 0);
  const [copied, setCopied] = useState(false);

  const year = new Date().getFullYear();
  const whatsNewShown = whatsNew != null && (whatsNew.releases.length > 0 || whatsNew.notesUnavailable);
  const open = christmasDay && !turnedOff && !isLoading && !whatsNewShown && seenYear !== year;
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
    <Dialog open={open} onClose={close} maxWidth="xs" fullWidth aria-labelledby="christmas-greeting-title">
      <DialogContent sx={{ textAlign: "center", pt: 4 }}>
        <Box component="img" src={CHRISTMAS_ICON} alt="" sx={{ width: 112, height: 112 }} />
        <Typography id="christmas-greeting-title" variant="h5" component="h2" sx={{ mt: 1.5, fontWeight: 650 }}>
          {t("christmasGreeting.title")}
        </Typography>
        <Typography sx={{ mt: 1.5 }}>{t("christmasGreeting.message")}</Typography>
        <Typography sx={{ mt: 1.5 }}>{t("christmasGreeting.spread")}</Typography>
        <Typography variant="body2" sx={{ mt: 1.5, color: "text.secondary", overflowWrap: "anywhere" }}>
          {REPO_URL.replace("https://", "")}
        </Typography>
      </DialogContent>
      <DialogActions sx={{ justifyContent: "center", px: 3, pb: 3 }}>
        <Button onClick={() => void copyLink()}>
          {t(copied ? "christmasGreeting.copied" : "christmasGreeting.copyLink")}
        </Button>
        <Button variant="contained" onClick={close}>
          {t("christmasGreeting.close")}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default ChristmasGreeting;
