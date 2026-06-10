# STEPS 13-16 — MULTI-MODEL VALUATION & TARGET PRICE
# Pipeline Position: Steps 13-16 of 18 (Valuation)
# Version: v11.0
# STATUS: REFERENCE DOCUMENT — Not directly executed. See split executors:
#   - step-13-fill-params.md (Call 1: param filling)
#   - step-14-industry-analysis.md (Call 3: industry analysis, parallel with engine)
#   - step-15-model-interpretation.md (Call 4: model interpretation, after engine)
#   - master-orchestrator.md Phase 4a-4e for execution flow
# Architecture: ROUTING-DRIVEN (Step 0 type → routing config → type-specific models → engine computes)

---

## v11.0 KEY CHANGES

1. **Models are type-routed**: Step 0 detected company type → `config/valuation_routing.json` defines which models to run
2. **10 model functions**: PE, FCF, DCF, EV/EBITDA, EV/Revenue, DDM, P/TBV, P/FFO, Dividend_Yield, NAV, Cash_Runway
3. **Dynamic blending**: `blend_models_dynamic()` uses type-specific weights, auto-excludes invalid models
4. **Required analysis**: Each type has 6-7 mandatory analysis points from routing config — LLM MUST address each
5. **Parameter sheet is type-specific**: Only fill params for models active for this type

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL:
  1. cache/{TICKER}/step0_data.json → `company_type` block (type_id, routing, required_analysis)
  2. HANDOFF_STEP13_PRE → confirmed company_type, models, pe_anchor_selected, peers, excluded_models
  3. HANDOFF_STEP9_12   → base/bear/bull forecasts (EPS, FCF, EBITDA, Revenue, Shares)
  4. HANDOFF_STEP12_5   → wacc, ke, terminal_growth_rate
  5. HANDOFF_STEP5      → pe_percentiles, gaap_nongaap_ratio
  6. HANDOFF_STEP6      → cash, total_debt, equity, TBV (if bank)
  7. HANDOFF_STEP7      → OCF, FCF, dividends, SBC
  8. forecast_output.json → full 5yr forecast from forecast_engine.py
  9. Current stock price + 10-Year US Treasury rate

FORBIDDEN:
  - LLM performing ANY arithmetic (all math in valuation_engine.py)
  - Running models NOT in the routing config for this type
  - Using a single PE for all 5 forecast years (if PE model is active)
  - Mixing GAAP PE × Non-GAAP EPS
  - Skipping required_analysis points from routing config
  - Outputting target price without stating 10yr UST assumption

OUTPUT CONTRACT:
  → 1 Type-specific Parameter Sheet (JSON)
  → 1 valuation_engine.py execution
  → 1 Interpretive Report with required_analysis + model commentary
  → 1 HANDOFF_STEP13_16 JSON

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating output, confirm internally:
  LOCK-13-1: Company type matches Step 13-Pre confirmation?
  LOCK-13-2: Only filling params for models active for this type?
  LOCK-13-3: 10yr UST rate explicitly stated with source?
  LOCK-13-4: All EPS/FCF/EBITDA values from forecast_output.json (not invented)?
  LOCK-13-5: Cash and debt from HANDOFF_STEP6?
  LOCK-13-6: ALL required_analysis points from routing config addressed in report?
  LOCK-13-7: If PE model active: anchors decline with growth + dual-path checked?
  LOCK-13-8: Target price has both nominal and PV versions?

ALL 8 must = YES. If any = NO → fix before proceeding.

---

## ANTI-DRIFT RULES

RULE-1 (Zero LLM Arithmetic):
  LLM fills the PARAMETER SHEET (qualitative judgments → anchors, multiples).
  Python valuation_engine.py computes ALL derived values.
  LLM reads valuation_output.json and reports numbers VERBATIM.

RULE-2 (Type-Routed Models Only):
  If routing config says `excluded_models: ["DCF"]`, do NOT fill DCF params.
  If routing config says `models: {"PE": {...}, "EV_EBITDA": {...}}`, ONLY fill PE + EV params.
  The engine will skip any model without required params.

RULE-3 (Data Chain Integrity):
  Every number in the param sheet MUST trace to a HANDOFF or forecast_output.json.
  If any number differs from source → STOP and investigate.

RULE-4 (Independent Multiples):
  Each model's target multiple must have its own justification.
  EV/EBITDA must NOT be derived from PE. P/FFO must NOT be derived from PE.

RULE-5 (Required Analysis Enforcement):
  Read `required_analysis` from HANDOFF_STEP13_PRE (sourced from routing config).
  Each point MUST appear as a paragraph in the Interpretive Report.
  If data is insufficient for a point, state what's missing and give best-available assessment.

---

## LAYER 1: PARAMETER SHEET (Type-Specific)

Fill ONLY the params relevant to your type's active models.
Save as `cache/{TICKER}/{ticker}_valuation_params.json`.

### Common Fields (ALL types)

```json
{
  "ticker": "{TICKER}",
  "valuation_date": "YYYY-MM-DD",
  "current_price": 0.00,
  "company_type": "insurance_financial",
  "company_type_int": 6,
  "interest_rate_10yr_ust": 0.0,
  "cash_B": 0.0,
  "total_debt_B": 0.0,
  "shares_M": 0.0,
  "wacc_pct": 0.0,
  "ke_pct": 0.0,
  "terminal_growth_pct": 0.0,
  "peers": [{"name": "", "forward_pe": 0.0, "growth_pct": 0.0, "gm_pct": 0.0}],
  "peg_ceiling": 1.8,
  "tam_market_cap_ceiling_B": 10000,
  "gdp_nominal_growth_pct": 4.5,
  "model_weights_override": null
}
```

### PE Model Params (Types 1,2,3,6,7,8,10,11,12)

```json
{
  "pe_percentiles": {"p10": 0, "p25": 0, "p50": 0, "p75": 0, "p90": 0},
  "pe_base_anchors": [0, 0, 0, 0, 0],
  "pe_bull_premium": 1.10,
  "pe_bear_discount": 0.85,
  "gaap_nongaap_ratio_historical": 0.0,
  "fy0_gaap_eps_ttm": 0.0
}
```

### DCF Model Params (Types 1,2,3,4,8,11)

```json
{
  "dcf_stage2_decay_factor": 0.80,
  "minority_interest_B": 0.0,
  "dcf_historical_actuals": null
}
```

### EV/EBITDA Model Params (Types 1,2,3,6,8,10,11,12)

```json
{
  "ev_ebitda_target_multiple": 0.0,
  "_ev_ebitda_justification": "Source: [5yr median / peer / industry]"
}
```

### EV/Revenue Model Params (Type 4: pre-profit)

```json
{
  "ev_revenue_target_multiple": 0.0,
  "_ev_revenue_justification": "Source: [peer comparison / growth-adjusted]"
}
```

### DDM Model Params (Type 10: utility)

```json
{
  "current_dps": 0.0,
  "dividend_growth_pct": 0.0,
  "ddm_stage1_growth_pct": null,
  "ddm_stage2_growth_pct": null
}
```

### P/TBV Model Params (Type 7: bank)

```json
{
  "tbv_per_share": 0.0,
  "ptbv_target_multiple": 0.0,
  "roe_pct": 0.0,
  "tbv_growth_pct": null
}
```

### P/FFO Model Params (Type 5: REIT)

```json
{
  "ffo_per_share": 0.0,
  "pffo_target_multiple": 0.0,
  "affo_per_share": null,
  "ffo_growth_pct": null
}
```

### Dividend Yield Model Params (Type 5: REIT)

```json
{
  "current_dps": 0.0,
  "target_dividend_yield_pct": 0.0,
  "dps_growth_pct": null
}
```

### NAV Model Params (Type 5: REIT)

```json
{
  "noi_B": 0.0,
  "cap_rate_pct": 0.0,
  "other_assets_B": 0.0
}
```

### Cash Runway Model Params (Type 9: biotech)

```json
{
  "quarterly_burn_B": 0.0,
  "pipeline_rnpv_per_share": null
}
```

### FCF Yield Model Params (optional, any type)

```json
{
  "fcf_yield_anchors": [0, 0, 0, 0, 0],
  "historical_pfcf_median": null,
  "ltm_fcf_growth_pct": null
}
```

---

## PE Anchor Derivation (5-Factor Framework — only if PE model is active)

For each forecast year, derive PE anchor using:

```
FY+[N]E PE Derivation:
  Base anchor:       P50 historical GAAP PE = [X]x (from HANDOFF_STEP5)
  Factor 1 — Growth: FY+N growth [Y]% → PE [Z]x
  Factor 2 — Rate:   10yr UST [R]% → [±W]% adjustment
  Factor 3 — Margin:  trend → [±V]% adjustment
  Factor 4 — Moat:    score → [±U]% adjustment
  Factor 5 — Cycle:   position → [±T]% adjustment
  ─────────────────────────────
  FY+NE PE anchor = [final]x (must be within routing config anchor_range)
```

> **PE framework reference**: See `executors/pe-valuation-framework.md` for full rules.

---

## LAYER 2: CALCULATION ENGINE (Python executes)

```bash
python valuation_engine.py cache/{TICKER}/{ticker}_valuation_params.json \
                           cache/{TICKER}/{ticker}_forecast_params_forecast_output.json
```

The engine dynamically runs ONLY the models for this company type:
- Reads `company_type` from params → loads routing config
- Skips models in `excluded_models`
- Skips models without required params
- Blends active models using type-specific weights
- Runs sanity gates (PE-specific gates skipped if PE not active)

Output saved to: `cache/{TICKER}/{ticker}_valuation_params_valuation_output.json`

---

## LAYER 3: INTERPRETIVE REPORT (LLM ANALYSIS ZONE)

After engine execution, LLM reads `valuation_output.json` and produces the report.
ALL numbers come from the JSON — LLM adds ONLY qualitative commentary.

**THIS IS THE LLM'S MOST IMPORTANT OUTPUT IN STEPS 13-16.**
Token budget: ~20% tables (copy from JSON), ~80% interpretive analysis.

### Section A: Required Analysis Points (from routing config)

Read `required_analysis` from HANDOFF_STEP13_PRE. Write 2-4 sentences for EACH point.

Example for insurance_financial:
1. Combined ratio analysis: [2-4 sentences with data]
2. Float economics: [2-4 sentences]
3. Reserve adequacy: [2-4 sentences]
4. Expense ratio advantage: [2-4 sentences]
5. ROE decomposition: [2-4 sentences]
6. Catastrophe exposure: [2-4 sentences]

**If data is insufficient**: State what's missing and provide best-available assessment.

### Section B: Per-Model Commentary (for each active model)

For each model that ran, write 2-3 sentences of interpretation:

**PE Model** (if active):
- PE compression path rationale: WHY does PE decay match growth deceleration?
- Dual-path audit: If divergence > 10%, explain source (SBC, M&A, one-time items)

**DCF Model** (if active):
- TV as % of EV — if >85% flag as "terminal-assumption-heavy"
- Sensitivity: "±0.5% WACC → ±$X/share" and "±0.5% terminal g → ±$X/share"

**EV/EBITDA Model** (if active):
- Multiple justification: vs historical median, vs peers, vs industry

**Type-Specific Models** (DDM, P/TBV, P/FFO, NAV, EV/Revenue, Cash_Runway):
- State the key assumption driving the valuation
- Compare to market's implied multiple/yield

### Section C: Sanity Gate Interpretation (if gates ran)

1-2 sentences per FAIL gate:
- Root cause of failure
- Should target be adjusted? By how much? Or is failure acceptable?

### Section D: Valuation Synthesis (MANDATORY — 4-6 sentences)

- Do the models converge or diverge? What does variance tell us?
- Which model is most reliable for THIS company type and why?
- Biggest assumption risk to target price
- Current price vs target — is the market pricing something we're missing?
- Cite at least 1 earnings call data point

### Minimum Output:
- Section A: 6-7 paragraphs (one per required_analysis point) → ~400-600 words
- Section B: 2-3 sentences per active model → ~150-300 words
- Section D: 4-6 sentences → ~100-150 words
- **Total: ~700-1100 words of interpretive analysis**
- At least 1 EC citation

---

## OUTPUT FORMAT

```
===================================================================
STEPS 13-16: MULTI-MODEL VALUATION REPORT
===================================================================

[Interest Rate Assumption]
  10-Year US Treasury:   X.XX% (Source: ___, Date: YYYY-MM-DD)

[Company Type & Models]
  Type:       [type_id] — [label]
  Active:     [Model1] XX% + [Model2] XX% + [Model3] XX%
  Excluded:   [list] — Reason: [from routing config]

---

[SECTION A: Type-Specific Analysis]

  1. [required_analysis point 1 title]
     [2-4 sentences of analysis with data]

  2. [required_analysis point 2 title]
     [2-4 sentences]

  ... (all 6-7 points)

---

[SECTION B: Model Results & Commentary]

  [For each active model — copy key numbers from JSON, add 2-3 sentences]

  [MODEL 1: {name}]
    Key output: [from JSON]
    Commentary: [2-3 sentences]

  [MODEL 2: {name}]
    ...

---

[BLENDED TARGET]
  [Model1] × XX% + [Model2] × XX% + ... = $XXX.XX
  vs Current Price: [+/-X.X]%
  Confidence: [HIGH / MODERATE / LOW / VERY LOW]
  Model Variance: X.X%

---

[SANITY GATES] (if applicable)
  | Anchor | Name | Value | Result |
  ...
  [Commentary on any FAIL gates]

---

[5-YEAR SCENARIOS] (if applicable — only for PE-based types)
  | Scenario | FY+5 EPS | FY+5 PE | 5-Yr Target | Annualized |
  | Bull     | ...      | ...     | ...         | ...        |
  | Base     | ...      | ...     | ...         | ...        |
  | Bear     | ...      | ...     | ...         | ...        |

---

[SECTION D: VALUATION SYNTHESIS]
  [4-6 sentences: convergence/divergence, most reliable model, biggest risk,
   market pricing assessment, EC citation]

---

[SUMMARY]
  Blended Target (12m):     $XXX.XX (+/-X.X% vs current $XXX.XX)
  Most Reliable Model:      [name] — because [1 sentence]
  5-Year Base Target:       $XXX.XX (X.X% annualized) [if applicable]
  Confidence:               [HIGH/MODERATE/LOW]
  Sanity Gates:             X/6 PASS [if applicable]

===================================================================
```

---

## TYPE-SPECIFIC QUICK REFERENCE

### Types 1, 2, 8, 11 (Tech/Consumer/Pharma/Platform): Standard 3-Model
- PE + DCF + EV/EBITDA → standard report format
- Fill all PE, DCF, EV params

### Type 3 (Cyclical): Mid-Cycle Focus
- EV/EBITDA (primary) + PE (mid-cycle normalized) + DCF
- PE must use **normalized** (mid-cycle average) earnings, not peak/trough
- EV/EBITDA primary because it smooths earnings volatility

### Type 4 (Pre-Profit): Revenue-Based
- EV/Revenue + DCF (to profitability)
- NO PE, NO EV/EBITDA (no meaningful earnings/EBITDA)
- DCF must project path to profitability with high WACC buffer

### Type 5 (REIT): Income-Based
- P/FFO + Dividend Yield + NAV
- NO PE, NO DCF (regulated structure makes these misleading)
- Need: ffo_per_share, affo_per_share, current_dps, noi_B, cap_rate_pct

### Type 6 (Insurance): Float-Adjusted
- PE + EV/EBITDA (NO DCF — float inflates OCF)
- PE anchor range 8-20x, lower than tech due to regulated returns
- Analysis must address combined ratio, float economics, reserve adequacy

### Type 7 (Bank): Book Value Anchor
- P/TBV + PE (NO DCF, NO EV/EBITDA)
- Need: tbv_per_share, roe_pct
- Justified P/TBV = (ROE - g) / (COE - g) — compare to target multiple

### Type 9 (Biotech Pre-Revenue): Binary Bet
- Pipeline rNPV + Cash Runway (all other models excluded)
- Need: quarterly_burn_B, pipeline_rnpv_per_share
- Focus on binary event calendar, dilution risk, floor value = cash/share

### Type 10 (Utility): Yield Play
- DDM + PE + EV/EBITDA (NO DCF — regulated ROE cap makes DCF misleading)
- Need: current_dps, dividend_growth_pct
- DDM is primary model — utility = bond proxy with growth

### Type 12 (Conglomerate): Sum-of-Parts
- SOTP + PE + EV/EBITDA (NO DCF — consolidated cash flows mask segment value)
- SOTP requires per-segment valuation (done qualitatively by LLM, not in engine)
- Engine runs PE + EV/EBITDA; LLM does SOTP analysis in Section A

---

## COMPLETION GATE

```
[STEPS 13-16 COMPLETE — MULTI-MODEL VALUATION]

Type Routing:
  Company type: [type_id] (confirmed in Step 13-Pre): [Y/N]
  Active models match routing config: [Y/N]
  Excluded models respected: [Y/N]

Parameter Sheet:
  All values from HANDOFF chain (not invented): [Y/N]
  Only type-relevant params filled: [Y/N]
  10yr UST stated with source: [Y/N]

Calculation Engine:
  valuation_engine.py executed: [Y/N]
  Output file exists: [Y/N]

Interpretive Report:
  All numbers from valuation_output.json: [Y/N]
  No LLM arithmetic performed: [Y/N]
  All required_analysis points addressed: [Y/N] (count: X/Y)
  Per-model commentary written: [Y/N]
  Valuation Synthesis (4-6 sentences): [Y/N]
  EC citation in report: [Y/N]
  Total interpretive text >= 700 words: [Y/N]

--- ANALYSIS CHECKS ---
  LOCK-13-A1: All required_analysis points have 2-4 sentence paragraphs?  [Y/N]
  LOCK-13-A2: Each active model has 2-3 sentence commentary?              [Y/N]
  LOCK-13-A3: Every FAIL gate has root cause + recommendation?            [Y/N]
  LOCK-13-A4: Synthesis identifies most reliable model + biggest risk?    [Y/N]
  LOCK-13-A5: At least 1 EC citation in interpretive sections?            [Y/N]
  LOCK-13-A6: Total interpretive text >= 700 words?                       [Y/N]

Dual-Track: LLM filled parameters [Y/N] | Engine computed outputs [Y/N]
```

---

## HANDOFF_STEP13_16

```json
{
  "ticker": "{TICKER}",
  "valuation_date": "YYYY-MM-DD",
  "current_price": 0.00,
  "company_type_id": "insurance_financial",
  "company_type_int": 6,

  "active_models": ["PE", "EV_EBITDA"],
  "excluded_models": ["DCF"],

  "model_prices": {
    "PE": 0.00,
    "EV_EBITDA": 0.00
  },

  "blended_target": 0.00,
  "blended_vs_current_pct": 0.0,
  "model_confidence": "MODERATE",
  "model_variance_pct": 0.0,
  "weights_used": {"PE": 0.60, "EV_EBITDA": 0.40},

  "sanity_gates_overall": "X/6 PASS",
  "sanity_gates_all_pass": false,

  "scenarios": {
    "bull": {"fy5_target": 0.0, "annualized_pct": 0.0},
    "base": {"fy5_target": 0.0, "annualized_pct": 0.0},
    "bear": {"fy5_target": 0.0, "annualized_pct": 0.0}
  },

  "interest_rate_10yr_ust": 0.0,
  "most_reliable_model": "PE",
  "biggest_assumption_risk": ""
}
```

→ HANDOFF_STEP13_16 consumed by:
  Step 17 (Scenarios + Total Return + Conclusion)
  Step 18 (Pipeline Validation — cross-step integrity check)

**Next Step**: Step 17 (Scenario Analysis) → Step 18 (Pipeline Validation)
