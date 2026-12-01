"""Name fallback for sync-entry matching: link a store entry to a manually-added game.

Every store import first tries its IGDB mapping (store id -> IGDB id -> catalog game).
When that fails, the entry would sit at "No catalog match" forever — even when the user
already added the game by hand, because a hand-added game has no IGDB id to match on.

This module is the fallback Epic's sync import uses (see epic_jobs). It matches by name only,
using the same normalization library search already uses (app/core/search_keys.py):
punctuation, spacing, case and accents are ignored, so "Pokémon: Let's Go!" matches a
hand-added "Pokemon Lets Go".

The match rule, deliberately conservative — a wrong auto-link is worse than no link,
and the user can always relink by hand:
- Candidate games are those with no IGDB link (igdb_id IS NULL): hand-added games, and
  games whose IGDB link was removed (unlink_igdb keeps the name and alternative names).
- A candidate matches when its name — or one of its alternative names, which an
  unlinked ex-IGDB game keeps — has exactly the entry name's search key. Substring
  matches do NOT count: a "Hades" entry must not auto-link a lone "Hades II" game.
- Exactly one candidate must match. Zero, or two or more (e.g. two hand-added games
  with the same normalized name), means no link — the entry stays no_match.
- Games in exclude_game_ids are not candidates: callers pass the game ids already
  linked by another entry of the same store, so the fallback can never create the
  duplicate link relink_entry refuses with a ConflictError. (Cross-store links are
  fine — the same game owned on Steam and GOG is two entries pointing at one game —
  so the exclusion is per store, supplied by the caller. Epic passes no exclusion:
  several Epic entries may point at one game — the per-platform listings of a
  single title — so its fallback links a second entry to an already-linked game.)
"""

from collections.abc import Collection

from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from app.core.search_keys import search_key
from app.models.catalog import Game, GameAlternativeName


def find_unique_manual_game(
    db: Session, name: str | None, *, exclude_game_ids: Collection[int] = ()
) -> Game | None:
    """The single igdb-less game whose (normalized) name matches `name`, or None.

    Returns None when the name normalizes to nothing, when no igdb-less game matches,
    when more than one matches, or when the only match is excluded. Never raises for
    a bad name — a no-match is the caller's ordinary "stays unmatched" path."""
    key = search_key(name)
    if not key:
        return None
    alternative_matches = exists().where(
        GameAlternativeName.game_id == Game.id, GameAlternativeName.search_key == key
    )
    stmt = select(Game).where(
        Game.igdb_id.is_(None),
        or_(Game.search_key == key, alternative_matches),
    )
    if exclude_game_ids:
        stmt = stmt.where(Game.id.not_in(exclude_game_ids))
    games = list(db.scalars(stmt))
    if len(games) != 1:
        return None
    return games[0]
