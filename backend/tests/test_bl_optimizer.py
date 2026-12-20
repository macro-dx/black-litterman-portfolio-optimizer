from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.quant.bl_engine import run_portfolio_suite
from evals.run_evals import run_eval_suite


def test_eight_case_math_eval_harness():
    summary = run_eval_suite()
    assert summary["total"] == 8
    assert summary["passed"] == 8
    assert summary["pass_rate_pct"] == 100.0


def test_bullish_spy_view_increases_spy_weight():
    neutral = run_portfolio_suite(v1_spy_over_efa_pct=0.0, confidence=0.0)
    bullish = run_portfolio_suite(v1_spy_over_efa_pct=4.0, confidence=0.80)
    assert bullish["portfolios"]["bl"]["weights_pct"][0] > neutral["portfolios"]["bl"]["weights_pct"][0]


def test_api_optimize_endpoint():
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    r = client.post(
        "/api/optimize",
        json={
            "rf_rate_pct": 4.99,
            "v1_spy_over_efa_pct": 3.0,
            "v2_tlt_abs_pct": 2.0,
            "v3_real_assets_pct": 1.5,
            "confidence": 0.75,
            "max_weight": 0.45,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert len(data["frontier"]) >= 8
    assert abs(sum(data["portfolios"]["bl"]["weights_pct"]) - 100.0) < 0.2
