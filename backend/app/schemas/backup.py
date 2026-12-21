from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.base import CamelModel

# 2 added the optional rom_files/rom_save_states/bios_files sections (full backups only);
# 3 added target prices, ignored price lookups, account settings and included_files (which
# kinds of files a .zip carries); 4 added a custom game's screenshots, artwork and videos;
# 5 added Toys-to-Life ownership, ratings, notes and tags; 7 added a game's screensaver opt-out;
# 8 added the screensaver's What to show settings; 9 added a copy's Steelbook flag, physical
# contents (e.g. code in the box, number of discs) and custom Other format text; 10 added manual
# add-on links; 11 added a link's Included mark; 12 its pre-order bonus mark; 13 Manuals &
# Documents on devices, accessories and Toys-to-Life packs, and the copy a game document is for;
# 14 a copy's Purchased from, Product code and Location; 15 a copy's case type (standard,
# Steelbook, or both), replacing the Steelbook flag, which older files still restore from,
# its condition (one scale with hardware, whose old "new" restores as Mint), and the
# Whereabouts of game copies, devices and accessories; 16 hardware links (accessory to device,
# with the Bundled mark, and accessory to accessory), device and accessory tags and notes, a
# device's and an accessory's rating board and reference catalog entry, and an accessory's
# revision, edition and summary; 17 a physical copy's cover and the Game Shelf spine cut from
# it; 18 a copy's purchase price, which older files never carried; 19 the minutes a play session
# added to its platform's playtime and the day it was played (older files' sessions aren't added);
# 20 the Slipcase case type and the slipcase a copy is kept in; 21 a copy's own outer slipcase and
# its cut spine's proportions.
# Older files still restore — the new parts default to empty.
BACKUP_FORMAT_VERSION = 21


class _BackupRow(BaseModel):
    """Base for the backup file's *internal* row shapes. Deliberately plain snake_case,
    not CamelModel — this is a machine-written/machine-read file format the frontend only
    ever handles as an opaque blob (download/upload), not a parsed API response, so it
    doesn't need to follow the camelCase API-boundary convention."""

    model_config = ConfigDict(extra="ignore")


class BackupPlatform(_BackupRow):
    id: int
    igdb_id: int | None = None
    name: str
    slug: str | None = None
    abbreviation: str | None = None
    logo_url: str | None = None


class BackupRegion(_BackupRow):
    id: int
    name: str


class BackupTag(_BackupRow):
    id: int
    name: str
    color: str | None = None


class BackupGameVideo(_BackupRow):
    name: str | None = None
    video_id: str


class BackupGame(_BackupRow):
    # Deliberately covers only base, user-relevant Game columns — not the catalog-richness
    # relations added in M8 (genres/companies/franchises/collections/platforms-as-released-
    # on/screenshots/artworks/videos/release_dates). Those are a cache of IGDB's own catalog
    # data, fully re-derivable with one Resync per game; backup/restore exists to protect
    # data that *isn't* recoverable from anywhere else (the library itself, and everything
    # the user typed: progress, ratings, notes, sessions, tags). A documented scope choice,
    # not an oversight — revisit if richness data ever stops being cheap to re-fetch.
    # The exception is a custom game's screenshots, artwork and videos (version 4+): nothing
    # can re-fetch those, so they're kept, in order, on custom games only.
    id: int
    igdb_id: int | None = None
    name: str
    slug: str | None = None
    summary: str | None = None
    storyline: str | None = None
    igdb_url: str | None = None
    first_release_date: int | None = None
    cover_url: str | None = None
    category: str | None = None
    igdb_category_id: int | None = None
    parent_game_id: int | None = None
    # Your overall rating (1-10). Backups from before it existed carry ratings per platform on
    # game_progress instead, which restore folds into this (see backup_service.restore_backup).
    user_rating: int | None = None
    # Left out of the Screensaver lab (version 7+); older backups restore every game as in.
    screensaver_excluded: bool = False
    screenshot_urls: list[str] = []
    artwork_urls: list[str] = []
    videos: list[BackupGameVideo] = []
    # The local player count set by hand (the IGDB-backed counts come back with a resync).
    local_players_override: int | None = None


class BackupLibraryItem(_BackupRow):
    id: int
    game_id: int
    platform_id: int | None = None
    region_id: int | None = None
    status: str
    format: str | None = None
    digital_storefront: str | None = None
    rating_board: str | None = None
    edition: str | None = None
    acquired_at: str | None = None
    notes: str | None = None
    # Version 18+: the purchase price. Missing means an older file, which restores without one.
    price: float | None = None
    # The Sale - Tracked target price (version 3+).
    target_price: float | None = None
    # Version 9-14 only: replaced by case_type, kept so those files still restore.
    steelbook: bool = False
    physical_contents: str | None = None
    media_count: int | None = None
    format_other: str | None = None
    # Version 14+.
    purchased_from: str | None = None
    product_code: str | None = None
    location: str | None = None
    # Version 15+: standard, steelbook or standard_and_steelbook, and from version 20 slipcase.
    # Missing means an older file,
    # which falls back to the steelbook flag above.
    case_type: str | None = None
    # Version 15+: sealed, mint, like_new, very_good, good, fair or damaged; None is not set.
    condition: str | None = None
    # Version 15+: where an owned copy is, and its details. Missing means in the collection.
    whereabouts: str | None = None
    whereabouts_to: str | None = None
    whereabouts_date: str | None = None
    sold_price: float | None = None
    # Version 17+: the copy's case insert scan, its cut spine (uploads/case-scans/ and
    # uploads/case-spines/, in a full backup's files/images/) and the picked edges.
    spine_scan_url: str | None = None
    spine_image_url: str | None = None
    spine_left: float | None = None
    spine_right: float | None = None
    # Version 20+: the id of the slipcase copy it's kept in.
    slipcase_copy_id: int | None = None
    # Version 21+: whether the copy came in an outer slipcase, and its cut spine's width over its
    # height.
    outer_slipcase: bool = False
    spine_aspect: float | None = None


class BackupGameProgress(_BackupRow):
    id: int
    game_id: int
    # Optional for backward compatibility with backups taken before per-platform Progress —
    # restore skips any row where this is missing (see backup_service.restore_backup).
    platform_id: int | None = None
    play_status: str
    playtime_minutes: int = 0
    # Only in backups from before the overall rating (Game.user_rating); read on restore, never
    # written.
    rating: float | None = None
    review: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    last_played_at: str | None = None


class BackupPlaySession(_BackupRow):
    id: int
    game_id: int
    platform_id: int | None = None
    started_at: str
    ended_at: str | None = None
    duration_minutes: int | None = None
    counted_minutes: int | None = None
    played_on: str | None = None
    notes: str | None = None


class BackupNote(_BackupRow):
    id: int
    game_id: int
    body: str


class BackupGuide(_BackupRow):
    """A Guides, Cheats & more entry. A file entry's file is in a .zip backup made with guides on
    (files/guides/<stored_filename>); its rendered copy never is — a restore rebuilds it."""

    id: int
    game_id: int
    name: str
    kind: str
    platform_id: int | None = None
    # The library copy it's for (its id, kept by a restore).
    copy_id: int | None = None
    source: str
    url: str | None = None
    original_filename: str | None = None
    stored_filename: str | None = None
    media_format: str | None = None
    size_bytes: int | None = None


class _BackupDocumentFile(_BackupRow):
    """The parts every document shares. A file entry's file is in a .zip backup made with
    documents on (files/documents/<stored_filename>); its rendered copy never is."""

    name: str
    kind: str
    source: str
    url: str | None = None
    original_filename: str | None = None
    stored_filename: str | None = None
    media_format: str | None = None
    size_bytes: int | None = None


class BackupHardwareDocument(_BackupDocumentFile):
    """A device's or accessory's document (version 13+). Devices, accessories and their
    copies keep their ids in a backup, so it names them directly."""

    id: int
    device_id: int | None = None
    accessory_id: int | None = None
    user_device_id: int | None = None
    user_accessory_id: int | None = None


class BackupToysToLifeDocument(_BackupDocumentFile):
    """A Toys-to-Life pack's document (version 13+), inside its pack's row. Copies have no
    ids in a backup, so the copy it's for is its position in the pack's `copies`."""

    copy_index: int | None = None


class BackupGameTag(_BackupRow):
    game_id: int
    tag_id: int


class BackupAddonLink(_BackupRow):
    """A manual "works with" link between an add-on and another game (version 10+)."""

    addon_game_id: int
    game_id: int
    # Included in that game (version 11+); older backups restore every link as works-with.
    included: bool = False
    # A pre-order bonus for that game (version 12+).
    preorder_bonus: bool = False


class BackupToysToLifeCopy(_BackupRow):
    status: str
    price: float | None = None
    notes: str | None = None


class BackupToysToLifeItem(_BackupRow):
    """Your own state on one Toys-to-Life pack (version 5+). The packs themselves are seeded
    reference data, so a row goes by (line, set_number) rather than an id — the same pack
    has the same key on every install."""

    line: str
    set_number: str
    copies: list[BackupToysToLifeCopy] = []
    rating: int | None = None
    notes: list[str] = []
    tag_ids: list[int] = []
    documents: list[BackupToysToLifeDocument] = []


class BackupManufacturer(_BackupRow):
    id: int
    name: str


class BackupHardwarePlatform(_BackupRow):
    id: int
    name: str


class BackupHardwareType(_BackupRow):
    id: int
    name: str


class BackupAccessoryType(_BackupRow):
    id: int
    name: str


class BackupStorageVariant(_BackupRow):
    id: int
    name: str


class BackupColor(_BackupRow):
    id: int
    name: str


class BackupHardware(_BackupRow):
    id: int
    uuid: str
    manufacturer_id: int
    hardware_platform_id: int | None = None
    hardware_type_id: int
    official_name: str
    model: str | None = None
    revision: str | None = None
    storage_variant_id: int | None = None
    color_id: int | None = None
    external_source: str | None = None
    external_id: str | None = None
    # Version 16+. The reference entry is curated data a restore doesn't touch, so its id
    # still means the same entry (dropped if it's gone).
    rating_board: str | None = None
    hardware_reference_entry_id: int | None = None


class BackupAccessory(_BackupRow):
    id: int
    uuid: str
    manufacturer_id: int
    accessory_type_id: int
    official_name: str
    model: str | None = None
    release_date: int | None = None
    color_id: int | None = None
    image_url: str | None = None
    external_source: str | None = None
    external_id: str | None = None
    # Version 16+.
    revision: str | None = None
    edition: str | None = None
    summary: str | None = None
    rating_board: str | None = None
    hardware_reference_entry_id: int | None = None


class BackupAccessoryCompatibility(_BackupRow):
    accessory_id: int
    hardware_platform_id: int


class BackupAccessoryDeviceLink(_BackupRow):
    """An accessory linked to a specific device (version 16+)."""

    accessory_id: int
    device_id: int
    # It came bundled with that device.
    bundled: bool = False


class BackupAccessoryLink(_BackupRow):
    """An accessory linked to another accessory, from the first one's side (version 16+)."""

    accessory_id: int
    linked_accessory_id: int


class BackupDeviceTag(_BackupRow):
    device_id: int
    tag_id: int


class BackupAccessoryTag(_BackupRow):
    accessory_id: int
    tag_id: int


class BackupDeviceNote(_BackupRow):
    id: int
    device_id: int
    body: str


class BackupAccessoryNote(_BackupRow):
    id: int
    accessory_id: int
    body: str


class BackupUserHardware(_BackupRow):
    id: int
    hardware_id: int
    status: str
    condition: str | None = None
    purchase_price: float | None = None
    serial_number: str | None = None
    notes: str | None = None
    # Version 15+: where an owned copy is, and its details. Missing means in the collection.
    whereabouts: str | None = None
    whereabouts_to: str | None = None
    whereabouts_date: str | None = None
    sold_price: float | None = None


class BackupUserAccessory(_BackupRow):
    id: int
    accessory_id: int
    status: str
    condition: str | None = None
    purchase_price: float | None = None
    serial_number: str | None = None
    notes: str | None = None
    # Version 15+: where an owned copy is, and its details. Missing means in the collection.
    whereabouts: str | None = None
    whereabouts_to: str | None = None
    whereabouts_date: str | None = None
    sold_price: float | None = None


class BackupRomFile(_BackupRow):
    id: int
    library_item_id: int
    label: str | None = None
    original_filename: str
    stored_filename: str
    size_bytes: int
    extension: str
    is_archive: bool = False
    sram_stored_filename: str | None = None
    sram_size_bytes: int | None = None
    sram_updated_at: str | None = None


class BackupRomSaveState(_BackupRow):
    id: int
    rom_file_id: int
    stored_filename: str
    screenshot_filename: str | None = None
    screenshot_media_type: str | None = None
    size_bytes: int
    created_at: str | None = None


class BackupBiosFile(_BackupRow):
    id: int
    system: str
    filename: str
    stored_filename: str
    size_bytes: int
    md5: str


class BackupSalesIgnored(_BackupRow):
    """A game a price provider's lookup was told to skip (Sale - Ignored List). The price
    caches themselves aren't backed up — they refetch — only these choices are."""

    provider: Literal["itad", "platprices"]
    game_id: int


class BackupSettings(_BackupRow):
    """Account settings kept on the server. Store region isn't here: it's kept per browser."""

    currency: str | None = None
    overview_layout: list[dict] | None = None
    game_filter_fields: list[dict] | None = None
    saved_game_filters: list[dict] | None = None
    steam_id_64: str | None = None
    # The Screensaver lab's time per cover (version 7+); null = the default.
    screensaver_interval_seconds: int | None = None
    # What the screensaver shows (version 8+); older backups restore the defaults.
    screensaver_show_owned: bool = True
    screensaver_show_wishlist: bool = False
    screensaver_include_custom: bool = True


class BackupLabFeature(_BackupRow):
    id: str
    enabled: bool


class BackupGameCaseChoice(_BackupRow):
    """A game case's Show on shelf choice. The cases themselves are curated data (seeded from
    docs/data/game_cases), so only your choice is backed up, keyed by platform slug."""

    platform_slug: str
    shown: bool


class BackupIncludedFiles(_BackupRow):
    """Which kinds of files a .zip backup carries under files/ — a restore only replaces
    those kinds, leaving the rest as they are."""

    roms: bool = False
    bios: bool = False
    images: bool = False
    guides: bool = False
    # Device, accessory and Toys-to-Life document files.
    documents: bool = False


class BackupPayload(_BackupRow):
    version: int
    exported_at: str
    platforms: list[BackupPlatform] = []
    regions: list[BackupRegion] = []
    tags: list[BackupTag] = []
    games: list[BackupGame] = []
    library_items: list[BackupLibraryItem] = []
    game_progress: list[BackupGameProgress] = []
    play_sessions: list[BackupPlaySession] = []
    notes: list[BackupNote] = []
    game_tags: list[BackupGameTag] = []
    # Guides, Cheats & more entries, links and files alike (files only in a .zip made with guides).
    guides: list[BackupGuide] = []
    # Version 10+.
    addon_links: list[BackupAddonLink] = []
    manufacturers: list[BackupManufacturer] = []
    hardware_platforms: list[BackupHardwarePlatform] = []
    hardware_types: list[BackupHardwareType] = []
    accessory_types: list[BackupAccessoryType] = []
    storage_variants: list[BackupStorageVariant] = []
    colors: list[BackupColor] = []
    hardware: list[BackupHardware] = []
    accessories: list[BackupAccessory] = []
    accessory_compatibility: list[BackupAccessoryCompatibility] = []
    # Version 16+. Restoring an older backup leaves devices and accessories without links,
    # tags or notes, as that backup had them.
    accessory_device_links: list[BackupAccessoryDeviceLink] = []
    accessory_links: list[BackupAccessoryLink] = []
    device_tags: list[BackupDeviceTag] = []
    accessory_tags: list[BackupAccessoryTag] = []
    device_notes: list[BackupDeviceNote] = []
    accessory_notes: list[BackupAccessoryNote] = []
    user_hardware: list[BackupUserHardware] = []
    user_accessories: list[BackupUserAccessory] = []
    sales_ignored: list[BackupSalesIgnored] = []
    toys_to_life: list[BackupToysToLifeItem] = []
    # Device and accessory documents, links and files alike (files only in a .zip made with
    # documents).
    hardware_documents: list[BackupHardwareDocument] = []
    # Version 6+. Restoring an older backup leaves Labs and the shelf's cases as they are.
    lab_features: list[BackupLabFeature] = []
    game_cases: list[BackupGameCaseChoice] = []
    settings: BackupSettings | None = None
    # .zip backups only (the files themselves under files/<...>). Null in a version-2 .zip,
    # which always carried ROMs and BIOS files.
    included_files: BackupIncludedFiles | None = None
    rom_files: list[BackupRomFile] = []
    rom_save_states: list[BackupRomSaveState] = []
    bios_files: list[BackupBiosFile] = []


class BackupRestoreResult(CamelModel):
    restored_games: int
    restored_library_items: int
    safety_snapshot_path: str
    restored_devices: int = 0
    restored_accessories: int = 0
    # Only a .zip carrying those files brings them back; 0 otherwise.
    restored_roms: int = 0
    restored_bios_files: int = 0
    restored_images: int = 0
    restored_guide_files: int = 0
    restored_document_files: int = 0


class FullBackupLinkRequest(CamelModel):
    """Which files the .zip backup carries (at least one, or it would just be the .json)."""

    roms: bool = False
    bios: bool = False
    images: bool = False
    guides: bool = False
    documents: bool = False


class FullBackupLinkResponse(CamelModel):
    url: str  # signed, short-lived; the browser downloads the .zip straight from it


class RestoreStatusResponse(CamelModel):
    status: Literal["idle", "running", "completed", "failed"]
    started_at: str | None
    finished_at: str | None
    result: BackupRestoreResult | None
    error: str | None
