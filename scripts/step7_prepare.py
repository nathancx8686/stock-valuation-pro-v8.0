"""
Step 7 Data Preparation — Cash Flow Statement
==============================================
Input:  cache/{TICKER}/
  - cash_flow_annual.json        (10yr)
  - cash_flow_quarterly.json     (LTM = latest 4Q sum)
  - income_statement_annual.json (for NI, Revenue, EPS, Shares)
  - income_statement_quarterly.json
  - key_metrics_annual.json      (for Market Cap / EV)

Output: cache/{TICKER}/step7_data.json — contains:
  A. cf_table         — 10yr annual + LTM column
  B. ocf_quality      — 5yr + LTM quality ratios
  C. fcf_triple_def   — LTM only, three FCF definitions
  D. capital_alloc    — 5yr cumulative + LTM
  E. cagr_momentum    — FCF/OCF triple CAGR
  F. fcf_per_share    — 5yr + LTM

Key rules:
  - CF is a FLOW statement: LTM = sum of latest 4 quarters (NOT latest quarter)
  - CapEx and Buyback stored negative in FMP — always abs()
  - Dividends may be negative — abs()
  - SBC is in cash_flow, NOT income_statement
  - DO NOT use FMP's free_cash_flow field — recompute from OCF - CapEx
"""

import json
import sys
import os
import math

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
CACHE_DIR = os.path.join(SKILL_DIR, "cache")


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def safe_div(num, denom):
    """Safe division — returns None if denom is zero/None."""
    if denom is None or denom == 0:
        return None
    return num / denom


def safe_pct(num, denom):
    """Safe percentage — returns None if denom is zero/None."""
    v = safe_div(num, denom)
    return v * 100 if v is not None else None


def cagr(begin, end, years):
    """Calculate CAGR. Returns None if inputs are invalid or begin/end <= 0."""
    if begin is None or end is None or years <= 0:
        return None
    if begin <= 0 or end <= 0:
        return None
    return (end / begin) ** (1 / years) - 1


def fmt_b(val):
    """Round raw value to $B with 1 decimal. None-safe."""
    if val is None:
        return None
    return round(val / 1e9, 1)


def fmt_pct(val):
    """Round ratio to % with 1 decimal. None-safe."""
    if val is None:
        return None
    return round(val, 1)


# ---------------------------------------------------------------------------
# LTM builder helpers
# ---------------------------------------------------------------------------

CF_SUM_FIELDS = [
    "netIncome",
    "depreciationAndAmortization",
    "stockBasedCompensation",
    "changeInWorkingCapital",
    "netCashProvidedByOperatingActivities",  # = operatingCashFlow alias
    "operatingCashFlow",
    "investmentsInPropertyPlantAndEquipment",
    "capitalExpenditure",
    "acquisitionsNet",
    "commonStockRepurchased",
    "netCommonStockIssuance",
    "commonStockIssued",
    "commonDividendsPaid",
    "netDividendsPaid",
    "debtRepayment",
    "netDebtIssuance",
]

IS_SUM_FIELDS = [
    "revenue",
    "netIncome",
    "eps",
]


def build_ltm_cf(cf_quarterly):
    """Sum latest 4 CF quarters into a single LTM dict."""
    quarters = cf_quarterly[:4]
    if len(quarters) < 4:
        return None, None
    ltm_end_date = quarters[0]["date"][:10]
    ltm = {"date": ltm_end_date}
    for field in CF_SUM_FIELDS:
        ltm[field] = sum(q.get(field, 0) or 0 for q in quarters)
    # Shares = latest quarter only (snapshot, not a flow)
    ltm["weightedAverageShsOutDil"] = quarters[0].get("weightedAverageShsOutDil", 0) or 0
    return ltm, ltm_end_date


def build_ltm_is(is_quarterly):
    """Sum latest 4 IS quarters into a single LTM dict."""
    quarters = is_quarterly[:4]
    if len(quarters) < 4:
        return None
    ltm = {}
    for field in IS_SUM_FIELDS:
        ltm[field] = sum(q.get(field, 0) or 0 for q in quarters)
    ltm["weightedAverageShsOutDil"] = quarters[0].get("weightedAverageShsOutDil", 0) or 0
    return ltm


# ---------------------------------------------------------------------------
# Field extractors for a single CF period (annual item OR LTM dict)
# ---------------------------------------------------------------------------

def extract_cf_fields(item):
    """
    Extract and normalise all CF fields needed for the table.
    Returns a dict with raw values in $, CapEx/Buyback/Dividends already abs().
    """
    # OCF: FMP stores this in two possible field names
    ocf = (item.get("operatingCashFlow", 0) or
           item.get("netCashProvidedByOperatingActivities", 0) or 0)

    # CapEx: stored as negative in FMP
    capex_raw = (item.get("capitalExpenditure", 0) or
                 item.get("investmentsInPropertyPlantAndEquipment", 0) or 0)
    capex = abs(capex_raw)

    # SBC
    sbc = item.get("stockBasedCompensation", 0) or 0

    # D&A
    da = item.get("depreciationAndAmortization", 0) or 0

    # Buyback: commonStockRepurchased is negative in FMP
    buyback_raw = (item.get("commonStockRepurchased", 0) or
                   item.get("netCommonStockIssuance", 0) or 0)
    buyback = abs(buyback_raw) if buyback_raw <= 0 else 0  # only repurchase, not issuance

    # Dividends: may be negative
    div_raw = (item.get("commonDividendsPaid", 0) or
               item.get("netDividendsPaid", 0) or 0)
    dividends = abs(div_raw)

    # Debt repayment (could be positive or negative depending on FMP version)
    debt_repayment = item.get("debtRepayment", 0) or item.get("netDebtIssuance", 0) or 0

    # Stock issuance (positive flow)
    stock_issued = item.get("commonStockIssued", 0) or 0
    if stock_issued == 0:
        # netCommonStockIssuance when positive = issuance
        net_stock = item.get("netCommonStockIssuance", 0) or 0
        if net_stock > 0:
            stock_issued = net_stock

    # Acquisitions: often negative
    acquisitions = item.get("acquisitionsNet", 0) or 0

    # Derived FCF values (per project rules — do NOT use FMP's freeCashFlow field)
    fcf = ocf - capex
    strict_fcf = fcf - sbc

    return {
        "ocf": ocf,
        "capex": capex,
        "fcf": fcf,
        "sbc": sbc,
        "strict_fcf": strict_fcf,
        "da": da,
        "buyback": buyback,
        "dividends": dividends,
        "debt_repayment": debt_repayment,
        "stock_issued": stock_issued,
        "acquisitions": acquisitions,
    }


# ---------------------------------------------------------------------------
# A. cf_table — 10yr annual + LTM
# ---------------------------------------------------------------------------

def build_cf_table(cf_annual, ltm_cf, ltm_end_date, n_years=10):
    """Build 10yr + LTM CF table."""
    annual_rows = cf_annual[:n_years]
    annual_rows = list(reversed(annual_rows))  # oldest first

    def make_row(item, label, is_ltm=False):
        fields = extract_cf_fields(item)
        date_str = item.get("date", "")[:10]
        fy = date_str[:4] if date_str else ""
        row = {
            "date": date_str,
            "fy_label": label,
            "ocf_B": fmt_b(fields["ocf"]),
            "capex_B": fmt_b(fields["capex"]),
            "fcf_B": fmt_b(fields["fcf"]),
            "sbc_B": fmt_b(fields["sbc"]),
            "strict_fcf_B": fmt_b(fields["strict_fcf"]),
            "da_B": fmt_b(fields["da"]),
            "buyback_B": fmt_b(fields["buyback"]),
            "dividends_B": fmt_b(fields["dividends"]),
            "debt_repayment_B": fmt_b(fields["debt_repayment"]),
            "stock_issued_B": fmt_b(fields["stock_issued"]),
            "acquisitions_B": fmt_b(fields["acquisitions"]),
        }
        return row

    table = []
    for item in annual_rows:
        fy_label = f"FY{item['date'][:4]}"
        table.append(make_row(item, fy_label))

    if ltm_cf:
        ltm_row = make_row(ltm_cf, f"LTM {ltm_end_date}")
        table.append(ltm_row)

    return table


# ---------------------------------------------------------------------------
# B. ocf_quality — 5yr + LTM
# ---------------------------------------------------------------------------

def build_ocf_quality(cf_annual, is_annual, ltm_cf, ltm_is, n_years=5):
    """Build OCF quality ratios for last 5 annual years + LTM."""

    def make_quality_row(cf_item, is_item, label):
        cf = extract_cf_fields(cf_item)
        rev = is_item.get("revenue", 0) or 0
        ni = is_item.get("netIncome", 0) or 0

        ocf_ni = safe_div(cf["ocf"], ni)
        fcf_margin = safe_pct(cf["fcf"], rev)
        strict_fcf_margin = safe_pct(cf["strict_fcf"], rev)
        capex_intensity = safe_pct(cf["capex"], rev)
        sbc_pct_rev = safe_pct(cf["sbc"], rev)
        da_capex = safe_div(cf["da"], cf["capex"])

        return {
            "label": label,
            "ocf_ni_ratio": round(ocf_ni, 2) if ocf_ni is not None else None,
            "fcf_margin_pct": fmt_pct(fcf_margin),
            "strict_fcf_margin_pct": fmt_pct(strict_fcf_margin),
            "capex_intensity_pct": fmt_pct(capex_intensity),
            "sbc_pct_rev": fmt_pct(sbc_pct_rev),
            "da_capex_ratio": round(da_capex, 2) if da_capex is not None else None,
        }

    # Match CF and IS annual rows by date
    cf_map = {item["date"][:10]: item for item in cf_annual}
    rows = []

    for is_item in is_annual[:n_years]:
        date_key = is_item["date"][:10]
        cf_item = cf_map.get(date_key)
        if cf_item is None:
            # Try year-only match
            yr = date_key[:4]
            cf_item = next((v for k, v in cf_map.items() if k[:4] == yr), None)
        if cf_item is None:
            continue
        label = f"FY{date_key[:4]}"
        rows.append(make_quality_row(cf_item, is_item, label))

    rows.reverse()  # oldest first

    # LTM row
    if ltm_cf and ltm_is:
        rows.append(make_quality_row(ltm_cf, ltm_is, f"LTM"))

    return rows


# ---------------------------------------------------------------------------
# C. fcf_triple_definition — LTM only
# ---------------------------------------------------------------------------

def build_fcf_triple_def(ltm_cf, ltm_is, current_price):
    """Build three FCF definitions for LTM with calculation steps shown."""
    if not ltm_cf:
        return None

    cf = extract_cf_fields(ltm_cf)
    rev = ltm_is.get("revenue", 0) or 0 if ltm_is else 0
    shares = ltm_cf.get("weightedAverageShsOutDil", 0) or 0

    # Market cap from price × shares (best available)
    market_cap = current_price * shares if current_price and shares else None

    fcf_yield = safe_pct(cf["fcf"], market_cap) if market_cap else None

    result = {
        "standard_fcf": {
            "formula": "OCF - CapEx",
            "ocf_B": fmt_b(cf["ocf"]),
            "capex_B": fmt_b(cf["capex"]),
            "result_B": fmt_b(cf["fcf"]),
        },
        "strict_fcf": {
            "formula": "OCF - CapEx - SBC",
            "ocf_B": fmt_b(cf["ocf"]),
            "capex_B": fmt_b(cf["capex"]),
            "sbc_B": fmt_b(cf["sbc"]),
            "result_B": fmt_b(cf["strict_fcf"]),
        },
        "fcf_yield": {
            "formula": "Standard FCF / Market Cap",
            "fcf_B": fmt_b(cf["fcf"]),
            "market_cap_B": fmt_b(market_cap),
            "current_price": current_price,
            "shares_B": round(shares / 1e9, 2) if shares else None,
            "yield_pct": fmt_pct(fcf_yield),
        },
    }
    return result


# ---------------------------------------------------------------------------
# D. capital_allocation — 5yr cumulative + LTM
# ---------------------------------------------------------------------------

def build_capital_alloc(cf_annual, is_annual, ltm_cf, n_years=5):
    """5yr cumulative capital allocation summary + LTM year."""

    cf_map = {item["date"][:10]: item for item in cf_annual}

    # Collect last n_years (most recent first, so cf_annual[:n_years])
    recent_cf = cf_annual[:n_years]
    recent_is = is_annual[:n_years]

    # Build year-by-year rows (oldest first for display)
    annual_rows = []
    for cf_item in reversed(recent_cf):
        cf = extract_cf_fields(cf_item)
        annual_rows.append({
            "label": f"FY{cf_item['date'][:4]}",
            "fcf_B": fmt_b(cf["fcf"]),
            "buyback_B": fmt_b(cf["buyback"]),
            "dividends_B": fmt_b(cf["dividends"]),
            "capex_B": fmt_b(cf["capex"]),
        })

    # 5yr cumulative
    cum_fcf = sum((extract_cf_fields(i)["fcf"]) for i in recent_cf)
    cum_buyback = sum((extract_cf_fields(i)["buyback"]) for i in recent_cf)
    cum_div = sum((extract_cf_fields(i)["dividends"]) for i in recent_cf)
    cum_capex = sum((extract_cf_fields(i)["capex"]) for i in recent_cf)
    payout_ratio = safe_pct(cum_buyback + cum_div, cum_fcf)

    # Share count change over n_years
    # Shares from IS (latest quarter snapshot is better than IS annual)
    shares_now = is_annual[0].get("weightedAverageShsOutDil", 0) or 0 if is_annual else 0
    shares_old = is_annual[min(n_years - 1, len(is_annual) - 1)].get("weightedAverageShsOutDil", 0) or 0 if is_annual else 0
    share_chg_pct = safe_pct(shares_now - shares_old, shares_old) if shares_old else None

    cumulative = {
        "n_years": n_years,
        "period_label": f"FY{cf_annual[min(n_years - 1, len(cf_annual) - 1)]['date'][:4]}–FY{cf_annual[0]['date'][:4]}",
        "total_fcf_B": fmt_b(cum_fcf),
        "total_buyback_B": fmt_b(cum_buyback),
        "total_dividends_B": fmt_b(cum_div),
        "total_capex_B": fmt_b(cum_capex),
        "total_shareholder_return_B": fmt_b(cum_buyback + cum_div),
        "payout_ratio_pct": fmt_pct(payout_ratio),
        "share_count_chg_pct": round(share_chg_pct, 1) if share_chg_pct is not None else None,
        "shares_now_B": round(shares_now / 1e9, 2) if shares_now else None,
        "shares_base_B": round(shares_old / 1e9, 2) if shares_old else None,
    }

    # LTM row
    ltm_row = None
    if ltm_cf:
        cf = extract_cf_fields(ltm_cf)
        ltm_payout = safe_pct(cf["buyback"] + cf["dividends"], cf["fcf"])
        ltm_row = {
            "label": "LTM",
            "fcf_B": fmt_b(cf["fcf"]),
            "buyback_B": fmt_b(cf["buyback"]),
            "dividends_B": fmt_b(cf["dividends"]),
            "capex_B": fmt_b(cf["capex"]),
            "payout_ratio_pct": fmt_pct(ltm_payout),
        }

    return {
        "annual_rows": annual_rows,
        "cumulative_5yr": cumulative,
        "ltm": ltm_row,
    }


# ---------------------------------------------------------------------------
# E. cagr_momentum — FCF and OCF triple CAGR
# ---------------------------------------------------------------------------

def build_cagr_momentum(cf_annual):
    """Calculate 10yr, 5yr, 3yr CAGR for FCF and OCF."""

    # Build list oldest→newest with derived FCF
    rows = []
    for item in reversed(cf_annual[:11]):  # up to 11 for 10yr CAGR
        cf = extract_cf_fields(item)
        rows.append({
            "year": item["date"][:4],
            "ocf": cf["ocf"],
            "fcf": cf["fcf"],
            "strict_fcf": cf["strict_fcf"],
        })

    def triple_cagr(series, key):
        n = len(series)
        result = {}
        if n >= 11:
            result["cagr_10yr"] = cagr(series[0][key], series[10][key], 10)
        if n >= 6:
            result["cagr_5yr"] = cagr(series[max(0, n - 6)][key], series[n - 1][key], 5)
        if n >= 4:
            result["cagr_3yr"] = cagr(series[max(0, n - 4)][key], series[n - 1][key], 3)
        # Format as %
        return {k: (round(v * 100, 1) if v is not None else None) for k, v in result.items()}

    return {
        "ocf": triple_cagr(rows, "ocf"),
        "fcf": triple_cagr(rows, "fcf"),
        "strict_fcf": triple_cagr(rows, "strict_fcf"),
        "years_available": len(rows),
        "note": "Strict FCF CAGR may be None when negative base/end values exist",
    }


# ---------------------------------------------------------------------------
# F. fcf_per_share — 5yr + LTM
# ---------------------------------------------------------------------------

def build_fcf_per_share(cf_annual, is_annual, ltm_cf, n_years=5):
    """FCF per share series + CAGR."""

    is_map = {item["date"][:10]: item for item in is_annual}

    rows = []
    for cf_item in reversed(cf_annual[:n_years]):
        cf = extract_cf_fields(cf_item)
        date_key = cf_item["date"][:10]
        yr = date_key[:4]

        # Get shares from IS (matches by date or year)
        is_item = is_map.get(date_key)
        if is_item is None:
            is_item = next((v for k, v in is_map.items() if k[:4] == yr), None)
        shares = (is_item.get("weightedAverageShsOutDil", 0) or 0) if is_item else 0

        fcf_ps = safe_div(cf["fcf"], shares)
        strict_fcf_ps = safe_div(cf["strict_fcf"], shares)

        rows.append({
            "label": f"FY{yr}",
            "fcf_B": fmt_b(cf["fcf"]),
            "shares_B": round(shares / 1e9, 2) if shares else None,
            "fcf_per_share": round(fcf_ps, 2) if fcf_ps is not None else None,
            "strict_fcf_per_share": round(strict_fcf_ps, 2) if strict_fcf_ps is not None else None,
        })

    # LTM row
    if ltm_cf:
        cf = extract_cf_fields(ltm_cf)
        shares = ltm_cf.get("weightedAverageShsOutDil", 0) or 0
        fcf_ps = safe_div(cf["fcf"], shares)
        strict_fcf_ps = safe_div(cf["strict_fcf"], shares)
        rows.append({
            "label": "LTM",
            "fcf_B": fmt_b(cf["fcf"]),
            "shares_B": round(shares / 1e9, 2) if shares else None,
            "fcf_per_share": round(fcf_ps, 2) if fcf_ps is not None else None,
            "strict_fcf_per_share": round(strict_fcf_ps, 2) if strict_fcf_ps is not None else None,
        })

    # FCF/share CAGR (use oldest and newest from annual rows, before LTM appended)
    ps_cagr = {}
    annual_only = rows[:-1] if ltm_cf else rows
    if len(annual_only) >= 2:
        first_ps = annual_only[0]["fcf_per_share"]
        last_ps = annual_only[-1]["fcf_per_share"]
        n = len(annual_only) - 1
        ps_cagr["fcf_per_share_cagr_pct"] = (
            round(cagr(first_ps, last_ps, n) * 100, 1)
            if (first_ps and last_ps and first_ps > 0 and last_ps > 0)
            else None
        )

    return {
        "rows": rows,
        "cagr": ps_cagr,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def render_tables_html(data):
    """Pre-render all Step 7 tables as HTML fragments."""
    html_parts = []

    # --- CF Table (10yr + LTM) ---
    cf_table = data["cf_table"]
    headers = [col["fy_label"] for col in cf_table]
    cf_metrics = [
        ("OCF ($B)", "ocf_B"), ("CapEx ($B)", "capex_B"), ("FCF ($B)", "fcf_B"),
        ("SBC ($B)", "sbc_B"), ("Strict FCF ($B)", "strict_fcf_B"), ("D&A ($B)", "da_B"),
        ("Buyback ($B)", "buyback_B"), ("Dividends ($B)", "dividends_B"),
        ("Debt Repayment ($B)", "debt_repayment_B"), ("Stock Issued ($B)", "stock_issued_B"),
        ("Acquisitions ($B)", "acquisitions_B"),
    ]
    html_parts.append('<h3>Table 7a: Cash Flow Statement (10-Year + LTM)</h3>')
    html_parts.append('<div class="table-scroll"><table class="fs-table"><thead><tr><th>Line Item</th>')
    for h in headers:
        html_parts.append(f'<th>{h}</th>')
    html_parts.append('</tr></thead><tbody>')
    for label, key in cf_metrics:
        html_parts.append(f'<tr><td class="row-label">{label}</td>')
        for col in cf_table:
            val = col.get(key)
            cell = f"{val:.1f}" if val is not None else "—"
            html_parts.append(f'<td>{cell}</td>')
        html_parts.append('</tr>')
    html_parts.append('</tbody></table></div>')

    # --- OCF Quality ---
    ocf_q = data.get("ocf_quality", [])
    if ocf_q:
        html_parts.append('<h3>Table 7b: OCF Quality Ratios</h3>')
        oq_metrics = [
            ("OCF / NI", "ocf_ni_ratio", "x"), ("FCF Margin %", "fcf_margin_pct", "%"),
            ("Strict FCF Margin %", "strict_fcf_margin_pct", "%"),
            ("CapEx / Revenue %", "capex_intensity_pct", "%"),
            ("SBC / Revenue %", "sbc_pct_rev", "%"), ("D&A / CapEx", "da_capex_ratio", "x"),
        ]
        html_parts.append('<table class="fs-table"><thead><tr><th>Metric</th>')
        for q in ocf_q:
            html_parts.append(f'<th>{q["label"]}</th>')
        html_parts.append('</tr></thead><tbody>')
        for label, key, suffix in oq_metrics:
            html_parts.append(f'<tr><td class="row-label">{label}</td>')
            for q in ocf_q:
                val = q.get(key)
                if val is None:
                    cell = "—"
                elif suffix == "%":
                    cell = f"{val:.1f}%"
                else:
                    cell = f"{val:.2f}x"
                html_parts.append(f'<td>{cell}</td>')
            html_parts.append('</tr>')
        html_parts.append('</tbody></table>')

    # --- FCF Triple Definition ---
    fcf3 = data.get("fcf_triple_def")
    if fcf3:
        html_parts.append('<h3>Table 7c: FCF Triple Definition (LTM)</h3>')
        html_parts.append('<table class="fs-table"><thead><tr><th>Definition</th><th>Formula</th><th>Result ($B)</th></tr></thead><tbody>')
        std = fcf3["standard_fcf"]
        html_parts.append(f'<tr><td>Standard FCF</td><td>OCF ${std["ocf_B"]}B - CapEx ${std["capex_B"]}B</td><td><b>${std["result_B"]}B</b></td></tr>')
        strict = fcf3["strict_fcf"]
        html_parts.append(f'<tr><td>Strict FCF</td><td>OCF ${strict["ocf_B"]}B - CapEx ${strict["capex_B"]}B - SBC ${strict["sbc_B"]}B</td><td><b>${strict["result_B"]}B</b></td></tr>')
        fy = fcf3["fcf_yield"]
        yield_str = f'{fy["yield_pct"]:.1f}%' if fy.get("yield_pct") is not None else "—"
        html_parts.append(f'<tr><td>FCF Yield</td><td>FCF ${fy["fcf_B"]}B / MCap ${fy["market_cap_B"]}B</td><td><b>{yield_str}</b></td></tr>')
        html_parts.append('</tbody></table>')

    # --- Capital Allocation ---
    ca = data.get("capital_alloc", {})
    if ca.get("annual_rows"):
        html_parts.append('<h3>Table 7d: Capital Allocation (5-Year)</h3>')
        html_parts.append('<table class="fs-table"><thead><tr><th>Year</th><th>FCF ($B)</th><th>Buyback ($B)</th><th>Dividends ($B)</th><th>CapEx ($B)</th></tr></thead><tbody>')
        for row in ca["annual_rows"]:
            html_parts.append(f'<tr><td>{row["label"]}</td><td>{row["fcf_B"]}</td><td>{row["buyback_B"]}</td><td>{row["dividends_B"]}</td><td>{row["capex_B"]}</td></tr>')
        if ca.get("ltm"):
            ltm = ca["ltm"]
            html_parts.append(f'<tr style="font-weight:bold"><td>{ltm["label"]}</td><td>{ltm["fcf_B"]}</td><td>{ltm["buyback_B"]}</td><td>{ltm["dividends_B"]}</td><td>{ltm["capex_B"]}</td></tr>')
        cum = ca.get("cumulative_5yr", {})
        if cum:
            html_parts.append(f'<tr style="border-top:2px solid #555"><td><b>5yr Total ({cum.get("period_label","")})</b></td>'
                              f'<td><b>{cum["total_fcf_B"]}</b></td><td><b>{cum["total_buyback_B"]}</b></td>'
                              f'<td><b>{cum["total_dividends_B"]}</b></td><td><b>{cum["total_capex_B"]}</b></td></tr>')
            html_parts.append(f'<tr><td colspan="2">Payout Ratio: {cum.get("payout_ratio_pct","—")}%</td>'
                              f'<td colspan="3">Share Count Change: {cum.get("share_count_chg_pct","—")}%</td></tr>')
        html_parts.append('</tbody></table>')

    # --- CAGR Momentum ---
    cagr_m = data.get("cagr_momentum", {})
    if cagr_m:
        html_parts.append('<h3>Table 7e: Cash Flow CAGR Momentum</h3>')
        html_parts.append('<table class="fs-table"><thead><tr><th>Metric</th><th>10-Year</th><th>5-Year</th><th>3-Year</th></tr></thead><tbody>')
        for key, label in [("ocf", "OCF"), ("fcf", "FCF"), ("strict_fcf", "Strict FCF")]:
            c = cagr_m.get(key, {})
            c10 = f'{c["cagr_10yr"]:.1f}%' if c.get("cagr_10yr") is not None else "—"
            c5 = f'{c["cagr_5yr"]:.1f}%' if c.get("cagr_5yr") is not None else "—"
            c3 = f'{c["cagr_3yr"]:.1f}%' if c.get("cagr_3yr") is not None else "—"
            html_parts.append(f'<tr><td class="row-label">{label}</td><td>{c10}</td><td>{c5}</td><td>{c3}</td></tr>')
        html_parts.append('</tbody></table>')

    # --- FCF Per Share ---
    fps = data.get("fcf_per_share", {})
    if fps.get("rows"):
        html_parts.append('<h3>Table 7f: FCF Per Share</h3>')
        html_parts.append('<table class="fs-table"><thead><tr><th>Year</th><th>FCF ($B)</th><th>Shares (B)</th><th>FCF/Share</th><th>Strict FCF/Share</th></tr></thead><tbody>')
        for row in fps["rows"]:
            fcf_ps = f'${row["fcf_per_share"]:.2f}' if row.get("fcf_per_share") is not None else "—"
            strict_ps = f'${row["strict_fcf_per_share"]:.2f}' if row.get("strict_fcf_per_share") is not None else "—"
            html_parts.append(f'<tr><td>{row["label"]}</td><td>{row["fcf_B"]}</td><td>{row["shares_B"]}</td><td>{fcf_ps}</td><td>{strict_ps}</td></tr>')
        ps_cagr = fps.get("cagr", {})
        if ps_cagr.get("fcf_per_share_cagr_pct") is not None:
            html_parts.append(f'<tr style="font-weight:bold"><td colspan="3">FCF/Share CAGR</td><td colspan="2">{ps_cagr["fcf_per_share_cagr_pct"]:.1f}%</td></tr>')
        html_parts.append('</tbody></table>')

    return '\n'.join(html_parts)


def main():
    if len(sys.argv) < 2:
        print("Usage: python step7_prepare.py <TICKER> [--price XXX.XX]")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    cache_path = os.path.join(CACHE_DIR, ticker)

    # Parse optional price
    current_price = None
    if "--price" in sys.argv:
        idx = sys.argv.index("--price")
        try:
            current_price = float(sys.argv[idx + 1])
        except (IndexError, ValueError):
            print("WARNING: --price value invalid, ignoring")

    print(f"Loading data for {ticker}...")

    # --- Load CF data ---
    cf_annual = load_json(os.path.join(cache_path, "cash_flow_annual.json"))
    cf_quarterly = load_json(os.path.join(cache_path, "cash_flow_quarterly.json"))

    # --- Load IS data (for NI, Revenue, EPS, Shares) ---
    try:
        is_annual = load_json(os.path.join(cache_path, "income_statement_annual.json"))
        is_quarterly = load_json(os.path.join(cache_path, "income_statement_quarterly.json"))
    except FileNotFoundError:
        print("WARNING: income_statement files not found — FCF Margin, OCF/NI, FCF/Share may be None")
        is_annual = []
        is_quarterly = []

    # --- Load key metrics (for Market Cap / EV as fallback) ---
    try:
        key_metrics = load_json(os.path.join(cache_path, "key_metrics_annual.json"))
    except FileNotFoundError:
        key_metrics = []

    # --- Try to get price from cache if not provided ---
    if current_price is None:
        try:
            prices = load_json(os.path.join(cache_path, "historical_price_eod.json"))
            if prices:
                current_price = prices[0].get("close", None)
                print(f"  Price from cache: ${current_price}")
        except FileNotFoundError:
            pass
    if current_price is None and key_metrics:
        # Derive from latest market cap and shares
        km = key_metrics[0]
        mktcap = km.get("marketCap", 0) or 0
        # Get shares from IS
        if is_annual:
            shares = is_annual[0].get("weightedAverageShsOutDil", 0) or 0
            if shares > 0 and mktcap > 0:
                current_price = mktcap / shares
                print(f"  Price derived from market cap / shares: ${current_price:.2f}")

    # --- Build LTM aggregates ---
    print("  Building LTM aggregates...")
    ltm_cf, ltm_end_date = build_ltm_cf(cf_quarterly)
    ltm_is = build_ltm_is(is_quarterly) if is_quarterly else None

    # Inject shares into ltm_is from IS quarterly if available
    if ltm_is and is_quarterly:
        ltm_is["weightedAverageShsOutDil"] = is_quarterly[0].get("weightedAverageShsOutDil", 0) or 0
    # Also carry shares into ltm_cf (needed for FCF/share)
    if ltm_cf and is_quarterly:
        ltm_cf["weightedAverageShsOutDil"] = (
            ltm_cf.get("weightedAverageShsOutDil", 0) or
            is_quarterly[0].get("weightedAverageShsOutDil", 0) or 0
        )

    # --- A. CF Table ---
    print("  Building CF table (10yr + LTM)...")
    cf_table = build_cf_table(cf_annual, ltm_cf, ltm_end_date, n_years=10)

    # --- B. OCF Quality ---
    print("  Building OCF quality ratios (5yr + LTM)...")
    ocf_quality = build_ocf_quality(cf_annual, is_annual, ltm_cf, ltm_is, n_years=5)

    # --- C. FCF Triple Definition ---
    print("  Building FCF triple definition (LTM)...")
    fcf_triple_def = build_fcf_triple_def(ltm_cf, ltm_is, current_price)

    # --- D. Capital Allocation ---
    print("  Building capital allocation (5yr cumulative + LTM)...")
    capital_alloc = build_capital_alloc(cf_annual, is_annual, ltm_cf, n_years=5)

    # --- E. CAGR Momentum ---
    print("  Building CAGR momentum (FCF + OCF)...")
    cagr_momentum = build_cagr_momentum(cf_annual)

    # --- F. FCF Per Share ---
    print("  Building FCF per share (5yr + LTM)...")
    fcf_per_share = build_fcf_per_share(cf_annual, is_annual, ltm_cf, n_years=5)

    # --- Assemble output ---
    output = {
        "_meta": {
            "ticker": ticker,
            "step": "step7",
            "generated": "auto",
            "ltm_end_date": ltm_end_date,
            "current_price": current_price,
            "note": "CapEx and Buyback shown as positive (abs of FMP negative values). FCF = OCF - CapEx (FMP freeCashFlow field NOT used).",
        },
        "cf_table": cf_table,
        "ocf_quality": ocf_quality,
        "fcf_triple_def": fcf_triple_def,
        "capital_alloc": capital_alloc,
        "cagr_momentum": cagr_momentum,
        "fcf_per_share": fcf_per_share,
    }

    # --- Save ---
    out_path = os.path.join(cache_path, "step7_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nSaved: {out_path}")

    # --- Print summary ---
    print(f"\n=== Step 7 Data Summary ===")
    print(f"CF Table: {len(cf_table)} columns (annual + LTM)")
    if cf_table:
        last_annual = cf_table[-2] if len(cf_table) > 1 else cf_table[-1]
        ltm_row = cf_table[-1] if cf_table[-1]["fy_label"].startswith("LTM") else None
        print(f"  Latest Annual: {last_annual['fy_label']}  OCF=${last_annual['ocf_B']}B  FCF=${last_annual['fcf_B']}B")
        if ltm_row:
            print(f"  LTM ending {ltm_end_date}: OCF=${ltm_row['ocf_B']}B  FCF=${ltm_row['fcf_B']}B  Strict FCF=${ltm_row['strict_fcf_B']}B")

    if ocf_quality:
        latest_q = ocf_quality[-1]
        print(f"OCF Quality (latest): OCF/NI={latest_q['ocf_ni_ratio']}x  FCF Margin={latest_q['fcf_margin_pct']}%  CapEx/Rev={latest_q['capex_intensity_pct']}%")

    if fcf_triple_def:
        print(f"FCF Triple Def (LTM):")
        print(f"  Standard FCF = ${fcf_triple_def['standard_fcf']['result_B']}B  "
              f"(OCF ${fcf_triple_def['standard_fcf']['ocf_B']}B - CapEx ${fcf_triple_def['standard_fcf']['capex_B']}B)")
        print(f"  Strict FCF   = ${fcf_triple_def['strict_fcf']['result_B']}B  "
              f"(- SBC ${fcf_triple_def['strict_fcf']['sbc_B']}B)")
        yield_val = fcf_triple_def["fcf_yield"]["yield_pct"]
        print(f"  FCF Yield    = {yield_val}%" if yield_val is not None else "  FCF Yield    = N/A (no price)")

    if capital_alloc and capital_alloc.get("cumulative_5yr"):
        cum = capital_alloc["cumulative_5yr"]
        print(f"Capital Allocation ({cum['period_label']}):")
        print(f"  Total FCF=${cum['total_fcf_B']}B  Buyback=${cum['total_buyback_B']}B  Div=${cum['total_dividends_B']}B  CapEx=${cum['total_capex_B']}B")
        print(f"  Payout Ratio={cum['payout_ratio_pct']}%  Share count change={cum['share_count_chg_pct']}%")

    if cagr_momentum:
        fcf_c = cagr_momentum["fcf"]
        ocf_c = cagr_momentum["ocf"]
        print(f"CAGR Momentum:")
        print(f"  FCF:  10yr={fcf_c.get('cagr_10yr')}%  5yr={fcf_c.get('cagr_5yr')}%  3yr={fcf_c.get('cagr_3yr')}%")
        print(f"  OCF:  10yr={ocf_c.get('cagr_10yr')}%  5yr={ocf_c.get('cagr_5yr')}%  3yr={ocf_c.get('cagr_3yr')}%")

    if fcf_per_share and fcf_per_share.get("rows"):
        last_ps = fcf_per_share["rows"][-1]
        ps_cagr = fcf_per_share.get("cagr", {})
        print(f"FCF/Share (latest={last_ps['label']}): ${last_ps['fcf_per_share']}  Strict: ${last_ps['strict_fcf_per_share']}")
        print(f"  FCF/Share CAGR ({len(fcf_per_share['rows']) - (1 if ltm_cf else 0)}yr): {ps_cagr.get('fcf_per_share_cagr_pct')}%")

    # Render pre-built HTML tables
    print("\n  Rendering HTML tables...")
    tables_html = render_tables_html(output)
    tables_path = os.path.join(cache_path, "step7_tables.html")
    with open(tables_path, "w", encoding="utf-8") as f:
        f.write(tables_html)
    print(f"Saved: {tables_path}")


if __name__ == "__main__":
    main()
