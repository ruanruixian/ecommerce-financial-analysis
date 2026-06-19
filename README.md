# 电商财务数据分析系统

用 Python（Pandas + Matplotlib）对电商平台的财务数据进行多维度分析，
覆盖 12 个月 × 5 个品类的营收、成本、利润数据，
输出 6 张可视化图表和完整 Markdown 分析报告。

## 项目结构

```
project1_ecommerce/
├── README.md
├── analysis.py                   # 主分析脚本
├── data/
│   ├── generate_data.py          # CSV 数据生成
│   ├── ecommerce_finance.csv     # 原始数据（60 行）
│   └── data_dict.md              # 数据字典
└── output/
    ├── charts/                   # 6 张 PNG 图表
    └── analysis_report.md        # Markdown 报告
```

## 快速开始

```bash
# 1. 生成数据
python data/generate_data.py

# 2. 运行分析
python analysis.py
```

## 技术栈

- **Python 3** + **Pandas**（groupby / pivot_table / rolling / merge）
- **Matplotlib**（subplots / 双Y轴 / 热力图 / 中文适配）
- **NumPy**（数据生成噪声）

## 分析维度

| 维度 | 内容 | Pandas 操作 |
|------|------|-------------|
| 时间分析 | 月度营收趋势、环比增长、Q4 集中度 | groupby, rolling |
| 品类分析 | 营收占比、毛利率对比、利润贡献度 | pivot_table, merge |
| KPI 指标 | 毛利率、净利率、费用率、退货率 | 财务公式推导 |

## 关键发现

- **Q4 营收集中度 ~40%**：10-12 月贡献全年最多营收，但营销费用同步暴涨
- **美妆最赚钱**：毛利率 ~62%，用 ~18% 的营收贡献了 ~31% 的利润
- **服装高退货率 ~17%**：逆向物流成本约吃掉品类利润的 12%
- **电子产品利润薄但稳定**：毛利率 ~18%，退货率仅 ~3%
- **食品费用吞噬**：毛利率 ~28% 但净利率仅 ~6%，冷链和临期是利润黑洞

## 依赖

```bash
pip install pandas matplotlib numpy
```
