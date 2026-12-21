# Database tables

Companion to [developer-guide.md](developer-guide.md) and [diagrams.md](diagrams.md). Every
table below is a SQLAlchemy model in `backend/app/models/` (`catalog.py`, `hardware.py`,
`library.py` (including `game_documents`), `documents.py` (what the three document tables share), `system.py`, `toys_to_life.py`, `game_cases.py`, `labs.py`) — schema changes always go through an Alembic migration in
`backend/alembic/versions/`, never a hand edit to the running DB.

**Conventions used throughout:**
- Every table listed as having `created_at`/`updated_at` gets them from `TimestampMixin`
  (`app/models/mixins.py`) — both `DateTime(timezone=True)`, server-defaulted to `now()`,
  `updated_at` also `onupdate`s to `now()`. Pure link/junction tables (composite PK of two
  FKs) deliberately skip this mixin.
- Enum columns (`enum_column()` in `mixins.py`) store the enum's lowercase `.value` as text
  with a real `CHECK` constraint — not SQLite's native enum type.
- `devices`/`accessories` both have a `uuid` (public identifier, used in URLs as
  `{slug}-{uuid}`) separate from their internal integer `id`. Same pattern on `games`.
- This app is single-admin, not multi-tenant — catalog/library tables are **not** scoped by
  `user_id` (see `users` below).

---

## Catalog (`catalog.py`) — IGDB-sourced game data

The master game catalog, synced from IGDB. Distinct from `library_items` (library.py), which
tracks the user's own copies of these games.

### `games`

One row per game (IGDB-sourced or manually added).

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| uuid | string(36), unique | Public identifier |
| igdb_id | bigint, unique | NULL for manually-added games |
| name | string(512) | |
| slug | string(512), unique | Public lookup key `/api/games/{slug}` for IGDB-sourced games; NULL for manual ones (which use `{name-slug}-{uuid}` instead) |
| summary, storyline | text | |
| edition | string(255) | Free text, manually-added games only |
| igdb_url | string(1024) | |
| first_release_date | bigint | Unix timestamp, from IGDB |
| cover_url | string(1024) | |
| category | enum `GameCategory` | `main_game`, `dlc_addon`, `expansion`, `bundle`, `standalone_expansion`, `mod`, `episode`, `season`, `remake`, `remaster`, `expanded_game`, `port`, `fork`, `pack`, `update` — order is load-bearing, mirrors IGDB's numeric `category` field |
| igdb_category_id | int | Raw IGDB numeric category, cached |
| parent_game_id | FK → games.id | Hierarchical parent (DLC/expansion nested under a copy) |
| display_parent_game_id | FK → games.id | Non-hierarchical "shown as related to" link (e.g. an independently-owned standalone expansion) |
| external_parent_name, external_parent_igdb_url | string | Fallback display data when the conceptual parent was never imported locally |
| similar_game_igdb_ids | JSON | Cached IGDB `similar_games`, powers recommendations |
| screensaver_excluded | bool | Left out of the Screensaver lab's carousel (the game page's toggle, the Games list's bulk Hide/Show); every game starts in |
| local_players | int, nullable | Most players on one console or screen, from IGDB's multiplayer modes (1 for a single-player-only game); null when IGDB doesn't say. The Games list's Local players filter |
| local_players_override | int, nullable | Local Player Counts lab: the count set by hand on the game page; the Players filter uses it first (lab on). Never touched by a resync; kept in backups |
| local_players_fallback, local_players_fallback_source | int / varchar(20), nullable | Local Player Counts lab: a count the Fill in player counts job found when IGDB had none, and where (`pcgamingwiki` or `steam`); the Players filter uses it after IGDB's (lab on). Cleared when a resync brings IGDB's own count |
| online_multiplayer, coop | bool, nullable | Online multiplayer and any co-op mode, from IGDB's multiplayer and game modes; null when IGDB doesn't say |
| time_to_beat_main, time_to_beat_complete | int, nullable | Seconds, IGDB's "normally" and "completely" estimates; the Time to beat filter reads the first |
| created_at, updated_at | timestamp | |

### `platforms`

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| igdb_id | bigint, unique | |
| name | string(255) | |
| slug | string(255) | |
| abbreviation | string(50) | |
| logo_url | string(1024) | |
| created_at, updated_at | timestamp | |

### `regions`

Physical/digital media region (PAL, NTSC-U, NTSC-J) — a collection-tracking concept, not
something IGDB models.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| name | string(100), unique | |
| created_at, updated_at | timestamp | |

### `genres`

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| igdb_id | bigint, unique | |
| name | string(255) | |
| slug | string(255) | |
| created_at, updated_at | timestamp | |

### `companies`

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| igdb_id | bigint, unique | |
| name | string(255) | |
| slug | string(255) | |
| logo_url | string(1024) | |
| created_at, updated_at | timestamp | |

### `collections`

IGDB "collection" — a game series.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| igdb_id | bigint, unique | |
| name | string(255) | |
| slug | string(255), unique | Public lookup key `/api/collections/{slug}` |
| created_at, updated_at | timestamp | |

### `franchises`

Same shape as `collections` (`igdb_id`, `name`, `slug` unique for `/api/franchises/{slug}`,
timestamps).

### `game_genres`, `game_platforms`, `game_companies`, `game_franchises`, `game_collections`

Many-to-many junction tables, composite PK, no timestamps:

| Table | PK columns | Extra |
|---|---|---|
| game_genres | game_id, genre_id | |
| game_platforms | game_id, platform_id | Which platforms a game *was released on* (IGDB) — distinct from `library_items.platform_id`, which platform *the user's copy* is on |
| game_companies | game_id, company_id, role | `role` is enum `CompanyRole`: `developer`, `publisher`, `porting`, `supporting` |
| game_franchises | game_id, franchise_id | |
| game_collections | game_id, collection_id | Many-to-many since IGDB's own API allows a game in more than one collection |

### `screenshots`, `game_videos`, `artworks`

One row per media asset, all shaped the same way:

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| game_id | FK → games.id | |
| igdb_id | bigint, unique | |
| url (screenshots/artworks) / video_id (game_videos) | string(1024) / string(255) | `game_videos.video_id` is a YouTube id; `game_videos.name` is optional |

### `release_dates`

Per-platform, per-IGDB-region release date. A game can have multiple rows for the same
platform+region (e.g. a re-release under a different IGDB id).

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| game_id | FK → games.id | |
| platform_id | FK → platforms.id, nullable | |
| release_region | enum `IgdbReleaseRegion`, nullable | `europe`, `north_america`, `australia`, `new_zealand`, `japan`, `china`, `asia`, `worldwide` — IGDB's geographic enum, distinct from the media-region `regions` table above |
| igdb_id | bigint, unique | The real natural key (not the platform+region combo) |
| date | bigint | Unix timestamp |
| human | string(100) | IGDB's human-readable date string |

---

## Library (`library.py`) — the user's own collection & progress

### `library_items`

One row per copy the user owns or wants (mirrors `user_devices`/`user_accessories` for
hardware).

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| game_id | FK → games.id | |
| platform_id | FK → platforms.id, nullable | |
| region_id | FK → regions.id, nullable | |
| status | enum `LibraryStatus` | `owned`, `wishlist` |
| format | enum `MediaFormat`, nullable | `physical`, `digital`, `iso`, `rom`, `abandonware`, `other` |
| digital_storefront | string(100) | e.g. Steam, PSN, Epic — only meaningful when `format=digital` |
| rating_board | enum `RatingBoard`, nullable | `esrb`, `pegi`, `cero`, `usk`, `grac`, `classind`, `acb`, `iarc` |
| edition | string(255) | Free text |
| price | float | Purchase Price on an owned copy; in backups from format 18 |
| acquired_at | date | Acquired on: the day an owned copy was bought or received |
| notes | text | |
| case_type | enum `CaseType` | `standard` (default), `steelbook`, `standard_and_steelbook` (a standard case plus a separate Steelbook), `slipcase` (a box set's outer sleeve) — only meaningful when `format=physical` |
| outer_slipcase | boolean | The copy's own case or cases came in a cardboard sleeve, e.g. an anniversary edition; the Game Shelf draws one slipcase instead. Default false; always false unless `format=physical` and `case_type` isn't `slipcase` |
| condition | enum `CopyCondition`, nullable | `sealed`, `mint`, `like_new`, `very_good`, `good`, `fair`, `poor`, `damaged`; NULL = not set — only meaningful when `format=physical`. The same scale as hardware |
| whereabouts | enum `Whereabouts` | `in_collection` (default), `loaned`, `sold`, `traded`, `lost` — only meaningful when `status=owned`; sold, traded and lost copies no longer count as owned |
| whereabouts_to | string(255), nullable | Who it was loaned, sold or traded to (person or store); cleared for the other values |
| whereabouts_date | date, nullable | When it was loaned, sold, traded or lost; cleared for `in_collection` |
| sold_price | float, nullable | What it sold for; cleared unless `whereabouts=sold` |
| purchased_from | string(100), nullable | Where the copy was bought, e.g. Humble Bundle — separate from `digital_storefront` |
| product_code | string(64), nullable | The copy's product or serial code, e.g. BLES-01234 |
| location | string(255), nullable | Where the copy is kept, e.g. Shelf B |
| spine_scan_url | string(255), nullable | The copy's cover: the full cover (back, spine and front laid flat) or the front alone, `/uploads/case-scans/<uuid>.jpg` |
| spine_image_url | string(255), nullable | The spine the Game Shelf draws, cut from a full cover when the platform has a shelf case, `/uploads/case-spines/<uuid>.jpg`; NULL otherwise |
| spine_left, spine_right | float, nullable | The spine's edges as fractions (0–1) of the cover's width; NULL without a spine |
| spine_aspect | float, nullable | The cut spine's width divided by its height; NULL without a spine, or when it isn't known. A slipcase with a cover is drawn this wide on the Game Shelf |
| slipcase_copy_id | FK → library_items.id, nullable | The slipcase this copy is kept in: an owned physical copy on the same platform with `case_type=slipcase`. The Game Shelf draws the slipcase instead of the copies inside. Cleared when either copy changes so it no longer fits |
| created_at, updated_at | timestamp | |

Physical copies only keep cover and spine files: they're removed when the copy is deleted or changed to
another format, with its game, and after a restore if no restored copy uses them.

### `game_progress`

One row per game (unique `game_id`): play status, playtime, personal rating/review.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| game_id | FK → games.id, unique | |
| play_status | enum `PlayStatus` | `none` (Not set), `not_started`, `backlog`, `playing`, `on_hold`, `endless`, `completed`, `abandoned` |
| playtime_minutes | int | Default 0 |
| rating | float, nullable | |
| review | text | |
| started_at, completed_at, last_played_at | date | |
| created_at, updated_at | timestamp | |

### `play_sessions`

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| game_id | FK → games.id | |
| started_at | datetime(tz) | |
| ended_at | datetime(tz), nullable | |
| duration_minutes | int, nullable | Worked out from start and end unless given |
| counted_minutes | int, nullable | The minutes this session added to its platform's `game_progress.playtime_minutes`; null when it isn't added |
| played_on | date, nullable | The day it was played in the user's own timezone; feeds `last_played_at` |
| notes | text | |

No timestamp mixin (it *is* the timestamp data).

### `notes`

Free-text notes attached to a game (mirrors `device_notes`/`accessory_notes`).

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| game_id | FK → games.id | |
| body | text | |
| created_at, updated_at | timestamp | |

### `game_documents`

Guides, Cheats & more entries on a game (see [guides.md](guides.md)): an uploaded file or a saved
link. Was `game_guides` until migration `b8d0f2a4c6e1`, which kept every row and id. The file
columns come from `models/documents.DocumentColumnsMixin`, shared with `hardware_documents` and
`toys_to_life_documents`. A `CHECK` constraint (`ck_game_documents_source`) ties `source` to its
columns: a link has a `url` and no `stored_filename`, and a file has the reverse. Rows are
removed with their game in `game_repository._delete_games`, and their files once that
transaction commits (`document_files.GUIDE_STORE.delete_files_after_commit`); `merge_game`
moves them to the target game. Deleting a library copy clears `library_item_id`.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| game_id | FK → games.id | indexed |
| name | varchar(200) | |
| kind | enum | `guide` / `cheat` / `manual` / `receipt` / `other` |
| platform_id | FK → platforms.id, nullable | optional |
| library_item_id | FK → library_items.id, nullable | the copy it's for (one of this game's) |
| source | enum | `file` / `link` |
| url | varchar(2048), nullable | links only; `http`/`https` |
| original_filename | varchar(255), nullable | files only; the uploaded name |
| stored_filename | varchar(64), nullable | files only; UUID name in `uploads/guides/`, never from user input |
| rendered_filename | varchar(64), nullable | sanitised HTML (`.docx`/`.md`) or UTF-8 copy (non-UTF-8 `.txt`); rebuilt on restore, never in backups |
| media_format | enum, nullable | `pdf` / `docx` / `md` / `txt` / `jpg` / `png` / `webp` (images are stored re-encoded, without metadata) |
| size_bytes | int, nullable | the stored original's size |
| created_at, updated_at | timestamp | |

### `tags`

Shared vocabulary across games/devices/accessories/Toys-to-Life packs.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| name | string(100), unique | |
| color | string(20) | Hex color for UI chips |

### `game_tags`

Junction table: `game_id`, `tag_id` (composite PK). Mirrors `device_tags`/`accessory_tags`.

---

## Hardware (`hardware.py`) — devices, accessories, and their reference catalog

### Lookup tables

Small `id`/`name` (unique) vocab tables, each with timestamps, no other columns:
`manufacturers`, `hardware_platforms` (e.g. "PlayStation 5", "Xbox Series" — distinct from
`platforms` above, which is IGDB's per-game vocabulary), `device_types`, `accessory_types`,
`storage_variants`, `colors`.

### `hardware_reference_entries`

Curated reference data (one row per real-world hardware SKU across
Nintendo/Sony/Xbox/PlayStation) — powers the Brand/Console/Variant cascade on Add Device/Add
Accessory (Predefined) and the "rich" descriptive data on detail pages. Not something a user
owns directly — `devices`/`accessories` link to this via `hardware_reference_entry_id`.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| brand | string(100) | e.g. "Sony" |
| family | string(100), nullable | e.g. "PlayStation" |
| generation | string(100) | e.g. "PlayStation 5" |
| generation_short | string(50), nullable | Abbreviated form, e.g. "PS5" — kept deliberately short even where `official_name`/`artefact` spell it out in full |
| artefact | string(255) | e.g. "PlayStation 5 Pro" |
| official_name | string(255), unique | e.g. "Sony PlayStation 5 Pro" — the display name, and the string curated product images are resolved from (see `app/services/hardware_reference_image_service.py`, `docs/hardware-reference.md`) |
| category | string(100) | e.g. "Console", "Controller" |
| type | string(20) | `Device` or `Accessory` |
| release_date | string(20), nullable | Free text but always normalized to a 4-digit year at import |
| discontinued | bool | |
| compatibility | string(255), nullable | |
| summary | text, nullable | |
| manual_url | varchar(2048), nullable | The manufacturer's own manual page, from the CSVs' `Manual URL` column; offered as **Add official manual** |
| created_at, updated_at | timestamp | |

Note: no `image_url` column here — curated images are resolved at read time from
`official_name`, not stored (see the linked service above).

### `devices`

Master catalog row for one physical device SKU (e.g. "Xbox Series X") — not an owned copy,
see `user_devices` for that.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| uuid | string(36), unique | |
| manufacturer_id | FK → manufacturers.id | |
| hardware_platform_id | FK → hardware_platforms.id, nullable | |
| device_type_id | FK → device_types.id | |
| official_name | string(255) | |
| model | string(255), nullable | |
| revision | string(100), nullable | |
| storage_variant_id | FK → storage_variants.id, nullable | |
| color_id | FK → colors.id, nullable | |
| rating_board | enum `RatingBoard`, nullable | |
| hardware_reference_entry_id | FK → hardware_reference_entries.id, nullable | NULL for rows that predate the reference-entry cascade (or the table itself) — see the backfill migrations in `alembic/versions/` |
| external_source, external_id | string(100), nullable | Sync hook for future catalog sources; unique together |
| created_at, updated_at | timestamp | |

No `image_url` column — there's no custom-device creation mode in the app (every Device comes
from the predefined cascade), so a device's image is always resolved via its linked
`hardware_reference_entry`.

### `device_tags`, `device_notes`

- `device_tags`: junction, `device_id` + `tag_id` composite PK.
- `device_notes`: `id` PK, `device_id` FK, `body` text, timestamps.

### `accessories`

Master catalog row for one accessory SKU (e.g. "DualSense"). Compatibility with hardware
platforms is many-to-many (see `accessory_compatibility`), separate from linking to specific
`devices` rows (see `accessory_device_links`).

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| uuid | string(36), unique | |
| manufacturer_id | FK → manufacturers.id | |
| accessory_type_id | FK → accessory_types.id | |
| official_name | string(255) | |
| model | string(255), nullable | |
| revision | string(100), nullable | |
| edition | string(255), nullable | Free text, e.g. "Spider-Man 2 Limited Edition" |
| release_date | int, nullable | Year only — Custom Accessory only ever collects a year |
| color_id | FK → colors.id, nullable | |
| rating_board | enum `RatingBoard`, nullable | |
| hardware_reference_entry_id | FK → hardware_reference_entries.id, nullable | |
| summary | text, nullable | Free text, only ever set by the Custom Add Accessory form — predefined accessories show `hardware_reference_entry.summary` instead |
| image_url | string(1024), nullable | User-uploaded image — **only** meaningful for custom (non-reference-linked) accessories; predefined ones resolve their image from the linked reference entry instead, which wins only if this is unset |
| external_source, external_id | string(100), nullable | Unique together |
| created_at, updated_at | timestamp | |

### `accessory_compatibility`, `accessory_device_links`, `accessory_accessory_links`

Junction tables, composite PK, no timestamps:

| Table | PK columns | Purpose |
|---|---|---|
| accessory_compatibility | accessory_id, hardware_platform_id | Broad platform compatibility (e.g. "works with PS5 generally") |
| accessory_device_links | accessory_id, device_id | Ties an accessory to a *specific* device row (e.g. this exact DualSense linked to this exact PS5 Slim) |
| accessory_accessory_links | accessory_id, linked_accessory_id | Self-referential (e.g. a protection case linked to the controller it fits); both FKs point at `accessories.id` |

### `accessory_tags`, `accessory_notes`

Same shape as `device_tags`/`device_notes` above, scoped to `accessory_id`.

### `hardware_documents`

Manuals & Documents on a device or accessory (see [guides.md](guides.md)): exactly one of
`device_id` / `accessory_id` (both FK, indexed; `CHECK ck_hardware_documents_owner`), an optional
copy of that owner (`user_device_id` / `user_accessory_id`; `CHECK ck_hardware_documents_copy`
allows each only with its owner, the service checks it's that owner's), `kind` (`manual` /
`quick_start` / `receipt` / `warranty` / `repair` / `other`), plus the same file and link
columns as `game_documents`, files stored in `uploads/documents/`. Deleted with their device or
accessory (`hardware_document_service.delete_for_owners`), files once that commits; deleting a
copy clears its link.

### `user_devices`, `user_accessories`

One row per owned/wishlisted copy — mirrors `library_items`'s role for games. A second copy
is always a separate row (identified by its own `serial_number`).

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| device_id / accessory_id | FK | |
| status | enum `LibraryStatus` | `owned`, `wishlist` |
| condition | enum `CopyCondition`, nullable | `sealed`, `mint`, `like_new`, `very_good`, `good`, `fair`, `poor`, `damaged` — the same scale as game copies (the old `new` became `mint`) |
| whereabouts | enum `Whereabouts` | `in_collection` (default), `loaned`, `sold`, `traded`, `lost` — only meaningful when `status=owned`; sold, traded and lost ones no longer count as owned |
| whereabouts_to | string(255), nullable | Who it was loaned, sold or traded to (person or store); cleared for the other values |
| whereabouts_date | date, nullable | When it was loaned, sold, traded or lost; cleared for `in_collection` |
| sold_price | float, nullable | What it sold for; cleared unless `whereabouts=sold` |
| purchase_price | float, nullable | |
| serial_number | string(255), nullable | |
| notes | text, nullable | |
| created_at, updated_at | timestamp | |

---

## Toys-to-Life (`toys_to_life.py`) — packs and your state on them

The product lines themselves (slug, name, parent game's IGDB id, seed CSV) live in code, in
`app/services/toys_to_life_lines.py`, not in a table. LEGO Dimensions is the only line so far.

### `toys_to_life_items`

One row per real-world pack, seeded from `docs/data/toys_to_life/*.csv` by a migration (and
re-loadable with `python -m scripts.import_toys_to_life`). Pack photos have no column; they're
resolved at read time from `backend/static/toys-to-life/<line>/<set_number>-<name-slug>.png`.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| uuid | string(36), unique | |
| line | string(50) | Line slug, e.g. `lego-dimensions` |
| set_number | string(20) | Unique within `line`, e.g. `71203` |
| name | string(255) | |
| pack_type | string(50) | e.g. `Starter Pack`, `Level Pack`, `Team Pack`, `Fun Pack`, `Story Pack`, `Polybag / Promo` |
| franchise, minifigures | string(255), nullable | Comma-separated free text |
| platform_name | string(100), nullable | Starter kits only — every other pack works on all platforms |
| platform_igdb_id | bigint, nullable | IGDB platform id for `platform_name` |
| release_date_na, release_date_eu, release_date_ww | string(10), nullable | ISO date, or a bare year when that's all that's known |
| igdb_id | bigint, nullable | Not unique — every starter kit is the base game on IGDB |
| igdb_url | string(1024), nullable | |
| summary | text, nullable | |
| manual_url | varchar(2048), nullable | LEGO's building instructions, from the CSV's `Manual URL` column |
| user_rating | int, nullable | Your 1-10 stars; never written by an import |
| created_at, updated_at | timestamp | |

Unique: (`line`, `set_number`).

### `toys_to_life_copies`

Your copies of a pack (**Your Collection** on its page), like a game's library copies: as many
as you like, owned or wishlisted. The pack counts as owned with any owned copy, else as
wishlisted with any wishlisted one.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| item_id | FK → toys_to_life_items.id, indexed | |
| status | enum `LibraryStatus` | `owned`, `wishlist` |
| price | float, nullable | What you paid or would pay, in your display currency |
| notes | text, nullable | |
| created_at, updated_at | timestamp | |

### `toys_to_life_tags`, `toys_to_life_notes`

Same shape as `accessory_tags`/`accessory_notes`, scoped to `item_id`.

### `toys_to_life_documents`

Manuals & Documents on a pack (see [guides.md](guides.md)): `item_id` (FK →
toys_to_life_items.id, indexed), an optional `copy_id` (FK → toys_to_life_copies.id; deleting
the copy clears it), `kind` (`manual` / `receipt` / `other`, a subset of
`hardwaredocumentkind`), plus the same file and link columns as `game_documents`, files stored
in `uploads/documents/`. Packs are never deleted, so rows only go one at a time, with Clear
manuals & documents, or with Reset everything.

---

## Game Shelf (`game_cases.py`) — the cases on the shelf

### `game_cases`

One row per platform with a standard retail case, seeded from
`docs/data/game_cases/Game_Cases.csv` by a migration (and re-loadable with
`python -m scripts.import_game_cases`). Cartridge-only systems have no row, so they never
reach the Game Shelf. A platform matches by its IGDB slug, ignoring any `--N` suffix. Every
column but `shown` comes from the CSV; a re-import updates them and keeps `shown`.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| platform_slug | string(64), unique | IGDB platform slug, e.g. `ps5` |
| platform_name | string(255) | |
| case_label | string(64) | e.g. `Blu-ray case` |
| height_mm, spine_mm | float | The real case's height and spine width |
| case_top_mm | float | How much of the case shows above the logo band (e.g. a PS3 case's clear top) |
| case_color, logo_band_color, title_band_color, title_text_color | string(7) | `#rrggbb` |
| logo_band_height_pct | float | The logo band's share of the spine height, above 0 and at most 50 |
| logo | string(64), nullable | A file in `frontend/assets/game-cases/`; NULL shows the platform's short name |
| logo_color | string(7), nullable | Draws the logo as a one-colour silhouette; NULL keeps the file's own colours |
| logo_line_color | string(7), nullable | The thin line under the logo band (PS3 red, PS4 white, PS5 blue); NULL for none |
| shown | bool | Settings → Game Cases' **Show on shelf** switch; on by default |
| created_at, updated_at | timestamp | |

---

## Labs (`labs.py`) — opt-in features

### `lab_features`

Settings → Labs: one row per lab feature you've switched on or off. The labs themselves
(`game_shelf`, `screensaver`, `linked_addons`, `filter_presets`, `local_player_counts`, `connectors`) are defined in code, in `app/services/labs.py`; no row means off.

| Column | Type | Notes |
|---|---|---|
| id | string(64) PK | The lab's id, e.g. `game_shelf` or `screensaver` |
| enabled | bool | |
| created_at, updated_at | timestamp | |

---

## System (`system.py`) — auth

### `users`

Single admin account gatekeeping this instance — **not** multi-tenant. No other table is
scoped by `user_id`.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| username | string(255), unique | |
| password_hash | string(255) | |
| public_share_token | string(64), unique, nullable | The unlisted share link's token (the public Games, Shelf and Hardware pages); null while there's no link |
| steam_id_64 | string(32), nullable | Steam profile SteamID64, for Steam sync |
| currency | string(3), nullable | Display currency (ISO 4217), shared by every browser |
| overview_layout | JSON, nullable | The Overview's sections in order, each `{key, hidden}`; null = the default layout |
| game_filter_fields | JSON, nullable | Filter Presets lab: the game lists' Filter dialog fields, each `{key, hidden}` (Settings → Filter Presets); null = every field shown |
| saved_game_filters | JSON, nullable | Filter Presets lab: named game-list filters, each `{name, filters}` where `filters` is the frontend's own filter state; null = none saved |
| screensaver_interval_seconds | int, nullable | Screensaver lab: seconds each cover is shown, 5–15; null = the default (8) |
| last_seen_version | string(32), nullable | Newest app version whose **What's New** was closed. Set to the running version when the account is created (a new install has nothing new to show); null on an account from before What's New, which then sees the running version's notes once |
| created_at, updated_at | timestamp | |

### `refresh_tokens`

Server-side record of issued refresh tokens so they can be revoked before natural expiry
(logout, password change). Access tokens are short-lived and stateless and never get a table.

| Column | Type | Notes |
|---|---|---|
| id | int PK | |
| user_id | FK → users.id | |
| jti | string(36), unique | |
| expires_at | datetime(tz) | |
| revoked_at | datetime(tz), nullable | |
| created_at | datetime(tz) | Server-defaulted, no `updated_at` (rows are never updated, only revoked/expired) |
