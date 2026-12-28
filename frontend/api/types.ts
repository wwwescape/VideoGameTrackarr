export type GameCategory =
  | "main_game"
  | "dlc_addon"
  | "expansion"
  | "bundle"
  | "standalone_expansion"
  | "mod"
  | "episode"
  | "season"
  | "remake"
  | "remaster"
  | "expanded_game"
  | "port"
  | "fork"
  | "pack"
  | "update";

export interface PlatformResponse {
  id: number;
  igdbId: number | null;
  name: string;
  slug: string | null;
  abbreviation: string | null;
}

// Game Shelf (a Labs feature): how a platform's standard game case looks, from the curated
// docs/data/game_cases/Game_Cases.csv. Sizes are real millimetres, colours "#rrggbb".
export interface GameCaseLook {
  platformSlug: string;
  caseLabel: string;
  heightMm: number;
  spineMm: number;
  // How much of the case shows above the logo band (e.g. a PS3 case's clear top), in mm.
  caseTopMm: number;
  caseColor: string;
  logoBandColor: string;
  // The logo band's share of the spine's height, in percent.
  logoBandHeightPct: number;
  // A file in assets/game-cases/; null shows the platform's short name instead.
  logo: string | null;
  // Draws the logo as a one-colour silhouette in this colour; null keeps the file's colours.
  logoColor: string | null;
  // The thin line under the logo band (PS3's red, PS4's white); null for none.
  logoLineColor: string | null;
  titleBandColor: string;
  titleTextColor: string;
}

// A Settings > Game Cases row.
export interface GameCase extends GameCaseLook {
  id: number;
  platformName: string;
  shown: boolean;
  physicalGames: number;
  abbreviation: string | null;
  logoUrl: string | null;
}

// A platform on the shelf and the case its games are drawn in.
export interface ShelfPlatform {
  id: number;
  name: string;
  slug: string | null;
  // The short name the logo band falls back to when the case has no logo file.
  abbreviation: string | null;
  logoUrl: string | null;
  case: GameCaseLook;
}

// A game's copy inside a slipcase, as both shelves get it.
export interface SlipcaseContentEntry {
  gameId: number;
  name: string;
  // Which case it's in: the slipcase is as wide as the cases inside.
  caseType: CaseType;
  // In a sleeve of its own, which makes it wider.
  outerSlipcase?: boolean;
  // That sleeve's own spine's width over its height, when it has a cover.
  spineAspect?: number | null;
  onLoan?: boolean;
}

// The owner's shelf only: what links to the game, and who has it when it's on loan.
export interface ShelfSlipcaseContent extends SlipcaseContentEntry {
  uuid: string;
  slug: string | null;
  loanedTo?: string | null;
}

// The contents a shelf's cases carry: the owner's or the share page's.
export type SlipcaseContentOf<C extends ShelfCaseEntry> = NonNullable<C["contents"]>[number];

// What both shelves (private and the share page's) need to draw one case.
export interface ShelfCaseEntry {
  gameId: number;
  name: string;
  platformId: number;
  // Drawn as a Steelbook: the platform's case in a steel case. Every physical copy is a case of
  // its own, and a copy that came with a standard case and a Steelbook is two.
  steelbook: boolean;
  // The copy is on loan: drawn dimmed.
  onLoan?: boolean;
  // Game Shelf lab: the copy's real spine, cut from its case insert scan; drawn instead of the
  // case's own logo and title bands. Never on a Steelbook, but on a slipcase around one.
  spineImageUrl?: string | null;
  // A slipcase: a box set's, standing for the copies inside (in the order the games came out),
  // or one copy's own outer slipcase, which has no contents.
  slipcase?: boolean;
  // The copy's own case type: what an outer slipcase has inside.
  caseType?: CaseType;
  // A slipcase's own spine's width over its height: how wide it's drawn.
  spineAspect?: number | null;
  contents?: SlipcaseContentEntry[];
}

// One case on the Game Shelf: one physical copy you own (two for a copy with both cases).
export interface ShelfCase extends ShelfCaseEntry {
  uuid: string;
  // The copy behind the case (the owner's shelf only).
  copyId: number;
  // Who has it, when known (the owner's shelf only; the share page never gets it).
  loanedTo?: string | null;
  slug: string | null;
  contents?: ShelfSlipcaseContent[];
}

export interface GameShelf {
  // In the requested sort order.
  cases: ShelfCase[];
  platforms: ShelfPlatform[];
}

export interface PublicGameShelf {
  cases: ShelfCaseEntry[];
  platforms: ShelfPlatform[];
}


// A Games → Platforms card: a platform with copies in your library.
export interface LibraryPlatform {
  id: number;
  name: string;
  slug: string | null;
  abbreviation: string | null;
  // Only set on a PC storefront/format card (see utils/platformScope.ts).
  format: MediaFormat | null;
  storefront: string | null;
  ownedCount: number;
  wishlistedCount: number;
}

export interface RegionResponse {
  id: number;
  name: string;
}

// Where a game's metadata comes from: imported from IGDB, or added by hand (igdbId null).
export type GameSource = "igdb" | "custom";

// Released vs not out yet; a game with no release date (announced/TBA) counts as upcoming.
export type ReleaseStatus = "released" | "upcoming";

// A genre at least one owned or wishlisted game has — the Genre filter's options.
export interface GenreSummary {
  id: number;
  name: string;
  slug: string | null;
  gameCount: number;
}

export type PlayStatus =
  | "none"
  | "not_started"
  | "backlog"
  | "playing"
  | "on_hold"
  | "endless"
  | "completed"
  | "abandoned";

// The MUI Chip colour each play status is shown in.
export type PlayStatusColor = "default" | "info" | "success" | "error" | "warning" | "secondary";

export interface GameSummary {
  id: number;
  uuid: string;
  igdbId: number | null;
  name: string;
  slug: string | null;
  coverUrl: string | null;
  category: GameCategory | null;
  firstReleaseDate: number | null;
  owned: boolean;
  wishlisted: boolean;
  playStatus: PlayStatus | null;
  // Your overall rating, 1-10 stars (null = not rated). IGDB's ratings are on GameDetail.
  rating: number | null;
  isOnSale: boolean;
  // True only for a game (or addon) that only exists locally because a Collection/Series
  // "what's missing" resync discovered it, and hasn't been claimed since. Distinguishes a
  // discovered-but-unclaimed game (greyscale + "Missing" chip) from a manually-added one
  // that just isn't owned/wishlisted yet (greyscale, no chip) — see GameCard.tsx.
  autoDiscovered: boolean;
  // Left out of the Screensaver lab's carousel (its page's toggle, the list's bulk Hide/Show).
  screensaverExcluded: boolean;
  // Games list with Include add-ons: listed only because one of its add-ons matched the search
  // or filters (the "Via add-on" chip). Always false elsewhere.
  matchedViaAddon: boolean;
  // A game's Add-ons / an add-on's Works with: there through a manual link rather than IGDB's
  // own (the "Linked" chip; only these can be unlinked). Optional: false or absent elsewhere.
  manualLink?: boolean;
  // Same lists: the add-on is Included in that game (the box icon). With the game owned, the
  // add-on counts as owned too. Optional: false or absent elsewhere.
  included?: boolean;
  // Same lists: the add-on is a pre-order bonus for that game (the redeem icon); a label only.
  preorderBonus?: boolean;
  // A game's Add-ons: Included only through this pack, itself Included in the game.
  includedVia?: GameRef | null;
  // Only on a GET /api/games search: the alternative name that matched when the game's own
  // name didn't (e.g. "GTA 6" for Grand Theft Auto VI). Shown by the header search.
  matchedAlias?: string | null;
  steamStoreUrl: string | null;
  xboxStoreUrl: string | null;
  playstationStoreUrl: string | null;
  nintendoStoreUrl: string | null;
  epicGamesStoreUrl: string | null;
  gogStoreUrl: string | null;
  // Only filled by the Games list (GET /api/games): short names of the platforms the game has
  // copies on, and whether an owned copy has a ROM the in-browser emulator can run. Empty and
  // false from every other endpoint.
  libraryPlatforms: string[];
  playable: boolean;
}

export interface GameProgress {
  // Null for the derived-summary embed when a game has no progress on any platform yet;
  // always set for a row returned from the per-platform list/create/update endpoints.
  id: number | null;
  gameId: number;
  platformId: number | null;
  platformName: string | null;
  playStatus: PlayStatus;
  playtimeMinutes: number;
  review: string | null;
  startedAt: string | null;
  completedAt: string | null;
  lastPlayedAt: string | null;
}

export interface GameProgressCreateInput {
  platformId: number;
  playStatus?: PlayStatus;
  playtimeMinutes?: number;
  review?: string | null;
  startedAt?: string | null;
  completedAt?: string | null;
  lastPlayedAt?: string | null;
}

export interface GameProgressUpdateInput {
  playStatus?: PlayStatus;
  playtimeMinutes?: number;
  review?: string | null;
  startedAt?: string | null;
  completedAt?: string | null;
  lastPlayedAt?: string | null;
}

export interface PlaySession {
  id: number;
  gameId: number;
  platformId: number;
  platformName: string | null;
  startedAt: string;
  endedAt: string | null;
  durationMinutes: number | null;
  // Whether its minutes are part of the platform's playtime in Progress.
  addToPlaytime: boolean;
  notes: string | null;
}

export interface PlaySessionInput {
  platformId: number;
  startedAt: string;
  endedAt?: string | null;
  durationMinutes?: number | null;
  addToPlaytime?: boolean;
  notes?: string | null;
}

export interface Note {
  id: number;
  gameId: number;
  body: string;
  createdAt: string;
  updatedAt: string;
}

// Documents: Guides, Cheats & more on a game (backend/app/schemas/guide.py) and Manuals & Documents
// on a device, accessory or Toys-to-Life pack (backend/app/schemas/hardware_document.py).
// Each is an uploaded file or a saved link.
export type GuideKind = "guide" | "cheat" | "manual" | "receipt" | "other";
export type HardwareDocumentKind = "manual" | "quick_start" | "receipt" | "warranty" | "repair" | "other";
export type DocumentKind = GuideKind | HardwareDocumentKind;
export type DocumentSource = "file" | "link";
export type DocumentFormat = "pdf" | "docx" | "md" | "txt" | "jpg" | "png" | "webp";
// Kept for the Guides, Cheats & more code that names them.
export type GuideSource = DocumentSource;
export type GuideFormat = DocumentFormat;

export interface DocumentEntry {
  id: number;
  name: string;
  kind: DocumentKind;
  source: DocumentSource;
  url: string | null;
  // The link's host without "www.", for the row's subtitle.
  domain: string | null;
  originalFilename: string | null;
  mediaFormat: DocumentFormat | null;
  sizeBytes: number | null;
  // A file entry whose file isn't on the server (restored from a backup without files).
  fileMissing: boolean;
  // The owned copy it's for, and its position among the owner's copies ("Copy 2").
  copyId: number | null;
  copyNumber: number | null;
  createdAt: string;
  updatedAt: string;
  // Games only.
  platformId?: number | null;
  platformName?: string | null;
  copyPlatformName?: string | null;
  copyFormat?: MediaFormat | null;
  // Devices and accessories only.
  copySerialNumber?: string | null;
  copyCondition?: CopyCondition | null;
}

export interface Guide extends DocumentEntry {
  gameId: number;
  kind: GuideKind;
}

export interface DocumentChanges {
  name?: string | null;
  kind?: DocumentKind;
  platformId?: number | null;
  copyId?: number | null;
  url?: string;
}
export type GuideChanges = DocumentChanges;

export interface GuideUploadOptions {
  maxUploadMb: number;
  extensions: string[];
}

export interface DeviceNote {
  id: number;
  deviceId: number;
  body: string;
  createdAt: string;
  updatedAt: string;
}

export interface AccessoryNote {
  id: number;
  accessoryId: number;
  body: string;
  createdAt: string;
  updatedAt: string;
}

export interface Tag {
  id: number;
  name: string;
  color: string | null;
  textColor: string | null;
}

// Powers the Games page's bulk "Manage Tags" dialog — every tag in the library, paired with
// which of a given set of games currently have it (not just a count, so multiple tags'
// coverage can be unioned client-side for an exact "remove from N games" preview).
export interface TagCoverage {
  id: number;
  name: string;
  color: string | null;
  textColor: string | null;
  gameIds: number[];
}

export interface PublicGameSummary {
  id: number;
  name: string;
  coverUrl: string | null;
  category: GameCategory | null;
  firstReleaseDate: number | null;
  owned: boolean;
  wishlisted: boolean;
}

// GET /api/public/{token}/games/{id}: just the About section's data (no tags, library
// copies, progress or notes). rating and the hierarchical parent fields are always null.
export type PublicGameDetail = PublicGameSummary & GameAboutData;

export interface PublicDeviceSummary {
  id: number;
  officialName: string;
  manufacturerName: string;
  hardwarePlatformName: string | null;
  imageUrl: string | null;
  isCustom: boolean;
  owned: boolean;
  wishlisted: boolean;
}

export interface PublicAccessorySummary {
  id: number;
  officialName: string;
  manufacturerName: string;
  imageUrl: string | null;
  isCustom: boolean;
  owned: boolean;
  wishlisted: boolean;
}

export interface CatalogRef {
  id: number;
  name: string;
  slug: string | null;
}

export interface CatalogRefSummary extends CatalogRef {
  gameCount: number;
  // How many of those games you own.
  ownedCount: number;
  // Up to 4: games you have first, then the earliest released.
  coverUrls: string[];
}

export type CompanyRole = "developer" | "publisher" | "porting" | "supporting";

export interface GameCompany {
  id: number;
  name: string;
  slug: string | null;
  logoUrl: string | null;
  role: CompanyRole;
}

export interface GameVideo {
  id: number;
  name: string | null;
  videoId: string;
}

export type IgdbReleaseRegion =
  | "europe"
  | "north_america"
  | "australia"
  | "new_zealand"
  | "japan"
  | "china"
  | "asia"
  | "worldwide";

export interface GameReleaseDate {
  id: number;
  date: number | null;
  human: string | null;
  platformName: string | null;
  releaseRegion: IgdbReleaseRegion | null;
}

export interface GameDetail extends GameSummary {
  summary: string | null;
  storyline: string | null;
  edition: string | null;
  igdbUrl: string | null;
  steamAppId: number | null;
  parentGameId: number | null;
  parentGameName: string | null;
  parentGameSlug: string | null;
  parentGameUuid: string | null;
  displayParentGameId: number | null;
  displayParentGameName: string | null;
  displayParentGameSlug: string | null;
  displayParentGameUuid: string | null;
  externalParentName: string | null;
  externalParentIgdbUrl: string | null;
  // IGDB's members' and critics' ratings (0-100; shown /10 like IGDB) and how many each is
  // based on — null when IGDB has none.
  igdbRating: number | null;
  igdbRatingCount: number | null;
  igdbCriticRating: number | null;
  igdbCriticRatingCount: number | null;
  // Added by hand and later linked to IGDB: offers Change IGDB link and Unlink from IGDB.
  // Never shown as custom.
  linkedFromCustom: boolean;
  // An add-on Included in games you own (Linked Add-ons lab): why it counts as owned.
  ownedVia?: GameRef[];
  // An add-on inside wishlisted packs (and not owned): wishlisted through them.
  wishlistedVia?: GameRef[];
  // How it's played, from IGDB (null = IGDB doesn't say), and the local player count set by
  // hand over IGDB's — the Players section.
  localPlayers: number | null;
  localPlayersOverride: number | null;
  // IGDB had no count: another source's (see the players_fill job).
  localPlayersFallback: number | null;
  localPlayersFallbackSource: "pcgamingwiki" | "steam" | "nintendo" | "connector" | null;
  onlineMultiplayer: boolean | null;
  coop: boolean | null;
  // Main story, in seconds.
  timeToBeatMain: number | null;
  progress: GameProgress;
  tags: Tag[];
  genres: CatalogRef[];
  companies: GameCompany[];
  franchises: CatalogRef[];
  collections: CatalogRef[];
  platforms: PlatformResponse[];
  screenshotUrls: string[];
  artworkUrls: string[];
  videos: GameVideo[];
  releaseDates: GameReleaseDate[];
  alternativeNames: GameAlternativeName[];
}

// One of IGDB's other names for a game (the About section's "Also known as").
export interface GameAlternativeName {
  name: string;
  // IGDB's label, e.g. "Acronym" or "Japanese title".
  comment: string | null;
}

// Exactly what GameAboutSection reads — satisfied by a real GameDetail and by the Add Game
// page's IGDB preview (IgdbGamePreview), which is never stored locally.
export type GameAboutData = Pick<
  GameDetail,
  | "name"
  | "category"
  | "igdbId"
  | "igdbUrl"
  | "firstReleaseDate"
  | "summary"
  | "storyline"
  | "edition"
  | "igdbRating"
  | "igdbRatingCount"
  | "igdbCriticRating"
  | "igdbCriticRatingCount"
  | "parentGameId"
  | "parentGameName"
  | "parentGameSlug"
  | "parentGameUuid"
  | "displayParentGameId"
  | "displayParentGameName"
  | "displayParentGameSlug"
  | "displayParentGameUuid"
  | "externalParentName"
  | "externalParentIgdbUrl"
  | "genres"
  | "companies"
  | "franchises"
  | "collections"
  | "platforms"
  | "screenshotUrls"
  | "artworkUrls"
  | "videos"
  | "releaseDates"
  | "steamStoreUrl"
  | "xboxStoreUrl"
  | "playstationStoreUrl"
  | "nintendoStoreUrl"
  | "epicGamesStoreUrl"
  | "gogStoreUrl"
> & {
  // On a library game and the Add Game preview; absent on the public share page.
  alternativeNames?: GameAlternativeName[];
};

// GET /api/igdb/games/{igdbId}: a game straight from IGDB for the Add Game preview page —
// never stored locally. Same field shapes as GameDetail for everything GameAboutSection reads.
export type IgdbGamePreview = GameAboutData &
  Pick<GameDetail, "slug" | "coverUrl" | "owned" | "wishlisted" | "isOnSale" | "autoDiscovered"> & {
    igdbId: number;
    // Set when this IGDB game is already in the library — the page redirects to it.
    localGame: { slug: string | null; uuid: string; name: string } | null;
  };

export interface NamedCount {
  name: string;
  count: number;
}

export interface NamedValue {
  name: string;
  value: number;
}

export interface DashboardStats {
  totalOwned: number;
  totalWishlisted: number;
  totalTracked: number;
  totalPlaytimeMinutes: number;
  averageRating: number | null;
  playStatusBreakdown: Partial<Record<PlayStatus, number>>;
  platformBreakdown: NamedCount[];
  genreBreakdown: NamedCount[];
  // The Purchase Prices of game copies still in the collection, in total and per platform
  // (highest first, every platform with one).
  collectionValue: number;
  valueByPlatform: NamedValue[];
  recentlyAdded: GameSummary[];
  recentlyPlayed: GameSummary[];
}

export type DashboardItemKind = "game" | "device" | "accessory";

export interface UpcomingRelease {
  kind: DashboardItemKind;
  game?: GameSummary;
  device?: DeviceSummary;
  accessory?: AccessorySummary;
  releaseDate: string;
  // "year" when only the release year is known (releaseDate is then Jan 1 of it).
  releaseDatePrecision: "day" | "year";
}

export interface CatalogBrowseResult {
  id: number;
  name: string;
  slug: string | null;
  games: GameSummary[];
  addons: GameSummary[];
}

export interface ManualGameInput {
  name: string;
  category?: GameCategory;
  firstReleaseDate?: number | null;
  summary?: string | null;
  storyline?: string | null;
  edition?: string | null;
  coverUrl?: string | null;
  parentGameId?: number | null;
  // One store link for a custom add-on; the server recognises the store from the address.
  storeUrl?: string | null;
  developedBy?: string[];
  publishedBy?: string[];
  platformNames?: string[];
  notes?: string | null;
  steamAppId?: number;
  // The same link back for GOG Sync's "Add as custom game".
  gogProductId?: number;
  // And for Epic Store Sync's.
  epicCatalogItemId?: string;
  // Uploaded with uploadGameMedia, in display order (the first artwork is the hero background).
  screenshotUrls?: string[];
  artworkUrls?: string[];
  videos?: ManualGameVideoInput[];
}

// A game named and linked to elsewhere (e.g. GameDetail.ownedVia).
export interface GameRef {
  id: number;
  uuid: string;
  slug: string | null;
  name: string;
  // Whether a link goes to /game/ or /addon/.
  category?: GameCategory | null;
}

// A YouTube video, stored like IGDB's: its title and YouTube's video id.
export interface ManualGameVideoInput {
  name: string | null;
  videoId: string;
}

export interface BackupRestoreResult {
  restoredGames: number;
  restoredLibraryItems: number;
  safetySnapshotPath: string;
  restoredDevices: number;
  restoredAccessories: number;
  // Only a .zip carrying those files brings them back; 0 otherwise.
  restoredRoms: number;
  restoredBiosFiles: number;
  restoredImages: number;
  restoredGuideFiles: number;
  restoredDocumentFiles: number;
}

export type RestoreJobStatus = "idle" | "running" | "completed" | "failed";

export interface RestoreStatus {
  status: RestoreJobStatus;
  startedAt: string | null;
  finishedAt: string | null;
  result: BackupRestoreResult | null;
  error: string | null;
}

export type CatalogResyncJobStatus = "idle" | "running" | "completed" | "failed";
export type CatalogResyncKind = "collection" | "franchise";

export interface CatalogResyncProgress {
  current: number;
  total: number;
}

export interface CatalogResyncFailure {
  igdbId: number;
  error: string;
}

export interface CatalogResyncResult {
  totalCandidates: number;
  added: number;
  skippedExisting: number;
  failed: number;
  failures: CatalogResyncFailure[];
}

export interface CatalogResyncStatus {
  status: CatalogResyncJobStatus;
  kind: CatalogResyncKind | null;
  refSlug: string | null;
  refName: string | null;
  startedAt: string | null;
  finishedAt: string | null;
  progress: CatalogResyncProgress | null;
  result: CatalogResyncResult | null;
  error: string | null;
}

export type JobRunStatus = "idle" | "running" | "completed" | "failed";

export interface ResyncJobFailure {
  gameId: number;
  gameName: string;
  error: string;
}

// Shared by all four resync_* jobs (resync_all/resync_games/resync_collections/
// resync_series) — they differ in which catalog fields get written per game, not in the
// shape of their run result.
export interface ResyncJobResult {
  total: number;
  succeeded: number;
  failed: number;
  failures: ResyncJobFailure[];
}

export interface JobProgress {
  current: number;
  total: number;
}

export interface JobRun {
  status: JobRunStatus;
  startedAt: string | null;
  finishedAt: string | null;
  // Generic at the framework level — every job registered today happens to return
  // ResyncJobResult, but a future job's result shape is unconstrained.
  result: Record<string, unknown> | null;
  error: string | null;
  // Only set while status is "running" — cleared back to null once a job finishes, since
  // the final counts already live in `result`.
  progress: JobProgress | null;
}

export interface JobSchedule {
  enabled: boolean;
  cronExpression: string | null;
  nextRunAt: string | null;
  // IANA zone the server reads cron expressions in (its TZ env var, else its own zone).
  timezone: string;
}

export type JobRunTrigger = "manual" | "scheduled" | "catch_up";
// "running" only while the run is in progress; never "idle" (that's in-memory run state).
export type JobRunLogStatus = "running" | "completed" | "failed";

export interface JobRunLogSummary {
  id: number;
  trigger: JobRunTrigger;
  status: JobRunLogStatus;
  startedAt: string;
  finishedAt: string | null;
  // Numeric counts only (the failures list is left out of the run list).
  result: Record<string, unknown> | null;
  error: string | null;
}

export interface JobRunLogLine {
  t: string;
  level: "DEBUG" | "INFO" | "WARNING" | "ERROR" | "CRITICAL";
  msg: string;
}

export interface JobRunLog extends JobRunLogSummary {
  lines: JobRunLogLine[];
}

export interface JobSummary {
  id: string;
  run: JobRun;
  schedule: JobSchedule;
  // Newest run log, which, unlike `run`, survives a server restart.
  lastRun: JobRunLogSummary | null;
}

export interface VersionInfo {
  currentVersion: string;
  latestVersion: string | null;
  updateAvailable: boolean;
  releaseUrl: string | null;
}

export interface WhatsNewRelease {
  version: string;
  name: string;
  // The release notes, as GitHub Markdown.
  body: string;
  url: string;
  publishedAt: string | null;
}

// The release notes not seen since upgrading; empty releases (and notesUnavailable false)
// means there's nothing to show.
export interface WhatsNewInfo {
  currentVersion: string;
  releases: WhatsNewRelease[];
  // GitHub couldn't be reached: show a link to releaseUrl instead of the notes.
  notesUnavailable: boolean;
  releaseUrl: string;
}

export type LibraryStatus = "owned" | "wishlist";
export type MediaFormat = "physical" | "digital" | "iso" | "rom" | "abandonware" | "other";
// What's inside a physical copy's case; null on a copy means not set.
// Which case a physical copy came in; standard_and_steelbook is a standard case plus a
// separate Steelbook, shelved as two cases.
export type CaseType = "standard" | "steelbook" | "standard_and_steelbook" | "slipcase";
// A physical copy's condition, best first.
// Where an owned copy is: shared by game copies and owned consoles and accessories. A loaned
// copy still counts as owned; sold, traded and lost ones are history. See utils/whereabouts.ts.
export type Whereabouts = "in_collection" | "loaned" | "sold" | "traded" | "lost";

export interface WhereaboutsFields {
  whereabouts: Whereabouts;
  whereaboutsTo: string | null;
  whereaboutsDate: string | null;
  soldPrice: number | null;
}

export interface WhereaboutsInput {
  whereabouts?: Whereabouts;
  whereaboutsTo?: string | null;
  whereaboutsDate?: string | null;
  soldPrice?: number | null;
}

// One scale for game copies and owned consoles and accessories; see utils/conditions.ts.
export type CopyCondition = "sealed" | "mint" | "like_new" | "very_good" | "good" | "fair" | "poor" | "damaged";
export type PhysicalContents =
  | "disc"
  | "cartridge"
  | "floppy_disk"
  | "cassette"
  | "game_key_card"
  | "code_in_box";
export type GameSortOption =
  | "name_asc"
  | "name_desc"
  | "release_date_asc"
  | "release_date_desc"
  | "date_added_desc"
  | "date_added_asc"
  | "type_asc"
  | "type_desc"
  | "platforms_asc"
  | "platforms_desc"
  | "play_status_asc"
  | "play_status_desc"
  | "rating_asc"
  | "rating_desc"
  | "igdb_rating_asc"
  | "igdb_rating_desc"
  | "igdb_critic_rating_asc"
  | "igdb_critic_rating_desc"
  | "library_asc"
  | "library_desc"
  | "labels_asc"
  | "labels_desc";
export type RatingBoard = "esrb" | "pegi" | "cero" | "usk" | "grac" | "classind" | "acb" | "iarc";

// Game Shelf lab: a slipcase, or a copy that is or can be kept in one.
export interface SlipcaseCopy {
  copyId: number;
  game: GameRef;
  coverUrl: string | null;
  edition: string | null;
  caseType: CaseType;
  // The slipcase it's in now, if any.
  slipcaseCopyId: number | null;
}

export interface LibraryItem extends WhereaboutsFields {
  id: number;
  gameId: number;
  platformId: number | null;
  platformName: string | null;
  platformSlug: string | null;
  regionId: number | null;
  regionName: string | null;
  status: LibraryStatus;
  format: MediaFormat | null;
  digitalStorefront: string | null;
  ratingBoard: RatingBoard | null;
  edition: string | null;
  price: number | null;
  targetPrice: number | null;
  trackForSales: boolean;
  acquiredAt: string | null;
  notes: string | null;
  caseType: CaseType;
  condition: CopyCondition | null;
  physicalContents: PhysicalContents | null;
  // How many discs, floppy disks or cassettes; only set for those contents.
  mediaCount: number | null;
  formatOther: string | null;
  // Where it was bought, its product/serial code and where it's kept — owned copies only in
  // the form, but kept when a copy flips to wishlist.
  purchasedFrom: string | null;
  productCode: string | null;
  location: string | null;
  isOnSale: boolean;
  salePriceAmount: number | null;
  salePriceCurrency: string | null;
  saleShopName: string | null;
  saleCut: number | null;
  // Every ROM attached to this copy (e.g. several regions or revisions), oldest first.
  roms: RomFileSummary[];
  // The copy's cover (spineScanUrl: the full cover or the front alone), the Game Shelf spine
  // cut from a full one, and the spine's edges as fractions of the cover's width.
  spineScanUrl?: string | null;
  spineImageUrl?: string | null;
  spineLeft?: number | null;
  spineRight?: number | null;
  // The copy's own case came in a cardboard sleeve; never on a slipcase itself.
  outerSlipcase?: boolean;
  // Game Shelf lab: the slipcase the copy is kept in, and what's inside when it is one.
  slipcase?: SlipcaseCopy | null;
  slipcaseContents?: SlipcaseCopy[];
}

export type RomUnplayableReason = "unsupported_platform" | "unsupported_file_type" | "missing_bios";

// A ROM attached to one owned ROM/Abandonware/ISO copy. playable/core are resolved by the
// backend (backend/app/services/emulation_cores.py) — never re-derived here.
export interface RomFileSummary {
  id: number;
  label: string | null;
  originalFilename: string;
  sizeBytes: number;
  extension: string;
  isArchive: boolean;
  playable: boolean;
  core: string | null;
  unplayableReason: RomUnplayableReason | null;
  // With unplayableReason "missing_bios": the BIOS system (Settings → Emulation) it needs.
  missingBiosSystem: string | null;
  // Plays in its own cross-origin-isolated tab (DOS, PSP) rather than the in-page dialog.
  isolated: boolean;
  saveStateCount: number;
  hasInGameSave: boolean;
}

// One EmulatorJS save state stored on the server (backend RomSaveState).
export interface SaveState {
  id: number;
  createdAt: string;
  sizeBytes: number;
  hasScreenshot: boolean;
}

// A started in-browser play session (POST /api/roms/{id}/play-session) — not to be confused
// with PlaySession above, which is a logged play-time record.
export interface EmulatorSession {
  romUrl: string;
  core: string;
  gameName: string;
  isolated: boolean;
  // Uploaded BIOS files the player writes into the emulator's filesystem before starting.
  biosFiles: { filename: string; url: string }[];
  // Extra EmulatorJS core options (EJS_defaultOptions) this session needs.
  coreOptions: Record<string, string>;
}

// Settings → Emulation: one BIOS system (GET /api/emulation/bios).
export interface BiosAcceptedFile {
  filename: string;
  note: string | null;
  satisfies: boolean;
  hasReferenceHash: boolean;
}

export interface BiosUploadedFile {
  id: number;
  filename: string;
  sizeBytes: number;
  md5: string;
  recognized: boolean;
  updatedAt: string;
}

export interface BiosSystem {
  key: string;
  label: string;
  required: boolean;
  ready: boolean;
  systems: string[];
  acceptedFiles: BiosAcceptedFile[];
  uploadedFiles: BiosUploadedFile[];
}

export interface EmulatorCoreInfo {
  core: string;
  system: string;
  license: string;
  upstreamUrl: string;
  nonCommercial: boolean;
}

// GET /api/emulation — the backend's own upload allowlists/size cap, so the upload picker
// never keeps a second copy of them.
export interface EmulationConfig {
  emulatorjsVersion: string;
  cores: EmulatorCoreInfo[];
  allowedUploadExtensions: Partial<Record<MediaFormat, string[]>>;
  maxUploadMb: number;
  // Platforms some bundled core plays — ROMs can only be uploaded for these.
  supportedPlatformSlugs: string[];
}

export interface LibraryItemInput extends WhereaboutsInput {
  status: LibraryStatus;
  platformId?: number | null;
  regionId?: number | null;
  format?: MediaFormat | null;
  digitalStorefront?: string | null;
  ratingBoard?: RatingBoard | null;
  edition?: string | null;
  price?: number | null;
  targetPrice?: number | null;
  trackForSales?: boolean;
  acquiredAt?: string | null;
  notes?: string | null;
  caseType?: CaseType;
  condition?: CopyCondition | null;
  physicalContents?: PhysicalContents | null;
  mediaCount?: number | null;
  formatOther?: string | null;
  purchasedFrom?: string | null;
  productCode?: string | null;
  location?: string | null;
  outerSlipcase?: boolean;
  // Game Shelf lab: the slipcase to keep the copy in; null takes it out, left out keeps it.
  slipcaseCopyId?: number | null;
}

// Step 3 of BulkAddDialog — a deliberate subset of LibraryItemInput (just Ownership/
// Platform/Format/Digital Storefront), applied identically to every successfully-imported
// game. Matches the backend's BulkImportLibraryDefaults exactly.
export interface BulkImportLibraryDefaults {
  status: LibraryStatus;
  platformId?: number | null;
  format?: MediaFormat | null;
  digitalStorefront?: string | null;
}

export interface BulkImportRequest {
  igdbIds: number[];
  tagIds?: number[];
  libraryDefaults?: BulkImportLibraryDefaults | null;
}

export type BulkImportJobStatus = "idle" | "running" | "completed" | "failed";

export interface BulkImportFailure {
  igdbId: number;
  gameName: string | null;
  error: string;
}

export interface BulkImportResult {
  total: number;
  succeeded: number;
  failed: number;
  failures: BulkImportFailure[];
}

export interface BulkImportStatusResponse {
  status: BulkImportJobStatus;
  startedAt: string | null;
  finishedAt: string | null;
  progress: { current: number; total: number } | null;
  result: BulkImportResult | null;
  error: string | null;
}

export interface IgdbParentGame {
  igdbId: number;
  name: string;
}

export interface IgdbSearchResult {
  igdbId: number;
  name: string;
  slug: string | null;
  summary: string | null;
  coverUrl: string | null;
  category: GameCategory | null;
  firstReleaseDate: number | null;
  parentGame: IgdbParentGame | null;
}

export interface DuplicateLibraryItemGroup {
  gameId: number;
  gameName: string;
  gameSlug: string | null;
  gameUuid: string;
  items: LibraryItem[];
}

export interface InsightGameRef {
  id: number;
  uuid: string;
  name: string;
  slug: string | null;
  coverUrl: string | null;
  category: GameCategory | null;
  firstReleaseDate: number | null;
  // GameCard needs these to decide greyscale/the "Missing" chip — see GameCard.tsx.
  owned: boolean;
  wishlisted: boolean;
  autoDiscovered: boolean;
}

export interface MissingAddonsEntry {
  game: InsightGameRef;
  missingAddons: InsightGameRef[];
}

export interface OnSaleItem {
  libraryItemId: number;
  game: InsightGameRef;
  currentPriceAmount: number;
  currentPriceCurrency: string | null;
  currentShopName: string | null;
  currentCut: number | null;
  historicalLowAmount: number | null;
  historicalLowCurrency: string | null;
  historicalLowShopName: string | null;
  historicalLowAt: string | null;
  targetPrice: number | null;
  isTargetHit: boolean;
}

export interface InsightAccessoryRef {
  id: number;
  uuid: string;
  officialName: string;
  imageUrl: string | null;
  manufacturerName: string;
  accessoryTypeName: string;
  // No hardware reference catalog entry (the "Custom" chip).
  isCustom: boolean;
  // Always owned (the page's premise); this is whether it's also wishlisted.
  wishlisted: boolean;
  // When it was added here (ISO timestamp).
  createdAt: string;
}

export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
}

export interface CurrentUser {
  id: number;
  username: string;
  // The account's display currency; null until one is chosen.
  currency: string | null;
  // The Overview's sections in order; null until customised (see hooks/useOverviewLayout.ts).
  overviewLayout: OverviewSectionSetting[] | null;
  // The game list Filter dialog's hidden fields and named filters; null until first used (see
  // hooks/useGameFilterPreferences.ts).
  gameFilterFields: GameFilterFieldSetting[] | null;
  savedGameFilters: SavedGameFilter[] | null;
  // The Screensaver lab's seconds per cover (5-15); null until changed (see SCREENSAVER_DEFAULT_INTERVAL).
  screensaverIntervalSeconds: number | null;
  // Settings → Screensaver → What to show (owned and wishlist are never both off).
  screensaverShowOwned: boolean;
  screensaverShowWishlist: boolean;
  screensaverIncludeCustom: boolean;
}

// The Games list's Screensaver filter: games shown in it, or hidden from it.
export type ScreensaverFilter = "shown" | "hidden";

// One slide of the Screensaver lab: just what the carousel shows and what opening the game needs.
export interface ScreensaverGame {
  id: number;
  uuid: string;
  slug: string | null;
  name: string;
  coverUrl: string;
}

// GET /api/games/screensaver: a random sample (at most 500) of the games it shows, and how
// many there are in all.
export interface ScreensaverSample {
  games: ScreensaverGame[];
  total: number;
}

export interface OverviewSectionSetting {
  key: string;
  hidden: boolean;
}

export interface GameFilterFieldSetting {
  key: string;
  hidden: boolean;
}

export interface SavedGameFilter {
  name: string;
  // The game list's filter state as useGameListState keeps it; the server stores it as-is.
  filters: Record<string, unknown>;
}

export interface SetupStatus {
  setupRequired: boolean;
}

export interface NamedLookup {
  id: number;
  name: string;
}

// A Hardware → Platforms card: a hardware platform with owned or wishlisted devices or
// accessories (an accessory counts on every platform it's compatible with).
export interface LibraryHardwarePlatform extends NamedLookup {
  deviceCount: number;
  accessoryCount: number;
  ownedCount: number;
  wishlistedCount: number;
}


export type HardwareReferenceType = "Device" | "Accessory";

// One row imported from docs/data/hardware/*.csv — powers the Brand/Console/Variant cascades on
// the Add Device/Add Accessory (Predefined) forms. See DevicePredefinedFields.tsx /
// AccessoryPredefinedFields.tsx.
export interface HardwareReferenceEntry {
  id: number;
  brand: string;
  family: string | null;
  generation: string;
  generationShort: string | null;
  artefact: string;
  officialName: string;
  category: string;
  type: HardwareReferenceType;
  releaseDate: string | null;
  discontinued: boolean;
  compatibility: string | null;
  summary: string | null;
  imageUrl: string | null;
}

// Nested "rich data" block on Device/Accessory detail responses — only the fields not
// already represented on the catalog row itself.
export interface HardwareReferenceSummary {
  family: string | null;
  artefact: string;
  category: string;
  releaseDate: string | null;
  discontinued: boolean;
  compatibility: string | null;
  summary: string | null;
  imageUrl: string | null;
  // The manufacturer's own manual page, offered as a one-click Manual link.
  manualUrl: string | null;
}

export interface DeviceSummary {
  id: number;
  uuid: string;
  manufacturerId: number;
  manufacturerName: string;
  hardwarePlatformId: number | null;
  hardwarePlatformName: string | null;
  deviceTypeId: number;
  officialName: string;
  model: string | null;
  revision: string | null;
  storageVariantName: string | null;
  colorId: number | null;
  colorName: string | null;
  ratingBoard: RatingBoard | null;
  imageUrl: string | null;
  // Not linked to a hardware reference catalog entry; shown with a "Custom" chip, like a
  // game with no igdbId.
  isCustom: boolean;
  owned: boolean;
  wishlisted: boolean;
  ownedQuantity: number;
  wishlistedQuantity: number;
  // When it was added here (ISO timestamp), for the Hardware page's Date added sort.
  createdAt: string;
}

// A device or accessory linked to the one being viewed, with what its card shows (the same as
// on the Hardware page).
export interface LinkedHardware {
  id: number;
  uuid: string;
  officialName: string;
  manufacturerName: string;
  // After the manufacturer on the card: a device's platform, an accessory's type.
  detail: string | null;
  imageUrl: string | null;
  isCustom: boolean;
  owned: boolean;
  wishlisted: boolean;
  // Device <-> accessory links only: the accessory came bundled with that device.
  bundled: boolean;
}

export type LinkedAccessory = LinkedHardware;

export interface DeviceDetail extends DeviceSummary {
  linkedAccessories: LinkedAccessory[];
  hardwareReference: HardwareReferenceSummary | null;
  tags: Tag[];
}

export interface DeviceInput {
  manufacturer: string;
  deviceType: string;
  hardwarePlatform?: string | null;
  officialName: string;
  model?: string | null;
  revision?: string | null;
  storageVariant?: string | null;
  color?: string | null;
  ratingBoard?: RatingBoard | null;
  // Set by DevicePredefinedFields.tsx once it resolves a matching HardwareReferenceEntry —
  // links the catalog row to its source reference row. Omitted for any future custom-device
  // creation, which has no reference row to match.
  hardwareReferenceEntryId?: number | null;
  // Bundled in the same create call as the catalog fields above — see
  // device_service.create_device and AddDeviceForm.tsx.
  ownership?: UserDeviceInput;
}

export interface CompatiblePlatform {
  id: number;
  name: string;
}

export interface AccessorySummary {
  id: number;
  uuid: string;
  manufacturerId: number;
  manufacturerName: string;
  accessoryTypeId: number;
  accessoryTypeName: string;
  officialName: string;
  model: string | null;
  revision: string | null;
  edition: string | null;
  // Year only — Custom Accessory only ever collects a release year.
  releaseDate: number | null;
  colorId: number | null;
  colorName: string | null;
  ratingBoard: RatingBoard | null;
  imageUrl: string | null;
  summary: string | null;
  // Made with Add Accessory's Custom mode (no hardware reference catalog entry); shown with a
  // "Custom" chip, like a game with no igdbId.
  isCustom: boolean;
  owned: boolean;
  wishlisted: boolean;
  ownedQuantity: number;
  wishlistedQuantity: number;
  // When it was added here (ISO timestamp), for the Hardware page's Date added sort.
  createdAt: string;
}

export type LinkedDevice = LinkedHardware;

export interface AccessoryDetail extends AccessorySummary {
  compatiblePlatforms: CompatiblePlatform[];
  linkedDevices: LinkedDevice[];
  linkedAccessories: LinkedAccessory[];
  // The catalog entry it was resolved from; null for a custom accessory.
  hardwareReferenceEntryId: number | null;
  hardwareReference: HardwareReferenceSummary | null;
  tags: Tag[];
}

export interface AccessoryInput {
  manufacturer: string;
  accessoryType: string;
  officialName: string;
  model?: string | null;
  revision?: string | null;
  edition?: string | null;
  releaseDate?: number | null;
  color?: string | null;
  ratingBoard?: RatingBoard | null;
  summary?: string | null;
  deviceIds?: number[];
  // Which of deviceIds it came bundled with.
  bundledDeviceIds?: number[];
  accessoryIds?: number[];
  // Create only: tags to attach in the same call (Duplicate Accessory).
  tagIds?: number[];
  imageUrl?: string | null;
  compatiblePlatforms?: string[];
  // Set by AccessoryPredefinedFields.tsx once it resolves a matching HardwareReferenceEntry.
  // Omitted for custom-mode accessories, which have no reference row to match.
  hardwareReferenceEntryId?: number | null;
  // Bundled in the same create call as the catalog fields above — see
  // accessory_service.create_accessory and AddAccessoryForm.tsx.
  ownership?: UserAccessoryInput;
}

export interface UserDevice extends WhereaboutsFields {
  id: number;
  deviceId: number;
  status: LibraryStatus;
  condition: CopyCondition | null;
  purchasePrice: number | null;
  serialNumber: string | null;
  notes: string | null;
}

export interface UserDeviceInput extends WhereaboutsInput {
  status: LibraryStatus;
  condition?: CopyCondition | null;
  purchasePrice?: number | null;
  serialNumber?: string | null;
  notes?: string | null;
}

export interface UserAccessory extends WhereaboutsFields {
  id: number;
  accessoryId: number;
  status: LibraryStatus;
  condition: CopyCondition | null;
  purchasePrice: number | null;
  serialNumber: string | null;
  notes: string | null;
}

export interface UserAccessoryInput extends WhereaboutsInput {
  status: LibraryStatus;
  condition?: CopyCondition | null;
  purchasePrice?: number | null;
  serialNumber?: string | null;
  notes?: string | null;
}

export interface RecentlyAddedHardwareItem {
  kind: "device" | "accessory";
  device?: DeviceSummary;
  accessory?: AccessorySummary;
}

export interface HardwareStats {
  ownedConsoles: number;
  ownedAccessories: number;
  wishlistHardware: number;
  manufacturerDistribution: NamedCount[];
  platformDistribution: NamedCount[];
  collectionValue: number;
  recentlyAdded: RecentlyAddedHardwareItem[];
}

export interface EventSummary {
  id: number;
  name: string;
  slug: string | null;
  startTime: number | null;
  endTime: number | null;
  eventLogoUrl: string | null;
}

// Shaped identically to GameVideo — the existing VideoGallery/VideoDialog components accept
// an event's videos array unmodified.
export type EventVideo = GameVideo;

export interface EventNetwork {
  id: number;
  networkType: string | null;
  url: string;
}

export interface EventGameTile {
  igdbGameId: number;
  gameId: number | null;
  name: string | null;
  coverUrl: string | null;
  // Only set when gameId is set — combine with gameIdentifier({slug, uuid, name}) to link to
  // the local game's own details page.
  gameSlug: string | null;
  gameUuid: string | null;
}

export interface EventDetail extends EventSummary {
  igdbId: number;
  timeZone: string | null;
  description: string | null;
  liveStreamUrl: string | null;
  igdbUpdatedAt: number | null;
  videos: EventVideo[];
  networks: EventNetwork[];
  games: EventGameTile[];
}

// Toys-to-Life (LEGO Dimensions, ...): a line's packs are reference data seeded from the
// project's CSVs; only the ownership, rating, tags and notes are yours.
export interface ToysToLifeParentGame {
  name: string;
  igdbId: number;
  // Set only when the game is in your library (its page exists).
  slug: string | null;
  uuid: string | null;
  coverUrl: string | null;
}

export interface ToysToLifeLineGame {
  name: string;
  igdbId: number;
}

export interface ToysToLifeLine {
  slug: string;
  name: string;
  // The line's first game; null for amiibo, which has no one game.
  parentGame: ToysToLifeParentGame | null;
  // Every game its packs work with: the line's own, oldest first (Disney Infinity 1.0, 2.0,
  // 3.0), or for amiibo every game one works with, by name.
  games: ToysToLifeLineGame[];
  packCount: number;
  ownedCount: number;
  wishlistCount: number;
}

export interface ToysToLifeItemSummary {
  id: number;
  uuid: string;
  line: string;
  setNumber: string;
  name: string;
  packType: string;
  franchise: string | null;
  // amiibo's series (Super Smash Bros., Animal Crossing, ...).
  series: string | null;
  // Skylanders' element (Fire, Water, ..., Kaos) and variant (Legendary, Series 2, ...; null
  // for the standard figure); null for the other lines.
  element: string | null;
  variant: string | null;
  minifigures: string | null;
  // Only starter kits are tied to a platform.
  platformName: string | null;
  platformIgdbId: number | null;
  igdbId: number | null;
  // The game the pack works with: one of its line's games' igdbId; null for amiibo.
  gameIgdbId: number | null;
  // The IGDB ids of every game an amiibo works with; empty for the other lines.
  worksWithIgdbIds: number[];
  // The maker's model number on the toy (Disney Infinity's INF-1000001), or an amiibo's ID.
  modelNumber: string | null;
  imageUrl: string | null;
  // Like a game: both are true when you own one copy and want another.
  owned: boolean;
  wishlisted: boolean;
  rating: number | null;
}

export type ToysToLifeReleaseRegion =
  | "north_america"
  | "europe"
  | "japan"
  | "australia"
  | "worldwide";

export interface ToysToLifeReleaseDate {
  region: ToysToLifeReleaseRegion;
  // An ISO date, or just a year when that's all that's known.
  date: string;
}

// One copy of a pack you own or want; a pack can have several (sealed and opened, ...).
export interface ToysToLifeCopy {
  id: number;
  status: LibraryStatus;
  // What you paid (owned) or would pay (wishlisted), in your display currency.
  price: number | null;
  notes: string | null;
}

export interface ToysToLifeItemDetail extends ToysToLifeItemSummary {
  // owned/wishlisted follow from these.
  copies: ToysToLifeCopy[];
  summary: string | null;
  igdbUrl: string | null;
  // The official building instructions, offered as a one-click Manual link.
  manualUrl: string | null;
  releaseDates: ToysToLifeReleaseDate[];
  lineName: string;
  // Null for amiibo, which work with many games (worksWith).
  parentGame: ToysToLifeParentGame | null;
  // The games an amiibo works with, by platform; empty for the other lines.
  worksWith: ToysToLifeWorksWithGame[];
  tags: Tag[];
}

// A game an amiibo works with on one platform, and what it does there. slug/uuid are set when
// the game is in your library; igdbId is null when IGDB has no entry for it.
export interface ToysToLifeWorksWithGame {
  name: string;
  igdbId: number | null;
  platformName: string;
  platformIgdbId: number;
  usage: string | null;
  slug: string | null;
  uuid: string | null;
}

export interface ToysToLifeWorksWithItem extends ToysToLifeItemSummary {
  // What it does in the game (one per platform that says something different).
  usages: string[];
}

// The game page's section for a line whose toys each work with many games (amiibo).
export interface ToysToLifeWorksWithSection {
  line: string;
  lineName: string;
  items: ToysToLifeWorksWithItem[];
}

// The game page's Toys to Life section: its line's packs, with only the starter kits for the
// platforms you own the game on.
export interface ToysToLifeGameSection {
  line: string;
  lineName: string;
  items: ToysToLifeItemSummary[];
}

export interface ToysToLifeNote {
  id: number;
  itemId: number;
  body: string;
  createdAt: string;
  updatedAt: string;
}

export type ConnectorKind = "custom" | "nx_remote_launcher" | "csv";
// What a complete sync does with a game the device no longer reports.
export type ConnectorAbsentMode = "keep" | "note" | "remove";

export interface ConnectorDevice {
  id: number;
  name: string;
  createdAt: string;
  lastSeenAt: string | null;
}

export interface Connector {
  id: number;
  name: string;
  // The {slug} in /api/connect/{slug}/...
  slug: string;
  kind: ConnectorKind;
  platformId: number | null;
  mediaFormat: MediaFormat | null;
  digitalStorefront: string | null;
  wishlist: boolean;
  absentMode: ConnectorAbsentMode;
  lastSyncAt: string | null;
  lastSyncResult: { added: number; existing: number; absent: number; unknown: string[] } | null;
  devices: ConnectorDevice[];
  // Off: its devices can't pair or sync, and its page isn't reachable; everything is kept.
  enabled: boolean;
  // The Nintendo Switch connector only: whether its title list has been downloaded.
  titleListReady: boolean;
  presentCount: number;
  absentCount: number;
}

export type ConnectorInput = Pick<
  Connector,
  "name" | "slug" | "platformId" | "mediaFormat" | "digitalStorefront" | "wishlist" | "absentMode"
> & { kind?: ConnectorKind };

// One game a connector reported, with the library game it became (null once that's gone).
export interface ConnectorGameEntry {
  externalId: string;
  name: string;
  gameId: number | null;
  gameName: string | null;
  gameSlug: string | null;
  gameUuid: string | null;
  // False once a complete sync no longer listed it.
  present: boolean;
}

export interface ConnectorSyncResult {
  added: number;
  existing: number;
  absent: number;
  unknown: string[];
}

// One game for a connector: the device's (or file's) own id for it, a name, an IGDB id when
// known, and the most players on one screen.
export interface ReportedGame {
  id: string;
  name?: string;
  igdbId?: number;
  players?: number;
}

export interface ConnectorPairing {
  code: string;
  deviceName: string;
  connectorId: number;
  connectorName: string;
  expiresAt: string;
}
