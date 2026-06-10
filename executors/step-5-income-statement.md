# Step 5: Income Statement Analysis (10-Year)
# Version: v10.1 — DATA/ANALYSIS split
# Pre-requisite: `python scripts/step5_prepare.py {TICKER}` already ran, `step5_data.json` exists

<instructions>
This executor has TWO distinct zones:
- **DATA ZONE** (Section 5a, 5c tables): Format numbers from `step5_data.json`. Do NOT recalculate.
- **ANALYSIS ZONE** (Section 5b, 5c interpretation): LLM MUST write original analysis. This is your primary job.

Token budget guidance: ~30% on data formatting, ~70% on analysis writing.

**Hard Rules:**
- Never recalculate numbers that are already in step5_data.json
- GAAP PE must be > Non-GAAP PE (if violated, flag as data error)
- Never mix GAAP and Non-GAAP in same calculation

> **MANDATORY: See `executors/ttm-display-rules.md` for TTM display rules.**
> IS is a flow statement — last column must be LTM (latest 4Q sum), not latest full FY.
> Current PE must use LTM EPS. Column header: `LTM (ending YYYY-MM-DD)`.
</instructions>

<data_source>
ALL numerical data comes from: `cache/{TICKER}/step5_data.json`

The JSON contains:
- `is_table[]` — 10yr annual + LTM, each row has: revenue_B, gm_pct, om_pct, nm_pct, eps, shares_B, sbc_B, ebitda_B, etc.
- `cagr_table{}` — Revenue/GP/EBIT/NI/EPS x 10yr/5yr/3yr CAGR
- `pe_channel{}` — p10/p25/p50/p75/p90, current_ttm_pe, current_percentile, fair_value_bear/base/bull
- `gng_ratio{}` — 5yr history of GAAP/Non-GAAP EPS ratio + median
- `product_segment_trends[]` — segment revenue, pct_of_total, CAGR
- `geo_segment_trends[]` — geo revenue, pct_of_total, CAGR
- `_meta{}` — ticker, ltm_end_date, current_price, ltm_eps

Supplementary (for analysis context, NOT for numbers):
- `cache/{TICKER}/earnings_call_summary.json` — management guidance + key numbers
</data_source>

---

## ============================================================
## 5a: DATA ZONE — IS Table + CAGR Table (from step5_data.json)
## ============================================================

### Instructions for 5a

1. **Read** `step5_data.json` → `is_table[]` array
2. **Format** into markdown table. Columns = each entry's `fy_label`. Last column = LTM.
3. **Do NOT recalculate** any values. Copy `revenue_B`, `gm_pct`, `om_pct`, etc. directly.
4. **CAGR table**: Read from `cagr_table{}`, format as 5-metric x 3-period table.
5. **Segment tables** (if available): Read from `product_segment_trends[]` / `geo_segment_trends[]`.

Output: Standard IS table (~20 line items) + CAGR table + Segment tables.

This section should be mechanical formatting only — no commentary, no interpretation.

```
TABLE 5a: Income Statement (10-Year + LTM)
Source: step5_data.json

| Line Item          | FY-9 | FY-8 | ... | FY0 | LTM (ending MM/DD/YY) |
|--------------------|------|------|-----|-----|------------------------|
| Revenue ($B)       |      |      |     |     |                        |
| YoY Growth %       |  --  |      |     |     |                        |
| Cost of Revenue    |      |      |     |     |                        |
| Gross Profit       |      |      |     |     |                        |
| Gross Margin %     |      |      |     |     |                        |
| R&D ($B)           |      |      |     |     |                        |
| R&D % of Rev       |      |      |     |     |                        |
| SGA ($B)           |      |      |     |     |                        |
| SGA % of Rev       |      |      |     |     |                        |
| Total OpEx         |      |      |     |     |                        |
| EBIT ($B)          |      |      |     |     |                        |
| Operating Margin % |      |      |     |     |                        |
| Interest Expense   |      |      |     |     |                        |
| Other Inc/(Exp)    |      |      |     |     |                        |
| Pre-Tax Income     |      |      |     |     |                        |
| Income Tax         |      |      |     |     |                        |
| Eff. Tax Rate %    |      |      |     |     |                        |
| GAAP Net Income    |      |      |     |     |                        |
| Net Margin %       |      |      |     |     |                        |
| GAAP EPS (dil)     |      |      |     |     |                        |
| Diluted Shares (B) |      |      |     |     |                        |
| D&A ($B)           |      |      |     |     |                        |
| SBC ($B)           |      |      |     |     |                        |
| SBC % of Rev       |      |      |     |     |                        |
| EBITDA ($B)        |      |      |     |     |                        |
| EBITDA Margin %    |      |      |     |     |                        |

TABLE 5a-2: Triple CAGR
Source: step5_data.json → cagr_table

| Metric    | 10-Year | 5-Year | 3-Year |
|-----------|---------|--------|--------|
| Revenue   |   %     |   %    |   %    |
| Gross Profit |  %   |   %    |   %    |
| EBIT      |   %     |   %    |   %    |
| Net Income|   %     |   %    |   %    |
| EPS       |   %     |   %    |   %    |

[If segment data available:]
TABLE 5a-3: Product Segment Trends
TABLE 5a-4: Geo Segment Trends
```

---

## ============================================================
## 5b: ANALYSIS ZONE — Trend Analysis (LLM MUST WRITE)
## ============================================================

### Instructions for 5b

**THIS IS YOUR PRIMARY VALUE-ADD. Do not skip or abbreviate.**

Read the numbers from the tables you just formatted in 5a + earnings call summary.
Write trend analysis following these rules:

### Materiality Filter

For each P&L line item, apply this filter to decide depth of analysis:

| Category | Criteria | Required Output |
|----------|----------|-----------------|
| **Must Analyze** | >10% of Rev AND trend changed >300bp or >20% over 3yr | 2-3 sentences + root cause + EC citation |
| **Flag Only** | >5% of Rev but stable, OR small item with big change | Arrow + 1 sentence |
| **Data Only** | <5% of Rev and stable | No comment needed |

**Operating Margin must ALWAYS be analyzed regardless of materiality.**

### Required Analysis Points (write each that qualifies as "Must Analyze")

For each qualifying item, write in this structure:
```
**[Item Name]**: [direction arrow] [X]% -> [Y]% over [N]yr ([+/-Zbps])
[Root cause explanation — be specific: product mix? pricing? input costs? M&A? restructuring?]
[EC citation if available]: "[EC Q#'YY Speaker]: '[paraphrased guidance]'"
[Sustainability judgment]: Is this structural or cyclical? What would reverse it?
```

Items to evaluate (analyze if material, flag if borderline, skip if immaterial):

1. **Revenue Growth**: Accelerating/stable/decelerating? Organic vs M&A? Compare 10yr vs 5yr vs 3yr CAGR direction.
2. **Gross Margin**: Pricing power signal. Product mix shift? Input cost change? Segment-driven?
3. **R&D % of Revenue**: Investing more or leveraging scale? Compare to peers.
4. **SGA % of Revenue**: Go-to-market efficiency improving? Fixed cost leverage?
5. **Operating Margin**: PRIMARY ANALYSIS — what's the dominant driver of expansion/compression? Decompose into GM change + OpEx leverage.
6. **Net Margin**: Does it diverge from OM trend? Why? (interest, taxes, one-time items)
7. **SBC % of Revenue**: If >7% or changed >200bp — flag dilution impact on FCF.
8. **Effective Tax Rate**: If <10%, >35%, or volatile — investigate (tax reform? geographic shift? credits?)
9. **Diluted Shares**: If changed >5% over 5yr — quantify buyback vs SBC offset. Net diluter or reducer?
10. **EBITDA Margin**: Does it tell a different story from OM? (D&A trend matters)

### Cross-P&L Checks (MUST include)

- **Operating Leverage**: Compare Revenue CAGR vs EBIT CAGR.
  - EBIT CAGR > Revenue CAGR = positive leverage (costs growing slower)
  - EBIT CAGR < Revenue CAGR = negative leverage (costs growing faster)
  - Quantify: "[X]pp of leverage over [N]yr"
- **EPS vs NI divergence**: EPS CAGR > NI CAGR = buyback boost. EPS CAGR < NI CAGR = dilution drag. Quantify the gap.
- **Growth Quality Summary** (1-2 sentences): Is this company growing through pricing power, volume, M&A, or financial engineering (buybacks)?

### Earnings Call Integration (MANDATORY if transcript available)

- Any margin change >200bp MUST reference management's explanation from `earnings_call_summary.json`
- Revenue growth narrative must cite at least 1 management guidance data point
- If management guidance contradicts the data trend, FLAG IT:
  "NOTE: Management guided [X] but data shows [Y] — divergence requires investigation in Step 9."

### Minimum Output Requirements

- At least 5 distinct analytical points (not just restating numbers)
- At least 2 EC citations (if earnings call data available)
- Operating Leverage check with quantified pp
- EPS vs NI divergence check
- Growth Quality Summary sentence
- Total: ~300-500 words for this section

---

## ============================================================
## 5c: MIXED ZONE — PE Derivation (Data from JSON + LLM Interpretation)
## ============================================================

> **IMPORTANT**: This section follows `executors/pe-valuation-framework.md` SECTION 1-3.

### 5c DATA (from step5_data.json — format only, do not recalculate)

Read from `pe_channel{}` and `gng_ratio{}` in step5_data.json:

```
===================================================================
Step 5c: GAAP/Non-GAAP PE Derivation
===================================================================
Source: step5_data.json

Current Price: $XXX.XX (date from _meta.current_price)
LTM EPS: $X.XX (from _meta.ltm_eps)
LTM GAAP PE: XX.Xx (from pe_channel.current_ttm_pe)

[Historical PE Percentile Channel] (from pe_channel)
  Data points: X total, X after cleaning (excluded: [years])
  P10: XX.Xx | P25: XX.Xx | P50: XX.Xx | P75: XX.Xx | P90: XX.Xx
  Current TTM PE: XX.Xx -> Percentile: ~P[XX]

[GAAP/Non-GAAP Conversion Ratio] (from gng_ratio)
  [Year-by-year from gng_ratio.history]
  Median ratio: X.XXx

[Fair Value Estimates] (from pe_channel)
  Direction A (PE -> Price):
    Bear (P25):  $XXX | Base (P50): $XXX | Bull (P75): $XXX
    Current price $XXX -> [X]% [above/below] base fair value
===================================================================
```

### 5c ANALYSIS (LLM MUST WRITE — do not skip)

After formatting the PE data above, write interpretation covering ALL of these:

**1. PE Percentile Interpretation** (2-3 sentences)
- Where does the current PE sit in the historical range? Is this justified?
- What growth rate / margin trajectory would justify the current percentile?
- Has the PE range shifted structurally (e.g., post-COVID re-rating)?

**2. G/NG Ratio Trend** (1-2 sentences)
- Is the ratio improving (SBC shrinking relative to earnings) or deteriorating?
- Implication for valuation: which EPS basis should carry more weight?

**3. Valuation Signal** (2-3 sentences)
- Synthesize: Is the stock fairly valued, overvalued, or undervalued based on historical PE?
- What assumptions are baked into the current price? (implied growth, implied margin)
- Key risk: What would cause PE to compress to P25? What would push it to P75?

**4. PEG Validation** (if applicable — EPS growth >5%)
- Forward PE / FY+2E EPS growth = PEG
- Interpret: <0.8 undervalued / 0.8-1.2 fair / 1.2-1.8 premium / >1.8 expensive / >2.5 justify

### Minimum Output for 5c Analysis
- At least 8 sentences of interpretation (not restating numbers)
- Must state 10yr UST rate context for PE valuation
- Must conclude with a directional signal: [Undervalued / Fair / Stretched / Overvalued]

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating any output, confirm internally:

```
LOCK-5-1: IS table uses data from step5_data.json (not recalculated from raw JSON)?     [Y/N]
LOCK-5-2: Last column = LTM with correct end date?                                       [Y/N]
LOCK-5-3: CAGR table from step5_data.json cagr_table (not manually computed)?             [Y/N]
LOCK-5-4: PE channel from step5_data.json pe_channel (not manually computed)?              [Y/N]
LOCK-5-5: GAAP PE > Non-GAAP PE verified?                                                 [Y/N]
--- ANALYSIS CHECKS (NEW — these are the ones that matter) ---
LOCK-5-A1: 5b Trend Analysis has >= 5 distinct analytical points?                         [Y/N]
LOCK-5-A2: 5b includes Operating Leverage check with quantified pp?                       [Y/N]
LOCK-5-A3: 5b includes EPS vs NI divergence check?                                        [Y/N]
LOCK-5-A4: 5b includes Growth Quality Summary sentence?                                   [Y/N]
LOCK-5-A5: 5b has >= 2 EC citations (if earnings call data available)?                    [Y/N]
LOCK-5-A6: 5c PE interpretation has >= 8 sentences (not restating numbers)?               [Y/N]
LOCK-5-A7: 5c states 10yr UST rate for PE context?                                        [Y/N]
LOCK-5-A8: 5c ends with directional signal (Undervalued/Fair/Stretched/Overvalued)?       [Y/N]
```

ALL must = YES before output. If any LOCK-5-A* = NO, **stop and write the missing analysis**.
Data LOCKs (5-1 to 5-5) failing = data issue, investigate.
Analysis LOCKs (5-A1 to 5-A8) failing = you skipped your job, go back and write it.

---

## HANDOFF_STEP5

After completing all sections, save this JSON to `cache/{TICKER}/handoff_step5.json`:

```json
{
  "_meta": {
    "ticker": "{TICKER}",
    "step": "step5",
    "generated": "YYYY-MM-DDTHH:MM:SS",
    "data_as_of": "LTM ending YYYY-MM-DD",
    "executor_version": "v10.1"
  },
  "revenue_ttm_B": 0.0,
  "revenue_cagr_10yr": 0.0,
  "revenue_cagr_5yr": 0.0,
  "revenue_cagr_3yr": 0.0,
  "gm_pct_ttm": 0.0,
  "om_pct_ttm": 0.0,
  "nm_pct_ttm": 0.0,
  "rd_pct_ttm": 0.0,
  "sga_pct_ttm": 0.0,
  "ebitda_margin_ttm": 0.0,
  "sbc_rev_pct_ttm": 0.0,
  "net_income_ttm_B": 0.0,
  "eps_diluted_ttm": 0.0,
  "eps_nongaap_ttm": 0.0,
  "diluted_shares_ttm_M": 0.0,
  "tax_rate_effective_5yr_median": 0.0,
  "gaap_nongaap_ratio_5yr_median": 0.0,
  "ttm_gaap_pe": 0.0,
  "pe_percentile_current": "PXX",
  "pe_p10": 0.0,
  "pe_p25": 0.0,
  "pe_p50": 0.0,
  "pe_p75": 0.0,
  "pe_p90": 0.0,
  "growth_momentum": "ACCELERATING/DECELERATING/STABLE",
  "operating_leverage_direction": "POSITIVE/NEGATIVE/NEUTRAL",
  "key_is_strength": "[single sentence — from 5b analysis]",
  "key_is_risk": "[single sentence — from 5b analysis]",
  "valuation_signal_5c": "UNDERVALUED/FAIR/STRETCHED/OVERVALUED"
}
```

-> HANDOFF_STEP5 consumed by:
  Step 6 (Balance Sheet — ROIC context)
  Step 7 (Cash Flow — Revenue for FCF Margin, NI for OCF/NI)
  Step 8 (Cross-Check — profitability pillar scoring)
  Step 9-12b (Forecast — base margins, tax rate, G/NG ratio anchoring)
  Step 13-16 (Valuation — PE percentile channel, EPS baseline)

**Next Step**: Step 6 (Balance Sheet Analysis).
