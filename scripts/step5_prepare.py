"""
Step 5 Data Preparation — 机械性工作全部由Python完成
=====================================================
输入: cache/{TICKER}/ 下的 IS annual + quarterly JSON
输出: cache/{TICKER}/step5_data.json — 包含:
  1. 10yr IS主表 (20行 × 11列, 含LTM)
  2. Triple CAGR 表
  3. PE 百分位通道
  4. GAAP/Non-GAAP 比率序列
  5. Current Fair Value 三方向计算

LLM 只需要读 step5_data.json → 写趋势解读 + 定性判断
LLM 不需要从原始JSON提取任何数字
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


def cagr(begin, end, years):
    """Calculate CAGR. Returns None if inputs are invalid."""
    if not begin or not end or years <= 0 or begin <= 0 or end <= 0:
        return None
    return (end / begin) ** (1 / years) - 1


def safe_pct(num, denom):
    if not denom or denom == 0:
        return None
    return num / denom * 100


def build_is_table(annual, quarterly, n_years=10):
    """Build the 10yr + LTM income statement table."""

    # Annual data (most recent n_years)
    annual_rows = annual[:n_years]
    annual_rows.reverse()  # oldest first

    # LTM from latest 4 quarters
    ltm_quarters = quarterly[:4]
    if len(ltm_quarters) < 4:
        ltm = None
        ltm_end_date = None
    else:
        ltm_end_date = ltm_quarters[0]["date"]
        ltm = {}
        # Sum flow items
        sum_fields = [
            "revenue", "costOfRevenue", "grossProfit",
            "researchAndDevelopmentExpenses", "sellingGeneralAndAdministrativeExpenses",
            "operatingExpenses", "operatingIncome",
            "interestExpense", "interestIncome",
            "totalOtherIncomeExpensesNet", "incomeBeforeTax",
            "incomeTaxExpense", "netIncome",
            "depreciationAndAmortization", "ebitda",
            "stockBasedCompensation"
        ]
        for field in sum_fields:
            ltm[field] = sum(q.get(field, 0) or 0 for q in ltm_quarters)

        # Shares = latest quarter only (NOT summed)
        ltm["weightedAverageShsOutDil"] = ltm_quarters[0].get("weightedAverageShsOutDil", 0)
        # EPS = sum of quarterly EPS
        ltm["eps"] = sum(q.get("eps", 0) or 0 for q in ltm_quarters)
        # Recalculate margins from LTM values
        rev = ltm["revenue"]
        ltm["grossProfitRatio"] = safe_pct(ltm["grossProfit"], rev)
        ltm["operatingIncomeRatio"] = safe_pct(ltm["operatingIncome"], rev)
        ltm["netIncomeRatio"] = safe_pct(ltm["netIncome"], rev)
        ltm["rdPctRev"] = safe_pct(ltm["researchAndDevelopmentExpenses"], rev)
        ltm["sgaPctRev"] = safe_pct(ltm["sellingGeneralAndAdministrativeExpenses"], rev)
        ltm["sbcPctRev"] = safe_pct(ltm["stockBasedCompensation"], rev)
        ltm["ebitdaMargin"] = safe_pct(ltm["ebitda"], rev)
        if ltm["incomeBeforeTax"] and ltm["incomeBeforeTax"] > 0:
            ltm["effectiveTaxRate"] = safe_pct(ltm["incomeTaxExpense"], ltm["incomeBeforeTax"])
        else:
            ltm["effectiveTaxRate"] = None

    # Build row data for each year
    def extract_year(item):
        rev = item.get("revenue", 0) or 0
        rd = item.get("researchAndDevelopmentExpenses", 0) or 0
        sga = item.get("sellingGeneralAndAdministrativeExpenses", 0) or 0
        sbc = item.get("stockBasedCompensation", 0) or 0
        da = item.get("depreciationAndAmortization", 0) or 0

        return {
            "date": item["date"][:10],
            "fy_label": f"FY{item['date'][:4]}",
            "revenue_B": round(rev / 1e9, 1),
            "cost_of_revenue_B": round((item.get("costOfRevenue", 0) or 0) / 1e9, 1),
            "gross_profit_B": round((item.get("grossProfit", 0) or 0) / 1e9, 1),
            "gm_pct": round(safe_pct(item.get("grossProfit", 0), rev) or 0, 1),
            "rd_B": round(rd / 1e9, 1),
            "rd_pct": round(safe_pct(rd, rev) or 0, 1),
            "sga_B": round(sga / 1e9, 1),
            "sga_pct": round(safe_pct(sga, rev) or 0, 1),
            "total_opex_B": round((item.get("operatingExpenses", 0) or 0) / 1e9, 1),
            "operating_income_B": round((item.get("operatingIncome", 0) or 0) / 1e9, 1),
            "om_pct": round(safe_pct(item.get("operatingIncome", 0), rev) or 0, 1),
            "interest_expense_B": round((item.get("interestExpense", 0) or 0) / 1e9, 1),
            "other_income_B": round((item.get("totalOtherIncomeExpensesNet", 0) or 0) / 1e9, 1),
            "pretax_income_B": round((item.get("incomeBeforeTax", 0) or 0) / 1e9, 1),
            "income_tax_B": round((item.get("incomeTaxExpense", 0) or 0) / 1e9, 1),
            "effective_tax_rate": round(safe_pct(item.get("incomeTaxExpense", 0),
                                                 item.get("incomeBeforeTax", 0)) or 0, 1),
            "net_income_B": round((item.get("netIncome", 0) or 0) / 1e9, 1),
            "nm_pct": round(safe_pct(item.get("netIncome", 0), rev) or 0, 1),
            "eps": round(item.get("eps", 0) or 0, 2),
            "shares_B": round((item.get("weightedAverageShsOutDil", 0) or 0) / 1e9, 2),
            "da_B": round(da / 1e9, 1),
            "sbc_B": round(sbc / 1e9, 1),
            "sbc_pct": round(safe_pct(sbc, rev) or 0, 1),
            "ebitda_B": round((item.get("ebitda", 0) or 0) / 1e9, 1),
            "ebitda_margin": round(safe_pct(item.get("ebitda", 0), rev) or 0, 1),
        }

    table = [extract_year(item) for item in annual_rows]

    # Add LTM column
    if ltm:
        ltm["date"] = ltm_end_date  # inject date for extract_year
        ltm_row = extract_year(ltm)
        ltm_row["fy_label"] = f"LTM {ltm_end_date[:10]}"
        table.append(ltm_row)

    # Add YoY revenue growth
    for i in range(len(table)):
        if i == 0:
            table[i]["rev_yoy_pct"] = None
        else:
            prev_rev = annual_rows[i - 1].get("revenue", 0) if i < len(annual_rows) else None
            curr_rev_raw = ltm["revenue"] if (i == len(table) - 1 and ltm) else annual_rows[i].get("revenue", 0)
            if prev_rev and prev_rev > 0:
                # For LTM, compare vs latest annual
                if i == len(table) - 1 and ltm:
                    prev_rev_raw = annual_rows[-1].get("revenue", 0)
                    table[i]["rev_yoy_pct"] = round((curr_rev_raw / prev_rev_raw - 1) * 100, 1)
                else:
                    prev_rev_raw = annual_rows[i - 1].get("revenue", 0)
                    table[i]["rev_yoy_pct"] = round((curr_rev_raw / prev_rev_raw - 1) * 100, 1)
            else:
                table[i]["rev_yoy_pct"] = None

    return table, ltm_end_date


def build_cagr_table(annual):
    """Calculate triple CAGR (10yr, 5yr, 3yr) for key metrics."""
    metrics = {
        "Revenue": "revenue",
        "Gross Profit": "grossProfit",
        "Operating Income": "operatingIncome",
        "Net Income": "netIncome",
        "EPS": "eps",
    }

    results = {}
    for label, field in metrics.items():
        vals = [(a["date"][:4], a.get(field, 0) or 0) for a in annual[:11]]
        vals.reverse()  # oldest first

        row = {}
        n = len(vals)
        if n >= 11:
            row["cagr_10yr"] = cagr(vals[0][1], vals[10][1], 10)
        if n >= 6:
            row["cagr_5yr"] = cagr(vals[max(0, n - 6)][1], vals[n - 1][1], 5)
        if n >= 4:
            row["cagr_3yr"] = cagr(vals[max(0, n - 4)][1], vals[n - 1][1], 3)

        # Format as percentages
        for k, v in row.items():
            row[k] = round(v * 100, 1) if v is not None else None

        results[label] = row

    return results


def build_pe_channel(annual_metrics, current_price, ltm_eps):
    """Build PE percentile channel from historical data."""
    import statistics

    pe_series = []
    for item in annual_metrics[:12]:
        # Try peRatio first, then derive from earningsYield (PE = 1/EY)
        pe = item.get("peRatio", None)
        if not pe or pe <= 0:
            ey = item.get("earningsYield", None)
            if ey and ey > 0:
                pe = 1.0 / ey
        eps = item.get("netIncomePerShare", None) or item.get("eps", None)
        # If no direct EPS, derive from earningsYield * price approximation
        if not eps or eps <= 0:
            ey = item.get("earningsYield", None)
            if ey and ey > 0 and pe:
                eps = 1.0  # placeholder, we only need PE for percentile
        yr = item.get("date", "")[:4]

        if pe and pe > 0 and eps and eps > 0:
            pe_series.append({"year": yr, "pe": round(pe, 1), "eps": round(eps, 2) if eps != 1.0 else None})

    # Cleaning: remove EPS < 0, YoY change > 80%, 3-sigma outliers
    cleaned = []
    pe_vals = [p["pe"] for p in pe_series]
    if len(pe_vals) >= 3:
        mean_pe = statistics.mean(pe_vals)
        std_pe = statistics.stdev(pe_vals)
        for i, p in enumerate(pe_series):
            # Skip negative EPS (eps may be None for derived entries)
            if p["eps"] is not None and p["eps"] <= 0:
                continue
            # Skip 3-sigma outliers
            if std_pe > 0 and abs(p["pe"] - mean_pe) > 3 * std_pe:
                continue
            # Skip >80% YoY EPS change
            if i > 0 and pe_series[i - 1]["eps"] and pe_series[i - 1]["eps"] > 0 and p["eps"]:
                yoy = abs(p["eps"] / pe_series[i - 1]["eps"] - 1)
                if yoy > 0.8:
                    continue
            cleaned.append(p)
    else:
        cleaned = pe_series

    if not cleaned:
        return None

    pe_vals_clean = sorted([p["pe"] for p in cleaned])
    n = len(pe_vals_clean)

    def percentile(pct):
        k = (n - 1) * pct / 100
        f = math.floor(k)
        c = math.ceil(k)
        if f == c:
            return round(pe_vals_clean[int(k)], 1)
        return round(pe_vals_clean[f] * (c - k) + pe_vals_clean[c] * (k - f), 1)

    channel = {
        "data_points_total": len(pe_series),
        "data_points_cleaned": n,
        "excluded_years": [p["year"] for p in pe_series if p not in cleaned],
        "p10": percentile(10),
        "p25": percentile(25),
        "p50": percentile(50),
        "p75": percentile(75),
        "p90": percentile(90),
    }

    # Current PE
    if ltm_eps and ltm_eps > 0 and current_price:
        channel["current_ttm_pe"] = round(current_price / ltm_eps, 1)
        curr_pe = channel["current_ttm_pe"]
        # Determine percentile position
        below = sum(1 for p in pe_vals_clean if p <= curr_pe)
        channel["current_percentile"] = f"P{round(below / n * 100)}"
    else:
        channel["current_ttm_pe"] = None
        channel["current_percentile"] = None

    # Fair value estimates
    if ltm_eps and ltm_eps > 0:
        channel["fair_value_bear_p25"] = round(channel["p25"] * ltm_eps, 1)
        channel["fair_value_base_p50"] = round(channel["p50"] * ltm_eps, 1)
        channel["fair_value_bull_p75"] = round(channel["p75"] * ltm_eps, 1)
        if current_price:
            channel["vs_base_pct"] = round((current_price / channel["fair_value_base_p50"] - 1) * 100, 1)

    return channel


def build_gng_ratio(annual):
    """Calculate GAAP/Non-GAAP conversion ratio history."""
    # For companies like AAPL, Non-GAAP EPS ≈ GAAP EPS + SBC/share (tax adjusted)
    ratios = []
    for item in annual[:6]:
        eps = item.get("eps", 0) or 0
        sbc = item.get("stockBasedCompensation", 0) or 0
        shares = item.get("weightedAverageShsOutDil", 0) or 0
        ni = item.get("netIncome", 0) or 0

        if eps > 0 and shares > 0 and ni > 0:
            # Non-GAAP EPS = (NI + SBC * (1 - tax_rate)) / shares
            # Approximate tax rate
            pretax = item.get("incomeBeforeTax", 0) or 0
            tax = item.get("incomeTaxExpense", 0) or 0
            tax_rate = tax / pretax if pretax > 0 else 0.21
            nongaap_ni = ni + sbc * (1 - tax_rate)
            nongaap_eps = nongaap_ni / shares
            ratio = eps / nongaap_eps if nongaap_eps > 0 else None
            if ratio:
                ratios.append({
                    "year": item["date"][:4],
                    "gaap_eps": round(eps, 2),
                    "nongaap_eps": round(nongaap_eps, 2),
                    "ratio": round(ratio, 3),
                })

    if ratios:
        median_ratio = sorted([r["ratio"] for r in ratios])[len(ratios) // 2]
    else:
        median_ratio = None

    return {
        "history": ratios,
        "median_ratio": round(median_ratio, 3) if median_ratio else None,
    }


def build_segment_trends(segments_data, n_years=4):
    """Build product/geo segment trends with CAGR."""
    if not segments_data or len(segments_data) < 2:
        return None

    # Group by segment name across years
    latest = segments_data[0]
    oldest_idx = min(n_years - 1, len(segments_data) - 1)
    oldest = segments_data[oldest_idx]

    if not latest.get("data") or not oldest.get("data"):
        return None

    years_diff = latest.get("fiscalYear", 0) - oldest.get("fiscalYear", 0)
    if years_diff <= 0:
        years_diff = 1

    latest_total = sum(v for v in latest["data"].values())
    results = []
    for seg_name, seg_val in latest["data"].items():
        row = {
            "segment": seg_name,
            "revenue_B": round(seg_val / 1e9, 1),
            "pct_of_total": round(seg_val / latest_total * 100, 1) if latest_total > 0 else 0,
        }
        # Find same segment in oldest year
        oldest_val = oldest["data"].get(seg_name, None)
        if oldest_val and oldest_val > 0:
            row["cagr_pct"] = round((cagr(oldest_val, seg_val, years_diff) or 0) * 100, 1)
            row["cagr_years"] = years_diff
        else:
            row["cagr_pct"] = None
            row["cagr_years"] = None
        results.append(row)

    # Sort by revenue descending
    results.sort(key=lambda x: x["revenue_B"], reverse=True)
    return results


def render_tables_html(data):
    """Pre-render all Step 5 tables as HTML fragments. LLM never touches table building."""
    html_parts = []

    # --- Table 5a: Income Statement (10yr + LTM) ---
    is_table = data["is_table"]
    metrics = [
        ("Revenue ($B)", "revenue_B", "num"), ("YoY Growth %", "rev_yoy_pct", "pct"),
        ("Cost of Revenue ($B)", "cost_of_revenue_B", "num"), ("Gross Profit ($B)", "gross_profit_B", "num"),
        ("Gross Margin %", "gm_pct", "pct"), ("R&D ($B)", "rd_B", "num"), ("R&D % of Rev", "rd_pct", "pct"),
        ("SGA ($B)", "sga_B", "num"), ("SGA % of Rev", "sga_pct", "pct"),
        ("Total OpEx ($B)", "total_opex_B", "num"), ("EBIT ($B)", "operating_income_B", "num"),
        ("Operating Margin %", "om_pct", "pct"), ("Interest Expense ($B)", "interest_expense_B", "num"),
        ("Other Inc/(Exp) ($B)", "other_income_B", "num"), ("Pre-Tax Income ($B)", "pretax_income_B", "num"),
        ("Income Tax ($B)", "income_tax_B", "num"), ("Eff. Tax Rate %", "effective_tax_rate", "pct"),
        ("GAAP Net Income ($B)", "net_income_B", "num"), ("Net Margin %", "nm_pct", "pct"),
        ("GAAP EPS (dil)", "eps", "eps"), ("Diluted Shares (B)", "shares_B", "shares"),
        ("D&A ($B)", "da_B", "num"), ("SBC ($B)", "sbc_B", "num"), ("SBC % of Rev", "sbc_pct", "pct"),
        ("EBITDA ($B)", "ebitda_B", "num"), ("EBITDA Margin %", "ebitda_margin", "pct"),
    ]

    headers = [col["fy_label"] for col in is_table]
    html_parts.append('<h3>Table 5a: Income Statement (10-Year + LTM)</h3>')
    html_parts.append('<div class="table-scroll"><table class="fs-table">')
    html_parts.append('<thead><tr><th>Line Item</th>')
    for h in headers:
        html_parts.append(f'<th>{h}</th>')
    html_parts.append('</tr></thead><tbody>')

    for label, key, fmt in metrics:
        is_pct = fmt == "pct"
        html_parts.append(f'<tr><td class="row-label">{label}</td>')
        for col in is_table:
            val = col.get(key)
            if val is None:
                cell = "—"
            elif fmt == "pct":
                cell = f"{val:.1f}%"
            elif fmt == "eps":
                cell = f"${val:.2f}"
            elif fmt == "shares":
                cell = f"{val:.2f}"
            else:
                cell = f"{val:.1f}"
            html_parts.append(f'<td>{cell}</td>')
        html_parts.append('</tr>')

    html_parts.append('</tbody></table></div>')

    # --- Table 5a-2: Triple CAGR ---
    cagr = data.get("cagr_table", {})
    if cagr:
        html_parts.append('<h3>Table 5a-2: Triple CAGR</h3>')
        html_parts.append('<table class="fs-table"><thead><tr><th>Metric</th><th>10-Year</th><th>5-Year</th><th>3-Year</th></tr></thead><tbody>')
        for metric_name, metric_data in cagr.items():
            c10 = metric_data.get("cagr_10yr")
            c5 = metric_data.get("cagr_5yr")
            c3 = metric_data.get("cagr_3yr")
            html_parts.append(f'<tr><td class="row-label">{metric_name}</td>')
            html_parts.append(f'<td>{c10:.1f}%</td>' if c10 is not None else '<td>—</td>')
            html_parts.append(f'<td>{c5:.1f}%</td>' if c5 is not None else '<td>—</td>')
            html_parts.append(f'<td>{c3:.1f}%</td>' if c3 is not None else '<td>—</td>')
            html_parts.append('</tr>')
        html_parts.append('</tbody></table>')

    # --- Table 5a-3/4: Segment Trends ---
    for seg_key, seg_title in [("product_segment_trends", "Product Segment Trends"),
                                ("geo_segment_trends", "Geo Segment Trends")]:
        seg = data.get(seg_key)
        if seg:
            html_parts.append(f'<h3>Table: {seg_title}</h3>')
            html_parts.append('<table class="fs-table"><thead><tr><th>Segment</th><th>Revenue ($B)</th><th>% of Total</th><th>CAGR</th></tr></thead><tbody>')
            for s in seg:
                cagr_str = f"{s['cagr_pct']:.1f}% ({s['cagr_years']}yr)" if s.get("cagr_pct") is not None else "—"
                html_parts.append(f'<tr><td>{s["segment"]}</td><td>{s["revenue_B"]:.1f}</td><td>{s["pct_of_total"]:.1f}%</td><td>{cagr_str}</td></tr>')
            html_parts.append('</tbody></table>')

    # --- Table 5c: PE Channel ---
    pe = data.get("pe_channel")
    if pe:
        html_parts.append('<h3>Table 5c: PE Valuation Channel</h3>')
        html_parts.append('<table class="fs-table"><thead><tr><th>Metric</th><th>Value</th></tr></thead><tbody>')
        pe_rows = [
            ("Data Points (total / cleaned)", f"{pe.get('data_points_total', '—')} / {pe.get('data_points_cleaned', '—')}"),
            ("P10", f"{pe['p10']:.1f}x" if pe.get('p10') else "—"),
            ("P25 (Bear Fair Value)", f"{pe['p25']:.1f}x → ${pe.get('fair_value_bear_p25', '—')}" if pe.get('p25') else "—"),
            ("P50 (Base Fair Value)", f"{pe['p50']:.1f}x → ${pe.get('fair_value_base_p50', '—')}" if pe.get('p50') else "—"),
            ("P75 (Bull Fair Value)", f"{pe['p75']:.1f}x → ${pe.get('fair_value_bull_p75', '—')}" if pe.get('p75') else "—"),
            ("P90", f"{pe['p90']:.1f}x" if pe.get('p90') else "—"),
            ("Current TTM PE", f"{pe['current_ttm_pe']:.1f}x" if pe.get('current_ttm_pe') else "—"),
            ("Current Percentile", pe.get('current_percentile', '—')),
            ("vs Base Fair Value", f"{pe.get('vs_base_pct', '—')}%"),
        ]
        for label, val in pe_rows:
            html_parts.append(f'<tr><td class="row-label">{label}</td><td>{val}</td></tr>')
        html_parts.append('</tbody></table>')

    # --- Table 5c-2: G/NG Ratio ---
    gng = data.get("gng_ratio")
    if gng and gng.get("history"):
        html_parts.append('<h3>Table 5c-2: GAAP / Non-GAAP Conversion Ratio</h3>')
        html_parts.append('<table class="fs-table"><thead><tr><th>Year</th><th>GAAP EPS</th><th>Non-GAAP EPS</th><th>Ratio</th></tr></thead><tbody>')
        for r in gng["history"]:
            html_parts.append(f'<tr><td>{r["year"]}</td><td>${r["gaap_eps"]:.2f}</td><td>${r["nongaap_eps"]:.2f}</td><td>{r["ratio"]:.3f}</td></tr>')
        html_parts.append(f'<tr style="font-weight:bold"><td>Median</td><td colspan="2"></td><td>{gng["median_ratio"]:.3f}</td></tr>')
        html_parts.append('</tbody></table>')

    return '\n'.join(html_parts)


def main():
    if len(sys.argv) < 2:
        print("Usage: python step5_prepare.py <TICKER> [--price XXX.XX]")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    cache_path = os.path.join(CACHE_DIR, ticker)

    # Parse optional price
    current_price = None
    if "--price" in sys.argv:
        idx = sys.argv.index("--price")
        current_price = float(sys.argv[idx + 1])

    # Load data
    print(f"Loading data for {ticker}...")
    annual = load_json(os.path.join(cache_path, "income_statement_annual.json"))
    quarterly = load_json(os.path.join(cache_path, "income_statement_quarterly.json"))

    # SBC is in CF, not IS — merge it in
    try:
        cf_annual = load_json(os.path.join(cache_path, "cash_flow_annual.json"))
        cf_quarterly = load_json(os.path.join(cache_path, "cash_flow_quarterly.json"))
        # Match by date and inject SBC
        cf_ann_map = {item["date"][:10]: item.get("stockBasedCompensation", 0) or 0 for item in cf_annual}
        cf_q_map = {item["date"][:10]: item.get("stockBasedCompensation", 0) or 0 for item in cf_quarterly}
        for item in annual:
            item["stockBasedCompensation"] = cf_ann_map.get(item["date"][:10], 0)
        for item in quarterly:
            item["stockBasedCompensation"] = cf_q_map.get(item["date"][:10], 0)
        print("  SBC injected from cash flow data")
    except FileNotFoundError:
        print("  WARNING: cash_flow files not found, SBC will be 0")

    # Try to load key metrics for PE history
    try:
        key_metrics = load_json(os.path.join(cache_path, "key_metrics_annual.json"))
    except FileNotFoundError:
        key_metrics = []

    # Try to load segments
    try:
        prod_segments = load_json(os.path.join(cache_path, "revenue_product_segments.json"))
    except FileNotFoundError:
        prod_segments = []
    try:
        geo_segments = load_json(os.path.join(cache_path, "revenue_geo_segments.json"))
    except FileNotFoundError:
        geo_segments = []

    # Try to get price from cache
    if current_price is None:
        try:
            prices = load_json(os.path.join(cache_path, "historical_price_eod.json"))
            if prices:
                current_price = prices[0].get("close", None)
                print(f"  Price from cache: ${current_price}")
        except FileNotFoundError:
            pass

    # 1. Build IS table (10yr + LTM)
    print("  Building IS table...")
    is_table, ltm_end_date = build_is_table(annual, quarterly)

    # LTM EPS
    ltm_eps = is_table[-1]["eps"] if is_table and is_table[-1]["fy_label"].startswith("LTM") else None

    # 2. Build CAGR table
    print("  Building CAGR table...")
    cagr_table = build_cagr_table(annual)

    # 3. Build PE channel
    print("  Building PE channel...")
    pe_channel = build_pe_channel(key_metrics, current_price, ltm_eps)

    # 4. Build G/NG ratio
    print("  Building G/NG ratio...")
    gng = build_gng_ratio(annual)

    # 5. Build segment trends
    print("  Building segment trends...")
    product_trends = build_segment_trends(prod_segments)
    geo_trends = build_segment_trends(geo_segments)

    # Assemble output
    output = {
        "_meta": {
            "ticker": ticker,
            "step": "step5",
            "generated": "auto",
            "ltm_end_date": ltm_end_date,
            "current_price": current_price,
            "ltm_eps": ltm_eps,
        },
        "is_table": is_table,
        "cagr_table": cagr_table,
        "pe_channel": pe_channel,
        "gng_ratio": gng,
        "product_segment_trends": product_trends,
        "geo_segment_trends": geo_trends,
    }

    # Save
    out_path = os.path.join(cache_path, "step5_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nSaved: {out_path}")

    # Print summary
    print(f"\n=== Step 5 Data Summary ===")
    print(f"IS Table: {len(is_table)} columns (10yr + LTM)")
    print(f"  Latest Annual: {is_table[-2]['fy_label'] if len(is_table) > 1 else 'N/A'}")
    print(f"  LTM ending: {ltm_end_date}")
    print(f"  LTM Revenue: ${is_table[-1]['revenue_B']}B")
    print(f"  LTM EPS: ${ltm_eps}")
    if current_price and ltm_eps:
        print(f"  Current PE (LTM): {current_price / ltm_eps:.1f}x")
    print(f"CAGR: {len(cagr_table)} metrics × 3 periods")
    if pe_channel:
        print(f"PE Channel: P10={pe_channel['p10']}x P50={pe_channel['p50']}x P90={pe_channel['p90']}x")
        print(f"  Current PE percentile: {pe_channel.get('current_percentile', 'N/A')}")
    if gng:
        print(f"G/NG Ratio: median={gng['median_ratio']} ({len(gng['history'])} years)")
    if product_trends:
        print(f"Product Segments: {len(product_trends)} segments with CAGR")
    if geo_trends:
        print(f"Geo Segments: {len(geo_trends)} regions with CAGR")

    # Render pre-built HTML tables
    print("\n  Rendering HTML tables...")
    tables_html = render_tables_html(output)
    tables_path = os.path.join(cache_path, "step5_tables.html")
    with open(tables_path, "w", encoding="utf-8") as f:
        f.write(tables_html)
    print(f"Saved: {tables_path}")


if __name__ == "__main__":
    main()
