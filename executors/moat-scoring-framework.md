# Moat Scoring Framework v10.0
# 5 Dimensions x 20 Points = Total /100
# Cross-reference: step-3-micro-skill-B.md

---

## 评分架构

### 总分 = 5维度 x 20分 = /100

| 总分区间 | 护城河等级 | 估值含义 |
|:---:|:---|:---|
| 80-100 | ELITE MOAT | 支撑 PE 溢价 30%+ vs 行业中位 |
| 60-79 | STRONG MOAT | 支撑 PE 溢价 10-30% |
| 40-59 | MODERATE MOAT | 估值中性，跟随行业 |
| 20-39 | WEAK MOAT | PE 折价 10-20% |
| 0-19 | NO MOAT | PE 折价 20%+ 或 DCF only |

---

## 单维度评分方法（/20）

### 分3步执行：

**Step 1: 确定基础档位（4档）**

| 档位 | 分数区间 | 核心判据 |
|:---|:---:|:---|
| NO MOAT | 0-5 | 无壁垒，自由进入，商品化竞争 |
| MODERATE | 6-12 | 有摩擦但可跨越（资本/时间/学习曲线），不需根本重构 |
| STRONG | 13-17 | 显著壁垒，竞争对手需3年+或>$1B投入才能复制 |
| ELITE | 18-20 | 近乎不可逾越，全球仅1-3家具备，10年内无法被复制 |

**Step 2: 档位内精确定位（与锚定公司对比）**

在确定档位后，对比该维度的锚定公司（见下方各维度表），确定基准分。

**Step 3: 修正因子调整（±1~2分，不得跨档）**

| 修正因子 | +1分 | +2分 | -1分 | -2分 |
|:---|:---|:---|:---|:---|
| **趋势 (3yr)** | 核心指标改善 100-300bps | 改善 >300bps | 恶化 100-300bps | 恶化 >300bps |
| **证据强度** | 有直接量化数据（留存率/ASP/迁移成本） | 多维度交叉验证 | 仅间接推断 | 无可量化证据 |
| **持久性** | 壁垒自我强化（飞轮） | 壁垒随时间指数增长 | 壁垒可被资本追赶 | 壁垒正在被侵蚀 |

修正后分数不得超出档位上下界（如 MODERATE 档不超过12）。如修正后应超出 → 说明初始档位选错，应重新归档。

---

## DIMENSION 1: SWITCHING COST (转换成本)

### 核心问题：客户从你切换到竞品，需要付出多大代价？

### 评分锚定表

| 分数 | 标准定义 | 锚定公司 | 关键指标 |
|:---:|:---|:---|:---|
| **20** | 迁移=企业重建，失败率>50%，迁移周期>3年 | SAP (ERP), Epic (EMR) | NRR >130%, 迁移成本>年费5x |
| **18** | 迁移需12-24个月+千万级投入，需整个组织配合 | Oracle DB, Palantir | 客户留存>95%, 合同>5年 |
| **16** | 多系统深度集成，迁移可行但需6-12个月+显著数据迁移 | MSFT (Office 365+Azure), Workday | NRR 110-125%, 集成API>100个 |
| **14** | 生态锁定（数据+习惯+跨设备+购买历史），迁移损失明显 | **AAPL** (iCloud+Apps+Devices+Watch) | 设备粘性>90%, 更换周期>3年 |
| **12** | SaaS合同1-3年锁定+数据格式壁垒，到期可切换 | Salesforce, Adobe CC, Snowflake | 年合同, 数据导出受限 |
| **10** | 学习曲线+习惯+部分数据迁移，6-12个月可完成 | Slack, Figma, Notion | 用户习惯锁定，技术门槛低 |
| **8** | 轻度数据/配置迁移，30天内可完成 | Spotify, Netflix | 播放列表/推荐算法重建 |
| **5** | 品牌偏好/习惯惯性，无实质性障碍 | Nike, Starbucks | 无合同，可即时切换 |
| **2** | 极低切换成本，比价购买为主 | 航空公司（经济舱）, 加油站 | 价格敏感型，无忠诚度 |
| **0** | 零切换成本，纯商品化 | 原油, 通用螺丝, 白糖 | 无品牌区分 |

### 评判所需数据
- Net Revenue Retention (NRR)
- 客户流失率 / 留存率
- 平均合同期限
- 迁移案例（是否有公开的迁移失败/成功案例）
- 跨产品集成深度

---

## DIMENSION 2: NETWORK EFFECT (网络效应)

### 核心问题：新增一个用户是否让现有用户体验变好？

### 评分锚定表

| 分数 | 标准定义 | 锚定公司 | 关键指标 |
|:---:|:---|:---|:---|
| **20** | 双边直接网络效应+赢家通吃+指数增长 | Visa/Mastercard (支付网络) | 覆盖率>90%国家, 商户/持卡人双边 |
| **18** | 强双边平台，流动性优势不可被新进者复制 | Google Search (广告), 微信 | 市占>80%, DAU/MAU >70% |
| **16** | 多边平台+开发者生态形成飞轮 | AWS Marketplace, iOS App Store | 开发者>1M, GMV高速增长 |
| **14** | 显著社交/内容网络效应，但有地域/品类限制 | Meta (社交图谱), Uber (密度) | DAU >1B，但区域竞争存在 |
| **12** | 数据网络效应（用户越多算法越好）+ 内容贡献 | YouTube, TikTok, Spotify | UGC内容量指数增长 |
| **10** | 间接网络效应（开发者生态/合作伙伴网络） | **AAPL** (开发者+配件生态) | 36M开发者，但非直接用户间效应 |
| **8** | 弱间接效应，主要靠内容/数据积累而非用户互联 | Netflix (内容推荐), Tesla (FSD数据) | 数据量优势，非社交 |
| **5** | 有参考效应（口碑/评价）但不形成锁定 | Amazon Reviews, Yelp | 评价有用但可跨平台 |
| **2** | 线性价值增长，用户间无互动 | 传统软件 (Photoshop standalone) | 用户独立使用 |
| **0** | 用户完全独立，零网络效应 | 矿业, 制造业零件 | 客户间无关联 |

### 评判所需数据
- DAU/MAU 比率
- 平台参与者数量（双边各多少）
- 用户增长是否加速（非线性）
- 是否存在"冷启动问题"（新竞品难以启动）
- 数据飞轮是否可验证

---

## DIMENSION 3: COST ADVANTAGE (成本优势)

### 核心问题：你能以多低的成本提供相同（或更优）的产品/服务？

### 评分锚定表

| 分数 | 标准定义 | 锚定公司 | 关键指标 |
|:---:|:---|:---|:---|
| **20** | 专有资源/地理垄断，成本不可被任何竞争者复制 | Saudi Aramco (油田), De Beers (钻石) | 单位成本<行业P10 |
| **18** | 专有技术/工艺+规模双重壁垒，GM>同行30pp+ | TSMC (先进制程), ASML (光刻独家) | GM 55%+, 技术领先3年+ |
| **16** | 垂直整合+超大规模产生不可比拟的单位经济 | Amazon (物流), Costco (采购) | 单位物流成本<同行50% |
| **14** | 自研核心组件取代外部供应商，成本显著降低 | **AAPL** (Apple Silicon vs Intel), Tesla (电池) | 芯片成本降30%+, GM提升500bps |
| **12** | 显著规模优势，量产摊薄固定成本 | Toyota, Samsung (面板/内存) | 产能利用率>90%, 规模>2x第二名 |
| **10** | 流程优化/精益制造带来成本优势，但可被模仿 | 丰田精益生产, Dell直销模式 | OM vs 行业中位 +500bps |
| **8** | 有采购谈判权力（体量大），但非独家 | 沃尔玛 (采购规模), Home Depot | GM +200-500bps vs 中小竞品 |
| **5** | 轻度规模优势，新进者2-3年可追平 | 区域性连锁 vs 个体户 | 成本优势<10% |
| **2** | 成本与同行持平，无结构性差异 | 航空公司（非低成本） | 相似CASK结构 |
| **0** | 成本劣势或商品化无差异 | 亏损的小型矿企 | GM为负或低于行业P25 |

### 评判所需数据
- Gross Margin vs 直接竞争对手（需3年趋势）
- 自研 vs 外购的成本节省量化
- 产能利用率
- 单位经济（unit economics）
- 是否有专有资源/专利工艺

---

## DIMENSION 4: INTANGIBLE ASSETS (无形资产)

### 核心问题：品牌/专利/牌照是否创造可验证的定价权？

### 评分锚定表

| 分数 | 标准定义 | 锚定公司 | 关键指标 |
|:---:|:---|:---|:---|
| **20** | 法规垄断/牌照壁垒+品牌定价权不受经济周期影响 | Moody's/S&P (评级牌照), 茅台 | 无替代品, 提价无弹性 |
| **18** | 品牌溢价>3x同品类+专利形成独家产品线 | Hermes, LVMH, Novo Nordisk (GLP-1) | ASP >3x竞品, 等候名单 |
| **16** | 品牌溢价2-3x+强IP组合（专利墙或生态锁定） | **AAPL** (ASP $900 vs $300 Android, 3x) | 品牌忠诚>90%, 溢价稳定10年 |
| **14** | 品牌溢价1.5-2x+关键专利保护核心产品 | Qualcomm (标准必要专利), Disney | 授权收入>$5B或ASP溢价50%+ |
| **12** | 明确品牌偏好+部分定价权，但折扣促销仍频繁 | Nike, Starbucks, Adobe | 溢价20-50%, 但需靠创新维持 |
| **10** | 品牌有辨识度但溢价<20%，或专利组合非核心 | Intel, Samsung Galaxy | 品牌选择度高但价格敏感 |
| **8** | 有品牌认知但无显著定价权 | HP, Dell, Lenovo | 同质化高，促销驱动 |
| **5** | 品牌认知有限，主要靠渠道/价格竞争 | 区域品牌, 白牌OEM | 消费者比价为主 |
| **2** | 品牌为负资产或无IP保护 | 丑闻品牌, 被仿制的产品 | 品牌溢价为负 |
| **0** | 纯商品化，无品牌区分 | 大宗原材料 | 按重量/体积定价 |

### 评判所需数据
- ASP vs 直接竞品的比值（定价权量化）
- 品牌忠诚度/复购率
- 专利数量、专利到期时间表、授权收入
- 牌照/监管壁垒
- 提价能力（过去5年提价历史 vs 销量变化）

---

## DIMENSION 5: SCALE ECONOMY (规模经济)

### 核心问题：规模是否转化为不断改善的单位经济？

### 评分锚定表

| 分数 | 标准定义 | 锚定公司 | 关键指标 |
|:---:|:---|:---|:---|
| **20** | GM>80%+边际成本趋零+规模每翻倍利润率提升 | Visa/MA (支付), MSFT (Windows) | GM>80%, 增量收入90%+利润 |
| **18** | GM 70-80%+高运营杠杆+R&D摊薄优势明显 | Google (搜索), Adobe (SaaS) | GM 75%+, OM>35%, OM 3yr +300bps |
| **16** | GM 60-70%+固定成本摊薄效应强劲+ROIC>30% | MSFT (云+SaaS混合), AVGO | GM 65%+, ROIC>30% |
| **14** | GM 50-60%+持续改善+研发效率优于同行 | Qualcomm, MRVL (趋势) | GM 55%+, R&D/Rev declining |
| **12** | GM 45-50%+明确的规模杠杆趋势（3yr improving） | **AAPL** (46.9%, +510bps 5yr) | GM trending up, ROIC>40% |
| **10** | GM 40-45%+运营杠杆存在但上限可见 | Intel (legacy), Samsung Semi | GM平稳, 周期性波动 |
| **8** | GM 30-40%+规模经济有限，竞品规模接近 | 汽车制造（丰田/通用） | 行业集中度低 |
| **5** | GM 20-30%+规模优势不明显 | 零售（Target, Walmart） | 薄利多销模式 |
| **2** | GM<20%+规模不经济（管理复杂度抵消） | 餐饮连锁扩张期, 建筑 | 规模越大管理越难 |
| **0** | GM为负或规模无经济效应 | 烧钱期创业公司 | 越卖越亏 |

### 评判所需数据
- Gross Margin 绝对值 + 3yr/5yr 趋势
- Operating Margin 趋势（运营杠杆）
- ROIC / ROCE 趋势
- R&D as % of Revenue 趋势（是否摊薄）
- Revenue per Employee 趋势
- 增量收入的边际利润率（incremental margin）

---

## 综合评分输出格式

### Step 3 输出表（新版 /20制）

| Moat Dimension | Score (/20) | 档位 | Key Metric | Why NOT Higher | Why NOT Lower | 3-Yr Trend | 锚定对标 |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **Switching Cost** | /20 | [档位] | [metric: value] | [specific cap] | [specific floor] | Trend | vs [Anchor Co] |
| **Network Effect** | /20 | [档位] | [metric: value] | [specific cap] | [specific floor] | Trend | vs [Anchor Co] |
| **Cost Advantage** | /20 | [档位] | [metric: value] | [specific cap] | [specific floor] | Trend | vs [Anchor Co] |
| **Intangible Assets** | /20 | [档位] | [metric: value] | [specific cap] | [specific floor] | Trend | vs [Anchor Co] |
| **Scale Economy** | /20 | [档位] | [metric: value] | [specific cap] | [specific floor] | Trend | vs [Anchor Co] |
| **TOTAL** | **/100** | **[等级]** | — | — | — | **Overall** | — |

### 等级判定规则
- 80-100 → ELITE MOAT
- 60-79 → STRONG MOAT
- 40-59 → MODERATE MOAT
- 20-39 → WEAK MOAT
- 0-19 → NO MOAT

---

## Benchmark 文件格式 (moat_benchmark.json)

v10.0更新后，benchmark文件格式变更为：

```json
{
  "AAPL": {
    "date": "2026-06-08",
    "company": "Apple Inc.",
    "type": "Hardware/Device",
    "switching_cost": {"score": 14, "anchor": "iCloud+Apps+Devices生态锁定, 设备更换周期4yr"},
    "network_effect": {"score": 10, "anchor": "36M开发者间接效应, 非直接用户互联"},
    "cost_advantage": {"score": 14, "anchor": "Apple Silicon自研+200M台规模, GM 46.9% vs Android OEM 20%"},
    "intangible_assets": {"score": 16, "anchor": "ASP 3x溢价($900 vs $300), 忠诚度>90%"},
    "scale_economy": {"score": 12, "anchor": "GM 46.9% +510bps 5yr, ROIC 52%, R&D仅8.3%"},
    "total": 66
  }
}
```

---

## AAPL 重新评分示例（/20制）

| Dimension | Score | 档位 | 推导逻辑 |
|:---|:---:|:---|:---|
| Switching Cost | **14** | STRONG | 生态锁定(iCloud+Apps+Watch+购买历史)=迁移损失明显; 但非企业级不可逆(Android Migration exists); 趋势+1(Services粘性增强) → 13+1=14 |
| Network Effect | **10** | MODERATE | 开发者生态36M=间接网络效应; 但非双边直接效应(用户间不互联); iMessage仅美国; 趋势0(稳定) → 10 |
| Cost Advantage | **14** | STRONG | Apple Silicon替代Intel降成本30%+; GM 46.9% vs Android 20% (26.9pp差距); 但非独家资源(TSMC代工同样服务竞品); 趋势+1(GM 5yr +510bps) → 13+1=14 |
| Intangible Assets | **16** | STRONG | ASP $900 vs Android $300 = 3x溢价; 品牌忠诚>90%; 但监管风险(DMA/App Store); 趋势0(品牌稳定,监管-1抵消) → 16 |
| Scale Economy | **12** | MODERATE | GM 46.9%(<50%阈值)落入MODERATE上沿; ROIC 52%极强; 但hardware-heavy mix caps GM; 趋势+1(5yr连续改善) → 11+1=12 |
| **TOTAL** | **66/100** | **STRONG MOAT** | — |

旧制: 7/10 → 新制: 66/100 (STRONG MOAT)

---

*Version: v10.0 | Replaces: 0/1/2 三级制*
*Core improvement: 20-point granularity per dimension, anchor-company calibration, reproducible scoring*
