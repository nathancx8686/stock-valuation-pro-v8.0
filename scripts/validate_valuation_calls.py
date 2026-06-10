#!/usr/bin/env python3
"""
validate_valuation_calls.py — Post-LLM Quality Enforcement for Steps 14 + 15
Version: v11.0 (2026-06-09)

Checks Call 3 (industry analysis) and Call 4 (model interpretation) outputs
for minimum quality: word count, required sections, data citations, EC quotes.

Usage:
    python scripts/validate_valuation_calls.py TICKER

Reads:
    cache/{TICKER}/step14_industry_analysis.md   (Call 3 output)
    cache/{TICKER}/step15_model_interpretation.md (Call 4 output)
    cache/{TICKER}/handoff_step13_pre.json        (required_analysis list)
    cache/{TICKER}/handoff_step13_16.json         (Call 4 handoff)
    cache/{TICKER}/earnings_call_summary.json     (to know if EC data exists)
    cache/{TICKER}/*_valuation_output.json        (for number cross-check)

Output:
    cache/{TICKER}/valuation_analysis_audit.json
    Prints PASS/FAIL summary to stdout
"""

import sys
import os
import json
import re
import glob


def count_words(text):
    """Count words (CJK chars count as 1 word each, English words count normally)."""
    clean = re.sub(r'#+ ', '', text)
    clean = re.sub(r'\*\*([^*]+)\*\*', r'\1', clean)
    clean = re.sub(r'\*([^*]+)\*', r'\1', clean)
    cjk_chars = len(re.findall(r'[\u4e00-\u9fff\u3400-\u4dbf]', clean))
    english_words = len(re.findall(r'[a-zA-Z0-9]+(?:\.[0-9]+)?', clean))
    return cjk_chars + english_words


def count_numbers(text):
    """Count specific numeric citations ($123, 12.3%, 1.5x, $12.3B, etc.)."""
    patterns = [
        r'\$[\d,.]+[BMK]?',
        r'[\d,.]+%',
        r'[\d,.]+x',
        r'[\d,.]+\s*(?:billion|million|B|M)',
    ]
    total = 0
    for p in patterns:
        total += len(re.findall(p, text, re.IGNORECASE))
    return total


def has_ec_citation(text):
    """Check for earnings call citations."""
    patterns = [
        r'\[EC\s+Q\d',
        r'\[EC\s+\d{4}',
        r'earnings\s+call',
        r'management\s+guid',
        r'CEO\s+(?:said|noted|stated|commented|emphasized)',
        r'CFO\s+(?:said|noted|stated|commented|emphasized)',
        r"CEO\s+\w+(?:'s)?\s+Q\d",
        r"CFO\s+\w+(?:'s)?\s+Q\d",
        r'\w+\s+noted\s+on\s+Q\d',
        r'\w+\s+stated\s+on\s+Q\d',
        r"on\s+Q\d'\d{2}",
    ]
    for p in patterns:
        if re.search(p, text, re.IGNORECASE):
            return True
    return False


def count_ec_citations(text):
    """Count distinct EC citations (formal [EC ...] or informal CEO/CFO Q# patterns)."""
    formal = re.findall(r'\[EC\s+[^\]]+\]', text, re.IGNORECASE)
    informal = re.findall(r"(?:CEO|CFO)\s+\w+(?:'s)?\s+(?:Q\d|on\s+Q\d|noted|stated|commented)", text, re.IGNORECASE)
    # Also match "on Q1'26" style
    quarter_refs = re.findall(r"on\s+Q\d'\d{2}", text, re.IGNORECASE)
    return len(formal) + len(informal) + len(quarter_refs)


def check_step14(cache_dir, required_analysis, ec_available):
    """Validate Step 14: Industry Analysis."""
    results = []
    filepath = os.path.join(cache_dir, "step14_industry_analysis.md")

    if not os.path.exists(filepath):
        return [{"check": "step14_exists", "status": "FAIL", "detail": "File not found"}]

    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()

    wc = count_words(text)
    results.append({
        "check": "step14_word_count",
        "status": "PASS" if wc >= 500 else "FAIL",
        "detail": f"{wc} words (min 500)",
        "value": wc
    })

    headings = re.findall(r'^## \d+\.', text, re.MULTILINE)
    expected = len(required_analysis) if required_analysis else 6
    results.append({
        "check": "step14_paragraph_count",
        "status": "PASS" if len(headings) >= expected - 1 else "FAIL",
        "detail": f"{len(headings)} sections found (expected {expected})",
        "value": len(headings)
    })

    sections = re.split(r'^## \d+\.', text, flags=re.MULTILINE)
    sections_with_numbers = sum(1 for s in sections[1:] if count_numbers(s) >= 1)
    results.append({
        "check": "step14_numeric_citations",
        "status": "PASS" if sections_with_numbers >= len(headings) - 1 else "FAIL",
        "detail": f"{sections_with_numbers}/{len(headings)} sections have numeric citations"
    })

    if ec_available:
        ec_count = count_ec_citations(text)
        results.append({
            "check": "step14_ec_citations",
            "status": "PASS" if ec_count >= 2 else "WARN",
            "detail": f"{ec_count} EC citations (target >= 2)"
        })

    has_table = bool(re.search(r'\|.*\|.*\|', text))
    results.append({
        "check": "step14_no_tables",
        "status": "PASS" if not has_table else "WARN",
        "detail": "No tables found" if not has_table else "Tables detected in prose-only output"
    })

    return results


def check_step15(cache_dir, ec_available):
    """Validate Step 15: Model Interpretation."""
    results = []
    filepath = os.path.join(cache_dir, "step15_model_interpretation.md")

    if not os.path.exists(filepath):
        return [{"check": "step15_exists", "status": "FAIL", "detail": "File not found"}]

    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()

    wc = count_words(text)
    results.append({
        "check": "step15_word_count",
        "status": "PASS" if wc >= 300 else "FAIL",
        "detail": f"{wc} words (min 300)",
        "value": wc
    })

    has_model_commentary = bool(re.search(r'Per-Model Commentary|Per.Model|模型解读', text, re.IGNORECASE))
    results.append({
        "check": "step15_model_commentary",
        "status": "PASS" if has_model_commentary else "FAIL",
        "detail": "Per-Model Commentary section found" if has_model_commentary else "Missing Per-Model Commentary"
    })

    has_synthesis = bool(re.search(r'Valuation Synthesis|估值综合|Synthesis', text, re.IGNORECASE))
    results.append({
        "check": "step15_synthesis",
        "status": "PASS" if has_synthesis else "FAIL",
        "detail": "Synthesis section found" if has_synthesis else "Missing Valuation Synthesis"
    })

    synthesis_match = re.search(
        r'(?:Valuation Synthesis|估值综合|## Synthesis)(.*?)(?=^#|\Z)',
        text, re.DOTALL | re.IGNORECASE | re.MULTILINE
    )
    if synthesis_match:
        synthesis_text = synthesis_match.group(1)
        sentences = re.findall(r'[.!?。！？]\s', synthesis_text + ' ')
        results.append({
            "check": "step15_synthesis_depth",
            "status": "PASS" if len(sentences) >= 4 else "FAIL",
            "detail": f"{len(sentences)} sentences in synthesis (min 4)"
        })
    else:
        results.append({
            "check": "step15_synthesis_depth",
            "status": "FAIL",
            "detail": "Could not locate synthesis section for sentence count"
        })

    if ec_available:
        has_ec = has_ec_citation(text)
        results.append({
            "check": "step15_ec_citation",
            "status": "PASS" if has_ec else "WARN",
            "detail": "EC citation found" if has_ec else "No EC citation found"
        })

    num_count = count_numbers(text)
    results.append({
        "check": "step15_numeric_citations",
        "status": "PASS" if num_count >= 5 else "FAIL",
        "detail": f"{num_count} numeric citations (min 5)"
    })

    return results


def check_handoff(cache_dir):
    """Validate handoff_step13_16.json."""
    results = []
    filepath = os.path.join(cache_dir, "handoff_step13_16.json")

    if not os.path.exists(filepath):
        return [{"check": "handoff_exists", "status": "FAIL", "detail": "handoff_step13_16.json not found"}]

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            handoff = json.load(f)
    except json.JSONDecodeError as e:
        return [{"check": "handoff_valid_json", "status": "FAIL", "detail": f"Invalid JSON: {e}"}]

    required_fields = [
        "ticker", "current_price", "active_models", "model_prices",
        "blended_target", "blended_vs_current_pct", "model_confidence",
        "scenarios", "most_reliable_model", "biggest_assumption_risk"
    ]
    missing = [f for f in required_fields if f not in handoff]
    results.append({
        "check": "handoff_required_fields",
        "status": "PASS" if not missing else "FAIL",
        "detail": f"Missing: {missing}" if missing else "All required fields present"
    })

    if "scenarios" in handoff:
        scenarios = handoff["scenarios"]
        has_all = all(s in scenarios for s in ["bull", "base", "bear"])
        results.append({
            "check": "handoff_scenarios_complete",
            "status": "PASS" if has_all else "FAIL",
            "detail": "All 3 scenarios present" if has_all else f"Missing: {[s for s in ['bull','base','bear'] if s not in scenarios]}"
        })

    return results


def cross_check_numbers(cache_dir):
    """Spot-check that Step 15 numbers match valuation_output.json."""
    results = []

    pattern = os.path.join(cache_dir, "*_valuation_output.json")
    matches = glob.glob(pattern)
    if not matches:
        return [{"check": "cross_check", "status": "SKIP", "detail": "No valuation_output.json found"}]

    try:
        with open(matches[0], 'r', encoding='utf-8') as f:
            vo = json.load(f)
    except (json.JSONDecodeError, IOError):
        return [{"check": "cross_check", "status": "SKIP", "detail": "Could not read valuation_output.json"}]

    step15_path = os.path.join(cache_dir, "step15_model_interpretation.md")
    if not os.path.exists(step15_path):
        return [{"check": "cross_check", "status": "SKIP", "detail": "step15 not found"}]

    with open(step15_path, 'r', encoding='utf-8') as f:
        text = f.read()

    blended = vo.get("blended_target") or vo.get("blended", {}).get("blended_target")
    if blended:
        blended_found = (
            f"${blended:.0f}" in text or
            f"${blended:.1f}" in text or
            f"${blended:.2f}" in text or
            str(int(round(blended))) in text
        )
        results.append({
            "check": "cross_check_blended_target",
            "status": "PASS" if blended_found else "WARN",
            "detail": f"Blended target ${blended:.2f} {'found' if blended_found else 'NOT found'} in step15"
        })

    return results


def main():
    if len(sys.argv) < 2:
        print("Usage: python validate_valuation_calls.py TICKER")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    cache_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache", ticker)

    if not os.path.isdir(cache_dir):
        print(f"FAIL: cache/{ticker}/ not found")
        sys.exit(1)

    ec_available = os.path.exists(os.path.join(cache_dir, "earnings_call_summary.json"))

    required_analysis = []
    pre_path = os.path.join(cache_dir, "handoff_step13_pre.json")
    if os.path.exists(pre_path):
        try:
            with open(pre_path, 'r', encoding='utf-8') as f:
                pre = json.load(f)
            required_analysis = pre.get("required_analysis", [])
        except (json.JSONDecodeError, IOError):
            pass

    all_results = []

    print(f"\n{'='*60}")
    print(f"  Valuation Analysis Audit — {ticker}")
    print(f"{'='*60}\n")

    print("--- Step 14: Industry Analysis ---")
    step14_results = check_step14(cache_dir, required_analysis, ec_available)
    all_results.extend(step14_results)
    for r in step14_results:
        print(f"  [{r['status']}] {r['check']}: {r['detail']}")

    print("\n--- Step 15: Model Interpretation ---")
    step15_results = check_step15(cache_dir, ec_available)
    all_results.extend(step15_results)
    for r in step15_results:
        print(f"  [{r['status']}] {r['check']}: {r['detail']}")

    print("\n--- Handoff: step13_16 ---")
    handoff_results = check_handoff(cache_dir)
    all_results.extend(handoff_results)
    for r in handoff_results:
        print(f"  [{r['status']}] {r['check']}: {r['detail']}")

    print("\n--- Cross-Check: Numbers ---")
    xcheck_results = cross_check_numbers(cache_dir)
    all_results.extend(xcheck_results)
    for r in xcheck_results:
        print(f"  [{r['status']}] {r['check']}: {r['detail']}")

    pass_count = sum(1 for r in all_results if r["status"] == "PASS")
    fail_count = sum(1 for r in all_results if r["status"] == "FAIL")
    warn_count = sum(1 for r in all_results if r["status"] == "WARN")
    skip_count = sum(1 for r in all_results if r["status"] == "SKIP")
    total = len(all_results)

    overall = "PASS" if fail_count == 0 else "FAIL"

    print(f"\n{'='*60}")
    print(f"  SUMMARY: {pass_count} PASS / {fail_count} FAIL / {warn_count} WARN / {skip_count} SKIP  (total {total})")
    print(f"  OVERALL: {overall}")
    print(f"{'='*60}\n")

    audit = {
        "ticker": ticker,
        "overall": overall,
        "pass": pass_count,
        "fail": fail_count,
        "warn": warn_count,
        "skip": skip_count,
        "total": total,
        "ec_data_available": ec_available,
        "checks": all_results
    }

    audit_path = os.path.join(cache_dir, "valuation_analysis_audit.json")
    with open(audit_path, 'w', encoding='utf-8') as f:
        json.dump(audit, f, indent=2, ensure_ascii=False)

    print(f"Audit saved: cache/{ticker}/valuation_analysis_audit.json")
    sys.exit(0 if fail_count == 0 else 1)


if __name__ == "__main__":
    main()
