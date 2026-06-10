# STEP 13 PRE — COMPANY TYPE CONFIRMATION & MODEL SETUP
# Pipeline Position: Step 13-Pre of 18 (Valuation Setup)
# Version: v11.0
# Architecture: Step 0 auto-detects type → LLM CONFIRMS/ADJUSTS → feeds valuation_engine.py

---

## v11.0 KEY CHANGE

Step 0 (`step0_prepare.py`) already auto-detected `company_type` using sector/industry + financial metrics.
This step does NOT re-detect from scratch. Instead:
1. READ the Step 0 detection result
2. CONFIRM or ADJUST with qualitative evidence (moat, business model, cycle)
3. Fill peer group + PE anchors (quantitative)
4. Output HANDOFF_STEP13_PRE for valuation_engine.py

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL:
  1. cache/{TICKER}/step0_data.json → `company_type` block (type_id, confidence, routing, extra_data)
  2. HANDOFF_STEP5  → pe_p10/p25/p50/p75/p90, gaap_nongaap_ratio_5yr_median, revenue_cagr_5yr
  3. HANDOFF_STEP7  → ttm_ocf, fcf_margin_pct, ttm_sbc_revenue_pct
  4. HANDOFF_STEP8  → financial_health_class
  5. HANDOFF_STEP3  → moat_score, moat_dimensions
  6. HANDOFF_STEP1_2 → revenue_segments, recurring_revenue_pct, customer_concentration
  7. cache/{TICKER}/analyst_estimates.json → FY+1/+2 consensus growth

FORBIDDEN:
  - Ignoring Step 0 detection and classifying from scratch
  - Changing type without citing specific contradicting data
  - Selecting models not in the routing config for this type
  - Assigning PE range outside routing config anchor_range without justification

OUTPUT CONTRACT:
  → 1 Confirmation/Adjustment + 1 Peer Group + 1 PE Anchor + 1 HANDOFF JSON
  → If Step 0 confidence = HIGH and no contradicting data → CONFIRM without lengthy re-analysis
  → If Step 0 confidence = MEDIUM/LOW → provide 2-3 sentences of adjustment rationale

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating output, confirm internally:
  LOCK-13P-1: Step 0 type_id read and acknowledged?
  LOCK-13P-2: If overriding Step 0, specific contradicting evidence cited?
  LOCK-13P-3: Peer group has 2-3 companies with forward PE, growth, and GM?
  LOCK-13P-4: PE anchor within routing config range (or justification for exceeding)?
  LOCK-13P-5: Model weights match routing config (no manual override unless justified)?

ALL 5 must = YES. If any = NO → fix before proceeding.

---

## CONFIRMATION LOGIC

### Case 1: Step 0 Confidence = HIGH
→ Simply confirm. State: "Step 0 detected [type]. Confirmed based on [1-2 data points]."
→ Proceed directly to peer group and PE anchors.
→ Budget: ~200 words for this section.

### Case 2: Step 0 Confidence = MEDIUM
→ Check if qualitative data (moat, business model) aligns.
→ If aligned: confirm with brief note.
→ If misaligned: adjust with 2-3 sentences citing specific data.
→ Budget: ~300 words.

### Case 3: Step 0 Confidence = LOW or type_id = "fallback"
→ Full classification required using decision matrix below.
→ Budget: ~500 words.

---

## DECISION MATRIX (use only if Case 3, or to validate Case 2)

| Question | Value | Source | Implication |
|----------|-------|--------|------------|
| Revenue growth rate (TTM)? | ___% | step0_data.json | Growth tier |
| Revenue growth FY+1E consensus? | ___% | analyst_estimates | Trajectory |
| Profitability? | GAAP / Non-GAAP / Loss | step0_data.json | Model selection |
| Gross margin? | ___% | step0_data.json | Cost structure |
| OCF/NI ratio? | ___x | step0_data.json | Cash quality |
| Dividend yield? | ___% | step0_data.json | Income vs growth |
| Sector / Industry? | ___ | profile | Structural classification |

---

## ROUTING CONFIG REFERENCE

The routing config (`config/valuation_routing.json`) defines for each type:
- **models**: which models to use + weight + anchor_range
- **excluded_models**: which models are invalid for this type (and why)
- **required_analysis**: 6-7 analysis points the LLM MUST address in Steps 13-16

Step 0 already embedded `routing` in step0_data.json. READ IT — do not re-derive.

### 12 Types Quick Reference

| ID | Type | Primary Models | Excluded |
|----|------|---------------|----------|
| 1 | tech_growth | PE 40% + DCF 35% + EV/EBITDA 25% | — |
| 2 | consumer_stable | PE 45% + DCF 30% + EV/EBITDA 25% | — |
| 3 | cyclical | EV/EBITDA 45% + PE 35% + DCF 20% | — |
| 4 | pre_profit | EV/Revenue 50% + DCF 50% | PE, EV/EBITDA |
| 5 | reit | P/FFO 40% + Div Yield 30% + NAV 30% | PE, DCF |
| 6 | insurance_financial | PE 60% + EV/EBITDA 40% | DCF |
| 7 | bank | P/TBV 50% + PE 50% | DCF, EV/EBITDA |
| 8 | pharma | DCF 40% + PE 35% + EV/EBITDA 25% | — |
| 9 | biotech_prerevenue | Pipeline rNPV 60% + Cash Runway 40% | PE, DCF, EV/EBITDA, EV/Rev |
| 10 | utility | DDM 40% + PE 35% + EV/EBITDA 25% | DCF |
| 11 | asset_light_platform | PE 40% + DCF 35% + EV/EBITDA 25% | — |
| 12 | conglomerate | SOTP 50% + PE 30% + EV/EBITDA 20% | DCF |

---

## PEER GROUP (fill for all cases)

Identify 2-3 closest peers. Use analyst_estimates.json or web data.

| Peer | Forward PE | Growth % | GM % | Revenue ($B) |
|------|-----------|---------|------|-------------|
| ___ | ___x | ___% | ___% | $___ |
| ___ | ___x | ___% | ___% | $___ |
| ___ | ___x | ___% | ___% | $___ |

For types where PE is excluded (REIT, biotech), use type-appropriate peer multiples instead:
- REIT: P/FFO, AFFO yield
- Bank: P/TBV, ROE
- Biotech: Pipeline value per share, cash per share

---

## PE ANCHOR RANGE (or type-appropriate multiple)

From routing config `anchor_range` + historical percentile data (HANDOFF_STEP5):
- Config range: [low, high]
- Historical P25/P50/P75: from Step 5 PE channel
- Growth-PE mapping: at FY+1E growth → what PE is justified?

**Final PE anchor**: LLM selects within config range, citing:
1. Historical percentile position
2. Growth rate vs peers
3. Interest rate environment (10yr UST)

For non-PE types, fill type-appropriate anchors:
- REIT: P/FFO target range
- Bank: P/TBV target range
- Utility: DDM discount rate + dividend growth rate
- Pre-profit: EV/Revenue target range

---

## EXTRA DATA CHECK

If step0_data.json `extra_data.missing` is non-empty:
→ List what's missing and how it affects analysis quality
→ Note which required_analysis points may be weakened
→ Do NOT block valuation — proceed with available data, flag limitations

---

## OUTPUT FORMAT

```
===================================================================
STEP 13 PRE: Company Type Confirmation
===================================================================

Step 0 Detection:   [type_id] — [label] (confidence: [HIGH/MEDIUM/LOW])
LLM Confirmation:   [CONFIRMED / ADJUSTED to ___]
Adjustment Reason:  [If adjusted: 2-3 sentences. If confirmed: "N/A"]

Models (from routing config):
  [Model 1]: Weight XX% — Range [low, high]
  [Model 2]: Weight XX% — Range [low, high]
  [Model 3]: Weight XX% — Range [low, high]
  Excluded: [list] — Reason: [from config]

PE/Multiple Anchor: [value]x — Based on: [historical pctile + growth + rates]

Peer Group:
  [Peer A]: growth X%, GM X%, Forward PE Xx
  [Peer B]: growth X%, GM X%, Forward PE Xx
  [Peer C]: growth X%, GM X%, Forward PE Xx

Extra Data Gaps:    [None / list of missing files and impact]
===================================================================
```

---

## HANDOFF_STEP13_PRE

```json
{
  "ticker": "{TICKER}",
  "company_type_id": "insurance_financial",
  "company_type_int": 6,
  "company_type_label": "...",
  "step0_detection_confirmed": true,
  "adjustment_reason": null,
  "models": {
    "PE": {"weight": 60, "anchor_low": 8, "anchor_high": 20},
    "EV_EBITDA": {"weight": 40, "multiple_low": 8, "multiple_high": 14}
  },
  "excluded_models": ["DCF"],
  "pe_anchor_selected": 15.0,
  "pe_percentiles": {"p10": 0.0, "p25": 0.0, "p50": 0.0, "p75": 0.0, "p90": 0.0},
  "gaap_nongaap_ratio_historical": 0.987,
  "cycle_position": "mid",
  "peers": [
    {"name": "", "forward_pe": 0.0, "growth_pct": 0.0, "gm_pct": 0.0}
  ],
  "required_analysis": ["...from routing config..."],
  "extra_data_gaps": [],
  "growth_pe_mapping": {
    "current_growth_pct": 0.0,
    "fy1e_growth_pct": 0.0,
    "suggested_pe_at_fy1e_growth": 0.0
  }
}
```

→ HANDOFF_STEP13_PRE consumed by:
  Step 13-16 (Valuation Parameter Sheet — company_type, weights, peers, PE anchors, required_analysis)

**Next Step**: Step 13-16 (Multi-Model Valuation — fill Parameter Sheet → run valuation_engine.py)
