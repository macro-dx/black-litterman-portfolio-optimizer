from __future__ import annotations

import json
from typing import Any, Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, settings
from app.models import OptimizeRequest
from app.quant.bl_engine import run_portfolio_suite
from evals.run_evals import run_eval_suite

SNAPSHOT_PATH = PROJECT_ROOT / "frontend" / "data" / "universe.json"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

app = FastAPI(title="Black-Litterman & Risk-Parity Optimizer", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "black-litterman-portfolio-optimizer"}


@app.get("/api/universe")
def get_universe() -> Dict[str, Any]:
    if SNAPSHOT_PATH.exists():
        return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    out = run_portfolio_suite()
    out["evals"] = run_eval_suite()
    return out


@app.post("/api/optimize")
def optimize_portfolio(req: OptimizeRequest) -> Dict[str, Any]:
    return run_portfolio_suite(
        rf_rate=req.rf_rate_pct / 100.0,
        v1_spy_over_efa_pct=req.v1_spy_over_efa_pct,
        v2_tlt_abs_pct=req.v2_tlt_abs_pct,
        v3_real_assets_pct=req.v3_real_assets_pct,
        confidence=req.confidence,
        max_weight=req.max_weight,
    )


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
