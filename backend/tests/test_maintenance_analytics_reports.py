"""Maintenance, analytics, CSV reporting, system health, and WebSocket integration tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.core.config import get_settings


def test_maintenance_lifecycle(client: TestClient, engineer_headers: dict[str, str]) -> None:
    create_res = client.post(
        "/api/v1/maintenance",
        headers=engineer_headers,
        json={
            "equipment_id": "EQ-004",
            "title": "Cooler Grate Hydraulic Seal Replacement",
            "description": "Preventive replacement of hydraulic actuator seal.",
            "priority": "High",
            "status": "Open",
            "assigned_to": "Rohan Mehta",
        },
    )
    assert create_res.status_code == 201
    wo = create_res.json()
    assert wo["order_code"].startswith("WO-")

    complete_res = client.patch(
        f"/api/v1/maintenance/{wo['id']}",
        headers=engineer_headers,
        json={"status": "Completed", "notes": "Seal replaced and pressure tested."},
    )
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == "Completed"
    assert complete_res.json()["completed_date"] is not None

    hist_res = client.get("/api/v1/maintenance/history/EQ-004", headers=engineer_headers)
    assert hist_res.status_code == 200
    assert hist_res.json()["total"] >= 1


def test_dashboard_and_energy_production_analytics(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    ov = client.get("/api/v1/dashboard/overview", headers=admin_headers)
    assert ov.status_code == 200
    ov_data = ov.json()
    assert ov_data["is_simulated_data"] is True
    assert ov_data["kpis"]["total_equipment"] >= 8

    an = client.get("/api/v1/dashboard/analytics", headers=admin_headers)
    assert an.status_code == 200
    an_data = an.json()
    assert len(an_data["energy_over_time"]) > 0
    assert len(an_data["production_over_time"]) > 0

    en = client.get("/api/v1/analytics/energy", headers=admin_headers)
    assert en.status_code == 200
    en_data = en.json()
    assert en_data["total_energy_kwh"] > 0
    expected_intensity = round(en_data["total_energy_kwh"] / en_data["total_production_tonnes"], 2)
    assert abs(en_data["overall_energy_intensity"] - expected_intensity) <= 0.05

    pr = client.get("/api/v1/analytics/production", headers=admin_headers)
    assert pr.status_code == 200
    assert pr.json()["total_cement_tonnes"] > 0

    eff = client.get("/api/v1/analytics/efficiency", headers=admin_headers)
    assert eff.status_code == 200
    assert len(eff.json()["equipment_efficiency"]) >= 8


def test_csv_reports_export(client: TestClient, admin_headers: dict[str, str]) -> None:
    for rtype in ("equipment", "sensors", "maintenance", "alerts", "energy", "production", "predictions"):
        res = client.get(f"/api/v1/reports/export?report_type={rtype}", headers=admin_headers)
        assert res.status_code == 200
        assert "text/csv" in res.headers["content-type"]
        assert len(res.text.splitlines()) >= 1


def test_maintenance_csv_escapes_spreadsheet_formulas(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    created = client.post(
        "/api/v1/maintenance",
        headers=admin_headers,
        json={
            "equipment_id": "EQ-004",
            "title": "=1+1",
            "description": "Formula escaping test work order.",
            "priority": "High",
            "status": "Open",
            "assigned_to": "Test Engineer",
        },
    )
    assert created.status_code == 201

    report = client.get(
        "/api/v1/reports/export?report_type=maintenance",
        headers=admin_headers,
    )

    assert report.status_code == 200
    assert "'=1+1" in report.text


def test_health_ready_and_websocket(client: TestClient) -> None:
    assert client.get("/health").status_code == 200
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"

    s = get_settings()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": s.demo_admin_email, "password": s.demo_admin_password},
    )
    token = login.json()["access_token"]

    with client.websocket_connect("/ws/sensors") as ws:
        ws.send_json({"type": "authenticate", "token": token})
        msg = ws.receive_json()
        assert msg["type"] == "sensor_snapshot"
        assert msg["is_simulated"] is True
        ws.send_text("ping")
        assert ws.receive_text() == "pong"

    with client.websocket_connect("/ws/sensors") as ws:
        ws.send_json({"type": "authenticate", "token": "invalid-token"})
        with pytest.raises(WebSocketDisconnect) as disconnect:
            ws.receive_json()
        assert disconnect.value.code == 1008

