from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.library import LibraryStatus
from app.repositories import itad_repository, library_item_repository, platprices_repository
from app.schemas.library import (
    CopyValuesResponse,
    LibraryItemCreateRequest,
    LibraryItemResponse,
    LibraryItemUpdateRequest,
    SlipcaseContentsRequest,
    SlipcaseCopyResponse,
    library_item_from_orm,
    slipcase_copy_from_orm,
)
from app.services import gog_service, library_service, slipcase_service
from app.services.labs import LAB_GAME_SHELF, require_lab

router = APIRouter(tags=["library"], dependencies=[Depends(get_current_user)])
_game_shelf_lab = [Depends(require_lab(LAB_GAME_SHELF))]


@router.get("/api/storefronts", response_model=list[str])
def list_storefronts(db: Session = Depends(get_db)) -> list[str]:
    return library_service.list_distinct_storefronts(db)


@router.get("/api/copy-values", response_model=CopyValuesResponse)
def list_copy_values(db: Session = Depends(get_db)) -> CopyValuesResponse:
    """Purchased from and Location values on owned copies: filter options and form suggestions."""
    return CopyValuesResponse(**library_service.list_copy_values(db))


@router.get("/api/games/{game_id}/library", response_model=list[LibraryItemResponse])
def list_library_items(
    game_id: int,
    status_filter: LibraryStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[LibraryItemResponse]:
    items = library_service.list_library_items(db, game_id, status=status_filter)
    itad_cache = itad_repository.get_cache(db, game_id)
    platprices_cache = platprices_repository.get_cache(db, game_id)
    return [library_item_from_orm(item, itad_cache, platprices_cache) for item in items]


@router.post("/api/games/{game_id}/library", response_model=LibraryItemResponse, status_code=status.HTTP_201_CREATED)
def add_library_item(
    game_id: int, body: LibraryItemCreateRequest, db: Session = Depends(get_db)
) -> LibraryItemResponse:
    item = library_service.add_library_item(db, game_id, **body.model_dump())
    itad_cache = itad_repository.get_cache(db, game_id)
    platprices_cache = platprices_repository.get_cache(db, game_id)
    return library_item_from_orm(item, itad_cache, platprices_cache)


@router.get("/api/slipcases", response_model=list[SlipcaseCopyResponse], dependencies=_game_shelf_lab)
def list_slipcases(
    platform_id: int = Query(alias="platformId"), db: Session = Depends(get_db)
) -> list[SlipcaseCopyResponse]:
    """The slipcases a copy on this platform can be kept in."""
    return [slipcase_copy_from_orm(item) for item in slipcase_service.list_slipcases(db, platform_id)]


@router.get("/api/slipcases/copies", response_model=list[SlipcaseCopyResponse], dependencies=_game_shelf_lab)
def list_slipcase_copies(
    platform_id: int = Query(alias="platformId"), db: Session = Depends(get_db)
) -> list[SlipcaseCopyResponse]:
    """The copies that can be kept in a slipcase on this platform."""
    return [slipcase_copy_from_orm(item) for item in slipcase_service.list_copies(db, platform_id)]


@router.put(
    "/api/library/{item_id}/slipcase-contents",
    response_model=list[SlipcaseCopyResponse],
    dependencies=_game_shelf_lab,
)
def set_slipcase_contents(
    item_id: int, body: SlipcaseContentsRequest, db: Session = Depends(get_db)
) -> list[SlipcaseCopyResponse]:
    """Replaces what's in a slipcase with these copies."""
    slipcase = slipcase_service.set_contents(db, item_id, body.copy_ids)
    return [slipcase_copy_from_orm(copy) for copy in slipcase_service.links(db, slipcase).contents]


@router.put("/api/library/{item_id}", response_model=LibraryItemResponse)
def update_library_item(
    item_id: int, body: LibraryItemUpdateRequest, db: Session = Depends(get_db)
) -> LibraryItemResponse:
    item = library_service.update_library_item(db, item_id, **body.model_dump(exclude_unset=True))
    # A GOG copy changed into something else (another store, physical, wishlist) takes its
    # downloaded installers with it once no GOG copy is left.
    gog_service.remove_downloads_without_gog_copy(db, item.game_id)
    itad_cache = itad_repository.get_cache(db, item.game_id)
    platprices_cache = platprices_repository.get_cache(db, item.game_id)
    return library_item_from_orm(item, itad_cache, platprices_cache)


@router.delete("/api/library/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_library_item(item_id: int, db: Session = Depends(get_db)) -> None:
    item = library_item_repository.get_library_item(db, item_id)
    game_id = item.game_id if item else None
    library_service.delete_library_item(db, item_id)
    if game_id is not None:
        gog_service.remove_downloads_without_gog_copy(db, game_id)
