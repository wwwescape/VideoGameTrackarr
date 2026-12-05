"""amiibo, the first Toys-to-Life line whose toys each work with many games: its two seed
CSVs, the Works with list, the game pages' amiibo section and the seed migration."""

import csv
import re
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text

from alembic import command
from app.core.config import REPO_ROOT, TOYS_TO_LIFE_IMAGES_DIR, get_settings
from app.models.catalog import Game, GameCategory
from app.models.toys_to_life import ToysToLifeItem, ToysToLifeItemGame
from app.services import toys_to_life_image_service
from app.services.toys_to_life_lines import get_line, line_for_game_igdb_id
from scripts.import_toys_to_life import import_line

LINE = "amiibo"
MARIO_KART_8_DELUXE = 26764
GAMES_CSV = REPO_ROOT / "docs" / "data" / "toys_to_life" / "Amiibo_Games.csv"


@pytest.fixture()
def amiibo(db_session):
    """The real seed CSVs, loaded the way the import script does."""
    import_line(db_session, get_line(LINE))
    import_line(db_session, get_line("lego-dimensions"))
    db_session.commit()


def _items(db_session) -> list[ToysToLifeItem]:
    return db_session.query(ToysToLifeItem).filter_by(line=LINE).all()


def _game(db_session, igdb_id: int, name: str) -> Game:
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _working_with(igdb_id: int) -> set[str]:
    """The set numbers the games CSV says work with a game."""
    with GAMES_CSV.open(encoding="utf-8") as csv_file:
        return {row["Set Number"] for row in csv.DictReader(csv_file) if row["Game IGDB ID"] == str(igdb_id)}


# ---- the seed data


def test_seed_csv_loads_every_amiibo(db_session, amiibo):
    items = _items(db_session)

    assert len(items) == 932
    counts = {}
    for item in items:
        counts[item.pack_type] = counts.get(item.pack_type, 0) + 1
    assert counts == {"Figure": 240, "Card": 674, "Yarn": 5, "Band": 9, "Block": 4}
    # Pack URLs take the set number before the first dash, so there must be none.
    assert all(re.fullmatch(r"AM[FCYBK]\d{4}", item.set_number) for item in items)
    # The amiibo ID is the model number: unique, HEAD-TAIL in hex.
    ids = [item.model_number for item in items]
    assert len(set(ids)) == 932
    assert all(re.fullmatch(r"[0-9A-F]{8}-[0-9A-F]{8}", amiibo_id) for amiibo_id in ids)
    # No one game, no platform; every amiibo has a series and at least one release date.
    assert all(item.game_igdb_id is None and item.platform_name is None for item in items)
    assert all(item.series and item.franchise for item in items)
    assert all(item.release_date_na or item.release_date_eu or item.release_date_jp for item in items)


def test_same_named_amiibo_are_told_apart(db_session, amiibo):
    keys = [(item.name, item.series, item.pack_type) for item in _items(db_session)]
    names = {item.name for item in _items(db_session)}

    assert len(keys) == len(set(keys))
    assert {"Palico", "Palico (Sunbreak)", "Isabelle", "Isabelle (Series 5)"} <= names
    assert {"Ryu (Series 1)", "Ryu (Series 2)", "M. Bison (Series 2, Card 1)"} <= names


def test_every_amiibo_has_its_image(db_session, amiibo):
    missing = [item.name for item in _items(db_session) if toys_to_life_image_service.resolve_image_url(item) is None]

    assert missing == []
    assert len(list((TOYS_TO_LIFE_IMAGES_DIR / LINE).glob("*.png"))) == 932


def test_games_csv_loads_the_works_with_rows(db_session, amiibo):
    links = db_session.query(ToysToLifeItemGame).all()

    assert len(links) == 8281
    assert len({link.item_id for link in links}) == 929
    assert {link.platform_igdb_id for link in links} == {37, 41, 130, 508}
    # Two names IGDB has no entry for (a Japan-only baseball game and the niconico app).
    assert {link.game_name for link in links if link.game_igdb_id is None} == {
        "Jikkyou Powerful Pro Baseball",
        "niconico app",
    }


def test_reimport_replaces_an_items_games(db_session, amiibo):
    import_line(db_session, get_line(LINE))
    db_session.commit()

    assert db_session.query(ToysToLifeItemGame).count() == 8281


def test_the_line_has_no_one_game():
    line = get_line(LINE)

    assert line.games == () and line.works_with_many
    assert line.parent_igdb_id is None and line.game_for(None) is None
    # Its games' pages get the amiibo section, not a line section.
    assert line_for_game_igdb_id(MARIO_KART_8_DELUXE) is None
    assert not get_line("disney-infinity").works_with_many


# ---- routes


def test_lines_list_every_game_amiibo_work_with(auth_client, amiibo):
    lines = {line["slug"]: line for line in auth_client.get("/api/toys-to-life/lines").json()}

    assert lines[LINE]["parentGame"] is None
    assert lines[LINE]["packCount"] == 932
    games = lines[LINE]["games"]
    names = [game["name"] for game in games]
    assert names == sorted(names, key=str.casefold)
    assert {"igdbId": MARIO_KART_8_DELUXE, "name": "Mario Kart 8 Deluxe"} in games
    assert all(game["igdbId"] for game in games)
    # The other lines keep their own games.
    assert [game["igdbId"] for game in lines["lego-dimensions"]["games"]] == [11077]
    assert lines["lego-dimensions"]["parentGame"]["igdbId"] == 11077


def test_items_carry_their_series_and_games(auth_client, amiibo):
    items = {item["setNumber"]: item for item in auth_client.get(f"/api/toys-to-life/lines/{LINE}/items").json()}
    lego = auth_client.get("/api/toys-to-life/lines/lego-dimensions/items").json()
    working = _working_with(MARIO_KART_8_DELUXE)

    mario = items["AMF0001"]
    assert (mario["name"], mario["series"], mario["gameIgdbId"]) == ("Mario", "Super Smash Bros.", None)
    assert {set_number for set_number, item in items.items() if MARIO_KART_8_DELUXE in item["worksWithIgdbIds"]} == (
        working
    )
    assert all(item["worksWithIgdbIds"] == [] and item["series"] is None for item in lego)


def test_search_finds_an_amiibo_id_and_a_series(auth_client, amiibo):
    url = f"/api/toys-to-life/lines/{LINE}/items"

    by_id = auth_client.get(url, params={"search": "00000000-00000002"}).json()
    by_series = auth_client.get(url, params={"search": "Yoshi's Woolly World"}).json()

    assert [item["setNumber"] for item in by_id] == ["AMF0001"]
    assert {item["packType"] for item in by_series} >= {"Yarn"}


def test_detail_lists_what_it_works_with(auth_client, db_session, amiibo):
    detail = auth_client.get(f"/api/toys-to-life/lines/{LINE}/items/AMF0001").json()

    assert detail["parentGame"] is None
    assert detail["modelNumber"] == "00000000-00000002"
    regions = {date["region"] for date in detail["releaseDates"]}
    assert {"north_america", "europe", "japan", "australia"} <= regions
    works_with = detail["worksWith"]
    assert {game["platformIgdbId"] for game in works_with} >= {37, 41, 130}
    kart = next(game for game in works_with if game["igdbId"] == MARIO_KART_8_DELUXE)
    assert (kart["platformName"], kart["slug"]) == ("Nintendo Switch", None)
    assert kart["usage"]

    # In your library, it links to the game's page.
    game = _game(db_session, MARIO_KART_8_DELUXE, "Mario Kart 8 Deluxe")
    works_with = auth_client.get(f"/api/toys-to-life/lines/{LINE}/items/AMF0001").json()["worksWith"]
    kart = next(entry for entry in works_with if entry["igdbId"] == MARIO_KART_8_DELUXE)
    assert (kart["slug"], kart["uuid"]) == (game.slug, game.uuid)


def test_game_page_lists_the_amiibo_that_work_with_it(auth_client, db_session, amiibo):
    game = _game(db_session, MARIO_KART_8_DELUXE, "Mario Kart 8 Deluxe")

    sections = auth_client.get(f"/api/toys-to-life/games/{game.id}/works-with").json()

    assert [(section["line"], section["lineName"]) for section in sections] == [(LINE, "amiibo")]
    items = sections[0]["items"]
    assert {item["setNumber"] for item in items} == _working_with(MARIO_KART_8_DELUXE)
    assert all(item["usages"] for item in items)
    # It's not a line's own game, so the line section stays empty.
    assert auth_client.get(f"/api/toys-to-life/games/{game.id}").json() is None


def test_game_page_without_amiibo(auth_client, db_session, amiibo, seed_game):
    assert auth_client.get(f"/api/toys-to-life/games/{seed_game.id}/works-with").json() == []
    assert auth_client.get("/api/toys-to-life/games/999999/works-with").status_code == 404


# ---- the seed migration on a real (scratch) database

BACKEND_DIR = Path(__file__).resolve().parents[1]
BEFORE = "f7d9b1c3e5a8"


@pytest.fixture()
def alembic_db(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    yield config, create_engine(url)
    get_settings.cache_clear()


def test_migration_seeds_amiibo_and_their_games(alembic_db):
    config, engine = alembic_db
    command.upgrade(config, BEFORE)

    command.upgrade(config, "head")

    with engine.connect() as conn:
        count = conn.execute(text("SELECT count(*) FROM toys_to_life_items WHERE line = 'amiibo'")).scalar()
        assert count == 932
        assert conn.execute(text("SELECT count(*) FROM toys_to_life_item_games")).scalar() == 8281
        row = conn.execute(
            text(
                "SELECT name, series, release_date_jp, release_date_au, model_number FROM toys_to_life_items "
                "WHERE line = 'amiibo' AND set_number = 'AMF0001'"
            )
        ).one()
        assert tuple(row) == ("Mario", "Super Smash Bros.", "2014-12-06", "2014-11-29", "00000000-00000002")
        # The other lines are untouched.
        others = "SELECT count(*) FROM toys_to_life_items WHERE line IN ('lego-dimensions', 'disney-infinity')"
        assert conn.execute(text(others)).scalar() == 435

    command.downgrade(config, BEFORE)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM toys_to_life_items WHERE line = 'amiibo'")).scalar() == 0
        tables = {row[0] for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type = 'table'"))}
        assert "toys_to_life_item_games" not in tables
        columns = {row[1] for row in conn.execute(text("PRAGMA table_info(toys_to_life_items)"))}
        assert not {"series", "release_date_jp", "release_date_au"} & columns

    command.upgrade(config, "head")
