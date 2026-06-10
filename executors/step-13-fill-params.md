# STEP 13: FILL VALUATION PARAMETER SHEET
# Pipeline Position: Step 13 of 18 (Valuation — Call 1 of 4)
# Version: v11.0
# Scope: ONLY fill params JSON. No analysis. No interpretation.

---

## WHAT THIS CALL DOES

1. Confirm company type (from Step 0 + Step 13-Pre)
2. Fill the valuation_params.json with type-appropriate parameters
3. Save JSON. Done. No prose output.

## DATA INPUTS

1. cache/{TICKER}/step0_data.json → company_type, routing, LTM data
2. cache/{TICKER}/handoff_step13_pre.json → confirmed type, PE anchor, peers
3. cache/{TICKER}/handoff_step5.json → pe_percentiles, gaap_nongaap_ratio
4. cache/{TICKER}/handoff_step6.json → cash, debt, equity, TBV (if bank)
5. cache/{TICKER}/handoff_step7.json → OCF, FCF, dividends
6. cache/{TICKER}/handoff_step12_5.json → wacc, ke, terminal_growth
7. cache/{TICKER}/{ticker}_forecast_params_forecast_output.json → forecast data
8. Current price + 10yr UST rate

## RULES

- ONLY output JSON. Zero analysis prose.
- Every number must trace to a HANDOFF or data file.
- Only fill params for models active for this type (from routing config).
- PE anchors must decline with growth deceleration (if PE model active).
- Each param that requires judgment needs a `_justification` comment field.

## PARAM SHEET STRUCTURE

Read step0_data.json → company_type → routing → active models.
Fill ONLY the relevant blocks from the template below.

### Always Fill:

```json
{
  "ticker": "{TICKER}",
  "valuation_date": "YYYY-MM-DD",
  "current_price": 0.00,
  "company_type": "type_id_string",
  "company_type_int": 0,
  "interest_rate_10yr_ust": 0.0,
  "_ust_source": "Treasury.gov YYYY-MM-DD",
  "cash_B": 0.0,
  "total_debt_B": 0.0,
  "shares_M": 0.0,
  "wacc_pct": 0.0,
  "ke_pct": 0.0,
  "terminal_growth_pct": 0.0,
  "peers": [{"name": "", "forward_pe": 0.0, "growth_pct": 0.0, "gm_pct": 0.0}],
  "peg_ceiling": 1.8,
  "tam_market_cap_ceiling_B": 10000,
  "gdp_nominal_growth_pct": 4.5,
  "model_weights_override": null
}
```

### If PE active (types 1,2,3,6,7,8,10,11,12):

```json
{
  "pe_percentiles": {"p10": 0, "p25": 0, "p50": 0, "p75": 0, "p90": 0},
  "pe_base_anchors": [0, 0, 0, 0, 0],
  "_pe_justification": {
    "FY+1E": "Growth X% → PXX. UST X%. Net: Xx",
    "FY+2E": "...", "FY+3E": "...", "FY+4E": "...", "FY+5E": "..."
  },
  "pe_bull_premium": 1.10,
  "pe_bear_discount": 0.85,
  "gaap_nongaap_ratio_historical": 0.0,
  "fy0_gaap_eps_ttm": 0.0
}
```

### If DCF active (types 1,2,3,4,8,11):
```json
{ "dcf_stage2_decay_factor": 0.80, "minority_interest_B": 0.0 }
```

### If EV/EBITDA active (types 1,2,3,6,8,10,11,12):
```json
{ "ev_ebitda_target_multiple": 0.0, "_ev_ebitda_justification": "Source: ..." }
```

### If EV/Revenue active (type 4):
```json
{ "ev_revenue_target_multiple": 0.0, "_ev_revenue_justification": "Source: ..." }
```

### If DDM active (type 10):
```json
{ "current_dps": 0.0, "dividend_growth_pct": 0.0, "ddm_stage1_growth_pct": null }
```

### If P/TBV active (type 7):
```json
{ "tbv_per_share": 0.0, "ptbv_target_multiple": 0.0, "roe_pct": 0.0 }
```

### If P/FFO active (type 5):
```json
{ "ffo_per_share": 0.0, "pffo_target_multiple": 0.0, "affo_per_share": null }
```

### If Dividend_Yield active (type 5):
```json
{ "current_dps": 0.0, "target_dividend_yield_pct": 0.0 }
```

### If NAV active (type 5):
```json
{ "noi_B": 0.0, "cap_rate_pct": 0.0, "other_assets_B": 0.0 }
```

### If Cash_Runway active (type 9):
```json
{ "quarterly_burn_B": 0.0, "pipeline_rnpv_per_share": null }
```

## OUTPUT

Save to: `cache/{TICKER}/{ticker}_valuation_params.json`
Print: "Params saved. Active models: [list]. Ready for engine."

No other output. No analysis. No tables.
