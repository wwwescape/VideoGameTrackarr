import { useMemo } from "react";
import Typography from "@mui/material/Typography";
import { useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import type { ToysToLifeItemSummary } from "../api/types";
import { useToysToLifeItems, useToysToLifeLines } from "../hooks/useToysToLife";
import { ELEMENT_ORDER, LINE_NOTICE_KEYS, PACK_TYPE_ORDER, packTypeLabel, statusLabel, toyPath } from "../utils/toysToLife";
import CatalogIndexGrid, { type CatalogIndexColumn } from "./CatalogIndexGrid";
import HardwareCard from "./HardwareCard";
import NotFoundPage from "./NotFoundPage";

// A line's packs (every starter kit included, one per platform), each opening its own page.
// Starts in set-number order, which puts the starter kits first.
const ToysToLifeLinePage = () => {
  const { t } = useTranslation();
  const { line } = useParams<{ line: string }>();
  const { data: items, isLoading, isError } = useToysToLifeItems(line);
  // A Game filter only for lines with several games (Disney Infinity 1.0, 2.0, 3.0, or the
  // 100+ games amiibo work with, which get a type-to-find picker).
  const { data: lines } = useToysToLifeLines();
  const lineGames = lines?.find((entry) => entry.slug === line)?.games;
  // One choice per name: IGDB has a game per platform for some (Captain Toad on Wii U, 3DS and
  // Switch; Fire Emblem Fates' three versions), and an amiibo working with any of them counts.
  const games = useMemo(() => {
    const byName = new Map<string, number[]>();
    for (const game of lineGames ?? []) byName.set(game.name, [...(byName.get(game.name) ?? []), game.igdbId]);
    return [...byName].map(([name, igdbIds]) => ({ name, igdbIds }));
  }, [lineGames]);
  const noticeKey = line ? LINE_NOTICE_KEYS[line] : undefined;

  const packTypes = useMemo(() => {
    const present = new Set(items?.map((item) => item.packType));
    // Known types in their usual order, then anything new the CSV brings.
    return [...PACK_TYPE_ORDER.filter((type) => present.has(type)), ...[...present].filter((type) => !PACK_TYPE_ORDER.includes(type))];
  }, [items]);
  // amiibo's series (Super Smash Bros., Animal Crossing, ...), A-Z; none for the other lines.
  const series = useMemo(
    () =>
      [...new Set(items?.flatMap((item) => (item.series ? [item.series] : [])))].sort((a, b) =>
        a.localeCompare(b, undefined, { sensitivity: "base" })
      ),
    [items]
  );
  // Skylanders' elements, in the games' order, and variants (Legendary, Series 2, ...), A-Z;
  // none for the other lines.
  const elements = useMemo(() => {
    const present = new Set(items?.flatMap((item) => (item.element ? [item.element] : [])));
    return [
      ...ELEMENT_ORDER.filter((element) => present.has(element)),
      ...[...present].filter((element) => !ELEMENT_ORDER.includes(element)).sort(),
    ];
  }, [items]);
  const variants = useMemo(
    () =>
      [...new Set(items?.flatMap((item) => (item.variant ? [item.variant] : [])))].sort((a, b) =>
        a.localeCompare(b, undefined, { sensitivity: "base" })
      ),
    [items]
  );
  // A Franchise column only says something when the line has more than one (every
  // Skylanders toy is "Skylanders").
  const severalFranchises = new Set(items?.map((item) => item.franchise)).size > 1;
  // An amiibo works with many games (worksWithIgdbIds); a pack of the other lines with one.
  const worksWithMany = Boolean(items?.some((item) => item.worksWithIgdbIds.length > 0));

  if (isError) {
    return (
      <NotFoundPage
        title={t("errors.toysToLifeLineNotFoundTitle")}
        message={t("errors.notFoundMessage")}
        actionLabel={t("errors.backTo", { page: t("nav.toysToLife") })}
        actionTo="/toys-to-life"
      />
    );
  }

  const tableColumns: CatalogIndexColumn<ToysToLifeItemSummary>[] = [
    {
      key: "setNumber",
      label: t("toysToLife.columnSetNumber"),
      render: (item) => item.setNumber,
      sortValue: (item) => item.setNumber,
      defaultDirection: "asc",
    },
    { key: "packType", label: t("toysToLife.columnPackType"), render: (item) => packTypeLabel(item.packType, t) },
    ...(severalFranchises
      ? [
          {
            key: "franchise",
            label: t("toysToLife.columnFranchise"),
            render: (item: ToysToLifeItemSummary) => item.franchise,
            hideOnPhone: true,
          },
        ]
      : []),
    ...(elements.length
      ? [
          {
            key: "element",
            label: t("toysToLife.columnElement"),
            render: (item: ToysToLifeItemSummary) => item.element,
            hideOnPhone: true,
          },
        ]
      : []),
    ...(series.length
      ? [
          {
            key: "series",
            label: t("toysToLife.columnSeries"),
            render: (item: ToysToLifeItemSummary) => item.series,
            hideOnPhone: true,
          },
        ]
      : []),
    { key: "status", label: t("toysToLife.columnStatus"), render: (item) => statusLabel(item, t), hideOnPhone: true },
  ];

  return (
    <CatalogIndexGrid
      stateKey={`toysToLife.${line}`}
      emptyMessage={t("toysToLife.linePage.emptyMessage")}
      countKey="toysToLife.packCount"
      searchLabel={t("toysToLife.linePage.searchLabel")}
      searchPlaceholder={t("toysToLife.linePage.searchPlaceholder")}
      entries={items}
      isLoading={isLoading}
      getHref={toyPath}
      getSearchText={(item) =>
        [item.name, item.setNumber, item.franchise, item.series, item.element, item.variant, item.minifigures, item.modelNumber]
          .filter(Boolean)
          .join(" ")
      }
      defaultSort={{ field: "setNumber", direction: "asc" }}
      renderCard={(item, onClick) => (
        <HardwareCard
          name={item.name}
          // amiibo show their series, which tells the many Marios apart, Skylanders their
          // element; packs their set number.
          subtitle={`${packTypeLabel(item.packType, t)} · ${item.series ?? item.element ?? item.setNumber}`}
          imageUrl={item.imageUrl}
          owned={item.owned}
          wishlisted={item.wishlisted}
          onClick={onClick}
        />
      )}
      tableColumns={tableColumns}
      statusFilter={{
        label: t("catalog.index.filterOwnership"),
        choices: [
          { value: "owned", label: t("toysToLife.statusOwned"), matches: (item) => item.owned },
          { value: "wishlist", label: t("toysToLife.statusWishlist"), matches: (item) => item.wishlisted },
          { value: "notOwned", label: t("toysToLife.statusNotOwned"), matches: (item) => !item.owned && !item.wishlisted },
        ],
      }}
      extraFilters={[
        {
          key: "packType",
          label: t("toysToLife.filterPackType"),
          choices: packTypes.map((type) => ({
            value: type,
            label: packTypeLabel(type, t),
            matches: (item: ToysToLifeItemSummary) => item.packType === type,
          })),
        },
        ...(series.length
          ? [
              {
                key: "series",
                label: t("toysToLife.filterSeries"),
                searchable: true,
                choices: series.map((value) => ({
                  value,
                  label: value,
                  matches: (item: ToysToLifeItemSummary) => item.series === value,
                })),
              },
            ]
          : []),
        ...(elements.length
          ? [
              {
                key: "element",
                label: t("toysToLife.filterElement"),
                choices: elements.map((value) => ({
                  value,
                  label: value,
                  matches: (item: ToysToLifeItemSummary) => item.element === value,
                })),
              },
            ]
          : []),
        ...(variants.length
          ? [
              {
                key: "variant",
                label: t("toysToLife.filterVariant"),
                searchable: true,
                // The standard figures first, then each variant.
                choices: [
                  {
                    value: "standard",
                    label: t("toysToLife.variantStandard"),
                    matches: (item: ToysToLifeItemSummary) => item.variant === null,
                  },
                  ...variants.map((value) => ({
                    value,
                    label: value,
                    matches: (item: ToysToLifeItemSummary) => item.variant === value,
                  })),
                ],
              },
            ]
          : []),
        ...(games.length > 1
          ? [
              {
                key: "game",
                label: t("toysToLife.filterGame"),
                searchable: worksWithMany,
                choices: games.map((game) => ({
                  value: game.igdbIds.join(","),
                  label: game.name,
                  matches: (item: ToysToLifeItemSummary) =>
                    worksWithMany
                      ? game.igdbIds.some((igdbId) => item.worksWithIgdbIds.includes(igdbId))
                      : item.gameIgdbId !== null && game.igdbIds.includes(item.gameIgdbId),
                })),
              },
            ]
          : []),
      ]}
      footer={
        noticeKey ? (
          <Typography variant="caption" component="p" sx={{ color: "text.secondary", textAlign: "center", mt: 3, mb: 1 }}>
            {t(noticeKey)}
          </Typography>
        ) : null
      }
    />
  );
};

export default ToysToLifeLinePage;
