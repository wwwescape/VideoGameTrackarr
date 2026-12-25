"""A physical copy's cover (the scan of its case insert), and the Game Shelf spine cut from it.

The cover is stored in the copy's spine_scan_url (the column keeps its first name). Two shapes
are accepted, told apart by width / height:

- a full cover (back + spine + front laid flat, landscape): the one the app promotes. Besides
  the cover, the spine is cut from it between two edges when the copy's platform has a case on
  the Game Shelf. The first edges are a centred strip as wide as the platform's case spine
  (Game_Cases.csv) at the scan's scale; the copy dialog's picker (Game Shelf lab) moves them.
- the front cover alone (portrait): kept as the cover, with no spine.

A copy in a slipcase (a box set, or one with an outer slipcase) has the slipcase's cover: the same
two shapes, with room for a much wider spine. Its first edges are as wide as the box is worked out
to be from what's inside, and the spine's proportions (spine_aspect) set the width the shelf draws.
A slipcase's scan often has a second spine after the front (back, spine, front, spine). The first
edges then go on the one between the back and the front (see second_spine_edges).

A spine on its own isn't accepted: a full cover gives the spine and, later, the case's other
faces. The cover is any physical copy's (no lab); picking the spine is the Game Shelf lab's.

Both are shrunk to at most SCAN_MAX_HEIGHT and re-encoded as JPEG, which drops every bit of
metadata. The shelf only ever loads the cut spine (at most SPINE_HEIGHT tall), never the
cover. Files are named by a fresh UUID, so a re-cut spine never collides with a cached old
one; the old file goes once the change commits.
"""

import uuid
import warnings
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.models.library import LibraryItem, MediaFormat
from app.repositories import library_item_repository

# The folders are read from upload_service at call time, so tests can point them elsewhere.
from app.services import game_case_service, slipcase_service, upload_service
from app.services.document_files import _IMAGE_DECODE_LOCK, _to_srgb
from app.services.exceptions import NotFoundError
from app.services.upload_service import CASE_SCANS_URL_PREFIX, CASE_SPINES_URL_PREFIX

# A 600 dpi PNG of a whole insert can be tens of MB.
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
# Refused before decoding (a decompression bomb); a 600 dpi scan of the largest insert is ~40 MP.
MAX_PIXELS = 100_000_000
ALLOWED_FORMATS = ["JPEG", "PNG", "WEBP"]
# Below this the spine's text is a blur.
MIN_HEIGHT = 1000
SCAN_MAX_HEIGHT = 3000
SPINE_HEIGHT = 1000
JPEG_QUALITY = 90
# Width / height of a wrap-around insert: from a PS Vita card case's (~1.35) to a Switch's
# (~1.85), with room for scans that keep a margin.
WRAP_MIN_RATIO = 1.3
WRAP_MAX_RATIO = 2.1
# Width / height of a front cover alone: from a Switch case's (~0.62) to a square CD jewel
# case's, with room for scans that keep a margin.
FRONT_MIN_RATIO = 0.5
FRONT_MAX_RATIO = 1.1
# Picked edges: the spine must keep at least this share of the scan's width, and at most this.
MIN_EDGE_GAP = 0.01
MAX_EDGE_GAP = 0.3
# The same for a slipcase: a set of wide boxes in a short case (three Game Boy games) is about 2.3
# times as wide as it's tall.
SLIPCASE_WRAP_MAX_RATIO = 3.0
SLIPCASE_MAX_EDGE_GAP = 0.5
# About how wide each case's front is for its height (the Case column of Game_Cases.csv), to tell
# whether a slipcase's scan has room for a second spine. A case not listed is never checked.
CASE_FRONT_RATIOS = {
    "Blu-ray case": 0.79,
    "CD jewel case": 1.13,
    "DVD case": 0.71,
    "Game Boy Advance box": 1.0,
    "Game Boy box": 1.0,
    "GameCube case": 0.71,
    "Games for Windows DVD case": 0.71,
    "Nintendo 3DS case": 0.91,
    "Nintendo DS case": 0.91,
    "Nintendo Switch 2 case": 0.62,
    "Nintendo Switch case": 0.62,
    "PS Vita case": 0.77,
    "Sega Saturn case": 0.66,
    "Sega clamshell case": 0.72,
    "UMD case": 0.59,
    "Wii U case": 0.79,
}

_PENDING_KEY = "copy_spine_files_to_delete"


class SpineScanError(ValueError):
    """An upload or edge change that can't be used — 400 with this message."""


def _require_copy(db: Session, item_id: int) -> LibraryItem:
    item = library_item_repository.get_library_item(db, item_id)
    if item is None:
        raise NotFoundError(f"Library item {item_id} not found")
    if item.format is not MediaFormat.PHYSICAL:
        raise SpineScanError("Only physical copies have a cover")
    return item


def _open(raw: bytes) -> Image.Image:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            image = Image.open(BytesIO(raw), formats=ALLOWED_FORMATS)
            width, height = image.size
            if width * height > MAX_PIXELS:
                raise SpineScanError("This image is too large (over 100 megapixels)")
            image.load()
    except SpineScanError:
        raise
    except Image.DecompressionBombError as exc:
        raise SpineScanError("This image is too large (over 100 megapixels)") from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise SpineScanError("Not a supported image (use JPEG, PNG or WebP)") from exc
    turned = ImageOps.exif_transpose(image) or image
    image = _to_srgb(turned)
    return image.convert("RGB")


def _folders() -> tuple[tuple[str, Path], tuple[str, Path]]:
    """(url prefix, folder) of the scans, then of the spines."""
    return (
        (CASE_SCANS_URL_PREFIX, upload_service.CASE_SCANS_DIR),
        (CASE_SPINES_URL_PREFIX, upload_service.CASE_SPINES_DIR),
    )


def _save_scan(image: Image.Image) -> str:
    return _save(image, upload_service.CASE_SCANS_DIR, CASE_SCANS_URL_PREFIX)


def _save_spine(image: Image.Image) -> str:
    return _save(image, upload_service.CASE_SPINES_DIR, CASE_SPINES_URL_PREFIX)


def _save(image: Image.Image, directory: Path, url_prefix: str) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    image.save(directory / filename, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return f"{url_prefix}{filename}"


def _shrink_to_height(image: Image.Image, height: int) -> Image.Image:
    """Never enlarges."""
    if image.height <= height:
        return image
    width = max(1, round(image.width * height / image.height))
    return image.resize((width, height), Image.Resampling.LANCZOS)


def _cut_spine(scan: Image.Image, left: float, right: float) -> Image.Image:
    box = (round(scan.width * left), 0, max(round(scan.width * right), round(scan.width * left) + 1), scan.height)
    return _shrink_to_height(scan.crop(box), SPINE_HEIGHT)


def _aspect(scan: Image.Image, left: float, right: float) -> float:
    return round((right - left) * scan.width / scan.height, 4)


def suggested_edges(
    scan_width: int, scan_height: int, height_mm: float, spine_mm: float, max_gap: float = MAX_EDGE_GAP
) -> tuple[float, float]:
    """A centred strip as wide as the case's spine at the scan's scale (scan height = case
    height). Never narrower or wider than the edges allow."""
    share = (spine_mm * scan_height / height_mm) / scan_width
    share = min(max(share, MIN_EDGE_GAP), max_gap)
    return round(0.5 - share / 2, 4), round(0.5 + share / 2, 4)


def second_spine_edges(
    scan_width: int, scan_height: int, height_mm: float, spine_mm: float, front_mm: float
) -> tuple[float, float] | None:
    """The spine between the back and the front on a slipcase's scan that ends with a second
    spine, or None when it has only one. Sizes are the box's, spine_mm worked out from what's inside.

    Whatever the back and front don't take up is either one spine or two equal ones: the nearer to
    spine_mm wins. With two, the scan's middle is where the front starts."""
    spines_mm = height_mm * scan_width / scan_height - 2 * front_mm
    # Three quarters is halfway between one spine and half of it. Also None when nothing is left over.
    if spine_mm >= spines_mm * 0.75:
        return None
    share = (spines_mm / 2 * scan_height / height_mm) / scan_width
    share = min(max(share, MIN_EDGE_GAP), SLIPCASE_MAX_EDGE_GAP)
    return round(0.5 - share, 4), 0.5


def _local_path(url: str | None, prefix: str, directory: Path) -> Path | None:
    if not url or not url.startswith(prefix):
        return None
    name = url.removeprefix(prefix)
    if not name or Path(name).name != name or name in (".", ".."):
        return None
    return directory / name


def is_spine_upload(url: str | None, scan: bool) -> bool:
    """Whether url is a file this service made (a plain name in the right folder), for a
    restore deciding whether to trust a backup's value."""
    prefix, directory = _folders()[0 if scan else 1]
    return _local_path(url, prefix, directory) is not None


def _file_urls(item: LibraryItem) -> list[str]:
    return [url for url in (item.spine_scan_url, item.spine_image_url) if url]


def _clear(item: LibraryItem) -> list[str]:
    old = _file_urls(item)
    item.spine_scan_url = None
    item.spine_image_url = None
    item.spine_left = None
    item.spine_right = None
    item.spine_aspect = None
    return old


def is_full_cover(width: int, height: int, boxed: bool = False) -> bool:
    return WRAP_MIN_RATIO <= width / height <= (SLIPCASE_WRAP_MAX_RATIO if boxed else WRAP_MAX_RATIO)


def _max_gap(boxed: bool) -> float:
    return SLIPCASE_MAX_EDGE_GAP if boxed else MAX_EDGE_GAP


def upload_scan(db: Session, item_id: int, raw: bytes) -> LibraryItem:
    item = _require_copy(db, item_id)
    cases = game_case_service.shown_cases_by_platform(db, [item.platform_id]) if item.platform_id else {}
    # No case on the shelf (a cartridge-only platform, say): the cover is kept with no spine.
    case = cases.get(item.platform_id) if item.platform_id else None
    boxed = slipcase_service.is_boxed(item)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise SpineScanError("The image is larger than 50 MB")

    with _IMAGE_DECODE_LOCK:
        image = _open(raw)
        width, height = image.size
        if height < MIN_HEIGHT:
            raise SpineScanError(f"The image must be at least {MIN_HEIGHT} pixels tall (this one is {height})")
        ratio = width / height
        full = is_full_cover(width, height, boxed)
        if not full and is_full_cover(width, height, boxed=True):
            raise SpineScanError(
                "This image is too wide for a normal case's cover. If it's a slipcase's, mark the copy as a "
                "slipcase and save it first"
            )
        if not full and not FRONT_MIN_RATIO <= ratio <= FRONT_MAX_RATIO:
            raise SpineScanError("Use the full cover (back, spine and front laid flat) or the front cover")
        new_urls: list[str] = []
        spine_url: str | None = None
        left: float | None = None
        right: float | None = None
        aspect: float | None = None
        try:
            scan = _shrink_to_height(image, SCAN_MAX_HEIGHT)
            del image
            scan_url = _save_scan(scan)
            new_urls.append(scan_url)
            if full and case is not None:
                size = (case.height_mm, case.spine_mm)
                if boxed:
                    size = slipcase_service.box_size_mm(db, item, *size)
                left, right = suggested_edges(scan.width, scan.height, *size, max_gap=_max_gap(boxed))
                front_ratio = CASE_FRONT_RATIOS.get(case.case_label)
                if boxed and front_ratio is not None and not slipcase_service.is_empty_set(db, item):
                    front_mm = front_ratio * case.height_mm + 2 * slipcase_service.SLIPCASE_WALL_MM
                    left, right = second_spine_edges(scan.width, scan.height, *size, front_mm) or (left, right)
                aspect = _aspect(scan, left, right)
                spine_url = _save_spine(_cut_spine(scan, left, right))
                new_urls.append(spine_url)
        except BaseException:
            for url in new_urls:
                upload_service.delete_if_local_upload(url)
            raise

    old = _clear(item)
    item.spine_scan_url = scan_url
    item.spine_image_url = spine_url
    item.spine_left = left
    item.spine_right = right
    item.spine_aspect = aspect
    delete_after_commit(db, old)
    db.commit()
    db.refresh(item)
    return item


def set_edges(db: Session, item_id: int, left: float, right: float) -> LibraryItem:
    item = _require_copy(db, item_id)
    path = _local_path(item.spine_scan_url, *_folders()[0])
    if path is None:
        raise SpineScanError("This copy has no cover to pick a spine from")
    boxed = slipcase_service.is_boxed(item)
    if not (0 <= left < right <= 1) or not (MIN_EDGE_GAP <= right - left <= _max_gap(boxed)):
        raise SpineScanError("Those spine edges don't fit the scan")
    if not path.is_file():
        raise SpineScanError("The scan's file is missing; upload it again")
    with _IMAGE_DECODE_LOCK, Image.open(path) as scan:
        if not is_full_cover(*scan.size, boxed):
            if is_full_cover(*scan.size, boxed=True):
                raise SpineScanError("This cover is a slipcase's; upload the case's own full cover")
            raise SpineScanError("This cover is the front only; upload the full cover to pick a spine")
        scan.load()
        aspect = _aspect(scan, left, right)
        spine_url = _save_spine(_cut_spine(scan.convert("RGB"), left, right))
    old_spine = item.spine_image_url
    item.spine_image_url = spine_url
    item.spine_left = left
    item.spine_right = right
    item.spine_aspect = aspect
    delete_after_commit(db, [old_spine] if old_spine else [])
    db.commit()
    db.refresh(item)
    return item


def remove_scan(db: Session, item_id: int) -> LibraryItem:
    item = library_item_repository.get_library_item(db, item_id)
    if item is None:
        raise NotFoundError(f"Library item {item_id} not found")
    delete_after_commit(db, _clear(item))
    db.commit()
    db.refresh(item)
    return item


def delete_for_copy(db: Session, item: LibraryItem) -> None:
    """A copy being deleted: its files go once that commits."""
    delete_after_commit(db, _file_urls(item))


def clear_if_not_physical(db: Session, item: LibraryItem) -> None:
    """A copy changed to digital (or anything not physical) has no case: its cover goes."""
    if item.format is not MediaFormat.PHYSICAL and _file_urls(item):
        delete_after_commit(db, _clear(item))


def urls_for_games(db: Session, game_ids) -> list[str]:
    """Every spine file of these games' copies, before a bulk delete of them."""
    rows = db.execute(
        select(LibraryItem.spine_scan_url, LibraryItem.spine_image_url).where(LibraryItem.game_id.in_(game_ids))
    )
    return [url for row in rows for url in row if url]


def prune_orphans(db: Session) -> None:
    """Removes every file in the two folders no copy points at — after a restore, which
    replaces every copy (a file the restored rows still use stays)."""
    rows = db.execute(select(LibraryItem.spine_scan_url, LibraryItem.spine_image_url))
    used = {url for row in rows for url in row if url}
    for prefix, directory in _folders():
        if not directory.is_dir():
            continue
        for entry in directory.iterdir():
            if entry.is_file() and f"{prefix}{entry.name}" not in used:
                entry.unlink(missing_ok=True)


def delete_after_commit(db: Session, urls: list[str]) -> None:
    """The files go once the session's transaction commits, and stay if it rolls back."""
    if urls:
        db.info.setdefault(_PENDING_KEY, []).extend(urls)


@event.listens_for(Session, "after_commit")
def _delete_pending(session: Session) -> None:
    for url in session.info.pop(_PENDING_KEY, None) or []:
        upload_service.delete_if_local_upload(url)


@event.listens_for(Session, "after_rollback")
def _forget_pending(session: Session) -> None:
    session.info.pop(_PENDING_KEY, None)
