"""
Step 0 Data Preparation — TTM计算 + 基础数据汇总
=================================================
输入: cache/{TICKER}/ 下所有数据文件
输出: cache/{TICKER}/step0_data.json — 包含:
  1. LTM 财务数据 (IS + CF, 最近4Q加总)
  2. Latest Quarter BS 快照
  3. 当前估值 (PE, Market Cap)
  4. 分析师共识
  5. 公司基础信息

LLM 读 step0_data.json → 确认数据 → 开始分析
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


def try_load(path):
    try:
        return load_json(path)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def sum_quarters(quarters, field):
    return sum(q.get(field, 0) or 0 for q in quarters)


def safe_div(a, b):
    if not b or b == 0:
        return None
    return a / b


def main():
    if len(sys.argv) < 2:
        print("Usage: python step0_prepare.py <TICKER> [--price XXX.XX]")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    cache = os.path.join(CACHE_DIR, ticker)

    # Parse optional price
    current_price = None
    if "--price" in sys.argv:
        idx = sys.argv.index("--price")
        current_price = float(sys.argv[idx + 1])

    print(f"=== Step 0: Data Preparation for {ticker} ===\n")

    # Load all data files
    is_ann = load_json(os.path.join(cache, "income_statement_annual.json"))
    is_q = load_json(os.path.join(cache, "income_statement_quarterly.json"))
    bs_ann = load_json(os.path.join(cache, "balance_sheet_annual.json"))
    bs_q = load_json(os.path.join(cache, "balance_sheet_quarterly.json"))
    cf_ann = load_json(os.path.join(cache, "cash_flow_annual.json"))
    cf_q = load_json(os.path.join(cache, "cash_flow_quarterly.json"))
    profile = try_load(os.path.join(cache, "profile.json"))
    estimates = try_load(os.path.join(cache, "analyst_estimates.json"))
    prices = try_load(os.path.join(cache, "historical_price_eod.json"))

    # Get price
    if current_price is None and prices:
        current_price = prices[0].get("close") or prices[0].get("adjClose")
    price_date = prices[0].get("date", "unknown")[:10] if prices else "unknown"

    # === Fiscal Year Info ===
    fy_end_date = is_ann[0]["date"][:10] if is_ann else None
    fy_end_month = int(fy_end_date[5:7]) if fy_end_date else None

    # === LTM Income Statement (4Q sum) ===
    ltm_q = is_q[:4] if len(is_q) >= 4 else is_q
    ltm_end = ltm_q[0]["date"][:10] if ltm_q else None
    quarters_available = len(ltm_q)

    is_ltm = {}
    flow_fields = [
        "revenue", "costOfRevenue", "grossProfit",
        "researchAndDevelopmentExpenses", "sellingGeneralAndAdministrativeExpenses",
        "operatingExpenses", "operatingIncome",
        "interestExpense", "totalOtherIncomeExpensesNet",
        "incomeBeforeTax", "incomeTaxExpense", "netIncome",
        "depreciationAndAmortization", "ebitda",
    ]
    for f in flow_fields:
        is_ltm[f] = sum_quarters(ltm_q, f)

    is_ltm["eps"] = sum(q.get("eps", 0) or 0 for q in ltm_q)
    is_ltm["shares"] = ltm_q[0].get("weightedAverageShsOutDil", 0) if ltm_q else 0

    rev = is_ltm["revenue"]
    is_ltm["gm_pct"] = round(safe_div(is_ltm["grossProfit"], rev) * 100, 1) if safe_div(is_ltm["grossProfit"], rev) else None
    is_ltm["om_pct"] = round(safe_div(is_ltm["operatingIncome"], rev) * 100, 1) if safe_div(is_ltm["operatingIncome"], rev) else None
    is_ltm["nm_pct"] = round(safe_div(is_ltm["netIncome"], rev) * 100, 1) if safe_div(is_ltm["netIncome"], rev) else None

    # === LTM Cash Flow (4Q sum) ===
    cf_ltm_q = cf_q[:4] if len(cf_q) >= 4 else cf_q
    cf_ltm = {
        "ocf": sum_quarters(cf_ltm_q, "operatingCashFlow"),
        "capex": sum(abs(q.get("capitalExpenditure", 0) or 0) for q in cf_ltm_q),
        "sbc": sum_quarters(cf_ltm_q, "stockBasedCompensation"),
        "buyback": sum(abs(q.get("commonStockRepurchased", 0) or 0) for q in cf_ltm_q),
        "dividends": sum(abs(q.get("dividendsPaid", 0) or 0) for q in cf_ltm_q),
        "da": sum_quarters(cf_ltm_q, "depreciationAndAmortization"),
    }
    cf_ltm["fcf"] = cf_ltm["ocf"] - cf_ltm["capex"]
    cf_ltm["strict_fcf"] = cf_ltm["fcf"] - cf_ltm["sbc"]
    cf_ltm["ocf_ni_ratio"] = round(safe_div(cf_ltm["ocf"], is_ltm["netIncome"]) or 0, 2)
    cf_ltm["fcf_margin"] = round(safe_div(cf_ltm["fcf"], rev) * 100, 1) if safe_div(cf_ltm["fcf"], rev) else None

    # === Latest Quarter BS (snapshot) ===
    bs_latest = bs_q[0] if bs_q else bs_ann[0] if bs_ann else {}
    bs_snap = {
        "quarter_label": f"{bs_latest.get('period', '')} ({bs_latest.get('date', '')[:10]})",
        "date": bs_latest.get("date", "")[:10],
        "total_assets_B": round((bs_latest.get("totalAssets", 0) or 0) / 1e9, 1),
        "total_liabilities_B": round((bs_latest.get("totalLiabilities", 0) or 0) / 1e9, 1),
        "equity_B": round((bs_latest.get("totalStockholdersEquity", 0) or 0) / 1e9, 1),
        "cash_B": round((bs_latest.get("cashAndShortTermInvestments", 0) or 0) / 1e9, 1),
        "total_debt_B": round((bs_latest.get("totalDebt", 0) or 0) / 1e9, 1),
        "shares_M": round((bs_latest.get("commonStockSharesOutstanding", 0) or
                           is_ltm.get("shares", 0) or 0) / 1e6, 0),
    }
    bs_snap["net_debt_B"] = round(bs_snap["total_debt_B"] - bs_snap["cash_B"], 1)

    # === Current Valuation ===
    ltm_eps = round(is_ltm["eps"], 2)
    shares_for_mcap = bs_snap["shares_M"] * 1e6 if bs_snap["shares_M"] else (is_ltm["shares"] or 0)
    market_cap_B = round(current_price * shares_for_mcap / 1e9, 1) if current_price and shares_for_mcap else None

    valuation = {
        "price": current_price,
        "price_date": price_date,
        "ltm_gaap_eps": ltm_eps,
        "ltm_gaap_pe": round(current_price / ltm_eps, 1) if current_price and ltm_eps and ltm_eps > 0 else None,
        "market_cap_B": market_cap_B,
        "ev_B": round(market_cap_B + bs_snap["net_debt_B"], 1) if market_cap_B else None,
        "fcf_yield_pct": round(cf_ltm["fcf"] / (market_cap_B * 1e9) * 100, 2) if market_cap_B and market_cap_B > 0 else None,
    }

    # === Analyst Consensus ===
    consensus = []
    if estimates:
        for est in estimates[:6]:
            yr = est.get("date", "")[:4]
            consensus.append({
                "fy": f"FY{yr}",
                "date": est.get("date", "")[:10],
                "revenue_avg_B": round((est.get("revenueAvg", 0) or 0) / 1e9, 1),
                "eps_avg": round(est.get("epsAvg", 0) or 0, 2),
                "ebitda_avg_B": round((est.get("ebitdaAvg", 0) or 0) / 1e9, 1),
                "ni_avg_B": round((est.get("netIncomeAvg", 0) or 0) / 1e9, 1),
                "analysts_rev": est.get("numAnalystsRevenue", 0),
                "analysts_eps": est.get("numAnalystsEps", 0),
            })

    # === Consensus for forecast_engine (pre-formatted) ===
    # Align: FY+1E = first FULL fiscal year AFTER the current (incomplete) one
    # Example: AAPL FY2025 ended Sep 2025 (latest annual), FY2026 is current → FY+1E = FY2027
    # Sort oldest-first, skip past + current FY
    latest_annual_fy = int(fy_end_date[:4]) if fy_end_date else 2025
    current_fy = latest_annual_fy + 1  # FY in progress
    consensus_for_forecast = []
    consensus_current_fy = None  # FY+0 (current year, for reference)
    if consensus:
        all_sorted = sorted(consensus, key=lambda x: int(x["fy"][2:]))
        for c in all_sorted:
            fy_num = int(c["fy"][2:])
            if fy_num == current_fy:
                consensus_current_fy = {
                    "fy": c["fy"], "revenue_B": c["revenue_avg_B"],
                    "analysts": c["analysts_rev"], "label": "FY+0 (current)"
                }
            elif fy_num > current_fy:
                consensus_for_forecast.append({
                    "fy": c["fy"],
                    "revenue_B": c["revenue_avg_B"],
                    "analysts": c["analysts_rev"],
                })
        consensus_for_forecast = consensus_for_forecast[:5]

    # === Company Profile ===
    prof = {}
    if profile:
        p = profile[0] if isinstance(profile, list) else profile
        prof = {
            "name": p.get("companyName", ticker),
            "sector": p.get("sector", ""),
            "industry": p.get("industry", ""),
            "description": p.get("description", "")[:500],
            "country": p.get("country", ""),
            "exchange": p.get("exchangeShortName", ""),
            "ipo_date": p.get("ipoDate", ""),
            "employees": p.get("fullTimeEmployees", None),
        }

    # === Assemble ===
    output = {
        "_meta": {
            "ticker": ticker,
            "step": "step0",
            "fiscal_year_end_month": fy_end_month,
            "latest_annual_fy": f"FY{fy_end_date[:4]}" if fy_end_date else None,
            "latest_quarterly": ltm_q[0].get("period", "") if ltm_q else None,
            "ltm_end_date": ltm_end,
            "quarters_in_ltm": quarters_available,
            "data_files_found": {
                "is_annual": len(is_ann),
                "is_quarterly": len(is_q),
                "bs_annual": len(bs_ann),
                "bs_quarterly": len(bs_q),
                "cf_annual": len(cf_ann),
                "cf_quarterly": len(cf_q),
                "has_profile": profile is not None,
                "has_estimates": estimates is not None and len(estimates) > 0,
                "has_prices": prices is not None and len(prices) > 0,
            },
        },
        "is_ltm": {
            "revenue_B": round(is_ltm["revenue"] / 1e9, 1),
            "gross_profit_B": round(is_ltm["grossProfit"] / 1e9, 1),
            "operating_income_B": round(is_ltm["operatingIncome"] / 1e9, 1),
            "net_income_B": round(is_ltm["netIncome"] / 1e9, 1),
            "ebitda_B": round(is_ltm["ebitda"] / 1e9, 1) if is_ltm["ebitda"] else None,
            "eps": ltm_eps,
            "shares_B": round(is_ltm["shares"] / 1e9, 2) if is_ltm["shares"] else None,
            "gm_pct": is_ltm["gm_pct"],
            "om_pct": is_ltm["om_pct"],
            "nm_pct": is_ltm["nm_pct"],
        },
        "cf_ltm": {
            "ocf_B": round(cf_ltm["ocf"] / 1e9, 1),
            "capex_B": round(cf_ltm["capex"] / 1e9, 1),
            "fcf_B": round(cf_ltm["fcf"] / 1e9, 1),
            "sbc_B": round(cf_ltm["sbc"] / 1e9, 1),
            "strict_fcf_B": round(cf_ltm["strict_fcf"] / 1e9, 1),
            "buyback_B": round(cf_ltm["buyback"] / 1e9, 1),
            "dividends_B": round(cf_ltm["dividends"] / 1e9, 1),
            "ocf_ni_ratio": cf_ltm["ocf_ni_ratio"],
            "fcf_margin_pct": cf_ltm["fcf_margin"],
        },
        "bs_latest_q": bs_snap,
        "valuation": valuation,
        "analyst_consensus": consensus,
        "consensus_current_fy": consensus_current_fy,
        "consensus_revenue_B": consensus_for_forecast,
        "profile": prof,
    }

    # Save
    out_path = os.path.join(cache, "step0_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"Saved: {out_path}")

    # Print summary
    print(f"\n{'='*60}")
    print(f"{prof.get('name', ticker)} ({ticker})")
    print(f"{'='*60}")
    print(f"FY End: Month {fy_end_month} | Latest Annual: {output['_meta']['latest_annual_fy']}")
    print(f"Latest Quarter: {output['_meta']['latest_quarterly']} | LTM ending: {ltm_end}")
    print(f"\n--- LTM Income Statement ---")
    print(f"  Revenue:  ${output['is_ltm']['revenue_B']}B")
    print(f"  GP:       ${output['is_ltm']['gross_profit_B']}B (GM {output['is_ltm']['gm_pct']}%)")
    print(f"  OI:       ${output['is_ltm']['operating_income_B']}B (OM {output['is_ltm']['om_pct']}%)")
    print(f"  NI:       ${output['is_ltm']['net_income_B']}B (NM {output['is_ltm']['nm_pct']}%)")
    print(f"  EPS:      ${ltm_eps}")
    print(f"\n--- LTM Cash Flow ---")
    print(f"  OCF:      ${output['cf_ltm']['ocf_B']}B")
    print(f"  CapEx:    ${output['cf_ltm']['capex_B']}B")
    print(f"  FCF:      ${output['cf_ltm']['fcf_B']}B (margin {output['cf_ltm']['fcf_margin_pct']}%)")
    print(f"  SBC:      ${output['cf_ltm']['sbc_B']}B")
    print(f"  Strict:   ${output['cf_ltm']['strict_fcf_B']}B")
    print(f"  OCF/NI:   {output['cf_ltm']['ocf_ni_ratio']}x")
    print(f"\n--- Balance Sheet (Latest Q: {bs_snap['quarter_label']}) ---")
    print(f"  Assets:   ${bs_snap['total_assets_B']}B")
    print(f"  Debt:     ${bs_snap['total_debt_B']}B")
    print(f"  Cash:     ${bs_snap['cash_B']}B")
    print(f"  Net Debt: ${bs_snap['net_debt_B']}B")
    print(f"  Equity:   ${bs_snap['equity_B']}B")
    print(f"\n--- Valuation ---")
    print(f"  Price:    ${valuation['price']} ({valuation['price_date']})")
    print(f"  LTM PE:   {valuation['ltm_gaap_pe']}x")
    print(f"  MCap:     ${valuation['market_cap_B']}B")
    print(f"  FCF Yld:  {valuation['fcf_yield_pct']}%")
    if consensus:
        print(f"\n--- Analyst Consensus ---")
        for c in consensus[:3]:
            print(f"  {c['fy']}: Rev ${c['revenue_avg_B']}B | EPS ${c['eps_avg']} ({c['analysts_eps']} analysts)")


if __name__ == "__main__":
    main()
