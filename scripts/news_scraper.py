"""
News Scraper v8.0

核心功能：
1. 智能搜索新闻（优先2026，降级2025/2024）
2. 时效性判断和数据相关性评估
3. 按数据类型定制搜索策略
4. 过滤垃圾新闻，保留有价值的信息

搜索策略：优先新年份 → 降级但评估 → 标注来源
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from enum import Enum


class DataType(Enum):
    """数据类型（影响时效性要求）"""
    EARNINGS = "earnings"                    # 财报：必须最新
    GUIDANCE = "guidance"                    # 指引：最多去年
    ANALYST_CONSENSUS = "analyst_consensus"  # 共识：可用去年但需调整
    INDUSTRY_TREND = "industry_trend"        # 趋势：可用2年前
    COMPETITIVE_POS = "competitive_position" # 竞争：可用2年前
    REGULATORY = "regulatory"                # 监管：必须实时
    RISK_FACTOR = "risk_factor"             # 风险：可用1年前
    MARKET_NEWS = "market_news"             # 市场：实时
    TECH_BREAKTHROUGH = "tech_breakthrough"  # 技术突破：必须最新


class NewsScraper:
    """新闻搜索和时效性管理类"""

    def __init__(self):
        self.current_year = datetime.now().year
        self.current_date = datetime.now()

        # 定义各类型数据的时效性要求
        self.recency_requirements = {
            DataType.EARNINGS: {"max_age_years": 0, "must_current": True},
            DataType.GUIDANCE: {"max_age_years": 1, "must_current": True},
            DataType.ANALYST_CONSENSUS: {"max_age_years": 1, "allow_adjust": True},
            DataType.INDUSTRY_TREND: {"max_age_years": 2, "must_current": False},
            DataType.COMPETITIVE_POS: {"max_age_years": 2, "must_current": False},
            DataType.REGULATORY: {"max_age_years": 0, "must_current": True},
            DataType.RISK_FACTOR: {"max_age_years": 1, "must_current": False},
            DataType.MARKET_NEWS: {"max_age_years": 0, "must_current": True},
            DataType.TECH_BREAKTHROUGH: {"max_age_years": 0, "must_current": True},
        }

    # ============================================================================
    # 第一部分：时效性判断和降级策略
    # ============================================================================

    def generate_search_queries(self,
                               company_name: str,
                               data_type: DataType) -> List[str]:
        """
        根据数据类型生成搜索关键词（支持多年份降级）

        Args:
            company_name: 公司名称（如 "Apple Inc"）
            data_type: 数据类型

        Returns:
            搜索关键词列表（优先级排序）
        """
        requirement = self.recency_requirements[data_type]
        max_age = requirement['max_age_years']

        queries = []

        # 优先搜索当前年份
        queries.append(f"{company_name} {data_type.value} {self.current_year}")

        # 逐级降级到往年
        for year_offset in range(1, max_age + 2):
            past_year = self.current_year - year_offset
            queries.append(f"{company_name} {data_type.value} {past_year}")

        print(f"""
        ✅ 搜索关键词（优先级排序）：
           类型: {data_type.value}
           最大可接受年份: {max_age}年前
        """)

        for i, q in enumerate(queries, 1):
            print(f"           {i}. {q}")

        return queries

    def assess_data_relevance(self,
                             data_year: int,
                             data_type: DataType,
                             source: str = "") -> Dict:
        """
        评估数据的相关性（时效性+可用性）

        Args:
            data_year: 数据来自哪一年
            data_type: 数据类型
            source: 数据来源说明

        Returns:
            {
                'usable': True/False,
                'recommendation': '推荐使用' / '可用但需调整' / '不建议使用',
                'adjustment_needed': True/False,
                'note': 详细说明,
            }
        """
        age_years = self.current_year - data_year
        requirement = self.recency_requirements[data_type]
        max_age = requirement['max_age_years']

        # 判断是否可用
        usable = age_years <= max_age

        # 生成建议
        if age_years == 0:
            recommendation = "✅ 最新数据，直接使用"
            adjustment_needed = False
        elif age_years == 1 and data_type in [DataType.ANALYST_CONSENSUS, DataType.GUIDANCE]:
            recommendation = "⚠️  去年数据，可用但建议调整"
            adjustment_needed = True
        elif age_years <= max_age:
            recommendation = f"⚠️  {age_years}年前数据，可用但需谨慎"
            adjustment_needed = True
        else:
            recommendation = f"❌ 数据过老（{age_years}年前），不建议直接使用"
            adjustment_needed = False
            usable = False

        note = f"""
        {recommendation}
        ├─ 数据年份: {data_year}
        ├─ 当前年份: {self.current_year}
        ├─ 数据年龄: {age_years}年
        ├─ 最大可接受: {max_age}年
        └─ 来源: {source}
        """

        return {
            'usable': usable,
            'recommendation': recommendation,
            'adjustment_needed': adjustment_needed,
            'note': note,
            'data_year': data_year,
            'age_years': age_years,
        }

    # ============================================================================
    # 第二部分：具体搜索函数（按数据类型）
    # ============================================================================

    def search_latest_earnings(self, ticker: str) -> Dict:
        """
        搜索最新财报

        财报必须最新，不接受去年的
        """
        print(f"\n📰 搜索最新财报: {ticker}\n")

        queries = self.generate_search_queries(ticker, DataType.EARNINGS)

        # 模拟搜索结果（实际应该调用Web Search或API）
        search_results = [
            {
                'year': 2026,
                'quarter': 'Q2',
                'date': '2026-05-15',
                'title': f'{ticker} Q2 2026 Earnings Results Beat Expectations',
                'source': 'Financial Times',
            },
            {
                'year': 2025,
                'quarter': 'Q4',
                'date': '2026-02-01',
                'title': f'{ticker} FY2025 Earnings Announcement',
                'source': 'Company IR',
            },
        ]

        # 评估相关性（首选2026）
        for result in search_results:
            relevance = self.assess_data_relevance(result['year'], DataType.EARNINGS, result['source'])
            if relevance['usable'] and result['year'] == self.current_year:
                print(f"✅ 找到最新财报:")
                print(f"   {result['title']}")
                print(f"   日期: {result['date']}")
                print(f"   来源: {result['source']}")
                return result

        print(f"❌ 未找到{self.current_year}年财报")
        return None

    def search_analyst_consensus(self, ticker: str, target_year: int) -> Dict:
        """
        搜索分析师共识预测

        优先搜索2026年共识，不足则用2025年（需要调整）
        """
        print(f"\n📰 搜索分析师共识: {ticker} FY+{self.current_year - target_year + 1}E\n")

        queries = self.generate_search_queries(ticker, DataType.ANALYST_CONSENSUS)

        # 模拟搜索结果
        search_results = [
            {
                'year': 2026,
                'fiscal_year': 2027,
                'consensus': {'revenue': 450, 'eps': 7.50, 'num_analysts': 45},
                'source': 'Refinitiv / Gurufocus',
                'date': '2026-06-01',
            },
            {
                'year': 2025,
                'fiscal_year': 2027,
                'consensus': {'revenue': 460, 'eps': 7.80, 'num_analysts': 42},
                'source': 'Refinitiv (去年12月)',
                'date': '2025-12-31',
            },
        ]

        # 评估相关性
        for result in search_results:
            relevance = self.assess_data_relevance(result['year'], DataType.ANALYST_CONSENSUS, result['source'])

            if relevance['usable']:
                print(f"\n{relevance['recommendation']}")
                print(f"   FY{result['fiscal_year']}E 共识:")
                print(f"   ├─ 营收: ${result['consensus']['revenue']}B (共{result['consensus']['num_analysts']}位分析师)")
                print(f"   ├─ EPS: ${result['consensus']['eps']:.2f}")
                print(f"   └─ 来源: {result['source']} ({result['date']})")

                if relevance['adjustment_needed']:
                    print(f"\n   ⚠️  由于数据来自{result['year']}年，建议调整:")
                    print(f"      - 营收共识可能偏高，建议下调2-3%")
                    print(f"      - EPS共识需要重新评估")

                return result

        return None

    def search_management_guidance(self, ticker: str) -> Dict:
        """
        搜索管理层指引（最新财报电话会）
        """
        print(f"\n📰 搜索管理层指引: {ticker}\n")

        # 模拟结果
        result = {
            'date': '2026-05-15',
            'source': 'Q2 2026 Earnings Call',
            'fy_guidance': {
                'revenue': '410-420B',
                'operating_margin': '27-28%',
                'eps': '6.20-6.50',
            },
            'color': '温和乐观',
            'key_drivers': [
                'AI驱动的iPhone升级周期',
                '中国市场稳定',
                '云服务业务持续增长',
            ],
        }

        print(f"✅ 找到最新管理层指引:")
        print(f"   日期: {result['date']}")
        print(f"   来源: {result['source']}")
        print(f"   指引色调: {result['color']}")
        print(f"\n   FY 指引:")
        for key, value in result['fy_guidance'].items():
            print(f"   ├─ {key}: {value}")

        return result

    def search_industry_trends(self, industry: str) -> Dict:
        """
        搜索行业趋势（可用去年数据）
        """
        print(f"\n📰 搜索行业趋势: {industry}\n")

        # 模拟结果
        result = {
            'year': 2026,
            'industry': industry,
            'growth_outlook': '8-10%',
            'key_trends': [
                'AI芯片需求旺盛',
                '云计算投资持续增加',
                '半导体产能有所改善',
            ],
            'source': 'IDC / Gartner 2026年报告',
            'date': '2026-01-15',
        }

        print(f"✅ 行业趋势摘要:")
        print(f"   行业: {result['industry']}")
        print(f"   增长预期: {result['growth_outlook']}")
        print(f"   来源: {result['source']}")
        print(f"\n   关键趋势:")
        for trend in result['key_trends']:
            print(f"   ├─ {trend}")

        return result

    # ============================================================================
    # 第三部分：综合搜索（最常用）
    # ============================================================================

    def search_comprehensive(self, ticker: str, company_name: str) -> Dict:
        """
        综合搜索：一次性拉取所有定性信息

        包括：财报、指引、分析师共识、行业新闻等

        Args:
            ticker: 股票代码
            company_name: 公司全名

        Returns:
            综合搜索结果集合
        """
        print(f"\n{'='*70}")
        print(f"【综合新闻搜索】{ticker} / {company_name}")
        print(f"{'='*70}\n")

        results = {
            'ticker': ticker,
            'company_name': company_name,
            'search_date': self.current_date.isoformat(),
            'earnings': self.search_latest_earnings(ticker),
            'guidance': self.search_management_guidance(ticker),
            'analyst_consensus': self.search_analyst_consensus(ticker, 2027),
            'industry_trends': self.search_industry_trends('Semiconductor'),
            'recent_news': self._get_recent_news_summary(ticker),
        }

        print(f"\n{'='*70}")
        print(f"✅ 综合搜索完成")
        print(f"   搜索日期: {results['search_date']}")
        print(f"{'='*70}\n")

        return results

    def _get_recent_news_summary(self, ticker: str) -> List[Dict]:
        """获取最近新闻摘要（模拟）"""
        return [
            {
                'date': '2026-06-01',
                'title': f'{ticker} 在AI芯片市场竞争加剧',
                'source': 'Reuters',
                'relevance': 'high',
            },
            {
                'date': '2026-05-28',
                'title': f'{ticker} 宣布新的AI计划',
                'source': 'TechCrunch',
                'relevance': 'high',
            },
            {
                'date': '2026-05-20',
                'title': f'{ticker} 中国市场增速放缓',
                'source': 'Bloomberg',
                'relevance': 'medium',
            },
        ]


# 便利函数
def search_stock_news(ticker: str, company_name: str) -> Dict:
    """快速搜索股票新闻"""
    scraper = NewsScraper()
    return scraper.search_comprehensive(ticker, company_name)


if __name__ == "__main__":
    # 测试
    print("\n" + "=" * 70)
    print("News Scraper v8.0 - 测试")
    print("=" * 70)

    scraper = NewsScraper()

    # 示例：搜索AAPL的新闻
    results = scraper.search_comprehensive("AAPL", "Apple Inc")

    print("\n【搜索总结】")
    print(f"财报: {'✅' if results['earnings'] else '❌'}")
    print(f"指引: {'✅' if results['guidance'] else '❌'}")
    print(f"共识: {'✅' if results['analyst_consensus'] else '❌'}")
    print(f"行业: {'✅' if results['industry_trends'] else '❌'}")
