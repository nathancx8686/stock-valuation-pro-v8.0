# Master Orchestrator — One-Command Full Analysis Pipeline
# Version: v3.0 (2026-06-09)
# Purpose: User says "分析 {TICKER}" → orchestrator dispatches subagents → delivers complete HTML report
# Architecture: Main thread orchestrates, subagents execute each batch with independent context
# v2.0 Changes: Steps 5/6/7 use parallel subagents with analysis-only executors (tables pre-rendered by Python)
# v3.0 Changes: Steps 13-16 split into 4 calls with parallel optimization (fill params → engine||industry → interpret → validate)

---

## GLOBAL LANGUAGE RULE (applies to ALL subagents)

所有分析文字用中文写，平实直白，像跟懂投资的朋友聊天。短句优先。
金融术语保留英文: EBITDA, FCF, PE, EV, ROIC, WACC, SBC, CapEx, OCF, DCF, PEG, D&A, NI, EPS, GM, OM, NM, TAM, CAGR, DPS, ROE, ROA 等。
表格 header、评分（PASS/FAIL, X/10）和 HANDOFF JSON key/value 仍用英文。
每个 subagent prompt 必须包含: "语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 分析用中文，金融术语保留英文。"

## TRIGGER

User says any of:
- "分析 {TICKER}"
- "分析 {TICKER}，完整报告"
- "/stock-valuation-pro-v8.0 分析 {TICKER}"

## EXECUTION FLOW

```
Phase 0: Data Validation        (main thread, ~30s)
Phase 1: Python Prepare          (main thread, ~30s) — outputs stepN_data.json + stepN_tables.html
Phase 2: Qualitative Analysis    (subagent A, foreground)
Phase 3: Financial Analysis      (subagents B1/B2/B3 PARALLEL + B4 sequential)
  ├─ B1: Step 5 IS Analysis     (parallel, analysis-only)
  ├─ B2: Step 6 BS Analysis     (parallel, analysis-only)
  ├─ B3: Step 7 CF Analysis     (parallel, analysis-only)
  └─ B4: Step 8 Cross-Check     (sequential, after B1-B3 complete)
Phase 4a: Forecast               (subagent C1, foreground) — Steps 9-12b + 12.5 + 13-pre
Phase 4b: Fill Valuation Params  (subagent C2, foreground) — Call 1: step-13-fill-params.md
Phase 4c: Engine + Industry      (PARALLEL)
  ├─ Python: valuation_engine.py (Call 2, deterministic)
  └─ Subagent C3: industry analysis (Call 3, step-14-industry-analysis.md)
Phase 4d: Model Interpretation   (subagent C4, foreground) — Call 4: step-15-model-interpretation.md
Phase 4e: Validate Calls         (main thread, Python) — validate_valuation_calls.py
Phase 5: Scenarios + Conclusion  (subagent D, foreground)
Phase 6: Report Assembly         (main thread) — merges tables.html + analysis.md
Phase 7: Validation              (main thread, Python)
```

**Dependencies**: Phase 3 B1/B2/B3 are independent and run in PARALLEL.
B4 (Step 8) depends on B1-B3 outputs. Phase 4c engine + industry are independent and run in PARALLEL.
Phase 4d depends on engine output. All other phases are sequential.
All subagents save results to `cache/{TICKER}/` files. Main thread reads files between phases.

---

## PHASE 0: DATA VALIDATION (Main Thread)

```bash
# Check FMP data exists
ls cache/{TICKER}/_index.json 2>/dev/null
ls cache/{TICKER}/income_statement_annual.json 2>/dev/null
ls cache/{TICKER}/balance_sheet_annual.json 2>/dev/null
ls cache/{TICKER}/cash_flow_annual.json 2>/dev/null
```

**If missing**: Tell user "需要先导入 {TICKER} 的 FMP 数据包。请运行: python import_fmp_package.py [数据包路径]"
**If present**: Proceed.

Also check for earnings call data:
```bash
ls cache/{TICKER}/earnings_call_summary.json 2>/dev/null
```
If missing: Note "EC data unavailable — will use analyst consensus only for justifications."

---

## PHASE 1: PYTHON PREPARE (Main Thread)

Run ALL prepare scripts sequentially:

```bash
cd C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0
python scripts/step0_prepare.py {TICKER}
python scripts/step5_prepare.py {TICKER}
python scripts/step6_prepare.py {TICKER}
python scripts/step7_prepare.py {TICKER}
python scripts/step8_prepare.py {TICKER}
```

**Verify outputs exist**:
```bash
# Data JSONs
ls cache/{TICKER}/step0_data.json
ls cache/{TICKER}/step5_data.json
ls cache/{TICKER}/step6_data.json
ls cache/{TICKER}/step7_data.json
ls cache/{TICKER}/step8_data.json
# Pre-rendered HTML tables (NEW in v2.0)
ls cache/{TICKER}/step5_tables.html
ls cache/{TICKER}/step6_tables.html
ls cache/{TICKER}/step7_tables.html
```

If any script fails → diagnose and fix before continuing.

**Print summary to user**: "Phase 1 完成: 5个 stepN_data.json + 3个 stepN_tables.html 已生成"

---

## PHASE 2: QUALITATIVE ANALYSIS — Subagent A (Steps 0 + 1-4)

### Subagent A Prompt Template:

```
你是股票分析师。执行 {TICKER} 的 Steps 0-4 定性分析。

语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 分析用中文，金融术语保留英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

## Step 0: 数据确认
读取 cache/{TICKER}/step0_data.json，确认以下关键数据并输出:
- LTM Revenue, NI, EPS, GM%, OM%, NM%
- BS: Total Assets, Equity, Cash, Debt, Net Debt
- CF: OCF, FCF, Strict FCF, FCF Margin, FCF Yield
- Valuation: Price, PE, Market Cap, EV
- Analyst Consensus: 列出所有年份的 Revenue/EPS 预期
- Company Profile: Name, Sector, Industry, Employees

保存确认结果到 cache/{TICKER}/handoff_step0.json (复制 step0_data.json 即可)

## Steps 1-4: 按 Micro-Skill Pipeline 执行

读取并严格遵循以下 executor 文件:
1. executors/step-1-2-micro-skill-A.md — Steps 1+2 (商业画像+收入结构)
2. executors/step-3-micro-skill-B.md — Step 3 (护城河5维度评分)
3. executors/step-4-micro-skill-C.md — Step 4 (3 Pros + 3 Cons)

数据文件:
- cache/{TICKER}/profile.json
- cache/{TICKER}/revenue_product_segments.json (if exists)
- cache/{TICKER}/revenue_geo_segments.json (if exists)
- cache/{TICKER}/key_metrics_annual.json
- cache/{TICKER}/financial_growth.json
- cache/{TICKER}/grades_consensus.json (if exists)
- cache/moat_benchmark.json (if exists)
- cache/{TICKER}/earnings_call_summary.json (if exists)

关键规则:
- 护城河5维度 (switching cost, network effect, cost advantage, intangible assets, scale economy), 每维度 0/1/2
- Logic Gate: 每个维度必须走4步推理 (Evidence → Counter → Verdict → Score)
- 3 Pros + 3 Cons: 每条用 3-Part Chain (Evidence → Peer → Financial Transmission)
- 不要编造数据，所有数字从 JSON 文件引用
- Earnings Call 引用格式: "[EC Q#'YY Speaker]: '[specific quote/paraphrase]'"

输出要求:
- 完整写出分析文本 (不只是表格)
- 保存 cache/{TICKER}/handoff_step1_4.json
- 保存 cache/{TICKER}/step1_4_full_output.md

handoff_step1_4.json 必须包含:
{
  "ticker": "{TICKER}",
  "company_name": "...",
  "sector": "...",
  "industry": "...",
  "business_model": "...",
  "revenue_segments": [...],
  "geo_mix": [...],
  "moat_score": X,
  "moat_max": 10,
  "moat_grade": "STRONG/MODERATE/WEAK/NONE",
  "moat_dimensions": {...},
  "pros": [...],
  "cons": [...],
  "key_catalyst": "...",
  "key_risk": "..."
}
```

---

## PHASE 3: FINANCIAL ANALYSIS — Subagents B1/B2/B3 (Parallel) + B4 (Sequential)

### v2.0 Architecture: Analysis-Only Subagents

Tables are pre-rendered by Python in Phase 1 (`stepN_tables.html`).
Subagents B1/B2/B3 ONLY write analytical prose — zero table output.
They run in PARALLEL (independent, no cross-dependency).
Step 8 (B4) runs AFTER B1-B3 complete (depends on their handoffs).

### Subagent B1: Step 5 Income Statement Analysis (PARALLEL)

```
你是财务分析师 subagent。只写分析文字，不输出任何表格。

语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 分析用中文，金融术语保留英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

表格已由 Python 预渲染在 step5_tables.html 中。你不需要格式化或输出任何表格。

读取以下文件理解数据:
1. cache/{TICKER}/step5_data.json — IS 10yr 数据 + CAGR + PE channel + G/NG ratio
2. cache/{TICKER}/earnings_call_summary.json — 管理层指引 (如存在)
3. cache/{TICKER}/handoff_step1_4.json — 护城河/优缺点上下文

遵循: executors/step-5-analysis-only.md

输出要求:
- Section A: IS 趋势分析 (300-500 words) — revenue trajectory, margin decomposition, operating leverage, EC citations
- Section B: PE 估值通道解读 (200-300 words) — percentile position, G/NG ratio, valuation signal, 10yr UST context
- Section C: 关键要点 (strength/risk/watch 各1句)
- 必须有 ≥5 个分析点, ≥2 个 EC 引用, operating leverage 量化
- 输出中绝对不能有表格 (markdown table 或 HTML table)

保存:
- cache/{TICKER}/step5_analysis.md (分析文字)
- cache/{TICKER}/handoff_step5.json
- cache/{TICKER}/step5_full_output.md (= step5_analysis.md 的副本，兼容后续 phase)
```

### Subagent B2: Step 6 Balance Sheet Analysis (PARALLEL)

```
你是财务分析师 subagent。只写分析文字，不输出任何表格。

语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 分析用中文，金融术语保留英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

表格已由 Python 预渲染在 step6_tables.html 中。你不需要格式化或输出任何表格。

读取以下文件理解数据:
1. cache/{TICKER}/step6_data.json — BS 10yr + ratios + DuPont + capital structure + working capital
2. cache/{TICKER}/earnings_call_summary.json — 管理层指引 (如存在)
3. cache/{TICKER}/handoff_step1_4.json — 护城河/优缺点上下文
4. cache/{TICKER}/handoff_step5.json — IS 结论 (margins, growth, PE signal)

遵循: executors/step-6-analysis-only.md

输出要求:
- Section A: BS 健康度 & 杠杆分析 (250-400 words) — asset composition, leverage profile, liquidity, interest coverage
- Section B: DuPont ROE 分解 (200-300 words) — 3 components, dominant driver, sustainability
- Section C: 关键要点 (strength/risk/watch 各1句)
- 必须有 DuPont dominant driver 结论, leverage trend 5yr 方向
- 输出中绝对不能有表格

保存:
- cache/{TICKER}/step6_analysis.md
- cache/{TICKER}/handoff_step6.json
- cache/{TICKER}/step6_full_output.md
```

### Subagent B3: Step 7 Cash Flow Analysis (PARALLEL)

```
你是财务分析师 subagent。只写分析文字，不输出任何表格。

语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 分析用中文，金融术语保留英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

表格已由 Python 预渲染在 step7_tables.html 中。你不需要格式化或输出任何表格。

读取以下文件理解数据:
1. cache/{TICKER}/step7_data.json — CF 10yr + OCF quality + FCF triple def + capital allocation + CAGR + FCF/share
2. cache/{TICKER}/earnings_call_summary.json — 管理层指引 (如存在)
3. cache/{TICKER}/handoff_step1_4.json — 护城河/优缺点上下文
4. cache/{TICKER}/handoff_step5.json — IS 结论 (NI for OCF/NI context)

遵循: executors/step-7-analysis-only.md

输出要求:
- Section A: OCF 质量 & 现金转化 (200-300 words) — OCF/NI ratio with industry context, D&A vs CapEx
- Section B: FCF 分析 & Yield (200-300 words) — 3 definitions gap, FCF margin trend, yield vs risk-free
- Section C: 资本配置评估 (200-300 words) — 5yr allocation, buyback effectiveness, management grade
- Section D: 关键要点 (quality/allocation/valuation implication 各1句)
- 必须有 OCF/NI industry context, FCF yield vs 10yr UST, capital allocation grade (A/B/C)
- 输出中绝对不能有表格

保存:
- cache/{TICKER}/step7_analysis.md
- cache/{TICKER}/handoff_step7.json
- cache/{TICKER}/step7_full_output.md
```

### Execution: B1 + B2 + B3 in PARALLEL

Use the Agent tool 3 times in the SAME response to launch B1, B2, B3 simultaneously.
After all 3 complete, proceed to quality gate.

### Step 8: Main Agent Quality Gate + Cross-Check (NOT a subagent)

After B1/B2/B3 return, the MAIN AGENT directly performs Step 8 in two stages:

**Stage 1: Subagent Output Validation (质量验收)**

```bash
# Check files exist
ls cache/{TICKER}/step5_analysis.md cache/{TICKER}/step6_analysis.md cache/{TICKER}/step7_analysis.md
ls cache/{TICKER}/handoff_step5.json cache/{TICKER}/handoff_step6.json cache/{TICKER}/handoff_step7.json
```

For each stepN_analysis.md, verify:
```
□ File exists and >300 words?
□ Contains NO markdown tables (no "| --- |" patterns)?
□ Contains earnings call citations (if EC data available)?
□ Contains explicit conclusions/judgments (not just description)?
□ handoff_stepN.json is valid JSON with required fields?
```

**If any subagent FAILS validation → re-run ONLY that subagent with stronger prompt emphasis.**

**Stage 2: Step 8 Cross-Check (勾稽审计)**

Main agent reads `cache/{TICKER}/step8_data.json` and performs:

- 8a: 8 articulation checks (NI/Shares=EPS, OCF/NI>=0.8, Rev=GP+COGS, FCF=OCF-CapEx, A=L+E, SBC/Rev<10%, Share direction, Tax rate)
- 8b: 7-Pillar Health Scorecard (Earnings Quality, Cash Flow, Leverage, Capital Efficiency, Growth Momentum, Capital Return, Report Consistency)
- 8c: Financial Health Class (ELITE/SOUND/FRAGILE/DISTRESSED)
- 8d: Verdict — synthesize across B1/B2/B3 analysis + articulation results

Save: `cache/{TICKER}/handoff_step8.json` + `cache/{TICKER}/step8_full_output.md`

**Why main agent, not subagent**: Main agent has global context from B1-B3 outputs and can catch cross-step contradictions (e.g., B1 says "margin expanding" but B3 shows FCF margin compressing).

---

## PHASE 4a: FORECAST — Subagent C1 (Steps 9-12b + 12.5 + 13-pre)

### Subagent C1 Prompt Template:

```
你是股票分析师。执行 {TICKER} 的 Steps 9-12b + 12.5 + 13-pre (预测 + WACC + 公司分类确认)。

语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 分析用中文，金融术语保留英文。Interpretive Report 用中文，Parameter JSON 的 key/value 和 _justification 用英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

## Step 9-12b: 5-Year Forecast
读取:
- cache/{TICKER}/step0_data.json (LTM baseline + consensus + company_type)
- cache/{TICKER}/step5_data.json (IS history + margins)
- cache/{TICKER}/step6_data.json (BS + leverage)
- cache/{TICKER}/step7_data.json (CF + FCF + capital allocation)
- cache/{TICKER}/step8_data.json (health class)
- cache/{TICKER}/earnings_call_summary.json (if exists)
- cache/{TICKER}/analyst_estimates.json (if exists)
- cache/{TICKER}/income_statement_annual.json (last 5yr trends)
- cache/{TICKER}/cash_flow_annual.json (last 5yr OCF/SBC/CapEx)
- cache/{TICKER}/key_metrics_annual.json (shares trend)

遵循: executors/step-9-12b-forecast.md

执行流程:
1. 读取所有 HANDOFF 文件获取历史基准
2. 填写 Forecast Parameter Sheet (JSON) — 每个参数必须有 sourced justification
   - Revenue growth rates (5yr), GM/OM trajectory, tax rate
   - OCF/NI ratio, CapEx intensity, SBC % of revenue
   - Share buyback rate, dividend payout
   - Bear/Bull overrides for FY+3 to FY+5
   - Earnings Call 引用: "[EC Q#'YY Speaker]: '[specific guidance]'"
3. 保存参数: cache/{TICKER}/{ticker}_forecast_params.json
4. 运行 Python 引擎: python forecast_engine.py cache/{TICKER}/{ticker}_forecast_params.json
5. 读取输出: cache/{TICKER}/{ticker}_forecast_params_forecast_output.json
6. 写 Interpretive Report — 解读预测结果:
   - Revenue trajectory 为什么合理 (vs consensus, vs management guidance)
   - Margin evolution 的逻辑链
   - Bear/Bull 差异的关键驱动因素
   - ≥3 条实质性分析结论
7. 跑完 7 项 Sanity Check (margin ceiling, EPS articulation, etc.)

保存: cache/{TICKER}/handoff_step9_12.json + cache/{TICKER}/step9_12_full_output.md

## Step 12.5: WACC
遵循: executors/step-12-5-wacc.md
计算 WACC (Ke via CAPM, Kd, weights) → 保存 cache/{TICKER}/handoff_step12_5.json

## Step 13 前置: Company Type Confirmation
读取: cache/{TICKER}/step0_data.json → company_type block (Step 0 auto-detected)
遵循: executors/step-13-前置-company-type.md
确认/调整公司类型 → 从 routing config 获取模型/权重/required_analysis → PE percentiles → peers
保存: cache/{TICKER}/handoff_step13_pre.json

关键规则:
- LLM 不做任何算术 — Python engine 做所有计算
- EPS/FCF/EBITDA 必须从 forecast_output.json 引用
- PE 锚必须逐年递减 (除非增长加速有理由)
- 10yr UST 必须明确标注
```

---

## PHASE 4b: FILL VALUATION PARAMS — Subagent C2 (Call 1 of 4)

### Subagent C2 Prompt Template:

```
你是估值分析师。执行 {TICKER} 的 valuation parameter filling (Call 1 of 4)。

语言: 此步骤只输出 JSON，无需中文。JSON key/value 和 _justification 用英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

遵循: executors/step-13-fill-params.md

读取:
- cache/{TICKER}/step0_data.json → company_type, routing, LTM data
- cache/{TICKER}/handoff_step13_pre.json → confirmed type, PE anchor, peers
- cache/{TICKER}/handoff_step5.json → pe_percentiles, gaap_nongaap_ratio
- cache/{TICKER}/handoff_step6.json → cash, debt, equity, TBV (if bank)
- cache/{TICKER}/handoff_step7.json → OCF, FCF, dividends
- cache/{TICKER}/handoff_step12_5.json → wacc, ke, terminal_growth
- cache/{TICKER}/{ticker}_forecast_params_forecast_output.json → forecast data

任务: 填写 valuation_params.json — 只输出 JSON，零分析文字。
每个参数必须 trace to a HANDOFF or data file。
Only fill params for models active for this company type (from routing config)。

保存: cache/{TICKER}/{ticker}_valuation_params.json
完成后打印: "Params saved. Active models: [list]. Ready for engine."
```

---

## PHASE 4c: ENGINE + INDUSTRY ANALYSIS (PARALLEL)

Phase 4c runs TWO tasks in parallel:
1. Python valuation engine (deterministic, no LLM needed)
2. Subagent C3 writing industry analysis (LLM, no engine output needed)

### Task 1: Python Valuation Engine (Call 2)

```bash
cd C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0
python valuation_engine.py cache/{TICKER}/{ticker}_valuation_params.json cache/{TICKER}/{ticker}_forecast_params_forecast_output.json
```

Verify output: `cache/{TICKER}/{ticker}_valuation_params_valuation_output.json`

### Task 2: Subagent C3 — Industry Analysis (Call 3, PARALLEL with engine)

```
你是行业分析师。执行 {TICKER} 的 type-specific industry analysis (Call 3 of 4)。

语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 分析用中文，金融术语保留英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

遵循: executors/step-14-industry-analysis.md

读取 (minimal — keeps context small):
- cache/{TICKER}/step0_data.json → company_type, LTM financials, profile
- cache/{TICKER}/handoff_step13_pre.json → required_analysis list, peers
- cache/{TICKER}/handoff_step1_4.json → moat, pros/cons, business model
- cache/{TICKER}/earnings_call_summary.json (if exists)
- cache/{TICKER}/handoff_step5.json → margins, growth rates (summary only)
- cache/{TICKER}/handoff_step7.json → FCF, OCF/NI, capital allocation (summary only)

DO NOT READ: forecast_output.json, valuation_output.json, full 10yr data files.

任务: 对 required_analysis 中的每个分析点写 1 段 (3-5 句)。
- 6-7 段, 500-800 words total
- 每段必须 cite ≥1 specific number
- 如有 EC data, 至少 2 个 EC 引用
- 只写分析文字, 零表格, 零 JSON

保存: cache/{TICKER}/step14_industry_analysis.md
```

### Execution: Engine + C3 in PARALLEL

Use Bash tool (background) for engine AND Agent tool for C3 in the SAME response.
After both complete, proceed to Phase 4d.

---

## PHASE 4d: MODEL INTERPRETATION — Subagent C4 (Call 4 of 4, after engine)

### Subagent C4 Prompt Template:

```
你是估值分析师。执行 {TICKER} 的 model interpretation (Call 4 of 4, post-engine)。

语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 分析用中文，金融术语保留英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

遵循: executors/step-15-model-interpretation.md

读取 (focused — only engine output + minimal context):
- cache/{TICKER}/{ticker}_valuation_params_valuation_output.json — ENGINE OUTPUT (primary)
- cache/{TICKER}/{ticker}_valuation_params.json — params with _justification fields
- cache/{TICKER}/step0_data.json → current price, company type (for context)
- cache/{TICKER}/earnings_call_summary.json (if exists, for 1 citation)

DO NOT READ: full 10yr data, forecast params, step5/6/7 data.

任务:
- Per-model commentary (2-3 sentences each) — ALL numbers from valuation_output.json
- Sanity gate interpretation (only if any FAIL)
- Valuation synthesis (4-6 sentences, ≥1 EC citation)
- 300-500 words total

保存:
- cache/{TICKER}/step15_model_interpretation.md
- cache/{TICKER}/handoff_step13_16.json
- cache/{TICKER}/step13_16_full_output.md (= combine step14 + step15 outputs)
```

---

## PHASE 4e: VALIDATE VALUATION CALLS (Main Thread, Python)

```bash
python scripts/validate_valuation_calls.py {TICKER}
```

Checks step14_industry_analysis.md and step15_model_interpretation.md for:
- Word count (≥500 for step14, ≥300 for step15)
- Section completeness (required_analysis coverage, model commentary, synthesis)
- Numeric citations
- EC citations (if EC data available)
- Handoff completeness

**If PASS** → proceed to Phase 5.
**If FAIL** → read valuation_analysis_audit.json, identify which call failed, re-run ONLY that subagent with reinforced prompt.

---

## PHASE 5: SCENARIOS + CONCLUSION — Subagent D (Step 17)

### Subagent D Prompt Template:

```
你是股票分析师。执行 {TICKER} 的 Step 17 情景分析和投资结论。

语言: 遵循 master-orchestrator GLOBAL LANGUAGE RULE — 情景叙述和投资结论用中文，金融术语保留英文。

工作目录: C:\Users\nathan\.claude\skills\stock-valuation-pro-v8.0

读取:
- cache/{TICKER}/step0_data.json (current price)
- cache/{TICKER}/handoff_step1_4.json (moat, pros/cons)
- cache/{TICKER}/handoff_step9_12.json (forecast scenarios)
- cache/{TICKER}/handoff_step13_16.json (valuation targets)
- cache/{TICKER}/{ticker}_valuation_params.json (PE percentiles)
- cache/{TICKER}/{ticker}_forecast_params_forecast_output.json (bear/bull EPS)
- cache/{TICKER}/{ticker}_valuation_params_valuation_output.json (scenario targets)
- cache/{TICKER}/earnings_call_summary.json (if exists)

遵循: executors/step-17-18-scenarios.md

必须输出:

### 17a: Scenario-Consistent PE Derivation
- Bull/Base/Bear 的 FY+5E PE 必须从 growth rate → historical percentile mapping 推导
- PE 单调: Bull PE >= Base PE >= Bear PE

### 17b: 三大情景 (ANALYSIS ZONE — 核心价值)
- **Bull Case** (20% prob): 3-5句叙事, 必须引用 EC catalyst, 量化传导链
- **Base Case** (55% prob): 用 Step 13-16 的 blended target
- **Bear Case** (25% prob): 3-5句叙事, 必须引用 EC 风险, triple-hit chain (growth↓ → margin↓ → PE↓)
- 每个情景的 Narrative 必须有 EC 引用，不接受 generic "growth accelerates"

### 17c: Dividend Accumulation (如适用)

### 17d: Total Return Table
- 包含: Prob, FY+5E EPS, Scenario PE, Target Price, 5yr Dividends, Total Value, Total Return%, Annualized%
- Expected return (probability-weighted)
- Risk/Reward ratio

### 17e: Investment Conclusion
- Rating: STRONG BUY / BUY / HOLD / UNDERWEIGHT / SELL
- Key Thesis (2-3 sentences, cite specific numbers)
- Primary Risk (2-3 sentences, quantify downside)
- Catalyst Timeline (1-2 sentences)

保存: cache/{TICKER}/handoff_step17.json + cache/{TICKER}/step17_full_output.md

handoff_step17.json 必须包含:
{
  "ticker": "{TICKER}",
  "recommendation": "BUY/HOLD/...",
  "expected_annual_return_pct": X.X,
  "risk_reward_ratio": X.X,
  "scenarios": {
    "bull": { "prob": 20, "fy5_eps": X.XX, "fy5_pe": X.X, "target": XXX, "total_return_pct": X.X, "annualized_pct": X.X },
    "base": { "prob": 55, ... },
    "bear": { "prob": 25, ... }
  },
  "key_thesis": "...",
  "primary_risk": "...",
  "catalyst_timeline": "..."
}
```

---

## PHASE 6: REPORT ASSEMBLY (Main Thread)

Main thread reads ALL saved files and assembles HTML report.

### v2.0 Key Change: Tables + Analysis Merged

For Steps 5/6/7, the report now combines:
- **Pre-rendered HTML tables** from `stepN_tables.html` (Python output, deterministic)
- **Analysis prose** from `stepN_analysis.md` (LLM subagent output, depth-focused)

This ensures tables are always complete and accurate, while analysis text gets full LLM attention.

### Required Reads:
```
# Qualitative
cache/{TICKER}/step0_data.json
cache/{TICKER}/handoff_step1_4.json
cache/{TICKER}/step1_4_full_output.md

# Financial Statements (v2.0: tables + analysis separate)
cache/{TICKER}/step5_tables.html + step5_analysis.md    ← NEW: pre-rendered tables + analysis-only text
cache/{TICKER}/step6_tables.html + step6_analysis.md    ← NEW
cache/{TICKER}/step7_tables.html + step7_analysis.md    ← NEW
cache/{TICKER}/step5_data.json (for handoff values only)
cache/{TICKER}/step6_data.json (for handoff values only)
cache/{TICKER}/step7_data.json (for handoff values only)
cache/{TICKER}/step8_data.json + step8_full_output.md

# Forecast + Valuation
cache/{TICKER}/step9_12_full_output.md
cache/{TICKER}/handoff_step9_12.json
cache/{TICKER}/handoff_step12_5.json
cache/{TICKER}/handoff_step13_pre.json
cache/{TICKER}/step14_industry_analysis.md          ← NEW v3.0: Call 3 output
cache/{TICKER}/step15_model_interpretation.md        ← NEW v3.0: Call 4 output
cache/{TICKER}/step13_16_full_output.md              ← combined step14 + step15
cache/{TICKER}/handoff_step13_16.json
cache/{TICKER}/{ticker}_forecast_params_forecast_output.json
cache/{TICKER}/{ticker}_valuation_params_valuation_output.json
cache/{TICKER}/valuation_analysis_audit.json         ← NEW v3.0: validation result

# Scenarios
cache/{TICKER}/step17_full_output.md
cache/{TICKER}/handoff_step17.json
```

### Assembly Rule for Steps 5/6/7:

For each of these steps, the HTML report section is constructed as:
```html
<!-- Step 5 section -->
<section id="step5">
  <h2>利润表分析 (Income Statement)</h2>

  <!-- Tables: directly embed from step5_tables.html -->
  {contents of step5_tables.html}

  <!-- Analysis: convert step5_analysis.md to HTML paragraphs -->
  <div class="analysis-text">
    {contents of step5_analysis.md, converted from markdown to HTML}
  </div>
</section>
```

**Do NOT re-build tables from stepN_data.json.** The tables in `stepN_tables.html` are the source of truth.

### Report Design Rules:
遵循: executors/report-design-spec.md

语言: 遵循 GLOBAL LANGUAGE RULE — 分析文字用中文，金融术语 (GAAP PE, FCF, EBITDA, Revenue) 保留英文

### CRITICAL — DCF 10-Year Projection Table (完整版)

从 valuation_output.json → dcf_model → projection_table 读取全部 10 行，逐年展示:

```html
<table>
  <tr><th>Year</th><th>Revenue ($B)</th><th>Growth%</th><th>FCF ($B)</th><th>FCF Margin%</th><th>Discount Factor</th><th>PV(FCF) ($B)</th></tr>
  <tr><td>FY+1E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+2E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+3E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+4E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+5E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+6E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+7E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+8E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+9E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr><td>FY+10E</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
  <tr class="highlight-row"><td colspan="6">Terminal Value (Gordon Growth)</td><td>$XX.XB</td></tr>
  <tr class="highlight-row"><td colspan="6">Total Enterprise Value</td><td>$XX.XB</td></tr>
</table>

<!-- Then the equity bridge -->
<table>
  <tr><td>Enterprise Value</td><td>$XX.XB</td></tr>
  <tr><td>+ Cash</td><td>$X.XB</td></tr>
  <tr><td>- Debt</td><td>$X.XB</td></tr>
  <tr><td>= Equity Value</td><td>$XX.XB</td></tr>
  <tr><td>/ Shares</td><td>XX.XM</td></tr>
  <tr class="highlight-row"><td><strong>DCF Per Share</strong></td><td><strong>$XXX</strong></td></tr>
</table>
```

**禁止** 将 Year 1-5 和 Year 6-10 合并为两行汇总。必须逐年展示全部 10 年。

### Report Sections (完整顺序):
1. Banner — Ticker, name, date, price
2. KPI Strip — 8 metrics grid (Price, LTM EPS, PE, FCF Yield, Health, Moat, Market Cap, EV)
3. TOC — clickable anchors
4. Step 0 — Data confirmation summary
5. Steps 1-2 — Business profile + revenue structure
6. Step 3 — Moat analysis (5 dimensions)
7. Step 4 — Pros & Cons
8. Step 5 — IS 10yr table + CAGR + PE channel + trend analysis
9. Step 6 — BS 10yr table + ratios + DuPont + leverage diagnosis
10. Step 7 — CF 10yr table + FCF triple-def + capital allocation + FCF/Share
11. Step 8 — Cross-check (articulation + health scorecard)
12. Steps 9-12 — Forecast parameter summary + 5yr master table (Base) + Bear/Bull comparison
13. Step 12.5 — WACC
14. Step 13-16 — PE per-year table + **DCF 10-year projection table (逐年)** + equity bridge + EV/EBITDA + blended + sanity gates
15. Step 17 — Scenario analysis (Bull/Base/Bear) + total return + recommendation
16. Charts — ECharts (Rev/EPS trajectory, PE channel, scenario comparison)
17. Audit section — (injected by validate_report.py)
18. Footer — version, data source, disclaimer

保存: cache/{TICKER}/{TICKER}_report.html

---

## PHASE 7: VALIDATION (Main Thread)

```bash
python scripts/validate_report.py {TICKER}
```

- **21/21 PASS** → 完成，告知用户
- **Any FAIL** → 读取 report_audit.json 定位错误 → 修正 HTML → 重跑 validate_report.py → 循环直到 ALL PASS

最终输出给用户:
```
{TICKER} 分析完成!
报告: cache/{TICKER}/{TICKER}_report.html
审计: 21/21 PASS
投资结论: [RECOMMENDATION] | 预期年化回报: X.X%
```

---

## ERROR HANDLING

| 错误 | 处理 |
|------|------|
| FMP 数据缺失 | 停止，提示用户导入 |
| Python prepare script 失败 | 打印错误，尝试修复 |
| Subagent 未保存 handoff | 检查文件是否存在，不存在则重跑该 subagent |
| forecast_engine.py 失败 | 检查参数 JSON 格式，修正后重跑 |
| valuation_engine.py 失败 | 同上 |
| validate_report.py FAIL | 定位错误源，修正 HTML，重跑 |

---

## ANTI-PATTERNS (禁止)

```
✗ 跳过 subagent 直接在主线程写所有分析
  → context overflow → 分析被压缩

✗ subagent 不保存 handoff 文件
  → 后续 phase 无数据

✗ 报告中凭记忆填数字
  → 必须从 JSON 文件读取

✗ DCF 表合并为 Stage 1 / Stage 2 两行
  → 必须展示全部 10 年逐行

✗ 分析只有表格没有文字
  → 每个 Step 的 ANALYSIS ZONE 必须有实质性分析 (≥3 句)

✗ Bull/Bear 叙事没有 EC 引用
  → generic narrative 不接受

✗ (v2.0 NEW) B1/B2/B3 subagent 输出包含表格
  → subagent 只写分析文字，表格来自 stepN_tables.html

✗ (v2.0 NEW) 报告中重新从 stepN_data.json 建表
  → 必须嵌入 stepN_tables.html 的预渲染内容

✗ (v2.0 NEW) B1/B2/B3 串行执行
  → 必须并行 (3个 Agent tool call 在同一个 response)

✗ (v3.0 NEW) Steps 13-16 在同一个 subagent 中执行
  → 必须拆分为 4 calls (fill params → engine||industry → interpret → validate)

✗ (v3.0 NEW) Call 3 (industry) 等待 engine 完成
  → Call 3 不需要 engine output，必须与 engine 并行

✗ (v3.0 NEW) Call 4 (interpret) 在 engine 完成前运行
  → Call 4 必须读取 valuation_output.json，依赖 engine

✗ (v3.0 NEW) 跳过 validate_valuation_calls.py
  → 必须在 Phase 4e 检查 step14 + step15 质量
```

---

## SUBAGENT QUALITY CHECKLIST

### For B1/B2/B3 (analysis-only subagents):
```
□ stepN_analysis.md 存在且 >300 字?
□ handoff_stepN.json 存在且 JSON 合法?
□ stepN_analysis.md 中不包含任何 markdown table (| --- | 格式)?
□ 包含 EC citations (如 earnings call 数据可用)?
□ 有明确的结论/判断 (不只是描述)?
```

### For other subagents (A, B4, C1, D):
```
□ handoff_stepN.json 存在且 JSON 合法?
□ stepN_full_output.md 存在且 >500 字?
□ 关键数值与 stepN_data.json 一致?
□ ANALYSIS ZONE 有实质性分析 (不只是表格)?
```

### For v3.0 valuation subagents (C2, C3, C4):
```
C2 (fill params):
□ {ticker}_valuation_params.json 存在且 JSON 合法?
□ active models 与 routing config 一致?
□ 每个 judgment param 有 _justification?

C3 (industry analysis):
□ step14_industry_analysis.md 存在且 >500 words?
□ paragraph count = len(required_analysis)?
□ 每段有 ≥1 specific number?
□ 无 markdown table?

C4 (model interpretation):
□ step15_model_interpretation.md 存在且 >300 words?
□ Per-Model Commentary 存在?
□ Valuation Synthesis 存在且 ≥4 sentences?
□ ≥1 EC citation?
□ handoff_step13_16.json 存在且有 required fields?
```

**自动验证**: Phase 4e 运行 `python scripts/validate_valuation_calls.py {TICKER}` 自动检查以上项目。

如果任何一项 = NO → 要求 subagent 补完或重跑。
