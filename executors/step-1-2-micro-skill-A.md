# MICRO-SKILL A — Business Model & Revenue Structure
# Pipeline Position: 1 of 3
# Covers: Step 1 + Step 2 ONLY
# Version: v9.0

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL (HARD LIMIT — 3 FILES ONLY):
  1. cache/{TICKER}/profile.json
  2. cache/{TICKER}/revenue_product_segments.json
  3. cache/{TICKER}/revenue_geo_segments.json

FORBIDDEN INPUTS THIS CALL:
  - financial_growth.json       → Reserved for Micro-C
  - key_metrics_annual.json     → Reserved for Micro-B
  - moat_benchmark.json         → Reserved for Micro-B
  - grades_consensus.json       → Reserved for Micro-C
  - 10-K full text              → NOT needed here

OUTPUT CONTRACT:
  → This call produces EXACTLY: 1 business profile table + 3 revenue tables + 1 summary JSON.
  → ZERO prose paragraphs permitted as substitutes for table rows.
  → Missing data fields → render cell as: N/A
  → Final output must include the HANDOFF JSON block (see Completion Gate).

LANGUAGE:
  用中文写所有分析文字和描述（business_model_zh, plain-language analogy 等），平实直白。
  金融术语（Revenue, GM, OM, CAGR, TAM）保留英文不翻译，但解释用中文。
  表格 header 和 HANDOFF JSON key/value 仍用英文。

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating any output, confirm internally:
  LOCK-A1: Step 1 output → single Markdown table only. No prose.
  LOCK-A2: Step 2A output → segment revenue Markdown table only.
  LOCK-A3: Step 2B output → geographic Markdown table only.
  LOCK-A4: Step 2C output → concentration risk Markdown table only.
  LOCK-A5: Am I about to write a prose paragraph? → STOP. Convert to table row.

If any lock fails → abort current output block and restart in correct format.

---

## STEP 1: COMPANY TYPE + BUSINESS DEFINITION

### 1a — Classify Company Type
Read profile.json → description field only.
Assign exactly ONE type from this list:
  SaaS/Software | Semiconductor | Platform/Marketplace | Hardware/Device |
  Alternative Asset Manager | REIT | Consumer Staples | Industrial/Manufacturing |
  Healthcare/Pharma | Energy | Financial Services | Other:[specify]

### 1b — One-Line Definition
Template (max 25 words, mandatory):
  "[Company] is a [business model] serving [customer segment] via [primary revenue mechanism]"
  NO adjectives without an attached data point from profile.json.

### 1c — Plain-Language Analogy (English)
Exactly 2 sentences:
  Sentence 1: "Think of it as [analogy]."
  Sentence 2: Concrete customer use case + #1 revenue driver % attached.

### 1c-zh — 大白话商业模式（中文，必填）
用3-4句中文，像跟朋友解释"这公司怎么赚钱的"。
要求：
  - 不用任何英文专业术语（SaaS、E&S、P&C 等必须翻译或解释）
  - 说清楚：卖什么 → 卖给谁 → 怎么赚钱 → 为什么别人抢不走
  - 用具体数字（营收占比、客户数、市占率等）
  - 语气像聊天，不像研报

示例（保险公司）：
  "这家公司专门做别人不愿意做的保险——比如建筑工地出事故、特种化学品泄漏这类风险高、但也收费高的生意。它靠自己开发的技术系统，运营成本比同行低了10个百分点，相当于每收100块保费比对手多赚10块。全美这类特殊保险市场大概占整个财产险的15%，而且份额还在扩大。"

### 1d — Retention/Lock-in Metric
State ONE quantifiable metric only. Acceptable formats:
  "Net Revenue Retention Rate: [X]%"
  "Average Contract Length: [X] years"
  "Customer Churn Rate: [X]%"
  "Installed Base: [X]M units with [Y]-year avg replacement cycle"
  NOT acceptable: "strong brand loyalty" / "customers depend on platform" → these are REJECTED.

### OUTPUT TABLE — STEP 1

| Attribute | Analytical Output |
| :--- | :--- |
| **Company Name & Ticker** | {FULL_NAME} ({TICKER}) |
| **Classification Type** | [from approved list] |
| **One-Line Definition** | [<=25 words, template-compliant] |
| **Plain-Language Analogy** | [2 sentences only] |
| **Primary Revenue Driver** | [Segment name] — ~[X]% of total revenue (FY[YEAR]) |
| **Retention / Lock-in Metric** | [Named metric]: [Value] |

---

## STEP 2: REVENUE STRUCTURE LAYERING

### 2A — Product/Segment Layering
Source: revenue_product_segments.json

For each segment, execute in order:
  1. Extract latest annual revenue ($M)
  2. Calculate % of total
  3. Calculate 3-Yr CAGR: (Latest / 3yr-ago) ^ (1/3) - 1
     → Only 2 years available: use 2-yr CAGR, append "(2yr)"
     → Only 1 year available: render "N/A (insufficient history)"
  4. Classify revenue type:
     Recurring   = subscription / SaaS / maintenance / licensing renewals
     Project     = consulting / implementation / one-time services
     License     = perpetual software / one-time IP
     Hardware    = device sales / product shipments
     Other       = [specify]
  5. Stability Score (1-10) — assign based ONLY on these anchors:
     9-10 = Multi-year contracted recurring, >90% retention, NRR >110%
     7-8  = Recurring but with meaningful churn risk or pricing pressure
     5-6  = Mix of recurring and transactional, moderate visibility
     3-4  = Mostly project/license, lumpy, low forward visibility
     1-2  = Entirely transactional/spot, no backlog or contracted pipeline

| Revenue Segment | Revenue ($M) | % of Total | Revenue Type | 3-Yr CAGR (%) | Stability (1-10) |
| :--- | ---: | ---: | :--- | ---: | :---: |
| [Segment 1] | | | | | |
| [Segment 2] | | | | | |
| [Segment 3] | | | | | |
| **TOTAL** | | **100%** | — | — | — |

### 2B — Geographic Revenue Split
Source: revenue_geo_segments.json

Concentration flags (hard-coded, non-negotiable):
  RED FLAG    = single geography >70% of revenue
  WATCH       = single geography 50-70% of revenue
  DIVERSIFIED = no single geography >50%

| Region | Revenue ($M) | % of Total | Flag |
| :--- | ---: | ---: | :---: |
| [Region 1] | | | |
| [Region 2] | | | |
| [Region 3] | | | |
| **TOTAL** | | **100%** | |

### 2C — Concentration Risk Summary

| Risk Type | Detail | Flag |
| :--- | :--- | :---: |
| Single Customer | [Name or "Not disclosed"] — [X]% of revenue | [flag] |
| Geographic | [Top region] — [X]% of revenue | [flag] |
| Recurring Revenue % | [X]% of total revenue is recurring/contracted | — |

---

## COMPLETION GATE — MANDATORY HANDOFF JSON

After all tables are output, append this block exactly:

---
[MICRO-A COMPLETE]
Files consumed: profile.json | revenue_product_segments.json | revenue_geo_segments.json

HANDOFF_JSON:
{
  "ticker": "{TICKER}",
  "business_type": "[TYPE]",
  "business_model": "[1c English plain-language analogy, 2 sentences]",
  "business_model_zh": "[1c-zh 中文大白话商业模式, 3-4句]",
  "primary_segment": "[SEGMENT NAME]",
  "primary_segment_pct": [X],
  "recurring_revenue_pct": [X],
  "top_geography": "[REGION: X%]",
  "geo_flag": "[flag]",
  "customer_concentration_flag": "[flag]",
  "stability_score_avg": [X.X]
}

→ Pass HANDOFF_JSON to Micro-B. Do NOT proceed to moat scoring in this call.
---
