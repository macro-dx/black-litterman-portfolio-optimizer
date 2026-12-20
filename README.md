# Black-Litterman & Risk-Parity Optimizer

Multi-asset portfolio construction workbench combining Market-Cap Equilibrium reverse optimization, Black-Litterman posterior view blending, Equal Risk Contribution (Risk Parity), and Efficient Frontier generation across 7 liquid ETF benchmarks (`SPY`, `EFA`, `AGG`, `TLT`, `LQD`, `GLD`, `DBC`) anchored to live FRED 10Y Treasury yields (`DGS10`).

## Quick Start

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
python backend/scripts/generate_snapshots.py
python backend/evals/run_evals.py
pytest -q
uvicorn app.main:app --app-dir backend --reload --port 8000
```
