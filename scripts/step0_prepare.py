"""
Step 0 Data Preparation — TTM计算 + 基础数据汇总 + 公司类型检测
================================================================
v11.0: 新增 auto_detect_company_type() — 在 Step 0 就确定公司类型
       输出 company_type + 所需额外数据清单到 step0_data.json

输入: cache/{TICKER}/ 下所有数据文件
输出: cache/{TICKER}/step0_data.json — 包含:
  1. LTM 财务数据 (IS + CF, 最近4Q加总)
  2. Latest Quarter BS 快照
  3. 当前估值 (PE, Market Cap)
  4. 分析师共识
  5. 公司基础信息
  6. company_type (auto-detected) + extra_data_requirements

LLM 读 step0_data.json → 确认数据 → 开始分析
"""

import json
import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
CACHE_DIR = os.path.join(SKILL_DIR, "cache")
CONFIG_DIR = os.path.join(SKILL_DIR, "config")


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


def cagr(old_val, new_val, years):
    """Calculate CAGR. Returns None if inputs invalid."""
    if not old_val or old_val <= 0 or not new_val or new_val <= 0 or years <= 0:
        return None
    return (new_val / old_val) ** (1 / years) - 1


# ============================================================
# Company Type Auto-Detection
# ============================================================

# Extra data files each type may need beyond standard IS/BS/CF
TYPE_EXTRA_DATA = {
    "reit": [
        {"file": "ffo_affo.json", "desc": "FFO/AFFO history (from earnings or supplements)"},
        {"file": "occupancy_data.json", "desc": "Occupancy rates, WALT, lease spreads"},
    ],
    "bank": [
        {"file": "bank_metrics.json", "desc": "NIM, NPL, CET1, efficiency ratio history"},
        {"file": "loan_book.json", "desc": "Loan composition, deposit mix"},
    ],
    "insurance_financial": [
        {"file": "insurance_metrics.json", "desc": "Combined ratio, float size, reserve development"},
    ],
    "utility": [
        {"file": "rate_base_data.json", "desc": "Rate base, allowed ROE, capex plan"},
        {"file": "generation_mix.json", "desc": "Generation by fuel type, renewable %"},
    ],
    "biotech_prerevenue": [
        {"file": "pipeline_data.json", "desc": "Clinical pipeline: asset, phase, indication, probability"},
    ],
    "pharma": [
        {"file": "patent_cliff.json", "desc": "Top drugs revenue + patent expiry dates"},
        {"file": "pipeline_data.json", "desc": "Phase 2/3 pipeline assets"},
    ],
    "conglomerate": [
        {"file": "segment_financials.json", "desc": "Per-segment revenue + EBITDA + margin"},
    ],
}


def auto_detect_company_type(profile, is_ltm, cf_ltm, is_ann, bs_latest):
    """
    Detect company type from profile + financials.
    Returns: {"type_id": str, "type_int": int, "label": str, "confidence": str, "reasons": [...]}

    Priority order (most specific → most general):
    1. REIT (industry keyword)
    2. Bank (industry keyword)
    3. Insurance (industry keyword)
    4. Utility (sector)
    5. Biotech pre-revenue (industry + revenue < $100M + net_income < 0)
    6. Pre-profit (net_income < 0 + high growth)
    7. Pharma (industry + profitable + high R&D)
    8. Conglomerate (multi-segment)
    9. Asset-light platform (high margins + low capex)
    10. Cyclical (sector + earnings volatility)
    11. Consumer stable (sector + stable margins)
    12. Tech growth (default for tech with growth)
    13. Fallback
    """
    sector = (profile.get("sector", "") or "").lower()
    industry = (profile.get("industry", "") or "").lower()
    reasons = []

    # --- Extract key metrics ---
    rev = is_ltm.get("revenue", 0) or 0
    ni = is_ltm.get("netIncome", 0) or 0
    gm_pct = is_ltm.get("gm_pct") or 0
    om_pct = is_ltm.get("om_pct") or 0
    rd = is_ltm.get("researchAndDevelopmentExpenses", 0) or 0
    rd_pct = round(safe_div(rd, rev) * 100, 1) if safe_div(rd, rev) else 0

    ocf = cf_ltm.get("ocf", 0) or 0
    capex = cf_ltm.get("capex", 0) or 0
    fcf = cf_ltm.get("fcf", 0) or 0
    ocf_ni = cf_ltm.get("ocf_ni_ratio", 0) or 0
    fcf_margin = cf_ltm.get("fcf_margin") or 0
    capex_intensity = round(safe_div(capex, rev) * 100, 1) if safe_div(capex, rev) else 0

    # Dividend yield (approximate from CF)
    dividends = cf_ltm.get("dividends", 0) or 0
    shares = is_ltm.get("shares", 0) or 0

    # Revenue CAGR 3yr (from annual data)
    rev_cagr_3yr = None
    if is_ann and len(is_ann) >= 4:
        rev_now = is_ann[0].get("revenue", 0) or 0
        rev_3yr = is_ann[3].get("revenue", 0) or 0
        rev_cagr_3yr = cagr(rev_3yr, rev_now, 3)

    # Earnings volatility: OM range over 5yr
    om_range_5yr = None
    if is_ann and len(is_ann) >= 5:
        oms = []
        for yr in is_ann[:5]:
            yr_rev = yr.get("revenue", 0) or 0
            yr_oi = yr.get("operatingIncome", 0) or 0
            if yr_rev > 0:
                oms.append(yr_oi / yr_rev * 100)
        if len(oms) >= 3:
            om_range_5yr = max(oms) - min(oms)

    # Equity from BS
    equity = (bs_latest.get("totalStockholdersEquity", 0) or 0) if bs_latest else 0

    # --- Detection logic (priority order) ---

    # 1. REIT
    if "reit" in industry or "real estate investment" in industry:
        reasons.append(f"industry='{industry}' contains REIT")
        return _result("reit", 5, reasons, "HIGH")

    # 2. Bank
    if any(kw in industry for kw in ["bank", "banking"]):
        reasons.append(f"industry='{industry}' contains Bank")
        return _result("bank", 7, reasons, "HIGH")

    # 3. Insurance / Specialty Financial
    if any(kw in industry for kw in ["insurance", "reinsurance"]):
        reasons.append(f"industry='{industry}' contains Insurance")
        return _result("insurance_financial", 6, reasons, "HIGH")
    if sector == "financial services" and ocf_ni > 1.5:
        reasons.append(f"sector=Financial Services, OCF/NI={ocf_ni:.1f}x (>1.5, float-driven)")
        return _result("insurance_financial", 6, reasons, "MEDIUM")

    # 4. Utility
    if sector == "utilities" or "utility" in industry or "electric" in industry:
        reasons.append(f"sector='{sector}', industry='{industry}'")
        return _result("utility", 10, reasons, "HIGH")

    # 5. Biotech pre-revenue
    if any(kw in industry for kw in ["biotech", "biotechnology"]):
        if rev < 100_000_000 or (ni < 0 and rd_pct > 80):
            reasons.append(f"industry=biotech, rev=${rev/1e6:.0f}M, R&D/Rev={rd_pct}%")
            return _result("biotech_prerevenue", 9, reasons, "HIGH")

    # 6. Pre-profit (any sector, unprofitable + high growth)
    if ni < 0 or om_pct < 0:
        if rev_cagr_3yr and rev_cagr_3yr > 0.25:
            reasons.append(f"NI<0 or OM<0 ({om_pct}%), rev CAGR 3yr={rev_cagr_3yr*100:.0f}% (>25%)")
            return _result("pre_profit", 4, reasons, "HIGH")
        elif rev_cagr_3yr and rev_cagr_3yr > 0.10:
            reasons.append(f"NI<0 or OM<0, moderate growth ({rev_cagr_3yr*100:.0f}%)")
            return _result("pre_profit", 4, reasons, "MEDIUM")

    # 7. Pharma (profitable)
    if any(kw in industry for kw in ["pharma", "drug", "pharmaceutical"]):
        if ni > 0 and rd_pct > 10:
            reasons.append(f"industry=pharma, profitable, R&D/Rev={rd_pct}%")
            return _result("pharma", 8, reasons, "HIGH")

    # 8. Conglomerate — check segment data
    seg_file = None  # caller will check cache for segmented_financials
    if any(kw in industry for kw in ["conglomerate", "diversified", "industrial conglomerate"]):
        reasons.append(f"industry='{industry}' suggests conglomerate")
        return _result("conglomerate", 12, reasons, "MEDIUM")

    # 9. Asset-light platform (high GM + high OM + low capex)
    if gm_pct > 60 and om_pct > 30 and capex_intensity < 5:
        reasons.append(f"GM={gm_pct}%>60, OM={om_pct}%>30, CapEx/Rev={capex_intensity}%<5 → asset-light")
        return _result("asset_light_platform", 11, reasons, "HIGH")

    # 10. Cyclical (industrials/materials/energy + earnings volatility)
    if sector in ("industrials", "basic materials", "energy"):
        if om_range_5yr and om_range_5yr > 10:
            reasons.append(f"sector='{sector}', OM range 5yr={om_range_5yr:.0f}pp>10")
            return _result("cyclical", 3, reasons, "HIGH")
        reasons.append(f"sector='{sector}' (cyclical sector, OM range={om_range_5yr or 'N/A'}pp)")
        return _result("cyclical", 3, reasons, "MEDIUM")

    # 11. Consumer stable
    if sector in ("consumer defensive", "consumer cyclical", "consumer staples"):
        if rev_cagr_3yr is not None and rev_cagr_3yr < 0.15:
            reasons.append(f"sector='{sector}', rev CAGR 3yr={rev_cagr_3yr*100:.0f}%<15%")
            return _result("consumer_stable", 2, reasons, "HIGH")
        reasons.append(f"sector='{sector}', growth={rev_cagr_3yr*100:.0f}% (higher than typical stable)")
        return _result("consumer_stable", 2, reasons, "MEDIUM")

    # 12. Tech growth (default for technology sector)
    if sector == "technology":
        if rev_cagr_3yr and rev_cagr_3yr > 0.15 and gm_pct > 50:
            reasons.append(f"sector=Technology, rev CAGR 3yr={rev_cagr_3yr*100:.0f}%, GM={gm_pct}%")
            return _result("tech_growth", 1, reasons, "HIGH")
        reasons.append(f"sector=Technology (default)")
        return _result("tech_growth", 1, reasons, "MEDIUM")

    # 13. Financial services catch-all
    if sector == "financial services":
        reasons.append(f"sector=Financial Services, unclassified sub-type")
        return _result("insurance_financial", 6, reasons, "LOW")

    # 14. Fallback — use financial profile to guess
    if gm_pct > 50 and rev_cagr_3yr and rev_cagr_3yr > 0.15:
        reasons.append(f"High GM ({gm_pct}%) + high growth ({rev_cagr_3yr*100:.0f}%) → tech_growth fallback")
        return _result("tech_growth", 1, reasons, "LOW")

    reasons.append(f"No strong match. sector='{sector}', industry='{industry}'")
    return _result("fallback", 0, reasons, "LOW")


def _result(type_id, type_int, reasons, confidence):
    """Build detection result dict."""
    # Load label from routing config
    routing = try_load(os.path.join(CONFIG_DIR, "valuation_routing.json"))
    label = type_id
    if routing and type_id in routing.get("types", {}):
        label = routing["types"][type_id].get("label", type_id)
    elif type_id == "fallback" and routing:
        label = "Fallback (通用)"
    return {
        "type_id": type_id,
        "type_int": type_int,
        "label": label,
        "confidence": confidence,
        "reasons": reasons,
    }


def check_extra_data(cache_dir, type_id):
    """
    Check what extra data files this type needs and which are present.
    Returns: {"required": [...], "present": [...], "missing": [...]}
    """
    required = TYPE_EXTRA_DATA.get(type_id, [])
    present = []
    missing = []
    for item in required:
        path = os.path.join(cache_dir, item["file"])
        if os.path.exists(path):
            present.append(item)
        else:
            missing.append(item)
    return {"required": required, "present": present, "missing": missing}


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

    # === Company Type Detection ===
    # Pass raw LTM values (not rounded/billions) so thresholds work correctly
    is_ltm_raw = dict(is_ltm)  # contains raw values + gm_pct/om_pct/nm_pct
    cf_ltm_raw = dict(cf_ltm)  # contains raw values
    type_detection = auto_detect_company_type(prof, is_ltm_raw, cf_ltm_raw, is_ann, bs_latest)
    extra_data = check_extra_data(cache, type_detection["type_id"])

    # Load routing config for this type's models + analysis requirements
    routing_config = try_load(os.path.join(CONFIG_DIR, "valuation_routing.json"))
    type_routing = {}
    if routing_config:
        type_id = type_detection["type_id"]
        if type_id in routing_config.get("types", {}):
            t = routing_config["types"][type_id]
            type_routing = {
                "models": t.get("models", {}),
                "excluded_models": t.get("excluded_models", []),
                "required_analysis": t.get("required_analysis", []),
                "key_metrics": t.get("key_metrics", []),
            }
        elif type_id == "fallback":
            type_routing = routing_config.get("fallback", {})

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
        "company_type": {
            "type_id": type_detection["type_id"],
            "type_int": type_detection["type_int"],
            "label": type_detection["label"],
            "confidence": type_detection["confidence"],
            "reasons": type_detection["reasons"],
            "routing": type_routing,
            "extra_data": {
                "missing": [{"file": m["file"], "desc": m["desc"]} for m in extra_data["missing"]],
                "present": [m["file"] for m in extra_data["present"]],
            },
        },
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

    # Company Type
    ct = output["company_type"]
    print(f"\n--- Company Type (Auto-Detected) ---")
    print(f"  Type:       {ct['label']} (id={ct['type_id']}, int={ct['type_int']})")
    print(f"  Confidence: {ct['confidence']}")
    print(f"  Reasons:    {'; '.join(ct['reasons'])}")
    if ct["routing"].get("models"):
        models = list(ct["routing"]["models"].keys())
        print(f"  Models:     {', '.join(models)}")
    if ct["routing"].get("excluded_models"):
        print(f"  Excluded:   {', '.join(ct['routing']['excluded_models'])}")
    if ct["extra_data"]["missing"]:
        print(f"\n  [WARNING] Missing extra data for this type:")
        for m in ct["extra_data"]["missing"]:
            print(f"    - {m['file']}: {m['desc']}")
    else:
        print(f"  Extra data: All present (or none required)")


if __name__ == "__main__":
    main()
