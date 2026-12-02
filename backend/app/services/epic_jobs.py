import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.system import User
from app.repositories import epic_repository, game_repository
from app.services import epic_service, game_service
from app.services.epic_client import EpicNotConnectedError, EpicOwnedGame
from app.services.igdb_client import (
    EPIC_LOOKUP_BATCH_SIZE,
    EPIC_NAME_BATCH_SIZE,
    IGDBClient,
    epic_normalized_title_for_lookup,
    epic_title_for_lookup,
    epic_title_key,
)
from app.services.job_registry import JobDefinition
from app.services.sync_manual_match import find_unique_manual_game

JOB_EPIC_IMPORT = "epic_import"

# Same pacing as the GOG import: only between full IGDB game imports, since the Epic -> IGDB
# lookups themselves are batched.
_PACE_DELAY_SECONDS = 0.5


def run(
    session_factory: Callable[[], Session],
    report_progress: Callable[[int, int], None] | None = None,
) -> dict[str, Any]:
    db = session_factory()
    try:
        return asyncio.run(_import(db, report_progress or (lambda current, total: None)))
    finally:
        db.close()


async def _import(db: Session, report_progress: Callable[[int, int], None]) -> dict[str, Any]:
    """Fetches, caches and IGDB-matches the connected account's Epic games — nothing more.
    Like the GOG import, it never writes library items: adding a game is always the explicit
    Sync on the Epic Store Sync page.

    Entries missing from Epic's response are kept, not pruned: a flaky response must never
    delete the user's ignores and relinks. Only unmatched, non-ignored entries are looked up,
    so a relink or a custom-game link is never overwritten."""
    # VGT has a single admin account (see models.system.User), like the GOG import assumes.
    user = db.scalars(select(User)).first()
    if user is None:
        raise EpicNotConnectedError("Epic isn't connected yet — connect it in Settings → Integrations")

    epic_client = epic_service.client_for_user(user)
    igdb_client = IGDBClient()
    try:
        owned_games = await epic_client.get_owned_games()
        # Saved straight away: the refresh above used up the old token, so a later failure in
        # this run must not leave the account holding a spent one.
        epic_service.save_rotated_token(db, user, epic_client)
        return await _cache_and_match(db, igdb_client, owned_games, report_progress)
    finally:
        await epic_client.aclose()
        await igdb_client.aclose()


async def _cache_and_match(
    db: Session,
    igdb_client: IGDBClient,
    games: list[EpicOwnedGame],
    report_progress: Callable[[int, int], None],
) -> dict[str, Any]:
    """Upserts each game into epic_library_entries, then matches the unmatched, non-ignored
    ones to IGDB in batches, each game by every id IGDB may file it under."""
    succeeded = 0
    failures: list[dict[str, Any]] = []
    to_match: list[EpicOwnedGame] = []
    for game in games:
        try:
            entry = epic_repository.upsert_entry(
                db,
                game.catalog_item_id,
                namespace=game.namespace,
                product_id=game.product_id,
                name=game.name,
                cover_url=game.cover_url,
            )
            # Re-resolve the landing platform from this run's tags: a mobile-only or
            # Mac-only title lands on its platform, a title whose tags now say
            # Windows goes back to the picked/default platform (stored platform
            # cleared), and a run with no usable tags leaves the stored platform
            # alone — a flaky catalog response must not erase a decision.
            platform = epic_service.resolve_tag_platform(db, game.platform_tags)
            if platform is not None:
                epic_repository.set_platform_id(db, entry, platform.id)
            elif epic_service.tags_include_windows(game.platform_tags):
                epic_repository.set_platform_id(db, entry, None)
            db.commit()
            if entry.game_id is None and not entry.dismissed:
                to_match.append(game)
            succeeded += 1
        except Exception as exc:  # noqa: BLE001 - one bad row must not abort the batch
            db.rollback()
            failures.append({"gameId": game.catalog_item_id, "gameName": game.name, "error": str(exc)})

    total = len(games)
    done = total - len(to_match)
    report_progress(done, total)

    # The IGDB lookups for all batches run at once — the IGDB client spaces
    # request starts 0.25s apart itself, so the 4/s tier still holds while
    # responses overlap — and the results are applied in batch order, so
    # progress reporting and row outcomes match the sequential run exactly.
    match_batches = _batches(to_match)
    match_results = await asyncio.gather(
        *(_match_batch(igdb_client, batch) for batch in match_batches),
        return_exceptions=True,
    )
    for batch, match_result in zip(match_batches, match_results, strict=True):
        if isinstance(match_result, Exception):
            # One failed lookup batch must not abort the rest.
            for game in batch:
                succeeded -= 1
                failures.append({"gameId": game.catalog_item_id, "gameName": game.name, "error": str(match_result)})
            done += len(batch)
            report_progress(done, total)
            continue
        igdb_ids = match_result

        for game in batch:
            igdb_id = igdb_ids.get(game.catalog_item_id)
            if igdb_id is not None:
                try:
                    game_id = await _local_game_id(db, igdb_client, igdb_id)
                    entry = epic_repository.get_entry(db, game.catalog_item_id)
                    if entry is not None:
                        epic_repository.set_game_id(db, entry, game_id)
                        db.commit()
                except Exception as exc:  # noqa: BLE001 - one bad import must not abort the batch
                    db.rollback()
                    succeeded -= 1
                    failures.append({"gameId": game.catalog_item_id, "gameName": game.name, "error": str(exc)})
            else:
                # No IGDB match: fall back to a lone hand-added game with the same
                # (normalized) name, if there is one. Best-effort and local-only, so
                # a failure here is never an import failure — the entry just stays
                # unmatched. Only entries that are still unlinked are in to_match,
                # so an existing link (relink, custom-game link) is never touched.
                # Several Epic entries may point at the same manual game (the PC
                # and Android listings of one title), so — unlike the other stores —
                # no already-linked game is excluded here.
                try:
                    manual = find_unique_manual_game(db, game.name)
                    if manual is not None:
                        entry = epic_repository.get_entry(db, game.catalog_item_id)
                        if entry is not None and entry.game_id is None:
                            epic_repository.set_game_id(db, entry, manual.id)
                            db.commit()
                except Exception:  # noqa: BLE001 - see comment above
                    db.rollback()
            done += 1
            report_progress(done, total)

    return {"total": total, "succeeded": succeeded, "failed": len(failures), "failures": failures}


async def _match_batch(igdb_client: IGDBClient, batch: list[EpicOwnedGame]) -> dict[str, int]:
    """Catalog item id -> IGDB game id for the games IGDB knows, in this order, each step only
    for games still unmatched: Epic's ids (in case IGDB has one); the store title among IGDB's
    Epic Games Store entries (IGDB keys those by offer id, which the library doesn't give);
    the title among IGDB's edition records, so Forza Horizon 5 Premium Edition is that
    edition, as VGT keeps it; the title among IGDB's games of their own; and last, the title
    with a safe edition word or the "Sid Meier's" prefix stripped. A stripped match never
    beats an exact one, and every title step takes exactly one game or none."""
    by_uid = await igdb_client.get_igdb_ids_for_epic_uids([uid for game in batch for uid in game.lookup_ids()])
    matched = {
        game.catalog_item_id: igdb_id
        for game in batch
        if (igdb_id := next((by_uid[uid] for uid in game.lookup_ids() if uid in by_uid), None)) is not None
    }
    for lookup, title_fn in (
        (igdb_client.get_igdb_ids_for_epic_names, epic_title_for_lookup),
        (igdb_client.get_igdb_ids_for_edition_names, epic_title_for_lookup),
        (igdb_client.get_igdb_ids_for_game_names, epic_title_for_lookup),
        (igdb_client.get_igdb_ids_for_epic_names, epic_normalized_title_for_lookup),
        (igdb_client.get_igdb_ids_for_game_names, epic_normalized_title_for_lookup),
    ):
        await _match_by_titles(batch, matched, lookup, title_fn)
    return matched


async def _match_by_titles(
    batch: list[EpicOwnedGame],
    matched: dict[str, int],
    lookup: Callable[[list[str]], Awaitable[dict[str, int]]],
    title_fn: Callable[[str], str | None],
) -> None:
    """One title-lookup pass over the games still unmatched: sends each game's title
    (transformed by title_fn — None means the game has no variant to try, so it is
    skipped) in EPIC_NAME_BATCH_SIZE chunks and records any exact-one hit. Mutates
    matched in place."""
    pending = [game for game in batch if game.catalog_item_id not in matched]
    variants = {game.catalog_item_id: variant for game in pending if (variant := title_fn(game.name)) is not None}
    for start in range(0, len(pending), EPIC_NAME_BATCH_SIZE):
        chunk = [game for game in pending[start : start + EPIC_NAME_BATCH_SIZE] if game.catalog_item_id in variants]
        if not chunk:
            continue
        titles = list(dict.fromkeys(variants[game.catalog_item_id] for game in chunk))
        by_name = await lookup(titles)
        for game in chunk:
            igdb_id = by_name.get(epic_title_key(variants[game.catalog_item_id]))
            if igdb_id is not None:
                matched[game.catalog_item_id] = igdb_id


def _batches(games: list[EpicOwnedGame]) -> list[list[EpicOwnedGame]]:
    """Games grouped so no lookup sends more than EPIC_LOOKUP_BATCH_SIZE ids."""
    batches: list[list[EpicOwnedGame]] = []
    current: list[EpicOwnedGame] = []
    size = 0
    for game in games:
        ids = len(game.lookup_ids())
        if current and size + ids > EPIC_LOOKUP_BATCH_SIZE:
            batches.append(current)
            current, size = [], 0
        current.append(game)
        size += ids
    if current:
        batches.append(current)
    return batches


async def _local_game_id(db: Session, igdb_client: IGDBClient, igdb_id: int) -> int:
    """The local game for an IGDB id, importing it first when VGT doesn't have it yet. Only a
    real import is paced."""
    game = game_repository.get_game_by_igdb_id(db, igdb_id)
    if game is None:
        await asyncio.sleep(_PACE_DELAY_SECONDS)
        game = (await game_service.import_game_from_igdb(db, igdb_client, igdb_id)).game
    return game.id


DEFINITION_EPIC_IMPORT = JobDefinition(id=JOB_EPIC_IMPORT, run=run)
