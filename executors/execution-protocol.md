# Execution Protocol — 分析执行与报告生成标准流程
# Version: v10.0
# Purpose: 确保每个Step完整执行，报告不丢失任何分析内容

---

## 语言规则 (全局，适用于所有 Step)

```
所有分析文字用中文写，平实直白，像跟懂投资的朋友聊天。
短句优先。说"毛利率在改善"而不是"gross margin is improving"。
金融术语保留英文不翻译: EBITDA, FCF, PE, EV, ROIC, WACC, SBC, CapEx, OCF, DCF, PEG, D&A, NI, EPS, GM, OM, NM, TAM, CAGR, DPS, ROE, ROA 等。
但解释要用中文讲清楚含义。
表格 header 和结构化评分可用英文（如 PASS/FAIL, ELITE/SOUND, A/B/C grade）。
Handoff JSON 的 key/value 仍用英文。
```

---

## 核心原则

```
1. 分析 ≠ 报告 — 先完整执行分析，再从结果生成报告
2. 每个Step的分析结果必须落盘为JSON — 不依赖context记忆
3. 报告是HANDOFF文件的"可视化" — 不做新分析，只做排版
4. v10.1 DATA/ANALYSIS split — 表格从 stepN_data.json 引用,
   LLM token 70% 分配给分析写作, 30% 分配给表格格式化
5. 分批执行 — Python做数据后可减少到4批, 每批包含更多分析
```

---

## 文件架构

```
cache/{TICKER}/
  ├── handoff_step0.json       ← Step 0 输出 (TTM数据, 价格, 利率)
  ├── handoff_step1_4.json     ← Steps 1-4 输出 (公司定义, 护城河, 优缺点)
  ├── handoff_step5.json       ← Step 5 输出 (IS 10yr + LTM, CAGR, PE通道, G/NG)
  ├── handoff_step6.json       ← Step 6 输出 (BS, 杠杆, ROIC, 行业路由)
  ├── handoff_step7.json       ← Step 7 输出 (CF, FCF三定义, 资本分配)
  ├── handoff_step8.json       ← Step 8 输出 (勾稽审计, 7-pillar健康评分)
  ├── handoff_step9_12.json    ← Steps 9-12 输出 (5yr预测, bear/bull)
  ├── handoff_step12_5.json    ← Step 12.5 输出 (WACC, Ke, 敏感性)
  ├── handoff_step13_pre.json  ← Step 13前置 (公司类型, 权重, peers)
  ├── handoff_step13_16.json   ← Steps 13-16 输出 (估值, 锚点, 通道)
  ├── handoff_step17.json      ← Step 17 输出 (情景, 总回报, 结论)
  ├── step18_validation.log    ← Step 18a 输出 (validate_pipeline.py 验证结果)
  ├── report_audit.json        ← Step 18b 输出 (validate_report.py 报告数值审计)
  │
  ├── step5_full_output.md     ← Step 5 完整文本输出 (表格+趋势分析+PE推导)
  ├── step6_full_output.md     ← Step 6 完整文本输出
  ├── ...                      ← 每个Step的完整文本
  │
  └── {TICKER}_report.html     ← 最终报告 (从handoff JSON + full_output组装)
```

**两层保存:**
- `handoff_stepN.json` = 结构化数据 (供下游Step和Python引擎消费)
- `stepN_full_output.md` = 完整文本输出 (供报告生成器排版)

---

## 执行分批策略 (v10.1 — Python预算数据后减少批次)

**关键变化**: Python prepare scripts 已预算所有表格数据 (stepN_data.json),
LLM 只需格式化表格 + 写分析。Token 节省 ~50%, 可合并更多 Step 到同一批。

### Batch 1: 数据准备 + 定性分析 (Step 0 + 1-4)
```
用户指令: "分析 {TICKER}，执行 Step 0 + Steps 1-4"

执行前: 运行 Python prepare scripts
  python scripts/step0_prepare.py {TICKER}
  python scripts/step5_prepare.py {TICKER}   ← 提前准备, Batch 2 直接用
  python scripts/step6_prepare.py {TICKER}
  python scripts/step7_prepare.py {TICKER}

执行内容:
  Step 0: 读取 step0_data.json, 确认 → 保存 handoff_step0.json
  Step 1-4: 定性分析 pipeline → 保存 handoff_step1_4.json + step1_4_full_output.md

落盘后告知用户: "Batch 1 完成, 4个 stepN_data.json 已预算"
```

### Batch 2: 三表完整分析 (Step 5 + 6 + 7 + 8)
```
用户指令: "继续 Step 5-8"

执行前: 读取 step5/6/7_data.json (已由 Python 预算)

  Step 5: 格式化 step5_data.json 表格 + 写趋势分析 + PE解读
    → 保存 handoff_step5.json + step5_full_output.md
  Step 6: 格式化 step6_data.json 表格 + 写3条诊断结论
    → 保存 handoff_step6.json + step6_full_output.md
  Step 7: 格式化 step7_data.json 表格 + 写3条CF结论
    → 保存 handoff_step7.json + step7_full_output.md
  Step 8: 读取 step5/6/7 HANDOFF → 勾稽+评分+verdict
    → python scripts/step8_prepare.py {TICKER}
    → 保存 handoff_step8.json + step8_full_output.md

NOTE: 4个Step合并到1批是因为表格来自 JSON, LLM 只写分析。
      如果 context 仍然紧张, 可拆成 Batch 2a(5+6) + Batch 2b(7+8)。
```

### Batch 3: 预测 + WACC + 估值 (Step 9-16)
```
用户指令: "继续 Step 9-16"

执行前: 读取所有前序 HANDOFF

  Step 9-12b: LLM填参数(含sourced justification) → forecast_engine.py → sanity check
    → 保存 forecast_params.json + forecast_output.json
    → 保存 handoff_step9_12.json + step9_12_full_output.md
  Step 12.5: WACC → 保存 handoff_step12_5.json
  Step 13前置: 公司类型→权重 → 保存 handoff_step13_pre.json
  Step 13-16: LLM填参数 → valuation_engine.py → interpretive report
    → 保存 valuation_params.json + valuation_output.json
    → 保存 handoff_step13_16.json + step13_16_full_output.md

NOTE: 预测+估值合并到1批是因为 Python engine 做所有计算,
      LLM 只填参数理由 + 写解读报告。如 context 紧张, 可拆成两批。
```

### Batch 4: 情景 + 验证 + 报告 (Step 17-18 + Report)
```
用户指令: "Step 17-18 + 生成报告"

  Step 17: 情景分析 + 总回报 + 投资结论
    → 保存 handoff_step17.json + step17_full_output.md
  Step 18a: python validate_pipeline.py {TICKER}
    → ALL PASS: 继续生成报告
    → FAIL: 修正后重跑
  Report: 读取所有 handoff + full_output → 组装 HTML
    → 保存 {TICKER}_report.html
  Step 18b: python scripts/validate_report.py {TICKER}     ← 报告数值审计
    → 21项检查: Price, LTM EPS, PE, FCF Yield, PE P50, G/NG Ratio,
      Articulation, Health Class, FY+5E EPS, PE/DCF/EV-EBITDA targets,
      Bull/Base/Bear 5yr targets + annualized returns, 3 cross-step checks
    → ALL PASS: 审计表自动注入报告末尾, 完成
    → FAIL: 定位错误源 → 修正HTML或源数据 → 重跑直到 ALL PASS
    → 输出: report_audit.json + HTML报告内嵌审计section
```

**IMPORTANT**: validate_report.py 是标准流程的一部分,
不是可选项。每次生成报告后必须运行。

---

## HANDOFF JSON 标准格式

每个 handoff 文件必须包含 metadata header:

```json
{
  "_meta": {
    "ticker": "AAPL",
    "step": "step5",
    "generated": "2026-06-07T20:30:00",
    "data_as_of": "LTM ending 2026-03-28",
    "executor_version": "v10.0",
    "batch": 2
  },

  // ... step-specific data fields (per executor output_format)
}
```

---

## Full Output MD 标准格式

每个 stepN_full_output.md 必须包含:

```markdown
# Step N: [Title]
# Ticker: {TICKER}
# Generated: YYYY-MM-DD
# Data as of: LTM ending YYYY-MM-DD

## [Section a output - 完整表格]

## [Section b output - 完整趋势分析]

## [Section c output - 完整PE推导] (if applicable)

---
## HANDOFF_STEPN (saved to handoff_stepN.json)
```

---

## 执行自检规则

每个 Step 完成后，Claude 必须自检:

```
□ 是否对照 executor 的每个编号子步骤都执行了？
□ 输出行数是否接近 executor 模板要求？(如Step 5 ~20行表 + 趋势 + PE推导)
□ HANDOFF JSON 是否已保存到文件？
□ Full output MD 是否已保存到文件？
□ LTM 数据是否使用？(IS/CF最后一列 = LTM)
□ 是否有遗漏的 FORMAT LOCK 自检项？
```

如果任何一项 = NO，**停止并补完**，不继续下一个 Step。

---

## 报告生成器规则

生成 HTML 报告时:

```
1. 逐个读取 cache/{TICKER}/stepN_full_output.md
2. 每个Step的内容 = 对应 full_output.md 的排版，不省略
3. 表格行数 = full_output.md 中的实际行数 (不压缩)
4. 如果某个 full_output.md 不存在 → 报告中标注 "[Step N 未执行]"
5. 数值全部来自 handoff JSON 或 full_output.md → 不凭记忆填写
6. 自检: 报告中每个Step的内容覆盖率 ≥ 90% of full_output.md
```

---

## 一键模式 (推荐, v11.0 — master-orchestrator)

```
用户说: "分析 AAPL" 或 "分析 AAPL，完整报告"

→ 自动调用 executors/master-orchestrator.md
→ 7 Phase 自动执行: 数据验证 → Python准备 → 4个 Subagent (定性/三表/预测估值/情景)
→ 主线程组装 HTML 报告 → validate_report.py 审计
→ 用户只等最终结果
```

## 手动分批模式 (fallback, v10.1)

```
标准模式 (推荐4轮, v10.1):
  第1轮: "分析 AAPL，Step 0 + Steps 1-4"    ← 同时跑 Python prepare scripts
  第2轮: "继续 Step 5-8"                     ← 表格来自 JSON, 专注写分析
  第3轮: "继续 Step 9-16"                    ← 预测+估值合并, Python engine 算
  第4轮: "Step 17-18 + 生成报告"             ← 情景+验证+HTML+报告审计

拆分模式 (6轮, 如 context 紧张):
  第1轮: "分析 AAPL，Step 0 + Steps 1-4"
  第2轮: "继续 Step 5 + Step 6"
  第3轮: "继续 Step 7 + Step 8"
  第4轮: "继续 Step 9-12b + Step 12.5"
  第5轮: "继续 Step 13-16 + Step 17"
  第6轮: "Step 18 验证 + 生成报告"

单步调试:
  "只执行 Step 5，完整输出，保存 HANDOFF"
```

---

## 错误模式 (ANTI-PATTERNS)

```
✗ "分析AAPL，完整0-16步，输出HTML报告"
  → 18个Step + 报告在一次输出 = 必然压缩 = 必然丢失

✗ 执行Step但不保存HANDOFF
  → 后续Step无法引用 → 数据链断裂

✗ 报告中写"根据分析..."但没有对应的full_output.md
  → 报告内容来自记忆/幻觉，不来自实际执行

✗ Step 5只输出表格，跳过趋势分析和PE推导
  → executor有27个子步骤，表格只是5a (6步)，还有5b和5c
```
