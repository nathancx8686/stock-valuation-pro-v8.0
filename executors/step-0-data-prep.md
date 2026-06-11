# Step 0: Data Preparation & Verification

<instructions>
Gather and verify ALL required financial data before any analysis begins. No analysis proceeds until data is confirmed by the user.

**MANDATORY FIRST COMMAND** (run this before ANYTHING else):
```
python scripts/fetch_financial_data.py --check {TICKER}
```
This pre-check will:
- Check if local FMP cache exists → report LOCAL_READY
- If not, auto-import from FMP data package → report IMPORTED
- If neither available → report NO_LOCAL_DATA (only then use MCP API)

**If output says `LOCAL_READY` or `IMPORTED`: use local data ONLY. Do NOT call MCP API.**
**If output says `NO_LOCAL_DATA`: fall back to MCP API (3yr data only).**

**Data Source Priority:**
1. **Primary**: Local FMP Premium JSON cache (`cache/{TICKER}/`) — 30yr data, instant
2. **Fallback**: Financial Datasets MCP API — 3yr data, paid

**Hard Rules:**
- NEVER call MCP API when pre-check shows LOCAL_READY or IMPORTED
- NEVER use the API's `free_cash_flow` field (definition opaque, values unreliable)
- NEVER trust API's `period=ttm` directly (may sum wrong quarters)
- ALWAYS calculate TTM manually from quarterly data
- ALWAYS cross-verify TTM against Fiscal.ai or Stockanalysis.com
- ALWAYS show full FCF calculation process
</instructions>

<data_inputs>
**From Local FMP Cache** (run `fetch_financial_data.py` or read directly):
```
cache/{TICKER}/
  income_statement_annual.json      (30yr)
  income_statement_quarterly.json   (120Q)
  balance_sheet_annual.json         (30yr)
  balance_sheet_quarterly.json      (120Q)
  cash_flow_annual.json             (30yr)
  cash_flow_quarterly.json          (120Q)
  key_metrics_annual.json           (30yr)
  key_metrics_ttm.json
  ratios_annual.json / ratios_ttm.json
  analyst_estimates.json            (FY+1 to FY+5)
  profile.json / quote.json
  historical_price_eod.json         (daily bars)
  enterprise_values_annual.json
  grades_consensus.json
  price_target_consensus.json
  revenue_product_segments.json
  revenue_geo_segments.json
```

**If no local cache exists**: Use `import_fmp_package.py` to import FMP data package, or fall back to MCP API.
</data_inputs>

<analysis_steps>

## 0a: Load Financial Statements & Calculate TTM

1. **Load** annual IS/BS/CF data (10+ years) from cache.
2. **Load** quarterly data (latest 8 quarters minimum).
3. **Calculate** TTM manually using one of two methods:

```
Method 1 (preferred): Annual ± quarterly diff
  TTM = Latest Annual - Q1_of_that_annual + Q1_of_next_year
  Example (MRVL, FY ends Jan):
    TTM(May 2026) = FY2026 annual - Q1_FY2026 + Q1_FY2027

Method 2: Sum latest 4 quarters
  TTM = Q(latest) + Q(-1) + Q(-2) + Q(-3)
  Note: If API doesn't return Q4 separately:
    Q4 = Annual - Q1 - Q2 - Q3 (derive manually)
```

4. **Cross-verify** TTM Revenue/NI/OCF against Fiscal.ai or Stockanalysis.com. Flag discrepancies >5%.

5. **Calculate** Strict FCF — show full derivation:
```
  OCF              = $XXXX M
  - CapEx          = $XXXX M   (from investing activities)
  ─────────────────────────────
  Free Cash Flow   = $XXXX M
  - SBC            = $XXXX M   (stock-based compensation)
  ─────────────────────────────
  Strict FCF       = $XXXX M   (true shareholder cash flow)
```

6. **Flag** any one-time items in TTM period (spinoff gains, M&A charges, asset sales, restructuring).
7. **Flag** any line item with >30% YoY change — double-check against prior quarter filing.

<guidelines>
- **Challenge your TTM**: Ask "does this TTM revenue match what the company reported in its latest earnings release?" If not, investigate.
- **Think about fiscal year alignment**: Companies with non-calendar fiscal years (MRVL ends Jan, AAPL ends Sep) require extra care matching quarters to calendar periods.
- **Watch for double-counting**: When summing 4 quarters, verify no overlap (e.g., Q4 already included in annual).
- **Question anomalies**: If OCF/NI ratio is <60% or >150%, investigate — could be legitimate (large D&A, WC swings) or data error.
</guidelines>

## 0b: Load Current Stock Price & Historical Data

1. **Extract** current price from `quote.json` or `historical_price_eod.json` (latest entry).
2. **Record** the date of price snapshot — must be within 1 trading day.
3. **Extract** historical PE data from `key_metrics_annual.json`: identify 5yr low/mid/high PE.
4. **Note** if current PE is at extremes (>80th or <20th percentile of 5yr range).
5. **Extract** Beta from profile or key_metrics. Apply Blume adjustment: `Blume_Beta = 0.67 × Raw_Beta + 0.33`.

## 0c: Load Analyst Consensus

1. **Extract** from `analyst_estimates.json`: FY+1E and FY+2E Revenue & EPS consensus.
2. **Verify** analyst count ≥ 4 for consensus credibility.
3. **Confirm** which fiscal year the estimates refer to (FY2026? FY2027?).
4. **Flag** if consensus appears stale (>6 months old) or if FY+1E/FY+2E growth rates are identical to historical (may signal lazy consensus).

## 0d: Extract Management Guidance

1. **Search** latest earnings call transcript for keywords: "guidance", "expect", "target", "outlook".
2. **Record** exact quote (verbatim, not paraphrased).
3. **Compare** guidance vs consensus: if divergence >20%, flag for Step 9 investigation.
4. **If no guidance found**, record "No forward guidance stated" explicitly.

## 0e: Risk-Free Rate & Market Data

1. **Look up** current 10-Year US Treasury yield (risk-free rate).
2. **Record** Beta (raw) and calculate Blume-adjusted Beta.
3. **Document** if Beta is unusual (<0.5 or >2.0).

</analysis_steps>

<output_format>
After completing 0a-0e, fill this table and **wait for user confirmation** before proceeding.

```
===================================================================
[COMPANY_NAME] (TICKER) -- Step 0 Data Confirmation
===================================================================

【Data Source】
Source:                    [Local FMP Cache / MCP API / Mixed]
Cache Date:                [YYYY-MM-DD from _index.json]
Data Coverage:             [X years annual, X quarters]

【TTM Calculation】
TTM Method Used            = [Method 1: Annual±Q diff / Method 2: 4Q sum]
TTM Period                 = [e.g., "FY2026 - Q1_FY2026 + Q1_FY2027"]
Cross-verified with        = [Fiscal.ai / Stockanalysis.com] [YES/NO]

【Financial Data (TTM)】
Revenue                    = $XXXXX M
GAAP Net Income            = $XXXXX M
GAAP Net Margin            = XX.X%     (Calculated)
Operating Cash Flow (OCF)  = $XXXXX M
CapEx                      = $XXXXX M
Free Cash Flow (OCF-CapEx) = $XXXXX M
SBC                        = $XXXXX M
Strict FCF (FCF - SBC)     = $XXXXX M  ← Show calculation:
  OCF $XXXX - CapEx $XXXX = FCF $XXXX
  FCF $XXXX - SBC $XXXX   = Strict FCF $XXXX

【Balance Sheet (Latest Quarter)】
Latest Quarter             = [e.g., Q1 FY2027, May 2, 2026]
Total Cash + ST Investments = $XXXXX M
Total Debt                  = $XXXXX M
Net Cash / (Net Debt)       = $XXXXX M  (Calculated)
Diluted Shares Outstanding  = XXX.X M

【Current Valuation】
Current Price              = $XXX.XX   (Source: [cache/quote.json], date)
Current GAAP PE            = XX.X x    (Calculated)
Current Non-GAAP PE        = XX.X x    (If available)
Historical PE (5y)         = Low XX / Mid XX / High XX
Beta (raw)                 = X.XX
Beta (Blume-adjusted)      = X.XX      (Calculated: 0.67 × raw + 0.33)
Risk-Free Rate (10y)       = X.XX%     (Source: US Treasury, date)

【Analyst Consensus】
FY+1E Revenue              = $XXXXX M  (N analysts)
FY+1E EPS (if available)   = $X.XX     (N analysts)
FY+2E Revenue              = $XXXXX M  (N analysts)
FY+2E EPS (if available)   = $X.XX     (N analysts)

【Management Guidance (Latest Call)】
Latest Call Date           = YYYY-MM-DD
FY+1 Revenue Guidance      = [QUOTE] or "Not provided"
FY+1 Margin/EPS Guidance   = [QUOTE] or "Not provided"
Long-term Growth Target    = [QUOTE] or "Not provided"

【One-Time Items (If Any)】
One-time items in TTM:     = [List or "None"]
Impact on net income:      = [$ amount or "Not material"]

【Data Quality Flags】
YoY Changes >30%:          = [List items or "None"]
Unusual items flagged:     = [List or "None"]
API TTM vs Manual TTM match = [YES/NO, if NO explain divergence]

===================================================================
** USER CONFIRMS "OK" before proceeding to Step 1 **
===================================================================
```
</output_format>
