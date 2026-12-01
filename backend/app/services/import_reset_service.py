"""Epic import reset: wipe the Epic sync-entry cache so the next import
starts from scratch and re-fetches everything. Only the EpicLibraryEntry rows
are deleted — the user's library games (Game / LibraryItem rows) are never
touched."""

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.epic import EpicLibraryEntry


def reset_epic_import(db: Session) -> dict[str, int]:
    """Delete all Epic library entries. Returns {"cleared": <count>}."""
    result = db.execute(delete(EpicLibraryEntry))
    db.commit()
    return {"cleared": result.rowcount}
