# Steps 17-18: Scenario Analysis & Final Recommendation

<instructions>
Develop bull/base/bear scenarios with probability weighting, calculate total returns INCLUDING dividends, and produce the final investment recommendation.

> **IMPORTANT**: Scenario PE multiples must follow `executors/pe-valuation-framework.md` SECTION 5.
> Bull/bear PE must be derived from the same 5-factor framework, not arbitrary +/-20% adjustments.
> Each scenario's PE must be internally consistent with its growth/margin assumptions.

**Hard Rules:**
- Total return MUST include accumulated dividends over 5 years, not just stock price appreciation
- Probabilities must sum to 100% (default: 25% bull / 50% base / 25% bear)
- Each scenario must have internally consistent assumptions (if growth slows, margins usually compress AND PE compresses)
- Bull PE = base PE x 1.10 (from PE framework), Bear PE = base PE x 0.85 — adjusted by scenario-specific growth
- Include PE valuation conclusion summary (per PE Framework SECTION 7.2) in final recommendation
</instructions>

<data_inputs>
- Weighted target price from Step 16 (base case)
- FY+5 forecasts: EPS, FCF, margins (from Steps 9-12b)
- Current price (from Step 0)
- Current dividend info: `cache/{TICKER}/dividends.json`
- Moat score and pros/cons (from Steps 1-4)
- WACC (from Step 12.5)
</data_inputs>

<analysis_steps>

## Step 17: Scenario Analysis

### 17a: Define Three Scenarios

1. **Define** Bull Case (25% probability):
   - **Narrative**: What needs to happen for significant upside?
   - **Adjust**: Revenue growth (+X% CAGR vs base), GM (+Xbps), target PE (+Xx), terminal growth (+X%)
   - **Calculate** bull target price: FY+5 EPS_bull × PE_bull

2. **Define** Base Case (50% probability):
   - Use the weighted target from Step 16 unchanged.

3. **Define** Bear Case (25% probability):
   - **Narrative**: What risks materialize?
   - **Adjust**: Revenue growth (-X% CAGR vs base), GM (-Xbps), target PE (-Xx), terminal growth (-X%)
   - **Calculate** bear target price: FY+5 EPS_bear × PE_bear

4. **Verify** internal consistency for each scenario:
   - If revenue growth slows → margins typically compress (don't show slower growth + expanding margins)
   - If competition intensifies → both growth AND margins should reflect it

<guidelines>
- **Make your bear case genuinely painful**: A "bear case" of +5% return is not a bear case. Think about what happens if the thesis breaks: key customer loss, disruptive competitor, regulatory change, cyclical downturn.
- **Make your bull case plausible, not fantasy**: Don't just add 20% to everything. Identify a specific catalyst: new product launch succeeds, market expands faster, competitor stumbles.
- **Consider asymmetry**: Is the distribution symmetric or skewed? Many growth stocks have asymmetric downside — if growth disappoints, both earnings AND multiple compress simultaneously (double hit).
- **Think about time to target**: A 50% upside over 5 years (8.4% annualized) may be less attractive than a 30% upside over 2 years (14% annualized). Consider the opportunity cost.
- **Test scenario boundaries**: Could the bear case be WORSE than what you modeled? If you're modeling -20% revenue growth as bear, is there a plausible path to -40%? If so, your bear case may be too mild.
</guidelines>

### 17b: Scenario Returns Table

5. **Calculate** stock price appreciation only (dividends added in Step 18):

```
Scenario  | Prob | FY+5 Price | % Return (price only)
─────────|──────|────────────|──────────────────────
Bull      | 25%  | $XXX       | +XX%
Base      | 50%  | $XXX       | +XX%
Bear      | 25%  | $XXX       | -XX%
─────────|──────|────────────|──────────────────────
Expected (weighted):        +XX%
```

## Step 18: Final Recommendation with Dividend Inclusion

### 18a: Calculate 5-Year Dividend Accumulation

6. **Extract** current annual dividend per share from `dividends.json`.
7. **Estimate** dividend growth rate (historical CAGR or management policy).
8. **Project** 5-year dividend stream:

| Year | Dividend/Share | Cumulative |
|------|---------------|-----------|
| FY+1 | $X.XX | $X.XX |
| FY+2 | $X.XX | $X.XX |
| FY+3 | $X.XX | $X.XX |
| FY+4 | $X.XX | $X.XX |
| FY+5 | $X.XX | $X.XX |
| **Total** | | **$X.XX** |

9. **Calculate** dividend contribution: Total 5yr dividend / Current price = X.X%

### 18b: Total Return Calculation

10. **Calculate** total return for each scenario:
```
Total Return = (Target Price + 5-Yr Cumulative Dividend - Current Price) / Current Price
```

11. **Build** complete scenario table:

```
═══════════════════════════════════════════════════════════════
FINAL SCENARIO ANALYSIS — Total Return Including Dividends
═══════════════════════════════════════════════════════════════

Scenario | Prob | Target | 5-Yr Div | Total Value | Total Return | Annualized
─────────|──────|────────|─────────|─────────────|──────────────|───────────
Bull     | 25%  | $XXX   |  +$X.X  |   $XXX      |   +XX.X%     | +X.X%/yr
Base     | 50%  | $XXX   |  +$X.X  |   $XXX      |   +XX.X%     | +X.X%/yr
Bear     | 25%  | $XXX   |  +$X.X  |   $XXX      |   -XX.X%     | -X.X%/yr
─────────|──────|────────|─────────|─────────────|──────────────|───────────
Probability-Weighted Expected Return:    +XX.X%/5yr ≈ +X.X%/year

Current Price: $XXX
═══════════════════════════════════════════════════════════════
```

### 18c: Investment Recommendation

12. **Determine** recommendation based on:

| Rating | Expected Return (annual) | Upside/Downside | Valuation |
|--------|------------------------|-----------------|-----------|
| STRONG BUY | >30% | >2x | Significant discount |
| BUY | 15-30% | >1x | Modest discount |
| HOLD | 5-15% | ≈1x | Fairly valued |
| SELL | <5% | <1x | Premium |
| STRONG SELL | Negative | <<1x | Significant premium |

13. **Calculate** risk/reward ratio: (Bull return - Current) / (Current - Bear return).

<guidelines>
- **Don't let the recommendation contradict the numbers**: If your expected return is 3%/year but you say BUY, something is wrong. Let the math speak.
- **Consider portfolio context**: A HOLD for a stable dividend payer is different from a HOLD for a volatile growth stock. The former provides income; the latter provides nothing while tying up capital.
- **Be honest about uncertainty**: If your models diverge significantly and you have low confidence in the forecast, say so. "HOLD due to high uncertainty" is a valid conclusion.
- **Compare to alternatives**: Is this stock's expected return competitive with the broader market (~10% long-term)? If your expected return is 8%, the stock may not be worth the company-specific risk when you could buy an index fund.
</guidelines>

</analysis_steps>

<output_format>
```
═══════════════════════════════════════════════════════════════════
INVESTMENT RECOMMENDATION
═══════════════════════════════════════════════════════════════════

Company: [Name] ([Ticker])
Current Price: $XXX (Date)

【Valuation Verdict】
Intrinsic Value (Base Case): $XXX
Current Price: $XXX
Margin of Safety: +XX% / -XX%

【Expected Return (5-Year, Including Dividends)】
Probability-Weighted Expected Return: +XX.X% total (+X.X%/year)
Bull: +XX% / Base: +XX% / Bear: -XX%

【Risk/Reward Assessment】
Upside (Bull - Current): $XX (+XX%)
Downside (Current - Bear): $XX (-XX%)
Upside/Downside Ratio: X.Xx

【Business Quality】
Moat Score: X/10
Financial Health: X/10
Overall Assessment: [1 sentence]

【Recommendation】: [STRONG BUY / BUY / HOLD / SELL / STRONG SELL]
─────────────────────────────────────────────────────────────────
Rationale:
1. [Key reason #1 with data]
2. [Key reason #2 with data]
3. [Key reason #3 with data]

【Key Risks to Monitor】
1. [Risk with potential impact]
2. [Risk with potential impact]
3. [Risk with potential impact]

【Valuation Sensitivity】
If revenue growth slows to X% (vs X% base), target drops to ~$XXX
If margins expand to X% (vs X%), target rises to ~$XXX

【Position Sizing】
Suggested allocation: X% of portfolio
Entry strategy: [Scale in / Full position / Wait for pullback]
Stop loss: $XXX (thesis break level)
Take profit: $XXX (1/3), $XXX (1/3), hold remainder

═══════════════════════════════════════════════════════════════════
```

Framework is COMPLETE. All 18+ steps covered.
</output_format>
