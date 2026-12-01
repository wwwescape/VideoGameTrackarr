from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin


class EpicLibraryEntry(TimestampMixin, Base):
    """One row per Epic Games Store game the connected account owns, cached from Epic's
    library and catalog. Same role as GogLibraryEntry: the Epic game -> IGDB game match cache
    (game_id null = not matched yet, or IGDB has no Epic mapping for it) and the bookkeeping
    for the Epic Store Sync page. Keyed by the catalog item id; the namespace and product id
    are kept because IGDB files some Epic games under one of those instead. No playtime and
    no wishlist: Epic Store Sync only ever adds owned copies (see epic_service.py)."""

    __tablename__ = "epic_library_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    epic_catalog_item_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    epic_namespace: Mapped[str] = mapped_column(String(64), nullable=False)
    epic_product_id: Mapped[str | None] = mapped_column(String(64))
    epic_name: Mapped[str] = mapped_column(String(255), nullable=False)
    # The catalog's box art, for "Add as custom game" on an unmatched entry.
    epic_cover_url: Mapped[str | None] = mapped_column(String(1024))
    game_id: Mapped[int | None] = mapped_column(ForeignKey("games.id"), index=True)
    dismissed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    # The platform Epic's catalog tags decided for this title (mobile-only / Mac-only),
    # re-resolved on every import — null means the tags didn't decide, so the picked/
    # default Epic sync platform governs at sync time (see epic_service.py).
    platform_id: Mapped[int | None] = mapped_column(ForeignKey("platforms.id"), index=True)

    game: Mapped["Game | None"] = relationship()  # noqa: F821
    platform: Mapped["Platform | None"] = relationship()  # noqa: F821
