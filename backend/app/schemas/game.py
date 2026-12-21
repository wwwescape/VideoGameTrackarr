from typing import Any

from pydantic import Field

from app.core.search_keys import alternative_names_from_igdb
from app.models.catalog import CompanyRole, Game, GameCategory, IgdbReleaseRegion
from app.models.library import GameProgress, PlayStatus, Tag
from app.repositories.game_repository import GameWithStatus
from app.schemas.base import CamelModel
from app.schemas.catalog import (
    CatalogRefResponse,
    GameCompanyResponse,
    GameVideoResponse,
    ReleaseDateResponse,
    collection_ref_from_orm,
    franchise_ref_from_orm,
    game_company_from_orm,
    game_video_from_orm,
    genre_ref_from_orm,
    release_date_from_orm,
)
from app.schemas.platform import PlatformResponse
from app.schemas.progress import GameProgressResponse, game_progress_from_orm
from app.schemas.tag import TagResponse, tag_from_orm
from app.services.game_card_service import GameCardExtras


class GameRefResponse(CamelModel):
    id: int
    uuid: str
    slug: str | None
    name: str
    # Tells a link whether it goes to /game/ or /addon/.
    category: GameCategory | None = None


def game_ref_from_orm(game: Game) -> GameRefResponse:
    return GameRefResponse(id=game.id, uuid=game.uuid, slug=game.slug, name=game.name, category=game.category)


class GameSummaryResponse(CamelModel):
    id: int
    uuid: str
    igdb_id: int | None
    name: str
    slug: str | None
    cover_url: str | None
    category: GameCategory | None
    first_release_date: int | None
    # Computed fresh per request (EXISTS/scalar-subquery against library_items and
    # game_progress), never a stored counter — see GameWithStatus and the audit's
    # owned/wishlisted-counter finding.
    owned: bool
    wishlisted: bool
    play_status: PlayStatus | None
    # Your overall rating (1-10 stars), not IGDB's.
    rating: int | None
    is_on_sale: bool
    # True only for a game (or addon) that only exists locally because a Collection/Series
    # "what's missing" resync discovered it, and hasn't been claimed since — see
    # Game.auto_discovered's comment. On the summary (not just the detail response) because
    # GameCard needs it wherever a cover renders: it's what tells apart a discovered-but-
    # unclaimed game (greyscale + "Missing" chip) from a manually-added one that just isn't
    # owned/wishlisted yet (greyscale, no chip) — both look identical via owned/wishlisted
    # alone.
    auto_discovered: bool
    # Left out of the Screensaver lab's carousel: on the summary so the Games list's bulk
    # Hide/Show can count what it would change and undo each game exactly.
    screensaver_excluded: bool
    # Games list with Include add-ons: listed only because one of its add-ons matched the search
    # or filters (the card's "Via add-on" chip). False everywhere else.
    matched_via_addon: bool = False
    # A game's Add-ons / an add-on's Works with: there through a manual link rather than
    # IGDB's own (the "Linked" badge; only these can be unlinked). False everywhere else.
    manual_link: bool = False
    # Same lists: the add-on is marked Included in that game (the box icon); with the game
    # owned, the add-on counts as owned too.
    included: bool = False
    # Same lists: the add-on is a pre-order bonus for that game (the redeem icon); a label only.
    preorder_bonus: bool = False
    # A game's Add-ons: Included only through this pack, itself Included in the game.
    included_via: GameRefResponse | None = None
    steam_store_url: str | None
    xbox_store_url: str | None
    playstation_store_url: str | None
    nintendo_store_url: str | None
    epic_games_store_url: str | None
    gog_store_url: str | None
    # Only filled by the Games list (see game_card_service.get_card_extras); empty/False on
    # every other endpoint that returns summaries.
    library_platforms: list[str] = []
    playable: bool = False
    # Only with a search, on GET /api/games: the alternative name that matched when the game's
    # own name didn't (e.g. "GTA 6" for Grand Theft Auto VI), so the header search can say why
    # the game turned up. None everywhere else.
    matched_alias: str | None = None


class GameAlternativeNameResponse(CamelModel):
    name: str
    # IGDB's label, e.g. "Acronym" or "Japanese title".
    comment: str | None


class GameDetailResponse(GameSummaryResponse):
    summary: str | None
    storyline: str | None
    edition: str | None
    igdb_url: str | None
    steam_app_id: int | None
    parent_game_id: int | None
    parent_game_name: str | None
    parent_game_slug: str | None
    parent_game_uuid: str | None
    display_parent_game_id: int | None
    display_parent_game_name: str | None
    display_parent_game_slug: str | None
    display_parent_game_uuid: str | None
    external_parent_name: str | None
    external_parent_igdb_url: str | None
    # IGDB's members' and critics' ratings (0-100) and how many each is based on — the hero's
    # two rating chips.
    igdb_rating: float | None
    igdb_rating_count: int | None
    igdb_critic_rating: float | None
    igdb_critic_rating_count: int | None
    # Added by hand and later linked to IGDB: offers Change IGDB link and Unlink from IGDB.
    linked_from_custom: bool
    # An add-on Included in games you own (Linked Add-ons lab): what makes it count as owned.
    owned_via: list[GameRefResponse] = []
    # An add-on inside wishlisted packs (and not owned): wishlisted through them.
    wishlisted_via: list[GameRefResponse] = []
    # How it's played, from IGDB (null = IGDB doesn't say), and the local player count set by
    # hand over IGDB's — the game page's Players section.
    local_players: int | None
    local_players_override: int | None
    # IGDB had no count: another source's, and which (pcgamingwiki or steam).
    local_players_fallback: int | None
    local_players_fallback_source: str | None
    online_multiplayer: bool | None
    coop: bool | None
    time_to_beat_main: int | None
    progress: GameProgressResponse
    tags: list[TagResponse]
    genres: list[CatalogRefResponse]
    companies: list[GameCompanyResponse]
    franchises: list[CatalogRefResponse]
    collections: list[CatalogRefResponse]
    platforms: list[PlatformResponse]
    screenshot_urls: list[str]
    artwork_urls: list[str]
    videos: list[GameVideoResponse]
    release_dates: list[ReleaseDateResponse]
    # IGDB's other names for the game, in IGDB's order: the game page's "Also known as".
    alternative_names: list[GameAlternativeNameResponse] = []


def _game_fields(game: Game, status: GameWithStatus) -> dict:
    return {
        "id": game.id,
        "uuid": game.uuid,
        "igdb_id": game.igdb_id,
        "name": game.name,
        "slug": game.slug,
        "cover_url": game.cover_url,
        "category": game.category,
        "first_release_date": game.first_release_date,
        "owned": status.owned,
        "wishlisted": status.wishlisted,
        "play_status": status.play_status,
        "rating": status.rating,
        "auto_discovered": game.auto_discovered,
        "screensaver_excluded": game.screensaver_excluded,
        "matched_via_addon": status.matched_via_addon,
        "manual_link": status.manual_link,
        "included": status.included,
        "preorder_bonus": status.preorder_bonus,
        "included_via": game_ref_from_orm(status.included_via) if status.included_via else None,
        "steam_store_url": game.steam_store_url,
        "xbox_store_url": game.xbox_store_url,
        "playstation_store_url": game.playstation_store_url,
        "nintendo_store_url": game.nintendo_store_url,
        "epic_games_store_url": game.epic_games_store_url,
        "gog_store_url": game.gog_store_url,
    }


def game_summary_from_orm(
    status: GameWithStatus,
    on_sale_game_ids: frozenset[int] = frozenset(),
    extras: GameCardExtras | None = None,
    matched_alias: str | None = None,
) -> GameSummaryResponse:
    return GameSummaryResponse(
        **_game_fields(status.game, status),
        is_on_sale=status.game.id in on_sale_game_ids,
        library_platforms=extras.platforms if extras else [],
        playable=extras.playable if extras else False,
        matched_alias=matched_alias,
    )


def game_detail_from_orm(
    status: GameWithStatus,
    progress: GameProgress | None,
    tags: list[Tag],
    steam_app_id: int | None = None,
    on_sale_game_ids: frozenset[int] = frozenset(),
    owned_via: list[Game] | None = None,
    wishlisted_via: list[Game] | None = None,
    local_player_counts: bool = False,
) -> GameDetailResponse:
    """local_player_counts: whether the Local Player Counts lab is on; while it's off, the counts
    set by hand or filled in aren't sent (IGDB's still are)."""
    game = status.game
    # parent_game_name comes from the `parent_game` relationship, not a plain column, so
    # this can't just be GameDetailResponse.model_validate(game, from_attributes=True).
    return GameDetailResponse(
        **_game_fields(game, status),
        is_on_sale=game.id in on_sale_game_ids,
        summary=game.summary,
        storyline=game.storyline,
        edition=game.edition,
        igdb_url=game.igdb_url,
        steam_app_id=steam_app_id,
        # From the parent itself, so a link to a game that's gone (#90) reads as no parent.
        parent_game_id=game.parent_game.id if game.parent_game else None,
        parent_game_name=game.parent_game.name if game.parent_game else None,
        parent_game_slug=game.parent_game.slug if game.parent_game else None,
        parent_game_uuid=game.parent_game.uuid if game.parent_game else None,
        display_parent_game_id=game.display_parent_game.id if game.display_parent_game else None,
        display_parent_game_name=game.display_parent_game.name if game.display_parent_game else None,
        display_parent_game_slug=game.display_parent_game.slug if game.display_parent_game else None,
        display_parent_game_uuid=game.display_parent_game.uuid if game.display_parent_game else None,
        external_parent_name=game.external_parent_name,
        external_parent_igdb_url=game.external_parent_igdb_url,
        igdb_rating=game.igdb_rating,
        igdb_rating_count=game.igdb_rating_count,
        igdb_critic_rating=game.igdb_critic_rating,
        igdb_critic_rating_count=game.igdb_critic_rating_count,
        linked_from_custom=game.linked_from_custom,
        owned_via=[game_ref_from_orm(other) for other in owned_via or []],
        wishlisted_via=[game_ref_from_orm(other) for other in wishlisted_via or []],
        local_players=game.local_players,
        local_players_override=game.local_players_override if local_player_counts else None,
        local_players_fallback=game.local_players_fallback if local_player_counts else None,
        local_players_fallback_source=game.local_players_fallback_source if local_player_counts else None,
        online_multiplayer=game.online_multiplayer,
        coop=game.coop,
        time_to_beat_main=game.time_to_beat_main,
        progress=game_progress_from_orm(game.id, progress),
        tags=[tag_from_orm(tag) for tag in tags],
        genres=[genre_ref_from_orm(gg.genre) for gg in game.genres],
        companies=[game_company_from_orm(gc) for gc in game.companies],
        franchises=[franchise_ref_from_orm(gf.franchise) for gf in game.franchises],
        collections=[collection_ref_from_orm(gcol.collection) for gcol in game.collections],
        platforms=[PlatformResponse.model_validate(gp.platform) for gp in game.platforms],
        screenshot_urls=[s.url for s in game.screenshots],
        artwork_urls=[a.url for a in game.artworks],
        videos=[game_video_from_orm(v) for v in game.videos],
        release_dates=[release_date_from_orm(rd) for rd in game.release_dates],
        alternative_names=[
            GameAlternativeNameResponse(name=alt.name, comment=alt.comment) for alt in game.alternative_names
        ],
    )


class GameRatingRequest(CamelModel):
    # 1-10 stars; null clears it.
    rating: int | None = Field(default=None, ge=1, le=10)


class GameRatingResponse(CamelModel):
    rating: int | None


class GameLocalPlayersRequest(CamelModel):
    # Players on one console or screen; null goes back to IGDB's count.
    local_players: int | None = Field(default=None, ge=1, le=16)


class GameLocalPlayersResponse(CamelModel):
    local_players_override: int | None


class GameImportRequest(CamelModel):
    igdb_id: int


class IGDBParentGameResponse(CamelModel):
    igdb_id: int
    name: str


class IGDBSearchResultResponse(CamelModel):
    igdb_id: int
    name: str
    slug: str | None
    summary: str | None
    cover_url: str | None
    category: GameCategory | None
    first_release_date: int | None
    parent_game: IGDBParentGameResponse | None = None


class LocalGameRefResponse(CamelModel):
    slug: str | None
    uuid: str
    name: str


class IgdbGamePreviewResponse(CamelModel):
    """A game straight from IGDB, never persisted — backs the Add Game preview page. Uses the
    same field names/shapes as GameDetailResponse for everything GameAboutSection reads, so
    that section renders it unchanged; nested ids are IGDB's (display keys only — nothing
    here exists locally). Fields with no meaning for a not-yet-added game (parent links to
    local games, rating, edition) are always empty."""

    igdb_id: int
    name: str
    slug: str | None
    cover_url: str | None
    category: GameCategory | None
    first_release_date: int | None
    summary: str | None
    storyline: str | None
    igdb_url: str | None
    edition: None = None
    rating: None = None
    owned: bool = False
    wishlisted: bool = False
    is_on_sale: bool = False
    auto_discovered: bool = False
    parent_game_id: None = None
    parent_game_name: None = None
    parent_game_slug: None = None
    parent_game_uuid: None = None
    display_parent_game_id: None = None
    display_parent_game_name: None = None
    display_parent_game_slug: None = None
    display_parent_game_uuid: None = None
    external_parent_name: str | None
    external_parent_igdb_url: str | None
    igdb_rating: float | None = None
    igdb_rating_count: int | None = None
    igdb_critic_rating: float | None = None
    igdb_critic_rating_count: int | None = None
    genres: list[CatalogRefResponse]
    companies: list[GameCompanyResponse]
    franchises: list[CatalogRefResponse]
    collections: list[CatalogRefResponse]
    platforms: list[PlatformResponse]
    screenshot_urls: list[str]
    artwork_urls: list[str]
    videos: list[GameVideoResponse]
    release_dates: list[ReleaseDateResponse]
    alternative_names: list[GameAlternativeNameResponse] = []
    steam_store_url: str | None = None
    xbox_store_url: str | None = None
    playstation_store_url: str | None = None
    nintendo_store_url: str | None = None
    epic_games_store_url: str | None = None
    gog_store_url: str | None = None
    # Set when this IGDB game is already in the local catalog — the page redirects there.
    local_game: LocalGameRefResponse | None = None


_PREVIEW_COMPANY_ROLE_FLAGS = (
    ("developer", CompanyRole.DEVELOPER),
    ("publisher", CompanyRole.PUBLISHER),
    ("porting", CompanyRole.PORTING),
    ("supporting", CompanyRole.SUPPORTING),
)


def _refs(items: list[dict[str, Any]] | None) -> list[CatalogRefResponse]:
    return [
        CatalogRefResponse(id=item["id"], name=item["name"], slug=item.get("slug"))
        for item in items or []
        if item.get("id") is not None and item.get("name")
    ]


def igdb_game_preview_from_payload(
    igdb_game: dict[str, Any],
    category: GameCategory | None,
    store_urls: dict[str, str | None],
    local_game: Game | None,
) -> IgdbGamePreviewResponse:
    companies: dict[tuple[int, CompanyRole], GameCompanyResponse] = {}
    for involved in igdb_game.get("involved_companies") or []:
        company = involved.get("company")
        if not company or company.get("id") is None:
            continue
        for flag, role in _PREVIEW_COMPANY_ROLE_FLAGS:
            if involved.get(flag):
                # Keyed like the import path's set: IGDB can list the same company twice.
                companies[(company["id"], role)] = GameCompanyResponse(
                    id=company["id"],
                    name=company.get("name", ""),
                    slug=company.get("slug"),
                    logo_url=(company.get("logo") or {}).get("url"),
                    role=role,
                )

    parent_ref = igdb_game.get("parent_game")
    external_parent_name = parent_ref.get("name") if isinstance(parent_ref, dict) else None
    external_parent_igdb_url = parent_ref.get("url") if isinstance(parent_ref, dict) else None

    return IgdbGamePreviewResponse(
        igdb_id=igdb_game["id"],
        name=igdb_game.get("name") or f"IGDB #{igdb_game['id']}",
        slug=igdb_game.get("slug"),
        cover_url=igdb_game.get("cover_url"),
        category=category,
        first_release_date=igdb_game.get("first_release_date"),
        summary=igdb_game.get("summary"),
        storyline=igdb_game.get("storyline"),
        igdb_url=igdb_game.get("url"),
        external_parent_name=external_parent_name,
        external_parent_igdb_url=external_parent_igdb_url,
        igdb_rating=igdb_game.get("rating"),
        igdb_rating_count=igdb_game.get("rating_count"),
        igdb_critic_rating=igdb_game.get("aggregated_rating"),
        igdb_critic_rating_count=igdb_game.get("aggregated_rating_count"),
        genres=_refs(igdb_game.get("genres")),
        companies=sorted(companies.values(), key=lambda c: (c.name.lower(), c.role.value)),
        franchises=_refs(igdb_game.get("franchises")),
        collections=_refs(igdb_game.get("collections")),
        platforms=[
            PlatformResponse(
                id=platform["id"],
                igdb_id=platform["id"],
                name=platform["name"],
                slug=platform.get("slug"),
                abbreviation=platform.get("abbreviation"),
            )
            for platform in igdb_game.get("platforms") or []
            if platform.get("id") is not None and platform.get("name")
        ],
        screenshot_urls=[s["url"] for s in igdb_game.get("screenshots") or [] if s.get("url")],
        artwork_urls=[a["url"] for a in igdb_game.get("artworks") or [] if a.get("url")],
        videos=[
            GameVideoResponse(id=v["id"], name=v.get("name"), video_id=v["video_id"])
            for v in igdb_game.get("videos") or []
            if v.get("video_id")
        ],
        release_dates=[
            ReleaseDateResponse(
                id=rd["id"],
                date=rd.get("date"),
                human=rd.get("human"),
                platform_name=(rd.get("platform") or {}).get("name"),
                release_region=IgdbReleaseRegion.from_igdb_value(rd.get("release_region")),
            )
            for rd in igdb_game.get("release_dates") or []
            if rd.get("id") is not None
        ],
        alternative_names=[
            GameAlternativeNameResponse(name=name, comment=comment)
            for name, comment in alternative_names_from_igdb(igdb_game.get("name"), igdb_game.get("alternative_names"))
        ],
        local_game=(
            LocalGameRefResponse(slug=local_game.slug, uuid=local_game.uuid, name=local_game.name)
            if local_game is not None
            else None
        ),
        **store_urls,
    )
