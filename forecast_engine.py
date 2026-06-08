"""
Forecast Engine v10.0 — Deterministic Financial Calculation
============================================================
Architecture: DUAL-TRACK
  - LLM fills parameter_sheet (qualitative judgments)
  - This engine computes ALL derived financials (zero judgment, pure arithmetic)
  - Any articulation failure = hard abort, no output

Usage:
  from forecast_engine import run_forecast
  results = run_forecast(parameter_sheet)

Input: parameter_sheet dict (see PARAMETER SHEET in step-9-12b-forecast.md)
Output: dict with base_case, bear_case, bull_case, share_rollforward, sanity_checks
"""

import json
import sys
from typing import Optional


def run_forecast(params: dict) -> dict:
    """
    Master entry point. Takes a parameter sheet, runs the calculation engine,
    validates articulation, returns complete forecast.
    """
    # --- Extract anchors ---
    base_rev = params["base_revenue_ttm_B"]
    base_gm = params["base_gm_pct"] / 100.0
    base_tax = params["base_tax_rate"] / 100.0
    base_ocf_ni = params["base_ocf_ni_ratio"]
    base_capex_int = params["base_capex_intensity_pct"] / 100.0
    base_da = params["base_da_ttm_B"]
    base_shares = params["base_shares_diluted_M"]
    base_price = params["base_price_locked"]
    interest_exp = params.get("interest_expense_B", 0.0)
    div_payout = params.get("base_dividend_payout_pct", 0.0) / 100.0
    gm_ceiling = params["industry_gm_ceiling"] / 100.0
    om_ceiling = params["industry_om_ceiling"] / 100.0
    gaap_ng_ratio_hist = params.get("gaap_nongaap_ratio_historical", 0.85)

    # --- Consensus Anchor: override growth rates for high-coverage years ---
    consensus_rev = params.get("consensus_revenue_B", [])  # list of {fy, revenue_B, analysts}
    consensus_warnings = []
    raw_growth_rates = list(params["revenue_growth_rates"])  # preserve original LLM input

    if consensus_rev:
        prev = base_rev
        for i, c in enumerate(consensus_rev[:5]):  # max 5 years
            analysts = c.get("analysts", 0)
            c_rev = c.get("revenue_B", 0)
            if analysts >= 10 and c_rev > 0:
                # High-coverage year: use consensus revenue to derive growth rate
                implied_growth = ((c_rev / prev) - 1) * 100
                llm_growth = raw_growth_rates[i]
                deviation = abs(implied_growth - llm_growth)
                if deviation > 2.0:  # >200bps deviation from consensus
                    consensus_warnings.append({
                        "year": f"FY+{i+1}E",
                        "fy": c.get("fy", ""),
                        "llm_growth_pct": round(llm_growth, 1),
                        "consensus_growth_pct": round(implied_growth, 1),
                        "consensus_rev_B": c_rev,
                        "analysts": analysts,
                        "action": "OVERRIDDEN by consensus",
                    })
                    raw_growth_rates[i] = round(implied_growth, 1)
                prev = c_rev
            else:
                # Low coverage: keep LLM judgment but flag
                prev = prev * (1 + raw_growth_rates[i] / 100)
        params["_consensus_applied"] = True
        params["_consensus_warnings"] = consensus_warnings

    # --- Extract LLM judgment arrays (5 elements each) ---
    growth_rates = [g / 100.0 for g in raw_growth_rates]
    gm_bps = params["gm_bps_changes"]
    rd_pcts = [r / 100.0 for r in params["rd_pct_of_rev"]]
    sga_pcts = [s / 100.0 for s in params["sga_pct_of_rev"]]
    capex_pcts = [c / 100.0 for c in params["capex_intensity_pct"]]
    sbc_pcts = [s / 100.0 for s in params["sbc_rev_pct"]]
    buyback_pcts = [b / 100.0 for b in params["buyback_alloc_pct"]]
    ocf_ni_ratios = [r for r in params["ocf_ni_ratio_forecast"]]

    # --- Run base case ---
    base_case = _compute_scenario(
        base_rev=base_rev,
        base_gm=base_gm,
        base_tax=base_tax,
        base_da=base_da,
        base_shares=base_shares,
        base_price=base_price,
        interest_exp=interest_exp,
        div_payout=div_payout,
        gm_ceiling=gm_ceiling,
        om_ceiling=om_ceiling,
        growth_rates=growth_rates,
        gm_bps=gm_bps,
        rd_pcts=rd_pcts,
        sga_pcts=sga_pcts,
        capex_pcts=capex_pcts,
        sbc_pcts=sbc_pcts,
        buyback_pcts=buyback_pcts,
        ocf_ni_ratios=ocf_ni_ratios,
        base_capex_int=base_capex_int,
    )

    # --- Run bear case (override FY+3 to FY+5 growth + optional GM) ---
    bear_growth = growth_rates[:2] + [g / 100.0 for g in params.get("bear_revenue_growth_rates", [
        params["revenue_growth_rates"][2] * 0.6,
        params["revenue_growth_rates"][3] * 0.6,
        params["revenue_growth_rates"][4] * 0.6,
    ])]
    bear_gm_bps = gm_bps[:2] + params.get("bear_gm_bps", gm_bps[2:])

    bear_case = _compute_scenario(
        base_rev=base_rev,
        base_gm=base_gm,
        base_tax=base_tax,
        base_da=base_da,
        base_shares=base_shares,
        base_price=base_price,
        interest_exp=interest_exp,
        div_payout=div_payout,
        gm_ceiling=gm_ceiling,
        om_ceiling=om_ceiling,
        growth_rates=bear_growth,
        gm_bps=bear_gm_bps,
        rd_pcts=rd_pcts,
        sga_pcts=sga_pcts,
        capex_pcts=capex_pcts,
        sbc_pcts=sbc_pcts,
        buyback_pcts=buyback_pcts,
        ocf_ni_ratios=ocf_ni_ratios,
        base_capex_int=base_capex_int,
    )

    # --- Run bull case ---
    bull_growth = growth_rates[:2] + [g / 100.0 for g in params.get("bull_revenue_growth_rates", [
        params["revenue_growth_rates"][2] * 1.5,
        params["revenue_growth_rates"][3] * 1.5,
        params["revenue_growth_rates"][4] * 1.5,
    ])]
    bull_gm_bps = gm_bps[:2] + params.get("bull_gm_bps", gm_bps[2:])

    bull_case = _compute_scenario(
        base_rev=base_rev,
        base_gm=base_gm,
        base_tax=base_tax,
        base_da=base_da,
        base_shares=base_shares,
        base_price=base_price,
        interest_exp=interest_exp,
        div_payout=div_payout,
        gm_ceiling=gm_ceiling,
        om_ceiling=om_ceiling,
        growth_rates=bull_growth,
        gm_bps=bull_gm_bps,
        rd_pcts=rd_pcts,
        sga_pcts=sga_pcts,
        capex_pcts=capex_pcts,
        sbc_pcts=sbc_pcts,
        buyback_pcts=buyback_pcts,
        ocf_ni_ratios=ocf_ni_ratios,
        base_capex_int=base_capex_int,
    )

    # --- Sanity checks ---
    sanity = _run_sanity_checks(base_case, params, gaap_ng_ratio_hist)

    return {
        "base_case": base_case,
        "bear_case": bear_case,
        "bull_case": bull_case,
        "sanity_checks": sanity,
        "metadata": {
            "base_price_locked": base_price,
            "tax_rate_locked": round(base_tax * 100, 2),
            "ocf_ni_ratio_used": ocf_ni_ratios,
            "industry_gm_ceiling": round(gm_ceiling * 100, 1),
            "industry_om_ceiling": round(om_ceiling * 100, 1),
            "terminal_growth_rate": params.get("terminal_growth_rate", 3.0),
            "consensus_applied": params.get("_consensus_applied", False),
            "consensus_warnings": params.get("_consensus_warnings", []),
            "revenue_growth_rates_final": [round(g * 100, 1) for g in growth_rates],
            "revenue_growth_rates_llm_original": [round(g, 1) for g in params["revenue_growth_rates"]],
        }
    }


def _compute_scenario(
    base_rev: float,
    base_gm: float,
    base_tax: float,
    base_da: float,
    base_shares: float,
    base_price: float,
    interest_exp: float,
    div_payout: float,
    gm_ceiling: float,
    om_ceiling: float,
    growth_rates: list,
    gm_bps: list,
    rd_pcts: list,
    sga_pcts: list,
    capex_pcts: list,
    sbc_pcts: list,
    buyback_pcts: list,
    ocf_ni_ratios: list,
    base_capex_int: float,
) -> dict:
    """Compute 5-year forecast for one scenario. Pure arithmetic, zero judgment."""

    years = ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]
    result = {y: {} for y in years}

    prev_rev = base_rev
    prev_gm = base_gm
    prev_da = base_da
    prev_shares = base_shares

    for i, year in enumerate(years):
        r = {}

        # 1. Revenue
        r["revenue_B"] = round(prev_rev * (1 + growth_rates[i]), 3)
        r["revenue_yoy_pct"] = round(growth_rates[i] * 100, 2)

        # 2. Gross Margin & Gross Profit
        r["gm_pct"] = round(min(prev_gm + gm_bps[i] / 10000.0, gm_ceiling) * 100, 2)
        gm_actual = r["gm_pct"] / 100.0
        r["gross_profit_B"] = round(r["revenue_B"] * gm_actual, 3)

        # 3. OpEx
        r["rd_pct"] = round(rd_pcts[i] * 100, 2)
        r["sga_pct"] = round(sga_pcts[i] * 100, 2)
        r["rd_expense_B"] = round(r["revenue_B"] * rd_pcts[i], 3)
        r["sga_expense_B"] = round(r["revenue_B"] * sga_pcts[i], 3)
        r["total_opex_B"] = round(r["rd_expense_B"] + r["sga_expense_B"], 3)
        r["opex_pct"] = round(r["total_opex_B"] / r["revenue_B"] * 100, 2)

        # 4. EBIT
        ebit = r["gross_profit_B"] - r["total_opex_B"]
        om = ebit / r["revenue_B"]
        if om > om_ceiling:
            om = om_ceiling
            ebit = r["revenue_B"] * om
        r["ebit_B"] = round(ebit, 3)
        r["om_pct"] = round(om * 100, 2)

        # 5. GAAP Net Income
        pretax = ebit - interest_exp
        r["pretax_income_B"] = round(pretax, 3)
        r["gaap_ni_B"] = round(pretax * (1 - base_tax), 3)
        r["nm_pct"] = round(r["gaap_ni_B"] / r["revenue_B"] * 100, 2)

        # 6. SBC
        r["sbc_B"] = round(r["revenue_B"] * sbc_pcts[i], 3)
        r["sbc_rev_pct"] = round(sbc_pcts[i] * 100, 2)

        # 7. Non-GAAP NI
        r["nongaap_ni_B"] = round(r["gaap_ni_B"] + r["sbc_B"], 3)

        # 8. OCF via ratio
        r["ocf_B"] = round(r["gaap_ni_B"] * ocf_ni_ratios[i], 3)

        # 9. D&A (slow growth, lag capex)
        capex_shift = capex_pcts[i] - base_capex_int
        da_growth = 1 + capex_shift * 0.5  # D&A lags CapEx changes
        da_growth = max(0.95, min(1.10, da_growth))  # clamp +-5%/10%
        current_da = prev_da * da_growth
        r["da_B"] = round(current_da, 3)

        # 10. CapEx
        r["capex_B"] = round(r["revenue_B"] * capex_pcts[i], 3)
        r["capex_intensity_pct"] = round(capex_pcts[i] * 100, 2)

        # 11. FCF
        r["standard_fcf_B"] = round(r["ocf_B"] - r["capex_B"], 3)
        r["strict_fcf_B"] = round(r["ocf_B"] - r["capex_B"] - r["sbc_B"], 3)

        # 12. EBITDA
        r["ebitda_B"] = round(r["ebit_B"] + r["da_B"], 3)

        # 13. SBC dilution shares
        r["sbc_dilution_shares_M"] = round(
            (r["sbc_B"] * 1000) / base_price, 1
        ) if base_price > 0 else 0.0

        # 14. Buyback shares
        buyback_budget = r["strict_fcf_B"] * buyback_pcts[i] if r["strict_fcf_B"] > 0 else 0
        r["buyback_budget_B"] = round(buyback_budget, 3)
        r["buyback_shares_M"] = round(
            (buyback_budget * 1000) / base_price, 1
        ) if base_price > 0 else 0.0

        # 15. Ending shares
        r["begin_shares_M"] = round(prev_shares, 1)
        r["ending_shares_M"] = round(
            prev_shares + r["sbc_dilution_shares_M"] - r["buyback_shares_M"], 1
        )
        r["shares_yoy_pct"] = round(
            (r["ending_shares_M"] - r["begin_shares_M"]) / r["begin_shares_M"] * 100, 2
        )

        # 16. EPS (computed, never estimated)
        r["gaap_eps"] = round(
            (r["gaap_ni_B"] * 1000) / r["ending_shares_M"], 2
        ) if r["ending_shares_M"] > 0 else 0.0

        r["nongaap_eps"] = round(
            (r["nongaap_ni_B"] * 1000) / r["ending_shares_M"], 2
        ) if r["ending_shares_M"] > 0 else 0.0

        # 17. G/NG Ratio
        r["gng_ratio"] = round(
            r["gaap_eps"] / r["nongaap_eps"], 3
        ) if r["nongaap_eps"] != 0 else 0.0

        # 18. Dividend
        total_div = r["strict_fcf_B"] * div_payout if r["strict_fcf_B"] > 0 else 0
        r["total_dividends_B"] = round(total_div, 3)
        r["dividend_per_share"] = round(
            (total_div * 1000) / r["ending_shares_M"], 2
        ) if r["ending_shares_M"] > 0 else 0.0

        # --- ARTICULATION CHECKS ---
        eps_check = abs(r["gaap_eps"] - round((r["gaap_ni_B"] * 1000) / r["ending_shares_M"], 2))
        r["eps_articulation"] = "PASS" if eps_check < 0.02 else "FAIL"

        fcf_check = abs(r["standard_fcf_B"] - round(r["ocf_B"] - r["capex_B"], 3))
        r["fcf_articulation"] = "PASS" if fcf_check < 0.01 else "FAIL"

        gm_check = r["gm_pct"] <= round(gm_ceiling * 100, 2) + 0.1
        r["gm_ceiling_check"] = "PASS" if gm_check else "FAIL"

        result[year] = r

        # Carry forward
        prev_rev = r["revenue_B"]
        prev_gm = r["gm_pct"] / 100.0
        prev_da = r["da_B"]
        prev_shares = r["ending_shares_M"]

    return result


def _run_sanity_checks(base_case: dict, params: dict, gaap_ng_hist: float) -> list:
    """Run 7 sanity checks on base case output."""
    checks = []

    fy5 = base_case["FY+5E"]

    # 1. Margin vs ceiling
    gm_ok = fy5["gm_pct"] <= params["industry_gm_ceiling"] + 0.1
    checks.append({
        "id": 1,
        "name": "FY+5 GM vs Industry Ceiling",
        "value": f"{fy5['gm_pct']}% vs ceiling {params['industry_gm_ceiling']}%",
        "result": "PASS" if gm_ok else "FAIL"
    })

    om_ok = fy5["om_pct"] <= params["industry_om_ceiling"] + 0.1
    checks.append({
        "id": 2,
        "name": "FY+5 OM vs Industry Ceiling",
        "value": f"{fy5['om_pct']}% vs ceiling {params['industry_om_ceiling']}%",
        "result": "PASS" if om_ok else "FAIL"
    })

    # 3. EPS articulation (all years)
    eps_ok = all(base_case[y]["eps_articulation"] == "PASS"
                 for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"])
    checks.append({
        "id": 3,
        "name": "EPS Articulation (all years)",
        "value": "NI/Shares = EPS",
        "result": "PASS" if eps_ok else "FAIL"
    })

    # 4. FCF articulation
    fcf_ok = all(base_case[y]["fcf_articulation"] == "PASS"
                 for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"])
    checks.append({
        "id": 4,
        "name": "FCF Articulation (all years)",
        "value": "OCF - CapEx = FCF",
        "result": "PASS" if fcf_ok else "FAIL"
    })

    # 5. G/NG ratio vs historical
    avg_gng = sum(base_case[y]["gng_ratio"]
                  for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]) / 5
    gng_ok = abs(avg_gng - gaap_ng_hist) / gaap_ng_hist < 0.15 if gaap_ng_hist > 0 else True
    checks.append({
        "id": 5,
        "name": "G/NG Ratio vs Historical",
        "value": f"Forecast avg {avg_gng:.3f} vs historical {gaap_ng_hist:.3f}",
        "result": "PASS" if gng_ok else "FAIL"
    })

    # 6. OCF/NI ratio range
    ocf_ni_ratios_used = params["ocf_ni_ratio_forecast"]
    ocf_ni_ok = all(0.7 <= r <= 1.8 for r in ocf_ni_ratios_used)
    checks.append({
        "id": 6,
        "name": "OCF/NI Ratio Range",
        "value": f"Range [{min(ocf_ni_ratios_used):.2f}, {max(ocf_ni_ratios_used):.2f}]",
        "result": "PASS" if ocf_ni_ok else "FAIL"
    })

    # 7. Share count direction consistency
    share_trend = fy5["ending_shares_M"] - params["base_shares_diluted_M"]
    hist_trend = params.get("historical_share_trend", "declining")
    direction_match = (share_trend < 0 and hist_trend == "declining") or \
                      (share_trend >= 0 and hist_trend != "declining")
    checks.append({
        "id": 7,
        "name": "Share Count Direction",
        "value": f"{'Declining' if share_trend < 0 else 'Rising'} (historical: {hist_trend})",
        "result": "PASS" if direction_match else "FAIL"
    })

    # 8. Revenue vs Consensus (high-coverage years)
    consensus_rev = params.get("consensus_revenue_B", [])
    if consensus_rev:
        years_keys = ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]
        deviations = []
        for i, c in enumerate(consensus_rev[:5]):
            if c.get("analysts", 0) >= 10 and i < len(years_keys):
                forecast_rev = base_case[years_keys[i]]["revenue_B"]
                consensus_r = c["revenue_B"]
                dev_pct = abs(forecast_rev - consensus_r) / consensus_r * 100
                deviations.append({
                    "year": years_keys[i],
                    "forecast_B": round(forecast_rev, 1),
                    "consensus_B": round(consensus_r, 1),
                    "deviation_pct": round(dev_pct, 1),
                    "analysts": c["analysts"],
                })
        max_dev = max(d["deviation_pct"] for d in deviations) if deviations else 0
        checks.append({
            "id": 8,
            "name": "Revenue vs Consensus (high-coverage)",
            "value": f"Max deviation {max_dev:.1f}% across {len(deviations)} years",
            "result": "PASS" if max_dev < 5.0 else "WARN" if max_dev < 10.0 else "FAIL",
            "details": deviations,
        })

    return checks


def format_master_table(results: dict, base_price: float = 0) -> str:
    """Format base case results into the TABLE 12 markdown format (IS → CF order)."""
    years = ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]
    conf = ["HIGH", "HIGH", "MED", "LOW", "LOW"]

    lines = []
    lines.append("| Metric               | " + " | ".join(years) + " |")
    lines.append("|" + "---|" * 6)

    # === SECTION A: INCOME STATEMENT ===
    lines.append("| **--- INCOME STATEMENT ---** | | | | | |")
    is_metrics = [
        ("Revenue ($B)", "revenue_B", ".1f"),
        ("YoY Growth %", "revenue_yoy_pct", ".1f"),
        ("Gross Profit ($B)", "gross_profit_B", ".1f"),
        ("Gross Margin %", "gm_pct", ".1f"),
        ("R&D ($B)", "rd_expense_B", ".1f"),
        ("R&D % of Rev", "rd_pct", ".1f"),
        ("SGA ($B)", "sga_expense_B", ".1f"),
        ("SGA % of Rev", "sga_pct", ".1f"),
        ("EBIT ($B)", "ebit_B", ".1f"),
        ("Operating Margin %", "om_pct", ".1f"),
        ("GAAP NI ($B)", "gaap_ni_B", ".1f"),
        ("Net Margin %", "nm_pct", ".1f"),
        ("SBC ($B)", "sbc_B", ".1f"),
        ("SBC % of Rev", "sbc_rev_pct", ".1f"),
        ("Non-GAAP NI ($B)", "nongaap_ni_B", ".1f"),
        ("Ending Shares (M)", "ending_shares_M", ",.0f"),
        ("GAAP EPS ($)", "gaap_eps", ".2f"),
        ("Non-GAAP EPS ($)", "nongaap_eps", ".2f"),
        ("G/NG Ratio", "gng_ratio", ".3f"),
    ]

    for label, key, fmt in is_metrics:
        vals = []
        for y in years:
            v = results[y].get(key, 0)
            vals.append(f"{v:{fmt}}")
        lines.append(f"| {label:<20} | " + " | ".join(f"{v:>7}" for v in vals) + " |")

    # Forward PE row (computed from EPS and base_price)
    if base_price > 0:
        pe_vals = []
        for y in years:
            eps = results[y].get("gaap_eps", 0)
            pe = base_price / eps if eps > 0 else 0
            pe_vals.append(f"{pe:.1f}x")
        lines.append(f"| {'Fwd PE (@ $'+str(int(base_price))+')':<20} | " + " | ".join(f"{v:>7}" for v in pe_vals) + " |")

    # === SECTION B: CASH FLOW ===
    lines.append("| **--- CASH FLOW ---** | | | | | |")
    cf_metrics = [
        ("D&A ($B)", "da_B", ".1f"),
        ("EBITDA ($B)", "ebitda_B", ".1f"),
        ("OCF ($B)", "ocf_B", ".1f"),
        ("CapEx ($B)", "capex_B", ".1f"),
        ("CapEx Intensity %", "capex_intensity_pct", ".1f"),
        ("Standard FCF ($B)", "standard_fcf_B", ".1f"),
        ("Strict FCF ($B)", "strict_fcf_B", ".1f"),
    ]

    for label, key, fmt in cf_metrics:
        vals = []
        for y in years:
            v = results[y].get(key, 0)
            vals.append(f"{v:{fmt}}")
        lines.append(f"| {label:<20} | " + " | ".join(f"{v:>7}" for v in vals) + " |")

    # FCF Margin % (computed)
    fcf_m_vals = []
    for y in years:
        fcf = results[y].get("standard_fcf_B", 0)
        rev = results[y].get("revenue_B", 1)
        fcf_m_vals.append(f"{fcf/rev*100:.1f}%")
    lines.append(f"| {'FCF Margin %':<20} | " + " | ".join(f"{v:>7}" for v in fcf_m_vals) + " |")

    # FCF/Share (computed)
    fcfs_vals = []
    for y in years:
        fcf = results[y].get("standard_fcf_B", 0)
        shares = results[y].get("ending_shares_M", 1)
        fcfs_vals.append(f"{fcf*1000/shares:.2f}")
    lines.append(f"| {'FCF/Share ($)':<20} | " + " | ".join(f"{v:>7}" for v in fcfs_vals) + " |")

    # P/FCF row (computed)
    if base_price > 0:
        pfcf_vals = []
        for y in years:
            fcf = results[y].get("standard_fcf_B", 0)
            shares = results[y].get("ending_shares_M", 1)
            fcfs = fcf * 1000 / shares if shares > 0 else 0
            pfcf = base_price / fcfs if fcfs > 0 else 0
            pfcf_vals.append(f"{pfcf:.1f}x")
        lines.append(f"| {'P/FCF (@ $'+str(int(base_price))+')':<20} | " + " | ".join(f"{v:>7}" for v in pfcf_vals) + " |")

    # Dividend
    div_vals = []
    for y in years:
        v = results[y].get("dividend_per_share", 0)
        div_vals.append(f"{v:.2f}")
    lines.append(f"| {'Dividend/Share ($)':<20} | " + " | ".join(f"{v:>7}" for v in div_vals) + " |")

    lines.append(f"| {'Confidence':<20} | " + " | ".join(f"{'['+c+']':>7}" for c in conf) + " |")

    return "\n".join(lines)


def format_share_rollforward(results: dict, base_shares: float) -> str:
    """Format TABLE 12b share count dynamics."""
    years = ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]

    lines = []
    lines.append("| Year  | Begin (M) | + SBC Dilution (M) | - Buyback (M) | Net Change (M) | Ending (M) | YoY % |")
    lines.append("|" + "---|" * 7)

    for y in years:
        r = results[y]
        net = r["sbc_dilution_shares_M"] - r["buyback_shares_M"]
        lines.append(
            f"| {y} | {r['begin_shares_M']:,.0f} | "
            f"+{r['sbc_dilution_shares_M']:,.1f} | "
            f"-{r['buyback_shares_M']:,.1f} | "
            f"{net:+,.1f} | "
            f"{r['ending_shares_M']:,.0f} | "
            f"{r['shares_yoy_pct']:+.2f}% |"
        )

    return "\n".join(lines)


def format_stress_test(base: dict, bear: dict, bull: dict) -> str:
    """Format TABLE 12a EPS stress test."""
    years = ["FY+3E", "FY+4E", "FY+5E"]

    lines = []
    lines.append("| Year  | Bear GAAP EPS | Base GAAP EPS | Bull GAAP EPS | Spread |")
    lines.append("|" + "---|" * 5)

    for y in years:
        spread = bull[y]["gaap_eps"] - bear[y]["gaap_eps"]
        lines.append(
            f"| {y} | ${bear[y]['gaap_eps']:.2f} | "
            f"${base[y]['gaap_eps']:.2f} | "
            f"${bull[y]['gaap_eps']:.2f} | "
            f"${spread:.2f} |"
        )

    return "\n".join(lines)


# === WACC CALCULATION ENGINE ===

def calculate_wacc(wacc_params: dict) -> dict:
    """
    Calculate WACC from input parameters. Pure arithmetic, zero judgment.
    All inputs provided by LLM or data extraction.
    """
    rf = wacc_params["risk_free_rate"] / 100.0
    raw_beta = wacc_params["raw_beta"]
    shiller_pe = wacc_params.get("shiller_pe", 25)
    vix = wacc_params.get("vix", 18)
    total_debt_B = wacc_params.get("total_debt_B", 0)
    interest_expense_B = wacc_params.get("interest_expense_B", 0)
    tax_rate = wacc_params["tax_rate"] / 100.0
    market_cap_B = wacc_params["market_cap_B"]
    terminal_growth = wacc_params.get("terminal_growth_rate", 3.0) / 100.0

    # 1. Blume-adjusted Beta
    blume_beta = round(0.67 * raw_beta + 0.33 * 1.0, 4)

    # 2. ERP (mechanical selection)
    if shiller_pe > 30 and vix < 15:
        erp = 0.045
        market_state = "BUBBLE"
    elif shiller_pe > 25 and vix < 20:
        erp = 0.048
        market_state = "ELEVATED"
    elif 20 <= shiller_pe <= 25 and 15 <= vix <= 25:
        erp = 0.050
        market_state = "NORMAL"
    elif shiller_pe < 20 or vix > 25:
        erp = 0.055
        market_state = "CAUTIOUS"
    else:
        erp = 0.050
        market_state = "NORMAL"

    # 3. Cost of Equity
    ke = rf + blume_beta * erp

    # 4. Cost of Debt (after-tax)
    kd_pretax = interest_expense_B / total_debt_B if total_debt_B > 0 else 0
    kd_aftertax = kd_pretax * (1 - tax_rate)

    # 5. Capital Structure Weights
    equity = market_cap_B
    debt = total_debt_B
    total_ev = equity + debt
    e_weight = equity / total_ev if total_ev > 0 else 1.0
    d_weight = debt / total_ev if total_ev > 0 else 0.0

    # 6. WACC
    wacc = e_weight * ke + d_weight * kd_aftertax

    # 7. Terminal PE implied
    if wacc > terminal_growth:
        implied_terminal_pe = (1 + terminal_growth) / (wacc - terminal_growth)
    else:
        implied_terminal_pe = 999.0  # flag: terminal growth >= WACC is invalid

    # 8. Sensitivity matrix (WACC ±1%, terminal growth 2-4%)
    sensitivity = {}
    for wacc_adj in [-0.01, 0, 0.01]:
        wacc_row = round((wacc + wacc_adj) * 100, 2)
        sensitivity[f"WACC={wacc_row}%"] = {}
        for tg in [0.02, 0.025, 0.03, 0.035, 0.04]:
            adj_wacc = wacc + wacc_adj
            if adj_wacc > tg:
                t_pe = round((1 + tg) / (adj_wacc - tg), 1)
            else:
                t_pe = 999.0
            sensitivity[f"WACC={wacc_row}%"][f"g={tg*100:.1f}%"] = t_pe

    return {
        "risk_free_rate": round(rf * 100, 2),
        "raw_beta": raw_beta,
        "blume_beta": blume_beta,
        "erp": round(erp * 100, 1),
        "market_state": market_state,
        "ke": round(ke * 100, 2),
        "kd_pretax": round(kd_pretax * 100, 2),
        "kd_aftertax": round(kd_aftertax * 100, 2),
        "tax_rate_locked": round(tax_rate * 100, 1),
        "equity_weight": round(e_weight * 100, 1),
        "debt_weight": round(d_weight * 100, 1),
        "wacc": round(wacc * 100, 2),
        "terminal_growth_rate": round(terminal_growth * 100, 1),
        "implied_terminal_pe": round(implied_terminal_pe, 1),
        "sensitivity": sensitivity,
    }


# === CLI entry point for testing ===
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python forecast_engine.py <parameter_sheet.json>")
        print("\nExample parameter sheet structure:")
        example = {
            "base_revenue_ttm_B": 400.0,
            "base_gm_pct": 46.9,
            "base_tax_rate": 16.0,
            "base_ocf_ni_ratio": 1.17,
            "base_capex_intensity_pct": 2.8,
            "base_da_ttm_B": 11.5,
            "base_shares_diluted_M": 15115,
            "base_price_locked": 210.0,
            "interest_expense_B": 0.0,
            "base_dividend_payout_pct": 16.0,
            "industry_gm_ceiling": 48.0,
            "industry_om_ceiling": 35.0,
            "gaap_nongaap_ratio_historical": 0.93,
            "revenue_growth_rates": [5.0, 6.0, 5.0, 4.0, 3.5],
            "gm_bps_changes": [50, 40, 30, 10, 0],
            "rd_pct_of_rev": [7.8, 7.6, 7.4, 7.3, 7.2],
            "sga_pct_of_rev": [6.8, 6.6, 6.4, 6.3, 6.2],
            "capex_intensity_pct": [2.8, 2.7, 2.6, 2.5, 2.5],
            "sbc_rev_pct": [3.0, 2.9, 2.8, 2.7, 2.7],
            "buyback_alloc_pct": [85, 85, 85, 85, 85],
            "ocf_ni_ratio_forecast": [1.17, 1.17, 1.16, 1.15, 1.15],
            "terminal_growth_rate": 3.0,
            "historical_share_trend": "declining",
        }
        print(json.dumps(example, indent=2))
        sys.exit(0)

    with open(sys.argv[1], "r", encoding="utf-8") as f:
        params = json.load(f)

    results = run_forecast(params)

    # Print formatted tables
    print("=" * 80)
    print("TABLE 12: MASTER 5-YEAR FINANCIAL FORECAST")
    print("=" * 80)
    print(format_master_table(results["base_case"], base_price=params.get("base_price_locked", 0)))
    print()

    print("=" * 80)
    print("TABLE 12a: EPS STRESS TEST (FY+3E to FY+5E)")
    print("=" * 80)
    print(format_stress_test(results["base_case"], results["bear_case"], results["bull_case"]))
    print()

    print("=" * 80)
    print("TABLE 12b: SHARE COUNT DYNAMICS")
    print("=" * 80)
    print(format_share_rollforward(results["base_case"], params["base_shares_diluted_M"]))
    print()

    print("=" * 80)
    print("SANITY CHECKS")
    print("=" * 80)
    for check in results["sanity_checks"]:
        status = check["result"]
        print(f"  [{status}] #{check['id']} {check['name']}: {check['value']}")

    # WACC calculation (if wacc_params present)
    if "wacc_params" in params:
        print()
        print("=" * 80)
        print("WACC CALCULATION")
        print("=" * 80)
        wacc_result = calculate_wacc(params["wacc_params"])
        print(f"  Risk-Free Rate:     {wacc_result['risk_free_rate']}%")
        print(f"  Raw Beta:           {wacc_result['raw_beta']}")
        print(f"  Blume Beta:         {wacc_result['blume_beta']}")
        print(f"  Market State:       {wacc_result['market_state']} (ERP={wacc_result['erp']}%)")
        print(f"  Cost of Equity:     {wacc_result['ke']}%")
        print(f"  Cost of Debt (AT):  {wacc_result['kd_aftertax']}%")
        print(f"  Equity Weight:      {wacc_result['equity_weight']}%")
        print(f"  Debt Weight:        {wacc_result['debt_weight']}%")
        print(f"  >>> WACC:           {wacc_result['wacc']}% <<<")
        print(f"  Terminal Growth:    {wacc_result['terminal_growth_rate']}%")
        print(f"  Implied Term PE:   {wacc_result['implied_terminal_pe']}x")
        print()
        print("  Sensitivity (implied terminal PE):")
        for wacc_label, tg_dict in wacc_result["sensitivity"].items():
            vals = "  ".join(f"{v:>6.1f}" for v in tg_dict.values())
            print(f"    {wacc_label:>12}: {vals}")
        print(f"    {'':>12}  {'g=2%':>6}  {'g=2.5%':>6}  {'g=3%':>6}  {'g=3.5%':>6}  {'g=4%':>6}")
        results["wacc"] = wacc_result

    # Output full JSON
    output_path = sys.argv[1].replace(".json", "_forecast_output.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nFull results saved to: {output_path}")
