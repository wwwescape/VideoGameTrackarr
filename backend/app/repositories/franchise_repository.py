from sqlalchemy import case, delete, func, select
from sqlalchemy.orm import Session

from app.models.catalog import Franchise, Game, GameCategory, GameFranchise
from app.models.library import CopyCondition, MediaFormat, PhysicalContents, PlayStatus, Whereabouts
from app.repositories import toys_to_life_repository
from app.repositories.game_repository import (
    GameSortOption,
    GameSource,
    GameWithStatus,
    ReleaseStatus,
    ScreensaverFilter,
    _apply_optional_game_filters,
    _is_browsable_game,
    _owned_exists,
    _play_status_subquery,
    _row_to_game_with_status,
    _wishlisted_exists,
)


def get_or_create_by_igdb(db: Session, igdb_id: int, name: str, slug: str | None) -> Franchise:
    franchise = db.scalars(select(Franchise).where(Franchise.igdb_id == igdb_id)).first()
    if franchise is None:
        franchise = Franchise(igdb_id=igdb_id, name=name, slug=slug)
        db.add(franchise)
        db.flush()
        return franchise

    franchise.name = name
    franchise.slug = slug
    db.flush()
    return franchise


def sync_for_game(db: Session, game_id: int, franchise_ids: list[int]) -> None:
    db.execute(delete(GameFranchise).where(GameFranchise.game_id == game_id))
    for franchise_id in franchise_ids:
        db.add(GameFranchise(game_id=game_id, franchise_id=franchise_id))
    db.flush()


def get_by_id(db: Session, franchise_id: int) -> Franchise | None:
    return db.get(Franchise, franchise_id)


def get_by_slug(db: Session, slug: str) -> Franchise | None:
    return db.scalars(select(Franchise).where(Franchise.slug == slug)).first()


def list_franchises_with_counts(db: Session) -> list[tuple[Franchise, int, int]]:
    """Every franchise with at least one locally-known, browsable (non-addon) game — same
    _is_browsable_game/parent_game_id filter as list_games_for_franchise below, so this count
    always matches what the franchise's own Details page actually shows; a franchise whose
    only locally-known members are addons is excluded entirely rather than showing a non-zero
    count that leads to an empty Details page."""
    stmt = (
        select(
            Franchise,
            func.count(func.distinct(GameFranchise.game_id)),
            # How many of those you own (any copy), for the index's Complete / Missing filter.
            func.count(func.distinct(case((_owned_exists(Game.id), Game.id)))),
        )
        .join(GameFranchise, GameFranchise.franchise_id == Franchise.id)
        .join(Game, Game.id == GameFranchise.game_id)
        .where(Game.parent_game_id.is_(None), _is_browsable_game(Game.category))
        .group_by(Franchise.id)
        .order_by(Franchise.name)
    )
    return [(franchise, count, owned) for franchise, count, owned in db.execute(stmt)]


def list_games_for_franchise(db: Session, franchise_id: int) -> list[GameWithStatus]:
    """Only games already locally known, and only browsable (non-addon) ones — a franchise
    can have dozens of entries on IGDB, most of which this app has never heard of unless the
    user imported them. Same parent_game_id/category filter as
    game_repository.list_top_level_games, so a DLC/expansion/pack that happens to share this
    franchise with its parent game doesn't clutter the franchise's game grid; it's still
    reachable via its parent's own Addons tab. Computes owned/wishlisted/play_status/rating
    in the same query, same pattern as list_top_level_games, rather than returning bare Game
    rows a caller would have to re-enrich."""
    stmt = (
        select(
            Game,
            _owned_exists(Game.id),
            _wishlisted_exists(Game.id),
            _play_status_subquery(Game.id),
            Game.user_rating,
        )
        .join(GameFranchise, GameFranchise.game_id == Game.id)
        .where(
            GameFranchise.franchise_id == franchise_id,
            Game.parent_game_id.is_(None),
            _is_browsable_game(Game.category),
        )
        .order_by(Game.name)
    )
    return [_row_to_game_with_status(row) for row in db.execute(stmt)]


def list_addons_for_franchise(
    db: Session,
    franchise_id: int,
    *,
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
    sources: list[GameSource] | None = None,
    source_exclude: bool = False,
    screensaver: ScreensaverFilter | None = None,
    include_addons: bool = False,
    platform_scopes: list[str] | None = None,
    genre_ids: list[int] | None = None,
    genre_exclude: bool = False,
    genre_match_all: bool = False,
    release_statuses: list[ReleaseStatus] | None = None,
    release_year_from: int | None = None,
    release_year_to: int | None = None,
    local_players_min: int | None = None,
    online_multiplayer_only: bool = False,
    coop_only: bool = False,
    time_to_beat_min: int | None = None,
    time_to_beat_max: int | None = None,
    rating_min: int | None = None,
    sort: GameSortOption = GameSortOption.NAME_ASC,
) -> list[GameWithStatus]:
    """Addons of this franchise's top-level games — see
    collection_repository.list_addons_for_collection's docstring, same reasoning applies here
    (parent_game_id alone is enough, an addon is never itself a GameFranchise row), including
    the optional filter set mirroring list_top_level_games via the same shared helper."""
    parent_ids = (
        select(Game.id)
        .join(GameFranchise, GameFranchise.game_id == Game.id)
        .where(
            GameFranchise.franchise_id == franchise_id,
            Game.parent_game_id.is_(None),
            _is_browsable_game(Game.category),
        )
    )
    stmt = (
        select(
            Game,
            _owned_exists(Game.id),
            _wishlisted_exists(Game.id),
            _play_status_subquery(Game.id),
            Game.user_rating,
        )
        # Toys-to-Life packs are toys with their own pages, not add-ons (see is_toy_pack).
        .where(Game.parent_game_id.in_(parent_ids), ~toys_to_life_repository.is_toy_pack(Game.igdb_id))
    )
    stmt = _apply_optional_game_filters(
        stmt,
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
    )
    return [_row_to_game_with_status(row) for row in db.execute(stmt)]
