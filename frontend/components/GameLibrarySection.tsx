import { Fragment, useState, type ReactNode } from "react";
import AddIcon from "@mui/icons-material/Add";
import CheckIcon from "@mui/icons-material/Check";
import CloudDownloadIcon from "@mui/icons-material/CloudDownloadOutlined";
import DeleteOutlineOutlinedIcon from "@mui/icons-material/DeleteOutlineOutlined";
import FavoriteIcon from "@mui/icons-material/Favorite";
import FavoriteBorderIcon from "@mui/icons-material/FavoriteBorder";
import SellOutlinedIcon from "@mui/icons-material/SellOutlined";
import SportsEsportsIcon from "@mui/icons-material/SportsEsports";
import Backdrop from "@mui/material/Backdrop";
import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import ListItemIcon from "@mui/material/ListItemIcon";
import Link from "@mui/material/Link";
import Menu from "@mui/material/Menu";
import MenuItem from "@mui/material/MenuItem";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { isAxiosError } from "axios";
import { Link as RouterLink } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { toast } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";
import type {
  GameCategory,
  GameRef,
  LibraryItem,
  LibraryStatus,
  MediaFormat,
  PlatformResponse,
  RegionResponse,
} from "../api/types";
import {
  useAddLibraryItem,
  useAddRom,
  useDeleteLibraryItem,
  useDeleteRom,
  useReplaceRom,
  useUpdateLibraryItem,
  useUpdateRomLabel,
} from "../hooks/useLibrary";
import { useIntegrationsStatus } from "../hooks/useIntegrations";
import { useSetSlipcaseContents } from "../hooks/useSlipcases";
import { useUndoableAction } from "../hooks/useUndoableAction";
import { formatCurrency } from "../utils/currency";
import { gameIdentifier } from "../utils/identifiers";
import { TOAST_OPTIONS } from "../utils/toastOptions";
import ConfirmDialog from "./ConfirmDialog";
import { ADDON_DISPLAY_CATEGORIES } from "./GameDetailParts";
import GogInstallersDialog from "./GogInstallersDialog";
import LibraryItemDialog, { type LibraryItemFormValues, type RomChanges } from "./LibraryItemDialog";
import { conditionLabelKey } from "../utils/conditions";
import { isInCollection, whereaboutsLabelKey } from "../utils/whereabouts";
import { useWhereaboutsLine } from "../hooks/useWhereaboutsLine";
import { showUndoToast } from "./UndoToast";
import { EmptyLine, ListRow, Panel, Pill, PlatformBadge, RowAction, Section, SectionAction } from "./Detail";

interface GameLibrarySectionProps {
  gameId: number;
  // For the Offline installers dialog's title.
  gameName?: string;
  libraryItems: LibraryItem[] | undefined;
  platforms: PlatformResponse[] | undefined;
  regions: RegionResponse[] | undefined;
  gameCategory?: GameCategory | null;
  // An add-on Included in games you own (Linked Add-ons lab): owned through them, no copy needed.
  ownedVia?: GameRef[];
  // An add-on inside wishlisted packs: wishlisted through them.
  wishlistedVia?: GameRef[];
  // Game Shelf lab on: a physical copy's Cover row in the copy dialog gets a Case spine row.
  gameShelf?: boolean;
}

// "Owned via …" (tick) / "Wishlisted via …" (heart): the games or packs an add-on takes its
// status from, with the same icon as that status's badge.
const ViaLine = ({
  label,
  games,
  spaced,
  icon,
}: {
  label: string;
  games: GameRef[];
  spaced: boolean;
  icon: ReactNode;
}) =>
  games.length === 0 ? null : (
    <Typography
      variant="body2"
      color="text.secondary"
      component="div"
      sx={{ display: "flex", alignItems: "center", gap: 1, mb: spaced ? 1.5 : 0 }}
    >
      {icon}
      <Box component="span" sx={{ flexGrow: 1, minWidth: 0 }}>
        {label}{" "}
        {games.map((other, index) => (
          <Fragment key={other.id}>
            {index > 0 ? ", " : null}
            <Link
              component={RouterLink}
              // A pack has an add-on page.
              to={`/${other.category && ADDON_DISPLAY_CATEGORIES.has(other.category) ? "addon" : "game"}/${gameIdentifier(other)}`}
              underline="hover"
            >
              {other.name}
            </Link>
          </Fragment>
        ))}
      </Box>
    </Typography>
  );

const GameLibrarySection = ({
  gameId,
  gameName = "",
  libraryItems,
  platforms,
  regions,
  gameCategory,
  ownedVia = [],
  wishlistedVia = [],
  gameShelf = false,
}: GameLibrarySectionProps) => {
  const { t, i18n } = useTranslation();
  const { data: integrations } = useIntegrationsStatus();
  const [installersOpen, setInstallersOpen] = useState(false);
  // An owned GOG copy offers its offline installers once a GOG account is connected.
  const isGogCopy = (item: LibraryItem) =>
    item.status === "owned" && item.format === "digital" && item.digitalStorefront === "GOG";
  const addLibraryItem = useAddLibraryItem(gameId);
  const updateLibraryItem = useUpdateLibraryItem(gameId);
  const deleteLibraryItem = useDeleteLibraryItem(gameId);
  const addRom = useAddRom(gameId);
  const replaceRom = useReplaceRom(gameId);
  const updateRomLabel = useUpdateRomLabel(gameId);
  const deleteRom = useDeleteRom(gameId);
  const setSlipcaseContents = useSetSlipcaseContents();
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [uploadStep, setUploadStep] = useState<{ current: number; total: number } | null>(null);
  // Moving an owned copy that holds a ROM to the Wishlist deletes the ROM (see
  // library_service.update_library_item) — confirmed first, unlike an ordinary move.
  const [moveConfirmItem, setMoveConfirmItem] = useState<LibraryItem | null>(null);

  const [dialogOpen, setDialogOpen] = useState(false);
  const [dialogItem, setDialogItem] = useState<LibraryItem | null>(null);
  const [dialogStatus, setDialogStatus] = useState<LibraryStatus>("owned");
  const [addMenuAnchor, setAddMenuAnchor] = useState<HTMLElement | null>(null);

  const formatLabels: Record<MediaFormat, string> = {
    physical: t("games.library.formatPhysical"),
    digital: t("games.library.formatDigital"),
    iso: t("games.library.formatIso"),
    rom: t("games.library.formatRom"),
    abandonware: t("games.library.formatAbandonware"),
    other: t("games.library.formatOther"),
  };

  // "collection"/"wishlist" phrases used inside toast/dialog sentences below.
  const statusPhrase: Record<LibraryStatus, string> = {
    owned: t("games.library.collectionPhrase"),
    wishlist: t("games.library.wishlistPhrase"),
  };

  // A wishlisted copy that's on sale: its own green line under the copy's details, with the
  // price, shop and discount spelled out rather than hidden in a tooltip.
  const renderSaleLine = (item: LibraryItem) => {
    if (item.status !== "wishlist" || !item.isOnSale) return null;
    return (
      <Box component="span" sx={{ display: "flex", alignItems: "center", gap: 0.5, color: "vgt.owned", fontWeight: 600 }}>
        <SellOutlinedIcon sx={{ fontSize: 15 }} />
        {t("games.library.onSaleLine", {
          price: formatCurrency(item.salePriceAmount ?? 0, item.salePriceCurrency ?? "USD"),
          shop: item.saleShopName ?? t("common.unknown"),
          cut: item.saleCut ?? 0,
        })}
      </Box>
    );
  };

  // "Physical" / "Digital: Steam" / "ISO" — a storefront only ever exists alongside a Digital
  // format (see LibraryItemDialog.tsx).
  const formatStorefrontLabel = (item: LibraryItem): string | null => {
    if (!item.format) return null;
    // Other shows the user's own name for the format when they gave one.
    const label = item.format === "other" && item.formatOther ? item.formatOther : formatLabels[item.format];
    return item.format === "digital" && item.digitalStorefront
      ? `${label}: ${item.digitalStorefront}`
      : label;
  };

  // "3 Dec 2026 · Humble Bundle · BLES-01234 · Shelf B": only what's set, each part named in a
  // tooltip since a bare value can be ambiguous.
  const renderCopyDetails = (item: LibraryItem) => {
    // A plain date with no time: read in UTC so it never shows the day before.
    const acquiredAt = item.acquiredAt
      ? new Date(`${item.acquiredAt}T00:00:00Z`).toLocaleDateString(i18n.language, {
          day: "numeric",
          month: "short",
          year: "numeric",
          timeZone: "UTC",
        })
      : null;
    const parts = [
      { key: "acquiredAt", value: acquiredAt, label: t("games.library.acquiredAtLabel") },
      { key: "purchasedFrom", value: item.purchasedFrom, label: t("games.library.purchasedFromLabel") },
      { key: "productCode", value: item.productCode, label: t("games.library.productCodeLabel") },
      { key: "location", value: item.location, label: t("games.library.locationLabel") },
    ].filter((part) => part.value);
    if (parts.length === 0) return null;
    return (
      <Box component="span" data-testid="copy-details" sx={{ display: "block" }}>
        {parts.map((part, index) => (
          <Fragment key={part.key}>
            {index > 0 ? " · " : null}
            <Tooltip title={part.label}>
              <Box component="span" aria-label={`${part.label}: ${part.value}`}>
                {part.value}
              </Box>
            </Tooltip>
          </Fragment>
        ))}
      </Box>
    );
  };

  const romNames = (item: LibraryItem) =>
    item.roms.map((rom) => (rom.label ? `${rom.label} (${rom.originalFilename})` : rom.originalFilename)).join(", ");

  const renderRomIcon = (item: LibraryItem) => {
    if (item.roms.length === 0) return null;
    const tooltip = t("games.library.romAttachedTooltip", { count: item.roms.length, name: romNames(item) });
    return (
      <Tooltip title={tooltip}>
        <Box component="span" aria-label={tooltip} sx={{ display: "inline-flex", alignItems: "center" }}>
          <SportsEsportsIcon fontSize="small" color={item.roms.some((rom) => rom.playable) ? "success" : "disabled"} />
          {item.roms.length > 1 ? (
            <Box component="span" sx={{ fontSize: 12, fontWeight: 500, ml: 0.25 }}>
              ×{item.roms.length}
            </Box>
          ) : null}
        </Box>
      </Tooltip>
    );
  };

  const platformBadge = (item: LibraryItem) => {
    const platform = platforms?.find((candidate) => candidate.id === item.platformId);
    return platform?.abbreviation || item.platformName?.split(" ")[0] || "?";
  };

  const { schedule: scheduleItemRemoval, isPending: isItemPending } =
    useUndoableAction<LibraryItem>({
      getId: (item) => item.id,
      onCommit: async (items) => {
        await Promise.all(items.map((item) => deleteLibraryItem.mutateAsync(item.id)));
      },
    });

  // Owned copies first, then the wishlist, as the two tables used to be; sold, traded and lost
  // copies after both, in their own muted "No longer in collection" group.
  const visibleItems = (libraryItems ?? [])
    .filter((item) => !isItemPending(item.id))
    .sort((a, b) => (a.status === b.status ? 0 : a.status === "owned" ? -1 : 1));
  const isGone = (item: LibraryItem) => item.status === "owned" && !isInCollection(item.whereabouts);
  const whereaboutsLine = useWhereaboutsLine();
  const copyGroups = [visibleItems.filter((item) => !isGone(item)), visibleItems.filter(isGone)];

  const handleAddClick = (status: LibraryStatus) => {
    setDialogStatus(status);
    setDialogItem(null);
    setDialogOpen(true);
  };

  const handleEditClick = (rowId: number) => {
    const item = libraryItems?.find((candidate) => candidate.id === rowId);
    if (!item) return;
    setDialogStatus(item.status);
    setDialogItem(item);
    setDialogOpen(true);
  };

  const handleRemove = (item: LibraryItem) => {
    const { undo } = scheduleItemRemoval([item]);
    showUndoToast(t("games.library.removedFromToast", { count: 1, phrase: statusPhrase[item.status] }), undo, 5000);
  };

  const handleMoveClick = async (rowId: number, currentStatus: LibraryStatus, confirmed = false) => {
    const item = libraryItems?.find((candidate) => candidate.id === rowId);
    if (!item) return;
    const targetStatus: LibraryStatus = currentStatus === "owned" ? "wishlist" : "owned";
    if (targetStatus === "wishlist" && item.roms.length > 0 && !confirmed) {
      setMoveConfirmItem(item);
      return;
    }
    try {
      await updateLibraryItem.mutateAsync({ itemId: item.id, input: { status: targetStatus } });
      toast.success(
        t("games.library.moveSuccessToast", { phrase: statusPhrase[targetStatus] }),
        TOAST_OPTIONS
      );
    } catch (error) {
      console.error("Error moving game status:", error);
      toast.error(
        t("games.library.moveErrorToast", { phrase: statusPhrase[targetStatus] }),
        TOAST_OPTIONS
      );
    }
  };

  // Each ROM change is its own request, applied one at a time once the copy is saved (a new
  // copy only has an id after the create call returns). Removals go first so a replace-by-
  // remove-and-add never briefly holds both files.
  const applyRomChanges = async (itemId: number, changes: RomChanges): Promise<boolean> => {
    const uploads = [
      ...changes.replaced.map((change) => () =>
        replaceRom.mutateAsync({ romId: change.romId, file: change.file, onProgress: setUploadProgress })
      ),
      ...changes.added.map((change) => () =>
        addRom.mutateAsync({ itemId, file: change.file, label: change.label, onProgress: setUploadProgress })
      ),
    ];
    try {
      for (const romId of changes.removed) {
        await deleteRom.mutateAsync(romId);
      }
      for (const change of changes.relabelled) {
        await updateRomLabel.mutateAsync(change);
      }
      for (const [index, upload] of uploads.entries()) {
        setUploadStep({ current: index + 1, total: uploads.length });
        setUploadProgress(0);
        await upload();
      }
      return true;
    } catch (error) {
      console.error("Error saving ROM:", error);
      const detail = isAxiosError<{ detail?: string }>(error) ? error.response?.data?.detail : undefined;
      toast.error(
        typeof detail === "string"
          ? t("games.library.romSaveErrorDetailToast", { detail })
          : t("games.library.romSaveErrorToast"),
        TOAST_OPTIONS
      );
      return false;
    } finally {
      setUploadProgress(null);
      setUploadStep(null);
    }
  };

  const handleDialogSubmit = async (
    { slipcaseContentIds, ...formValues }: LibraryItemFormValues,
    romChanges: RomChanges
  ) => {
    // null, not undefined: an update leaves out undefined fields, so clearing the price, the
    // region, the rating board, Contents, the count, the condition or the Other text would
    // otherwise never reach the server.
    const values = {
      ...formValues,
      price: formValues.price ?? null,
      regionId: formValues.regionId ?? null,
      ratingBoard: formValues.ratingBoard ?? null,
      physicalContents: formValues.physicalContents ?? null,
      condition: formValues.condition ?? null,
      mediaCount: formValues.mediaCount ?? null,
      formatOther: formValues.formatOther ?? null,
      purchasedFrom: formValues.purchasedFrom ?? null,
      productCode: formValues.productCode ?? null,
      location: formValues.location ?? null,
    };
    let savedItem: LibraryItem;
    try {
      if (dialogItem) {
        savedItem = await updateLibraryItem.mutateAsync({
          itemId: dialogItem.id,
          input: { ...values, status: dialogStatus },
        });
      } else {
        savedItem = await addLibraryItem.mutateAsync({ ...values, status: dialogStatus });
      }
    } catch (error) {
      console.error("Error saving library item:", error);
      toast.error(
        t("games.library.saveErrorToast", { phrase: statusPhrase[dialogStatus] }),
        TOAST_OPTIONS
      );
      return;
    }
    // Like the ROMs, what's in a slipcase is saved once the slipcase itself is.
    const contentsBefore = (savedItem.slipcaseContents ?? []).map((copy) => copy.copyId);
    if (
      slipcaseContentIds &&
      (slipcaseContentIds.length !== contentsBefore.length ||
        slipcaseContentIds.some((copyId) => !contentsBefore.includes(copyId)))
    ) {
      try {
        await setSlipcaseContents.mutateAsync({ itemId: savedItem.id, copyIds: slipcaseContentIds });
      } catch (error) {
        console.error("Error saving the slipcase's games:", error);
        toast.error(t("games.library.slipcaseSaveErrorToast"), TOAST_OPTIONS);
        setDialogOpen(false);
        return;
      }
    }
    if (!(await applyRomChanges(savedItem.id, romChanges))) {
      // The copy (and whichever ROM changes did go through) is saved; the toast says to open
      // it again to retry the rest, which starts from what the server now actually holds.
      setDialogOpen(false);
      return;
    }
    toast.success(
      dialogItem
        ? t("games.library.updateSuccessToast", { phrase: statusPhrase[dialogStatus] })
        : t("games.library.addSuccessToast", { phrase: statusPhrase[dialogStatus] }),
      TOAST_OPTIONS
    );
    setDialogOpen(false);
  };

  const isMutating =
    addLibraryItem.isPending ||
    updateLibraryItem.isPending ||
    deleteLibraryItem.isPending ||
    setSlipcaseContents.isPending;

  return (
    <>
      {isMutating && (
        <Backdrop
          sx={{ color: "#fff", zIndex: (theme) => theme.zIndex.modal + 1 }}
          open={isMutating}
        >
          <CircularProgress color="inherit" />
        </Backdrop>
      )}
      <Section
        id="library"
        title={t("games.library.title")}
        action={
          <SectionAction
            icon={<AddIcon />}
            label={t("games.library.addCopy")}
            onClick={(event) => setAddMenuAnchor(event.currentTarget)}
            aria-haspopup="menu"
          />
        }
      >
        <Menu anchorEl={addMenuAnchor} open={addMenuAnchor !== null} onClose={() => setAddMenuAnchor(null)}>
          <MenuItem
            onClick={() => {
              setAddMenuAnchor(null);
              handleAddClick("owned");
            }}
          >
            <ListItemIcon>
              <CheckIcon fontSize="small" />
            </ListItemIcon>
            {t("games.library.addToCollection")}
          </MenuItem>
          <MenuItem
            onClick={() => {
              setAddMenuAnchor(null);
              handleAddClick("wishlist");
            }}
          >
            <ListItemIcon>
              <FavoriteIcon fontSize="small" />
            </ListItemIcon>
            {t("games.library.addToWishlist")}
          </MenuItem>
        </Menu>
        <ViaLine
          label={t("games.addonLinks.ownedVia")}
          games={ownedVia}
          spaced={visibleItems.length > 0}
          icon={<CheckIcon fontSize="small" color="success" />}
        />
        <ViaLine
          label={t("games.addonLinks.wishlistedVia")}
          games={wishlistedVia}
          spaced={visibleItems.length > 0}
          icon={<FavoriteIcon fontSize="small" sx={{ color: "vgt.wishlist" }} />}
        />
        {visibleItems.length === 0 ? (
          ownedVia.length > 0 || wishlistedVia.length > 0 ? null : (
            <EmptyLine>{t("games.library.empty")}</EmptyLine>
          )
        ) : (
          copyGroups.map((items, groupIndex) =>
            items.length === 0 ? null : (
              <Fragment key={groupIndex}>
                {groupIndex === 1 ? (
                  <Typography variant="overline" color="text.secondary" component="div" sx={{ mt: copyGroups[0].length ? 2 : 0 }}>
                    {t("games.library.goneGroup")}
                  </Typography>
                ) : null}
                <Box sx={groupIndex === 1 ? { opacity: 0.7 } : undefined} data-testid={groupIndex === 1 ? "gone-copies" : undefined}>
                  <Panel>
                    {items.map((item) => {
                      const owned = item.status === "owned";
                      const whereabouts = owned ? whereaboutsLine(item) : null;
                      // Format, then a physical copy's contents ("Cartridge", "3 discs"), case
                      // ("Steelbook", "+ Steelbook", "Outer slipcase") and condition ("Like New").
                      const physical = item.format === "physical";
                      const formatLine = [
                        formatStorefrontLabel(item),
                        physical && item.physicalContents
                          ? item.mediaCount && item.mediaCount > 1
                            ? t(`games.library.mediaCount.${item.physicalContents}`, { count: item.mediaCount })
                            : t(`games.library.contents.${item.physicalContents}`)
                          : null,
                        physical && item.caseType !== "standard" ? t(`games.library.caseTypeShort.${item.caseType}`) : null,
                        physical && item.outerSlipcase ? t("games.library.outerSlipcase") : null,
                        physical && item.condition ? t(conditionLabelKey(item.condition)) : null,
                      ]
                        .filter(Boolean)
                        .join(" · ");
                      return (
                        <ListRow
                          key={item.id}
                          label={item.platformName ?? t("games.about.unknownPlatform")}
                          onClick={() => handleEditClick(item.id)}
                          leading={<PlatformBadge>{platformBadge(item)}</PlatformBadge>}
                          title={item.platformName ?? t("games.about.unknownPlatform")}
                          subtitle={
                            <>
                              {formatLine || item.roms.length ? (
                                <Box component="span" sx={{ display: "flex", alignItems: "center", gap: 0.75 }}>
                                  {formatLine}
                                  {renderRomIcon(item)}
                                </Box>
                              ) : null}
                              {item.edition ? <Box component="span" sx={{ display: "block" }}>{item.edition}</Box> : null}
                              {renderCopyDetails(item)}
                              {item.slipcase ? (
                                <Box component="span" sx={{ display: "block" }}>
                                  {t("games.library.inSlipcase", { name: item.slipcase.game.name })}
                                </Box>
                              ) : null}
                              {item.slipcaseContents?.length ? (
                                <Box component="span" sx={{ display: "block" }}>
                                  {t("games.library.slipcaseHolds", {
                                    names: item.slipcaseContents.map((copy) => copy.game.name).join(", "),
                                  })}
                                </Box>
                              ) : null}
                              {whereabouts ? (
                                <Box component="span" sx={{ display: "block" }} data-testid="copy-whereabouts">
                                  {whereabouts}
                                </Box>
                              ) : null}
                              {renderSaleLine(item)}
                            </>
                          }
                          trailing={
                            owned && item.whereabouts !== "in_collection" ? (
                              <Pill small tone={item.whereabouts === "loaned" ? "accent" : undefined}>
                                {t(whereaboutsLabelKey(item.whereabouts))}
                              </Pill>
                            ) : (
                              <Pill small tone={owned ? "owned" : "wishlist"} icon={owned ? <CheckIcon /> : <FavoriteIcon />}>
                                {owned ? t("games.library.ownedChip") : t("games.library.wishlistChip")}
                              </Pill>
                            )
                          }
                          actions={
                            <>
                              {integrations?.gogConnected && isGogCopy(item) && (
                                <RowAction
                                  title={t("games.gogInstallers.openButton")}
                                  icon={<CloudDownloadIcon fontSize="small" />}
                                  onClick={() => setInstallersOpen(true)}
                                />
                              )}
                              <RowAction
                                title={owned ? t("table.moveToWishlist") : t("table.moveToCollection")}
                                icon={owned ? <FavoriteBorderIcon fontSize="small" /> : <CheckIcon fontSize="small" />}
                                onClick={() => void handleMoveClick(item.id, item.status)}
                              />
                              <RowAction
                                title={t("common.remove")}
                                icon={<DeleteOutlineOutlinedIcon fontSize="small" />}
                                onClick={() => handleRemove(item)}
                              />
                            </>
                          }
                        />
                      );
                    })}
                  </Panel>
                </Box>
              </Fragment>
            )
          )
        )}
      </Section>
      {installersOpen && (
        <GogInstallersDialog open gameId={gameId} gameName={gameName} onClose={() => setInstallersOpen(false)} />
      )}

        <LibraryItemDialog
          open={dialogOpen}
          title={
            dialogItem
              ? t("games.library.updateDialogTitle", { phrase: statusPhrase[dialogStatus] })
              : t("games.library.addDialogTitle", { phrase: statusPhrase[dialogStatus] })
          }
          status={dialogStatus}
          platforms={platforms ?? []}
          regions={regions ?? []}
          gameCategory={gameCategory}
          defaultValues={
            dialogItem
              ? {
                  platformId: dialogItem.platformId ?? undefined,
                  regionId: dialogItem.regionId ?? undefined,
                  format: dialogItem.format ?? "physical",
                  digitalStorefront: dialogItem.digitalStorefront ?? "",
                  ratingBoard: dialogItem.ratingBoard ?? undefined,
                  edition: dialogItem.edition ?? "",
                  price: dialogItem.price ?? undefined,
                  acquiredAt: dialogItem.acquiredAt ?? "",
                  targetPrice: dialogItem.targetPrice ?? undefined,
                  trackForSales: dialogItem.trackForSales,
                  caseType: dialogItem.caseType,
                  outerSlipcase: dialogItem.outerSlipcase,
                  slipcaseCopyId: dialogItem.slipcase?.copyId ?? null,
                  slipcaseContentIds: (dialogItem.slipcaseContents ?? []).map((copy) => copy.copyId),
                  physicalContents: dialogItem.physicalContents ?? undefined,
                  condition: dialogItem.condition ?? undefined,
                  whereabouts: dialogItem.whereabouts,
                  whereaboutsTo: dialogItem.whereaboutsTo,
                  whereaboutsDate: dialogItem.whereaboutsDate,
                  soldPrice: dialogItem.soldPrice,
                  mediaCount: dialogItem.mediaCount ?? undefined,
                  formatOther: dialogItem.formatOther ?? "",
                  purchasedFrom: dialogItem.purchasedFrom ?? "",
                  productCode: dialogItem.productCode ?? "",
                  location: dialogItem.location ?? "",
                  notes: dialogItem.notes ?? "",
                }
              : undefined
          }
          existingRoms={dialogItem?.roms ?? []}
          coverGameId={dialogStatus === "owned" ? gameId : undefined}
          // The saved copy as the library refetches it, so a new cover shows straight away.
          coverCopy={dialogItem ? (libraryItems?.find((item) => item.id === dialogItem.id) ?? dialogItem) : null}
          gameShelf={gameShelf}
          gogInstallersGameId={
            integrations?.gogConnected && dialogItem && isGogCopy(dialogItem) ? gameId : undefined
          }
          uploadProgress={uploadProgress}
          uploadStep={uploadStep}
          onClose={() => setDialogOpen(false)}
          onSubmit={(values, romChange) => void handleDialogSubmit(values, romChange)}
          submitLabel={dialogItem ? t("games.library.updateLabel") : t("common.add")}
        />
        <ConfirmDialog
          open={moveConfirmItem != null}
          title={t("games.library.moveWithRomTitle")}
          description={
            moveConfirmItem?.roms.some((rom) => rom.saveStateCount > 0 || rom.hasInGameSave)
              ? t("games.library.moveWithRomAndSavesDescription", {
                  count: moveConfirmItem.roms.length,
                  name: romNames(moveConfirmItem),
                })
              : t("games.library.moveWithRomDescription", {
                  count: moveConfirmItem?.roms.length ?? 0,
                  name: moveConfirmItem ? romNames(moveConfirmItem) : "",
                })
          }
          confirmLabel={t("games.library.moveWithRomConfirm")}
          confirmColor="error"
          onClose={() => setMoveConfirmItem(null)}
          onConfirm={() => {
            const item = moveConfirmItem;
            setMoveConfirmItem(null);
            if (item) void handleMoveClick(item.id, item.status, true);
          }}
        />
    </>
  );
};

export default GameLibrarySection;
