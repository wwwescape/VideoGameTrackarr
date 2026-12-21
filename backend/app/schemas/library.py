from datetime import date
from typing import Annotated

from pydantic import BeforeValidator, Field, StringConstraints
from sqlalchemy.orm import object_session

from app.models.itad import ItadPriceCache
from app.models.library import (
    CaseType,
    CopyCondition,
    LibraryItem,
    LibraryStatus,
    MediaFormat,
    PhysicalContents,
    RatingBoard,
    RomFile,
)
from app.models.platprices import PlatPricesCache
from app.schemas.base import CamelModel
from app.schemas.game import GameRefResponse, game_ref_from_orm
from app.schemas.whereabouts import (
    WhereaboutsCreateFields,
    WhereaboutsResponseFields,
    WhereaboutsUpdateFields,
    whereabouts_fields,
)
from app.services import bios_service, emulation_cores, slipcase_service, storefront_matching
from app.services.itad_service import is_library_item_itad_eligible
from app.services.platprices_service import is_library_item_platprices_eligible


class RomFileSummary(CamelModel):
    id: int
    label: str | None
    original_filename: str
    size_bytes: int
    extension: str
    is_archive: bool
    # Resolved at read time from emulation_cores.py — see RomFile's docstring for why this
    # isn't stored.
    playable: bool
    core: str | None
    unplayable_reason: emulation_cores.UnplayableReason | None
    # For MISSING_BIOS: which BIOS system (Settings → Emulation) needs a file uploaded.
    missing_bios_system: str | None = None
    # Plays in its own cross-origin-isolated tab instead of the in-app player (DOS, PSP).
    isolated: bool = False
    save_state_count: int = 0
    has_in_game_save: bool = False


def rom_summary_from_orm(rom: RomFile, ready_bios: frozenset[str] | None = None) -> RomFileSummary:
    item = rom.library_item
    if ready_bios is None:
        session = object_session(rom)
        ready_bios = bios_service.ready_systems(session) if session is not None else frozenset()
    core, reason = emulation_cores.resolve_playability(
        item.platform.slug if item.platform else None, rom.extension, rom.is_archive, ready_bios
    )
    playable = reason is None
    return RomFileSummary(
        id=rom.id,
        label=rom.label,
        original_filename=rom.original_filename,
        size_bytes=rom.size_bytes,
        extension=rom.extension,
        is_archive=rom.is_archive,
        playable=playable,
        core=core.core if core and playable else None,
        unplayable_reason=reason,
        missing_bios_system=core.bios_system if reason == emulation_cores.UnplayableReason.MISSING_BIOS else None,
        isolated=bool(core and core.requires_threads),
        save_state_count=len(rom.save_states),
        has_in_game_save=rom.sram_stored_filename is not None,
    )


def _blank_to_none(value: object) -> object:
    """Trims a text field; a blank one is stored as NULL (not set)."""
    if isinstance(value, str):
        return value.strip() or None
    return value


# Optional free-text copy fields (issue #71), trimmed, blank stored as NULL. Lengths match the
# library_items columns; the limit sits on the str arm only, so a blank value trimmed to None
# isn't length-checked.
PurchasedFrom = Annotated[Annotated[str, StringConstraints(max_length=100)] | None, BeforeValidator(_blank_to_none)]
ProductCode = Annotated[Annotated[str, StringConstraints(max_length=64)] | None, BeforeValidator(_blank_to_none)]
CopyLocation = Annotated[Annotated[str, StringConstraints(max_length=255)] | None, BeforeValidator(_blank_to_none)]


class CopyValuesResponse(CamelModel):
    """The Purchased from and Location values in use on owned copies, and the names copies,
    devices and accessories were loaned, sold or traded to."""

    purchased_from: list[str]
    locations: list[str]
    whereabouts_to: list[str] = []


class SlipcaseCopyResponse(CamelModel):
    """A slipcase, or a copy that is or can be kept in one."""

    copy_id: int
    game: GameRefResponse
    cover_url: str | None
    edition: str | None
    case_type: CaseType
    # The slipcase it's in now, if any.
    slipcase_copy_id: int | None


def slipcase_copy_from_orm(item: LibraryItem) -> SlipcaseCopyResponse:
    return SlipcaseCopyResponse(
        copy_id=item.id,
        game=game_ref_from_orm(item.game),
        cover_url=item.game.cover_url,
        edition=item.edition,
        case_type=item.case_type,
        slipcase_copy_id=item.slipcase_copy_id,
    )


class SlipcaseContentsRequest(CamelModel):
    copy_ids: list[int]


class LibraryItemResponse(WhereaboutsResponseFields):
    id: int
    game_id: int
    platform_id: int | None
    platform_name: str | None
    platform_slug: str | None
    region_id: int | None
    region_name: str | None
    status: LibraryStatus
    format: MediaFormat | None
    digital_storefront: str | None
    rating_board: RatingBoard | None
    edition: str | None
    price: float | None
    target_price: float | None
    track_for_sales: bool
    acquired_at: date | None
    notes: str | None
    case_type: CaseType
    outer_slipcase: bool
    condition: CopyCondition | None
    physical_contents: PhysicalContents | None
    media_count: int | None
    format_other: str | None
    purchased_from: str | None
    product_code: str | None
    location: str | None
    is_on_sale: bool
    sale_price_amount: float | None
    sale_price_currency: str | None
    sale_shop_name: str | None
    sale_cut: int | None
    roms: list[RomFileSummary] = []
    # The copy's cover (spineScanUrl: a full cover or the front alone), the Game Shelf spine cut
    # from a full one, and its edges as fractions of the cover's width.
    spine_scan_url: str | None = None
    spine_image_url: str | None = None
    spine_left: float | None = None
    spine_right: float | None = None
    # Game Shelf lab: the slipcase the copy is kept in, and what's inside when it is one. Empty
    # while the lab is off.
    slipcase: SlipcaseCopyResponse | None = None
    slipcase_contents: list[SlipcaseCopyResponse] = []


class SpineEdgesRequest(CamelModel):
    left: float
    right: float


def library_item_from_orm(
    item: LibraryItem,
    itad_cache: ItadPriceCache | None = None,
    platprices_cache: PlatPricesCache | None = None,
) -> LibraryItemResponse:
    session = object_session(item)
    ready_bios = bios_service.ready_systems(session) if item.roms and session is not None else frozenset()
    # Each row's platform determines at most one eligible provider — never both, since
    # itad_service/platprices_service's eligible-platform sets are disjoint by construction.
    # Gated on track_for_sales too (not just eligibility + a match) so this stays consistent
    # with insight_service.get_on_sale_game_ids' same gate — otherwise a stale cached price
    # from before tracking was turned off (or from the opt-in migration's backfill) would
    # keep showing "on sale" here even though the game-level badge everywhere else has
    # already gone dark for the same row.
    is_on_sale = False
    sale_price_amount: float | None = None
    sale_price_currency: str | None = None
    sale_shop_name: str | None = None
    sale_cut: int | None = None
    if item.track_for_sales and itad_cache is not None and is_library_item_itad_eligible(item):
        # ITAD can have several shops' deals live at once at different prices — only the
        # shop this row's own digital_storefront names is a deal this row can actually
        # redeem, not whichever shop happens to be globally cheapest (see
        # storefront_matching.find_deal).
        deal = storefront_matching.find_deal(itad_cache, item.digital_storefront)
        if deal is not None:
            is_on_sale = True
            sale_price_amount = deal.price_amount
            sale_price_currency = deal.price_currency
            sale_shop_name = deal.shop_name
            sale_cut = deal.cut
    elif (
        item.track_for_sales
        and platprices_cache is not None
        and is_library_item_platprices_eligible(item)
        and platprices_cache.current_price_amount is not None
    ):
        # PlatPrices only ever covers the PlayStation Store — no multi-shop ambiguity to
        # resolve, so its aggregate current_* fields are always the right ones to use.
        is_on_sale = True
        sale_price_amount = platprices_cache.current_price_amount
        sale_price_currency = platprices_cache.current_price_currency
        sale_shop_name = platprices_cache.current_shop_name
        sale_cut = platprices_cache.current_cut

    links = slipcase_service.links(session, item) if session is not None else None
    return LibraryItemResponse(
        slipcase=slipcase_copy_from_orm(links.slipcase) if links and links.slipcase else None,
        slipcase_contents=[slipcase_copy_from_orm(copy) for copy in links.contents] if links else [],
        **whereabouts_fields(item),
        id=item.id,
        game_id=item.game_id,
        platform_id=item.platform_id,
        platform_name=item.platform.name if item.platform else None,
        platform_slug=item.platform.slug if item.platform else None,
        region_id=item.region_id,
        region_name=item.region.name if item.region else None,
        status=item.status,
        format=item.format,
        digital_storefront=item.digital_storefront,
        rating_board=item.rating_board,
        edition=item.edition,
        price=item.price,
        target_price=item.target_price,
        track_for_sales=item.track_for_sales,
        acquired_at=item.acquired_at,
        notes=item.notes,
        case_type=item.case_type,
        outer_slipcase=item.outer_slipcase,
        condition=item.condition,
        spine_scan_url=item.spine_scan_url,
        spine_image_url=item.spine_image_url,
        spine_left=item.spine_left,
        spine_right=item.spine_right,
        physical_contents=item.physical_contents,
        media_count=item.media_count,
        format_other=item.format_other,
        purchased_from=item.purchased_from,
        product_code=item.product_code,
        location=item.location,
        is_on_sale=is_on_sale,
        sale_price_amount=sale_price_amount,
        sale_price_currency=sale_price_currency,
        sale_shop_name=sale_shop_name,
        sale_cut=sale_cut,
        roms=[rom_summary_from_orm(rom, ready_bios) for rom in item.roms],
    )


class LibraryItemCreateRequest(WhereaboutsCreateFields):
    status: LibraryStatus
    platform_id: int | None = None
    region_id: int | None = None
    format: MediaFormat | None = None
    digital_storefront: str | None = None
    rating_board: RatingBoard | None = None
    edition: str | None = None
    price: float | None = None
    target_price: float | None = None
    track_for_sales: bool = False
    acquired_at: date | None = None
    notes: str | None = None
    case_type: CaseType = CaseType.STANDARD
    # The copy's own case comes in a cardboard sleeve. Turned off for a digital copy or a slipcase.
    outer_slipcase: bool = False
    condition: CopyCondition | None = None
    physical_contents: PhysicalContents | None = None
    media_count: int | None = Field(default=None, ge=1, le=99)
    format_other: str | None = Field(default=None, max_length=100)
    purchased_from: PurchasedFrom = None
    product_code: ProductCode = None
    location: CopyLocation = None
    # Game Shelf lab: the slipcase to keep the copy in; ignored while the lab is off.
    slipcase_copy_id: int | None = None


class LibraryItemUpdateRequest(WhereaboutsUpdateFields):
    status: LibraryStatus | None = None
    platform_id: int | None = None
    region_id: int | None = None
    format: MediaFormat | None = None
    digital_storefront: str | None = None
    rating_board: RatingBoard | None = None
    edition: str | None = None
    price: float | None = None
    target_price: float | None = None
    track_for_sales: bool | None = None
    acquired_at: date | None = None
    notes: str | None = None
    case_type: CaseType | None = None
    outer_slipcase: bool | None = None
    condition: CopyCondition | None = None
    physical_contents: PhysicalContents | None = None
    media_count: int | None = Field(default=None, ge=1, le=99)
    format_other: str | None = Field(default=None, max_length=100)
    purchased_from: PurchasedFrom = None
    product_code: ProductCode = None
    location: CopyLocation = None
    slipcase_copy_id: int | None = None
