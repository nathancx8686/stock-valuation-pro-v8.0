# STEP 14: TYPE-SPECIFIC INDUSTRY ANALYSIS
# Pipeline Position: Step 14 of 18 (Valuation — Call 3 of 4, PARALLEL with engine)
# Version: v11.0
# Scope: ONLY write industry analysis prose. No tables. No model math.

---

## WHAT THIS CALL DOES

Write 6-7 paragraphs addressing the required_analysis points from routing config.
This runs IN PARALLEL with valuation_engine.py — it does NOT need engine output.

## DATA INPUTS (minimal — keeps context small)

1. cache/{TICKER}/step0_data.json → company_type, LTM financials, profile
2. cache/{TICKER}/handoff_step13_pre.json → required_analysis list, peers
3. cache/{TICKER}/handoff_step1_4.json → moat, pros/cons, business model
4. cache/{TICKER}/earnings_call_summary.json (if exists)
5. cache/{TICKER}/handoff_step5.json → margins, growth rates (summary only)
6. cache/{TICKER}/handoff_step7.json → FCF, OCF/NI, capital allocation (summary only)

DO NOT READ: forecast_output.json, valuation_output.json, full 10yr data files.
Keep input context under 3K tokens.

## LANGUAGE

用中文写分析，平实直白，像跟懂投资的朋友聊天。
短句优先。说"竞争格局在恶化"而不是"competitive dynamics are deteriorating"。
金融术语（EV/EBITDA, TAM, ROIC, PE）保留英文不翻译，但解释要用中文讲清楚含义。

## MINDSET — Think Like an Analyst, Not a Template Filler

Before writing each paragraph, ask yourself THREE questions internally:
1. **So what?** — Why does this data point matter for the stock's future value?
2. **Compared to what?** — Is this good/bad relative to peers, history, or industry norms?
3. **What could go wrong?** — What would invalidate this conclusion?

Write as if you're explaining to a portfolio manager why they should care.
Do NOT just restate numbers from the JSON — that's description, not analysis.

**Bad**: "Combined ratio improved from 82% to 78%, a 400bp improvement."
**Good**: "Combined ratio compressed 400bp to 78%, now 1000bp below specialty avg ~88%. This isn't just disciplined underwriting — KNSL is cherry-picking E&S lines where pricing power is strongest. The risk: if catastrophe losses normalize from the unusually benign 2024-25 seasons, the gap could narrow by 200-300bp."

## RULES

- Write ONLY analytical prose. Zero tables. Zero JSON.
- Each required_analysis point = 1 paragraph of 3-5 sentences.
- Every paragraph must cite at least 1 specific number from the data.
- If earnings call data available, cite at least 2 EC quotes across all paragraphs.
- If data is insufficient for a point, state what's missing + give best assessment.
- Total output: 500-800 words.
- Every paragraph must answer "so what?" — pure description without judgment is not analysis.

## EXECUTION

1. Read step0_data.json → get company_type.routing.required_analysis
2. Read handoff_step13_pre.json → get required_analysis (confirmed list)
3. For EACH required_analysis point, write 1 paragraph:

### Output Template:

```markdown
# Industry Analysis: {company_type_label}

## 1. {required_analysis_point_1_title}

{3-5 sentences. Cite specific numbers. Reference EC if available.
Example: "Combined ratio improved from 82.3% in FY2023 to 78.1% in FY2025,
a 420bp improvement driven by disciplined underwriting. [EC Q1'26 CEO]:
'We continue to see favorable rate trends in excess & surplus lines.'
This positions KNSL below the specialty insurance avg of ~88%..."}

## 2. {required_analysis_point_2_title}

{3-5 sentences...}

## 3. ...

... (all 6-7 points)
```

## OUTPUT

Save to: `cache/{TICKER}/step14_industry_analysis.md`
No HANDOFF JSON needed — this feeds directly into report assembly.

## SELF-CHECK (before saving)

Count your paragraphs. Must equal len(required_analysis).
Count your words. Must be >= 500.
Check: every paragraph has >= 1 specific number.
If any check fails → fix before saving.
