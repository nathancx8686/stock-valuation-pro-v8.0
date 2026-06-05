# Step 8: Three-Statement Cross-Check & Financial Health Summary

<instructions>
Verify data consistency across IS/BS/CF, assess working capital efficiency, and produce the final financial health score (1-10). This step catches errors and synthesizes Steps 5-7 into a single health verdict.
</instructions>

<data_inputs>
- All data from Steps 5, 6, 7 (IS, BS, CF tables and derived metrics)
- Key metrics: `cache/{TICKER}/key_metrics_annual.json`
- Financial scores: `cache/{TICKER}/financial_scores.json` (if available, for cross-reference)
</data_inputs>

<analysis_steps>

## 8a: Three-Statement Articulation Check

1. **Verify** these cross-statement connections:

| Check | Source 1 | Source 2 | Match? |
|-------|----------|----------|--------|
| Net Income | Income Statement | Cash Flow (starting line) | Y/N |
| D&A | CF (add-back) | BS PP&E change + IS D&A expense | Y/N |
| SBC | CF (add-back) | IS (if disclosed separately) | Y/N |
| Cash balance change | CF (net change) | BS (ending - beginning cash) | Y/N |
| AR change | CF (WC line) | BS (AR FY0 - AR FY-1) | Y/N |
| AP change | CF (WC line) | BS (AP FY0 - AP FY-1) | Y/N |
| Inventory change | CF (WC line) | BS (Inv FY0 - Inv FY-1) | Y/N |
| CapEx | CF (investing) | BS (PP&E increase + D&A) | Y/N |

2. **If any check = NO**: Investigate. Acceptable causes: rounding <2%, M&A impact, reclassification. Unacceptable: data error from API — cross-check with SEC filing.

## 8b: Working Capital Efficiency (10 Years)

3. **Calculate** DSO, DIO, DPO, and Cash Conversion Cycle for each year:

| Metric | Formula | FY-9 | ... | FY0 | Trend |
|--------|---------|------|-----|-----|-------|
| DSO | AR/Revenue × 365 | | | | ↑/→/↓ |
| DIO | Inventory/COGS × 365 | | | | ↑/→/↓ |
| DPO | AP/COGS × 365 | | | | ↑/→/↓ |
| CCC | DSO + DIO - DPO | | | | ↑/→/↓ |

4. **Interpret** CCC trend:
   - Decreasing: Improving WC management, freeing cash
   - Increasing: Tying up more cash in operations
   - Negative & stable: Exceptional (Amazon-like model)
   - DSO lengthening + revenue growing: Possible collection issue

<guidelines>
- **Don't over-interpret small CCC changes**: ±3 days year-to-year is noise. Look for sustained 5+ day shifts over multiple years.
- **Industry context matters**: A 90-day CCC is terrible for software but normal for manufacturing. Compare to peers, not absolute benchmarks.
- **Watch for DPO gaming**: Extending DPO dramatically (paying suppliers slower) improves CCC but can damage supplier relationships and indicate cash stress.
- **For software/SaaS**: DIO may be N/A (no inventory). Focus on DSO and deferred revenue trends instead.
</guidelines>

## 8c: Financial Health Scoring

5. **Score** each of 7 categories on a 4-10 scale using these thresholds:

| Category | Score 9-10 | Score 7-8 | Score 5-6 | Score 4 |
|----------|-----------|-----------|-----------|---------|
| **Profitability** | GM>60% AND OM>25% | GM>45% AND OM>15% | GM>30% AND OM>5% | GM<30% or OM<5% |
| **Revenue Growth** | 10yr CAGR >20% | >10% | >5% | <5% |
| **Cash Generation** | Avg OCF/NI >110% | >90% | >70% | <70% |
| **Balance Sheet** | Net Cash | ND/EBITDA <1.5x | <3x | >3x |
| **Capital Allocation** | Buyback > SBC dilution AND growing dividends | Buyback ≈ SBC, dividend stable | Minimal returns | Diluting shareholders |
| **Earnings Quality** | SBC<3% of Rev AND FCF/NI>90% | SBC<7% AND FCF/NI>70% | SBC<12% | SBC>12% or FCF/NI<50% |
| **Dilution Mgmt** | Shares down >2%/yr | Down 0-2%/yr | Flat | Growing >1%/yr |

6. **Calculate** overall score = average of 7 category scores.
7. **Identify** top strength and top risk from the scoring.

</analysis_steps>

<output_format>
```
===================================================================
Step 8: Financial Health Summary
===================================================================

[Earnings Quality]
  GAAP vs Non-GAAP gap:     [Small <20% / Moderate 20-50% / Large >50%]
  One-time items in TTM:    [None / Minor / Material - list them]
  OCF/NI conversion:        XX% -> [Excellent / Good / Moderate / Poor]
  Assessment:               [Earnings are trustworthy / Need adjustment / Suspect]

[Balance Sheet Health]
  Net Cash / (Net Debt):    $XXXX M
  Net Debt/EBITDA:          X.Xx -> [Fortress / Healthy / Moderate / High / Distressed]
  Interest Coverage:        X.Xx -> [Very Safe / Safe / Adequate / At Risk]
  Goodwill % of Assets:     XX% -> [Low risk / Moderate / High impairment risk]
  Current Ratio:            X.Xx -> [Strong / Adequate / Tight]
  Assessment:               [1-2 sentence summary]

[Cash Generation]
  FCF Margin (standard):    XX%
  Strict FCF Margin:        XX%
  FCF trend (5yr):          [Growing / Stable / Declining]
  CapEx intensity:          XX% -> [Low / Moderate / High] for this industry
  SBC burden:               XX% of Rev -> [Acceptable / Elevated / Excessive]
  Assessment:               [1-2 sentence summary]

[Working Capital Efficiency]
  CCC:                      XX days
  CCC trend:                [Improving / Stable / Deteriorating]
  Key driver:               [DSO/DIO/DPO - which is moving most?]

[Capital Allocation]
  Priority:                 [Growth / Returns / Deleveraging]
  Buyback effectiveness:    [Reducing shares / Barely offsetting SBC / Diluting]
  Dividend policy:          [Growing / Stable / None]

[Overall Financial Health: X/10]
  Justification:            [2-3 sentences summarizing the above]
  Key strength:             [Single biggest financial strength]
  Key risk:                 [Single biggest financial risk]
===================================================================
```

| Score | Criteria |
|-------|----------|
| 9-10 | Net cash, FCF margin >20%, growing FCF, low SBC, excellent WC |
| 7-8 | Modest leverage, FCF margin >10%, stable/growing FCF, moderate SBC |
| 5-6 | Moderate leverage (1-3x), FCF positive but thin or volatile |
| 3-4 | High leverage (>3x), FCF weak or negative, high SBC dilution |
| 1-2 | Distressed: negative FCF, high debt, earnings quality concerns |

**Next Step**: Step 9-12b (Revenue & Earnings Forecasting).
</output_format>
