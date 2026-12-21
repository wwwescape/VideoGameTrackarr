from app.models.library import CaseType
from app.schemas.base import CamelModel
from app.schemas.game_case import GameCaseLookResponse, game_case_look
from app.services.game_shelf_service import Shelf


class ShelfPlatformResponse(CamelModel):
    """A platform on the shelf and the case its games are drawn in. Nothing private in it, so
    the share page's shelf sends the same."""

    id: int
    name: str
    slug: str | None
    # The short name the logo band shows when the case has no logo file.
    abbreviation: str | None
    logo_url: str | None
    case: GameCaseLookResponse


class SlipcaseContentResponse(CamelModel):
    """A game's copy inside a slipcase."""

    game_id: int
    uuid: str
    slug: str | None
    name: str
    # Which case it's in, so the slipcase is drawn wide enough.
    case_type: CaseType
    outer_slipcase: bool = False
    spine_aspect: float | None = None
    on_loan: bool = False
    loaned_to: str | None = None


class ShelfCaseResponse(CamelModel):
    """One case on the Game Shelf: one physical copy you own (two for a copy that came with a
    standard case and a separate Steelbook), a slipcase standing for the copies inside it, or one
    copy's own outer slipcase."""

    game_id: int
    uuid: str
    slug: str | None
    name: str
    platform_id: int
    steelbook: bool
    # The copy is on loan (drawn dimmed), and to whom when known.
    on_loan: bool = False
    loaned_to: str | None = None
    copy_id: int
    # Game Shelf lab: the copy's real spine; NULL draws the case's own.
    spine_image_url: str | None = None
    slipcase: bool = False
    # The copy's own case type: what an outer slipcase has inside.
    case_type: CaseType
    # A slipcase's own spine's width over its height: how wide it's drawn.
    spine_aspect: float | None = None
    contents: list[SlipcaseContentResponse] = []


class GameShelfResponse(CamelModel):
    # In the requested sort order.
    cases: list[ShelfCaseResponse]
    platforms: list[ShelfPlatformResponse]


class PublicSlipcaseContentResponse(CamelModel):
    game_id: int
    name: str
    case_type: CaseType
    outer_slipcase: bool = False
    spine_aspect: float | None = None
    on_loan: bool = False


# The share page's shelf: which platform each game is on, whether it's a Steelbook, whether
# it's out on loan and its real spine if scanned, so the case is drawn as it stands on your
# shelf; nothing else about your copies (never who has it, nor the copy's id).
class PublicShelfCaseResponse(CamelModel):
    game_id: int
    name: str
    platform_id: int
    steelbook: bool
    on_loan: bool = False
    spine_image_url: str | None = None
    slipcase: bool = False
    # The copy's own case type: what an outer slipcase has inside.
    case_type: CaseType
    # A slipcase's own spine's width over its height: how wide it's drawn.
    spine_aspect: float | None = None
    contents: list[PublicSlipcaseContentResponse] = []


class PublicGameShelfResponse(CamelModel):
    cases: list[PublicShelfCaseResponse]
    platforms: list[ShelfPlatformResponse]


def _platforms(shelf: Shelf) -> list[ShelfPlatformResponse]:
    return [
        ShelfPlatformResponse(
            id=entry.platform.id,
            name=entry.platform.name,
            slug=entry.platform.slug,
            abbreviation=entry.platform.abbreviation,
            logo_url=entry.platform.logo_url,
            case=game_case_look(entry.case),
        )
        for entry in shelf.platforms
    ]


def game_shelf_response(shelf: Shelf) -> GameShelfResponse:
    return GameShelfResponse(
        cases=[ShelfCaseResponse.model_validate(case, from_attributes=True) for case in shelf.cases],
        platforms=_platforms(shelf),
    )


def public_game_shelf_response(shelf: Shelf) -> PublicGameShelfResponse:
    return PublicGameShelfResponse(
        cases=[
            PublicShelfCaseResponse(
                game_id=case.game_id,
                name=case.name,
                platform_id=case.platform_id,
                steelbook=case.steelbook,
                on_loan=case.on_loan,
                spine_image_url=case.spine_image_url,
                slipcase=case.slipcase,
                case_type=case.case_type,
                spine_aspect=case.spine_aspect,
                contents=[
                    PublicSlipcaseContentResponse(
                        game_id=content.game_id,
                        name=content.name,
                        case_type=content.case_type,
                        outer_slipcase=content.outer_slipcase,
                        spine_aspect=content.spine_aspect,
                        on_loan=content.on_loan,
                    )
                    for content in case.contents
                ],
            )
            for case in shelf.cases
        ],
        platforms=_platforms(shelf),
    )
