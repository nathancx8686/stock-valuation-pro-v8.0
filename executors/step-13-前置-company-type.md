# Step 13 前置：公司类型判断与估值方法选择

<instructions>
在选择估值模型前，先判断公司类型。公司类型决定：用PE还是DCF为主、PE合理范围、增速-PE的对应关系。

> **IMPORTANT**: Growth-PE mapping in this step feeds into `executors/pe-valuation-framework.md` SECTION 5.
> The PE range set here becomes the starting anchor for per-year dynamic PE derivation in Step 13a.

**Execute this step BEFORE Step 13a.** The output feeds directly into model selection.
</instructions>

<data_inputs>
- Revenue growth rate (from Step 5/9)
- Gross margin (from Step 5)
- GAAP/Non-GAAP profitability status (from Step 5c)
- M&A history (from Step 6, goodwill trend)
- OCF/Revenue ratio (from Step 7)
- Customer concentration (from Step 2)
- Recurring revenue % (from Step 2)
- Historical PE at various growth rates (from `key_metrics_annual.json`)
</data_inputs>

<analysis_steps>

## Step 1: Classify Company into 5 Types

1. **Evaluate** the company against each type and select the best match:

| Type | Growth | GM | Key Trait | PE Range | Primary Method |
|------|--------|-----|-----------|----------|---------------|
| **1. High-Growth SaaS** | 20%+ | >70% | NRR>120%, subscription >80% | 30-120x | Non-GAAP Forward PE |
| **2. Stable SaaS** | 8-15% | 75-85% | NRR 100-110%, stable cash | 12-35x | GAAP PE or P/FCF |
| **3. Semiconductor/Hardware** | Cyclical, high | Varies | M&A distorts GAAP, cyclical | 20-80x | Non-GAAP Forward PE |
| **4. Consumer/Defensive** | 3-8% | 40-60% | Dividend 2-4%, stable cash | 12-25x | EV/EBITDA + Dividend |
| **5. Loss-Making Growth** | 50%+ | High | Unprofitable, cash burn | 5-50x EV/Rev | EV/Revenue |

## Step 2: Answer Classification Questions

2. **Fill** this decision matrix:

| Question | Answer | Implication |
|----------|--------|------------|
| Revenue growth rate? | ___% | High growth vs mature |
| Profitability? | GAAP / Non-GAAP / Loss | Which EPS to use |
| Major M&A in last 3yr? | Yes/No | GAAP distortion? |
| Gross margin? | ___% | Cost structure quality |
| OCF/Revenue? | ___% | Cash generation |
| Top 5 customer concentration? | ___% | Risk level |
| Recurring revenue %? | ___% | Revenue quality |
| Cycle position? | Peak / Mid / Bottom | Timing risk |

## Step 3: Set Valuation Method Priority

3. **Declare** primary, secondary, and reference methods:

```
Company Type:     [ 1 / 2 / 3 / 4 / 5 ]
Primary Method:   [ PE / DCF / EV/EBITDA / EV/Revenue ]  — Reason: ___
Secondary Method: [ PE / DCF / EV/EBITDA / EV/Revenue ]  — Reason: ___
Reference Method: [ PE / DCF / EV/EBITDA / EV/Revenue ]  — Reason: ___
PE Range:         ___ x - ___ x  — Based on: [type table + growth rate]
Special Rules:    [ None / Use Non-GAAP (M&A distortion) / No PE (unprofitable) ]
```

## Step 4: Build Growth-Rate to PE Mapping

4. **Extract** from historical data: at each growth rate, what PE did the market assign?

| Growth Rate | Historical PE (this company) | Peer Average PE | Suggested Range |
|-------------|------------------------------|-----------------|-----------------|
| 40%+ | | | |
| 30-40% | | | |
| 20-30% | | | |
| 15-20% | | | |
| 10-15% | | | |
| <10% | | | |

5. **Identify** 3-5 peer companies at similar growth/margins and record their current PE multiples.

<guidelines>
- **Don't force-fit a type**: Some companies straddle categories (e.g., a semiconductor company with high recurring software revenue). Acknowledge the hybrid nature and explain which type dominates.
- **Cycle awareness for Type 3**: Semiconductors at peak growth may trade at 60x, but the same company at trough might trade at 15x. Your PE target must reflect WHERE you think the cycle will be at FY+5, not where it is today.
- **Growth-rate to PE is not linear**: The relationship is convex — going from 10% to 20% growth might add 10x PE, but going from 30% to 40% might add only 5x PE. Don't assume a constant ratio.
- **Consider what "growth" the market is pricing**: Is the market pricing revenue growth, EPS growth, or FCF growth? For capital-light SaaS, they're similar. For capital-heavy semis, EPS growth >> revenue growth due to operating leverage.
</guidelines>

</analysis_steps>

<output_format>
```
===================================================================
Step 13 前置: Company Type Classification
===================================================================

Company Type:     [X] — [Type Name]
Reasoning:        [1-2 sentences why this type]

Primary Method:   [Method] — [Reason]
Secondary Method: [Method] — [Reason]
Reference Method: [Method] — [Reason]

PE Anchor Range:  XX-XXx based on [growth rate mapping]
Special Rules:    [List any applicable]

Growth-PE Mapping:
  Current growth X% → Historical PE was Xx
  FY+5 forecast growth X% → Suggested PE Xx

Peer Group:
  [Peer A]: [growth]%, [GM]%, PE [X]x
  [Peer B]: [growth]%, [GM]%, PE [X]x
  [Peer C]: [growth]%, [GM]%, PE [X]x
===================================================================
```

**Next Step**: Step 13a (PE-Based Valuation).
</output_format>
