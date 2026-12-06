"""use full PlayStation names for curated Sony reference entries

Revision ID: e2a4c6b8d0f1
Revises: d1f3a5b7c9e2
Create Date: 2026-12-06 19:00:00.000000

The seed migration 56b03c3c66b8 baked in short names for 28 Sony entries ("Sony PS Eye
Camera", "Sony PS4 Pro", "Sony PSP UMD"), while docs/data/hardware/ and the curated images
use the full ones ("Sony PlayStation Eye Camera"). Images are found by slugify(official_name),
and d0f2b4c6e8a3 set manual links by the full names, so on every install these entries showed
no image and no manual. This renames them to the CSV's official name, artefact and summary
and fills the manual link the CSV gives.

A database that also holds the full-named row (the import script was run against it) keeps
that row: devices and accessories pointing at the short-named one move over and the short
row goes. A device or accessory whose own name (and, for accessories, summary) is still the
seeded short text is renamed with it; edited ones are left alone.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e2a4c6b8d0f1"
down_revision: str | None = "d1f3a5b7c9e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# old_name/old_artefact/old_summary as 56b03c3c66b8 seeded them; new_* and manual_url from the CSV.
RENAMES = [
    {
        "old_name": "Sony PS2 Game Disc",
        "new_name": "Sony PlayStation 2 Game Disc",
        "old_artefact": "PS2 Game Disc",
        "new_artefact": "PlayStation 2 Game Disc",
        "old_summary": "The PS2 Game Disc is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "new_summary": "The PlayStation 2 Game Disc is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS2 Memory Card",
        "new_name": "Sony PlayStation 2 Memory Card",
        "old_artefact": "PS2 Memory Card",
        "new_artefact": "PlayStation 2 Memory Card",
        "old_summary": "The PS2 Memory Card is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation 2 Memory Card is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS2 Multitap",
        "new_name": "Sony PlayStation 2 Multitap",
        "old_artefact": "PS2 Multitap",
        "new_artefact": "PlayStation 2 Multitap",
        "old_summary": "The PS2 Multitap is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation 2 Multitap is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS2 Network Adaptor",
        "new_name": "Sony PlayStation 2 Network Adaptor",
        "old_artefact": "PS2 Network Adaptor",
        "new_artefact": "PlayStation 2 Network Adaptor",
        "old_summary": "The PS2 Network Adaptor is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation 2 Network Adaptor is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS2 Slim",
        "new_name": "Sony PlayStation 2 Slim",
        "old_artefact": "PS2 Slim",
        "new_artefact": "PlayStation 2 Slim",
        "old_summary": "The PS2 Slim is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "new_summary": "The PlayStation 2 Slim is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PlayStation Media Remote (PS2)",
        "new_name": "Sony PlayStation Media Remote (PlayStation 2)",
        "old_artefact": "PlayStation Media Remote (PS2)",
        "new_artefact": "PlayStation Media Remote (PlayStation 2)",
        "old_summary": "The PlayStation Media Remote (PS2) is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "new_summary": "The PlayStation Media Remote (PlayStation 2) is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "manual_url": None,
    },
    {
        "old_name": "Sony Blu-ray Disc Remote (PS3)",
        "new_name": "Sony Blu-ray Disc Remote (PlayStation 3)",
        "old_artefact": "Blu-ray Disc Remote (PS3)",
        "new_artefact": "Blu-ray Disc Remote (PlayStation 3)",
        "old_summary": "The Blu-ray Disc Remote (PS3) is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "new_summary": "The Blu-ray Disc Remote (PlayStation 3) is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS Eye Camera",
        "new_name": "Sony PlayStation Eye Camera",
        "old_artefact": "PS Eye Camera",
        "new_artefact": "PlayStation Eye Camera",
        "old_summary": "The PS Eye Camera is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation Eye Camera is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS Move Motion Controller",
        "new_name": "Sony PlayStation Move Motion Controller",
        "old_artefact": "PS Move Motion Controller",
        "new_artefact": "PlayStation Move Motion Controller",
        "old_summary": "The PS Move Motion Controller is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "new_summary": "The PlayStation Move Motion Controller is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "manual_url": "https://www.playstation.com/en-us/support/hardware/manuals/",
    },
    {
        "old_name": "Sony PS Move Navigation Controller",
        "new_name": "Sony PlayStation Move Navigation Controller",
        "old_artefact": "PS Move Navigation Controller",
        "new_artefact": "PlayStation Move Navigation Controller",
        "old_summary": "The PS Move Navigation Controller is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "new_summary": "The PlayStation Move Navigation Controller is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS Move Sharp Shooter",
        "new_name": "Sony PlayStation Move Sharp Shooter",
        "old_artefact": "PS Move Sharp Shooter",
        "new_artefact": "PlayStation Move Sharp Shooter",
        "old_summary": "The PS Move Sharp Shooter is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation Move Sharp Shooter is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS Move Shooting Attachment",
        "new_name": "Sony PlayStation Move Shooting Attachment",
        "old_artefact": "PS Move Shooting Attachment",
        "new_artefact": "PlayStation Move Shooting Attachment",
        "old_summary": "The PS Move Shooting Attachment is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation Move Shooting Attachment is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS3 Game Disc",
        "new_name": "Sony PlayStation 3 Game Disc",
        "old_artefact": "PS3 Game Disc",
        "new_artefact": "PlayStation 3 Game Disc",
        "old_summary": "The PS3 Game Disc is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "new_summary": "The PlayStation 3 Game Disc is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS3 Slim",
        "new_name": "Sony PlayStation 3 Slim",
        "old_artefact": "PS3 Slim",
        "new_artefact": "PlayStation 3 Slim",
        "old_summary": "The PS3 Slim is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "new_summary": "The PlayStation 3 Slim is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "manual_url": "https://manuals.playstation.net/document/en/ps3/current/",
    },
    {
        "old_name": "Sony PS3 Super Slim",
        "new_name": "Sony PlayStation 3 Super Slim",
        "old_artefact": "PS3 Super Slim",
        "new_artefact": "PlayStation 3 Super Slim",
        "old_summary": "The PS3 Super Slim is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "new_summary": "The PlayStation 3 Super Slim is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "manual_url": "https://manuals.playstation.net/document/en/ps3/current/",
    },
    {
        "old_name": "Sony PS VR Aim Controller",
        "new_name": "Sony PlayStation VR Aim Controller",
        "old_artefact": "PS VR Aim Controller",
        "new_artefact": "PlayStation VR Aim Controller",
        "old_summary": "The PS VR Aim Controller is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "new_summary": "The PlayStation VR Aim Controller is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "manual_url": "https://www.playstation.com/en-us/support/hardware/manuals/",
    },
    {
        "old_name": "Sony PS VR Processor Unit",
        "new_name": "Sony PlayStation VR Processor Unit",
        "old_artefact": "PS VR Processor Unit",
        "new_artefact": "PlayStation VR Processor Unit",
        "old_summary": "The PS VR Processor Unit is an official PlayStation virtual reality accessory that delivers immersive gaming experiences through head tracking and dedicated controllers. It expands the PlayStation ecosystem with VR gameplay.",
        "new_summary": "The PlayStation VR Processor Unit is an official PlayStation virtual reality accessory that delivers immersive gaming experiences through head tracking and dedicated controllers. It expands the PlayStation ecosystem with VR gameplay.",
        "manual_url": "https://www.playstation.com/en-us/support/hardware/manuals/",
    },
    {
        "old_name": "Sony PS4 Pro",
        "new_name": "Sony PlayStation 4 Pro",
        "old_artefact": "PS4 Pro",
        "new_artefact": "PlayStation 4 Pro",
        "old_summary": "The PS4 Pro is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "new_summary": "The PlayStation 4 Pro is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "manual_url": "https://manuals.playstation.net/document/en/ps4/",
    },
    {
        "old_name": "Sony PS4 Slim",
        "new_name": "Sony PlayStation 4 Slim",
        "old_artefact": "PS4 Slim",
        "new_artefact": "PlayStation 4 Slim",
        "old_summary": "The PS4 Slim is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "new_summary": "The PlayStation 4 Slim is an official Sony PlayStation console that formed part of the PlayStation family. It introduced new hardware capabilities and a library of exclusive and third-party games while remaining one of the defining systems of its generation.",
        "manual_url": "https://manuals.playstation.net/document/en/ps4/",
    },
    {
        "old_name": "Sony PlayStation Media Remote (PS4)",
        "new_name": "Sony PlayStation Media Remote (PlayStation 4)",
        "old_artefact": "PlayStation Media Remote (PS4)",
        "new_artefact": "PlayStation Media Remote (PlayStation 4)",
        "old_summary": "The PlayStation Media Remote (PS4) is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "new_summary": "The PlayStation Media Remote (PlayStation 4) is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PS VR2 Sense Controller (Left)",
        "new_name": "Sony PlayStation VR2 Sense Controller (Left)",
        "old_artefact": "PS VR2 Sense Controller (Left)",
        "new_artefact": "PlayStation VR2 Sense Controller (Left)",
        "old_summary": "The PS VR2 Sense Controller (Left) is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "new_summary": "The PlayStation VR2 Sense Controller (Left) is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "manual_url": "https://www.playstation.com/en-us/support/hardware/manuals/",
    },
    {
        "old_name": "Sony PS VR2 Sense Controller (Right)",
        "new_name": "Sony PlayStation VR2 Sense Controller (Right)",
        "old_artefact": "PS VR2 Sense Controller (Right)",
        "new_artefact": "PlayStation VR2 Sense Controller (Right)",
        "old_summary": "The PS VR2 Sense Controller (Right) is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "new_summary": "The PlayStation VR2 Sense Controller (Right) is an official PlayStation controller designed to provide responsive and comfortable gameplay. It introduced features appropriate to its generation while maintaining compatibility with supported PlayStation hardware.",
        "manual_url": "https://www.playstation.com/en-us/support/hardware/manuals/",
    },
    {
        "old_name": "Sony PS VR2 Sense Controller Charging Station",
        "new_name": "Sony PlayStation VR2 Sense Controller Charging Station",
        "old_artefact": "PS VR2 Sense Controller Charging Station",
        "new_artefact": "PlayStation VR2 Sense Controller Charging Station",
        "old_summary": "The PS VR2 Sense Controller Charging Station is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation VR2 Sense Controller Charging Station is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": "https://www.playstation.com/en-us/support/hardware/manuals/",
    },
    {
        "old_name": "Sony PlayStation Media Remote (PS5)",
        "new_name": "Sony PlayStation Media Remote (PlayStation 5)",
        "old_artefact": "PlayStation Media Remote (PS5)",
        "new_artefact": "PlayStation Media Remote (PlayStation 5)",
        "old_summary": "The PlayStation Media Remote (PS5) is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "new_summary": "The PlayStation Media Remote (PlayStation 5) is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "manual_url": "https://www.playstation.com/en-us/support/hardware/manuals/",
    },
    {
        "old_name": "Sony PSP Camera",
        "new_name": "Sony PlayStation Portable Camera",
        "old_artefact": "PSP Camera",
        "new_artefact": "PlayStation Portable Camera",
        "old_summary": "The PSP Camera is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation Portable Camera is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PSP GPS Receiver",
        "new_name": "Sony PlayStation Portable GPS Receiver",
        "old_artefact": "PSP GPS Receiver",
        "new_artefact": "PlayStation Portable GPS Receiver",
        "old_summary": "The PSP GPS Receiver is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation Portable GPS Receiver is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PSP Microphone",
        "new_name": "Sony PlayStation Portable Microphone",
        "old_artefact": "PSP Microphone",
        "new_artefact": "PlayStation Portable Microphone",
        "old_summary": "The PSP Microphone is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "new_summary": "The PlayStation Portable Microphone is an official PlayStation accessory designed to extend the functionality of supported PlayStation hardware. It forms part of Sony's first-party ecosystem.",
        "manual_url": None,
    },
    {
        "old_name": "Sony PSP UMD",
        "new_name": "Sony PlayStation Portable UMD",
        "old_artefact": "PSP UMD",
        "new_artefact": "PlayStation Portable UMD",
        "old_summary": "The PSP UMD is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "new_summary": "The PlayStation Portable UMD is an official PlayStation media accessory designed to enhance entertainment features such as movie playback and streaming. It provides dedicated controls and seamless integration with supported PlayStation consoles.",
        "manual_url": None,
    },
]


def _entry_id(bind, name: str) -> int | None:
    return bind.execute(
        sa.text("SELECT id FROM hardware_reference_entries WHERE official_name = :name"), {"name": name}
    ).scalar()


def _rename_owned(bind, entry_id: int, src: dict, dst: dict) -> None:
    """Devices and accessories made from this entry that still carry its old text."""
    params = {"entry_id": entry_id, "from_name": src["name"], "to_name": dst["name"]}
    for table in ("devices", "accessories"):
        bind.execute(
            sa.text(
                f"UPDATE {table} SET official_name = :to_name "
                "WHERE hardware_reference_entry_id = :entry_id AND official_name = :from_name"
            ),
            params,
        )
    bind.execute(
        sa.text(
            "UPDATE accessories SET summary = :to_summary "
            "WHERE hardware_reference_entry_id = :entry_id AND summary = :from_summary"
        ),
        {"entry_id": entry_id, "from_summary": src["summary"], "to_summary": dst["summary"]},
    )


def upgrade() -> None:
    bind = op.get_bind()
    for r in RENAMES:
        old_id = _entry_id(bind, r["old_name"])
        if old_id is None:
            continue
        new_id = _entry_id(bind, r["new_name"])
        if new_id is not None:
            for table in ("devices", "accessories"):
                bind.execute(
                    sa.text(
                        f"UPDATE {table} SET hardware_reference_entry_id = :new_id "
                        "WHERE hardware_reference_entry_id = :old_id"
                    ),
                    {"new_id": new_id, "old_id": old_id},
                )
            bind.execute(sa.text("DELETE FROM hardware_reference_entries WHERE id = :id"), {"id": old_id})
            target = new_id
        else:
            target = old_id
        bind.execute(
            sa.text(
                "UPDATE hardware_reference_entries SET official_name = :name, artefact = :artefact, "
                "summary = :summary, manual_url = COALESCE(manual_url, :manual_url) WHERE id = :id"
            ),
            {
                "id": target,
                "name": r["new_name"],
                "artefact": r["new_artefact"],
                "summary": r["new_summary"],
                "manual_url": r["manual_url"],
            },
        )
        _rename_owned(
            bind,
            target,
            {"name": r["old_name"], "summary": r["old_summary"]},
            {"name": r["new_name"], "summary": r["new_summary"]},
        )


def downgrade() -> None:
    # Puts the seeded short names back. Rows merged on upgrade stay merged.
    bind = op.get_bind()
    for r in RENAMES:
        new_id = _entry_id(bind, r["new_name"])
        if new_id is None or _entry_id(bind, r["old_name"]) is not None:
            continue
        bind.execute(
            sa.text(
                "UPDATE hardware_reference_entries SET official_name = :name, artefact = :artefact, "
                "summary = :summary, manual_url = NULL WHERE id = :id"
            ),
            {"id": new_id, "name": r["old_name"], "artefact": r["old_artefact"], "summary": r["old_summary"]},
        )
        _rename_owned(
            bind,
            new_id,
            {"name": r["new_name"], "summary": r["new_summary"]},
            {"name": r["old_name"], "summary": r["old_summary"]},
        )
