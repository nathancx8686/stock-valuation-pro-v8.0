# Step 5: Income Statement Analysis (10-Year)

<instructions>
Analyze 10-year income statement trends, identify revenue quality and cost structure patterns, and derive current GAAP/Non-GAAP PE baseline.

**Hard Rules:**
- Never use historical PE from memory — look up from data
- GAAP PE must be > Non-GAAP PE (if violated, calculation error — rework immediately)
- Never mix GAAP and Non-GAAP in same calculation
</instructions>

<data_inputs>
- Annual income statements: `cache/{TICKER}/income_statement_annual.json` (10+ years)
- Quarterly income statements: `cache/{TICKER}/income_statement_quarterly.json`
- TTM data: Manually calculated in Step 0
- Income statement growth: `cache/{TICKER}/income_statement_growth.json`
- Current price + diluted shares: From Step 0
- Historical PE: `cache/{TICKER}/key_metrics_annual.json`
</data_inputs>

<analysis_steps>

## 5a: Build 10-Year Income Statement Table

1. **Extract** all line items for FY-9 through FY-1 from annual data.
2. **Use** manual TTM from Step 0 as FY0 column.
3. **Calculate** derived metrics: gross margin %, R&D % of revenue, SGA % of revenue, operating margin %, net margin %, EBITDA margin %, SBC % of revenue.
4. **Calculate** YoY growth % for revenue.
5. **If** company public <10 years, leave early columns blank.

Output table (~20 line items):
| Line Item | FY-9 | FY-8 | ... | FY-1 | FY0 (TTM) |
|-----------|------|------|-----|------|-----------|
| Revenue ($M) | | | | | |
| YoY Growth % | — | | | | |
| Cost of Revenue | | | | | |
| Gross Profit | | | | | |
| Gross Margin % | | | | | |
| R&D ($M) | | | | | |
| R&D % of Revenue | | | | | |
| SGA ($M) | | | | | |
| SGA % of Revenue | | | | | |
| Total OpEx | | | | | |
| Operating Income (EBIT) | | | | | |
| Operating Margin % | | | | | |
| Interest Expense | | | | | |
| Other Income/(Expense) | | | | | |
| Pre-Tax Income | | | | | |
| Income Tax | | | | | |
| Effective Tax Rate % | | | | | |
| GAAP Net Income | | | | | |
| Net Margin % | | | | | |
| GAAP EPS (diluted) | | | | | |
| Diluted Shares (M) | | | | | |
| D&A ($M) | | | | | |
| SBC ($M) | | | | | |
| SBC % of Revenue | | | | | |
| EBITDA ($M) | | | | | |
| EBITDA Margin % | | | | | |

## 5b: Trend Analysis

### Calculate Triple CAGR

6. **Calculate** CAGR for 10yr, 5yr, and 3yr periods:

| Period | Revenue | Gross Profit | EBIT | Net Income | EPS |
|--------|---------|-------------|------|-----------|-----|
| 10-Year | % | % | % | % | % |
| 5-Year | % | % | % | % | % |
| 3-Year | % | % | % | % | % |

### Apply Materiality Rule to Each Trend

7. **Analyze** each trend using this materiality filter:
   - **Must Analyze** (2-3 sentences + cause): Item >10% of Revenue AND trend changed >300bp or >20% over period
   - **Flag Only** (arrow + 1 sentence): Item >5% but stable, OR small item with big change
   - **Data Only** (no comment): Item <5% and stable

8. **Always analyze** Operating Margin trend regardless of materiality — it's the most important profitability metric.

Required trend assessments (if material):
- **Revenue Growth**: Accelerating / stable / decelerating? Organic vs M&A?
- **Gross Margin**: Pricing power? Product mix shift? Input cost change?
- **R&D % of Revenue**: Investing more or leveraging scale?
- **SGA % of Revenue**: Go-to-market efficiency improving?
- **Operating Margin**: What's the primary driver of expansion/compression?
- **Net Margin**: Does it diverge from OM trend? Why? (interest, taxes, one-time)
- **SBC % of Revenue**: If >7% or changed >200bp, flag for FCF impact
- **Effective Tax Rate**: If <10%, >35%, or volatile, investigate
- **Diluted Shares**: If changed >5%, quantify buyback vs SBC offset

<guidelines>
- **Distinguish growth sources**: Revenue growing 20% from M&A is very different from 20% organic. Check if acquired revenue is inflating the CAGR.
- **Look for margin inflection points**: Did margins shift sharply in a specific year? Identify the cause (new product launch, restructuring, pricing change, COVID).
- **Compare growth rates across the P&L**: If Revenue CAGR > EBIT CAGR, operating leverage is negative (costs growing faster). If EBIT CAGR > Revenue CAGR, positive leverage.
- **Question sustainability**: A gross margin that expanded 500bp in 2 years — is this a structural shift or a cyclical peak?
- **Watch EPS vs Net Income divergence**: If EPS CAGR > NI CAGR, buybacks are boosting per-share growth. If EPS CAGR < NI CAGR, dilution is eroding it.
</guidelines>

## 5c: GAAP/Non-GAAP PE Derivation

> **IMPORTANT**: This section follows `executors/pe-valuation-framework.md` SECTION 1-3.
> All PE percentile calculations, data cleaning, and dual-path validation rules are defined there.

### Identify One-Time Items

9. **Scan** TTM and last 3 years for one-time items (asset sales, restructuring, goodwill impairment, legal settlements).
10. **Quantify** each item's impact on net income.
11. **Check** M&A integration: any acquisition >20% of market cap in last 5 years? Calculate annual intangible amortization impact.

### Calculate PE

12. **Calculate** GAAP EPS = GAAP Net Income (TTM) / Diluted Shares.
13. **Calculate** GAAP PE = Current Price / GAAP EPS.
14. **Calculate** Adjusted GAAP EPS (excluding identified one-time items).
15. **Calculate** Non-GAAP EPS by adding back (tax-adjusted): intangible amortization, SBC, other adjustments.
16. **Calculate** Non-GAAP PE = Current Price / Non-GAAP EPS.
17. **Verify**: GAAP PE > Non-GAAP PE (must always hold; if not, rework).

### Historical PE Percentile Channel (per PE Framework SECTION 1.2)

18. **Extract** 10-year TTM GAAP PE from `key_metrics_annual.json`.
19. **Clean data** — remove from percentile calculation:
    - Years with GAAP EPS < 0
    - Years with GAAP EPS YoY change > +/-80% (one-time distortions)
    - Years with PE > 3 sigma from mean (note but exclude)
20. **Calculate** percentile anchors from cleaned series:
    - P10 (extreme low), P25 (bear), P50 (median/base), P75 (bull), P90 (extreme high)
21. **Determine** current TTM PE percentile position and interpret:
    - P0-P25: significantly undervalued
    - P25-P40: below average, safety margin exists
    - P40-P60: fair value zone
    - P60-P75: above average, needs growth support
    - P75-P90: significantly overvalued, needs strong catalyst
    - P90+: extreme overvaluation

### GAAP / Non-GAAP Conversion Ratio (per PE Framework SECTION 2.2)

22. **Calculate** GAAP EPS / Non-GAAP EPS ratio for each of the past 5 fiscal years.
23. **Take median** as the "stable conversion ratio".
24. **Assess trend**: ratio rising (quality improving) vs falling (SBC/amortization growing).

### Current Fair Value Estimate (per PE Framework SECTION 3)

25. **Direction A** — PE to price:
    - Fair value (base) = P50 GAAP PE x TTM GAAP EPS
    - Fair value (bull) = P75 GAAP PE x TTM GAAP EPS
    - Fair value (bear) = P25 GAAP PE x TTM GAAP EPS
    - Over/under valuation % vs current price
26. **Direction B** — Price to implied PE:
    - Implied TTM GAAP PE = Current Price / TTM GAAP EPS
    - Implied Forward PE = Current Price / (FY+1E Non-GAAP EPS x conversion ratio)
    - What percentile does this imply?
27. **PEG validation** (if EPS growth >5%):
    - PEG = Forward PE / FY+2E EPS YoY growth %
    - Interpret: <0.8 undervalued / 0.8-1.2 fair / 1.2-1.8 premium / >1.8 expensive / >2.5 requires justification
    - If growth <5%, use dividend + buyback yield analysis instead

</analysis_steps>

<output_format>
```
===================================================================
Step 5c: GAAP/Non-GAAP PE Derivation
===================================================================

Current Price: $XXX.XX (date: YYYY-MM-DD)
Diluted Shares: XXX.X M

[GAAP Earnings]
  GAAP Net Income (TTM):     $XXXX M
  GAAP EPS (TTM):            $X.XX
  GAAP PE:                   XX.Xx

[One-Time Items in TTM] (if any)
  [Item 1]:                  +/- $XXX M
  [Item 2]:                  +/- $XXX M
  Total one-time impact:     +/- $XXX M

[Adjusted GAAP Earnings] (excluding one-time items)
  Adj. GAAP Net Income:      $XXXX M
  Adj. GAAP EPS:             $X.XX
  Adj. GAAP PE:              XX.Xx

[Non-GAAP Adjustments] (from company's official reconciliation)
  + Intangible Amortization (tax-adj):    +$X.XX/share
  + SBC (tax-adj):                        +$X.XX/share
  + Other adjustments (tax-adj):          +$X.XX/share
  Total Non-GAAP add-backs:               +$X.XX/share

[Non-GAAP Earnings]
  Non-GAAP EPS (TTM):        $X.XX
  Non-GAAP PE:               XX.Xx

[Sanity Checks]
  GAAP PE > Non-GAAP PE?                  YES/NO (MUST be YES)
  Non-GAAP add-backs % of GAAP earnings:  XX% (flag if >50%)
  Adj. Ratio (Non-GAAP EPS / GAAP EPS):   X.XXx

[Historical PE Percentile Channel] (10yr, cleaned)
  Data points used: X / 10 (excluded: [list years removed and why])
  P10: XX.Xx | P25: XX.Xx | P50: XX.Xx | P75: XX.Xx | P90: XX.Xx
  Current TTM GAAP PE: XX.Xx -> Percentile: ~P[XX]
  Interpretation:  [Undervalued / Fair / Overvalued]

[GAAP/Non-GAAP Conversion Ratio]
  FY-4: X.XX | FY-3: X.XX | FY-2: X.XX | FY-1: X.XX | FY0: X.XX
  Median ratio: X.XX
  Trend: [Improving / Stable / Deteriorating]

[Current Fair Value Estimate]
  Direction A (PE -> Price):
    Bear (P25):  $XXX | Base (P50): $XXX | Bull (P75): $XXX
    Current price $XXX -> [X]% [above/below] base fair value

  Direction B (Price -> Implied PE):
    Implied TTM GAAP PE:  XX.Xx (P[XX] percentile)
    Implied Forward PE:   XX.Xx
    Implied growth needed: XX% EPS CAGR to justify

  PEG Validation:
    Forward PE / FY+2E growth = XX.X / XX% = X.Xx
    Assessment: [Undervalued / Fair / Premium / Expensive]
===================================================================
```

**Next Step**: Step 6 (Balance Sheet Analysis).
</output_format>
