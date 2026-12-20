from __future__ import annotations

from pydantic import BaseModel, Field


class OptimizeRequest(BaseModel):
    rf_rate_pct: float = Field(default=4.99, ge=0.0, le=12.0)
    v1_spy_over_efa_pct: float = Field(default=2.5, ge=-4.0, le=8.0)
    v2_tlt_abs_pct: float = Field(default=1.5, ge=-4.0, le=8.0)
    v3_real_assets_pct: float = Field(default=2.0, ge=-4.0, le=8.0)
    confidence: float = Field(default=0.65, ge=0.0, le=0.95)
    max_weight: float = Field(default=0.45, ge=0.20, le=0.70)
