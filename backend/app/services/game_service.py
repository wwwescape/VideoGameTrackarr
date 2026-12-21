import enum
from typing import Any

from sqlalchemy.orm import Session

from app.core.identifiers import extract_uuid
from app.core.search_keys import alternative_names_from_igdb
from app.models.catalog import CompanyRole, Game, GameCategory, IgdbReleaseRegion
from app.models.library import CopyCondition, MediaFormat, PhysicalContents, PlayStatus, Whereabouts
from app.repositories import (
    collection_repository,
    company_repository,
    franchise_repository,
    game_media_repository,
    game_repository,
    genre_repository,
    platform_repository,
    toys_to_life_repository,
)
from app.repositories.game_repository import GameWithStatus
from app.services import gog_download_service, rom_service, upload_service
from app.services.exceptions import ConflictError, NotFoundError
from app.services.igdb_client import IGDBClient, extract_play_fields, extract_store_urls

_COMPANY_ROLE_FLAGS = (
    ("developer", CompanyRole.DEVELOPER),
    ("publisher", CompanyRole.PUBLISHER),
    ("porting", CompanyRole.PORTING),
    ("supporting", CompanyRole.SUPPORTING),
)


class CatalogSyncScope(enum.Enum):
    """Which part(s) of _sync_catalog_richness a resync should write. Every interactive
    caller (import/resync/link-to-igdb routes) uses the ALL default — only the bulk resync
    jobs (see app/services/resync_jobs.py) narrow this, since IGDB always returns every
    field together in one query regardless of scope (see GAME_FIELDS in igdb_client.py) —
    narrowing only changes what gets written, not what gets fetched."""

    ALL = "all"
    GAMES = "games"  # genres, companies, platforms, media — the complement of COLLECTIONS/SERIES
    COLLECTIONS = "collections"  # backend Collection = UI "Collections"
    SERIES = "series"  # backend Franchise = UI "Series"

# Only these categories represent content that extends an *existing* copy rather than
# something independently ownable/playable — the only ones where nesting under a parent
# (hidden from the main games list, cascade-deleted/resynced with it) is actually correct.
# Standalone expansions, bundles, remasters, etc. found via the parent_game backlink (see
# _upsert_from_igdb_payload) get a display-only link instead, via display_parent_game_id.
# Public (not module-private) — steam_service also uses this to hide DLC/expansion/pack
# entries from the main Steam Sync table.
HIERARCHICAL_ADDON_CATEGORIES = {GameCategory.DLC_ADDON, GameCategory.EXPANSION, GameCategory.PACK}


def search_local_games(
    db: Session,
    search: str | None = None,
    platform_ids: list[int] | None = None,
    platform_exclude: bool = False,
    platform_match_all: bool = False,
    tag_ids: list[int] | None = None,
    tag_exclude: bool = False,
    tag_match_all: bool = False,
    collection_ids: list[int] | None = None,
    collection_exclude: bool = False,
    collection_match_all: bool = False,
    franchise_ids: list[int] | None = None,
    franchise_exclude: bool = False,
    franchise_match_all: bool = False,
    categories: list[GameCategory] | None = None,
    category_exclude: bool = False,
    formats: list[MediaFormat] | None = None,
    format_exclude: bool = False,
    format_match_all: bool = False,
    storefronts: list[str] | None = None,
    storefront_exclude: bool = False,
    storefront_match_all: bool = False,
    purchased_from: list[str] | None = None,
    purchased_from_exclude: bool = False,
    purchased_from_match_all: bool = False,
    locations: list[str] | None = None,
    location_exclude: bool = False,
    location_match_all: bool = False,
    play_statuses: list[PlayStatus] | None = None,
    play_status_exclude: bool = False,
    play_status_match_all: bool = False,
    steelbook_only: bool = False,
    contents: list[PhysicalContents] | None = None,
    contents_exclude: bool = False,
    contents_match_all: bool = False,
    conditions: list[CopyCondition] | None = None,
    condition_exclude: bool = False,
    condition_match_all: bool = False,
    whereabouts: list[Whereabouts] | None = None,
    whereabouts_exclude: bool = False,
    whereabouts_match_all: bool = False,
    sources: list[game_repository.GameSource] | None = None,
    source_exclude: bool = False,
    screensaver: game_repository.ScreensaverFilter | None = None,
    include_addons: bool = False,
    platform_scopes: list[str] | None = None,
    genre_ids: list[int] | None = None,
    genre_exclude: bool = False,
    genre_match_all: bool = False,
    release_statuses: list[game_repository.ReleaseStatus] | None = None,
    release_year_from: int | None = None,
    release_year_to: int | None = None,
    local_players_min: int | None = None,
    online_multiplayer_only: bool = False,
    coop_only: bool = False,
    time_to_beat_min: int | None = None,
    time_to_beat_max: int | None = None,
    rating_min: int | None = None,
    sort: game_repository.GameSortOption = game_repository.GameSortOption.NAME_ASC,
    required_collection_id: int | None = None,
    required_franchise_id: int | None = None,
    required_platform_id: int | None = None,
    required_platform_format: MediaFormat | None = None,
    required_platform_storefront: str | None = None,
    include_missing: bool = False,
) -> list[GameWithStatus]:
    return game_repository.list_top_level_games(
        db,
        search=search,
        platform_ids=platform_ids,
        platform_exclude=platform_exclude,
        platform_match_all=platform_match_all,
        tag_ids=tag_ids,
        tag_exclude=tag_exclude,
        tag_match_all=tag_match_all,
        collection_ids=collection_ids,
        collection_exclude=collection_exclude,
        collection_match_all=collection_match_all,
        franchise_ids=franchise_ids,
        franchise_exclude=franchise_exclude,
        franchise_match_all=franchise_match_all,
        categories=categories,
        category_exclude=category_exclude,
        formats=formats,
        format_exclude=format_exclude,
        format_match_all=format_match_all,
        storefronts=storefronts,
        storefront_exclude=storefront_exclude,
        storefront_match_all=storefront_match_all,
        purchased_from=purchased_from,
        purchased_from_exclude=purchased_from_exclude,
        purchased_from_match_all=purchased_from_match_all,
        locations=locations,
        location_exclude=location_exclude,
        location_match_all=location_match_all,
        play_statuses=play_statuses,
        play_status_exclude=play_status_exclude,
        play_status_match_all=play_status_match_all,
        steelbook_only=steelbook_only,
        contents=contents,
        contents_exclude=contents_exclude,
        contents_match_all=contents_match_all,
        conditions=conditions,
        condition_exclude=condition_exclude,
        condition_match_all=condition_match_all,
        whereabouts=whereabouts,
        whereabouts_exclude=whereabouts_exclude,
        whereabouts_match_all=whereabouts_match_all,
        sources=sources,
        source_exclude=source_exclude,
        screensaver=screensaver,
        include_addons=include_addons,
        platform_scopes=platform_scopes,
        genre_ids=genre_ids,
        genre_exclude=genre_exclude,
        genre_match_all=genre_match_all,
        release_statuses=release_statuses,
        release_year_from=release_year_from,
        release_year_to=release_year_to,
        local_players_min=local_players_min,
        online_multiplayer_only=online_multiplayer_only,
        coop_only=coop_only,
        time_to_beat_min=time_to_beat_min,
        time_to_beat_max=time_to_beat_max,
        rating_min=rating_min,
        sort=sort,
        required_collection_id=required_collection_id,
        required_franchise_id=required_franchise_id,
        required_platform_id=required_platform_id,
        required_platform_format=required_platform_format,
        required_platform_storefront=required_platform_storefront,
        include_missing=include_missing,
    )


def matched_alternative_names(db: Session, game_ids: list[int], search: str) -> dict[int, str]:
    """Game id → the alternative name that matched the search, for games whose own name
    didn't (see game_repository.matched_alternative_names)."""
    return game_repository.matched_alternative_names(db, game_ids, search)


def sort_by_labels(
    games: list[GameWithStatus], sort: game_repository.GameSortOption, on_sale_game_ids: frozenset[int]
) -> list[GameWithStatus]:
    """The Labels sort (On sale, then Missing, then Custom; reversed for descending, games
    with no label last either way). On sale comes from the price providers, not a column, so
    this reorders the name-sorted list the repository returned; ties keep that A-Z order."""
    if sort not in (game_repository.GameSortOption.LABELS_ASC, game_repository.GameSortOption.LABELS_DESC):
        return games

    def rank(status: GameWithStatus) -> int | None:
        if status.game.id in on_sale_game_ids:
            return 0
        if game_repository.is_missing(status):
            return 1
        if status.game.igdb_id is None:
            return 2
        return None

    descending = sort == game_repository.GameSortOption.LABELS_DESC
    ranks = {status.game.id: rank(status) for status in games}

    def key(status: GameWithStatus) -> tuple[bool, int]:
        value = ranks[status.game.id]
        if value is None:
            return (True, 0)
        return (False, -value if descending else value)

    return sorted(games, key=key)


def get_game_detail(db: Session, game_id: int) -> GameWithStatus:
    result = game_repository.get_game(db, game_id)
    if result is None:
        raise NotFoundError(f"Game {game_id} not found")
    return result


def get_public_game_detail(db: Session, game_id: int) -> GameWithStatus:
    """The public share page's game details: only games its list shows (top-level,
    browsable, not Missing), so an addon, a non-browsable entry or a Missing game can't be
    reached by guessing ids."""
    result = game_repository.get_game(db, game_id)
    if result is None or not game_repository.is_top_level_browsable(result.game) or game_repository.is_missing(result):
        raise NotFoundError(f"Game {game_id} not found")
    return result


def get_game_detail_by_identifier(db: Session, identifier: str) -> GameWithStatus:
    """Resolves a public game/addon identifier. A trailing UUID (manually-added games' own
    {name-slug}-{uuid}, or a bare UUID like Compare's ?ids= list) resolves by uuid first.
    Anything else — or a UUID-shaped suffix that matches no game's uuid — is treated as an
    IGDB-sourced game's slug, since some IGDB slugs (e.g. Need for Speed: Most Wanted's)
    legitimately end in a UUID-shaped string that isn't the game's own uuid.
    See app/core/identifiers.py."""
    game_uuid = extract_uuid(identifier)
    result = game_repository.get_game_by_uuid(db, game_uuid) if game_uuid else None
    if result is None:
        result = game_repository.get_game_by_slug(db, identifier)
    if result is None:
        raise NotFoundError(f"Game {identifier} not found")
    return result


def list_addons(db: Session, game_id: int) -> list[GameWithStatus]:
    get_game_detail(db, game_id)  # 404 on a bogus parent id instead of silently returning []
    return game_repository.list_addons(db, game_id)


def claim_discovered_game(db: Session, game_id: int) -> GameWithStatus:
    """Backs the Game Detail page's "Add Game" action for a game (or addon) that only exists
    locally because a Collection/Series 'what's missing' resync discovered it — formally
    claims it into the tracked catalog by clearing Game.auto_discovered, mirroring how the
    normal search-and-add flow already works (import first, ownership is a separate later
    step via "Your Library"). Idempotent: a no-op if the game was never auto_discovered."""
    game = db.get(Game, game_id)
    if game is None:
        raise NotFoundError(f"Game {game_id} not found")
    game.auto_discovered = False
    db.commit()
    return get_game_detail(db, game_id)


async def add_game_from_igdb(db: Session, igdb_client: IGDBClient, igdb_id: int) -> GameWithStatus:
    """Add Game (one game, or each game of a bulk add): import_game_from_igdb, then claim the
    game if it was already here as a Missing game — you've now added it yourself, so it has
    to show on the Games list. Resyncs, Link to IGDB and Steam imports call
    import_game_from_igdb directly and leave Game.auto_discovered as it is."""
    result = await import_game_from_igdb(db, igdb_client, igdb_id)
    if result.game.auto_discovered:
        return claim_discovered_game(db, result.game.id)
    return result


def set_user_rating(db: Session, game_id: int, rating: int | None) -> int | None:
    """Your overall rating for a game (1-10 stars), or None to clear it."""
    game = db.get(Game, game_id)
    if game is None:
        raise NotFoundError(f"Game {game_id} not found")
    game.user_rating = rating
    db.commit()
    return game.user_rating


def set_local_players(db: Session, game_id: int, local_players: int | None) -> int | None:
    """The local player count set by hand over IGDB's, or None to go back to IGDB's."""
    game = db.get(Game, game_id)
    if game is None:
        raise NotFoundError(f"Game {game_id} not found")
    game.local_players_override = local_players
    db.commit()
    return game.local_players_override


def delete_game(db: Session, game_id: int) -> None:
    game_with_status = get_game_detail(db, game_id)
    removal = game_repository.plan_addon_removal(db, game_id)
    images = game_repository.image_urls(db, [game_id, *removal.deleted_ids])
    rom_filenames = game_repository.delete_game_with_addons(db, game_with_status.game)
    db.commit()
    rom_service.delete_files(rom_filenames)
    _delete_uploads(images)
    # The game's installer rows went with it; this removes their files.
    gog_download_service.prune_orphan_files(db)


def _delete_uploads(urls: list[str]) -> None:
    """Removes the uploaded files among urls (a custom game's cover, screenshots, artwork);
    anything else, like an IGDB image, is skipped."""
    for url in urls:
        upload_service.delete_if_local_upload(url)


async def get_igdb_preview_payload(
    db: Session, igdb_client: IGDBClient, igdb_id: int
) -> tuple[dict[str, Any], GameCategory | None, dict[str, str | None], Game | None]:
    """Everything the Add Game preview page shows, fetched from IGDB and **not persisted** —
    nothing is written until the user actually adds the game (import_game_from_igdb). Also
    returns the local game, if this IGDB id is already in the catalog, so the page can send
    the user straight to it."""
    igdb_games = await igdb_client.get_games_by_ids([igdb_id])
    if not igdb_games:
        raise NotFoundError(f"IGDB game {igdb_id} not found")
    igdb_game = igdb_games[0]
    return (
        igdb_game,
        resolve_igdb_category(igdb_game)[1],
        extract_store_urls(igdb_game),
        game_repository.get_game_by_igdb_id(db, igdb_id),
    )


async def import_game_from_igdb(
    db: Session,
    igdb_client: IGDBClient,
    igdb_id: int,
    scope: CatalogSyncScope = CatalogSyncScope.ALL,
    auto_discovered: bool = False,
) -> GameWithStatus:
    """Imports (or re-syncs, if it already exists) a game and every game IGDB links back to
    it via parent_game. One commit for the whole operation — either the game and all its
    children land together, or none of them do.

    auto_discovered is only ever True from catalog_resync_job.py's "what's missing" resync —
    every other caller (manual add, resync, link-to-igdb, steam sync) keeps the default,
    which is correct even when re-syncing an already-discovered game: see
    game_repository.upsert_game_from_igdb, which only applies this on a genuine insert."""
    igdb_games = await igdb_client.get_games_by_ids([igdb_id])
    if not igdb_games:
        raise NotFoundError(f"IGDB game {igdb_id} not found")

    game = _upsert_from_igdb_payload(db, igdb_games[0], scope=scope, auto_discovered=auto_discovered)

    # get_addons_by_parent_igdb_id only returns the hierarchical addon types (DLC/expansion/
    # pack) now — siblings a parent_game backlink also turns up (remasters, bundles,
    # standalone expansions, mods, ...) are independently ownable/playable, so importing
    # them as a side effect of importing *this* game is wrong; the user adds those
    # themselves, by searching for them directly. candidate_parent_id is just "here's a
    # known local parent" — _upsert_from_igdb_payload still decides structural vs
    # display-only based on the *child's own* category, same as the direct-import path.
    addons = await igdb_client.get_addons_by_parent_igdb_id(igdb_id)
    # IGDB lists Toys-to-Life packs (LEGO Dimensions' Fun Packs, ...) as add-ons too; they have
    # their own pages, so they aren't imported as add-ons as well.
    pack_ids = toys_to_life_repository.pack_igdb_ids(db)
    for addon in addons:
        if addon.get("id") in pack_ids:
            continue
        _upsert_from_igdb_payload(
            db, addon, candidate_parent_id=game.id, scope=scope, auto_discovered=auto_discovered
        )

    db.commit()
    return get_game_detail(db, game.id)


async def resync_game(
    db: Session, igdb_client: IGDBClient, game_id: int, scope: CatalogSyncScope = CatalogSyncScope.ALL
) -> GameWithStatus:
    # A plain PK lookup, not get_game_detail() — that eager-loads every catalog-richness
    # relation (selectinload(Game.genres), etc.) just to check igdb_id. Doing that here,
    # before _sync_catalog_richness has run, caches those relations as empty on this
    # session's copy of the Game instance; eager loaders don't re-populate a relationship
    # that's already "loaded" on a cached instance (without populate_existing()), so the
    # *second* get_game_detail() call at the end of import_game_from_igdb would silently
    # keep serving the pre-sync empty collections instead of what was just written. Found
    # by actually resyncing a real game against IGDB and checking the response, not assumed.
    game = db.get(Game, game_id)
    if game is None:
        raise NotFoundError(f"Game {game_id} not found")
    if game.igdb_id is None:
        raise NotFoundError(f"Game {game_id} has no IGDB id to resync from")

    return await import_game_from_igdb(db, igdb_client, game.igdb_id, scope=scope)


def _ensure_linkable(game: Game) -> None:
    """Link to IGDB is for custom games; Change IGDB link reuses the same three paths (link,
    link via a new parent, merge into a duplicate) for a game that was linked from custom."""
    if game.igdb_id is not None and not game.linked_from_custom:
        raise ConflictError(f"Game {game.id} is already linked to IGDB")


def _clear_igdb_link(game: Game) -> None:
    # What only means something while the game is linked; everything else IGDB filled in
    # (name, cover, summary, genres, media, release dates...) stays as the game's own.
    game.igdb_id = None
    game.igdb_url = None
    game.igdb_rating = None
    game.igdb_rating_count = None
    game.igdb_critic_rating = None
    game.igdb_critic_rating_count = None
    game.similar_game_igdb_ids = None


def _drop_old_link(db: Session, game: Game) -> list[str]:
    """For Change IGDB link: removes the old link's addons (all of them, with their copies,
    progress and notes — the user's choice) and the old IGDB id, so the link paths below run
    as they do for a custom game. Returns the removed addons' ROM filenames, for the caller
    to delete from disk once its transaction commits. A no-op for a custom game."""
    if game.igdb_id is None:
        return []
    rom_filenames = game_repository.delete_addons(db, game)
    _clear_igdb_link(game)
    db.flush()
    return rom_filenames


async def link_game_to_igdb(db: Session, igdb_client: IGDBClient, game_id: int, igdb_id: int) -> GameWithStatus:
    """Turns a manually-added game into an IGDB-backed one: links this row's igdb_id (rather
    than going through import_game_from_igdb directly, which would create a brand new row
    and leave this one as an orphaned duplicate) then resyncs in place so it picks up full
    catalog richness immediately. Also Change IGDB link, for a game linked from custom:
    the old link's addons go first (see _drop_old_link)."""
    game = db.get(Game, game_id)
    if game is None:
        raise NotFoundError(f"Game {game_id} not found")
    _ensure_linkable(game)
    if game.igdb_id == igdb_id:
        # Changed to the IGDB game it's already linked to: nothing to change but a resync.
        return await import_game_from_igdb(db, igdb_client, igdb_id)
    if game_repository.get_game_by_igdb_id(db, igdb_id) is not None:
        raise ConflictError(f"IGDB game {igdb_id} is already in your library")

    rom_filenames = _drop_old_link(db, game)
    # import_game_from_igdb's main-game upsert path doesn't pass parent_game_id, so a
    # manually-added addon being linked directly (rather than its parent) would otherwise
    # get silently detached — restore it afterward if that happened.
    existing_parent_id = game.parent_game_id
    old_images = game_repository.image_urls(db, [game.id])
    game.igdb_id = igdb_id
    game.linked_from_custom = True
    db.flush()

    result = await import_game_from_igdb(db, igdb_client, igdb_id)
    if existing_parent_id is not None and result.game.parent_game_id is None:
        result.game.parent_game_id = existing_parent_id
        db.commit()
        # Loaded as None while the id was unset; the response names the parent.
        db.refresh(result.game, ["parent_game"])
    # The upsert above always overwrites cover_url, screenshots and artwork with IGDB's own (or
    # none) — any previously-uploaded ones (see app/services/upload_service.py) are now orphaned.
    _delete_uploads(old_images)
    rom_service.delete_files(rom_filenames)
    return result


async def link_addon_via_new_parent(
    db: Session, igdb_client: IGDBClient, game_id: int, addon_igdb_id: int
) -> GameWithStatus:
    """The addon-needs-its-parent-first path for Link to IGDB: imports the addon's parent
    (which cascades the addon itself in as a fresh row, alongside any of its siblings —
    same import_game_from_igdb the "Add Game > From IGDB" flow uses), then merges this
    manually-added game's library status/progress/notes/tags onto that fresh row and
    discards this one, so the user doesn't end up with a duplicate addon."""
    game = db.get(Game, game_id)
    if game is None:
        raise NotFoundError(f"Game {game_id} not found")
    _ensure_linkable(game)

    igdb_games = await igdb_client.get_games_by_ids([addon_igdb_id])
    if not igdb_games:
        raise NotFoundError(f"IGDB game {addon_igdb_id} not found")
    parent_ref = igdb_games[0].get("parent_game")
    if not isinstance(parent_ref, dict) or parent_ref.get("id") is None:
        raise ConflictError(f"IGDB game {addon_igdb_id} has no parent to import")

    rom_filenames = _drop_old_link(db, game)
    old_images = game_repository.image_urls(db, [game.id])
    await import_game_from_igdb(db, igdb_client, parent_ref["id"])

    new_addon = game_repository.get_game_by_igdb_id(db, addon_igdb_id)
    if new_addon is None:
        raise NotFoundError(f"IGDB game {addon_igdb_id} was not imported as an addon of its parent")

    if new_addon.id != game.id:
        game_repository.merge_game(db, source=game, target=new_addon)
    new_addon.linked_from_custom = True
    db.commit()
    # game's own cover, screenshots and artwork were never carried over to new_addon — same
    # orphaned-upload cleanup as link_game_to_igdb above.
    _delete_uploads(old_images)
    rom_service.delete_files(rom_filenames)
    return get_game_detail(db, new_addon.id)


def merge_duplicate_game(db: Session, game_id: int, igdb_id: int) -> GameWithStatus:
    """The already-in-your-library path for Link to IGDB: `igdb_id` is already claimed by
    another row (see link_game_to_igdb's ConflictError), so instead of just failing, this
    merges this manually-added game's library status/progress/notes/tags onto that existing
    row and discards this one — same outcome as link_addon_via_new_parent, but for a
    duplicate that already existed rather than one this call just created. The target keeps
    its own linked_from_custom: it's the game that was already in the library."""
    game = db.get(Game, game_id)
    if game is None:
        raise NotFoundError(f"Game {game_id} not found")
    _ensure_linkable(game)

    target = game_repository.get_game_by_igdb_id(db, igdb_id)
    if target is None:
        raise NotFoundError(f"IGDB game {igdb_id} is not in your library")
    if target.id == game.id:
        raise ConflictError(f"Game {game_id} is already linked to IGDB game {igdb_id}")

    if game_repository.game_has_progress(db, game.id) and game_repository.game_has_progress(db, target.id):
        raise ConflictError("Both entries already track play progress — resolve that manually before merging")

    rom_filenames = _drop_old_link(db, game)
    old_images = game_repository.image_urls(db, [game.id])
    game_repository.merge_game(db, source=game, target=target)
    db.commit()
    # Never carried over to target — same orphaned-upload cleanup as link_game_to_igdb above.
    _delete_uploads(old_images)
    rom_service.delete_files(rom_filenames)
    return get_game_detail(db, target.id)


def unlink_game_from_igdb(db: Session, game_id: int) -> GameWithStatus:
    """Unlink from IGDB, for a game that was linked from custom: makes it a custom game again,
    keeping everything IGDB filled in as its own details (see _clear_igdb_link) along with
    the user's copies, progress, rating, notes and tags. The old link's addons are removed
    (all of them — the user's choice)."""
    game = db.get(Game, game_id)
    if game is None:
        raise NotFoundError(f"Game {game_id} not found")
    if game.igdb_id is None or not game.linked_from_custom:
        raise ConflictError(f"Game {game_id} wasn't linked from a custom game, so it can't be unlinked")

    rom_filenames = game_repository.delete_addons(db, game)
    _clear_igdb_link(game)
    game.linked_from_custom = False
    db.commit()
    rom_service.delete_files(rom_filenames)
    return get_game_detail(db, game.id)


def resolve_igdb_category(igdb_game: dict[str, Any]) -> tuple[int | None, GameCategory | None]:
    # IGDB has migrated classification onto `game_type` — verified live that `category` is
    # now unset on essentially everything, including top-level games like Elden Ring, while
    # `game_type` uses the exact same 0-14 ordinal scheme (confirmed against IGDB's own
    # /game_types lookup table) and is reliably populated. Prefer it; fall back to `category`
    # for any response that somehow only has the legacy field.
    igdb_category_id = igdb_game.get("game_type")
    if igdb_category_id is None:
        igdb_category_id = igdb_game.get("category")
    return igdb_category_id, GameCategory.from_igdb_category_id(igdb_category_id)


def _upsert_from_igdb_payload(
    db: Session,
    igdb_game: dict[str, Any],
    candidate_parent_id: int | None = None,
    scope: CatalogSyncScope = CatalogSyncScope.ALL,
    auto_discovered: bool = False,
) -> Game:
    igdb_category_id, category = resolve_igdb_category(igdb_game)

    external_parent_name = None
    external_parent_igdb_url = None
    if candidate_parent_id is None:
        # The cascade path (import_game_from_igdb's addon loop) already knows a local
        # candidate parent. Anything imported on its own — e.g. searched and added
        # directly, like "Age of Empires: Definitive Edition" or "Marvel's Spider-Man:
        # Miles Morales" — doesn't, even when IGDB's own parent_game backlink says it has
        # one; resolve a candidate from that here instead.
        parent_ref = igdb_game.get("parent_game")
        if isinstance(parent_ref, dict) and parent_ref.get("id") is not None:
            local_parent = game_repository.get_game_by_igdb_id(db, parent_ref["id"])
            if local_parent is not None:
                candidate_parent_id = local_parent.id
            else:
                external_parent_name = parent_ref.get("name")
                external_parent_igdb_url = parent_ref.get("url")

    # Whichever way a candidate parent was found, *this game's own category* — not how the
    # candidate was discovered — decides whether the relationship is structural (hidden from
    # the main games list, cascade-deleted/resynced with the parent — correct for DLC/
    # expansion/pack, content that extends an existing copy) or just a display-only link
    # (everything else: standalone expansions, bundles, remasters, etc. are independently
    # ownable/playable, so hiding them the same way is wrong — that's exactly what hid Miles
    # Morales the first time this was "fixed").
    parent_game_id = None
    display_parent_game_id = None
    if candidate_parent_id is not None:
        if category in HIERARCHICAL_ADDON_CATEGORIES:
            parent_game_id = candidate_parent_id
        else:
            display_parent_game_id = candidate_parent_id

    game = game_repository.upsert_game_from_igdb(
        db,
        igdb_id=igdb_game["id"],
        auto_discovered=auto_discovered,
        name=igdb_game.get("name"),
        slug=igdb_game.get("slug"),
        summary=igdb_game.get("summary"),
        storyline=igdb_game.get("storyline"),
        igdb_url=igdb_game.get("url"),
        first_release_date=igdb_game.get("first_release_date"),
        cover_url=igdb_game.get("cover_url"),
        category=category,
        igdb_category_id=igdb_category_id,
        parent_game_id=parent_game_id,
        display_parent_game_id=display_parent_game_id,
        external_parent_name=external_parent_name,
        external_parent_igdb_url=external_parent_igdb_url,
        similar_game_igdb_ids=igdb_game.get("similar_games"),
        igdb_rating=igdb_game.get("rating"),
        igdb_rating_count=igdb_game.get("rating_count"),
        igdb_critic_rating=igdb_game.get("aggregated_rating"),
        igdb_critic_rating_count=igdb_game.get("aggregated_rating_count"),
        version_parent_igdb_id=version_parent_igdb_id(igdb_game),
        version_parent_checked=True,
        **extract_store_urls(igdb_game),
        **extract_play_fields(igdb_game),
    )

    _sync_catalog_richness(db, game, igdb_game, scope=scope)
    return game


def version_parent_igdb_id(igdb_game: dict[str, Any]) -> int | None:
    """IGDB's version_parent as an id, whether the payload carries it bare or expanded."""
    parent = igdb_game.get("version_parent")
    if isinstance(parent, dict):
        parent = parent.get("id")
    return int(parent) if isinstance(parent, int) else None


def _sync_catalog_richness(
    db: Session, game: Game, igdb_game: dict[str, Any], scope: CatalogSyncScope = CatalogSyncScope.ALL
) -> None:
    """Persists everything GAME_FIELDS' relation expansions add beyond the base columns —
    genres/companies/franchises/collections/platforms/screenshots/videos/release_dates/
    alternative names.
    Each call replaces these wholesale: IGDB's current response is the source of truth on
    every resync, not something to merge with whatever was previously recorded.

    `scope` narrows which of these get written — used by the bulk resync jobs (see
    app/services/resync_jobs.py) to isolate e.g. a Series-only resync from touching genres.
    Every interactive caller (import/resync/link-to-igdb routes) uses the ALL default."""
    if scope in (CatalogSyncScope.ALL, CatalogSyncScope.GAMES):
        genre_ids = [
            genre_repository.get_or_create_by_igdb(db, genre["id"], genre["name"], genre.get("slug")).id
            for genre in igdb_game.get("genres") or []
        ]
        genre_repository.sync_for_game(db, game.id, genre_ids)

        # A set, not a list: IGDB sometimes lists the same company in involved_companies
        # more than once with overlapping role flags (verified live — e.g. two separate
        # entries for the same publisher), which would otherwise produce duplicate
        # (company_id, role) pairs and violate game_companies' composite primary key.
        company_roles: set[tuple[int, CompanyRole]] = set()
        for involved in igdb_game.get("involved_companies") or []:
            company_data = involved.get("company")
            if not company_data:
                continue
            logo_url = (company_data.get("logo") or {}).get("url")
            company = company_repository.get_or_create_by_igdb(
                db, company_data["id"], company_data.get("name", ""), company_data.get("slug"), logo_url
            )
            for flag, role in _COMPANY_ROLE_FLAGS:
                if involved.get(flag):
                    company_roles.add((company.id, role))
        company_repository.sync_for_game(
            db, game.id, sorted(company_roles, key=lambda pair: (pair[0], pair[1].value))
        )

        platform_ids = [
            platform_repository.get_or_create_by_igdb(
                db, platform["id"], platform["name"], platform.get("slug"), platform.get("abbreviation")
            ).id
            for platform in igdb_game.get("platforms") or []
        ]
        platform_repository.sync_for_game(db, game.id, platform_ids)

        screenshots = [
            (screenshot["id"], screenshot["url"])
            for screenshot in igdb_game.get("screenshots") or []
            if screenshot.get("url")
        ]
        game_media_repository.sync_screenshots(db, game.id, screenshots)

        artworks = [
            (artwork["id"], artwork["url"]) for artwork in igdb_game.get("artworks") or [] if artwork.get("url")
        ]
        game_media_repository.sync_artworks(db, game.id, artworks)

        videos = [
            (video["id"], video.get("name"), video["video_id"])
            for video in igdb_game.get("videos") or []
            if video.get("video_id")
        ]
        game_media_repository.sync_videos(db, game.id, videos)

        # Depends on the platforms sync just above (a release date's platform is always one
        # of the game's own platforms) — stays in this block rather than its own scope so
        # that dependency is never split across a scope boundary.
        release_dates = [
            game_media_repository.ReleaseDateInput(
                igdb_id=release_date["id"],
                date=release_date.get("date"),
                human=release_date.get("human"),
                # Looked up, not upserted: the platform should already exist from the
                # `platforms` sync above with full slug/abbreviation data — re-upserting
                # here with only id+name would silently clobber that richer data with nulls.
                platform_id=_release_date_platform_id(db, release_date.get("platform")),
                release_region=IgdbReleaseRegion.from_igdb_value(release_date.get("release_region")),
            )
            for release_date in igdb_game.get("release_dates") or []
        ]
        game_media_repository.sync_release_dates(db, game.id, release_dates)

        game_media_repository.sync_alternative_names(
            db, game.id, alternative_names_from_igdb(game.name, igdb_game.get("alternative_names"))
        )

    if scope in (CatalogSyncScope.ALL, CatalogSyncScope.SERIES):
        franchise_ids = [
            franchise_repository.get_or_create_by_igdb(db, franchise["id"], franchise["name"], franchise.get("slug")).id
            for franchise in igdb_game.get("franchises") or []
        ]
        franchise_repository.sync_for_game(db, game.id, franchise_ids)

    if scope in (CatalogSyncScope.ALL, CatalogSyncScope.COLLECTIONS):
        collection_ids = [
            collection_repository.get_or_create_by_igdb(db, coll["id"], coll["name"], coll.get("slug")).id
            for coll in igdb_game.get("collections") or []
        ]
        collection_repository.sync_for_game(db, game.id, collection_ids)


def _release_date_platform_id(db: Session, platform_data: dict[str, Any] | None) -> int | None:
    if not platform_data:
        return None
    platform = platform_repository.get_by_igdb_id(db, platform_data["id"])
    return platform.id if platform else None
