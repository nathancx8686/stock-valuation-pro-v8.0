# STEPS 13-16 — MULTI-MODEL VALUATION & TARGET PRICE
# Pipeline Position: Steps 13-16 of 18 (Valuation)
# Version: v10.0
# Architecture: DUAL-TRACK (LLM fills Parameter Sheet → Python valuation_engine.py computes → LLM interprets)

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL:
  1. HANDOFF_STEP13_PRE → company_type, model_weights, pe_percentiles, peers,
                          gaap_nongaap_ratio_historical, pe_anchor_range
  2. HANDOFF_STEP9_12   → base/bear/bull: gaap_eps_array, nongaap_eps_array,
                          strict_fcf_array_B, ebitda_array_B, ending_shares_array_M,
                          revenue arrays, dividend_per_share_fy5e
  3. HANDOFF_STEP12_5   → wacc, ke, terminal_growth_rate, implied_terminal_pe
  4. HANDOFF_STEP5      → revenue_ttm_B, pe percentiles, gaap_nongaap_ratio
  5. HANDOFF_STEP6      → cash, total_debt (for DCF equity bridge)
  6. forecast_output.json → full 5yr forecast from forecast_engine.py
  7. Current stock price  → from market data or cache
  8. 10-Year US Treasury  → current risk-free rate

FORBIDDEN:
  - LLM performing ANY arithmetic (all math is in valuation_engine.py)
  - Inventing EPS/FCF/EBITDA numbers (MUST read from forecast_output.json)
  - Using a single PE for all 5 forecast years
  - Mixing GAAP PE × Non-GAAP EPS (or reverse)
  - Skipping any of the 5 sanity anchors
  - Outputting target price without stating 10yr UST assumption
  - Using EV/EBITDA multiple derived from PE (must be independent)

OUTPUT CONTRACT:
  → 1 Valuation Parameter Sheet (LLM fills → saved as JSON)
  → 1 valuation_engine.py execution (Python computes all models + gates)
  → 1 Interpretive Report (LLM reads valuation_output.json verbatim)
  → 1 HANDOFF_STEP13_16 JSON

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating output, confirm internally:
  LOCK-13-1: EPS values in tables match forecast_output.json exactly (not re-estimated)?
  LOCK-13-2: PE anchors decline as growth decelerates (monotonic compression)?
  LOCK-13-3: 10yr UST rate explicitly stated with source and date?
  LOCK-13-4: EV/EBITDA multiple has independent justification (not derived from PE)?
  LOCK-13-5: Cash and debt from HANDOFF_STEP6 (not invented)?
  LOCK-13-6: All 5+1 sanity gates reported with PASS/FAIL?
  LOCK-13-7: Dual-path PE divergence checked (GAAP path vs Non-GAAP path)?
  LOCK-13-8: Target price has both nominal and PV (present value) versions?

ALL 8 must = YES. If any = NO → fix before proceeding.

---

## ANTI-DRIFT RULES

RULE-1 (Zero LLM Arithmetic):
  LLM fills the VALUATION PARAMETER SHEET (qualitative judgments → PE anchors, multiples).
  Python valuation_engine.py computes ALL derived values:
    DCF per share, PE target prices, EV/EBITDA targets, blended target,
    scenario returns, sanity gate pass/fail, TAM cap enforcement.
  LLM must NEVER compute target price = EPS × PE manually.
  LLM reads valuation_output.json and reports numbers VERBATIM.

RULE-2 (Data Chain Integrity):
  Every EPS, FCF, EBITDA, and share count used in valuation MUST come from
  forecast_output.json (output of forecast_engine.py).
  Cross-check: forecast_output.json → base_case → FY+1E → gaap_eps MUST match
  the number shown in TABLE 12.
  If any number differs → STOP and investigate. Do not proceed with mismatched data.

RULE-3 (PE Compression Path):
  PE anchors MUST decline as growth decelerates (unless growth re-accelerates).
  Each year's PE anchor must have a 1-sentence justification referencing:
    growth rate → historical percentile mapping → adjustments.
  The 5-factor framework (growth decay, interest rate, margin, moat, cycle) is the
  REASONING TOOL for setting PE anchors, not a formula the engine runs.

RULE-4 (Independent EV/EBITDA Multiple):
  EV/EBITDA target multiple MUST come from one of:
    (a) Company's own 5-year historical median EV/EBITDA
    (b) Peer group median EV/EBITDA
    (c) Industry standard range
  It must NOT be: PE multiple × some conversion factor.

RULE-5 (Low-Base Distortion):
  If FY0 GAAP EPS < $0.10 (near-zero or negative), the engine automatically
  flags this as "Turnaround" and suppresses percentage growth display.
  LLM must NOT write "EPS grew 4600%" — use absolute delta description instead.

---

## LAYER 1: VALUATION PARAMETER SHEET (LLM fills)

The LLM fills this parameter sheet using HANDOFF data and qualitative judgment.
Save as `cache/{TICKER}/{ticker}_valuation_params.json`.

```json
{
  "_comment": "{TICKER} Valuation Parameter Sheet for valuation_engine.py — v10.0",
  "_date": "YYYY-MM-DD",
  "_ticker": "{TICKER}",

  "ticker": "{TICKER}",
  "valuation_date": "YYYY-MM-DD",
  "current_price": 0.00,

  "company_type": 0,

  "interest_rate_10yr_ust": 0.0,
  "_ust_source": "Treasury.gov, dated YYYY-MM-DD",

  "pe_percentiles": {
    "p10": 0.0, "p25": 0.0, "p50": 0.0, "p75": 0.0, "p90": 0.0
  },
  "_pe_percentiles_source": "From HANDOFF_STEP5, 10yr cleaned GAAP PE",

  "pe_base_anchors": [0.0, 0.0, 0.0, 0.0, 0.0],
  "_pe_justification": {
    "FY+1E": "Growth X% → P[XX] range. UST X% → adj. Moat stable. Net: XXx",
    "FY+2E": "Growth decelerates to X% → P[XX]. Margin improving. Net: XXx",
    "FY+3E": "Growth X% → P[XX]. Net: XXx",
    "FY+4E": "Growth X% → P[XX]. Approaching mature. Net: XXx",
    "FY+5E": "Growth X% → terminal. Net: XXx"
  },

  "pe_bull_premium": 1.10,
  "pe_bear_discount": 0.85,
  "_pe_scenario_note": "Bull: PE × 1.10 reflects upside catalyst. Bear: PE × 0.85 reflects downside risk.",

  "gaap_nongaap_ratio_historical": 0.0,
  "fy0_gaap_eps_ttm": 0.0,

  "ev_ebitda_target_multiple": 0.0,
  "_ev_ebitda_justification": "Source: [5yr median / peer median / industry]. Value: XXx",

  "cash_B": 0.0,
  "total_debt_B": 0.0,
  "_cash_debt_source": "From HANDOFF_STEP6",

  "wacc_pct": 0.0,
  "ke_pct": 0.0,
  "terminal_growth_pct": 0.0,
  "_wacc_source": "From HANDOFF_STEP12_5",

  "peers": [
    {"name": "", "forward_pe": 0.0, "growth_pct": 0.0, "gm_pct": 0.0}
  ],

  "peg_ceiling": 1.8,
  "_peg_note": "Default 1.8. Raise to 2.0-2.5 for structural inflection with justification.",

  "tam_market_cap_ceiling_B": 10000,
  "_tam_note": "Physical market cap limit. $5T for mega-cap tech, $10T absolute ceiling.",

  "gdp_nominal_growth_pct": 4.5,

  "model_weights_override": null
}
```

### PE Anchor Derivation (5-Factor Framework)

For each forecast year, LLM derives the PE anchor using:

```
FY+[N]E PE Derivation:
  Base anchor:       P50 historical GAAP PE = [X]x (from HANDOFF_STEP5)
  Factor 1 — Growth: FY+N growth [Y]% maps to P[XX] → PE [Z]x
    (>30%=P60-P75 / 15-30%=P50-P65 / 8-15%=P35-P50 / 3-8%=P25-P40 / <3%=15-18x)
  Factor 2 — Rate:   10yr UST [R]% → [±W]% adjustment
    (<4%=0 / 4-4.5%=-3% / 4.5-5%=-7% / 5-5.5%=-15% / >5.5%=-20%)
  Factor 3 — Margin:  [GM/NM trend] → [±V]% adjustment
  Factor 4 — Moat:    [moat score change] → [±U]% adjustment
  Factor 5 — Cycle:   [industry position] → [±T]% adjustment
  ─────────────────────────────
  FY+NE PE anchor = [final]x
```

> **PE framework reference**: See `executors/pe-valuation-framework.md` SECTION 5-6 for full rules.
> **10 death rules**: Never mix GAAP PE × Non-GAAP EPS, never single PE for all years, etc.

---

## LAYER 2: CALCULATION ENGINE (Python executes)

After filling the parameter sheet, run:

```bash
python valuation_engine.py cache/{TICKER}/{ticker}_valuation_params.json \
                           cache/{TICKER}/{ticker}_forecast_params_forecast_output.json
```

The engine computes:
1. **PE Model** — Per-year: Non-GAAP EPS × PE anchor = target price (+ GAAP dual-path check)
2. **DCF Model** — PV(5yr Strict FCF) + PV(Terminal Value) → equity per share
3. **EV/EBITDA Model** — EBITDA × multiple → EV → equity per share
4. **Blending** — Company-type weights → blended 12-month target
5. **Sanity Gates** — 5 anchors + TAM cap + dual-PE audit → PASS/FAIL each
6. **Scenarios** — Bull/Base/Bear 5-year targets using forecast bear/bull EPS

Output saved to: `cache/{TICKER}/{ticker}_valuation_params_valuation_output.json`

---

## LAYER 3: INTERPRETIVE REPORT (LLM reads output, adds qualitative context)

After engine execution, LLM reads `valuation_output.json` and produces the report.
ALL numbers come from the JSON — LLM adds ONLY qualitative commentary.

### What LLM DOES in this layer:
- Explains WHY PE compression path makes sense given business trajectory
- Provides forensic commentary if dual-PE divergence > 15%
- Explains DCF terminal value sensitivity (TV is typically 70-80% of EV)
- Interprets sanity gate failures and suggests whether target should be adjusted
- Adds regime warning if structural inflection or cycle peak detected
- Provides qualitative peer comparison context

### What LLM does NOT do:
- Any arithmetic
- Adjust any number from the JSON
- Skip any section of the output format

---

## OUTPUT FORMAT

```
===================================================================
STEPS 13-16: MULTI-MODEL VALUATION REPORT
===================================================================

[Interest Rate Assumption — MANDATORY]
  10-Year US Treasury:   X.XX% (Source: ___, Date: YYYY-MM-DD)
  PE rate adjustment:    [description from engine output]

[Company Classification]
  Type [X]: [Name] (from Step 13 Pre)
  Model Weights: PE XX% + DCF XX% + EV/EBITDA XX%

---

[PE MODEL — Dynamic Per-Year] (from valuation_output.json → pe_model)

  | Year  | Non-GAAP EPS | Target PE | Target Price | PV Target | vs Current |
  |-------|-------------|-----------|-------------|-----------|-----------|
  | FY+1E | $X.XX       | XX.Xx     | $XXX.XX     | $XXX.XX   | +X.X%     |
  | FY+2E | $X.XX       | XX.Xx     | $XXX.XX     | $XXX.XX   | +X.X%     |
  | FY+3E | $X.XX       | XX.Xx     | $XXX.XX     | $XXX.XX   | +X.X%     |
  | FY+4E | $X.XX       | XX.Xx     | $XXX.XX     | $XXX.XX   | +X.X%     |
  | FY+5E | $X.XX       | XX.Xx     | $XXX.XX     | $XXX.XX   | +X.X%     |

  Dual-Path Audit:
    Path A (Non-GAAP): FY+5 target = $XXX
    Path B (GAAP):     FY+5 target = $XXX
    Avg Divergence:    X.X% [PASS/FAIL]
    [If FAIL: LLM explains source — SBC trend, M&A amortization, etc.]

  PE Compression Commentary:
    [LLM explains the PE decay path: why each year's PE makes sense
     given decelerating growth. Reference growth-PE mapping from Step 13 Pre.]

---

[DCF MODEL] (from valuation_output.json → dcf_model)

  PV(Stage 1 FCF):      $XXX.X B
  Terminal Value:        $X,XXX.X B
  PV(Terminal Value):    $X,XXX.X B  (XX% of Enterprise Value)
  Enterprise Value:      $X,XXX.X B
  + Cash:                $XX.X B
  - Debt:                $XX.X B
  Equity Value:          $X,XXX.X B
  DCF Per Share:         $XXX.XX

  Terminal Value Commentary:
    [LLM notes: TV is XX% of EV — typical range 65-85%. If >85%, terminal
     assumptions dominate and DCF should be weighted lower. If WACC or terminal
     growth changes ±0.5%, fair value swings ±$XX — DCF is directional, not precise.]

---

[EV/EBITDA MODEL] (from valuation_output.json → ev_ebitda_model)

  Near-Term (FY+1E):
    EBITDA:              $XXX.X B
    Target Multiple:     XX.Xx (Source: ___)
    Target EV:           $X,XXX B
    Equity Value:        $X,XXX B
    Per Share:           $XXX.XX

  Terminal (FY+5E):
    EBITDA:              $XXX.X B
    Per Share:           $XXX.XX

---

[BLENDED TARGET] (from valuation_output.json → blended)

  PE × XX% + DCF × XX% + EV/EBITDA × XX% = $XXX.XX
  vs Current Price: [+/-X.X]%
  Model Variance: X.X%
  Confidence: [HIGH / MODERATE / LOW / VERY LOW]
  [If TAM cap applied: "Target capped from $XXX to $XXX due to market cap ceiling"]

---

[SANITY GATES — 5+1 Anchors] (from valuation_output.json → sanity_gates)

  | Anchor | Name                  | Value                    | Result |
  |--------|-----------------------|--------------------------|--------|
  | 1      | Historical Percentile | PE X.Xx at P[XX]         | PASS/FAIL |
  | 2      | PEG Ratio             | PEG = X.XX               | PASS/FAIL |
  | 3      | Peer Relative         | +/-X% vs peer avg X.Xx   | PASS/FAIL |
  | 4      | DCF Implied Growth    | Implied g = X.X%         | PASS/FAIL |
  | 5      | TAM / Market Cap      | MCap $X,XXXB, EV/Rev X.Xx | PASS/FAIL |
  | D-PE   | GAAP/NG Divergence    | Avg divergence X.X%      | PASS/FAIL |
  | Overall |                      |                          | X/6 PASS |

  [If ANY gate FAILS: LLM explains the failure and whether the target
   should be adjusted or if the failure is acceptable with justification.]

---

[5-YEAR SCENARIOS] (from valuation_output.json → scenarios)

  | Scenario | FY+5 EPS | FY+5 PE | 5-Yr Target | Total Return | Annualized |
  |----------|----------|---------|-------------|-------------|-----------|
  | Bull     | $X.XX    | XX.Xx   | $XXX        | +XX.X%      | +X.X%/yr  |
  | Base     | $X.XX    | XX.Xx   | $XXX        | +XX.X%      | +X.X%/yr  |
  | Bear     | $X.XX    | XX.Xx   | $XXX        | -XX.X%      | -X.X%/yr  |

---

[LOW-BASE DISTORTION CHECK] (if applicable)

  FY0→FY+1 EPS: [from eps_growth_fy0_fy1 in output]
  [If turnaround: "Percentage growth suppressed due to near-zero base.
   Focus on absolute EPS improvement: +$X.XX"]

---

[VALUATION SUMMARY]

  12-Month Target (Blended): $XXX.XX (+/-X.X% vs current $XXX.XX)
  DCF Intrinsic Value:       $XXX.XX
  5-Year Base Target:        $XXX.XX (X.X% annualized)
  Confidence:                [HIGH/MODERATE/LOW]
  Sanity Gates:              X/6 PASS

===================================================================
```

---

## COMPLETION GATE

```
[STEPS 13-16 COMPLETE — MULTI-MODEL VALUATION]

Parameter Sheet:
  All values from HANDOFF chain (not invented): [Y/N]
  PE anchors decline with growth: [Y/N]
  10yr UST stated with source: [Y/N]
  EV/EBITDA multiple independently sourced: [Y/N]

Calculation Engine:
  valuation_engine.py executed: [Y/N]
  Output file exists: [Y/N]

Interpretive Report:
  All numbers from valuation_output.json: [Y/N]
  No LLM arithmetic performed: [Y/N]
  PE compression commentary: [Y/N]
  DCF TV sensitivity noted: [Y/N]

Sanity Gates: [X/6 PASS]
  Failed gates: [list + explanation]

Dual-Track: LLM filled parameters [Y/N] | Engine computed outputs [Y/N]
```

---

## HANDOFF_STEP13_16

```json
{
  "ticker": "{TICKER}",
  "valuation_date": "YYYY-MM-DD",
  "current_price": 0.00,

  "target_12m_blended": 0.00,
  "target_12m_vs_current_pct": 0.0,
  "target_5yr_base_nominal": 0.00,
  "target_5yr_base_annualized_pct": 0.0,

  "pe_target_12m": 0.00,
  "dcf_intrinsic": 0.00,
  "ev_ebitda_target": 0.00,

  "model_weights": {"PE": 0.0, "DCF": 0.0, "EV_EBITDA": 0.0},
  "model_confidence": "MODERATE",
  "model_variance_pct": 0.0,

  "sanity_gates_overall": "X/6 PASS",
  "sanity_gates_all_pass": false,
  "tam_cap_applied": false,

  "dual_pe_divergence_pct": 0.0,
  "dual_pe_verdict": "PASS",

  "scenarios": {
    "bull": {"fy5_target": 0.0, "annualized_pct": 0.0},
    "base": {"fy5_target": 0.0, "annualized_pct": 0.0},
    "bear": {"fy5_target": 0.0, "annualized_pct": 0.0}
  },

  "interest_rate_10yr_ust": 0.0,
  "company_type": 0,

  "pe_anchors_used": [0.0, 0.0, 0.0, 0.0, 0.0],
  "ev_ebitda_multiple_used": 0.0,
  "wacc_used_pct": 0.0,
  "terminal_growth_used_pct": 0.0
}
```

→ HANDOFF_STEP13_16 consumed by:
  Step 17 (Scenarios + Total Return + Conclusion — growth→PE percentile mapping)
  Step 18 (Pipeline Validation — validate_pipeline.py cross-step integrity check)

**Next Step**: Step 17 (Scenario Analysis) → Step 18 (Pipeline Validation)
