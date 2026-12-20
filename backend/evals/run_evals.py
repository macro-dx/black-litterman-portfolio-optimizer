from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.quant.bl_engine import run_portfolio_suite  # noqa: E402


def run_eval_suite() -> Dict[str, Any]:
    suite = run_portfolio_suite(rf_rate=0.0499, rf_date="2026-12-17")
    zero_conf = run_portfolio_suite(rf_rate=0.0499, rf_date="2026-12-17", confidence=0.0)

    results: List[Dict[str, Any]] = []
    for key in ("bl", "rp", "eq"):
        w = suite["portfolios"][key]["weights_pct"]
        s = sum(w)
        results.append(
            {
                "id": f"OPT-SUM-{key.upper()}",
                "check": "weights_sum_to_100",
                "passed": abs(s - 100.0) < 0.15,
                "detail": f"sum={s:.2f}%",
            }
        )
        results.append(
            {
                "id": f"OPT-LONG-{key.upper()}",
                "check": "long_only_non_negative",
                "passed": all(x >= 0.0 for x in w),
                "detail": f"min_weight={min(w):.2f}%",
            }
        )

    # Risk parity convergence check (each asset risk contribution ~ 100/7 = 14.29%)
    rp_rc = np.array(suite["portfolios"]["rp"]["risk_contrib_pct"])
    rp_spread = float(np.max(rp_rc) - np.min(rp_rc))
    results.append(
        {
            "id": "OPT-RP-ERC",
            "check": "risk_parity_equal_contribution",
            "passed": rp_spread < 1.5,
            "detail": f"max-min RC spread={rp_spread:.2f}%",
        }
    )

    # Zero-confidence Black-Litterman converges to Market Equilibrium
    bl0 = np.array(zero_conf["portfolios"]["bl"]["weights_pct"])
    eq0 = np.array(zero_conf["portfolios"]["eq"]["weights_pct"])
    max_diff = float(np.max(np.abs(bl0 - eq0)))
    results.append(
        {
            "id": "OPT-BL-CONV",
            "check": "bl_zero_conf_matches_equilibrium",
            "passed": max_diff < 0.25,
            "detail": f"max weight diff={max_diff:.2f}%",
        }
    )

    passed = sum(1 for r in results if r["passed"])
    return {
        "total": len(results),
        "passed": passed,
        "pass_rate_pct": round((passed / max(len(results), 1)) * 100.0, 1),
        "results": results,
    }


if __name__ == "__main__":
    s = run_eval_suite()
    print(f"Optimizer Evals: {s['passed']}/{s['total']} passed ({s['pass_rate_pct']}%)")
    if s["passed"] != s["total"]:
        sys.exit(1)
