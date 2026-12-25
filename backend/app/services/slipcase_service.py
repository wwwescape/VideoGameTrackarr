"""Slipcases (Game Shelf lab): a box set whose games have cases of their own, in one outer sleeve.

A slipcase is a copy of the set (Dark Souls Trilogy) with the Slipcase case type. Each copy kept
in it points at it (LibraryItem.slipcase_copy_id), so a PS4 copy can be in the set while a PS5
copy of the same game stands on its own. The link only affects the Game Shelf, which draws the
slipcase instead of the copies inside (see game_shelf_service).

Links are dropped when a change makes one impossible (clear_impossible_links) or a copy is
deleted. Selling, trading, losing or lending either side keeps them, so undoing that restores the
set. With the lab off nothing here is offered, and the links are kept.

A single copy whose own case came in a sleeve isn't a set: that's LibraryItem.outer_slipcase, which
goes with any other case type and has nothing to link."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.library import CaseType, LibraryItem, LibraryStatus, MediaFormat, Whereabouts
from app.repositories import library_item_repository
from app.services import labs
from app.services.exceptions import ConflictError, NotFoundError

# What the shelf draws around a case, in mm (the same numbers as frontend/utils/caseSpine.ts): a
# Steelbook's rim down each side of its spine, and a slipcase's cardboard all round.
STEELBOOK_RIM_MM = 1.5
SLIPCASE_WALL_MM = 2


@dataclass
class SlipcaseLinks:
    # The slipcase the copy is kept in.
    slipcase: LibraryItem | None
    # The copies inside, when the copy is a slipcase itself.
    contents: list[LibraryItem]


def is_slipcase(item: LibraryItem) -> bool:
    return _is_owned_physical(item) and item.case_type is CaseType.SLIPCASE


def is_boxed(item: LibraryItem) -> bool:
    """Whether the copy's cover is a slipcase's: a box set, or a copy with an outer slipcase."""
    return item.outer_slipcase or item.case_type is CaseType.SLIPCASE


def box_size_mm(db: Session, item: LibraryItem, height_mm: float, spine_mm: float) -> tuple[float, float]:
    """A boxed copy's (height, spine width) worked out from what's inside, for a platform's case of
    this size. An empty set is one case wide."""

    def cases(copy: LibraryItem) -> float:
        width = spine_mm if copy.case_type is not CaseType.STEELBOOK else 0.0
        return width + (spine_mm + 2 * STEELBOOK_RIM_MM if copy.case_type.has_steelbook else 0.0)

    wall = 2 * SLIPCASE_WALL_MM
    inside = cases(item)
    contents = _contents_here(db, item)
    if contents:
        inside = sum(cases(copy) + (wall if copy.outer_slipcase else 0) for copy in contents)
    return height_mm + wall, inside + wall


def is_empty_set(db: Session, item: LibraryItem) -> bool:
    """A box set with no games in it yet, so box_size_mm can't tell how wide it really is."""
    return item.case_type is CaseType.SLIPCASE and not _contents_here(db, item)


def _contents_here(db: Session, item: LibraryItem) -> list[LibraryItem]:
    if item.case_type is not CaseType.SLIPCASE:
        return []
    here = (Whereabouts.IN_COLLECTION, Whereabouts.LOANED)
    return [copy for copy in library_item_repository.list_slipcase_contents(db, item.id) if copy.whereabouts in here]


def links(db: Session, item: LibraryItem) -> SlipcaseLinks:
    """Empty while the lab is off."""
    slipcase = None
    contents: list[LibraryItem] = []
    if (item.slipcase_copy_id is not None or is_slipcase(item)) and _lab_on(db):
        if item.slipcase_copy_id is not None:
            slipcase = library_item_repository.get_library_item(db, item.slipcase_copy_id)
        if is_slipcase(item):
            contents = library_item_repository.list_slipcase_contents(db, item.id)
    return SlipcaseLinks(slipcase=slipcase, contents=contents)


def list_slipcases(db: Session, platform_id: int) -> list[LibraryItem]:
    """The slipcases a copy on this platform can go in."""
    return library_item_repository.list_slipcase_candidates(db, platform_id, slipcases=True)


def list_copies(db: Session, platform_id: int) -> list[LibraryItem]:
    """The copies that can go in a slipcase on this platform, those already in one included."""
    return library_item_repository.list_slipcase_candidates(db, platform_id, slipcases=False)


def put_in(db: Session, item: LibraryItem, slipcase_id: int | None) -> None:
    """Keeps the copy in that slipcase, out of any other; None takes it out. Doesn't commit.
    Ignored while the lab is off."""
    if not _lab_on(db):
        return
    if slipcase_id is not None:
        _check_pair(item, _require_copy(db, slipcase_id))
    item.slipcase_copy_id = slipcase_id
    db.flush()


def set_contents(db: Session, slipcase_id: int, copy_ids: list[int]) -> LibraryItem:
    """Makes these copies exactly what's in the slipcase. A copy in another slipcase moves. All or
    nothing: one copy that can't go in changes none."""
    slipcase = _require_copy(db, slipcase_id)
    if not is_slipcase(slipcase):
        raise ConflictError("Only an owned physical copy with the Slipcase case can hold other copies")
    copies = [_require_copy(db, copy_id) for copy_id in dict.fromkeys(copy_ids)]
    for copy in copies:
        _check_pair(copy, slipcase)
    for copy in library_item_repository.list_slipcase_contents(db, slipcase.id):
        copy.slipcase_copy_id = None
    for copy in copies:
        copy.slipcase_copy_id = slipcase.id
    db.commit()
    db.refresh(slipcase)
    return slipcase


def clear_impossible_outer_slipcase(item: LibraryItem) -> None:
    """Only a physical copy that isn't a slipcase itself can come in an outer one."""
    if item.format is not MediaFormat.PHYSICAL or item.case_type is CaseType.SLIPCASE:
        item.outer_slipcase = False


def clear_impossible_links(db: Session, item: LibraryItem) -> None:
    """After a copy changed: takes it out of a slipcase it can't be in any more, and takes out of
    it whatever it can't hold any more. Doesn't commit."""
    if item.slipcase_copy_id is not None:
        slipcase = library_item_repository.get_library_item(db, item.slipcase_copy_id)
        if slipcase is None or _problem(item, slipcase) is not None:
            item.slipcase_copy_id = None
    for copy in library_item_repository.list_slipcase_contents(db, item.id):
        if _problem(copy, item) is not None:
            copy.slipcase_copy_id = None
    db.flush()


def _lab_on(db: Session) -> bool:
    return labs.is_enabled(db, labs.LAB_GAME_SHELF)


def _is_owned_physical(item: LibraryItem) -> bool:
    return item.status is LibraryStatus.OWNED and item.format is MediaFormat.PHYSICAL and item.platform_id is not None


def _problem(item: LibraryItem, slipcase: LibraryItem) -> str | None:
    """Why the copy can't be kept in the slipcase; None when it can."""
    if not is_slipcase(slipcase):
        return "That copy isn't an owned slipcase"
    if not _is_owned_physical(item):
        return "Only an owned physical copy can be kept in a slipcase"
    if item.case_type is CaseType.SLIPCASE:
        return "A slipcase can't be kept in another slipcase"
    if item.platform_id != slipcase.platform_id:
        return "A copy and its slipcase have to be on the same platform"
    return None


def _check_pair(item: LibraryItem, slipcase: LibraryItem) -> None:
    problem = _problem(item, slipcase)
    if problem is not None:
        raise ConflictError(problem)


def _require_copy(db: Session, copy_id: int) -> LibraryItem:
    item = library_item_repository.get_library_item(db, copy_id)
    if item is None:
        raise NotFoundError(f"Library item {copy_id} not found")
    return item
