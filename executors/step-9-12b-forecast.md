# STEPS 9-12B — 5-YEAR STRUCTURAL FINANCIAL FORECAST
# Pipeline Position: Steps 9-12b of 18 (Forecast Engine)
# Version: v10.0
# Architecture: DUAL-TRACK (LLM reasoning + Python calculation)

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL:
  1. HANDOFF_STEP5  → revenue_ttm, gm_pct, om_pct, nm_pct, eps_diluted_ttm,
                      revenue_cagr_5yr, revenue_cagr_10yr, rd_pct, sga_pct,
                      tax_rate_effective, gaap_nongaap_ratio_5yr_median
  2. HANDOFF_STEP6  → net_debt, net_debt_ebitda, total_debt, interest_expense
  3. HANDOFF_STEP7  → ttm_ocf, ttm_strict_fcf, ttm_ocf_ni_pct, ttm_capex_intensity_pct,
                      ttm_sbc_revenue_pct, buyback_share_reduction_annual_pct,
                      dividend_payout_strict_fcf_pct, capex_da_ratio_ttm,
                      fcf_cagr_5yr, fcf_growth_momentum
  4. HANDOFF_STEP8  → financial_health_score, financial_health_class
  5. cache/{TICKER}/analyst_estimates.json   → FY+1 / FY+2 consensus revenue & EPS
  6. cache/{TICKER}/income_statement_annual.json → ONLY: last 5yr D&A, R&D, SGA for trend
  7. cache/{TICKER}/cash_flow_annual.json    → ONLY: last 5yr CapEx, SBC, OCF for ratio anchoring
  8. cache/{TICKER}/key_metrics_annual.json   → ONLY: last 5yr diluted shares for trend
  9. cache/{TICKER}/earnings_call_summary.json → Management guidance for parameter justification

LANGUAGE:
  Interpretive Report（预测解读部分）用中文写，平实直白。
  说"收入增速在放缓"而不是"revenue growth is decelerating"。
  金融术语（Revenue, EPS, GM, OM, CapEx, SBC, OCF, FCF, CAGR）保留英文不翻译。
  Parameter Sheet JSON（参数表）的 key/value 和 _justification 用英文。

EARNINGS CALL INTEGRATION (MANDATORY for Parameter Sheet justifications):
  Every revenue_growth_rate justification MUST cite at least one of:
    - Management guidance number from `guidance_sentences` (e.g., "CFO guided 8-10% revenue growth")
    - Segment growth data from `key_numbers` (e.g., "Services revenue $26.3B, +14% YoY")
    - Q&A topic context from `qa_topics` (e.g., "analyst questioned China softness, CEO confirmed recovery")
  Format: "[EC Q#'YY Speaker]: [paraphrased with specific number]"
  FY+1E/+2E: Must cite management guidance or analyst consensus (earnings call preferred)
  FY+3E-FY+5E: May cite longer-term strategic guidance (e.g., "targeting $100B Services by 2028")
  If NO earnings call data available: use analyst consensus only, note "EC data unavailable" in justification.

FORBIDDEN:
  - Linear constant growth (flat X% for 5 years)
  - Margins expanding indefinitely (must hit industry ceiling)
  - Using base-year share count for FY+5 EPS
  - Predicting individual WC components (AR/AP/Inventory changes)
  - Using API `freeCashFlow` field
  - Generating target PE (belongs in Steps 13-16)

OUTPUT CONTRACT:
  → EXACTLY: 1 Parameter Sheet + 1 Master Forecast Table + 1 Share Rollforward
             + 1 Multi-Scenario Stress Test + 1 Sanity Check + 1 HANDOFF JSON
  → All EPS = NI / Ending Shares (mathematically enforced, not estimated)
  → GAAP + Non-GAAP dual track mandatory
  → Bear/Base/Bull for FY+3E to FY+5E
  → Python engine handles all arithmetic; LLM handles all reasoning

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating output, confirm internally:
  LOCK-9-1: Revenue FY+1/+2 anchored to analyst consensus (not invented)?
  LOCK-9-2: Growth rates decline non-linearly with per-year justification?
  LOCK-9-3: GM% changes stated in bps with specific driver?
  LOCK-9-4: OpEx split into R&D% and SGA% separately (not combined)?
  LOCK-9-5: Tax rate = historical median (locked, not assumed)?
  LOCK-9-6: OCF derived via OCF/NI ratio (NOT via WC component buildup)?
  LOCK-9-7: Share count = sequential rollforward (SBC dilution - buyback)?
  LOCK-9-8: EPS = NI / ending_shares (verified, not directly estimated)?
  LOCK-9-9: GAAP/Non-GAAP ratio tracked and compared to historical median?
  LOCK-9-10: FY+3E-FY+5E tagged with confidence level + bear/bull variant?
  LOCK-9-11: Does every revenue_growth_rate justification cite an [EC] or [ANALYST] source?
             → Required. Generic reasons like "growth slows" without a sourced number = REJECTED.

ALL 11 must = YES. If any = NO → fix before proceeding.

---

## ANTI-DRIFT RULES

RULE-1 (Dual-Track Separation):
  LLM fills the PARAMETER SHEET (qualitative judgments → numbers).
  Python engine (or equivalent arithmetic) computes ALL derived values.
  LLM must NEVER directly estimate EPS, FCF, or NI — these are ALWAYS computed
  from upstream parameters via formulas.

RULE-2 (Ratio Anchoring — No Component Forecasting):
  Variables are classified by predictability. Use the correct method for each:

  A-GRADE (high predictability — model directly):
    Revenue          → analyst consensus FY+1/+2, decay curve FY+3-5
    Gross Margin %   → base + bps adjustment per year (product mix driven)
    Tax Rate         → lock to historical 5yr median from HANDOFF_STEP5
    SBC/Revenue %    → slow-moving, anchor to HANDOFF_STEP7 TTM value
    D&A              → scale with asset base (use CapEx/D&A ratio trend)

  B-GRADE (directional — LLM sets trend, constrain range):
    R&D % of Rev     → direction + ceiling/floor from HANDOFF_STEP5
    SGA % of Rev     → direction + ceiling/floor from HANDOFF_STEP5
    CapEx Intensity % → direction from HANDOFF_STEP7, mgmt guidance anchor
    Buyback alloc %  → anchor to HANDOFF_STEP7 historical pattern

  C-GRADE (unpredictable — BYPASS via stable ratio):
    WC changes       → DO NOT FORECAST individually
    Other non-cash   → DO NOT FORECAST individually
    OCF              → USE: OCF = NI x ocf_ni_ratio (from HANDOFF_STEP7)
    The OCF/NI ratio is far more stable than WC components.
    Use 5yr median OCF/NI from HANDOFF_STEP7 as the anchor.

RULE-3 (Consensus Anchoring):
  FY+1E revenue: management guidance (if available) > analyst consensus > CAGR extrapolation
  FY+2E revenue: analyst consensus > guidance > CAGR
  FY+3E to FY+5E: LLM-determined decay curve with mandatory per-year reasoning
  NEVER override FY+1/+2 consensus without explicit justification

RULE-4 (No Circular Reference):
  SBC dilution shares and buyback shares use LOCKED BASE PRICE (current stock price).
  DO NOT use forecasted stock price (creates circular: price → EPS → PE → price).
  State the locked price explicitly in the Parameter Sheet.

RULE-5 (Industry Margin Ceiling):
  Every margin forecast must state an explicit ceiling:
    Software/SaaS: GM ceiling ~85%, OM ceiling ~45%
    Hardware Fabless: GM ceiling ~75%, OM ceiling ~40%
    Semiconductor: GM ceiling ~70%, OM ceiling ~35%
    Consumer Hardware: GM ceiling ~45%, OM ceiling ~30%
    Industrial: GM ceiling ~40%, OM ceiling ~20%
  FY+4/+5 margins must stabilize at or below ceiling. No infinite expansion.

---

## LAYER 1: PARAMETER SHEET (LLM fills this)

The LLM's ONLY job is to fill this parameter sheet. Every field requires a 1-sentence
justification. All downstream computation uses ONLY these parameters.

```
PARAMETER SHEET — {TICKER} — Base Case

[ANCHORS — from HANDOFF, not estimated]
  base_revenue_ttm:           $X.X B    (HANDOFF_STEP5.revenue_ttm)
  base_gm_pct:                X.X%      (HANDOFF_STEP5.gm_pct)
  base_om_pct:                X.X%      (HANDOFF_STEP5.om_pct)
  base_rd_pct:                X.X%      (HANDOFF_STEP5.rd_pct)
  base_sga_pct:               X.X%      (HANDOFF_STEP5.sga_pct)
  base_tax_rate:              X.X%      (HANDOFF_STEP5.tax_rate — LOCKED)
  base_ocf_ni_ratio:          X.XX      (HANDOFF_STEP7.ttm_ocf_ni_pct / 100)
  base_capex_intensity:       X.X%      (HANDOFF_STEP7.ttm_capex_intensity_pct)
  base_sbc_rev_pct:           X.X%      (HANDOFF_STEP7.ttm_sbc_revenue_pct)
  base_da_ttm:                $X.X B    (from CF data — last year D&A)
  base_capex_da_ratio:        X.XX      (HANDOFF_STEP7.capex_da_ratio_ttm)
  base_shares_diluted:        XXXXX M   (latest diluted shares)
  base_buyback_alloc_pct:     X.X%      (from HANDOFF_STEP7 capital allocation)
  base_dividend_payout_pct:   X.X%      (HANDOFF_STEP7.dividend_payout_strict_fcf_pct)
  base_price_locked:          $XXX.XX   (current stock price — LOCKED for SBC/buyback calc)
  gaap_nongaap_ratio:         X.XX      (HANDOFF_STEP5.gaap_nongaap_ratio_5yr_median)
  industry_margin_ceiling:    GM=X%, OM=X%  (from RULE-5)
  analyst_consensus_fy1_rev:  $X.X B    (analyst_estimates.json)
  analyst_consensus_fy2_rev:  $X.X B    (analyst_estimates.json)
  analyst_consensus_fy1_eps:  $X.XX     (analyst_estimates.json — reference only)
  analyst_consensus_fy2_eps:  $X.XX     (analyst_estimates.json — reference only)

[LLM JUDGMENTS — 5-year arrays, each with 1-sentence SOURCED justification]
  *** ANALYSIS ZONE: These justifications are the LLM's primary value-add ***
  *** Each must cite [EC], [ANALYST], or [HANDOFF] source — generic reasons REJECTED ***
  *** Minimum: 15-25 words per justification, not filler ***

  revenue_growth_rates: [X%, X%, X%, X%, X%]
    FY+1: X% — "[MUST cite: EC guidance OR analyst consensus with number]"
    FY+2: X% — "[MUST cite: EC guidance OR analyst consensus with number]"
    FY+3: X% — "[WHY deceleration/acceleration — cite segment driver or market trend]"
    FY+4: X% — "[cite TAM saturation, competitive pressure, or growth reinvestment]"
    FY+5: X% — "[must approach terminal — explain why this is the steady-state rate]"

  gm_bps_changes: [+X, +X, +X, +X, +X] bps per year
    FY+1: +Xbps — "[MUST decompose: product/segment mix +Xbps, input costs +/-Xbps, pricing +/-Xbps]"
    FY+2: +Xbps — "[decompose drivers]"
    FY+3: +Xbps — "[decompose drivers]"
    FY+4: +Xbps — "[note ceiling proximity if applicable]"
    FY+5: +Xbps — "[at/near ceiling — state industry GM ceiling X%]"

  rd_pct_of_rev: [X%, X%, X%, X%, X%]
    Trend: [DECLINING/STABLE/RISING] — "[reason, e.g., scale leverage on $30B+ R&D base]"

  sga_pct_of_rev: [X%, X%, X%, X%, X%]
    Trend: [DECLINING/STABLE/RISING] — "[reason]"

  capex_intensity_pct: [X%, X%, X%, X%, X%]
    Trend: [DECLINING/STABLE/RISING] — "[reason, e.g., data center build-out peaks FY+2]"

  sbc_rev_pct: [X%, X%, X%, X%, X%]
    Trend: [DECLINING/STABLE/RISING] — "[reason]"

  buyback_alloc_pct: [X%, X%, X%, X%, X%]
    Anchor: HANDOFF_STEP7 historical = X% → forecast [stable/adjusting because ___]

  ocf_ni_ratio_forecast: [X.XX, X.XX, X.XX, X.XX, X.XX]
    Anchor: HANDOFF_STEP7 5yr median = X.XX
    Adjustment: [STABLE / +X% because ___ / -X% because ___]
    NOTE: This ratio REPLACES individual WC forecasting. See RULE-2.

  terminal_growth_rate: X.X%
    Justification: "[e.g., GDP 2.5% + inflation 2% = 4.5%, but mature tech grows below GDP → 3%]"
```

### Bear / Bull Variant Parameters (FY+3E to FY+5E only)

FY+1E and FY+2E: consensus-anchored, same across scenarios.
FY+3E to FY+5E: Bear and Bull ONLY modify these variables:

```
BEAR CASE OVERRIDES (FY+3 to FY+5):
  revenue_growth_rates_bear: [X%, X%, X%]
  Bear driver: "[2-3 sentences — MUST cite a specific risk: EC Q&A analyst concern,
    competitive threat, regulatory risk, or macro factor. Generic 'growth slows' REJECTED.
    Must quantify: 'China revenue -$XB (-X%), Services growth halves from X% to X%']"
  gm_bps_bear: [X, X, X]   (optional — only if bear case has margin pressure)
  All other parameters: same as base case (conservative, not catastrophic)

BULL CASE OVERRIDES (FY+3 to FY+5):
  revenue_growth_rates_bull: [X%, X%, X%]
  Bull driver: "[2-3 sentences — MUST cite a specific catalyst: EC management initiative,
    new product/market, or structural tailwind. Generic 'growth accelerates' REJECTED.
    Must quantify: 'AI features drive X% upgrade cycle, adding $XB revenue by FY+5']"
  gm_bps_bull: [X, X, X]   (optional — only if bull case has margin tailwind)
  All other parameters: same as base case (optimistic, not fantasy)
```

---

## LAYER 2: CALCULATION ENGINE (Python — deterministic formulas)

All formulas below are FIXED. The LLM fills the Parameter Sheet; these formulas
compute everything else. No judgment, no assumptions — pure arithmetic.

### Calculation Chain (sequential, each year depends on prior)

```python
# === CALCULATION ENGINE — FIXED FORMULAS ===
# Input: Parameter Sheet (all arrays index 0=FY+1, 4=FY+5)

for i in range(5):  # FY+1 to FY+5

    # --- INCOME STATEMENT ---
    # 1. Revenue
    revenue[i] = (revenue[i-1] if i>0 else base_revenue_ttm) * (1 + growth_rate[i])

    # 2. Gross Profit
    gm_pct[i] = (gm_pct[i-1] if i>0 else base_gm_pct) + gm_bps[i] / 10000
    gm_pct[i] = min(gm_pct[i], industry_gm_ceiling)  # enforce ceiling
    gross_profit[i] = revenue[i] * gm_pct[i]

    # 3. Operating Expenses (R&D + SGA separately)
    rd_expense[i] = revenue[i] * rd_pct[i]
    sga_expense[i] = revenue[i] * sga_pct[i]
    total_opex[i] = rd_expense[i] + sga_expense[i]
    opex_pct[i] = total_opex[i] / revenue[i]

    # 4. Operating Income (EBIT)
    ebit[i] = gross_profit[i] - total_opex[i]
    om_pct[i] = ebit[i] / revenue[i]
    om_pct[i] = min(om_pct[i], industry_om_ceiling)  # enforce ceiling
    # If ceiling hit, adjust EBIT: ebit[i] = revenue[i] * om_pct[i]

    # 5. Net Income (GAAP)
    # Interest expense: hold constant or scale with debt (simple)
    pretax_income[i] = ebit[i] - interest_expense  # from HANDOFF_STEP6
    gaap_ni[i] = pretax_income[i] * (1 - base_tax_rate)

    # 6. SBC
    sbc[i] = revenue[i] * sbc_rev_pct[i]

    # 7. Non-GAAP Net Income
    nongaap_ni[i] = gaap_ni[i] + sbc[i]  # simplified: add back SBC

    # --- CASH FLOW ---
    # 8. OCF via ratio (BYPASS WC forecasting)
    ocf[i] = gaap_ni[i] * ocf_ni_ratio[i]

    # 9. D&A (scale from base using CapEx accumulation)
    da[i] = da[i-1] if i>0 else base_da_ttm
    da[i] = da[i] * (1 + (capex_intensity_pct[i] - base_capex_intensity) * 0.5)
    # Simplified: D&A grows slowly, lagging CapEx by ~2yr. If capex rising, D&A rises slower.
    # Alternative: da[i] = base_da_ttm * (revenue[i] / base_revenue_ttm) ^ 0.5

    # 10. CapEx
    capex[i] = revenue[i] * capex_intensity_pct[i]

    # 11. FCF Definitions
    standard_fcf[i] = ocf[i] - capex[i]
    strict_fcf[i] = ocf[i] - capex[i] - sbc[i]

    # --- SHARE COUNT ---
    # 12. SBC dilution shares (at LOCKED price)
    sbc_dilution_shares[i] = (sbc[i] * 1000) / base_price_locked  # $B → $M, shares in M

    # 13. Buyback shares (at LOCKED price)
    buyback_budget[i] = strict_fcf[i] * buyback_alloc_pct[i]
    buyback_shares[i] = (buyback_budget[i] * 1000) / base_price_locked if strict_fcf[i] > 0 else 0

    # 14. Ending shares (sequential rollforward)
    begin_shares[i] = ending_shares[i-1] if i>0 else base_shares_diluted
    ending_shares[i] = begin_shares[i] + sbc_dilution_shares[i] - buyback_shares[i]

    # --- EPS (computed, never estimated) ---
    # 15. GAAP EPS
    gaap_eps[i] = (gaap_ni[i] * 1000) / ending_shares[i]  # $B NI → $M / M shares = $

    # 16. Non-GAAP EPS
    nongaap_eps[i] = (nongaap_ni[i] * 1000) / ending_shares[i]

    # 17. G/NG Ratio
    gng_ratio[i] = gaap_eps[i] / nongaap_eps[i]

    # --- VALIDATION (auto-check) ---
    # 18. Articulation check: NI / shares must == EPS (within rounding)
    assert abs(gaap_eps[i] - (gaap_ni[i]*1000)/ending_shares[i]) < 0.01, "EPS ARTICULATION FAIL"

    # 19. FCF check: OCF - CapEx must == Standard FCF
    assert abs(standard_fcf[i] - (ocf[i] - capex[i])) < 0.01, "FCF ARTICULATION FAIL"

    # 20. Margin ceiling check
    assert gm_pct[i] <= industry_gm_ceiling + 0.001, "GM CEILING BREACH"
    assert om_pct[i] <= industry_om_ceiling + 0.001, "OM CEILING BREACH"
```

### EBITDA Derivation (for EV/EBITDA valuation)

```python
    # EBITDA = EBIT + D&A (used by Step 13-16 EV/EBITDA model)
    ebitda[i] = ebit[i] + da[i]
```

### Dividend Forecast (if applicable)

```python
    # Dividend = Strict FCF × payout ratio
    total_dividends[i] = strict_fcf[i] * base_dividend_payout_pct
    dividend_per_share[i] = (total_dividends[i] * 1000) / ending_shares[i]
```

---

## LAYER 3: SANITY CHECK (LLM validates outputs)

After computation, the LLM performs 6 sanity checks. Any FAIL requires
revisiting the Parameter Sheet and re-running the engine.

```
SANITY CHECK TABLE

| # | Check | Method | PASS Criteria | Result |
|---|-------|--------|---------------|--------|
| 1 | FY+5 Revenue vs TAM | Rev / TAM estimate | Market share <40% for diversified, <60% for niche | PASS/FAIL |
| 2 | FY+5 Margin vs Industry | GM%, OM% vs ceiling | At or below ceiling | PASS/FAIL |
| 3 | FCF CAGR forecast vs history | 5yr forecast CAGR vs HANDOFF_STEP7.fcf_cagr_5yr | Divergence <2x historical | PASS/FAIL |
| 4 | G/NG Ratio stability | Forecast avg vs HANDOFF_STEP5.gaap_nongaap_ratio | Divergence <15% | PASS/FAIL |
| 5 | EPS articulation | NI / shares = EPS for all years | Exact match | PASS/FAIL |
| 6 | Share count direction | Net shares trend vs HANDOFF_STEP7 trend | Consistent direction | PASS/FAIL |
| 7 | OCF/NI ratio range | Forecast OCF/NI vs historical range | Within ±20% of 5yr median | PASS/FAIL |

If any check = FAIL:
  → State which parameter caused the failure
  → Adjust the Parameter Sheet
  → Re-run calculation engine
  → Re-check until all PASS
```

---

## OUTPUT FORMAT

### Step 9: Revenue Forecast (shown within Parameter Sheet — no separate table needed)

Revenue forecast is embedded in the Parameter Sheet with per-year justification.
Key output: revenue_growth_rates array + resulting revenue series.

### Step 10: Margin Forecast (shown within Parameter Sheet)

Margin forecast is embedded in the Parameter Sheet (GM bps, R&D%, SGA%).
Key output: margin arrays + resulting EBIT/NI series.

### Step 11: FCF Forecast (computed by engine)

FCF forecast is computed from OCF (via ratio) - CapEx - SBC.
Key output: OCF, Standard FCF, Strict FCF series.

### Step 12: MASTER 5-YEAR FINANCIAL FORECAST TABLE

排列原则: **IS (Income Statement) → CF (Cash Flow)** 逻辑顺序。
- Section A: Revenue → Cost → Margin → EBIT → NI → SBC → EPS → PE (P&L逻辑链)
- Section B: D&A → EBITDA → OCF → CapEx → FCF → FCF/Share → P/FCF (现金流逻辑链)
- PE/P/FCF 分属各自section末尾（PE用EPS推导，P/FCF用FCF/Share推导）

```
TABLE 12: Master 5-Year Financial Forecast

=== SECTION A: INCOME STATEMENT ===
| Metric               | FY-1 (H) | FY0 (H) | FY+1E   | FY+2E   | FY+3E   | FY+4E   | FY+5E   |
|----------------------|----------|---------|---------|---------|---------|---------|---------|
| Revenue ($B)          |          |         |         |         |         |         |         |
| YoY Growth %          |          |         |         |         |         |         |         |
| Gross Profit ($B)     |          |         |         |         |         |         |         |
| Gross Margin %        |          |         |         |         |         |         |         |
| R&D ($B)              |          |         |         |         |         |         |         |
| R&D % of Rev          |          |         |         |         |         |         |         |
| SGA ($B)              |          |         |         |         |         |         |         |
| SGA % of Rev          |          |         |         |         |         |         |         |
| EBIT ($B)             |          |         |         |         |         |         |         |
| Operating Margin %    |          |         |         |         |         |         |         |
| Tax Rate %            |          |         |         |         |         |         |         |
| GAAP Net Income ($B)  |          |         |         |         |         |         |         |
| Net Margin %          |          |         |         |         |         |         |         |
| SBC ($B)              |          |         |         |         |         |         |         |
| SBC % of Rev          |          |         |         |         |         |         |         |
| Non-GAAP NI ($B)      |          |         |         |         |         |         |         |
| Ending Shares (M)     |          |         |         |         |         |         |         |
| GAAP EPS ($)          |          |         |         |         |         |         |         |
| Non-GAAP EPS ($)      |          |         |         |         |         |         |         |
| G/NG Ratio            |          |         |         |         |         |         |         |
| Forward PE (@ $XXX)   |    --    |    --   |         |         |         |         |         |

=== SECTION B: CASH FLOW ===
| Metric               | FY-1 (H) | FY0 (H) | FY+1E   | FY+2E   | FY+3E   | FY+4E   | FY+5E   |
|----------------------|----------|---------|---------|---------|---------|---------|---------|
| D&A ($B)              |          |         |         |         |         |         |         |
| EBITDA ($B)           |          |         |         |         |         |         |         |
| EBITDA Margin %       |          |         |         |         |         |         |         |
| OCF/NI Ratio          |          |         |         |         |         |         |         |
| OCF ($B)              |          |         |         |         |         |         |         |
| CapEx ($B)            |          |         |         |         |         |         |         |
| CapEx Intensity %     |          |         |         |         |         |         |         |
| Standard FCF ($B)     |          |         |         |         |         |         |         |
| Strict FCF ($B)       |          |         |         |         |         |         |         |
| FCF Margin %          |          |         |         |         |         |         |         |
| FCF/Share (Standard)  |          |         |         |         |         |         |         |
| FCF/Share (Strict)    |          |         |         |         |         |         |         |
| P/FCF (@ $XXX)        |    --    |    --   |         |         |         |         |         |
| Dividend/Share ($)    |          |         |         |         |         |         |         |
| Confidence            |    --    |    --   | [HIGH]  | [HIGH]  | [MED]   | [LOW]   | [LOW]   |
```

### Step 12a: Multi-Scenario Stress Test (FY+3E to FY+5E)

```
TABLE 12a: EPS Stress Test Matrix

| Year  | Bear GAAP EPS | Base GAAP EPS | Bull GAAP EPS | Bear Rev Growth | Bull Rev Growth | Scenario Driver |
|-------|--------------|--------------|--------------|-----------------|-----------------|-----------------|
| FY+3E |              |              |              |                 |                 | Bear: [specific] / Bull: [specific] |
| FY+4E |              |              |              |                 |                 | |
| FY+5E |              |              |              |                 |                 | |

Bear → Bull EPS Spread (FY+5E): $X.XX — $X.XX (X.Xx range)
This spread feeds Step 17 scenario analysis directly.
```

### Step 12b: Share Count Dynamics Rollforward

```
TABLE 12b: Share Count Dynamics

| Year  | Begin Shares (M) | + SBC Dilution (M) | - Buyback (M) | Net Change (M) | Ending Shares (M) | YoY % |
|-------|-----------------|-------------------|---------------|----------------|-------------------|-------|
| FY0   |                 |                   |               |                | [actual]          |  --   |
| FY+1E |                 |                   |               |                |                   |       |
| FY+2E |                 |                   |               |                |                   |       |
| FY+3E |                 |                   |               |                |                   |       |
| FY+4E |                 |                   |               |                |                   |       |
| FY+5E |                 |                   |               |                |                   |       |

Assumptions:
  SBC dilution price:  $XXX.XX (LOCKED — current market price, no forecasted price)
  Buyback allocation:  XX% of Strict FCF (anchored to HANDOFF_STEP7 historical)
  SBC/Revenue %:       [array from Parameter Sheet]
```

### Structural Justification Log (MANDATORY — 1 sentence per year for FY+3E to FY+5E)

```
FY+3E Growth Logic:  "[specific business reason for this year's growth rate]"
FY+3E Margin Logic:  "[specific reason for margin direction]"
FY+4E Growth Logic:  "[specific reason]"
FY+4E Margin Logic:  "[specific reason]"
FY+5E Terminal Logic: "[why this is the sustainable long-term state]"
```

---

## COMPLETION GATE

```
[STEPS 9-12B COMPLETE — 5-YEAR STRUCTURAL FINANCIAL FORECAST]

Parameter Sheet filled: [Y/N]
  Revenue anchored to consensus FY+1/+2: [Y/N]
  Non-linear decay with per-year justification: [Y/N]
  Margin ceiling enforced: [Y/N]
  OCF via ratio (no WC component forecasting): [Y/N]

Calculation Engine:
  All formulas applied: [Y/N]
  EPS articulation check (NI/shares=EPS): [PASS/FAIL for all 5 years]
  FCF articulation check (OCF-CapEx=FCF): [PASS/FAIL]
  Margin ceiling check: [PASS/FAIL]

Sanity Checks: [X/7 PASS]
  Failed checks (if any): [list + resolution]

Tables output:
  TABLE 12 Master Forecast: [Y/N]
  TABLE 12a Stress Test: [Y/N]
  TABLE 12b Share Rollforward: [Y/N]
  Justification Log: [Y/N]

Dual-track: LLM filled parameters [Y/N] | Engine computed outputs [Y/N]
```

## HANDOFF_STEP9_12

```json
{
  "ticker": "{TICKER}",

  "base_case": {
    "revenue_fy1e_B": 0.0,
    "revenue_fy2e_B": 0.0,
    "revenue_fy3e_B": 0.0,
    "revenue_fy4e_B": 0.0,
    "revenue_fy5e_B": 0.0,
    "revenue_growth_rates": [0.0, 0.0, 0.0, 0.0, 0.0],
    "gm_pct_fy5e": 0.0,
    "om_pct_fy5e": 0.0,
    "gaap_ni_fy5e_B": 0.0,
    "nongaap_ni_fy5e_B": 0.0,
    "gaap_eps_array": [0.0, 0.0, 0.0, 0.0, 0.0],
    "nongaap_eps_array": [0.0, 0.0, 0.0, 0.0, 0.0],
    "gaap_nongaap_ratio_forecast_avg": 0.0,
    "ocf_array_B": [0.0, 0.0, 0.0, 0.0, 0.0],
    "standard_fcf_array_B": [0.0, 0.0, 0.0, 0.0, 0.0],
    "strict_fcf_array_B": [0.0, 0.0, 0.0, 0.0, 0.0],
    "ebitda_array_B": [0.0, 0.0, 0.0, 0.0, 0.0],
    "ending_shares_fy5e_M": 0.0,
    "ending_shares_array_M": [0.0, 0.0, 0.0, 0.0, 0.0],
    "dividend_per_share_fy5e": 0.0
  },

  "bear_case": {
    "gaap_eps_fy3e": 0.0,
    "gaap_eps_fy4e": 0.0,
    "gaap_eps_fy5e": 0.0,
    "strict_fcf_fy5e_B": 0.0,
    "revenue_fy5e_B": 0.0,
    "bear_driver": "[single sentence]"
  },

  "bull_case": {
    "gaap_eps_fy3e": 0.0,
    "gaap_eps_fy4e": 0.0,
    "gaap_eps_fy5e": 0.0,
    "strict_fcf_fy5e_B": 0.0,
    "revenue_fy5e_B": 0.0,
    "bull_driver": "[single sentence]"
  },

  "forecast_metadata": {
    "terminal_growth_rate": 0.0,
    "base_price_locked": 0.0,
    "tax_rate_locked": 0.0,
    "ocf_ni_ratio_used": 0.0,
    "industry_gm_ceiling": 0.0,
    "industry_om_ceiling": 0.0,
    "sanity_checks_passed": "7/7",
    "eps_articulation": "PASS",
    "confidence_fy1_fy2": "HIGH",
    "confidence_fy3": "MED",
    "confidence_fy4_fy5": "LOW"
  }
}
```

→ HANDOFF_STEP9_12 consumed by:
  Step 12.5 (WACC — uses FCF for DCF, shares for Ke calc)
  Step 13-14 (DCF — uses strict_fcf_array + terminal_growth)
  Step 15 (PE valuation — uses gaap_eps_array + nongaap_eps_array)
  Step 16 (EV/EBITDA — uses ebitda_array)
  Step 17 (Scenarios — uses bear/bull EPS + FCF for probability-weighted returns)

**Next Step**: Step 12.5 (WACC Calculation)
