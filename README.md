# Stock Valuation Pro v8.0

完整的股票基本面分析和估值系统框架

## 快速开始

### 1. 基本用法

```bash
# 在 Claude Code 中触发
@stock-valuation-pro-v8.0

分析AAPL的估值
```

### 2. 框架验证（本地测试）

```bash
cd scripts/

# 验证整个框架流程
python main.py AAPL

# 或指定完整的公司名
python main.py AAPL "Apple Inc"
```

## 文件结构

```
stock-valuation-pro-v8.0/
├── SKILL.md                          # Skill入口定义
├── config.json                       # 配置文件
├── README.md                         # 本文件
│
├── references/                       # 参考文档（待完成）
│   ├── framework-overview.md
│   └── step-executors/
│       └── step-*.md                 # 9个执行步骤指南
│
├── scripts/                          # 核心脚本
│   ├── main.py                       # 主程序入口（框架验证）
│   ├── calculator.py                 # 财务计算模块
│   ├── fetch-financial-data.py       # 数据拉取+缓存
│   ├── news_scraper.py               # 新闻搜索
│   ├── generate_valuation_chart.py   # 估值通道可视化（待完成）
│   └── validate_step_*.py            # 验证脚本（待完成）
│
├── cache/                            # 本地数据缓存
│   ├── income_statement_*.csv
│   ├── balance_sheet_*.csv
│   ├── cash_flow_*.csv
│   ├── stock_prices_*.csv
│   └── pe_history_*.csv
│
└── assets/                           # 输出资源（待完成）
    ├── valuation_chart.html
    └── report_template.md
```

## 核心功能

### ✅ 已完成

- [x] **数据拉取模块** - Financial Datasets API 集成
  - 智能缓存（首次拉取，后续复用）
  - 成本管控和报价机制
  - 完整的财务表数据（IS/BS/CF，20年历史K线）

- [x] **财务计算库** - 所有关键公式
  - PE计算（GAAP和Non-GAAP）
  - FCF严格定义计算
  - WACC推导（含Blume Beta调整）
  - EPS调整（摊销、SBC、一次性项目）
  - 股本预测（回购+稀释）
  - PE百分位分析（1σ/2σ）
  - 多模型目标价（PE、DCF）
  - Sanity Check验证

- [x] **新闻搜索模块** - 时效性管理
  - 按数据类型自动降级搜索
  - 时效性判断和相关性评估
  - 管理层指引、分析师共识、行业趋势集成

- [x] **主程序入口** - 框架演示
  - 完整的数据流展示
  - 18步工作流简化版本
  - 多模型目标价推导
  - 综合结果输出

### ⏳ 待完成

- [ ] **估值通道可视化** - Plotly交互式图表
  - 历史K线 + 估值上下轨
  - 1σ/2σ PE百分位
  - 当前股价标注
  - 支持拖拽、放大缩小

- [ ] **Executor执行指南** - 18步详细说明
  - 9个步骤文件（Step 0, 1-4, 5-5.5, 6-8, 9-12b-12.5, 13-16, 17-18）
  - 每步的死亡禁止规则
  - 完成检查清单

- [ ] **验证脚本** - 数据检查
  - 6个核心步骤的自动验证
  - 格式检查 + 逻辑检查 + Sanity Check

## 使用流程

### 完整分析流程（18步）

```
Step 0:   数据拉取（并行）
          ├─ 财务数据
          ├─ 分析师共识
          └─ 管理层指引 + 新闻

Step 1-4: 定性分析
          ├─ 公司定义
          ├─ 护城河评分
          └─ 优缺点分析

Step 5-8: 三表财务解读
          ├─ Income Statement → PE、毛利率
          ├─ Balance Sheet → 资产质量、杠杆
          ├─ Cash Flow → FCF质量
          └─ 三表交叉验证

Step 9-12b-12.5: 数据预测
          ├─ 营收预测（非线性）
          ├─ 盈利预测
          ├─ FCF预测
          ├─ 股本预测（回购+稀释）
          └─ WACC计算

Step 13-16: 估值模型 🔥重头戏
          ├─ 模型决策树
          ├─ PE模型
          ├─ FCF模型
          └─ 多模型对比

Step 17: 情景分析+结论 / Step 18: Pipeline验证
          ├─ 估值通道可视化
          ├─ 牛熊情景
          └─ 最终推荐
```

### 快速分析流程（简化版）

```
数据拉取 → PE/FCF计算 → 新闻搜索 → 目标价推导 → 结果输出
   ↓          ↓          ↓          ↓
  $0.20      5分钟       实时       5分钟
```

## 数据来源

| 数据 | 来源 | 成本 | 时效性 |
|------|------|------|--------|
| 财务报表 | Financial Datasets | $0.04 | 季度更新 |
| 分析师共识 | Financial Datasets | $0.04 | 每季度更新 |
| 股价历史 | Financial Datasets | $0.01 | 20年完整数据 |
| 管理层指引 | Web Search | 免费 | 财报电话会 |
| 行业新闻 | Web Search | 免费 | 实时 |

**首次分析成本**：约 $0.20/股票

**后续分析成本**：$0（本地缓存）

## 框架验证

### 运行验证

```bash
cd stock-valuation-pro-v8.0/scripts/

# 验证AAPL
python main.py AAPL

# 输出示例：
# ✅ 数据拉取完成 ($0.20)
# ✅ 财务计算完成
# ✅ 新闻搜索完成
# ✅ 目标价推导: $245.50 (+7% 上升空间)
# ✅ 建议: 中性
```

### 验证清单

- [x] 数据拉取流程正常
- [x] 财务计算函数可用
- [x] 新闻搜索集成完善
- [x] 多模型估值运作
- [x] 结果汇总输出
- [ ] 估值可视化（下一步）
- [ ] Executor指南（下一步）
- [ ] 完整验证脚本（下一步）

## 常见问题

**Q: 为什么第一次需要$0.20？**
A: 拉取20年K线数据、15年财报、分析师历史数据等建立基准。建立后全部缓存，后续零成本。

**Q: 预测准确吗？**
A: 基于历史趋势+管理层指引+分析师共识，准确度取决于行业稳定性和基本面变化。

**Q: 能离线用吗？**
A: 可以。数据一旦缓存，即使网络断开也能分析。

**Q: 怎么更新数据？**
A: 简单命令可以强制刷新：
```bash
python scripts/fetch-financial-data.py --refresh AAPL
```

## 下一步

1. 完成估值通道可视化（Plotly图表）
2. 补充9个executor执行指南
3. 添加验证脚本库
4. 全面测试和优化

## 联系方式

有任何问题或改进建议，请反馈。

---

**版本**: v8.0
**更新日期**: 2026-06-03
**状态**: 核心框架已就位，可用于验证
