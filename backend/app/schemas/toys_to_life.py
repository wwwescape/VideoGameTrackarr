from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.catalog import Game
from app.models.library import LibraryStatus
from app.models.toys_to_life import ToysToLifeCopy, ToysToLifeItem, ToysToLifeItemGame, ToysToLifeNote
from app.schemas.base import CamelModel
from app.schemas.tag import TagResponse
from app.services.toys_to_life_image_service import resolve_image_url
from app.services.toys_to_life_lines import ToysToLifeGame, ToysToLifeLine, get_line


class ToysToLifeParentGame(CamelModel):
    """The game a pack works with. `slug`/`uuid` are set only when it's in your library,
    so the "Toy to Life of" chip can link to its game page (and fall back to IGDB otherwise)."""

    name: str
    igdb_id: int
    slug: str | None
    uuid: str | None
    cover_url: str | None


class ToysToLifeLineGame(CamelModel):
    name: str
    # The id packs' gameIgdbId uses (the game's first IGDB id).
    igdb_id: int


class ToysToLifeLineResponse(CamelModel):
    slug: str
    name: str
    # The line's first game; null for amiibo, which has no one game.
    parent_game: ToysToLifeParentGame | None
    # Every game the line's packs work with, for the line page's Game filter: oldest first for
    # a line's own games (one for LEGO Dimensions, three for Disney Infinity), by name for the
    # games amiibo work with.
    games: list[ToysToLifeLineGame]
    pack_count: int
    owned_count: int
    wishlist_count: int


class ToysToLifeItemSummary(CamelModel):
    id: int
    uuid: str
    line: str
    set_number: str
    name: str
    pack_type: str
    franchise: str | None
    # amiibo's series (Super Smash Bros., Animal Crossing, ...).
    series: str | None
    # Skylanders' element (Fire, Water, ..., Kaos) and variant (Legendary, Series 2, ...;
    # null for the standard figure).
    element: str | None
    variant: str | None
    minifigures: str | None
    platform_name: str | None
    platform_igdb_id: int | None
    igdb_id: int | None
    # The game the pack works with (one of its line's games' igdbId); null for amiibo, which
    # work with many (works_with_igdb_ids).
    game_igdb_id: int | None
    # The IGDB ids of every game an amiibo works with, for the Game filter; empty for the
    # other lines.
    works_with_igdb_ids: list[int]
    # The maker's model number on the toy (Disney Infinity's INF-1000001), if known.
    model_number: str | None
    image_url: str | None
    # Like a game: both are true when you own one copy and want another.
    owned: bool
    wishlisted: bool
    rating: int | None


class ToysToLifeGameSection(CamelModel):
    """A line's packs for its game's page (starter kits only for the platforms you own it on)."""

    line: str
    line_name: str
    items: list[ToysToLifeItemSummary]


class ToysToLifeReleaseDate(CamelModel):
    region: Literal["north_america", "europe", "japan", "australia", "worldwide"]
    # ISO date, or just a year when that's all that's known.
    date: str


class ToysToLifeWorksWithGame(CamelModel):
    """A game an amiibo works with on one platform, and what it does there. `slug`/`uuid` are
    set when the game is in your library, so it links to its page (else to IGDB, or nowhere
    when IGDB has no entry for it)."""

    name: str
    igdb_id: int | None
    platform_name: str
    platform_igdb_id: int
    usage: str | None
    slug: str | None
    uuid: str | None


class ToysToLifeWorksWithItem(ToysToLifeItemSummary):
    # What it does in the game (one per platform that says something different).
    usages: list[str]


class ToysToLifeWorksWithSection(CamelModel):
    """A game page's section for a line whose toys each work with many games (amiibo)."""

    line: str
    line_name: str
    items: list[ToysToLifeWorksWithItem]


class ToysToLifeCopyResponse(CamelModel):
    id: int
    status: LibraryStatus
    price: float | None
    notes: str | None


def copy_from_orm(copy: ToysToLifeCopy) -> ToysToLifeCopyResponse:
    return ToysToLifeCopyResponse(id=copy.id, status=copy.status, price=copy.price, notes=copy.notes)


class ToysToLifeItemDetail(ToysToLifeItemSummary):
    # Your copies, owned and wishlisted (the pack's own status follows from them).
    copies: list[ToysToLifeCopyResponse]
    summary: str | None
    igdb_url: str | None
    # The official building instructions, offered as a one-click Manual link.
    manual_url: str | None
    release_dates: list[ToysToLifeReleaseDate]
    line_name: str
    # Null for amiibo, which work with many games (works_with instead).
    parent_game: ToysToLifeParentGame | None
    # The games an amiibo works with, by platform; empty for the other lines.
    works_with: list[ToysToLifeWorksWithGame]
    tags: list[TagResponse]


def parent_game_from(line_game: ToysToLifeGame, game: Game | None) -> ToysToLifeParentGame:
    """`game` is line_game as it's in your library (under any of its IGDB ids), or None."""
    return ToysToLifeParentGame(
        name=game.name if game else line_game.name,
        igdb_id=game.igdb_id if game and game.igdb_id else line_game.igdb_id,
        slug=game.slug if game else None,
        uuid=game.uuid if game else None,
        cover_url=game.cover_url if game else None,
    )


def line_games_from(games: list[tuple[int, str]]) -> list[ToysToLifeLineGame]:
    return [ToysToLifeLineGame(name=name, igdb_id=igdb_id) for igdb_id, name in games]


def _game_igdb_id(item: ToysToLifeItem) -> int | None:
    line = get_line(item.line)
    if line is None:
        return item.game_igdb_id
    game = line.game_for(item.game_igdb_id)
    return game.igdb_id if game else None


def _summary_fields(item: ToysToLifeItem) -> dict:
    return {
        "id": item.id,
        "uuid": item.uuid,
        "line": item.line,
        "set_number": item.set_number,
        "name": item.name,
        "pack_type": item.pack_type,
        "franchise": item.franchise,
        "series": item.series,
        "element": item.element,
        "variant": item.variant,
        "minifigures": item.minifigures,
        "platform_name": item.platform_name,
        "platform_igdb_id": item.platform_igdb_id,
        "igdb_id": item.igdb_id,
        "game_igdb_id": _game_igdb_id(item),
        "works_with_igdb_ids": sorted({link.game_igdb_id for link in item.game_links if link.game_igdb_id}),
        "model_number": item.model_number,
        "image_url": resolve_image_url(item),
        "owned": item.owned,
        "wishlisted": item.wishlisted,
        "rating": item.user_rating,
    }


def item_summary_from_orm(item: ToysToLifeItem) -> ToysToLifeItemSummary:
    return ToysToLifeItemSummary(**_summary_fields(item))


def works_with_item_from_orm(item: ToysToLifeItem, usages: list[str]) -> ToysToLifeWorksWithItem:
    return ToysToLifeWorksWithItem(**_summary_fields(item), usages=usages)


def _works_with_game(link: ToysToLifeItemGame, library: dict[int, Game]) -> ToysToLifeWorksWithGame:
    game = library.get(link.game_igdb_id) if link.game_igdb_id else None
    return ToysToLifeWorksWithGame(
        name=link.game_name,
        igdb_id=link.game_igdb_id,
        platform_name=link.platform_name,
        platform_igdb_id=link.platform_igdb_id,
        usage=link.usage,
        slug=game.slug if game else None,
        uuid=game.uuid if game else None,
    )


def item_detail_from_orm(
    item: ToysToLifeItem,
    line: ToysToLifeLine,
    parent: Game | None,
    tags: list[TagResponse],
    library_games: dict[int, Game] | None = None,
) -> ToysToLifeItemDetail:
    """`library_games` are the games in your library by IGDB id, for an amiibo's Works with
    links (toys_to_life_service.library_games_by_igdb_id)."""
    release_dates = [
        ToysToLifeReleaseDate(region=region, date=value)
        for region, value in (
            ("north_america", item.release_date_na),
            ("europe", item.release_date_eu),
            ("japan", item.release_date_jp),
            ("australia", item.release_date_au),
            ("worldwide", item.release_date_ww),
        )
        if value
    ]
    game = line.game_for(item.game_igdb_id)
    return ToysToLifeItemDetail(
        **_summary_fields(item),
        copies=[copy_from_orm(copy) for copy in item.copies],
        summary=item.summary,
        igdb_url=item.igdb_url,
        manual_url=item.manual_url,
        release_dates=release_dates,
        line_name=line.name,
        parent_game=parent_game_from(game, parent) if game else None,
        works_with=[_works_with_game(link, library_games or {}) for link in item.game_links],
        tags=tags,
    )


class ToysToLifeCopyCreateRequest(CamelModel):
    status: LibraryStatus
    price: float | None = Field(default=None, ge=0)
    notes: str | None = None


class ToysToLifeCopyUpdateRequest(CamelModel):
    """Only the fields sent change (Move to Wishlist sends just the status)."""

    status: LibraryStatus | None = None
    price: float | None = Field(default=None, ge=0)
    notes: str | None = None


class ToysToLifeRatingRequest(CamelModel):
    # 1-10 stars; null clears it.
    rating: int | None = Field(default=None, ge=1, le=10)


class ToysToLifeRatingResponse(CamelModel):
    rating: int | None


class ToysToLifeNoteResponse(CamelModel):
    id: int
    item_id: int
    body: str
    created_at: datetime
    updated_at: datetime


def note_from_orm(note: ToysToLifeNote) -> ToysToLifeNoteResponse:
    return ToysToLifeNoteResponse(
        id=note.id, item_id=note.item_id, body=note.body, created_at=note.created_at, updated_at=note.updated_at
    )


class ToysToLifeNoteCreateRequest(CamelModel):
    body: str = Field(min_length=1)


class ToysToLifeNoteUpdateRequest(CamelModel):
    body: str = Field(min_length=1)
