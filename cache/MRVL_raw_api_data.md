# MRVL Raw API Data (Fetched: 2026-06-03)

## 1. Cash Flow Statement (Annual, 3 years)

| Field | FY2026 (Jan 31, 2026) | FY2025 (Feb 1, 2025) | FY2024 (Feb 3, 2024) |
|-------|----------------------|---------------------|---------------------|
| net_income | 2,670.1M | -885.0M | -933.4M |
| depreciation_and_amortization | 1,512.3M | 1,533.9M | 1,556.6M |
| share_based_compensation | 590.8M | 597.4M | 609.8M |
| net_cash_flow_from_operations | 1,750.5M | 1,681.2M | 1,370.5M |
| capital_expenditure | 354.1M | 284.6M | 336.3M |
| net_cash_flow_from_investing | 2,097.8M | -300.7M | -350.5M |
| net_cash_flow_from_financing | -2,157.8M | -1,383.0M | -980.2M |
| ending_cash_balance | 2,638.8M | 948.3M | 950.8M |
| free_cash_flow (API field) | 2,316.0M | -1,169.6M | -1,269.7M |

**Note**: API's `free_cash_flow` field does NOT match OCF - CapEx. Definition unknown. DO NOT USE.

## 2. Cash Flow Statement (TTM, as of 2027-Q1)

| Field | TTM (May 2, 2026) - API | TTM (Fiscal.ai) - Correct |
|-------|------------------------|--------------------------|
| net_income | 2,308.5M | 2,527M |
| depreciation_and_amortization | 1,546.7M | 1,281M |
| share_based_compensation | 1,093.2M | 656.3M |
| net_cash_flow_from_operations | 3,143.0M | 2,056M |
| capital_expenditure | 680.6M | 391M |
| free_cash_flow (API) | null | 1,665M |

**WARNING**: API TTM data is WRONG. It sums incorrect quarters (missing Q4 FY2026, duplicates Q1 FY2026).
Correct TTM = FY2026 Annual - Q1 FY2026 + Q1 FY2027.

## 3. Cash Flow Statement (Quarterly, 8 quarters)

| Field | Q1 FY2027 (May 2, 2026) | Q3 FY2026 (Nov 1, 2025) | Q2 FY2026 (Aug 2, 2025) | Q1 FY2026 (May 3, 2025) |
|-------|------------------------|------------------------|------------------------|------------------------|
| net_income | 34.5M | 1,901.3M | 194.8M | 177.9M |
| D&A | 320.6M | 484.2M | 412.0M | 329.9M |
| SBC | 207.6M | 447.8M | 295.7M | 142.1M |
| OCF | 638.8M | 1,376.8M | 794.5M | 332.9M |
| CapEx | 155.7M | 239.8M | 166.3M | 118.8M |
| free_cash_flow (API) | null | 1,661.5M | 28.5M | 59.1M |

| Field | Q3 FY2025 (Nov 2, 2024) | Q2 FY2025 (Aug 3, 2024) | Q1 FY2025 (May 4, 2024) | Q3 FY2024 (Oct 28, 2023) |
|-------|------------------------|------------------------|------------------------|------------------------|
| net_income | -676.3M | -193.3M | -215.6M | -164.3M |
| D&A | 490.4M | 424.6M | 337.5M | 495.8M |
| SBC | 449.8M | 291.4M | 136.5M | 454.5M |
| OCF | 1,167.2M | 630.9M | 324.5M | 823.9M |
| CapEx | 214.7M | 139.7M | 91.5M | 265.3M |
| free_cash_flow (API) | -891.0M | -333.0M | -307.1M | -429.6M |

**Note**: Q4 FY2026 (ending ~Jan 31, 2026) is NOT returned as a separate quarterly entry by API.
It only appears in the annual filing. Must derive: Q4 = Annual - Q1 - Q2 - Q3.

## 4. Income Statement (Annual, 3 years)

| Field | FY2026 (Jan 31, 2026) | FY2025 (Feb 1, 2025) | FY2024 (Feb 3, 2024) |
|-------|----------------------|---------------------|---------------------|
| revenue | 8,194.6M | 5,767.3M | 5,507.7M |
| cost_of_revenue | 4,013.9M | 3,385.1M | 3,214.1M |
| gross_profit | 4,180.7M | 2,382.2M | 2,293.6M |
| operating_expense | 2,313.4M | 4,290.8M | 4,259.0M |
| SGA | 767.1M | 798.2M | 834.0M |
| R&D | 2,075.2M | 1,950.4M | 1,896.2M |
| operating_income | 1,322.9M | -720.3M | -567.7M |
| interest_expense | 202.6M | 189.4M | 202.9M |
| net_income | 2,670.1M | -885.0M | -933.4M |
| EPS (diluted) | 3.07 | -1.02 | -1.08 |
| shares_diluted | 869.7M | 865.5M | 861.3M |

## 5. Income Statement (TTM)

| Field | TTM (May 2, 2026) |
|-------|-------------------|
| revenue | 8,393.7M |
| gross_profit | 4,293.6M |
| operating_income | 1,257.9M |
| net_income | 2,308.5M |
| EPS (diluted) | 2.584 |
| shares_diluted | 893.3M |

## 6. Balance Sheet (Latest Quarter: Q1 FY2027, May 2, 2026)

| Field | Q1 FY2027 |
|-------|-----------|
| total_assets | 26,944.5M |
| cash_and_equivalents | 3,843.6M |
| inventory | 1,400.9M |
| current_assets | 7,464.0M |
| PPE | 972.5M |
| goodwill_and_intangibles | 16,445.0M |
| current_liabilities | 2,276.8M |
| current_debt | 0 |
| non_current_debt | 4,961.3M |
| total_debt | 4,961.3M |
| total_liabilities | 8,728.7M |
| shareholders_equity | 18,215.8M |
| outstanding_shares | 874.8M |

## 7. Financial Metrics (TTM as of FY2026 Q4)

| Field | Value |
|-------|-------|
| market_cap | 66,932M |
| enterprise_value | 68,686M |
| PE ratio | 25.07x |
| P/B ratio | 4.68x |
| P/S ratio | 8.17x |
| EV/EBITDA | 15.13x |
| gross_margin | 51.0% |
| operating_margin | 39.7% |
| net_margin | 32.6% |
| ROE | 19.4% |
| ROA | 12.6% |
| ROIC | 42.3% |
| current_ratio | 2.006 |
| debt_to_equity | 0.557 |
| interest_coverage | 16.04x |
| revenue_growth | 42.1% |
| EPS | 3.148 |
| FCF per share | 1.648 |

## 8. Stock Price (Current)

| Field | Value |
|-------|-------|
| price | $324.50 |
| day_change | +$105.07 (+47.88%) |
| time | 2026-06-03 |

## 9. Stock Prices (Monthly, 2023-2026)

See MRVL_stock_prices_monthly.json for full data.
Range: Jun 2023 ($59.78) -> Jun 2026 ($219.43 month-end, current $324.50)
