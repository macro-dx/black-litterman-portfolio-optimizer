(function () {
  "use strict";

  let data = null;
  let mode = "bl";
  let timer = null;

  function renderFrontier() {
    const pts = data.frontier || [];
    if (!pts.length) return;
    const W = 520, H = 220, pad = { top: 20, right: 20, bottom: 30, left: 46 };
    const plotW = W - pad.left - pad.right, plotH = H - pad.top - pad.bottom;

    const allVols = [...pts.map((p) => p.vol_pct), data.portfolios.bl.volatility_pct, data.portfolios.rp.volatility_pct, data.portfolios.eq.volatility_pct];
    const allRets = [...pts.map((p) => p.ret_pct), data.portfolios.bl.expected_return_pct, data.portfolios.rp.expected_return_pct, data.portfolios.eq.expected_return_pct];
    const minV = Math.min(...allVols) - 0.8;
    const maxV = Math.max(...allVols) + 0.8;
    const minR = Math.min(...allRets) - 0.4;
    const maxR = Math.max(...allRets) + 0.4;

    const xS = (v) => pad.left + ((v - minV) / Math.max(maxV - minV, 1)) * plotW;
    const yS = (r) => pad.top + plotH - ((r - minR) / Math.max(maxR - minR, 0.5)) * plotH;

    const path = pts.map((p, i) => `${i === 0 ? "M" : "L"}${xS(p.vol_pct).toFixed(1)},${yS(p.ret_pct).toFixed(1)}`).join(" ");
    const bl = data.portfolios.bl, rp = data.portfolios.rp, eq = data.portfolios.eq;

    document.getElementById("frontier-svg-wrap").innerHTML = `
      <svg viewBox="0 0 ${W} ${H}">
        <line x1="${pad.left}" y1="${pad.top}" x2="${W - pad.right}" y2="${pad.top}" stroke="#E4E4E7" />
        <line x1="${pad.left}" y1="${pad.top + plotH}" x2="${W - pad.right}" y2="${pad.top + plotH}" stroke="#CBD5E1" />
        <path d="${path}" fill="none" stroke="#94A3B8" stroke-width="2" stroke-dasharray="4 3" />
        <circle cx="${xS(eq.volatility_pct).toFixed(1)}" cy="${yS(eq.expected_return_pct).toFixed(1)}" r="5.5" fill="#0F172A" />
        <text x="${(xS(eq.volatility_pct) + 8).toFixed(1)}" y="${(yS(eq.expected_return_pct) + 4).toFixed(1)}" font-size="10.5" fill="#0F172A" font-weight="600">Eq</text>
        <circle cx="${xS(rp.volatility_pct).toFixed(1)}" cy="${yS(rp.expected_return_pct).toFixed(1)}" r="5.5" fill="#15803D" />
        <text x="${(xS(rp.volatility_pct) + 8).toFixed(1)}" y="${(yS(rp.expected_return_pct) + 4).toFixed(1)}" font-size="10.5" fill="#15803D" font-weight="600">RP</text>
        <circle cx="${xS(bl.volatility_pct).toFixed(1)}" cy="${yS(bl.expected_return_pct).toFixed(1)}" r="6.5" fill="#1D4ED8" stroke="#FFFFFF" stroke-width="2" />
        <text x="${(xS(bl.volatility_pct) + 9).toFixed(1)}" y="${(yS(bl.expected_return_pct) - 6).toFixed(1)}" font-size="11" fill="#1D4ED8" font-weight="700">BL</text>
        <text x="${pad.left - 6}" y="${pad.top + 4}" text-anchor="end" font-size="10.5" fill="#64748B">${maxR.toFixed(1)}%</text>
        <text x="${pad.left - 6}" y="${pad.top + plotH}" text-anchor="end" font-size="10.5" fill="#64748B">${minR.toFixed(1)}%</text>
        <text x="${pad.left}" y="${H - 6}" font-size="10.5" fill="#64748B">Vol ${minV.toFixed(1)}%</text>
        <text x="${W - pad.right}" y="${H - 6}" text-anchor="end" font-size="10.5" fill="#64748B">Vol ${maxV.toFixed(1)}%</text>
      </svg>
    `;
  }

  function renderAll() {
    if (!data) return;
    const p = data.portfolios[mode];
    const eq = data.portfolios.eq;
    const retDiffBps = Math.round((p.expected_return_pct - eq.expected_return_pct) * 100);

    document.getElementById("k-ret").textContent = `${p.expected_return_pct.toFixed(2)}%`;
    document.getElementById("k-ret-d").textContent = `${retDiffBps >= 0 ? "+" : ""}${retDiffBps} bps vs. Eq.`;
    document.getElementById("k-vol").textContent = `${p.volatility_pct.toFixed(2)}%`;
    document.getElementById("k-rf-lbl").textContent = `Sharpe Ratio (rf ${data.rf_rate_pct.toFixed(2)}%)`;
    document.getElementById("k-sharpe").textContent = p.sharpe_ratio.toFixed(2);
    document.getElementById("k-rf-date").textContent = `FRED 10Y UST (${data.rf_date})`;
    document.getElementById("k-turn").textContent = `${p.turnover_pct.toFixed(1)}%`;

    document.getElementById("active-solver-tag").textContent =
      mode === "bl" ? "Black-Litterman Posterior" : mode === "rp" ? "Equal Risk Contribution" : "Market Equilibrium";

    document.getElementById("alloc-bars").innerHTML = data.assets
      .map((a, i) => {
        const w = p.weights_pct[i];
        const rc = p.risk_contrib_pct[i];
        return `
          <div class="alloc-row">
            <div class="alloc-top">
              <span><strong class="mono">${a.ticker}</strong> &middot; ${a.name}</span>
              <span class="mono"><strong>${w.toFixed(1)}%</strong> wt &nbsp;|&nbsp; <span class="cobalt">${rc.toFixed(1)}%</span> risk</span>
            </div>
            <div class="bar-dual">
              <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, w * 2.1).toFixed(1)}%;background:#0F172A;"></div></div>
              <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, rc * 2.1).toFixed(1)}%;background:#1D4ED8;"></div></div>
            </div>
          </div>
        `;
      })
      .join("");

    document.getElementById("returns-tbody").innerHTML = data.assets
      .map(
        (a, i) => `
        <tr>
          <td><strong class="mono">${a.ticker}</strong> ${a.asset_class}</td>
          <td class="num mono">${a.vol_pct.toFixed(1)}%</td>
          <td class="num mono">${a.eq_return_pct.toFixed(2)}%</td>
          <td class="num mono cobalt">${a.post_return_pct.toFixed(2)}%</td>
          <td class="num mono"><strong>${data.portfolios.bl.weights_pct[i].toFixed(1)}%</strong></td>
          <td class="num mono">${data.portfolios.rp.weights_pct[i].toFixed(1)}%</td>
        </tr>
      `
      )
      .join("");

    if (data.evals) {
      document.getElementById("evals-tbody").innerHTML = data.evals.results
        .map(
          (r) => `
          <tr>
            <td class="mono">${r.id}</td>
            <td class="mono">${r.check}</td>
            <td><span class="tag ${r.passed ? "tag-green" : "tag-red"} mono">${r.passed ? "PASS" : "FAIL"}</span></td>
            <td class="mono">${r.detail}</td>
          </tr>
        `
        )
        .join("");
    }

    renderFrontier();
  }

  async function recomputeFromSliders() {
    const v1 = parseFloat(document.getElementById("sl-v1").value);
    const v2 = parseFloat(document.getElementById("sl-v2").value);
    const v3 = parseFloat(document.getElementById("sl-v3").value);
    const conf = parseFloat(document.getElementById("sl-conf").value) / 100;

    document.getElementById("v1-val").textContent = `${v1 >= 0 ? "+" : ""}${v1.toFixed(1)}%`;
    document.getElementById("v2-val").textContent = `${v2 >= 0 ? "+" : ""}${v2.toFixed(1)}%`;
    document.getElementById("v3-val").textContent = `${v3 >= 0 ? "+" : ""}${v3.toFixed(1)}%`;
    document.getElementById("vc-val").textContent = `${Math.round(conf * 100)}%`;

    mode = "bl";
    document.querySelectorAll(".mode-btn").forEach((b) => b.classList.toggle("active", b.dataset.mode === "bl"));

    try {
      const res = await fetch("/api/optimize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          rf_rate_pct: data.rf_rate_pct,
          v1_spy_over_efa_pct: v1,
          v2_tlt_abs_pct: v2,
          v3_real_assets_pct: v3,
          confidence: conf,
        }),
      });
      if (res.ok) {
        const updated = await res.json();
        updated.evals = data.evals;
        data = updated;
        renderAll();
        return;
      }
    } catch (_e) {
      // Static fallback tilt when API is offline
    }

    const eqW = data.portfolios.eq.weights_pct;
    const raw = data.assets.map((a, i) => {
      let w = eqW[i];
      if (a.ticker === "SPY") w += v1 * 2.2 * conf;
      if (a.ticker === "EFA") w = Math.max(2, w - v1 * 1.9 * conf);
      if (a.ticker === "TLT") w = Math.max(2, w + v2 * 2.0 * conf);
      if (a.ticker === "GLD" || a.ticker === "DBC") w = Math.max(2, w + v3 * 1.1 * conf);
      return Math.max(2, w);
    });
    const sum = raw.reduce((a, b) => a + b, 0);
    const blW = raw.map((x) => (x / sum) * 100);
    data.portfolios.bl.weights_pct = blW;
    data.portfolios.bl.turnover_pct = blW.reduce((acc, w, i) => acc + Math.abs(w - eqW[i]), 0) / 2;
    renderAll();
  }

  function wireControls() {
    document.querySelectorAll(".mode-btn").forEach((b) => {
      b.addEventListener("click", () => {
        mode = b.dataset.mode;
        document.querySelectorAll(".mode-btn").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        renderAll();
      });
    });

    document.querySelectorAll(".wb-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".wb-tab").forEach((t) => t.classList.remove("active"));
        document.querySelectorAll(".wb-panel").forEach((p) => p.classList.remove("active"));
        tab.classList.add("active");
        document.getElementById(`wb-${tab.dataset.wb}`).classList.add("active");
      });
    });

    ["sl-v1", "sl-v2", "sl-v3", "sl-conf"].forEach((id) => {
      document.getElementById(id).addEventListener("input", () => {
        clearTimeout(timer);
        timer = setTimeout(recomputeFromSliders, 120);
      });
    });

    document.getElementById("reset-views").addEventListener("click", () => {
      document.getElementById("sl-v1").value = "2.5";
      document.getElementById("sl-v2").value = "1.5";
      document.getElementById("sl-v3").value = "2.0";
      document.getElementById("sl-conf").value = "65";
      recomputeFromSliders();
    });
  }

  async function init() {
    wireControls();
    try {
      const resp = await fetch("data/universe.json");
      if (!resp.ok) throw new Error("Missing static snapshot");
      data = await resp.json();
    } catch (_e) {
      const resp = await fetch("/api/universe");
      data = await resp.json();
    }
    renderAll();
  }

  init();
})();
