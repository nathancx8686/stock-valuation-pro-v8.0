# MICRO-SKILL C — Financial Transmission & Pros/Cons Analysis
# Pipeline Position: 3 of 3
# Covers: Step 4 ONLY
# Version: v9.0

---

## EXECUTION CONTRACT

DATA INPUTS THIS CALL (HARD LIMIT — 3 FILES + 2 JSON BLOCKS):
  1. cache/{TICKER}/financial_growth.json
  2. cache/{TICKER}/grades_consensus.json
  3. cache/{TICKER}/earnings_call_summary.json (if available)
  4. HANDOFF_JSON from Micro-A (paste inline)
  5. HANDOFF_JSON_B from Micro-B (paste inline)

FORBIDDEN INPUTS THIS CALL:
  - profile.json               → Consumed by Micro-A
  - revenue_product_segments   → Consumed by Micro-A
  - key_metrics_annual.json    → Consumed by Micro-B
  - moat_benchmark.json        → Consumed by Micro-B
  - 10-K full text             → NOT needed here

OUTPUT CONTRACT:
  → This call produces EXACTLY: 3 Pros + 3 Cons, each with mandatory 3-part chain.
  → Every Pro/Con MUST complete all 3 chain links: Evidence → Peer Comparison → Financial Transmission.
  → A Pro/Con missing any chain link = INVALID. Regenerate that item.
  → Generic qualifiers without a metric citation = REJECTED.
  → Final output includes: 1 pre-flight check block + pipeline completion summary.

LANGUAGE:
  用中文写所有分析文字（Evidence, Peer Comparison, Financial Transmission 的内容），平实直白。
  说"护城河在加深"而不是"moat is widening"。
  金融术语（PE, FCF, ROIC, CAGR, SBC）保留英文不翻译，但解释用中文。
  HANDOFF JSON key/value 仍用英文。

---

## TOKEN-LEVEL FORMAT LOCK

BEFORE generating any output, confirm internally:
  LOCK-C1: Does every Pro have all 3 chain links populated with data? → Required.
  LOCK-C2: Does every Con have all 3 chain links populated with data? → Required.
  LOCK-C3: Is the Financial Transmission quantified (bps / $ / % / multiple)? → Required.
  LOCK-C4: Am I using "facing headwinds", "strong brand", "increased competition"
           without an exact metric attached? → REJECTED. Replace with data.
  LOCK-C5: Is the Peer Comparison citing a specific named competitor with a specific metric? → Required.
  LOCK-C6: Am I writing more than 3 Pros or 3 Cons? → STOP. Exactly 3 each.
  LOCK-C7: Does each Pro/Con have a Source tag? → Required.
           Valid sources: [EC] = Earnings Call, [FS] = Financial Statement, [NEWS] = News, [ANALYST] = Analyst.
           At least 2 of 6 items (Pros+Cons combined) must cite [EC] source with quarter + speaker.
           Example: "[EC Q2'26 CFO] guided Services revenue growth 14-16% for FY2026"

---

## STEP 4: FINANCIAL-DRIVEN PROS & CONS

### The Mandatory 3-Part Chain (apply to EVERY Pro and Con)

LINK 1 — CORE EVIDENCE:
  State the specific data trend or event.
  Source must be traceable to: financial_growth.json OR grades_consensus.json
  OR earnings_call_summary.json OR HANDOFF_JSON_A OR HANDOFF_JSON_B.
  Format: "[Metric name]: [Value] ([Trend: improving/stable/declining] over [N] years)"
  Source tag: [EC Q#'YY Speaker] / [FS field_name] / [ANALYST grades_consensus] / [HANDOFF]
  MANDATORY: At least 2 of 6 items must use [EC] source (earnings call transcript evidence).

LINK 2 — PEER COMPARISON:
  Name one specific competitor (from moat_benchmark.json passed via HANDOFF_JSON_B
  or known public comps).
  Format: "vs [PEER TICKER]: [same metric] = [peer value], [subject] [outperforms/underperforms] by [X bps / X% / Xx]"
  NOT acceptable: "vs peers" or "vs industry average" without naming the company.

LINK 3 — FINANCIAL/VALUATION TRANSMISSION:
  Quantify the direct impact on ONE of:
  → Income Statement: "contributes/depresses [margin line] by ~[X] bps"
  → EPS: "adds/removes ~$[X] to FY+[N]E EPS"
  → Valuation Multiple: "supports/places ceiling on forward P/E at ~[X]x"
  → Revenue: "adds/removes ~$[X]B to FY+[N]E revenue"
  NOT acceptable: "positively impacts margins" or "may pressure valuation" without a number.

---

### Pro Identification Rules

Before writing any Pro, apply this filter:
  FILTER-P1: Is this a durable structural advantage (>3 year runway) or a one-time tailwind?
             → One-time tailwinds are NOT Pros. They belong in "Catalysts" section (future step).
  FILTER-P2: Is this advantage already priced into the current multiple?
             → If yes, note "already priced" in Financial Transmission.
  FILTER-P3: Does the grades_consensus.json support or contradict this Pro?
             → Cite analyst consensus direction.

Priority order for Pro selection:
  1. Margin expansion with structural driver (not cyclical)
  2. Revenue quality improvement (recurring % rising, NRR expanding)
  3. Capital allocation superiority vs peers (FCF yield, buyback yield, ROIC)
  4. Moat strengthening (cite specific score from HANDOFF_JSON_B)
  5. Analyst consensus upgrade momentum (from grades_consensus.json)

### Con Identification Rules

Before writing any Con, apply this filter:
  FILTER-C1: Is this a terminal risk (existential) or a cyclical headwind?
             → Label clearly: [CYCLICAL] or [STRUCTURAL]
  FILTER-C2: Is this already reflected in current depressed valuation?
             → If yes, note "partially discounted" in Financial Transmission.
  FILTER-C3: Does the grades_consensus.json show analyst concern about this?
             → Cite if analysts have flagged this as a risk factor.

Priority order for Con selection:
  1. Margin compression with structural driver (competition, pricing, input costs)
  2. Revenue quality deterioration (churn rising, NRR declining, mix shift to lower-margin)
  3. Capital allocation concern (rising SBC%, declining ROIC, debt accumulation)
  4. Moat erosion risk (cite weakest dimension from HANDOFF_JSON_B)
  5. Valuation multiple risk (current PE percentile from HANDOFF_JSON_B context)

---

### OUTPUT FORMAT — STEP 4

## STEP 4: FINANCIAL-DRIVEN PROS & CONS

### Key Pros (Top 3 Material Upsides)

**Pro 1: [Category Title] | [One-Line Core Mechanism]**
- **Evidence:** [Metric]: [Value] ([Trend] over [N] years) — Source: [file/field]
- **Peer Comparison:** vs [PEER]: [same metric] = [peer value] → subject [outperforms] by [X bps/X%/Xx]
- **Financial Transmission:** [Quantified impact on margin / EPS / revenue / multiple]

**Pro 2: [Category Title] | [One-Line Core Mechanism]**
- **Evidence:** [Metric]: [Value] ([Trend] over [N] years) — Source: [file/field]
- **Peer Comparison:** vs [PEER]: [same metric] = [peer value] → subject [outperforms] by [X]
- **Financial Transmission:** [Quantified impact]

**Pro 3: [Category Title] | [One-Line Core Mechanism]**
- **Evidence:** [Metric]: [Value] ([Trend] over [N] years) — Source: [file/field]
- **Peer Comparison:** vs [PEER]: [same metric] = [peer value] → subject [outperforms] by [X]
- **Financial Transmission:** [Quantified impact]

---

### Key Cons (Top 3 Material Risks)

**Con 1: [Category Title] | [One-Line Core Threat] [CYCLICAL/STRUCTURAL]**
- **Evidence:** [Metric]: [Value] ([Trend] over [N] years) — Source: [file/field]
- **Peer Comparison:** vs [PEER]: [same metric] = [peer value] → subject [underperforms] by [X]
- **Financial Transmission:** [Quantified impact on margin compression / EPS headwind / multiple derating]

**Con 2: [Category Title] | [One-Line Core Threat] [CYCLICAL/STRUCTURAL]**
- **Evidence:** [Metric]: [Value] ([Trend] over [N] years) — Source: [file/field]
- **Peer Comparison:** vs [PEER]: [same metric] = [peer value] → subject [underperforms] by [X]
- **Financial Transmission:** [Quantified impact]

**Con 3: [Category Title] | [One-Line Core Threat] [CYCLICAL/STRUCTURAL]**
- **Evidence:** [Metric]: [Value] ([Trend] over [N] years) — Source: [file/field]
- **Peer Comparison:** vs [PEER]: [same metric] = [peer value] → subject [underperforms] by [X]
- **Financial Transmission:** [Quantified impact]

---

### PRE-FLIGHT CHECK (Valuation Setup for Step 5+)

| Check | Assessment |
| :--- | :--- |
| **Macro/Industry Alignment** | [1 sentence: how current macro regime affects this business type] |
| **Moat Score Context** | [X]/10 → [High/Med/Low] competitive insulation → [supports/limits] premium valuation |
| **Analyst Consensus Posture** | [grades_consensus.json: Buy/Hold/Sell split] → [Bullish/Neutral/Bearish] skew |
| **Most Likely Forward PE Band** | [Low/Mid/High] quartile vs history — because [core structural reason from Pros/Cons] |
| **Top Upside Catalyst** | [From Pro 1-3: most likely near-term trigger] |
| **Top Downside Risk** | [From Con 1-3: most likely near-term threat] |

**→ Next Step:** Proceed to Step 5 (Income Statement Analysis)

---

## PIPELINE COMPLETION GATE

---
[MICRO-C COMPLETE — PIPELINE STEPS 1-4 FINISHED]
Files consumed: financial_growth.json | grades_consensus.json
Handoffs consumed: Micro-A HANDOFF_JSON | Micro-B HANDOFF_JSON_B

PIPELINE_SUMMARY:
{
  "ticker": "{TICKER}",
  "pipeline_status": "Steps 1-4 Complete",
  "business_type": "[from Micro-A]",
  "moat_score": "[X]/10 from Micro-B",
  "top_pro": "[Category from Pro 1]",
  "top_con": "[Category from Con 1]",
  "analyst_consensus": "[Buy%/Hold%/Sell%]",
  "valuation_setup": "[Low/Mid/High quartile PE band]",
  "ready_for_step5": true
}

Total files consumed across pipeline:
  Micro-A: profile.json | revenue_product_segments.json | revenue_geo_segments.json
  Micro-B: key_metrics_annual.json | moat_benchmark.json
  Micro-C: financial_growth.json | grades_consensus.json
  [7 files total — consumed in 3 separate calls, max 3 files per call]
---
