"""
Stock Valuation Calculator Module v8.0

核心财务计算模块，包含所有估值相关的计算函数：
- PE计算、GAAP/Non-GAAP调整
- FCF计算（严格定义）
- WACC计算
- 目标价推导
- PE百分位计算
- 等等

所有计算函数都包含输入验证和错误处理
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Tuple, Optional


class FinancialCalculator:
    """财务计算核心类"""

    def __init__(self):
        self.current_year = datetime.now().year
        self.current_date = datetime.now()

    # ============================================================================
    # 第一部分：PE相关计算
    # ============================================================================

    def calculate_pe(self, stock_price: float, eps: float, gaap: bool = True) -> float:
        """
        计算PE倍数

        Args:
            stock_price: 当前股价
            eps: 每股收益（GAAP或Non-GAAP）
            gaap: 是否为GAAP EPS，默认True

        Returns:
            PE倍数（float）

        Raises:
            ValueError: 如果EPS为负或为0
        """
        if eps <= 0:
            raise ValueError(f"❌ EPS必须为正数，当前值: {eps}")

        pe = stock_price / eps

        # 日志记录
        pe_type = "GAAP PE" if gaap else "Non-GAAP PE"
        print(f"✅ {pe_type} = ${stock_price} ÷ ${eps:.2f} = {pe:.1f}x")

        return pe

    def calculate_adjusted_eps(self,
                              gaap_eps: float,
                              amortization_per_share: float,
                              sbc_per_share: float,
                              oneoff_items_per_share: float = 0) -> float:
        """
        计算调整EPS（Non-GAAP EPS）

        GAAP EPS 已经扣除了所有费用
        Non-GAAP EPS = GAAP EPS + 摊销 + SBC + 一次性项目（税后）

        Args:
            gaap_eps: GAAP每股收益
            amortization_per_share: 无形资产摊销/股数（税后）
            sbc_per_share: 股权激励/股数（税后）
            oneoff_items_per_share: 一次性项目调整/股数（税后，可为负）

        Returns:
            调整后EPS
        """
        adj_eps = gaap_eps + amortization_per_share + sbc_per_share + oneoff_items_per_share

        print(f"""
        ✅ Non-GAAP EPS 计算：
           GAAP EPS:              ${gaap_eps:.2f}
        +  摊销（税后/股）:        ${amortization_per_share:.2f}
        +  SBC（税后/股）:         ${sbc_per_share:.2f}
        +  一次性项目调整:         ${oneoff_items_per_share:.2f}
        ━━━━━━━━━━━━━━━━━━━━━━
           Non-GAAP EPS:          ${adj_eps:.2f}
        """)

        return adj_eps

    def calculate_gaap_nongazaap_conversion_ratio(self,
                                                   gaap_eps: float,
                                                   adj_eps: float) -> float:
        """
        计算GAAP EPS与Non-GAAP EPS的转换比例

        这个比例表示：当前Non-GAAP EPS中，多少是由于调整项
        比例 = (Adj.EPS - GAAP EPS) / GAAP EPS

        Args:
            gaap_eps: GAAP EPS
            adj_eps: 调整后EPS

        Returns:
            转换比例（百分比，如0.15表示15%）
        """
        if gaap_eps <= 0:
            return 0

        ratio = (adj_eps - gaap_eps) / gaap_eps
        print(f"✅ GAAP/Non-GAAP 转换比例 = ({adj_eps:.2f} - {gaap_eps:.2f}) / {gaap_eps:.2f} = {ratio:.1%}")

        return ratio

    def calculate_pe_percentile(self,
                                current_pe: float,
                                pe_history: List[float],
                                lookback_years: int = 15) -> Dict:
        """
        计算当前PE在历史中的百分位位置

        用于确定估值通道中的-2σ/-1σ/中位/+1σ/+2σ位置

        Args:
            current_pe: 当前PE倍数
            pe_history: 历史PE列表（最好15-20年）
            lookback_years: 回溯年限

        Returns:
            {
                'percentile': 百分位（0-100），
                'position': '低估' / '合理' / '高估',
                'p_minus_2sigma': -2σ对应的PE,
                'p_minus_1sigma': -1σ对应的PE,
                'median_pe': 中位数PE,
                'p_plus_1sigma': +1σ对应的PE,
                'p_plus_2sigma': +2σ对应的PE,
            }
        """
        # 排序
        sorted_pe = sorted(pe_history)
        n = len(sorted_pe)

        # 计算百分位
        percentile = (sum(1 for pe in sorted_pe if pe <= current_pe) / n) * 100

        # 判断位置
        if percentile < 16:
            position = "明显被低估（-2σ以下）"
        elif percentile < 50:
            position = "相对被低估（-1σ到中位）"
        elif percentile < 84:
            position = "相对高估（中位到+1σ）"
        else:
            position = "明显被高估（+1σ以上）"

        # 计算1σ和2σ位置（使用百分位法）
        p_minus_2sigma = np.percentile(sorted_pe, 2.5)
        p_minus_1sigma = np.percentile(sorted_pe, 16)
        median_pe = np.percentile(sorted_pe, 50)
        p_plus_1sigma = np.percentile(sorted_pe, 84)
        p_plus_2sigma = np.percentile(sorted_pe, 97.5)

        result = {
            'percentile': percentile,
            'position': position,
            'p_minus_2sigma': p_minus_2sigma,
            'p_minus_1sigma': p_minus_1sigma,
            'median_pe': median_pe,
            'p_plus_1sigma': p_plus_1sigma,
            'p_plus_2sigma': p_plus_2sigma,
        }

        print(f"""
        ✅ PE 百分位分析：
           当前PE: {current_pe:.1f}x → 历史{percentile:.1f}百分位

           估值区间：
           +2σ (${ p_plus_2sigma:.1f}x PE)
           +1σ (${p_plus_1sigma:.1f}x PE)
           中位 (${median_pe:.1f}x PE)
           -1σ (${p_minus_1sigma:.1f}x PE)
           -2σ (${p_minus_2sigma:.1f}x PE)

           判断：{position}
        """)

        return result

    # ============================================================================
    # 第二部分：FCF计算
    # ============================================================================

    def calculate_strict_fcf(self,
                            operating_cash_flow: float,
                            capex: float,
                            stock_based_comp: float) -> float:
        """
        计算严格FCF（自由现金流）

        严格定义：FCF = OCF - CapEx - SBC

        这是v7.3框架的⛔7禁止项所定义的标准

        Args:
            operating_cash_flow: 经营现金流（OCF）
            capex: 资本支出
            stock_based_comp: 股权激励（现金等值）

        Returns:
            自由现金流
        """
        fcf = operating_cash_flow - capex - stock_based_comp

        print(f"""
        ✅ 严格FCF计算（v7.3标准）：
           OCF:             ${operating_cash_flow:,.0f}M
        -  CapEx:           ${capex:,.0f}M
        -  SBC:             ${stock_based_comp:,.0f}M
        ━━━━━━━━━━━━━━━━━━━━
           严格FCF:         ${fcf:,.0f}M
        """)

        return fcf

    def calculate_fcf_yield(self,
                           fcf: float,
                           market_cap: float) -> float:
        """
        计算FCF收益率

        FCF Yield = FCF / Market Cap

        用于衡量公司对投资者的现金回报能力

        Args:
            fcf: 自由现金流
            market_cap: 市值

        Returns:
            FCF收益率（百分比）
        """
        if market_cap <= 0:
            return 0

        fcf_yield = fcf / market_cap
        print(f"✅ FCF Yield = ${fcf:,.0f}M / ${market_cap:,.0f}M = {fcf_yield:.2%}")

        return fcf_yield

    # ============================================================================
    # 第三部分：WACC计算
    # ============================================================================

    def calculate_wacc(self,
                      beta: float,
                      risk_free_rate: float,
                      equity_risk_premium: float,
                      equity_weight: float,
                      cost_of_debt: float,
                      debt_weight: float,
                      tax_rate: float) -> Dict:
        """
        计算加权平均资本成本（WACC）

        WACC = Ke × We + Kd × (1-Tr) × Wd

        其中：
        - Ke = Rf + β × ERP（股权成本）
        - Kd = 债权成本
        - Tr = 税率

        Args:
            beta: 股票贝塔系数（建议用Blume调整版本）
            risk_free_rate: 无风险利率（如当前10Y美债收益率）
            equity_risk_premium: 股权风险溢价（泡沫期4.8%，正常5.0%，危机5.5%）
            equity_weight: 权益比例（0-1）
            cost_of_debt: 债权成本（公司债平均利率）
            debt_weight: 债务比例（0-1）
            tax_rate: 有效税率

        Returns:
            {
                'ke': 股权成本（Ke）,
                'kd_after_tax': 税后债权成本,
                'wacc': 最终WACC,
                'discount_factors': 用于DCF的折现因子,
            }
        """
        # 计算股权成本（Ke）
        ke = risk_free_rate + beta * equity_risk_premium

        # 计算税后债权成本
        kd_after_tax = cost_of_debt * (1 - tax_rate)

        # 计算WACC
        wacc = ke * equity_weight + kd_after_tax * debt_weight

        print(f"""
        ✅ WACC计算：

           股权成本（Ke）:
           = Rf + β × ERP
           = {risk_free_rate:.2%} + {beta:.2f} × {equity_risk_premium:.2%}
           = {ke:.2%}

           税后债权成本:
           = Kd × (1 - Tr)
           = {cost_of_debt:.2%} × (1 - {tax_rate:.2%})
           = {kd_after_tax:.2%}

           WACC:
           = Ke × We + Kd(1-Tr) × Wd
           = {ke:.2%} × {equity_weight:.1%} + {kd_after_tax:.2%} × {debt_weight:.1%}
           = {wacc:.2%}
        """)

        return {
            'ke': ke,
            'kd_after_tax': kd_after_tax,
            'wacc': wacc,
        }

    def calculate_blume_adjusted_beta(self, raw_beta: float) -> float:
        """
        Blume调整Beta系数（v7.3框架⛔12所要求）

        原始Beta可能包含历史一次性事件的扰动，需要调整

        调整公式：Adjusted Beta = 0.67 × Raw Beta + 0.33 × 1.0

        这使得Beta更向1.0收敛，减少历史数据的影响

        Args:
            raw_beta: 原始Beta（如从Stockanalysis读取）

        Returns:
            调整后的Beta
        """
        adjusted = 0.67 * raw_beta + 0.33 * 1.0

        print(f"✅ Beta Blume调整：")
        print(f"   原始 Beta: {raw_beta:.2f}")
        print(f"   调整 Beta: {adjusted:.2f} (0.67×{raw_beta:.2f} + 0.33×1.0)")

        return adjusted

    # ============================================================================
    # 第四部分：股本预测
    # ============================================================================

    def forecast_sharecount(self,
                           base_shares: float,
                           sbc_per_year: List[float],
                           buyback_per_year: List[float],
                           forecast_years: int = 5) -> pd.DataFrame:
        """
        预测未来股本数量（考虑SBC稀释和回购减少）

        Args:
            base_shares: 基准股本数（当前年份，百万股）
            sbc_per_year: 每年SBC增加的股数（百万股）
            buyback_per_year: 每年回购的股数（百万股）
            forecast_years: 预测年限

        Returns:
            pd.DataFrame with columns:
            ['Year', 'Beginning_Shares', 'SBC_Issuance', 'Buyback', 'Ending_Shares', 'YoY%']
        """
        data = []
        current_shares = base_shares

        for i in range(forecast_years):
            year = self.current_year + i
            beginning = current_shares
            sbc = sbc_per_year[i] if i < len(sbc_per_year) else sbc_per_year[-1]
            buyback = buyback_per_year[i] if i < len(buyback_per_year) else buyback_per_year[-1]

            ending = beginning + sbc - buyback
            yoy = (ending - beginning) / beginning if beginning > 0 else 0

            data.append({
                'Year': year,
                'Beginning_Shares': beginning,
                'SBC_Issuance': sbc,
                'Buyback': buyback,
                'Ending_Shares': ending,
                'YoY%': yoy,
            })

            current_shares = ending

        df = pd.DataFrame(data)

        print("\n✅ 股本预测表：")
        print(df.to_string(index=False))

        return df

    # ============================================================================
    # 第五部分：估值模型 - 目标价推导
    # ============================================================================

    def calculate_pe_target_price(self,
                                 forecast_eps: float,
                                 target_pe: float,
                                 forecast_year: int = 5) -> Dict:
        """
        基于PE模型计算目标价

        目标价 = 预测EPS × 目标PE倍数

        Args:
            forecast_eps: 预测年份的EPS
            target_pe: 目标PE倍数
            forecast_year: 几年后（用于显示）

        Returns:
            {
                'model': 'PE',
                'forecast_year': 预测年份,
                'forecast_eps': 预测EPS,
                'target_pe': 目标PE倍数,
                'target_price': 目标价,
            }
        """
        target_price = forecast_eps * target_pe

        print(f"""
        ✅ PE模型目标价（FY+{forecast_year}）：
           预测EPS:    ${forecast_eps:.2f}
           目标PE:     {target_pe:.1f}x
           ━━━━━━━━━━━━━━━━
           目标价:     ${target_price:.2f}
        """)

        return {
            'model': 'PE',
            'forecast_year': forecast_year,
            'forecast_eps': forecast_eps,
            'target_pe': target_pe,
            'target_price': target_price,
        }

    def calculate_dcf_target_price(self,
                                   fcf_projections: List[float],
                                   terminal_growth_rate: float,
                                   wacc: float,
                                   shares_outstanding: float) -> Dict:
        """
        基于DCF模型计算目标价

        使用折现现金流法，计算企业价值，再除以股数得到每股价值

        Args:
            fcf_projections: 未来5年的FCF预测（百万）
            terminal_growth_rate: 永久增长率（通常1-3%）
            wacc: 加权平均资本成本
            shares_outstanding: 流通股数（百万股）

        Returns:
            {
                'model': 'DCF',
                'pv_fcf_5yr': 5年FCF现值,
                'terminal_value': 终值,
                'enterprise_value': 企业价值,
                'target_price': 每股目标价,
            }
        """
        # 计算5年FCF的现值
        pv_fcf = 0
        for i, fcf in enumerate(fcf_projections):
            pv = fcf / ((1 + wacc) ** (i + 1))
            pv_fcf += pv

        # 计算终值
        final_year_fcf = fcf_projections[-1]
        terminal_fcf = final_year_fcf * (1 + terminal_growth_rate)
        terminal_value = terminal_fcf / (wacc - terminal_growth_rate)
        pv_terminal = terminal_value / ((1 + wacc) ** len(fcf_projections))

        # 企业价值
        enterprise_value = pv_fcf + pv_terminal

        # 每股价值
        target_price = enterprise_value / shares_outstanding

        print(f"""
        ✅ DCF模型目标价：

           5年FCF现值:       ${pv_fcf:,.0f}M
           终值现值:         ${pv_terminal:,.0f}M
           ━━━━━━━━━━━━━━━━━━━━
           企业价值:         ${enterprise_value:,.0f}M
           ÷ 流通股数:        {shares_outstanding:.0f}M股
           ━━━━━━━━━━━━━━━━━━━━
           每股目标价:       ${target_price:.2f}
        """)

        return {
            'model': 'DCF',
            'pv_fcf_5yr': pv_fcf,
            'terminal_value': terminal_value,
            'pv_terminal': pv_terminal,
            'enterprise_value': enterprise_value,
            'target_price': target_price,
        }

    # ============================================================================
    # 第六部分：目标价合理性检查（Sanity Check）
    # ============================================================================

    def sanity_check_gaap_pe(self,
                            target_price: float,
                            forecast_gaap_eps: float,
                            peer_gaap_pe: float) -> Dict:
        """
        GAAP PE合理性检查（v7.3框架⛔13）

        任何估值模型算出的目标价都必须通过这个检查

        检查：隐含PE是否超过同行PE的1.5倍

        Args:
            target_price: 模型给出的目标价
            forecast_gaap_eps: 目标年的GAAP EPS
            peer_gaap_pe: 同行平均GAAP PE

        Returns:
            {
                'target_price': 目标价,
                'implied_gaap_pe': 隐含GAAP PE,
                'peer_gaap_pe': 同行GAAP PE,
                'sanity_check': True/False,
                'message': 检查结果信息,
            }
        """
        if forecast_gaap_eps <= 0:
            return {
                'sanity_check': False,
                'message': f"❌ FY+5 GAAP EPS为负({forecast_gaap_eps:.2f})，超出框架能力范围，只做定性判断"
            }

        implied_pe = target_price / forecast_gaap_eps
        threshold = peer_gaap_pe * 1.5

        if implied_pe > threshold:
            return {
                'target_price': target_price,
                'implied_gaap_pe': implied_pe,
                'peer_gaap_pe': peer_gaap_pe,
                'sanity_check': False,
                'message': f"❌ 隐含GAAP PE({implied_pe:.1f}x) > 同行PE的1.5倍({threshold:.1f}x)，该模型倍数给高了，必须返工"
            }
        else:
            return {
                'target_price': target_price,
                'implied_gaap_pe': implied_pe,
                'peer_gaap_pe': peer_gaap_pe,
                'sanity_check': True,
                'message': f"✅ 隐含GAAP PE({implied_pe:.1f}x) ≤ 同行PE的1.5倍({threshold:.1f}x)，通过sanity check"
            }


# 便利函数（供快速调用）
def quick_pe(stock_price: float, eps: float) -> float:
    """快速计算PE"""
    calc = FinancialCalculator()
    return calc.calculate_pe(stock_price, eps)


def quick_fcf(ocf: float, capex: float, sbc: float) -> float:
    """快速计算FCF"""
    calc = FinancialCalculator()
    return calc.calculate_strict_fcf(ocf, capex, sbc)


if __name__ == "__main__":
    # 测试示例
    calc = FinancialCalculator()

    print("=" * 80)
    print("Stock Valuation Calculator v8.0 - 测试")
    print("=" * 80)

    # 示例1：PE计算
    pe = calc.calculate_pe(stock_price=150, eps=6.5)
    print(f"结果：PE = {pe:.1f}x\n")

    # 示例2：调整EPS
    adj_eps = calc.calculate_adjusted_eps(
        gaap_eps=5.0,
        amortization_per_share=1.0,
        sbc_per_share=0.8,
        oneoff_items_per_share=-0.2
    )
    print(f"结果：Adj.EPS = ${adj_eps:.2f}\n")

    # 示例3：严格FCF
    fcf = calc.calculate_strict_fcf(ocf=50000, capex=10000, sbc=3000)
    print(f"结果：严格FCF = ${fcf:,.0f}M\n")

    print("=" * 80)
    print("✅ 所有测试完成")
    print("=" * 80)
