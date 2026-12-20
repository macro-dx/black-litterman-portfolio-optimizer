from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.quant.bl_engine import run_portfolio_suite  # noqa: E402
from app.services.fred_client import get_rf_anchor  # noqa: E402
from evals.run_evals import run_eval_suite  # noqa: E402


def main() -> None:
    rf_rate, rf_date = get_rf_anchor()
    snapshot = run_portfolio_suite(rf_rate=rf_rate, rf_date=rf_date)
    evals = run_eval_suite()
    snapshot["evals"] = evals
    snapshot["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    out_path = PROJECT_ROOT / "frontend" / "data" / "universe.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(f"Wrote {out_path} | 10Y UST {rf_rate*100:.2f}% ({rf_date}) | evals {evals['passed']}/{evals['total']}")


if __name__ == "__main__":
    main()
