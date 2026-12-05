"""Skylanders, the fourth Toys-to-Life line: its seed CSV (with the element and variant
columns only it has), its six games and their other IGDB entries, the game pages' sections,
adoption and the seed migration."""

import re
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text

from alembic import command
from app.core.config import get_settings
from app.models.catalog import Game, GameCategory, Platform
from app.models.library import LibraryItem, LibraryStatus
from app.models.toys_to_life import ToysToLifeItem
from app.services import toys_to_life_adoption, toys_to_life_image_service
from app.services.toys_to_life_lines import get_line, line_for_game_igdb_id
from scripts.import_toys_to_life import import_line

LINE = "skylanders"
SPYROS_ADVENTURE, GIANTS, SWAP_FORCE, TRAP_TEAM, SUPERCHARGERS, IMAGINATORS = 1585, 1586, 5159, 8509, 11058, 19576
SPYROS_ADVENTURE_3DS, SUPERCHARGERS_RACING = 256678, 85572
ELEMENTS = {"Air", "Earth", "Fire", "Water", "Life", "Undead", "Magic", "Tech", "Light", "Dark", "Kaos"}


@pytest.fixture()
def skylanders(db_session):
    """The real seed CSV, loaded the way the import script does."""
    import_line(db_session, get_line(LINE))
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


def test_seed_csv_loads_every_item_with_a_game(db_session, skylanders):
    items = _items(db_session)
    line = get_line(LINE)

    assert len(items) == 663
    counts = {}
    for item in items:
        counts[item.pack_type] = counts.get(item.pack_type, 0) + 1
    assert counts == {
        "Starter Pack": 54,
        "Adventure Pack": 16,
        "Battle Pack": 5,
        "Skylander": 208,
        "Giant": 15,
        "Swapper": 30,
        "LightCore": 21,
        "Trap Master": 28,
        "Trap": 60,
        "SuperCharger": 38,
        "Vehicle": 36,
        "Sensei": 50,
        "Creation Crystal": 29,
        "Magic Item": 42,
        "Mini": 27,
        "Trophy": 4,
    }
    # Every item names one of the line's games by its first IGDB id.
    assert {item.game_igdb_id for item in items} == {game.igdb_id for game in line.games}
    assert all(item.franchise == "Skylanders" for item in items)
    # Pack URLs take the set number before the first dash, so there must be none.
    assert all(re.fullmatch(r"SL[1-6][A-Z]\d{3}", item.set_number) for item in items)
    # Only starter packs are tied to a platform (the Dark and Crash Editions are one row each).
    assert all(item.platform_name is None for item in items if item.pack_type != "Starter Pack")
    starters = [item for item in items if item.pack_type == "Starter Pack"]
    assert sum(1 for item in starters if item.platform_igdb_id) == 47
    # Each is its game on IGDB, but for Racing's own entry and the SuperChargers Dark Edition's
    # add-on entry.
    assert {item.igdb_id for item in starters} == {game.igdb_id for game in line.games} | {SUPERCHARGERS_RACING, 166979}


def test_elements_and_variants(db_session, skylanders):
    items = _items(db_session)

    assert {item.element for item in items} - {None} == ELEMENTS
    # Packs, Magic Items and Trophies have no element.
    assert all(item.element is None for item in items if item.pack_type in ("Starter Pack", "Adventure Pack"))
    assert sum(1 for item in items if item.variant) == 253
    spyro = _item(db_session, "SL1S037")
    assert (spyro.name, spyro.element, spyro.variant) == ("Legendary Spyro", "Magic", "Legendary")
    assert _item(db_session, "SL1S035").variant is None


def test_pack_contents_name_items_of_the_line(db_session, skylanders):
    items = _items(db_session)
    names = {item.name for item in items}
    for item in items:
        for part in (item.minifigures or "").split(", "):
            # "a Fire Creation Crystal": a random one of a kind, not a particular item.
            assert not part or part in names or re.match(r"an? ", part), (item.name, part)


def test_toy_ids_are_portal_shaped(db_session, skylanders):
    items = _items(db_session)
    ids = [item.model_number for item in items if item.model_number]

    # A swapper's two halves each have one.
    assert len(ids) == 585
    assert all(re.fullmatch(r"\d+:[0-9A-F]{4}( / \d+:[0-9A-F]{4})?", toy_id) for toy_id in ids)
    assert _item(db_session, "SL3W028").model_number == "2015:2000 / 1015:2000"
    # Standard figures each have their own; a chase variant shares its figure's.
    standard = [item.model_number for item in items if item.model_number and not item.variant]
    assert len(standard) == len(set(standard))


def test_no_images_yet(db_session, skylanders):
    assert all(toys_to_life_image_service.resolve_image_url(item) is None for item in _items(db_session))


def test_lines_resolve_any_of_a_games_igdb_ids():
    line = get_line(LINE)

    assert line_for_game_igdb_id(SPYROS_ADVENTURE_3DS) == (line, line.games[0])
    assert line_for_game_igdb_id(SUPERCHARGERS_RACING) == (line, line.games[4])
    assert line_for_game_igdb_id(IMAGINATORS) == (line, line.games[5])
    assert line.game_for(SUPERCHARGERS_RACING).igdb_id == SUPERCHARGERS


# ---- routes


def test_lines_list_the_six_games(auth_client, skylanders):
    lines = {line["slug"]: line for line in auth_client.get("/api/toys-to-life/lines").json()}

    assert [game["igdbId"] for game in lines[LINE]["games"]] == [
        SPYROS_ADVENTURE,
        GIANTS,
        SWAP_FORCE,
        TRAP_TEAM,
        SUPERCHARGERS,
        IMAGINATORS,
    ]
    assert lines[LINE]["name"] == "Skylanders"
    assert lines[LINE]["packCount"] == 663
    assert lines[LINE]["parentGame"]["igdbId"] == SPYROS_ADVENTURE


def test_items_carry_element_variant_and_toy_id(auth_client, skylanders):
    items = {item["setNumber"]: item for item in auth_client.get(f"/api/toys-to-life/lines/{LINE}/items").json()}

    legendary = items["SL1S037"]
    assert (legendary["element"], legendary["variant"], legendary["modelNumber"]) == ("Magic", "Legendary", "416:0000")
    assert legendary["gameIgdbId"] == SPYROS_ADVENTURE
    assert items["SL5K007"]["gameIgdbId"] == SUPERCHARGERS

    detail = auth_client.get(f"/api/toys-to-life/lines/{LINE}/items/SL2S001").json()
    assert (detail["name"], detail["element"], detail["variant"]) == ("Bash (Series 2)", "Earth", "Series 2")


def test_search_finds_an_element_a_variant_and_a_toy_id(auth_client, skylanders):
    def search(term: str) -> list[dict]:
        return auth_client.get(f"/api/toys-to-life/lines/{LINE}/items", params={"search": term}).json()

    assert "Kaos" in {item["element"] for item in search("Kaos")}
    legendary = search("Legendary")
    assert "SL1S037" in {item["setNumber"] for item in legendary}
    assert all(
        "Legendary" in " ".join(filter(None, (item["name"], item["variant"], item["minifigures"])))
        for item in legendary
    )
    assert [item["name"] for item in search("416:0000")] == ["Legendary Spyro"]


def test_game_section_under_a_port_or_racing(auth_client, db_session, skylanders):
    three_ds = _game(db_session, SPYROS_ADVENTURE_3DS, "Skylanders: Spyro's Adventure (3DS)")
    _own(db_session, three_ds, (37, "Nintendo 3DS"))
    racing = _game(db_session, SUPERCHARGERS_RACING, "Skylanders: SuperChargers Racing")
    _own(db_session, racing, (5, "Wii"))

    spyro_items = auth_client.get(f"/api/toys-to-life/games/{three_ds.id}").json()["items"]
    racing_items = auth_client.get(f"/api/toys-to-life/games/{racing.id}").json()["items"]

    assert {item["gameIgdbId"] for item in spyro_items} == {SPYROS_ADVENTURE}
    assert [item["setNumber"] for item in spyro_items if item["platformName"]] == ["SL1K004"]
    assert {item["gameIgdbId"] for item in racing_items} == {SUPERCHARGERS}
    assert [item["setNumber"] for item in racing_items if item["platformName"]] == ["SL5K007"]


# ---- adoption (runs after restoring a backup older than format 5)


def test_adoption_gives_the_starter_not_the_portal_owners_pack(db_session, skylanders):
    giants = _game(db_session, GIANTS, "Skylanders: Giants")
    _own(db_session, giants, (9, "PlayStation 3"))
    port = _game(db_session, SPYROS_ADVENTURE_3DS, "Skylanders: Spyro's Adventure (3DS)")
    _own(db_session, port, (37, "Nintendo 3DS"))

    result = toys_to_life_adoption.adopt_library_state(db_session)
    db_session.commit()

    assert result.starter_kits == 2
    kits = {item.set_number for item in _items(db_session) if item.copies}
    # Giants on PS3 had a starter and a Portal Owners Pack; the 3DS port's packs are the
    # Spyro's Adventure ones.
    assert kits == {"SL2K003", "SL1K004"}


# ---- the seed migration on a real (scratch) database

BACKEND_DIR = Path(__file__).resolve().parents[1]
BEFORE = "a7c3e9f1b5d2"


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
        for game_id, igdb_id, name in [
            (1, TRAP_TEAM, "Skylanders: Trap Team"),
            # IGDB's add-on row for the Empire of Ice adventure pack, tracked before it was a pack.
            (2, 340392, "Skylanders: Spyro's Adventure - Empire of Ice"),
        ]:
            conn.execute(
                text(
                    "INSERT INTO games (id, igdb_id, name, slug, category, user_rating, uuid) "
                    "VALUES (:id, :igdb, :name, :slug, 'main_game', :rating, lower(hex(randomblob(16))))"
                ),
                {
                    "id": game_id,
                    "igdb": igdb_id,
                    "name": name,
                    "slug": f"g{game_id}",
                    "rating": 8 if game_id == 2 else None,
                },
            )
        conn.execute(text("INSERT INTO platforms (id, igdb_id, name, slug) VALUES (1, 48, 'PlayStation 4', 'ps4')"))
        conn.execute(
            text(
                "INSERT INTO library_items (id, game_id, platform_id, status, format, price, condition) VALUES "
                "(1, 1, 1, 'owned', 'physical', NULL, NULL), (2, 2, NULL, 'owned', 'physical', 9.99, 'good')"
            )
        )

    command.upgrade(config, "head")

    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM toys_to_life_items WHERE line = 'skylanders'")).scalar() == 663
        copies = conn.execute(
            text(
                "SELECT t.set_number, c.status, c.price, c.notes FROM toys_to_life_copies c "
                "JOIN toys_to_life_items t ON t.id = c.item_id ORDER BY t.set_number"
            )
        ).all()
        # The adventure pack add-on's copy moved to its pack, and Trap Team's PS4 copy gave
        # the PS4 starter (SL4K004) a copy; the game's own copy stays.
        assert [tuple(row)[:3] for row in copies] == [("SL1A003", "owned", 9.99), ("SL4K004", "owned", None)]
        assert (
            copies[0].notes
            == "Moved from the add-on “Skylanders: Spyro's Adventure - Empire of Ice”: Physical · Condition Good"
        )
        assert (
            conn.execute(text("SELECT user_rating FROM toys_to_life_items WHERE set_number = 'SL1A003'")).scalar() == 8
        )
        assert conn.execute(text("SELECT id FROM library_items")).scalars().all() == [1]
        legendary = conn.execute(
            text("SELECT element, variant, model_number FROM toys_to_life_items WHERE set_number = 'SL1S037'")
        ).one()
        assert tuple(legendary) == ("Magic", "Legendary", "416:0000")

    command.downgrade(config, BEFORE)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM toys_to_life_items WHERE line = 'skylanders'")).scalar() == 0
        assert conn.execute(text("SELECT count(*) FROM toys_to_life_copies")).scalar() == 0
        columns = {row[1] for row in conn.execute(text("PRAGMA table_info(toys_to_life_items)"))}
        assert not {"element", "variant"} & columns

    command.upgrade(config, "head")
