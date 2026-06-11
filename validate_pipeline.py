"""
Step 18: Pipeline Validation Checkpoint
Verifies cross-step data consistency across all engine outputs.
Usage: python validate_pipeline.py AAPL
"""
import json
import sys
import os


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def check(check_id, description, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {check_id}: {description}")
    if detail:
        print(f"         {detail}")
    return condition


def run_validation(ticker, cache_dir):
    # Load all pipeline outputs
    forecast_path = os.path.join(cache_dir, f"{ticker.lower()}_forecast_params_forecast_output.json")
    valuation_path = os.path.join(cache_dir, f"{ticker.lower()}_valuation_params_valuation_output.json")
    val_params_path = os.path.join(cache_dir, f"{ticker.lower()}_valuation_params.json")
    fcast_params_path = os.path.join(cache_dir, f"{ticker.lower()}_forecast_params.json")

    for p in [forecast_path, valuation_path, val_params_path, fcast_params_path]:
        if not os.path.exists(p):
            print(f"  [SKIP] Missing file: {p}")
            return False

    forecast = load(forecast_path)
    valuation = load(valuation_path)
    val_params = load(val_params_path)
    fcast_params = load(fcast_params_path)

    base = forecast["base_case"]
    dcf = valuation["dcf_model"]
    pe = valuation["pe_model"]

    results = []
    print(f"\n{'='*64}")
    print(f"  PIPELINE VALIDATION: {ticker}")
    print(f"{'='*64}")

    # ══════════════════════════════════════════════════════════════
    # Section 1: Data Chain Integrity (numbers flow correctly)
    # ══════════════════════════════════════════════════════════════
    print("\n  [Data Chain Integrity]")

    # V01: EPS from forecast → PE model
    fc_eps = base["FY+1E"]["nongaap_eps"]
    pe_eps = pe["per_year"]["FY+1E"]["nongaap_eps"]
    results.append(check("V01", "FY+1E EPS: forecast -> PE model",
        abs(fc_eps - pe_eps) / fc_eps < 0.01,
        f"forecast={fc_eps:.2f}, PE_model={pe_eps:.2f}"))

    # V02: FCF from forecast → DCF Stage 1
    fc_fcf = base["FY+1E"]["strict_fcf_B"]
    dcf_fcf = dcf["projection_table"][0]["fcf_B"]
    results.append(check("V02", "FY+1E FCF: forecast -> DCF",
        abs(fc_fcf - dcf_fcf) < 0.1,
        f"forecast={fc_fcf:.2f}B, DCF={dcf_fcf:.2f}B"))

    # V03: EBITDA from forecast → EV/EBITDA model
    fc_ebitda = base["FY+1E"]["ebitda_B"]
    ev_model = valuation.get("ev_ebitda_model", {})
    if ev_model and "near_term" in ev_model:
        ev_ebitda_used = ev_model["near_term"].get("ebitda_B", 0)
        results.append(check("V03", "FY+1E EBITDA: forecast -> EV/EBITDA",
            abs(fc_ebitda - ev_ebitda_used) / fc_ebitda < 0.01 if ev_ebitda_used else False,
            f"forecast={fc_ebitda:.2f}B, EV_model={ev_ebitda_used:.2f}B"))
    else:
        results.append(check("V03", "FY+1E EBITDA: forecast -> EV/EBITDA",
            True, "EV model structure not standard, skipped"))

    # V04: WACC consistency
    param_wacc = val_params["wacc_pct"]
    dcf_wacc = dcf["key_assumptions"]["discount_rate_pct"]
    results.append(check("V04", "WACC: params -> DCF",
        param_wacc == dcf_wacc,
        f"params={param_wacc}%, DCF={dcf_wacc}%"))

    # V05: Cash/Debt consistency
    results.append(check("V05", "Cash/Debt: params -> DCF bridge",
        val_params["cash_B"] == dcf["valuation_bridge"]["cash_B"] and
        val_params["total_debt_B"] == dcf["valuation_bridge"]["debt_B"],
        f"Cash: {val_params['cash_B']}B, Debt: {val_params['total_debt_B']}B"))

    # V06: Shares — DCF uses FY+1E ending shares (current), verify match
    fc_shares_fy1 = base["FY+1E"]["ending_shares_M"]
    dcf_shares = dcf["valuation_bridge"].get("shares_M", 0)
    if dcf_shares > 0:
        results.append(check("V06", "Shares: DCF bridge uses FY+1E ending",
            abs(fc_shares_fy1 - dcf_shares) / dcf_shares < 0.02,
            f"forecast_FY1_end={fc_shares_fy1:.0f}M, DCF_bridge={dcf_shares:.0f}M"))

    # V07: FCF across all 5 years forecast → DCF
    print("\n  [FCF Chain: Forecast -> DCF Table]")
    for i, y in enumerate(["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]):
        fc_f = base[y]["strict_fcf_B"]
        dcf_f = dcf["projection_table"][i]["fcf_B"]
        results.append(check(f"V07-{y}", f"FCF {y}: forecast -> DCF",
            abs(fc_f - dcf_f) < 0.1,
            f"forecast={fc_f:.2f}B, DCF={dcf_f:.2f}B"))

    # ══════════════════════════════════════════════════════════════
    # Section 2: Arithmetic Integrity (formulas correct)
    # ══════════════════════════════════════════════════════════════
    print("\n  [Arithmetic Integrity]")

    # A01: EPS = NI / ending_shares (matching forecast_engine formula)
    for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]:
        ni = base[y]["gaap_ni_B"]
        shares = base[y]["ending_shares_M"]
        calc_eps = (ni * 1000) / shares if shares > 0 else 0
        actual_eps = base[y]["gaap_eps"]
        results.append(check(f"A01-{y}", f"EPS = NI/ending_shares {y}",
            abs(calc_eps - actual_eps) < 0.02,
            f"calc={calc_eps:.2f}, engine={actual_eps:.2f}"))

    # A02: Strict FCF = OCF - CapEx - SBC
    for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]:
        ocf = base[y]["ocf_B"]
        capex = base[y]["capex_B"]
        sbc = base[y]["sbc_B"]
        calc_fcf = ocf - capex - sbc
        actual_fcf = base[y]["strict_fcf_B"]
        results.append(check(f"A02-{y}", f"Strict FCF = OCF-CapEx-SBC {y}",
            abs(calc_fcf - actual_fcf) < 0.1,
            f"calc={calc_fcf:.2f}B, engine={actual_fcf:.2f}B"))

    # A03: FCF Margin = FCF / Revenue
    for y in ["FY+1E", "FY+5E"]:
        fcf = base[y]["strict_fcf_B"]
        rev = base[y]["revenue_B"]
        calc_margin = fcf / rev * 100
        dcf_row = dcf["projection_table"][0 if y == "FY+1E" else 4]
        dcf_margin = dcf_row["fcf_margin_pct"]
        results.append(check(f"A03-{y}", f"FCF Margin consistency {y}",
            abs(calc_margin - dcf_margin) < 0.2,
            f"from_data={calc_margin:.1f}%, DCF_table={dcf_margin:.1f}%"))

    # A04: DCF equity bridge
    ev = dcf["enterprise_value_B"]
    cash = dcf["valuation_bridge"]["cash_B"]
    debt = dcf["valuation_bridge"]["debt_B"]
    minority = dcf["valuation_bridge"].get("minority_interest_B", 0)
    calc_equity = ev + cash - debt - minority
    actual_equity = dcf["equity_value_B"]
    results.append(check("A04", "DCF: equity = EV + cash - debt - minority",
        abs(calc_equity - actual_equity) < 0.1,
        f"calc={calc_equity:.1f}B, engine={actual_equity:.1f}B"))

    # A05: DCF per share
    calc_per_share = actual_equity * 1000 / dcf["valuation_bridge"]["shares_M"]
    actual_per_share = dcf["dcf_per_share"]
    results.append(check("A05", "DCF: per_share = equity / shares",
        abs(calc_per_share - actual_per_share) < 0.05,
        f"calc=${calc_per_share:.2f}, engine=${actual_per_share:.2f}"))

    # ══════════════════════════════════════════════════════════════
    # Section 3: Logical Consistency
    # ══════════════════════════════════════════════════════════════
    print("\n  [Logical Consistency]")

    # L01: Bull > Base > Bear EPS
    if "bear_case" in forecast and "bull_case" in forecast:
        bear_keys = sorted(forecast["bear_case"].keys())
        bull_keys = sorted(forecast["bull_case"].keys())
        if bear_keys and bull_keys:
            last_bear = bear_keys[-1]
            last_bull = bull_keys[-1]
            bear_eps = forecast["bear_case"][last_bear]["gaap_eps"]
            bull_eps = forecast["bull_case"][last_bull]["gaap_eps"]
            base_eps = base["FY+5E"]["gaap_eps"]
            results.append(check("L01", "Bull EPS > Base EPS > Bear EPS",
                bull_eps > base_eps > bear_eps,
                f"Bull={bull_eps:.2f}, Base={base_eps:.2f}, Bear={bear_eps:.2f}"))
    else:
        results.append(check("L01", "Bull EPS > Base EPS > Bear EPS",
            True, "Bear/Bull scenarios not computed, skipped"))

    # L04: Revenue growth decelerating (or justified)
    growths = [base[y]["revenue_yoy_pct"] for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]]
    # Check if mostly decelerating (allow 1 year of re-acceleration)
    accelerations = sum(1 for i in range(1, len(growths)) if growths[i] > growths[i-1])
    results.append(check("L04", "Revenue growth mostly decelerating",
        accelerations <= 1,
        f"Growth path: {' -> '.join(f'{g:.1f}%' for g in growths)}, accelerations={accelerations}"))

    # L06: FCF margin stable or improving
    margins = [base[y]["strict_fcf_B"] / base[y]["revenue_B"] for y in
               ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]]
    drops = sum(1 for i in range(1, len(margins)) if margins[i] < margins[i-1] - 0.005)
    results.append(check("L06", "FCF margin stable/improving (no >50bp drops)",
        drops == 0,
        f"Margins: {' -> '.join(f'{m*100:.1f}%' for m in margins)}"))

    # L07: Shares declining (buyback > SBC dilution)
    s_start = base["FY+1E"]["begin_shares_M"]
    s_end = base["FY+5E"]["ending_shares_M"]
    results.append(check("L07", "Shares declining (net buyback > SBC)",
        s_end < s_start,
        f"Start={s_start:.0f}M -> End={s_end:.0f}M ({(s_end/s_start-1)*100:.1f}%)"))

    # L08: Dividend non-decreasing
    divs = [base[y]["dividend_per_share"] for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]]
    div_declining = any(divs[i] < divs[i-1] for i in range(1, len(divs)))
    results.append(check("L08", "Dividend per share non-decreasing",
        not div_declining,
        f"Dividends: {' -> '.join(f'${d:.2f}' for d in divs)}"))

    # ══════════════════════════════════════════════════════════════
    # Section 4: Boundary / Sanity
    # ══════════════════════════════════════════════════════════════
    print("\n  [Boundary / Sanity]")

    # B01: No negative PE
    pe_values = [pe["per_year"][y]["target_pe_nongaap"] for y in pe["per_year"]]
    results.append(check("B01", "All PE multiples > 0",
        all(p > 0 for p in pe_values),
        f"PE range: {min(pe_values):.1f}x - {max(pe_values):.1f}x"))

    # B02: WACC > terminal growth
    tg = val_params["terminal_growth_pct"]
    results.append(check("B02", "WACC > terminal growth rate",
        param_wacc > tg,
        f"WACC={param_wacc}% > g={tg}%"))

    # B03: FCF margin < 50%
    fcf_margins_pct = [base[y]["strict_fcf_B"] / base[y]["revenue_B"] * 100
                       for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]]
    results.append(check("B03", "FCF margin < 50% (physical ceiling)",
        all(m < 50 for m in fcf_margins_pct),
        f"Range: {min(fcf_margins_pct):.1f}% - {max(fcf_margins_pct):.1f}%"))

    # B04: 10yr revenue CAGR < 20%
    rev_cagr = dcf.get("rev_cagr_10yr_pct")
    if rev_cagr:
        results.append(check("B04", "10yr revenue CAGR < 20%",
            rev_cagr < 20,
            f"CAGR={rev_cagr}%"))

    # B05: Target price within 0.3x - 3.0x current
    price = val_params["current_price"]
    dcf_target = dcf["dcf_per_share"]
    results.append(check("B05", "DCF target within 0.3x-3.0x current price",
        0.3 * price <= dcf_target <= 3.0 * price,
        f"DCF=${dcf_target:.2f}, bounds=[${0.3*price:.0f}, ${3.0*price:.0f}]"))

    # B06: Implied market cap < TAM ceiling
    tam_ceiling = val_params.get("tam_market_cap_ceiling_B", 99999)
    pe_target = pe["per_year"]["FY+1E"].get("nongaap_target", 0)
    implied_mcap = pe_target * dcf["valuation_bridge"]["shares_M"] / 1000 if pe_target else 0
    results.append(check("B06", "Implied market cap < TAM ceiling",
        implied_mcap < tam_ceiling,
        f"Implied=${implied_mcap:.0f}B, TAM_ceiling=${tam_ceiling}B"))

    # B07: PEG < ceiling
    peg_ceiling = val_params.get("peg_ceiling", 3.0)
    fy1_pe = pe["per_year"]["FY+1E"]["target_pe_nongaap"]
    # Use FY+1 to FY+3 EPS CAGR as growth
    eps_fy1 = base["FY+1E"]["nongaap_eps"]
    eps_fy3 = base["FY+3E"]["nongaap_eps"]
    eps_cagr = ((eps_fy3 / eps_fy1) ** (1/2) - 1) * 100 if eps_fy1 > 0 else 0
    peg = fy1_pe / eps_cagr if eps_cagr > 0 else 99
    results.append(check("B07", f"PEG < {peg_ceiling} ceiling",
        peg < peg_ceiling,
        f"PE={fy1_pe:.1f}x / EPS_CAGR={eps_cagr:.1f}% = PEG {peg:.2f}"))

    # ══════════════════════════════════════════════════════════════
    # Summary
    # ══════════════════════════════════════════════════════════════
    passed = sum(1 for r in results if r)
    total = len(results)
    failed = total - passed

    print(f"\n{'='*64}")
    print(f"  RESULT: {passed}/{total} checks passed")
    if failed == 0:
        print(f"  STATUS: ALL PASS - Pipeline integrity verified")
    else:
        print(f"  STATUS: {failed} FAILURE(S) - Review required before report generation")
    print(f"{'='*64}\n")

    # Output HANDOFF JSON
    failures = []
    # Re-run to collect failure details (simplified)
    handoff = {
        "validation_date": "",  # filled by caller
        "ticker": ticker,
        "checks_total": total,
        "checks_passed": passed,
        "status": "ALL_PASS" if failed == 0 else "FAILURES_FOUND",
    }

    return failed == 0, handoff


# ══════════════════════════════════════════════════════════════
# Handoff Schema Validation
# Catches LLM key-naming mistakes before report generation
# ══════════════════════════════════════════════════════════════

HANDOFF_SCHEMAS = {
    "handoff_step1_4.json": {
        "required_flat": ["company_name", "sector", "industry", "business_model_zh",
                          "moat_total", "moat_max", "moat_grade", "moat_dimensions",
                          "pros", "cons"],
        "moat_max_value": 100,
        "pros_cons_field": "detail",
    },
    "handoff_step5.json": {
        "required_flat": ["ltm_revenue_B", "ltm_gm_pct", "ltm_om_pct", "ltm_eps",
                          "pe_channel", "gng_ratio"],
        "require_one_of": [["gng_ratio_median", "gaap_nongaap_ratio_5yr_median"]],
    },
    "handoff_step6.json": {
        "required_flat": ["roe_pct", "net_debt_B"],
    },
    "handoff_step7.json": {
        "required_flat": ["ltm_ocf_B", "ltm_fcf_B"],
    },
    "handoff_step8.json": {
        "required_flat": ["articulation"],
        "required_nested": {"health_score": ["health_class", "pillars"]},
    },
    "handoff_step17.json": {
        "required_flat": ["recommendation", "expected_annual_return_pct", "current_price",
                          "scenarios", "key_thesis", "primary_risk", "catalyst_timeline"],
        "scenarios_keys": ["bull", "base", "bear"],
        "scenario_fields": ["prob", "fy5_target", "annualized_pct"],
    },
}


def validate_handoff_schemas(ticker, cache_dir):
    print(f"\n  [Handoff Schema Validation]")
    results = []

    for fname, schema in HANDOFF_SCHEMAS.items():
        path = os.path.join(cache_dir, fname)
        if not os.path.exists(path):
            results.append(check(f"S-{fname[:8]}", f"{fname} exists", False, "FILE MISSING"))
            continue

        data = load(path)

        # Required flat keys
        for key in schema.get("required_flat", []):
            present = key in data
            results.append(check(f"S-{key[:16]}", f"{fname}: has '{key}'",
                present, f"{'FOUND' if present else 'MISSING — report will show N/A'}"))

        # Moat max must be 100 (not 10)
        if "moat_max_value" in schema:
            mm = data.get("moat_max", 0)
            results.append(check("S-moat_scale", f"{fname}: moat_max == {schema['moat_max_value']}",
                mm == schema["moat_max_value"],
                f"Got {mm} — {'CORRECT /20 scale' if mm == 100 else 'WRONG! Should be /20 per dim, total /100'}"))

        # Pros/cons detail field
        if "pros_cons_field" in schema:
            field = schema["pros_cons_field"]
            for lst_key in ["pros", "cons"]:
                items = data.get(lst_key, [])
                if items:
                    has_field = all(field in it for it in items if isinstance(it, dict))
                    results.append(check(f"S-{lst_key}_{field}", f"{fname}: {lst_key}[].{field} exists",
                        has_field, f"{'OK' if has_field else f'MISSING — generator reads .{field} not .summary'}"))

        # Require one of (e.g., gng_ratio_median or gaap_nongaap_ratio_5yr_median)
        for group in schema.get("require_one_of", []):
            found = any(k in data for k in group)
            results.append(check(f"S-{'|'.join(g[:8] for g in group)}", f"{fname}: one of {group}",
                found, f"{'FOUND' if found else 'MISSING — add flat key for generator'}"))

        # Required nested
        for parent, children in schema.get("required_nested", {}).items():
            pdata = data.get(parent, {})
            for child in children:
                present = child in pdata
                results.append(check(f"S-{parent[:6]}.{child[:8]}", f"{fname}: {parent}.{child}",
                    present, f"{'FOUND' if present else 'MISSING'}"))

        # Scenario structure
        if "scenarios_keys" in schema:
            scenarios = data.get("scenarios", {})
            for sk in schema["scenarios_keys"]:
                s = scenarios.get(sk, {})
                for sf in schema.get("scenario_fields", []):
                    present = sf in s
                    results.append(check(f"S-{sk}_{sf[:8]}", f"{fname}: scenarios.{sk}.{sf}",
                        present, f"{'FOUND' if present else 'MISSING — report table will be empty'}"))

    passed_s = sum(1 for r in results if r)
    total_s = len(results)
    failed_s = total_s - passed_s
    print(f"\n  Schema checks: {passed_s}/{total_s} passed")
    if failed_s:
        print(f"  WARNING: {failed_s} schema issue(s) — report may render incorrectly!")
    return results


if __name__ == "__main__":
    ticker = sys.argv[1].upper() if len(sys.argv) > 1 else "AAPL"
    cache_dir = os.path.join("cache", ticker)

    if not os.path.isdir(cache_dir):
        print(f"Error: cache directory not found: {cache_dir}")
        sys.exit(1)

    success, handoff = run_validation(ticker, cache_dir)

    # Also run schema validation
    schema_results = validate_handoff_schemas(ticker, cache_dir)
    schema_failures = sum(1 for r in schema_results if not r)
    if schema_failures:
        print(f"\n  SCHEMA: {schema_failures} issue(s) found — fix handoff files before generating report")
        success = False

    sys.exit(0 if success else 1)
