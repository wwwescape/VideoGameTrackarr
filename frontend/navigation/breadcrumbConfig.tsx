import type { ReactNode } from "react";
import type { TFunction } from "i18next";
import type { Params } from "react-router-dom";
import { useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useAccessoryItem } from "../hooks/useAccessories";
import { DISPLAY_ONLY } from "../hooks/detailQueryOptions";
import { useCollection, useFranchise } from "../hooks/useCatalogBrowse";
import { useEvent } from "../hooks/useEvents";
import { useGame } from "../hooks/useGames";
import { useDeviceItem } from "../hooks/useDevice";
import { useIgdbGamePreview } from "../hooks/useIgdbSearch";
import { usePlatform } from "../hooks/usePlatforms";
import { useHardwarePlatformBySlug } from "../hooks/useHardwareLookups";
import { useToysToLifeItem, useToysToLifeLines } from "../hooks/useToysToLife";
import { parsePlatformScope, platformDisplayName } from "../utils/platformScope";
import { setNumberFromIdentifier } from "../utils/toysToLife";
import { useConnectors } from "../hooks/useConnectors";

export interface Crumb {
  label: ReactNode;
  to?: string;
}

export type CrumbsFn = (params: Params<string>, t: TFunction) => Crumb[];

export interface RouteHandle {
  crumbs: CrumbsFn;
}

// Each *CrumbLabel below falls back to "…NotFoundTitle" on isError rather than
// "common.loading" — a nonexistent entity's query settles as an error, not just missing
// data, so without this check the crumb would say "Loading…" forever (same underlying bug
// as the page body's own isError handling in GameDetails.tsx etc., just visible here too).
const GameCrumbLabel = ({ identifier }: { identifier: string | undefined }) => {
  const { t } = useTranslation();
  const { data: game, isError } = useGame(identifier, DISPLAY_ONLY);
  return <>{isError ? t("errors.gameNotFoundTitle") : (game?.name ?? t("common.loading"))}</>;
};

const FranchiseCrumbLabel = ({ slug }: { slug: string | undefined }) => {
  const { t } = useTranslation();
  const { data: franchise, isError } = useFranchise(slug, DISPLAY_ONLY);
  return (
    <>{isError ? t("errors.seriesNotFoundTitle") : (franchise?.name ?? t("common.loading"))}</>
  );
};

const CollectionCrumbLabel = ({ slug }: { slug: string | undefined }) => {
  const { t } = useTranslation();
  const { data: collection, isError } = useCollection(slug, DISPLAY_ONLY);
  return (
    <>{isError ? t("errors.collectionNotFoundTitle") : (collection?.name ?? t("common.loading"))}</>
  );
};

const PlatformCrumbLabel = ({ slug }: { slug: string | undefined }) => {
  const { t } = useTranslation();
  const [searchParams] = useSearchParams();
  const { data: platform, isError } = usePlatform(slug, DISPLAY_ONLY);
  if (isError) return <>{t("errors.platformNotFoundTitle")}</>;
  return <>{platform ? platformDisplayName(platform, parsePlatformScope(searchParams), t) : t("common.loading")}</>;
};

const HardwarePlatformCrumbLabel = ({ slug }: { slug: string | undefined }) => {
  const { t } = useTranslation();
  const { platform, notFound } = useHardwarePlatformBySlug(slug);
  if (notFound) return <>{t("errors.platformNotFoundTitle")}</>;
  return <>{platform?.name ?? t("common.loading")}</>;
};

const DeviceCrumbLabel = ({ identifier }: { identifier: string | undefined }) => {
  const { t } = useTranslation();
  const { data: device, isError } = useDeviceItem(identifier, DISPLAY_ONLY);
  return (
    <>{isError ? t("errors.deviceNotFoundTitle") : (device?.officialName ?? t("common.loading"))}</>
  );
};

const AccessoryCrumbLabel = ({ identifier }: { identifier: string | undefined }) => {
  const { t } = useTranslation();
  const { data: accessory, isError } = useAccessoryItem(identifier, DISPLAY_ONLY);
  return (
    <>
      {isError
        ? t("errors.accessoryNotFoundTitle")
        : (accessory?.officialName ?? t("common.loading"))}
    </>
  );
};

const EventCrumbLabel = ({ identifier }: { identifier: string | undefined }) => {
  const { t } = useTranslation();
  const { data: event, isError } = useEvent(identifier, DISPLAY_ONLY);
  return <>{isError ? t("errors.eventNotFoundTitle") : (event?.name ?? t("common.loading"))}</>;
};

// Each leaf route in router.tsx owns its full trail (rather than nested routes inheriting
// from ancestors) since the route tree here is flat — there's no /games/:id nesting to walk.
export const gamesCrumbs: CrumbsFn = (_params, t) => [{ label: t("nav.games") }];

export const gameShelfCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.games"), to: "/games" },
  { label: t("nav.gameShelf") },
];

export const addGameCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.games"), to: "/games" },
  { label: t("nav.addGame") },
];

const IgdbPreviewCrumbLabel = ({ igdbId }: { igdbId: string | undefined }) => {
  const { t } = useTranslation();
  const { data: preview, isError } = useIgdbGamePreview(Number(igdbId), DISPLAY_ONLY);
  return <>{isError ? t("games.preview.notFoundTitle") : (preview?.name ?? t("common.loading"))}</>;
};

export const igdbPreviewCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.games"), to: "/games" },
  { label: t("nav.addGame"), to: "/games/add" },
  { label: <IgdbPreviewCrumbLabel igdbId={params.igdbId} /> },
];

export const gameDetailCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.games"), to: "/games" },
  { label: <GameCrumbLabel identifier={params.identifier} /> },
];

export const editGameCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.games"), to: "/games" },
  { label: <GameCrumbLabel identifier={params.identifier} />, to: `/game/${params.identifier}` },
  { label: t("breadcrumbs.edit") },
];

export const seriesCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.games"), to: "/games" },
  { label: t("nav.series") },
];

export const franchiseCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.series"), to: "/games/series" },
  { label: <FranchiseCrumbLabel slug={params.seriesSlug} /> },
];

export const collectionsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.games"), to: "/games" },
  { label: t("nav.collections") },
];

export const collectionCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.collections"), to: "/games/collections" },
  { label: <CollectionCrumbLabel slug={params.collectionSlug} /> },
];

export const platformsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.games"), to: "/games" },
  { label: t("nav.platforms") },
];

export const platformCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.platforms"), to: "/games/platforms" },
  { label: <PlatformCrumbLabel slug={params.platformSlug} /> },
];

export const hardwareCrumbs: CrumbsFn = (_params, t) => [{ label: t("nav.hardware") }];

export const hardwarePlatformsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.hardware"), to: "/hardware" },
  { label: t("nav.platforms") },
];

export const hardwarePlatformCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.platforms"), to: "/hardware/platforms" },
  { label: <HardwarePlatformCrumbLabel slug={params.platformSlug} /> },
];

export const addDeviceCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.hardware"), to: "/hardware" },
  { label: t("nav.addDevice") },
];

export const addAccessoryCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.hardware"), to: "/hardware" },
  { label: t("nav.addAccessory") },
];

export const deviceDetailCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.hardware"), to: "/hardware" },
  { label: <DeviceCrumbLabel identifier={params.identifier} /> },
];

export const accessoryCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.hardware"), to: "/hardware" },
  { label: <AccessoryCrumbLabel identifier={params.identifier} /> },
];

export const editDeviceCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.hardware"), to: "/hardware" },
  {
    label: <DeviceCrumbLabel identifier={params.identifier} />,
    to: `/hardware/device/${params.identifier}`,
  },
  { label: t("breadcrumbs.edit") },
];

export const editAccessoryCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.hardware"), to: "/hardware" },
  {
    label: <AccessoryCrumbLabel identifier={params.identifier} />,
    to: `/hardware/accessory/${params.identifier}`,
  },
  { label: t("breadcrumbs.edit") },
];

export const duplicateAccessoryCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.hardware"), to: "/hardware" },
  {
    label: <AccessoryCrumbLabel identifier={params.identifier} />,
    to: `/hardware/accessory/${params.identifier}`,
  },
  { label: t("breadcrumbs.duplicate") },
];

const ToysToLifeLineCrumbLabel = ({ slug }: { slug: string | undefined }) => {
  const { t } = useTranslation();
  const { data: lines, isError } = useToysToLifeLines();
  const line = lines?.find((entry) => entry.slug === slug);
  if (isError || (lines && !line)) return <>{t("errors.toysToLifeLineNotFoundTitle")}</>;
  return <>{line?.name ?? t("common.loading")}</>;
};

const ToyCrumbLabel = ({ line, pack }: { line: string | undefined; pack: string | undefined }) => {
  const { t } = useTranslation();
  const { data: item, isError } = useToysToLifeItem(line, setNumberFromIdentifier(pack), DISPLAY_ONLY);
  return <>{isError ? t("errors.toyNotFoundTitle") : (item?.name ?? t("common.loading"))}</>;
};

export const toysToLifeCrumbs: CrumbsFn = (_params, t) => [{ label: t("nav.toysToLife") }];

export const toysToLifeLineCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.toysToLife"), to: "/toys-to-life" },
  { label: <ToysToLifeLineCrumbLabel slug={params.line} /> },
];

export const toyCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.toysToLife"), to: "/toys-to-life" },
  { label: <ToysToLifeLineCrumbLabel slug={params.line} />, to: `/toys-to-life/${params.line}` },
  { label: <ToyCrumbLabel line={params.line} pack={params.pack} /> },
];

export const insightsCrumbs: CrumbsFn = (_params, t) => [{ label: t("nav.insights") }];

export const duplicatesCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.insights"), to: "/insights" },
  { label: t("nav.duplicates") },
];

export const missingAddonsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.insights"), to: "/insights" },
  { label: t("nav.missingAddons") },
];

export const orphanedAccessoriesCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.insights"), to: "/insights" },
  { label: t("nav.orphanedAccessories") },
];

export const onSaleCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.insights"), to: "/insights" },
  { label: t("nav.onSale") },
];

export const dashboardCrumbs: CrumbsFn = (_params, t) => [{ label: t("nav.overview") }];

export const eventsCrumbs: CrumbsFn = (_params, t) => [{ label: t("nav.events") }];

export const eventDetailCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.events"), to: "/events" },
  { label: <EventCrumbLabel identifier={params.identifier} /> },
];

export const compareCrumbs: CrumbsFn = (_params, t) => [{ label: t("breadcrumbs.compareGames") }];

export const settingsCrumbs: CrumbsFn = (_params, t) => [{ label: t("nav.settings") }];

export const tagManagerCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.tagManager") },
];

export const jobsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.jobs") },
];

export const integrationsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.integrations") },
];

export const connectorsSettingsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.connectors") },
];

const ConnectorCrumbLabel = ({ connectorId }: { connectorId: string | undefined }) => {
  const { t } = useTranslation();
  const { data: connectors } = useConnectors();
  const connector = connectors?.find((entry) => String(entry.id) === connectorId);
  return <>{connector?.name ?? t("common.loading")}</>;
};

export const connectorCrumbs: CrumbsFn = (params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.connectors"), to: "/settings/connectors" },
  { label: <ConnectorCrumbLabel connectorId={params.connectorId} /> },
];

export const connectorApproveCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.connectors"), to: "/settings/connectors" },
  { label: t("connectors.approve.heading") },
];

export const emulationCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.emulation") },
];

export const igdbImportCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.igdbImport") },
];

export const labsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.labs") },
];

export const gameCasesCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.gameCases") },
];

export const screensaverSettingsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.screensaver") },
];

export const linkedAddonsSettingsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.linkedAddons") },
];

export const filterPresetsSettingsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.filterPresets") },
];

export const localPlayerCountsSettingsCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.localPlayerCounts") },
];

export const steamSyncCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.steamSync") },
];

export const gogSyncCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.gogSync") },
];

export const epicSyncCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.epicSync") },
];

export const saleTrackedCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.saleTracked") },
];

export const salesIgnoredCrumbs: CrumbsFn = (_params, t) => [
  { label: t("nav.settings"), to: "/settings" },
  { label: t("nav.salesIgnored") },
];

export const aboutCrumbs: CrumbsFn = (_params, t) => [{ label: t("nav.about") }];

export const notFoundCrumbs: CrumbsFn = (_params, t) => [{ label: t("errors.pageNotFoundTitle") }];
