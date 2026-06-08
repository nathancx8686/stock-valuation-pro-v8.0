# STEP 7 — CASH FLOW & FCF ANALYSIS
# Pipeline Position: Step 7 of 18
# Version: v10.0
# Replaces: v8.0 step-7-cash-flow.md

---

## EXECUTION CONTRACT

**MANDATORY: See `executors/ttm-display-rules.md` for display rules.**
CF 是流量表 — 最后一列必须是 LTM (最近4季度加总)。
FCF Yield = LTM FCF / Current Market Cap。OCF/NI ratio 用 LTM OCF / LTM NI。

DATA INPUTS THIS CALL:
  1. cache/{TICKER}/cash_flow_annual.json        → 10yr+ annual CF
  2. cache/{TICKER}/cash_flow_quarterly.json      → latest 4-8 quarters (LTM calc)
  3. cache/{TICKER}/key_metrics_annual.json       → Market Cap, EV, FCF Yield history
  4. cache/{TICKER}/key_metrics_ttm.json          → TTM valuation metrics

IS WHITE-LIST (from Step 5 output or income_statement.json — ONLY these fields):
  → revenue                    (FCF Margin denominator)
  → netIncome                  (OCF/NI conversion)
  → depreciationAndAmortization (D&A cross-verify)
  → stockBasedCompensation      (SBC verify — note: may only exist in CF)
  → weightedAverageShsOutDil    (FCF per share)
  → epsDiluted                  (FCF/EPS comparison)

HANDOFF INPUTS (from prior steps — read, do NOT re-derive):
  → HANDOFF_STEP5: revenue_ttm, net_income_ttm, eps_diluted_ttm
  → HANDOFF_STEP6: net_debt, net_debt_ebitda, current_ratio_ttm

FORBIDDEN:
  ✗ API `freeCashFlow` field → definition opaque, DO NOT USE
  ✗ balance_sheet.json direct read → already consumed in Step 6
  ✗ Any forward projections → forecasting belongs in Steps 9-12b

OUTPUT CONTRACT:
  → EXACTLY: 6 analysis tables + 1 conclusion block + 1 HANDOFF JSON
  → All FCF must show BOTH Standard + Strict derivation (explicit formula)
  → WC-Normalized FCF as third definition where applicable
  → FCF Margin% in every table containing FCF
  → OCF/NI conversion calculated for every year
  → FCF Yield + FCF/EV Yield for valuation anchoring
  → CAGR acceleration/deceleration judgment required

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating any output, confirm internally:
  LOCK-7-1: Standard FCF + Strict FCF both shown with explicit derivation?
  LOCK-7-2: WC-Normalized FCF calculated if |WC swing| > $2B in any year?
  LOCK-7-3: FCF Margin% present in every FCF table row?
  LOCK-7-4: OCF/NI conversion calculated for each year (not just average)?
  LOCK-7-5: FCF Yield (Market Cap) and FCF/EV Yield both computed?
  LOCK-7-6: 3yr CAGR negative → forced RED signal + root cause diagnosis?
  LOCK-7-7: FCF Per Share vs EPS comparison table present?
  LOCK-7-8: Capital allocation priority matrix with % breakdown?

ALL 8 must = YES before output. If any = NO → fix before proceeding.

---

## ANTI-DRIFT RULES

RULE-1 (Data Traceability):
  Every number must trace to a specific JSON field.
  OCF = operatingCashFlow (NOT netCashProvidedByOperatingActivities if both exist — verify they match)
  CapEx = |capitalExpenditure| (shown as positive in derivation)
  SBC = stockBasedCompensation (from CF add-back line)

RULE-2 (TTM Manual Calc):
  TTM = sum of latest 4 quarters from cash_flow_quarterly.json
  Cross-verify: TTM OCF should approximately = FY annual ± Q1old + Q1new
  If delta > 5% vs cross-check: flag "TTM CALC VERIFY" warning

RULE-3 (Missing Data):
  If any field = null/0/missing → show "N/A", never estimate
  If Market Cap unavailable for a year → skip FCF Yield for that year

---

## INDUSTRY THRESHOLD ADJUSTMENT

Read company_type from HANDOFF_STEP6.industry_route (or infer from sector).
Use the matching column below for all GREEN/YELLOW/RED signals in TABLEs 1-4.
If company_type unclear → use "General" column.

```
| Metric               | SaaS/Software | Hardware (Fabless) | Semiconductor | Industrial | General |
|----------------------|---------------|-------------------|---------------|------------|---------|
| CapEx Intensity GREEN | <3%          | <5%               | <20%          | <15%       | <8%     |
| CapEx Intensity YELLOW| 3-8%         | 5-10%             | 20-30%        | 15-25%     | 8-15%   |
| CapEx Intensity RED   | >8%          | >10%              | >30%          | >25%       | >15%    |
| SBC/Rev GREEN         | <7%          | <5%               | <5%           | <3%        | <3%     |
| SBC/Rev YELLOW        | 7-12%        | 5-8%              | 5-8%          | 3-7%       | 3-7%    |
| SBC/Rev RED           | >12%         | >8%               | >8%           | >7%        | >7%     |
| FCF Margin GREEN      | >25%         | >20%              | >15%          | >10%       | >12%    |
| FCF Margin YELLOW     | 15-25%       | 10-20%            | 8-15%         | 5-10%      | 5-12%   |
| FCF Margin RED        | <15%         | <10%              | <8%           | <5%        | <5%     |
| Buyback/OCF norm      | <30%         | >60%              | 30-60%        | 30-50%     | 30-50%  |
```

Non-industry-adjusted metrics (universal thresholds):
  - OCF/NI conversion: GREEN >100% | YELLOW 80-100% | RED <80%
  - D&A cross-verify delta: GREEN <2% | YELLOW 2-5% | RED >5%
  - WC impact: GREEN positive/neutral | YELLOW volatile (>$5B swing) | RED negative 3+ consecutive years
  - FCF Yield / FCF/EV Yield: see TABLE 3 (same across industries)

---

## TABLE 1: OCF Quality Analysis

### Signal Thresholds
Use INDUSTRY THRESHOLD ADJUSTMENT table above for SBC/Revenue.
Universal thresholds for remaining metrics:

| Metric | GREEN | YELLOW | RED |
|--------|-------|--------|-----|
| OCF/NI conversion | >100% | 80%-100% | <80% |
| D&A cross-verify delta | <2% | 2%-5% | >5% |
| SBC/Revenue | → see Industry Threshold Table (varies by company_type) |
| WC impact on OCF | Positive or neutral | Volatile (swing >$5B) | Negative 3+ consecutive years |

### Output

```
TABLE 1: OCF Quality Analysis

| Metric | FY-9 | FY-8 | FY-7 | FY-6 | FY-5 | FY-4 | FY-3 | FY-2 | FY-1 | FY0(TTM) | Signal | Trend |
|--------|------|------|------|------|------|------|------|------|------|----------|--------|-------|
| Revenue ($B) | | | | | | | | | | | — | |
| Net Income ($B) | | | | | | | | | | | — | |
| OCF ($B) | | | | | | | | | | | — | |
| OCF/NI (%) | | | | | | | | | | | G/Y/R | trend |
| OCF Margin (%) | | | | | | | | | | | — | trend |
| OCF YoY% | | | | | | | | | | | — | |
| D&A — CF ($B) | | | | | | | | | | | — | |
| D&A — IS ($B) | | | | | | | | | | | G/Y/R | delta% |
| SBC ($B) | | | | | | | | | | | — | |
| SBC/Revenue (%) | | | | | | | | | | | G/Y/R | trend |
| WC Changes ($B) | | | | | | | | | | | G/Y/R | |
|   AR change | | | | | | | | | | | — | |
|   Inventory change | | | | | | | | | | | — | |
|   AP change | | | | | | | | | | | — | |
|   Other WC | | | | | | | | | | | — | |

WC Anomaly Detection:
  If |Other WC| > $5B in any year → annotate: "FY[X] Other WC = $[X]B — [likely cause]"
  If WC swing flips sign 3+ times in 5 years → flag as "VOLATILE WC"
```

### Analytical Rules
- OCF/NI > 100% consistently: non-cash charges (D&A, SBC) exceed WC drain → quality earnings
- OCF/NI < 80%: investigate AR buildup, inventory bloat, or revenue recognition timing
- SBC/Revenue rising: Strict FCF diverges from Standard FCF → must use Strict for valuation
- WC positive: could be efficiency gain (good) OR business shrinking (bad) → cross-check with revenue trend

---

## TABLE 2: Three FCF Definitions (10-Year)

### FCF Definition Rules

**Definition 1: Standard FCF**
  Formula: OCF - CapEx
  Use: Market default (Bloomberg/FactSet), broadest comparability
  Limit: Includes SBC (non-cash but dilutive)

**Definition 2: Strict FCF**
  Formula: OCF - CapEx - SBC
  Use: Conservative, strips SBC dilution cost
  Limit: Penalizes high-SBC companies (most of tech)

**Definition 3: WC-Normalized FCF (only when applicable)**
  Formula: Strict FCF + WC Anomaly Adjustment
  When to calculate: ONLY if |WC change| > $2B AND identified as non-recurring

  WC Anomaly Identification Rules:
    QUALIFIES as anomaly (add back / subtract):
      + "Other WC" one-time swings (tax reform, Pillar Two, legal settlements)
      + AR spike from single large deal (not recurring customer base growth)
      + AP timing shift (quarter-end cutoff, not structural DPO change)
    DOES NOT QUALIFY (leave as-is):
      - AR growing in line with revenue (normal business scaling)
      - Inventory build for product launch (strategic, likely recurring)
      - AP growing with COGS (normal supplier scaling)

  Each adjustment must specify:
    [Year] [Item] [Amount] [Direction: add-back/subtract] [Evidence: field name + logic]

  If NO WC anomaly identified → WC-Normalized FCF = Strict FCF (state this explicitly)

### Signal Thresholds
Use INDUSTRY THRESHOLD ADJUSTMENT table for FCF Margin and CapEx Intensity.
Universal thresholds for remaining metrics:

| Metric | GREEN | YELLOW | RED |
|--------|-------|--------|-----|
| Standard FCF Margin | → see Industry Threshold Table (FCF Margin row, varies by company_type) |
| Strict FCF Margin | Standard threshold - 5pp (e.g., General GREEN >12% → Strict GREEN >7%) |
| Standard FCF YoY | >0% | -10% to 0% | <-10% |
| CapEx Intensity | → see Industry Threshold Table (CapEx Intensity row, varies by company_type) |

### Output

```
TABLE 2: FCF Derivation (10-Year, All Years Shown)

| Metric | FY-9 | FY-8 | FY-7 | FY-6 | FY-5 | FY-4 | FY-3 | FY-2 | FY-1 | FY0(TTM) | Signal |
|--------|------|------|------|------|------|------|------|------|------|----------|--------|
| OCF ($B) | | | | | | | | | | | — |
| - CapEx ($B) | | | | | | | | | | | — |
| = Standard FCF ($B) | | | | | | | | | | | G/Y/R |
| Standard FCF Margin (%) | | | | | | | | | | | G/Y/R |
| - SBC ($B) | | | | | | | | | | | — |
| = Strict FCF ($B) | | | | | | | | | | | G/Y/R |
| Strict FCF Margin (%) | | | | | | | | | | | G/Y/R |
| CapEx Intensity (%) | | | | | | | | | | | G/Y/R |
| CapEx / D&A ratio | | | | | | | | | | | — |

[If WC anomaly detected:]
WC-Normalized FCF:
| Year | Strict FCF | Adjustment | Item | WC-Norm FCF | WC-Norm Margin |
|------|-----------|------------|------|-------------|----------------|
| FY[X] | $XB | +$XB | [description] | $XB | X% |

[If no WC anomaly:]
WC-Normalized FCF = Strict FCF (no material non-recurring WC items identified)
```

### CapEx Context (NOT a split — contextual reference only)

```
CapEx vs D&A Reference (NOT Maintenance/Growth split — see note):
| Metric | FY-4 | FY-3 | FY-2 | FY-1 | TTM |
|--------|------|------|------|------|-----|
| Total CapEx ($B) | | | | | |
| D&A ($B) | | | | | |
| CapEx / D&A | | | | | |
| Interpretation | | | | | |

CapEx/D&A interpretation:
  > 1.5x: Company investing well above replacement rate → growth mode
  1.0-1.5x: Moderate growth + maintenance
  < 1.0x: Under-investing relative to asset depreciation → asset-light OR under-maintenance

NOTE: D&A is NOT a reliable proxy for Maintenance CapEx. This ratio is directional context only.
For companies with outsourced manufacturing (e.g., Apple/NVIDIA fabless), CapEx/D&A < 1.0
does NOT mean under-investment — the capex sits on the manufacturer's balance sheet.
```

---

## TABLE 3: FCF Yield & Valuation Anchoring

### Calculation Rules

**Standard FCF Yield**
  Formula: Standard FCF (TTM) / Market Cap × 100%
  > 5%: Attractive relative to risk-free rate
  3%-5%: Fair
  < 2%: Expensive — needs high growth to justify

**Strict FCF Yield**
  Formula: Strict FCF (TTM) / Market Cap × 100%
  Gap vs Standard Yield = SBC dilution cost as % of market cap

**FCF/EV Yield**
  Formula: Standard FCF (TTM) / Enterprise Value × 100%
  EV = Market Cap + Net Debt (from HANDOFF_STEP6)
  More accurate for leveraged companies

### Signal Thresholds

| Metric | GREEN | YELLOW | RED |
|--------|-------|--------|-----|
| Standard FCF Yield | >5% | 2%-5% | <2% |
| Strict FCF Yield | >4% | 1.5%-4% | <1.5% |
| FCF/EV Yield | >4% | 2%-4% | <2% |

### Output

```
TABLE 3: FCF Yield & Valuation Anchoring

| Metric | FY-4 | FY-3 | FY-2 | FY-1 | TTM | Signal |
|--------|------|------|------|------|-----|--------|
| Standard FCF ($B) | | | | | | — |
| Strict FCF ($B) | | | | | | — |
| Market Cap ($B) | | | | | | — |
| EV ($B) | | | | | | — |
| Standard FCF Yield (%) | | | | | | G/Y/R |
| Strict FCF Yield (%) | | | | | | G/Y/R |
| FCF/EV Yield (%) | | | | | | G/Y/R |
| Std vs Strict Yield Gap (bps) | | | | | | — |

Yield Context:
  10yr UST = [X]% (from macro data or state current rate)
  FCF Yield vs 10yr UST spread = [X]bps → [positive = FCF yield premium / negative = growth premium priced in]
```

---

## TABLE 4: Capital Allocation (5-Year Cumulative)

### Calculation Rules

**Shareholder Return Rate**
  Formula: (Buybacks + Dividends) / OCF × 100%
  > 80%: Highly shareholder-friendly (verify not starving business)
  50%-80%: Balanced
  < 30%: Capital retention priority (appropriate for high-growth)

**Buyback Effectiveness**
  Net share change = (End shares - Start shares) / Start shares × 100%
  Shares declining: Buyback > SBC dilution → effective
  Shares flat: Buyback ≈ SBC → net zero
  Shares rising: SBC > Buyback → diluting shareholders

**Capital Allocation Priority Matrix**
  Rank by 5yr cumulative spend: CapEx → Buyback → Dividend → M&A → Debt
  Compare actual vs management stated priority (from earnings calls if available)

### Signal Thresholds

| Metric | GREEN | YELLOW | RED |
|--------|-------|--------|-----|
| Net share change (annual) | <-2%/yr | -2% to 0% | >0% (diluting) |
| Dividend payout / Strict FCF | <50% | 50%-80% | >80% |
| Buyback+Div / OCF | Contextual | >100% sustained | >100% + rising debt |

### Output

```
TABLE 4: Capital Allocation (5-Year Cumulative)

[Cash Generated]
  Cumulative OCF (5yr):              $XXXX M
  Cumulative Standard FCF (5yr):     $XXXX M
  Cumulative Strict FCF (5yr):       $XXXX M

[Cash Deployed — ranked by size]
  #1 [Category]:                     $XXXX M  (XX% of OCF)
  #2 [Category]:                     $XXXX M  (XX% of OCF)
  #3 [Category]:                     $XXXX M  (XX% of OCF)
  #4 [Category]:                     $XXXX M  (XX% of OCF)
  #5 [Category]:                     $XXXX M  (XX% of OCF)

[Capital Allocation Mix]
  Reinvestment (CapEx + M&A):        XX% of OCF
  Shareholder Returns (Buyback+Div): XX% of OCF
  Deleveraging (Net debt repayment): XX% of OCF

[Buyback Effectiveness]
  Start diluted shares (FY-4):       XXXXX M
  End diluted shares (TTM):          XXXXX M
  Net change:                        -X.X% total (-X.X%/yr CAGR)
  SBC dilution offset:               [Exceeds / Matches / Below] SBC issuance
  Signal:                            [GREEN/YELLOW/RED]

[Dividend Sustainability]
  5yr cumulative dividends:          $XXXX M
  5yr cumulative Strict FCF:         $XXXX M
  Payout ratio (of Strict FCF):     XX%
  Dividend CAGR (5yr):              +X.X%/yr
  Signal:                            [GREEN/YELLOW/RED]

[Priority Assessment]
  Actual priority (by spend):        [1]___ [2]___ [3]___ [4]___ [5]___
  Management stated priority:        [if available from transcript/HANDOFF]
  Consistency:                       [Consistent / Inconsistent — explain gap]
```

---

## TABLE 5: CAGR Summary & Momentum

### CAGR Acceleration/Deceleration Rules

Compare adjacent CAGR periods:
  10yr vs 5yr: momentum direction for long-term trend
  5yr vs 3yr: momentum direction for medium-term
  3yr vs 1yr(YoY): current acceleration/deceleration

Interpretation:
  10yr < 5yr < 3yr: ACCELERATING → growth momentum building, supports PE expansion
  10yr > 5yr > 3yr: DECELERATING → growth slowing, PE compression pressure
  Mixed: VOLATILE → cyclical or transitional, use 5yr average as baseline

### FCF CAGR Negative Trigger Rule

If 3yr OR 5yr FCF CAGR < 0 → FORCED RED + root cause diagnosis:

```
RED FLAG: FCF CAGR [3yr/5yr] = [X]% (NEGATIVE)
Root Cause (select all that apply):
  [ ] SBC growth exceeding revenue growth (Strict FCF impacted more)
  [ ] CapEx up-cycle (growth investment phase)
  [ ] OCF decline driven by NI decline (fundamental deterioration)
  [ ] WC anomaly in base or terminal year (distortion, not structural)
  [ ] Revenue stall while cost structure fixed (operating deleverage)
Conclusion: [CYCLICAL (temporary) / STRUCTURAL (persistent concern)]
```

### Output

```
TABLE 5: CAGR Summary & Momentum

| Period | OCF CAGR | Std FCF CAGR | Strict FCF CAGR | Signal |
|--------|----------|-------------|-----------------|--------|
| 10-Year | X% | X% | X% | G/Y/R |
| 5-Year | X% | X% | X% | G/Y/R |
| 3-Year | X% | X% | X% | G/Y/R |
| 1-Year (YoY) | X% | X% | X% | G/Y/R |

Momentum Diagnosis:
  10yr → 5yr: [ACCELERATING / DECELERATING / STABLE] (Xpp change)
  5yr → 3yr:  [ACCELERATING / DECELERATING / STABLE] (Xpp change)
  3yr → 1yr:  [ACCELERATING / DECELERATING / STABLE] (Xpp change)
  Overall:    [FCF growth is ___. Implication for PE: ___]

[If any CAGR negative → insert RED FLAG block here]
```

---

## TABLE 6: FCF Per Share Analysis

### Output

```
TABLE 6: FCF Per Share Trend

| Metric | FY-4 | FY-3 | FY-2 | FY-1 | FY0(TTM) | 5yr CAGR |
|--------|------|------|------|------|----------|----------|
| Strict FCF ($M) | | | | | | — |
| Diluted Shares (M) | | | | | | X% |
| Strict FCF/Share ($) | | | | | | X% |
| GAAP EPS ($) | | | | | | X% |
| FCF/EPS Ratio | | | | | | — |

FCF/EPS Assessment:
  FCF/EPS > 1.0x consistently: Excellent — cash exceeds reported earnings per share
  FCF/EPS 0.8-1.0x: Good — normal non-cash timing differences
  FCF/EPS < 0.8x: Investigate — earnings may not be fully cash-backed
  FCF/EPS declining trend: RED FLAG — earnings quality deteriorating

  FCF/share CAGR vs EPS CAGR:
    FCF/share CAGR [≥ / <] EPS CAGR by [X]pp
    If FCF/share < EPS by >3pp: earnings growth partially non-cash → caution for PE valuation
```

---

## CF DIAGNOSTIC CONCLUSIONS

Output: EXACTLY 3 conclusions. Each = [Data + Signal + Valuation Transmission]. No prose.

```
**Conclusion 1 — FCF Quality — [Strength/Risk]**
- Data: Strict FCF Margin = [X]% (TTM), [X]yr trend [X]% → [X]% ([direction])
- Signal: [GREEN/YELLOW/RED] — [threshold comparison]
- Valuation Transmission: [quantified impact, e.g., "Strict FCF Yield = X% vs 10yr UST X%,
  spread +Xbps supports current PE at P[X] percentile. If FCF Margin compresses 100bps,
  FCF/share drops ~$X → DCF fair value -X%"]

**Conclusion 2 — Capital Allocation — [Strength/Risk]**
- Data: 5yr shareholder returns $XB (X% of OCF); net shares -X%
- Signal: [GREEN/YELLOW/RED]
- Valuation Transmission: [quantified EPS impact, e.g., "buyback contributed ~$X to FY EPS
  (+X% vs no-buyback scenario). At current pace, shares decline X%/yr → mechanical EPS
  boost of ~X%/yr independent of organic growth"]

**Conclusion 3 — FCF Growth Momentum — [Strength/Risk]**
- Data: FCF CAGR 10yr/5yr/3yr = X%/X%/X%, momentum = [ACCELERATING/DECELERATING/STABLE]
- Signal: [GREEN/YELLOW/RED]
- Valuation Transmission: [growth trajectory implications, e.g., "decelerating FCF growth
  from X% to X% implies PE compression from P[X] to P[X] percentile range. FCF must
  re-accelerate to >X% to sustain current $X valuation"]
```

---

## COMPLETION GATE

```
[STEP 7 COMPLETE — CASH FLOW & FCF ANALYSIS]

Tables output: TABLE 1 OCF Quality [Y/N] | TABLE 2 FCF Triple-Def [Y/N] |
              TABLE 3 FCF Yield [Y/N] | TABLE 4 Capital Allocation [Y/N] |
              TABLE 5 CAGR Momentum [Y/N] | TABLE 6 FCF/Share [Y/N]
Conclusions: 3/3 [Y/N]
WC-Normalized FCF: [Calculated — X adjustments / Not needed — no anomalies]
FCF CAGR negative flag: [Triggered — root cause stated / Not triggered]
Cross-check: D&A verify [PASS/FAIL] | OCF/NI range [PASS/FAIL]
```

## HANDOFF_STEP7

```json
{
  "ticker": "{TICKER}",
  "ttm_ocf": X,
  "ttm_standard_fcf": X,
  "ttm_strict_fcf": X,
  "ttm_wc_normalized_fcf": X,
  "ttm_ocf_margin_pct": X,
  "ttm_standard_fcf_margin_pct": X,
  "ttm_strict_fcf_margin_pct": X,
  "ttm_capex_intensity_pct": X,
  "ttm_sbc_revenue_pct": X,
  "ttm_ocf_ni_pct": X,
  "ttm_standard_fcf_yield_pct": X,
  "ttm_strict_fcf_yield_pct": X,
  "ttm_fcf_ev_yield_pct": X,
  "capex_da_ratio_ttm": X,
  "fcf_cagr_10yr": X,
  "fcf_cagr_5yr": X,
  "fcf_cagr_3yr": X,
  "fcf_growth_momentum": "ACCELERATING/DECELERATING/STABLE",
  "capital_priority_1": "BUYBACK/CAPEX/DIVIDEND/MA/DELEVERAGE",
  "buyback_share_reduction_5yr_pct": X,
  "buyback_share_reduction_annual_pct": X,
  "dividend_payout_strict_fcf_pct": X,
  "fcf_per_share_ttm": X,
  "fcf_eps_ratio_ttm": X,
  "wc_anomaly_detected": true/false,
  "wc_anomaly_years": ["FY20XX"],
  "wc_anomaly_total_adjustment": X,
  "key_cf_strength": "[single sentence]",
  "key_cf_risk": "[single sentence]"
}
```

→ HANDOFF_STEP7 consumed by:
  Step 8 (Three-Statement Cross-Check)
  Step 12.5 (WACC — FCF base for DCF)
  Step 13-16 (DCF valuation — FCF Yield as sanity check anchor)

**Next Step**: Step 8 (Three-Statement Cross-Check & Financial Health Summary)
