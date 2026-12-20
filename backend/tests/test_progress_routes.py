from datetime import UTC, date, datetime

from app.models.library import GameProgress, LibraryItem, LibraryStatus, PlaySession
from app.services import backup_service


def _own_platform(db_session, game_id: int, platform_id: int) -> None:
    db_session.add(LibraryItem(game_id=game_id, platform_id=platform_id, status=LibraryStatus.OWNED))
    db_session.commit()


def test_list_progress_requires_auth(client, seed_game):
    response = client.get(f"/api/games/{seed_game.id}/progress")

    assert response.status_code == 401


def test_list_progress_empty_when_no_rows_exist(auth_client, seed_game):
    response = auth_client.get(f"/api/games/{seed_game.id}/progress")

    assert response.status_code == 200
    assert response.json() == []


def test_list_progress_404_for_missing_game(auth_client):
    response = auth_client.get("/api/games/999999/progress")

    assert response.status_code == 404


def test_create_progress_requires_owned_platform(auth_client, seed_game, seed_platform):
    response = auth_client.post(
        f"/api/games/{seed_game.id}/progress", json={"platformId": seed_platform.id, "playStatus": "playing"}
    )

    assert response.status_code == 409


def test_create_progress_on_an_owned_platform(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)

    response = auth_client.post(
        f"/api/games/{seed_game.id}/progress",
        json={"platformId": seed_platform.id, "playStatus": "playing"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["platformId"] == seed_platform.id
    assert body["playStatus"] == "playing"
    # Your rating is per game now (PUT /api/games/{id}/rating), not per platform.
    assert "rating" not in body
    assert db_session.query(GameProgress).filter_by(game_id=seed_game.id).count() == 1


def test_create_progress_rejects_a_second_row_for_the_same_platform(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    auth_client.post(f"/api/games/{seed_game.id}/progress", json={"platformId": seed_platform.id})

    response = auth_client.post(f"/api/games/{seed_game.id}/progress", json={"platformId": seed_platform.id})

    assert response.status_code == 409


def test_update_progress_partial_update_does_not_clobber_other_fields(
    auth_client, db_session, seed_game, seed_platform
):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    create_response = auth_client.post(
        f"/api/games/{seed_game.id}/progress",
        json={"platformId": seed_platform.id, "playStatus": "playing", "review": "Loving it"},
    )
    progress_id = create_response.json()["id"]

    response = auth_client.put(f"/api/progress/{progress_id}", json={"playtimeMinutes": 120})

    assert response.status_code == 200
    body = response.json()
    assert body["playStatus"] == "playing"
    assert body["review"] == "Loving it"
    assert body["playtimeMinutes"] == 120


def test_set_rating_sets_and_clears_your_rating(auth_client, db_session, seed_game):
    response = auth_client.put(f"/api/games/{seed_game.id}/rating", json={"rating": 8})

    assert response.status_code == 200
    assert response.json() == {"rating": 8}
    db_session.refresh(seed_game)
    assert seed_game.user_rating == 8

    response = auth_client.put(f"/api/games/{seed_game.id}/rating", json={"rating": None})

    assert response.json() == {"rating": None}
    db_session.refresh(seed_game)
    assert seed_game.user_rating is None


def test_set_rating_rejects_out_of_range_and_unknown_games(auth_client, seed_game):
    for rating in (0, 11, 7.5):
        assert auth_client.put(f"/api/games/{seed_game.id}/rating", json={"rating": rating}).status_code == 422
    assert auth_client.put("/api/games/999999/rating", json={"rating": 5}).status_code == 404


def test_update_progress_404_for_missing_row(auth_client):
    response = auth_client.put("/api/progress/999999", json={"playtimeMinutes": 5})

    assert response.status_code == 404


def test_delete_progress(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    create_response = auth_client.post(f"/api/games/{seed_game.id}/progress", json={"platformId": seed_platform.id})
    progress_id = create_response.json()["id"]

    response = auth_client.delete(f"/api/progress/{progress_id}")

    assert response.status_code == 204
    assert auth_client.get(f"/api/games/{seed_game.id}/progress").json() == []


def test_delete_progress_404_for_missing_row(auth_client):
    response = auth_client.delete("/api/progress/999999")

    assert response.status_code == 404


def test_game_summary_and_detail_expose_derived_play_status_and_rating(
    auth_client, db_session, seed_game, seed_platform
):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    auth_client.post(
        f"/api/games/{seed_game.id}/progress",
        json={"platformId": seed_platform.id, "playStatus": "completed"},
    )
    auth_client.put(f"/api/games/{seed_game.id}/rating", json={"rating": 9})

    list_response = auth_client.get("/api/games")
    detail_response = auth_client.get(f"/api/games/{seed_game.slug}")

    assert list_response.json()[0]["playStatus"] == "completed"
    assert list_response.json()[0]["rating"] == 9
    assert detail_response.json()["progress"]["playStatus"] == "completed"


def test_derived_status_prioritizes_playing_over_backlog_across_platforms(
    auth_client, db_session, seed_game, seed_platform, seed_pc_platform
):
    # A game backlogged on PC but actively being played on PS5 should read as "playing"
    # everywhere a single game-level status is shown (list, card, dashboard) — not whichever
    # platform happens to sort first.
    _own_platform(db_session, seed_game.id, seed_platform.id)
    _own_platform(db_session, seed_game.id, seed_pc_platform.id)
    auth_client.post(
        f"/api/games/{seed_game.id}/progress",
        json={"platformId": seed_pc_platform.id, "playStatus": "backlog"},
    )
    auth_client.post(
        f"/api/games/{seed_game.id}/progress",
        json={"platformId": seed_platform.id, "playStatus": "playing"},
    )

    list_response = auth_client.get("/api/games")
    detail_response = auth_client.get(f"/api/games/{seed_game.slug}")

    assert list_response.json()[0]["playStatus"] == "playing"
    assert detail_response.json()["progress"]["playStatus"] == "playing"


def test_play_sessions_requires_auth(client, seed_game):
    response = client.get(f"/api/games/{seed_game.id}/play-sessions")

    assert response.status_code == 401


def test_create_play_session_requires_owned_platform(auth_client, seed_game, seed_platform):
    response = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-01-01T10:00:00Z"},
    )

    assert response.status_code == 409


def test_create_play_session_computes_duration_from_start_and_end(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)

    response = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-01-01T10:00:00Z", "endedAt": "2026-01-01T11:30:00Z"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["durationMinutes"] == 90
    assert body["platformId"] == seed_platform.id


def test_create_play_session_respects_explicit_duration(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)

    response = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={
            "platformId": seed_platform.id,
            "startedAt": "2026-01-01T10:00:00Z",
            "endedAt": "2026-01-01T11:30:00Z",
            "durationMinutes": 45,
        },
    )

    assert response.json()["durationMinutes"] == 45


def test_create_play_session_404_for_missing_game(auth_client, seed_platform):
    response = auth_client.post(
        "/api/games/999999/play-sessions", json={"platformId": seed_platform.id, "startedAt": "2026-01-01T10:00:00Z"}
    )

    assert response.status_code == 404


def test_multiple_play_sessions_allowed_on_the_same_platform(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)

    first = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-01-01T10:00:00Z"},
    )
    second = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-01-02T10:00:00Z"},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert db_session.query(PlaySession).filter_by(game_id=seed_game.id).count() == 2


def test_list_play_sessions_orders_newest_first(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-01-01T10:00:00Z"},
    )
    auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-02-01T10:00:00Z"},
    )

    response = auth_client.get(f"/api/games/{seed_game.id}/play-sessions")

    assert response.status_code == 200
    started = [row["startedAt"] for row in response.json()]
    assert started == sorted(started, reverse=True)


def test_update_play_session(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    create_response = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-01-01T10:00:00Z"},
    )
    session_id = create_response.json()["id"]

    response = auth_client.put(f"/api/play-sessions/{session_id}", json={"notes": "Got past the first boss"})

    assert response.status_code == 200
    assert response.json()["notes"] == "Got past the first boss"


def test_update_play_session_404_for_missing_session(auth_client):
    response = auth_client.put("/api/play-sessions/999999", json={"notes": "x"})

    assert response.status_code == 404


def test_delete_play_session(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    create_response = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-01-01T10:00:00Z"},
    )
    session_id = create_response.json()["id"]

    response = auth_client.delete(f"/api/play-sessions/{session_id}")

    assert response.status_code == 204
    assert auth_client.get(f"/api/games/{seed_game.id}/play-sessions").json() == []


def test_delete_play_session_404_for_missing_session(auth_client):
    response = auth_client.delete("/api/play-sessions/999999")

    assert response.status_code == 404


def test_play_session_times_round_trip_as_utc_instants(auth_client, db_session, seed_game, seed_platform):
    # Regression for issue #23: SQLite drops the offset, so times used to come back naive
    # and browsers showed them shifted by the viewer's UTC offset.
    _own_platform(db_session, seed_game.id, seed_platform.id)

    create_response = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-09-28T12:00:00+02:00"},
    )

    assert create_response.status_code == 201
    assert create_response.json()["startedAt"] == "2026-09-28T10:00:00Z"
    [listed] = auth_client.get(f"/api/games/{seed_game.id}/play-sessions").json()
    assert listed["startedAt"] == "2026-09-28T10:00:00Z"


def test_update_play_session_with_only_an_end_time_computes_duration(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    create_response = auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={"platformId": seed_platform.id, "startedAt": "2026-01-01T10:00:00Z"},
    )
    session_id = create_response.json()["id"]

    aware = auth_client.put(f"/api/play-sessions/{session_id}", json={"endedAt": "2026-01-01T12:45:00+01:00"})
    naive = auth_client.put(f"/api/play-sessions/{session_id}", json={"endedAt": "2026-01-01T12:00:00"})

    assert aware.status_code == 200
    assert aware.json()["durationMinutes"] == 105
    assert naive.status_code == 200
    assert naive.json()["durationMinutes"] == 120


# --- play sessions feed Progress (issue #86) -----------------------------------------------


def _log(auth_client, game, platform, day="2026-01-10", minutes=60, **extra) -> dict:
    """Logs a session from 10:00 UTC on `day`; minutes=None leaves it without an end."""
    body = {"platformId": platform.id, "startedAt": f"{day}T10:00:00+00:00", **extra}
    if minutes is not None:
        body["endedAt"] = f"{day}T{10 + minutes // 60:02d}:{minutes % 60:02d}:00+00:00"
    response = auth_client.post(f"/api/games/{game.id}/play-sessions", json=body)
    assert response.status_code == 201
    return response.json()


def _progress(auth_client, game) -> dict[int, dict]:
    rows = auth_client.get(f"/api/games/{game.id}/progress").json()
    return {row["platformId"]: row for row in rows}


def test_logging_a_session_adds_progress_for_its_platform(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)

    session = _log(auth_client, seed_game, seed_platform, minutes=90)

    assert session["addToPlaytime"] is True
    row = _progress(auth_client, seed_game)[seed_platform.id]
    assert (row["playtimeMinutes"], row["lastPlayedAt"]) == (90, "2026-01-10")
    # What you'd call the game is yours to say.
    assert row["playStatus"] == "none"


def test_a_session_adds_to_existing_progress_and_moves_last_played_forward_only(
    auth_client, db_session, seed_game, seed_platform
):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    auth_client.post(
        f"/api/games/{seed_game.id}/progress",
        json={
            "platformId": seed_platform.id,
            "playStatus": "playing",
            "playtimeMinutes": 100,
            "lastPlayedAt": "2026-01-05",
        },
    )

    _log(auth_client, seed_game, seed_platform, day="2026-01-10", minutes=60)
    _log(auth_client, seed_game, seed_platform, day="2025-12-01", minutes=30)

    row = _progress(auth_client, seed_game)[seed_platform.id]
    assert (row["playtimeMinutes"], row["lastPlayedAt"], row["playStatus"]) == (190, "2026-01-10", "playing")


def test_last_played_is_the_day_where_the_player_is(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)

    # 01:00 on the 11th in India is still the 10th in UTC.
    auth_client.post(
        f"/api/games/{seed_game.id}/play-sessions",
        json={
            "platformId": seed_platform.id,
            "startedAt": "2026-01-10T23:30:00+05:30",
            "endedAt": "2026-01-11T01:00:00+05:30",
        },
    )

    assert _progress(auth_client, seed_game)[seed_platform.id]["lastPlayedAt"] == "2026-01-11"


def test_a_session_without_an_end_counts_once_it_gets_one(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    session = _log(auth_client, seed_game, seed_platform, minutes=None)
    assert _progress(auth_client, seed_game)[seed_platform.id]["playtimeMinutes"] == 0

    auth_client.put(f"/api/play-sessions/{session['id']}", json={"endedAt": "2026-01-10T10:45:00+00:00"})

    assert _progress(auth_client, seed_game)[seed_platform.id]["playtimeMinutes"] == 45


def test_editing_a_session_applies_only_the_difference(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    session = _log(auth_client, seed_game, seed_platform, minutes=60)
    progress_id = _progress(auth_client, seed_game)[seed_platform.id]["id"]
    # Lowered by hand below what the session added: the correction still applies in full.
    auth_client.put(f"/api/progress/{progress_id}", json={"playtimeMinutes": 30})

    auth_client.put(f"/api/play-sessions/{session['id']}", json={"endedAt": "2026-01-10T11:30:00+00:00"})

    assert _progress(auth_client, seed_game)[seed_platform.id]["playtimeMinutes"] == 60


def test_clearing_a_sessions_end_clears_its_duration(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    session = _log(auth_client, seed_game, seed_platform, minutes=60)

    response = auth_client.put(f"/api/play-sessions/{session['id']}", json={"endedAt": None})

    assert response.json()["durationMinutes"] is None
    assert response.json()["addToPlaytime"] is True
    assert _progress(auth_client, seed_game)[seed_platform.id]["playtimeMinutes"] == 0


def test_moving_a_session_to_another_platform_moves_its_time(
    auth_client, db_session, seed_game, seed_platform, seed_pc_platform
):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    session = _log(auth_client, seed_game, seed_platform, minutes=60)
    url = f"/api/play-sessions/{session['id']}"
    assert auth_client.put(url, json={"platformId": seed_pc_platform.id}).status_code == 409
    _own_platform(db_session, seed_game.id, seed_pc_platform.id)

    response = auth_client.put(url, json={"platformId": seed_pc_platform.id})

    assert response.json()["platformId"] == seed_pc_platform.id
    rows = _progress(auth_client, seed_game)
    assert (rows[seed_platform.id]["playtimeMinutes"], rows[seed_platform.id]["lastPlayedAt"]) == (0, None)
    assert (rows[seed_pc_platform.id]["playtimeMinutes"], rows[seed_pc_platform.id]["lastPlayedAt"]) == (
        60,
        "2026-01-10",
    )


def test_correcting_a_sessions_date_corrects_last_played(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    session = _log(auth_client, seed_game, seed_platform, day="2027-01-10", minutes=60)

    auth_client.put(
        f"/api/play-sessions/{session['id']}",
        json={"startedAt": "2026-01-10T10:00:00+00:00", "endedAt": "2026-01-10T11:00:00+00:00"},
    )

    row = _progress(auth_client, seed_game)[seed_platform.id]
    assert (row["playtimeMinutes"], row["lastPlayedAt"]) == (60, "2026-01-10")


def test_deleting_sessions_takes_their_time_back(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    first = _log(auth_client, seed_game, seed_platform, day="2026-01-10", minutes=60)
    second = _log(auth_client, seed_game, seed_platform, day="2026-01-12", minutes=30)

    auth_client.delete(f"/api/play-sessions/{second['id']}")
    row = _progress(auth_client, seed_game)[seed_platform.id]
    assert (row["playtimeMinutes"], row["lastPlayedAt"]) == (60, "2026-01-10")

    auth_client.delete(f"/api/play-sessions/{first['id']}")
    row = _progress(auth_client, seed_game)[seed_platform.id]
    assert (row["playtimeMinutes"], row["lastPlayedAt"]) == (0, None)


def test_a_session_can_be_left_out_of_the_playtime_and_added_later(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    session = _log(auth_client, seed_game, seed_platform, minutes=60, addToPlaytime=False)
    row = _progress(auth_client, seed_game)[seed_platform.id]
    assert (row["playtimeMinutes"], row["lastPlayedAt"]) == (0, "2026-01-10")

    auth_client.put(f"/api/play-sessions/{session['id']}", json={"addToPlaytime": True})
    assert _progress(auth_client, seed_game)[seed_platform.id]["playtimeMinutes"] == 60

    auth_client.put(f"/api/play-sessions/{session['id']}", json={"addToPlaytime": False})
    assert _progress(auth_client, seed_game)[seed_platform.id]["playtimeMinutes"] == 0


def test_sessions_from_before_this_never_lower_the_playtime(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    old = PlaySession(
        game_id=seed_game.id,
        platform_id=seed_platform.id,
        started_at=datetime(2026, 1, 1, 10, tzinfo=UTC),
        ended_at=datetime(2026, 1, 1, 11, tzinfo=UTC),
        duration_minutes=60,
    )
    db_session.add_all([old, GameProgress(game_id=seed_game.id, platform_id=seed_platform.id, playtime_minutes=200)])
    db_session.commit()

    edited = auth_client.put(f"/api/play-sessions/{old.id}", json={"endedAt": "2026-01-01T12:00:00+00:00"})
    assert edited.json()["addToPlaytime"] is False
    auth_client.delete(f"/api/play-sessions/{old.id}")

    assert _progress(auth_client, seed_game)[seed_platform.id]["playtimeMinutes"] == 200


def test_removed_progress_stays_removed_when_only_notes_change(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    session = _log(auth_client, seed_game, seed_platform, minutes=60)
    auth_client.delete(f"/api/progress/{_progress(auth_client, seed_game)[seed_platform.id]['id']}")

    response = auth_client.put(f"/api/play-sessions/{session['id']}", json={"notes": "Finale"})

    assert response.json()["addToPlaytime"] is False
    assert response.json()["durationMinutes"] == 60
    assert _progress(auth_client, seed_game) == {}


def test_a_backup_keeps_what_a_session_added(auth_client, db_session, seed_game, seed_platform):
    _own_platform(db_session, seed_game.id, seed_platform.id)
    session = _log(auth_client, seed_game, seed_platform, minutes=60)

    payload = backup_service.build_backup_payload(db_session)
    backup_service.restore_backup(db_session, payload)
    db_session.commit()
    db_session.expire_all()

    restored = db_session.get(PlaySession, session["id"])
    assert (restored.counted_minutes, restored.played_on) == (60, date(2026, 1, 10))
