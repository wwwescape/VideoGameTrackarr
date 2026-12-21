"""The Game Shelf: one case per physical copy you own, like a real shelf (two copies of a game
on one platform are two cases), and two for a copy that came with both a standard case and a
separate Steelbook. A slipcase is one case that stands for the copies kept in it, which get none
of their own; it's there when its own copy or any copy inside matches the filters. Only
platforms with a shown standard case (game_cases, Settings > Game Cases) are on it: no digital
copies, nothing wishlisted, no cartridge-only systems.

Game-level filters (search, tags, collections, series, type, play status, source) pick the
games exactly as on the Games list. The platform, Steelbook, Contents, Condition and Whereabouts
filters also pick which of a game's copies become cases, so filtering by PS5 shows a game's PS5
case and not its PS4 one
(whether the filter came as a plain platform id or as a Platforms-page card).
Format and storefront filters don't apply: everything here is physical.
"""

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from app.models.catalog import Platform
from app.models.game_cases import GameCase
from app.models.library import CaseType, CopyCondition, MediaFormat, PhysicalContents, Whereabouts
from app.repositories import game_repository
from app.repositories.game_repository import GameSortOption, ShelfCopy, SlipcaseMember
from app.services import game_case_service

# Labels is sorted in Python on the Games list, so the shelf doesn't offer it: it falls back
# to name.
_UNSUPPORTED_SORTS = {GameSortOption.LABELS_ASC, GameSortOption.LABELS_DESC}
# A plain case's printed spine is a little wider than the case's; past this many times it's a
# slipcase's.
MAX_CASE_SPINE = 2
_PLATFORM_SORTS = {GameSortOption.PLATFORMS_ASC, GameSortOption.PLATFORMS_DESC}


@dataclass
class SlipcaseContent:
    """A game's copy inside a slipcase."""

    game_id: int
    uuid: str
    slug: str | None
    name: str
    case_type: CaseType
    # The copy's own sleeve, which makes it wider, and that sleeve's proportions when it has a cover.
    outer_slipcase: bool = False
    spine_aspect: float | None = None
    on_loan: bool = False
    # The owner's shelf only, like ShelfCase.loaned_to.
    loaned_to: str | None = None


@dataclass
class ShelfCase:
    game_id: int
    uuid: str
    slug: str | None
    name: str
    platform_id: int
    # Drawn as a Steelbook, at the platform's Steelbook size.
    steelbook: bool = False
    # The copy is on loan: drawn dimmed. Sold, traded and lost copies are never on the shelf.
    on_loan: bool = False
    # Who has it, when known; the owner's shelf only, never shared.
    loaned_to: str | None = None
    # The copy behind the case.
    copy_id: int = 0
    # Game Shelf lab: the copy's real spine, cut from its case insert scan. Never on a
    # Steelbook case (a Steelbook has no insert), but on a slipcase around one.
    spine_image_url: str | None = None
    # A slipcase: a box set's, with everything in it whatever the filters, or one copy's own outer
    # slipcase, with no contents. Its size follows what's inside: the contents, or the copy's own
    # case type.
    slipcase: bool = False
    case_type: CaseType = CaseType.STANDARD
    # A slipcase with its own spine is drawn as wide as that is: its width over its height.
    spine_aspect: float | None = None
    contents: list[SlipcaseContent] = field(default_factory=list)


@dataclass
class ShelfPlatform:
    platform: Platform
    case: GameCase


@dataclass
class Shelf:
    cases: list[ShelfCase]
    platforms: list[ShelfPlatform]


def _shelf_platform_ids(platform_ids: list[int] | None, platform_scopes: list[str] | None) -> set[int] | None:
    """The platforms the Platforms filter picks, as cases: its plain ids plus its Platforms-page
    cards ("<id>" or "<id>:<format>:<storefront>"). A card for another format (PC · Steam) has no
    physical cases, so it adds nothing. None when the filter isn't set."""
    if not platform_ids and not platform_scopes:
        return None
    picked = set(platform_ids or [])
    for scope in platform_scopes or []:
        platform_id, _, rest = scope.partition(":")
        media_format = rest.partition(":")[0]
        if not media_format or media_format == MediaFormat.PHYSICAL.value:
            picked.add(int(platform_id))
    return picked


def _copy_matches(
    copy: ShelfCopy,
    platform_ids: set[int] | None,
    platform_exclude: bool,
    steelbook_only: bool,
    contents: set[PhysicalContents] | None,
    contents_exclude: bool,
    conditions: set[CopyCondition] | None,
    condition_exclude: bool,
    whereabouts: set[Whereabouts] | None,
    whereabouts_exclude: bool,
) -> bool:
    if copy.format != MediaFormat.PHYSICAL:
        return False
    if platform_ids is not None and (copy.platform_id in platform_ids) == platform_exclude:
        return False
    # A copy with no contents set matches no value, so "Not code in the box" keeps it.
    if contents is not None and (copy.physical_contents in contents) == contents_exclude:
        return False
    # Same for a copy with no condition set.
    if conditions is not None and (copy.condition in conditions) == condition_exclude:
        return False
    if whereabouts is not None and (copy.whereabouts in whereabouts) == whereabouts_exclude:
        return False
    return not steelbook_only or copy.case_type.has_steelbook


def _slipcase_content(member: SlipcaseMember) -> SlipcaseContent:
    loaned = member.whereabouts == Whereabouts.LOANED
    return SlipcaseContent(
        game_id=member.game.id,
        uuid=member.game.uuid,
        slug=member.game.slug,
        name=member.game.name,
        case_type=member.case_type,
        outer_slipcase=member.outer_slipcase,
        spine_aspect=member.spine_aspect if member.outer_slipcase else None,
        on_loan=loaned,
        loaned_to=(member.whereabouts_to or None) if loaned else None,
    )


def _spine_url(copy: ShelfCopy, slipcase: bool, steelbook: bool, look: GameCase) -> str | None:
    """The copy's own spine, where it belongs. Not on a Steelbook, and not a slipcase's on a plain
    case: one kept from when the copy was in a slipcase is far too wide for it."""
    if steelbook:
        return None
    if not slipcase and copy.spine_aspect and copy.spine_aspect > MAX_CASE_SPINE * look.spine_mm / look.height_mm:
        return None
    return copy.spine_image_url


def build_shelf(db: Session, **filters: Any) -> Shelf:
    """`filters` are GameFilterParams' fields, as for GET /api/games."""
    if filters.get("sort") in _UNSUPPORTED_SORTS:
        filters["sort"] = GameSortOption.NAME_ASC
    # The Games list's Platforms sort orders whole games by their first copy's platform. Here
    # each case has one platform, so the cases themselves are sorted by it, games A-Z within.
    platform_sort = filters.get("sort") in _PLATFORM_SORTS
    descending = filters.get("sort") == GameSortOption.PLATFORMS_DESC
    if platform_sort:
        filters["sort"] = GameSortOption.NAME_ASC
    platform_ids = _shelf_platform_ids(filters.get("platform_ids"), filters.get("platform_scopes"))
    platform_exclude = filters.get("platform_exclude", False)
    steelbook_only = filters.get("steelbook_only", False)
    contents = set(filters["contents"]) if filters.get("contents") else None
    contents_exclude = filters.get("contents_exclude", False)
    conditions = set(filters["conditions"]) if filters.get("conditions") else None
    condition_exclude = filters.get("condition_exclude", False)
    whereabouts = set(filters["whereabouts"]) if filters.get("whereabouts") else None
    whereabouts_exclude = filters.get("whereabouts_exclude", False)

    game_filters = dict(filters)
    # Everything on the shelf is physical, so format and storefront filters don't apply.
    for values, exclude in (("formats", "format_exclude"), ("storefronts", "storefront_exclude")):
        game_filters[values] = None
        game_filters[exclude] = False
    # "Not PS5" only drops the PS5 cases: on the Games list it drops every game with a PS5
    # copy, which here would also hide its other cases.
    if platform_exclude:
        game_filters["platform_ids"] = None
        game_filters["platform_scopes"] = None
        game_filters["platform_exclude"] = False
    # Same for "Not code in the box": drop those cases, keep the game's other ones.
    if contents_exclude:
        game_filters["contents"] = None
        game_filters["contents_exclude"] = False
    if condition_exclude:
        game_filters["conditions"] = None
        game_filters["condition_exclude"] = False
    if whereabouts_exclude:
        game_filters["whereabouts"] = None
        game_filters["whereabouts_exclude"] = False

    games = game_repository.list_shelf_games(db, **game_filters)
    copies = [
        copy
        for copy in game_repository.list_owned_copies(db, [game.id for game in games])
        if _copy_matches(
            copy,
            platform_ids,
            platform_exclude,
            steelbook_only,
            contents,
            contents_exclude,
            conditions,
            condition_exclude,
            whereabouts,
            whereabouts_exclude,
        )
    ]

    members = game_repository.list_slipcase_members(db)
    inside: dict[int, list[SlipcaseContent]] = {}
    for member in members:
        inside.setdefault(member.slipcase_copy_id, []).append(_slipcase_content(member))
    matched_ids = {copy.id for copy in copies}
    # The slipcases a matching copy inside brings in, whether or not the set itself matches:
    # slipcase copy id -> the set's game id.
    brought_in = {m.slipcase_copy_id: m.slipcase_game_id for m in members if m.copy_id in matched_ids}
    covered = {member.copy_id for member in members}
    copies = [copy for copy in copies if copy.id not in covered]
    missing = set(brought_in) - matched_ids
    if missing:
        set_games = sorted({brought_in[copy_id] for copy_id in missing})
        copies += [copy for copy in game_repository.list_owned_copies(db, set_games) if copy.id in missing]
        copies.sort(key=lambda copy: copy.id)
        listed = {game.id for game in games}
        if not listed.issuperset(set_games):
            # Sorted again with the sets added, so each stands where its own name or date puts it.
            games = game_repository.list_shelf_games(
                db, game_ids=sorted(listed.union(set_games)), sort=filters.get("sort") or GameSortOption.NAME_ASC
            )
    cases_by_platform = game_case_service.shown_cases_by_platform(db, sorted({copy.platform_id for copy in copies}))

    # Each game's cases, in the order their copies were added: one per copy, and two for a
    # copy that came with a standard case and a separate Steelbook (the standard one first). A
    # slipcase is one, around whatever it holds.
    by_game: dict[int, list[ShelfCase]] = {}
    for copy in copies:
        if copy.platform_id not in cases_by_platform:
            continue
        # With the Steelbook filter on, only a copy's Steelbook is shelved.
        kinds = []
        slipcase = copy.outer_slipcase or copy.case_type is CaseType.SLIPCASE
        if slipcase:
            kinds.append(False)
        else:
            if copy.case_type.has_standard_case and not steelbook_only:
                kinds.append(False)
            if copy.case_type.has_steelbook:
                kinds.append(True)
        loaned = copy.whereabouts == Whereabouts.LOANED
        for steelbook in kinds:
            by_game.setdefault(copy.game_id, []).append(
                ShelfCase(
                    game_id=copy.game_id,
                    uuid="",
                    slug=None,
                    name="",
                    platform_id=copy.platform_id,
                    steelbook=steelbook,
                    on_loan=loaned,
                    # Who has it, when known; the owner's shelf only, never shared.
                    loaned_to=(copy.whereabouts_to or None) if loaned else None,
                    copy_id=copy.id,
                    spine_image_url=_spine_url(copy, slipcase, steelbook, cases_by_platform[copy.platform_id]),
                    spine_aspect=copy.spine_aspect if slipcase and copy.spine_image_url else None,
                    slipcase=slipcase,
                    case_type=copy.case_type,
                    contents=inside.get(copy.id, []) if slipcase else [],
                )
            )

    cases = []
    for game in games:
        for case in by_game.get(game.id, []):
            case.uuid, case.slug, case.name = game.uuid, game.slug, game.name
            cases.append(case)
    present = sorted({case.platform_id for case in cases})
    platforms = [
        ShelfPlatform(platform=platform, case=cases_by_platform[platform.id])
        for platform in (db.get(Platform, platform_id) for platform_id in present)
        if platform is not None
    ]
    if platform_sort:
        names = {entry.platform.id: entry.platform.name.casefold() for entry in platforms}
        # Stable (reverse too), so the games stay A-Z within each platform.
        cases.sort(key=lambda case: names.get(case.platform_id, ""), reverse=descending)
    return Shelf(cases=cases, platforms=platforms)
