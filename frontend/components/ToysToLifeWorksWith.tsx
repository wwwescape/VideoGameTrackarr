import Box from "@mui/material/Box";
import Link from "@mui/material/Link";
import Typography from "@mui/material/Typography";
import { Link as RouterLink } from "react-router-dom";
import { useTranslation } from "react-i18next";
import type { ToysToLifeWorksWithGame } from "../api/types";
import { worksWithGamePath } from "../utils/toysToLife";
import { EmptyLine, Section } from "./Detail";

// An amiibo's Works with list on its page: the games it works with, grouped by platform (in
// the order the API gives them, 3DS, Wii U, Switch, Switch 2), each with what it does there.
// A game links to its page when it's in your library, else to IGDB's preview of it.
const ToysToLifeWorksWith = ({ games }: { games: ToysToLifeWorksWithGame[] }) => {
  const { t } = useTranslation();
  const platforms: { name: string; games: ToysToLifeWorksWithGame[] }[] = [];
  for (const game of games) {
    const group = platforms.find((platform) => platform.name === game.platformName);
    if (group) group.games.push(game);
    else platforms.push({ name: game.platformName, games: [game] });
  }

  return (
    <Section id="works-with" title={t("toysToLife.pack.worksWithTitle")}>
      {platforms.length === 0 ? (
        <EmptyLine>{t("toysToLife.pack.worksWithEmpty")}</EmptyLine>
      ) : (
        <Box sx={{ display: "grid", gap: 2 }}>
          {platforms.map((platform) => (
            <Box key={platform.name}>
              <Box sx={{ typography: "overline", color: "vgt.text3" }}>{platform.name}</Box>
              <Box
                component="ul"
                aria-label={platform.name}
                sx={{
                  listStyle: "none",
                  m: 0,
                  px: 1.75,
                  py: 0.5,
                  bgcolor: "background.paper",
                  border: 1,
                  borderColor: "divider",
                  borderRadius: 2,
                }}
              >
                {platform.games.map((game, index) => {
                  const path = worksWithGamePath(game);
                  return (
                    <Box
                      component="li"
                      key={`${game.name}-${game.igdbId ?? "none"}`}
                      sx={{
                        py: 0.75,
                        borderTop: index ? 1 : 0,
                        borderColor: "divider",
                        fontSize: 13.5,
                      }}
                    >
                      {path ? (
                        <Link
                          component={RouterLink}
                          to={path}
                          underline="hover"
                          sx={{ fontWeight: 600 }}
                        >
                          {game.name}
                        </Link>
                      ) : (
                        <Box component="span" sx={{ fontWeight: 600 }}>
                          {game.name}
                        </Box>
                      )}
                      {game.usage ? (
                        <Typography variant="body2" color="text.secondary" sx={{ fontSize: 13 }}>
                          {game.usage}
                        </Typography>
                      ) : null}
                    </Box>
                  );
                })}
              </Box>
            </Box>
          ))}
        </Box>
      )}
    </Section>
  );
};

export default ToysToLifeWorksWith;
