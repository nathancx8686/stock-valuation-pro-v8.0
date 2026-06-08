"""
Step 8 Cross-Check & Health Score — 自动化勾稽验证 + 7-Pillar评分
================================================================
输入: cache/{TICKER}/step5_data.json, step6_data.json, step7_data.json
      (读取前序Step的Python输出，不读原始JSON)
输出: cache/{TICKER}/step8_data.json — 包含:
  1. 8项勾稽审计 (articulation checks)
  2. WC效率指标 (DSO/DIO/DPO/CCC)
  3. 7-pillar健康评分 (硬编码阈值)
  4. Financial Health Class
  5. 综合判定

LLM 只需要: 解读结果 + 写风险标注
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


def safe_div(a, b):
    if b is None or b == 0:
        return None
    return a / b


def check_pass(condition, name, detail):
    return {
        "name": name,
        "result": "PASS" if condition else "FAIL",
        "detail": detail,
    }


def run_articulation_checks(s5, s6, s7):
    """8 articulation checks across three statements."""
    checks = []

    # Get LTM data from step5
    is_table = s5.get("is_table", [])
    ltm = is_table[-1] if is_table and is_table[-1]["fy_label"].startswith("LTM") else None

    # Get latest from step6
    bs_table = s6.get("bs_table", []) if s6 else []
    bs_latest = bs_table[-1] if bs_table else None

    # Get LTM from step7
    cf_table = s7.get("cf_table", []) if s7 else []
    cf_ltm = cf_table[-1] if cf_table and cf_table[-1].get("fy_label", "").startswith("LTM") else None

    # 1. NI / Shares ≈ EPS
    if ltm:
        ni = ltm.get("net_income_B", 0)
        shares = ltm.get("shares_B", 0)
        eps_reported = ltm.get("eps", 0)
        eps_calc = round(ni / shares, 2) if shares and shares > 0 else 0
        diff = abs(eps_calc - eps_reported) if eps_reported else 999
        checks.append(check_pass(
            diff < 0.15,
            "NI / Shares = EPS",
            f"${ni}B / {shares}B = ${eps_calc} vs reported ${eps_reported} (diff ${diff:.2f})"
        ))

    # 2. OCF / NI > 0.8
    if ltm and cf_ltm:
        ocf = cf_ltm.get("ocf_B", 0)
        ni = ltm.get("net_income_B", 0)
        ratio = round(ocf / ni, 2) if ni and ni > 0 else 0
        checks.append(check_pass(
            ratio >= 0.8,
            "OCF / NI >= 0.8",
            f"${ocf}B / ${ni}B = {ratio}x"
        ))

    # 3. Revenue = GP + COGS
    if ltm:
        rev = ltm.get("revenue_B", 0)
        gp = ltm.get("gross_profit_B", 0)
        cogs = ltm.get("cost_of_revenue_B", 0)
        diff = abs(rev - gp - cogs)
        checks.append(check_pass(
            diff < 1.0,  # tolerance $1B for rounding
            "Revenue = GP + COGS",
            f"${rev}B = ${gp}B + ${cogs}B (diff ${diff:.1f}B)"
        ))

    # 4. FCF = OCF - CapEx
    if cf_ltm:
        ocf = cf_ltm.get("ocf_B", 0)
        capex = cf_ltm.get("capex_B", 0)
        fcf = cf_ltm.get("fcf_B", 0)
        calc_fcf = round(ocf - capex, 1)
        diff = abs(calc_fcf - fcf)
        checks.append(check_pass(
            diff < 0.5,
            "FCF = OCF - CapEx",
            f"${ocf}B - ${capex}B = ${calc_fcf}B vs ${fcf}B"
        ))

    # 5. BS: A = L + E
    if bs_latest:
        ta = bs_latest.get("total_assets_B", 0)
        tl = bs_latest.get("total_liab_B", 0) or bs_latest.get("total_liabilities_B", 0)
        te = bs_latest.get("equity_B", 0)
        diff = abs(ta - tl - te)
        checks.append(check_pass(
            diff < 1.0,
            "Assets = Liabilities + Equity",
            f"${ta}B = ${tl}B + ${te}B (diff ${diff:.1f}B)"
        ))

    # 6. SBC trend vs Revenue
    if ltm:
        sbc_pct = ltm.get("sbc_pct", 0) or 0
        checks.append(check_pass(
            sbc_pct < 10,
            "SBC / Revenue < 10%",
            f"SBC/Rev = {sbc_pct}%"
        ))

    # 7. Shares trend direction
    if is_table and len(is_table) >= 3:
        shares_recent = is_table[-1].get("shares_B", 0)
        shares_3yr = is_table[-4].get("shares_B", 0) if len(is_table) >= 4 else is_table[0].get("shares_B", 0)
        if shares_recent and shares_3yr:
            direction = "declining" if shares_recent < shares_3yr else "increasing"
            pct = round((shares_recent / shares_3yr - 1) * 100, 1)
            checks.append(check_pass(
                True,  # informational
                "Share count direction",
                f"{shares_3yr}B → {shares_recent}B ({pct:+.1f}%, {direction})"
            ))

    # 8. Effective tax rate reasonableness
    if ltm:
        tax_rate = ltm.get("effective_tax_rate", None)
        if tax_rate is not None:
            checks.append(check_pass(
                5 < tax_rate < 35,
                "Tax Rate 5-35% range",
                f"Effective tax rate = {tax_rate}%"
            ))

    return checks


def score_pillar(name, value, thresholds):
    """
    Score a pillar as ELITE / SOUND / FRAGILE / DISTRESSED.
    thresholds = {"elite": X, "sound": Y, "fragile": Z}
    value >= elite → ELITE, >= sound → SOUND, >= fragile → FRAGILE, else DISTRESSED
    direction: "higher_better" or "lower_better"
    """
    direction = thresholds.get("direction", "higher_better")
    elite = thresholds["elite"]
    sound = thresholds["sound"]
    fragile = thresholds["fragile"]

    if value is None:
        return {"pillar": name, "value": None, "rating": "N/A", "detail": "Data missing"}

    if direction == "higher_better":
        if value >= elite:
            rating = "ELITE"
        elif value >= sound:
            rating = "SOUND"
        elif value >= fragile:
            rating = "FRAGILE"
        else:
            rating = "DISTRESSED"
    else:  # lower_better
        if value <= elite:
            rating = "ELITE"
        elif value <= sound:
            rating = "SOUND"
        elif value <= fragile:
            rating = "FRAGILE"
        else:
            rating = "DISTRESSED"

    return {"pillar": name, "value": round(value, 2) if isinstance(value, float) else value, "rating": rating}


def run_health_score(s5, s6, s7):
    """7-pillar health scorecard with hardcoded thresholds."""
    is_table = s5.get("is_table", [])
    ltm = is_table[-1] if is_table and is_table[-1]["fy_label"].startswith("LTM") else None
    cagrs = s5.get("cagr_table", {})

    cf_table = s7.get("cf_table", []) if s7 else []
    cf_ltm = cf_table[-1] if cf_table and cf_table[-1].get("fy_label", "").startswith("LTM") else None

    ratios = s6.get("ratios_table", []) if s6 else []
    latest_ratios = ratios[-1] if ratios else {}

    pillars = []

    # 1. Earnings Quality: OCF/NI ratio
    ocf_ni = None
    if cf_ltm and ltm:
        ocf = cf_ltm.get("ocf_B", 0)
        ni = ltm.get("net_income_B", 0)
        ocf_ni = ocf / ni if ni and ni > 0 else None
    pillars.append(score_pillar("Earnings Quality (OCF/NI)", ocf_ni,
                                {"elite": 1.0, "sound": 0.8, "fragile": 0.6, "direction": "higher_better"}))

    # 2. Cash Flow Health: FCF Margin
    fcf_margin = None
    if cf_ltm and ltm:
        fcf = cf_ltm.get("fcf_B", 0)
        rev = ltm.get("revenue_B", 0)
        fcf_margin = fcf / rev * 100 if rev and rev > 0 else None
    pillars.append(score_pillar("Cash Flow (FCF Margin %)", fcf_margin,
                                {"elite": 20, "sound": 10, "fragile": 5, "direction": "higher_better"}))

    # 3. Leverage Safety: Net Debt/EBITDA
    nd_ebitda = latest_ratios.get("net_debt_ebitda", None)
    pillars.append(score_pillar("Leverage (ND/EBITDA)", nd_ebitda,
                                {"elite": 1.0, "sound": 2.0, "fragile": 3.5, "direction": "lower_better"}))

    # 4. Capital Efficiency: approximate ROIC
    # ROIC ≈ NOPAT / Invested Capital ≈ EBIT*(1-t) / (Equity + Net Debt)
    roic = None
    if ltm and s6:
        bs_table = s6.get("bs_table", [])
        bs_latest = bs_table[-1] if bs_table else None
        if bs_latest:
            ebit = ltm.get("operating_income_B", 0)
            tax_rate = (ltm.get("effective_tax_rate", 21) or 21) / 100
            nopat = ebit * (1 - tax_rate)
            equity = bs_latest.get("equity_B", 0) or 0
            net_debt = bs_latest.get("net_debt_B", 0) or 0
            ic = equity + net_debt
            roic = nopat / ic * 100 if ic > 0 else None
    pillars.append(score_pillar("Capital Efficiency (ROIC %)", roic,
                                {"elite": 20, "sound": 12, "fragile": 6, "direction": "higher_better"}))

    # 5. Growth Momentum: Revenue 3yr CAGR
    rev_3yr = cagrs.get("Revenue", {}).get("cagr_3yr", None)
    pillars.append(score_pillar("Growth Momentum (Rev 3yr CAGR %)", rev_3yr,
                                {"elite": 15, "sound": 5, "fragile": 0, "direction": "higher_better"}))

    # 6. Capital Return: (Buyback + Div) / FCF payout
    payout = None
    if s7:
        alloc = s7.get("capital_alloc", {}) or s7.get("capital_allocation", {})
        cum = alloc.get("cumulative_5yr", {}) if alloc else {}
        if cum:
            total_return = abs(cum.get("total_buyback_B", 0) or 0) + abs(cum.get("total_dividends_B", 0) or 0)
            total_fcf = abs(cum.get("total_fcf_B", 0) or 0)
            payout = total_return / total_fcf * 100 if total_fcf > 0 else None
    pillars.append(score_pillar("Capital Return (5yr Payout %)", payout,
                                {"elite": 75, "sound": 50, "fragile": 25, "direction": "higher_better"}))

    # 7. Consistency: count of articulation PASS
    # Will be filled after articulation checks run
    pillars.append({"pillar": "Report Consistency", "value": None, "rating": "PENDING"})

    return pillars


def determine_health_class(pillars):
    """ELITE / SOUND / FRAGILE / DISTRESSED based on pillar distribution."""
    ratings = [p["rating"] for p in pillars if p["rating"] not in ("N/A", "PENDING")]
    elite_count = sum(1 for r in ratings if r == "ELITE")
    distressed_count = sum(1 for r in ratings if r == "DISTRESSED")
    total = len(ratings)

    if distressed_count >= 2:
        return "DISTRESSED"
    if elite_count >= total * 0.6:
        return "ELITE"
    if elite_count + sum(1 for r in ratings if r == "SOUND") >= total * 0.6:
        return "SOUND"
    return "FRAGILE"


def main():
    if len(sys.argv) < 2:
        print("Usage: python step8_prepare.py <TICKER>")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    cache = os.path.join(CACHE_DIR, ticker)

    print(f"=== Step 8: Cross-Check & Health Score for {ticker} ===\n")

    # Load pre-computed step data
    s5 = try_load(os.path.join(cache, "step5_data.json"))
    s6 = try_load(os.path.join(cache, "step6_data.json"))
    s7 = try_load(os.path.join(cache, "step7_data.json"))

    if not s5:
        print("ERROR: step5_data.json not found. Run step5_prepare.py first.")
        sys.exit(1)

    # 1. Articulation checks
    print("Running articulation checks...")
    checks = run_articulation_checks(s5, s6, s7)
    pass_count = sum(1 for c in checks if c["result"] == "PASS")
    total_checks = len(checks)

    # 2. Health score
    print("Running health score...")
    pillars = run_health_score(s5, s6, s7)

    # Update consistency pillar with articulation results
    for p in pillars:
        if p["pillar"] == "Report Consistency":
            ratio = pass_count / total_checks if total_checks > 0 else 0
            p["value"] = f"{pass_count}/{total_checks}"
            if ratio >= 0.875:  # 7/8
                p["rating"] = "ELITE"
            elif ratio >= 0.75:  # 6/8
                p["rating"] = "SOUND"
            elif ratio >= 0.5:
                p["rating"] = "FRAGILE"
            else:
                p["rating"] = "DISTRESSED"

    # 3. Health class
    health_class = determine_health_class(pillars)
    elite_count = sum(1 for p in pillars if p["rating"] == "ELITE")

    # Assemble output
    output = {
        "_meta": {
            "ticker": ticker,
            "step": "step8",
            "depends_on": ["step5_data.json", "step6_data.json", "step7_data.json"],
        },
        "articulation_checks": checks,
        "articulation_summary": f"{pass_count}/{total_checks} PASS",
        "health_pillars": pillars,
        "health_class": health_class,
        "elite_count": f"{elite_count}/{len(pillars)}",
    }

    # Save
    out_path = os.path.join(cache, "step8_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nSaved: {out_path}")

    # Print summary
    print(f"\n--- Articulation Checks ({pass_count}/{total_checks}) ---")
    for c in checks:
        icon = "PASS" if c["result"] == "PASS" else "FAIL"
        print(f"  {icon} {c['name']}: {c['detail']}")

    print(f"\n--- 7-Pillar Health Score ---")
    for p in pillars:
        print(f"  [{p['rating']:>10s}] {p['pillar']}: {p['value']}")

    print(f"\n  Health Class: {health_class} ({elite_count} ELITE)")


if __name__ == "__main__":
    main()
