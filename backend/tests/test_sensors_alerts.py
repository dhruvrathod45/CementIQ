"""Sensor ingestion, automated alerting, alert lifecycle, and simulator control tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_sensor_ingestion_triggers_alert_and_lifecycle(
    client: TestClient,
    engineer_headers: dict[str, str],
) -> None:
    # Ingest critical over-temperature and vibration spike for EQ-003
    ingest_res = client.post(
        "/api/v1/sensors/readings",
        headers=engineer_headers,
        json={
            "equipment_id": "EQ-003",
            "air_temperature": 310.0,
            "process_temperature": 332.0,
            "temperature_c": 141.5,
            "vibration": 6.1,
            "rpm": 1290.0,
            "torque": 69.0,
            "pressure": 1.4,
            "power_consumption": 780.0,
            "operating_hours": 5200.0,
            "tool_wear": 215.0,
            "is_simulated": True,
        },
    )
    assert ingest_res.status_code == 201
    reading = ingest_res.json()
    assert reading["equipment_id"] == "EQ-003"
    assert reading["temperature_c"] == 141.5

    # Verify history pagination
    hist_res = client.get("/api/v1/sensors/history/EQ-003?page=1&page_size=5", headers=engineer_headers)
    assert hist_res.status_code == 200
    assert hist_res.json()["total"] >= 1

    # Verify alert was created for EQ-003
    alerts_res = client.get("/api/v1/alerts?equipment_id=EQ-003&status=OPEN", headers=engineer_headers)
    assert alerts_res.status_code == 200
    alerts = alerts_res.json()["items"]
    assert len(alerts) >= 1
    alert_id = alerts[0]["id"]

    # Acknowledge and resolve alert
    ack_res = client.patch(f"/api/v1/alerts/{alert_id}/acknowledge", headers=engineer_headers)
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "ACKNOWLEDGED"

    res_res = client.patch(
        f"/api/v1/alerts/{alert_id}/resolve",
        headers=engineer_headers,
        json={"resolution_notes": "Inspected and recalibrated in test."},
    )
    assert res_res.status_code == 200
    assert res_res.json()["status"] == "RESOLVED"


def test_simulator_start_status_stop(client: TestClient, engineer_headers: dict[str, str]) -> None:
    start_res = client.post(
        "/api/v1/simulator/start",
        headers=engineer_headers,
        json={"interval_seconds": 10},
    )
    assert start_res.status_code == 200
    assert start_res.json()["running"] is True

    status_res = client.get("/api/v1/simulator/status", headers=engineer_headers)
    assert status_res.status_code == 200
    assert status_res.json()["running"] is True

    stop_res = client.post("/api/v1/simulator/stop", headers=engineer_headers)
    assert stop_res.status_code == 200
    assert stop_res.json()["running"] is False

