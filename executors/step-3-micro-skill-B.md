# MICRO-SKILL B — Moat Assessment Matrix
# Pipeline Position: 2 of 3
# Covers: Step 3 ONLY
# Version: v9.0

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL (HARD LIMIT — 2 FILES + 1 JSON BLOCK):
  1. cache/{TICKER}/key_metrics_annual.json
  2. cache/moat_benchmark.json
  3. HANDOFF_JSON from Micro-A output (paste inline)

FORBIDDEN INPUTS THIS CALL:
  - profile.json               → Already consumed by Micro-A
  - revenue_product_segments   → Already consumed by Micro-A
  - financial_growth.json      → Reserved for Micro-C
  - grades_consensus.json      → Reserved for Micro-C
  - 10-K full text             → NOT needed for moat scoring

OUTPUT CONTRACT:
  → This call produces EXACTLY: 1 moat matrix table (5 dimensions + total row).
  → ZERO progress bars, visual meters, emoji score displays, or HTML elements.
  → Every score MUST be preceded by the Logic Gate (Why NOT higher / Why NOT lower).
  → Score without Logic Gate = INVALID OUTPUT. Regenerate.
  → Final output must include HANDOFF_JSON_B block.

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating any output, confirm internally:
  LOCK-B1: Am I about to draw a progress bar or visual meter? → HARD STOP. Forbidden.
  LOCK-B2: Did I run the Logic Gate BEFORE assigning each score? → If NO, run it first.
  LOCK-B3: Does every score have both "Why NOT 2" and "Why NOT 0" fields populated? → Required.
  LOCK-B4: Am I using a generic qualifier (e.g., "strong brand", "facing headwinds")
           without an exact metric from key_metrics_annual.json? → REJECTED. Replace with data.
  LOCK-B5: Is my output a single Markdown table? → YES required. No prose substitution.

TEMPERATURE INSTRUCTION:
  Execute this step at maximum analytical rigor.
  Speculation without a linked metric from key_metrics_annual.json or moat_benchmark.json
  is forbidden. If data is missing, write: "N/A — insufficient data" in that cell.

---

## STEP 3: MOAT ASSESSMENT MATRIX

### Scoring Scale (0 / 1 / 2) — Definitions

| Score | Label | Criteria |
| :---: | :--- | :--- |
| 2 | Strong Moat | Margins OR market share have been completely insulated from peer entry over 3-year trailing period. Must cite specific metric proving insulation. |
| 1 | Moderate Moat | BOTH sides must be argued: what limits it from 2, AND what protects it from 0. Cite one metric for each side. |
| 0 | No Moat | Free entry, commoditized unit economics, or documented rapid market share loss. |

### The 5 Moat Dimensions — Scoring Criteria

**Dimension 1: Switching Cost**
  Score 2 requires: Major technical/infrastructure re-architecture to migrate. Cite integration depth or migration cost data.
  Score 1 requires: Contractual or operational friction exists but migration is financially feasible within 12 months.
  Score 0: Free migration, zero integration dependency, no lock-in evidence.
  Key metrics to check in key_metrics_annual.json: revenue_per_customer, churn_rate, contract_length

**Dimension 2: Network Effect**
  Score 2 requires: Direct, exponential cross-side network effects with documented user growth compounding value.
  Score 1 requires: Indirect or ecosystem-based network effects (e.g., developer ecosystem, partner network).
  Score 0: Linear value scale — adding one more user does not increase value for existing users.
  Key metrics to check: DAU/MAU ratio, platform participant count trends, API call volume

**Dimension 3: Cost Advantage**
  Score 2 requires: Structural or proprietary asset-based cost advantage (exclusive supply contract, owned logistics, unique manufacturing process). NOT just scale.
  Score 1 requires: Scale-driven volume discounts that peers could replicate with sufficient capital.
  Score 0: Price taker in commoditized input markets, no structural cost differentiation.
  Key metrics to check: gross_margin vs peers in moat_benchmark.json, COGS structure

**Dimension 4: Intangible Assets**
  Score 2 requires: Verifiable pricing premium vs direct peers (cite $ or % premium) OR critical patent lock-in with documented licensing revenue or exclusivity.
  Score 1 requires: Recognized brand with moderate pricing power but measurable discount-driven volume dependence.
  Score 0: No brand premium, no IP protection, fully price-competitive.
  Key metrics to check: gross_margin premium vs benchmark, R&D as % of revenue, patent citations

**Dimension 5: Scale Economy**
  Score 2 requires: Gross margin >70% AND expanding over trailing 3 years, demonstrating structural scale superiority.
  Score 1 requires: Gross margin 50-70% with fixed cost dilution occurring but ceiling visible.
  Score 0: Flat or negative unit economics, gross margin <50% or declining.
  Key metrics to check: gross_margin_pct (3-year trend from key_metrics_annual.json)

---

### MANDATORY LOGIC GATE — Run for EACH dimension before scoring

For EACH of the 5 dimensions, explicitly answer:

  GATE-1: What specific metric from key_metrics_annual.json OR moat_benchmark.json
          supports awarding a score above 0?
          → [cite exact field name and value]

  GATE-2: Why is this NOT a 2 (Strong)?
          → [cite specific limitation, competitive threat, or missing criterion]

  GATE-3: Why is this NOT a 0 (None)?
          → [cite specific baseline protection metric]

  GATE-4: Therefore, the score is: [0 / 1 / 2]

Do NOT assign a score before completing all 4 gates.
Do NOT skip gates for any dimension.

---

### OUTPUT TABLE — STEP 3

| Moat Dimension | Score (/2) | Key Metric (from data) | Why NOT 2 | Why NOT 0 | 3-Yr Trend |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **Switching Cost** | /2 | [metric: value] | [specific limitation] | [specific protection] | Strengthening / Stable / Weakening |
| **Network Effect** | /2 | [metric: value] | [specific limitation] | [specific protection] | Strengthening / Stable / Weakening |
| **Cost Advantage** | /2 | [metric: value] | [specific limitation] | [specific protection] | Strengthening / Stable / Weakening |
| **Intangible Assets** | /2 | [metric: value] | [specific limitation] | [specific protection] | Strengthening / Stable / Weakening |
| **Scale Economy** | /2 | [metric: value] | [specific limitation] | [specific protection] | Strengthening / Stable / Weakening |
| **TOTAL** | **/10** | **Benchmark avg: [X]/10** | **Competitive insulation: [High/Med/Low]** | **vs peer median: [+X pts]** | **Overall: [Trend]** |

### Peer Benchmark Comparison
Source: moat_benchmark.json

| Company | Total Moat Score (/10) | Strongest Dimension | Weakest Dimension |
| :--- | :---: | :--- | :--- |
| {TICKER} (subject) | [X]/10 | [Dimension] | [Dimension] |
| [Peer 1] | [X]/10 | [Dimension] | [Dimension] |
| [Peer 2] | [X]/10 | [Dimension] | [Dimension] |

---

## COMPLETION GATE — MANDATORY HANDOFF JSON

---
[MICRO-B COMPLETE]
Files consumed: key_metrics_annual.json | moat_benchmark.json | Micro-A HANDOFF_JSON
Logic Gates executed: [5/5] dimensions

HANDOFF_JSON_B:
{
  "ticker": "{TICKER}",
  "moat_total_score": [X],
  "moat_breakdown": {
    "switching_cost": [0/1/2],
    "network_effect": [0/1/2],
    "cost_advantage": [0/1/2],
    "intangible_assets": [0/1/2],
    "scale_economy": [0/1/2]
  },
  "moat_vs_peer_median": "[+X pts above / -X pts below]",
  "strongest_dimension": "[Dimension]",
  "weakest_dimension": "[Dimension]",
  "overall_moat_trend": "[Strengthening/Stable/Weakening]",
  "gross_margin_ttm": [X.X],
  "key_metrics_snapshot": {
    "revenue_growth_3yr_cagr": [X.X],
    "gross_margin_pct": [X.X],
    "operating_margin_pct": [X.X],
    "fcf_margin_pct": [X.X]
  }
}

→ Pass HANDOFF_JSON_B (+ Micro-A HANDOFF_JSON) to Micro-C. Do NOT proceed to pros/cons in this call.
---
