---
name: stock-valuation-pro-v8.0
description: 完整的股票估值分析框架。输入股票代码（如AAPL），输出：定性分析（护城河、优缺点）→ 三表财务解读 → 非线性数据预测 → 多模型估值 → 目标价 + 估值通道可视化。支持智能数据缓存、时效性判断、多源新闻整合、1σ/2σ估值通道等核心功能。
---

# Stock Valuation Pro v8.0

## 📌 Skill 概述

**功能**：完整的股票基本面分析和估值系统

**输入**：股票代码（如 `AAPL`）

**输出**：
- 定性分析报告（公司定义、护城河、优缺点）
- 财务三表解读 + 财务结论（5-10年历史 + 趋势分析）
- 完整财务预测表（历史3年 + 预测5年，含Revenue、Gross Margin%、Net Margin%、FCF等）
- 多模型估值目标价（PE、FCF、EV/EBITDA 等）
- 估值通道可视化（1σ/2σ 历史百分位）
- 牛熊情景分析 + 总回报预期

---

## 🎯 使用场景

- ✅ **日常快速分析**：每周分析2-3只新股票
- ✅ **深度研究**：完整的18步基本面分析
- ✅ **投资决策**：目标价 + 风险评估 + 建仓计划
- ✅ **跟踪监测**：定期更新预测，对比当前价格

---

## 💰 成本管控

### API 调用成本（仅首次分析）

```
【首次分析一只股票】
📊 财务数据拉取
  ├─ getIncomeStatement (15年年度)         $0.04
  ├─ getBalanceSheet (15年年度)             $0.04
  ├─ getCashFlowStatement (15年年度)        $0.04
  ├─ getAnalystEstimates (10年)             $0.04
  ├─ getFinancialMetrics (15年)             $0.02
  ├─ getStockPriceSnapshot                  $0.01
  └─ 历史K线数据 getStockPrices (20年)      $0.01
                                        ≈ $0.20/只

【后续分析同一只股票】
✅ 零成本（使用本地缓存）

【成本报价机制】
每次API调用前，系统会列明：
  📋 数据调用计划
  ├─ getIncomeStatement AAPL → $0.04
  ├─ getBalanceSheet AAPL → $0.04
  └─ ... 合计 $0.20

  请确认: OK / 修改 / 取消
```

---

## 🔄 工作流程（18步）

### 【第0阶段】数据拉取 (并行)

```
Step 0a: 拉取财务数据（IS, BS, CF）+ 股价 + Beta
Step 0b: 拉取分析师共识（FY+1/2E）
Step 0c: 拉取管理层指引 + 最近新闻 + 一次性项目信息
        ↓
    【成本确认】$0.20左右（可选付费）
        ↓
    【本地缓存】数据存入 cache/ 目录
        ↓
    ✅ 所有数据已拉取确认表
```

### 【第1阶段】定性分析

```
Step 1: 公司类型申报 + 一句话定义
Step 2: 业务结构分层
Step 3: 护城河评分（5维度, Logic Gate强制推理）
Step 4: 优缺点分析（3-Part Chain: Evidence→Peer→Transmission）
        ↓
    ✅ 定性分析完整性检查
```

### 【第2阶段】三表财务解读

```
Step 5: Income Statement 解读 → 当前PE、毛利率趋势
Step 5.5: 调整净利润 & GAAP/Non-GAAP PE换算比例推导 ⭐
Step 6: Balance Sheet 解读 → 资产质量、杠杆、净现金
Step 7: Cash Flow 解读 → FCF质量、CapEx强度
Step 8: 三表交叉验证 + 财务结论
        ↓
    ✅ 三表逻辑自洽检查
```

### 【第3阶段】数据预测（非线性）

```
Step 9: 营收预测（管理层指引 + 行业增速 + 共识）
Step 10: 盈利能力预测（毛利率、净利率、税率等）
Step 11: FCF预测（CapEx、SBC、工作资本变化）
Step 12: 汇总预测表（历史3年 + 预测5年）
Step 12b: 股本预测表（SBC稀释 + 回购减少）⭐
Step 12.5: WACC计算（Beta、Rf、ERP、WACC）⭐
        ↓
    ✅ 预测数据完整性检查
```

### 【第4阶段】估值模型（重头戏）🔥

```
Step 13前置: 模型决策树（根据公司类型推荐2-3个模型）⭐
Step 13: 多模型估值执行
  ├─ 模型1（权重X%）：参数推导 → 逐年目标价
  ├─ 模型2（权重Y%）：参数推导 → 逐年目标价
  └─ 模型3（权重Z%）：参数推导 → 逐年目标价
Step 14: 多模型对比 + 加权目标价
Step 15: 五锚点验证（历史百分位/PEG/同行/DCF/市值）
        ↓
    ✅ 至少2个模型给出明确目标价 + 五锚点全部PASS
```

### 【第5阶段】风险和情景

```
Step 16: 估值通道可视化（1σ/2σ 历史PE百分位）⭐
Step 17: 牛熊情景概率 + 情景股价
Step 18: 最终推荐 + 风险提示 + 年化总回报预期
        ↓
    ✅ 完整分析报告已生成
```

---

## 📋 输出表格格式规范（必须遵守）

### Step 5-8：三表财务解读（5-10年历史）

#### Income Statement 完整表格（最少10项指标）
```
| 财年 | Revenue($M) | YoY% | COGS | Gross Profit | Gross Margin% | R&D | S&M | G&A | OpEx% | Operating Income | Operating Margin% | Net Income | Net Margin% | EPS | 5Yr Trend |
|------|------------|------|------|-------------|----------------|-----|-----|-----|--------|----------------|-----------------|------------|-----------|-----|-----------|
| FY-5 | [数据] | [%] | [数据] | [数据] | [%] | [数据] | [数据] | [数据] | [%] | [数据] | [%] | [数据] | [%] | [$] | ↑/→/↓ |
| FY-4 | [数据] | [%] | [数据] | [数据] | [%] | [数据] | [数据] | [数据] | [%] | [数据] | [%] | [数据] | [%] | [$] | ↑/→/↓ |
...
| FY0 | [数据] | [%] | [数据] | [数据] | [%] | [数据] | [数据] | [数据] | [%] | [数据] | [%] | [数据] | [%] | [$] | ↑/→/↓ |
```

**必填项**：
- ✓ Revenue + YoY% 趋势箭头
- ✓ Gross Margin% + 趋势分析（毛利率是否在提升/下降）
- ✓ Operating Expenses分解（R&D%、S&M%、G&A%）
- ✓ Operating Margin% + 趋势
- ✓ Net Income + Net Margin% + 趋势
- ✓ 5Yr Trend 箭头（↑上升 / →稳定 / ↓下降）

**格式说明**：
- 一行一个财年，最少5-10年历史
- 每个百分比项都要标注%符号
- 趋势箭头要明确（↑↓→不能含糊）
- 底部加"关键观察"文字总结（2-3行）

#### Balance Sheet 完整表格（最少12项资产+负债+权益）
```
| 项目 | FY-4 | FY-3 | FY-2 | FY-1 | FY0 | 5Yr Trend | 占比% | 评估 |
|------|------|------|------|------|-----|-----------|-------|------|
| **Current Assets** | | | | | | | | |
| Cash & Equivalents | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%Equity] | 充足/不足 |
| Accounts Receivable | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%Revenue] | 收款趋势 |
| Inventory | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%COGS] | 库存状况 |
| **Non-Current Assets** | | | | | | | | |
| PPE (net) | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%Assets] | 资本强度 |
| Goodwill & Intangibles | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%Equity] | M&A风险 |
| **Current Liabilities** | | | | | | | | |
| Accounts Payable | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%COGS] | 支付期趋势 |
| Short-term Debt | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%Debt] | 到期压力 |
| **Long-term Debt** | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%Debt] | 融资成本 |
| **Total Equity** | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | 100% | 股东权益 |
```

**必填项**：
- ✓ 现金 / 应收账款 / 存货（流动资产）
- ✓ PPE / Goodwill & Intangibles（非流动资产）
- ✓ 应付账款 / 短期债务（流动负债）
- ✓ 长期债务 / 总权益（长期负债和权益）
- ✓ 占比列（相对资产、收入、权益的百分比）
- ✓ 5年趋势箭头和质性评估

#### Cash Flow Statement 完整表格（最少10项）
```
| 项目 | FY-4 | FY-3 | FY-2 | FY-1 | FY0(TTM) | 5Yr Trend | % of Revenue | 评估 |
|------|------|------|------|------|---------|-----------|-------------|------|
| **Operating Activities** | | | | | | | | |
| Net Income | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 盈利质量 |
| Add: Depreciation & Amortization | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 资产老化程度 |
| Add: Stock-Based Compensation | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 稀释程度 |
| Changes in Working Capital | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 现金占用 |
| **Operating Cash Flow** | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 现金生成 |
| **Investing Activities** | | | | | | | | |
| Capital Expenditures | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 资本投入强度 |
| **Financing Activities** | | | | | | | | |
| Dividends Paid | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 分红政策 |
| Share Repurchases | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 回购强度 |
| Debt Issuance/(Repayment) | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | 融资/债务 |
| **Free Cash Flow** (OCF - CapEx - SBC) | [数据] | [数据] | [数据] | [数据] | [数据] | ↑/→/↓ | [%] | FCF质量 |
| **FCF / Net Income Ratio** | [%] | [%] | [%] | [%] | [%] | ↑/→/↓ | — | 现金转换质量 |
```

**必填项**：
- ✓ 三大活动（Operating / Investing / Financing）
- ✓ OCF拆解（NI + D&A + SBC + WC变化）
- ✓ CapEx 和 SBC 单独列出
- ✓ **严格FCF = OCF - CapEx - SBC**（非常关键！）
- ✓ FCF/NI Ratio（现金质量指标）
- ✓ 每项占营收百分比

---

### Step 11-12：财务预测表（历史数据 | 预测数据对比）

#### 格式：左侧历史、右侧预测，清晰分割

```
| 财年 | Revenue($M) | YoY% | Gross Margin% | OpEx Rate | GAAP Net Margin% | GAAP EPS | FCF($M) | FCF Margin% | Note |
|------|------------|------|---------------|-----------|-------------------|----------|---------|------------|------|
| **【历史数据】** | | | | | | | | | |
| FY-4 | [数据] | [%] | [%] | [%] | [%] | [$] | [数据] | [%] | 实际值 |
| FY-3 | [数据] | [%] | [%] | [%] | [%] | [$] | [数据] | [%] | 实际值 |
| FY-2 | [数据] | [%] | [%] | [%] | [%] | [$] | [数据] | [%] | 实际值 |
| **【预测数据】** | | | | | | | | | |
| FY+1E | [数据] | [%] | [%] | [%] | [%] | [$] | [数据] | [%] | 共识/指引 |
| FY+2E | [数据] | [%] | [%] | [%] | [%] | [$] | [数据] | [%] | 共识/推导 |
| FY+3E | [数据] | [%] | [%] | [%] | [%] | [$] | [数据] | [%] | 推导/⚠️ |
| FY+4E | [数据] | [%] | [%] | [%] | [%] | [$] | [数据] | [%] | 推导/⚠️ |
| FY+5E | [数据] | [%] | [%] | [%] | [%] | [$] | [数据] | [%] | 推导/⚠️ |
```

**必填列**：
- ✓ Revenue + YoY% 增速
- ✓ **Gross Margin%** （不能缺！）
- ✓ OpEx Rate（R&D% + S&M% 分解）
- ✓ **GAAP Net Margin%** （不能缺！）
- ✓ GAAP EPS（实际每股收益）
- ✓ **FCF($M)** （= OCF - CapEx - SBC，严格定义！）
- ✓ FCF Margin%（FCF / Revenue）
- ✓ Note 列（来源标注：共识/指引/推导/⚠️标记预测不确定性）

**格式要点**：
- 用"【历史数据】"和"【预测数据】"两个粗体标签分割
- 百分比对齐，美元符号对齐
- 预测部分FY+3E起加⚠️标记（表示高不确定性）
- 缩进和对齐要整洁（可用等宽字体确保对齐）

---

## 🚀 快速开始

### 基础用法

```
@stock-valuation-pro-v8.0

分析AAPL的估值
```

或者

```
@stock-valuation-pro-v8.0

我想分析Apple Inc (AAPL)，给我完整的基本面估值分析
```

### 进阶选项

```
@stock-valuation-pro-v8.0

分析NVDA
- 快速模式：只做定性 + 主模型（Step 1-4 + Step 13）
- 完整模式：走完全18步
- 更新模式：用本地缓存数据，只更新最新股价和新闻
```

---

## 📊 输出示例

分析完成后，你会得到：

```
【AAPL 股票估值分析 - 2026年6月】

1️⃣ 定性概览
   公司类型：标准盈利科技企业
   护城河评分：8.5/10（品牌+网络效应+成本优势）

2️⃣ 财务健康评分：9/10
   └─ FCF质量优秀，无财务风险

3️⃣ 5年预测概览
   └─ FY+5E 营收预测：$410B (+6% CAGR)
   └─ FY+5E 调整EPS：$7.20

4️⃣ 估值结果
   🎯 目标价（加权）：$245（基准情景）
   ├─ PE模型：$240（权重40%）
   ├─ FCF模型：$248（权重40%）
   └─ EV/Revenue：$250（权重20%）

5️⃣ 估值通道 📊
   [图表] 当前股价 ($230) 在历史P33百分位
   │ +2σ PE ($280)
   │
   │ +1σ PE ($260)
   │  │
   │  ├─ 当前股价 ($230) ← 你在这里
   │  │
   │ -1σ PE ($210)
   │ -2σ PE ($180)

6️⃣ 情景分析
   🐂 牛市（25%）：$280，+22% 年化回报
   📊 基准（50%）：$245，+7% 年化回报
   🐻 熊市（25%）：$200，-13% 年化回报
   └─ 加权预期年化回报：+5.8% + 股息0.4% = +6.2%

7️⃣ 风险因素
   ⚠️ 宏观经济衰退风险
   ⚠️ 中国市场增速放缓
   ✅ 优势：现金储备充足，可支撑回购
```

---

## ⚙️ 配置文件

### `config.json`（用户定制）

```json
{
  "cache_list": ["AAPL", "MSFT", "NVDA", "TSLA"],
  "cache_max_age_days": 7,
  "news_lookback_days": 30,
  "default_forecast_years": 5,
  "default_scenarios": ["bull", "base", "bear"],
  "model_weights": {
    "PE": 0.4,
    "FCF": 0.4,
    "EV_EBITDA": 0.2
  }
}
```

---

## 🔧 技术细节

### 文件结构

```
stock-valuation-pro-v8.0/
├── SKILL.md                              [本文件]
├── config.json                           [用户配置]
│
├── executors/                            [分析执行指南]
│   ├── step-0-data-prep.md              [数据拉取+TTM手动计算]
│   ├── steps-1-4-pipeline-orchestrator.md [Pipeline调度主控 v9.0]
│   ├── step-1-2-micro-skill-A.md        [Step 1+2: 公司定义+营收结构]
│   ├── step-3-micro-skill-B.md          [Step 3: 护城河5维度+Logic Gate]
│   ├── step-4-micro-skill-C.md          [Step 4: Pros/Cons 3-Part Chain]
│   ├── step-5-income-statement.md       [利润表+PE推导+百分位通道]
│   ├── step-6-balance-sheet.md          [资产负债表+比率]
│   ├── step-7-cash-flow.md              [现金流+严格FCF]
│   ├── step-8-cross-check.md            [三表交叉验证+健康评分]
│   ├── step-9-12b-forecast.md           [5年预测+置信度标注]
│   ├── step-12-5-wacc.md                [WACC计算]
│   ├── step-13-前置-company-type.md      [公司类型+估值方法选择]
│   ├── step-13-16-valuation.md          [多模型估值+五锚点验证]
│   ├── step-17-18-scenarios.md          [情景分析+最终推荐]
│   └── pe-valuation-framework.md        [PE估值权威参考 — 跨步骤]
│
├── scripts/
│   ├── calculator.py                    [核心计算模块]
│   ├── fetch_financial_data.py          [FMP本地缓存读取]
│   ├── import_fmp_package.py            [FMP数据包导入工具]
│   ├── news_scraper.py                  [新闻搜索+时效性判断]
│   ├── generate_report.py              [HTML报告生成（中文）]
│   ├── generate_valuation_chart.py      [可视化图表]
│   ├── validate_analysis.py            [分析报告验证器 v9.0]
│   └── main.py                          [主程序入口]
│
├── cache/                               [本地数据缓存]
│   ├── {TICKER}/                        [每只股票独立目录]
│   │   ├── _index.json                  [文件索引]
│   │   ├── income_statement_annual.json
│   │   ├── balance_sheet_annual.json
│   │   ├── cash_flow_annual.json
│   │   ├── key_metrics_annual.json
│   │   ├── analyst_estimates.json
│   │   ├── ...                          [FMP Premium完整数据]
│   │   ├── {TICKER}_full_analysis_step0-18.md   [分析报告]
│   │   └── {TICKER}_full_analysis.html          [HTML报告]
│   └── moat_benchmark.json              [护城河评分基准锚]
│
└── assets/
    └── valuation_chart_template.html
```

### 核心模块

- **`fetch_financial_data.py`**：读取本地FMP Premium缓存（30年数据），MCP API仅作fallback
- **`import_fmp_package.py`**：将FMP数据包批量导入到 `cache/{TICKER}/`
- **`generate_report.py`**：生成自包含HTML报告（暗色主题，中文标签+英文金融术语）
- **`validate_analysis.py`**：**分析验证器** — 扫描markdown报告，检查27项规则（PE框架+Pipeline+通用规则），输出评分
- **`calculator.py`**：所有财务计算（PE、FCF、EPS、WACC等）
- **`news_scraper.py`**：新闻搜索、时效性判断、内容过滤

### Steps 1-4 Micro-Skill Pipeline（v9.0 新增）

v8.0的单文件 `step-1-4-qualitative.md` 已拆分为3个串行Micro-Skill，解决Token过载导致的格式降级问题：
- **Micro-A** (Step 1+2): 3个数据文件 → 公司定义 + 营收结构表 → HANDOFF_JSON
- **Micro-B** (Step 3): 2个数据文件 + HANDOFF_JSON → 5维度护城河 + Logic Gate → HANDOFF_JSON_B
- **Micro-C** (Step 4): 2个数据文件 + 两个HANDOFF → 3 Pros + 3 Cons (3-Part Chain) → PIPELINE_SUMMARY

关键机制：
- **TOKEN-LEVEL FORMAT LOCK**: 每个Micro-Skill输出前自检格式合规性
- **Logic Gate**: 护城河每个维度强制4步推理（数据→为何非2→为何非0→结论）
- **3-Part Chain**: 每个Pro/Con必须包含 Evidence → Peer Comparison → Financial Transmission
- **HANDOFF_JSON**: 结构化上下文在Micro之间传递，防止信息丢失

### PE估值框架（v9.0 新增）

`executors/pe-valuation-framework.md` 是跨步骤的PE估值权威参考，被以下step引用：
- Step 5c → SECTION 1-3（历史PE百分位、GAAP/Non-GAAP换算比率、当前公允价值）
- Step 9-12b → SECTION 4（EPS预测置信度、双系统并行）
- Step 13a → SECTION 5-6（逐年动态PE、五锚点验证）
- Step 15 → SECTION 6（五锚点替代旧sanity check）
- Step 17 → SECTION 5（情景PE推导）

**验证器使用**：分析完成后运行 `python scripts/validate_analysis.py cache/{TICKER}/{TICKER}_full_analysis_step0-18.md`，检查所有必需元素是否存在。

---

## 📝 使用建议

### 首次使用

1. 配置 `config.json`，添加你关注的股票清单
2. 第一次分析 AAPL：系统会拉取完整数据（$0.20）+ 本地缓存
3. 后续分析 AAPL：零成本，秒级加载

### 日常分析

```
每周分析2-3只新股票：
  Day 1: 分析股票A（首次，$0.20）→ 分析股票B（首次，$0.20）
  Day 2-7: 分析股票A/B 的跟踪更新（$0，用本地数据）

周成本：约 $0.40-0.60（取决于新股票数量）
```

### 数据更新策略

```
【自动更新规则】
- 股价：每次分析自动获取最新收盘价
- 新闻：每次分析自动搜索最近30天新闻
- 财报：新季报发布时手动触发更新
- 分析师共识：每季度末手动更新

【手动刷新】
python scripts/fetch-financial-data.py --refresh AAPL
```

---

## ✅ 数据来源透明表

| 数据项 | 来源 | 成本 | 时效性 |
|--------|------|------|--------|
| 财务报表（IS/BS/CF, 30yr） | FMP Premium 本地缓存 | 一次性购买 | 季度更新 |
| Key Metrics / Ratios | FMP Premium 本地缓存 | 同上 | 季度更新 |
| 分析师共识（FY+1~+5E） | FMP Premium 本地缓存 | 同上 | 每季度更新 |
| 分析师评级（月度共识） | FMP Premium 本地缓存 | 同上 | 月度 |
| 股价历史 | FMP Premium 本地缓存 / MCP API | $0.01 | 日线 |
| 营收分部（产品+地区） | FMP Premium 本地缓存 | 同上 | 年度 |
| 管理层指引 | Web Search | 免费 | 财报电话会 |
| 行业新闻 | Web Search | 免费 | 实时 |
| 10yr UST / 利率 | MCP API / Web | 免费 | 实时 |

---

## 🛑 常见问题

**Q: 为什么第一次分析需要付费？**
A: 需要从API拉取完整的历史数据（20年K线、15年财报等）建立基准。之后都是用本地缓存，零成本。

**Q: 能否离线使用？**
A: 可以。一旦数据缓存到本地，可以离线分析任何已缓存的股票。

**Q: 预测数据准确吗？**
A: 预测基于历史趋势 + 管理层指引 + 分析师共识，准确度取决于：
- 公司所在行业的可预测性（稳定行业 > 高变化行业）
- 历史数据的代表性（无重大结构性变化最佳）
- 管理层指引的准确性

**Q: 怎么判断当前股价是被低估还是高估？**
A: 看Step 16的估值通道图：
- 当前股价在-2σ 至 -1σ → 明显被低估（历史低位）
- 当前股价在-1σ 至 +1σ → 合理估值
- 当前股价在+1σ 至 +2σ → 相对高估（历史高位）

---

## 🚀 开始分析

准备好了吗？告诉我一个股票代码，我来帮你完整分析！

示例触发词：
- "分析AAPL"
- "估值MSFT，我想做深度分析"
- "快速看一下NVDA的估值"
- "跟踪TESLA，与上次预测对比"

