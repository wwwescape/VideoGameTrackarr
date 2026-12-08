"""A physical copy's cover (any physical copy) and the Game Shelf spine cut from it (the
Game Shelf lab's: moving the spine's edges)."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.library import LibraryItem
from app.repositories import itad_repository, platprices_repository
from app.schemas.library import LibraryItemResponse, SpineEdgesRequest, library_item_from_orm
from app.services import copy_spine_service
from app.services.copy_spine_service import SpineScanError
from app.services.labs import LAB_GAME_SHELF, require_lab

router = APIRouter(prefix="/api/library/{item_id}/cover", tags=["library"], dependencies=[Depends(get_current_user)])
spine_router = APIRouter(
    prefix="/api/library/{item_id}/cover",
    tags=["library"],
    dependencies=[Depends(get_current_user), Depends(require_lab(LAB_GAME_SHELF))],
)


def _response(db: Session, item: LibraryItem) -> LibraryItemResponse:
    return library_item_from_orm(
        item, itad_repository.get_cache(db, item.game_id), platprices_repository.get_cache(db, item.game_id)
    )


def _read(file: UploadFile) -> bytes:
    """Refused (413) as soon as it passes the cap, rather than held whole first."""
    raw = file.file.read(copy_spine_service.MAX_UPLOAD_BYTES + 1)
    if len(raw) > copy_spine_service.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="The image is larger than 50 MB")
    return raw


# Sync routes run in the threadpool, so decoding a large scan doesn't block the event loop.
@router.post("", response_model=LibraryItemResponse)
def upload_cover(item_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)) -> LibraryItemResponse:
    raw = _read(file)
    try:
        return _response(db, copy_spine_service.upload_scan(db, item_id, raw))
    except SpineScanError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@spine_router.put("/spine", response_model=LibraryItemResponse)
def set_spine_edges(item_id: int, body: SpineEdgesRequest, db: Session = Depends(get_db)) -> LibraryItemResponse:
    try:
        return _response(db, copy_spine_service.set_edges(db, item_id, body.left, body.right))
    except SpineScanError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("", response_model=LibraryItemResponse)
def remove_cover(item_id: int, db: Session = Depends(get_db)) -> LibraryItemResponse:
    return _response(db, copy_spine_service.remove_scan(db, item_id))
