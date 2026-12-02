import pytest

from app.models.catalog import Game, GameCategory
from app.models.epic import EpicLibraryEntry
from app.models.library import LibraryItem
from app.models.system import User
from app.services import epic_jobs, game_service
from app.services.epic_client import EpicAuthError, EpicClient, EpicNotConnectedError, EpicOwnedGame
from app.services.igdb_client import IGDBClient


async def fake_edition_lookup(self, titles):
    """No IGDB edition record matches unless a test says so."""
    return {}


def _connect(db_session, test_user, token="refresh-1"):
    test_user.epic_refresh_token = token
    db_session.commit()


def _seed_game(db_session, igdb_id: int, name: str) -> Game:
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _owned(item_id: str, name: str, namespace: str | None = None, product_id: str | None = None) -> EpicOwnedGame:
    return EpicOwnedGame(
        catalog_item_id=item_id,
        namespace=namespace or f"ns-{item_id}",
        product_id=product_id,
        name=name,
        cover_url=f"https://cdn.epic.test/{item_id}.jpg",
    )


def _fake_library(monkeypatch, games, rotated_token="refresh-2"):
    async def fake_get_owned_games(self):
        self._refresh_token = rotated_token
        return games

    monkeypatch.setattr(EpicClient, "get_owned_games", fake_get_owned_games)


def _fake_igdb(
    monkeypatch, mapping, calls=None, by_title=None, title_calls=None, by_game_table=None, game_table_calls=None
):
    async def fake_lookup(self, uids):
        if calls is not None:
            calls.append(list(uids))
        return {uid: mapping[uid] for uid in uids if uid in mapping}

    # Keyed like the real one, by epic_title_key; nothing matches by title unless given.
    async def fake_title_lookup(self, titles):
        if title_calls is not None:
            title_calls.append(list(titles))
        return {key: igdb_id for key, igdb_id in (by_title or {}).items()}

    # Keyed like the real games-table leg, by epic_title_key.
    async def fake_game_table_lookup(self, titles):
        if game_table_calls is not None:
            game_table_calls.append(list(titles))
        return {key: igdb_id for key, igdb_id in (by_game_table or {}).items()}

    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_uids", fake_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_names", fake_title_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_game_names", fake_game_table_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_edition_names", fake_edition_lookup)


@pytest.fixture(autouse=True)
def _no_pacing(monkeypatch):
    monkeypatch.setattr(epic_jobs, "_PACE_DELAY_SECONDS", 0)


def test_run_requires_a_connected_account(db_session, test_user):
    with pytest.raises(EpicNotConnectedError):
        epic_jobs.run(lambda: db_session)


def test_run_caches_matches_existing_games_and_never_adds_library_items(db_session, test_user, monkeypatch):
    game_id = _seed_game(db_session, igdb_id=103329, name="Control").id
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("item-1", "Control"), _owned("item-2", "Obscure Thing")])
    _fake_igdb(monkeypatch, {"item-1": 103329})

    result = epic_jobs.run(lambda: db_session)

    assert result == {"total": 2, "succeeded": 2, "failed": 0, "failures": []}
    entries = {entry.epic_catalog_item_id: entry for entry in db_session.query(EpicLibraryEntry).all()}
    assert entries["item-1"].game_id == game_id
    assert entries["item-2"].game_id is None
    assert entries["item-2"].epic_cover_url == "https://cdn.epic.test/item-2.jpg"
    assert db_session.query(LibraryItem).count() == 0


def test_a_game_igdb_files_under_its_namespace_or_product_id_still_matches(db_session, test_user, monkeypatch):
    by_namespace = _seed_game(db_session, igdb_id=1, name="By Namespace").id
    by_product = _seed_game(db_session, igdb_id=2, name="By Product").id
    _connect(db_session, test_user)
    _fake_library(
        monkeypatch,
        [_owned("a", "By Namespace", namespace="ns-hex"), _owned("b", "By Product", product_id="prod-hex")],
    )
    calls: list[list[str]] = []
    _fake_igdb(monkeypatch, {"ns-hex": 1, "prod-hex": 2}, calls)

    epic_jobs.run(lambda: db_session)

    entries = {entry.epic_catalog_item_id: entry.game_id for entry in db_session.query(EpicLibraryEntry).all()}
    assert entries == {"a": by_namespace, "b": by_product}
    assert calls == [["a", "ns-hex", "b", "ns-b", "prod-hex"]]


def test_games_igdb_has_under_their_store_title_match_by_it(db_session, test_user, monkeypatch):
    deathloop = _seed_game(db_session, igdb_id=113598, name="Deathloop").id
    dishonored = _seed_game(db_session, igdb_id=37030, name="Dishonored: Death of the Outsider").id
    _connect(db_session, test_user)
    _fake_library(
        monkeypatch,
        [_owned("a", "DEATHLOOP"), _owned("b", "Dishonored®: Death of the Outsider™"), _owned("c", "Unknown")],
    )
    title_calls: list[list[str]] = []
    _fake_igdb(
        monkeypatch,
        {},
        by_title={"deathloop": 113598, "dishonored: death of the outsider": 37030},
        title_calls=title_calls,
    )

    epic_jobs.run(lambda: db_session)

    entries = {entry.epic_catalog_item_id: entry.game_id for entry in db_session.query(EpicLibraryEntry).all()}
    assert entries == {"a": deathloop, "b": dishonored, "c": None}
    # Sent to IGDB without the trademark signs its Epic entries leave out.
    assert title_calls == [["DEATHLOOP", "Dishonored: Death of the Outsider", "Unknown"]]


def test_a_game_matched_by_id_is_not_looked_up_by_title(db_session, test_user, monkeypatch):
    _seed_game(db_session, igdb_id=1, name="By Id")
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "By Id"), _owned("b", "By Title")])
    title_calls: list[list[str]] = []
    _fake_igdb(monkeypatch, {"a": 1}, title_calls=title_calls)

    epic_jobs.run(lambda: db_session)

    assert title_calls == [["By Title"]]


def test_run_saves_the_rotated_refresh_token(db_session, test_user, monkeypatch):
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [], rotated_token="refresh-2")
    _fake_igdb(monkeypatch, {})

    epic_jobs.run(lambda: db_session)

    assert db_session.query(User).first().epic_refresh_token == "refresh-2"


def test_an_expired_sign_in_fails_the_run(db_session, test_user, monkeypatch):
    _connect(db_session, test_user)

    async def expired(self):
        raise EpicAuthError("Epic's sign-in has expired")

    monkeypatch.setattr(EpicClient, "get_owned_games", expired)

    with pytest.raises(EpicAuthError):
        epic_jobs.run(lambda: db_session)


def test_ignored_and_already_matched_entries_are_not_looked_up_again(db_session, test_user, monkeypatch):
    game = _seed_game(db_session, igdb_id=1, name="Relinked")
    game_id = game.id
    db_session.add_all(
        [
            EpicLibraryEntry(epic_catalog_item_id="a", epic_namespace="ns-a", epic_name="Relinked", game_id=game.id),
            EpicLibraryEntry(epic_catalog_item_id="b", epic_namespace="ns-b", epic_name="Ignored", dismissed=True),
        ]
    )
    db_session.commit()
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "Relinked"), _owned("b", "Ignored")])
    calls: list[list[str]] = []
    _fake_igdb(monkeypatch, {"a": 999}, calls)

    epic_jobs.run(lambda: db_session)

    assert calls == []
    assert db_session.query(EpicLibraryEntry).filter_by(epic_catalog_item_id="a").one().game_id == game_id


def test_a_match_igdb_has_but_vgt_doesnt_is_imported(db_session, test_user, monkeypatch):
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "New To VGT")])
    _fake_igdb(monkeypatch, {"a": 555})
    imported: list[int] = []

    async def fake_import(db, igdb_client, igdb_id):
        imported.append(igdb_id)
        game = _seed_game(db, igdb_id=igdb_id, name="New To VGT")
        return type("GameWithStatus", (), {"game": game})()

    monkeypatch.setattr(game_service, "import_game_from_igdb", fake_import)

    epic_jobs.run(lambda: db_session)

    assert imported == [555]
    assert db_session.query(EpicLibraryEntry).one().game_id is not None


def test_lookups_are_batched_by_id_count(monkeypatch):
    monkeypatch.setattr(epic_jobs, "EPIC_LOOKUP_BATCH_SIZE", 4)
    games = [_owned(str(index), f"Game {index}") for index in range(5)]

    batches = epic_jobs._batches(games)

    # Two ids each (catalog item id and namespace), so two games per batch of four.
    assert [len(batch) for batch in batches] == [2, 2, 1]


def test_a_failed_lookup_batch_does_not_abort_the_other_batches(db_session, test_user, monkeypatch):
    # The lookup batches run concurrently, so a failure in one must still be
    # contained to that batch — the others match and link as before.
    monkeypatch.setattr(epic_jobs, "EPIC_LOOKUP_BATCH_SIZE", 4)
    _connect(db_session, test_user)
    _seed_game(db_session, igdb_id=1, name="A")
    _seed_game(db_session, igdb_id=2, name="B")
    _fake_library(monkeypatch, [_owned("a", "A"), _owned("b", "B"), _owned("c", "C"), _owned("d", "D")])

    async def fake_lookup(self, uids):
        if any(uid in ("c", "ns-c", "d", "ns-d") for uid in uids):
            raise RuntimeError("IGDB is down")
        return {uid: igdb_id for uid, igdb_id in (("a", 1), ("ns-a", 1), ("b", 2), ("ns-b", 2)) if uid in uids}

    async def fake_title_lookup(self, titles):
        return {}

    async def fake_game_table_lookup(self, titles):
        return {}

    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_uids", fake_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_names", fake_title_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_game_names", fake_game_table_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_edition_names", fake_edition_lookup)

    result = epic_jobs.run(lambda: db_session)

    assert result["total"] == 4
    assert result["succeeded"] == 2
    assert result["failed"] == 2
    assert {failure["gameId"] for failure in result["failures"]} == {"c", "d"}
    assert db_session.query(EpicLibraryEntry).filter(EpicLibraryEntry.game_id.isnot(None)).count() == 2


def test_games_table_leg_links_an_entry_the_source_26_leg_missed(db_session, test_user, monkeypatch):
    game_id = _seed_game(db_session, igdb_id=777, name="Some Game").id
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "Some Game")])
    title_calls: list[list[str]] = []
    game_table_calls: list[list[str]] = []
    _fake_igdb(
        monkeypatch,
        {},
        by_title={},
        title_calls=title_calls,
        by_game_table={"some game": 777},
        game_table_calls=game_table_calls,
    )

    epic_jobs.run(lambda: db_session)

    assert db_session.query(EpicLibraryEntry).one().game_id == game_id
    # The source-26 leg tried the raw title first and missed; the games-table leg
    # then tried the same raw title and hit.
    assert title_calls == [["Some Game"]]
    assert game_table_calls == [["Some Game"]]


def test_source_26_match_wins_and_the_games_table_leg_never_runs_for_it(db_session, test_user, monkeypatch):
    game_id = _seed_game(db_session, igdb_id=113598, name="Deathloop").id
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "Deathloop")])
    game_table_calls: list[list[str]] = []
    _fake_igdb(
        monkeypatch,
        {},
        by_title={"deathloop": 113598},
        by_game_table={"deathloop": 999},
        game_table_calls=game_table_calls,
    )

    epic_jobs.run(lambda: db_session)

    assert db_session.query(EpicLibraryEntry).one().game_id == game_id
    assert game_table_calls == []


def test_normalized_source_26_variant_matches_when_the_raw_title_does_not(db_session, test_user, monkeypatch):
    game_id = _seed_game(db_session, igdb_id=100, name="Civilization VI").id
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "Sid Meier's Civilization VI")])
    title_calls: list[list[str]] = []
    game_table_calls: list[list[str]] = []
    _fake_igdb(
        monkeypatch,
        {},
        by_title={"civilization vi": 100},
        title_calls=title_calls,
        by_game_table={},
        game_table_calls=game_table_calls,
    )

    epic_jobs.run(lambda: db_session)

    assert db_session.query(EpicLibraryEntry).one().game_id == game_id
    # Every exact step runs before any stripping: the games list is asked for the raw title
    # (nothing), then the stripped title matches among IGDB's Epic entries, so the games list
    # is never asked for it.
    assert title_calls == [["Sid Meier's Civilization VI"], ["Civilization VI"]]
    assert game_table_calls == [["Sid Meier's Civilization VI"]]


def test_edition_suffix_variant_matches_when_the_raw_title_does_not(db_session, test_user, monkeypatch):
    game_id = _seed_game(db_session, igdb_id=200, name="Hades").id
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "Hades: Game of the Year Edition")])
    title_calls: list[list[str]] = []
    _fake_igdb(monkeypatch, {}, by_title={"hades": 200}, title_calls=title_calls)

    epic_jobs.run(lambda: db_session)

    assert db_session.query(EpicLibraryEntry).one().game_id == game_id
    assert title_calls == [["Hades: Game of the Year Edition"], ["Hades"]]


def test_a_normalized_match_never_beats_an_exact_one(db_session, test_user, monkeypatch):
    exact_id = _seed_game(db_session, igdb_id=300, name="Game: Definitive Edition").id
    _seed_game(db_session, igdb_id=400, name="Game")
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "Game: Definitive Edition")])
    title_calls: list[list[str]] = []
    game_table_calls: list[list[str]] = []
    _fake_igdb(
        monkeypatch,
        {},
        by_title={"game: definitive edition": 300, "game": 400},
        title_calls=title_calls,
        by_game_table={"game": 400},
        game_table_calls=game_table_calls,
    )

    epic_jobs.run(lambda: db_session)

    # The raw title matched its own game first; the normalized "Game" (a different
    # game) was never even tried for this entry.
    assert db_session.query(EpicLibraryEntry).one().game_id == exact_id
    assert title_calls == [["Game: Definitive Edition"]]
    assert game_table_calls == []


def test_games_table_leg_tries_the_normalized_title_when_the_raw_one_misses(db_session, test_user, monkeypatch):
    game_id = _seed_game(db_session, igdb_id=500, name="Civilization VI").id
    _connect(db_session, test_user)
    # Gold Edition is a safe word to strip (Definitive Edition never is: often its own game).
    _fake_library(monkeypatch, [_owned("a", "Sid Meier's Civilization VI: Gold Edition")])
    title_calls: list[list[str]] = []
    game_table_calls: list[list[str]] = []
    _fake_igdb(
        monkeypatch,
        {},
        by_title={},
        title_calls=title_calls,
        by_game_table={"civilization vi": 500},
        game_table_calls=game_table_calls,
    )

    epic_jobs.run(lambda: db_session)

    assert db_session.query(EpicLibraryEntry).one().game_id == game_id
    # Both legs tried the raw title, then both tried the stripped form.
    assert title_calls == [
        ["Sid Meier's Civilization VI: Gold Edition"],
        ["Civilization VI"],
    ]
    assert game_table_calls == [
        ["Sid Meier's Civilization VI: Gold Edition"],
        ["Civilization VI"],
    ]


def test_an_edition_record_beats_the_base_game_and_stripping_comes_last(db_session, test_user, monkeypatch):
    from app.services.igdb_client import epic_title_key

    base = _seed_game(db_session, igdb_id=141503, name="Forza Horizon 5").id
    premium = _seed_game(db_session, igdb_id=171270, name="Forza Horizon 5: Premium Edition").id
    hades = _seed_game(db_session, igdb_id=113112, name="Hades").id
    _connect(db_session, test_user)
    _fake_library(
        monkeypatch,
        [_owned("a", "Forza Horizon 5 Premium Edition"), _owned("b", "Hades: Game of the Year Edition")],
    )
    _fake_igdb(monkeypatch, {})
    asked: list[tuple[str, list[str]]] = []

    def answering(step, answers):
        async def lookup(self, titles):
            asked.append((step, list(titles)))
            keys = {epic_title_key(title) for title in titles}
            return {key: igdb_id for key, igdb_id in answers.items() if key in keys}

        return lookup

    # The games list would also offer the base game for the Premium title: the edition step
    # runs first, so the edition wins.
    monkeypatch.setattr(
        IGDBClient,
        "get_igdb_ids_for_edition_names",
        answering("editions", {epic_title_key("Forza Horizon 5 Premium Edition"): 171270}),
    )
    monkeypatch.setattr(
        IGDBClient,
        "get_igdb_ids_for_game_names",
        answering(
            "games", {epic_title_key("Forza Horizon 5 Premium Edition"): 141503, epic_title_key("Hades"): 113112}
        ),
    )

    epic_jobs.run(lambda: db_session)

    entries = {entry.epic_catalog_item_id: entry.game_id for entry in db_session.query(EpicLibraryEntry).all()}
    assert entries == {"a": premium, "b": hades}
    assert base not in entries.values()
    # Stripped titles are only asked for last, and only for what's still unmatched.
    assert asked[-1] == ("games", ["Hades"])
