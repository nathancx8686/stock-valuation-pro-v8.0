# STEP 12.5 — WACC CALCULATION
# Pipeline Position: Step 12.5 of 18 (Discount Rate)
# Version: v10.0
# Architecture: Python calculation (wacc_engine in forecast_engine.py)

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL:
  1. HANDOFF_STEP6  → total_debt, interest_coverage_ttm, net_debt_ebitda
  2. HANDOFF_STEP5  → tax_rate_effective_5yr_median
  3. cache/{TICKER}/profile.json            → ONLY: beta, marketCap
  4. cache/{TICKER}/key_metrics_ttm.json     → ONLY: enterpriseValueTTM
  5. 10-Year US Treasury yield              → current risk-free rate (macro data or manual input)
  6. Shiller PE (S&P 500) + VIX             → market state assessment for ERP

FORBIDDEN:
  - Using raw Beta without Blume adjustment
  - Adjusting WACC based on "gut feel" — formula is locked
  - Using WACC < 6% or > 15% without explicit justification

OUTPUT CONTRACT:
  → EXACTLY: 1 Market State table + 1 WACC Calculation block + 1 Sensitivity table + 1 HANDOFF JSON
  → All calculations executable by Python (forecast_engine.py wacc functions)

LANGUAGE:
  分析文字（Market State 判断、ERP 推理、敏感性解读）用中文写，平实直白。
  金融术语（WACC, Ke, Kd, CAPM, ERP, Beta, UST, Rf）保留英文不翻译。
  计算公式和表格 header 用英文。HANDOFF JSON key/value 仍用英文。

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating output, confirm internally:
  LOCK-12.5-1: Beta is Blume-adjusted (not raw)?
  LOCK-12.5-2: ERP selected based on stated Shiller PE + VIX criteria?
  LOCK-12.5-3: Risk-free rate sourced and dated?
  LOCK-12.5-4: WACC sensitivity table present (±1% Ke, ±0.5% terminal growth)?
  LOCK-12.5-5: Terminal PE implied and compared to Step 15 target PE range?

ALL 5 must = YES. If any = NO → fix before proceeding.

---

## ANTI-DRIFT RULES

RULE-1 (Formula Lock):
  Every calculation uses exactly the formulas below. No modifications.

RULE-2 (Blume Beta):
  Blume_Beta = 0.67 × Raw_Beta + 0.33 × 1.0
  Raw Beta from profile.json. If raw beta < 0.5 or > 2.0 → flag but still use.

RULE-3 (ERP Selection — mechanical):
  Read Shiller PE and VIX. Apply:
    Shiller PE > 30 AND VIX < 15   → BUBBLE    → ERP = 4.5%
    Shiller PE > 25 AND VIX < 20   → ELEVATED  → ERP = 4.8%
    Shiller PE 20-25 AND VIX 15-25 → NORMAL    → ERP = 5.0%
    Shiller PE 15-20 OR VIX 25-30  → CAUTIOUS  → ERP = 5.5%
    Shiller PE < 15 OR VIX > 30    → STRESSED  → ERP = 6.0%

RULE-4 (Net Cash Companies):
  If HANDOFF_STEP6.net_debt_ebitda < 0 (net cash):
    Kd contribution ≈ 0
    WACC ≈ Ke × (E/V) where V uses gross debt, not net debt
    State: "Net cash company — debt weight minimal, WACC ≈ Ke"

---

## CALCULATION (Python-executable)

```python
# === WACC CALCULATION — FIXED FORMULAS ===

# INPUTS (from data sources)
risk_free_rate = 0.0     # 10yr UST yield (e.g., 0.043 = 4.3%)
raw_beta = 0.0           # from profile.json
shiller_pe = 0.0         # current S&P 500 Shiller PE
vix = 0.0                # current VIX
total_debt_B = 0.0       # from HANDOFF_STEP6
interest_expense_B = 0.0 # from HANDOFF_STEP6
tax_rate = 0.0           # from HANDOFF_STEP5 (locked)
market_cap_B = 0.0       # from profile.json
terminal_growth = 0.0    # from HANDOFF_STEP9_12

# 1. Blume-adjusted Beta
blume_beta = 0.67 * raw_beta + 0.33 * 1.0

# 2. ERP (mechanical selection)
if shiller_pe > 30 and vix < 15:
    erp = 0.045
elif shiller_pe > 25 and vix < 20:
    erp = 0.048
elif 20 <= shiller_pe <= 25 and 15 <= vix <= 25:
    erp = 0.050
elif shiller_pe < 20 or vix > 25:
    erp = 0.055
else:
    erp = 0.050  # default normal

# 3. Cost of Equity
ke = risk_free_rate + blume_beta * erp

# 4. Cost of Debt (after-tax)
kd_pretax = interest_expense_B / total_debt_B if total_debt_B > 0 else 0
kd_aftertax = kd_pretax * (1 - tax_rate)

# 5. Capital Structure Weights
equity = market_cap_B
debt = total_debt_B
total_ev = equity + debt
e_weight = equity / total_ev
d_weight = debt / total_ev

# 6. WACC
wacc = e_weight * ke + d_weight * kd_aftertax

# 7. Terminal Value Direction
implied_terminal_pe = (1 + terminal_growth) / (wacc - terminal_growth)
```

---

## OUTPUT FORMAT

```
TABLE 12.5: WACC Calculation

[Market State Assessment]
  Shiller PE (S&P 500):    XX.X      (Date: YYYY-MM-DD)
  VIX Index:               XX.X
  Market State:            [BUBBLE / ELEVATED / NORMAL / CAUTIOUS / STRESSED]
  ERP Selected:            X.X%

[Cost of Equity]
  Risk-Free Rate (10Y UST): X.XX%    (Date: YYYY-MM-DD, Source: Treasury.gov)
  Raw Beta:                 X.XXx    (Source: profile.json)
  Blume-Adjusted Beta:      X.XXx    (0.67 × X.XX + 0.33 = X.XX)
  Cost of Equity (Ke):      X.XX%    (X.XX% + X.XX × X.X% = X.XX%)

[Cost of Debt]
  Total Debt:               $XX.X B
  Interest Expense:         $X.X B
  Pre-tax Cost of Debt:     X.XX%
  Tax Rate (locked):        X.X%
  After-tax Cost of Debt:   X.XX%

[Capital Structure]
  Market Cap (E):           $X,XXX B
  Total Debt (D):           $XXX B
  Enterprise Value (V):     $X,XXX B
  Equity Weight (E/V):      XX.X%
  Debt Weight (D/V):        X.X%

[WACC]
  WACC = (XX.X% × X.XX%) + (X.X% × X.XX%)
       = X.XX% + X.XX%
       = X.XX%

[Terminal Value]
  Terminal Growth Rate:     X.X%     (from HANDOFF_STEP9_12)
  Implied Terminal PE:      XX.Xx    ((1 + X.X%) / (X.XX% - X.X%))
  vs Step 15 PE range:      [Below / Within / Above]
```

### WACC Sensitivity Table (MANDATORY)

```
TABLE 12.5b: WACC Sensitivity Matrix

                    Terminal Growth Rate
WACC    |  2.0%   |  2.5%   |  3.0%   |  3.5%   |  4.0%   |
--------|---------|---------|---------|---------|---------|
Base-1% | XX.Xx   | XX.Xx   | XX.Xx   | XX.Xx   | XX.Xx   |  ← implied terminal PE
Base    | XX.Xx   | XX.Xx   | **XX.Xx** | XX.Xx   | XX.Xx   |  ← base case highlighted
Base+1% | XX.Xx   | XX.Xx   | XX.Xx   | XX.Xx   | XX.Xx   |

Impact on DCF fair value (per share, holding FCF constant):
  WACC -1%: +$XX (±X%)
  WACC +1%: -$XX (±X%)
  Terminal Growth ±0.5%: ±$XX (±X%)

Key insight: [1 sentence about sensitivity, e.g., "WACC ±1% swings fair value ±15%,
confirming DCF is directional, not precise"]
```

---

## COMPLETION GATE

```
[STEP 12.5 COMPLETE — WACC CALCULATION]

Risk-Free Rate: X.XX% (sourced, dated)
Beta: Raw X.XX → Blume X.XX
ERP: X.X% (Market State: [STATE])
Ke: X.XX% | Kd(AT): X.XX% | WACC: X.XX%
Terminal PE implied: XX.Xx
Sensitivity table: [Y/N]
```

## HANDOFF_STEP12_5

```json
{
  "ticker": "{TICKER}",
  "risk_free_rate": 0.0,
  "raw_beta": 0.0,
  "blume_beta": 0.0,
  "erp": 0.0,
  "market_state": "NORMAL",
  "ke": 0.0,
  "kd_pretax": 0.0,
  "kd_aftertax": 0.0,
  "tax_rate_locked": 0.0,
  "equity_weight": 0.0,
  "debt_weight": 0.0,
  "wacc": 0.0,
  "terminal_growth_rate": 0.0,
  "implied_terminal_pe": 0.0,
  "wacc_sensitivity_range": "X.X% to X.X%",
  "dcf_sensitivity_pct": 0.0
}
```

-> HANDOFF_STEP12_5 consumed by:
  Step 13-14 (DCF — WACC as discount rate + terminal growth)
  Step 15 (PE — terminal PE as sanity check vs target PE)
  Step 17 (Scenarios — WACC sensitivity informs risk range)

**Next Step**: Step 13-16 (Multi-Model Valuation)
