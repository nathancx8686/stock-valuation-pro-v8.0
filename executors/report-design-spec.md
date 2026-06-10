# Report Design Specification (v10.0)

## Tech Stack

```html
<!-- CDN (always include in <head>) -->
<script src="https://cdn.tailwindcss.com"></script>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
```

- **Layout/Typography**: Custom CSS (dark theme, CSS variables)
- **Utility Classes**: Tailwind CSS (CDN, for quick layout overrides)
- **Charts**: ECharts 5.x (dark mode, responsive)
- **Self-contained**: Single HTML file, no build step, CDN only

## Design System

### Color Palette (CSS Variables)
```css
--bg: #1a1e2e        /* page background */
--card: #232838      /* card/section background */
--border: #3a3f52    /* borders */
--text: #e8ecf4      /* primary text */
--text2: #9da5b4     /* secondary/muted text */
--accent: #6baaff    /* blue accent (links, highlights) */
--green: #4cc764     /* positive values, bull */
--red: #f86057       /* negative values, bear */
--yellow: #e0a830    /* warnings, forecast divider */
--purple: #c49aff    /* secondary data series */
```

### Typography
- Font: system stack (-apple-system, BlinkMacSystemFont, 'Segoe UI', etc.)
- Body: 14px, line-height 1.5
- Tables: 13px, tabular-nums, monospace for numbers
- Section headers: 18px, weight 600
- KPI values: 22px, weight 700

### Layout
- Max width: 1400px, centered
- Sections: rounded cards (border-radius: 12px) with header bar
- KPI strip: CSS grid, auto-fit columns min 150px
- Tables: full width, sticky first column, hover highlight
- Charts: full width, 380-400px height

## ECharts Configuration Standards

### Common Settings (all charts)
```javascript
{
  backgroundColor: "transparent",   // use CSS card background
  tooltip: { trigger: "axis" },
  grid: { left: "8%", right: "8%", bottom: "12%", top: "14%" },
  // axis labels
  xAxis: { axisLabel: { color: "#9da5b4" } },
  yAxis: { splitLine: { lineStyle: { color: "#3a3f52" } } }
}
```

### Chart Types Required

| Chart | Type | Data Source | Purpose |
|-------|------|------------|---------|
| Rev & EPS Trajectory | bar + line | is10 + forecast_output | 5yr historical + 5yr forecast |
| PE Valuation Channel | line (3 series) | pe_model.per_year | Nominal target, PV, current price |
| DCF 10yr Projection | bar + line | dcf_model.projection_table | Revenue bars, FCF bars, PV line |
| Scenario Comparison | bar (3 bars) | scenarios | Bull/Base/Bear with return labels |
| PE Historical Band | area (bands) | price history + PE percentiles | P10-P90 shaded channel (TODO) |

### Color Mapping for Series
```
Revenue bars (historical): #4a6fa5 (muted blue)
Revenue bars (forecast):   #6baaff (bright blue)
EPS line (historical):     #4cc764 (green)
EPS line (forecast):       #c49aff (purple)
FCF:                       #4cc764 (green)
PV of FCF:                 #e0a830 (gold)
Current price reference:   #f86057 (red, dotted line)
Bull:                      #4cc764
Base:                      #6baaff
Bear:                      #f86057
```

### Responsive
```javascript
window.addEventListener("resize", function() { chart.resize(); });
```

## Language Rules

- Section headers: Chinese (e.g., "可视化分析", "公司概览")
- Financial terms: English (GAAP PE, FCF, EBITDA, Revenue, EPS)
- Chart legends: Chinese description + English unit (e.g., "营收($B)")
- Table headers: Chinese label + English abbreviation when needed
- Numbers: Always English format ($XXX.XX, XX.X%)

## Report Sections (in order)

1. **Banner** — Ticker, company name, meta info
2. **KPI Strip** — 8 key metrics in grid
3. **Company Snapshot** — Segments, analyst consensus, forward estimates
4. **Step 5: Income Statement** — 10yr + TTM table with CAGR
5. **Step 6: Balance Sheet** — 10yr table with key ratios
6. **Step 7: Cash Flow** — 10yr OCF/FCF table
7. **Step 8: Cross-Check** — Health scorecard
8. **Step 9-12: Forecast** — 5yr master forecast table (TABLE 12)
9. **Step 13-16: Valuation** — Model comparison, PE per-year, DCF, EV/EBITDA
10. **Step 17: Scenarios** — Bull/Base/Bear with total return
11. **Charts Section** — ECharts visualizations (Rev/EPS, PE channel, DCF, Scenarios)
12. **Footer** — Version, data source

## Future Enhancements (TODO)

- [ ] PE Historical Band chart (area chart with P10/P25/P50/P75/P90 shading)
- [ ] Interactive table sorting (click column headers)
- [ ] Collapsible sections (click to expand/collapse)
- [ ] PDF export via WeasyPrint or Puppeteer
- [ ] Tailwind utility classes for table cell conditional coloring
- [ ] Dark/Light mode toggle
