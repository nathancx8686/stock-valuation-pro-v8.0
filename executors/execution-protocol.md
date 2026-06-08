# Execution Protocol — 分析执行与报告生成标准流程
# Version: v10.0
# Purpose: 确保每个Step完整执行，报告不丢失任何分析内容

---

## 核心原则

```
1. 分析 ≠ 报告 — 先完整执行分析，再从结果生成报告
2. 每个Step的分析结果必须落盘为JSON — 不依赖context记忆
3. 报告是HANDOFF文件的"可视化" — 不做新分析，只做排版
4. 一次对话只执行2-3个Step — 防止压缩导致丢失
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
  ├── step18_validation.log    ← Step 18 输出 (validate_pipeline.py 验证结果)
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

## 执行分批策略

### Batch 1: 数据准备 + 定性分析
```
用户指令: "分析 {TICKER}，执行 Step 0 + Steps 1-4"

执行内容:
  Step 0: 读取缓存, 计算LTM, 输出确认表 → 保存 handoff_step0.json
  Step 1-2: 公司定义, 营收结构 →
  Step 3: 护城河5维度 →              保存 handoff_step1_4.json
  Step 4: 3 Pros + 3 Cons →          保存 step1_4_full_output.md

落盘后告知用户: "Batch 1 完成，已保存 handoff_step0.json + handoff_step1_4.json"
```

### Batch 2: 利润表 + 资产负债表
```
用户指令: "继续 Step 5 + Step 6"

执行前: 读取 handoff_step0.json (获取LTM数据)
  Step 5: 完整27步执行 → 保存 handoff_step5.json + step5_full_output.md
  Step 6: 完整执行 → 保存 handoff_step6.json + step6_full_output.md

落盘后告知用户: "Batch 2 完成"
```

### Batch 3: 现金流 + 交叉验证
```
用户指令: "继续 Step 7 + Step 8"

执行前: 读取 handoff_step5.json + handoff_step6.json
  Step 7: 完整执行 → 保存 handoff_step7.json + step7_full_output.md
  Step 8: 读取所有前序HANDOFF → 保存 handoff_step8.json + step8_full_output.md
```

### Batch 4: 预测 + WACC
```
用户指令: "继续 Step 9-12b + Step 12.5"

执行前: 读取 handoff_step5/6/7/8.json
  Step 9-12b: LLM填参数 → forecast_engine.py → sanity check
    → 保存 {ticker}_forecast_params.json (输入)
    → 保存 {ticker}_forecast_params_forecast_output.json (Python输出)
    → 保存 handoff_step9_12.json + step9_12_full_output.md
  Step 12.5: WACC计算 → 保存 handoff_step12_5.json
```

### Batch 5: 估值 + 情景
```
用户指令: "继续 Step 13-16 + Step 17"

执行前: 读取所有前序HANDOFF
  Step 13前置: 公司类型→权重 → 保存 handoff_step13_pre.json
  Step 13-16: LLM填参数 → valuation_engine.py → sanity gates
    → 保存 {ticker}_valuation_params.json
    → 保存 {ticker}_valuation_params_valuation_output.json
    → 保存 handoff_step13_16.json + step13_16_full_output.md
  Step 17: 情景+总回报+结论 → 保存 handoff_step17.json

### Batch 5b: Pipeline验证 + 报告
用户指令: "Step 18 验证 + 生成报告"
  Step 18: python validate_pipeline.py {TICKER}
    → ALL PASS: 继续生成报告
    → FAIL: 定位问题，修正参数，重跑受影响步骤
```

### Batch 6: 报告生成
```
用户指令: "生成报告"

执行:
  1. 读取所有 handoff_stepN.json + stepN_full_output.md
  2. 读取 forecast_output.json + valuation_output.json
  3. 组装 HTML (不做新分析，只排版)
  4. 保存 {TICKER}_report.html
  5. 浏览器打开
```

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

## 用户快速指令参考

```
完整分析 (推荐5-6轮对话):
  第1轮: "分析 AAPL，Step 0 + Steps 1-4"
  第2轮: "继续 Step 5 + Step 6"
  第3轮: "继续 Step 7 + Step 8"
  第4轮: "继续 Step 9-12b + Step 12.5"
  第5轮: "继续 Step 13-16 + Step 17"
  第6轮: "Step 18 验证 + 生成报告"

快速模式 (3轮):
  第1轮: "分析 AAPL，快速模式 Step 0-4"
  第2轮: "继续 Step 5-8 (合并)"
  第3轮: "继续 Step 9-18 + 生成报告"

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
