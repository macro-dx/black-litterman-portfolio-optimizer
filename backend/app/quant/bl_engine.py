from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
from scipy.optimize import minimize

ASSETS: List[Dict[str, Any]] = [
    {"ticker": "SPY", "name": "US Large-Cap Equities", "asset_class": "Equity", "eq_weight": 0.34, "vol": 0.165},
    {"ticker": "EFA", "name": "Developed Int'l Equities", "asset_class": "Equity", "eq_weight": 0.16, "vol": 0.178},
    {"ticker": "AGG", "name": "US Core Aggregate Bonds", "asset_class": "Fixed Income", "eq_weight": 0.20, "vol": 0.058},
    {"ticker": "TLT", "name": "20Y+ US Treasuries", "asset_class": "Fixed Income", "eq_weight": 0.08, "vol": 0.142},
    {"ticker": "LQD", "name": "IG Corporate Credit", "asset_class": "Credit", "eq_weight": 0.12, "vol": 0.086},
    {"ticker": "GLD", "name": "Physical Gold", "asset_class": "Real Asset", "eq_weight": 0.05, "vol": 0.135},
    {"ticker": "DBC", "name": "Broad Commodities", "asset_class": "Real Asset", "eq_weight": 0.05, "vol": 0.160},
]

# Calibrated multi-asset correlation matrix (positive-definite)
CORR_MATRIX = np.array(
    [
        [1.00, 0.84, 0.18, -0.10, 0.48, 0.08, 0.36],  # SPY
        [0.84, 1.00, 0.22, -0.06, 0.50, 0.16, 0.42],  # EFA
        [0.18, 0.22, 1.00, 0.82, 0.80, 0.32, -0.05],  # AGG
        [-0.10, -0.06, 0.82, 1.00, 0.58, 0.28, -0.22],  # TLT
        [0.48, 0.50, 0.80, 0.58, 1.00, 0.24, 0.14],  # LQD
        [0.08, 0.16, 0.32, 0.28, 0.24, 1.00, 0.44],  # GLD
        [0.36, 0.42, -0.05, -0.22, 0.14, 0.44, 1.00],  # DBC
    ],
    dtype=float,
)

DELTA_RISK_AVERSION: float = 2.65
TAU: float = 0.05


def get_covariance_matrix() -> np.ndarray:
    vols = np.array([a["vol"] for a in ASSETS], dtype=float)
    return np.outer(vols, vols) * CORR_MATRIX


def compute_portfolio_stats(
    weights: np.ndarray,
    exp_returns: np.ndarray,
    cov: np.ndarray,
    rf_rate: float,
    eq_weights: np.ndarray,
) -> Dict[str, Any]:
    w = np.asarray(weights, dtype=float)
    port_ret = float(w @ exp_returns)
    port_var = float(w @ cov @ w)
    port_vol = float(np.sqrt(max(port_var, 1e-12)))
    sharpe = (port_ret - rf_rate) / max(port_vol, 1e-6)
    marginal_contrib = (cov @ w) / max(port_vol, 1e-12)
    risk_contrib_pct = (w * marginal_contrib) / max(port_vol, 1e-12) * 100.0
    turnover = float(0.5 * np.sum(np.abs(w - eq_weights))) * 100.0

    return {
        "weights_pct": [round(float(x) * 100.0, 2) for x in w],
        "risk_contrib_pct": [round(float(x), 2) for x in risk_contrib_pct],
        "expected_return_pct": round(port_ret * 100.0, 2),
        "volatility_pct": round(port_vol * 100.0, 2),
        "sharpe_ratio": round(sharpe, 2),
        "turnover_pct": round(turnover, 2),
    }


def solve_risk_parity(cov: np.ndarray) -> np.ndarray:
    """Solve Equal Risk Contribution (ERC) portfolio under long-only constraint."""
    n = cov.shape[0]
    x0 = np.full(n, 1.0 / n)

    def obj(w: np.ndarray) -> float:
        port_var = float(w @ cov @ w)
        if port_var <= 1e-12:
            return 1e6
        rc = w * (cov @ w)
        target = port_var / n
        return float(np.sum((rc - target) ** 2)) * 1e6

    res = minimize(
        obj,
        x0,
        method="SLSQP",
        bounds=[(0.02, 0.45)] * n,
        constraints=[{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}],
        options={"ftol": 1e-12, "maxiter": 500},
    )
    w = np.maximum(0.0, res.x)
    return w / np.sum(w)


def solve_black_litterman(
    cov: np.ndarray,
    eq_weights: np.ndarray,
    rf_rate: float,
    *,
    v1_spy_over_efa_pct: float = 2.5,
    v2_tlt_abs_pct: float = 1.5,
    v3_real_assets_pct: float = 2.0,
    confidence: float = 0.65,
    max_weight: float = 0.45,
) -> Dict[str, Any]:
    """
    Black-Litterman posterior expected returns & long-only max-utility weights.
    Views:
      1. Relative: SPY outperforms EFA by v1_spy_over_efa_pct
      2. Absolute excess: TLT excess return = v2_tlt_abs_pct
      3. Absolute excess: 0.5*GLD + 0.5*DBC excess return = v3_real_assets_pct
    """
    pi_excess = DELTA_RISK_AVERSION * (cov @ eq_weights)

    if confidence <= 0.01:
        post_excess = pi_excess.copy()
    else:
        # Pick matrix P (3 x 7)
        P = np.array(
            [
                [1.0, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                [0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
                [0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 0.5],
            ],
            dtype=float,
        )
        Q = np.array(
            [
                v1_spy_over_efa_pct / 100.0,
                v2_tlt_abs_pct / 100.0,
                v3_real_assets_pct / 100.0,
            ],
            dtype=float,
        )
        tau_cov = TAU * cov
        # He-Litterman diagonal view uncertainty scaled inversely by confidence
        omega_scale = (1.0 - min(0.95, max(0.05, confidence))) / max(0.05, confidence)
        omega = np.diag(np.diag(P @ tau_cov @ P.T)) * max(0.15, omega_scale)

        inv_tau_cov = np.linalg.inv(tau_cov)
        inv_omega = np.linalg.inv(omega)
        post_cov_inv = inv_tau_cov + P.T @ inv_omega @ P
        post_excess = np.linalg.solve(post_cov_inv, inv_tau_cov @ pi_excess + P.T @ inv_omega @ Q)

    post_total_ret = rf_rate + post_excess
    eq_total_ret = rf_rate + pi_excess

    # Long-only mean-variance utility maximization: max w^T mu - 0.5 * delta * w^T cov w
    n = len(ASSETS)

    def neg_utility(w: np.ndarray) -> float:
        return -(float(w @ post_excess) - 0.5 * DELTA_RISK_AVERSION * float(w @ cov @ w))

    res = minimize(
        neg_utility,
        eq_weights.copy(),
        method="SLSQP",
        bounds=[(0.02, max_weight)] * n,
        constraints=[{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}],
        options={"ftol": 1e-12, "maxiter": 400},
    )
    w_bl = np.maximum(0.0, res.x)
    w_bl = w_bl / np.sum(w_bl)

    return {
        "weights": w_bl,
        "eq_total_returns": eq_total_ret,
        "post_total_returns": post_total_ret,
    }


def build_efficient_frontier(exp_returns: np.ndarray, cov: np.ndarray, n_pts: int = 12) -> List[Dict[str, float]]:
    n = len(exp_returns)
    lo = float(np.min(exp_returns)) + 0.002
    hi = float(np.max(exp_returns)) - 0.002
    targets = np.linspace(lo, hi, n_pts)
    pts: List[Dict[str, float]] = []
    for t in targets:
        res = minimize(
            lambda w: float(w @ cov @ w),
            np.full(n, 1.0 / n),
            method="SLSQP",
            bounds=[(0.0, 0.60)] * n,
            constraints=[
                {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
                {"type": "eq", "fun": lambda w, tgt=t: float(w @ exp_returns) - tgt},
            ],
            options={"ftol": 1e-10, "maxiter": 300},
        )
        if res.success:
            vol = float(np.sqrt(max(float(res.x @ cov @ res.x), 1e-12)))
            pts.append({"vol_pct": round(vol * 100.0, 2), "ret_pct": round(float(t) * 100.0, 2)})
    return pts


def run_portfolio_suite(
    rf_rate: float = 0.0499,
    rf_date: str = "2026-12-17",
    *,
    v1_spy_over_efa_pct: float = 2.5,
    v2_tlt_abs_pct: float = 1.5,
    v3_real_assets_pct: float = 2.0,
    confidence: float = 0.65,
    max_weight: float = 0.45,
) -> Dict[str, Any]:
    cov = get_covariance_matrix()
    eq_w = np.array([a["eq_weight"] for a in ASSETS], dtype=float)
    eq_w = eq_w / np.sum(eq_w)

    bl = solve_black_litterman(
        cov,
        eq_w,
        rf_rate,
        v1_spy_over_efa_pct=v1_spy_over_efa_pct,
        v2_tlt_abs_pct=v2_tlt_abs_pct,
        v3_real_assets_pct=v3_real_assets_pct,
        confidence=confidence,
        max_weight=max_weight,
    )
    rp_w = solve_risk_parity(cov)

    eq_stats = compute_portfolio_stats(eq_w, bl["eq_total_returns"], cov, rf_rate, eq_w)
    bl_stats = compute_portfolio_stats(bl["weights"], bl["post_total_returns"], cov, rf_rate, eq_w)
    rp_stats = compute_portfolio_stats(rp_w, bl["eq_total_returns"], cov, rf_rate, eq_w)
    frontier = build_efficient_frontier(bl["post_total_returns"], cov)

    assets_out = []
    for i, a in enumerate(ASSETS):
        assets_out.append(
            {
                **a,
                "eq_return_pct": round(float(bl["eq_total_returns"][i]) * 100.0, 2),
                "post_return_pct": round(float(bl["post_total_returns"][i]) * 100.0, 2),
                "vol_pct": round(a["vol"] * 100.0, 1),
            }
        )

    return {
        "rf_rate_pct": round(rf_rate * 100.0, 2),
        "rf_date": rf_date,
        "views": {
            "v1_spy_over_efa_pct": v1_spy_over_efa_pct,
            "v2_tlt_abs_pct": v2_tlt_abs_pct,
            "v3_real_assets_pct": v3_real_assets_pct,
            "confidence": confidence,
            "max_weight": max_weight,
        },
        "assets": assets_out,
        "portfolios": {
            "bl": bl_stats,
            "rp": rp_stats,
            "eq": eq_stats,
        },
        "frontier": frontier,
        "corr_matrix": CORR_MATRIX.tolist(),
    }
