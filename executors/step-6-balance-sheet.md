# Step 6: Balance Sheet Analysis (v10.0)
# Pipeline Position: Step 6 of 18
# Replaces: v8.0 step-6-balance-sheet.md

---

## EXECUTION CONTRACT

**MANDATORY: See `executors/ttm-display-rules.md` for display rules.**
BS 是时点表 — 最后一列 = 最新一季的快照 (NOT TTM)。列标题: `Q2'26 (截至 YYYY-MM-DD)`。
Net Debt / Cash / Equity / Shares 全部用最新季度数据，不用年报。

DATA INPUTS (HARD LIMIT — 3 FILES):
  1. cache/{TICKER}/balance_sheet_annual.json    → 10yr+ annual BS
  2. cache/{TICKER}/balance_sheet_quarterly.json  → latest quarter = snapshot (NOT TTM)
  3. cache/{TICKER}/key_metrics_annual.json       → ROIC/ROE/ROA pre-calculated

SPECIAL PERMISSION — FIELD EXTRACT FROM OTHER FILES:
  → income_statement_annual.json: ONLY [revenue, ebit, netIncome, interest_expense, weightedAverageSharesOutstanding] (latest FY + prior FY)
  → profile.json: ONLY [sector, industry] (for industry routing)
  All other fields in these files are INVISIBLE to this step.
  Reason: netIncome needed for DuPont decomposition, shares for Book Value Per Share.

FORBIDDEN:
  ✗ cash_flow.json             → Reserved for Step 7
  ✗ Any forecast/estimate data → Step 6 = historical only
  ✗ Prose paragraphs           → ALL output is tables or structured signal blocks

OUTPUT CONTRACT:
  → PRE-SCAN block (dynamic item selection)
  → TABLE 1: 10yr BS主表 (骨架12行 + 动态浮出项 max 8行)
  → TABLE 2: 流动性与偿债 (5yr + TTM)
  → TABLE 3: 资本效率 + 杜邦拆解 (5yr + TTM)
  → TABLE 4: 资本结构趋势 (5yr + TTM)
  → TABLE 5: 信号Dashboard (所有RED/YELLOW/GREEN汇总)
  → 诊断结论块 (exactly 3条)
  → HANDOFF_STEP6 JSON

---

## INDUSTRY ROUTING

读取 profile.json 的 sector/industry 字段，匹配下表确定行业类型。
如无法匹配 → 使用 "General" 行。

| 行业类型 | sector 关键词 | 焦点指标 | D/E系数 | ND/EBITDA系数 | 强制浮出(资产侧) | 强制浮出(负债侧) | 特殊红旗 |
|----------|--------------|----------|---------|---------------|------------------|------------------|----------|
| SaaS/Software | Technology + SaaS/Software/Cloud | Deferred Rev growth, ARR | ×1.5 | ×1.5 | Capitalized Software, Goodwill | Deferred Revenue, Convertible Debt | Deferred Revenue增速 < Revenue增速 |
| Semiconductor | Technology + Semiconductor | Inventory Days, GM trend | ×1.0 | ×1.0 | Inventory, PP&E | LT Debt, AP | 库存增速 > 1.5× Revenue增速 |
| Hardware/Device | Technology + Consumer Electronics/Hardware | Cash Return efficiency | ×1.2 | ×1.2 | Marketable Securities, PP&E | Commercial Paper, Term Debt | Retained Earnings转负(因回购=允许, 因亏损=🚨) |
| Consumer Staples | Consumer Defensive/Staples | Goodwill purity, Pricing power | ×1.0 | ×1.2 | Goodwill, Intangibles | Pension, LT Debt | Goodwill > 30% Total Assets |
| Financials/REIT | Financial Services/Real Estate | Book Value, NIM | ×3.0 | N/A | Loans/Receivables, AFS Securities | Deposits, Borrowings | Tangible BV连续2年下降 |
| Industrial | Industrials/Energy/Utilities | PP&E intensity, CapEx cycle | ×1.5 | ×1.5 | PP&E, Right-of-Use Assets | Lease Liabilities, LT Debt | PP&E/Assets下降 + Revenue也降 |
| General | (fallback) | Standard analysis | ×1.0 | ×1.0 | (按materiality scan) | (按materiality scan) | — |

**使用方法**：
- 信号阈值表中的 GREEN/YELLOW/RED 分界线 × 行业系数 = 该公司适用阈值
- 例：Semiconductor D/E RED阈值 = 1.5 × 1.0 = 1.5x；Financials D/E RED阈值 = 1.5 × 3.0 = 4.5x
- 行业系数仅调整 D/E 和 Net Debt/EBITDA 两个指标，其余指标通用

输出行业路由结果：
```
INDUSTRY_ROUTE: {行业类型}
  sector: {原始sector}
  D/E coefficient: ×{X}
  ND/EBITDA coefficient: ×{X}
  Focus: {焦点指标}
  Forced asset items: {X, Y}
  Forced liability items: {X, Y}
  Special red flag: {条件}
```

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating any output, confirm internally:
  LOCK-6-1: INDUSTRY_ROUTE 是否已输出？NO → 先执行行业路由
  LOCK-6-2: PRE-SCAN 动态项是否已选出？NO → 先执行 PRE-SCAN
  LOCK-6-3: 所有5张表是否为Markdown表格？NO → 停止，重新生成
  LOCK-6-4: 每个ratio是否附带信号颜色（✅/⚠️/🚨）？NO → 补充后再输出
  LOCK-6-5: 杜邦拆解是否完成3因子 + 驱动源标注？NO → 必须执行
  LOCK-6-6: 结论块是否恰好3条，每条含 数据→信号→估值传导？NO → 修正
  LOCK-6-7: 是否出现 "财务状况良好/稳健/健康" 类无数据散文？YES → 删除并替换

---

## ANTI-DRIFT RULES

RULE-1 DATA TRACEABILITY:
  每个表格数字必须可追溯到 JSON 字段。
  若字段名与表格项不完全对应，在首次使用时标注映射：
    例：Cash = cashAndCashEquivalents + shortTermInvestments
  不得使用 "approximately" / "roughly" / "estimated at"。

RULE-2 MISSING DATA PROTOCOL:
  字段为 null / 0 / 不存在 → 输出 "—" 并在备注列标注 "N/A: [field] absent"
  不得编造或推算缺失字段。
  如某 ratio 的分子或分母缺失 → 跳过该 ratio，标注 "CALC_BLOCKED: missing [field]"

RULE-3 CROSS-CHECK GATE:
  以下3个ratio必须同时自算 + 对比 key_metrics 预计算值：
    → ROIC: 偏差 > 200bps → 使用自算值，标注 "Override: self-calc [X]% vs cached [Y]%"
    → Current Ratio: 偏差 > 0.1x → flag 并注明
    → ROE: 偏差 > 300bps → 使用自算值
  无偏差时不需要标注。

---

## PRE-SCAN: 动态重点项识别

在画 TABLE 1 之前，执行以下扫描：

1. 读取 balance_sheet_annual.json TTM（或最新年度）的所有字段
2. 计算每个字段 value ÷ totalAssets × 100%
3. 计算每个字段 TTM value vs FY-3 value 的变化率
4. 按以下规则筛选浮出项：

```
浮出条件（满足任一即浮出）：
  A. SIZE:    占 Total Assets > 8%
  B. CHANGE:  |TTM vs FY-3| 变化 > 50% 且 绝对值 > $500M
  C. FORCED:  在 INDUSTRY_ROUTE 的强制浮出列表中
```

5. 资产侧取 top 4，负债/权益侧取 top 4，共 max 8 项
6. 若行业强制项占比 < 1% 且变化 < 20%，仍浮出但标注 "[Industry watch — immaterial]"

输出 PRE-SCAN 结果：
```
PRE-SCAN RESULTS:
  ASSET_SIDE:
    1. {fieldName} — {$XB} — {X}% of Assets — 浮出原因: [SIZE/CHANGE/FORCED]
    2. ...
    3. ...
    4. ...
  LIAB_SIDE:
    1. {fieldName} — {$XB} — {X}% of Assets — 浮出原因: [SIZE/CHANGE/FORCED]
    2. ...
    3. ...
    4. ...
```

---

## TABLE 1: 10yr Balance Sheet 主表

### 固定骨架（12行，所有公司必出）

| 项目 | FY-9 | FY-7 | FY-5 | FY-3 | FY-1 | TTM | %Assets(TTM) | 10yr CAGR |
|------|------|------|------|------|------|-----|-------------|-----------|
| Cash + ST Investments ($B) | | | | | | | __% | |
| Total Current Assets ($B) | | | | | | | __% | |
| Total Non-Current Assets ($B) | | | | | | | __% | |
| **Total Assets ($B)** | | | | | | | 100% | |
| Total Current Liabilities ($B) | | | | | | | __% | |
| Total Non-Current Liabilities ($B) | | | | | | | __% | |
| **Total Liabilities ($B)** | | | | | | | __% | |
| **Total Equity ($B)** | | | | | | | __% | |
| Retained Earnings ($B) | | | | | | | — | |
| Total Debt: ST + LT ($B) | | | | | | | — | |
| Net Debt / (Net Cash) ($B) | | | | | | | — | |
| Book Value Per Share ($) | | | | | | | — | |

### 动态浮出项（PRE-SCAN 输出的 max 8 行）

紧接骨架表之后，输出第二张表：

| 动态项 | FY-9 | FY-7 | FY-5 | FY-3 | FY-1 | TTM | %Assets | 浮出原因 | 信号 |
|--------|------|------|------|------|------|-----|---------|----------|------|
| {ASSET_1} ($B) | | | | | | | __% | [SIZE/CHANGE/FORCED] | ✅/⚠️/🚨 |
| {ASSET_2} ($B) | | | | | | | __% | | ✅/⚠️/🚨 |
| ... | | | | | | | | | |
| {LIAB_1} ($B) | | | | | | | __% | | ✅/⚠️/🚨 |
| {LIAB_2} ($B) | | | | | | | __% | | ✅/⚠️/🚨 |
| ... | | | | | | | | | |

### 动态项信号规则

| 浮出原因 | ✅ GREEN | ⚠️ YELLOW | 🚨 RED |
|----------|----------|-----------|--------|
| SIZE > 8% | 占比稳定(±2pp/3yr) | 占比扩大3-5pp/3yr | 占比扩大>5pp/3yr |
| CHANGE > 50% | 变化方向利好(现金↑/债务↓) | 方向中性 | 变化方向利空(现金↓/债务↑/商誉↑) |
| FORCED(库存) | DIO 下降或持平 | DIO 上升5-15天 | DIO 上升>15天 或 库存增速>1.5×Rev增速 |
| FORCED(商誉) | < 15% Assets | 15-30% Assets | > 30% Assets |
| FORCED(递延收入) | 增速 ≥ Revenue增速 | 增速正但 < Revenue增速 | 增速转负 |
| FORCED(PP&E) | 与Rev同向变化 | PP&E↑ + Rev平 | PP&E↑ + Rev↓ |

---

## TABLE 2: 流动性与偿债能力

### 计算规则

- **Current Ratio** = Current Assets ÷ Current Liabilities
  → < 1.0 = 强制🚨RED，无例外
- **Quick Ratio** = (Cash + ST Investments + Net Receivables) ÷ Current Liabilities
- **Cash Ratio** = (Cash + ST Investments) ÷ Current Liabilities
- **Net Debt** = Total Debt − Cash − ST Investments
  → 负值 = 净现金，标注 "Net Cash: $[X]B" ✅GREEN
- **Net Debt / EBITDA** = Net Debt ÷ (EBIT + D&A)
  → D&A 从 BS 折旧字段提取。如不可用，使用 key_metrics 中的 enterpriseValue 反推
  → Net Debt < 0 → 标注 "Net Cash — ratio N/A" ✅GREEN
- **Interest Coverage** = EBIT(TTM) ÷ Interest Expense(TTM)
  → Interest Expense = 0 或 null → "No interest burden" ✅GREEN
- **D/E Ratio** = Total Liabilities ÷ Total Equity
  → Total Equity < 0 → "Negative Equity — ratio distorted, see TABLE 4"
  → **阈值 × 行业系数**
- **LT Debt % of Total Debt** = Long-term Debt ÷ Total Debt × 100%

### 信号阈值（基础值，实际阈值 = 基础值 × 行业系数）

| Metric | ✅ GREEN | ⚠️ YELLOW | 🚨 RED |
|--------|----------|-----------|--------|
| Current Ratio | > 1.5 | 1.0 – 1.5 | < 1.0 (🚨RED，但见注*) |

*Current Ratio < 1.0 注释规则：
  → 如果 Cash + ST Investments > $20B 且 公司有投资级信用评级(AA-/A+以上)
  → 仍触发🚨RED，但附注 "CR<1.0 mitigated by $[X]B liquid reserves and [rating] credit rating"
  → 信号保持🚨但 TABLE 5 整体评级时可降权此项（不计入最终RED count的"严重"类）
| Quick Ratio | > 1.0 | 0.7 – 1.0 | < 0.7 |
| Cash Ratio | > 0.5 | 0.2 – 0.5 | < 0.2 |
| Net Debt/EBITDA | < 1.5x 或 净现金 | 1.5x – 3.0x | > 3.0x |
| Interest Coverage | > 8x | 3x – 8x | < 3x |
| D/E Ratio | < 0.5x | 0.5x – 1.5x | > 1.5x |
| LT Debt % | > 70% | 50% – 70% | < 50% (再融资风险) |

注：D/E 和 Net Debt/EBITDA 的 YELLOW/RED 分界线 × INDUSTRY_ROUTE 系数。
例如 Financials: D/E RED = 1.5 × 3.0 = 4.5x。表格中标注 "[Adj: ×{X}]"。

### OUTPUT TABLE 2

| Metric | FY-4 | FY-3 | FY-2 | FY-1 | TTM | 信号 | vs 阈值 |
|--------|------|------|------|------|-----|------|---------|
| Current Assets ($B) | | | | | | — | |
| Current Liabilities ($B) | | | | | | — | |
| Current Ratio | | | | | | ✅/⚠️/🚨 | Threshold: 1.5 |
| Quick Ratio | | | | | | ✅/⚠️/🚨 | Threshold: 1.0 |
| Cash Ratio | | | | | | ✅/⚠️/🚨 | Threshold: 0.5 |
| Total Debt ($B) | | | | | | — | |
| Net Debt ($B) | | | | | | ✅/⚠️/🚨 | <0 = Net Cash ✅ |
| Net Debt / EBITDA | | | | | | ✅/⚠️/🚨 | Threshold: 1.5x [Adj: ×{X}] |
| Interest Coverage | | | | | | ✅/⚠️/🚨 | Threshold: 8x |
| D/E Ratio | | | | | | ✅/⚠️/🚨 | Threshold: 0.5x [Adj: ×{X}] |
| LT Debt % of Total | | | | | | ✅/⚠️/🚨 | Threshold: >70% |

---

## TABLE 3: 资本效率 + 杜邦拆解

### 计算规则

- **ROIC** = NOPAT ÷ Invested Capital
  - NOPAT = EBIT × (1 − Effective Tax Rate)
  - Invested Capital = Total Equity + Total Debt − Cash − ST Investments
  - 交叉验证 key_metrics.roic（CROSS-CHECK GATE RULE-3）

- **ROE** = Net Income(TTM) ÷ Avg Total Equity
  - Equity < 0 → "Distorted — negative equity base"
  - 交叉验证 key_metrics.roe

- **ROA** = Net Income(TTM) ÷ Avg Total Assets

- **Asset Turnover** = Revenue(TTM) ÷ Avg Total Assets

- **杜邦三因子拆解（TTM，必须执行）**
  - 净利润率 = Net Income ÷ Revenue
  - 资产周转率 = Revenue ÷ Avg Total Assets
  - 权益乘数 = Avg Total Assets ÷ Avg Total Equity
  - 验证：三者之积 = ROE（偏差 < 50bps 视为通过）
  - 驱动源判定：
    - 净利润率占 ROE 贡献最大 → `[PROFITABILITY-DRIVEN]` ✅
    - 资产周转率占最大 → `[EFFICIENCY-DRIVEN]` ✅
    - 权益乘数占最大 → `[LEVERAGE-DRIVEN — QUALITY CONCERN]` ⚠️
    - 权益乘数 > 5x → `[HIGH LEVERAGE DISTORTION — ROE MISLEADING]` 🚨

- **ROIC vs WACC**
  - WACC 默认 = 10yr UST yield + 5%（从 cache/_macro/ 读取，如不可用则用 4.3% + 5% = 9.3%）
  - Step 12.5 执行后回溯修正
  - ROIC > WACC → "Creating shareholder value" ✅
  - ROIC < WACC → "Destroying shareholder value" 🚨

### 信号阈值

| Metric | ✅ GREEN | ⚠️ YELLOW | 🚨 RED |
|--------|----------|-----------|--------|
| ROIC | > 15% 且 > WACC+300bps | WACC 至 WACC+300bps | < WACC |
| ROA | > 10% | 5% – 10% | < 5% |
| ROE (非杠杆驱动) | > 20% | 10% – 20% | < 10% |
| Asset Turnover 趋势 | 同比上升 | 持平 ±5% | 连续2年下降 |

### OUTPUT TABLE 3

| Metric | FY-4 | FY-3 | FY-2 | FY-1 | TTM | 信号 | 备注 |
|--------|------|------|------|------|-----|------|------|
| ROIC (%) | | | | | | ✅/⚠️/🚨 | vs WACC: {X}% |
| ROE (%) | | | | | | ✅/⚠️/🚨 | Driver: [P/E/L/D] |
| ROA (%) | | | | | | ✅/⚠️/🚨 | |
| Asset Turnover (x) | | | | | | ✅/⚠️/🚨 | |
| **杜邦拆解 (TTM)** | | | | | | | |
| → 净利润率 (%) | — | — | — | — | {X} | — | |
| → 资产周转率 (x) | — | — | — | — | {X} | — | |
| → 权益乘数 (x) | — | — | — | — | {X} | ⚠️ if >3x, 🚨 if >5x | |
| → ROE 验证 (%) | — | — | — | — | {X} | — | = 上三项之积 |
| Invested Capital ($B) | | | | | | — | |
| NOPAT ($B) | | | | | | — | |

---

## TABLE 4: 资本结构趋势

### 计算规则

- **Equity YoY Change** = (期末 − 期初) ÷ 期初 × 100%

- **Retained Earnings 监控**
  → 任何一年 < 0 → 强制红旗，格式：
  `🚨 RETAINED EARNINGS NEGATIVE: $[X]B in FY[YEAR]`
  `原因: [A]累计亏损 / [B]大额回购超过历史留存 / [C]大额减值`
  → 行业路由 Hardware/Device 且原因=[B] → 降级为 ⚠️YELLOW（回购导致的负RE是常见策略）

- **Working Capital** = Current Assets − Current Liabilities
  → 营运资本趋势 × Revenue趋势交叉分析：
  - WC↑ + Rev↑（同比例）= 正常扩张 ✅
  - WC↑ + Rev→/↓ = 资金效率恶化 🚨
  - WC↓ + Rev↑ = 经营杠杆显现 ✅（最优）
  - WC↓ + Rev↓ = 收缩周期 ⚠️

- **LT Debt Trend**
  → 连续3年下降 = 主动去杠杆 ✅
  → 连续3年上升 = 杠杆扩张，结合 ROIC 判断：ROIC > WACC → ⚠️可接受；ROIC < WACC → 🚨

- **Liabilities / Assets %**
  → > 70% → 🚨RED（行业系数调整后）

### OUTPUT TABLE 4

| Metric | FY-4 | FY-3 | FY-2 | FY-1 | TTM | 信号 | 交叉判断 |
|--------|------|------|------|------|-----|------|----------|
| Total Equity ($B) | | | | | | — | YoY: {X}% |
| Retained Earnings ($B) | | | | | | ✅/🚨 | 转负→红旗+原因 |
| Working Capital ($B) | | | | | | ✅/⚠️/🚨 | WC趋势 × Rev趋势 |
| Long-term Debt ($B) | | | | | | ✅/⚠️/🚨 | 去杠杆/加杠杆 |
| Total Liabilities ($B) | | | | | | — | |
| Liabilities / Assets (%) | | | | | | ✅/⚠️/🚨 | Threshold: <70% |
| PP&E Net ($B) | | | | | | — | 资产密集度 |
| PP&E / Total Assets (%) | | | | | | — | 轻/重资产 |

---

## TABLE 5: BS 综合信号 Dashboard

汇总 TABLE 1-4 所有触发的信号，每行一个指标：

| 分析维度 | 核心指标 | TTM值 | 信号 | 核心结论（必须量化，禁止散文） |
|----------|----------|-------|------|-------------------------------|
| **资产质量** | 动态项#1 (最大占比) | $[X]B / [X]% | ✅/⚠️/🚨 | [具体数据 + 趋势 + 影响] |
| **资产质量** | 动态项#2 (最大变化) | $[X]B / Δ[X]% | ✅/⚠️/🚨 | [具体数据 + 趋势 + 影响] |
| **流动性** | Current Ratio | [X]x | ✅/⚠️/🚨 | [X]x vs 阈值1.5x, [高于/低于][X]% |
| **流动性** | Net Debt/EBITDA | [X]x | ✅/⚠️/🚨 | Net Debt $[X]B, EBITDA覆盖[X]倍 |
| **流动性** | Interest Coverage | [X]x | ✅/⚠️/🚨 | EBIT $[X]B ÷ IntExp $[X]B = [X]x |
| **资本效率** | ROIC vs WACC | [X]% vs [Y]% | ✅/⚠️/🚨 | [创造/摧毁]价值, spread [+/-X]bps |
| **资本效率** | ROE 驱动源 | [X]% | ✅/⚠️/🚨 | [P/E/L]-driven, 权益乘数[X]x |
| **资本结构** | Retained Earnings | $[X]B | ✅/🚨 | [正常积累/转负: 原因] |
| **资本结构** | Working Capital趋势 | $[X]B | ✅/⚠️/🚨 | WC [↑/↓] + Rev [↑/↓] = [效率判定] |
| **行业特殊** | {INDUSTRY_ROUTE特殊红旗指标} | [value] | ✅/⚠️/🚨 | {行业特殊红旗判定结果} |
| **整体评级** | BS综合健康度 | — | ✅/⚠️/🚨 | 🚨×[N] + ⚠️×[N] + ✅×[N] |

---

## BS 诊断结论块

### 规则：
- 恰好 3 条结论，不多不少
- 每条必须包含：[1]具体数据点 [2]3年趋势方向 [3]对估值的量化传导
- 3 条中至少 1 条为风险/🚨RED方向（如全部为GREEN，选最接近YELLOW的指标分析下行风险）
- 禁止："财务状况稳健"、"杠杆处于可控范围"等无量化散文

### 强制格式：

```
## BS诊断结论

**结论1 — {维度} — {风险/优势}**
- 数据：{指标} = {TTM值}，FY{N}→TTM 呈{趋势}（{起点} → {终点}，CAGR {X}%）
- 信号：{✅/⚠️/🚨} — 触发原因：{TTM值} vs 阈值{X}
- 估值传导：{量化影响}
  例："Net Debt $76B / EBITDA 0.48x，若利率+100bps，年利息增$760M，EPS影响-$0.05"
  例："ROIC 28% vs WACC 9.3%，spread +1870bps，支持PE估值P60+分位"

**结论2 — {维度} — {风险/优势}**
- 数据：{...}
- 信号：{...}
- 估值传导：{...}

**结论3 — {维度} — {风险/优势}**
- 数据：{...}
- 信号：{...}
- 估值传导：{...}
```

---

## COMPLETION GATE

```
[STEP 6 COMPLETE — BALANCE SHEET ANALYSIS]

Industry Route: {行业类型} (D/E coeff: ×{X}, ND/EBITDA coeff: ×{X})
Dynamic items surfaced: {N} items ({list})
Tables output: TABLE 1 ✅ | TABLE 2 ✅ | TABLE 3 ✅ | TABLE 4 ✅ | TABLE 5 ✅
Diagnostic conclusions: 3/3 ✅
Red flags: {N} items
Yellow flags: {N} items
Cross-check gate: ROIC {pass/override} | CR {pass/flag} | ROE {pass/override}
```

HANDOFF_STEP6:
```json
{
  "ticker": "{TICKER}",
  "industry_route": "{行业类型}",
  "bs_health_overall": "GREEN/YELLOW/RED",
  "red_flag_count": 0,
  "yellow_flag_count": 0,
  "dynamic_items_surfaced": ["item1", "item2"],
  "net_debt_ebitda": 0.0,
  "current_ratio_ttm": 0.0,
  "interest_coverage_ttm": 0.0,
  "roic_ttm": 0.0,
  "wacc_used": 0.0,
  "roic_vs_wacc_bps": 0,
  "roe_driver": "PROFITABILITY/EFFICIENCY/LEVERAGE/DISTORTED",
  "dupont_equity_multiplier": 0.0,
  "retained_earnings_flag": "POSITIVE/NEGATIVE",
  "re_negative_reason": "N/A/BUYBACK/LOSS/IMPAIRMENT",
  "working_capital_trend": "EXPANDING/CONTRACTING",
  "wc_revenue_cross": "NORMAL/OPTIMAL/DETERIORATING/CONTRACTION",
  "goodwill_pct_assets": 0.0,
  "tbv": 0.0,
  "industry_special_flag": "TRIGGERED/CLEAR",
  "industry_special_detail": "",
  "key_risk": "{单句最大风险}",
  "key_strength": "{单句最大优势}"
}
```

→ HANDOFF_STEP6 传递至 Step 7 (Cash Flow) 和 Step 8 (Cross-Check)
