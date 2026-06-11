# STEP 15: MODEL INTERPRETATION & VALUATION SYNTHESIS
# Pipeline Position: Step 15 of 18 (Valuation — Call 4 of 4, after engine completes)
# Version: v11.0
# Scope: ONLY interpret engine output. No param filling. No industry analysis.

---

## WHAT THIS CALL DOES

Read valuation_output.json and write:
- Per-model commentary (2-3 sentences each)
- Sanity gate interpretation (if any FAIL)
- Valuation synthesis (4-6 sentences)
- Save HANDOFF_STEP13_16

This runs AFTER valuation_engine.py completes. It needs the engine output.

## DATA INPUTS (focused — only engine output + minimal context)

1. cache/{TICKER}/{ticker}_valuation_params_valuation_output.json — ENGINE OUTPUT (primary)
2. cache/{TICKER}/{ticker}_valuation_params.json — params with _justification fields
3. cache/{TICKER}/step0_data.json → current price, company type (for context)
4. cache/{TICKER}/earnings_call_summary.json (if exists, for 1 citation)

DO NOT READ: full 10yr data, forecast params, step5/6/7 data.
Keep input context under 3K tokens.

## LANGUAGE

用中文写分析，平实直白，像跟懂投资的朋友聊天。
短句优先。说"DCF 给出的估值偏低"而不是"DCF yields a conservative valuation"。
金融术语（DCF, PE, EV/EBITDA, WACC, PEG）保留英文不翻译，但解释要用中文讲清楚含义。

## MINDSET — Interpret, Don't Describe

You are not summarizing the JSON. You are answering: "Should I trust this target price?"

For each model, think:
1. **What's driving the number?** — Which single assumption matters most?
2. **Where could the model be wrong?** — What would break it?
3. **Does this match reality?** — Does the market know something we don't?

**Bad**: "DCF model yields $178 per share with TV at 76% of EV."
**Good**: "DCF at $178 implies the market is giving zero credit to Services growth beyond year 5 — terminal FCF margin of 28% assumes no further mix shift. If Services reaches 35% of revenue (vs 25% today), terminal margin could be 31%, pushing DCF to ~$210. The $122 gap between DCF ($178) and PE ($300) is really a debate about whether Apple's margin story is structural or cyclical."

## RULES

- ALL numbers come from valuation_output.json — quote VERBATIM.
- Zero arithmetic. If you need a derived number, it must be in the JSON.
- Write ONLY analytical prose. No tables (report assembly adds tables from JSON).
- Total output: 300-500 words.
- At least 1 EC citation in synthesis.
- Every model commentary must include WHY the number is what it is, not just WHAT it is.

## EXECUTION

### Section A: Per-Model Commentary

For each model in valuation_output.json → active_models, write 2-3 sentences.

**PE Model** (if present):
- Is the PE compression path logical given growth deceleration?
- Dual-path audit: divergence % and source (SBC? M&A? One-time items?)

**DCF Model** (if present):
- TV as % of EV — flag if >85%
- "±0.5% WACC → ±$X/share" (read from JSON sensitivity if available, else estimate from bridge)

**EV/EBITDA Model** (if present):
- Multiple vs historical median and peers — justified?

**DDM** (if present):
- Implied yield at target price vs current yield — does direction make sense?

**P/TBV** (if present):
- Target vs justified P/TBV (from ROE/COE) — premium/discount explanation

**P/FFO** (if present):
- FFO/AFFO gap significance. Current P/FFO vs target — direction

**NAV** (if present):
- Premium/discount to NAV and why

**EV/Revenue** (if present):
- Multiple vs peer group. Path to profitability timeline

**Cash_Runway** (if present):
- Runway adequacy. Cash floor vs current price — implied pipeline value

### Section B: Sanity Gate Interpretation (only if gates ran and any FAIL)

For each FAIL gate, 1-2 sentences:
- Root cause
- Should target adjust? By how much? Or is failure acceptable + why?

### Section C: Valuation Synthesis (MANDATORY, 4-6 sentences)

1. Do models converge or diverge? What does variance tell us?
2. Which model is most reliable for THIS company type and why?
3. Biggest assumption risk to the target price
4. Current price vs target — is the market pricing something we're missing?
5. At least 1 EC quote supporting or challenging the valuation

### Output Template:

```markdown
# Model Interpretation

## Per-Model Commentary

**PE Model**: {2-3 sentences}
**EV/EBITDA Model**: {2-3 sentences}
...

## Sanity Gates
{Only if any FAIL. Otherwise: "All gates PASS."}

## Valuation Synthesis
{4-6 sentences. This is the capstone — most important paragraph.}
```

## OUTPUT

Save to: `cache/{TICKER}/step15_model_interpretation.md`

Save HANDOFF:
```json
// cache/{TICKER}/handoff_step13_16.json
{
  "ticker": "{TICKER}",
  "valuation_date": "YYYY-MM-DD",
  "current_price": 0.00,
  "company_type_id": "...",
  "company_type_int": 0,
  "active_models": ["..."],
  "excluded_models": ["..."],
  "model_prices": {"PE": 0, "EV_EBITDA": 0},
  "blended_target": 0.00,
  "blended_vs_current_pct": 0.0,
  "model_confidence": "MODERATE",
  "model_variance_pct": 0.0,
  "weights_used": {},
  "sanity_gates_overall": "X/6 PASS",
  "scenarios": {
    "bull": {"fy5_target": 0, "annualized_pct": 0},
    "base": {"fy5_target": 0, "annualized_pct": 0},
    "bear": {"fy5_target": 0, "annualized_pct": 0}
  },
  "interest_rate_10yr_ust": 0.0,
  "most_reliable_model": "...",
  "biggest_assumption_risk": "..."
}
```

## SELF-CHECK

- Every number you wrote matches valuation_output.json?
- Synthesis has >= 4 sentences?
- At least 1 EC citation?
- Total words >= 300?
If any NO → fix before saving.
