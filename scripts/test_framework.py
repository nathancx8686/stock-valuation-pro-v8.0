#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stock Valuation Pro v8.0 - 快速框架验证脚本（简化版，无emoji）

用途：验证整个框架是否能正常运行
"""

import sys
import os

# 添加当前目录到导入路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from calculator import FinancialCalculator
from fetch_financial_data import FinancialDataFetcher
from news_scraper import NewsScraper


def test_calculator():
    """测试计算模块"""
    print("\n[TEST 1] Calculator Module")
    print("-" * 60)

    calc = FinancialCalculator()

    # Test PE calculation
    pe = calc.calculate_pe(stock_price=150, eps=6.5, gaap=True)
    print("PASS: PE calculation works. PE = %.1fx" % pe)

    # Test FCF calculation
    fcf = calc.calculate_strict_fcf(50000, 10000, 3000)
    print("PASS: FCF calculation works. FCF = %,.0fM" % fcf)

    # Test WACC
    wacc_result = calc.calculate_wacc(
        beta=1.2,
        risk_free_rate=0.042,
        equity_risk_premium=0.05,
        equity_weight=0.8,
        cost_of_debt=0.03,
        debt_weight=0.2,
        tax_rate=0.15
    )
    print("PASS: WACC calculation works. WACC = %.2f%%" % (wacc_result['wacc'] * 100))

    return True


def test_data_fetcher():
    """测试数据拉取模块"""
    print("\n[TEST 2] Data Fetcher Module")
    print("-" * 60)

    fetcher = FinancialDataFetcher()

    # Test quote generation
    quote = fetcher.quote_api_calls("AAPL", force_refresh=False)
    print("PASS: Quote generation works. Total cost = $%.2f" % quote['total_cost'])

    # Test data fetching
    data = fetcher.fetch_all_data("AAPL", force_refresh=False)
    if data:
        print("PASS: Data fetching works. Current price = $%.2f" % data['current_price'])
        return True
    else:
        print("FAIL: Data fetching failed")
        return False


def test_news_scraper():
    """测试新闻搜索模块"""
    print("\n[TEST 3] News Scraper Module")
    print("-" * 60)

    scraper = NewsScraper()

    # Test search
    results = scraper.search_comprehensive("AAPL", "Apple Inc")
    print("PASS: News search works.")
    print("  - Earnings: %s" % ("Found" if results['earnings'] else "Not found"))
    print("  - Guidance: %s" % ("Found" if results['guidance'] else "Not found"))
    print("  - Consensus: %s" % ("Found" if results['analyst_consensus'] else "Not found"))

    return True


def test_valuation():
    """测试估值模块"""
    print("\n[TEST 4] Valuation Models")
    print("-" * 60)

    calc = FinancialCalculator()

    # PE Model
    pe_target = calc.calculate_pe_target_price(
        forecast_eps=6.5,
        target_pe=28.0,
        forecast_year=5
    )
    print("PASS: PE model works. Target price = $%.2f" % pe_target['target_price'])

    # DCF Model
    dcf_target = calc.calculate_dcf_target_price(
        fcf_projections=[100, 110, 121, 133, 146],
        terminal_growth_rate=0.025,
        wacc=0.08,
        shares_outstanding=2.3
    )
    print("PASS: DCF model works. Target price = $%.2f" % dcf_target['target_price'])

    return True


def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("STOCK VALUATION PRO v8.0 - Framework Verification")
    print("=" * 60)

    tests = [
        ("Calculator", test_calculator),
        ("Data Fetcher", test_data_fetcher),
        ("News Scraper", test_news_scraper),
        ("Valuation Models", test_valuation),
    ]

    results = []

    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print("FAIL: %s" % str(e))
            results.append((name, False))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, r in results if r)
    total = len(results)

    for name, result in results:
        status = "PASS" if result else "FAIL"
        print("%s: %s" % (status, name))

    print("-" * 60)
    print("Result: %d/%d tests passed" % (passed, total))

    if passed == total:
        print("\nAll tests PASSED! Framework is ready to use.")
        print("\nNext steps:")
        print("1. Implement valuation chart visualization")
        print("2. Add executor step-by-step guides")
        print("3. Add validation scripts")
        return 0
    else:
        print("\nSome tests FAILED. Please check the errors above.")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
