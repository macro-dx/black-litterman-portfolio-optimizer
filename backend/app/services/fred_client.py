from __future__ import annotations

from datetime import datetime, timezone
from typing import Tuple

import httpx

from app.config import settings

FRED_OBS_URL = "https://api.stlouisfed.org/fred/series/observations"


def get_rf_anchor() -> Tuple[float, str]:
    if settings.fred_api_key:
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(
                    FRED_OBS_URL,
                    params={
                        "series_id": "DGS10",
                        "api_key": settings.fred_api_key,
                        "file_type": "json",
                        "sort_order": "desc",
                        "limit": 10,
                    },
                )
                resp.raise_for_status()
                for obs in resp.json().get("observations", []):
                    val = obs.get("value")
                    if val not in (None, "", "."):
                        return round(float(val) / 100.0, 4), str(obs.get("date"))
        except Exception:
            pass
    return 0.0499, datetime.now(timezone.utc).strftime("%Y-%m-%d")
