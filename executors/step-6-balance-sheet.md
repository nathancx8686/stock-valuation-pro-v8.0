# Step 6: Balance Sheet Analysis (v10.1 — DATA/ANALYSIS split)
# Pipeline Position: Step 6 of 18
# Pre-requisite: `python scripts/step6_prepare.py {TICKER}` already ran, `step6_data.json` exists

---

## Architecture

This executor has TWO zones:
- **DATA ZONE** (Tables 1-4): Format numbers from `step6_data.json`. Do NOT recalculate.
- **ANALYSIS ZONE** (Table 5 Dashboard + 3 Diagnostic Conclusions): LLM MUST write original analysis.

Token budget: ~35% data formatting, ~65% analysis/interpretation.

**MANDATORY: See `executors/ttm-display-rules.md` for display rules.**
BS is a point-in-time statement — last column = latest quarter snapshot (NOT TTM).
Net Debt / Cash / Equity / Shares all use latest quarter data, not annual report.

---

## Data Source

ALL numerical data from: `cache/{TICKER}/step6_data.json`

The JSON contains:
- `industry_route{}` — sector, company_type, D/E coefficient, ND/EBITDA coefficient, focus metrics, forced items
- `pre_scan[]` — asset-side + liability-side dynamic items (top 4 each, with %Assets and change%)
- `bs_table[]` — 10yr annual + latest Q snapshot (12 rows skeleton + dynamic items)
- `liquidity_table[]` — 5yr + latest Q: Current/Quick/Cash ratio, Net Debt, ND/EBITDA, Interest Coverage, D/E
- `capital_efficiency{}` — ROIC, ROE, ROA, Asset Turnover, DuPont decomposition, ROIC vs WACC
- `capital_structure[]` — 5yr + latest Q: Equity, Retained Earnings, Working Capital, LT Debt, Liab/Assets
- `signal_summary[]` — all triggered signals (GREEN/YELLOW/RED) with values
- `_meta{}` — ticker, latest_quarter_date, current_price

Supplementary: `cache/{TICKER}/earnings_call_summary.json` (for context only)

---

## ============================================================
## DATA ZONE — Tables 1-4 (from step6_data.json)
## ============================================================

### Instructions

1. **Read** `step6_data.json` → format each table section into markdown
2. **Do NOT recalculate** any ratios. Copy directly from JSON.
3. **Industry Route**: Output the `industry_route{}` block as-is
4. **PRE-SCAN**: Output `pre_scan[]` results
5. **Signal colors**: Use GREEN/YELLOW/RED from `signal_summary[]` (not re-derived)

Output the following tables mechanically:

```
INDUSTRY_ROUTE: {from step6_data.json}

PRE-SCAN RESULTS: {from step6_data.json}

TABLE 1: 10yr Balance Sheet (skeleton 12 rows + dynamic items)
Source: step6_data.json → bs_table
[Columns: FY-9 | FY-7 | FY-5 | FY-3 | FY-1 | Latest Q | %Assets | 10yr CAGR]

TABLE 2: Liquidity & Solvency (5yr + Latest Q)
Source: step6_data.json → liquidity_table
[Current/Quick/Cash Ratio, Net Debt, ND/EBITDA, Interest Coverage, D/E]
[Each metric with signal color from signal_summary]

TABLE 3: Capital Efficiency + DuPont (5yr + Latest Q)
Source: step6_data.json → capital_efficiency
[ROIC, ROE, ROA, Asset Turnover, DuPont 3-factor, ROIC vs WACC]

TABLE 4: Capital Structure Trends (5yr + Latest Q)
Source: step6_data.json → capital_structure
[Equity, Retained Earnings, Working Capital, LT Debt, Liab/Assets, PP&E]
```

No commentary in this section — just formatted data.

---

## ============================================================
## ANALYSIS ZONE — Dashboard + Conclusions (LLM MUST WRITE)
## ============================================================

### TABLE 5: BS Signal Dashboard

Read ALL triggered signals from `signal_summary[]` in step6_data.json.
For each signal, write a **1-sentence quantified conclusion** (not just restating the number).

| Dimension | Core Metric | Value | Signal | Conclusion (MUST be quantified, NO generic prose) |
|-----------|------------|-------|--------|---------------------------------------------------|
| Asset Quality | {dynamic item #1} | $XB / X% | G/Y/R | [specific trend + implication] |
| Asset Quality | {dynamic item #2} | $XB / deltaX% | G/Y/R | [specific trend + implication] |
| Liquidity | Current Ratio | X.Xx | G/Y/R | [vs threshold, what it means for debt capacity] |
| Liquidity | Net Debt/EBITDA | X.Xx | G/Y/R | [coverage multiple, refinancing risk] |
| Liquidity | Interest Coverage | X.Xx | G/Y/R | [EBIT vs interest, capacity buffer] |
| Capital Efficiency | ROIC vs WACC | X% vs Y% | G/Y/R | [value creation/destruction, spread bps] |
| Capital Efficiency | ROE Driver | X% | G/Y/R | [P/E/L-driven, quality of ROE] |
| Capital Structure | Retained Earnings | $XB | G/R | [positive=normal / negative=why] |
| Capital Structure | WC Trend | $XB | G/Y/R | [WC x Revenue cross-analysis] |
| Industry Special | {route-specific} | value | G/Y/R | [industry-specific risk assessment] |
| **Overall** | BS Health | — | G/Y/R | RED x[N] + YELLOW x[N] + GREEN x[N] |

**Minimum**: Every row's Conclusion column must contain a specific number and a directional judgment. "Leverage is manageable" = REJECTED. "D/E 0.3x, declined from 0.5x over 3yr, provides $X B additional borrowing capacity at current rates" = ACCEPTED.

### 3 Diagnostic Conclusions (LLM MUST WRITE)

**Rules:**
- Exactly 3 conclusions, no more no less
- Each must contain: [1] specific data point [2] 3-year trend direction [3] quantified valuation transmission
- At least 1 must be risk-oriented (if all GREEN, analyze the closest-to-YELLOW metric's downside)
- Cite earnings call if available and relevant

**Required structure per conclusion:**

```
**Conclusion [N] — [Dimension] — [Strength/Risk]**
- Data: [metric] = [TTM value], FY[N]→TTM trend [direction] ([start] → [end], CAGR [X]%)
- Signal: [G/Y/R] — triggered because [value] vs threshold [X]
- Valuation Transmission: [MUST quantify impact on PE/DCF/target price]
  Example: "ROIC 28% vs WACC 9.3%, spread +1870bps, supports PE at P60+ percentile.
           If ROIC compresses 500bps (competitive pressure), PE justification drops to P45,
           implying ~15% downside from current valuation."
  Example: "Net Cash $25B provides $1.08/share annual interest income at 4.3% risk-free,
           contributing ~2% to EPS. Also provides M&A optionality up to $25B without leverage."
```

**Earnings Call Integration**: If transcript available, at least 1 conclusion must cite management commentary on capital allocation, leverage strategy, or ROE targets.

**Minimum Output**: Each conclusion = 3-5 sentences. Total ~200-350 words for all 3.

---

## TOKEN-LEVEL FORMAT LOCK

```
LOCK-6-1: Industry route output from step6_data.json?                              [Y/N]
LOCK-6-2: PRE-SCAN results from step6_data.json?                                   [Y/N]
LOCK-6-3: All 4 data tables formatted from step6_data.json (not recalculated)?      [Y/N]
LOCK-6-4: Signal colors from signal_summary (not re-derived)?                       [Y/N]
--- ANALYSIS CHECKS ---
LOCK-6-A1: Table 5 Dashboard — every Conclusion cell has specific number + judgment? [Y/N]
LOCK-6-A2: 3 diagnostic conclusions written (not 2, not 4)?                         [Y/N]
LOCK-6-A3: Each conclusion has Data + Signal + Valuation Transmission?              [Y/N]
LOCK-6-A4: At least 1 conclusion is risk-oriented?                                  [Y/N]
LOCK-6-A5: Valuation Transmission is quantified ($ or % or bps impact)?            [Y/N]
LOCK-6-A6: EC citation included (if transcript available)?                          [Y/N]
LOCK-6-A7: No generic prose ("financial health is strong" etc.)?                    [Y/N]
```

ALL must = YES. Analysis LOCKs failing = you skipped analysis, go back and write it.

---

## HANDOFF_STEP6

Save to `cache/{TICKER}/handoff_step6.json`:

```json
{
  "_meta": {
    "ticker": "{TICKER}",
    "step": "step6",
    "generated": "YYYY-MM-DDTHH:MM:SS",
    "data_as_of": "Q snapshot YYYY-MM-DD",
    "executor_version": "v10.1"
  },
  "industry_route": "{type}",
  "bs_health_overall": "GREEN/YELLOW/RED",
  "red_flag_count": 0,
  "yellow_flag_count": 0,
  "dynamic_items_surfaced": ["item1", "item2"],
  "net_debt_ebitda": 0.0,
  "current_ratio_ttm": 0.0,
  "interest_coverage_ttm": 0.0,
  "roic_ttm": 0.0,
  "wacc_used": 0.0,
  "roic_vs_wacc_bps": 0,
  "roe_driver": "PROFITABILITY/EFFICIENCY/LEVERAGE/DISTORTED",
  "dupont_equity_multiplier": 0.0,
  "retained_earnings_flag": "POSITIVE/NEGATIVE",
  "re_negative_reason": "N/A/BUYBACK/LOSS/IMPAIRMENT",
  "working_capital_trend": "EXPANDING/CONTRACTING",
  "wc_revenue_cross": "NORMAL/OPTIMAL/DETERIORATING/CONTRACTION",
  "goodwill_pct_assets": 0.0,
  "tbv": 0.0,
  "industry_special_flag": "TRIGGERED/CLEAR",
  "industry_special_detail": "",
  "key_risk": "[single sentence — from analysis]",
  "key_strength": "[single sentence — from analysis]"
}
```

-> HANDOFF_STEP6 consumed by Step 7, Step 8, Step 9-12b, Step 13-16.

**Next Step**: Step 7 (Cash Flow & FCF Analysis).
