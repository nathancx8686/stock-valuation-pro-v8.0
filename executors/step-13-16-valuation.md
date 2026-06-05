# Steps 13-16: Multi-Model Valuation & Target Price

<instructions>
Apply 2-3 valuation models (PE, DCF, EV/EBITDA) to derive target prices, compare results, and calculate a weighted target. The target price MUST pass sanity check before finalization.

> **IMPORTANT**: PE valuation must follow `executors/pe-valuation-framework.md` SECTION 5-7.
> All PE-related rules (dynamic PE, 5-anchor validation, dual-path GAAP/Non-GAAP) are defined there.

**Hard Rules:**
- Don't directly carry current PE to target year — recompute based on FY+5 growth rate
- Terminal PE from WACC is a direction guide only, not a direct target
- PE must vary by forecast year (per PE Framework SECTION 5.1: "禁止对所有预测年份使用同一个PE倍数")
- Each year's PE must be derived via 5-factor adjustment: growth decay + interest rate + margin quality + moat + industry sentiment
- Must execute dual-path valuation: Non-GAAP path AND GAAP path, divergence >15% requires explanation
- Must pass 5-anchor validation before finalizing target price (per PE Framework SECTION 6)
- Must state 10-year US Treasury rate assumption explicitly
</instructions>

<data_inputs>
- Company type & valuation method priority (from Step 13 前置)
- FY+5 forecast: Revenue, GAAP/Non-GAAP EPS, Strict FCF, EBITDA, share count (from Steps 9-12b)
- WACC and implied terminal PE (from Step 12.5)
- Current price, historical PE range (from Step 0/5)
- Peer valuation multiples (from Step 13 前置)
- Balance sheet: cash, debt (from Step 6)
</data_inputs>

<analysis_steps>

## Step 13a: PE-Based Valuation (Dynamic Framework)

> Follows `executors/pe-valuation-framework.md` SECTION 5-6.

### State Interest Rate Assumption (MANDATORY)

1. **State** current 10-year US Treasury yield used for analysis: ____%
   - If UST > 4.5%: apply -5% to -10% PE adjustment for high-valuation tech
   - If UST > 5.0%: apply -10% to -20% PE adjustment

### Build Historical Growth-to-PE Mapping

2. **Extract** from historical data: at what growth rate did the market give what PE?

| Fiscal Year | Revenue YoY % | Non-GAAP PE | GAAP PE | Context |
|------------|--------------|------------|---------|---------|
| FY-3 | +X% | Xx | Xx | |
| FY-2 | +X% | Xx | Xx | |
| FY-1 | +X% | Xx | Xx | |
| FY0 | +X% | Xx | Xx | |

### Dynamic PE Derivation — Per-Year 5-Factor Adjustment

3. **For each forecast year (FY+1E through FY+5E)**, derive PE individually:

```
FY+[N]E PE Derivation:
  Base anchor:      P50 historical GAAP PE = [X]x (from Step 5c)
  Factor 1 - Growth decay:  FY+N growth [Y]% -> PE adjustment to [Z]x
    (Reference: >30% = P60-P75 / 15-30% = P50-P65 / 8-15% = P35-P50 / 3-8% = P25-P40 / <3% = 15-18x)
  Factor 2 - Interest rate:  10yr UST [R]% -> [+/-W]% adjustment
  Factor 3 - Margin quality: [GM/NM/FCF trend] -> [+/-V]% adjustment
  Factor 4 - Moat change:    [from Step 3 moat score] -> [+/-U]% adjustment
  Factor 5 - Industry cycle:  [position] -> [+/-T]% adjustment
  ─────────────────────────────
  FY+NE target PE (base):      [final]x
  FY+NE target PE (bull):      [final x 1.10]x
  FY+NE target PE (bear):      [final x 0.85]x
```

4. **Verify** PE compression path is monotonically decreasing if growth is decelerating.

### Dual-Path Target Price Calculation (MANDATORY)

5. **Path A (Non-GAAP)**: For each year: Non-GAAP EPS x Non-GAAP target PE = Target Price A
6. **Path B (GAAP)**: For each year: GAAP EPS x GAAP target PE (adjusted by conversion ratio) = Target Price B
7. **Compare**: If Path A and Path B diverge >15%, explain the source of divergence.
8. **Primary target**: Use Path A as primary (analyst consensus is Non-GAAP based), Path B as validation.

### Year-by-Year Target Price Table (per PE Framework SECTION 7.1)

```
| Year | GAAP EPS | Non-GAAP EPS | Target PE (base) | Target (base) | Target (bull) | Target (bear) | vs Current |
|------|----------|-------------|-----------------|--------------|--------------|--------------|-----------|
| FY+1E | $X.XX | $X.XX | XXx | $XXX | $XXX | $XXX | +/-X% |
| FY+2E | $X.XX | $X.XX | XXx | $XXX | $XXX | $XXX | +/-X% |
| FY+3E | $X.XX | $X.XX | XXx | $XXX | $XXX | $XXX | +/-X% |
| FY+4E | $X.XX | $X.XX | XXx | $XXX | $XXX | $XXX | +/-X% |
| FY+5E | $X.XX | $X.XX | XXx | $XXX | $XXX | $XXX | +/-X% |
```

<guidelines>
- **PE compression is the norm**: As growth decelerates, PE typically compresses. Each year must show this.
- **Never use a single PE for all years**: The 5-factor derivation must be done per year.
- **Interest rates matter**: State the UST assumption. If you don't, the analysis is incomplete.
- **Cross-validate with peers**: After deriving your PE, compare to peer Forward PE for sanity.
- **Growth-to-PE is convex**: Going from 10% to 20% growth adds more PE than 30% to 40%.
</guidelines>

## Step 13b: DCF Valuation

### Calculate PV of Projected FCF (Years 1-5)

11. **Discount** each year's Strict FCF using WACC:

| Year | FCF ($M) | Discount Factor 1/(1+WACC)^n | PV ($M) |
|------|---------|------------------------------|---------|
| FY+1 | | | |
| FY+2 | | | |
| FY+3 | | | |
| FY+4 | | | |
| FY+5 | | | |
| **Sum** | | | **$XXX M** |

### Calculate Terminal Value

12. **Calculate**: `TV = FY+5 FCF × (1 + Terminal_Growth) / (WACC - Terminal_Growth)`
13. **Discount** TV to present: `PV(TV) = TV / (1+WACC)^5`

### Calculate Per-Share Value

14. **Calculate**:
```
Enterprise Value = PV(Years 1-5) + PV(Terminal Value)
Equity Value     = EV + Cash - Debt
Value Per Share  = Equity Value / Diluted Shares
```

15. **Sanity check**: If DCF value is <50% of current price → terminal growth may be too conservative. If >3x current price → growth/WACC assumptions may be too aggressive.

<guidelines>
- **DCF is extremely sensitive to terminal value**: Often 70-80% of DCF value comes from terminal value. A 0.5% change in terminal growth or WACC can swing the result 20%+. Acknowledge this explicitly.
- **Use DCF as validation, not primary valuation** for growth companies: DCF works best for stable cash flows. For high-growth companies, PE/EV models are usually more reliable.
- **If DCF diverges significantly from PE model**: The assumptions are inconsistent. Either the PE target is too high, the DCF growth/WACC is too conservative, or both. Investigate before blending.
</guidelines>

## Step 13c: EV/EBITDA Valuation (Optional, for Validation)

16. **Identify** peer EV/EBITDA multiples or use company's own historical range.
17. **Calculate**: Target EV = FY+5 EBITDA × Target Multiple.
18. **Convert**: Equity Value = EV + Cash - Debt. Per share = Equity / Shares.

## Step 14: Multi-Model Comparison & Blending

19. **Compare** all model results:

| Model | Target Price | Methodology | Confidence | Weight |
|-------|-------------|------------|------------|--------|
| PE Model | $XXX | FY+5 EPS × Target PE | | % |
| DCF Model | $XXX | PV of FCF + Terminal | | % |
| EV/EBITDA | $XXX | FY+5 EBITDA × Multiple | | % |

20. **Assign** weights based on company type:
    - Growth companies: PE 50% + DCF 30% + EV/EBITDA 20%
    - Stable companies: DCF 40% + PE 30% + EV/EBITDA 30%
    - Adjust based on confidence in each model.

21. **Calculate** weighted target price.
22. **Assess** variance: <10% = high confidence, 10-20% = moderate, >20% = investigate.

## Step 15: Five-Anchor Validation (CRITICAL)

> Follows `executors/pe-valuation-framework.md` SECTION 6. All 5 anchors MUST pass.

### Anchor 1: Historical Percentile Check
23. **Verify** target PE's position in historical percentile channel (from Step 5c).
    - Target PE = [X]x corresponds to P[Y] percentile
    - Does this percentile match the fundamental outlook?

### Anchor 2: PEG Validation
24. **Calculate** PEG = Target PE / FY+2E EPS growth %
    - Must be in 0.8-1.8 range for most companies
    - If PEG > 2.0: must provide explicit justification (AI moat, monopoly, capital return)
    - If PEG > 2.5: flag as high-risk and document why

### Anchor 3: Peer Relative Valuation
25. **Compare** target Forward PE to 2-3 closest peers:
    - Peer A: [PE]x (growth [X]%, GM [Y]%)
    - Peer B: [PE]x (growth [X]%, GM [Y]%)
    - Premium/discount vs peers: [+/-Z]%
    - Is premium/discount justified by fundamentals?

### Anchor 4: DCF Implied PE Cross-Check
26. **Calculate** implied long-term growth from current price:
    - Current Price / TTM FCF = implied FCF yield
    - Does implied perpetual growth exceed 2x GDP growth? If yes, overvalued signal.

### Anchor 5: Market Cap Sanity Check
27. **Calculate** implied market cap at target price:
    - Target Price x diluted shares = target market cap
    - Target market cap / FY+N Revenue = implied EV/Revenue
    - Is EV/Revenue within industry historical range?
    - If implied EV/Revenue > industry P90, the target is likely too aggressive.

```
VALIDATION SUMMARY:
  Anchor 1 (Historical %ile):  PASS/FAIL — P[X], [assessment]
  Anchor 2 (PEG):              PASS/FAIL — PEG [X.X], [assessment]
  Anchor 3 (Peer relative):    PASS/FAIL — [+/-X]% vs peers, [assessment]
  Anchor 4 (DCF implied):      PASS/FAIL — implied growth [X]%, [assessment]
  Anchor 5 (Market cap):       PASS/FAIL — EV/Rev [X.X]x, [assessment]

If ANY anchor FAILS: Rework target price or provide explicit justification.
```

## Step 16: Target Price Range

26. **Define** three scenarios using the weighted target as base:
    - Conservative: Lower PE (peer median), lower growth assumptions
    - Base: Weighted target from Step 14
    - Optimistic: Higher PE (peer 75th percentile), higher growth

27. **Calculate** implied returns from current price for each scenario.

</analysis_steps>

<output_format>
```
===================================================================
Steps 13-16: Valuation Summary
===================================================================

[Interest Rate Assumption]
  10-Year US Treasury:   X.XX%
  PE adjustment applied: [none / -X% for high rates]

[PE Model — Dynamic Per-Year] (per PE Framework)
  | Year | Non-GAAP EPS | Target PE | Target Price (base) |
  | FY+1E | $X.XX | XXx | $XXX |
  | FY+2E | $X.XX | XXx | $XXX |
  | FY+3E | $X.XX | XXx | $XXX |
  | FY+4E | $X.XX | XXx | $XXX |
  | FY+5E | $X.XX | XXx | $XXX |

  Dual-Path Check:
    Path A (Non-GAAP): FY+5 target = $XXX
    Path B (GAAP):     FY+5 target = $XXX
    Divergence:        X.X% [PASS (<15%) / FAIL (>15%) — explain if fail]

[DCF Model]
  PV(Years 1-5):         $XXXX M
  PV(Terminal Value):    $XXXX M
  Equity Value:          $XXXX M
  DCF Target Price:      $XXX/share

[EV/EBITDA Model]
  FY+5 EBITDA:           $XXXX M
  Target Multiple:       XXx
  EV/EBITDA Target:      $XXX/share

[Weighted Target]
  PE x XX% + DCF x XX% + EV/EBITDA x XX% = $XXX

[Five-Anchor Validation]
  Anchor 1 (Historical %ile):  PASS/FAIL — P[X]
  Anchor 2 (PEG):              PASS/FAIL — [X.X]
  Anchor 3 (Peer relative):    PASS/FAIL — [+/-X]% vs peers
  Anchor 4 (DCF implied):      PASS/FAIL — implied growth [X]%
  Anchor 5 (Market cap):       PASS/FAIL — EV/Rev [X.X]x
  Overall:                      X/5 PASS

[PE Valuation Conclusion] (per PE Framework SECTION 7.2)
  TTM GAAP PE:     XX.Xx at P[XX] -> [undervalued/fair/overvalued]
  Forward PE:      XX.Xx, PEG = X.X -> [assessment]
  12-month target: $XXX (weighted, +/-X% vs current)
  3-year target:   $XXX (base, X.X% annualized)
  5-year target:   $XXX (base, X.X% annualized)

[Target Price Range]
  Conservative:          $XXX (XX% return)
  Base Case:             $XXX (XX% return)
  Optimistic:            $XXX (XX% return)
===================================================================
```

**Next Step**: Step 17-18 (Scenario Analysis & Final Recommendation).
</output_format>
