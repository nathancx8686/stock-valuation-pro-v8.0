"""
Step 6 Data Preparation — Balance Sheet
========================================
输入: cache/{TICKER}/ 下的 BS annual + quarterly + IS annual + CF annual JSON
输出: cache/{TICKER}/step6_data.json — 包含:
  A. bs_table       — 10yr annual + Latest Quarter snapshot (point-in-time, NOT TTM)
  B. ratios_table   — 5yr key ratios + Latest Q
  C. dupont_decomposition — 5yr DuPont ROE breakdown
  D. capital_structure_trend — 5yr capital structure with trend direction
  E. working_capital — 5yr CCC (DSO + DIO - DPO)

NOTE: BS is a POINT-IN-TIME statement. Latest column = most recent quarterly snapshot,
      NOT a TTM sum. Never sum BS items across quarters.

LLM reads step6_data.json → writes trend interpretation + qualitative judgment.
LLM does NOT need to extract any numbers from raw JSON.
"""

import json
import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
CACHE_DIR = os.path.join(SKILL_DIR, "cache")


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def safe_div(num, denom):
    """Return num/denom, or None if denom is zero/None."""
    if num is None or denom is None or denom == 0:
        return None
    return num / denom


def safe_round(val, digits=1):
    if val is None:
        return None
    return round(val, digits)


def b(val):
    """Convert raw value to $B, rounded to 1 decimal. None if missing."""
    if val is None:
        return None
    return round(val / 1e9, 1)


def fmt_quarter_label(date_str, period_str, fiscal_year):
    """
    Build a human-readable column label for the latest quarterly snapshot.
    e.g. "Q2'26 (2026-03-28)"
    period_str: "Q1", "Q2", "Q3", "Q4", or "FY"
    fiscal_year: int or str like 2026
    """
    fy_short = str(fiscal_year)[-2:] if fiscal_year else date_str[:4][-2:]
    period = period_str if period_str else "Q?"
    return f"{period}'{fy_short} ({date_str[:10]})"


def get_shares(bs_item, is_map):
    """
    BS has no commonStockSharesOutstanding. Fall back to IS weightedAverageShsOutDil
    matched by date, or the nearest IS entry.
    """
    date_key = bs_item.get("date", "")[:10]
    if date_key in is_map:
        return is_map[date_key].get("weightedAverageShsOutDil", None)
    # Fallback: use fiscal year match
    bs_fy = str(bs_item.get("fiscalYear", ""))
    for k, v in is_map.items():
        if k[:4] == bs_fy[:4]:
            return v.get("weightedAverageShsOutDil", None)
    return None


def extract_bs_row(item, shares, label=None):
    """Extract all needed BS fields from one record. Returns a dict."""
    date = item.get("date", "")[:10]
    fy = item.get("fiscalYear", date[:4])

    cash = item.get("cashAndShortTermInvestments") or (
        (item.get("cashAndCashEquivalents") or 0) + (item.get("shortTermInvestments") or 0)
    )
    receivables = item.get("netReceivables") or item.get("accountsReceivables") or 0
    inventory = item.get("inventory") or 0
    payables = item.get("accountPayables") or item.get("totalPayables") or 0

    total_assets = item.get("totalAssets") or 0
    current_assets = item.get("totalCurrentAssets") or 0
    noncurrent_assets = item.get("totalNonCurrentAssets") or (total_assets - current_assets)

    total_liab = item.get("totalLiabilities") or 0
    current_liab = item.get("totalCurrentLiabilities") or 0
    noncurrent_liab = item.get("totalNonCurrentLiabilities") or (total_liab - current_liab)

    equity = item.get("totalStockholdersEquity") or item.get("totalEquity") or 0

    # Debt
    long_term_debt = item.get("longTermDebt") or 0
    short_term_debt = item.get("shortTermDebt") or 0
    total_debt = item.get("totalDebt") or (long_term_debt + short_term_debt)

    # Net Debt: data already has netDebt field; compute as fallback
    net_debt = item.get("netDebt")
    if net_debt is None:
        net_debt = total_debt - (cash or 0)

    # Intangibles
    goodwill = item.get("goodwill") or 0
    intangibles = item.get("intangibleAssets") or 0
    gwi = item.get("goodwillAndIntangibleAssets") or (goodwill + intangibles)

    return {
        "date": date,
        "fy_label": label if label else f"FY{fy}",
        # Assets
        "total_assets_B": b(total_assets),
        "current_assets_B": b(current_assets),
        "noncurrent_assets_B": b(noncurrent_assets),
        "cash_B": b(cash),
        "receivables_B": b(receivables),
        "inventory_B": b(inventory),
        "ppe_net_B": b(item.get("propertyPlantEquipmentNet")),
        "goodwill_B": b(goodwill),
        "intangibles_B": b(intangibles),
        "gwi_B": b(gwi),
        # Liabilities
        "total_liab_B": b(total_liab),
        "current_liab_B": b(current_liab),
        "noncurrent_liab_B": b(noncurrent_liab),
        "payables_B": b(payables),
        "short_term_debt_B": b(short_term_debt),
        "long_term_debt_B": b(long_term_debt),
        "total_debt_B": b(total_debt),
        "net_debt_B": b(net_debt),
        # Equity
        "equity_B": b(equity),
        "retained_earnings_B": b(item.get("retainedEarnings")),
        # Shares
        "shares_B": safe_round(safe_div(shares, 1e9), 2) if shares else None,
        # Derived
        "book_value_per_share": safe_round(safe_div(equity, shares), 2) if shares and equity else None,
        "net_debt_to_equity_pct": safe_round(safe_div(net_debt, equity) * 100, 1) if equity and equity != 0 else None,
    }


def build_bs_table(annual_bs, quarterly_bs, is_annual, n_years=10):
    """
    Build 10yr annual BS table + latest quarter snapshot column.
    BS is point-in-time — we take each annual record as-is (no summing).
    """
    # Build IS date map for shares lookup
    is_map = {item["date"][:10]: item for item in is_annual}

    # Annual rows: most recent n_years, oldest-first
    annual_rows = annual_bs[:n_years]
    annual_rows_rev = list(reversed(annual_rows))

    table = []
    for item in annual_rows_rev:
        shares = get_shares(item, is_map)
        row = extract_bs_row(item, shares)
        table.append(row)

    # Latest quarter snapshot (first record in quarterly, most recent)
    latest_q = quarterly_bs[0] if quarterly_bs else None
    latest_q_label = None
    latest_q_date = None
    if latest_q:
        latest_q_date = latest_q.get("date", "")[:10]
        period_str = latest_q.get("period", "Q?")
        fiscal_year = latest_q.get("fiscalYear", "")
        latest_q_label = fmt_quarter_label(latest_q_date, period_str, fiscal_year)
        # Shares: try latest IS quarterly for shares
        # Fall back to IS annual for the matching fiscal year
        is_map_q_date = latest_q_date
        shares_q = is_map.get(is_map_q_date, {}).get("weightedAverageShsOutDil", None)
        if not shares_q:
            # Use latest annual IS shares
            shares_q = is_annual[0].get("weightedAverageShsOutDil", None) if is_annual else None
        q_row = extract_bs_row(latest_q, shares_q, label=latest_q_label)
        table.append(q_row)

    return table, latest_q_label, latest_q_date


def build_ratios_table(annual_bs, is_annual, cf_annual, n_years=5):
    """
    Compute key balance sheet ratios for last n_years annual periods + latest quarter row.
    Needs IS for interestExpense / EBIT, CF for D&A (for EBITDA).
    """
    # Build lookup maps by date
    is_map = {item["date"][:10]: item for item in is_annual}
    cf_map = {item["date"][:10]: item for item in cf_annual}
    is_by_fy = {str(item.get("fiscalYear", item["date"][:4])): item for item in is_annual}
    cf_by_fy = {str(item.get("fiscalYear", item["date"][:4])): item for item in cf_annual}

    rows = annual_bs[:n_years]
    rows_rev = list(reversed(rows))

    result = []
    for bs in rows_rev:
        date = bs.get("date", "")[:10]
        fy = str(bs.get("fiscalYear", date[:4]))
        fy_label = f"FY{fy}"

        is_item = is_map.get(date) or is_by_fy.get(fy) or {}
        cf_item = cf_map.get(date) or cf_by_fy.get(fy) or {}

        current_assets = bs.get("totalCurrentAssets") or 0
        current_liab = bs.get("totalCurrentLiabilities") or 0
        cash = bs.get("cashAndShortTermInvestments") or (
            (bs.get("cashAndCashEquivalents") or 0) + (bs.get("shortTermInvestments") or 0)
        )
        receivables = bs.get("netReceivables") or bs.get("accountsReceivables") or 0
        equity = bs.get("totalStockholdersEquity") or bs.get("totalEquity") or 0
        total_assets = bs.get("totalAssets") or 0
        total_debt = bs.get("totalDebt") or (
            (bs.get("longTermDebt") or 0) + (bs.get("shortTermDebt") or 0)
        )
        net_debt = bs.get("netDebt")
        if net_debt is None:
            net_debt = total_debt - cash

        shares = is_item.get("weightedAverageShsOutDil") or 0

        # From IS
        ebit = is_item.get("operatingIncome") or is_item.get("ebit") or 0
        interest_expense = is_item.get("interestExpense") or 0
        revenue = is_item.get("revenue") or 0
        ni = is_item.get("netIncome") or 0

        # D&A from CF
        da = cf_item.get("depreciationAndAmortization") or is_item.get("depreciationAndAmortization") or 0
        ebitda = ebit + da if (ebit or da) else 0

        # Ratios
        current_ratio = safe_round(safe_div(current_assets, current_liab), 1)
        quick_ratio = safe_round(safe_div(cash + receivables, current_liab), 1)
        debt_to_equity = safe_round(safe_div(total_debt, equity), 1) if equity != 0 else None
        net_debt_ebitda = safe_round(safe_div(net_debt, ebitda), 1) if ebitda != 0 else None
        interest_coverage = safe_round(safe_div(ebit, interest_expense), 1) if interest_expense and interest_expense != 0 else None
        equity_ratio = safe_round(safe_div(equity, total_assets) * 100, 1) if total_assets != 0 else None
        bvps = safe_round(safe_div(equity, shares), 2) if shares else None

        result.append({
            "fy_label": fy_label,
            "date": date,
            "current_ratio": current_ratio,
            "quick_ratio": quick_ratio,
            "debt_to_equity": debt_to_equity,
            "net_debt_ebitda": net_debt_ebitda,
            "interest_coverage": interest_coverage,
            "equity_ratio_pct": equity_ratio,
            "book_value_per_share": bvps,
            # Components for reference
            "ebit_B": b(ebit),
            "ebitda_B": b(ebitda),
            "interest_expense_B": b(interest_expense),
        })

    return result


def build_dupont(annual_bs, is_annual, n_years=5):
    """
    DuPont ROE decomposition for last n_years.
    ROE = Net Margin × Asset Turnover × Equity Multiplier
    Uses average assets/equity (prior year + current year).
    """
    is_map = {item["date"][:10]: item for item in is_annual}
    is_by_fy = {str(item.get("fiscalYear", item["date"][:4])): item for item in is_annual}

    # Need n_years + 1 rows for averages
    rows = annual_bs[:n_years + 1]
    rows_rev = list(reversed(rows))  # oldest first

    result = []
    for i in range(1, len(rows_rev)):
        curr = rows_rev[i]
        prev = rows_rev[i - 1]

        date = curr.get("date", "")[:10]
        fy = str(curr.get("fiscalYear", date[:4]))
        fy_label = f"FY{fy}"

        is_item = is_map.get(date) or is_by_fy.get(fy) or {}

        revenue = is_item.get("revenue") or 0
        ni = is_item.get("netIncome") or 0

        curr_assets = curr.get("totalAssets") or 0
        prev_assets = prev.get("totalAssets") or 0
        avg_assets = (curr_assets + prev_assets) / 2 if (curr_assets and prev_assets) else curr_assets

        curr_equity = curr.get("totalStockholdersEquity") or curr.get("totalEquity") or 0
        prev_equity = prev.get("totalStockholdersEquity") or prev.get("totalEquity") or 0
        avg_equity = (curr_equity + prev_equity) / 2 if (curr_equity and prev_equity) else curr_equity

        net_margin = safe_div(ni, revenue) if revenue else None
        asset_turnover = safe_div(revenue, avg_assets) if avg_assets else None
        equity_multiplier = safe_div(avg_assets, avg_equity) if avg_equity and avg_equity != 0 else None

        roe = None
        if net_margin is not None and asset_turnover is not None and equity_multiplier is not None:
            roe = net_margin * asset_turnover * equity_multiplier

        result.append({
            "fy_label": fy_label,
            "date": date,
            "roe_pct": safe_round(roe * 100, 1) if roe is not None else None,
            "net_margin_pct": safe_round(net_margin * 100, 1) if net_margin is not None else None,
            "asset_turnover": safe_round(asset_turnover, 2) if asset_turnover is not None else None,
            "equity_multiplier": safe_round(equity_multiplier, 2) if equity_multiplier is not None else None,
            # Components for reference
            "ni_B": b(ni),
            "revenue_B": b(revenue),
            "avg_assets_B": b(avg_assets),
            "avg_equity_B": b(avg_equity),
        })

    return result


def build_capital_structure(annual_bs, is_annual, cf_annual, n_years=5):
    """
    Capital structure trend for last n_years.
    Cash, Debt, Net Debt, Equity, Net Debt/Equity.
    Derives trend direction from first vs last year.
    """
    is_map = {item["date"][:10]: item for item in is_annual}
    is_by_fy = {str(item.get("fiscalYear", item["date"][:4])): item for item in is_annual}
    cf_map = {item["date"][:10]: item for item in cf_annual}
    cf_by_fy = {str(item.get("fiscalYear", item["date"][:4])): item for item in cf_annual}

    rows = annual_bs[:n_years]
    rows_rev = list(reversed(rows))

    series = []
    for bs in rows_rev:
        date = bs.get("date", "")[:10]
        fy = str(bs.get("fiscalYear", date[:4]))
        fy_label = f"FY{fy}"

        cash = bs.get("cashAndShortTermInvestments") or (
            (bs.get("cashAndCashEquivalents") or 0) + (bs.get("shortTermInvestments") or 0)
        )
        total_debt = bs.get("totalDebt") or (
            (bs.get("longTermDebt") or 0) + (bs.get("shortTermDebt") or 0)
        )
        net_debt = bs.get("netDebt")
        if net_debt is None:
            net_debt = total_debt - (cash or 0)
        equity = bs.get("totalStockholdersEquity") or bs.get("totalEquity") or 0

        net_debt_equity = safe_round(safe_div(net_debt, equity), 2) if equity and equity != 0 else None

        series.append({
            "fy_label": fy_label,
            "date": date,
            "cash_B": b(cash),
            "total_debt_B": b(total_debt),
            "net_debt_B": b(net_debt),
            "equity_B": b(equity),
            "net_debt_to_equity": net_debt_equity,
        })

    # Trend direction: compare net_debt of first vs last valid entry
    trend = "unknown"
    valid_nd = [s["net_debt_B"] for s in series if s["net_debt_B"] is not None]
    if len(valid_nd) >= 2:
        change = valid_nd[-1] - valid_nd[0]
        if change < -5:
            trend = "deleveraging"
        elif change > 5:
            trend = "leveraging"
        else:
            trend = "stable"

    return {
        "series": series,
        "trend_direction": trend,
        "note": "Net Debt change: first year vs last year (>$5B threshold)",
    }


def build_working_capital(annual_bs, is_annual, cf_annual, n_years=5):
    """
    Working capital efficiency: DSO, DIO, DPO, CCC for last n_years.
    DSO = Receivables / (Revenue/365)
    DIO = Inventory / (COGS/365)
    DPO = Payables / (COGS/365)
    CCC = DSO + DIO - DPO
    """
    is_map = {item["date"][:10]: item for item in is_annual}
    is_by_fy = {str(item.get("fiscalYear", item["date"][:4])): item for item in is_annual}

    rows = annual_bs[:n_years]
    rows_rev = list(reversed(rows))

    result = []
    for bs in rows_rev:
        date = bs.get("date", "")[:10]
        fy = str(bs.get("fiscalYear", date[:4]))
        fy_label = f"FY{fy}"

        is_item = is_map.get(date) or is_by_fy.get(fy) or {}

        revenue = is_item.get("revenue") or 0
        cogs = is_item.get("costOfRevenue") or 0

        receivables = bs.get("netReceivables") or bs.get("accountsReceivables") or 0
        inventory = bs.get("inventory") or 0
        payables = bs.get("accountPayables") or bs.get("totalPayables") or 0

        # DSO
        dso = safe_round(safe_div(receivables, safe_div(revenue, 365)), 1) if revenue else None
        # DIO
        dio = safe_round(safe_div(inventory, safe_div(cogs, 365)), 1) if cogs else None
        # DPO
        dpo = safe_round(safe_div(payables, safe_div(cogs, 365)), 1) if cogs else None
        # CCC
        if dso is not None and dio is not None and dpo is not None:
            ccc = safe_round(dso + dio - dpo, 1)
        else:
            ccc = None

        result.append({
            "fy_label": fy_label,
            "date": date,
            "dso_days": dso,
            "dio_days": dio,
            "dpo_days": dpo,
            "ccc_days": ccc,
            # Components for reference
            "receivables_B": b(receivables),
            "inventory_B": b(inventory),
            "payables_B": b(payables),
            "revenue_B": b(revenue),
            "cogs_B": b(cogs),
        })

    return result


def render_tables_html(data):
    """Pre-render all Step 6 tables as HTML fragments."""
    html_parts = []

    # --- BS Table ---
    bs_table = data["bs_table"]
    headers = [col["fy_label"] for col in bs_table]
    metrics = [
        ("Total Assets ($B)", "total_assets_B"), ("Current Assets ($B)", "current_assets_B"),
        ("Cash & ST Inv ($B)", "cash_B"), ("Receivables ($B)", "receivables_B"),
        ("Inventory ($B)", "inventory_B"), ("Non-Current Assets ($B)", "noncurrent_assets_B"),
        ("PP&E Net ($B)", "ppe_net_B"), ("Goodwill ($B)", "goodwill_B"),
        ("Intangibles ($B)", "intangibles_B"), ("GW+Intangibles ($B)", "gwi_B"),
        ("Total Liabilities ($B)", "total_liab_B"), ("Current Liabilities ($B)", "current_liab_B"),
        ("Non-Current Liabilities ($B)", "noncurrent_liab_B"), ("Payables ($B)", "payables_B"),
        ("Short-Term Debt ($B)", "short_term_debt_B"), ("Long-Term Debt ($B)", "long_term_debt_B"),
        ("Total Debt ($B)", "total_debt_B"), ("Net Debt ($B)", "net_debt_B"),
        ("Stockholders' Equity ($B)", "equity_B"), ("Retained Earnings ($B)", "retained_earnings_B"),
        ("Shares (B)", "shares_B"), ("Book Value / Share", "book_value_per_share"),
        ("Net Debt / Equity %", "net_debt_to_equity_pct"),
    ]

    html_parts.append('<h3>Table 6a: Balance Sheet (10-Year + Latest Quarter)</h3>')
    html_parts.append('<div class="table-scroll"><table class="fs-table"><thead><tr><th>Line Item</th>')
    for h in headers:
        html_parts.append(f'<th>{h}</th>')
    html_parts.append('</tr></thead><tbody>')
    for label, key in metrics:
        html_parts.append(f'<tr><td class="row-label">{label}</td>')
        for col in bs_table:
            val = col.get(key)
            if val is None:
                cell = "—"
            elif "pct" in key:
                cell = f"{val:.1f}%"
            elif key == "book_value_per_share":
                cell = f"${val:.2f}"
            elif key == "shares_B":
                cell = f"{val:.2f}"
            else:
                cell = f"{val:.1f}"
            html_parts.append(f'<td>{cell}</td>')
        html_parts.append('</tr>')
    html_parts.append('</tbody></table></div>')

    # --- Ratios Table ---
    ratios = data.get("ratios_table", [])
    if ratios:
        html_parts.append('<h3>Table 6b: Key Ratios (5-Year)</h3>')
        ratio_metrics = [
            ("Current Ratio", "current_ratio", "x"), ("Quick Ratio", "quick_ratio", "x"),
            ("Debt / Equity", "debt_to_equity", "x"), ("Net Debt / EBITDA", "net_debt_ebitda", "x"),
            ("Interest Coverage", "interest_coverage", "x"), ("Equity Ratio %", "equity_ratio_pct", "%"),
            ("Book Value / Share", "book_value_per_share", "$"),
        ]
        html_parts.append('<table class="fs-table"><thead><tr><th>Metric</th>')
        for r in ratios:
            html_parts.append(f'<th>{r["fy_label"]}</th>')
        html_parts.append('</tr></thead><tbody>')
        for label, key, suffix in ratio_metrics:
            html_parts.append(f'<tr><td class="row-label">{label}</td>')
            for r in ratios:
                val = r.get(key)
                if val is None:
                    cell = "—"
                elif suffix == "$":
                    cell = f"${val:.2f}"
                elif suffix == "%":
                    cell = f"{val:.1f}%"
                else:
                    cell = f"{val:.1f}x"
                html_parts.append(f'<td>{cell}</td>')
            html_parts.append('</tr>')
        html_parts.append('</tbody></table>')

    # --- DuPont ---
    dupont = data.get("dupont_decomposition", [])
    if dupont:
        html_parts.append('<h3>Table 6c: DuPont ROE Decomposition</h3>')
        dp_metrics = [
            ("ROE %", "roe_pct", "%"), ("Net Margin %", "net_margin_pct", "%"),
            ("Asset Turnover", "asset_turnover", "x"), ("Equity Multiplier", "equity_multiplier", "x"),
        ]
        html_parts.append('<table class="fs-table"><thead><tr><th>Component</th>')
        for d in dupont:
            html_parts.append(f'<th>{d["fy_label"]}</th>')
        html_parts.append('</tr></thead><tbody>')
        for label, key, suffix in dp_metrics:
            html_parts.append(f'<tr><td class="row-label">{label}</td>')
            for d in dupont:
                val = d.get(key)
                if val is None:
                    cell = "—"
                elif suffix == "%":
                    cell = f"{val:.1f}%"
                else:
                    cell = f"{val:.2f}x"
                html_parts.append(f'<td>{cell}</td>')
            html_parts.append('</tr>')
        html_parts.append('</tbody></table>')

    # --- Capital Structure ---
    cap = data.get("capital_structure_trend", {})
    if cap.get("series"):
        html_parts.append(f'<h3>Table 6d: Capital Structure Trend (Direction: {cap.get("trend_direction", "—")})</h3>')
        cs_metrics = [
            ("Cash ($B)", "cash_B"), ("Total Debt ($B)", "total_debt_B"),
            ("Net Debt ($B)", "net_debt_B"), ("Equity ($B)", "equity_B"),
            ("Net Debt / Equity", "net_debt_to_equity"),
        ]
        html_parts.append('<table class="fs-table"><thead><tr><th>Metric</th>')
        for s in cap["series"]:
            html_parts.append(f'<th>{s["fy_label"]}</th>')
        html_parts.append('</tr></thead><tbody>')
        for label, key in cs_metrics:
            html_parts.append(f'<tr><td class="row-label">{label}</td>')
            for s in cap["series"]:
                val = s.get(key)
                if val is None:
                    cell = "—"
                elif key == "net_debt_to_equity":
                    cell = f"{val:.2f}x"
                else:
                    cell = f"{val:.1f}"
                html_parts.append(f'<td>{cell}</td>')
            html_parts.append('</tr>')
        html_parts.append('</tbody></table>')

    # --- Working Capital ---
    wc = data.get("working_capital", [])
    if wc:
        html_parts.append('<h3>Table 6e: Working Capital Efficiency</h3>')
        wc_metrics = [
            ("DSO (days)", "dso_days"), ("DIO (days)", "dio_days"),
            ("DPO (days)", "dpo_days"), ("CCC (days)", "ccc_days"),
        ]
        html_parts.append('<table class="fs-table"><thead><tr><th>Metric</th>')
        for w in wc:
            html_parts.append(f'<th>{w["fy_label"]}</th>')
        html_parts.append('</tr></thead><tbody>')
        for label, key in wc_metrics:
            html_parts.append(f'<tr><td class="row-label">{label}</td>')
            for w in wc:
                val = w.get(key)
                cell = f"{val:.1f}" if val is not None else "—"
                html_parts.append(f'<td>{cell}</td>')
            html_parts.append('</tr>')
        html_parts.append('</tbody></table>')

    return '\n'.join(html_parts)


def main():
    if len(sys.argv) < 2:
        print("Usage: python step6_prepare.py <TICKER>")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    cache_path = os.path.join(CACHE_DIR, ticker)

    # ── Load data ──────────────────────────────────────────────────────────────
    print(f"Loading data for {ticker}...")

    bs_annual = load_json(os.path.join(cache_path, "balance_sheet_annual.json"))
    bs_quarterly = load_json(os.path.join(cache_path, "balance_sheet_quarterly.json"))
    is_annual = load_json(os.path.join(cache_path, "income_statement_annual.json"))

    try:
        cf_annual = load_json(os.path.join(cache_path, "cash_flow_annual.json"))
        print("  CF annual loaded (for D&A / EBITDA)")
    except FileNotFoundError:
        cf_annual = []
        print("  WARNING: cash_flow_annual.json not found — D&A / EBITDA will be 0")

    # ── A. BS Table ────────────────────────────────────────────────────────────
    print("  Building BS table (10yr annual + latest Q snapshot)...")
    bs_table, latest_q_label, latest_q_date = build_bs_table(bs_annual, bs_quarterly, is_annual)

    # ── B. Ratios Table ────────────────────────────────────────────────────────
    print("  Building ratios table (5yr + latest Q)...")
    ratios_table = build_ratios_table(bs_annual, is_annual, cf_annual, n_years=5)

    # ── C. DuPont ──────────────────────────────────────────────────────────────
    print("  Building DuPont decomposition (5yr)...")
    dupont = build_dupont(bs_annual, is_annual, n_years=5)

    # ── D. Capital Structure Trend ─────────────────────────────────────────────
    print("  Building capital structure trend (5yr)...")
    cap_structure = build_capital_structure(bs_annual, is_annual, cf_annual, n_years=5)

    # ── E. Working Capital ─────────────────────────────────────────────────────
    print("  Building working capital / CCC (5yr)...")
    working_capital = build_working_capital(bs_annual, is_annual, cf_annual, n_years=5)

    # ── Assemble output ────────────────────────────────────────────────────────
    output = {
        "_meta": {
            "ticker": ticker,
            "step": "step6",
            "generated": "auto",
            "latest_annual_date": bs_annual[0]["date"][:10] if bs_annual else None,
            "latest_quarter_date": latest_q_date,
            "latest_quarter_label": latest_q_label,
            "note_bs_is_point_in_time": (
                "BS is a snapshot statement. Latest column = most recent quarter "
                "end date. Do NOT sum or average BS columns to create TTM."
            ),
        },
        "bs_table": bs_table,
        "ratios_table": ratios_table,
        "dupont_decomposition": dupont,
        "capital_structure_trend": cap_structure,
        "working_capital": working_capital,
    }

    # ── Save ───────────────────────────────────────────────────────────────────
    out_path = os.path.join(cache_path, "step6_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nSaved: {out_path}")

    # ── Summary ────────────────────────────────────────────────────────────────
    print(f"\n=== Step 6 Data Summary ===")
    print(f"BS Table: {len(bs_table)} columns ({len(bs_table) - 1}yr annual + latest Q snapshot)")
    if bs_table:
        latest = bs_table[-1]
        annual_last = bs_table[-2] if len(bs_table) > 1 else None
        print(f"  Latest Snapshot : {latest['fy_label']}")
        print(f"    Total Assets  : ${latest['total_assets_B']}B")
        print(f"    Total Debt    : ${latest['total_debt_B']}B")
        print(f"    Net Debt      : ${latest['net_debt_B']}B")
        print(f"    Equity        : ${latest['equity_B']}B")
        if latest['book_value_per_share']:
            print(f"    BVPS          : ${latest['book_value_per_share']}")
    if annual_last:
        print(f"  Latest Annual   : {annual_last['fy_label']} ({annual_last['date']})")
    print(f"Ratios Table    : {len(ratios_table)} years")
    if ratios_table:
        r = ratios_table[-1]
        print(f"  {r['fy_label']}: Current Ratio={r['current_ratio']}x  "
              f"D/E={r['debt_to_equity']}x  "
              f"Net Debt/EBITDA={r['net_debt_ebitda']}x  "
              f"Int. Coverage={r['interest_coverage']}x")
    print(f"DuPont          : {len(dupont)} years")
    if dupont:
        d = dupont[-1]
        print(f"  {d['fy_label']}: ROE={d['roe_pct']}%  "
              f"NM={d['net_margin_pct']}%  "
              f"AT={d['asset_turnover']}x  "
              f"EM={d['equity_multiplier']}x")
    print(f"Capital Structure: {len(cap_structure['series'])} years  "
          f"Trend={cap_structure['trend_direction']}")
    print(f"Working Capital : {len(working_capital)} years")
    if working_capital:
        w = working_capital[-1]
        print(f"  {w['fy_label']}: DSO={w['dso_days']}d  "
              f"DIO={w['dio_days']}d  "
              f"DPO={w['dpo_days']}d  "
              f"CCC={w['ccc_days']}d")

    # Render pre-built HTML tables
    print("\n  Rendering HTML tables...")
    tables_html = render_tables_html(output)
    tables_path = os.path.join(cache_path, "step6_tables.html")
    with open(tables_path, "w", encoding="utf-8") as f:
        f.write(tables_html)
    print(f"Saved: {tables_path}")


if __name__ == "__main__":
    main()
