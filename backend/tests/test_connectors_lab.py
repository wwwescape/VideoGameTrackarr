"""The Connectors lab: nothing of it runs or answers while it's off, nothing runs on its own while
it's on, and a connector can be switched off."""

import pytest

from app.models.connector import Connector, ConnectorDevice, ConnectorGame, ConnectorKind
from app.models.labs import LAB_CONNECTORS
from app.services import connector_service, job_registry, labs, nintendo_titledb, nintendo_titledb_jobs
from app.services.connector_service import ReportedGame, hash_token


@pytest.fixture()
def started_jobs(monkeypatch):
    """Jobs started, recorded rather than run (the title list job would download ~180 MB)."""
    started: list[str] = []
    monkeypatch.setattr(job_registry, "trigger_run", lambda job_id, *args, **kwargs: started.append(job_id))
    return started


def _switch(db_session, enabled=True) -> Connector:
    connector_service.ensure_builtin_connectors(db_session)
    switch = db_session.query(Connector).filter_by(kind=ConnectorKind.NX_REMOTE_LAUNCHER).one()
    switch.enabled = enabled
    db_session.commit()
    return switch


def _custom(db_session, enabled=True) -> Connector:
    connector = Connector(name="Deck", slug="deck", kind=ConnectorKind.CUSTOM, enabled=enabled)
    db_session.add(connector)
    db_session.commit()
    return connector


# --- the lab off -------------------------------------------------------------------------


def test_the_connector_routes_404_while_the_lab_is_off(auth_client):
    assert auth_client.get("/api/connectors").status_code == 404
    assert auth_client.post("/api/connectors", json={"name": "Deck", "slug": "deck"}).status_code == 404
    assert auth_client.get("/api/connectors/pairings/ABCD-EF23").status_code == 404


def test_the_device_api_404s_while_the_lab_is_off(client, db_session):
    _custom(db_session)

    assert client.post("/api/connect/deck/pair", json={"deviceName": "Deck"}).status_code == 404
    assert client.post("/api/connect/deck/sync", json={"games": []}).status_code == 404


def test_the_nintendo_title_list_job_is_not_there_while_the_lab_is_off(auth_client, db_session):
    _switch(db_session)

    assert "nintendo_titledb" not in {job["id"] for job in auth_client.get("/api/jobs").json()}
    assert auth_client.get("/api/jobs/nintendo_titledb/status").status_code == 404
    assert auth_client.post("/api/jobs/nintendo_titledb/run").status_code == 404


# --- the lab on: nothing runs on its own -------------------------------------------------


def test_turning_the_lab_on_creates_the_switch_connector_and_starts_nothing(auth_client, db_session, started_jobs):
    response = auth_client.put(f"/api/labs/{LAB_CONNECTORS}", json={"enabled": True})

    assert response.json() == {"id": LAB_CONNECTORS, "enabled": True}
    db_session.expire_all()
    [builtin] = db_session.query(Connector).all()
    # Like every connector, it starts off: you turn on the ones you use.
    assert (builtin.kind, builtin.enabled) == (ConnectorKind.NX_REMOTE_LAUNCHER, False)
    assert started_jobs == []
    [listed] = auth_client.get("/api/connectors").json()
    assert (listed["slug"], listed["enabled"], listed["titleListReady"]) == ("switch", False, False)


def test_start_lab_is_safe_to_run_at_every_startup_and_starts_nothing(db_session, started_jobs):
    labs.set_enabled(db_session, LAB_CONNECTORS, True)

    connector_service.start_lab(db_session)
    connector_service.start_lab(db_session)

    assert db_session.query(Connector).filter_by(kind=ConnectorKind.NX_REMOTE_LAUNCHER).count() == 1
    assert started_jobs == []


def test_turning_the_lab_off_keeps_the_connectors(auth_client, db_session, started_jobs):
    auth_client.put(f"/api/labs/{LAB_CONNECTORS}", json={"enabled": True})

    auth_client.put(f"/api/labs/{LAB_CONNECTORS}", json={"enabled": False})

    assert db_session.query(Connector).count() == 1
    assert auth_client.get("/api/connectors").status_code == 404
    assert started_jobs == []


def test_turning_another_lab_on_does_not_touch_connectors(auth_client, db_session, started_jobs):
    auth_client.put("/api/labs/screensaver", json={"enabled": True})

    assert db_session.query(Connector).count() == 0
    assert started_jobs == []


def test_the_title_list_job_is_only_there_while_an_enabled_switch_connector_is(auth_client, db_session, connectors_lab):
    assert auth_client.get("/api/jobs/nintendo_titledb/status").status_code == 404

    switch = _switch(db_session)
    assert auth_client.get("/api/jobs/nintendo_titledb/status").status_code == 200
    # Its own page holds it, not Settings -> Jobs.
    assert "nintendo_titledb" not in {job["id"] for job in auth_client.get("/api/jobs").json()}

    auth_client.put(f"/api/connectors/{switch.id}/enabled", json={"enabled": False})
    assert auth_client.get("/api/jobs/nintendo_titledb/status").status_code == 404
    with pytest.raises(job_registry.JobLabOffError):
        job_registry.trigger_run(nintendo_titledb_jobs.JOB_NINTENDO_TITLEDB, lambda: db_session)


def test_the_switch_connector_says_when_its_title_list_is_ready(auth_client, db_session, connectors_lab, monkeypatch):
    _switch(db_session)
    monkeypatch.setattr(nintendo_titledb, "load_index", lambda: {"01004EA00DF70000": {"name": "PICO PARK"}})

    [listed] = auth_client.get("/api/connectors").json()

    assert listed["titleListReady"] is True


def test_the_title_list_job_reports_the_usual_result_shape(db_session, monkeypatch):
    async def fake_refresh():
        return 41000

    monkeypatch.setattr(nintendo_titledb_jobs.nintendo_titledb, "refresh_index", fake_refresh)

    result = nintendo_titledb_jobs.run(lambda: db_session)

    # The job card reads total/succeeded/failed/failures; anything else used to crash the page.
    assert result == {"total": 41000, "succeeded": 41000, "failed": 0, "failures": []}


# --- a connector switched off ------------------------------------------------------------


def test_a_disabled_connector_is_off_for_devices_and_imports_but_keeps_everything(
    auth_client, client, db_session, connectors_lab
):
    connector = _custom(db_session)
    db_session.add(ConnectorDevice(connector_id=connector.id, name="Deck", token_hash=hash_token("tok")))
    db_session.commit()
    connector_service.sync(db_session, connector, [ReportedGame(external_id="hades", name="Hades")], complete=True)
    pairing = client.post("/api/connect/deck/pair", json={"deviceName": "Deck 2"}).json()

    response = auth_client.put(f"/api/connectors/{connector.id}/enabled", json={"enabled": False})

    assert response.json()["enabled"] is False
    auth = {"Authorization": "Bearer tok"}
    assert client.post("/api/connect/deck/pair", json={"deviceName": "Deck 3"}).status_code == 404
    assert client.post("/api/connect/deck/sync", json={"games": []}, headers=auth).status_code == 404
    assert client.post("/api/connect/deck/pair/poll", json={"pollToken": pairing["pollToken"]}).status_code == 404
    assert auth_client.post(f"/api/connectors/pairings/{pairing['code']}/approve").status_code == 409
    db_session.expire_all()
    assert db_session.query(ConnectorDevice).count() == 1
    assert db_session.query(ConnectorGame).count() == 1

    auth_client.put(f"/api/connectors/{connector.id}/enabled", json={"enabled": True})
    synced = client.post(
        "/api/connect/deck/sync", json={"games": [{"id": "hades", "name": "Hades"}]}, headers=auth
    ).json()
    assert synced == {"added": 0, "existing": 1, "absent": 0, "unknown": []}


def test_a_disabled_csv_connector_refuses_an_import(auth_client, db_session, connectors_lab):
    connector = Connector(name="Battle.net", slug="battlenet", kind=ConnectorKind.CSV, enabled=False)
    db_session.add(connector)
    db_session.commit()

    response = auth_client.post(
        f"/api/connectors/{connector.id}/import", json={"games": [{"id": "d4", "name": "Diablo IV"}]}
    )

    assert response.status_code == 409


def test_the_built_in_connector_can_be_disabled_but_never_deleted(auth_client, db_session, connectors_lab):
    switch = _switch(db_session)

    assert auth_client.put(f"/api/connectors/{switch.id}/enabled", json={"enabled": False}).status_code == 200
    assert auth_client.delete(f"/api/connectors/{switch.id}").status_code == 409


def test_a_new_connector_starts_off(auth_client, client, connectors_lab):
    created = auth_client.post("/api/connectors", json={"name": "Deck", "slug": "deck"}).json()

    assert created["enabled"] is False
    assert client.post("/api/connect/deck/pair", json={"deviceName": "Deck"}).status_code == 404
