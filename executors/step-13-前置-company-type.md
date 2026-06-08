# STEP 13 PRE — COMPANY TYPE CLASSIFICATION & MODEL SELECTION
# Pipeline Position: Step 13-Pre of 18 (Valuation Setup)
# Version: v10.0
# Architecture: LLM qualitative classification → feeds valuation_engine.py

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL:
  1. HANDOFF_STEP5  → revenue_ttm_B, gm_pct_ttm, revenue_cagr_5yr,
                      pe_p10/p25/p50/p75/p90, gaap_nongaap_ratio_5yr_median
  2. HANDOFF_STEP7  → ttm_ocf, fcf_margin_pct, ttm_sbc_revenue_pct
  3. HANDOFF_STEP8  → financial_health_class
  4. HANDOFF_STEP3  → moat_score, moat_dimensions
  5. HANDOFF_STEP1_2 → revenue_segments, recurring_revenue_pct, customer_concentration
  6. cache/{TICKER}/analyst_estimates.json → FY+1/+2 consensus growth

FORBIDDEN:
  - Skipping this step and jumping to valuation models
  - Selecting company type based on ticker name alone (must use data)
  - Using more than 3 valuation models (2-3 is standard)
  - Assigning PE range without growth-rate mapping evidence

OUTPUT CONTRACT:
  → EXACTLY: 1 Classification + 1 Decision Matrix + 1 Model Priority + 1 HANDOFF JSON
  → Company type MUST match at least 3 of 4 quantitative criteria (growth, GM, profitability, revenue quality)
  → This output feeds directly into the Valuation Parameter Sheet for valuation_engine.py

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating output, confirm internally:
  LOCK-13P-1: Company type selected based on ≥3 quantitative criteria (not just label)?
  LOCK-13P-2: Growth-PE mapping table filled with actual historical data?
  LOCK-13P-3: Peer group has 2-3 companies with forward PE, growth, and GM?
  LOCK-13P-4: Model weights sum to 100%?
  LOCK-13P-5: PE anchor range stated with specific growth-rate justification?

ALL 5 must = YES. If any = NO → fix before proceeding.

---

## ANTI-DRIFT RULES

RULE-1 (Data-Driven Classification):
  Do NOT classify by company name or sector label.
  Use the 4 quantitative criteria: growth rate, gross margin, profitability status, revenue quality.
  If ≥3 criteria match a type, select that type. If split, pick the dominant type and note the hybrid.

RULE-2 (Cycle Awareness for Type 3):
  Semiconductor companies at peak growth may trade at 60x PE.
  At trough, the same company might trade at 15x.
  PE target must reflect WHERE the cycle will be at FY+5, not where it is today.

RULE-3 (Growth-PE Convexity):
  The growth-to-PE relationship is CONVEX:
  Going from 10% to 20% growth adds more PE than going from 30% to 40%.
  Never assume a linear PE/growth ratio.

---

## CLASSIFICATION TABLE

| Type | Growth | GM | Key Trait | PE Range | Primary Method |
|------|--------|-----|-----------|----------|---------------|
| **1. High-Growth SaaS** | 20%+ | >70% | NRR>120%, subscription >80% | 30-120x | Non-GAAP Forward PE |
| **2. Stable SaaS/Platform** | 8-15% | 60-85% | NRR 100-110%, stable cash | 12-35x | GAAP PE or P/FCF |
| **3. Semiconductor/Hardware** | Cyclical | Varies | M&A distorts GAAP, cyclical | 15-80x | Non-GAAP Forward PE |
| **4. Consumer/Defensive** | 3-8% | 40-60% | Dividend 2-4%, stable cash | 12-25x | EV/EBITDA + PE |
| **5. Loss-Making Growth** | 50%+ | High | Unprofitable, cash burn | N/A | EV/Revenue |

## MODEL WEIGHT DEFAULTS (mapped in valuation_engine.py)

| Type | PE Weight | DCF Weight | EV/EBITDA Weight |
|------|-----------|-----------|-----------------|
| 1 | 50% | 30% | 20% |
| 2 | 35% | 40% | 25% |
| 3 | 45% | 30% | 25% |
| 4 | 40% | 35% | 25% |
| 5 | 0% | 40% | 60% |

LLM may override weights with justification → `model_weights_override` in params.

---

## DECISION MATRIX (fill from HANDOFF data)

| Question | Value | Source | Implication |
|----------|-------|--------|------------|
| Revenue growth rate (TTM)? | ___% | HANDOFF_STEP5 | High growth vs mature |
| Revenue growth FY+1E consensus? | ___% | analyst_estimates | Near-term trajectory |
| Profitability? | GAAP / Non-GAAP / Loss | HANDOFF_STEP5 | Which EPS to use |
| Major M&A in last 3yr? | Yes/No | HANDOFF_STEP6 (goodwill) | GAAP distortion? |
| Gross margin? | ___% | HANDOFF_STEP5 | Cost structure quality |
| OCF/Revenue? | ___% | HANDOFF_STEP7 | Cash generation |
| Recurring revenue %? | ___% | HANDOFF_STEP1_2 | Revenue quality |
| Cycle position? | Peak / Mid / Bottom | LLM judgment | Timing risk |

---

## GROWTH-PE MAPPING (fill from historical data)

Extract from `cache/{TICKER}/key_metrics_annual.json`:
At each historical growth rate, what PE did the market assign?

| Growth Rate | Historical PE (this company) | Peer Average PE | Suggested Range |
|-------------|------------------------------|-----------------|-----------------|
| 40%+ | ___ | ___ | ___ |
| 30-40% | ___ | ___ | ___ |
| 20-30% | ___ | ___ | ___ |
| 15-20% | ___ | ___ | ___ |
| 10-15% | ___ | ___ | ___ |
| <10% | ___ | ___ | ___ |

---

## PEER GROUP (identify 2-3 closest peers)

| Peer | Forward PE | Growth % | GM % | Revenue ($B) |
|------|-----------|---------|------|-------------|
| ___ | ___x | ___% | ___% | $___ |
| ___ | ___x | ___% | ___% | $___ |
| ___ | ___x | ___% | ___% | $___ |

---

## OUTPUT FORMAT

```
===================================================================
STEP 13 PRE: Company Type Classification
===================================================================

Company Type:     [X] — [Type Name]
Reasoning:        [2-3 sentences citing specific data points]
Hybrid Note:      [If applicable — e.g., "Straddles Type 3/4"]

Model Priority:
  Primary:    [Method] (Weight: XX%) — Reason: ___
  Secondary:  [Method] (Weight: XX%) — Reason: ___
  Tertiary:   [Method] (Weight: XX%) — Reason: ___

PE Anchor Range:  XX-XXx based on [growth mapping + percentile]
Special Rules:    [None / Use Non-GAAP (M&A distortion) / No PE (unprofitable)]

Peer Group:
  [Peer A]: growth X%, GM X%, Forward PE Xx
  [Peer B]: growth X%, GM X%, Forward PE Xx
  [Peer C]: growth X%, GM X%, Forward PE Xx
===================================================================
```

---

## HANDOFF_STEP13_PRE

```json
{
  "ticker": "{TICKER}",
  "company_type": 0,
  "company_type_name": "",
  "model_weights": {"PE": 0.0, "DCF": 0.0, "EV_EBITDA": 0.0},
  "model_weights_override": null,
  "pe_anchor_range_low": 0.0,
  "pe_anchor_range_high": 0.0,
  "pe_percentiles": {"p10": 0.0, "p25": 0.0, "p50": 0.0, "p75": 0.0, "p90": 0.0},
  "gaap_nongaap_ratio_historical": 0.0,
  "cycle_position": "mid",
  "special_rules": "none",
  "peers": [
    {"name": "", "forward_pe": 0.0, "growth_pct": 0.0, "gm_pct": 0.0}
  ],
  "growth_pe_mapping": {
    "current_growth_pct": 0.0,
    "current_historical_pe": 0.0,
    "fy5_growth_pct": 0.0,
    "fy5_suggested_pe": 0.0
  }
}
```

→ HANDOFF_STEP13_PRE consumed by:
  Step 13-16 (Valuation Parameter Sheet — company_type, weights, peers, PE percentiles)

**Next Step**: Step 13-16 (Multi-Model Valuation — fill Parameter Sheet → run valuation_engine.py)
