from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.providers.mock import MockFootballProvider
from app.repositories.sqlite_repo import SQLiteRepository
from app.services.pipeline import BoomPickService


@pytest.fixture(autouse=True)
def _isolated_service(tmp_path):
    original = app.state.service
    repo = SQLiteRepository(str(tmp_path / "api_test.db"))
    app.state.service = BoomPickService(Settings(), MockFootballProvider(), repo)
    yield
    app.state.service = original


def _future_date() -> str:
    return (date.today() + timedelta(days=1)).isoformat()


def test_health_reports_provider_and_model():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["model_version"] == "poisson-v1"
    assert body["auth_required"] is True


def test_private_routes_require_authentication():
    client = TestClient(app)
    assert client.get("/api/fixtures").status_code == 401
    assert client.get("/api/predictions").status_code == 401
    assert client.get("/api/analytics").status_code == 401
    assert client.get("/api/automation/runs").status_code == 401

    bad = client.post(
        "/api/auth/login",
        json={"email": "founder@boompick.local", "password": "wrong"},
    )
    assert bad.status_code == 401

    good = client.post(
        "/api/auth/login",
        json={"email": "founder@boompick.local", "password": "boompick-dev"},
    )
    assert good.status_code == 200
    assert good.json()["authenticated"] is True

    session = client.get("/api/auth/session")
    assert session.status_code == 200
    assert session.json()["authenticated"] is True

    assert client.get("/api/fixtures", params={"date": _future_date()}).status_code == 200

    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/fixtures").status_code == 401


def test_full_pipeline_is_runnable_with_mock_data():
    client = TestClient(app)
    client.post(
        "/api/auth/login",
        json={"email": "founder@boompick.local", "password": "boompick-dev"},
    )
    test_date = _future_date()

    fixtures = client.get("/api/fixtures", params={"date": test_date})
    assert fixtures.status_code == 200
    assert len(fixtures.json()) == 8

    run = client.post("/api/automation/run", params={"date": test_date, "sandbox": True})
    assert run.status_code == 200
    summary = run.json()
    assert summary["fixtures_retrieved"] == 8
    assert summary["fixtures_analysed"] >= 1

    fixture_id = fixtures.json()[0]["id"]
    analysis = client.get(f"/api/analysis/{fixture_id}")
    assert analysis.status_code == 200
    markets = {m["market"] for m in analysis.json()["market_probabilities"]}
    assert "1x2" in markets
    assert "double_chance" in markets
    assert "draw_no_bet" in markets
    assert "over_2_5" in markets

    manual = client.post(
        f"/api/fixtures/{fixture_id}/odds",
        json={
            "bookmaker": "SportyBet (Manual)",
            "market": "draw_no_bet",
            "selection": "home",
            "decimal_odds": 2.4,
        },
    )
    assert manual.status_code == 200
    dnb_home = next(
        m for m in manual.json() if m["market"] == "draw_no_bet" and m["selection"] == "home"
    )
    assert dnb_home["bookmaker"] == "SportyBet (Manual)"
    assert dnb_home["bookmaker_odds"] == 2.4

    runs = client.get("/api/automation/runs")
    assert runs.status_code == 200
    assert len(runs.json()) >= 1
    assert runs.json()[0]["status"] == "success"

    # Clean up sandbox rows created during test
    client.delete("/api/predictions/sandbox")


def test_analytics_separates_predictions_and_accumulators():
    client = TestClient(app)
    client.post(
        "/api/auth/login",
        json={"email": "founder@boompick.local", "password": "boompick-dev"},
    )
    analytics = client.get("/api/analytics", params={"period": "all"})
    assert analytics.status_code == 200
    body = analytics.json()
    assert "prediction_roi" in body
    assert "prediction_net_profit_kobo" in body
    assert "total_accumulators" in body
