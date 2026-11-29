from typing import Any

from sqlalchemy.orm import Session

from app.models.catalog import Artwork, CompanyRole, Game, GameCategory, GameVideo, Screenshot
from app.repositories import (
    company_repository,
    game_media_repository,
    game_repository,
    note_repository,
    platform_repository,
    steam_repository,
)
from app.repositories.game_repository import GameWithStatus
from app.services import epic_service, gog_service, upload_service
from app.services.exceptions import ConflictError, NotFoundError
from app.services.game_service import get_game_detail
from app.services.store_urls import store_url_columns

MAX_MEDIA_PER_KIND = 10

# (title, YouTube video id), like IGDB's videos.
VideoInput = tuple[str | None, str]


def _check_media(kind: str, new: list[str], existing: list[str]) -> None:
    """Up to MAX_MEDIA_PER_KIND of each kind, and anything new must be our own upload, never an
    address elsewhere. A game unlinked from IGDB keeps IGDB's images and may have more than
    the limit; it can keep or remove them, just not add more."""
    if len(set(new)) != len(new):
        raise ConflictError(f"The same {kind} is listed twice")
    added = [item for item in new if item not in existing]
    if added and len(new) > MAX_MEDIA_PER_KIND:
        raise ConflictError(f"A custom game can have up to {MAX_MEDIA_PER_KIND} {kind}")
    if kind != "videos":
        for url in added:
            if not upload_service.is_game_media_upload(url):
                raise ConflictError(f"{url!r} isn't an uploaded image")


def _sync_media(
    db: Session,
    game_id: int,
    screenshot_urls: list[str] | None,
    artwork_urls: list[str] | None,
    videos: list[VideoInput] | None,
    existing: tuple[list[Screenshot], list[Artwork], list[GameVideo]] = ([], [], []),
) -> list[str]:
    """Saves whichever lists were given, in that order, and returns the images no longer used
    (to delete once committed). A kept row keeps its igdb_id (an unlinked game's IGDB image)."""
    old_screenshots, old_artworks, old_videos = existing
    removed: list[str] = []
    for kind, urls, rows, sync in (
        ("screenshots", screenshot_urls, old_screenshots, game_media_repository.sync_screenshots),
        ("artworks", artwork_urls, old_artworks, game_media_repository.sync_artworks),
    ):
        if urls is None:
            continue
        igdb_ids = {row.url: row.igdb_id for row in rows}
        _check_media(kind, urls, list(igdb_ids))
        sync(db, game_id, [(igdb_ids.get(url), url) for url in urls])
        removed += [url for url in igdb_ids if url not in urls]
    if videos is not None:
        video_igdb_ids = {row.video_id: row.igdb_id for row in old_videos}
        _check_media("videos", [video_id for _name, video_id in videos], list(video_igdb_ids))
        game_media_repository.sync_videos(
            db, game_id, [(video_igdb_ids.get(video_id), name, video_id) for name, video_id in videos]
        )
    return removed


def create_manual_game(
    db: Session,
    name: str,
    category: GameCategory,
    first_release_date: int | None,
    summary: str | None,
    storyline: str | None,
    edition: str | None,
    cover_url: str | None,
    parent_game_id: int | None = None,
    developed_by: list[str] | None = None,
    published_by: list[str] | None = None,
    platform_names: list[str] | None = None,
    notes: str | None = None,
    store_url: str | None = None,
    steam_app_id: int | None = None,
    gog_product_id: int | None = None,
    epic_catalog_item_id: str | None = None,
    screenshot_urls: list[str] | None = None,
    artwork_urls: list[str] | None = None,
    videos: list[VideoInput] | None = None,
) -> GameWithStatus:
    if parent_game_id is not None and db.get(Game, parent_game_id) is None:
        raise NotFoundError(f"Game {parent_game_id} not found")

    game = game_repository.create_manual_game(
        db,
        name=name,
        category=category,
        first_release_date=first_release_date,
        summary=summary,
        storyline=storyline,
        edition=edition,
        cover_url=cover_url,
        parent_game_id=parent_game_id,
        **store_url_columns(store_url),
    )

    company_roles = [
        (company_repository.get_or_create_by_name(db, company_name).id, CompanyRole.DEVELOPER)
        for company_name in developed_by or []
    ] + [
        (company_repository.get_or_create_by_name(db, company_name).id, CompanyRole.PUBLISHER)
        for company_name in published_by or []
    ]
    if company_roles:
        company_repository.sync_for_game(db, game.id, company_roles)

    platform_ids = [
        platform_repository.get_or_create_by_name(db, platform_name).id for platform_name in platform_names or []
    ]
    if platform_ids:
        platform_repository.sync_for_game(db, game.id, platform_ids)

    if notes:
        note_repository.create_note(db, game.id, notes)

    _sync_media(db, game.id, screenshot_urls, artwork_urls, videos)

    if steam_app_id is not None:
        # Best-effort — links the originating SteamLibraryEntry (from the "Add as custom
        # game" flow on Insights → Steam Sync) so its Steam store page shows on this game's
        # details page. A missing/already-claimed entry is a silent no-op, not a failure —
        # linking is a bonus, not a requirement for the game to be created.
        entry = steam_repository.get_entry(db, steam_app_id)
        if entry is not None:
            steam_repository.set_game_id(db, entry, game.id)

    if gog_product_id is not None:
        # Same best-effort link for GOG Sync's "Add as custom game".
        gog_service.link_custom_game(db, gog_product_id, game.id)

    if epic_catalog_item_id is not None:
        epic_service.link_custom_game(db, epic_catalog_item_id, game.id)

    db.commit()
    return get_game_detail(db, game.id)


def update_manual_game(db: Session, game_id: int, notes: str | None = None, **fields: Any) -> GameWithStatus:
    existing = get_game_detail(db, game_id)
    game = existing.game
    if game.igdb_id is not None:
        raise ConflictError(f"Game {game_id} is linked to IGDB and cannot be edited manually")

    parent_game_id = fields.get("parent_game_id")
    if parent_game_id is not None and db.get(Game, parent_game_id) is None:
        raise NotFoundError(f"Game {parent_game_id} not found")

    if "store_url" in fields:
        fields.update(store_url_columns(fields.pop("store_url")))
    developed_by = fields.pop("developed_by", None)
    published_by = fields.pop("published_by", None)
    platform_names = fields.pop("platform_names", None)
    screenshot_urls = fields.pop("screenshot_urls", None)
    artwork_urls = fields.pop("artwork_urls", None)
    videos = fields.pop("videos", None)

    unused_images = _sync_media(
        db,
        game.id,
        screenshot_urls,
        artwork_urls,
        videos,
        existing=(list(game.screenshots), list(game.artworks), list(game.videos)),
    )
    if "cover_url" in fields and game.cover_url and fields["cover_url"] != game.cover_url:
        unused_images.append(game.cover_url)

    game_repository.update_manual_game(db, game, **fields)

    if developed_by is not None or published_by is not None:
        company_roles = [
            (company_repository.get_or_create_by_name(db, company_name).id, CompanyRole.DEVELOPER)
            for company_name in developed_by or []
        ] + [
            (company_repository.get_or_create_by_name(db, company_name).id, CompanyRole.PUBLISHER)
            for company_name in published_by or []
        ]
        company_repository.sync_for_game(db, game.id, company_roles)

    if platform_names is not None:
        platform_ids = [
            platform_repository.get_or_create_by_name(db, platform_name).id for platform_name in platform_names
        ]
        platform_repository.sync_for_game(db, game.id, platform_ids)

    if notes:
        note_repository.create_note(db, game.id, notes)

    db.commit()
    # Replaced or removed uploads go only once the change is saved.
    for url in unused_images:
        upload_service.delete_if_local_upload(url)
    return get_game_detail(db, game.id)
