from dataclasses import dataclass
from typing import Annotated

from fastapi import Query
from pydantic import StringConstraints

from app.models.catalog import GameCategory
from app.models.library import CopyCondition, MediaFormat, PhysicalContents, PlayStatus, Whereabouts
from app.repositories.game_repository import GameSortOption, GameSource, ReleaseStatus, ScreensaverFilter

# "<platform id>" or "<platform id>:<format>:<storefront>" — checked per value, so a malformed
# one is a 422 rather than reaching _platform_scope_clause.
PlatformScope = Annotated[str, StringConstraints(pattern=r"^\d+(:[a-z]*(:.*)?)?$")]


@dataclass
class GameFilterParams:
    """The Games list's whole optional filter set (search + 8 dimensions + sort), as a
    FastAPI dependency — shared verbatim by GET /api/games and the Collection/Series
    "addons" endpoints (collections.py/franchises.py) so all three expose identically-named
    query params with zero duplicated Query(...) declarations to drift out of sync. Field
    names match game_service.search_local_games'/collection_service.list_collection_addons'
    kwargs exactly, so a call site can just unpack it as **vars(params)."""

    search: str | None = Query(default=None)
    platform_ids: list[int] | None = Query(default=None, alias="platformId")
    platform_exclude: bool = Query(default=False, alias="platformExclude")
    platform_match_all: bool = Query(default=False, alias="platformMatchAll")
    tag_ids: list[int] | None = Query(default=None, alias="tagId")
    tag_exclude: bool = Query(default=False, alias="tagExclude")
    tag_match_all: bool = Query(default=False, alias="tagMatchAll")
    collection_ids: list[int] | None = Query(default=None, alias="collectionId")
    collection_exclude: bool = Query(default=False, alias="collectionExclude")
    collection_match_all: bool = Query(default=False, alias="collectionMatchAll")
    franchise_ids: list[int] | None = Query(default=None, alias="franchiseId")
    franchise_exclude: bool = Query(default=False, alias="franchiseExclude")
    franchise_match_all: bool = Query(default=False, alias="franchiseMatchAll")
    categories: list[GameCategory] | None = Query(default=None, alias="category")
    category_exclude: bool = Query(default=False, alias="categoryExclude")
    formats: list[MediaFormat] | None = Query(default=None, alias="format")
    format_exclude: bool = Query(default=False, alias="formatExclude")
    format_match_all: bool = Query(default=False, alias="formatMatchAll")
    storefronts: list[str] | None = Query(default=None, alias="storefront")
    storefront_exclude: bool = Query(default=False, alias="storefrontExclude")
    storefront_match_all: bool = Query(default=False, alias="storefrontMatchAll")
    # Where a copy was bought and where it's kept (issue #71). Free text, so the values are
    # whatever's in use (GET /api/copy-values). Only owned copies count.
    purchased_from: list[str] | None = Query(default=None, alias="purchasedFrom")
    purchased_from_exclude: bool = Query(default=False, alias="purchasedFromExclude")
    purchased_from_match_all: bool = Query(default=False, alias="purchasedFromMatchAll")
    locations: list[str] | None = Query(default=None, alias="location")
    location_exclude: bool = Query(default=False, alias="locationExclude")
    location_match_all: bool = Query(default=False, alias="locationMatchAll")
    play_statuses: list[PlayStatus] | None = Query(default=None, alias="playStatus")
    play_status_exclude: bool = Query(default=False, alias="playStatusExclude")
    play_status_match_all: bool = Query(default=False, alias="playStatusMatchAll")
    # A plain boolean, unlike every filter above — a copy either is or isn't a Steelbook, so
    # there's no multi-value list and no "Exclude" toggle worth offering for a single flag.
    steelbook_only: bool = Query(default=False, alias="steelbookOnly")
    # What's inside a physical copy's case (code in the box, game-key card, ...). Only
    # physical copies with contents set ever match.
    contents: list[PhysicalContents] | None = Query(default=None, alias="contents")
    contents_exclude: bool = Query(default=False, alias="contentsExclude")
    contents_match_all: bool = Query(default=False, alias="contentsMatchAll")
    # A physical copy's condition. Copies with no condition set never match.
    conditions: list[CopyCondition] | None = Query(default=None, alias="condition")
    condition_exclude: bool = Query(default=False, alias="conditionExclude")
    condition_match_all: bool = Query(default=False, alias="conditionMatchAll")
    # Where an owned copy is: in the collection, loaned, sold, traded or lost.
    whereabouts: list[Whereabouts] | None = Query(default=None, alias="whereabouts")
    whereabouts_exclude: bool = Query(default=False, alias="whereaboutsExclude")
    whereabouts_match_all: bool = Query(default=False, alias="whereaboutsMatchAll")
    sources: list[GameSource] | None = Query(default=None, alias="source")
    source_exclude: bool = Query(default=False, alias="sourceExclude")
    # Screensaver lab: games shown in it or hidden from it (the per-game opt-out). Only the
    # Games list offers it, and only while the lab is on; elsewhere it's never sent.
    screensaver: ScreensaverFilter | None = Query(default=None)
    # Games list only: positive conditions may be met by the game or any of its add-ons
    # (game_repository._GameFilters). Off by default; other lists never send it.
    include_addons: bool = Query(default=False, alias="includeAddons")
    # A Platforms-page card ("<id>" or "<id>:<format>:<storefront>", e.g. PC · Steam), sharing
    # platformExclude/platformMatchAll with platformId — see _platform_scope_clause.
    platform_scopes: list[PlatformScope] | None = Query(default=None, alias="platformScope")
    genre_ids: list[int] | None = Query(default=None, alias="genreId")
    genre_exclude: bool = Query(default=False, alias="genreExclude")
    genre_match_all: bool = Query(default=False, alias="genreMatchAll")
    release_statuses: list[ReleaseStatus] | None = Query(default=None, alias="releaseStatus")
    release_year_from: int | None = Query(default=None, alias="releaseYearFrom", ge=1950, le=2100)
    release_year_to: int | None = Query(default=None, alias="releaseYearTo", ge=1950, le=2100)
    # Single thresholds rather than lists: "at least N players"/"under N hours" is how these
    # get asked, and a game only has one value for each.
    local_players_min: int | None = Query(default=None, alias="localPlayersMin", ge=1, le=16)
    online_multiplayer_only: bool = Query(default=False, alias="onlineMultiplayerOnly")
    coop_only: bool = Query(default=False, alias="coopOnly")
    time_to_beat_min: int | None = Query(default=None, alias="timeToBeatMin", ge=0, le=1000)
    time_to_beat_max: int | None = Query(default=None, alias="timeToBeatMax", ge=1, le=1000)
    rating_min: int | None = Query(default=None, alias="ratingMin", ge=0, le=100)
    sort: GameSortOption = Query(default=GameSortOption.NAME_ASC)
