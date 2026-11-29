from collections.abc import Callable

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_session_factory
from app.models.labs import LAB_CONNECTORS
from app.schemas.labs import LabResponse, LabUpdateRequest
from app.services import connector_service, labs

router = APIRouter(tags=["labs"], dependencies=[Depends(get_current_user)])


@router.get("/api/labs", response_model=list[LabResponse])
def list_labs(db: Session = Depends(get_db)) -> list[LabResponse]:
    return [LabResponse(id=lab.id, enabled=enabled) for lab, enabled in labs.list_labs(db)]


@router.put("/api/labs/{lab_id}", response_model=LabResponse)
def update_lab(
    lab_id: str,
    body: LabUpdateRequest,
    db: Session = Depends(get_db),
    session_factory: Callable[[], Session] = Depends(get_session_factory),
) -> LabResponse:
    labs.set_enabled(db, lab_id, body.enabled)
    if lab_id == LAB_CONNECTORS and body.enabled:
        connector_service.start_lab(db, session_factory)
    return LabResponse(id=lab_id, enabled=labs.is_enabled(db, lab_id))
