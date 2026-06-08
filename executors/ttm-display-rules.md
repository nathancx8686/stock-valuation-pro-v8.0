# TTM Display Rules — 三表时效性标准
# Version: v10.0
# Applies to: Step 0 (计算), Step 5 (IS), Step 6 (BS), Step 7 (CF), HTML Report
# Priority: MANDATORY — 违反任何规则视为数据错误

---

## 核心原则

**估值的基础是"现在"的盈利能力，不是上一个完整财年。**
差一年的 EPS 可以导致 PE 偏差 10-20%，直接影响目标价准确性。

---

## 三表展示规则

### 1. Income Statement (流量表 → TTM)

```
列结构:
  FY-9 | FY-8 | ... | FY-1 | FY0(Annual) | LTM | FY+1E | FY+2E | ...
                               ↑              ↑
                         最新完整财年    最近4季度加总
                         (数据库annual)  (数据库quarterly)
```

**规则:**
- 历史列 = `income_statement_annual.json` 中的完整财年，按 `date` 倒序取最近 10 年
- LTM 列 = `income_statement_quarterly.json` 最近 4 个季度加总
- LTM 列标题格式: `LTM (截至 YYYY-MM-DD)`，日期 = 最近一季的 `date`
- 所有流量科目 (Revenue, COGS, GP, OpEx, R&D, SGA, EBIT, NI, EPS, SBC) 均用 4Q 加总
- Shares (diluted) = 最新一个季度的 `weightedAverageShsOutDil` (不加总)
- Margins (GM%, OM%, NM%) = 用 LTM 分子/LTM Revenue 重新计算
- **当前 PE = Current Price / LTM GAAP EPS** (不用 FY0 EPS)

**禁止:**
- ✗ 用最新完整财年的 EPS 计算当前 PE
- ✗ LTM 列标题写 "FY20XX" (它不是一个财年)
- ✗ 省略 LTM 列只展示完整财年

### 2. Balance Sheet (时点表 → 最新季度快照)

```
列结构:
  FY-9 | FY-8 | ... | FY-1 | FY0(Annual) | Latest Q
                               ↑               ↑
                         最新完整财年     最新一季的时点快照
```

**规则:**
- 历史列 = `balance_sheet_annual.json` 中的完整财年
- Latest Q 列 = `balance_sheet_quarterly.json` 中第 1 条记录 (最新季度)
- Latest Q 列标题格式: `Q2'26 (截至 YYYY-MM-DD)`
- BS 是时点数据，不存在 TTM 概念 — 直接用最新季度的快照
- 关键科目: Total Assets, Total Liabilities, Equity, Cash, Debt, Shares
- Net Debt = Total Debt - Cash (用 Latest Q 数据)

**禁止:**
- ✗ 对 BS 科目做 4Q 加总 (没有意义)
- ✗ 用年报的 Cash/Debt 计算当前 Net Debt (可能差几十亿)

### 3. Cash Flow Statement (流量表 → TTM)

```
列结构:
  FY-9 | FY-8 | ... | FY-1 | FY0(Annual) | LTM
                               ↑              ↑
                         最新完整财年    最近4季度加总
```

**规则:**
- 历史列 = `cash_flow_annual.json` 中的完整财年
- LTM 列 = `cash_flow_quarterly.json` 最近 4 个季度加总
- 所有流量科目加总: OCF, CapEx, D&A, SBC, Buyback, Dividends, FCF
- FCF = OCF - |CapEx| (每季度分别取绝对值后加总)
- Strict FCF = FCF - SBC
- OCF/NI ratio = LTM OCF / LTM NI (两个都用 LTM)
- FCF Yield = LTM FCF / Current Market Cap (用最新股价 × Latest Q shares)

**禁止:**
- ✗ 用年报 FCF 计算 FCF Yield (与当前市值不匹配)
- ✗ 混用年报 OCF 和季报 NI 计算 OCF/NI

---

## TTM 计算方法 (Step 0 执行)

### 算法选择

```
情景判断:
  1. 查看 quarterly 数据中最近 4 条记录
  2. 确认这 4 条覆盖连续 12 个月 (无重叠、无缺失)
  3. 直接加总 = TTM

备用方法 (如果季报数据不完整):
  TTM = Latest Annual + 新季度 - 对应旧季度
  Example: TTM = FY2025 - Q1'25 - Q2'25 + Q1'26 + Q2'26
```

### 财年对齐规则

不同公司财年结束月不同，TTM 计算逻辑完全一样 — 永远是最近 4 个已发布季度之和:

```
AAPL (FY ends Sep):
  Today 2026-06 → Latest Q = Q2 FY2026 (Mar 2026)
  TTM = Q3'25(Jun) + Q4'25(Sep) + Q1'26(Dec) + Q2'26(Mar)

NVDA (FY ends Jan):
  Today 2026-06 → Latest Q = Q1 FY2027 (Apr 2026)
  TTM = Q2'26(Jul) + Q3'26(Oct) + Q4'26(Jan) + Q1'27(Apr)

MSFT (FY ends Jun):
  Today 2026-06 → Latest Q = Q3 FY2026 (Mar 2026)
  TTM = Q4'25(Jun) + Q1'26(Sep) + Q2'26(Dec) + Q3'26(Mar)

WMT (FY ends Jan):
  Today 2026-06 → Latest Q = Q1 FY2027 (Apr 2026)
  TTM = Q2'26(May) + Q3'26(Aug) + Q4'26(Nov) + Q1'27(Feb→Apr)
```

### 季度数据不足时的处理

```
如果只有 ≤3 个季度的新数据:
  → 仍然用最近 4 个已发布季度计算 TTM
  → 只是 TTM 与最新 Annual 的重叠更多
  → Example: 只有 Q1 FY2026 → TTM = Q2'25 + Q3'25 + Q4'25 + Q1'26
    (与 FY2025 共享 Q2+Q3+Q4，但 Q1 已更新)

如果季度数据缺失 (比如只有 Annual):
  → 明确标注 "LTM = FY20XX (无季度数据更新)"
  → 不伪造 TTM
```

---

## 估值影响链

```
LTM EPS → 当前 PE → PE 百分位定位 → PE 合理性 → 估值锚点
   ↓
如果用 FY2025 EPS $7.49 而非 LTM $8.29:
  PE = 300.23 / 7.49 = 40.1x (P90+, 看起来很贵)
  PE = 300.23 / 8.29 = 36.2x (P75-P80, 偏高但非极端)
  差异: 4 个 PE 点 → 对目标价影响 ~10%
```

---

## HANDOFF 数据要求

Step 0 输出的 HANDOFF 必须包含:

```json
{
  "ttm_period": "Q3 FY2025 (Jun 2025) → Q2 FY2026 (Mar 2026)",
  "ttm_end_date": "2026-03-28",
  "fiscal_year_end_month": 9,
  "latest_annual_fy": "FY2025",
  "latest_quarterly": "Q2 FY2026",
  "quarters_since_fy_end": 2,

  "is_ttm": {
    "revenue": 451400000000,
    "gross_profit": 216100000000,
    "operating_income": 147400000000,
    "net_income": 122600000000,
    "eps_diluted": 8.29,
    "sbc": 13500000000,
    "shares_diluted": 14770000000,
    "gm_pct": 47.9,
    "om_pct": 32.6,
    "nm_pct": 27.2
  },

  "cf_ttm": {
    "ocf": 140200000000,
    "capex": 11000000000,
    "fcf_standard": 129200000000,
    "fcf_strict": 115700000000,
    "sbc": 13500000000,
    "buyback": null,
    "dividends": null
  },

  "bs_latest_q": {
    "quarter": "Q2 FY2026",
    "date": "2026-03-28",
    "total_assets": null,
    "total_liabilities": null,
    "equity": null,
    "cash_and_investments": null,
    "total_debt": null,
    "net_debt": null,
    "shares_outstanding": 14770000000
  },

  "current_valuation": {
    "price": 300.23,
    "price_date": "2026-06-06",
    "ttm_gaap_pe": 36.2,
    "market_cap_B": null
  }
}
```

---

## HTML 报告表格标题规范

```html
<!-- Income Statement -->
<th>FY2016</th>...<th>FY2024</th><th>FY2025</th>
<th style="color:var(--yellow)">LTM 3/28/26</th>   <!-- 黄色高亮区分 -->
<th style="color:var(--accent)">FY2026E</th>...

<!-- Balance Sheet -->
<th>FY2016</th>...<th>FY2024</th><th>FY2025</th>
<th style="color:var(--yellow)">Q2'26 3/28</th>     <!-- 最新季度快照 -->

<!-- Cash Flow -->
<th>FY2016</th>...<th>FY2024</th><th>FY2025</th>
<th style="color:var(--yellow)">LTM 3/28/26</th>    <!-- 与IS一致 -->
```

---

## 自检清单 (每次生成报告前)

```
□ IS 最后一列是 LTM 而非最新完整财年?
□ LTM EPS 用于计算当前 PE?
□ LTM 标题包含截止日期?
□ BS 最后一列是最新季度快照?
□ BS 的 Cash/Debt/Equity 来自最新季度而非年报?
□ CF 最后一列是 LTM?
□ FCF Yield 用 LTM FCF / 当前 Market Cap?
□ HANDOFF 中传递的是 TTM 数据而非年报数据?
□ 所有 Margins 用 LTM 科目重新计算 (不复用年报 margin)?
□ 如果 LTM = 最新 Annual (无新季度), 已明确标注?
```
