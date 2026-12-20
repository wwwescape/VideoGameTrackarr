from datetime import date, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.library import GameProgress, LibraryStatus, PlaySession
from app.models.mixins import as_utc
from app.repositories import game_progress_repository, game_repository, library_item_repository, play_session_repository
from app.services.exceptions import ConflictError, NotFoundError


def get_derived_progress(db: Session, game_id: int) -> GameProgress | None:
    """The single representative row for game-level views (Game Details' summary embed) —
    see game_progress_repository.get_derived_progress for the priority order."""
    return game_progress_repository.get_derived_progress(db, game_id)


def list_progress(db: Session, game_id: int) -> list[GameProgress]:
    _require_game(db, game_id)
    return game_progress_repository.list_progress(db, game_id)


def create_progress(db: Session, game_id: int, platform_id: int, **fields: Any) -> GameProgress:
    _require_game(db, game_id)
    _require_owned_platform(db, game_id, platform_id)
    if game_progress_repository.get_progress(db, game_id, platform_id) is not None:
        raise ConflictError(f"Progress already exists for game {game_id} on platform {platform_id}")

    progress = game_progress_repository.create_progress(db, game_id, platform_id, **fields)
    db.commit()
    db.refresh(progress)
    return progress


def update_progress(db: Session, progress_id: int, **fields: Any) -> GameProgress:
    progress = _require_progress(db, progress_id)
    progress = game_progress_repository.update_progress(db, progress, **fields)
    db.commit()
    db.refresh(progress)
    return progress


def delete_progress(db: Session, progress_id: int) -> None:
    progress = _require_progress(db, progress_id)
    play_session_repository.stop_counting_sessions(db, progress.game_id, progress.platform_id)
    game_progress_repository.delete_progress(db, progress)
    db.commit()


def upsert_progress_for_platform(db: Session, game_id: int, platform_id: int, **fields: Any) -> GameProgress:
    """Steam Sync's entry point — always overwrites that platform's progress outright,
    without the create/duplicate checks the UI's Add flow enforces (see create_progress).
    Steam's total already has every session played there in it, so the platform's logged
    sessions stop counting: deleting one later must not lower Steam's number."""
    _require_game(db, game_id)
    play_session_repository.stop_counting_sessions(db, game_id, platform_id)
    progress = game_progress_repository.upsert_progress(db, game_id, platform_id, **fields)
    db.commit()
    db.refresh(progress)
    return progress


def get_progress_for_platform(db: Session, game_id: int, platform_id: int) -> GameProgress | None:
    return game_progress_repository.get_progress(db, game_id, platform_id)


def list_play_sessions(db: Session, game_id: int) -> list[PlaySession]:
    _require_game(db, game_id)
    return play_session_repository.list_play_sessions(db, game_id)


def create_play_session(
    db: Session, game_id: int, platform_id: int, add_to_playtime: bool = True, **fields: Any
) -> PlaySession:
    _require_game(db, game_id)
    _require_owned_platform(db, game_id, platform_id)
    fields = _with_computed_duration(fields)
    session = play_session_repository.create_play_session(
        db,
        game_id=game_id,
        platform_id=platform_id,
        played_on=_day_played(fields),
        counted_minutes=(fields.get("duration_minutes") or 0) if add_to_playtime else None,
        **fields,
    )
    progress = _progress_for_session(db, session)
    progress.playtime_minutes += session.counted_minutes or 0
    _move_last_played_on(progress, session)
    db.commit()
    db.refresh(session)
    return session


def update_play_session(
    db: Session, session_id: int, add_to_playtime: bool | None = None, **fields: Any
) -> PlaySession:
    session = _require_play_session(db, session_id)
    if fields.get("platform_id") is None:
        fields.pop("platform_id", None)
    elif fields["platform_id"] != session.platform_id:
        _require_owned_platform(db, session.game_id, fields["platform_id"])

    old_platform_id, old_counted, old_day = session.platform_id, session.counted_minutes, _session_day(session)
    fields = _with_computed_duration(fields, session)
    if "started_at" in fields or "ended_at" in fields:
        fields["played_on"] = _day_played(fields, session)
    session = play_session_repository.update_play_session(db, session, **fields)
    counts = old_counted is not None if add_to_playtime is None else add_to_playtime
    session.counted_minutes = (session.duration_minutes or 0) if counts else None

    moved = session.platform_id != old_platform_id
    # Only what changed reaches Progress: correcting a session's notes must not bring back a
    # progress row the user removed.
    if moved or session.counted_minutes != old_counted or _session_day(session) != old_day:
        old_progress = game_progress_repository.get_progress(db, session.game_id, old_platform_id)
        progress = _progress_for_session(db, session)
        if moved:
            if old_progress is not None:
                _take_off_playtime(old_progress, old_counted or 0)
            progress.playtime_minutes += session.counted_minutes or 0
        else:
            # One step, so a playtime the user has lowered by hand isn't cut off at 0 halfway.
            _take_off_playtime(progress, (old_counted or 0) - (session.counted_minutes or 0))
        db.flush()
        if old_progress is not None:
            _move_last_played_back(db, old_progress, old_day)
        _move_last_played_on(progress, session)
    db.commit()
    db.refresh(session)
    return session


def delete_play_session(db: Session, session_id: int) -> None:
    session = _require_play_session(db, session_id)
    progress = game_progress_repository.get_progress(db, session.game_id, session.platform_id)
    counted, day = session.counted_minutes, _session_day(session)
    play_session_repository.delete_play_session(db, session)
    if progress is not None:
        _take_off_playtime(progress, counted or 0)
        _move_last_played_back(db, progress, day)
    db.commit()


def _progress_for_session(db: Session, session: PlaySession) -> GameProgress:
    """The progress row a session feeds, added (status not set) when the platform has none."""
    progress = game_progress_repository.get_progress(db, session.game_id, session.platform_id)
    if progress is None:
        progress = game_progress_repository.create_progress(
            db, session.game_id, session.platform_id, playtime_minutes=0
        )
    return progress


def _take_off_playtime(progress: GameProgress, minutes: int) -> None:
    # Never below 0: the user may have lowered the playtime by hand since the session.
    progress.playtime_minutes = max(0, progress.playtime_minutes - minutes)


def _move_last_played_on(progress: GameProgress, session: PlaySession) -> None:
    """Forward only: logging an old session doesn't make the game look untouched since."""
    day = _session_day(session)
    if progress.last_played_at is None or day > progress.last_played_at:
        progress.last_played_at = day


def _move_last_played_back(db: Session, progress: GameProgress, day: date) -> None:
    """After a session on `day` went or moved: if last played was that day, it becomes the
    latest one still logged. With none left it's cleared, unless there's other playtime, whose
    date isn't known, so it stays."""
    if progress.last_played_at != day:
        return
    sessions = play_session_repository.list_platform_sessions(db, progress.game_id, progress.platform_id)
    if sessions:
        progress.last_played_at = max(_session_day(session) for session in sessions)
    elif progress.playtime_minutes == 0:
        progress.last_played_at = None


def _session_day(session: PlaySession) -> date:
    return session.played_on or (session.ended_at or session.started_at).date()


def _day_played(fields: dict[str, Any], existing: PlaySession | None = None) -> date:
    """The calendar day a session ended (or started, while it has no end), read off the
    request's time before it's stored as UTC."""
    ended_at: datetime | None = fields.get("ended_at", existing.ended_at if existing else None)
    started_at: datetime | None = fields.get("started_at") or (existing.started_at if existing else None)
    return (ended_at or started_at).date()


def _with_computed_duration(fields: dict[str, Any], existing: PlaySession | None = None) -> dict[str, Any]:
    """If both ends of a session are known but duration wasn't given explicitly, derive
    it — saves the common case (logged a start and end time) from also having to do
    the arithmetic by hand."""
    if fields.get("duration_minutes") is not None:
        return fields
    if existing is not None and "started_at" not in fields and "ended_at" not in fields:
        return fields

    started_at = fields.get("started_at", existing.started_at if existing else None)
    ended_at = fields.get("ended_at", existing.ended_at if existing else None)
    if started_at and ended_at:
        # as_utc: a request value may be naive (no offset sent) while the stored one is aware.
        elapsed = as_utc(ended_at) - as_utc(started_at)
        return {**fields, "duration_minutes": max(0, round(elapsed.total_seconds() / 60))}
    if existing is not None and existing.ended_at is not None:
        # The end time was cleared, so the duration worked out from it goes too.
        return {**fields, "duration_minutes": None}
    return fields


def _require_game(db: Session, game_id: int) -> None:
    if game_repository.get_game(db, game_id) is None:
        raise NotFoundError(f"Game {game_id} not found")


def _require_owned_platform(db: Session, game_id: int, platform_id: int) -> None:
    owned_items = library_item_repository.list_library_items(db, game_id, status=LibraryStatus.OWNED)
    if not any(item.platform_id == platform_id for item in owned_items):
        raise ConflictError(f"Game {game_id} is not owned on platform {platform_id}")


def _require_progress(db: Session, progress_id: int) -> GameProgress:
    progress = game_progress_repository.get_progress_by_id(db, progress_id)
    if progress is None:
        raise NotFoundError(f"Progress {progress_id} not found")
    return progress


def _require_play_session(db: Session, session_id: int) -> PlaySession:
    session = play_session_repository.get_play_session(db, session_id)
    if session is None:
        raise NotFoundError(f"Play session {session_id} not found")
    return session
