from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.catalog import Game
from app.models.library import LibraryStatus
from app.models.toys_to_life import ToysToLifeCopy, ToysToLifeItem, ToysToLifeNote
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
    # The line's first game.
    parent_game: ToysToLifeParentGame
    # Every game the line's packs work with, oldest first (one for LEGO Dimensions, three for
    # Disney Infinity), for the line page's Game filter.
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
    minifigures: str | None
    platform_name: str | None
    platform_igdb_id: int | None
    igdb_id: int | None
    # The game the pack works with (one of its line's games' igdbId).
    game_igdb_id: int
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
    region: Literal["north_america", "europe", "worldwide"]
    # ISO date, or just a year when that's all that's known.
    date: str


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
    parent_game: ToysToLifeParentGame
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


def line_games_from(line: ToysToLifeLine) -> list[ToysToLifeLineGame]:
    return [ToysToLifeLineGame(name=game.name, igdb_id=game.igdb_id) for game in line.games]


def _game_igdb_id(item: ToysToLifeItem) -> int:
    line = get_line(item.line)
    return line.game_for(item.game_igdb_id).igdb_id if line else item.game_igdb_id or 0


def _summary_fields(item: ToysToLifeItem) -> dict:
    return {
        "id": item.id,
        "uuid": item.uuid,
        "line": item.line,
        "set_number": item.set_number,
        "name": item.name,
        "pack_type": item.pack_type,
        "franchise": item.franchise,
        "minifigures": item.minifigures,
        "platform_name": item.platform_name,
        "platform_igdb_id": item.platform_igdb_id,
        "igdb_id": item.igdb_id,
        "game_igdb_id": _game_igdb_id(item),
        "model_number": item.model_number,
        "image_url": resolve_image_url(item),
        "owned": item.owned,
        "wishlisted": item.wishlisted,
        "rating": item.user_rating,
    }


def item_summary_from_orm(item: ToysToLifeItem) -> ToysToLifeItemSummary:
    return ToysToLifeItemSummary(**_summary_fields(item))


def item_detail_from_orm(
    item: ToysToLifeItem, line: ToysToLifeLine, parent: Game | None, tags: list[TagResponse]
) -> ToysToLifeItemDetail:
    release_dates = [
        ToysToLifeReleaseDate(region=region, date=value)
        for region, value in (
            ("north_america", item.release_date_na),
            ("europe", item.release_date_eu),
            ("worldwide", item.release_date_ww),
        )
        if value
    ]
    return ToysToLifeItemDetail(
        **_summary_fields(item),
        copies=[copy_from_orm(copy) for copy in item.copies],
        summary=item.summary,
        igdb_url=item.igdb_url,
        manual_url=item.manual_url,
        release_dates=release_dates,
        line_name=line.name,
        parent_game=parent_game_from(line.game_for(item.game_igdb_id), parent),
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
