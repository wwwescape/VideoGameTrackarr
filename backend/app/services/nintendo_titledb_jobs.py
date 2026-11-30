import asyncio
from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from app.models.labs import LAB_CONNECTORS
from app.repositories import connector_repository
from app.services import nintendo_titledb
from app.services.job_registry import JobDefinition

JOB_NINTENDO_TITLEDB = "nintendo_titledb"


def run(
    session_factory: Callable[[], Session],
    report_progress: Callable[[int, int], None] | None = None,
) -> dict[str, Any]:
    """Re-downloads the Nintendo title database NX Remote Launcher connectors resolve title
    IDs with (a few minutes; it changes as new games come out, so weekly is plenty). Reported in
    the usual job result shape, so its card shows the title count like any other run."""
    titles = asyncio.run(nintendo_titledb.refresh_index())
    return {"total": titles, "succeeded": titles, "failed": 0, "failures": []}


# Run and scheduled from the Nintendo Switch connector's page, never on its own (not when the lab
# is turned on, not the first time): only while the Connectors lab is on and the Switch connector
# is enabled, since nothing else reads the title list.
DEFINITION_NINTENDO_TITLEDB = JobDefinition(
    id=JOB_NINTENDO_TITLEDB,
    run=run,
    listed=False,
    lab=LAB_CONNECTORS,
    available=connector_repository.has_enabled_switch_connector,
)
