#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MRVL Validation Test
验证框架对Marvell Technology的分析能力
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from validate_all import ValidationSuite
from calculator import FinancialCalculator
import pandas as pd

def test_mrvl_validation():
    """使用MRVL真实数据运行validation"""

    print("=" * 80)
    print("MRVL (Marvell Technology) Validation Test")
    print("=" * 80)

    # MRVL 实际数据 (从Financial Datasets获取)
    ticker = "MRVL"
    current_price = 318.80  # 当前股价

    # Q1 2027 (Latest Quarter) - 实际财报数据
    gaap_net_income_q1 = 34.5  # $M
    non_gaap_net_income_q1 = 718.0  # $M
    diluted_shares = 893.3  # M

    # 计算Q1的EPS
    gaap_eps_q1 = gaap_net_income_q1 / diluted_shares
    non_gaap_eps_q1 = non_gaap_net_income_q1 / diluted_shares

    # 预估TTM（假设4个季度相同，简化）
    gaap_eps_ttm = gaap_eps_q1 * 4
    non_gaap_eps_ttm = non_gaap_eps_q1 * 4

    print(f"\n【MRVL Financial Data - Latest Quarter (Q1 2027)】")
    print(f"Current Price:              ${current_price:.2f}")
    print(f"GAAP Net Income (Q1):       ${gaap_net_income_q1:.1f}M")
    print(f"Non-GAAP Net Income (Q1):   ${non_gaap_net_income_q1:.1f}M")
    print(f"Diluted Shares:             {diluted_shares:.1f}M")
    print(f"\nGAAP EPS (Q1):              ${gaap_eps_q1:.4f}")
    print(f"Non-GAAP EPS (Q1):          ${non_gaap_eps_q1:.4f}")
    print(f"\nGAAP EPS (TTM est.):        ${gaap_eps_ttm:.4f}")
    print(f"Non-GAAP EPS (TTM est.):    ${non_gaap_eps_ttm:.4f}")

    # 初始化验证套件
    validator = ValidationSuite()

    # 创建模拟的income statement (用于验证)
    income_statement = pd.DataFrame({
        'Year': [2024, 2025, 2026, 2027],
        'Net_Income': [200, 180, 150, 34.5]  # 降低的收入反映当前趋势
    })

    print("\n" + "=" * 80)
    print("Running Validation Suite")
    print("=" * 80)

    # 测试 Step 5: Income Statement Validation with ⛔8 Rule
    print("\n【Step 5: Income Statement Validation - ⛔8 Rule Check】")
    print(f"Testing: GAAP PE must be > Non-GAAP PE")

    passed, result = validator.validate_step_5_income_statement(
        income_statement=income_statement,
        current_price=current_price,
        ttm_gaap_eps=gaap_eps_ttm,
        ttm_adj_eps=non_gaap_eps_ttm
    )

    print(f"\nResult Status: {'PASS ✅' if passed else 'FAIL ❌'}")
    print(f"GAAP PE: {result['gaap_pe']:.2f}x")
    print(f"Non-GAAP PE: {result['non_gaap_pe']:.2f}x")
    print(f"⛔8 Check: {result['rule_8_check']}")

    if result['errors']:
        print(f"\nErrors:")
        for error in result['errors']:
            print(f"  - {error}")

    # 计算调整比例
    if gaap_eps_ttm > 0:
        adjustment_ratio = (non_gaap_eps_ttm - gaap_eps_ttm) / gaap_eps_ttm * 100
        print(f"\nAdjustment Ratio: +{adjustment_ratio:.1f}%")
        print(f"Non-GAAP Premium over GAAP: {(non_gaap_eps_ttm / gaap_eps_ttm - 1) * 100:.1f}%")

    # 测试PE计算
    print("\n" + "=" * 80)
    print("【PE Calculation Test】")

    calc = FinancialCalculator()

    gaap_pe = calc.calculate_pe(current_price, gaap_eps_ttm, gaap=True)
    non_gaap_pe = calc.calculate_pe(current_price, non_gaap_eps_ttm, gaap=False)

    print(f"\nPE Multiple Comparison:")
    print(f"  GAAP PE:     {gaap_pe:.2f}x")
    print(f"  Non-GAAP PE: {non_gaap_pe:.2f}x")
    print(f"  Ratio:       GAAP PE is {gaap_pe/non_gaap_pe:.2f}x Non-GAAP PE")

    # 创建summary
    print("\n" + "=" * 80)
    print("VALIDATION SUMMARY")
    print("=" * 80)

    all_passed = passed

    print(f"\nPassed Checks ({len(validator.passed_checks)}):")
    for check in validator.passed_checks:
        print(f"  ✅ {check}")

    if validator.warnings:
        print(f"\nWarnings ({len(validator.warnings)}):")
        for warning in validator.warnings:
            print(f"  ⚠️  {warning}")

    if validator.errors:
        print(f"\nErrors ({len(validator.errors)}):")
        for error in validator.errors:
            print(f"  ❌ {error}")

    print("\n" + "=" * 80)
    if all_passed:
        print("✅ MRVL VALIDATION PASSED - Framework working correctly")
    else:
        print("❌ MRVL VALIDATION FAILED - Issues detected")
    print("=" * 80 + "\n")

    return all_passed

if __name__ == "__main__":
    success = test_mrvl_validation()
    sys.exit(0 if success else 1)
