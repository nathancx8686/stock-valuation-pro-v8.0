# STEP 8 — THREE-STATEMENT CROSS-CHECK & FINANCIAL HEALTH VERDICT
# Pipeline Position: Step 8 of 18 (Financial Statement Capstone)
# Version: v10.0
# Role: Data integrity gate + summary scorer. Does NOT re-analyze — only reads HANDOFFs.

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL (STRICT):
  1. HANDOFF_STEP5   → revenue, COGS, GM%, OM%, NI, EPS, revenue_cagr_5yr, revenue_cagr_10yr
  2. HANDOFF_STEP6   → net_debt, net_debt_ebitda, current_ratio, roic, interest_coverage, goodwill_pct
  3. HANDOFF_STEP7   → OCF, FCF, Strict FCF, margins, yields, SBC/Rev, OCF/NI, shares, buyback, dividend, CAGR

  FOR 8A CROSS-CHECK ONLY (raw data verification — targeted reads):
  4. cache/{TICKER}/income_statement_annual.json   → ONLY: netIncome, depreciationAndAmortization (latest FY)
  5. cache/{TICKER}/balance_sheet_annual.json       → ONLY: cashAndCashEquivalents, accountsReceivables, inventory, accountPayables (latest 2 FY for delta)
  6. cache/{TICKER}/cash_flow_annual.json           → ONLY: netIncome, depreciationAndAmortization, changeInWorkingCapital, netChangeInCash, accountsReceivables, inventory, accountsPayables (latest FY)
  7. cache/{TICKER}/key_metrics_ttm.json            → daysOfSalesOutstandingTTM, daysOfInventoryOutstandingTTM, daysOfPayablesOutstandingTTM, cashConversionCycleTTM

FORBIDDEN:
  ✗ Re-deriving any metric already in HANDOFF (GM%, ROIC, FCF Margin, etc.)
  ✗ Reading full 10yr arrays — only latest FY + FY-1 for cross-check deltas
  ✗ Generating forward projections — forecasting belongs in Steps 9-12b
  ✗ Prose paragraphs — structured output only (except 8D verdict)

LANGUAGE:
  8A/8B/8C: 表格 header、评分（PASS/FAIL, X/10, ELITE/SOUND）用英文。
  8D Verdict: 用中文写分析，平实直白。金融术语保留英文。
  HANDOFF JSON key/value 仍用英文。

OUTPUT CONTRACT:
  → EXACTLY: 1 cross-check table + 1 WC efficiency table + 1 health scorecard + 1 verdict block
  → Cross-check: 8 articulation checks, each = PASS / FAIL + variance
  → WC: 5yr + TTM (not 10yr — reduces token, CCC trend visible in 5yr)
  → Health score: 7 pillars × hardcoded thresholds → weighted average → 1 overall score
  → Verdict: 1 strength + 1 risk + Financial Health Class label

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating output, confirm internally:
  LOCK-8-1: All 8 articulation checks present with PASS/FAIL + variance amount?
  LOCK-8-2: CCC calculated (or SaaS alternative applied)?
  LOCK-8-3: All 7 health pillars scored using ONLY the hardcoded threshold table?
  LOCK-8-4: Every score traces to a specific metric value from HANDOFF (cited)?
  LOCK-8-5: Overall score = arithmetic mean of 7 pillar scores (no subjective override)?
  LOCK-8-6: Financial Health Class assigned by score range (no override)?

ALL 6 must = YES. If any = NO → fix before proceeding.

---

## ANTI-DRIFT RULES

RULE-1 (No Re-Analysis):
  Step 8 is a GATE, not an analysis step. Every number used in scoring MUST come
  from HANDOFF_STEP5/6/7. If a metric is not in the HANDOFF → score as N/A,
  do NOT calculate it from raw data.

  EXCEPTION: 8A cross-check reads targeted raw fields (listed above) to verify
  data consistency. This is the ONLY raw data access allowed.

RULE-2 (Threshold Lock):
  Scoring thresholds in the 8C table are HARDCODED. The AI must NOT:
  - Adjust thresholds based on "industry context" (that's already in Step 6 routing)
  - Give a score outside 4-10 range
  - Override a threshold-based score with subjective judgment
  - Average partial scores (e.g., "GM=47% gives 7.5" → NO, it's 8 because GM>45%)

RULE-3 (Class Assignment Lock):
  Financial Health Class is mechanically determined by overall score:
  9.0-10.0 → ELITE
  7.0-8.9  → SOUND
  5.0-6.9  → FRAGILE
  4.0-4.9  → DISTRESSED
  No override allowed. If overall = 7.2, class = SOUND. Period.

---

## 8A: THREE-STATEMENT ARTICULATION AUDIT

### Procedure
Read ONLY the latest FY from IS/BS/CF. Compare 8 cross-statement linkages.
Tolerance: variance <= 2% of the larger value = PASS. Variance > 2% = FAIL.

### Output

```
TABLE 8A: Three-Statement Articulation Log

| # | Audited Connection | Statement A (Value) | Statement B (Value) | Status | Variance |
|---|-------------------|--------------------|--------------------|--------|----------|
| 1 | Net Income Sync | IS: netIncome = $XM | CF: netIncome (start) = $XM | PASS/FAIL | $XM (X%) |
| 2 | D&A Alignment | IS: D&A = $XM | CF: D&A add-back = $XM | PASS/FAIL | $XM (X%) |
| 3 | Cash Drift | CF: netChangeInCash = $XM | BS: end cash - begin cash = $XM | PASS/FAIL | $XM (X%) |
| 4 | AR Delta | CF: AR WC change = $XM | BS: AR(FY0) - AR(FY-1) = $XM | PASS/FAIL | $XM (X%) |
| 5 | AP Delta | CF: AP WC change = $XM | BS: AP(FY0) - AP(FY-1) = $XM | PASS/FAIL | $XM (X%) |
| 6 | Inventory Delta | CF: Inv WC change = $XM | BS: Inv(FY0) - Inv(FY-1) = $XM | PASS/FAIL | $XM (X%) |
| 7 | SBC Verify | CF: SBC add-back = $XM | HANDOFF_STEP7: SBC = $XM | PASS/FAIL | $XM (X%) |
| 8 | CapEx Verify | CF: capitalExpenditure = $XM | HANDOFF_STEP7: CapEx = $XM | PASS/FAIL | $XM (X%) |

Integrity Verdict: [X/8 PASS]
  If 8/8 PASS: "DATA INTEGRITY CONFIRMED — all three statements articulate within tolerance"
  If 6-7/8 PASS: "MINOR VARIANCE — [list FAIL items], likely reclassification. Acceptable."
  If <6/8 PASS: "DATA_INTEGRITY_VIOLATION — [list FAIL items]. Cross-check against SEC 10-K required."
```

### FAIL Investigation Rules
If FAIL on any check, annotate cause:
  - Rounding (<2% and <$100M): "Rounding — immaterial"
  - Reclassification: "Likely reclassification between [X] and [Y]"
  - M&A impact: "Acquisition/disposal in period — expected mismatch"
  - Data error: "Potential API data error — verify against 10-K filing"

---

## 8B: WORKING CAPITAL EFFICIENCY (5-Year + TTM)

### Industry Routing

Read company_type from HANDOFF_STEP6.industry_route (or HANDOFF_STEP5 if available).

**Route A — Standard (Hardware, Semiconductor, Consumer Staples, Industrial, General):**

```
TABLE 8B: Working Capital Efficiency

| Metric | Formula | FY-4 | FY-3 | FY-2 | FY-1 | FY0 | TTM | 5yr Trend |
|--------|---------|------|------|------|------|-----|-----|-----------|
| DSO | AR/Rev × 365 | Xd | Xd | Xd | Xd | Xd | Xd | direction |
| DIO | Inv/COGS × 365 | Xd | Xd | Xd | Xd | Xd | Xd | direction |
| DPO | AP/COGS × 365 | Xd | Xd | Xd | Xd | Xd | Xd | direction |
| CCC | DSO+DIO-DPO | Xd | Xd | Xd | Xd | Xd | Xd | direction |

CCC Interpretation:
  Negative & stable: Exceptional — customer-funded WC model (e.g., Apple, Amazon)
  0-30 days & declining: Healthy — WC efficiency improving
  0-30 days & stable: Normal
  >30 days & rising: Cash trap — investigate DSO/DIO driver
  Volatile (swing >15 days): Flag as "VOLATILE WC — use 5yr average for forecasting"
```

**Route B — SaaS / Software (DIO not meaningful):**

```
TABLE 8B: Working Capital Efficiency (SaaS Mode)

| Metric | Formula | FY-4 | FY-3 | FY-2 | FY-1 | FY0 | TTM | 5yr Trend |
|--------|---------|------|------|------|------|-----|-----|-----------|
| DSO | AR/Rev × 365 | Xd | Xd | Xd | Xd | Xd | Xd | direction |
| DIO | N/A (no material inventory) | — | — | — | — | — | — | — |
| DPO | AP/COGS × 365 | Xd | Xd | Xd | Xd | Xd | Xd | direction |
| Deferred Rev Velocity | Def Rev / Rev × 365 | Xd | Xd | Xd | Xd | Xd | Xd | direction |
| Net Billings Cycle | DSO - Def Rev Velocity | Xd | Xd | Xd | Xd | Xd | Xd | direction |

SaaS WC Interpretation:
  Deferred Rev Velocity rising: Positive — collecting more cash upfront
  Deferred Rev Velocity declining: Negative — subscription prepayment weakening
  Net Billings Cycle negative: Excellent — billing ahead of revenue recognition
  DSO rising while Def Rev flat: Collection concern — AR aging
```

### Data Source for 8B
- TTM: from key_metrics_ttm.json (daysOfSalesOutstandingTTM, etc.)
- FY-4 to FY0: derive from HANDOFF values or key_metrics_annual.json (targeted read — DSO/DIO/DPO/CCC fields only)
- If key_metrics unavailable for historical years → show TTM only, note "historical CCC not available"

---

## 8C: FINANCIAL HEALTH SCORECARD

### Scoring Rules (HARDCODED — NO OVERRIDE)

| # | Pillar | Score 9-10 (Elite) | Score 7-8 (Sound) | Score 5-6 (Fragile) | Score 4 (Distressed) |
|---|--------|-------------------|-------------------|---------------------|---------------------|
| 1 | **Profitability** | GM>60% AND OM>25% | GM>45% AND OM>15% | GM>30% AND OM>5% | GM<30% OR OM<5% |
| 2 | **Growth Engine** | 5yr Rev CAGR >20% | >10% | >5% | <5% |
| 3 | **Cash Efficiency** | Avg OCF/NI >110% | >90% | >70% | <70% |
| 4 | **Solvency Buffer** | Net Cash position | ND/EBITDA <1.5x | ND/EBITDA <3.0x | ND/EBITDA >3.0x |
| 5 | **Capital Discipline** | Buyback > SBC dilution AND Div growing | Buyback >= SBC dilution | Volatile allocation | Diluting shareholders |
| 6 | **Earnings Purity** | SBC <3% of Rev | SBC <7% of Rev | SBC <12% of Rev | SBC >12% of Rev |
| 7 | **Share Reduction** | Shares down >2%/yr | Down 0-2%/yr | Flat (±0.5%) | Growing >1%/yr |

### Scoring Procedure

For each pillar:
  1. Read the metric value from the HANDOFF (cite exact field name)
  2. Compare against threshold table — find the matching bracket
  3. Assign score: Elite=9, Sound=7, Fragile=5, Distressed=4
     (Within each bracket: if near top → +1, e.g., GM=55% in Sound bracket → 8)
  4. Record: metric value + HANDOFF source + assigned score + threshold hit

Overall Score = arithmetic mean of 7 pillar scores (round to 1 decimal)

### Financial Health Class (mechanical — no override)

| Overall Score | Class | Meaning |
|---------------|-------|---------|
| 9.0 - 10.0 | **ELITE** | Exceptional across all dimensions. Fortress financials. |
| 7.0 - 8.9 | **SOUND** | Healthy with minor weaknesses. Suitable for core holdings. |
| 5.0 - 6.9 | **FRAGILE** | Material risks in 2+ pillars. Requires monitoring. |
| 4.0 - 4.9 | **DISTRESSED** | Multiple structural weaknesses. High risk. |

### Output

```
TABLE 8C: Financial Health Scorecard

| # | Pillar | Raw Metric | Source (HANDOFF field) | Score | Threshold Hit |
|---|--------|-----------|----------------------|-------|---------------|
| 1 | Profitability | GM=X%, OM=X% | STEP5.gm_pct, STEP5.om_pct | X/10 | [bracket] |
| 2 | Growth Engine | 5yr Rev CAGR=X% | STEP5.revenue_cagr_5yr | X/10 | [bracket] |
| 3 | Cash Efficiency | OCF/NI=X% (5yr avg) | STEP7.ttm_ocf_ni_pct | X/10 | [bracket] |
| 4 | Solvency Buffer | ND/EBITDA=X.Xx | STEP6.net_debt_ebitda | X/10 | [bracket] |
| 5 | Capital Discipline | Shares -X%/yr, Div +X%/yr | STEP7.buyback_share_reduction_annual_pct | X/10 | [bracket] |
| 6 | Earnings Purity | SBC/Rev=X% | STEP7.ttm_sbc_revenue_pct | X/10 | [bracket] |
| 7 | Share Reduction | Shares -X%/yr | STEP7.buyback_share_reduction_annual_pct | X/10 | [bracket] |

OVERALL SCORE: X.X / 10
FINANCIAL HEALTH CLASS: [ELITE / SOUND / FRAGILE / DISTRESSED]
```

---

## 8D: VERDICT — STRENGTH & RISK (LLM ANALYSIS ZONE)

**THIS IS THE ONLY LLM ANALYSIS SECTION IN STEP 8. Do not skip or abbreviate.**

LANGUAGE — 用中文写 8D 的分析文字和 Verdict 判断，平实直白。
说"现金流质量很高"而不是"cash flow quality is excellent"。
金融术语（ROE, ROIC, ND/EBITDA, OCF/NI, SBC）保留英文不翻译，但解释要用中文。
8A/8B/8C 的结构化表格 header、评分（PASS/FAIL, X/10）和 JSON 仍用英文。

Output: EXACTLY 2 items + 1 synthesis paragraph. Each links a pillar score to valuation implication.

```
TOP FINANCIAL STRENGTH ([Pillar Name] — Score X/10):
  Metric: [specific value from HANDOFF]
  Impact: [2-3 sentences — how this protects or enhances valuation.
          MUST reference a concrete number AND quantify the valuation transmission.
          Example: "CCC of -35 days provides ~$XB interest-free float, boosting ROIC
          by ~Xbps vs positive-CCC peers. This supports a PE premium of ~2-3x vs
          sector median. At current EPS, this premium = ~$X per share."]

TOP FINANCIAL VULNERABILITY ([Pillar Name] — Score X/10):
  Metric: [specific value from HANDOFF]
  Impact: [2-3 sentences — how this threatens valuation.
          MUST quantify the downside scenario with specific $ or % impact.
          Example: "5yr Rev CAGR of 5.9% implies PE compression from P80→P50
          (~28x→~24x). At FY+1E EPS $X, this represents $X target price downside
          (-X% from current). The trigger would be [specific catalyst]."]

FINANCIAL PROFILE SYNTHESIS (1 paragraph, 3-5 sentences):
  Combine Health Class + Top Strength + Top Vulnerability into a coherent narrative.
  Answer: "What kind of financial animal is this company?"
  - Is it a fortress balance sheet funding aggressive growth?
  - Is it a leveraged operator with high returns but fragile solvency?
  - Is it a cash machine with decelerating growth?
  Must cite: Health Score X.X/10, Class [X], and at least 2 pillar scores.
  Must conclude with: implication for Steps 9-16 (what the financial profile means
  for forecast confidence and valuation approach).
```

### Minimum Output for 8D
- Top Strength: 2-3 sentences with quantified valuation impact
- Top Vulnerability: 2-3 sentences with quantified downside scenario
- Synthesis: 3-5 sentences connecting health profile to valuation approach
- Total: ~150-250 words

---

## COMPLETION GATE

```
[STEP 8 COMPLETE — FINANCIAL INTEGRITY & HEALTH VERDICT]

Articulation Audit: [X/8 PASS] — Integrity: [CONFIRMED / MINOR VARIANCE / VIOLATION]
WC Efficiency: CCC = [X] days (TTM) — Industry Route: [Standard / SaaS]
Health Score: [X.X/10] — Class: [ELITE / SOUND / FRAGILE / DISTRESSED]
Pillars: Prof=[X] Growth=[X] Cash=[X] Solv=[X] CapDisc=[X] Purity=[X] Shares=[X]
Top Strength: [Pillar]
Top Risk: [Pillar]
```

## HANDOFF_STEP8

```json
{
  "ticker": "{TICKER}",
  "three_statement_integrity": "CONFIRMED/MINOR_VARIANCE/VIOLATION",
  "articulation_pass_count": 8,
  "ccc_ttm_days": 0.0,
  "wc_route": "STANDARD/SAAS",
  "financial_health_score": 0.0,
  "financial_health_class": "ELITE/SOUND/FRAGILE/DISTRESSED",
  "score_breakdown": {
    "profitability": 0,
    "growth_engine": 0,
    "cash_efficiency": 0,
    "solvency_buffer": 0,
    "capital_discipline": 0,
    "earnings_purity": 0,
    "share_reduction": 0
  },
  "top_strength_pillar": "PILLAR_NAME",
  "top_strength_metric": "specific value",
  "top_risk_pillar": "PILLAR_NAME",
  "top_risk_metric": "specific value",
  "earnings_quality_assessment": "TRUSTWORTHY/ADJUSTMENT_REQUIRED/SUSPECT",
  "key_strength": "[single sentence]",
  "key_risk": "[single sentence]"
}
```

→ HANDOFF_STEP8 consumed by:
  Step 9-12b (Forecast — health score informs growth confidence)
  Step 13-16 (Valuation — health class affects PE/DCF risk premium)
  Step 17 (Scenario — top risk/strength anchor bear/bull cases)

**Next Step**: Step 9-12b (Revenue & Earnings Forecasting)
