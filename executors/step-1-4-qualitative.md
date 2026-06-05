# Steps 1-4: Qualitative Analysis (Business Definition & Moat Assessment)

<instructions>
Establish the business model, competitive advantages, and key pros/cons BEFORE diving into quantitative analysis. Every claim must be evidence-backed — no speculation without data.

**Sequence:** Step 1 (Business Definition) → Step 2 (Revenue Structure) → Step 3 (Moat Assessment) → Step 4 (Pros/Cons Summary)
</instructions>

<data_inputs>
- Company profile: `cache/{TICKER}/profile.json`
- Revenue segments: `cache/{TICKER}/revenue_product_segments.json`, `revenue_geo_segments.json`
- Financial growth: `cache/{TICKER}/financial_growth.json`
- Key metrics: `cache/{TICKER}/key_metrics_annual.json`
- Grades/consensus: `cache/{TICKER}/grades_consensus.json`
- Moat benchmarks: `cache/moat_benchmark.json` (read before scoring, update after)
- Latest 10-K Item 1 "Business" description (from SEC filings or profile)
</data_inputs>

<analysis_steps>

## Step 1: Company Type Declaration + Business Definition

### 1a: Classify Company Type & Write One-Line Definition

1. **Read** the company's 10-K Item 1 or profile description.
2. **Classify** into one of these types:
   - SaaS/Software (subscription + recurring)
   - Alternative Asset Manager (AUM-based)
   - REIT (real estate income)
   - Consumer Staples (brand + distribution)
   - Semiconductor (cyclical + capital intensive)
   - Platform/Marketplace (transaction-based)
   - Hardware/Device (product cycle driven)
   - Other (specify)

3. **Write** one-line definition: "[Company] is a [business model] serving [customer base] via [revenue model]"

Good: "NVIDIA is a semiconductor designer selling GPUs and AI chips to cloud data centers via direct sales, serving AI/ML infrastructure buildout"
Bad: "Apple is a technology company" (too vague, no business model clarity)

### 1b: Write Plain-Language Business Explanation

4. **Write** 3-5 sentences explaining the business in plain language. NO jargon.
5. **Include** at least 1 concrete example or analogy.
6. **State** the #1 revenue driver explicitly with approximate % of total revenue.
7. **Explain** why customers stick (switching costs, habit, lack of alternatives).

Template:
```
Simple version: [Company] makes money by [core activity]. Think of it as [analogy].
For example, [concrete example of how a customer uses the product/service].
The #1 revenue driver is [specific product/segment], accounting for ~[X]% of total revenue.
[Why customers stick / what makes switching hard]
```

<guidelines>
- **Test your explanation**: Could a smart 16-year-old understand it? If not, simplify.
- **Avoid corporate-speak**: "leading provider of accelerated computing solutions" tells the reader nothing. Say "designs the chips that power AI."
- **Ground in specifics**: Don't say "large customer base" — say "130M+ members" or "4M+ developers."
</guidelines>

## Step 2: Business Structure Layering

### 2a: Revenue Segmentation by Nature

1. **Extract** segment data from `revenue_product_segments.json`.
2. **Classify** each segment as: Recurring/Subscription, Project/Services, License/One-time, Other.
3. **Calculate** 3-year growth trend for each layer.
4. **Score** quality (8-10: predictable/growing; 5-7: moderate visibility; 1-4: lumpy/one-off).

Output table:
| Revenue Layer | $M | % of Total | YoY Growth | Stability | Quality Score |
|---------------|-----|-----------|-----------|-----------|---------------|

### 2b: Geographic & Customer Concentration

5. **Extract** geographic data from `revenue_geo_segments.json`.
6. **Flag** red flags: single customer >20% of revenue, geographic concentration >70% in one region.

## Step 3: Moat Assessment (5 Dimensions, /10 Total)

### Score Each Dimension

For EACH of the 5 moat dimensions below:

1. **Read** `cache/moat_benchmark.json` to load previously scored companies.
2. **Score** 0, 1, or 2 using the criteria below.
3. **Provide** three-part evidence: (a) Factual mechanism, (b) Data/metric, (c) Competitor comparison.
4. **For scores of 1/2**: Explain "why not higher?" AND "why not lower?" — both-sides reasoning prevents lazy scoring.
5. **Include** benchmark line: `Benchmark: vs [TICKER]([score]/2) - [higher/lower/equal] because [reason]`

| Dimension | 0 (None) | 1 (Moderate) | 2 (Strong) |
|-----------|----------|--------------|------------|
| **Switching Cost** | Users switch easily | Some friction | Major re-architecture needed |
| **Network Effect** | No effect | Indirect/ecosystem | Direct, exponential |
| **Cost Advantage** | Commoditized | Scale-based | Structural/proprietary |
| **Intangible Assets** | No brand/IP | Recognized but not defensible | Premium brand or key patents |
| **Scale Economy** | Flat unit economics | Some benefits (GM 50-70%) | Clear improvement (GM >70%) |

Output table:
| Moat Dimension | Score (/2) | Evidence (Fact + Data + Comparison) | Trend |
|---|---|---|---|
| Switching Cost | /2 | | Strengthening/Stable/Weakening |
| Network Effect | /2 | | |
| Cost Advantage | /2 | | |
| Intangible Assets | /2 | | |
| Scale Economy | /2 | | |
| **MOAT TOTAL** | **/10** | | |

6. **Update** `cache/moat_benchmark.json` with the new company's scores after completion.

<guidelines>
- **Challenge each score from both directions**: Before assigning a 1, articulate clearly what would make it a 2, and what would make it a 0. If you can't articulate either, your understanding is shallow.
- **Demand hard data**: "Strong brand" is not evidence. "Brand Finance ranks #1 in semiconductor; customers pay 30% premium over AMD for equivalent FLOPS" IS evidence.
- **Compare against the best AND worst**: Don't just compare to one peer. Compare to the strongest moat holder you know (Visa for network effects, Microsoft for switching costs) AND to a weak competitor.
- **Watch for moat erosion signals**: Is the competitive gap narrowing? Check 3yr trend in market share, margin differential, or customer retention vs peers.
- **Separate current moat from future moat**: A company can have a strong moat today that is visibly eroding (e.g., legacy telecom).
</guidelines>

## Step 4: Pros/Cons Analysis

### Write 5+ Pros and 5+ Cons

For EACH pro and con:
1. **State** category and one-line summary.
2. **Explain** in 2-3 sentences with specific data/metrics.
3. **Connect** to financial impact — how does this affect revenue, margin, or valuation?

Quality requirements:
- Each item must include ≥1 specific metric or data point
- Each must explain the "so what" — financial impact
- No generic filler ("strong management" without specifics)
- Don't repeat moat assessment points — add NEW information

<guidelines>
- **Steel-man the opposite view**: For each Pro, ask "what could make this advantage disappear?" For each Con, ask "what if the market is already pricing this in?"
- **Prioritize by financial materiality**: A con that could impact 1% of revenue is less important than one affecting 20%. Order by impact.
- **Think across time horizons**: Some pros are near-term (next 2 years) and some are structural (5+ years). Label which.
</guidelines>

</analysis_steps>

<output_format>
```
====================================================================
COMPANY: [Name] | TYPE: [Classification] | MOAT SCORE: [/10]
====================================================================

[Plain-Language Business Explanation]
[The 3-5 sentence plain language description from Step 1b]

[Revenue Structure]
Recurring Revenue: XX% | Product Concentration: [Diversified/Concentrated]
Geographic: [US XX% / Intl XX%] | Customer Concentration: [Low/Med/High]

[Moat Assessment]
Switching Cost:     X/2  | [1-2 sentence summary]
Network Effect:     X/2  | [1-2 sentence summary]
Cost Advantage:     X/2  | [1-2 sentence summary]
Intangible Assets:  X/2  | [1-2 sentence summary]
Scale Economy:      X/2  | [1-2 sentence summary]
----------------------------
MOAT TOTAL:         X/10 | Trend: [Strengthening/Stable/Weakening]

[Key Pros (Top 3)]
1. [Pro with metric + 1-sentence explanation]
2. [Pro with metric + 1-sentence explanation]
3. [Pro with metric + 1-sentence explanation]

[Key Cons (Top 3)]
1. [Con with metric + 1-sentence explanation]
2. [Con with metric + 1-sentence explanation]
3. [Con with metric + 1-sentence explanation]

[Overall Assessment]
[2-3 sentence summary of business attractiveness]
Most likely PE scenario: [Low/Mid/High] vs peers due to [reasons]
====================================================================
```

**Next Step**: Proceed to Step 5 (Income Statement Analysis).
</output_format>
