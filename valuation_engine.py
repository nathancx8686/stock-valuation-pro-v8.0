"""
Valuation Engine v11.0 — Dynamic Multi-Model Valuation Calculator
=================================================================
Architecture: DUAL-TRACK + ROUTING (12 company types → type-specific models)
  - Step 0 auto-detects company type → routing config selects models + weights
  - LLM fills valuation_params (PE anchors, type-specific multiples, peer data)
  - This engine computes ALL valuation math — zero qualitative judgment

Models (10 total, type-routed):
  1.  PE — Forward PE targets (GAAP/Non-GAAP dual-path)
  1b. FCF Yield — Price/FCF multiple (optional, any type)
  2.  DCF — 3-stage discounted cash flow
  3.  EV/EBITDA — Enterprise value / EBITDA
  4.  EV/Revenue — For pre-profit companies (Type 4)
  5.  DDM — Dividend Discount Model (Type 10: utilities)
  6.  P/TBV — Price/Tangible Book Value (Type 7: banks)
  7.  P/FFO — Price/FFO (Type 5: REITs)
  8.  Dividend Yield Target (Type 5: REITs, Type 10: utilities)
  9.  NAV — Net Asset Value from cap rate (Type 5: REITs)
  10. Cash Runway + Pipeline rNPV (Type 9: biotech pre-revenue)

Usage:
  python valuation_engine.py <valuation_params.json> <forecast_output.json>
"""

import json
import sys
import os
import math

# ═══════════════════════════════════════════════════════════════
# COMPANY TYPE → MODEL WEIGHT MAPPING
# v11.0: Reads from config/valuation_routing.json (7 types + fallback)
# Fallback to hardcoded defaults if config file missing
# ═══════════════════════════════════════════════════════════════

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROUTING_CONFIG_PATH = os.path.join(SCRIPT_DIR, "config", "valuation_routing.json")

def _load_routing_config():
    """Load valuation routing config. Returns (types_dict, fallback_dict)."""
    try:
        with open(ROUTING_CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
        return config.get("types", {}), config.get("fallback", {})
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"WARNING: Could not load {ROUTING_CONFIG_PATH}: {e}")
        print("  Using hardcoded fallback weights.")
        return {}, {}

_ROUTING_TYPES, _ROUTING_FALLBACK = _load_routing_config()

# Build lookup: type_key → weights dict, and id → type_key
_TYPE_BY_ID = {}
_TYPE_BY_KEY = {}
for type_key, type_config in _ROUTING_TYPES.items():
    _TYPE_BY_ID[type_config["id"]] = type_key
    _TYPE_BY_KEY[type_key] = type_config

# Legacy int-based mapping (for backward compatibility with existing params files)
COMPANY_TYPE_WEIGHTS = {}
DCF_EXCLUDED_TYPES = set()
for type_key, type_config in _ROUTING_TYPES.items():
    tid = type_config["id"]
    models = type_config.get("models", {})
    weights = {}
    for model_name in ["PE", "DCF", "EV_EBITDA", "EV_Revenue", "P_FFO", "P_TBV", "Dividend_Yield", "NAV"]:
        if model_name in models:
            weights[model_name] = models[model_name]["weight"] / 100.0
    weights["name"] = type_config.get("label", type_key)
    if "DCF" in type_config.get("excluded_models", []):
        DCF_EXCLUDED_TYPES.add(tid)
        weights["dcf_note"] = type_config.get("dcf_exclusion_reason", "DCF excluded for this type.")
    COMPANY_TYPE_WEIGHTS[tid] = weights

# String → int alias mapping (auto-generated from config keys + common aliases)
COMPANY_TYPE_ALIASES = {}
_ALIAS_MAP = {
    "tech_growth": ["saas", "tech", "growth", "high_growth_saas", "semiconductor", "hardware"],
    "consumer_stable": ["consumer", "defensive", "consumer_defensive", "staples", "discretionary"],
    "cyclical": ["industrial", "materials", "energy", "mining"],
    "pre_profit": ["loss_making", "pre_profit", "unprofitable", "hyper_growth"],
    "reit": ["reit", "real_estate"],
    "insurance_financial": ["insurance", "financial", "specialty_insurance"],
    "bank": ["bank", "banking", "commercial_bank"],
    "pharma": ["pharma", "pharmaceutical", "drug", "big_pharma"],
    "biotech_prerevenue": ["biotech", "biotech_prerevenue", "clinical_stage", "pre_revenue_biotech"],
    "utility": ["utility", "utilities", "regulated", "power", "electric"],
    "asset_light_platform": ["platform", "fintech", "payments", "exchange", "data_platform", "asset_light"],
    "conglomerate": ["conglomerate", "holding", "diversified", "multi_segment", "sotp"],
}
for type_key, aliases in _ALIAS_MAP.items():
    if type_key in _TYPE_BY_KEY:
        tid = _TYPE_BY_KEY[type_key]["id"]
        COMPANY_TYPE_ALIASES[type_key] = tid
        for alias in aliases:
            COMPANY_TYPE_ALIASES[alias] = tid


def resolve_company_type(raw_type):
    """Resolve company_type from int, string key, or alias to int."""
    if isinstance(raw_type, int):
        return raw_type
    if isinstance(raw_type, str):
        try:
            return int(raw_type)
        except ValueError:
            pass
        return COMPANY_TYPE_ALIASES.get(raw_type.lower().strip(), 2)  # default=consumer_stable
    return 2  # default


def get_routing_config(company_type_int):
    """Get full routing config for a company type. Returns dict with models, required_analysis, etc."""
    type_key = _TYPE_BY_ID.get(company_type_int)
    if type_key and type_key in _TYPE_BY_KEY:
        return _TYPE_BY_KEY[type_key]
    return _ROUTING_FALLBACK


def get_required_analysis(company_type_int):
    """Get list of required analysis points for a company type."""
    config = get_routing_config(company_type_int)
    return config.get("required_analysis", [])


def get_model_ranges(company_type_int):
    """Get PE/multiple ranges for a company type."""
    config = get_routing_config(company_type_int)
    return config.get("models", {})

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
                  historical_actuals=None,
                  capex_mature_pct=None,
                  sbc_mature_pct=None,
                  fcf_margin_mature_pct=None):
    """
    Three-stage DCF with full projection table (matches spreadsheet format).

    Stage 1 (Years 1-5):  Explicit forecast from forecast_engine (Revenue, FCF detail)
    Stage 2 (Years 6-10): Revenue growth decays from Stage 1 exit rate toward terminal g
                          FCF margin decays toward mature target (two modes, see below)
    Stage 3 (Year 10+):   Gordon Growth terminal value on Year 10 FCF

    Stage 2 FCF margin modes (priority order):
      1. fcf_margin_mature_pct set → FCF margin linearly interpolates from S1 exit → target.
         SBC/Rev stays flat at S1 exit; CapEx back-calculated for display.
      2. capex_mature_pct set → CapEx/Rev and SBC/Rev decay toward targets;
         FCF derived from components.
      3. Neither set → all ratios flat from S1 exit (legacy behavior).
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
    s1_exit_sbc_pct = stage1_rows[-1]["sbc_B"] / s1_exit_rev if s1_exit_rev > 0 else 0
    s1_exit_capex_pct = stage1_rows[-1]["capex_B"] / s1_exit_rev if s1_exit_rev > 0 else 0

    # ── Stage 2: Decay growth toward terminal g (Years 6-10) ──
    # Determine FCF margin mode
    use_fcf_margin_mode = fcf_margin_mature_pct is not None
    s2_fcf_target = (fcf_margin_mature_pct / 100.0) if use_fcf_margin_mode else None
    s2_capex_target = (capex_mature_pct / 100.0) if capex_mature_pct is not None else s1_exit_capex_pct
    s2_sbc_target = (sbc_mature_pct / 100.0) if sbc_mature_pct is not None else s1_exit_sbc_pct
    # OCF/Rev proxy = FCF margin + SBC/Rev + CapEx/Rev (used to back-calculate CapEx in margin mode)
    s1_exit_ocf_pct = s1_exit_fcf_margin + s1_exit_sbc_pct + s1_exit_capex_pct

    stage2_rows = []
    prev_rev = s1_exit_rev
    excess_growth = s1_exit_growth - tg

    for j in range(5):  # years 6-10
        year_idx = 6 + j
        excess_growth = excess_growth * stage2_decay_factor
        growth_rate = max(tg + excess_growth, tg)
        t = (j + 1) / 5.0  # linear interpolation: 0.2 → 1.0

        rev = prev_rev * (1 + growth_rate)

        if use_fcf_margin_mode:
            # Mode 1: FCF margin drives everything
            fcf_margin = s1_exit_fcf_margin + t * (s2_fcf_target - s1_exit_fcf_margin)
            fcf = rev * fcf_margin
            sbc_pct = s1_exit_sbc_pct  # SBC/Rev stays flat
            sbc = rev * sbc_pct
            # Back-calculate CapEx for display: OCF - SBC - FCF = CapEx
            # OCF/Rev also improves linearly (operating leverage)
            ocf_pct = s1_exit_ocf_pct + t * (s2_fcf_target + sbc_pct - s1_exit_ocf_pct) * 0.3
            capex = rev * ocf_pct - sbc - fcf
            if capex < 0:
                capex = rev * sbc_pct * 0.5  # floor: CapEx at least ~half of SBC
        else:
            # Mode 2: CapEx/SBC decay drives FCF
            capex_pct = s1_exit_capex_pct + t * (s2_capex_target - s1_exit_capex_pct)
            sbc_pct = s1_exit_sbc_pct + t * (s2_sbc_target - s1_exit_sbc_pct)
            sbc = rev * sbc_pct
            capex = rev * capex_pct
            fcf = rev * s1_exit_ocf_pct - sbc - capex
            fcf_margin = fcf / rev if rev > 0 else 0

        stage2_rows.append({
            "year_idx": year_idx,
            "label": f"FY+{year_idx}E",
            "revenue_B": round(rev, 2),
            "revenue_growth_pct": round(growth_rate * 100, 1),
            "sbc_B": round(sbc, 2),
            "capex_B": round(capex, 2),
            "fcf_B": round(fcf, 2),
            "fcf_margin_pct": round(fcf_margin * 100, 1) if not use_fcf_margin_mode else round(fcf_margin * 100, 1),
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
    EV/EBITDA valuation. Calculates for all 5 forecast years (FY+1E to FY+5E).
    Target multiple is independent — NOT derived from PE.
    """
    per_year = {}
    for i in range(1, 6):
        year_key = f"FY+{i}E"
        fy = forecast_base.get(year_key, {})
        ebitda = fy.get("ebitda_B", 0)
        shares = fy.get("shares_M", shares_M)
        ev = ebitda * target_multiple
        equity = ev - debt_B + cash_B
        per_share = (equity * 1000) / shares if shares > 0 else 0

        per_year[year_key] = {
            "ebitda_B": round(ebitda, 2),
            "target_multiple": target_multiple,
            "target_ev_B": round(ev, 2),
            "equity_value_B": round(equity, 2),
            "per_share": round(per_share, 2),
        }
    # Keep near_term/terminal for backward compatibility
    results = {
        "per_year": per_year,
        "near_term": {**per_year.get("FY+1E", {}), "year": "FY+1E"},
        "terminal": {**per_year.get("FY+5E", {}), "year": "FY+5E"},
    }
    return results


# ═══════════════════════════════════════════════════════════════
# MODEL 4: EV/REVENUE (Pre-Profit companies)
# ═══════════════════════════════════════════════════════════════

def calculate_ev_revenue(forecast_base, target_multiple, cash_B, debt_B, shares_M):
    """
    EV/Revenue valuation for pre-profit companies.
    Calculates for all 5 forecast years (FY+1E to FY+5E).
    """
    per_year = {}
    for i in range(1, 6):
        year_key = f"FY+{i}E"
        fy = forecast_base.get(year_key, {})
        rev = fy.get("revenue_B", 0)
        shares = fy.get("shares_M", shares_M)
        ev = rev * target_multiple
        equity = ev - debt_B + cash_B
        per_share = (equity * 1000) / shares if shares > 0 else 0

        per_year[year_key] = {
            "revenue_B": round(rev, 2),
            "target_multiple": target_multiple,
            "target_ev_B": round(ev, 2),
            "equity_value_B": round(equity, 2),
            "per_share": round(per_share, 2),
        }
    results = {
        "per_year": per_year,
        "near_term": {**per_year.get("FY+1E", {}), "year": "FY+1E"},
        "terminal": {**per_year.get("FY+5E", {}), "year": "FY+5E"},
    }
    return results


# ═══════════════════════════════════════════════════════════════
# MODEL 5: DDM — Dividend Discount Model (Utilities)
# ═══════════════════════════════════════════════════════════════

def calculate_ddm(current_dps, dividend_growth_pct, ke_pct, current_price,
                  stage1_years=5, stage1_growth_pct=None, stage2_growth_pct=None):
    """
    2-stage DDM: explicit high-growth period + Gordon terminal.

    Args:
        current_dps: current annual dividend per share (LTM)
        dividend_growth_pct: long-term (terminal) dividend growth rate (%)
        ke_pct: cost of equity (%)
        current_price: for vs-current comparison
        stage1_years: years of higher growth (default 5)
        stage1_growth_pct: near-term dividend growth rate (%). If None, uses dividend_growth_pct.
        stage2_growth_pct: terminal growth. If None, uses dividend_growth_pct.
    """
    ke = ke_pct / 100.0
    g1 = (stage1_growth_pct or dividend_growth_pct) / 100.0
    g2 = (stage2_growth_pct or dividend_growth_pct) / 100.0

    if ke <= g2:
        return {"error": f"Ke ({ke_pct}%) <= terminal g ({g2*100:.1f}%), DDM invalid", "per_share": 0, "valid": False}

    # Stage 1: PV of explicit dividends
    pv_stage1 = 0
    div = current_dps
    div_schedule = []
    for yr in range(1, stage1_years + 1):
        div = div * (1 + g1)
        pv = div * pv_factor(ke, yr)
        pv_stage1 += pv
        div_schedule.append({"year": yr, "dividend": round(div, 3), "pv": round(pv, 3)})

    # Stage 2: Gordon terminal value at end of Stage 1
    terminal_div = div * (1 + g2)
    terminal_value = terminal_div / (ke - g2)
    pv_tv = terminal_value * pv_factor(ke, stage1_years)

    intrinsic = pv_stage1 + pv_tv
    vs_current = ((intrinsic - current_price) / current_price * 100) if current_price > 0 else 0

    return {
        "current_dps": current_dps,
        "stage1_growth_pct": round(g1 * 100, 1),
        "stage2_growth_pct": round(g2 * 100, 1),
        "ke_pct": ke_pct,
        "pv_stage1": round(pv_stage1, 2),
        "terminal_value": round(terminal_value, 2),
        "pv_terminal": round(pv_tv, 2),
        "tv_pct": round(pv_tv / intrinsic * 100, 1) if intrinsic > 0 else 0,
        "per_share": round(intrinsic, 2),
        "vs_current_pct": round(vs_current, 1),
        "implied_yield": round(current_dps / intrinsic * 100, 2) if intrinsic > 0 else 0,
        "div_schedule": div_schedule,
        "valid": True,
    }


# ═══════════════════════════════════════════════════════════════
# MODEL 6: P/TBV — Price/Tangible Book Value (Banks)
# ═══════════════════════════════════════════════════════════════

def calculate_p_tbv(tbv_per_share, target_multiple, roe_pct, coe_pct, current_price,
                    tbv_growth_pct=None, years_forward=5):
    """
    P/TBV valuation for banks. Justified P/TBV = (ROE - g) / (COE - g).

    Args:
        tbv_per_share: current tangible book value per share
        target_multiple: LLM-selected P/TBV target (from routing range)
        roe_pct: sustainable ROE (%)
        coe_pct: cost of equity (%)
        current_price: for comparison
        tbv_growth_pct: expected TBV/share CAGR (%). If None, estimated from retained earnings.
        years_forward: projection horizon
    """
    roe = roe_pct / 100.0
    coe = coe_pct / 100.0

    # Justified P/TBV (Gordon-based)
    # Assume payout ratio ~40% for banks → g = ROE × retention
    retention = 0.60  # typical bank
    implied_g = roe * retention
    justified_ptbv = (roe - implied_g) / (coe - implied_g) if coe > implied_g else None

    # Target price from simple multiple
    target_price = tbv_per_share * target_multiple

    # Forward TBV projection
    tbv_g = (tbv_growth_pct or implied_g * 100) / 100.0
    forward_tbv = tbv_per_share * ((1 + tbv_g) ** years_forward)
    forward_target = forward_tbv * target_multiple
    forward_pv = forward_target * pv_factor(coe, years_forward)

    vs_current = ((target_price - current_price) / current_price * 100) if current_price > 0 else 0

    return {
        "tbv_per_share": round(tbv_per_share, 2),
        "target_ptbv": target_multiple,
        "justified_ptbv": round(justified_ptbv, 2) if justified_ptbv else None,
        "roe_pct": roe_pct,
        "coe_pct": coe_pct,
        "implied_g_pct": round(implied_g * 100, 1),
        "current_ptbv": round(current_price / tbv_per_share, 2) if tbv_per_share > 0 else None,
        "per_share": round(target_price, 2),
        "vs_current_pct": round(vs_current, 1),
        "forward_tbv_5yr": round(forward_tbv, 2),
        "forward_target_5yr": round(forward_target, 2),
        "forward_pv_5yr": round(forward_pv, 2),
        "valid": True,
    }


# ═══════════════════════════════════════════════════════════════
# MODEL 7: P/FFO — Price/FFO (REITs)
# ═══════════════════════════════════════════════════════════════

def calculate_p_ffo(ffo_per_share, target_multiple, current_price,
                    affo_per_share=None, ffo_growth_pct=None, ke_pct=None):
    """
    P/FFO valuation for REITs. FFO = Net Income + D&A - gains on property sales.

    Args:
        ffo_per_share: LTM FFO per share (or FY+1E estimate)
        target_multiple: P/FFO target (from routing range 12-25x)
        current_price: for comparison
        affo_per_share: Adjusted FFO (FFO - maintenance CapEx). More conservative.
        ffo_growth_pct: expected FFO/share growth (for forward projection)
        ke_pct: cost of equity for PV
    """
    target = ffo_per_share * target_multiple
    current_pffo = current_price / ffo_per_share if ffo_per_share > 0 else None
    vs_current = ((target - current_price) / current_price * 100) if current_price > 0 else 0

    result = {
        "ffo_per_share": round(ffo_per_share, 2),
        "target_pffo": target_multiple,
        "current_pffo": round(current_pffo, 1) if current_pffo else None,
        "per_share": round(target, 2),
        "vs_current_pct": round(vs_current, 1),
        "valid": True,
    }

    # AFFO cross-check
    if affo_per_share and affo_per_share > 0:
        affo_target = affo_per_share * target_multiple
        ffo_affo_gap = round((ffo_per_share - affo_per_share) / ffo_per_share * 100, 1)
        result["affo_per_share"] = round(affo_per_share, 2)
        result["affo_target"] = round(affo_target, 2)
        result["ffo_affo_gap_pct"] = ffo_affo_gap
        result["affo_note"] = "Large gap" if ffo_affo_gap > 20 else "Normal"

    # Forward projection
    if ffo_growth_pct and ke_pct:
        g = ffo_growth_pct / 100.0
        ffo_5yr = ffo_per_share * ((1 + g) ** 5)
        target_5yr = ffo_5yr * target_multiple
        pv_5yr = target_5yr * pv_factor(ke_pct / 100.0, 5)
        result["ffo_5yr"] = round(ffo_5yr, 2)
        result["target_5yr"] = round(target_5yr, 2)
        result["pv_5yr"] = round(pv_5yr, 2)

    return result


# ═══════════════════════════════════════════════════════════════
# MODEL 8: Dividend Yield Target (REITs, Utilities)
# ═══════════════════════════════════════════════════════════════

def calculate_dividend_yield_target(current_dps, target_yield_pct, current_price,
                                    dps_growth_pct=None, ke_pct=None):
    """
    Simple yield-based valuation: Price = DPS / Target Yield.
    Used for REITs (required 90% payout) and utilities.
    """
    target_yield = target_yield_pct / 100.0
    target_price = current_dps / target_yield if target_yield > 0 else 0
    current_yield = (current_dps / current_price * 100) if current_price > 0 else 0
    vs_current = ((target_price - current_price) / current_price * 100) if current_price > 0 else 0

    result = {
        "current_dps": round(current_dps, 2),
        "current_yield_pct": round(current_yield, 2),
        "target_yield_pct": target_yield_pct,
        "per_share": round(target_price, 2),
        "vs_current_pct": round(vs_current, 1),
        "valid": True,
    }

    # Forward yield if growth provided
    if dps_growth_pct and ke_pct:
        g = dps_growth_pct / 100.0
        dps_5yr = current_dps * ((1 + g) ** 5)
        target_5yr = dps_5yr / target_yield if target_yield > 0 else 0
        pv_5yr = target_5yr * pv_factor(ke_pct / 100.0, 5)
        result["dps_5yr"] = round(dps_5yr, 2)
        result["target_5yr"] = round(target_5yr, 2)
        result["pv_5yr"] = round(pv_5yr, 2)

    return result


# ═══════════════════════════════════════════════════════════════
# MODEL 9: NAV — Net Asset Value (REITs)
# ═══════════════════════════════════════════════════════════════

def calculate_nav(noi_B, cap_rate_pct, other_assets_B, total_debt_B, shares_M, current_price):
    """
    NAV = (NOI / Cap Rate) + Other Assets - Debt, then per share.
    Used for REITs where underlying property value is the anchor.

    Args:
        noi_B: Net Operating Income ($B) — property-level income
        cap_rate_pct: capitalization rate (%)
        other_assets_B: cash + other non-property assets ($B)
        total_debt_B: total debt ($B)
        shares_M: diluted shares (millions)
        current_price: for premium/discount calc
    """
    cap_rate = cap_rate_pct / 100.0
    if cap_rate <= 0:
        return {"error": "Cap rate must be > 0", "per_share": 0, "valid": False}

    property_value = noi_B / cap_rate
    gross_asset_value = property_value + other_assets_B
    nav = gross_asset_value - total_debt_B
    per_share = (nav * 1000) / shares_M if shares_M > 0 else 0

    premium_discount = ((current_price - per_share) / per_share * 100) if per_share > 0 else 0

    return {
        "noi_B": round(noi_B, 2),
        "cap_rate_pct": cap_rate_pct,
        "implied_property_value_B": round(property_value, 2),
        "other_assets_B": round(other_assets_B, 2),
        "gross_asset_value_B": round(gross_asset_value, 2),
        "total_debt_B": round(total_debt_B, 2),
        "nav_B": round(nav, 2),
        "per_share": round(per_share, 2),
        "current_premium_discount_pct": round(premium_discount, 1),
        "note": "Premium" if premium_discount > 0 else "Discount",
        "valid": True,
    }


# ═══════════════════════════════════════════════════════════════
# MODEL 10: Cash Runway (Biotech Pre-Revenue)
# ═══════════════════════════════════════════════════════════════

def calculate_cash_runway(cash_B, quarterly_burn_B, shares_M, current_price,
                          pipeline_rnpv_per_share=None):
    """
    Floor valuation for pre-revenue biotechs.
    Cash per share = floor if pipeline fails.
    Cash runway = quarters before capital raise needed.

    Args:
        cash_B: cash + short-term investments ($B)
        quarterly_burn_B: average quarterly cash burn ($B, positive number)
        shares_M: diluted shares (millions)
        current_price: for comparison
        pipeline_rnpv_per_share: risk-adjusted NPV of pipeline (LLM-provided, optional)
    """
    cash_per_share = (cash_B * 1000) / shares_M if shares_M > 0 else 0
    runway_quarters = cash_B / quarterly_burn_B if quarterly_burn_B > 0 else 999
    runway_years = runway_quarters / 4

    # Premium over cash = implied pipeline value
    pipeline_implied = current_price - cash_per_share if current_price > cash_per_share else 0

    result = {
        "cash_B": round(cash_B, 2),
        "quarterly_burn_B": round(quarterly_burn_B, 3),
        "cash_per_share": round(cash_per_share, 2),
        "runway_quarters": round(runway_quarters, 1),
        "runway_years": round(runway_years, 1),
        "needs_raise_within_2yr": runway_quarters < 8,
        "pipeline_value_implied": round(pipeline_implied, 2),
        "valid": True,
    }

    # If pipeline rNPV provided, compute total value
    if pipeline_rnpv_per_share is not None:
        total = cash_per_share + pipeline_rnpv_per_share
        vs_current = ((total - current_price) / current_price * 100) if current_price > 0 else 0
        result["pipeline_rnpv_per_share"] = round(pipeline_rnpv_per_share, 2)
        result["per_share"] = round(total, 2)
        result["vs_current_pct"] = round(vs_current, 1)
    else:
        result["per_share"] = round(cash_per_share, 2)  # floor value only
        vs_current = ((cash_per_share - current_price) / current_price * 100) if current_price > 0 else 0
        result["vs_current_pct"] = round(vs_current, 1)

    return result


# ═══════════════════════════════════════════════════════════════
# MODEL BLENDING (v11.0: Dynamic — handles all model types)
# ═══════════════════════════════════════════════════════════════

def compare_models_dynamic(model_results, current_price):
    """
    v11.0: Compare ANY set of models dynamically — works for all 12 company types.
    model_results: dict of {"model_name": {"per_share": float, ...}, ...}
    Each model result must have a "per_share" key.
    """
    models = {}
    for name, result in model_results.items():
        if result is None:
            continue
        price = _extract_price(name, result)
        if price and price > 0:
            models[name] = price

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

    # Divergence diagnostic hints (dynamic — check any pair with >30% gap)
    diagnostics = []
    for div in divergences:
        if div["divergence_pct"] > 30:
            pair = div["model_pair"]
            higher = div["higher_model"]
            diagnostics.append(f"{pair}: {div['prices']} ({div['divergence_pct']:.0f}% gap, {higher} higher)")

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
        "vs_current": model_vs_current,
        "divergences": divergences,
        "max_divergence_pct": round(variance, 1),
        "diagnostics": diagnostics,
        "confidence": confidence,
    }


def _extract_price(model_name, result):
    """Extract per-share price from a model result dict (handles different structures)."""
    if not result:
        return 0
    # Direct per_share field (DDM, P/TBV, P/FFO, Dividend_Yield, NAV, Cash_Runway, EV/Revenue)
    if "per_share" in result:
        return result["per_share"]
    # PE model: target_12m
    if "target_12m" in result:
        return result["target_12m"]
    # DCF model: dcf_per_share
    if "dcf_per_share" in result:
        return result["dcf_per_share"] if result.get("valid", True) else 0
    # EV/EBITDA model: near_term.per_share
    if "near_term" in result and isinstance(result["near_term"], dict):
        return result["near_term"].get("per_share", 0)
    return 0


def compare_models(pe_result, dcf_result, ev_result, current_price, fcf_result=None):
    """Legacy wrapper — calls compare_models_dynamic for backward compatibility."""
    model_results = {"PE": pe_result, "DCF": dcf_result, "EV_EBITDA": ev_result}
    if fcf_result:
        model_results["FCF"] = fcf_result
    result = compare_models_dynamic(model_results, current_price)
    # Add legacy fields
    result["pe_price"] = _extract_price("PE", pe_result)
    result["fcf_price"] = _extract_price("FCF", fcf_result) if fcf_result else 0
    result["dcf_price"] = _extract_price("DCF", dcf_result)
    result["ev_price"] = _extract_price("EV_EBITDA", ev_result)
    return result


def blend_models_dynamic(model_results, company_type, current_price, custom_weights=None):
    """
    v11.0: Dynamic blending — works with any set of models from routing config.
    model_results: {"PE": result, "DCF": result, "DDM": result, ...}
    Reads weights from COMPANY_TYPE_WEIGHTS (loaded from routing config).
    """
    comparison = compare_models_dynamic(model_results, current_price)

    # Get type config
    type_int = resolve_company_type(company_type)
    type_info = COMPANY_TYPE_WEIGHTS.get(type_int, {})
    excluded = DCF_EXCLUDED_TYPES  # set of type_ints where DCF is excluded

    # Get config weights (all models)
    config_weights = {}
    for model_name in type_info:
        if model_name in ("name", "dcf_note"):
            continue
        config_weights[model_name] = type_info[model_name]

    weights = custom_weights if custom_weights else config_weights

    # Filter to models that produced valid prices and are not excluded
    excluded_models_for_type = set()
    routing = get_routing_config(type_int)
    for em in routing.get("excluded_models", []):
        excluded_models_for_type.add(em)

    model_prices = {}
    for name, price in comparison["models"].items():
        if price > 0 and name not in excluded_models_for_type:
            model_prices[name] = price

    # Redistribute weights for active models only
    active_weights = {k: weights.get(k, 0) for k in model_prices}
    total_w = sum(active_weights.values())
    if total_w > 0:
        active_weights = {k: v / total_w for k, v in active_weights.items()}

    # Weighted average
    blended = sum(model_prices[k] * active_weights[k] for k in model_prices) if model_prices else 0
    vs_current = ((blended - current_price) / current_price * 100) if current_price > 0 else 0

    excluded_note = ""
    for em in excluded_models_for_type:
        if em in comparison["models"]:
            excluded_note += f"{em} excluded from blend (ref only). "

    return {
        "model_prices": {k: round(v, 2) for k, v in comparison["models"].items()},
        "blended_target": round(blended, 2),
        "vs_current_pct": round(vs_current, 1),
        "model_variance_pct": comparison["max_divergence_pct"],
        "confidence": comparison["confidence"],
        "weights_used": {k: round(v, 2) for k, v in active_weights.items()},
        "excluded_models": list(excluded_models_for_type),
        "excluded_note": excluded_note.strip(),
        "diagnostics": comparison["diagnostics"],
        "note": f"Weighted by {routing.get('label', f'Type {type_int}')}",
    }


def blend_models(pe_result, dcf_result, ev_result, company_type,
                 current_price, custom_weights=None):
    """Legacy wrapper — calls blend_models_dynamic for backward compatibility."""
    model_results = {"PE": pe_result, "DCF": dcf_result, "EV_EBITDA": ev_result}
    result = blend_models_dynamic(model_results, company_type, current_price, custom_weights)
    # Add legacy fields
    result["pe_price"] = _extract_price("PE", pe_result)
    result["dcf_price"] = _extract_price("DCF", dcf_result)
    result["ev_price"] = _extract_price("EV_EBITDA", ev_result)
    result["dcf_excluded"] = resolve_company_type(company_type) in DCF_EXCLUDED_TYPES
    return result


# ═══════════════════════════════════════════════════════════════
# SCENARIO TARGETS (Bull / Base / Bear)
# ═══════════════════════════════════════════════════════════════

def _interp_percentile(pctiles, target):
    """
    Interpolate a specific percentile (e.g. P20, P80) from available knots.
    pctiles: dict like {p10: 22.3, p25: 24.2, p50: 25.4, p75: 26.6, p90: 30.9}
    target: int like 20 or 80
    """
    knots = sorted([(int(k[1:]), v) for k, v in pctiles.items() if k.startswith("p")])
    if not knots:
        return 0
    for i, (p, v) in enumerate(knots):
        if p == target:
            return v
        if p > target:
            if i == 0:
                return v
            p0, v0 = knots[i - 1]
            return v0 + (v - v0) * (target - p0) / (p - p0)
    return knots[-1][1]


def calculate_scenarios(forecast_output, pe_anchors, pe_bull_prem, pe_bear_disc,
                        current_price, ke_pct,
                        pe_percentiles=None, ust_10yr=None, fy0_eps=None,
                        scenario_mode="pe", pb_percentiles=None, bvps_fy5e=None):
    """
    Bull/Base/Bear 5-year target prices.

    v12.0: Two modes — PE or PB, both using direct percentile mapping.

    PE mode (default):
      Bull PE = P80, Base PE = P50, Bear PE = P20
      Target = EPS × PE

    PB mode (banks, heavy-asset):
      Bull PB = P80, Base PB = P50, Bear PB = P20
      Target = BVPS × PB
      Set scenario_mode="pb", provide pb_percentiles and bvps_fy5e dict.

    No interest rate adjustment — percentiles already reflect the historical
    rate environment. Rate views belong in the LLM's narrative, not in
    mechanical PE/PB adjustments.
    """
    ke = ke_pct / 100.0
    base_fy5 = forecast_output["base_case"]["FY+5E"]
    pe_fy5 = pe_anchors[4] if pe_anchors else 0

    # ── PE Mode ──
    if scenario_mode == "pe":
        base_eps = base_fy5["nongaap_eps"]
        bull_fy5 = forecast_output.get("bull_case", {}).get("FY+5E", {})
        bear_fy5 = forecast_output.get("bear_case", {}).get("FY+5E", {})
        bull_eps = bull_fy5.get("nongaap_eps", base_eps * 1.15)
        bear_eps = bear_fy5.get("nongaap_eps", base_eps * 0.80)

        if pe_percentiles and all(k in pe_percentiles for k in ["p10", "p25", "p50", "p75"]):
            bull_mult = round(_interp_percentile(pe_percentiles, 80), 1)
            base_mult = round(_interp_percentile(pe_percentiles, 50), 1)
            bear_mult = round(_interp_percentile(pe_percentiles, 20), 1)
            method = "percentile_direct"
        else:
            base_mult = pe_fy5
            bull_mult = round(pe_fy5 * pe_bull_prem, 1)
            bear_mult = round(pe_fy5 * pe_bear_disc, 1)
            method = "legacy_premium"

        if bull_mult <= base_mult:
            bull_mult = round(base_mult + 0.5, 1)
        if bear_mult >= base_mult:
            bear_mult = round(base_mult - 0.5, 1)

        metric_label = "pe"
        bull_metric, base_metric, bear_metric = bull_eps, base_eps, bear_eps
        bull_m, base_m, bear_m = bull_mult, base_mult, bear_mult

    # ── PB Mode ──
    elif scenario_mode == "pb":
        if not pb_percentiles or not bvps_fy5e:
            raise ValueError("PB mode requires pb_percentiles and bvps_fy5e")

        bull_bvps = bvps_fy5e.get("bull", bvps_fy5e["base"] * 1.10)
        base_bvps = bvps_fy5e["base"]
        bear_bvps = bvps_fy5e.get("bear", bvps_fy5e["base"] * 0.85)

        bull_mult = round(_interp_percentile(pb_percentiles, 80), 2)
        base_mult = round(_interp_percentile(pb_percentiles, 50), 2)
        bear_mult = round(_interp_percentile(pb_percentiles, 20), 2)
        method = "percentile_direct"

        if bull_mult <= base_mult:
            bull_mult = round(base_mult + 0.05, 2)
        if bear_mult >= base_mult:
            bear_mult = round(base_mult - 0.05, 2)

        metric_label = "pb"
        bull_metric, base_metric, bear_metric = bull_bvps, base_bvps, bear_bvps
        bull_m, base_m, bear_m = bull_mult, base_mult, bear_mult

    else:
        raise ValueError(f"Unknown scenario_mode: {scenario_mode}")

    # ── Compute targets ──
    scenarios = {}

    for label, metric_val, mult_val in [
        ("base", base_metric, base_m),
        ("bull", bull_metric, bull_m),
        ("bear", bear_metric, bear_m),
    ]:
        target = metric_val * mult_val
        pv = target * pv_factor(ke, 5)
        scenarios[label] = _scenario_entry(metric_val, mult_val, target, pv, current_price)

    # ── Diagnostics ──
    fy0 = fy0_eps or base_metric * 0.85
    base_cagr = ((base_metric / fy0) ** 0.2 - 1) * 100 if fy0 > 0 else 5.0
    bull_cagr = ((bull_metric / fy0) ** 0.2 - 1) * 100 if fy0 > 0 else 10.0
    bear_cagr = ((bear_metric / fy0) ** 0.2 - 1) * 100 if fy0 > 0 else 2.0

    scenarios["_pe_mapping"] = {
        "method": method,
        "scenario_mode": scenario_mode,
        "metric_label": metric_label,
        "fy0_metric": round(fy0, 2),
        "base_cagr_pct": round(base_cagr, 1),
        "bull_cagr_pct": round(bull_cagr, 1),
        "bear_cagr_pct": round(bear_cagr, 1),
        "bull_multiple": bull_m,
        "base_multiple": base_m,
        "bear_multiple": bear_m,
        "percentiles_used": (pe_percentiles if scenario_mode == "pe" else pb_percentiles) or None,
        "percentile_targets": "Bull=P80, Base=P50, Bear=P20",
    }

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
    Master valuation pipeline. v11.0: Dynamic model selection based on company type.
    Takes LLM-filled params + forecast engine output.
    Returns complete valuation with all active models, dynamic blending, scenarios, and gates.
    """
    p = val_params
    base = forecast_output["base_case"]
    wacc_data = forecast_output.get("wacc", {})
    meta = forecast_output.get("metadata", {})

    current_price = p["current_price"]
    wacc_pct = p.get("wacc_pct", wacc_data.get("wacc", 9.0))
    ke_pct = p.get("ke_pct", wacc_data.get("ke", wacc_pct))
    tg_pct = p.get("terminal_growth_pct", meta.get("terminal_growth_rate", 3.0))
    company_type = resolve_company_type(p.get("company_type", 4))
    shares_fy1 = base.get("FY+1E", {}).get("ending_shares_M", p.get("shares_M", 1))

    # Get routing config to know which models to run
    routing = get_routing_config(company_type)
    active_models = set(routing.get("models", {}).keys())
    excluded = set(routing.get("excluded_models", []))

    # ── Collect all model results ──
    all_models = {}

    # PE (Types 1,2,3,6,7,8,10,11,12 — most types)
    pe = None
    if "PE" in active_models and "PE" not in excluded and p.get("pe_base_anchors"):
        pe = calculate_pe_targets(
            forecast_base=base,
            pe_anchors=p["pe_base_anchors"],
            gaap_nongaap_ratio_hist=p.get("gaap_nongaap_ratio_historical", 0.93),
            ke_pct=ke_pct,
            current_price=current_price,
            ust_10yr_pct=p.get("interest_rate_10yr_ust", 4.3),
        )
        all_models["PE"] = pe

    # FCF Yield (optional, any type)
    fcf_model = None
    fcf_yield_anchors = p.get("fcf_yield_anchors")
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
        all_models["FCF"] = fcf_model

    # DCF (Types 1,2,3,4,8,11 — excluded for REIT, insurance, bank, utility, conglomerate)
    dcf = None
    if "DCF" in active_models and "DCF" not in excluded:
        dcf = calculate_dcf(
            forecast_base=base,
            wacc_pct=wacc_pct,
            terminal_growth_pct=tg_pct,
            cash_B=p.get("cash_B", 0),
            debt_B=p.get("total_debt_B", 0),
            shares_M=shares_fy1,
            stage2_decay_factor=p.get("dcf_stage2_decay_factor", 0.80),
            minority_interest_B=p.get("minority_interest_B", 0.0),
            historical_actuals=p.get("dcf_historical_actuals", None),
            capex_mature_pct=p.get("capex_mature_pct"),
            sbc_mature_pct=p.get("sbc_mature_pct"),
            fcf_margin_mature_pct=p.get("fcf_margin_mature_pct"),
        )
        all_models["DCF"] = dcf

    # EV/EBITDA (Types 1,2,3,6,8,10,11,12)
    ev = None
    if "EV_EBITDA" in active_models and "EV_EBITDA" not in excluded and p.get("ev_ebitda_target_multiple"):
        ev = calculate_ev_ebitda(
            forecast_base=base,
            target_multiple=p["ev_ebitda_target_multiple"],
            cash_B=p.get("cash_B", 0),
            debt_B=p.get("total_debt_B", 0),
            shares_M=shares_fy1,
        )
        all_models["EV_EBITDA"] = ev

    # EV/Revenue (Type 4: pre-profit)
    ev_rev = None
    if "EV_Revenue" in active_models and "EV_Revenue" not in excluded and p.get("ev_revenue_target_multiple"):
        ev_rev = calculate_ev_revenue(
            forecast_base=base,
            target_multiple=p["ev_revenue_target_multiple"],
            cash_B=p.get("cash_B", 0),
            debt_B=p.get("total_debt_B", 0),
            shares_M=shares_fy1,
        )
        all_models["EV_Revenue"] = ev_rev

    # DDM (Type 10: utility)
    ddm = None
    if "DDM" in active_models and "DDM" not in excluded and p.get("current_dps"):
        ddm = calculate_ddm(
            current_dps=p["current_dps"],
            dividend_growth_pct=p.get("dividend_growth_pct", 3.0),
            ke_pct=ke_pct,
            current_price=current_price,
            stage1_growth_pct=p.get("ddm_stage1_growth_pct"),
            stage2_growth_pct=p.get("ddm_stage2_growth_pct"),
        )
        all_models["DDM"] = ddm

    # P/TBV (Type 7: bank)
    p_tbv = None
    if "P_TBV" in active_models and "P_TBV" not in excluded and p.get("tbv_per_share"):
        p_tbv = calculate_p_tbv(
            tbv_per_share=p["tbv_per_share"],
            target_multiple=p.get("ptbv_target_multiple", 1.5),
            roe_pct=p.get("roe_pct", 12.0),
            coe_pct=ke_pct,
            current_price=current_price,
            tbv_growth_pct=p.get("tbv_growth_pct"),
        )
        all_models["P_TBV"] = p_tbv

    # P/FFO (Type 5: REIT)
    p_ffo = None
    if "P_FFO" in active_models and "P_FFO" not in excluded and p.get("ffo_per_share"):
        p_ffo = calculate_p_ffo(
            ffo_per_share=p["ffo_per_share"],
            target_multiple=p.get("pffo_target_multiple", 18.0),
            current_price=current_price,
            affo_per_share=p.get("affo_per_share"),
            ffo_growth_pct=p.get("ffo_growth_pct"),
            ke_pct=ke_pct,
        )
        all_models["P_FFO"] = p_ffo

    # Dividend Yield Target (Type 5: REIT)
    div_yield = None
    if "Dividend_Yield" in active_models and "Dividend_Yield" not in excluded and p.get("current_dps"):
        div_yield = calculate_dividend_yield_target(
            current_dps=p["current_dps"],
            target_yield_pct=p.get("target_dividend_yield_pct", 4.5),
            current_price=current_price,
            dps_growth_pct=p.get("dps_growth_pct"),
            ke_pct=ke_pct,
        )
        all_models["Dividend_Yield"] = div_yield

    # NAV (Type 5: REIT)
    nav = None
    if "NAV" in active_models and "NAV" not in excluded and p.get("noi_B"):
        nav = calculate_nav(
            noi_B=p["noi_B"],
            cap_rate_pct=p.get("cap_rate_pct", 5.5),
            other_assets_B=p.get("other_assets_B", 0),
            total_debt_B=p.get("total_debt_B", 0),
            shares_M=shares_fy1,
            current_price=current_price,
        )
        all_models["NAV"] = nav

    # Cash Runway (Type 9: biotech pre-revenue)
    cash_runway = None
    if "Cash_Runway" in active_models and "Cash_Runway" not in excluded:
        cash_runway = calculate_cash_runway(
            cash_B=p.get("cash_B", 0),
            quarterly_burn_B=p.get("quarterly_burn_B", 0),
            shares_M=shares_fy1,
            current_price=current_price,
            pipeline_rnpv_per_share=p.get("pipeline_rnpv_per_share"),
        )
        all_models["Cash_Runway"] = cash_runway

    # ── Dynamic Model Comparison ──
    comparison = compare_models_dynamic(all_models, current_price)

    # ── Dynamic Blending ──
    blended = blend_models_dynamic(
        all_models, company_type, current_price,
        custom_weights=p.get("model_weights_override"),
    )

    # ── Sanity Gates (only if PE model ran — else skip PE-specific gates) ──
    sanity = None
    if pe and p.get("pe_percentiles") and p.get("pe_base_anchors"):
        p["wacc_pct"] = wacc_pct
        # Build a mock dcf for gate if dcf is None
        dcf_for_gates = dcf if dcf else {"dcf_per_share": 0, "valid": False}
        ev_for_gates = ev if ev else {"near_term": {"per_share": 0}}
        sanity = run_sanity_gates(blended, pe, dcf_for_gates, base, p, forecast_output)

        # Apply TAM cap if needed
        if sanity.get("tam_cap_applied") and sanity.get("capped_target"):
            blended["blended_target_pre_cap"] = blended["blended_target"]
            blended["blended_target"] = sanity["capped_target"]
            blended["tam_capped"] = True
            blended["vs_current_pct"] = round(
                ((sanity["capped_target"] - current_price) / current_price * 100), 1)

    # ── Scenarios ──
    scenarios = None
    scenario_mode = p.get("scenario_mode", "pe")

    if scenario_mode == "pb" and p.get("pb_percentiles") and p.get("bvps_fy5e"):
        scenarios = calculate_scenarios(
            forecast_output=forecast_output,
            pe_anchors=p.get("pe_base_anchors", [0]*5),
            pe_bull_prem=1.0, pe_bear_disc=1.0,
            current_price=current_price,
            ke_pct=ke_pct,
            scenario_mode="pb",
            pb_percentiles=p["pb_percentiles"],
            bvps_fy5e=p["bvps_fy5e"],
            fy0_eps=p.get("fy0_bvps"),
        )
    elif pe and p.get("pe_base_anchors"):
        scenarios = calculate_scenarios(
            forecast_output=forecast_output,
            pe_anchors=p["pe_base_anchors"],
            pe_bull_prem=p.get("pe_bull_premium", 1.10),
            pe_bear_disc=p.get("pe_bear_discount", 0.85),
            current_price=current_price,
            ke_pct=ke_pct,
            pe_percentiles=p.get("pe_percentiles"),
            fy0_eps=p.get("fy0_gaap_eps_ttm"),
        )

    # ── Low-base distortion check ──
    fy0_eps = p.get("fy0_gaap_eps_ttm", 0)
    fy1_eps = base.get("FY+1E", {}).get("gaap_eps", 0)
    eps_growth_display = calculate_growth_rate_safely(fy0_eps, fy1_eps) if fy0_eps else None

    # ── Assemble output ──
    result = {
        "ticker": p.get("ticker", ""),
        "valuation_date": p.get("valuation_date", ""),
        "current_price": current_price,
        "company_type": company_type,
        "company_type_id": p.get("company_type_id", _TYPE_BY_ID.get(company_type, "unknown")),
        "company_type_name": COMPANY_TYPE_WEIGHTS.get(company_type, {}).get("name", "Unknown"),
        "interest_rate_10yr_ust": p.get("interest_rate_10yr_ust", 0),
        "active_models": list(all_models.keys()),
        "excluded_models": list(excluded),

        # All model results (dynamic)
        "models": {},
        "model_comparison": comparison,
        "blended": blended,
        "sanity_gates": sanity,
        "scenarios": scenarios,
        "eps_growth_fy0_fy1": eps_growth_display,
    }

    # Store each model result under its name
    for model_name, model_result in all_models.items():
        result["models"][model_name] = model_result

    # Legacy model fields (backward compat for report generator)
    result["pe_model"] = pe
    result["fcf_model"] = fcf_model
    result["dcf_model"] = dcf or {"dcf_per_share": 0, "valid": False}
    result["ev_ebitda_model"] = ev or {"near_term": {"per_share": 0}}

    # Summary
    result["summary"] = {
        "model_prices": comparison["models"],
        "model_confidence": comparison["confidence"],
        "max_divergence_pct": comparison["max_divergence_pct"],
        "diagnostics": comparison["diagnostics"],
        "blended_target": blended["blended_target"],
        "blended_vs_current": blended["vs_current_pct"],
        "sanity_overall": sanity["overall"] if sanity else "N/A (no PE gates)",
        # Legacy fields
        "pe_target_12m": pe["target_12m"] if pe else None,
        "fcf_target_12m": fcf_model["target_12m"] if fcf_model else None,
        "dcf_intrinsic": dcf["dcf_per_share"] if dcf and dcf.get("valid") else None,
        "ev_ebitda_target": ev["near_term"]["per_share"] if ev else None,
        "target_12m": blended["blended_target"],
        "target_12m_vs_current": blended["vs_current_pct"],
    }

    # Add scenario summary if available
    if scenarios:
        result["summary"].update({
            "bull_5yr": scenarios["bull"]["fy5_target_nominal"],
            "base_5yr": scenarios["base"]["fy5_target_nominal"],
            "bear_5yr": scenarios["bear"]["fy5_target_nominal"],
            "bull_annualized": scenarios["bull"]["annualized_return_pct"],
            "base_annualized": scenarios["base"]["annualized_return_pct"],
            "bear_annualized": scenarios["bear"]["annualized_return_pct"],
        })

    return result


# ═══════════════════════════════════════════════════════════════
# CLI ENTRY POINT
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python valuation_engine.py <valuation_params.json> <forecast_output.json>")
        print("\nvaluation_params.json fields (common):")
        print("  ticker, current_price, company_type (1-12 or string like 'tech_growth')")
        print("  interest_rate_10yr_ust, cash_B, total_debt_B, shares_M")
        print("  wacc_pct, ke_pct, terminal_growth_pct")
        print("  peers [{name,forward_pe,growth_pct,gm_pct}]")
        print("\nPE-based types: pe_base_anchors [5], pe_percentiles, gaap_nongaap_ratio_historical")
        print("DCF types: (uses forecast output directly)")
        print("EV/EBITDA types: ev_ebitda_target_multiple")
        print("EV/Revenue (pre-profit): ev_revenue_target_multiple")
        print("DDM (utility): current_dps, dividend_growth_pct")
        print("P/TBV (bank): tbv_per_share, ptbv_target_multiple, roe_pct")
        print("P/FFO (REIT): ffo_per_share, pffo_target_multiple, affo_per_share")
        print("Dividend Yield (REIT): current_dps, target_dividend_yield_pct")
        print("NAV (REIT): noi_B, cap_rate_pct")
        print("Cash Runway (biotech): quarterly_burn_B, pipeline_rnpv_per_share")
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
    print(f"  Active Models:     {', '.join(result['active_models'])}")
    if result["excluded_models"]:
        print(f"  Excluded Models:   {', '.join(result['excluded_models'])}")
    print(f"  Current Price:     ${result['current_price']:.2f}")
    print(f"  10yr UST:          {result['interest_rate_10yr_ust']}%")
    print()

    # Print each model price
    for model_name, price in s.get("model_prices", {}).items():
        excluded_tag = " (ref only)" if model_name in result["excluded_models"] else ""
        print(f"  {model_name:<18} ${price:.2f}{excluded_tag}")

    print(f"  {'─'*40}")
    print(f"  >>> Blended:       ${s['blended_target']:.2f} ({s['blended_vs_current']:+.1f}% vs current)")
    blended_info = result.get("blended", {})
    if blended_info.get("weights_used"):
        w = blended_info["weights_used"]
        w_str = " + ".join(f"{k} {v*100:.0f}%" for k, v in w.items())
        print(f"      Weights:       {w_str}")
    if blended_info.get("excluded_note"):
        print(f"      Note:          {blended_info['excluded_note']}")
    print(f"  Confidence:        {s['model_confidence']}")
    print(f"  Sanity Gates:      {s['sanity_overall']}")

    # Diagnostics
    if s.get("diagnostics"):
        print(f"\n  Diagnostics:")
        for d in s["diagnostics"]:
            print(f"    - {d}")

    # Scenarios
    if s.get("bull_5yr"):
        print(f"\n  5-Year Scenarios (FY+5E nominal / annualized):")
        print(f"    Bull:  ${s['bull_5yr']:.2f}  ({s['bull_annualized']:+.1f}%/yr)")
        print(f"    Base:  ${s['base_5yr']:.2f}  ({s['base_annualized']:+.1f}%/yr)")
        print(f"    Bear:  ${s['bear_5yr']:.2f}  ({s['bear_annualized']:+.1f}%/yr)")

    # Gate details
    if result.get("sanity_gates"):
        print(f"\n  Sanity Gate Details:")
        for g in result["sanity_gates"]["gates"]:
            print(f"    [{g['result']:>4}] Anchor {g['anchor']}: {g['name']}")
            print(f"           {g['value']}")
        if result["sanity_gates"].get("tam_cap_applied"):
            print(f"\n  TAM CAP APPLIED: Target capped to ${result['sanity_gates']['capped_target']:.2f}")

    # PE per-year (if PE model ran)
    pe_model = result.get("pe_model")
    if pe_model and pe_model.get("per_year"):
        print(f"\n  PE Per-Year Targets:")
        print(f"    {'Year':<6} {'NG EPS':>8} {'PE':>5} {'Target':>9} {'PV':>9} {'vs Now':>7}")
        for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]:
            r = pe_model["per_year"][y]
            print(f"    {y:<6} ${r['nongaap_eps']:>6.2f} {r['target_pe_nongaap']:>4.1f}x ${r['nongaap_target']:>7.2f} ${r['pv_target']:>7.2f} {r['vs_current_pct']:>+6.1f}%")
        print(f"  Dual-PE: {pe_model['dual_path_verdict']} (avg div {pe_model['avg_divergence_pct']:.1f}%)")

    # DCF (if ran)
    dcf_m = result.get("dcf_model", {})
    if dcf_m and dcf_m.get("valid"):
        bridge = dcf_m["valuation_bridge"]
        assumptions = dcf_m["key_assumptions"]
        print(f"\n  DCF (3-Stage, 10yr):")
        print(f"    WACC={assumptions['discount_rate_pct']}% | g={assumptions['perpetual_growth_pct']}% | Decay={assumptions['stage2_decay_factor']}")
        print(f"    Stage 1 PV:      ${dcf_m['pv_stage1_B']:.1f}B")
        print(f"    Stage 2+TV PV:   ${dcf_m['pv_stage2_plus_tv_B']:.1f}B")
        print(f"    TV:              ${dcf_m['terminal_value_B']:.1f}B ({dcf_m['tv_pct_of_ev']:.0f}% of EV)")
        print(f"    Per Share:       ${dcf_m['dcf_per_share']:.2f}")

    # EPS low-base check
    lbc = result.get("eps_growth_fy0_fy1")
    if lbc and lbc.get("suppress_pct"):
        print(f"\n  Low-Base Alert: FY0→FY+1 EPS {lbc['display']} (pct suppressed)")

    # ── Save output ──
    output_path = sys.argv[1].replace(".json", "_valuation_output.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n  Full results saved to: {output_path}")
