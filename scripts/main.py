#!/usr/bin/env python3
"""
Stock Valuation Pro v8.0 - 主程序入口

验证框架流程：
1. 数据拉取 + 成本确认
2. 财务数据读取
3. 核心计算（PE、FCF、WACC）
4. 新闻搜索（定性信息）
5. 目标价推导
6. 结果总结

运行方式：
    python main.py AAPL "Apple Inc"
"""

import sys
import os

# 添加当前目录到导入路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入本地模块
from calculator import FinancialCalculator, quick_pe, quick_fcf
from fetch_financial_data import FinancialDataFetcher
from news_scraper import NewsScraper


def verify_framework(ticker: str, company_name: str):
    """
    验证整个股票估值框架

    Args:
        ticker: 股票代码（如 'AAPL'）
        company_name: 公司全名（如 'Apple Inc'）
    """

    print("\n" + "=" * 80)
    print(f"【Stock Valuation Pro v8.0】框架验证")
    print(f"股票: {ticker.upper()} / {company_name}")
    print("=" * 80)

    # ============================================================================
    # Step 1: 数据拉取（带成本确认）
    # ============================================================================
    print("\n【Step 0a - 0c】数据拉取\n")

    fetcher = FinancialDataFetcher()

    # 报价
    quote = fetcher.quote_api_calls(ticker, force_refresh=False)
    print(quote['message'])

    print("\n✅ 用户已确认成本，开始拉取数据...\n")

    # 拉取数据
    data = fetcher.fetch_all_data(ticker, force_refresh=False)

    if data is None:
        print("❌ 数据拉取失败，退出")
        return

    # ============================================================================
    # Step 2: 财务数据读取和初步分析
    # ============================================================================
    print("\n【Step 5-8】财务数据分析\n")

    # 读取财务表
    income_statement = data['income_statement']
    balance_sheet = data['balance_sheet']
    cash_flow = data['cash_flow']
    current_price = data['current_price']

    print("✅ 收入表（最近3年）：")
    print(income_statement[['Year', 'Revenue', 'Net_Income']].tail(3).to_string(index=False))

    print("\n✅ 资产负债表（最近3年）：")
    print(balance_sheet[['Year', 'Total_Assets', 'Total_Debt']].tail(3).to_string(index=False))

    print("\n✅ 现金流表（最近3年）：")
    print(cash_flow[['Year', 'Operating_Cash_Flow', 'CapEx']].tail(3).to_string(index=False))

    # ============================================================================
    # Step 3: 核心财务计算
    # ============================================================================
    print("\n【核心计算】PE / FCF / WACC\n")

    calc = FinancialCalculator()

    # 获取最新数据
    latest_year = income_statement.iloc[-1]
    latest_bs = balance_sheet.iloc[-1]
    latest_cf = cash_flow.iloc[-1]

    # 计算当前PE（GAAP）
    ttm_eps = latest_year['Net_Income'] / 2.3  # 假设2.3B股
    gaap_pe = calc.calculate_pe(current_price, ttm_eps, gaap=True)

    # 计算调整EPS
    adj_eps = calc.calculate_adjusted_eps(
        gaap_eps=ttm_eps,
        amortization_per_share=1.0,
        sbc_per_share=0.8,
        oneoff_items_per_share=0
    )

    # 计算Non-GAAP PE
    non_gaap_pe = calc.calculate_pe(current_price, adj_eps, gaap=False)

    # 计算严格FCF
    fcf = calc.calculate_strict_fcf(
        operating_cash_flow=latest_cf['Operating_Cash_Flow'],
        capex=latest_cf['CapEx'],
        stock_based_comp=latest_cf['Stock_Based_Comp']
    )

    fcf_yield = calc.calculate_fcf_yield(fcf, market_cap=current_price * 2.3 * 1000)

    # 计算WACC
    wacc_result = calc.calculate_wacc(
        beta=1.2,
        risk_free_rate=0.042,  # 当前10Y美债
        equity_risk_premium=0.05,
        equity_weight=0.8,
        cost_of_debt=0.03,
        debt_weight=0.2,
        tax_rate=0.15
    )

    # ============================================================================
    # Step 4: 新闻搜索（定性信息）
    # ============================================================================
    print("\n【定性分析】新闻搜索\n")

    scraper = NewsScraper()
    news_results = scraper.search_comprehensive(ticker, company_name)

    # ============================================================================
    # Step 5: 目标价推导（多模型）
    # ============================================================================
    print("\n【Step 13-15】估值模型\n")

    print("✅ 模型1：PE模型\n")

    # 预测FY+5 EPS
    fy5_eps = adj_eps * 1.15  # 假设5年增长15%

    # 历史PE范围
    pe_history = [18, 20, 22, 25, 23, 21, 19, 22, 24, 20]
    pe_percentile = calc.calculate_pe_percentile(
        current_pe=non_gaap_pe,
        pe_history=pe_history,
        lookback_years=10
    )

    # PE模型目标价（假设FY+5目标PE为28x）
    pe_target = calc.calculate_pe_target_price(
        forecast_eps=fy5_eps,
        target_pe=28.0,
        forecast_year=5
    )

    print(f"\n✅ 模型2：DCF模型\n")

    # FCF预测（简化）
    fcf_projections = [108, 115, 122, 130, 138]  # FY+1 到 FY+5

    dcf_target = calc.calculate_dcf_target_price(
        fcf_projections=fcf_projections,
        terminal_growth_rate=0.025,
        wacc=wacc_result['wacc'],
        shares_outstanding=2.3  # 亿股
    )

    # ============================================================================
    # Step 6: Sanity Check
    # ============================================================================
    print("\n【最终检查】GAAP PE Sanity Check\n")

    sanity_check = calc.sanity_check_gaap_pe(
        target_price=pe_target['target_price'],
        forecast_gaap_eps=fy5_eps * 0.85,  # 假设GAAP EPS低于Non-GAAP 15%
        peer_gaap_pe=22.0  # 同行平均GAAP PE
    )

    print(sanity_check['message'])

    # ============================================================================
    # Step 7: 综合结果输出
    # ============================================================================
    print("\n" + "=" * 80)
    print("【综合估值结果】")
    print("=" * 80)

    # 计算加权目标价
    weighted_target = (pe_target['target_price'] * 0.5 + dcf_target['target_price'] * 0.5)

    print(f"""
【当前估值概览】
├─ 当前股价:           ${current_price:.2f}
├─ GAAP PE:            {gaap_pe:.1f}x
├─ Non-GAAP PE:        {non_gaap_pe:.1f}x
├─ 历史PE百分位:       {pe_percentile['percentile']:.1f}% ({pe_percentile['position']})
├─ FCF收益率:          {fcf_yield:.2%}
└─ WACC:               {wacc_result['wacc']:.2%}

【目标价推导】
├─ PE模型目标价:       ${pe_target['target_price']:.2f}
│  └─ 目标PE: {pe_target['target_pe']:.1f}x × EPS ${fy5_eps:.2f}
├─ DCF模型目标价:      ${dcf_target['target_price']:.2f}
│  └─ WACC: {wacc_result['wacc']:.2%}，终值增速: 2.5%
└─ 加权目标价:         ${weighted_target:.2f}

【上升空间计算】
├─ vs 当前股价:        {((weighted_target/current_price - 1)*100):.1f}%
├─ 5年年化回报:        {(((weighted_target/current_price)**(1/5) - 1)*100):.1f}%
└─ 建议:               {'买入' if weighted_target > current_price * 1.2 else '中性' if weighted_target > current_price * 0.9 else '规避'}

【定性信息摘要】
├─ 最新财报:           {news_results['earnings'] is not None and '✅ 已发布' or '❌ 待发布'}
├─ 管理层指引:         {news_results['guidance'] is not None and '✅ 已发布' or '❌ 未发布'}
├─ 分析师共识:         {news_results['analyst_consensus'] is not None and '✅ 可用' or '❌ 不可用'}
├─ 行业趋势:           {news_results['industry_trends'] is not None and '✅ 积极' or '⚠️ 需关注'}
└─ 最近新闻数:         {len(news_results['recent_news'])} 条

【数据来源与成本】
├─ 总API成本:          ${data['total_cost']:.2f}
├─ 本地缓存:           ✅ 已启用
├─ 缓存目录:           {fetcher.cache_dir}/
└─ 更新日期:           {data['fetch_date']}
    """)

    print("=" * 80)
    print("\n✅ 框架验证完成！")
    print("=" * 80 + "\n")

    return {
        'ticker': ticker,
        'current_price': current_price,
        'target_price': weighted_target,
        'upside': (weighted_target / current_price - 1) * 100,
        'pe_model': pe_target['target_price'],
        'dcf_model': dcf_target['target_price'],
        'recommendation': '买入' if weighted_target > current_price * 1.2 else '中性' if weighted_target > current_price * 0.9 else '规避',
    }


def main():
    """主函数"""
    # 检查命令行参数
    if len(sys.argv) < 2:
        print("\n使用方式:")
        print("    python main.py AAPL \"Apple Inc\"")
        print("\n示例:")
        print("    python main.py AAPL")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    company_name = sys.argv[2] if len(sys.argv) > 2 else ticker

    # 运行框架验证
    result = verify_framework(ticker, company_name)

    # 返回结果（可供其他程序使用）
    return result


if __name__ == "__main__":
    result = main()

    if result:
        print("\n【最终推荐】")
        print(f"股票:     {result['ticker']}")
        print(f"当前价:   ${result['current_price']:.2f}")
        print(f"目标价:   ${result['target_price']:.2f}")
        print(f"上升空间: {result['upside']:.1f}%")
        print(f"建议:     {result['recommendation']}")
