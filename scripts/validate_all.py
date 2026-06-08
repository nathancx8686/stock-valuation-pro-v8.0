"""
Stock Valuation Pro v8.0 - Comprehensive Validation Suite

验证每一步的输出是否符合v7.3框架的严格要求
"""

import pandas as pd
from typing import Dict, Tuple, List


class ValidationSuite:
    """完整的验证套件"""

    def __init__(self):
        self.errors = []
        self.warnings = []
        self.passed_checks = []

    # ============================================================================
    # 验证集合 - 按Step分类
    # ============================================================================

    def validate_step_0_data(self, data: Dict) -> Tuple[bool, List[str]]:
        """Step 0: 数据拉取验证"""
        checks = []

        # 检查必需的数据项
        required_keys = ['income_statement', 'balance_sheet', 'cash_flow', 'current_price']
        for key in required_keys:
            if key not in data:
                self.errors.append(f"Step 0: Missing required data: {key}")
                return False, self.errors

        # 检查财务表数据完整性
        is_df = data['income_statement']
        if len(is_df) < 3:
            self.errors.append("Step 0: Need at least 3 years of historical IS data")
            return False, self.errors

        self.passed_checks.append("Step 0: Data fetching validation PASS")
        return True, self.passed_checks

    def validate_step_5_income_statement(self,
                                       income_statement: pd.DataFrame,
                                       current_price: float,
                                       ttm_gaap_eps: float,
                                       ttm_adj_eps: float) -> Tuple[bool, Dict]:
        """Step 5: Income Statement 验证（⛔8规则检查）

        Args:
            income_statement: 收入表（用于历史趋势检查）
            current_price: 当前股价
            ttm_gaap_eps: TTM GAAP每股收益（必须从实际财报读取）
            ttm_adj_eps: TTM调整后每股收益（Non-GAAP）
        """

        result = {
            'status': 'PASS',
            'gaap_pe': None,
            'non_gaap_pe': None,
            'rule_8_check': None,
            'errors': [],
        }

        # 验证输入数据
        if ttm_gaap_eps <= 0:
            result['errors'].append("Step 5: GAAP EPS must be positive")
            result['status'] = 'FAIL'
            return False, result

        if ttm_adj_eps <= 0:
            result['errors'].append("Step 5: Non-GAAP EPS must be positive")
            result['status'] = 'FAIL'
            return False, result

        # 计算PE
        gaap_pe = current_price / ttm_gaap_eps
        non_gaap_pe = current_price / ttm_adj_eps

        result['gaap_pe'] = gaap_pe
        result['non_gaap_pe'] = non_gaap_pe

        # ⛔8 检查：GAAP PE必须 > Non-GAAP PE（严格检查）
        if gaap_pe <= non_gaap_pe:
            result['errors'].append(
                f"⛔8 VIOLATION: GAAP PE ({gaap_pe:.1f}x) must be > Non-GAAP PE ({non_gaap_pe:.1f}x)\n"
                f"   This indicates an error in adjustment calculation.\n"
                f"   GAAP EPS: ${ttm_gaap_eps:.2f} | Non-GAAP EPS: ${ttm_adj_eps:.2f}\n"
                f"   Non-GAAP adjustments should ADD to earnings, not subtract."
            )
            result['rule_8_check'] = 'FAIL'
            result['status'] = 'FAIL'
            return False, result
        else:
            result['rule_8_check'] = 'PASS'
            adjustment_ratio = (ttm_adj_eps - ttm_gaap_eps) / ttm_gaap_eps * 100
            self.passed_checks.append(
                f"Step 5: ⛔8 Rule validation PASS\n"
                f"   GAAP PE: {gaap_pe:.1f}x > Non-GAAP PE: {non_gaap_pe:.1f}x ✅\n"
                f"   Adjustment ratio: +{adjustment_ratio:.1f}%"
            )

        return True, result

    def validate_step_12_forecast(self,
                                 forecast_data: Dict,
                                 base_year_revenue: float) -> Tuple[bool, Dict]:
        """Step 12: 预测数据验证（⛔2规则检查）"""

        result = {
            'status': 'PASS',
            'cagr': None,
            'errors': [],
            'warnings': [],
        }

        revenues = forecast_data.get('revenues', [])

        # 检查预测5年是否都有
        if len(revenues) < 5:
            result['errors'].append(f"Step 12: Need 5 years of forecast, got {len(revenues)}")
            result['status'] = 'FAIL'
            return False, result

        # ⛔2 检查：预测不应该是线性的（检查增速变化）
        growth_rates = []
        for i in range(1, len(revenues)):
            gr = (revenues[i] / revenues[i-1] - 1) * 100 if revenues[i-1] > 0 else 0
            growth_rates.append(gr)

        # 检查是否接近线性（所有增速相同）
        if len(set([round(gr, 1) for gr in growth_rates])) == 1:
            result['warnings'].append(
                f"⚠️ Step 12: Forecast appears to be LINEAR (all growth rates ~{growth_rates[0]:.1f}%). "
                "⛔2 Rule: Must consider non-linear factors (industry trends, management guidance, etc.)"
            )
            self.warnings.append(result['warnings'][-1])

        # 计算5年CAGR
        cagr = (((revenues[-1] / base_year_revenue) ** (1/5)) - 1) * 100
        result['cagr'] = cagr

        if cagr < 0:
            result['warnings'].append("Step 12: Negative revenue CAGR - unusual, please verify")

        self.passed_checks.append(f"Step 12: Forecast validation PASS (CAGR: {cagr:.1f}%)")
        return True, result

    def validate_step_13_sanity_check(self,
                                     target_price: float,
                                     forecast_gaap_eps: float,
                                     peer_gaap_pe: float) -> Tuple[bool, Dict]:
        """Step 15: Sanity Check (⛔13规则检查)"""

        result = {
            'status': 'PASS',
            'implied_pe': None,
            'passed_sanity_check': False,
            'errors': [],
        }

        # ⛔13 检查：隐含PE不得 > 同行PE × 1.5
        if forecast_gaap_eps <= 0:
            result['errors'].append("Step 13: Forecast GAAP EPS must be positive")
            result['status'] = 'FAIL'
            return False, result

        implied_pe = target_price / forecast_gaap_eps
        threshold = peer_gaap_pe * 1.5

        result['implied_pe'] = implied_pe

        if implied_pe > threshold:
            result['errors'].append(
                f"⛔13 VIOLATION: Implied PE ({implied_pe:.1f}x) > Peer PE × 1.5 ({threshold:.1f}x). "
                "Model valuation is too aggressive, must rework."
            )
            result['status'] = 'FAIL'
            result['passed_sanity_check'] = False
            return False, result
        else:
            result['passed_sanity_check'] = True
            self.passed_checks.append(
                f"Step 15: ⛔13 Sanity Check PASS (Implied PE {implied_pe:.1f}x <= Threshold {threshold:.1f}x)"
            )

        return True, result

    def validate_step_16_output(self, output_data: Dict) -> Tuple[bool, List[str]]:
        """Step 17: 情景+结论 输出验证 (formerly Step 18)"""

        errors = []

        # 检查必需的输出项
        required_outputs = [
            'target_price',
            'upside_downside_pct',
            'recommendation',
            'key_risks',
            'annual_return_pct'
        ]

        for output_key in required_outputs:
            if output_key not in output_data:
                errors.append(f"Step 17: Missing required output: {output_key}")

        # ⛔10 检查：必须包含股息
        if 'total_return_including_dividend' not in output_data:
            errors.append(
                "⛔10 VIOLATION: Must include dividend in total return calculation. "
                "Total return = stock price appreciation + accumulated dividend"
            )

        if errors:
            return False, errors
        else:
            self.passed_checks.append("Step 18: Final output validation PASS")
            return True, self.passed_checks

    # ============================================================================
    # 汇总验证
    # ============================================================================

    def run_full_validation(self, analysis_data: Dict) -> Dict:
        """运行完整的验证套件"""

        print("\n" + "=" * 70)
        print("COMPREHENSIVE VALIDATION SUITE")
        print("=" * 70)

        # Step 0 验证
        print("\n[Step 0] Data Fetching Validation...")
        passed_0, msg_0 = self.validate_step_0_data(analysis_data)

        # Step 5 验证
        print("[Step 5] Income Statement Validation...")
        passed_5, result_5 = self.validate_step_5_income_statement(
            analysis_data.get('income_statement', pd.DataFrame()),
            analysis_data.get('current_price', 150)
        )

        # Step 12 验证
        print("[Step 12] Forecast Validation...")
        passed_12, result_12 = self.validate_step_12_forecast(
            analysis_data.get('forecast', {}),
            analysis_data.get('base_revenue', 100)
        )

        # Step 13 验证（Sanity Check）
        print("[Step 13] Sanity Check Validation...")
        passed_13, result_13 = self.validate_step_13_sanity_check(
            analysis_data.get('target_price', 200),
            analysis_data.get('forecast_gaap_eps', 8.0),
            analysis_data.get('peer_gaap_pe', 22)
        )

        # 汇总结果
        print("\n" + "=" * 70)
        print("VALIDATION SUMMARY")
        print("=" * 70)

        all_passed = all([passed_0, passed_5, passed_12, passed_13])

        print(f"\nPassed Checks ({len(self.passed_checks)}):")
        for check in self.passed_checks:
            print(f"  ✓ {check}")

        if self.warnings:
            print(f"\nWarnings ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"  ⚠️  {warning}")

        if self.errors:
            print(f"\nErrors ({len(self.errors)}):")
            for error in self.errors:
                print(f"  ✗ {error}")

        print("\n" + "=" * 70)
        if all_passed:
            print("✅ ALL VALIDATION CHECKS PASSED - Ready for analysis output")
        else:
            print("❌ VALIDATION FAILED - Please fix errors and rerun")
        print("=" * 70 + "\n")

        return {
            'passed': all_passed,
            'passed_checks': self.passed_checks,
            'warnings': self.warnings,
            'errors': self.errors,
        }


def validate_analysis(analysis_data: Dict) -> bool:
    """快速验证函数"""
    validator = ValidationSuite()
    result = validator.run_full_validation(analysis_data)
    return result['passed']


if __name__ == "__main__":
    # 测试示例
    print("\nValidation Suite v8.0 - Test Mode\n")

    # 创建测试数据
    test_data = {
        'income_statement': pd.DataFrame({
            'Year': [2022, 2023, 2024],
            'Net_Income': [90, 97, 100]
        }),
        'balance_sheet': pd.DataFrame({
            'Year': [2022, 2023, 2024],
            'Total_Assets': [350, 352, 360]
        }),
        'cash_flow': pd.DataFrame({
            'Year': [2022, 2023, 2024],
            'Operating_Cash_Flow': [110, 115, 120]
        }),
        'current_price': 150.0,
        'forecast': {
            'revenues': [100, 110, 121, 133, 146]  # CAGR ~9.8%
        },
        'base_revenue': 100,
        'target_price': 180.0,
        'forecast_gaap_eps': 8.0,
        'peer_gaap_pe': 22.0,
    }

    # 运行验证
    result = validate_analysis(test_data)
    print(f"\nValidation Result: {'PASS' if result else 'FAIL'}")
