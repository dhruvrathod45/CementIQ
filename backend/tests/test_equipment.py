"""Equipment CRUD, search, filtering, and RBAC deletion tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_list_search_and_filter_equipment(client: TestClient, admin_headers: dict[str, str]) -> None:
    res = client.get("/api/v1/equipment", headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["total"] >= 8

    filtered = client.get(
        "/api/v1/equipment?search=Kiln&equipment_type=Rotary+Kiln",
        headers=admin_headers,
    )
    assert filtered.status_code == 200
    items = filtered.json()["items"]
    assert len(items) >= 1
    assert items[0]["id"] == "EQ-001"


def test_equipment_create_update_delete_lifecycle(
    client: TestClient,
    admin_headers: dict[str, str],
    engineer_headers: dict[str, str],
) -> None:
    payload = {
        "id": "EQ-099",
        "name": "Secondary Cooler Fan",
        "equipment_type": "Industrial Motors",
        "plant_section": "Clinker Cooling",
        "operating_status": "Operational",
        "installation_date": "2024-05-10",
        "health_score": 92.0,
        "current_failure_risk": 0.08,
        "operating_hours": 1200.0,
        "temperature": 65.0,
        "air_temperature": 299.0,
        "vibration": 1.8,
        "power_consumption": 180.0,
        "rpm": 1520.0,
        "torque": 34.0,
        "tool_wear": 45.0,
    }
    create_res = client.post("/api/v1/equipment", headers=engineer_headers, json=payload)
    assert create_res.status_code == 201
    assert create_res.json()["id"] == "EQ-099"

    # Duplicate ID blocked
    dup_res = client.post("/api/v1/equipment", headers=admin_headers, json=payload)
    assert dup_res.status_code == 409

    # Update status
    patch_res = client.patch(
        "/api/v1/equipment/EQ-099",
        headers=engineer_headers,
        json={"operating_status": "Maintenance"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["operating_status"] == "Maintenance"

    # Engineer cannot delete
    forbidden_del = client.delete("/api/v1/equipment/EQ-099", headers=engineer_headers)
    assert forbidden_del.status_code == 403

    # Admin deletes cleanly
    del_res = client.delete("/api/v1/equipment/EQ-099", headers=admin_headers)
    assert del_res.status_code == 200

    get_deleted = client.get("/api/v1/equipment/EQ-099", headers=admin_headers)
    assert get_deleted.status_code == 404

