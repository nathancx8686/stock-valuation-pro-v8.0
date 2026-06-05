# Step 12.5: WACC Calculation

<instructions>
Calculate Weighted Average Cost of Capital (WACC) for DCF discounting and terminal value. Occurs AFTER Step 12b (share count) and BEFORE Step 13 (valuation models).

**Hard Rules:**
- Beta MUST be Blume-adjusted: `Blume_Beta = 0.67 × Raw_Beta + 0.33`
- Never use raw Beta directly in cost of equity
- Terminal PE from WACC is informational (direction guide), not a direct target PE
</instructions>

<data_inputs>
- Risk-free rate: Current 10-Year US Treasury yield (from Step 0 or web lookup)
- Raw Beta: From `cache/{TICKER}/profile.json` or `key_metrics_ttm.json`
- Debt/equity data: From Step 6 (total debt, interest expense, tax rate)
- Market cap: Current price × diluted shares (from Step 0)
- Shiller PE, VIX: Look up current values for market state assessment
</data_inputs>

<analysis_steps>

## 12.5a: Assess Market State & Choose ERP

1. **Look up** current Shiller PE (S&P 500) and VIX.
2. **Select** Equity Risk Premium (ERP) based on market conditions:

```
IF Shiller PE > 25 AND VIX < 15  → Bubble conditions    → ERP = 4.8%
IF Shiller PE 20-25 AND VIX 15-25 → Normal conditions   → ERP = 5.0%
IF Shiller PE < 20 OR VIX > 25   → Stressed conditions  → ERP = 5.5%
```

## 12.5b: Calculate Blume-Adjusted Beta

3. **Extract** raw Beta from data.
4. **Apply** Blume adjustment: `Blume_Beta = 0.67 × Raw + 0.33 × 1.0`
5. **Flag** if raw Beta <0.5 (unusual, possible data error) or >2.0 (highly volatile).

| Raw Beta | Calculation | Blume Beta |
|----------|-------------|-----------|
| 0.8 | 0.67×0.8 + 0.33 | 0.87 |
| 1.0 | 0.67×1.0 + 0.33 | 1.00 |
| 1.5 | 0.67×1.5 + 0.33 | 1.34 |
| 2.0 | 0.67×2.0 + 0.33 | 1.67 |

## 12.5c: Calculate Cost of Equity (Ke)

6. **Calculate**: `Ke = Risk-Free Rate + Blume_Beta × ERP`
7. **Verify** result is reasonable: typically 8-15% for public companies.

## 12.5d: Calculate Cost of Debt (Kd)

8. **Calculate** pre-tax: `Kd = Interest Expense / Total Debt`
9. **Calculate** after-tax: `Kd_after_tax = Kd × (1 - Tax Rate)`
10. **If** company is net cash and has minimal debt, set Kd contribution to ~0.

## 12.5e: Calculate WACC

11. **Calculate** capital structure weights:
```
Market Cap (E) = Current Price × Diluted Shares
Debt (D)       = Total Debt (book value)
Total EV (V)   = E + D
E/V = Equity weight
D/V = Debt weight  (must sum to 100%)
```

12. **Calculate**: `WACC = (E/V) × Ke + (D/V) × Kd_after_tax`
13. **Verify**: Result typically 7-12% for mature companies.

## 12.5f: Terminal Value Direction

14. **Calculate** implied terminal PE: `(1 + Terminal_Growth) / (WACC - Terminal_Growth)`
15. **State** terminal growth assumption (typically 2-3%, aligned with GDP).
16. **Use** as sanity check: if your Step 13 target PE is below this → conservative. Above → needs justification.

<guidelines>
- **Don't over-optimize WACC**: Small changes in WACC (e.g., 9.0% vs 9.5%) have large effects on DCF terminal value. Be aware of this sensitivity and acknowledge it.
- **Question your ERP choice**: The 4.8-5.5% range is a simplification. Academic estimates range from 3.5% to 7%. Your choice materially affects the output — state your reasoning.
- **Beta is backward-looking**: Historical beta may not reflect future risk. A company pivoting into a new market (e.g., MRVL into AI) may have a different forward risk profile.
- **For very low-debt companies**: WACC ≈ Ke because the debt weight is negligible. Don't waste time on precise Kd calculations if debt is <5% of enterprise value.
</guidelines>

</analysis_steps>

<output_format>
```
═══════════════════════════════════════════════════════════════════
WACC Calculation Summary
═══════════════════════════════════════════════════════════════════

【Market Conditions】
Shiller PE (S&P 500):        XXX    (Assessment: Bubble/Normal/Stressed)
VIX Index:                   XX
ERP Selected:                X.X%

【Cost of Equity】
Risk-Free Rate (10Y):        X.XX%  (Source: US Treasury, date)
Raw Beta:                    X.XX   (Source: profile/key_metrics)
Beta (Blume-adjusted):       X.XX   (0.67×X.XX + 0.33 = X.XX)
Cost of Equity (Ke):         X.XX%  (X.XX% + X.XX × X.X% = X.XX%)

【Cost of Debt】
Total Debt:                  $XXX M
Annual Interest Expense:     $XX M
Pre-tax Cost of Debt:        X.XX%
Effective Tax Rate:          X.X%
After-tax Cost of Debt:      X.XX%

【Capital Structure】
Market Cap (E):              $XXX M (Price × Shares)
Total Debt (D):              $XXX M
Enterprise Value (V):        $XXX M
Equity Weight (E/V):         XX.X%
Debt Weight (D/V):           X.X%

【WACC Calculation】
WACC = (E/V) × Ke + (D/V) × Kd(after-tax)
     = (XX.X% × X.XX%) + (X.X% × X.XX%)
     = X.XX% + X.XX%
     = X.XX%

【Terminal Value Direction】
Terminal Growth Rate:        X.X%
Implied Terminal PE:         XX.Xx
Assessment:                  [Conservative/Moderate/Aggressive]

═══════════════════════════════════════════════════════════════════
```

**Next Step**: Step 13-16 (Multi-Model Valuation).
</output_format>
