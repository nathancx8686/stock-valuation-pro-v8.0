"""
Stock Valuation Pro v9.0 - Analysis Output Validator
扫描生成的 markdown 分析报告，验证所有 PE Framework 和 executor 规则是否被遵守。

用法:
  python validate_analysis.py cache/AAPL/AAPL_full_analysis_step0-18.md
  python validate_analysis.py cache/AAPL/AAPL_full_analysis_step0-18.md --json

输出: 逐条 PASS/FAIL/WARN 检查结果 + 总分
"""

import re
import sys
import json
from pathlib import Path
from typing import List, Tuple, Optional


# ============================================================================
# Rule definitions: (id, category, description, check_function_name)
# ============================================================================

class CheckResult:
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"
    SKIP = "SKIP"

    def __init__(self, rule_id: str, category: str, description: str,
                 status: str, detail: str = ""):
        self.rule_id = rule_id
        self.category = category
        self.description = description
        self.status = status
        self.detail = detail

    def to_dict(self):
        return {
            "rule_id": self.rule_id,
            "category": self.category,
            "description": self.description,
            "status": self.status,
            "detail": self.detail,
        }


class AnalysisValidator:
    """Validate a markdown analysis report against PE Framework and executor rules."""

    def __init__(self, text: str):
        self.text = text
        self.lines = text.split("\n")
        self.results: List[CheckResult] = []
        # Precompute lowercase for case-insensitive searches
        self.text_lower = text.lower()

    def _has(self, *patterns, case_sensitive=False) -> bool:
        """Check if ANY of the patterns exist in text."""
        source = self.text if case_sensitive else self.text_lower
        for p in patterns:
            target = p if case_sensitive else p.lower()
            if target in source:
                return True
        return False

    def _has_all(self, *patterns, case_sensitive=False) -> bool:
        """Check if ALL patterns exist in text."""
        source = self.text if case_sensitive else self.text_lower
        for p in patterns:
            target = p if case_sensitive else p.lower()
            if target not in source:
                return False
        return True

    def _find_number_after(self, pattern: str) -> Optional[float]:
        """Find a number following a pattern."""
        match = re.search(pattern + r"[:\s]*\$?([\d,.]+)", self.text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1).replace(",", ""))
            except ValueError:
                return None
        return None

    def _extract_pe_values(self, prefix: str) -> List[float]:
        """Extract PE values from lines containing prefix (e.g. 'FY+1E')."""
        values = []
        for line in self.lines:
            if prefix in line:
                # Look for numbers that could be PE (typically 5-200)
                nums = re.findall(r"(\d+\.?\d*)\s*x", line, re.IGNORECASE)
                for n in nums:
                    val = float(n)
                    if 3 < val < 200:
                        values.append(val)
        return values

    def _add(self, rule_id, category, desc, status, detail=""):
        self.results.append(CheckResult(rule_id, category, desc, status, detail))

    # ========================================================================
    # SECTION A: PE Framework - Historical PE & Percentiles (Step 5c)
    # ========================================================================

    def check_pe_percentiles(self):
        """PE-01: Historical PE percentile channel (P10-P90) must exist."""
        has_percentiles = self._has_all("P10", "P25", "P50", "P75", "P90")
        if has_percentiles:
            self._add("PE-01", "PE Framework", "Historical PE percentile channel (P10-P90)",
                       CheckResult.PASS, "All 5 percentile anchors found")
        else:
            # Check partial
            found = [p for p in ["P10", "P25", "P50", "P75", "P90"] if self._has(p)]
            if found:
                self._add("PE-01", "PE Framework", "Historical PE percentile channel (P10-P90)",
                           CheckResult.WARN, f"Only found: {', '.join(found)}. Need all 5.")
            else:
                self._add("PE-01", "PE Framework", "Historical PE percentile channel (P10-P90)",
                           CheckResult.FAIL, "No PE percentile anchors found")

    def check_pe_data_cleaning(self):
        """PE-02: PE data cleaning (exclude EPS<0, outliers) must be documented."""
        has_cleaning = self._has("exclude", "remove", "clean", "outlier",
                                  "EPS < 0", "EPS<0", "abnormal", "distort")
        # Also check Chinese
        has_cleaning = has_cleaning or self._has("剔除", "清洗", "异常", "排除")
        if has_cleaning:
            self._add("PE-02", "PE Framework", "PE data cleaning documented",
                       CheckResult.PASS)
        else:
            self._add("PE-02", "PE Framework", "PE data cleaning documented",
                       CheckResult.WARN, "No evidence of PE data cleaning/outlier removal")

    def check_current_pe_position(self):
        """PE-03: Current PE percentile position must be stated."""
        # Look for patterns like "P45" "P67" "第XX百分位" "percentile"
        has_position = bool(re.search(r"P\d{1,2}\b", self.text)) or \
                       self._has("percentile", "百分位")
        if has_position:
            self._add("PE-03", "PE Framework", "Current PE percentile position stated",
                       CheckResult.PASS)
        else:
            self._add("PE-03", "PE Framework", "Current PE percentile position stated",
                       CheckResult.FAIL, "Must state which percentile current PE falls in")

    # ========================================================================
    # SECTION B: GAAP / Non-GAAP Rules
    # ========================================================================

    def check_gaap_nongaap_both(self):
        """PE-04: Both GAAP PE and Non-GAAP PE must be calculated."""
        has_gaap = self._has("GAAP PE", "GAAP P/E")
        has_nongaap = self._has("Non-GAAP PE", "Non-GAAP P/E", "non-gaap pe")
        if has_gaap and has_nongaap:
            self._add("PE-04", "PE Framework", "Both GAAP PE and Non-GAAP PE present",
                       CheckResult.PASS)
        else:
            missing = []
            if not has_gaap:
                missing.append("GAAP PE")
            if not has_nongaap:
                missing.append("Non-GAAP PE")
            self._add("PE-04", "PE Framework", "Both GAAP PE and Non-GAAP PE present",
                       CheckResult.FAIL, f"Missing: {', '.join(missing)}")

    def check_gaap_gt_nongaap(self):
        """PE-05: GAAP PE must be > Non-GAAP PE (verify if values found)."""
        gaap_pe = self._find_number_after(r"GAAP PE[^N]")
        nongaap_pe = self._find_number_after(r"Non-GAAP PE")
        if gaap_pe is not None and nongaap_pe is not None:
            if gaap_pe > nongaap_pe:
                self._add("PE-05", "PE Framework", "GAAP PE > Non-GAAP PE",
                           CheckResult.PASS, f"GAAP PE {gaap_pe:.1f}x > Non-GAAP PE {nongaap_pe:.1f}x")
            else:
                self._add("PE-05", "PE Framework", "GAAP PE > Non-GAAP PE",
                           CheckResult.FAIL,
                           f"VIOLATION: GAAP PE {gaap_pe:.1f}x <= Non-GAAP PE {nongaap_pe:.1f}x")
        else:
            self._add("PE-05", "PE Framework", "GAAP PE > Non-GAAP PE",
                       CheckResult.SKIP, "Could not extract both PE values to compare")

    def check_conversion_ratio(self):
        """PE-06: GAAP/Non-GAAP conversion ratio must be calculated."""
        has_ratio = self._has("conversion ratio", "换算比率", "G/NG ratio",
                               "GAAP EPS / Non-GAAP EPS", "GAAP/Non-GAAP ratio")
        if has_ratio:
            self._add("PE-06", "PE Framework", "GAAP/Non-GAAP conversion ratio",
                       CheckResult.PASS)
        else:
            self._add("PE-06", "PE Framework", "GAAP/Non-GAAP conversion ratio",
                       CheckResult.FAIL, "Must calculate GAAP EPS / Non-GAAP EPS ratio (5yr median)")

    def check_dual_path(self):
        """PE-07: Dual-path validation (GAAP + Non-GAAP target prices)."""
        has_dual = self._has("dual-path", "dual path", "两路径", "双路径",
                              "Path A", "Path B", "A路径", "B路径")
        has_divergence = self._has("divergence", "diverge", "偏差", "偏离")
        if has_dual:
            if has_divergence:
                self._add("PE-07", "PE Framework", "Dual-path validation with divergence check",
                           CheckResult.PASS)
            else:
                self._add("PE-07", "PE Framework", "Dual-path validation with divergence check",
                           CheckResult.WARN, "Dual-path found but no divergence % stated")
        else:
            self._add("PE-07", "PE Framework", "Dual-path validation with divergence check",
                       CheckResult.FAIL, "Must validate both GAAP and Non-GAAP paths; >15% divergence needs explanation")

    # ========================================================================
    # SECTION C: Interest Rate & PEG
    # ========================================================================

    def check_interest_rate(self):
        """PE-08: 10-year US Treasury rate must be stated."""
        has_ust = self._has("10yr UST", "10-year", "10yr treasury", "10年期",
                             "treasury yield", "US Treasury", "UST =", "UST=")
        # Also check for actual rate numbers near these keywords
        has_rate = bool(re.search(
            r"(?:10.?yr|10.?year|treasury|UST|美债)[^.]{0,30}(\d\.\d+%|\d+\.?\d*\s*%)",
            self.text, re.IGNORECASE
        ))
        if has_ust and has_rate:
            self._add("PE-08", "PE Framework", "10-year US Treasury rate stated with value",
                       CheckResult.PASS)
        elif has_ust:
            self._add("PE-08", "PE Framework", "10-year US Treasury rate stated with value",
                       CheckResult.WARN, "Treasury mentioned but specific rate value not found")
        else:
            self._add("PE-08", "PE Framework", "10-year US Treasury rate stated with value",
                       CheckResult.FAIL, "DEATH RULE #10: Must state 10yr UST rate assumption")

    def check_peg(self):
        """PE-09: PEG ratio must be calculated."""
        has_peg = self._has("PEG =", "PEG=", "PEG:", "PEG ratio", "PEG ")
        # Check for actual PEG calculation
        has_peg_calc = bool(re.search(r"PEG\s*[=:]\s*\d+\.?\d*", self.text, re.IGNORECASE))
        if has_peg_calc:
            self._add("PE-09", "PE Framework", "PEG ratio calculated",
                       CheckResult.PASS)
        elif has_peg:
            self._add("PE-09", "PE Framework", "PEG ratio calculated",
                       CheckResult.WARN, "PEG mentioned but no calculated value found")
        else:
            self._add("PE-09", "PE Framework", "PEG ratio calculated",
                       CheckResult.FAIL, "Must calculate PEG = Forward PE / FY+2E EPS growth %")

    # ========================================================================
    # SECTION D: Dynamic PE (per-year, not single)
    # ========================================================================

    def check_per_year_pe(self):
        """PE-10: PE must vary by forecast year (not single PE for all years)."""
        # Look for multiple FY+NE PE entries
        pe_mentions = re.findall(
            r"FY\+(\d)E?[^.]{0,60}?(\d+\.?\d*)\s*x",
            self.text, re.IGNORECASE
        )
        if len(pe_mentions) >= 3:
            years = [m[0] for m in pe_mentions]
            pes = [float(m[1]) for m in pe_mentions]
            unique_pes = len(set([round(p, 1) for p in pes]))
            if unique_pes >= 2:
                self._add("PE-10", "PE Framework", "Per-year PE (not single PE for all years)",
                           CheckResult.PASS, f"Found {len(pe_mentions)} year-PE entries, {unique_pes} distinct values")
            else:
                self._add("PE-10", "PE Framework", "Per-year PE (not single PE for all years)",
                           CheckResult.FAIL,
                           f"DEATH RULE #2: All {len(pe_mentions)} entries use same PE ~{pes[0]:.1f}x")
        else:
            # Check if there's at least a PE table
            has_pe_table = self._has("Target PE") and (self._has("FY+1") or self._has("FY+1E"))
            if has_pe_table:
                self._add("PE-10", "PE Framework", "Per-year PE (not single PE for all years)",
                           CheckResult.WARN, "PE table exists but couldn't verify per-year variation")
            else:
                self._add("PE-10", "PE Framework", "Per-year PE (not single PE for all years)",
                           CheckResult.FAIL, "DEATH RULE #2: No per-year PE derivation found")

    def check_pe_5factors(self):
        """PE-11: PE derived from 5-factor framework."""
        factors_found = 0
        factor_names = []

        # Factor 1: Growth decay
        if self._has("growth decay", "growth decel", "增速衰减", "增速调整",
                      "growth adjustment", "growth compress"):
            factors_found += 1
            factor_names.append("Growth")

        # Factor 2: Interest rate adjustment
        if self._has("interest rate adj", "rate adj", "利率调整", "UST adj",
                      "rate environment"):
            factors_found += 1
            factor_names.append("Rate")

        # Factor 3: Margin quality
        if self._has("margin quality", "margin adj", "质量调整", "margin trend",
                      "profitability adj", "FCF conversion"):
            factors_found += 1
            factor_names.append("Margin")

        # Factor 4: Moat
        if self._has("moat adj", "moat change", "护城河调整", "competitive adj",
                      "moat score"):
            factors_found += 1
            factor_names.append("Moat")

        # Factor 5: Industry/sentiment
        if self._has("industry adj", "sector adj", "行业调整", "cycle adj",
                      "sentiment adj", "industry cycle"):
            factors_found += 1
            factor_names.append("Industry")

        if factors_found >= 4:
            self._add("PE-11", "PE Framework", "PE 5-factor derivation",
                       CheckResult.PASS, f"Found {factors_found}/5 factors: {', '.join(factor_names)}")
        elif factors_found >= 2:
            self._add("PE-11", "PE Framework", "PE 5-factor derivation",
                       CheckResult.WARN, f"Only {factors_found}/5 factors: {', '.join(factor_names)}")
        else:
            self._add("PE-11", "PE Framework", "PE 5-factor derivation",
                       CheckResult.FAIL, f"Only {factors_found}/5 factors. Must derive PE via growth/rate/margin/moat/industry")

    # ========================================================================
    # SECTION E: 5-Anchor Validation (Step 15)
    # ========================================================================

    def check_five_anchors(self):
        """PE-12: Five-anchor validation must all be present."""
        anchors = {
            "Anchor 1 (Historical)": self._has("anchor 1", "锚点1", "historical percentile",
                                                 "历史百分位锚"),
            "Anchor 2 (PEG)": self._has("anchor 2", "锚点2", "PEG verif", "PEG valid",
                                          "PEG验证"),
            "Anchor 3 (Peer)": self._has("anchor 3", "锚点3", "peer relative", "peer valuation",
                                           "同行相对"),
            "Anchor 4 (DCF)": self._has("anchor 4", "锚点4", "DCF implied", "DCF verif",
                                          "DCF隐含"),
            "Anchor 5 (Sanity)": self._has("anchor 5", "锚点5", "sanity check", "market cap sanity",
                                             "隐含市值", "EV/Revenue"),
        }
        passed = sum(anchors.values())
        if passed >= 5:
            self._add("PE-12", "PE Framework", "Five-anchor validation",
                       CheckResult.PASS, "All 5 anchors found")
        elif passed >= 3:
            missing = [k for k, v in anchors.items() if not v]
            self._add("PE-12", "PE Framework", "Five-anchor validation",
                       CheckResult.WARN, f"{passed}/5 anchors. Missing: {', '.join(missing)}")
        else:
            missing = [k for k, v in anchors.items() if not v]
            self._add("PE-12", "PE Framework", "Five-anchor validation",
                       CheckResult.FAIL,
                       f"DEATH RULE #4: Only {passed}/5 anchors. Missing: {', '.join(missing)}")

    # ========================================================================
    # SECTION F: Forecast Confidence & Consistency
    # ========================================================================

    def check_confidence_markers(self):
        """FC-01: FY+3E onward must have confidence markers."""
        has_markers = self._has("[HIGH]", "[MED]", "[LOW]") or \
                      self._has("高置信", "中置信", "低置信") or \
                      self._has("high confidence", "medium confidence", "low confidence")
        if has_markers:
            self._add("FC-01", "Forecast", "Confidence markers for FY+3E+",
                       CheckResult.PASS)
        else:
            self._add("FC-01", "Forecast", "Confidence markers for FY+3E+",
                       CheckResult.WARN, "DEATH RULE #5: FY+3E+ must be tagged with confidence level")

    def check_nonlinear_forecast(self):
        """FC-02: Revenue forecast must show non-linear growth (deceleration)."""
        # Look for growth rates in forecast section
        growth_matches = re.findall(
            r"(?:FY\+\d|growth|CAGR|增速)[^.]{0,30}?(\d+\.?\d*)\s*%",
            self.text, re.IGNORECASE
        )
        if len(growth_matches) >= 3:
            rates = [float(g) for g in growth_matches[:5]]
            # Check if rates generally decrease
            decreasing = sum(1 for i in range(1, len(rates)) if rates[i] <= rates[i-1])
            if decreasing >= len(rates) - 2:
                self._add("FC-02", "Forecast", "Non-linear revenue forecast (deceleration)",
                           CheckResult.PASS, f"Growth rates: {rates}")
            else:
                self._add("FC-02", "Forecast", "Non-linear revenue forecast (deceleration)",
                           CheckResult.WARN, f"Growth rates may not decelerate: {rates}")
        else:
            self._add("FC-02", "Forecast", "Non-linear revenue forecast (deceleration)",
                       CheckResult.SKIP, "Could not extract enough growth rates to verify")

    # ========================================================================
    # SECTION G: General Framework Rules (non-PE)
    # ========================================================================

    def check_fcf_formula(self):
        """GEN-01: Strict FCF = OCF - CapEx - SBC."""
        has_strict_fcf = self._has("Strict FCF", "strict fcf", "OCF - CapEx - SBC",
                                     "OCF-CapEx-SBC")
        if has_strict_fcf:
            self._add("GEN-01", "General", "Strict FCF formula (OCF - CapEx - SBC)",
                       CheckResult.PASS)
        else:
            # Check if at least FCF is mentioned
            if self._has("FCF", "Free Cash Flow"):
                self._add("GEN-01", "General", "Strict FCF formula (OCF - CapEx - SBC)",
                           CheckResult.WARN, "FCF mentioned but 'Strict FCF = OCF - CapEx - SBC' formula not shown")
            else:
                self._add("GEN-01", "General", "Strict FCF formula (OCF - CapEx - SBC)",
                           CheckResult.FAIL, "No FCF calculation found")

    def check_wacc(self):
        """GEN-02: WACC must be calculated."""
        has_wacc = bool(re.search(r"WACC\s*[=:]\s*\d+\.?\d*%?", self.text, re.IGNORECASE))
        if has_wacc:
            self._add("GEN-02", "General", "WACC calculated",
                       CheckResult.PASS)
        elif self._has("WACC"):
            self._add("GEN-02", "General", "WACC calculated",
                       CheckResult.WARN, "WACC mentioned but no specific value found")
        else:
            self._add("GEN-02", "General", "WACC calculated",
                       CheckResult.FAIL, "WACC not found in analysis")

    def check_moat_score(self):
        """GEN-03: Moat score must exist."""
        has_moat = bool(re.search(r"moat\s*(?:score)?[:\s]*\d+\.?\d*/10", self.text, re.IGNORECASE)) or \
                   bool(re.search(r"护城河[:\s]*\d+\.?\d*/10", self.text))
        if has_moat:
            self._add("GEN-03", "General", "Moat score (X/10)",
                       CheckResult.PASS)
        else:
            self._add("GEN-03", "General", "Moat score (X/10)",
                       CheckResult.WARN, "Moat score not found")

    def check_scenario_analysis(self):
        """GEN-04: Bull/Base/Bear scenarios must exist."""
        has_bull = self._has("bull", "乐观")
        has_base = self._has("base", "基准")
        has_bear = self._has("bear", "保守", "悲观")
        all_three = has_bull and has_base and has_bear
        if all_three:
            self._add("GEN-04", "General", "Bull/Base/Bear scenarios",
                       CheckResult.PASS)
        else:
            missing = []
            if not has_bull: missing.append("Bull")
            if not has_base: missing.append("Base")
            if not has_bear: missing.append("Bear")
            self._add("GEN-04", "General", "Bull/Base/Bear scenarios",
                       CheckResult.FAIL, f"Missing scenarios: {', '.join(missing)}")

    def check_dividend_in_return(self):
        """GEN-05: Total return must include dividends."""
        has_div_return = self._has("including dividend", "dividend included",
                                    "含股息", "包含股息", "dividend accumul",
                                    "5-yr div", "5yr div", "dividend contribution")
        if has_div_return:
            self._add("GEN-05", "General", "Total return includes dividends",
                       CheckResult.PASS)
        else:
            if self._has("dividend"):
                self._add("GEN-05", "General", "Total return includes dividends",
                           CheckResult.WARN, "Dividend mentioned but not clearly included in total return calc")
            else:
                self._add("GEN-05", "General", "Total return includes dividends",
                           CheckResult.FAIL, "Total return must include accumulated dividends")

    def check_recommendation(self):
        """GEN-06: Final recommendation must exist."""
        has_rec = self._has("STRONG BUY", "BUY", "HOLD", "SELL", "STRONG SELL",
                             "强烈买入", "买入", "持有", "卖出")
        if has_rec:
            self._add("GEN-06", "General", "Final recommendation present",
                       CheckResult.PASS)
        else:
            self._add("GEN-06", "General", "Final recommendation present",
                       CheckResult.FAIL, "No investment recommendation found")

    def check_dcf_model(self):
        """GEN-07: DCF valuation model present."""
        has_dcf = self._has("DCF") and (self._has("terminal value", "PV(", "present value",
                                                    "终值", "现值") or
                                         self._has("DCF target", "DCF price", "DCF value"))
        if has_dcf:
            self._add("GEN-07", "General", "DCF valuation model",
                       CheckResult.PASS)
        else:
            self._add("GEN-07", "General", "DCF valuation model",
                       CheckResult.WARN, "DCF model not found or incomplete")

    def check_share_count_forecast(self):
        """GEN-08: FY+5 EPS must use FY+5 share count."""
        has_share = self._has("share count", "diluted share", "shares outstanding",
                               "buyback", "dilution", "股本", "稀释", "回购")
        if has_share:
            self._add("GEN-08", "General", "Share count forecast (buyback/dilution)",
                       CheckResult.PASS)
        else:
            self._add("GEN-08", "General", "Share count forecast (buyback/dilution)",
                       CheckResult.WARN, "No share count forecast found; FY+5 EPS must use FY+5 shares")

    # ========================================================================
    # SECTION H: Micro-Skill Pipeline (Steps 1-4 v9.0)
    # ========================================================================

    def check_handoff_json(self):
        """PL-01: HANDOFF_JSON structured context passing must exist."""
        has_handoff = self._has("HANDOFF_JSON", "handoff_json")
        if has_handoff:
            self._add("PL-01", "Pipeline", "HANDOFF_JSON context passing",
                       CheckResult.PASS)
        else:
            self._add("PL-01", "Pipeline", "HANDOFF_JSON context passing",
                       CheckResult.WARN, "No HANDOFF_JSON found — expected if using v9.0 pipeline")

    def check_logic_gates(self):
        """PL-02: Moat scoring must use Logic Gate (4-step reasoning)."""
        gate_count = len(re.findall(r"GATE-[1234]", self.text, re.IGNORECASE))
        if gate_count >= 15:  # 5 dimensions * 3 gates minimum
            self._add("PL-02", "Pipeline", "Logic Gate moat reasoning (4-step per dimension)",
                       CheckResult.PASS, f"Found {gate_count} gate references")
        elif gate_count >= 5:
            self._add("PL-02", "Pipeline", "Logic Gate moat reasoning (4-step per dimension)",
                       CheckResult.WARN, f"Only {gate_count} gate references (expect 20 for 5 dimensions)")
        else:
            # Check if moat reasoning exists in another format
            has_why_not = self._has("Why NOT 2", "Why NOT 0", "why not higher", "why not lower")
            if has_why_not:
                self._add("PL-02", "Pipeline", "Logic Gate moat reasoning (4-step per dimension)",
                           CheckResult.PASS, "Logic Gate format detected via Why NOT columns")
            else:
                self._add("PL-02", "Pipeline", "Logic Gate moat reasoning (4-step per dimension)",
                           CheckResult.FAIL, "Moat scores must include Logic Gate reasoning for each dimension")

    def check_three_part_chain(self):
        """PL-03: Pros/Cons must use 3-Part Chain (Evidence + Peer + Transmission)."""
        has_evidence = self._has("Evidence:", "evidence:")
        has_peer = self._has("Peer Comparison:", "peer comparison:")
        has_transmission = self._has("Financial Transmission:", "financial transmission:")
        parts_found = sum([has_evidence, has_peer, has_transmission])
        if parts_found == 3:
            self._add("PL-03", "Pipeline", "3-Part Chain for Pros/Cons",
                       CheckResult.PASS, "All 3 chain links found")
        elif parts_found >= 1:
            missing = []
            if not has_evidence: missing.append("Evidence")
            if not has_peer: missing.append("Peer Comparison")
            if not has_transmission: missing.append("Financial Transmission")
            self._add("PL-03", "Pipeline", "3-Part Chain for Pros/Cons",
                       CheckResult.WARN, f"Missing chain links: {', '.join(missing)}")
        else:
            self._add("PL-03", "Pipeline", "3-Part Chain for Pros/Cons",
                       CheckResult.FAIL, "Pros/Cons must have Evidence → Peer Comparison → Financial Transmission")

    def check_pros_cons_count(self):
        """PL-04: Exactly 3 Pros and 3 Cons required."""
        pro_count = len(re.findall(r"\*\*Pro\s*\d", self.text))
        con_count = len(re.findall(r"\*\*Con\s*\d", self.text))
        if pro_count == 3 and con_count == 3:
            self._add("PL-04", "Pipeline", "Exactly 3 Pros + 3 Cons",
                       CheckResult.PASS)
        elif pro_count > 0 or con_count > 0:
            self._add("PL-04", "Pipeline", "Exactly 3 Pros + 3 Cons",
                       CheckResult.WARN, f"Found {pro_count} Pros and {con_count} Cons (expect 3+3)")
        else:
            # Check alternative formats
            if self._has("Pro", "Con", "优势", "风险"):
                self._add("PL-04", "Pipeline", "Exactly 3 Pros + 3 Cons",
                           CheckResult.WARN, "Pros/Cons found but not in expected **Pro N** format")
            else:
                self._add("PL-04", "Pipeline", "Exactly 3 Pros + 3 Cons",
                           CheckResult.FAIL, "No Pros/Cons section found")

    def check_moat_5_dimensions(self):
        """PL-05: Moat must use 5-dimension framework."""
        dimensions = ["switching cost", "network effect", "cost advantage",
                      "intangible asset", "scale economy"]
        found = [d for d in dimensions if self._has(d)]
        if len(found) >= 5:
            self._add("PL-05", "Pipeline", "Moat 5-dimension framework",
                       CheckResult.PASS, "All 5 dimensions found")
        elif len(found) >= 3:
            self._add("PL-05", "Pipeline", "Moat 5-dimension framework",
                       CheckResult.WARN, f"Found {len(found)}/5: {', '.join(found)}")
        else:
            self._add("PL-05", "Pipeline", "Moat 5-dimension framework",
                       CheckResult.FAIL, f"Only {len(found)}/5 moat dimensions found")

    def check_pipeline_completion(self):
        """PL-06: Pipeline completion markers present."""
        has_micro_a = self._has("MICRO-A COMPLETE")
        has_micro_b = self._has("MICRO-B COMPLETE")
        has_micro_c = self._has("MICRO-C COMPLETE")
        completed = sum([has_micro_a, has_micro_b, has_micro_c])
        if completed == 3:
            self._add("PL-06", "Pipeline", "Pipeline completion markers (A+B+C)",
                       CheckResult.PASS)
        elif completed > 0:
            self._add("PL-06", "Pipeline", "Pipeline completion markers (A+B+C)",
                       CheckResult.WARN, f"Only {completed}/3 completion markers found")
        else:
            # Not necessarily a failure — older analyses won't have these
            self._add("PL-06", "Pipeline", "Pipeline completion markers (A+B+C)",
                       CheckResult.SKIP, "No pipeline markers — may be pre-v9.0 analysis")

    # ========================================================================
    # SECTION I: Current Fair Value (PE Framework Section 3)
    # ========================================================================

    def check_fair_value_bidirectional(self):
        """PE-13: Bidirectional fair value (PE->Price AND Price->Implied PE)."""
        has_direction_a = self._has("fair value", "合理股价", "PE to price", "PE推合理",
                                     "P50", "base fair value")
        has_direction_b = self._has("implied PE", "implied pe", "隐含PE", "反推",
                                     "implied forward", "price to implied")
        if has_direction_a and has_direction_b:
            self._add("PE-13", "PE Framework", "Bidirectional fair value estimate",
                       CheckResult.PASS)
        elif has_direction_a or has_direction_b:
            self._add("PE-13", "PE Framework", "Bidirectional fair value estimate",
                       CheckResult.WARN, "Only one direction found; need both PE->Price AND Price->Implied PE")
        else:
            self._add("PE-13", "PE Framework", "Bidirectional fair value estimate",
                       CheckResult.FAIL, "Must calculate fair value from PE AND reverse-engineer implied PE from price")

    # ========================================================================
    # Run all checks
    # ========================================================================

    def run_all(self) -> List[CheckResult]:
        """Execute all validation checks."""
        # PE Framework checks
        self.check_pe_percentiles()         # PE-01
        self.check_pe_data_cleaning()       # PE-02
        self.check_current_pe_position()    # PE-03
        self.check_gaap_nongaap_both()      # PE-04
        self.check_gaap_gt_nongaap()        # PE-05
        self.check_conversion_ratio()       # PE-06
        self.check_dual_path()              # PE-07
        self.check_interest_rate()          # PE-08
        self.check_peg()                    # PE-09
        self.check_per_year_pe()            # PE-10
        self.check_pe_5factors()            # PE-11
        self.check_five_anchors()           # PE-12
        self.check_fair_value_bidirectional()  # PE-13

        # Pipeline checks (Steps 1-4 v9.0)
        self.check_handoff_json()            # PL-01
        self.check_logic_gates()             # PL-02
        self.check_three_part_chain()         # PL-03
        self.check_pros_cons_count()          # PL-04
        self.check_moat_5_dimensions()        # PL-05
        self.check_pipeline_completion()      # PL-06

        # Forecast checks
        self.check_confidence_markers()     # FC-01
        self.check_nonlinear_forecast()     # FC-02

        # General framework checks
        self.check_fcf_formula()            # GEN-01
        self.check_wacc()                   # GEN-02
        self.check_moat_score()             # GEN-03
        self.check_scenario_analysis()      # GEN-04
        self.check_dividend_in_return()     # GEN-05
        self.check_recommendation()         # GEN-06
        self.check_dcf_model()              # GEN-07
        self.check_share_count_forecast()   # GEN-08

        return self.results


# ============================================================================
# Output formatting
# ============================================================================

def format_report(results: List[CheckResult], file_path: str) -> str:
    """Format validation results as a readable report."""
    lines = []
    lines.append("=" * 72)
    lines.append("ANALYSIS VALIDATION REPORT")
    lines.append(f"File: {file_path}")
    lines.append("=" * 72)

    # Group by category
    categories = {}
    for r in results:
        categories.setdefault(r.category, []).append(r)

    total = len(results)
    passed = sum(1 for r in results if r.status == CheckResult.PASS)
    failed = sum(1 for r in results if r.status == CheckResult.FAIL)
    warned = sum(1 for r in results if r.status == CheckResult.WARN)
    skipped = sum(1 for r in results if r.status == CheckResult.SKIP)

    status_icon = {
        CheckResult.PASS: "[PASS]",
        CheckResult.FAIL: "[FAIL]",
        CheckResult.WARN: "[WARN]",
        CheckResult.SKIP: "[SKIP]",
    }

    for cat, checks in categories.items():
        lines.append(f"\n--- {cat} ---")
        for c in checks:
            icon = status_icon[c.status]
            lines.append(f"  {icon} {c.rule_id}: {c.description}")
            if c.detail:
                lines.append(f"         {c.detail}")

    # Summary
    lines.append("\n" + "=" * 72)
    lines.append("SUMMARY")
    lines.append("=" * 72)
    lines.append(f"  Total checks:  {total}")
    lines.append(f"  Passed:        {passed}")
    lines.append(f"  Failed:        {failed}")
    lines.append(f"  Warnings:      {warned}")
    lines.append(f"  Skipped:       {skipped}")

    score = passed / (total - skipped) * 100 if (total - skipped) > 0 else 0
    lines.append(f"\n  Score: {score:.0f}% ({passed}/{total - skipped})")

    if failed == 0 and warned == 0:
        lines.append("\n  [ALL CHECKS PASSED] Analysis fully compliant.")
    elif failed == 0:
        lines.append(f"\n  [PASS WITH WARNINGS] {warned} items need attention.")
    else:
        lines.append(f"\n  [VALIDATION FAILED] {failed} mandatory rules violated.")
        lines.append("  Fix FAIL items and regenerate analysis.")

    # List failures for quick action
    if failed > 0:
        lines.append("\n  ACTION REQUIRED:")
        for r in results:
            if r.status == CheckResult.FAIL:
                lines.append(f"    - {r.rule_id}: {r.description}")
                if r.detail:
                    lines.append(f"      {r.detail}")

    lines.append("=" * 72)
    return "\n".join(lines)


# ============================================================================
# Main
# ============================================================================

def validate_file(file_path: str, output_json: bool = False) -> dict:
    """Validate an analysis markdown file."""
    path = Path(file_path)
    if not path.exists():
        print(f"Error: File not found: {file_path}")
        sys.exit(1)

    text = path.read_text(encoding="utf-8")
    if len(text) < 500:
        print(f"Error: File too short ({len(text)} chars). Is this a complete analysis?")
        sys.exit(1)

    validator = AnalysisValidator(text)
    results = validator.run_all()

    if output_json:
        output = {
            "file": str(path),
            "results": [r.to_dict() for r in results],
            "summary": {
                "total": len(results),
                "passed": sum(1 for r in results if r.status == CheckResult.PASS),
                "failed": sum(1 for r in results if r.status == CheckResult.FAIL),
                "warned": sum(1 for r in results if r.status == CheckResult.WARN),
                "skipped": sum(1 for r in results if r.status == CheckResult.SKIP),
            }
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return output
    else:
        report = format_report(results, str(path))
        print(report)
        return {
            "passed": sum(1 for r in results if r.status == CheckResult.PASS),
            "failed": sum(1 for r in results if r.status == CheckResult.FAIL),
            "results": results,
        }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python validate_analysis.py <analysis_file.md> [--json]")
        print("Example: python validate_analysis.py cache/AAPL/AAPL_full_analysis_step0-18.md")
        sys.exit(1)

    file_arg = sys.argv[1]
    json_mode = "--json" in sys.argv
    validate_file(file_arg, output_json=json_mode)
