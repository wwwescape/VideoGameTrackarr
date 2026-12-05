"""Disney Infinity, the first Toys-to-Life line with several games (1.0, 2.0, 3.0): its seed
CSV, each pack's game, the game pages' sections per game, adoption and the seed migration."""

import re
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text

from alembic import command
from app.core.config import TOYS_TO_LIFE_IMAGES_DIR, get_settings
from app.models.catalog import Game, GameCategory, Platform
from app.models.library import LibraryItem, LibraryStatus
from app.models.toys_to_life import ToysToLifeItem
from app.services import toys_to_life_adoption, toys_to_life_image_service
from app.services.toys_to_life_lines import get_line, line_for_game_igdb_id
from scripts.import_toys_to_life import import_line

LINE = "disney-infinity"
DI1, DI2, DI2_OTHER, DI3, TOY_BOX_CHALLENGE = 2926, 47764, 17818, 11083, 44013


@pytest.fixture()
def disney_infinity(db_session):
    """The real seed CSVs, loaded the way the import script does."""
    import_line(db_session, get_line(LINE))
    import_line(db_session, get_line("lego-dimensions"))
    db_session.commit()


def _items(db_session) -> list[ToysToLifeItem]:
    return db_session.query(ToysToLifeItem).filter_by(line=LINE).all()


def _item(db_session, set_number: str) -> ToysToLifeItem:
    db_session.expire_all()
    return db_session.query(ToysToLifeItem).filter_by(line=LINE, set_number=set_number).one()


def _game(db_session, igdb_id: int, name: str) -> Game:
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _own(db_session, game: Game, *platforms: tuple[int, str]) -> None:
    for igdb_id, name in platforms:
        platform = db_session.query(Platform).filter_by(igdb_id=igdb_id).one_or_none()
        if platform is None:
            platform = Platform(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"))
            db_session.add(platform)
            db_session.flush()
        db_session.add(LibraryItem(game_id=game.id, platform_id=platform.id, status=LibraryStatus.OWNED))
    db_session.commit()


# ---- the seed data


def test_seed_csv_loads_every_item_with_a_game(db_session, disney_infinity):
    items = _items(db_session)
    line = get_line(LINE)

    assert len(items) == 368
    counts = {}
    for item in items:
        counts[item.pack_type] = counts.get(item.pack_type, 0) + 1
    assert counts == {
        "Starter Pack": 24,
        "Play Set Pack": 10,
        "Toy Box Pack": 5,
        "Figure Pack": 3,
        "Power Disc Pack": 7,
        "Play Set": 12,
        "Toy Box Game": 7,
        "Figure": 106,
        "Crystal Figure": 8,
        "Light FX Figure": 7,
        "Power Disc (Round)": 55,
        "Power Disc (Hexagonal)": 123,
        "Exclusive / Promo": 1,
    }
    # Every item names one of the line's games by its first IGDB id.
    assert {item.game_igdb_id for item in items} == {DI1, DI2, DI3}
    # Pack URLs take the set number before the first dash, so there must be none.
    assert all(re.fullmatch(r"DI[123][A-Z]\d{3}", item.set_number) for item in items)
    # Only starter packs are tied to a platform, and each is its game on IGDB (the 3DS one is
    # Toy Box Challenge, which takes the 1.0 figures).
    starters = [item for item in items if item.pack_type == "Starter Pack"]
    assert all(item.platform_igdb_id or item.platform_name == "Apple TV" for item in starters)
    assert all(item.platform_name is None for item in items if item.pack_type != "Starter Pack")
    assert {item.igdb_id for item in starters} == {DI1, DI2, DI3, TOY_BOX_CHALLENGE}
    assert {line.game_for(item.game_igdb_id).name for item in starters} == {g.name for g in line.games}


def test_pack_contents_name_items_of_the_line(db_session, disney_infinity):
    items = _items(db_session)
    names = {item.name for item in items}
    # The starter play set piece's contents are its three play sets' franchises.
    franchises = {"Pirates of the Caribbean", "The Incredibles", "Monsters, Inc."}
    for item in items:
        for part in re.split(r", (?=[A-Z0-9])", item.minifigures or ""):
            assert not part or part in names or part in franchises, (item.name, part)


def test_model_numbers_are_unique_and_wiki_shaped(db_session, disney_infinity):
    numbers = [item.model_number for item in _items(db_session) if item.model_number]

    # Every individual toy but the D23 Expo Mickey, which has no confirmed number.
    assert len(numbers) == len(set(numbers)) == 318
    assert all(re.fullmatch(r"INF-\d{7}", number) for number in numbers)
    # The source gave Jack Skellington a power disc's number; the wiki's is used.
    assert _item(db_session, "DI1F022").model_number == "INF-1000022"


def test_every_individual_toy_has_its_image(db_session, disney_infinity):
    pieces = [item for item in _items(db_session) if item.model_number or item.pack_type == "Exclusive / Promo"]
    missing = [item.name for item in pieces if toys_to_life_image_service.resolve_image_url(item) is None]

    # Retail boxes have no pictures yet; every individual toy does (Light FX ones reuse the
    # standard figure's).
    assert missing == []
    assert len(list((TOYS_TO_LIFE_IMAGES_DIR / LINE).glob("*.png"))) == 319


def test_lines_resolve_any_of_a_games_igdb_ids():
    line = get_line(LINE)

    assert line_for_game_igdb_id(DI2_OTHER) == (line, line.games[1])
    assert line_for_game_igdb_id(TOY_BOX_CHALLENGE) == (line, line.games[0])
    assert line_for_game_igdb_id(11077)[0].slug == "lego-dimensions"
    assert line_for_game_igdb_id(1) is None
    # LEGO Dimensions' packs name no game: they're the line's only one.
    assert get_line("lego-dimensions").game_for(None).igdb_id == 11077


# ---- routes


def test_lines_list_their_games(auth_client, disney_infinity):
    lines = {line["slug"]: line for line in auth_client.get("/api/toys-to-life/lines").json()}

    assert [game["igdbId"] for game in lines[LINE]["games"]] == [DI1, DI2, DI3]
    assert lines[LINE]["games"][1]["name"] == "Disney Infinity: 2.0"
    assert lines[LINE]["packCount"] == 368
    assert lines[LINE]["parentGame"]["igdbId"] == DI1
    assert [game["igdbId"] for game in lines["lego-dimensions"]["games"]] == [11077]


def test_items_carry_their_game(auth_client, disney_infinity):
    items = {item["setNumber"]: item for item in auth_client.get(f"/api/toys-to-life/lines/{LINE}/items").json()}
    lego = auth_client.get("/api/toys-to-life/lines/lego-dimensions/items").json()

    assert items["DI1F001"]["gameIgdbId"] == DI1
    assert items["DI2B001"]["gameIgdbId"] == DI2
    assert items["DI3L007"]["gameIgdbId"] == DI3
    assert {item["gameIgdbId"] for item in lego} == {11077}


def test_search_finds_a_model_number(auth_client, disney_infinity):
    found = auth_client.get(f"/api/toys-to-life/lines/{LINE}/items", params={"search": "INF-1000022"}).json()

    assert [item["name"] for item in found] == ["Jack Skellington"]


def test_detail_points_at_the_items_own_game(auth_client, db_session, disney_infinity):
    detail = auth_client.get(f"/api/toys-to-life/lines/{LINE}/items/DI2B002").json()

    assert detail["modelNumber"] is None
    assert detail["parentGame"] == {
        "name": "Disney Infinity: 2.0",
        "igdbId": DI2,
        "slug": None,
        "uuid": None,
        "coverUrl": None,
    }

    # In your library under IGDB's other 2.0 entry, the chip links to that one.
    game = _game(db_session, DI2_OTHER, "Disney Infinity 2.0 Marvel Super Heroes")
    detail = auth_client.get(f"/api/toys-to-life/lines/{LINE}/items/DI2F001").json()

    assert detail["modelNumber"].startswith("INF-1000")
    assert (detail["parentGame"]["igdbId"], detail["parentGame"]["slug"]) == (DI2_OTHER, game.slug)


def test_game_section_shows_only_that_games_toys(auth_client, db_session, disney_infinity):
    game = _game(db_session, DI3, "Disney Infinity 3.0")
    _own(db_session, game, (48, "PlayStation 4"))

    section = auth_client.get(f"/api/toys-to-life/games/{game.id}").json()

    assert (section["line"], section["lineName"]) == (LINE, "Disney Infinity")
    assert {item["gameIgdbId"] for item in section["items"]} == {DI3}
    # Only the PS4 starter: not the other platforms', nor the Apple TV one, which has no IGDB
    # platform id to own the game on.
    starters = [item["name"] for item in section["items"] if item["packType"] == "Starter Pack"]
    assert starters == ["Disney Infinity 3.0 Starter Pack: PlayStation 4"]
    total_3_0 = sum(1 for item in _items(db_session) if item.game_igdb_id == DI3 and item.platform_name is None)
    assert len(section["items"]) == total_3_0 + 1


def test_game_section_under_another_igdb_id_of_the_game(auth_client, db_session, disney_infinity):
    marvel = _game(db_session, DI2_OTHER, "Disney Infinity 2.0 Marvel Super Heroes")
    _own(db_session, marvel, (46, "PlayStation Vita"))
    toy_box_challenge = _game(db_session, TOY_BOX_CHALLENGE, "Disney Infinity Toy Box Challenge")
    _own(db_session, toy_box_challenge, (37, "Nintendo 3DS"))

    marvel_items = auth_client.get(f"/api/toys-to-life/games/{marvel.id}").json()["items"]
    three_ds_items = auth_client.get(f"/api/toys-to-life/games/{toy_box_challenge.id}").json()["items"]

    assert {item["gameIgdbId"] for item in marvel_items} == {DI2}
    assert [item["platformName"] for item in marvel_items if item["packType"] == "Starter Pack"] == ["PlayStation Vita"]
    assert {item["gameIgdbId"] for item in three_ds_items} == {DI1}
    assert [item["setNumber"] for item in three_ds_items if item["packType"] == "Starter Pack"] == ["DI1K005"]


# ---- adoption (runs after restoring a backup older than format 5)


def test_adoption_gives_the_main_starter_pack_under_either_igdb_id(db_session, disney_infinity):
    game = _game(db_session, DI2_OTHER, "Disney Infinity 2.0 Marvel Super Heroes")
    _own(db_session, game, (48, "PlayStation 4"))

    result = toys_to_life_adoption.adopt_library_state(db_session)
    db_session.commit()

    assert result.starter_kits == 1
    kits = {item.name for item in _items(db_session) if item.copies}
    # PS4 had two 2.0 starters, the Marvel Super Heroes one and the later Toy Box one.
    assert kits == {"Disney Infinity 2.0 Marvel Super Heroes Starter Pack: PlayStation 4"}


# ---- the seed migration on a real (scratch) database

BACKEND_DIR = Path(__file__).resolve().parents[1]
BEFORE = "c1f4fa1975b1"


@pytest.fixture()
def alembic_db(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    yield config, create_engine(url)
    get_settings.cache_clear()


def test_migration_seeds_and_moves_library_state(alembic_db):
    config, engine = alembic_db
    command.upgrade(config, BEFORE)
    with engine.begin() as conn:
        game_columns = {row[1] for row in conn.execute(text("PRAGMA table_info(games)"))}
        uuid_column = ", uuid" if "uuid" in game_columns else ""
        uuid_value = ", lower(hex(randomblob(16)))" if uuid_column else ""
        for game_id, igdb_id, name in [
            (1, DI2_OTHER, "Disney Infinity 2.0 Marvel Super Heroes"),
            # IGDB's add-on row for the Spider-Man play set, tracked before it was a pack.
            (2, 263922, "Disney Infinity 2.0 Spider-Man Playset"),
        ]:
            conn.execute(
                text(
                    f"INSERT INTO games (id, igdb_id, name, slug, category, user_rating{uuid_column}) "
                    f"VALUES (:id, :igdb, :name, :slug, 'main_game', :rating{uuid_value})"
                ),
                {
                    "id": game_id,
                    "igdb": igdb_id,
                    "name": name,
                    "slug": f"g{game_id}",
                    "rating": 7 if game_id == 2 else None,
                },
            )
        conn.execute(text("INSERT INTO platforms (id, igdb_id, name, slug) VALUES (1, 48, 'PlayStation 4', 'ps4')"))
        conn.execute(
            text(
                "INSERT INTO library_items (id, game_id, platform_id, status, format, price) VALUES "
                "(1, 1, 1, 'owned', 'physical', NULL), (2, 2, 1, 'owned', 'physical', 19.99)"
            )
        )

    command.upgrade(config, "head")

    with engine.connect() as conn:
        assert (
            conn.execute(text("SELECT count(*) FROM toys_to_life_items WHERE line = 'disney-infinity'")).scalar() == 368
        )
        copies = conn.execute(
            text(
                "SELECT t.set_number, c.status, c.price FROM toys_to_life_copies c "
                "JOIN toys_to_life_items t ON t.id = c.item_id ORDER BY t.set_number"
            )
        ).all()
        # The play set add-on's copy moved to its pack, and the game's PS4 copy gave the
        # Marvel Super Heroes PS4 starter (DI2K002) a copy; the game's own copy stays.
        assert [tuple(row) for row in copies] == [("DI2B001", "owned", 19.99), ("DI2K002", "owned", None)]
        assert (
            conn.execute(text("SELECT user_rating FROM toys_to_life_items WHERE set_number = 'DI2B001'")).scalar() == 7
        )
        assert conn.execute(text("SELECT id FROM library_items")).scalars().all() == [1]

    command.downgrade(config, BEFORE)
    with engine.connect() as conn:
        assert (
            conn.execute(text("SELECT count(*) FROM toys_to_life_items WHERE line = 'disney-infinity'")).scalar() == 0
        )
        assert conn.execute(text("SELECT count(*) FROM toys_to_life_copies")).scalar() == 0
        columns = {row[1] for row in conn.execute(text("PRAGMA table_info(toys_to_life_items)"))}
        assert not {"game_igdb_id", "model_number"} & columns

    command.upgrade(config, "head")
