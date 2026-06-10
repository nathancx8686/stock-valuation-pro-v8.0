---
name: stock-valuation-pro-v8.0
description: 完整的股票估值分析框架。输入股票代码（如AAPL），输出：定性分析（护城河、优缺点）→ 三表财务解读 → 非线性数据预测 → 多模型估值 → 目标价 + 估值通道可视化。支持智能数据缓存、时效性判断、多源新闻整合、1σ/2σ估值通道等核心功能。
---

# Stock Valuation Pro v10.0

## Skill 概述

**功能**：完整的股票基本面分析和估值系统

**输入**：股票代码（如 `AAPL`）

**输出**：
- 定性分析报告（公司定义、护城河、优缺点）
- 财务三表解读（10年历史 + HANDOFF结构化数据传递）
- 完整财务预测表（历史2年 + 预测5年，Python引擎计算，LLM填参数）
- 多模型估值目标价（PE、FCF、EV/EBITDA 等）
- 估值通道可视化（1σ/2σ 历史百分位）
- 牛熊情景分析 + 总回报预期

---

## 架构核心（v10.0）

### 双轨分离
```
LLM负责（推理层）:
  - 定性判断（护城河、优缺点、增长逻辑）
  - 填写Parameter Sheet（~10组参数数组 + 理由）
  - Sanity Check验证（预测结果合理性）

Python负责（计算层）:
  - forecast_engine.py: 5年财务预测（Revenue→NI→OCF→FCF→EPS，20步公式链）
  - WACC计算（Blume Beta + ERP + 敏感性矩阵）
  - 勾稽验证（NI/Shares=EPS, OCF-CapEx=FCF）
  - 格式化输出（TABLE 12/12a/12b）
```

### HANDOFF数据链
```
Step 5 → HANDOFF_STEP5 (revenue, margins, tax rate, PE percentiles, G/NG ratio)
Step 6 → HANDOFF_STEP6 (leverage, ROIC, industry route, WC trend)
Step 7 → HANDOFF_STEP7 (OCF, FCF, SBC, buyback, OCF/NI ratio, FCF yield)
Step 8 → HANDOFF_STEP8 (health score, integrity check, 7-pillar breakdown)
     ↓
Step 9-12b → HANDOFF_STEP9_12 (5yr revenue/EPS/FCF arrays, bear/bull, shares)
     ↓
Step 12.5 → HANDOFF_STEP12_5 (WACC, Ke, terminal PE, sensitivity)
     ↓
Step 13前置 → HANDOFF_STEP13_PRE (company type, weights, peers, PE percentiles)
     ↓
Step 13-16 → HANDOFF_STEP13_16 (blended target, PE/DCF/EV targets, sanity gates, scenarios)
     ↓        [valuation_engine.py: DCF + PE + EV/EBITDA + 5 anchors + TAM cap]
Step 17 → Scenarios + Total Return + Conclusion
     ↓
Step 18 → Pipeline Validation Checkpoint (validate_pipeline.py)
```

### 防漂移机制
每个Step都有：
- **EXECUTION CONTRACT**: 精确定义输入/输出/禁止操作
- **TOKEN-LEVEL FORMAT LOCK**: 输出前自检条件（全部YES才生成）
- **ANTI-DRIFT RULES**: 数据可追溯性、TTM验证、缺失数据协议

---

## 工作流程（18步）

### 第0阶段：数据拉取 (并行)

```
Step 0a: 读取本地FMP Premium缓存（IS/BS/CF 30年 + 120Q）
Step 0b: 读取分析师共识（analyst_estimates.json）
Step 0c: 拉取earnings call transcript（roic.ai API, 免费最近2年）
Step 0d: 拉取管理层指引 + 最近新闻
        ↓
    【本地缓存】数据存入 cache/{TICKER}/ 目录
```

### 第1阶段：定性分析（3个串行Micro-Skill）

```
Step 1+2: 公司类型申报 + 营收结构 → HANDOFF_JSON
Step 3:   护城河评分（5维度 × 0/1/2, Logic Gate强制推理）→ HANDOFF_JSON_B
Step 4:   优缺点分析（3 Pros + 3 Cons, 3-Part Chain）→ PIPELINE_SUMMARY
```

### 第2阶段：三表财务解读（v10.0 — 各有HANDOFF）

```
Step 5:  Income Statement 10yr → HANDOFF_STEP5
         GM%, OM%, NM%, CAGR, PE百分位通道, G/NG ratio
Step 6:  Balance Sheet 10yr → HANDOFF_STEP6
         净负债, ROIC, 行业路由(industry_route), 杠杆深度分析
Step 7:  Cash Flow 10yr → HANDOFF_STEP7 (v10.0)
         OCF质量, FCF三定义(Standard/Strict/WC-Normalized),
         FCF Yield估值锚, 资本分配, CAGR动量, 行业阈值表
Step 8:  三表交叉验证 + 健康评分 → HANDOFF_STEP8 (v10.0, Method B)
         8项勾稽检查, WC效率(DSO/DIO/DPO/CCC), 7-pillar健康评分,
         Financial Health Class (ELITE/SOUND/FRAGILE/DISTRESSED)
```

### 第3阶段：数据预测 + WACC（v10.0 — 双轨架构）

```
Step 9-12b: 5年结构化财务预测 (v10.0 DUAL-TRACK)
  Layer 1: LLM填 Parameter Sheet（~10组参数 + 每年1句话理由）
  Layer 2: Python forecast_engine.py 计算（20步公式链，零判断）
  Layer 3: LLM Sanity Check（7项验证，FAIL则回退修改参数）
  输出: TABLE 12 (主预测) + TABLE 12a (Bear/Bull压力测试) + TABLE 12b (股本滚动)
  → HANDOFF_STEP9_12

Step 12.5: WACC计算 (v10.0)
  Python: Blume Beta + 机械ERP选择 + Ke/Kd/WACC + 敏感性矩阵
  → HANDOFF_STEP12_5
```

### 第4阶段：估值模型

```
Step 13前置: 公司类型→估值方法选择（2-3个模型+权重）
Step 13-14:  多模型估值执行 + 加权目标价
Step 15:     五锚点验证（历史百分位/PEG/同行/DCF/市值）
Step 16:     估值通道可视化（1σ/2σ历史PE百分位）
```

### 第5阶段：情景 + 验证

```
Step 17: 牛熊情景（增长率→PE百分位映射）+ 股息 + 总回报 + 结论
Step 18: Pipeline Validation（validate_pipeline.py 37项跨步骤验证）
```

---

## 文件结构

```
stock-valuation-pro-v8.0/
├── SKILL.md                              [本文件]
├── config.json                           [用户配置 + API keys]
├── forecast_engine.py                    [v10.0 Python预测引擎]
├── valuation_engine.py                   [v10.0 Python估值引擎（DCF/PE/EV多模型）]
├── validate_pipeline.py                  [Step 18: Pipeline验证（37项跨步骤数据一致性检查）]
├── fetch_transcript_roic.py              [roic.ai transcript抓取（8季度, 限速5s+退避重试）]
├── clean_transcripts.py                 [transcript结构化清洗（角色识别+数字提取+指引提取）]
│
├── executors/                            [分析执行指南]
│   ├── execution-protocol.md            [★ 执行流程总控 — 分批策略+HANDOFF落盘+报告生成规则]
│   ├── ttm-display-rules.md             [★ 三表时效性标准 — IS/CF用LTM, BS用最新季度]
│   ├── step-0-data-prep.md              [数据拉取+TTM手动计算]
│   ├── steps-1-4-pipeline-orchestrator.md [Pipeline调度主控]
│   ├── step-1-2-micro-skill-A.md        [Step 1+2: 公司定义+营收结构]
│   ├── step-3-micro-skill-B.md          [Step 3: 护城河5维度+Logic Gate]
│   ├── step-4-micro-skill-C.md          [Step 4: Pros/Cons 3-Part Chain]
│   ├── step-5-income-statement.md       [利润表10yr → HANDOFF_STEP5]
│   ├── step-6-balance-sheet.md          [资产负债表10yr → HANDOFF_STEP6]
│   ├── step-7-cash-flow.md              [现金流v10.0 → HANDOFF_STEP7]
│   ├── step-8-cross-check.md            [三表验证v10.0 → HANDOFF_STEP8]
│   ├── step-9-12b-forecast.md           [5年预测v10.0 双轨 → HANDOFF_STEP9_12]
│   ├── step-12-5-wacc.md                [WACC v10.0 → HANDOFF_STEP12_5]
│   ├── step-13-前置-company-type.md      [公司类型v10.0 → HANDOFF_STEP13_PRE]
│   ├── step-13-16-valuation.md          [多模型估值v10.0 双轨 → HANDOFF_STEP13_16]
│   ├── step-17-18-scenarios.md          [Step17情景+结论 / Step18 Pipeline验证]
│   └── pe-valuation-framework.md        [PE估值权威参考 — 跨步骤]
│
├── scripts/
│   ├── calculator.py                    [辅助计算模块]
│   ├── fetch_financial_data.py          [FMP本地缓存读取]
│   ├── import_fmp_package.py            [FMP数据包导入工具]
│   ├── news_scraper.py                  [新闻搜索+时效性判断]
│   ├── generate_report.py              [HTML报告生成（中文）]
│   ├── generate_valuation_chart.py      [可视化图表]
│   ├── validate_analysis.py            [分析报告验证器]
│   ├── main.py                          [主程序入口]
│   ├── fetch_news_rss.py               [RSS新闻抓取 — skeleton]
│   ├── fetch_sec_13f.py                [SEC EDGAR 13F — skeleton]
│   ├── fetch_macro.py                  [FRED宏观数据 — skeleton]
│   └── fetch_insider.py                [OpenInsider内部人交易 — skeleton]
│
├── cache/                               [本地数据缓存]
│   ├── {TICKER}/                        [每只股票独立目录]
│   │   ├── _index.json                  [文件索引]
│   │   ├── income_statement_annual.json
│   │   ├── balance_sheet_annual.json
│   │   ├── cash_flow_annual.json
│   │   ├── key_metrics_annual.json
│   │   ├── analyst_estimates.json
│   │   ├── earnings_call_transcripts.json  [roic.ai, 最近8季度原文]
│   │   ├── earnings_call_latest.json       [最新一期原文]
│   │   ├── earnings_call_cleaned.json      [结构化清洗（全文+数字+指引+Q&A）]
│   │   ├── earnings_call_summary.json      [摘要版（无全文，供LLM快速摄入）]
│   │   ├── {ticker}_forecast_params.json      [forecast_engine输入]
│   │   ├── {ticker}_forecast_params_forecast_output.json [预测引擎输出]
│   │   ├── {ticker}_valuation_params.json     [valuation_engine输入]
│   │   ├── {ticker}_valuation_params_valuation_output.json [估值引擎输出]
│   │   ├── ...                          [FMP Premium完整数据]
│   │   ├── {TICKER}_step1-6_report.html [Steps 1-6 HTML报告]
│   │   └── {TICKER}_step1-8_report.html [Steps 1-8 HTML报告]
│   └── moat_benchmark.json              [护城河评分基准锚]
│
└── assets/
    └── valuation_chart_template.html
```

---

## 核心模块

### forecast_engine.py（v10.0 新增）
Python计算引擎，双轨架构的计算层。
- `run_forecast(params)` — 主入口，输入Parameter Sheet，输出base/bear/bull三套预测
- `_compute_scenario()` — 5年滚动计算（Revenue→GP→EBIT→NI→OCF→FCF→Shares→EPS）
- `calculate_wacc(wacc_params)` — WACC计算 + 敏感性矩阵
- `_run_sanity_checks()` — 7项自动验证
- `format_master_table()` / `format_share_rollforward()` / `format_stress_test()` — 格式化输出
- CLI: `python forecast_engine.py cache/AAPL/aapl_forecast_params.json`

### valuation_engine.py（v10.0 新增）
Python估值引擎，双轨架构的估值计算层。
- `run_valuation(params, forecast)` — 主入口，输入估值参数+预测输出，输出完整估值
- `calculate_pe_targets()` — 逐年PE目标价（双轨GAAP/Non-GAAP验证）
- `calculate_dcf()` — 两阶段DCF（5年显式+Gordon终值）
- `calculate_ev_ebitda()` — EV/EBITDA近期+终期估值
- `blend_models()` — 公司类型→权重映射→加权目标价
- `run_sanity_gates()` — 5锚点+TAM市值硬门+双轨PE审计
- `calculate_scenarios()` — Bull/Base/Bear 5年目标价+年化回报（增长率→PE百分位映射）
- `calculate_growth_rate_safely()` — 低基数畸变保护
- CLI: `python valuation_engine.py cache/AAPL/aapl_valuation_params.json cache/AAPL/aapl_forecast_params_forecast_output.json`

### 预测变量分级
```
A级（直接建模）: Revenue, GM%, Tax Rate, SBC%, D&A
B级（LLM方向）: R&D%, SGA%, CapEx%, Buyback%
C级（比率绕过）: WC changes → 不预测，用OCF/NI ratio代替
```

### fetch_transcript_roic.py（v10.0 新增）
Earnings call transcript 双源抓取。
- Priority 1: roic.ai API（免费tier, 最近~2年8季度）
- Priority 2: Fallback（TODO: Motley Fool HTML parser）
- API key存在 `config.json` → `api_keys.roic_ai`
- 限速: 5s请求间隔 + 429指数退避重试（3s→6s→12s, 最多3次）
- 输出: `cache/{TICKER}/earnings_call_transcripts.json` + `earnings_call_latest.json`
- CLI: `python fetch_transcript_roic.py AAPL --count 8`

### clean_transcripts.py（v10.0 新增）
Transcript 结构化清洗（纯Python，无AI）。
- `build_role_map_from_intro()` — 解析IR开场白，映射姓名→角色（CEO/CFO/IR）
- `identify_speakers()` — 正则提取说话人轮次，支持姓名变体（Tim/Timothy D. Cook）
- `split_into_segments()` — prepared remarks vs Q&A 分割（跳过intro误匹配）
- `extract_financial_numbers()` — 提取$金额、百分比、EPS
- `extract_guidance_sentences()` — 提取前瞻性指引（含数字的句子）
- `extract_qa_topics()` — 提取分析师问题主题
- 输出: `earnings_call_cleaned.json`（全文+结构化）+ `earnings_call_summary.json`（摘要）
- CLI: `python clean_transcripts.py AAPL --quarters 8`

### 其他模块
- **`fetch_financial_data.py`**：读取本地FMP Premium缓存（30年数据），MCP API仅作fallback
- **`import_fmp_package.py`**：将FMP数据包批量导入到 `cache/{TICKER}/`
- **`generate_report.py`**：生成自包含HTML报告（暗色主题，中文标签+英文金融术语）
- **`validate_analysis.py`**：分析验证器 — 扫描markdown报告，检查规则，输出评分

---

## 配置文件

### `config.json`

```json
{
  "api_keys": {
    "roic_ai": "your_roic_ai_api_key"
  },
  "cache_list": ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN"],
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

## 数据来源

| 数据项 | 来源 | 成本 | 时效性 |
|--------|------|------|--------|
| 财务报表（IS/BS/CF, 30yr） | FMP Premium 本地缓存 | 一次性购买 | 季度更新 |
| Key Metrics / Ratios | FMP Premium 本地缓存 | 同上 | 季度更新 |
| 分析师共识（FY+1~+5E） | FMP Premium 本地缓存 | 同上 | 每季度更新 |
| 分析师评级（月度共识） | FMP Premium 本地缓存 | 同上 | 月度 |
| 股价历史 | FMP Premium 本地缓存 / MCP API | $0.01 | 日线 |
| 营收分部（产品+地区） | FMP Premium 本地缓存 | 同上 | 年度 |
| **Earnings Call Transcript** | **roic.ai API (免费)** | **免费** | **最近2年** |
| 管理层指引 | Web Search | 免费 | 财报电话会 |
| 行业新闻 | Web Search | 免费 | 实时 |
| 10yr UST / 利率 | MCP API / Web | 免费 | 实时 |

---

## PE估值框架

`executors/pe-valuation-framework.md` 是跨步骤的PE估值权威参考：
- Step 5 → SECTION 1-3（历史PE百分位、GAAP/Non-GAAP换算比率、当前公允价值）
- Step 9-12b → SECTION 4（EPS预测置信度、双系统并行）
- Step 13a → SECTION 5-6（逐年动态PE、五锚点验证）
- Step 15 → SECTION 6（五锚点替代旧sanity check）
- Step 17 → SECTION 5（情景PE推导）

**10条死亡禁止规则**: 永不混用GAAP PE × Non-GAAP EPS，永不单一PE应用所有年份，等。

---

## 快速开始

> **★ 必读: `executors/execution-protocol.md`** — 分批执行策略 + HANDOFF落盘 + 报告生成规则
> **★ 必读: `executors/ttm-display-rules.md`** — IS/CF用LTM, BS用最新季度快照

### 标准模式（推荐，4轮对话 — v10.1 Python预算后可合并批次）

```
第1轮: "@stock-valuation-pro-v8.0 分析AAPL，Step 0 + Steps 1-4"  ← Python prepare 同时跑
第2轮: "继续 Step 5-8"                  ← 表格从JSON引用, LLM专注写分析
第3轮: "继续 Step 9-16"                 ← 预测+估值合并, Python engine算
第4轮: "Step 17-18 + 生成报告"          ← 情景+验证+HTML
```

每轮执行后：
- 保存 `handoff_stepN.json` (结构化数据，供下游Step消费)
- 保存 `stepN_full_output.md` (完整文本，供报告排版)
- 告知用户已保存哪些文件

报告生成 = 读取所有 handoff + full_output 文件 → 组装 HTML → 不做新分析

### 拆分模式（6轮，context紧张时用）

```
第1轮: "分析AAPL，Step 0 + Steps 1-4"
第2轮: "继续 Step 5 + Step 6"
第3轮: "继续 Step 7 + Step 8"
第4轮: "继续 Step 9-12b + Step 12.5"
第5轮: "继续 Step 13-16 + Step 17"
第6轮: "Step 18 验证 + 生成报告"
```

### 关键规则

- **每Step完整对照executor执行** — 不跳过子步骤
- **HANDOFF必须落盘** — 不依赖context记忆传递数据
- **报告从文件生成** — 不从记忆排版，从handoff+full_output组装
- **IS/CF最后一列=LTM** — 不用最新完整财年，用最近4Q加总
- **禁止一次性执行全18步+报告** — 必然压缩 = 必然丢失
