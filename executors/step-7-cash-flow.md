# STEP 7 — CASH FLOW & FCF ANALYSIS (v10.1 — DATA/ANALYSIS split)
# Pipeline Position: Step 7 of 18
# Pre-requisite: `python scripts/step7_prepare.py {TICKER}` already ran, `step7_data.json` exists

---

## Architecture

This executor has TWO zones:
- **DATA ZONE** (Tables 1-6): Format numbers from `step7_data.json`. Do NOT recalculate.
- **ANALYSIS ZONE** (CF Diagnostic Conclusions): LLM MUST write 3 original conclusions.

Token budget: ~35% data formatting, ~65% analysis/interpretation.

**MANDATORY: See `executors/ttm-display-rules.md`.**
CF is a flow statement — last column = LTM (latest 4Q sum).
FCF Yield = LTM FCF / Current Market Cap. OCF/NI = LTM OCF / LTM NI.

---

## Data Source

ALL numerical data from: `cache/{TICKER}/step7_data.json`

The JSON contains:
- `ocf_quality_table[]` — 10yr: Revenue, NI, OCF, OCF/NI, OCF Margin, D&A (CF vs IS), SBC, SBC/Rev, WC changes (AR/Inv/AP/Other), signals
- `fcf_derivation_table[]` — 10yr: OCF, CapEx, Standard FCF, Strict FCF, margins, CapEx intensity, CapEx/D&A
- `wc_normalized_fcf{}` — WC anomaly adjustments (if any)
- `fcf_yield_table[]` — 5yr: Standard/Strict FCF, Market Cap, EV, all yield metrics
- `capital_allocation{}` — 5yr cumulative: OCF, FCF, ranked deployment (CapEx/Buyback/Div/M&A/Debt), buyback effectiveness, dividend sustainability
- `cagr_momentum{}` — 10/5/3/1yr CAGR for OCF, Std FCF, Strict FCF + momentum diagnosis
- `fcf_per_share_table[]` — 5yr: Strict FCF, shares, FCF/share, EPS, FCF/EPS ratio
- `industry_thresholds{}` — company_type-specific GREEN/YELLOW/RED thresholds
- `_meta{}` — ticker, ltm_end_date, current_price, market_cap

Supplementary: `cache/{TICKER}/earnings_call_summary.json` (CapEx guidance, buyback plans, FCF commentary)

---

## ============================================================
## DATA ZONE — Tables 1-6 (from step7_data.json)
## ============================================================

### Instructions

1. **Read** `step7_data.json` → format each table into markdown
2. **Do NOT recalculate** any values. Copy directly.
3. **Signal colors**: Use signals from JSON (pre-computed against industry thresholds)
4. **FCF formulas**: Show derivation labels (OCF - CapEx = Std FCF; Std FCF - SBC = Strict FCF) but use pre-computed values

Output these 6 tables mechanically:

```
TABLE 1: OCF Quality Analysis (10yr + LTM)
Source: step7_data.json → ocf_quality_table
[Revenue, NI, OCF, OCF/NI, OCF Margin, D&A CF vs IS, SBC, SBC/Rev, WC changes]

TABLE 2: FCF Derivation — Three Definitions (10yr + LTM)
Source: step7_data.json → fcf_derivation_table
[OCF → -CapEx → =Std FCF → -SBC → =Strict FCF, margins, CapEx intensity]
[WC-Normalized FCF if applicable from wc_normalized_fcf]

TABLE 3: FCF Yield & Valuation Anchoring (5yr + LTM)
Source: step7_data.json → fcf_yield_table
[Std/Strict FCF, Market Cap, EV, Std/Strict Yield, FCF/EV Yield, Yield Gap]

TABLE 4: Capital Allocation — 5yr Cumulative
Source: step7_data.json → capital_allocation
[Cash Generated, Cash Deployed ranked, Allocation Mix, Buyback Effectiveness, Dividend Sustainability]

TABLE 5: CAGR Summary & Momentum
Source: step7_data.json → cagr_momentum
[10/5/3/1yr CAGR for OCF, Std FCF, Strict FCF + momentum direction]

TABLE 6: FCF Per Share Trend (5yr)
Source: step7_data.json → fcf_per_share_table
[Strict FCF, Shares, FCF/Share, EPS, FCF/EPS ratio]
```

No commentary in this section — just formatted data with signal colors.

---

## ============================================================
## ANALYSIS ZONE — CF Diagnostic Conclusions (LLM MUST WRITE)
## ============================================================

**THIS IS YOUR PRIMARY VALUE-ADD. Do not skip or abbreviate.**

After formatting all 6 tables, write EXACTLY 3 conclusions. Each must follow the structure below.

### Conclusion Structure

Each conclusion = **Data + Signal + Valuation Transmission**. No generic prose.

```
**Conclusion [N] — [Topic] — [Strength/Risk]**
- Data: [specific metric] = [value] (LTM), [N]yr trend: [start]% → [end]% ([direction])
- Signal: [GREEN/YELLOW/RED] — [threshold comparison, cite industry threshold if applicable]
- Valuation Transmission: [MUST quantify impact — $ per share, % of valuation, bps of yield]
```

### Required Topics (one conclusion per topic)

**Conclusion 1 — FCF Quality**
- Anchor on: Strict FCF Margin (LTM) + trend direction
- Must reference: Std vs Strict gap (= SBC dilution cost as % of market cap)
- Must quantify: "Strict FCF Yield = X% vs 10yr UST X%, spread [+/-]Xbps → [supports/challenges] current PE at P[X]"
- If FCF Margin compressed: quantify $ impact per share on DCF fair value

**Conclusion 2 — Capital Allocation**
- Anchor on: 5yr cumulative shareholder returns (Buyback + Div) as % of OCF
- Must reference: Buyback effectiveness (net share change, SBC offset)
- Must quantify: "Buyback contributed ~$X to FY EPS (+X% vs no-buyback). At current pace, shares -X%/yr → mechanical EPS boost ~X%/yr"
- If dividend: payout ratio vs Strict FCF + sustainability assessment

**Conclusion 3 — FCF Growth Momentum**
- Anchor on: CAGR 10/5/3yr comparison → ACCELERATING/DECELERATING/STABLE
- Must reference: If any CAGR negative → forced RED FLAG + root cause (SBC growth / CapEx cycle / NI decline / WC anomaly / OpEx deleverage)
- Must quantify: "Decelerating from X% to X% implies PE compression from P[X] to P[X]. FCF must re-accelerate to >X% to sustain $X valuation"

### Earnings Call Integration (MANDATORY if transcript available)

- At least 1 conclusion must cite management CapEx/buyback/FCF guidance
- Format: "[EC Q#'YY CFO]: '[paraphrased with number]'"
- If management's CapEx/buyback plan contradicts historical trend, FLAG explicitly

### Minimum Output Requirements

- 3 conclusions, each 3-5 sentences
- Each contains at least 1 specific dollar/percentage quantification of valuation impact
- Total ~250-400 words for all 3
- 10yr UST rate stated for FCF Yield context

---

## TOKEN-LEVEL FORMAT LOCK

```
LOCK-7-1: All 6 tables formatted from step7_data.json (not recalculated)?          [Y/N]
LOCK-7-2: Standard FCF + Strict FCF both shown with derivation labels?              [Y/N]
LOCK-7-3: WC-Normalized FCF shown if applicable?                                    [Y/N]
LOCK-7-4: Signal colors from JSON (industry-adjusted thresholds)?                   [Y/N]
--- ANALYSIS CHECKS ---
LOCK-7-A1: Conclusion 1 (FCF Quality) has Strict FCF Yield vs UST spread?          [Y/N]
LOCK-7-A2: Conclusion 2 (Capital Allocation) quantifies buyback EPS contribution?   [Y/N]
LOCK-7-A3: Conclusion 3 (Momentum) states CAGR direction + PE implication?          [Y/N]
LOCK-7-A4: Each conclusion has Data + Signal + Valuation Transmission?              [Y/N]
LOCK-7-A5: At least 1 EC citation (if transcript available)?                        [Y/N]
LOCK-7-A6: 10yr UST rate stated?                                                    [Y/N]
LOCK-7-A7: If any CAGR negative → RED FLAG block with root cause?                  [Y/N]
```

ALL must = YES. Analysis LOCKs failing = you skipped your job, go back and write it.

---

## HANDOFF_STEP7

Save to `cache/{TICKER}/handoff_step7.json`:

```json
{
  "_meta": {
    "ticker": "{TICKER}",
    "step": "step7",
    "generated": "YYYY-MM-DDTHH:MM:SS",
    "data_as_of": "LTM ending YYYY-MM-DD",
    "executor_version": "v10.1"
  },
  "ttm_ocf": 0.0,
  "ttm_standard_fcf": 0.0,
  "ttm_strict_fcf": 0.0,
  "ttm_wc_normalized_fcf": 0.0,
  "ttm_ocf_margin_pct": 0.0,
  "ttm_standard_fcf_margin_pct": 0.0,
  "ttm_strict_fcf_margin_pct": 0.0,
  "ttm_capex_intensity_pct": 0.0,
  "ttm_sbc_revenue_pct": 0.0,
  "ttm_ocf_ni_pct": 0.0,
  "ttm_standard_fcf_yield_pct": 0.0,
  "ttm_strict_fcf_yield_pct": 0.0,
  "ttm_fcf_ev_yield_pct": 0.0,
  "capex_da_ratio_ttm": 0.0,
  "fcf_cagr_10yr": 0.0,
  "fcf_cagr_5yr": 0.0,
  "fcf_cagr_3yr": 0.0,
  "fcf_growth_momentum": "ACCELERATING/DECELERATING/STABLE",
  "capital_priority_1": "BUYBACK/CAPEX/DIVIDEND/MA/DELEVERAGE",
  "buyback_share_reduction_5yr_pct": 0.0,
  "buyback_share_reduction_annual_pct": 0.0,
  "dividend_payout_strict_fcf_pct": 0.0,
  "fcf_per_share_ttm": 0.0,
  "fcf_eps_ratio_ttm": 0.0,
  "wc_anomaly_detected": false,
  "key_cf_strength": "[from Conclusion analysis]",
  "key_cf_risk": "[from Conclusion analysis]"
}
```

-> HANDOFF_STEP7 consumed by Step 8, Step 12.5, Step 13-16.

**Next Step**: Step 8 (Three-Statement Cross-Check & Health Verdict).
