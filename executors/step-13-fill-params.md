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
{
  "dcf_stage2_decay_factor": 0.80,
  "minority_interest_B": 0.0,
  "fcf_margin_mature_pct": null,
  "_fcf_margin_mature_justification": "...",
  "capex_mature_pct": null,
  "sbc_mature_pct": null
}
```

**fcf_margin_mature_pct — Stage 2 成熟期 FCF Margin 目标 (PRIMARY, IMPORTANT)**

Engine Stage 2 (Years 6-10) 会将 Strict FCF margin (= (OCF−SBC−CapEx)/Revenue) 从 Stage 1 退出值**线性插值**到这个目标值。CapEx 会自动反推。这是 DCF 估值最重要的判断参数之一。

**优先级**: fcf_margin_mature_pct > capex_mature_pct。设了前者就忽略后者。

**如何判断 fcf_margin_mature_pct：**
1. 查看公司 **pre-investment-cycle 的 Strict FCF margin**（正常年份）
   - 如果没有 Strict FCF 数据，用 (OCF − CapEx) / Revenue 近似
2. 查看**同行业成熟公司**当前的 FCF margin（见下表）
3. 分析**结构性变化**：
   - AI/cloud 转型 → 高毛利软件收入占比提升 → 成熟后 FCF margin 可能 **高于** 历史
   - CapEx 重资产周期 → 结束后 FCF margin 大幅回升 → 必须设目标
   - 竞争加剧 / 定价压力 → FCF margin 可能 **低于** 历史 → 保守设
4. 目标值 = 历史正常水平 ± 结构性调整
5. 在 `_fcf_margin_mature_justification` 写明推理过程

**参考基准（Strict FCF margin = (OCF−SBC−CapEx)/Rev）：**
| 公司类型 | FCF Margin 成熟期范围 | 典型公司 |
|---|---|---|
| Hyperscaler (cloud/AI) | 25-35% | MSFT pre-AI ~30%, GOOGL ~25% |
| Enterprise SaaS | 20-30% | CRM ~25%, ADBE ~33% |
| Consumer Tech | 25-35% | AAPL ~28%, META ~25% |
| Semiconductor | 20-35% | NVDA cyclical, AVGO ~35% |
| Industrial / Manufacturing | 8-15% | CAT ~12%, HON ~14% |
| Retail / Consumer | 3-8% | WMT ~4%, COST ~3% |
| Biotech (profitable) | 25-40% | LLY ~30%, ABBV ~35% |
| Utilities | 5-15% | NEE ~8%, SO ~10% |

**决策规则：**
- Stage 1 退出 FCF margin 明显低于行业成熟水平（因 CapEx 高峰压制）→ **必须设** fcf_margin_mature_pct
- Stage 1 退出 FCF margin 已接近行业成熟水平（差距 <5%）→ 可设 null（flat）
- 不确定时，取行业基准的**中位数**，宁可保守

**capex_mature_pct — 备选参数（fallback）**
只有当 fcf_margin_mature_pct = null 时才生效。直接控制 CapEx/Rev 的衰减目标。
适用于 CapEx 驱动型公司且难以判断整体 FCF margin 的场景（如重资产周期早期）。
sbc_mature_pct 大多数情况设 null（SBC/Rev 一般稳定）。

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
