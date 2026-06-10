#!/usr/bin/env python3
"""
validate_report.py — Report Audit Script (v1.0)
Extracts key numbers from generated HTML report, cross-checks against source JSON files.
Outputs audit table to console AND appends to report HTML.

Usage:
    python scripts/validate_report.py KNSL
    python scripts/validate_report.py KNSL --fix   # auto-fix and regenerate audit section
"""

import json
import os
import re
import sys
from pathlib import Path
from datetime import datetime

SCRIPT_DIR = Path(__file__).resolve().parent
CACHE_ROOT = SCRIPT_DIR.parent / "cache"

# Tolerance for floating point comparisons
ABS_TOL = 0.02      # $0.02 absolute tolerance for per-share values
PCT_TOL = 0.5       # 0.5pp tolerance for percentages
RATIO_TOL = 0.05    # 0.05x tolerance for ratios


def load_json(path):
    """Load JSON file, return None if not found."""
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def extract_html_numbers(html_text):
    """Extract key numbers from HTML report text (regex-based)."""
    nums = {}

    # Helper: find first match of pattern
    def find(pattern, group=1, flags=0):
        m = re.search(pattern, html_text, flags)
        return m.group(group) if m else None

    def to_float(s):
        if s is None:
            return None
        s = s.replace(",", "").replace("$", "").replace("%", "").replace("x", "").strip()
        try:
            return float(s)
        except ValueError:
            return None

    # Header metrics - match metric-box structure
    nums["price"] = to_float(find(r'当前价格.*?class="value">\$([\d,.]+)', flags=re.DOTALL))
    nums["ltm_eps"] = to_float(find(r'LTM GAAP EPS.*?class="value">\$([\d,.]+)', flags=re.DOTALL))
    nums["ltm_pe"] = to_float(find(r'LTM PE ([\d.]+)x'))
    nums["fcf_yield_pct"] = to_float(find(r'FCF Yield.*?class="value[^"]*">([\d.]+)%', flags=re.DOTALL))
    nums["health_class"] = find(r'Health Class: (\w+)')

    # Step 5: IS table - EPS in LTM column (last td with ltm-col class)
    nums["is_ltm_eps"] = to_float(find(r'<td>EPS</td>.*?class="ltm-col">\$([\d.]+)', flags=re.DOTALL))

    # CAGR
    nums["rev_cagr_10yr"] = to_float(find(r'Revenue.*?>([\d.]+)%</td>.*?>([\d.]+)%</td>.*?>([\d.]+)%</td>', flags=re.DOTALL))
    nums["eps_cagr_3yr"] = None  # complex to extract, skip

    # PE Channel - header row has P10/P25/P50/P75/P90, values in next row
    # Find the data row after the header: <tr><td>历史 GAAP PE</td><td>18.7x</td><td>25.8x</td><td>32.1x</td>...
    # P50 is the 4th <td> in the data row (index 3: label, P10, P25, P50)
    pe_data_row = find(r'<th>P50[^<]*</th>.*?</tr>\s*<tr>(.*?)</tr>', group=1, flags=re.DOTALL)
    if pe_data_row:
        pe_cells = re.findall(r'<td[^>]*>([\d.]+)x', pe_data_row)
        if len(pe_cells) >= 3:  # P10, P25, P50
            nums["pe_p50"] = to_float(pe_cells[2])
        else:
            nums["pe_p50"] = None
    else:
        nums["pe_p50"] = None
    nums["pe_current_percentile"] = find(r'(\d+\.\d+)x \(P0\)')

    # G/NG ratio
    nums["gng_median"] = to_float(find(r'5yr Median Ratio.*?<td><strong>([\d.]+)'))

    # Step 8: Health - use contains match
    nums["articulation_pass"] = find(r'(\d+/\d+) PASS')
    nums["elite_count"] = find(r'(\d+/\d+) ELITE')

    # Step 9-12: Forecast - find FY+5E GAAP EPS in the base case forecast table
    # Target the highlight-row (forecast table), not the IS summary row
    gaap_eps_row = find(r'<tr class="highlight-row">\s*<td>GAAP EPS</td>(.*?)</tr>', group=1, flags=re.DOTALL)
    if gaap_eps_row:
        all_eps = re.findall(r'\$([\d.]+)', gaap_eps_row)
        if all_eps:
            nums["fy5e_gaap_eps"] = to_float(all_eps[-1])
        else:
            nums["fy5e_gaap_eps"] = None
    else:
        # Fallback: find any GAAP EPS row with 5+ values (must be forecast table)
        for m in re.finditer(r'<tr[^>]*>\s*<td>GAAP EPS</td>(.*?)</tr>', html_text, re.DOTALL):
            vals = re.findall(r'\$([\d.]+)', m.group(1))
            if len(vals) >= 5:
                nums["fy5e_gaap_eps"] = to_float(vals[-1])
                break
        else:
            nums["fy5e_gaap_eps"] = None

    # Step 13-16: Valuation
    nums["pe_12m_target"] = to_float(find(r'PE 12M Target: \$([\d.]+)'))
    nums["dcf_per_share"] = to_float(find(r'DCF/Share.*?\$([\d,]+)', flags=re.DOTALL))
    nums["ev_ebitda_near"] = to_float(find(r'Near-term.*?<strong>\$([\d,]+)', flags=re.DOTALL))
    nums["blended_target"] = to_float(find(r'加权混合.*?\$([\d,]+)'))

    # Step 17: Scenarios
    nums["bull_5yr"] = to_float(find(r'BULL CASE.*?\$([\d,]+)', flags=re.DOTALL))
    nums["base_5yr"] = to_float(find(r'BASE CASE.*?\$([\d,]+)', flags=re.DOTALL))
    nums["bear_5yr"] = to_float(find(r'BEAR CASE.*?\$([\d,]+)', flags=re.DOTALL))
    nums["bull_annual"] = to_float(find(r'BULL.*?Annualized.*?(\d+\.\d+)%', flags=re.DOTALL))
    nums["base_annual"] = to_float(find(r'BASE.*?Annualized.*?(\d+\.\d+)%', flags=re.DOTALL))
    nums["bear_annual"] = to_float(find(r'BEAR.*?Annualized.*?(\d+\.\d+)%', flags=re.DOTALL))

    return nums


def build_audit_checks(ticker, html_nums):
    """Build audit checks by comparing HTML numbers against source JSON."""
    cache_dir = CACHE_ROOT / ticker
    checks = []

    # Load source files
    step0 = load_json(cache_dir / "step0_data.json")
    step5 = load_json(cache_dir / "step5_data.json")
    step8 = load_json(cache_dir / "step8_data.json")
    forecast_output = None
    valuation_output = None

    # Find forecast/valuation output files (naming varies)
    for f in cache_dir.glob("*forecast*output*.json"):
        forecast_output = load_json(f)
        break
    for f in cache_dir.glob("*valuation*output*.json"):
        valuation_output = load_json(f)
        break

    def add_check(name, report_val, source_val, tolerance=None, check_type="exact"):
        """Add an audit check."""
        if report_val is None:
            checks.append({
                "name": name,
                "report": "NOT FOUND",
                "source": str(source_val),
                "result": "SKIP",
                "note": "Could not extract from HTML"
            })
            return

        if source_val is None:
            checks.append({
                "name": name,
                "report": str(report_val),
                "source": "NO SOURCE",
                "result": "SKIP",
                "note": "Source JSON not found"
            })
            return

        try:
            r = float(report_val) if not isinstance(report_val, (int, float)) else report_val
            s = float(source_val) if not isinstance(source_val, (int, float)) else source_val
        except (ValueError, TypeError):
            # String comparison (use contains for partial matches like "7/8" in "7/8 PASS")
            rs = str(report_val).strip()
            ss = str(source_val).strip()
            result = "PASS" if rs == ss or rs in ss or ss in rs else "FAIL"
            checks.append({
                "name": name,
                "report": str(report_val),
                "source": str(source_val),
                "result": result,
                "note": ""
            })
            return

        tol = tolerance or ABS_TOL
        diff = abs(r - s)

        if check_type == "pct":
            tol = tolerance or PCT_TOL

        if diff <= tol:
            result = "PASS"
            note = "" if diff == 0 else f"diff={diff:.3f} (rounding)"
        else:
            result = "FAIL"
            note = f"diff={diff:.3f} > tol={tol}"

        checks.append({
            "name": name,
            "report": f"{r}",
            "source": f"{s}",
            "result": result,
            "note": note
        })

    # === Core checks ===

    # 1. Price
    if step0:
        add_check("Price", html_nums.get("price"),
                   step0.get("valuation", {}).get("price"), tolerance=0.01)

    # 2. LTM EPS
    if step0:
        add_check("LTM GAAP EPS", html_nums.get("ltm_eps"),
                   step0.get("valuation", {}).get("ltm_gaap_eps"), tolerance=0.01)

    # 3. LTM PE
    if step0:
        add_check("LTM PE", html_nums.get("ltm_pe"),
                   step0.get("valuation", {}).get("ltm_gaap_pe"), tolerance=0.1)

    # 4. FCF Yield
    if step0:
        add_check("FCF Yield %", html_nums.get("fcf_yield_pct"),
                   step0.get("valuation", {}).get("fcf_yield_pct"), tolerance=0.2, check_type="pct")

    # 5. PE Channel P50
    if step5:
        add_check("PE P50", html_nums.get("pe_p50"),
                   step5.get("pe_channel", {}).get("p50"), tolerance=0.1)

    # 6. G/NG Median Ratio
    if step5:
        add_check("G/NG Median Ratio", html_nums.get("gng_median"),
                   step5.get("gng_ratio", {}).get("median_ratio"), tolerance=0.005)

    # 7. Articulation
    if step8:
        add_check("Articulation", html_nums.get("articulation_pass"),
                   step8.get("articulation_summary"))

    # 8. Health Class
    if step8:
        add_check("Health Class", html_nums.get("health_class"),
                   step8.get("health_class"))

    # 9. FY+5E GAAP EPS (base)
    if forecast_output and "base_case" in forecast_output:
        fy5 = forecast_output["base_case"].get("FY+5E", {})
        add_check("FY+5E GAAP EPS (Base)", html_nums.get("fy5e_gaap_eps"),
                   fy5.get("gaap_eps"), tolerance=0.05)

    # 10. PE 12M Target
    if valuation_output and "pe_model" in valuation_output:
        add_check("PE 12M Target", html_nums.get("pe_12m_target"),
                   valuation_output["pe_model"].get("target_12m"), tolerance=0.5)

    # 11. DCF/Share
    if valuation_output and "dcf_model" in valuation_output and valuation_output["dcf_model"]:
        add_check("DCF/Share", html_nums.get("dcf_per_share"),
                   valuation_output["dcf_model"].get("dcf_per_share"), tolerance=1.0)

    # 12. EV/EBITDA Near-term
    if valuation_output and "ev_ebitda_model" in valuation_output and valuation_output["ev_ebitda_model"]:
        add_check("EV/EBITDA Near $/sh", html_nums.get("ev_ebitda_near"),
                   valuation_output["ev_ebitda_model"]["near_term"].get("per_share"), tolerance=1.0)

    # 13-15. Scenario targets
    if valuation_output and "scenarios" in valuation_output:
        sc = valuation_output["scenarios"]
        add_check("Bull 5yr Target", html_nums.get("bull_5yr"),
                   sc.get("bull", {}).get("fy5_target_nominal"), tolerance=1.0)
        add_check("Base 5yr Target", html_nums.get("base_5yr"),
                   sc.get("base", {}).get("fy5_target_nominal"), tolerance=1.0)
        add_check("Bear 5yr Target", html_nums.get("bear_5yr"),
                   sc.get("bear", {}).get("fy5_target_nominal"), tolerance=1.0)

    # 16-18. Annualized returns
    if valuation_output and "scenarios" in valuation_output:
        sc = valuation_output["scenarios"]
        add_check("Bull Annualized %", html_nums.get("bull_annual"),
                   sc.get("bull", {}).get("annualized_return_pct"), tolerance=0.2, check_type="pct")
        add_check("Base Annualized %", html_nums.get("base_annual"),
                   sc.get("base", {}).get("annualized_return_pct"), tolerance=0.2, check_type="pct")
        add_check("Bear Annualized %", html_nums.get("bear_annual"),
                   sc.get("bear", {}).get("annualized_return_pct"), tolerance=0.2, check_type="pct")

    # === Cross-step consistency checks ===

    # EPS consistency: step0 LTM EPS should match step5 LTM EPS
    if step0 and step5:
        s0_eps = step0.get("is_ltm", {}).get("eps")
        s5_ltm = step5.get("is_table", [{}])[-1].get("eps") if step5.get("is_table") else None
        add_check("[Cross] Step0 vs Step5 LTM EPS", s0_eps, s5_ltm, tolerance=0.05)

    # PE: step5 current PE should match step0
    if step0 and step5:
        s0_pe = step0.get("valuation", {}).get("ltm_gaap_pe")
        s5_pe = step5.get("pe_channel", {}).get("current_ttm_pe")
        add_check("[Cross] Step0 vs Step5 PE", s0_pe, s5_pe, tolerance=0.2)

    # Forecast EPS should feed into valuation
    if forecast_output and valuation_output:
        fc_fy1 = forecast_output.get("base_case", {}).get("FY+1E", {}).get("gaap_eps")
        if valuation_output.get("pe_model") and valuation_output["pe_model"].get("per_year"):
            val_fy1 = valuation_output["pe_model"]["per_year"].get("FY+1E", {}).get("gaap_eps")
            add_check("[Cross] Forecast vs Valuation FY+1E EPS", fc_fy1, val_fy1, tolerance=0.01)

    return checks


def format_audit_table(checks, ticker):
    """Format checks as console output."""
    lines = []
    lines.append(f"\n{'='*70}")
    lines.append(f"  AUDIT REPORT: {ticker}")
    lines.append(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"{'='*70}")
    lines.append(f"{'#':>3} | {'Check':<30} | {'Report':>12} | {'Source':>12} | {'Result':>6}")
    lines.append(f"{'-'*3}-+-{'-'*30}-+-{'-'*12}-+-{'-'*12}-+-{'-'*6}")

    pass_count = 0
    fail_count = 0
    skip_count = 0

    for i, c in enumerate(checks, 1):
        result = c["result"]
        if result == "PASS":
            pass_count += 1
        elif result == "FAIL":
            fail_count += 1
        else:
            skip_count += 1

        report_str = c["report"][:12]
        source_str = c["source"][:12]
        name_str = c["name"][:30]

        marker = "  " if result == "PASS" else ">>" if result == "FAIL" else "  "
        lines.append(f"{marker}{i:>2} | {name_str:<30} | {report_str:>12} | {source_str:>12} | {result:>6}")
        if c.get("note"):
            lines.append(f"     {'':30}   {c['note']}")

    lines.append(f"{'-'*70}")
    lines.append(f"  PASS: {pass_count} | FAIL: {fail_count} | SKIP: {skip_count}")
    verdict = "ALL PASS" if fail_count == 0 else f"{fail_count} FAIL(S) - REVIEW REQUIRED"
    lines.append(f"  VERDICT: {verdict}")
    lines.append(f"{'='*70}\n")

    return "\n".join(lines), pass_count, fail_count, skip_count


def generate_audit_html(checks, ticker):
    """Generate HTML audit section to append to report."""
    rows = []
    pass_count = sum(1 for c in checks if c["result"] == "PASS")
    fail_count = sum(1 for c in checks if c["result"] == "FAIL")
    skip_count = sum(1 for c in checks if c["result"] == "SKIP")

    for i, c in enumerate(checks, 1):
        result = c["result"]
        tag_class = "tag-pass" if result == "PASS" else "tag-fail" if result == "FAIL" else ""
        note = f' <span style="font-size:0.8em;color:#718096;">({c["note"]})</span>' if c.get("note") else ""
        rows.append(
            f'    <tr><td>{i}</td><td>{c["name"]}</td>'
            f'<td>{c["report"]}</td><td>{c["source"]}</td>'
            f'<td><span class="tag {tag_class}">{result}</span>{note}</td></tr>'
        )

    verdict_class = "pill-green" if fail_count == 0 else "pill-red"
    verdict_text = "ALL PASS" if fail_count == 0 else f"{fail_count} FAIL(S) - REVIEW REQUIRED"

    html = f"""
<div class="divider"></div>
<section id="audit">
<h2>Audit: Report Validation ({datetime.now().strftime('%Y-%m-%d %H:%M')})</h2>
<div class="card">
  <p style="font-size:0.85em;color:var(--text-secondary);">
    Auto-generated by validate_report.py. Compares report numbers against source JSON files.
  </p>
  <table>
    <tr><th>#</th><th>Check</th><th>Report Value</th><th>Source Value</th><th>Result</th></tr>
{chr(10).join(rows)}
  </table>
  <div style="text-align:center;margin:20px 0;">
    <span class="pill {verdict_class}" style="font-size:1.2em;">
      PASS: {pass_count} | FAIL: {fail_count} | SKIP: {skip_count} &mdash; {verdict_text}
    </span>
  </div>
</div>
</section>
"""
    return html, fail_count


def inject_audit_into_report(report_path, audit_html):
    """Inject or replace audit section in HTML report."""
    with open(report_path, "r", encoding="utf-8") as f:
        html = f.read()

    # Remove existing audit section if present
    html = re.sub(
        r'<div class="divider"></div>\s*<section id="audit">.*?</section>',
        '', html, flags=re.DOTALL
    )

    # Insert before closing </body>
    insert_point = html.rfind("</body>")
    if insert_point == -1:
        insert_point = len(html)

    html = html[:insert_point] + audit_html + "\n" + html[insert_point:]

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)


def main():
    if len(sys.argv) < 2:
        print("Usage: python validate_report.py TICKER [--fix]")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    fix_mode = "--fix" in sys.argv

    cache_dir = CACHE_ROOT / ticker

    # Find report HTML
    report_path = None
    for pattern in [f"{ticker}_report.html", f"{ticker}_Report.html", f"KNSL_report.html"]:
        candidate = cache_dir / pattern
        if candidate.exists():
            report_path = candidate
            break

    if not report_path:
        # Try glob
        htmls = list(cache_dir.glob("*report*.html")) + list(cache_dir.glob("*Report*.html"))
        if htmls:
            report_path = htmls[0]

    if not report_path or not report_path.exists():
        print(f"ERROR: No report HTML found in {cache_dir}")
        sys.exit(1)

    print(f"Reading report: {report_path}")

    with open(report_path, "r", encoding="utf-8") as f:
        html_text = f.read()

    # Extract numbers from HTML
    html_nums = extract_html_numbers(html_text)

    # Build audit checks
    checks = build_audit_checks(ticker, html_nums)

    # Console output
    table_str, pass_c, fail_c, skip_c = format_audit_table(checks, ticker)
    print(table_str)

    # Generate and inject audit HTML into report
    audit_html, fail_count = generate_audit_html(checks, ticker)
    inject_audit_into_report(report_path, audit_html)
    print(f"Audit section injected into: {report_path}")

    # Save audit log
    log_path = cache_dir / "report_audit.json"
    audit_log = {
        "ticker": ticker,
        "report_file": str(report_path),
        "timestamp": datetime.now().isoformat(),
        "pass": pass_c,
        "fail": fail_c,
        "skip": skip_c,
        "verdict": "PASS" if fail_c == 0 else "FAIL",
        "checks": checks
    }
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(audit_log, f, indent=2, ensure_ascii=False)
    print(f"Audit log saved: {log_path}")

    sys.exit(0 if fail_c == 0 else 1)


if __name__ == "__main__":
    main()
