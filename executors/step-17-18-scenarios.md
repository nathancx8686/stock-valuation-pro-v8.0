# Step 17: Scenario Analysis & Final Recommendation

<instructions>
Develop bull/base/bear scenarios with scenario-consistent PE multiples, calculate total returns INCLUDING dividends, and produce the final investment conclusion.

> **IMPORTANT**: Scenario PE multiples must follow `executors/pe-valuation-framework.md` SECTION 5.
> Bull/bear PE must be derived from growth-consistent logic, not arbitrary multipliers.

**LANGUAGE:**
用中文写所有情景叙述和投资结论，平实直白，像跟懂投资的朋友聊天。
说"牛市情景靠 AI 变现加速驱动"而不是"bull case is driven by AI monetization acceleration"。
金融术语（PE, EPS, FCF, CAGR, DCF, WACC, DPS）保留英文不翻译，但解释用中文。
表格 header、概率数字和 HANDOFF JSON key/value 仍用英文。

**Hard Rules:**
- Total return MUST include accumulated dividends over 5 years
- Probabilities must sum to 100% (default: 20% bull / 55% base / 25% bear)
- Each scenario must be internally consistent: slower growth → margin compression → PE compression (triple hit)
- Bull/Bear PE derived from scenario-specific growth rate mapped to historical percentile range
- Bear case must be genuinely painful (negative total return plausible)
- Bull case must be plausible with identifiable catalyst
</instructions>

<data_inputs>
- HANDOFF_STEP9_12: Base/Bear/Bull EPS forecasts (FY+1E to FY+5E)
- HANDOFF_STEP13_16: Blended target price, PE per-year targets, DCF/FCF/EV results
- valuation_params.json: pe_percentiles (P10-P90), pe_base_anchors, current_price
- forecast_params.json: bear/bull revenue growth rates, dividend payout
- Current dividend: from forecast_output or cache/{TICKER}/dividends.json
- cache/{TICKER}/earnings_call_summary.json: Management commentary for scenario narratives
</data_inputs>

**EARNINGS CALL INTEGRATION (MANDATORY for scenario narratives):**
- Bull case narrative: Must cite at least 1 specific catalyst from earnings call
  (e.g., new product launch, geographic expansion, margin initiative mentioned by CEO/CFO).
- Bear case narrative: Must cite at least 1 specific risk from earnings call Q&A
  (e.g., analyst question about competitive threat, pricing pressure, regulatory risk).
- Format: "[EC Q#'YY Speaker]: '[specific quote or paraphrase with number]'"
- Generic narratives without earnings call evidence = REJECTED.
  "Growth accelerates" → REJECTED. "Growth accelerates driven by AI features (CEO Q2'26: 'on-device AI
  driving 15% upgrade rate increase')" → ACCEPTED.

<analysis_steps>

## 17a: Scenario Multiple Derivation (v12.0)

**Key Principle**: Scenario multiples come DIRECTLY from historical percentile distribution.
No LLM anchor blending, no interest rate adjustment. Clean and simple.

**Two modes** (set `scenario_mode` in valuation_params.json):

### PE Mode (default, most stocks)
```
Bull PE = P80    (interpolated from pe_percentiles)
Base PE = P50
Bear PE = P20
Target = FY+5E EPS × PE
```

### PB Mode (banks, heavy-asset, negative-earnings)
```
Bull PB = P80    (interpolated from pb_percentiles)
Base PB = P50
Bear PB = P20
Target = FY+5E BVPS × PB
```

Set `scenario_mode: "pb"` + provide `pb_percentiles` and `bvps_fy5e` in valuation_params.
`bvps_fy5e` format: `{"base": 45.0, "bull": 50.0, "bear": 38.0}`

**Implemented in `valuation_engine.py :: calculate_scenarios()`** — Python computes automatically.
Percentile interpolation uses linear interpolation between available knots (p10/p25/p50/p75/p90).

**Example (MCD PE mode)**:
```
pe_percentiles = {p10:22.3, p25:24.2, p50:25.4, p75:26.6, p90:30.9}

              Percentile    PE      EPS      Target
Bull          P80           28.0x   $19.79   $554
Base          P50           25.4x   $17.51   $445
Bear          P20           23.6x   $15.26   $360
```

**Example (hypothetical bank PB mode)**:
```
pb_percentiles = {p10:0.7, p25:0.9, p50:1.1, p75:1.4, p90:1.8}

              Percentile    PB      BVPS     Target
Bull          P80           1.53x   $52      $79.6
Base          P50           1.10x   $48      $52.8
Bear          P20           0.86x   $42      $36.1
```

**LLM's Role**: Fill `pe_percentiles` (or `pb_percentiles`), set `scenario_mode`,
provide `fy0_gaap_eps_ttm` (or `fy0_bvps`). Python does all math.

**When to use PB mode**: Company type 7 (banks), or when ROE < cost of equity
(PB reflects book value floor better than PE for capital-intensive/negative-earnings companies).

**Fallback**: If percentiles missing → legacy `pe_bull_premium/pe_bear_discount` multiplier.

## 17b: Define Three Scenarios

### Bull Case (20% probability) — ANALYSIS ZONE
1. **Narrative** (3-5 sentences, MANDATORY — this is LLM's key value-add):
   - Specific catalyst with quantified impact (not "everything goes well")
   - MUST cite EC management initiative or strategic plan: "[EC Q#'YY CEO]: '[specific quote]'"
   - Explain the transmission chain: catalyst → revenue impact → margin impact → EPS impact
   - Example: "On-device AI drives 15% upgrade rate increase [EC Q2'26 Cook], adding $15B
     incremental iPhone revenue by FY+5. Combined with Services attach rate improvement
     (+200bps), GM expands to X%, driving EPS to $X (+X% vs base)."
2. **Assumptions**: Revenue CAGR, GM trajectory, key driver
3. **FY+5E EPS**: From forecast_engine bull scenario
4. **PE**: Mapped from bull growth rate to percentile range
5. **Target Price**: Bull EPS x Bull PE

### Base Case (55% probability)
1. Use Step 13-16 weighted target (FY+5E)
2. FY+5E EPS from forecast_engine base
3. PE from pe_base_anchors[4] (FY+5E anchor)
4. Target Price = Base EPS x Base PE

### Bear Case (25% probability) — ANALYSIS ZONE
1. **Narrative** (3-5 sentences, MANDATORY — must be genuinely painful):
   - What specifically breaks? Cite a real risk from EC Q&A or industry analysis.
   - MUST cite: "[EC Q#'YY Analyst]: '[question about specific risk]'"
   - Explain the triple-hit chain: growth disappoints → margins compress → PE compresses
   - Example: "E&S market soft cycle (Amwins index -3.3% Q1'26) deepens to -8% rate decreases.
     GWP declines 10% as competition intensifies in high-value homeowners [EC Q1'26 Winston:
     'increased competition']. Combined ratio deteriorates to 85% from cat losses, compressing
     EPS to $X (-X% vs base). PE falls to P15 (X.Xx) as market prices in structural turn."
2. **Assumptions**: Revenue CAGR, GM compression, threat
3. **FY+5E EPS**: From forecast_engine bear scenario
4. **PE**: Mapped from bear growth rate to percentile range (P15-P30)
5. **Target Price**: Bear EPS x Bear PE
6. **Double-hit check**: If growth disappoints, PE MUST also compress (not just EPS down + same PE)

## 17c: 5-Year Dividend Accumulation

```
| Year | Dividend/Share | Cumulative |
|------|---------------|------------|
| FY+1 | from forecast  | ...        |
| FY+2 | grown at X%    | ...        |
| FY+3 | ...            | ...        |
| FY+4 | ...            | ...        |
| FY+5 | ...            | ...        |
| Total|                | $X.XX      |
```

Dividend growth rate = min(EPS growth, historical dividend CAGR).
For non-dividend stocks: skip this section, dividend = $0.

## 17d: Total Return Table

```
============================================================
SCENARIO ANALYSIS - Total Return (5-Year, Including Dividends)
============================================================

             Prob   FY+5E   Scen   Target   5yr    Total   Total    Annual
             (%)    EPS     PE     Price    Div    Value   Return   Return
------------ ------ ------- ------ -------- ------ ------- -------- -------
Bull          20%   $XX.XX  XX.Xx  $XXX     $X.X   $XXX    +XX.X%  +X.X%
Base          55%   $XX.XX  XX.Xx  $XXX     $X.X   $XXX    +XX.X%  +X.X%
Bear          25%   $XX.XX  XX.Xx  $XXX     $X.X   $XXX    -XX.X%  -X.X%
------------ ------ ------- ------ -------- ------ ------- -------- -------
Expected (probability-weighted):                    +XX.X%  +X.X%/yr

Current Price: $XXX
Risk/Reward Ratio: (Bull upside) / (Bear downside) = X.Xx
============================================================
```

**Annualized formula**: `(1 + total_return)^(1/5) - 1`

## 17e: Investment Conclusion

| Rating | Expected Annual Return | Condition |
|--------|----------------------|-----------|
| STRONG BUY | >20% | High conviction, >2x risk/reward |
| BUY | 12-20% | Beats market + adequate risk/reward |
| HOLD | 5-12% | Market-like return, or high uncertainty |
| UNDERWEIGHT | 0-5% | Below market, capital better deployed elsewhere |
| SELL | <0% | Negative expected return |

**Output** (ANALYSIS ZONE — LLM MUST write thoughtful conclusion):
```
Recommendation: [RATING]
Expected Return: +X.X%/yr (probability-weighted)
Risk/Reward: X.Xx (Bull +XX% vs Bear -XX%)

Key Thesis (2-3 sentences):
  [WHY this stock deserves this rating. Cite the 1-2 most compelling data points
   from the entire 0-16 analysis pipeline. Reference specific numbers.]

Primary Risk (2-3 sentences):
  [The single biggest threat to the thesis. Quantify the downside scenario.
   What would change the recommendation? Be specific.]

Catalyst Timeline (1-2 sentences):
  [When will the thesis be confirmed or refuted? Next earnings? Product launch?
   Regulatory decision? Give the investor a timeframe to watch.]
```

### Minimum Output for Step 17:
- Bull narrative: 3-5 sentences with EC citation and quantified catalyst
- Bear narrative: 3-5 sentences with EC citation and triple-hit chain
- Key Thesis: 2-3 sentences with specific numbers from pipeline
- Primary Risk: 2-3 sentences with quantified downside
- Catalyst Timeline: 1-2 sentences
- Total Step 17 analysis: ~400-600 words

</analysis_steps>

---

# Step 18: Pipeline Validation Checkpoint

<instructions>
Step 18 is a PROGRAMMATIC VALIDATION step. The LLM generates a Python validation script that checks cross-step data consistency across all HANDOFF files and engine outputs. This catches errors that propagate silently through the pipeline.

**Purpose**: Verify that numbers used in later steps actually match what was computed in earlier steps. Catch copy errors, stale data, and logic breaks.

**Execution**: LLM writes the validation code -> Python runs it -> outputs PASS/FAIL per check with specific values.
</instructions>

## 18a: Validation Checks

The validation script must verify ALL of the following:

### Data Chain Integrity (numbers match across steps)

| Check ID | Source | Target | Rule |
|----------|--------|--------|------|
| V01 | forecast_output.base.FY+1E.gaap_eps | valuation PE model input EPS | Must match within 1% |
| V02 | forecast_output.base.FY+1E.strict_fcf_B | DCF Stage 1 Year 1 FCF | Must match exactly |
| V03 | forecast_output.base.FY+5E.ebitda_B | EV/EBITDA model input EBITDA | Must match within 1% |
| V04 | valuation_params.wacc_pct | DCF output.key_assumptions.discount_rate_pct | Must match exactly |
| V05 | valuation_params.cash_B / debt_B | DCF bridge cash_B / debt_B | Must match exactly |
| V06 | forecast_output shares (ending FY+5E) | valuation shares_M | Must match within 2% |
| V07 | valuation PE target FY+5E price | scenario base target price | Must match within 5% |
| V08 | forecast_output bear/bull EPS | scenario bear/bull EPS used | Must match |

### Arithmetic Integrity (formulas computed correctly)

| Check ID | Rule |
|----------|------|
| A01 | EPS = NI / avg_shares (within 1%) |
| A02 | Strict FCF = OCF - CapEx - SBC (within 0.1B) |
| A03 | FCF Margin = FCF / Revenue (within 0.1%) |
| A04 | DCF equity = EV + cash - debt - minority (exact) |
| A05 | DCF per_share = equity / shares (within $0.01) |
| A06 | Total Return = (target + dividends - price) / price |
| A07 | Annualized = (1 + total)^(1/5) - 1 |

### Logical Consistency

| Check ID | Rule |
|----------|------|
| L01 | Bull EPS > Base EPS > Bear EPS (all years) |
| L02 | Bull PE >= Base PE >= Bear PE |
| L03 | Bull target > Base target > Bear target |
| L04 | Revenue growth decelerates or has justification for acceleration |
| L05 | If GM expanding, Services/mix shift narrative must exist |
| L06 | FCF margin stable or improving (not randomly volatile) |
| L07 | Shares declining (buyback) unless SBC dominates |
| L08 | Dividend per share non-decreasing (unless bear case) |

### Boundary / Sanity

| Check ID | Rule |
|----------|------|
| B01 | No negative PE used anywhere |
| B02 | WACC > terminal_growth (DCF validity) |
| B03 | FCF margin < 50% (physical ceiling for most companies) |
| B04 | Revenue CAGR 10yr < 20% (TAM reasonableness) |
| B05 | Target price within 0.3x - 3.0x of current price |
| B06 | Implied market cap < TAM ceiling |
| B07 | PEG < peg_ceiling for all scenarios |

## 18b: Validation Script Template

```python
"""
Step 18: Pipeline Validation Checkpoint
Auto-generated for {TICKER} on {date}
Reads: forecast_output.json, valuation_output.json, valuation_params.json, forecast_params.json
"""
import json
import sys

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
    forecast = load(f"{cache_dir}/{ticker.lower()}_forecast_params_forecast_output.json")
    valuation = load(f"{cache_dir}/{ticker.lower()}_valuation_params_valuation_output.json")
    val_params = load(f"{cache_dir}/{ticker.lower()}_valuation_params.json")
    fcast_params = load(f"{cache_dir}/{ticker.lower()}_forecast_params.json")

    base = forecast["base_case"]
    dcf = valuation["dcf_model"]
    pe = valuation["pe_model"]

    results = []
    print(f"\n{'='*60}")
    print(f"PIPELINE VALIDATION: {ticker}")
    print(f"{'='*60}")

    # ── V01: EPS chain ──
    print("\n  Data Chain Integrity:")
    fc_eps = base["FY+1E"]["nongaap_eps"]
    pe_eps = pe["per_year"]["FY+1E"]["nongaap_eps"]
    results.append(check("V01", "FY+1E EPS: forecast → PE model",
        abs(fc_eps - pe_eps) / fc_eps < 0.01,
        f"forecast={fc_eps:.2f}, PE_model={pe_eps:.2f}"))

    # ── V02: FCF chain ──
    fc_fcf = base["FY+1E"]["strict_fcf_B"]
    dcf_fcf = dcf["projection_table"][0]["fcf_B"]
    results.append(check("V02", "FY+1E FCF: forecast → DCF",
        abs(fc_fcf - dcf_fcf) < 0.1,
        f"forecast={fc_fcf:.2f}B, DCF={dcf_fcf:.2f}B"))

    # ── V04: WACC ──
    param_wacc = val_params["wacc_pct"]
    dcf_wacc = dcf["key_assumptions"]["discount_rate_pct"]
    results.append(check("V04", "WACC: params → DCF",
        param_wacc == dcf_wacc,
        f"params={param_wacc}%, DCF={dcf_wacc}%"))

    # ── V05: Cash/Debt ──
    results.append(check("V05", "Cash/Debt: params → DCF bridge",
        val_params["cash_B"] == dcf["valuation_bridge"]["cash_B"] and
        val_params["total_debt_B"] == dcf["valuation_bridge"]["debt_B"],
        f"Cash: {val_params['cash_B']}B, Debt: {val_params['total_debt_B']}B"))

    # ── A01: EPS articulation ──
    print("\n  Arithmetic Integrity:")
    for y in ["FY+1E", "FY+2E", "FY+3E", "FY+4E", "FY+5E"]:
        ni = base[y]["gaap_ni_B"]
        shares = (base[y]["begin_shares_M"] + base[y]["ending_shares_M"]) / 2
        calc_eps = ni * 1000 / shares  # B to M conversion
        actual_eps = base[y]["gaap_eps"]
        results.append(check(f"A01-{y}", f"EPS articulation {y}",
            abs(calc_eps - actual_eps) / actual_eps < 0.01,
            f"NI/shares={calc_eps:.2f}, reported={actual_eps:.2f}"))

    # ── A02: FCF articulation ──
    for y in ["FY+1E", "FY+2E", "FY+3E"]:
        ocf = base[y]["ocf_B"]
        capex = base[y]["capex_B"]
        sbc = base[y]["sbc_B"]
        calc_fcf = ocf - capex - sbc
        actual_fcf = base[y]["strict_fcf_B"]
        results.append(check(f"A02-{y}", f"FCF = OCF-CapEx-SBC {y}",
            abs(calc_fcf - actual_fcf) < 0.15,
            f"calc={calc_fcf:.2f}B, actual={actual_fcf:.2f}B"))

    # ── A04: DCF equity bridge ──
    ev = dcf["enterprise_value_B"]
    cash = dcf["valuation_bridge"]["cash_B"]
    debt = dcf["valuation_bridge"]["debt_B"]
    minority = dcf["valuation_bridge"].get("minority_interest_B", 0)
    calc_equity = ev + cash - debt - minority
    actual_equity = dcf["equity_value_B"]
    results.append(check("A04", "DCF equity = EV + cash - debt",
        abs(calc_equity - actual_equity) < 0.1,
        f"calc={calc_equity:.1f}B, actual={actual_equity:.1f}B"))

    # ── L01: Bull > Base > Bear ──
    print("\n  Logical Consistency:")
    if "bear_case" in forecast and "bull_case" in forecast:
        # Check last available year
        bear_keys = list(forecast["bear_case"].keys())
        bull_keys = list(forecast["bull_case"].keys())
        if bear_keys and bull_keys:
            last_bear_y = bear_keys[-1]
            last_bull_y = bull_keys[-1]
            bear_eps = forecast["bear_case"][last_bear_y]["gaap_eps"]
            bull_eps = forecast["bull_case"][last_bull_y]["gaap_eps"]
            base_eps = base["FY+5E"]["gaap_eps"]
            results.append(check("L01", "Bull EPS > Base > Bear",
                bull_eps > base_eps > bear_eps,
                f"Bull={bull_eps:.2f}, Base={base_eps:.2f}, Bear={bear_eps:.2f}"))

    # ── L07: Shares declining ──
    s_start = base["FY+1E"]["begin_shares_M"]
    s_end = base["FY+5E"]["ending_shares_M"]
    results.append(check("L07", "Shares declining (net buyback)",
        s_end < s_start,
        f"Start={s_start:.0f}M, End={s_end:.0f}M ({(s_end/s_start-1)*100:.1f}%)"))

    # ── B01: No negative PE ──
    print("\n  Boundary / Sanity:")
    pe_values = [pe["per_year"][y]["target_pe_nongaap"] for y in pe["per_year"]]
    results.append(check("B01", "No negative PE",
        all(p > 0 for p in pe_values),
        f"PE range: {min(pe_values):.1f}x - {max(pe_values):.1f}x"))

    # ── B02: WACC > terminal growth ──
    tg = val_params["terminal_growth_pct"]
    results.append(check("B02", "WACC > terminal growth",
        param_wacc > tg,
        f"WACC={param_wacc}% > g={tg}%"))

    # ── B03: FCF margin ceiling ──
    fcf_margins = [base[y]["strict_fcf_B"] / base[y]["revenue_B"] * 100
                   for y in ["FY+1E","FY+2E","FY+3E","FY+4E","FY+5E"]]
    results.append(check("B03", "FCF margin < 50%",
        all(m < 50 for m in fcf_margins),
        f"Range: {min(fcf_margins):.1f}% - {max(fcf_margins):.1f}%"))

    # ── B05: Target price sanity ──
    price = val_params["current_price"]
    dcf_target = dcf["dcf_per_share"]
    results.append(check("B05", "DCF target within 0.3x-3.0x current",
        0.3 * price <= dcf_target <= 3.0 * price,
        f"DCF=${dcf_target:.2f}, range=[${0.3*price:.0f}, ${3.0*price:.0f}]"))

    # ── Summary ──
    passed = sum(r for r in results)
    total = len(results)
    print(f"\n{'='*60}")
    print(f"  RESULT: {passed}/{total} checks passed")
    if passed == total:
        print(f"  STATUS: ALL PASS - Pipeline data integrity verified")
    else:
        print(f"  STATUS: {total-passed} FAILURES - Review required")
    print(f"{'='*60}")

    return passed == total

if __name__ == "__main__":
    ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    cache_dir = f"cache/{ticker}"
    run_validation(ticker, cache_dir)
```

## 18c: Execution Protocol

1. **LLM generates** the validation script tailored to available data (some checks may not apply if bear/bull not computed)
2. **Python runs** the script: `python validate_pipeline.py AAPL`
3. **If ALL PASS**: Pipeline is clean, proceed to report generation
4. **If any FAIL**:
   - Identify which step produced the wrong number
   - Trace back to parameter sheet or engine bug
   - Fix and re-run affected step
   - Re-validate until ALL PASS

## 18d: Output

```
HANDOFF_STEP18 = {
  "validation_date": "YYYY-MM-DD",
  "ticker": "XXXX",
  "checks_total": N,
  "checks_passed": N,
  "status": "ALL_PASS" | "FAILURES_FOUND",
  "failures": [
    {"check_id": "V02", "detail": "forecast FCF=120.9B but DCF used 119.5B"}
  ]
}
```

Only generate the final HTML report AFTER Step 18 passes.
