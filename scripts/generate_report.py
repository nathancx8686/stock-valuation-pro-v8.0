#!/usr/bin/env python3
"""
generate_report.py — Python Template Engine for Stock Valuation Reports
Version: v2.0 (2026-06-10)

Reads all JSON/MD data from cache/{TICKER}/ and outputs a complete HTML report.
Zero LLM token cost for report generation.

Usage:
    python scripts/generate_report.py TICKER [--out FILE]

Reads:
    cache/{TICKER}/step0_data.json
    cache/{TICKER}/handoff_step1_4.json
    cache/{TICKER}/handoff_step5.json  ...  handoff_step17.json
    cache/{TICKER}/income_statement_annual.json  (raw FMP for full precision)
    cache/{TICKER}/cash_flow_annual.json
    cache/{TICKER}/balance_sheet_annual.json
    cache/{TICKER}/*_forecast_output.json
    cache/{TICKER}/*_valuation_output.json
    cache/{TICKER}/step*_full_output.md
    cache/{TICKER}/step14_industry_analysis.md
    cache/{TICKER}/step15_model_interpretation.md

Output:
    cache/{TICKER}/{TICKER}_report.html
"""

import sys
import os
import json
import glob
import re
import argparse
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
HIST_YEARS = 10


# ═══════════════════════════════════════════════════════════════════════════
# Data Loading
# ═══════════════════════════════════════════════════════════════════════════

def load_json(path):
    if not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_text(path):
    if not os.path.exists(path):
        return ""
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def find_file(cache_dir, pattern):
    matches = glob.glob(os.path.join(cache_dir, pattern))
    return matches[0] if matches else None

def load_all_data(cache_dir, ticker):
    d = {'ticker': ticker}
    d['step0'] = load_json(os.path.join(cache_dir, 'step0_data.json'))
    d['h14'] = load_json(os.path.join(cache_dir, 'handoff_step1_4.json'))
    d['h5'] = load_json(os.path.join(cache_dir, 'handoff_step5.json'))
    d['h6'] = load_json(os.path.join(cache_dir, 'handoff_step6.json'))
    d['h7'] = load_json(os.path.join(cache_dir, 'handoff_step7.json'))
    d['h8'] = load_json(os.path.join(cache_dir, 'handoff_step8.json'))
    d['h912'] = load_json(os.path.join(cache_dir, 'handoff_step9_12.json'))
    d['h13pre'] = load_json(os.path.join(cache_dir, 'handoff_step13_pre.json'))
    d['h1316'] = load_json(os.path.join(cache_dir, 'handoff_step13_16.json'))
    d['h17'] = load_json(os.path.join(cache_dir, 'handoff_step17.json'))
    d['is_raw'] = load_json(os.path.join(cache_dir, 'income_statement_annual.json'))
    d['cf_raw'] = load_json(os.path.join(cache_dir, 'cash_flow_annual.json'))
    d['bs_raw'] = load_json(os.path.join(cache_dir, 'balance_sheet_annual.json'))
    d['step5'] = load_json(os.path.join(cache_dir, 'step5_data.json'))
    d['step7'] = load_json(os.path.join(cache_dir, 'step7_data.json'))
    d['pipeline_val'] = load_json(os.path.join(cache_dir, 'pipeline_validation.json'))

    fc_path = find_file(cache_dir, '*_forecast_output.json')
    d['forecast'] = load_json(fc_path) if fc_path else None
    vo_path = find_file(cache_dir, '*_valuation_output.json')
    d['valuation'] = load_json(vo_path) if vo_path else None

    for key, fname in [
        ('step5_md', 'step5_full_output.md'), ('step6_md', 'step6_full_output.md'),
        ('step7_md', 'step7_full_output.md'), ('step8_md', 'step8_full_output.md'),
        ('step912_md', 'step9_12_full_output.md'), ('step14_md', 'step14_industry_analysis.md'),
        ('step15_md', 'step15_model_interpretation.md'), ('step17_md', 'step17_full_output.md'),
    ]:
        d[key] = load_text(os.path.join(cache_dir, fname))

    # Resolve forecast year labels: FY+1E → FY2026E
    base_fy_str = safe_get(d['step0'], '_meta', 'latest_annual_fy', default='FY2025')
    base_fy = int(base_fy_str.replace('FY', ''))
    d['_fc_label_map'] = {f'FY+{i}E': f'FY{base_fy+i}E' for i in range(1, 11)}

    return d


def fc_label(data, key):
    """Convert FY+1E → FY2026E using resolved map."""
    return data.get('_fc_label_map', {}).get(key, key)


# ═══════════════════════════════════════════════════════════════════════════
# Formatting Helpers
# ═══════════════════════════════════════════════════════════════════════════

def fmt_M(val):
    if val is None: return "—"
    v = abs(val); sign = "-" if val < 0 else ""
    if v >= 1e9: return f"{sign}${v/1e9:.1f}B"
    if v >= 1e6: return f"{sign}${v/1e6:.0f}M"
    if v >= 1e3: return f"{sign}${v/1e3:.0f}K"
    return f"{sign}${v:.0f}"

def fmt_B(val):
    if val is None: return "—"
    a = abs(val)
    if a >= 10: return f"${val:.1f}B"
    if a >= 1: return f"${val:.2f}B"
    return f"${val*1000:.0f}M"

def fmt_pct(val, d=1):
    if val is None: return "—"
    return f"{val:.{d}f}%"

def fmt_num(val, d=2):
    if val is None: return "—"
    return f"{val:.{d}f}"

def fmt_price(val):
    if val is None: return "—"
    return f"${val:,.2f}"

def fmt_eps(val):
    if val is None: return "—"
    return f"${val:.2f}"

def pv_factor(rate, n):
    return 1.0 / ((1.0 + rate) ** n) if rate > -1 else 0.0

# ── Semantic Color System ──
# Green=positive, Red=negative, Blue=neutral, Yellow=caution
CLR = {
    'green': '#2e7d54', 'green_b': '#4caf7c',
    'red': '#a63d3d', 'red_b': '#c75050',
    'yellow': '#b8860b', 'yellow_b': '#d4a84c',
    'blue': '#3a6d9e', 'blue_b': '#5a8ec7',
    'muted': '#999',
}
REC_CLR = {'BUY': CLR['green_b'], 'HOLD': CLR['yellow_b'], 'SELL': CLR['red_b']}
HEALTH_CLR = {'ELITE': CLR['green_b'], 'SOUND': CLR['blue_b'], 'FRAGILE': CLR['yellow_b'], 'DISTRESSED': CLR['red_b']}
MOAT_CLR = {'ELITE': CLR['green_b'], 'STRONG': CLR['blue_b'], 'MODERATE': CLR['yellow_b'], 'WEAK': CLR['red_b']}
CONF_CLR = {'HIGH': CLR['green_b'], 'MODERATE': CLR['yellow_b'], 'LOW': CLR['yellow_b'], 'VERY LOW': CLR['red_b']}
SCENARIO_CLR = {'bull': CLR['green_b'], 'base': CLR['blue_b'], 'bear': CLR['yellow_b']}

def safe_get(d, *keys, default=None):
    c = d
    for k in keys:
        if isinstance(c, dict) and k in c: c = c[k]
        else: return default
    return c

def fy_label(date_str):
    if isinstance(date_str, str) and len(date_str) >= 4:
        return f"FY{date_str[:4]}"
    return str(date_str)


# ═══════════════════════════════════════════════════════════════════════════
# Markdown → HTML
# ═══════════════════════════════════════════════════════════════════════════

def md_to_html(md_text):
    if not md_text: return ""
    lines = md_text.split('\n')
    parts = []
    in_list = False
    for line in lines:
        s = line.strip()
        if not s:
            if in_list: parts.append('</ul>'); in_list = False
            continue
        if s.startswith('|'): continue
        if s.startswith('```'): continue
        if s == '---': continue
        if s.startswith('# ') and not s.startswith('## '): continue
        if s.startswith('[STEP ') or s.startswith('STEP '): continue
        if s.startswith('## '):
            if in_list: parts.append('</ul>'); in_list = False
            parts.append(f'<h4>{s[3:]}</h4>'); continue
        if s.startswith('### '):
            if in_list: parts.append('</ul>'); in_list = False
            parts.append(f'<h5>{s[4:]}</h5>'); continue
        if s.startswith('- ') or s.startswith('* '):
            if not in_list: parts.append('<ul>'); in_list = True
            parts.append(f'<li>{fmt_inline(s[2:])}</li>'); continue
        if in_list: parts.append('</ul>'); in_list = False
        parts.append(f'<p>{fmt_inline(s)}</p>')
    if in_list: parts.append('</ul>')
    return '\n'.join(parts)


def extract_summary_bullets(md_text, max_bullets=5):
    """Extract key takeaway bullets from step output markdown.
    Finds the LAST matching summary section to avoid capturing mid-document content.
    Returns (summary_html, full_html) — summary for display, full for collapsible."""
    if not md_text:
        return "", ""
    full_html = md_to_html(md_text)

    summary_headers = [
        'key takeaway', 'verdict', 'conclusion', 'synthesis',
        'financial profile synthesis', 'key insight', 'summary',
        'valuation implication',
    ]
    lines = md_text.split('\n')
    all_sections = []
    current = []
    capture = False
    in_code = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('```'):
            in_code = not in_code
            continue
        if in_code:
            continue
        if stripped.startswith('|') or stripped.startswith('[STEP'):
            continue
        s = stripped.lower()
        clean = re.sub(r'[#*_`\[\]]', '', s).strip()
        if any(h in clean for h in summary_headers):
            if current:
                all_sections.append(current)
            current = []
            capture = True
            continue
        if capture:
            if stripped.startswith('#'):
                if current:
                    all_sections.append(current)
                    current = []
                capture = False
                continue
            if stripped == '---':
                continue
            if stripped:
                current.append(stripped)
    if current:
        all_sections.append(current)
    captured = all_sections[-1] if all_sections else []

    if not captured:
        for line in lines:
            s = line.strip()
            if (s.startswith('- **') or s.startswith('* **')) and len(s) > 20:
                captured.append(s)
                if len(captured) >= max_bullets:
                    break

    if not captured:
        text = re.sub(r'[#*`\[\]_]', '', md_text).strip()
        sentences = re.split(r'(?<=[.。])\s+', text)
        captured = sentences[:3]

    bullets = []
    for item in captured[:max_bullets]:
        clean = re.sub(r'^[\s]*[-*]+\s', '', item, count=1)
        if clean and len(clean) > 10:
            if len(clean) > 300:
                clean = truncate_text(clean, 300)
            bullets.append(f'<li>{fmt_inline(clean)}</li>')

    summary_html = f'<ul class="summary-bullets">{"".join(bullets)}</ul>' if bullets else ''
    return summary_html, full_html


def prose_with_collapse(md_text, collapse_label="展开完整分析"):
    """Render prose as summary bullets + collapsible full text."""
    if not md_text:
        return ""
    summary, full = extract_summary_bullets(md_text)
    if not summary and not full:
        return ""
    if not summary:
        return f'<div class="analysis-prose">{full}</div>'
    return f"""{summary}
    <details class="prose-collapse"><summary>{collapse_label} ▶</summary>
    <div class="analysis-prose">{full}</div></details>"""

def fmt_inline(text):
    text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', text)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    return text

def truncate_text(text, max_chars=400):
    """Truncate text to max_chars, ending at a sentence boundary."""
    if not text or len(text) <= max_chars:
        return text
    # Find last sentence end within limit
    cut = text[:max_chars]
    for end in ['. ', '。', '; ']:
        idx = cut.rfind(end)
        if idx > max_chars // 2:
            return cut[:idx+1]
    return cut.rsplit(' ', 1)[0] + '…'


# ═══════════════════════════════════════════════════════════════════════════
# Table Builders
# ═══════════════════════════════════════════════════════════════════════════

def build_is_table(data):
    """Build merged IS table: historical (raw FMP) + LTM + forecast."""
    is_raw = sorted(data.get('is_raw') or [], key=lambda x: x.get('date', ''))
    hist = is_raw[-HIST_YEARS:]
    step0 = data.get('step0') or {}
    fc_base = safe_get(data.get('forecast'), 'base_case') or {}
    fc_years = sorted([k for k in fc_base if k.startswith('FY+')])
    cf_raw = sorted(data.get('cf_raw') or [], key=lambda x: x.get('date', ''))
    cf_by_yr = {x.get('date', '')[:4]: x for x in cf_raw}

    # Headers
    headers = [fy_label(x['date']) for x in hist]
    ltm_date = safe_get(step0, '_meta', 'ltm_end_date', default='')
    headers.append(f"LTM {ltm_date}" if ltm_date else "LTM")
    headers += [fc_label(data, fy) for fy in fc_years]

    # LTM helpers
    ltm_is = safe_get(step0, 'is_ltm') or {}

    def ltm_raw(key):
        v = ltm_is.get(key)
        return v * 1e9 if v is not None else None

    rows = []

    # ─── Revenue ───
    cells = [fmt_M(x.get('revenue')) for x in hist]
    cells.append(fmt_M(ltm_raw('revenue_B')))
    cells += [fmt_B(safe_get(fc_base, fy, 'revenue_B')) for fy in fc_years]
    rows.append(('Revenue', cells, ''))

    # YoY Growth
    gcells = ['—']
    for i in range(1, len(hist)):
        prev, cur = hist[i-1].get('revenue', 1) or 1, hist[i].get('revenue', 0)
        gcells.append(fmt_pct((cur/prev - 1) * 100) if prev and cur else '—')
    gcells.append('—')
    gcells += [fmt_pct(safe_get(fc_base, fy, 'revenue_yoy_pct')) for fy in fc_years]
    rows.append(('  YoY Growth', gcells, 'sub-row'))

    # ─── Cost of Revenue ───
    cells = [fmt_M(x.get('costOfRevenue')) for x in hist]
    ltm_cor = None
    if ltm_raw('revenue_B') and ltm_raw('gross_profit_B'):
        ltm_cor = ltm_raw('revenue_B') - ltm_raw('gross_profit_B')
    cells.append(fmt_M(ltm_cor))
    cells += ['—'] * len(fc_years)
    rows.append(('Cost of Revenue', cells, ''))

    # ─── Gross Profit + GM% ───
    cells = [fmt_M(x.get('grossProfit')) for x in hist]
    cells.append(fmt_M(ltm_raw('gross_profit_B')))
    cells += [fmt_B(safe_get(fc_base, fy, 'gross_profit_B')) for fy in fc_years]
    rows.append(('Gross Profit', cells, ''))

    gm_cells = []
    for x in hist:
        gp, rev = x.get('grossProfit', 0), x.get('revenue', 1) or 1
        gm_cells.append(fmt_pct(gp/rev*100) if gp and rev else '—')
    gm_cells.append(fmt_pct(ltm_is.get('gm_pct')))
    gm_cells += [fmt_pct(safe_get(fc_base, fy, 'gm_pct')) for fy in fc_years]
    rows.append(('  Gross Margin', gm_cells, 'sub-row margin-row'))

    # ─── OpEx ───
    cells = [fmt_M(x.get('operatingExpenses')) for x in hist]
    cells.append('—')
    cells += [fmt_B(safe_get(fc_base, fy, 'total_opex_B')) for fy in fc_years]
    rows.append(('Operating Expenses', cells, ''))

    # ─── Operating Income + OM% ───
    cells = [fmt_M(x.get('operatingIncome')) for x in hist]
    cells.append(fmt_M(ltm_raw('operating_income_B')))
    cells += [fmt_B(safe_get(fc_base, fy, 'ebit_B')) for fy in fc_years]
    rows.append(('Operating Income', cells, ''))

    om_cells = []
    for x in hist:
        oi, rev = x.get('operatingIncome', 0), x.get('revenue', 1) or 1
        om_cells.append(fmt_pct(oi/rev*100) if oi and rev else '—')
    om_cells.append(fmt_pct(ltm_is.get('om_pct')))
    om_cells += [fmt_pct(safe_get(fc_base, fy, 'om_pct')) for fy in fc_years]
    rows.append(('  Operating Margin', om_cells, 'sub-row margin-row'))

    # ─── Net Income + NM% ───
    cells = [fmt_M(x.get('netIncome')) for x in hist]
    cells.append(fmt_M(ltm_raw('net_income_B')))
    cells += [fmt_B(safe_get(fc_base, fy, 'gaap_ni_B')) for fy in fc_years]
    rows.append(('Net Income', cells, ''))

    nm_cells = []
    for x in hist:
        ni, rev = x.get('netIncome', 0), x.get('revenue', 1) or 1
        nm_cells.append(fmt_pct(ni/rev*100) if ni and rev else '—')
    nm_cells.append(fmt_pct(ltm_is.get('nm_pct')))
    nm_cells += [fmt_pct(safe_get(fc_base, fy, 'nm_pct')) for fy in fc_years]
    rows.append(('  Net Margin', nm_cells, 'sub-row margin-row'))

    # ─── EBITDA ───
    cells = [fmt_M(x.get('ebitda')) for x in hist]
    cells.append(fmt_M(ltm_raw('ebitda_B')))
    cells += [fmt_B(safe_get(fc_base, fy, 'ebitda_B')) for fy in fc_years]
    rows.append(('EBITDA', cells, ''))

    # ─── EPS ───
    cells = [fmt_eps(x.get('epsDiluted')) for x in hist]
    cells.append(fmt_eps(ltm_is.get('eps')))
    cells += [fmt_eps(safe_get(fc_base, fy, 'gaap_eps')) for fy in fc_years]
    rows.append(('EPS (Diluted)', cells, 'highlight-row'))

    # ─── Shares ───
    cells = [f"{x.get('weightedAverageShsOutDil',0)/1e6:.1f}M" if x.get('weightedAverageShsOutDil') else '—' for x in hist]
    ltm_sh = ltm_is.get('shares_B')
    cells.append(f"{ltm_sh*1000:.1f}M" if ltm_sh else '—')
    cells += [f"{safe_get(fc_base, fy, 'ending_shares_M'):.1f}M" if safe_get(fc_base, fy, 'ending_shares_M') else '—' for fy in fc_years]
    rows.append(('Shares (Diluted)', cells, 'sub-row'))

    # ─── SBC ───
    cells = []
    for x in hist:
        yr = x.get('date', '')[:4]
        sbc = cf_by_yr.get(yr, {}).get('stockBasedCompensation')
        cells.append(fmt_M(sbc) if sbc else '—')
    cells.append('—')
    cells += [fmt_B(safe_get(fc_base, fy, 'sbc_B')) for fy in fc_years]
    rows.append(('SBC', cells, 'sub-row'))

    return headers, rows, fc_years


def build_bs_table(data):
    """Build BS table: historical + latest quarter snapshot."""
    bs_raw = sorted(data.get('bs_raw') or [], key=lambda x: x.get('date', ''))
    hist = bs_raw[-HIST_YEARS:]
    step0 = data.get('step0') or {}
    q_label = safe_get(step0, 'bs_latest_q', 'quarter_label', default='Latest Q')
    q_data = safe_get(step0, 'bs_latest_q') or {}

    headers = [fy_label(x['date']) for x in hist] + [q_label]

    def row(label, fmp_key, q_key=None, css=''):
        cells = [fmt_M(x.get(fmp_key)) for x in hist]
        if q_key:
            qv = q_data.get(q_key)
            cells.append(fmt_B(qv) if qv is not None else '—')
        else:
            cells.append('—')
        return (label, cells, css)

    rows = [
        row('Total Assets', 'totalAssets', 'total_assets_B'),
        row('  Cash & Equivalents', 'cashAndCashEquivalents', 'cash_B', 'sub-row'),
        row('  Short-Term Investments', 'shortTermInvestments', css='sub-row'),
        row('  Net Receivables', 'netReceivables', css='sub-row'),
        row('  Goodwill', 'goodwill', css='sub-row'),
        row('  Intangible Assets', 'intangibleAssets', css='sub-row'),
        row('  PP&E (Net)', 'propertyPlantEquipmentNet', css='sub-row'),
        row('  Other Non-Current Assets', 'otherNonCurrentAssets', css='sub-row'),
        row('Total Liabilities', 'totalLiabilities', 'total_liabilities_B'),
        row('  Current Liabilities', 'totalCurrentLiabilities', css='sub-row'),
        row('  Long-Term Debt', 'longTermDebt', css='sub-row'),
        row('  Total Debt', 'totalDebt', 'total_debt_B', 'sub-row'),
        row('  Deferred Revenue', 'deferredRevenue', css='sub-row'),
        row('  Other Non-Current Liabilities', 'otherNonCurrentLiabilities', css='sub-row'),
        row("Shareholders' Equity", 'totalStockholdersEquity', 'equity_B', 'highlight-row'),
        row('  Retained Earnings', 'retainedEarnings', css='sub-row'),
    ]
    # Remove rows where ALL historical values are "—" (field not in FMP data)
    rows = [(l, c, s) for l, c, s in rows if any(v != '—' for v in c)]
    return headers, rows


def build_cf_table(data):
    """Build merged CF table: historical + LTM + forecast."""
    cf_raw = sorted(data.get('cf_raw') or [], key=lambda x: x.get('date', ''))
    hist = cf_raw[-HIST_YEARS:]
    step0 = data.get('step0') or {}
    is_raw = sorted(data.get('is_raw') or [], key=lambda x: x.get('date', ''))
    is_by_yr = {x.get('date', '')[:4]: x for x in is_raw}
    fc_base = safe_get(data.get('forecast'), 'base_case') or {}
    fc_years = sorted([k for k in fc_base if k.startswith('FY+')])
    cf_ltm = safe_get(step0, 'cf_ltm') or {}

    headers = [fy_label(x['date']) for x in hist]
    headers.append("LTM")
    headers += [fc_label(data, fy) for fy in fc_years]

    def row(label, fmp_key, ltm_key=None, fc_key=None, css='', abs_val=False):
        cells = []
        for x in hist:
            v = x.get(fmp_key)
            if abs_val and v: v = abs(v)
            cells.append(fmt_M(v) if v else '—')
        ltm_v = cf_ltm.get(ltm_key) if ltm_key else None
        cells.append(fmt_B(ltm_v) if ltm_v is not None else '—')
        for fy in fc_years:
            v = safe_get(fc_base, fy, fc_key) if fc_key else None
            cells.append(fmt_B(v) if v is not None else '—')
        return (label, cells, css)

    rows = [
        row('Operating Cash Flow', 'operatingCashFlow', 'ocf_B', 'ocf_B'),
        row('Capital Expenditure', 'capitalExpenditure', 'capex_B', 'capex_B', abs_val=True),
        row('Free Cash Flow', 'freeCashFlow', 'fcf_B', 'standard_fcf_B'),
        row('SBC', 'stockBasedCompensation', 'sbc_B', 'sbc_B', css='sub-row'),
        row('Strict FCF (FCF-SBC)', None, 'strict_fcf_B', 'strict_fcf_B', css='highlight-row'),
    ]

    # FCF Margin
    fm_cells = []
    for x in hist:
        fcf = x.get('freeCashFlow', 0) or 0
        yr = x.get('date', '')[:4]
        rev = is_by_yr.get(yr, {}).get('revenue', 1) or 1
        fm_cells.append(fmt_pct(fcf/rev*100) if fcf and rev else '—')
    fm_cells.append(fmt_pct(cf_ltm.get('fcf_margin_pct')))
    for fy in fc_years:
        fcf_v = safe_get(fc_base, fy, 'standard_fcf_B')
        rev_v = safe_get(fc_base, fy, 'revenue_B')
        fm_cells.append(fmt_pct(fcf_v/rev_v*100) if fcf_v and rev_v else '—')
    rows.append(('  FCF Margin', fm_cells, 'sub-row margin-row'))

    rows.append(row('Share Buyback', 'commonStockRepurchased', 'buyback_B', 'buyback_budget_B', abs_val=True))
    rows.append(row('Dividends Paid', 'commonDividendsPaid', 'dividends_B', 'total_dividends_B', abs_val=True))

    # Dividend per share (forecast only)
    dps_cells = ['—'] * len(hist) + ['—']
    for fy in fc_years:
        dps = safe_get(fc_base, fy, 'dividend_per_share')
        dps_cells.append(fmt_eps(dps) if dps else '—')
    rows.append(('  DPS', dps_cells, 'sub-row'))

    # Shares
    sh_cells = []
    for x in hist:
        yr = x.get('date', '')[:4]
        v = is_by_yr.get(yr, {}).get('weightedAverageShsOutDil')
        sh_cells.append(f"{v/1e6:.1f}M" if v else '—')
    ltm_sh = safe_get(step0, 'is_ltm', 'shares_B')
    sh_cells.append(f"{ltm_sh*1000:.1f}M" if ltm_sh else '—')
    for fy in fc_years:
        v = safe_get(fc_base, fy, 'ending_shares_M')
        sh_cells.append(f"{v:.1f}M" if v is not None else '—')
    rows.append(('Diluted Shares', sh_cells, ''))

    return headers, rows, fc_years


# ═══════════════════════════════════════════════════════════════════════════
# HTML Table Renderer
# ═══════════════════════════════════════════════════════════════════════════

def _is_forecast_col(hdr):
    """Check if header is a forecast column (ends with E, e.g. FY2026E)."""
    return bool(re.match(r'^FY\d{4}E$', hdr))

def render_table(headers, rows, table_id=""):
    """Render table with FY+1E/FY+5E column highlighting."""
    # Find first and last forecast columns for dual-color highlighting
    fc_indices = [i for i, h in enumerate(headers) if _is_forecast_col(h)]
    fy1_idx = fc_indices[0] if fc_indices else -1
    fy5_idx = fc_indices[-1] if fc_indices else -1

    h = f'<div class="table-wrapper"><table id="{table_id}" class="data-table">\n<thead><tr><th></th>'
    for i, hdr in enumerate(headers):
        css = ""
        if i == fy1_idx:
            css = ' class="fc-col fy1-col"'
        elif i == fy5_idx and fy5_idx != fy1_idx:
            css = ' class="fc-col fy5-col"'
        elif _is_forecast_col(hdr):
            css = ' class="fc-col"'
        elif "LTM" in hdr:
            css = ' class="ltm-col"'
        h += f'<th{css}>{hdr}</th>'
    h += '</tr></thead>\n<tbody>\n'

    for ri, (label, cells, css_class) in enumerate(rows):
        # Zebra striping for non-sub rows
        stripe = ' zebra' if ri % 2 == 0 else ''
        rc = f' class="{css_class}{stripe}"' if css_class else (f' class="{stripe.strip()}"' if stripe.strip() else '')
        h += f'<tr{rc}><td class="row-label">{label}</td>'
        for i, cell in enumerate(cells):
            tc = ""
            if i == fy1_idx: tc = ' class="fy1-cell"'
            elif i == fy5_idx and fy5_idx != fy1_idx: tc = ' class="fy5-cell"'
            elif i < len(headers) and _is_forecast_col(headers[i]): tc = ' class="fc-cell"'
            elif i < len(headers) and "LTM" in headers[i]: tc = ' class="ltm-cell"'
            h += f'<td{tc}>{cell}</td>'
        h += '</tr>\n'

    h += '</tbody></table></div>\n'
    return h


# ═══════════════════════════════════════════════════════════════════════════
# Section Builders
# ═══════════════════════════════════════════════════════════════════════════

def sec_overview(data):
    h14 = data.get('h14') or {}; step0 = data.get('step0') or {}
    h17 = data.get('h17') or {}; h1316 = data.get('h1316') or {}
    ticker = data['ticker']; name = h14.get('company_name', ticker)
    rec = h17.get('recommendation', 'N/A')
    price = safe_get(step0, 'valuation', 'price', default=0)
    target = h1316.get('blended_target', 0); upside = h1316.get('blended_vs_current_pct', 0)
    rc = REC_CLR.get(rec, CLR['muted'])
    biz = h14.get('business_model_zh') or h14.get('business_model', '')
    return f"""
    <div class="section" id="overview">
      <div class="ov-header">
        <div><h1 class="ticker-t">{ticker}</h1>
          <div class="co-name">{name}</div>
          <div class="ind-tag">{h14.get('sector','')} · {h14.get('industry','')}</div></div>
        <div class="ov-right">
          <div class="rec-badge" style="background:{rc}">{rec}</div>
          <div class="price-block"><span class="cur-p">{fmt_price(price)}</span>
            <span class="arr">→</span><span class="tgt-p">{fmt_price(target)}</span>
            <span class="up-pct" style="color:{CLR['green_b'] if upside and upside > 0 else CLR['red_b']}">({'+' if upside and upside > 0 else ''}{fmt_pct(upside)})</span></div></div>
      </div>
      <div class="biz-box"><h3>商业模式</h3><p>{biz}</p></div>
    </div>"""

def sec_metrics(data):
    s0 = data.get('step0') or {}; h5 = data.get('h5') or {}
    h6 = data.get('h6') or {}; h8 = data.get('h8') or {}
    pe = safe_get(s0, 'valuation', 'ltm_gaap_pe', default=0)
    mcap = safe_get(s0, 'valuation', 'market_cap_B', default=0)
    roe = h6.get('roe_pct', 0); fcfy = safe_get(s0, 'valuation', 'fcf_yield_pct', default=0)
    hc = h8.get('health_class', 'N/A'); ec = h8.get('elite_count', '')
    hclr = HEALTH_CLR.get(hc, CLR['muted'])
    s5d = data.get('step5') or {}
    pe_ch = s5d.get('pe_channel') or {}
    pe_p50 = pe_ch.get('p50') or h5.get('pe_p50', 0)
    items = [
        ('LTM PE', f'{fmt_num(pe,1)}x'), ('Market Cap', fmt_B(mcap)), ('ROE', fmt_pct(roe)),
        ('FCF Yield', fmt_pct(fcfy)),
        ('Health', f'<span style="color:{hclr}">{hc} {ec}</span>'),
        ('PE P50 (10yr)', f'{fmt_num(pe_p50,1)}x'),
    ]
    cards = ''.join(f'<div class="m-card"><div class="m-label">{l}</div><div class="m-val">{v}</div></div>' for l,v in items)
    return f'<div class="metrics-bar">{cards}</div>'

def sec_moat(data):
    h14 = data.get('h14') or {}
    moat_dims = h14.get('moat_dimensions', {})
    ms = h14.get('moat_total') or h14.get('moat_score', 0)
    mm = h14.get('moat_max', 100)
    # Auto-detect grade from score
    if mm == 10:
        mg = 'ELITE' if ms >= 8 else 'STRONG' if ms >= 6 else 'MODERATE' if ms >= 4 else 'WEAK'
    else:
        mg = h14.get('moat_grade') or ('ELITE' if ms >= 80 else 'STRONG' if ms >= 60 else 'MODERATE' if ms >= 40 else 'WEAK')
    gc = MOAT_CLR.get(mg, CLR['muted'])
    dim_descs = {
        'switching_cost': ('Switching Cost', '客户锁定'),
        'network_effect': ('Network Effect', '网络效应'),
        'cost_advantage': ('Cost Advantage', '成本优势'),
        'intangible_assets': ('Intangible Assets', '无形资产'),
        'scale_economy': ('Scale Economy', '规模经济'),
    }
    dh = ""
    for key, dim in moat_dims.items():
        label, desc = dim_descs.get(key, (key.replace('_',' ').title(), ''))
        score = dim.get('score', 0) if isinstance(dim, dict) else dim
        # Normalize to percentage: handle both /2 (max 10) and /20 (max 100) scales
        if mm <= 10:
            pct = score / 2 * 100
            bc = CLR['green_b'] if score >= 2 else CLR['yellow_b'] if score >= 1 else CLR['red_b']
        else:
            pct = score / 20 * 100
            bc = CLR['green_b'] if score >= 15 else CLR['yellow_b'] if score >= 8 else CLR['red_b']
        reasoning = dim.get('reasoning', '') if isinstance(dim, dict) else ''
        short = reasoning[:250] + ('...' if len(reasoning) > 250 else '')
        score_max = 2 if mm <= 10 else 20
        dh += f"""<div class="moat-dim">
          <div class="moat-dh"><span class="moat-dn">{label}</span><span class="moat-ds">{score}/{score_max}</span></div>
          <div class="moat-dd">{desc}</div>
          <div class="moat-bar-bg"><div class="moat-bar-f" style="width:{pct}%;background:{bc}"></div></div>
          <div class="moat-dt">{short}</div></div>"""
    return f"""<div class="section" id="moat"><h2>竞争护城河 Competitive Moat</h2>
      <div class="moat-sum"><span>Total: <strong>{ms}/{mm}</strong></span><span class="moat-gr" style="color:{gc}">{mg}</span></div>{dh}</div>"""

def sec_pros_cons(data):
    h14 = data.get('h14') or {}
    def fmt_items(items, icon, color):
        h = ""
        for it in items:
            # Support both formats: sub-fields (evidence/peer/financial) or single detail field
            ev = it.get('evidence','')
            peer = it.get('peer_comparison','')
            fin = it.get('financial_transmission','')
            detail = it.get('detail','')
            if ev or peer or fin:
                body = ""
                if ev: body += f'<p><strong>Evidence:</strong> {fmt_inline(ev)}</p>'
                if peer: body += f'<p><strong>Peer:</strong> {fmt_inline(peer)}</p>'
                if fin: body += f'<p><strong>Financial Impact:</strong> {fmt_inline(fin)}</p>'
            elif detail:
                body = f'<p>{fmt_inline(detail)}</p>'
            else:
                body = '<p>N/A</p>'
            h += f"""<div class="pc-card" style="border-left:4px solid {color}">
              <div class="pc-title">{icon} {it.get('title','')}</div>
              <div class="pc-body">{body}</div></div>"""
        return h
    ph = fmt_items(h14.get('pros',[]), '+', CLR['green_b'])
    ch = fmt_items(h14.get('cons',[]), '−', CLR['red_b'])
    return f"""<div class="section" id="pros-cons"><h2>投资论点 Investment Thesis</h2>
      <div class="pc-grid"><div class="pc-col"><h3 class="pros-h">优势 Strengths</h3>{ph}</div>
      <div class="pc-col"><h3 class="cons-h">风险 Risks</h3>{ch}</div></div></div>"""

def sec_pe_channel(data):
    h5 = data.get('h5') or {}; s0 = data.get('step0') or {}
    s5d = data.get('step5') or {}
    pe_ch = s5d.get('pe_channel') or {}
    cpe = pe_ch.get('current_ttm_pe') or safe_get(s0, 'valuation', 'ltm_gaap_pe', default=0)
    ps = [('Current', cpe, True)]
    for p in [10,25,50,75,90]:
        val = pe_ch.get(f'p{p}') or h5.get(f'pe_p{p}', 0)
        ps.append((f'P{p}', val, False))
    items = ''.join(f'<div class="pe-it"><span class="pe-lb">{l}</span><span class="pe-vl{" hl" if hl else ""}">{fmt_num(v,1)}x</span></div>' for l,v,hl in ps)
    gng = h5.get('gng_ratio_median') or h5.get('gaap_nongaap_ratio_5yr_median', 1.0)
    gng_d = s5d.get('gng_ratio', {})
    if gng_d and gng == 1.0:
        gng = gng_d.get('median', 1.0)
    return f"""<div class="pe-ch"><h4>PE Percentile Channel (10yr)</h4><div class="pe-grid">{items}</div>
      <div class="pe-gng">GAAP/Non-GAAP Ratio (5yr median): <strong>{fmt_num(gng,3)}</strong></div></div>"""

def sec_is(data):
    headers, rows, _ = build_is_table(data)
    tbl = render_table(headers, rows, "is-table")
    prose = prose_with_collapse(data.get('step5_md', ''), "展开利润表完整分析")
    return f"""<div class="section" id="is"><h2>利润表 Income Statement</h2>
      <div class="tbl-note">Historical (10yr) + LTM + Forecast (5yr Base Case)</div>{tbl}
      {prose}</div>"""

def sec_bs(data):
    headers, rows = build_bs_table(data)
    tbl = render_table(headers, rows, "bs-table")
    h6 = data.get('h6') or {}
    ratios = [('ROE', fmt_pct(h6.get('roe_pct'))), ('ROA', fmt_pct(h6.get('roa_pct'))),
              ('ROIC', fmt_pct(h6.get('roic_pct'))), ('D/E', fmt_num(h6.get('debt_equity'))),
              ('Int. Coverage', f"{fmt_num(h6.get('interest_coverage'),1)}x"),
              ('Net Debt', fmt_B(h6.get('net_debt_B')))]
    rh = ''.join(f'<div class="r-item"><span class="r-lb">{l}</span><span class="r-val">{v}</span></div>' for l,v in ratios)
    prose = prose_with_collapse(data.get('step6_md', ''), "展开资产负债表完整分析")
    return f"""<div class="section" id="bs"><h2>资产负债表 Balance Sheet</h2>
      <div class="tbl-note">Latest column = most recent quarter snapshot (not TTM)</div>{tbl}
      <div class="ratio-grid">{rh}</div>
      {prose}</div>"""

def sec_cf(data):
    headers, rows, _ = build_cf_table(data)
    tbl = render_table(headers, rows, "cf-table")
    prose = prose_with_collapse(data.get('step7_md', ''), "展开现金流完整分析")
    return f"""<div class="section" id="cf"><h2>现金流量表 Cash Flow</h2>
      <div class="tbl-note">FCF = OCF - CapEx | Strict FCF = FCF - SBC | Buyback & Dividends forecast included</div>{tbl}
      {prose}</div>"""

def sec_consensus(data):
    h912 = data.get('h912') or {}
    cc = h912.get('consensus_comparison', {})
    guidance = h912.get('management_guidance_referenced', [])
    if not cc: return ""
    # Extract year pairs dynamically
    pairs = []
    for key in sorted(cc.keys()):
        m = re.match(r'fy(\d+)_our_eps', key)
        if m:
            yr = m.group(1)
            our = cc.get(f'fy{yr}_our_eps', 0)
            cons = cc.get(f'fy{yr}_consensus_eps', 0)
            diff_pct = ((our - cons) / cons * 100) if cons else 0
            pairs.append((f'FY20{yr}E', our, cons, diff_pct))
    note = cc.get('note', '')
    tbl = '<table class="data-table"><thead><tr><th class="row-label-th"></th>'
    for yr, _, _, _ in pairs: tbl += f'<th>{yr}</th>'
    tbl += '</tr></thead><tbody>'
    tbl += '<tr><td class="row-label">Our EPS Estimate</td>' + ''.join(f'<td><strong>{fmt_eps(o)}</strong></td>' for _, o, _, _ in pairs) + '</tr>'
    tbl += '<tr class="zebra"><td class="row-label">Consensus EPS</td>' + ''.join(f'<td>{fmt_eps(c)}</td>' for _, _, c, _ in pairs) + '</tr>'
    tbl += '<tr class="highlight-row"><td class="row-label">Difference</td>' + ''.join(f'<td style="color:{"var(--green)" if d>0 else "var(--red)"}">{"+" if d>0 else ""}{d:.1f}%</td>' for _, _, _, d in pairs) + '</tr>'
    tbl += '</tbody></table>'
    note_html = f'<p class="cons-note">{fmt_inline(note)}</p>' if note else ''
    guid_html = ''
    if guidance:
        guid_html = '<div class="guid-box"><h4>Management Guidance Referenced</h4><ul>'
        for g in guidance: guid_html += f'<li>{fmt_inline(g)}</li>'
        guid_html += '</ul></div>'
    return f"""<div class="section" id="consensus"><h2>预测 vs 共识 Our Estimates vs Consensus</h2>
      {tbl}{note_html}{guid_html}</div>"""

def sec_health(data):
    h8 = data.get('h8') or {}
    hs = h8.get('health_score', {})
    hc = hs.get('health_class') or h8.get('health_class', 'N/A')
    ec = hs.get('elite_count') or h8.get('elite_count', '')
    sc = hs.get('sound_count', 0)
    fc = hs.get('fragile_count', 0)
    dc = hs.get('distressed_count', 0)
    hclr = HEALTH_CLR.get(hc, CLR['muted'])
    # Support both flat pillar_ratings and nested health_score.pillars
    pillars = h8.get('pillar_ratings') or hs.get('pillars', {})
    ph = ""
    for k, v in pillars.items():
        label = k.replace('_', ' ').title()
        if isinstance(v, dict):
            rating = v.get('rating', 'N/A')
            metric = v.get('metric', '')
            val = v.get('value', '')
            val_str = f'{val}' if val != '' else ''
        else:
            rating = v
            metric = ''
            val_str = ''
        c = HEALTH_CLR.get(rating, CLR['muted'])
        detail = f'<span class="p-metric">{metric}: {val_str}</span>' if metric else ''
        ph += f'<div class="pillar"><div class="p-top"><span class="p-nm">{label}</span><span class="p-rt" style="color:{c}">{rating}</span></div>{detail}</div>'
    verdict = h8.get('verdict', '')
    art = h8.get('articulation', {})
    art_str = ''
    if art:
        art_str = f'<div class="art-badge">Articulation: <strong>{art.get("passed",0)}/{art.get("total_checks",0)}</strong> checks passed</div>'
    counts = f'<span style="color:{CLR["green_b"]}">{ec} ELITE</span> · <span style="color:{CLR["blue_b"]}">{sc} SOUND</span>'
    if fc: counts += f' · <span style="color:{CLR["yellow_b"]}">{fc} FRAGILE</span>'
    if dc: counts += f' · <span style="color:{CLR["red_b"]}">{dc} DISTRESSED</span>'
    prose = prose_with_collapse(data.get('step8_md', ''), "展开财务健康完整分析")
    return f"""<div class="section" id="health"><h2>财务健康度 Financial Health</h2>
      <div class="health-hdr"><div class="health-bdg" style="background:{hclr}">{hc}</div>
        <div class="health-det">{counts}</div></div>
      {art_str}
      <div class="pillar-grid">{ph}</div>
      {f'<div class="health-verdict">{verdict}</div>' if verdict else ''}
      {prose}</div>"""

def sec_valuation(data):
    h1316 = data.get('h1316') or {}; h13pre = data.get('h13pre') or {}
    vo = data.get('valuation') or {}; s0 = data.get('step0') or {}
    active = h1316.get('active_models', []); excluded = h1316.get('excluded_models', [])
    mp = h1316.get('model_prices', {}); blended = h1316.get('blended_target', 0)
    upside = h1316.get('blended_vs_current_pct', 0); conf = h1316.get('model_confidence', 'N/A')
    wts = h1316.get('weights_used', {})

    models_html = ""

    # PE Model
    if 'PE' in active:
        pe_d = safe_get(vo, 'models', 'PE') or {}
        pe_yrs = safe_get(pe_d, 'per_year') or {}
        pe_tbl = '<table class="model-table"><thead><tr><th>Year</th><th>Non-GAAP EPS</th><th>Target PE</th><th>Target Price</th><th>vs Current</th></tr></thead><tbody>'
        sorted_yrs = sorted(pe_yrs.keys())
        for idx, yr in enumerate(sorted_yrs):
            yd = pe_yrs[yr]; rc = ' class="fy1-row"' if idx==0 else (' class="fy5-row"' if idx==len(sorted_yrs)-1 else '')
            yr_display = fc_label(data, yr)
            pe_tbl += f'<tr{rc}><td>{yr_display}</td><td>{fmt_eps(yd.get("nongaap_eps"))}</td><td>{fmt_num(yd.get("target_pe_nongaap"),1)}x</td><td>{fmt_price(yd.get("nongaap_target"))}</td><td>+{fmt_pct(yd.get("vs_current_pct"))}</td></tr>'
        pe_tbl += '</tbody></table>'
        models_html += f"""<div class="model-card">
          <div class="model-hdr"><span class="model-nm">PE Model</span><span class="model-wt">Weight: {wts.get('PE',0)*100:.0f}%</span><span class="model-tgt">{fmt_price(mp.get('PE'))}</span></div>
          <div class="model-meta">Dual-Path Divergence: {safe_get(pe_d,'avg_divergence_pct',default=0):.1f}% | Verdict: {safe_get(pe_d,'dual_path_verdict',default='N/A')}</div>
          {pe_tbl}</div>"""

    # EV/EBITDA — 5-year table
    if 'EV_EBITDA' in active:
        ev_d = safe_get(vo, 'models', 'EV_EBITDA') or {}
        ev_py = ev_d.get('per_year') or {}
        # Fallback: if no per_year, build from near_term/terminal (old format)
        if not ev_py:
            for lbl in ['near_term', 'terminal']:
                yd = ev_d.get(lbl, {})
                if yd.get('year'): ev_py[yd['year']] = yd
        ev_tbl = '<table class="model-table"><thead><tr><th>Year</th><th>EBITDA</th><th>Multiple</th><th>Target EV</th><th>Equity/Share</th></tr></thead><tbody>'
        sorted_ev = sorted(ev_py.keys())
        for idx, yr in enumerate(sorted_ev):
            yd = ev_py[yr]; rc = ' class="fy1-row"' if idx==0 else (' class="fy5-row"' if idx==len(sorted_ev)-1 else '')
            ev_tbl += f'<tr{rc}><td>{fc_label(data, yr)}</td><td>{fmt_B(yd.get("ebitda_B"))}</td><td>{yd.get("target_multiple",0):.1f}x</td><td>{fmt_B(yd.get("target_ev_B"))}</td><td>{fmt_price(yd.get("per_share"))}</td></tr>'
        ev_tbl += '</tbody></table>'
        models_html += f"""<div class="model-card">
          <div class="model-hdr"><span class="model-nm">EV/EBITDA Model</span><span class="model-wt">Weight: {wts.get('EV_EBITDA',0)*100:.0f}%</span><span class="model-tgt">{fmt_price(mp.get('EV_EBITDA'))}</span></div>
          {ev_tbl}</div>"""

    # DCF — active or excluded
    dcf_d = safe_get(vo, 'models', 'DCF') or {}
    if 'DCF' in active and dcf_d and dcf_d.get('valid', True):
        proj = dcf_d.get('projection_table') or []
        ka = dcf_d.get('key_assumptions') or {}
        vb = dcf_d.get('valuation_bridge') or {}
        wacc = ka.get('discount_rate_pct', 0)
        tg = ka.get('perpetual_growth_pct', 0)
        tv_pct = dcf_d.get('tv_pct_of_ev', 0)
        dcf_ps = dcf_d.get('dcf_per_share') or (vb.get('equity_value_per_share', 0))
        pv_s1 = dcf_d.get('pv_stage1_B', 0)
        pv_s2tv = dcf_d.get('pv_stage2_plus_tv_B', 0)
        pv_tv = dcf_d.get('pv_terminal_B', 0)

        dcf_tbl = '<table class="model-table"><thead><tr><th>Year</th><th>Revenue ($B)</th><th>Growth</th><th>SBC ($B)</th><th>CapEx ($B)</th><th>FCF ($B)</th><th>FCF Margin</th><th>PV of FCF ($B)</th></tr></thead><tbody>'
        for i, row in enumerate(proj):
            lbl = row.get('label', f'Year {i+1}')
            yr_display = fc_label(data, lbl) if 'FY+' in str(lbl) else lbl
            rc = ' class="fy1-row"' if i==0 else (' class="fy5-row"' if i==4 else '')
            if i == 5:
                dcf_tbl += f'<tr class="stage-divider"><td colspan="8">— Stage 2: Growth Decay ({ka.get("stage2_decay_factor",0.8):.0%} per year) —</td></tr>'
            fcf_b = row.get('fcf_B')
            pv_b = row.get('pv_fcf_B')
            cv_b = row.get('continuing_value_B')
            fcf_str = f'${fcf_b:,.1f}B' if fcf_b else '—'
            pv_str = f'${pv_b:,.1f}B' if pv_b else '—'
            if cv_b:
                pv_str += f'<br><span class="tv-tag">含 TV ${cv_b:,.0f}B</span>'
            gw = row.get('revenue_growth_pct')
            gw_str = f'{gw:.1f}%' if gw is not None else '—'
            fm = row.get('fcf_margin_pct')
            fm_str = f'{fm:.1f}%' if fm is not None else '—'
            sbc_b = row.get('sbc_B')
            sbc_str = f'${sbc_b:,.1f}B' if sbc_b else '—'
            capex_b = row.get('capex_B')
            capex_str = f'${capex_b:,.1f}B' if capex_b else '—'
            dcf_tbl += f'<tr{rc}><td>{yr_display}</td><td>${row.get("revenue_B",0):,.1f}B</td><td>{gw_str}</td><td>{sbc_str}</td><td>{capex_str}</td><td>{fcf_str}</td><td>{fm_str}</td><td>{pv_str}</td></tr>'
        dcf_tbl += '</tbody></table>'

        # Bridge waterfall
        ev_b = vb.get('enterprise_value_B', dcf_d.get('enterprise_value_B', 0))
        cash_b = vb.get('cash_B', 0)
        debt_b = vb.get('debt_B', 0)
        eq_b = vb.get('equity_value_B', dcf_d.get('equity_value_B', 0))
        shares_m = vb.get('shares_M', 0)
        bridge_html = f"""<div class="dcf-bridge">
          <div class="bridge-row"><span>PV Stage 1 (Year 1-5)</span><span>${pv_s1:,.1f}B</span></div>
          <div class="bridge-row"><span>PV Stage 2 + Terminal Value</span><span>${pv_s2tv:,.1f}B</span></div>
          <div class="bridge-row bridge-total"><span>Enterprise Value</span><span>${ev_b:,.0f}B</span></div>
          <div class="bridge-row bridge-add"><span>+ Cash</span><span>${cash_b:,.1f}B</span></div>
          <div class="bridge-row bridge-sub"><span>− Debt</span><span>${debt_b:,.1f}B</span></div>
          <div class="bridge-row bridge-total"><span>Equity Value</span><span>${eq_b:,.0f}B</span></div>
          <div class="bridge-row"><span>÷ Shares</span><span>{shares_m:,.0f}M</span></div>
          <div class="bridge-row bridge-final"><span>Intrinsic Value / Share</span><span>{fmt_price(dcf_ps)}</span></div>
        </div>""" if ev_b else ''

        # Sensitivity matrix: WACC × Terminal Growth
        sens_html = ''
        if wacc > 0 and tg > 0 and proj:
            fcf_10 = proj[-1].get('fcf_B', 0) if proj else 0
            wacc_range = [wacc - 1.0, wacc - 0.5, wacc, wacc + 0.5, wacc + 1.0]
            tg_range = [tg - 0.5, tg, tg + 0.5]
            sens_html = '<div class="dcf-sens"><h4>敏感性分析 Sensitivity Matrix ($/share)</h4>'
            sens_html += '<table class="sens-table"><thead><tr><th>WACC \\ Terminal g</th>'
            for g in tg_range:
                sens_html += f'<th>{g:.1f}%</th>'
            sens_html += '</tr></thead><tbody>'
            for w in wacc_range:
                wd = w / 100.0
                sens_html += f'<tr><td class="row-label">{w:.1f}%</td>'
                for g in tg_range:
                    gd = g / 100.0
                    if wd <= gd:
                        sens_html += '<td>N/A</td>'
                    else:
                        tv_s = (fcf_10 * (1 + gd)) / (wd - gd)
                        pv_tv_s = tv_s * pv_factor(wd, 10)
                        pv_fcf_sum = sum(r.get('fcf_B', 0) * pv_factor(wd, r.get('year_idx', i+1)) for i, r in enumerate(proj))
                        ev_s = pv_fcf_sum + pv_tv_s
                        eq_s = ev_s + cash_b - debt_b
                        ps_s = (eq_s * 1000) / shares_m if shares_m > 0 else 0
                        is_base = (abs(w - wacc) < 0.01 and abs(g - tg) < 0.01)
                        cls = ' class="sens-base"' if is_base else ''
                        sens_html += f'<td{cls}>{fmt_price(ps_s)}</td>'
                sens_html += '</tr>'
            sens_html += '</tbody></table></div>'

        models_html += f"""<div class="model-card">
          <div class="model-hdr"><span class="model-nm">DCF Model</span><span class="model-wt">Weight: {wts.get('DCF',0)*100:.0f}%</span><span class="model-tgt">{fmt_price(mp.get('DCF') or dcf_ps)}</span></div>
          <div class="model-meta">WACC: {wacc:.1f}% | Terminal Growth: {tg:.1f}% | TV as % of EV: {tv_pct:.0f}%</div>
          {dcf_tbl}{bridge_html}{sens_html}</div>"""
    elif 'DCF' in excluded:
        dcf_note = h13pre.get('dcf_reference_note', 'DCF excluded for this company type.')
        models_html += f"""<div class="model-card strat-iso">
          <div class="model-hdr"><span class="model-nm">DCF Model</span><span class="iso-badge">STRATEGIC ISOLATION</span></div>
          <div class="iso-body"><p class="iso-reason">{dcf_note}</p></div></div>"""

    # Generic excluded models (non-DCF)
    for ex_model in excluded:
        if ex_model == 'DCF': continue
        models_html += f"""<div class="model-card strat-iso">
          <div class="model-hdr"><span class="model-nm">{ex_model} Model</span><span class="iso-badge">EXCLUDED</span></div>
          <div class="iso-body"><p class="iso-note">Excluded from blend per company type routing.</p></div></div>"""

    # EV/Revenue — 5-year table
    if 'EV_Revenue' in active:
        evr_d = safe_get(vo, 'models', 'EV_Revenue') or {}
        evr_py = evr_d.get('per_year') or {}
        if not evr_py:
            for lbl in ['near_term', 'mid_term', 'terminal']:
                yd = evr_d.get(lbl, {})
                if yd.get('year'): evr_py[yd['year']] = yd
        evr_tbl = '<table class="model-table"><thead><tr><th>Year</th><th>Revenue</th><th>Multiple</th><th>Target EV</th><th>Equity/Share</th></tr></thead><tbody>'
        sorted_evr = sorted(evr_py.keys())
        for idx, yr in enumerate(sorted_evr):
            yd = evr_py[yr]; rc = ' class="fy1-row"' if idx==0 else (' class="fy5-row"' if idx==len(sorted_evr)-1 else '')
            evr_tbl += f'<tr{rc}><td>{fc_label(data, yr)}</td><td>{fmt_B(yd.get("revenue_B"))}</td><td>{yd.get("target_multiple",0):.1f}x</td><td>{fmt_B(yd.get("target_ev_B"))}</td><td>{fmt_price(yd.get("per_share"))}</td></tr>'
        evr_tbl += '</tbody></table>'
        models_html += f"""<div class="model-card">
          <div class="model-hdr"><span class="model-nm">EV/Revenue Model</span><span class="model-wt">Weight: {wts.get('EV_Revenue',0)*100:.0f}%</span><span class="model-tgt">{fmt_price(mp.get('EV_Revenue'))}</span></div>
          {evr_tbl}</div>"""

    # DDM
    if 'DDM' in active:
        ddm_d = safe_get(vo, 'models', 'DDM') or {}
        models_html += f"""<div class="model-card">
          <div class="model-hdr"><span class="model-nm">DDM Model</span><span class="model-wt">Weight: {wts.get('DDM',0)*100:.0f}%</span><span class="model-tgt">{fmt_price(mp.get('DDM'))}</span></div>
          <div class="model-meta">Div Yield: {safe_get(ddm_d,'dividend_yield_pct',default=0):.1f}% | Div Growth: {safe_get(ddm_d,'dividend_growth_pct',default=0):.1f}%</div></div>"""

    # Blended
    cc = CONF_CLR.get(conf, CLR['muted'])
    blended_html = f"""<div class="blended-sum">
      <div class="bl-tgt"><div class="bl-label">加权目标价 Blended Target</div>
        <div class="bl-price">{fmt_price(blended)}</div>
        <div class="bl-up" style="color:{CLR['green_b'] if upside and upside > 0 else CLR['red_b']}">{"+" if upside and upside > 0 else ""}{fmt_pct(upside)} {"upside" if upside and upside > 0 else "downside"}</div></div>
      <div class="bl-meta"><span>置信度: <strong style="color:{cc}">{conf}</strong></span>
        <span>模型方差: {fmt_pct(h1316.get('model_variance_pct'))}</span>
        <span>PEG: {fmt_num(h1316.get('peg_ratio'))}</span></div></div>"""

    # Sanity Gates
    gates = safe_get(vo, 'sanity_gates', 'gates') or []
    gh = '<div class="gates-grid">'
    for g in gates:
        sc = CLR['green_b'] if g.get('result')=='PASS' else CLR['red_b']
        gh += f'<div class="gate-it"><span class="gate-st" style="color:{sc}">{g.get("result","")}</span><span class="gate-nm">{g.get("name","")}</span><span class="gate-vl">{g.get("value","")}</span></div>'
    gh += '</div>'

    interp_prose = prose_with_collapse(data.get('step15_md', ''), "展开估值模型完整解读")

    return f"""<div class="section" id="valuation"><h2>估值分析 Valuation</h2>
      <div class="val-method">Method: {' + '.join(f'{m} {wts.get(m,0)*100:.0f}%' for m in active)}{f' | Excluded: {", ".join(excluded)}' if excluded else ''}</div>
      {models_html}{blended_html}
      <h3>合理性检验 Sanity Gates ({safe_get(vo,"sanity_gates","overall",default="N/A")})</h3>{gh}
      <h3>模型解读 Model Interpretation</h3>{interp_prose}</div>"""

def sec_industry(data):
    h13pre = data.get('h13pre') or {}
    analysis = md_to_html(data.get('step14_md', ''))
    ct = h13pre.get('company_type_label', '')
    return f"""<div class="section" id="industry"><h2>行业分析 Industry Analysis: {ct}</h2>
      <details class="industry-detail"><summary>展开行业分析详情 ▶</summary>
      <div class="analysis-prose">{analysis}</div></details></div>"""

def sec_scenarios(data):
    h17 = data.get('h17') or {}; h1316 = data.get('h1316') or {}
    rec = h17.get('recommendation', 'N/A')
    exp_r = h17.get('expected_annual_return_pct') or safe_get(h17,'expected_value_5yr','weighted_annualized_pct',default=0)
    rr_raw = h17.get('risk_reward_ratio', 0) or 0
    rr = rr_raw if isinstance(rr_raw, (int, float)) else 0
    # Scenarios: try h17 first, fallback to h1316
    scenarios = h17.get('scenarios') or h1316.get('scenarios') or {}
    # Auto-calculate risk/reward if not provided
    if not rr or rr < 0.01:
        current = h17.get('current_price') or data.get('current_price') or 0
        s_bull = scenarios.get('bull') or safe_get(h1316, 'scenarios', 'bull', default={})
        s_bear = scenarios.get('bear') or safe_get(h1316, 'scenarios', 'bear', default={})
        s_base = scenarios.get('base') or safe_get(h1316, 'scenarios', 'base', default={})
        bull_tgt = s_bull.get('fy5_target') or s_bull.get('target') or 0
        bear_tgt = s_bear.get('fy5_target') or s_bear.get('target') or 0
        base_tgt = s_base.get('fy5_target') or s_base.get('target') or 0
        if current and bear_tgt and current > bear_tgt and bull_tgt > current:
            # Standard: upside / downside from current price
            rr = (bull_tgt - current) / (current - bear_tgt)
        elif base_tgt and bear_tgt and bull_tgt and base_tgt > bear_tgt:
            # All scenarios positive: use skew ratio (bull-base) / (base-bear)
            rr = (bull_tgt - base_tgt) / (base_tgt - bear_tgt)
    # Merge probability from h17.scenario_probabilities if available
    sp = h17.get('scenario_probabilities') or {}
    for key in ['bull','base','bear']:
        if key in scenarios and not scenarios[key].get('prob'):
            scenarios[key]['prob'] = safe_get(sp, key, 'probability_pct', default='')
    rc = REC_CLR.get(rec, CLR['muted'])

    stbl = '<table class="scenario-tbl"><thead><tr><th>Scenario</th><th>Prob.</th><th>FY+5 EPS</th><th>PE</th><th>5yr Target</th><th>Dividend</th><th>Total Return</th><th>Annualized</th></tr></thead><tbody>'
    for key, label, color in [('bull','Bull',CLR['green_b']),('base','Base',CLR['blue_b']),('bear','Bear',CLR['yellow_b'])]:
        s = scenarios.get(key, {})
        tgt = s.get('target') or s.get('fy5_target') or 0
        div5 = s.get('dividend_5yr_cumulative') or safe_get(h17,'total_return_components','cumulative_dividends_5yr',default=0)
        stbl += f'<tr style="border-left:4px solid {color}"><td><strong style="color:{color}">{label}</strong></td><td>{s.get("prob","")}%</td><td>{fmt_eps(s.get("fy5_nongaap_eps") or s.get("fy5_gaap_eps"))}</td><td>{fmt_num(s.get("fy5_pe"),1)}x</td><td>{fmt_price(tgt)}</td><td>{fmt_price(div5)}</td><td>{fmt_pct(s.get("total_return_pct"))}</td><td><strong>{fmt_pct(s.get("annualized_pct"))}</strong></td></tr>'
    stbl += '</tbody></table>'

    def _to_str(val, max_chars=350):
        if isinstance(val, list):
            parts = []
            for item in val:
                if isinstance(item, dict):
                    parts.append(f"{item.get('event','')}: {item.get('impact','')}")
                else:
                    parts.append(str(item))
            val = ' | '.join(parts)
        return truncate_text(str(val or ''), max_chars)
    thesis = _to_str(h17.get('key_thesis', ''))
    risk = _to_str(h17.get('primary_risk', ''))
    catalyst = _to_str(h17.get('catalyst_timeline', ''))
    return f"""<div class="section" id="scenarios"><h2>情景分析与建议 Scenarios</h2>
      <div class="rec-sum"><div class="rec-big" style="color:{rc}">{rec}</div>
        <div class="rec-det"><span>预期年化回报: <strong>{fmt_pct(exp_r)}</strong></span>
          <span>风险收益比: <strong>{f'{rr:.1f}:1' if rr and rr > 0.01 else 'N/A'}</strong></span></div></div>
      <div class="rec-note" style="font-size:0.78em;color:#888;margin-top:2px">{
        '(5yr Bull/Bear 均高于现价，比率=上偏/下偏 vs Base)' if (rr and rr > 0.01 and bear_tgt and current and bear_tgt > current) else ''
      }</div>
      {stbl}
      <div class="box-thesis"><h4>核心论点 Key Thesis</h4><p>{fmt_inline(thesis)}</p></div>
      <div class="box-risk"><h4>主要风险 Primary Risk</h4><p>{fmt_inline(risk)}</p></div>
      <div class="box-cat"><h4>催化剂时间线 Catalyst Timeline</h4><p>{fmt_inline(catalyst)}</p></div></div>"""


# ═══════════════════════════════════════════════════════════════════════════
# CSS
# ═══════════════════════════════════════════════════════════════════════════

CSS = """
/* ═══ BLACK-GOLD INVESTMENT BANK THEME ═══
   Design: Pure black base → charcoal cards → gold accents
   Contrast ratio: bg(#0a0a0a) → card(#161616) → card2(#1e1e1e) = clear 3-layer depth
   Colors: Muted institutional tones, not gaming/crypto neon */

:root{
  --bg:#f4f2ed;         /* warm parchment — light, easy on eyes */
  --card:#ffffff;       /* white card — clean separation */
  --card2:#f8f6f1;      /* inner card / table header — subtle cream */
  --bdr:#e0ddd6;        /* warm border */
  --bdr2:#ccc9c0;       /* stronger border for emphasis */
  --text:#2c2a26;       /* dark warm charcoal — primary text */
  --dim:#6b6860;        /* muted brown-gray — secondary text */
  --gold:#8b7332;       /* darker institutional gold — headers */
  --gold-dim:#a8924a;   /* lighter gold for accents */
  --green:#2e7d54;      /* positive: PASS / ELITE / BUY / strengths */
  --red:#a63d3d;        /* negative: FAIL / DISTRESSED / SELL / risks */
  --yellow:#b8860b;     /* caution: WARNING / MODERATE / HOLD / watch */
  --blue:#3a6d9e;       /* neutral: info / SOUND / Base Case */
  --green-bright:#4caf7c;  /* lighter green for badges/accents */
  --red-bright:#c75050;    /* lighter red for badges/accents */
  --yellow-bright:#d4a84c; /* lighter amber for badges/accents */
  --blue-bright:#5a8ec7;   /* lighter blue for badges/accents */
  --green-bg:rgba(46,125,84,.06);
  --red-bg:rgba(166,61,61,.06);
  --yellow-bg:rgba(184,134,11,.06);
  --blue-bg:rgba(58,109,158,.06);
  --fy1-bg:rgba(58,109,158,.08);
  --fy1-bdr:#3a6d9e;
  --fy5-bg:rgba(120,90,160,.08);
  --fy5-bdr:#785aa0;
}
*{margin:0;padding:0;box-sizing:border-box}
body{background:var(--bg);color:var(--text);
  font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,sans-serif;
  font-size:15px;line-height:1.65;padding:32px 24px;max-width:1400px;margin:0 auto}

/* ── Sections ── */
.section{background:var(--card);border-radius:8px;padding:28px 32px;margin-bottom:28px;border:1px solid var(--bdr)}
.section h2{color:var(--gold);font-size:18px;margin-bottom:18px;border-bottom:1px solid var(--gold-dim);padding-bottom:10px;
  font-weight:600;letter-spacing:.5px;text-transform:uppercase}
.section h3{color:var(--gold);font-size:15px;margin:22px 0 10px;font-weight:600}

/* ── Overview ── */
.ov-header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:24px}
.ticker-t{font-size:38px;color:#1a1816;font-weight:800;letter-spacing:3px}
.co-name{font-size:17px;color:var(--dim);margin-top:4px;font-weight:300}
.ind-tag{font-size:12px;color:var(--gold);margin-top:6px;letter-spacing:.5px}
.ov-right{text-align:right}
.rec-badge{display:inline-block;padding:6px 28px;border-radius:4px;font-weight:700;font-size:16px;color:#fff;margin-bottom:10px;letter-spacing:1px}
.price-block{font-size:16px}.cur-p{color:var(--dim)}.arr{color:var(--gold-dim);margin:0 10px}
.tgt-p{color:#1a1816;font-weight:700}.up-pct{font-weight:700;margin-left:6px}
.biz-box{background:var(--card2);padding:18px 22px;border-radius:6px;border-left:3px solid var(--gold-dim)}
.biz-box h3{color:var(--gold);font-size:13px;margin-bottom:8px;text-transform:uppercase;letter-spacing:.5px}
.biz-box p{color:var(--text);font-size:14px;line-height:1.75}

/* ── Metrics Bar ── */
.metrics-bar{display:grid;grid-template-columns:repeat(6,1fr);gap:14px;margin-bottom:28px}
.m-card{background:var(--card);padding:18px 12px;border-radius:6px;text-align:center;border:1px solid var(--bdr);
  transition:border-color .2s}
.m-card:hover{border-color:var(--gold-dim)}
.m-label{font-size:10px;color:var(--dim);text-transform:uppercase;letter-spacing:1.2px;font-weight:500}
.m-val{font-size:20px;font-weight:700;color:#1a1816;margin-top:6px}

/* ── Tables — THE CORE FIX ── */
.table-wrapper{overflow-x:auto;margin:14px 0}
.tbl-note{font-size:11px;color:var(--dim);margin-bottom:10px;font-style:italic;letter-spacing:.3px}
.data-table{width:100%;border-collapse:collapse;font-size:13px;white-space:nowrap;
  font-variant-numeric:tabular-nums}  /* tabular nums for column alignment */
.data-table th{background:var(--card2);padding:10px 14px;text-align:right;color:var(--gold);
  font-weight:600;font-size:12px;letter-spacing:.3px;border-bottom:2px solid var(--bdr2);position:sticky;top:0}
.data-table th:first-child{text-align:left}
.data-table td{padding:9px 14px;text-align:right;border-bottom:1px solid var(--bdr);color:var(--text)}
.data-table td.row-label{text-align:left;font-weight:600;color:var(--text);min-width:170px;font-size:13px}
/* Zebra striping — visual breathing for dense tables */
.data-table tr.zebra td{background:rgba(0,0,0,.02)}
.data-table tr:hover td{background:rgba(139,115,50,.06)}
.data-table tr.sub-row td.row-label{padding-left:26px;font-weight:400;color:var(--dim);font-size:12px}
.data-table tr.margin-row td{color:var(--dim);font-size:12px;font-style:italic}
.data-table tr.highlight-row td{background:rgba(46,125,84,.08);font-weight:600;color:var(--text)}
/* Forecast column: gold header, subtle tint */
.data-table th.fc-col{color:var(--gold);font-style:italic}
.data-table th.fy1-col{background:var(--fy1-bg);border-bottom:2px solid var(--fy1-bdr);font-style:normal;font-weight:700}
.data-table th.fy5-col{background:var(--fy5-bg);border-bottom:2px solid var(--fy5-bdr);font-style:normal;font-weight:700}
.data-table th.ltm-col{background:rgba(139,115,50,.08);color:var(--gold)}
.data-table td.fy1-cell{background:var(--fy1-bg);font-weight:600}
.data-table td.fy5-cell{background:var(--fy5-bg);font-weight:600}
.data-table td.ltm-cell{background:rgba(139,115,50,.05)}
.data-table td.fc-cell{background:rgba(120,90,160,.04)}
/* Model tables */
.model-table tr.fy1-row td{background:var(--fy1-bg);font-weight:600}
.model-table tr.fy5-row td{background:var(--fy5-bg);font-weight:600}

/* ── Moat ── */
.moat-sum{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;padding:14px 18px;
  background:var(--card2);border-radius:6px;border:1px solid var(--bdr)}
.moat-gr{font-size:20px;font-weight:700}
.moat-dim{margin-bottom:14px;padding:14px 18px;background:var(--card2);border-radius:6px;border:1px solid var(--bdr)}
.moat-dh{display:flex;justify-content:space-between;margin-bottom:6px}
.moat-dn{font-weight:600;font-size:14px;color:var(--text)}.moat-ds{font-weight:700;color:var(--gold)}
.moat-dd{font-size:11px;color:var(--dim);margin-bottom:10px;text-transform:uppercase;letter-spacing:.3px}
.moat-bar-bg{height:4px;background:var(--bdr);border-radius:2px;overflow:hidden}
.moat-bar-f{height:100%;border-radius:2px}
.moat-dt{font-size:12px;color:var(--dim);margin-top:10px;line-height:1.6}

/* ── Pros/Cons ── */
.pc-grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.pros-h{color:var(--green)!important}.cons-h{color:var(--red)!important}
.pc-card{background:var(--card2);padding:18px;border-radius:6px;margin-bottom:14px;border:1px solid var(--bdr)}
.pc-title{font-weight:700;font-size:14px;margin-bottom:10px;color:#1a1816}
.pc-body p{font-size:14px;margin-bottom:8px;color:var(--dim);line-height:1.7}
.pc-body strong{color:var(--text)}

/* ── Ratios ── */
.ratio-grid{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin:18px 0}
.r-item{background:var(--card2);padding:14px;border-radius:6px;text-align:center;border:1px solid var(--bdr)}
.r-lb{display:block;font-size:10px;color:var(--dim);text-transform:uppercase;letter-spacing:1px}
.r-val{display:block;font-size:18px;font-weight:700;color:#1a1816;margin-top:6px}

/* ── Health ── */
.health-hdr{display:flex;align-items:center;gap:18px;margin-bottom:18px}
.health-bdg{padding:8px 28px;border-radius:4px;font-weight:700;font-size:15px;color:#fff;letter-spacing:1px}
.health-sc{font-size:14px;color:var(--dim)}
.health-det{font-size:13px;color:var(--dim)}
.health-verdict{font-size:13px;color:var(--dim);margin:12px 0;padding:10px 14px;background:var(--card2);border-radius:4px;border-left:3px solid var(--gold-dim);line-height:1.5}
.art-badge{font-size:13px;color:var(--dim);margin-bottom:14px}
.pillar-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:18px}
.pillar{display:flex;flex-direction:column;padding:12px 16px;background:var(--card2);border-radius:4px;border:1px solid var(--bdr)}
.p-top{display:flex;justify-content:space-between;align-items:center}
.p-nm{font-size:13px;color:var(--dim)}.p-rt{font-size:13px;font-weight:700}
.p-metric{font-size:11px;color:var(--dim);margin-top:4px;display:block}

/* ── Valuation ── */
.val-method{font-size:12px;color:var(--dim);margin-bottom:18px;padding:10px 14px;background:var(--card2);
  border-radius:4px;border:1px solid var(--bdr);letter-spacing:.3px}
.model-card{background:var(--card2);border-radius:8px;padding:22px;margin-bottom:18px;border:1px solid var(--bdr)}
.model-hdr{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}
.model-nm{font-size:16px;font-weight:700;color:#1a1816}
.model-wt{font-size:12px;color:var(--dim);letter-spacing:.3px}
.model-tgt{font-size:22px;font-weight:700;color:var(--gold)}
.model-meta{font-size:12px;color:var(--dim);margin-bottom:14px}
.model-table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
.model-table th{text-align:right;padding:9px 12px;color:var(--gold);border-bottom:1px solid var(--bdr2);font-weight:600;font-size:12px}
.model-table th:first-child{text-align:left}
.model-table td{padding:9px 12px;text-align:right;border-bottom:1px solid var(--bdr)}
.model-table td:first-child{text-align:left}

/* ── Strategic Isolation ── */
.strat-iso{border:1px solid var(--gold-dim);background:rgba(168,146,74,.06)}
.iso-badge{background:linear-gradient(135deg,var(--gold-dim),var(--gold));color:#fff;padding:4px 14px;
  border-radius:3px;font-size:10px;font-weight:800;letter-spacing:1.5px;text-transform:uppercase}
.iso-body{padding:10px 0}.iso-reason{font-size:13px;color:var(--text);margin-bottom:8px;line-height:1.6}
.iso-note{font-size:12px;color:var(--dim);font-style:italic}

/* ── Blended ── */
.blended-sum{background:var(--card2);border-radius:8px;padding:28px;margin:22px 0;text-align:center;
  border:1px solid var(--gold-dim);position:relative}
.blended-sum::before{content:'';position:absolute;top:0;left:0;right:0;height:2px;
  background:linear-gradient(90deg,transparent,var(--gold-dim),transparent)}
.bl-label{font-size:12px;color:var(--dim);margin-bottom:6px;text-transform:uppercase;letter-spacing:1px}
.bl-price{font-size:40px;font-weight:800;color:#1a1816}
.bl-up{font-size:18px;font-weight:700;margin-top:6px}
.bl-meta{display:flex;justify-content:center;gap:28px;margin-top:14px;font-size:13px;color:var(--dim)}

/* ── Gates ── */
.gates-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:14px 0}
.gate-it{display:flex;align-items:center;gap:10px;padding:10px 14px;background:var(--card2);
  border-radius:4px;font-size:12px;border:1px solid var(--bdr)}
.gate-st{font-weight:700;min-width:38px}.gate-nm{color:var(--text)}.gate-vl{color:var(--dim);margin-left:auto;font-size:11px}

/* ── Scenarios ── */
.rec-sum{display:flex;align-items:center;gap:28px;margin-bottom:22px}
.rec-big{font-size:34px;font-weight:800}
.rec-det{display:flex;flex-direction:column;gap:6px;font-size:14px;color:var(--dim)}
.scenario-tbl{width:100%;border-collapse:collapse;font-size:13px;margin:18px 0;font-variant-numeric:tabular-nums}
.scenario-tbl th{background:var(--card2);padding:11px 14px;text-align:right;color:var(--gold);
  border-bottom:2px solid var(--bdr2);font-size:12px;font-weight:600}
.scenario-tbl th:first-child{text-align:left}
.scenario-tbl td{padding:11px 14px;text-align:right;border-bottom:1px solid var(--bdr)}
.scenario-tbl td:first-child{text-align:left}
.box-thesis,.box-risk,.box-cat{padding:18px 22px;border-radius:6px;margin-top:14px}
.box-thesis{background:var(--green-bg);border-left:3px solid var(--green)}
.box-risk{background:var(--red-bg);border-left:3px solid var(--red)}
.box-cat{background:var(--blue-bg);border-left:3px solid var(--blue)}
.box-thesis h4,.box-risk h4,.box-cat h4{font-size:13px;margin-bottom:8px;color:var(--text);text-transform:uppercase;letter-spacing:.3px}
.box-thesis p,.box-risk p,.box-cat p{font-size:13px;color:var(--dim);line-height:1.7}

/* ── PE Channel ── */
.pe-ch{background:var(--card2);padding:18px;border-radius:6px;margin:18px 0;border:1px solid var(--bdr)}
.pe-ch h4{color:var(--gold);font-size:13px;margin-bottom:14px;text-transform:uppercase;letter-spacing:.5px}
.pe-grid{display:flex;gap:20px;justify-content:center;flex-wrap:wrap}
.pe-it{text-align:center;min-width:60px}.pe-lb{display:block;font-size:10px;color:var(--dim);text-transform:uppercase;letter-spacing:1px}
.pe-vl{display:block;font-size:18px;font-weight:700;color:var(--text);margin-top:4px}
.pe-vl.hl{color:var(--gold);font-size:22px}
.pe-gng{text-align:center;margin-top:12px;font-size:12px;color:var(--dim)}

/* ── Analysis Prose ── */
.analysis-prose{font-size:14px;line-height:1.8;color:var(--dim);margin-top:18px;padding-top:18px;border-top:1px solid var(--bdr)}
.analysis-prose h4{color:var(--gold);margin:18px 0 8px;font-size:14px;font-weight:600}
.analysis-prose h5{color:var(--text);margin:14px 0 6px;font-size:13px;font-weight:600}
.analysis-prose p{margin-bottom:12px}
.analysis-prose strong{color:var(--text)}
.analysis-prose ul{margin:8px 0 8px 20px}.analysis-prose li{margin-bottom:8px}
.analysis-prose code{background:var(--card2);padding:2px 6px;border-radius:3px;font-size:12px;color:var(--gold)}
.cons-note{font-size:13px;color:var(--dim);margin-top:14px;line-height:1.6;font-style:italic}
.guid-box{background:var(--card2);padding:16px 20px;border-radius:6px;margin-top:16px;border:1px solid var(--bdr)}
.guid-box h4{font-size:12px;color:var(--gold);text-transform:uppercase;letter-spacing:.5px;margin-bottom:10px}
.guid-box ul{margin:0 0 0 16px}.guid-box li{font-size:13px;color:var(--dim);margin-bottom:6px;line-height:1.5}
.industry-detail summary{cursor:pointer;font-size:14px;color:var(--gold);font-weight:600;padding:8px 0;user-select:none}
.industry-detail summary:hover{color:var(--gold-dim)}
.industry-detail[open] summary{margin-bottom:10px}

/* ── Summary Bullets + Collapsible ── */
.summary-bullets{margin:14px 0 8px 18px;padding:0}
.summary-bullets li{font-size:14px;line-height:1.75;color:var(--text);margin-bottom:10px}
.summary-bullets li strong{color:#1a1816}
.prose-collapse{margin-top:8px}
.prose-collapse summary{cursor:pointer;font-size:13px;color:var(--gold);font-weight:600;padding:8px 0;user-select:none}
.prose-collapse summary:hover{color:var(--gold-dim)}
.prose-collapse[open] summary{margin-bottom:8px}

/* ── DCF Bridge ── */
.dcf-bridge{max-width:420px;margin:18px auto;background:var(--card2);border-radius:8px;padding:18px 22px;border:1px solid var(--bdr)}
.bridge-row{display:flex;justify-content:space-between;padding:6px 0;font-size:14px;color:var(--dim);border-bottom:1px solid var(--bdr)}
.bridge-row:last-child{border-bottom:none}
.bridge-row span:last-child{font-weight:600;color:var(--text);font-variant-numeric:tabular-nums}
.bridge-total{font-weight:700;color:var(--text);border-top:2px solid var(--bdr2);padding-top:8px}
.bridge-total span{color:var(--text)!important}
.bridge-add span:first-child::before{content:'';color:var(--green)}
.bridge-sub span:first-child::before{content:'';color:var(--red)}
.bridge-final{background:rgba(139,115,50,.08);margin:6px -22px -18px;padding:12px 22px;border-radius:0 0 8px 8px}
.bridge-final span{color:var(--gold)!important;font-size:16px;font-weight:800}

/* ── DCF Sensitivity ── */
.dcf-sens{margin-top:18px}
.dcf-sens h4{color:var(--gold);font-size:13px;text-transform:uppercase;letter-spacing:.5px;margin-bottom:10px}
.sens-table{width:auto;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums;margin:0 auto}
.sens-table th{background:var(--card2);padding:8px 16px;text-align:center;color:var(--gold);border:1px solid var(--bdr);font-weight:600}
.sens-table td{padding:8px 16px;text-align:center;border:1px solid var(--bdr)}
.sens-table td.row-label{text-align:left;font-weight:600;color:var(--text);background:var(--card2)}
.sens-table td.sens-base{background:rgba(139,115,50,.12);font-weight:700;color:var(--gold)}
.tv-tag{font-size:11px;color:var(--dim);font-style:italic}
.stage-divider td{text-align:center!important;font-size:11px;color:var(--dim);font-style:italic;
  background:var(--card2);letter-spacing:.3px;padding:6px}

.report-footer{text-align:center;padding:28px;color:var(--dim);font-size:11px;letter-spacing:.5px;
  border-top:1px solid var(--bdr);margin-top:16px}

@media(max-width:900px){.metrics-bar{grid-template-columns:repeat(3,1fr)}.pc-grid{grid-template-columns:1fr}
.ratio-grid{grid-template-columns:repeat(3,1fr)}.pillar-grid{grid-template-columns:repeat(2,1fr)}.gates-grid{grid-template-columns:1fr}}
"""


def sec_pipeline_checklist(data):
    pv = data.get('pipeline_val') or {}
    h1316 = data.get('h1316') or {}
    h17 = data.get('h17') or {}
    checks = pv.get('checks', [])
    total = pv.get('total', 0)
    passed = pv.get('pass', 0)
    failed = pv.get('fail', 0)
    sanity = h1316.get('sanity_gates_overall', '')
    failures = h1316.get('sanity_gate_failures', [])
    conf = h1316.get('model_confidence', 'N/A')
    var_pct = h1316.get('model_variance_pct', 0)
    rec = h17.get('recommendation', 'N/A')
    exp_r = h17.get('expected_annual_return_pct', 0)
    if not checks and not sanity:
        return ""
    rows = ""
    for c in checks:
        res = c.get('result', '')
        color = CLR['green_b'] if res == 'PASS' else CLR['red_b']
        icon = 'PASS' if res == 'PASS' else 'FAIL'
        rows += f'<tr><td style="color:{color};font-weight:700">{icon}</td><td>{c.get("id","")}</td><td>{c.get("desc","")}</td></tr>'
    chk_tbl = ""
    if rows:
        verdict_clr = CLR['green_b'] if failed == 0 else CLR['yellow_b'] if failed <= 1 else CLR['red_b']
        chk_tbl = f"""<h3>Pipeline Validation ({passed}/{total})</h3>
          <div style="margin-bottom:10px"><span style="color:{verdict_clr};font-weight:700">{passed}/{total} PASS</span>
          {f' — {failed} FAIL' if failed else ''}</div>
          <table class="data-table"><thead><tr><th style="width:60px">Result</th><th style="width:80px">ID</th><th>Description</th></tr></thead><tbody>{rows}</tbody></table>"""
    sanity_html = ""
    if sanity:
        sanity_html = f'<h3>Sanity Gates: {sanity}</h3>'
        if failures:
            sanity_html += '<ul>' + ''.join(f'<li style="color:{CLR["yellow_b"]}">{f}</li>' for f in failures) + '</ul>'
    summary = f"""<div class="checklist-summary">
      <div class="m-card"><div class="m-label">Recommendation</div><div class="m-val" style="color:{REC_CLR.get(rec, CLR['muted'])}">{rec}</div></div>
      <div class="m-card"><div class="m-label">Expected Return</div><div class="m-val">{fmt_pct(exp_r)}/yr</div></div>
      <div class="m-card"><div class="m-label">Model Confidence</div><div class="m-val">{conf}</div></div>
      <div class="m-card"><div class="m-label">Model Variance</div><div class="m-val">{fmt_pct(var_pct)}</div></div>
    </div>"""
    return f"""<div class="section" id="checklist"><h2>验证检查表 Validation Checklist</h2>
      {summary}{sanity_html}{chk_tbl}</div>"""


# ═══════════════════════════════════════════════════════════════════════════
# Main Assembly
# ═══════════════════════════════════════════════════════════════════════════

def generate_report(data):
    ticker = data['ticker']
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    ltm_date = safe_get(data, 'step0', '_meta', 'ltm_end_date', default='N/A')

    sections = [
        sec_overview(data), sec_metrics(data), sec_moat(data), sec_pros_cons(data),
        sec_pe_channel(data), sec_is(data), sec_bs(data), sec_cf(data), sec_consensus(data), sec_health(data),
        sec_valuation(data), sec_industry(data), sec_scenarios(data),
        sec_pipeline_checklist(data),
    ]

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{ticker} Valuation Report</title>
<style>{CSS}</style>
</head>
<body>
{''.join(sections)}
<div class="report-footer">Generated: {now} | Stock Valuation Pro v8.0 | Data as of {ltm_date}</div>
</body></html>"""


def main():
    parser = argparse.ArgumentParser(description='Generate stock valuation HTML report')
    parser.add_argument('ticker', help='Stock ticker symbol')
    parser.add_argument('--out', help='Output file path')
    args = parser.parse_args()

    ticker = args.ticker.upper()
    cache_dir = os.path.join(PROJECT_ROOT, 'cache', ticker)
    if not os.path.isdir(cache_dir):
        print(f"ERROR: cache/{ticker}/ not found"); sys.exit(1)

    print(f"Loading data for {ticker}...")
    data = load_all_data(cache_dir, ticker)

    missing = []
    for key, fname in [('step0','step0_data.json'),('h14','handoff_step1_4.json'),('is_raw','income_statement_annual.json')]:
        if not data.get(key): missing.append(fname)
    if missing: print(f"WARNING: Missing: {', '.join(missing)}")

    print("Generating report...")
    html = generate_report(data)

    out_path = args.out or os.path.join(cache_dir, f'{ticker}_report.html')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"Report saved: {out_path}")
    print(f"Size: {len(html):,} bytes")


if __name__ == '__main__':
    main()
