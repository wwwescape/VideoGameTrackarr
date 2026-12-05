from dataclasses import dataclass


@dataclass(frozen=True)
class ToysToLifeGame:
    """One game a line's toys work with. `igdb_ids[0]` is the one items name in the CSV's
    "Game IGDB ID" column; any others are IGDB's other entries for the same game (a second
    listing, a handheld spin-off that takes the same toys), so the game page shows its toys
    whichever of them you imported."""

    name: str
    igdb_ids: tuple[int, ...]

    @property
    def igdb_id(self) -> int:
        return self.igdb_ids[0]


@dataclass(frozen=True)
class ToysToLifeLine:
    slug: str
    name: str
    # The games the line's toys work with, oldest first. The first is the line's own game,
    # shown on its card. A toy's "Toy to Life of" chip points at its game, and that game's
    # page lists the line's toys for it instead of IGDB's add-on rows for them. Empty for a
    # line whose toys each work with many games (amiibo): see games_csv_filename.
    games: tuple[ToysToLifeGame, ...]
    # Seed file under docs/data/toys_to_life/.
    csv_filename: str
    # For a line whose toys work with many games: a second seed file with one row per toy x
    # game x platform (toys_to_life_item_games), behind each toy's "Works with" list and the
    # amiibo section of those games' pages.
    games_csv_filename: str | None = None

    @property
    def works_with_many(self) -> bool:
        return self.games_csv_filename is not None

    @property
    def parent_igdb_id(self) -> int | None:
        return self.games[0].igdb_id if self.games else None

    def game_for(self, game_igdb_id: int | None) -> ToysToLifeGame | None:
        """The game a toy belongs to: the one its game IGDB id names, else the line's first
        (LEGO Dimensions' packs name none, there's only the one game). None for a line with no
        single game (amiibo)."""
        first = self.games[0] if self.games else None
        return next((game for game in self.games if game_igdb_id in game.igdb_ids), first)

    @property
    def igdb_ids(self) -> set[int]:
        return {igdb_id for game in self.games for igdb_id in game.igdb_ids}


# Every Toys-to-Life line the app tracks, in nav order. Adding one is a new CSV, an entry
# here and a seed migration; its images go in backend/static/toys-to-life/<slug>/.
LINES: tuple[ToysToLifeLine, ...] = (
    ToysToLifeLine(
        slug="lego-dimensions",
        name="LEGO Dimensions",
        games=(ToysToLifeGame("LEGO Dimensions", (11077,)),),
        csv_filename="LEGO_Dimensions_Packs.csv",
    ),
    ToysToLifeLine(
        slug="disney-infinity",
        name="Disney Infinity",
        games=(
            # 44013 is the 3DS's Disney Infinity: Toy Box Challenge, which takes the 1.0 figures.
            ToysToLifeGame("Disney Infinity", (2926, 44013)),
            # IGDB lists 2.0 twice: "Disney Infinity: 2.0" and "...2.0: Marvel Super Heroes".
            ToysToLifeGame("Disney Infinity: 2.0", (47764, 17818)),
            ToysToLifeGame("Disney Infinity 3.0", (11083,)),
        ),
        csv_filename="Disney_Infinity.csv",
    ),
    ToysToLifeLine(
        slug="amiibo",
        name="amiibo",
        # Each amiibo works with many games (over a hundred across 3DS, Wii U, Switch and
        # Switch 2), listed in Amiibo_Games.csv rather than here.
        games=(),
        csv_filename="Amiibo.csv",
        games_csv_filename="Amiibo_Games.csv",
    ),
    ToysToLifeLine(
        slug="skylanders",
        name="Skylanders",
        games=(
            # The second ids are IGDB's entries for the 3DS versions, which take the same toys.
            ToysToLifeGame("Skylanders: Spyro's Adventure", (1585, 256678)),
            ToysToLifeGame("Skylanders: Giants", (1586, 256679)),
            ToysToLifeGame("Skylanders: Swap Force", (5159, 256681)),
            ToysToLifeGame("Skylanders: Trap Team", (8509, 256683)),
            # 317015 is the Wii U version; 85572 is SuperChargers Racing (Wii, 3DS), whose
            # starter packs are SuperChargers ones.
            ToysToLifeGame("Skylanders: SuperChargers", (11058, 317015, 85572)),
            # 317016 is the Wii U/Switch entry.
            ToysToLifeGame("Skylanders: Imaginators", (19576, 317016)),
        ),
        csv_filename="Skylanders.csv",
    ),
)

_BY_SLUG = {line.slug: line for line in LINES}


def get_line(slug: str) -> ToysToLifeLine | None:
    return _BY_SLUG.get(slug)


def line_for_game_igdb_id(igdb_id: int | None) -> tuple[ToysToLifeLine, ToysToLifeGame] | None:
    """The line and game a game page belongs to, by any of the game's IGDB ids."""
    if not igdb_id:
        return None
    for line in LINES:
        for game in line.games:
            if igdb_id in game.igdb_ids:
                return line, game
    return None
