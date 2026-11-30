from collections.abc import Callable

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_session_factory
from app.models.catalog import Game
from app.models.connector import Connector, ConnectorKind
from app.models.labs import LAB_CONNECTORS
from app.repositories import connector_repository
from app.schemas.connector import (
    ConnectorCreateRequest,
    ConnectorDeviceResponse,
    ConnectorEnabledRequest,
    ConnectorGameResponse,
    ConnectorRequest,
    ConnectorResponse,
    ImportGamesRequest,
    PairingInfoResponse,
    SyncResponse,
)
from app.services import connector_service
from app.services.connector_service import ReportedGame
from app.services.labs import require_lab

router = APIRouter(
    prefix="/api/connectors",
    tags=["connectors"],
    dependencies=[Depends(get_current_user), Depends(require_lab(LAB_CONNECTORS))],
)


def _response(db: Session, connector: Connector) -> ConnectorResponse:
    return ConnectorResponse(
        id=connector.id,
        name=connector.name,
        slug=connector.slug,
        kind=connector.kind,
        platform_id=connector.platform_id,
        media_format=connector.media_format,
        digital_storefront=connector.digital_storefront,
        wishlist=connector.wishlist,
        absent_mode=connector.absent_mode,
        last_sync_at=connector.last_sync_at,
        last_sync_result=connector.last_sync_result,
        devices=[ConnectorDeviceResponse.model_validate(device, from_attributes=True) for device in connector.devices],
        enabled=connector.enabled,
        title_list_ready=connector.kind == ConnectorKind.NX_REMOTE_LAUNCHER and connector_service.title_list_ready(),
        present_count=connector_repository.count_games(db, connector.id, present=True),
        absent_count=connector_repository.count_games(db, connector.id, present=False),
    )


def _fields(body: ConnectorRequest) -> dict:
    fields = body.model_dump(exclude={"kind"})
    fields["media_format"] = body.media_format.value if body.media_format else None
    return fields


@router.get("", response_model=list[ConnectorResponse])
def list_connectors(db: Session = Depends(get_db)) -> list[ConnectorResponse]:
    return [_response(db, connector) for connector in connector_service.list_connectors(db)]


@router.post("", response_model=ConnectorResponse, status_code=status.HTTP_201_CREATED)
def create_connector(body: ConnectorCreateRequest, db: Session = Depends(get_db)) -> ConnectorResponse:
    return _response(db, connector_service.create_connector(db, kind=body.kind, **_fields(body)))


@router.put("/{connector_id}", response_model=ConnectorResponse)
def update_connector(connector_id: int, body: ConnectorRequest, db: Session = Depends(get_db)) -> ConnectorResponse:
    return _response(db, connector_service.update_connector(db, connector_id, **_fields(body)))


@router.put("/{connector_id}/enabled", response_model=ConnectorResponse)
def set_connector_enabled(
    connector_id: int, body: ConnectorEnabledRequest, db: Session = Depends(get_db)
) -> ConnectorResponse:
    return _response(db, connector_service.set_enabled(db, connector_id, body.enabled))


@router.delete("/{connector_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_connector(connector_id: int, db: Session = Depends(get_db)) -> Response:
    connector_service.delete_connector(db, connector_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{connector_id}/games", response_model=list[ConnectorGameResponse])
def list_connector_games(connector_id: int, db: Session = Depends(get_db)) -> list[ConnectorGameResponse]:
    """What the connector reported, each with the library game it became (for the Games section
    of its page)."""
    reported = connector_repository.list_games(db, connector_id)
    game_ids = {entry.game_id for entry in reported if entry.game_id is not None}
    games = {game.id: game for game in db.scalars(select(Game).where(Game.id.in_(game_ids)))} if game_ids else {}
    return [
        ConnectorGameResponse(
            external_id=entry.external_id,
            name=entry.name,
            game_id=entry.game_id,
            game_name=games[entry.game_id].name if entry.game_id in games else None,
            game_slug=games[entry.game_id].slug if entry.game_id in games else None,
            game_uuid=games[entry.game_id].uuid if entry.game_id in games else None,
            present=entry.present,
        )
        for entry in reported
    ]


@router.delete("/{connector_id}/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_device(connector_id: int, device_id: int, db: Session = Depends(get_db)) -> Response:
    connector_service.revoke_device(db, connector_id, device_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/pairings/{code}", response_model=PairingInfoResponse)
def get_pairing(code: str, db: Session = Depends(get_db)) -> PairingInfoResponse:
    pairing, connector = connector_service.get_pairing(db, code)
    return PairingInfoResponse(
        code=pairing.code,
        device_name=pairing.device_name,
        connector_id=connector.id,
        connector_name=connector.name,
        expires_at=pairing.expires_at,
    )


@router.post("/pairings/{code}/approve", response_model=ConnectorDeviceResponse)
def approve_pairing(code: str, db: Session = Depends(get_db)) -> ConnectorDeviceResponse:
    return ConnectorDeviceResponse.model_validate(connector_service.approve_pairing(db, code), from_attributes=True)


@router.post("/{connector_id}/import", response_model=SyncResponse)
def import_games(
    connector_id: int,
    body: ImportGamesRequest,
    db: Session = Depends(get_db),
    session_factory: Callable[[], Session] = Depends(get_session_factory),
) -> SyncResponse:
    games = [ReportedGame(external_id=g.id, name=g.name, igdb_id=g.igdb_id, players=g.players) for g in body.games]
    return SyncResponse(**connector_service.import_games(db, connector_id, games, session_factory).as_dict())
