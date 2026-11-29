"""The Connectors lab: nothing of it runs or answers while it's off."""

import pytest

from app.models.connector import Connector, ConnectorKind
from app.models.labs import LAB_CONNECTORS
from app.services import connector_service, labs, nintendo_titledb_jobs


@pytest.fixture()
def titledb_fetches(monkeypatch):
    """Title list downloads asked for, recorded rather than run: they'd fetch ~180 MB."""
    fetched: list[bool] = []
    monkeypatch.setattr(nintendo_titledb_jobs, "fetch_index_if_missing", lambda session_factory: fetched.append(True))
    return fetched


def test_the_connector_routes_404_while_the_lab_is_off(auth_client):
    assert auth_client.get("/api/connectors").status_code == 404
    assert auth_client.post("/api/connectors", json={"name": "Deck", "slug": "deck"}).status_code == 404
    assert auth_client.get("/api/connectors/pairings/ABCD-EF23").status_code == 404


def test_the_device_api_404s_while_the_lab_is_off(client, db_session):
    db_session.add(Connector(name="Deck", slug="deck", kind=ConnectorKind.CUSTOM))
    db_session.commit()

    assert client.post("/api/connect/deck/pair", json={"deviceName": "Deck"}).status_code == 404
    assert client.post("/api/connect/deck/sync", json={"games": []}).status_code == 404


def test_the_nintendo_title_list_job_is_not_there_while_the_lab_is_off(auth_client):
    assert "nintendo_titledb" not in {job["id"] for job in auth_client.get("/api/jobs").json()}
    assert auth_client.get("/api/jobs/nintendo_titledb/status").status_code == 404
    assert auth_client.post("/api/jobs/nintendo_titledb/run").status_code == 404


def test_with_the_lab_on_the_title_list_job_is_on_the_connectors_page_not_the_jobs_list(
    auth_client, connectors_lab
):
    assert "nintendo_titledb" not in {job["id"] for job in auth_client.get("/api/jobs").json()}
    assert auth_client.get("/api/jobs/nintendo_titledb/status").status_code == 200
    assert auth_client.get("/api/connectors").status_code == 200


def test_turning_the_lab_on_creates_the_switch_connector_and_fetches_the_title_list(
    auth_client, db_session, titledb_fetches
):
    assert db_session.query(Connector).count() == 0

    response = auth_client.put(f"/api/labs/{LAB_CONNECTORS}", json={"enabled": True})

    assert response.json() == {"id": LAB_CONNECTORS, "enabled": True}
    db_session.expire_all()
    [builtin] = db_session.query(Connector).all()
    assert builtin.kind == ConnectorKind.NX_REMOTE_LAUNCHER
    assert titledb_fetches == [True]
    assert [connector["slug"] for connector in auth_client.get("/api/connectors").json()] == ["switch"]


def test_turning_the_lab_off_keeps_the_connectors_and_starts_nothing(auth_client, db_session, titledb_fetches):
    auth_client.put(f"/api/labs/{LAB_CONNECTORS}", json={"enabled": True})
    titledb_fetches.clear()

    auth_client.put(f"/api/labs/{LAB_CONNECTORS}", json={"enabled": False})

    assert titledb_fetches == []
    assert db_session.query(Connector).count() == 1
    assert auth_client.get("/api/connectors").status_code == 404


def test_turning_another_lab_on_does_not_touch_connectors(auth_client, db_session, titledb_fetches):
    auth_client.put("/api/labs/screensaver", json={"enabled": True})

    assert db_session.query(Connector).count() == 0
    assert titledb_fetches == []


def test_start_lab_is_safe_to_run_at_every_startup(db_session, titledb_fetches):
    labs.set_enabled(db_session, LAB_CONNECTORS, True)

    connector_service.start_lab(db_session, lambda: db_session)
    connector_service.start_lab(db_session, lambda: db_session)

    assert db_session.query(Connector).filter_by(kind=ConnectorKind.NX_REMOTE_LAUNCHER).count() == 1
    assert titledb_fetches == [True, True]
