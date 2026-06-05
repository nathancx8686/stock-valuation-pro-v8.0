# Step 7: Cash Flow Analysis (10-Year)

<instructions>
Assess cash generation quality, FCF sustainability, capital allocation priorities, and per-share cash returns. Strict FCF = OCF - CapEx - SBC is the primary cash metric.

**Hard Rules:**
- ALWAYS show explicit FCF calculation: OCF - CapEx = FCF, FCF - SBC = Strict FCF
- NEVER use API's `free_cash_flow` field
- CapEx shown as positive number (cash outflow) in the derivation
</instructions>

<data_inputs>
- Annual cash flow: `cache/{TICKER}/cash_flow_annual.json` (10+ years)
- Quarterly cash flow: `cache/{TICKER}/cash_flow_quarterly.json`
- TTM cash flow: Manually calculated in Step 0
- Income statement data from Step 5 (for OCF/NI ratio, revenue for margin calcs)
- Balance sheet data from Step 6 (for ending cash balance verification)
</data_inputs>

<analysis_steps>

## 7a: Build 10-Year Cash Flow Statement Table

1. **Extract** all line items for FY-9 through FY-1 from annual data.
2. **Use** manual TTM from Step 0 as FY0.
3. **Calculate** derived metrics: OCF margin, CapEx intensity, SBC % of revenue, OCF/NI ratio, FCF/NI ratio.

Output table must include:
- **Operating**: Net Income, +D&A, +SBC, +Other non-cash, WC changes (AR, Inventory, AP, Other), **OCF total**, OCF Growth YoY%, OCF Margin%
- **Investing**: CapEx, CapEx % of Revenue, Acquisitions/Disposals, Investment purchases/sales, **Net Investing**
- **Financing**: Debt issued/repaid, Equity issued/repurchased, Dividends paid, **Net Financing**
- **Summary**: Net Change in Cash, Ending Cash Balance
- **FCF Section**: OCF, -CapEx, =FCF (standard), -SBC, =**Strict FCF**
- **FCF Metrics**: FCF Margin%, Strict FCF Margin%, CapEx Intensity%, SBC/Revenue%, OCF/NI%, FCF/NI%

## 7b: Trend Analysis

### Calculate Triple CAGR

4. **Calculate** CAGR for 10yr, 5yr, 3yr:

| Period | OCF CAGR | FCF CAGR | Strict FCF CAGR |
|--------|---------|---------|----------------|
| 10-Year | % | % | % |
| 5-Year | % | % | % |
| 3-Year | % | % | % |

### Cash Generation Quality

5. **Assess** OCF/Net Income ratio trend:
   - >100% consistently: Excellent — cash exceeds reported earnings
   - 80-100% consistently: Good quality
   - Volatile or <80%: Investigate WC swings or one-time items

6. **Assess** working capital impact: consistent source or use of cash? Why?

### FCF Quality

7. **Assess** CapEx intensity trend (CapEx/Revenue):
   - Declining: Infrastructure maturing (positive for FCF)
   - Rising: Growth investment cycle (may suppress FCF temporarily)
   - Benchmarks: Software 3-8%, Hardware/Semi 10-20%, Capital-intensive 20%+

8. **Assess** SBC % of Revenue trend:
   - Rising: Dilution accelerating, strict FCF lags standard FCF
   - Declining: Compensation efficiency improving
   - Benchmarks: High-growth tech 8-15%, Mature tech 3-7%, Non-tech <3%

<guidelines>
- **Compare FCF growth to revenue growth**: If revenue grows 15% but FCF grows 5%, the company is investing heavily — sustainable or wasteful?
- **Watch for OCF quality manipulation**: Companies can boost OCF by: extending AP (delaying supplier payments), factoring receivables (selling AR), capitalizing expenses that should be expensed. Check if WC "source of cash" is repeatable.
- **Separate maintenance CapEx from growth CapEx**: D&A approximates maintenance CapEx. If CapEx >> D&A, the excess is growth investment. If CapEx ≈ D&A, company is barely maintaining assets.
- **Question SBC trends**: SBC declining as % of revenue could mean the company is mature (good) or underpaying talent (risk). Check employee turnover and Glassdoor reviews for context.
- **Think about FCF conversion by cycle**: In cyclical businesses (semis), FCF swings wildly. Use 5yr average, not single year.
</guidelines>

## 7c: Capital Allocation Analysis (5-Year Cumulative)

9. **Calculate** 5-year cumulative figures for all capital deployment categories.
10. **Determine** allocation priorities: Reinvestment (CapEx + M&A) vs Shareholder Returns (Buyback + Dividends) vs Deleveraging.
11. **Assess** buyback effectiveness: Did net share count actually decrease over 5 years?
12. **Assess** dividend sustainability: Payout ratio as % of FCF.

## 7d: FCF Per Share Analysis

13. **Calculate** FCF per share for each of last 5 years.
14. **Compare** FCF/share growth to EPS growth:
    - FCF/share ≥ EPS growth: Excellent earnings quality
    - FCF/share < EPS growth: Earnings quality concern
    - FCF/share declining while EPS growing: Red flag

</analysis_steps>

<output_format>
```
===================================================================
Step 7: Capital Allocation Summary (Last 5 Years Cumulative)
===================================================================

[Cash Generated]
  Cumulative OCF (5yr):              $XXXX M
  Cumulative Strict FCF (5yr):       $XXXX M

[Cash Deployed]
  CapEx (5yr total):                 $XXXX M  (XX% of OCF)
  M&A / Acquisitions (5yr total):    $XXXX M  (XX% of OCF)
  Share Repurchases (5yr total):     $XXXX M  (XX% of OCF)
  Dividends (5yr total):            $XXXX M  (XX% of OCF)
  Debt Repayment (5yr total):       $XXXX M  (XX% of OCF)

[Capital Allocation Mix]
  Reinvestment (CapEx + M&A):        XX% of OCF
  Shareholder Returns (Buyback+Div): XX% of OCF
  Deleveraging (Debt repayment):     XX% of OCF

[Assessment]
  Priority #1:  [Growth / Returns / Deleveraging]
  Buyback effectiveness: [Net share count change over 5yr: +X% / -X%]
  Dividend sustainability: [Payout ratio: XX% of FCF]
===================================================================

[FCF Per Share Trend]
| Metric | FY-4 | FY-3 | FY-2 | FY-1 | FY0 (TTM) | 5yr CAGR |
|--------|------|------|------|------|-----------|----------|
| Strict FCF ($M) | | | | | | |
| Diluted Shares (M) | | | | | | |
| FCF Per Share | | | | | | |
| GAAP EPS | | | | | | |
| FCF/EPS Ratio | | | | | | |
```

**Next Step**: Step 8 (Three-Statement Cross-Check).
</output_format>
