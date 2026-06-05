# Steps 9-12b: 5-Year Financial Forecasting

<instructions>
Project revenue, profitability, and free cash flow for the next 5 years. Every forecast must be anchored to evidence (guidance, consensus, or industry data) — not guessed.

> **IMPORTANT**: EPS forecasting must follow `executors/pe-valuation-framework.md` SECTION 4.
> Both GAAP and Non-GAAP EPS must be projected in parallel. Confidence markers are mandatory.

**Hard Rules:**
- Revenue forecast must NOT be linear — incorporate non-linear growth factors (management guidance, industry trends, market saturation)
- Margin changes must be justified with specific drivers — not "assumes stable margins"
- Target year EPS must use target year share count, NOT base year count
- Each forecast year FY+3-5 must have a specific business justification, not just "deceleration"
- FY+3E onward must be tagged with confidence level: [HIGH] / [MED] / [LOW] (per PE Framework SECTION 4.2)
- FY+3E onward must include bull/base/bear assumptions for each year
- Both GAAP EPS and Non-GAAP EPS must be forecasted; implied conversion ratio must be checked against historical median
</instructions>

<data_inputs>
- Analyst estimates: `cache/{TICKER}/analyst_estimates.json` (FY+1 to FY+5)
- Historical financials from Steps 5-7 (growth rates, margins, FCF patterns)
- Management guidance (extracted in Step 0)
- Industry growth rates (from web research)
- Profile: `cache/{TICKER}/profile.json` (sector, industry context)
- Financial growth: `cache/{TICKER}/financial_growth.json`
</data_inputs>

<analysis_steps>

## Step 9: Revenue Forecasting (Non-Linear)

### 9a: Gather Three Anchors

1. **Extract** management guidance for FY+1 (from Step 0).
2. **Extract** analyst consensus FY+1 and FY+2 from `analyst_estimates.json`.
3. **Calculate** 3-year historical revenue CAGR from Step 5.

| Source | FY+1E | FY+2E | Confidence |
|--------|-------|-------|-----------|
| Management Guidance | $XXX M / +X% | [may not exist] | Highest |
| Analyst Consensus (N analysts) | $XXX M / +X% | $XXX M / +X% | High |
| Historical 3yr CAGR | +X% | +X% | Low (baseline) |

Decision: Use management guidance for FY+1 if available, else analyst consensus. Use consensus for FY+2.

### 9b: Industry Growth Context

4. **Research** TAM growth rate for the company's primary market.
5. **Assess** market position: gaining, stable, or losing share?
6. **Identify** macro drivers (AI adoption, cloud migration, regulatory changes).

### 9c: Build Non-Linear Forecast (FY+1 to FY+5)

7. **Set** FY+1 from management guidance or analyst consensus (anchored, not estimated).
8. **Set** FY+2 from analyst consensus.
9. **Extrapolate** FY+3-5 with declining growth — each year MUST have specific business reasoning:

```
FY+3E: Growth moderates to X% because [specific: "AI capex cycle normalizes; market share gains plateau"]
FY+4E: Growth continues at X% because [specific: "revenue grows with market, not market share gains"]
FY+5E: Growth approaches X% because [specific: "mature player, growing near GDP+inflation"]
```

10. **Verify** non-linearity checks:
    - Growth decelerates smoothly (no sudden drops >50% year-to-year)
    - Terminal growth (FY+5) realistic: typically 2.5-4% for mature tech
    - Deceleration justified by business context

<guidelines>
- **Resist anchoring bias**: Don't let the most recent year's growth rate dominate your forecast. If growth was 40% last year due to a one-time tailwind, that's not the baseline.
- **Think about the S-curve**: Where is the company on the adoption S-curve? Early (accelerating) → Mid (peak growth) → Late (decelerating). This determines the shape of your forecast.
- **Challenge consensus**: If all 20 analysts say +25% growth, ask "what would cause growth to miss?" — supply chain disruption? customer budget cuts? competitive displacement? Don't blindly adopt consensus.
- **Model the bear case simultaneously**: As you build the base case, mentally note which assumptions are most fragile. These feed into Step 17 scenarios.
- **Watch for revenue recognition tricks**: Is future revenue being pulled forward? Are multi-year contracts creating lumpy comparisons?
</guidelines>

## Step 10: Operating Margin Forecasting

### 10a: Gross Margin Projection

11. **Document** 3-year GM trend with YoY bps change.
12. **Assess** drivers: pricing power, product mix, COGS inflation, scale benefits, competition.
13. **Build** forecast using explicit adjustments:

```
FY+1E Gross Margin:
  Starting Point (FY0):        XX.X%
  Pricing adjustment:          +/- X bps  [reasoning]
  COGS adjustment:             +/- X bps  [reasoning]
  Scale/mix adjustment:        +/- X bps  [reasoning]
  Forecast:                    XX.X%
```

14. **Stabilize** GM by FY+3-5 (not improving forever).

### 10b: OpEx Projection (R&D, S&M, G&A)

15. **Document** 3-year OpEx trend for each category as % of revenue.
16. **Forecast** each category with specific justification:

```
R&D %:  [Declining/Stable/Rising] because [competitive need / scale leverage / investment cycle]
S&M %:  [Declining/Stable/Rising] because [sales efficiency / market expansion / GTM maturity]
G&A %:  [Declining/Stable/Rising] because [shared services / headcount / compliance]
```

17. **Assess** operating leverage: OpEx % declining = positive leverage, flat = at scale, rising = concern.

### 10c: Net Margin Forecast

18. **Calculate**: Revenue × GM% = Gross Profit - OpEx = Operating Income × (1 - Tax Rate) = Net Income.
19. **State** tax rate assumption (company guidance or 21% statutory).
20. **Verify** final FY+5 net margin is reasonable for the industry.

<guidelines>
- **Margins don't expand forever**: Even the best companies hit margin ceilings. For software, GM rarely exceeds 85%. For semis, 75% is exceptional.
- **Revenue growth and margins interact**: Fast growth often comes with LOWER margins (investment). Slowing growth often comes with HIGHER margins (leverage). If your model shows both high growth AND expanding margins, justify why.
- **Be specific about leverage sources**: "Operating leverage" is vague. Say "R&D declining from 22% to 18% because headcount grows at 5% while revenue grows at 15%, so R&D cost per revenue dollar drops."
</guidelines>

## Step 11: Free Cash Flow Forecasting

### 11a: Project OCF
21. **Project** OCF = Net Income + D&A + SBC + WC changes.
22. **State** WC assumption (e.g., "0% of incremental revenue" for SaaS).
23. **Maintain** OCF/NI ratio >80% (consistent with historical).

### 11b: Project CapEx
24. **Set** CapEx as % of revenue, declining toward steady state.
25. **Justify** trajectory (infrastructure maturing? new fab? cloud migration complete?).

### 11c: Project SBC
26. **Set** SBC as % of revenue, typically declining as company matures.
27. **Ensure** SBC % doesn't approach 0% (unrealistic).

### 11d: Calculate Strict FCF
28. **Calculate**: OCF - CapEx - SBC = Strict FCF for each year.
29. **Verify** FCF is positive; if negative, explain.

## Step 12: Master Forecast Table

30. **Build** 8-row table (3 history + 5 forecast):

| Fiscal Year | Revenue ($M) | YoY % | GM % | OpEx % | GAAP NI ($M) | GAAP Margin % | GAAP EPS | Non-GAAP EPS | G/NG Ratio | Strict FCF ($M) | Conf. |
|------------|---------|-------|------|--------|----------|---------|------------|------------|------|------|------|
| FY-2 (H) | | | | | | | | | | | -- |
| FY-1 (H) | | | | | | | | | | | -- |
| FY0 (H) | | | | | | | | | | | -- |
| FY+1E | | | | | | | | | | | [HIGH] |
| FY+2E | | | | | | | | | | | [HIGH] |
| FY+3E | | | | | | | | | | | [MED] |
| FY+4E | | | | | | | | | | | [LOW] |
| FY+5E | | | | | | | | | | | [LOW] |

Notes:
- G/NG Ratio = GAAP EPS / Non-GAAP EPS (must track against historical median from Step 5c)
- FY+3E onward: each year must document bull/base/bear EPS assumptions inline
- If G/NG ratio diverges >10% from historical median, explain why (SBC trajectory, M&A amortization schedule)

## Step 12b: Share Count Forecast

31. **Estimate** SBC dilution per year: SBC $ / estimated stock price = new shares issued.
32. **Estimate** buyback per year from company guidance or % of FCF.
33. **Calculate** net dilution/reduction for each year.
34. **Use** FY+5 share count to calculate FY+5 EPS (NOT base year count).

| Year | Base Shares | SBC Dilution | Buybacks | Net Change | Ending Shares |
|------|-----------|--------------|----------|-----------|--------------|
| FY0 | XXX.X M | +X.X M | (X.X M) | +/- X.X M | XXX.X M |
| FY+1E | | | | | |
| ... | | | | | |
| FY+5E | | | | | |

</analysis_steps>

<output_format>
Complete the master forecast table (Step 12) and share count table (Step 12b) as the primary outputs. All interim calculations (anchor sources, margin adjustments, FCF buildup) should be documented inline during analysis.

**Next Step**: Step 12.5 (WACC Calculation).
</output_format>
