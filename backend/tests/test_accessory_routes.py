from app.models.hardware import (
    Accessory,
    AccessoryNote,
    AccessoryTag,
    AccessoryType,
    Device,
    HardwarePlatform,
    HardwareReferenceEntry,
    Manufacturer,
    UserAccessory,
)


def test_list_accessories_requires_auth(client):
    response = client.get("/api/accessories")

    assert response.status_code == 401


def test_create_accessory_resolves_lookups_and_compatibility(auth_client):
    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "compatiblePlatforms": ["PlayStation 5", "PlayStation 5 Pro"],
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["officialName"] == "DualSense"
    assert body["manufacturerName"] == "Sony"
    platform_names = {p["name"] for p in body["compatiblePlatforms"]}
    assert platform_names == {"PlayStation 5", "PlayStation 5 Pro"}
    assert body["owned"] is False


def test_get_accessory_404_for_missing(auth_client):
    response = auth_client.get("/api/accessories/999999")

    assert response.status_code == 404


def test_get_accessory_by_numeric_id_404s(auth_client, seed_accessory):
    """The whole point of switching to slug+uuid lookup — the old numeric id must not
    resolve, or it'd still be enumerable."""
    response = auth_client.get(f"/api/accessories/{seed_accessory.id}")

    assert response.status_code == 404


def test_get_accessory_by_bare_uuid_resolves_without_a_slug(auth_client, seed_accessory):
    response = auth_client.get(f"/api/accessories/{seed_accessory.uuid}")

    assert response.status_code == 200
    assert response.json()["id"] == seed_accessory.id


def test_create_accessory_with_rating_board_and_revision(auth_client):
    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "ratingBoard": "esrb",
            "revision": "v2",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["ratingBoard"] == "esrb"
    assert body["revision"] == "v2"


def test_create_accessory_with_summary(auth_client):
    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "Custom Controller",
            "summary": "A hand-modded controller with custom paddles.",
        },
    )

    assert response.status_code == 201
    assert response.json()["summary"] == "A hand-modded controller with custom paddles."
    assert response.json()["tags"] == []


def test_update_accessory_summary(auth_client, seed_accessory):
    response = auth_client.patch(
        f"/api/accessories/{seed_accessory.id}", json={"summary": "Updated summary text."}
    )

    assert response.status_code == 200
    assert response.json()["summary"] == "Updated summary text."


def test_delete_accessory_cleans_up_tags_and_notes(auth_client, db_session, seed_accessory):
    tag_id = auth_client.post("/api/tags", json={"name": "For Sale"}).json()["id"]
    auth_client.post(f"/api/accessories/{seed_accessory.id}/tags/{tag_id}")
    auth_client.post(f"/api/accessories/{seed_accessory.id}/notes", json={"body": "note"})

    auth_client.delete(f"/api/accessories/{seed_accessory.id}")

    assert db_session.query(AccessoryTag).filter_by(accessory_id=seed_accessory.id).count() == 0
    assert db_session.query(AccessoryNote).filter_by(accessory_id=seed_accessory.id).count() == 0


def test_create_accessory_with_hardware_reference_entry_links_it_and_shows_rich_data(auth_client, db_session):
    entry = HardwareReferenceEntry(
        brand="Sony",
        family="PlayStation",
        generation="PlayStation 5",
        artefact="DualSense",
        official_name="Sony DualSense (reference)",
        category="Controller",
        type="Accessory",
        release_date="2020",
        discontinued=False,
        compatibility="PlayStation 5",
        summary="A controller.",
    )
    db_session.add(entry)
    db_session.commit()

    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "hardwareReferenceEntryId": entry.id,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["hardwareReference"]["family"] == "PlayStation"
    assert body["hardwareReference"]["category"] == "Controller"
    assert body["hardwareReference"]["summary"] == "A controller."
    assert body["isCustom"] is False


def test_create_accessory_without_hardware_reference_entry_has_no_rich_data(auth_client):
    response = auth_client.post(
        "/api/accessories",
        json={"manufacturer": "Sony", "accessoryType": "Controller", "officialName": "DualSense"},
    )

    assert response.status_code == 201
    assert response.json()["hardwareReference"] is None
    assert response.json()["isCustom"] is True


def test_create_accessory_with_ownership_creates_both_rows_in_one_call(auth_client, db_session):
    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "ownership": {"status": "wishlist", "condition": "mint", "serialNumber": "SN-2"},
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["wishlisted"] is True

    [user_accessory] = db_session.query(UserAccessory).filter_by(accessory_id=body["id"]).all()
    assert user_accessory.status.value == "wishlist"
    assert user_accessory.condition.value == "mint"
    assert user_accessory.serial_number == "SN-2"


def test_create_accessory_without_ownership_creates_no_user_accessory(auth_client, db_session):
    response = auth_client.post(
        "/api/accessories", json={"manufacturer": "Sony", "accessoryType": "Controller", "officialName": "DualSense"}
    )

    assert response.status_code == 201
    assert db_session.query(UserAccessory).filter_by(accessory_id=response.json()["id"]).count() == 0


def test_update_accessory_can_link_hardware_reference_entry(auth_client, db_session, seed_accessory):
    entry = HardwareReferenceEntry(
        brand="Sony",
        generation="PlayStation 5",
        artefact="DualSense",
        official_name="Sony DualSense (backfill)",
        category="Controller",
        type="Accessory",
        discontinued=False,
    )
    db_session.add(entry)
    db_session.commit()

    response = auth_client.patch(
        f"/api/accessories/{seed_accessory.id}", json={"hardwareReferenceEntryId": entry.id}
    )

    assert response.status_code == 200
    assert response.json()["hardwareReference"]["artefact"] == "DualSense"
    # Linking a custom accessory to the catalog later drops its Custom chip.
    assert response.json()["isCustom"] is False


def test_update_accessory_replaces_compatible_platforms(auth_client):
    create_response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Nintendo",
            "accessoryType": "Dock",
            "officialName": "Switch Dock",
            "compatiblePlatforms": ["Nintendo Switch"],
        },
    )
    accessory_id = create_response.json()["id"]

    update_response = auth_client.patch(
        f"/api/accessories/{accessory_id}", json={"compatiblePlatforms": ["Nintendo Switch", "Nintendo Switch OLED"]}
    )

    assert update_response.status_code == 200
    platform_names = {p["name"] for p in update_response.json()["compatiblePlatforms"]}
    assert platform_names == {"Nintendo Switch", "Nintendo Switch OLED"}


def test_update_accessory_without_compatible_platforms_leaves_them_untouched(auth_client):
    create_response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Nintendo",
            "accessoryType": "Dock",
            "officialName": "Switch Dock",
            "compatiblePlatforms": ["Nintendo Switch"],
        },
    )
    accessory_id = create_response.json()["id"]

    update_response = auth_client.patch(f"/api/accessories/{accessory_id}", json={"revision": "v2"})

    assert update_response.status_code == 200
    platform_names = {p["name"] for p in update_response.json()["compatiblePlatforms"]}
    assert platform_names == {"Nintendo Switch"}


def test_delete_accessory(auth_client, db_session, seed_manufacturer, seed_accessory_type):
    accessory = Accessory(
        manufacturer_id=seed_manufacturer.id, accessory_type_id=seed_accessory_type.id, official_name="DualShock"
    )
    db_session.add(accessory)
    db_session.commit()

    response = auth_client.delete(f"/api/accessories/{accessory.id}")

    assert response.status_code == 204
    assert db_session.get(Accessory, accessory.id) is None


def test_create_accessory_links_to_specific_device(auth_client, seed_device):
    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
        },
    )

    assert response.status_code == 201
    body = response.json()
    [linked] = body["linkedDevices"]
    assert linked["id"] == seed_device.id
    assert linked["officialName"] == seed_device.official_name


def test_create_accessory_404_for_unknown_device_id(auth_client):
    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [999999],
        },
    )

    assert response.status_code == 404


def test_update_accessory_replaces_linked_devices(
    auth_client, db_session, seed_device, seed_manufacturer, seed_device_type
):
    other_device = Device(
        manufacturer_id=seed_manufacturer.id, device_type_id=seed_device_type.id, official_name="Other Console"
    )
    db_session.add(other_device)
    db_session.commit()

    create_response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
        },
    )
    accessory_id = create_response.json()["id"]

    update_response = auth_client.patch(
        f"/api/accessories/{accessory_id}", json={"deviceIds": [other_device.id]}
    )

    assert update_response.status_code == 200
    [linked] = update_response.json()["linkedDevices"]
    assert linked["id"] == other_device.id


def test_update_accessory_without_device_ids_leaves_links_untouched(auth_client, seed_device):
    create_response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
        },
    )
    accessory_id = create_response.json()["id"]

    update_response = auth_client.patch(f"/api/accessories/{accessory_id}", json={"revision": "v2"})

    assert update_response.status_code == 200
    [linked] = update_response.json()["linkedDevices"]
    assert linked["id"] == seed_device.id


def test_device_detail_shows_linked_accessories(auth_client, seed_device):
    auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
        },
    )

    response = auth_client.get(f"/api/devices/{seed_device.uuid}")

    assert response.status_code == 200
    [linked] = response.json()["linkedAccessories"]
    assert linked["officialName"] == "DualSense"


def _create_accessory(auth_client, name: str) -> tuple[int, str]:
    response = auth_client.post(
        "/api/accessories",
        json={"manufacturer": "Sony", "accessoryType": "Controller", "officialName": name},
    )
    body = response.json()
    return body["id"], body["uuid"]


def test_create_accessory_links_to_another_accessory(auth_client):
    controller_id, _ = _create_accessory(auth_client, "DualSense - Astro Bot")

    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Case",
            "officialName": "Protection Case for DualSense - Astro Bot",
            "accessoryIds": [controller_id],
        },
    )

    assert response.status_code == 201
    [linked] = response.json()["linkedAccessories"]
    assert linked["id"] == controller_id


def test_create_accessory_404_for_unknown_accessory_id(auth_client):
    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "accessoryIds": [999999],
        },
    )

    assert response.status_code == 404


def test_linked_accessory_shows_up_on_both_sides(auth_client):
    controller_id, controller_uuid = _create_accessory(auth_client, "DualSense - Astro Bot")
    case_id, case_uuid = _create_accessory(auth_client, "Protection Case for DualSense - Astro Bot")

    auth_client.patch(f"/api/accessories/{case_id}", json={"accessoryIds": [controller_id]})

    case_response = auth_client.get(f"/api/accessories/{case_uuid}")
    [case_linked] = case_response.json()["linkedAccessories"]
    assert case_linked["id"] == controller_id

    controller_response = auth_client.get(f"/api/accessories/{controller_uuid}")
    [controller_linked] = controller_response.json()["linkedAccessories"]
    assert controller_linked["id"] == case_id


def test_update_accessory_ignores_self_link(auth_client):
    accessory_id, _ = _create_accessory(auth_client, "DualSense")

    response = auth_client.patch(f"/api/accessories/{accessory_id}", json={"accessoryIds": [accessory_id]})

    assert response.status_code == 200
    assert response.json()["linkedAccessories"] == []


def test_delete_accessory_cleans_up_links_from_both_sides(auth_client):
    controller_id, controller_uuid = _create_accessory(auth_client, "DualSense - Astro Bot")
    case_id, _ = _create_accessory(auth_client, "Protection Case for DualSense - Astro Bot")
    auth_client.patch(f"/api/accessories/{case_id}", json={"accessoryIds": [controller_id]})

    response = auth_client.delete(f"/api/accessories/{case_id}")

    assert response.status_code == 204
    controller_response = auth_client.get(f"/api/accessories/{controller_uuid}")
    assert controller_response.json()["linkedAccessories"] == []


def test_list_accessories_filters_by_compatible_platform(auth_client, db_session):
    auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "compatiblePlatforms": ["PlayStation 5"],
        },
    )
    auth_client.post(
        "/api/accessories",
        json={"manufacturer": "Sony", "accessoryType": "Controller", "officialName": "DualShock 4"},
    )

    platform = db_session.query(HardwarePlatform).filter_by(name="PlayStation 5").one()

    filtered = auth_client.get("/api/accessories", params={"hardwarePlatformId": platform.id}).json()
    assert [a["officialName"] for a in filtered] == ["DualSense"]


def test_list_accessories_filters_by_hardware_platform_id_matches_any_selected_platform(
    auth_client, db_session
):
    auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "compatiblePlatforms": ["PlayStation 5"],
        },
    )
    auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Microsoft",
            "accessoryType": "Controller",
            "officialName": "Xbox Wireless Controller",
            "compatiblePlatforms": ["Xbox Series X"],
        },
    )

    ps5 = db_session.query(HardwarePlatform).filter_by(name="PlayStation 5").one()
    xbox = db_session.query(HardwarePlatform).filter_by(name="Xbox Series X").one()

    response = auth_client.get(
        "/api/accessories", params=[("hardwarePlatformId", ps5.id), ("hardwarePlatformId", xbox.id)]
    )
    names = {a["officialName"] for a in response.json()}
    assert names == {"DualSense", "Xbox Wireless Controller"}


def test_list_accessories_filters_by_manufacturer_id_matches_any_selected_manufacturer(
    auth_client, db_session, seed_accessory_type
):
    manufacturer_a = Manufacturer(name="Sony")
    manufacturer_b = Manufacturer(name="Microsoft")
    db_session.add_all([manufacturer_a, manufacturer_b])
    db_session.commit()
    db_session.add_all(
        [
            Accessory(
                manufacturer_id=manufacturer_a.id,
                accessory_type_id=seed_accessory_type.id,
                official_name="DualSense",
            ),
            Accessory(
                manufacturer_id=manufacturer_b.id,
                accessory_type_id=seed_accessory_type.id,
                official_name="Xbox Wireless Controller",
            ),
        ]
    )
    db_session.commit()

    response = auth_client.get(
        "/api/accessories", params=[("manufacturerId", manufacturer_a.id), ("manufacturerId", manufacturer_b.id)]
    )
    names = {a["officialName"] for a in response.json()}
    assert names == {"DualSense", "Xbox Wireless Controller"}


def test_list_accessories_filters_by_accessory_type_id_matches_any_selected_type(
    auth_client, db_session, seed_manufacturer
):
    type_a = AccessoryType(name="Controller")
    type_b = AccessoryType(name="Headset")
    db_session.add_all([type_a, type_b])
    db_session.commit()
    db_session.add_all(
        [
            Accessory(manufacturer_id=seed_manufacturer.id, accessory_type_id=type_a.id, official_name="DualSense"),
            Accessory(manufacturer_id=seed_manufacturer.id, accessory_type_id=type_b.id, official_name="Pulse 3D"),
        ]
    )
    db_session.commit()

    response = auth_client.get(
        "/api/accessories", params=[("accessoryTypeId", type_a.id), ("accessoryTypeId", type_b.id)]
    )
    names = {a["officialName"] for a in response.json()}
    assert names == {"DualSense", "Pulse 3D"}


def test_list_accessories_search_matches_hardware_reference_generation_short(
    auth_client, db_session, seed_manufacturer, seed_accessory_type
):
    entry = HardwareReferenceEntry(
        brand="Sony",
        family="PlayStation",
        generation="PlayStation 3",
        generation_short="PS3",
        artefact="SIXAXIS Controller",
        official_name="Sony SIXAXIS Controller (reference)",
        category="Controller",
        type="Accessory",
        discontinued=False,
    )
    db_session.add(entry)
    db_session.commit()
    db_session.add_all(
        [
            Accessory(
                manufacturer_id=seed_manufacturer.id,
                accessory_type_id=seed_accessory_type.id,
                official_name="SIXAXIS Controller",
                hardware_reference_entry_id=entry.id,
            ),
            Accessory(
                manufacturer_id=seed_manufacturer.id,
                accessory_type_id=seed_accessory_type.id,
                official_name="DualSense",
            ),
        ]
    )
    db_session.commit()

    response = auth_client.get("/api/accessories", params={"search": "ps3"})

    assert [a["officialName"] for a in response.json()] == ["SIXAXIS Controller"]


def test_linked_hardware_comes_as_cards_on_both_sides(auth_client, db_session, seed_device):
    """Linked Devices / Linked Accessories carry what a Hardware card shows: the name, the
    manufacturer and detail line, the photo, the Custom chip and the owned/wishlisted marks."""
    from app.models.hardware import UserDevice
    from app.models.library import LibraryStatus

    db_session.add(UserDevice(device_id=seed_device.id, status=LibraryStatus.OWNED))
    db_session.commit()
    accessory = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
        },
    ).json()
    db_session.add(UserAccessory(accessory_id=accessory["id"], status=LibraryStatus.WISHLIST))
    db_session.commit()

    [device_card] = auth_client.get(f"/api/accessories/{accessory['uuid']}").json()["linkedDevices"]
    assert device_card == {
        "id": seed_device.id,
        "uuid": seed_device.uuid,
        "officialName": "Test Console",
        "manufacturerName": "Sony",
        "detail": "PlayStation 5",
        "imageUrl": None,
        "isCustom": True,
        "owned": True,
        "wishlisted": False,
        "bundled": False,
    }

    [accessory_card] = auth_client.get(f"/api/devices/{seed_device.uuid}").json()["linkedAccessories"]
    assert accessory_card["officialName"] == "DualSense"
    assert accessory_card["manufacturerName"] == "Sony"
    assert accessory_card["detail"] == "Controller"
    assert accessory_card["owned"] is False
    assert accessory_card["wishlisted"] is True


def test_linked_accessories_are_sorted_by_name(auth_client, seed_device):
    for name in ("Zebra Pad", "Alpha Pad", "Mid Pad"):
        auth_client.post(
            "/api/accessories",
            json={
                "manufacturer": "Sony",
                "accessoryType": "Controller",
                "officialName": name,
                "deviceIds": [seed_device.id],
            },
        )

    cards = auth_client.get(f"/api/devices/{seed_device.uuid}").json()["linkedAccessories"]

    assert [card["officialName"] for card in cards] == ["Alpha Pad", "Mid Pad", "Zebra Pad"]


def _other_device(db_session, seed_manufacturer, seed_device_type) -> Device:
    device = Device(
        manufacturer_id=seed_manufacturer.id, device_type_id=seed_device_type.id, official_name="Other Console"
    )
    db_session.add(device)
    db_session.commit()
    return device


def test_create_accessory_marks_bundled_devices(
    auth_client, db_session, seed_device, seed_manufacturer, seed_device_type
):
    other_device = _other_device(db_session, seed_manufacturer, seed_device_type)

    response = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id, other_device.id],
            # 999999 isn't linked, so it's ignored rather than an error.
            "bundledDeviceIds": [seed_device.id, 999999],
        },
    )

    assert response.status_code == 201
    bundled = {card["id"]: card["bundled"] for card in response.json()["linkedDevices"]}
    assert bundled == {seed_device.id: True, other_device.id: False}


def test_device_detail_shows_bundled_accessories(auth_client, seed_device):
    for name, bundled in (("DualSense", True), ("DualSense Edge", False)):
        auth_client.post(
            "/api/accessories",
            json={
                "manufacturer": "Sony",
                "accessoryType": "Controller",
                "officialName": name,
                "deviceIds": [seed_device.id],
                "bundledDeviceIds": [seed_device.id] if bundled else [],
            },
        )

    cards = auth_client.get(f"/api/devices/{seed_device.uuid}").json()["linkedAccessories"]

    assert {card["officialName"]: card["bundled"] for card in cards} == {"DualSense": True, "DualSense Edge": False}


def test_update_accessory_rewrites_bundled_marks(auth_client, seed_device):
    accessory_id = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
            "bundledDeviceIds": [seed_device.id],
        },
    ).json()["id"]

    response = auth_client.patch(
        f"/api/accessories/{accessory_id}", json={"deviceIds": [seed_device.id], "bundledDeviceIds": []}
    )

    assert response.status_code == 200
    [linked] = response.json()["linkedDevices"]
    assert linked["bundled"] is False


def test_update_accessory_bundled_marks_alone_keep_the_links(auth_client, seed_device):
    accessory_id = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
        },
    ).json()["id"]

    response = auth_client.patch(f"/api/accessories/{accessory_id}", json={"bundledDeviceIds": [seed_device.id]})

    [linked] = response.json()["linkedDevices"]
    assert linked["id"] == seed_device.id
    assert linked["bundled"] is True


def test_update_accessory_links_without_bundled_marks_keep_them(
    auth_client, db_session, seed_device, seed_manufacturer, seed_device_type
):
    other_device = _other_device(db_session, seed_manufacturer, seed_device_type)
    accessory_id = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
            "bundledDeviceIds": [seed_device.id],
        },
    ).json()["id"]

    response = auth_client.patch(
        f"/api/accessories/{accessory_id}", json={"deviceIds": [seed_device.id, other_device.id]}
    )

    bundled = {card["id"]: card["bundled"] for card in response.json()["linkedDevices"]}
    assert bundled == {seed_device.id: True, other_device.id: False}


def test_create_accessory_attaches_tags(auth_client):
    tag_id = auth_client.post("/api/tags", json={"name": "Couch Co-op", "color": None}).json()["id"]

    response = auth_client.post(
        "/api/accessories",
        json={"manufacturer": "Sony", "accessoryType": "Controller", "officialName": "DualSense", "tagIds": [tag_id]},
    )

    assert response.status_code == 201
    assert [tag["id"] for tag in response.json()["tags"]] == [tag_id]


def test_create_accessory_404_for_unknown_tag_id(auth_client):
    response = auth_client.post(
        "/api/accessories",
        json={"manufacturer": "Sony", "accessoryType": "Controller", "officialName": "DualSense", "tagIds": [999999]},
    )

    assert response.status_code == 404


def test_accessory_detail_carries_hardware_reference_entry_id(auth_client, seed_accessory):
    response = auth_client.get(f"/api/accessories/{seed_accessory.uuid}")

    assert response.json()["hardwareReferenceEntryId"] is None
