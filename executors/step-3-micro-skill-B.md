# MICRO-SKILL B — Moat Assessment Matrix
# Pipeline Position: 2 of 3
# Covers: Step 3 ONLY
# Version: v10.0 (20-point scale per dimension, total /100)
# Framework Reference: executors/moat-scoring-framework.md

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL (HARD LIMIT — 3 FILES + 1 JSON BLOCK):
  1. cache/{TICKER}/key_metrics_annual.json
  2. cache/moat_benchmark.json
  3. cache/{TICKER}/earnings_call_summary.json (if available)
  4. HANDOFF_JSON from Micro-A output (paste inline)

FORBIDDEN INPUTS THIS CALL:
  - profile.json               → Already consumed by Micro-A
  - revenue_product_segments   → Already consumed by Micro-A
  - financial_growth.json      → Reserved for Micro-C
  - grades_consensus.json      → Reserved for Micro-C
  - 10-K full text             → NOT needed for moat scoring

OUTPUT CONTRACT:
  → This call produces EXACTLY: 1 moat matrix table (5 dimensions + total row).
  → ZERO progress bars, visual meters, emoji score displays, or HTML elements.
  → Every score MUST be preceded by the 3-Step Scoring Process (Anchor → Adjust → Validate).
  → Score without completed scoring process = INVALID OUTPUT. Regenerate.
  → Final output must include HANDOFF_JSON_B block.

LANGUAGE:
  用中文写所有分析文字（Evidence, Counter-evidence, Verdict 的内容），平实直白。
  金融术语（switching cost, network effect, ROIC, GM）保留英文不翻译，但解释用中文。
  表格 header、评分（0/1/2）和 HANDOFF JSON key/value 仍用英文。

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating any output, confirm internally:
  LOCK-B1: Am I about to draw a progress bar or visual meter? → HARD STOP. Forbidden.
  LOCK-B2: Did I complete the 3-Step Scoring Process BEFORE assigning each score? → If NO, run it first.
  LOCK-B3: Does every score have both "Why NOT Higher" and "Why NOT Lower" fields populated? → Required.
  LOCK-B4: Am I using a generic qualifier (e.g., "strong brand", "facing headwinds")
           without an exact metric from key_metrics_annual.json? → REJECTED. Replace with data.
  LOCK-B5: Is my output a single Markdown table? → YES required. No prose substitution.
  LOCK-B6: Did I cite an anchor company for each dimension? → Required.
  LOCK-B7: Did I cite at least 1 management quote from earnings_call_summary.json
           as evidence for a moat dimension? → Required (if transcript available).
           Acceptable: CEO/CFO statement about competitive advantage, pricing power,
           customer retention, or platform stickiness. Must include quarter reference.

TEMPERATURE INSTRUCTION:
  Execute this step at maximum analytical rigor.
  Speculation without a linked metric from key_metrics_annual.json or moat_benchmark.json
  is forbidden. If data is missing, write: "N/A — insufficient data" in that cell.

---

## SCORING SYSTEM: /20 PER DIMENSION, TOTAL /100

> IMPORTANT: Full scoring criteria, anchor tables, and examples are in:
> `executors/moat-scoring-framework.md`
> You MUST reference that file's anchor tables when assigning scores.

### Score Bands (per dimension)

| Band | Score Range | Definition |
|:---|:---:|:---|
| NO MOAT | 0-5 | No barrier, free entry, commoditized |
| MODERATE | 6-12 | Friction exists but surmountable (capital/time/learning curve) |
| STRONG | 13-17 | Significant barrier, 3+ years or >$1B to replicate |
| ELITE | 18-20 | Nearly insurmountable, only 1-3 companies globally |

### Total Score Classification

| Total (/100) | Grade | Valuation Implication |
|:---:|:---|:---|
| 80-100 | ELITE MOAT | PE premium 30%+ vs industry median |
| 60-79 | STRONG MOAT | PE premium 10-30% |
| 40-59 | MODERATE MOAT | Valuation neutral, track industry |
| 20-39 | WEAK MOAT | PE discount 10-20% |
| 0-19 | NO MOAT | PE discount 20%+ or DCF-only |

---

## STEP 3: MOAT ASSESSMENT — 3-STEP SCORING PROCESS

For EACH of the 5 dimensions, execute:

### STEP 1: Determine Base Band

Using the anchor table in `moat-scoring-framework.md`, identify which band (NO/MODERATE/STRONG/ELITE) the company falls into. Cite the closest anchor company.

### STEP 2: Position Within Band

Compare against the anchor companies above and below in the table. Pick the base score.

### STEP 3: Apply Modifiers (±1-2, cannot cross band boundary)

| Modifier | +1 | +2 | -1 | -2 |
|:---|:---|:---|:---|:---|
| **Trend (3yr)** | Core metric improving 100-300bps | Improving >300bps | Declining 100-300bps | Declining >300bps |
| **Evidence Strength** | Direct quantified data | Multi-source cross-verified | Indirect inference only | No quantifiable evidence |
| **Durability** | Self-reinforcing (flywheel) | Exponentially growing | Capital can erode in 3-5yr | Currently being eroded |

Final score = Base ± Modifiers (capped at band boundary)

---

### The 5 Moat Dimensions

**Dimension 1: Switching Cost** — How much does it cost customers to leave?
  Key metrics: NRR, churn rate, contract length, migration complexity, replacement cycle
  Anchor reference: SAP(20) > Oracle(18) > MSFT O365(16) > AAPL(14) > Salesforce(12) > Slack(10) > Spotify(8)

**Dimension 2: Network Effect** — Does each new user make the product more valuable for existing users?
  Key metrics: DAU/MAU, platform participants (both sides), user growth acceleration, cold-start barrier
  Anchor reference: Visa(20) > Google(18) > App Store(16) > Meta(14) > YouTube(12) > AAPL Dev Eco(10) > Netflix(8)

**Dimension 3: Cost Advantage** — Can you produce at lower cost than competitors?
  Key metrics: GM vs peers, proprietary process/resource, utilization rate, vertical integration savings
  Anchor reference: Aramco(20) > TSMC(18) > Amazon Logistics(16) > AAPL Silicon(14) > Toyota(12) > Samsung(10)

**Dimension 4: Intangible Assets** — Do brand/IP/licenses create verified pricing power?
  Key metrics: ASP premium vs peers, brand loyalty %, patent revenue, regulatory barriers
  Anchor reference: Moody's(20) > Hermes(18) > AAPL(16) > Qualcomm(14) > Nike(12) > Intel(10)

**Dimension 5: Scale Economy** — Does scale translate into improving unit economics?
  Key metrics: GM level + trend, ROIC, R&D/Rev efficiency, incremental margin, Rev/Employee
  Anchor reference: Visa(20) > Google(18) > Adobe(16) > AVGO(14) > AAPL(12) > Intel(10)

---

### OUTPUT TABLE — STEP 3

| Moat Dimension | Score (/20) | Band | Key Metric (from data) | Why NOT Higher | Why NOT Lower | 3-Yr Trend | Anchor Comparison |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **Switching Cost** | /20 | [band] | [metric: value] | [specific cap] | [specific floor] | [trend] | vs [Anchor] |
| **Network Effect** | /20 | [band] | [metric: value] | [specific cap] | [specific floor] | [trend] | vs [Anchor] |
| **Cost Advantage** | /20 | [band] | [metric: value] | [specific cap] | [specific floor] | [trend] | vs [Anchor] |
| **Intangible Assets** | /20 | [band] | [metric: value] | [specific cap] | [specific floor] | [trend] | vs [Anchor] |
| **Scale Economy** | /20 | [band] | [metric: value] | [specific cap] | [specific floor] | [trend] | vs [Anchor] |
| **TOTAL** | **/100** | **[Grade]** | — | — | — | **Overall** | — |

### Peer Benchmark Comparison

| Company | Total Score (/100) | Strongest Dimension | Weakest Dimension |
| :--- | :---: | :--- | :--- |
| {TICKER} (subject) | [X]/100 | [Dimension: X/20] | [Dimension: X/20] |
| [Benchmark 1] | [X]/100 | [Dimension] | [Dimension] |
| [Benchmark 2] | [X]/100 | [Dimension] | [Dimension] |

---

## COMPLETION GATE — MANDATORY HANDOFF JSON

---
[MICRO-B COMPLETE]
Files consumed: key_metrics_annual.json | moat_benchmark.json | Micro-A HANDOFF_JSON
Scoring process executed: [5/5] dimensions, each with 3-Step Process

HANDOFF_JSON_B:
{
  "ticker": "{TICKER}",
  "moat_total_score": [X],
  "moat_grade": "[ELITE/STRONG/MODERATE/WEAK/NONE]",
  "moat_breakdown": {
    "switching_cost": [0-20],
    "network_effect": [0-20],
    "cost_advantage": [0-20],
    "intangible_assets": [0-20],
    "scale_economy": [0-20]
  },
  "moat_vs_peer_median": "[+X pts above / -X pts below]",
  "strongest_dimension": "[Dimension: X/20]",
  "weakest_dimension": "[Dimension: X/20]",
  "overall_moat_trend": "[Strengthening/Stable/Weakening]",
  "valuation_implication": "[PE premium/discount X% vs industry]",
  "gross_margin_ttm": [X.X],
  "key_metrics_snapshot": {
    "revenue_growth_3yr_cagr": [X.X],
    "gross_margin_pct": [X.X],
    "operating_margin_pct": [X.X],
    "fcf_margin_pct": [X.X],
    "roic_pct": [X.X]
  }
}

→ Pass HANDOFF_JSON_B (+ Micro-A HANDOFF_JSON) to Micro-C. Do NOT proceed to pros/cons in this call.
---
