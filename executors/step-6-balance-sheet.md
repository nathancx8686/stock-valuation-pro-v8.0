# Step 6: Balance Sheet Analysis (10-Year)

<instructions>
Assess asset quality, liability structure, leverage health, and financial stability over 10 years. FY0 uses the latest quarterly balance sheet (point-in-time snapshot, not TTM).
</instructions>

<data_inputs>
- Annual balance sheets: `cache/{TICKER}/balance_sheet_annual.json` (10+ years)
- Quarterly balance sheets: `cache/{TICKER}/balance_sheet_quarterly.json` (latest = FY0)
- Enterprise values: `cache/{TICKER}/enterprise_values_annual.json`
- Key metrics: `cache/{TICKER}/key_metrics_annual.json` (for ROIC, ROE, ROA)
- Income statement data from Step 5 (for interest coverage, D/E calculations)
</data_inputs>

<analysis_steps>

## 6a: Build 10-Year Balance Sheet Table

1. **Extract** all line items for FY-9 through FY-1 from annual data.
2. **Use** latest quarterly BS as FY0 (BS is a point-in-time snapshot).
3. **Calculate** derived items: Book Value Per Share, Current Ratio, Quick Ratio.

Output ~30 line items covering: Current Assets (Cash, ST Investments, AR, Inventory, Other), Non-Current Assets (PP&E, Goodwill, Intangibles, LT Investments, Other), Total Assets, Current Liabilities (AP, Accrued Expenses, Deferred Revenue, ST Debt, Other), Non-Current Liabilities (LT Debt, Deferred Tax, Lease Liabilities, Other), Total Liabilities, Equity (Common Stock+APIC, Retained Earnings, AOCI), Total Equity.

## 6b: Build Key Ratio Table (10 Years)

4. **Calculate** all ratios for each year with trend arrows:

| Category | Ratios |
|----------|--------|
| **Liquidity** | Current Ratio, Quick Ratio, Cash/Total Assets % |
| **Asset Composition** | AR % of Rev, Inventory % of COGS, PP&E % of Assets, Goodwill+Intangibles % of Assets, Goodwill+Intangibles % of Equity |
| **Leverage** | Total Debt ($M), Net Debt ($M), Debt/Equity, Net Debt/EBITDA, Interest Coverage (EBITDA/IntExp) |
| **Returns** | ROE %, ROA %, ROIC % |

## 6c: Trend Analysis

5. **Apply** same materiality rule as Step 5: Must Analyze (>10% of Assets AND >20% change), Flag Only, Data Only.

6. **Analyze** each material trend:

- **Cash Position**: Accumulating from operations or from financing? Cash burn sustainable?
- **AR Trend** (AR % of Revenue): If growing faster than revenue → collection issue? Channel stuffing?
- **Inventory Trend** (Inventory % of COGS): Building = demand slowdown? Strategic stockpile? Declining = strong demand?
- **PP&E Trend**: More or less capital intensive? Where in capex cycle?
- **Goodwill & Intangibles**: If >30% of assets → M&A-heavy, impairment risk. Declining = amortization (OK) or impairment (bad)?
- **Debt Structure**: Growing or shrinking? ST vs LT mix? Upcoming maturities?
- **Equity Trend**: Retained earnings growing (profitable) or shrinking (losses/buybacks)?

<guidelines>
- **Distinguish between "good" and "bad" leverage**: A company borrowing at 3% to buy back stock yielding 5% FCF is different from one borrowing to fund operating losses.
- **Watch for hidden liabilities**: Operating leases (now on BS), pension obligations, contingent liabilities may not appear in headline numbers.
- **Question negative equity**: If total equity is negative (e.g., McDonald's, Starbucks), is it from aggressive buybacks (sign of strength) or accumulated losses (weakness)?
- **Compare absolute vs relative debt**: $100B of debt at Apple is very different from $100B at a company with $10B EBITDA. Always anchor to EBITDA.
- **Check goodwill vintage**: When was the goodwill created? If from a 2021 bubble-era acquisition at peak multiples, impairment risk is higher.
</guidelines>

## 6d: Leverage Deep Dive (Always Required)

7. **Calculate** and document leverage summary using benchmarks:

| Level | Net Debt/EBITDA | Interest Coverage | Assessment |
|-------|----------------|-------------------|------------|
| Net Cash | <0x | N/A | Fortress balance sheet |
| Low | 0-1.5x | >8x | Very healthy |
| Moderate | 1.5-3.0x | 4-8x | Manageable, monitor |
| High | 3.0-5.0x | 2-4x | Elevated risk |
| Distressed | >5.0x | <2x | Refinancing/default risk |

</analysis_steps>

<output_format>
```
===================================================================
Step 6: Leverage Summary
===================================================================

[Debt Position]
  Total Debt:               $XXXX M
  Cash & ST Investments:    $XXXX M
  Net Debt / (Net Cash):    $XXXX M

[Debt Sustainability]
  EBITDA (TTM):             $XXXX M
  Net Debt / EBITDA:        X.Xx
  Interest Expense (TTM):   $XXX M
  Interest Coverage:        X.Xx

[Debt Maturity]
  Short-term Debt:          $XXX M (due within 1 year)
  Long-term Debt:           $XXXX M
  Nearest maturity:         [Year, amount if known]

[Assessment]
  Leverage level:           [Net Cash / Low / Moderate / High / Distressed]
  Refinancing risk:         [None / Low / Moderate / High]
  Debt trend:               [Deleveraging / Stable / Leveraging up]
===================================================================
```

**Next Step**: Step 7 (Cash Flow Analysis).
</output_format>
