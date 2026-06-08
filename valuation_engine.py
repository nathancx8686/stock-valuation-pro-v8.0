"""
Valuation Engine v10.0 — Multi-Model Valuation Calculator
=========================================================
Architecture: DUAL-TRACK (same philosophy as forecast_engine.py)
  - LLM fills valuation_params (PE anchors, company type, peer data)
  - This engine computes ALL valuation math (DCF, PE targets, EV/EBITDA, blending, sanity gates)
  - Zero qualitative judgment — pure arithmetic

Inputs:
  1. valuation_params.json  — LLM-filled parameter sheet
  2. forecast_output.json   — output from forecast_engine.py (base/bear/bull + wacc)

Output:
  valuation_output.json — complete valuation with all models, blending, and sanity gates

Usage:
  python valuation_engine.py <valuation_params.json> <forecast_output.json>

Design principles (from user V4 + v10.0 architecture):
  - ALL math in Python — LLM reads output JSON verbatim, does ZERO arithmetic
  - TAM/market-cap hard gate prevents runaway valuations
  - Low-base distortion guard for turnaround / near-zero EPS situations
  - Dual-PE divergence audit (GAAP vs Non-GAAP path)
  - Data flows from HANDOFF chain — never hardcoded
"""

import json
import sys
import os
import math

# ═══════════════════════════════════════════════════════════════
# COMPANY TYPE → MODEL WEIGHT MAPPING (from Step 13 前置)
# ═══════════════════════════════════════════════════════════════
COMPANY_TYPE_WEIGHTS = {
    1: {"PE": 0.50, "DCF": 0.30, "EV_EBITDA": 0.20, "name": "High-Growth SaaS"},
    2: {"PE": 0.35, "DCF": 0.40, "EV_EBITDA": 0.25, "name": "Stable SaaS/Platform"},
    3: {"PE": 0.45, "DCF": 0.30, "EV_EBITDA": 0.25, "name": "Semiconductor/Hardware"},
    4: {"PE": 0.40, "DCF": 0.35, "EV_EBITDA": 0.25, "name": "Consumer/Defensive"},
    5: {"PE": 0.00, "DCF": 0.40, "EV_EBITDA": 0.60, "name": "Loss-Making Growth"},
}

# ═══════════════════════════════════════════════════════════════
# UTILITY FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def calculate_growth_rate_safely(base_val, target_val):
    """
    Low-base distortion guard. If base EPS is near-zero or negative,
    percentage growth is meaningless (e.g., -0.02 to 0.90 = +4600%).
    Returns absolute delta description instead.
    """
    if abs(base_val) < 0.10:
        delta = target_val - base_val
        return {
            "type": "turnaround",
            "abs_change": round(delta, 2),
            "display": f"Turnaround (+${delta:.2f} abs)",
            "suppress_pct": True
        }
    growth = ((target_val - base_val) / abs(base_val)) * 100
    return {
        "type": "percentage",
        "pct": round(growth, 1),
        "display": f"{growth:+.1f}%",
        "suppress_pct": False
    }


def get_rate_pe_adjustment(ust_10yr_pct):
    """
    Mechanical PE adjustment for interest rate environment.
    Based on Gordon Model: PE = 1/(Rf + ERP - g).
    Higher rates → lower PE, all else equal.
    """
    if ust_10yr_pct >= 5.5:
        return -0.20, "Severe compression (-20%)"
    elif ust_10yr_pct >= 5.0:
        return -0.15, "Strong compression (-15%)"
    elif ust_10yr_pct >= 4.5:
        return -0.07, "Moderate compression (-7%)"
    elif ust_10yr_pct >= 4.0:
        return -0.03, "Mild compression (-3%)"
    else:
        return 0.0, "No rate adjustment"


def pv_factor(rate, n):
    """Present value discount factor: 1 / (1 + rate)^n"""
    return 1.0 / ((1.0 + rate) ** n) if rate > -1 else 0.0


# ═══════════════════════════════════════════════════════════════
# MODEL 1: PE-BASED VALUATION
# ═══════════════════════════════════════════════════════════════

def calculate_pe_targets(forecast_base, pe_anchors, gaap_nongaap_ratio_hist,
                         ke_pct, current_price, ust_10yr_pct):
    """
    Per-year PE target prices with dual-path (GAAP + Non-GAAP) validation.

    Args:
        forecast_base: dict with FY+1E..FY+5E from forecast_engine output
        pe_anchors: list of 5 Non-GAAP PE targets (LLM-filled, one per year)
        gaap_nongaap_ratio_hist: historical GAAP/Non-GAAP EPS ratio
        ke_pct: cost of equity in percent
        current_price: current stock price
        ust_10yr_pct: 10-year UST yield for rate adjustment logging
    """
    ke = ke_pct / 100.0
    years = ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]
    rate_adj, rate_note = get_rate_pe_adjustment(ust_10yr_pct)

    per_year = {}
    for i, y in enumerate(years):
        fy = forecast_base[y]
        gaap_eps = fy["gaap_eps"]
        nongaap_eps = fy["nongaap_eps"]
        target_pe_ng = pe_anchors[i]  # Non-GAAP PE anchor (from LLM)

        # Path A: Non-GAAP target = Non-GAAP EPS × Non-GAAP PE
        nongaap_target = nongaap_eps * target_pe_ng

        # Path B: GAAP target = GAAP EPS × implied GAAP PE
        # If G/NG ratio = 0.93, and GAAP EPS = NG EPS × 0.93,
        # then GAAP PE = NG PE / 0.93 to give same price (consistency).
        # Divergence arises when forecast ratio ≠ historical ratio.
        forecast_gng = gaap_eps / nongaap_eps if abs(nongaap_eps) > 0.001 else 0
        implied_gaap_pe = target_pe_ng / gaap_nongaap_ratio_hist if gaap_nongaap_ratio_hist > 0 else target_pe_ng
        gaap_target = gaap_eps * implied_gaap_pe

        # Divergence check
        divergence = 0.0
        if nongaap_target > 0:
            divergence = abs(gaap_target - nongaap_target) / nongaap_target * 100

        # PV of target price (discount back to today)
        pv_f = pv_factor(ke, i + 1)
        pv_nongaap = nongaap_target * pv_f

        # vs current
        vs_current = ((nongaap_target - current_price) / current_price * 100) if current_price > 0 else 0

        per_year[y] = {
            "gaap_eps": round(gaap_eps, 2),
            "nongaap_eps": round(nongaap_eps, 2),
            "target_pe_nongaap": target_pe_ng,
            "implied_pe_gaap": round(implied_gaap_pe, 1),
            "nongaap_target": round(nongaap_target, 2),
            "gaap_target": round(gaap_target, 2),
            "divergence_pct": round(divergence, 1),
            "pv_factor": round(pv_f, 4),
            "pv_target": round(pv_nongaap, 2),
            "vs_current_pct": round(vs_current, 1),
            "forecast_gng_ratio": round(forecast_gng, 3),
        }

    avg_div = sum(per_year[y]["divergence_pct"] for y in years) / 5

    return {
        "per_year": per_year,
        "rate_adjustment_applied": rate_adj,
        "rate_adjustment_note": rate_note,
        "avg_divergence_pct": round(avg_div, 1),
        "dual_path_verdict": "PASS" if avg_div < 15 else "FAIL",
        "target_12m": round(per_year["FY+1E"]["nongaap_target"], 2),
        "target_5yr_pv": round(per_year["FY+5E"]["pv_target"], 2),
        "target_5yr_nominal": round(per_year["FY+5E"]["nongaap_target"], 2),
    }


# ═══════════════════════════════════════════════════════════════
# MODEL 1b: FCF YIELD VALUATION (Price/FCF multiple approach)
# ═══════════════════════════════════════════════════════════════

def calculate_fcf_targets(forecast_base, fcf_yield_anchors, ke_pct, wacc_pct,
                          current_price, pe_result=None,
                          historical_pfcf_median=None, ltm_fcf_growth_pct=None):
    """
    Per-year FCF-based target prices using Price/FCF multiples (inverse of FCF Yield).

    3-Layer approach:
      Layer 1: Historical P/FCF percentile anchor (fcf_yield_anchors from LLM/data)
      Layer 2: Theoretical equilibrium = 1/(WACC - long-term FCF growth)
      Layer 3: Quality cross-check vs PE model

    Args:
        forecast_base: dict with FY+1E..FY+5E from forecast_engine output
        fcf_yield_anchors: list of 5 target FCF yields in % (one per year, LLM-filled)
                          e.g. [3.2, 3.3, 3.4, 3.5, 3.6] — rising = multiple compression
        ke_pct: cost of equity for discounting
        wacc_pct: for theoretical equilibrium calculation
        current_price: current stock price
        pe_result: PE model output (for cross-check)
        historical_pfcf_median: historical median P/FCF (for context)
        ltm_fcf_growth_pct: long-term FCF growth estimate (for equilibrium calc)
    """
    ke = ke_pct / 100.0
    years = ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]

    per_year = {}
    for i, y in enumerate(years):
        fy = forecast_base[y]
        # FCF/Share from forecast: use strict_fcf (OCF - CapEx - SBC)
        strict_fcf_B = fy.get("strict_fcf_B", 0)
        shares_M = fy.get("ending_shares_M", 1)
        fcf_per_share = strict_fcf_B * 1000 / shares_M if shares_M > 0 else 0  # $B * 1000 / M = $/share

        # Target yield → P/FCF multiple
        target_yield = fcf_yield_anchors[i] / 100.0 if fcf_yield_anchors[i] > 0 else 0.035
        price_fcf_multiple = 1.0 / target_yield if target_yield > 0 else 0

        # Target price = FCF/Share × P/FCF multiple
        fcf_target = fcf_per_share * price_fcf_multiple

        # PV discount
        pv_f = pv_factor(ke, i + 1)
        pv_target = fcf_target * pv_f

        # vs current
        vs_current = ((fcf_target - current_price) / current_price * 100) if current_price > 0 else 0

        # Cross-check vs PE model (if available)
        pe_divergence = None
        if pe_result and pe_result.get("per_year", {}).get(y):
            pe_price_y = pe_result["per_year"][y].get("nongaap_target", 0)
            if pe_price_y > 0 and fcf_target > 0:
                pe_divergence = round((fcf_target - pe_price_y) / pe_price_y * 100, 1)

        per_year[y] = {
            "fcf_per_share": round(fcf_per_share, 2),
            "target_yield_pct": round(target_yield * 100, 2),
            "price_fcf_multiple": round(price_fcf_multiple, 1),
            "fcf_target": round(fcf_target, 2),
            "pv_factor": round(pv_f, 4),
            "pv_target": round(pv_target, 2),
            "vs_current_pct": round(vs_current, 1),
            "pe_divergence_pct": pe_divergence,
        }

    # Theoretical equilibrium: P/FCF = 1 / (WACC - g)
    equilibrium = {}
    if ltm_fcf_growth_pct is not None and wacc_pct > ltm_fcf_growth_pct:
        eq_yield = (wacc_pct - ltm_fcf_growth_pct) / 100.0
        eq_multiple = 1.0 / eq_yield if eq_yield > 0 else 0
        equilibrium = {
            "wacc_pct": wacc_pct,
            "fcf_growth_pct": ltm_fcf_growth_pct,
            "theoretical_yield_pct": round(eq_yield * 100, 2),
            "theoretical_pfcf": round(eq_multiple, 1),
            "note": f"Gordon model: P/FCF = 1/({wacc_pct:.1f}% - {ltm_fcf_growth_pct:.1f}%) = {eq_multiple:.1f}x"
        }

    # PE cross-check summary
    pe_crosscheck = {}
    divergences = [v["pe_divergence_pct"] for v in per_year.values() if v["pe_divergence_pct"] is not None]
    if divergences:
        avg_div = sum(abs(d) for d in divergences) / len(divergences)
        pe_crosscheck = {
            "avg_divergence_pct": round(avg_div, 1),
            "verdict": "CONSISTENT" if avg_div < 15 else "MODERATE_GAP" if avg_div < 30 else "LARGE_GAP",
            "note": "FCF model vs PE model价格差异" + (
                " — 正常(FCF≈NI)" if avg_div < 15 else
                " — 检查SBC/CapEx对FCF的影响" if avg_div < 30 else
                " — 模型假设有根本分歧"
            ),
        }

    return {
        "per_year": per_year,
        "target_12m": round(per_year["FY+1E"]["fcf_target"], 2),
        "target_5yr_pv": round(per_year["FY+5E"]["pv_target"], 2),
        "target_5yr_nominal": round(per_year["FY+5E"]["fcf_target"], 2),
        "historical_pfcf_median": historical_pfcf_median,
        "equilibrium": equilibrium,
        "pe_crosscheck": pe_crosscheck,
    }


# ═══════════════════════════════════════════════════════════════
# MODEL 2: DCF VALUATION
# ═══════════════════════════════════════════════════════════════

def calculate_dcf(forecast_base, wacc_pct, terminal_growth_pct,
                  cash_B, debt_B, shares_M,
                  stage2_decay_factor=0.80,
                  minority_interest_B=0.0,
                  historical_actuals=None):
    """
    Three-stage DCF with full projection table (matches spreadsheet format).

    Stage 1 (Years 1-5):  Explicit forecast from forecast_engine (Revenue, FCF detail)
    Stage 2 (Years 6-10): Revenue growth decays from Stage 1 exit rate toward terminal g
                          FCF Margin = Stage 1 final year FCF Margin (stabilized)
    Stage 3 (Year 10+):   Gordon Growth terminal value on Year 10 FCF

    Args:
        forecast_base: dict with FY+1E..FY+5E from forecast_engine
        wacc_pct: discount rate (%)
        terminal_growth_pct: perpetual growth rate (%)
        cash_B: cash + short-term investments ($B)
        debt_B: total debt ($B)
        shares_M: diluted shares (millions)
        stage2_decay_factor: how fast Stage 1 exit growth decays toward terminal g
                             0.80 = each year retains 80% of prior excess growth
        minority_interest_B: minority interest to deduct ($B), default 0
        historical_actuals: optional list of dicts with historical data for the table
                           [{"label": "FY2021", "revenue_B": 365.8, "fcf_B": 92.9}, ...]

    Returns:
        Full DCF output including:
        - key_assumptions: input parameters summary
        - projection_table: year-by-year Revenue/Growth/FCF/Margin/CV/PV
        - valuation_bridge: EV → +Cash → -Debt → -Minority → Equity → /Shares → target
        - dcf_per_share: final intrinsic value
    """
    wacc = wacc_pct / 100.0
    tg = terminal_growth_pct / 100.0

    if wacc <= tg:
        return {
            "error": f"WACC ({wacc_pct}%) <= terminal growth ({terminal_growth_pct}%), DCF invalid",
            "dcf_per_share": 0.0,
            "valid": False,
        }

    years_s1 = ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]

    # ── Stage 1: Extract from forecast_engine (Years 1-5) ──
    stage1_rows = []
    for i, y in enumerate(years_s1):
        fy = forecast_base[y]
        rev = fy["revenue_B"]
        fcf = fy["strict_fcf_B"]
        fcf_margin = fcf / rev if rev > 0 else 0
        rev_growth = fy.get("revenue_yoy_pct", fy.get("revenue_growth_pct", 0)) or 0
        stage1_rows.append({
            "year_idx": i + 1,
            "label": y,
            "revenue_B": round(rev, 2),
            "revenue_growth_pct": round(rev_growth, 1),
            "ocf_B": round(fy.get("ocf_B", 0), 2),
            "sbc_B": round(fy.get("sbc_B", 0), 2),
            "capex_B": round(fy.get("capex_B", 0), 2),
            "fcf_B": round(fcf, 2),
            "fcf_margin_pct": round(fcf_margin * 100, 1),
        })

    # Stage 1 exit values (used to seed Stage 2)
    s1_exit_rev = stage1_rows[-1]["revenue_B"]
    s1_exit_growth = stage1_rows[-1]["revenue_growth_pct"] / 100.0
    s1_exit_fcf_margin = stage1_rows[-1]["fcf_margin_pct"] / 100.0

    # ── Stage 2: Decay growth toward terminal g (Years 6-10) ──
    stage2_rows = []
    prev_rev = s1_exit_rev
    excess_growth = s1_exit_growth - tg  # growth above terminal rate

    for j in range(5):  # years 6-10
        year_idx = 6 + j
        # Decay: each year, excess growth shrinks by decay_factor
        excess_growth = excess_growth * stage2_decay_factor
        growth_rate = tg + excess_growth
        # Floor: never grow below terminal growth rate
        growth_rate = max(growth_rate, tg)

        rev = prev_rev * (1 + growth_rate)
        fcf = rev * s1_exit_fcf_margin
        stage2_rows.append({
            "year_idx": year_idx,
            "label": f"FY+{year_idx}E",
            "revenue_B": round(rev, 2),
            "revenue_growth_pct": round(growth_rate * 100, 1),
            "fcf_B": round(fcf, 2),
            "fcf_margin_pct": round(s1_exit_fcf_margin * 100, 1),
        })
        prev_rev = rev

    # ── Discount all 10 years + Terminal Value ──
    all_forecast_rows = stage1_rows + stage2_rows
    pv_sum = 0.0
    projection_table = []

    for row in all_forecast_rows:
        idx = row["year_idx"]
        disc = pv_factor(wacc, idx)
        pv = row["fcf_B"] * disc
        pv_sum += pv

        proj = dict(row)
        proj["discount_factor"] = round(disc, 4)
        proj["pv_fcf_B"] = round(pv, 2)
        proj["continuing_value_B"] = None  # only on last year
        projection_table.append(proj)

    # Terminal Value on Year 10 FCF
    fcf_10 = all_forecast_rows[-1]["fcf_B"]
    terminal_value = (fcf_10 * (1 + tg)) / (wacc - tg)
    pv_tv = terminal_value * pv_factor(wacc, 10)
    pv_sum += pv_tv

    # Annotate terminal value on last row
    projection_table[-1]["continuing_value_B"] = round(terminal_value, 2)
    projection_table[-1]["pv_fcf_B"] = round(
        projection_table[-1]["pv_fcf_B"] + pv_tv, 2)  # combine last year PV + TV PV

    # ── Revenue CAGR across forecast period ──
    rev_start = stage1_rows[0]["revenue_B"]
    rev_end = all_forecast_rows[-1]["revenue_B"]
    rev_cagr_10yr = ((rev_end / rev_start) ** (1.0 / 10) - 1) * 100 if rev_start > 0 else None

    # ── Valuation Bridge ──
    ev = pv_sum
    pv_stage1 = sum(r["pv_fcf_B"] for r in projection_table[:5])
    pv_stage2_plus_tv = ev - pv_stage1

    equity_value = ev + cash_B - debt_B - minority_interest_B
    per_share = (equity_value * 1000) / shares_M if shares_M > 0 else 0
    tv_pct = (pv_tv / ev * 100) if ev > 0 else 0

    valuation_bridge = {
        "enterprise_value_B": round(ev, 2),
        "ev_pct": 100.0,
        "cash_B": round(cash_B, 2),
        "cash_pct": round(cash_B / (ev + cash_B) * 100, 1) if (ev + cash_B) > 0 else 0,
        "ev_plus_cash_B": round(ev + cash_B, 2),
        "minority_interest_B": round(minority_interest_B, 2),
        "debt_B": round(debt_B, 2),
        "debt_pct": round(debt_B / (ev + cash_B) * 100, 1) if (ev + cash_B) > 0 else 0,
        "equity_value_B": round(equity_value, 2),
        "equity_pct": round(equity_value / (ev + cash_B) * 100, 1) if (ev + cash_B) > 0 else 0,
        "shares_M": round(shares_M, 1),
        "equity_value_per_share": round(per_share, 2),
    }

    # ── Key Assumptions summary ──
    key_assumptions = {
        "stage1_avg_growth_pct": round(
            sum(r["revenue_growth_pct"] for r in stage1_rows) / 5, 1),
        "stage1_exit_growth_pct": round(s1_exit_growth * 100, 1),
        "stage2_decay_factor": stage2_decay_factor,
        "stage2_exit_growth_pct": round(stage2_rows[-1]["revenue_growth_pct"], 1),
        "fcf_margin_stabilized_pct": round(s1_exit_fcf_margin * 100, 1),
        "discount_rate_pct": wacc_pct,
        "perpetual_growth_pct": terminal_growth_pct,
    }

    # ── Prepend historical actuals (if provided) ──
    if historical_actuals:
        for h in historical_actuals:
            h["discount_factor"] = None
            h["pv_fcf_B"] = None
            h["continuing_value_B"] = None
            h["year_idx"] = None
            h.setdefault("revenue_growth_pct", None)
            h.setdefault("fcf_margin_pct", None)

    return {
        "key_assumptions": key_assumptions,
        "historical_actuals": historical_actuals or [],
        "projection_table": projection_table,
        "valuation_bridge": valuation_bridge,
        "pv_stage1_B": round(pv_stage1, 2),
        "pv_stage2_plus_tv_B": round(pv_stage2_plus_tv, 2),
        "terminal_value_B": round(terminal_value, 2),
        "pv_terminal_B": round(pv_tv, 2),
        "tv_pct_of_ev": round(tv_pct, 1),
        "enterprise_value_B": round(ev, 2),
        "equity_value_B": round(equity_value, 2),
        "dcf_per_share": round(per_share, 2),
        "rev_cagr_10yr_pct": round(rev_cagr_10yr, 1) if rev_cagr_10yr else None,
        "shares_M": round(shares_M, 1),
        "valid": True,
    }


# ═══════════════════════════════════════════════════════════════
# MODEL 3: EV/EBITDA VALUATION
# ═══════════════════════════════════════════════════════════════

def calculate_ev_ebitda(forecast_base, target_multiple, cash_B, debt_B, shares_M):
    """
    EV/EBITDA valuation. Calculates for both FY+1E (near-term) and FY+5E (terminal).
    Target multiple is independent — NOT derived from PE.
    """
    results = {}
    for label, year_key in [("near_term", "FY+1E"), ("terminal", "FY+5E")]:
        ebitda = forecast_base[year_key]["ebitda_B"]
        ev = ebitda * target_multiple
        equity = ev - debt_B + cash_B
        per_share = (equity * 1000) / shares_M if shares_M > 0 else 0

        results[label] = {
            "year": year_key,
            "ebitda_B": round(ebitda, 2),
            "target_multiple": target_multiple,
            "target_ev_B": round(ev, 2),
            "equity_value_B": round(equity, 2),
            "per_share": round(per_share, 2),
        }
    return results


# ═══════════════════════════════════════════════════════════════
# MODEL BLENDING
# ═══════════════════════════════════════════════════════════════

def compare_models(pe_result, dcf_result, ev_result, current_price, fcf_result=None):
    """
    Compare PE/DCF/EV/FCF targets independently — NO blending/weighting.
    Identifies divergences and provides diagnostic reasoning hints.
    """
    pe_price = pe_result["target_12m"]
    dcf_price = dcf_result["dcf_per_share"] if dcf_result.get("valid", True) else 0
    ev_price = ev_result["near_term"]["per_share"]
    fcf_price = fcf_result["target_12m"] if fcf_result else 0

    models = {}
    if pe_price > 0:
        models["PE"] = pe_price
    if fcf_price > 0:
        models["FCF"] = fcf_price
    if dcf_price > 0:
        models["DCF"] = dcf_price
    if ev_price > 0:
        models["EV_EBITDA"] = ev_price

    # Pairwise divergence analysis
    divergences = []
    model_names = list(models.keys())
    for i in range(len(model_names)):
        for j in range(i + 1, len(model_names)):
            m1, m2 = model_names[i], model_names[j]
            p1, p2 = models[m1], models[m2]
            pct_diff = (p1 - p2) / min(p1, p2) * 100 if min(p1, p2) > 0 else 0
            divergences.append({
                "model_pair": f"{m1} vs {m2}",
                "prices": f"${p1:.0f} vs ${p2:.0f}",
                "divergence_pct": round(abs(pct_diff), 1),
                "higher_model": m1 if p1 > p2 else m2,
            })

    # Overall variance
    valid_prices = list(models.values())
    if len(valid_prices) >= 2:
        variance = (max(valid_prices) - min(valid_prices)) / min(valid_prices) * 100
    else:
        variance = 0

    # Divergence diagnostic hints
    diagnostics = []
    if pe_price > 0 and dcf_price > 0:
        pe_dcf_diff = abs(pe_price - dcf_price) / min(pe_price, dcf_price) * 100
        if pe_dcf_diff > 30:
            if pe_price > dcf_price:
                diagnostics.append("PE >> DCF: 市场给予高增长溢价，但现金流无法支撑 — 检查 terminal value 假设或 PE 是否偏高")
            else:
                diagnostics.append("DCF >> PE: 现金流强但市场不给高PE — 可能存在增长担忧或 WACC 偏低")
    if ev_price > 0 and dcf_price > 0:
        ev_dcf_diff = abs(ev_price - dcf_price) / min(ev_price, dcf_price) * 100
        if ev_dcf_diff > 30:
            diagnostics.append("EV/EBITDA vs DCF 分歧大: 检查 EV multiple 是否对标了正确的同行")
    if fcf_price > 0 and pe_price > 0:
        fcf_pe_diff = abs(fcf_price - pe_price) / min(fcf_price, pe_price) * 100
        if fcf_pe_diff > 20:
            if fcf_price > pe_price:
                diagnostics.append("FCF >> PE: FCF yield锚定偏低（偏贵），或 FCF conversion > 100% 推高了现金流估值")
            else:
                diagnostics.append("PE >> FCF: FCF yield锚定偏高（偏保守），或 SBC/CapEx侵蚀现金流导致FCF估值折价")
    if fcf_price > 0 and dcf_price > 0:
        fcf_dcf_diff = abs(fcf_price - dcf_price) / min(fcf_price, dcf_price) * 100
        if fcf_dcf_diff > 30:
            diagnostics.append("FCF Multiple vs DCF 分歧大: 倍数法隐含的perpetual g 与 DCF terminal growth 不一致")

    # Confidence based on model agreement
    if variance < 15:
        confidence = "HIGH"
    elif variance < 30:
        confidence = "MODERATE"
    elif variance < 50:
        confidence = "LOW"
    else:
        confidence = "VERY LOW"

    # vs current for each model
    model_vs_current = {}
    for name, price in models.items():
        model_vs_current[name] = round((price - current_price) / current_price * 100, 1)

    return {
        "models": {k: round(v, 2) for k, v in models.items()},
        "pe_price": round(pe_price, 2),
        "fcf_price": round(fcf_price, 2),
        "dcf_price": round(dcf_price, 2),
        "ev_price": round(ev_price, 2),
        "vs_current": model_vs_current,
        "divergences": divergences,
        "max_divergence_pct": round(variance, 1),
        "diagnostics": diagnostics,
        "confidence": confidence,
    }


def blend_models(pe_result, dcf_result, ev_result, company_type,
                 current_price, custom_weights=None):
    """
    DEPRECATED — kept for backward compatibility with report generator.
    Calls compare_models and adds a simple average as reference only.
    """
    comparison = compare_models(pe_result, dcf_result, ev_result, current_price)
    valid_prices = [v for v in comparison["models"].values() if v > 0]
    simple_avg = sum(valid_prices) / len(valid_prices) if valid_prices else 0
    vs_current = ((simple_avg - current_price) / current_price * 100) if current_price > 0 else 0

    return {
        "pe_price": comparison["pe_price"],
        "dcf_price": comparison["dcf_price"],
        "ev_price": comparison["ev_price"],
        "blended_target": round(simple_avg, 2),  # simple average, NOT weighted
        "vs_current_pct": round(vs_current, 1),
        "model_variance_pct": comparison["max_divergence_pct"],
        "confidence": comparison["confidence"],
        "note": "Simple average for reference only — each model should be evaluated independently",
    }


# ═══════════════════════════════════════════════════════════════
# SCENARIO TARGETS (Bull / Base / Bear)
# ═══════════════════════════════════════════════════════════════

def calculate_scenarios(forecast_output, pe_anchors, pe_bull_prem, pe_bear_disc,
                        current_price, ke_pct):
    """
    Bull/Base/Bear 5-year target prices using scenario EPS from forecast engine.
    Bear/Bull EPS come from forecast_engine's bear_case/bull_case outputs.
    """
    ke = ke_pct / 100.0
    base_fy5 = forecast_output["base_case"]["FY+5E"]
    pe_fy5 = pe_anchors[4]

    scenarios = {}

    # Base
    base_eps = base_fy5["nongaap_eps"]
    base_target = base_eps * pe_fy5
    base_pv = base_target * pv_factor(ke, 5)
    scenarios["base"] = _scenario_entry(base_eps, pe_fy5, base_target, base_pv, current_price)

    # Bull
    bull_fy5 = forecast_output.get("bull_case", {}).get("FY+5E", {})
    bull_eps = bull_fy5.get("nongaap_eps", base_eps * 1.15)
    bull_pe = round(pe_fy5 * pe_bull_prem, 1)
    bull_target = bull_eps * bull_pe
    bull_pv = bull_target * pv_factor(ke, 5)
    scenarios["bull"] = _scenario_entry(bull_eps, bull_pe, bull_target, bull_pv, current_price)

    # Bear
    bear_fy5 = forecast_output.get("bear_case", {}).get("FY+5E", {})
    bear_eps = bear_fy5.get("nongaap_eps", base_eps * 0.80)
    bear_pe = round(pe_fy5 * pe_bear_disc, 1)
    bear_target = bear_eps * bear_pe
    bear_pv = bear_target * pv_factor(ke, 5)
    scenarios["bear"] = _scenario_entry(bear_eps, bear_pe, bear_target, bear_pv, current_price)

    return scenarios


def _scenario_entry(eps, pe, target, pv, current_price):
    total_return = ((target - current_price) / current_price * 100) if current_price > 0 else 0
    annualized = ((target / current_price) ** (1 / 5) - 1) * 100 if current_price > 0 and target > 0 else 0
    return {
        "fy5_nongaap_eps": round(eps, 2),
        "fy5_pe": pe,
        "fy5_target_nominal": round(target, 2),
        "fy5_target_pv": round(pv, 2),
        "total_return_5yr_pct": round(total_return, 1),
        "annualized_return_pct": round(annualized, 1),
    }


# ═══════════════════════════════════════════════════════════════
# SANITY GATES (5-anchor + TAM cap + dual-PE audit)
# ═══════════════════════════════════════════════════════════════

def run_sanity_gates(blended, pe_result, dcf_result, forecast_base,
                     params, forecast_output):
    """
    5-Anchor validation framework + TAM market cap hard gate.
    Each gate returns PASS/FAIL with quantitative data — no LLM judgment.
    """
    gates = []
    current_price = params["current_price"]
    pe_percentiles = params["pe_percentiles"]
    target_pe = params["pe_base_anchors"][0]  # FY+1E PE for validation

    # ── Anchor 1: Historical Percentile ──
    if target_pe <= pe_percentiles["p25"]:
        pctile = f"≤P25 ({pe_percentiles['p25']:.1f}x)"
    elif target_pe <= pe_percentiles["p50"]:
        pctile = f"P25-P50"
    elif target_pe <= pe_percentiles["p75"]:
        pctile = f"P50-P75"
    elif target_pe <= pe_percentiles["p90"]:
        pctile = f"P75-P90"
    else:
        pctile = f">P90 ({pe_percentiles['p90']:.1f}x)"

    gates.append({
        "anchor": 1, "name": "Historical Percentile",
        "value": f"FY+1E PE {target_pe:.1f}x at {pctile}",
        "threshold": f"≤ P90 ({pe_percentiles['p90']:.1f}x)",
        "result": "PASS" if target_pe <= pe_percentiles["p90"] else "FAIL",
    })

    # ── Anchor 2: PEG Ratio ──
    fy1_ng = forecast_base["FY+1E"]["nongaap_eps"]
    fy2_ng = forecast_base["FY+2E"]["nongaap_eps"]
    eps_growth = ((fy2_ng - fy1_ng) / abs(fy1_ng) * 100) if abs(fy1_ng) > 0.01 else 0
    peg = target_pe / eps_growth if eps_growth > 1.0 else 999.0
    peg_ceil = params.get("peg_ceiling", 1.8)

    gates.append({
        "anchor": 2, "name": "PEG Ratio",
        "value": f"PEG = {target_pe:.1f} / {eps_growth:.1f}% = {peg:.2f}",
        "threshold": f"≤ {peg_ceil:.1f}",
        "result": "PASS" if peg <= peg_ceil else "FAIL",
    })

    # ── Anchor 3: Peer Relative Valuation ──
    peers = params.get("peers", [])
    if peers:
        peer_avg = sum(p["forward_pe"] for p in peers) / len(peers)
        premium = ((target_pe - peer_avg) / peer_avg * 100) if peer_avg > 0 else 0
        peer_pass = abs(premium) < 50
    else:
        peer_avg = 0
        premium = 0
        peer_pass = True

    gates.append({
        "anchor": 3, "name": "Peer Relative",
        "value": f"Target {target_pe:.1f}x vs peer avg {peer_avg:.1f}x ({premium:+.1f}%)",
        "threshold": "Premium/discount < 50%",
        "result": "PASS" if peer_pass else "FAIL",
        "peers": [{"name": p["name"], "pe": p["forward_pe"]} for p in peers],
    })

    # ── Anchor 4: DCF Implied Perpetual Growth ──
    fy1_fcf_B = forecast_base["FY+1E"]["strict_fcf_B"]
    shares = forecast_base["FY+1E"]["ending_shares_M"]
    fcf_ps = (fy1_fcf_B * 1000) / shares if shares > 0 else 0
    wacc = params["wacc_pct"] / 100.0
    implied_g = (wacc - fcf_ps / current_price) * 100 if current_price > 0 and fcf_ps > 0 else 0
    gdp_nom = params.get("gdp_nominal_growth_pct", 4.5)

    gates.append({
        "anchor": 4, "name": "DCF Implied Growth",
        "value": f"Implied perpetual growth: {implied_g:.1f}%",
        "threshold": f"< 2× nominal GDP ({gdp_nom * 2:.1f}%)",
        "result": "PASS" if implied_g < gdp_nom * 2 else "FAIL",
    })

    # ── Anchor 5: TAM / Market Cap Hard Gate ──
    target = blended["blended_target"]
    shares_fy1 = forecast_base["FY+1E"]["ending_shares_M"]
    implied_mcap = (target * shares_fy1) / 1000
    fy1_rev = forecast_base["FY+1E"]["revenue_B"]
    ev_rev = implied_mcap / fy1_rev if fy1_rev > 0 else 0
    tam_ceil = params.get("tam_market_cap_ceiling_B", 10000)
    tam_pass = implied_mcap <= tam_ceil

    gates.append({
        "anchor": 5, "name": "TAM / Market Cap",
        "value": f"Implied MCap ${implied_mcap:,.0f}B, EV/Rev {ev_rev:.1f}x",
        "threshold": f"MCap ≤ ${tam_ceil:,.0f}B",
        "result": "PASS" if tam_pass else "FAIL",
    })

    # ── Dual-PE Divergence Audit ──
    gates.append({
        "anchor": "Dual-PE", "name": "GAAP/Non-GAAP Divergence",
        "value": f"Avg divergence: {pe_result['avg_divergence_pct']:.1f}%",
        "threshold": "< 15%",
        "result": pe_result["dual_path_verdict"],
    })

    pass_count = sum(1 for g in gates if g["result"] == "PASS")

    # TAM cap enforcement: if breached, scale down target
    capped_target = None
    if not tam_pass and shares_fy1 > 0:
        capped_target = round((tam_ceil * 1000) / shares_fy1, 2)

    return {
        "gates": gates,
        "overall": f"{pass_count}/{len(gates)} PASS",
        "all_pass": pass_count == len(gates),
        "tam_cap_applied": not tam_pass,
        "capped_target": capped_target,
    }


# ═══════════════════════════════════════════════════════════════
# MASTER ENTRY POINT
# ═══════════════════════════════════════════════════════════════

def run_valuation(val_params, forecast_output):
    """
    Master valuation pipeline. Takes LLM-filled params + forecast engine output.
    Returns complete valuation with all models, blending, scenarios, and gates.
    """
    p = val_params
    base = forecast_output["base_case"]
    wacc_data = forecast_output.get("wacc", {})
    meta = forecast_output.get("metadata", {})

    current_price = p["current_price"]
    wacc_pct = p.get("wacc_pct", wacc_data.get("wacc", 9.0))
    ke_pct = p.get("ke_pct", wacc_data.get("ke", wacc_pct))
    tg_pct = p.get("terminal_growth_pct", meta.get("terminal_growth_rate", 3.0))
    company_type = p.get("company_type", 4)
    shares_fy1 = base["FY+1E"]["ending_shares_M"]

    # ── Model 1: PE ──
    pe = calculate_pe_targets(
        forecast_base=base,
        pe_anchors=p["pe_base_anchors"],
        gaap_nongaap_ratio_hist=p.get("gaap_nongaap_ratio_historical", 0.93),
        ke_pct=ke_pct,
        current_price=current_price,
        ust_10yr_pct=p.get("interest_rate_10yr_ust", 4.3),
    )

    # ── Model 1b: FCF Yield (if params provided) ──
    fcf_model = None
    fcf_yield_anchors = p.get("fcf_yield_anchors")  # list of 5 target yields in %
    if fcf_yield_anchors:
        fcf_model = calculate_fcf_targets(
            forecast_base=base,
            fcf_yield_anchors=fcf_yield_anchors,
            ke_pct=ke_pct,
            wacc_pct=wacc_pct,
            current_price=current_price,
            pe_result=pe,
            historical_pfcf_median=p.get("historical_pfcf_median"),
            ltm_fcf_growth_pct=p.get("ltm_fcf_growth_pct"),
        )

    # ── Model 2: DCF (3-stage with projection table) ──
    dcf = calculate_dcf(
        forecast_base=base,
        wacc_pct=wacc_pct,
        terminal_growth_pct=tg_pct,
        cash_B=p["cash_B"],
        debt_B=p["total_debt_B"],
        shares_M=shares_fy1,
        stage2_decay_factor=p.get("dcf_stage2_decay_factor", 0.80),
        minority_interest_B=p.get("minority_interest_B", 0.0),
        historical_actuals=p.get("dcf_historical_actuals", None),
    )

    # ── Model 3: EV/EBITDA ──
    ev = calculate_ev_ebitda(
        forecast_base=base,
        target_multiple=p["ev_ebitda_target_multiple"],
        cash_B=p["cash_B"],
        debt_B=p["total_debt_B"],
        shares_M=shares_fy1,
    )

    # ── Model Comparison (no weighting) ──
    comparison = compare_models(
        pe_result=pe, dcf_result=dcf, ev_result=ev,
        current_price=current_price,
        fcf_result=fcf_model,
    )

    # ── Legacy blended (for backward compat with report generator) ──
    blended = blend_models(
        pe_result=pe, dcf_result=dcf, ev_result=ev,
        company_type=company_type,
        current_price=current_price,
        custom_weights=p.get("model_weights_override"),
    )

    # ── Sanity Gates ──
    p["wacc_pct"] = wacc_pct  # ensure available for gates
    sanity = run_sanity_gates(blended, pe, dcf, base, p, forecast_output)

    # Apply TAM cap if needed
    if sanity["tam_cap_applied"] and sanity["capped_target"]:
        blended["blended_target_pre_cap"] = blended["blended_target"]
        blended["blended_target"] = sanity["capped_target"]
        blended["tam_capped"] = True
        blended["vs_current_pct"] = round(
            ((sanity["capped_target"] - current_price) / current_price * 100), 1)

    # ── Scenarios ──
    scenarios = calculate_scenarios(
        forecast_output=forecast_output,
        pe_anchors=p["pe_base_anchors"],
        pe_bull_prem=p.get("pe_bull_premium", 1.10),
        pe_bear_disc=p.get("pe_bear_discount", 0.85),
        current_price=current_price,
        ke_pct=ke_pct,
    )

    # ── Low-base distortion check ──
    fy0_eps = p.get("fy0_gaap_eps_ttm", 0)
    fy1_eps = base["FY+1E"]["gaap_eps"]
    eps_growth_display = calculate_growth_rate_safely(fy0_eps, fy1_eps)

    # ── Assemble output ──
    return {
        "ticker": p.get("ticker", ""),
        "valuation_date": p.get("valuation_date", ""),
        "current_price": current_price,
        "company_type": company_type,
        "company_type_name": COMPANY_TYPE_WEIGHTS.get(company_type, {}).get("name", "Unknown"),
        "interest_rate_10yr_ust": p.get("interest_rate_10yr_ust", 0),

        "pe_model": pe,
        "fcf_model": fcf_model,
        "dcf_model": dcf,
        "ev_ebitda_model": ev,
        "model_comparison": comparison,
        "blended": blended,  # kept for backward compat (simple avg, not weighted)
        "sanity_gates": sanity,
        "scenarios": scenarios,
        "eps_growth_fy0_fy1": eps_growth_display,

        "summary": {
            "pe_target_12m": pe["target_12m"],
            "fcf_target_12m": fcf_model["target_12m"] if fcf_model else None,
            "dcf_intrinsic": dcf["dcf_per_share"],
            "ev_ebitda_target": ev["near_term"]["per_share"],
            "model_confidence": comparison["confidence"],
            "max_divergence_pct": comparison["max_divergence_pct"],
            "diagnostics": comparison["diagnostics"],
            "sanity_overall": sanity["overall"],
            "bull_5yr": scenarios["bull"]["fy5_target_nominal"],
            "base_5yr": scenarios["base"]["fy5_target_nominal"],
            "bear_5yr": scenarios["bear"]["fy5_target_nominal"],
            "bull_annualized": scenarios["bull"]["annualized_return_pct"],
            "base_annualized": scenarios["base"]["annualized_return_pct"],
            "bear_annualized": scenarios["bear"]["annualized_return_pct"],
            # Legacy fields (backward compat for report)
            "target_12m": blended["blended_target"],
            "target_12m_vs_current": blended["vs_current_pct"],
        }
    }


# ═══════════════════════════════════════════════════════════════
# CLI ENTRY POINT
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python valuation_engine.py <valuation_params.json> <forecast_output.json>")
        print("\nvaluation_params.json fields:")
        print("  ticker, current_price, company_type (1-5)")
        print("  interest_rate_10yr_ust, pe_base_anchors [5 values]")
        print("  pe_percentiles {p10,p25,p50,p75,p90}")
        print("  gaap_nongaap_ratio_historical, fy0_gaap_eps_ttm")
        print("  ev_ebitda_target_multiple, cash_B, total_debt_B")
        print("  wacc_pct, ke_pct, terminal_growth_pct")
        print("  peers [{name,forward_pe,growth_pct,gm_pct}]")
        print("  peg_ceiling, tam_market_cap_ceiling_B, gdp_nominal_growth_pct")
        sys.exit(0)

    with open(sys.argv[1], "r", encoding="utf-8") as f:
        val_params = json.load(f)

    with open(sys.argv[2], "r", encoding="utf-8") as f:
        forecast = json.load(f)

    result = run_valuation(val_params, forecast)

    # ── Print summary ──
    print("=" * 70)
    print(f"VALUATION SUMMARY — {result['ticker']}")
    print("=" * 70)
    s = result["summary"]
    print(f"  Company Type:      {result['company_type_name']} (Type {result['company_type']})")
    print(f"  Current Price:     ${result['current_price']:.2f}")
    print(f"  10yr UST:          {result['interest_rate_10yr_ust']}%")
    print()
    print(f"  PE Target (12m):   ${s['pe_target_12m']:.2f}")
    print(f"  DCF Intrinsic:     ${s['dcf_intrinsic']:.2f}")
    print(f"  EV/EBITDA Target:  ${s['ev_ebitda_target']:.2f}")
    print(f"  >>> Blended:       ${s['target_12m']:.2f} ({s['target_12m_vs_current']:+.1f}% vs current)")
    print(f"  Confidence:        {s['model_confidence']}")
    print(f"  Sanity Gates:      {s['sanity_overall']}")
    print()
    print(f"  5-Year Scenarios (FY+5E nominal → annualized):")
    print(f"    Bull:  ${s['bull_5yr']:.2f}  ({s['bull_annualized']:+.1f}%/yr)")
    print(f"    Base:  ${s['base_5yr']:.2f}  ({s['base_annualized']:+.1f}%/yr)")
    print(f"    Bear:  ${s['bear_5yr']:.2f}  ({s['bear_annualized']:+.1f}%/yr)")
    print()

    # ── Gate details ──
    print("  Sanity Gate Details:")
    for g in result["sanity_gates"]["gates"]:
        print(f"    [{g['result']:>4}] Anchor {g['anchor']}: {g['name']}")
        print(f"           {g['value']}")

    if result["sanity_gates"]["tam_cap_applied"]:
        print(f"\n  TAM CAP APPLIED: Target capped to ${result['sanity_gates']['capped_target']:.2f}")

    # ── PE per-year ──
    print(f"\n  PE Per-Year Targets:")
    print(f"    {'Year':<6} {'NG EPS':>8} {'PE':>5} {'Target':>9} {'PV':>9} {'vs Now':>7}")
    for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]:
        r = result["pe_model"]["per_year"][y]
        print(f"    {y:<6} ${r['nongaap_eps']:>6.2f} {r['target_pe_nongaap']:>4.1f}x ${r['nongaap_target']:>7.2f} ${r['pv_target']:>7.2f} {r['vs_current_pct']:>+6.1f}%")
    print(f"  Dual-PE: {result['pe_model']['dual_path_verdict']} (avg div {result['pe_model']['avg_divergence_pct']:.1f}%)")

    # ── DCF ──
    dcf = result["dcf_model"]
    if dcf.get("valid", True):
        bridge = dcf["valuation_bridge"]
        assumptions = dcf["key_assumptions"]
        print(f"\n  DCF (3-Stage, 10yr):")
        print(f"    WACC={assumptions['discount_rate_pct']}% | g={assumptions['perpetual_growth_pct']}% | Decay={assumptions['stage2_decay_factor']}")

        # Projection table with FCF component breakdown
        ptable = dcf["projection_table"]
        has_components = any(r.get("ocf_B") for r in ptable)
        if has_components:
            print(f"\n    {'Year':<7} {'Rev($B)':>8} {'Grw%':>5} {'OCF($B)':>8} {'SBC($B)':>8} {'CapEx($B)':>9} {'FCF($B)':>8} {'Mgn%':>5} {'DF':>6} {'PV($B)':>7}")
            print(f"    {'─'*7} {'─'*8} {'─'*5} {'─'*8} {'─'*8} {'─'*9} {'─'*8} {'─'*5} {'─'*6} {'─'*7}")
        else:
            print(f"\n    {'Year':<7} {'Rev($B)':>8} {'Grw%':>5} {'FCF($B)':>8} {'Mgn%':>5} {'DF':>6} {'PV($B)':>7}")
            print(f"    {'─'*7} {'─'*8} {'─'*5} {'─'*8} {'─'*5} {'─'*6} {'─'*7}")

        for row in ptable:
            lbl = row["label"]
            if row["year_idx"] == 6:
                print(f"    {'── Stage 2 (decay toward terminal g) ──':─<70}")
            if has_components and row.get("ocf_B"):
                print(f"    {lbl:<7} {row['revenue_B']:>8.1f} {row['revenue_growth_pct']:>5.1f} {row['ocf_B']:>8.1f} {row['sbc_B']:>8.1f} {row['capex_B']:>9.1f} {row['fcf_B']:>8.1f} {row['fcf_margin_pct']:>5.1f} {row['discount_factor']:>6.4f} {row['pv_fcf_B']:>7.1f}")
            elif has_components:
                # Stage 2 rows — no component breakdown, show dashes
                print(f"    {lbl:<7} {row['revenue_B']:>8.1f} {row['revenue_growth_pct']:>5.1f} {'—':>8} {'—':>8} {'—':>9} {row['fcf_B']:>8.1f} {row['fcf_margin_pct']:>5.1f} {row['discount_factor']:>6.4f} {row['pv_fcf_B']:>7.1f}")
            else:
                print(f"    {lbl:<7} {row['revenue_B']:>8.1f} {row['revenue_growth_pct']:>5.1f} {row['fcf_B']:>8.1f} {row['fcf_margin_pct']:>5.1f} {row['discount_factor']:>6.4f} {row['pv_fcf_B']:>7.1f}")

        print(f"\n    Stage 1 PV:      ${dcf['pv_stage1_B']:.1f}B")
        print(f"    Stage 2+TV PV:   ${dcf['pv_stage2_plus_tv_B']:.1f}B")
        print(f"    Terminal Value:  ${dcf['terminal_value_B']:.1f}B ({dcf['tv_pct_of_ev']:.0f}% of EV)")
        print(f"    Enterprise Val:  ${dcf['enterprise_value_B']:.1f}B")
        print(f"    + Cash:          ${bridge['cash_B']:.1f}B  - Debt: ${bridge['debt_B']:.1f}B")
        print(f"    Equity Val:      ${dcf['equity_value_B']:.1f}B")
        print(f"    Per Share:       ${dcf['dcf_per_share']:.2f}")
        print(f"    FCF Margin (stabilized): {assumptions['fcf_margin_stabilized_pct']}%")
        print(f"    10yr Rev CAGR: {dcf.get('rev_cagr_10yr_pct', 'N/A')}%")
    else:
        print(f"\n  DCF: {dcf.get('error', 'Invalid')}")

    # ── EPS low-base check ──
    lbc = result["eps_growth_fy0_fy1"]
    if lbc["suppress_pct"]:
        print(f"\n  Low-Base Alert: FY0→FY+1 EPS {lbc['display']} (pct suppressed)")

    # ── Save output ──
    output_path = sys.argv[1].replace(".json", "_valuation_output.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n  Full results saved to: {output_path}")
