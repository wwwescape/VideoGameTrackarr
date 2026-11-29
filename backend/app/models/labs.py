from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin


class LabFeature(TimestampMixin, Base):
    """Settings > Labs: an experimental feature turned on or off for the whole app (the share
    page included). A lab with no row is off. The known labs live in app/services/labs.py."""

    __tablename__ = "lab_features"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


# Defined here rather than only in app/services/labs.py because repositories gate on it in SQL
# (game_repository's manual add-on links), and they can't import the services layer.
LAB_LINKED_ADDONS = "linked_addons"
# Local player counts set by hand or filled in from PCGamingWiki/Steam: the Players filter
# only uses them while the lab is on (game_repository).
LAB_LOCAL_PLAYER_COUNTS = "local_player_counts"
# Other software (a script, a Switch, a CSV file) syncing games in through /api/connect: its
# routes, jobs and startup work only run while the lab is on (connector_service, main.py).
LAB_CONNECTORS = "connectors"
