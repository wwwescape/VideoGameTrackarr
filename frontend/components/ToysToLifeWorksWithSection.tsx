import { useState } from "react";
import ArrowForwardIcon from "@mui/icons-material/ArrowForward";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import type { ToysToLifeWorksWithSection as Section_ } from "../api/types";
import { toyPath } from "../utils/toysToLife";
import { Section, SectionAction } from "./Detail";
import HardwareCard from "./HardwareCard";

// How many show before "Show all": Smash Bros. works with 90-odd amiibo.
const FIRST = 12;

// A game page's amiibo section: the amiibo that work with it, as a grid like the Toys to Life
// one, each opening its own page (which says what it does in the game). The first dozen show,
// then "Show all N"; "All amiibo" opens the line's page.
const ToysToLifeWorksWithSection = ({ section }: { section: Section_ }) => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [expanded, setExpanded] = useState(false);
  const shown = expanded ? section.items : section.items.slice(0, FIRST);

  return (
    <Section
      id={`toys-to-life-${section.line}`}
      title={section.lineName}
      action={
        <SectionAction
          icon={<ArrowForwardIcon />}
          label={t("toysToLife.allOfLine", { line: section.lineName })}
          to={`/toys-to-life/${section.line}`}
        />
      }
    >
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: {
            xs: "repeat(2, minmax(0, 1fr))",
            sm: "repeat(auto-fill, minmax(150px, 1fr))",
          },
          gap: "18px 14px",
        }}
      >
        {shown.map((item) => (
          <Box key={item.id} title={item.usages.join("\n") || undefined}>
            <HardwareCard
              name={item.name}
              subtitle={item.series}
              imageUrl={item.imageUrl}
              owned={item.owned}
              wishlisted={item.wishlisted}
              onClick={() => navigate(toyPath(item))}
            />
          </Box>
        ))}
      </Box>
      {section.items.length > FIRST ? (
        <Box sx={{ mt: 1.5, textAlign: "center" }}>
          <Button size="small" onClick={() => setExpanded(!expanded)}>
            {expanded
              ? t("toysToLife.showFewer")
              : t("toysToLife.showAll", { count: section.items.length })}
          </Button>
        </Box>
      ) : null}
    </Section>
  );
};

export default ToysToLifeWorksWithSection;
