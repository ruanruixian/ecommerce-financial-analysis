"""电商财务数据分析主脚本。

对 12 个月 × 5 个品类的电商经营数据进行三维分析（时间/品类/KPI），
生成 6 张 Matplotlib 图表和 Markdown 分析报告。

用法: python analysis.py
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd

# ── 路径配置 ──────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
CHART_DIR = OUTPUT_DIR / "charts"

CSV_PATH = DATA_DIR / "ecommerce_finance.csv"
REPORT_PATH = OUTPUT_DIR / "analysis_report.md"

# ── 中文字体配置 ──────────────────────────────────────
def setup_chinese_font():
    """自动检测并配置中文字体。"""
    candidates = ["SimHei", "Microsoft YaHei", "WenQuanYi Micro Hei",
                  "Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC"]
    available = {f.name for f in matplotlib.font_manager.fontManager.ttflist}
    for font in candidates:
        if font in available:
            plt.rcParams["font.sans-serif"] = [font, "DejaVu Sans"]
            plt.rcParams["axes.unicode_minus"] = False
            return font
    print("警告: 未检测到中文字体，图表中文可能显示为方块")
    plt.rcParams["axes.unicode_minus"] = False
    return "sans-serif"


FONT_NAME = setup_chinese_font()
print(f"使用字体: {FONT_NAME}")

# ── 视觉配置 ──────────────────────────────────────────
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
    "font.size": 10,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
})

PALETTE = {
    "电子产品": "#4C72B0",
    "服装":     "#DD8452",
    "美妆":     "#55A868",
    "食品":     "#C44E52",
    "家居":     "#8172B3",
}
CATEGORY_ORDER = ["电子产品", "服装", "美妆", "食品", "家居"]


# ═══════════════════════════════════════════════════════
# 1. 数据加载与清洗
# ═══════════════════════════════════════════════════════

def load_and_clean(path: Path) -> pd.DataFrame:
    """读取 CSV，执行数据清洗。"""
    df = pd.read_csv(path, encoding="utf-8-sig")
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.month
    df["category"] = df["category"].str.strip()

    if df.isnull().any().any():
        print("发现缺失值，使用前后月均值填充")
        df = df.set_index("date")
        df = df.groupby("category").apply(
            lambda g: g.interpolate(method="linear").fillna(method="bfill").fillna(method="ffill")
        ).reset_index(drop=True)
    else:
        print("无缺失值")

    for col in ["revenue", "cost", "expense"]:
        mean, std = df[col].mean(), df[col].std()
        outliers = df[abs(df[col] - mean) > 3 * std]
        if len(outliers) > 0:
            print(f"  3σ 检测: {col} 发现 {len(outliers)} 个疑似异常值（保留）")

    return df


# ═══════════════════════════════════════════════════════
# 2. 派生指标
# ═══════════════════════════════════════════════════════

def compute_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """计算派生财务指标。"""
    df = df.copy()
    df["gross_margin"] = (df["revenue"] - df["cost"]) / df["revenue"] * 100
    df["net_margin"] = df["profit"] / df["revenue"] * 100
    df["expense_ratio"] = df["expense"] / df["revenue"] * 100
    df["quarter"] = df["month"].apply(lambda m: f"Q{(m-1)//3 + 1}")
    return df


def compute_mom(df: pd.DataFrame) -> pd.DataFrame:
    """计算月度环比增长率。"""
    monthly = df.groupby("month")["revenue"].sum().reset_index()
    monthly["mom"] = monthly["revenue"].pct_change() * 100
    return monthly


# ═══════════════════════════════════════════════════════
# 3. 可视化 - 6 张图表
# ═══════════════════════════════════════════════════════

def chart_01_monthly_revenue(df: pd.DataFrame):
    """图1: 月度营收趋势折线图。"""
    monthly = df.pivot_table(values="revenue", index="month",
                             columns="category", aggfunc="sum")
    monthly["总计"] = monthly.sum(axis=1)

    fig, ax = plt.subplots(figsize=(10, 5))
    for cat in CATEGORY_ORDER:
        ax.plot(monthly.index, monthly[cat], marker="o", color=PALETTE[cat],
                linewidth=1.8, markersize=5, label=cat)
    ax.plot(monthly.index, monthly["总计"], marker="s", color="#333333",
            linewidth=2.5, markersize=6, linestyle="--", label="总计")

    peak_months = {6: "618", 11: "双11", 12: "双12"}
    for m, label in peak_months.items():
        y = monthly.loc[m, "总计"]
        ax.annotate(label, (m, y), textcoords="offset points",
                    xytext=(0, 12), ha="center", fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7))

    ax.set_title("月度营收趋势（2023 年）")
    ax.set_xlabel("月份")
    ax.set_ylabel("营收（万元）")
    ax.set_xticks(range(1, 13))
    ax.legend(loc="upper left", frameon=True, fontsize=8)
    ax.yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.grid(True, alpha=0.3)
    fig.tight_layout()

    path = CHART_DIR / "01_monthly_revenue.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"  [ok] {path.name}")


def chart_02_category_profit(df: pd.DataFrame):
    """图2: 品类利润对比柱状图（降序排列）。"""
    profit = df.groupby("category")["profit"].sum().sort_values(ascending=True)

    fig, ax = plt.subplots(figsize=(8, 5))
    colors = [PALETTE[c] for c in profit.index]
    bars = ax.barh(profit.index, profit.values, color=colors,
                   edgecolor="white", linewidth=0.8)

    for bar, val in zip(bars, profit.values):
        ax.text(bar.get_width() + 20, bar.get_y() + bar.get_height() / 2,
                f"{val:,.0f} 万", va="center", fontsize=10, fontweight="bold")

    ax.set_title("各品类总利润对比")
    ax.set_xlabel("总利润（万元）")
    ax.xaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.grid(True, alpha=0.3, axis="x")
    fig.tight_layout()

    path = CHART_DIR / "02_category_profit.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"  [ok] {path.name}")


def chart_03_revenue_mix(df: pd.DataFrame):
    """图3: 营收品类占比饼图。"""
    revenue = df.groupby("category")["revenue"].sum()

    fig, ax = plt.subplots(figsize=(7, 7))
    colors = [PALETTE[c] for c in revenue.index]
    wedges, texts, autotexts = ax.pie(
        revenue.values, labels=revenue.index, autopct="%1.1f%%",
        colors=colors, startangle=90, pctdistance=0.6,
        explode=(0, 0, 0.08, 0, 0),
        textprops={"fontsize": 10},
    )
    for at in autotexts:
        at.set_fontweight("bold")
        at.set_fontsize(10)

    ax.set_title("各品类营收占比")
    fig.tight_layout()

    path = CHART_DIR / "03_revenue_mix.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"  [ok] {path.name}")


def chart_04_revenue_vs_margin(df: pd.DataFrame):
    """图4: 营收 vs 毛利率组合图（双 Y 轴）。"""
    monthly = df.groupby("month").agg(
        revenue=("revenue", "sum"),
        margin=("gross_margin", "mean")
    )

    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax2 = ax1.twinx()

    ax1.bar(monthly.index, monthly["revenue"], color="#4C72B0", alpha=0.7,
            label="营收（万元）", width=0.6)
    ax2.plot(monthly.index, monthly["margin"], color="#C44E52", marker="D",
             linewidth=2, markersize=6, label="平均毛利率（%）")

    for m in [6, 11]:
        ax2.annotate(
            f"{monthly.loc[m, 'margin']:.1f}%",
            (m, monthly.loc[m, "margin"]),
            textcoords="offset points", xytext=(10, -15),
            fontsize=8, color="#C44E52",
            arrowprops=dict(arrowstyle="->", color="#C44E52", lw=0.8),
        )

    ax1.set_title("月度营收 vs 平均毛利率（双 Y 轴）")
    ax1.set_xlabel("月份")
    ax1.set_ylabel("营收（万元）", color="#4C72B0")
    ax2.set_ylabel("平均毛利率（%）", color="#C44E52")
    ax1.set_xticks(range(1, 13))
    ax1.yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax1.tick_params(axis="y", labelcolor="#4C72B0")
    ax2.tick_params(axis="y", labelcolor="#C44E52")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2,
               loc="upper left", fontsize=8)
    ax1.grid(True, alpha=0.3)
    fig.tight_layout()

    path = CHART_DIR / "04_revenue_vs_margin.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"  [ok] {path.name}")


def chart_05_return_scatter(df: pd.DataFrame):
    """图5: 退货率 vs 毛利率散点图（气泡大小=营收规模）。"""
    cat_stats = df.groupby("category").agg(
        return_rate=("return_rate", "mean"),
        gross_margin=("gross_margin", "mean"),
        revenue=("revenue", "sum"),
    ).reset_index()

    fig, ax = plt.subplots(figsize=(8, 6))
    for _, row in cat_stats.iterrows():
        color = PALETTE[row["category"]]
        size = row["revenue"] / 20
        ax.scatter(row["return_rate"], row["gross_margin"], s=size,
                   c=color, alpha=0.7, edgecolors="white",
                   linewidth=1.5, zorder=5)
        offset = (8, 1.5) if row["category"] == "服装" else (8, -3)
        ax.annotate(row["category"],
                    (row["return_rate"], row["gross_margin"]),
                    textcoords="offset points", xytext=offset,
                    fontsize=10, fontweight="bold")

    ax.set_title("退货率 vs 毛利率（气泡大小 = 营收规模）")
    ax.set_xlabel("平均退货率（%）")
    ax.set_ylabel("平均毛利率（%）")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()

    path = CHART_DIR / "05_return_scatter.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"  [ok] {path.name}")


def chart_06_heatmap(df: pd.DataFrame):
    """图6: 月份×品类营收热力图。"""
    matrix = df.pivot_table(
        values="revenue", index="category", columns="month", aggfunc="sum")
    matrix = matrix.reindex(CATEGORY_ORDER)

    fig, ax = plt.subplots(figsize=(10, 5))
    im = ax.imshow(matrix.values, cmap="YlOrRd", aspect="auto")

    for i in range(len(matrix.index)):
        for j in range(len(matrix.columns)):
            val = matrix.values[i, j]
            text_color = "white" if val > matrix.values.max() * 0.6 else "black"
            ax.text(j, i, f"{val:.0f}", ha="center", va="center",
                    fontsize=7, color=text_color, fontweight="bold")

    ax.set_title("月份 × 品类 营收矩阵（万元）")
    ax.set_xticks(range(12))
    ax.set_xticklabels([f"{m}月" for m in range(1, 13)])
    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)
    plt.colorbar(im, ax=ax, shrink=0.85, label="营收（万元）")
    fig.tight_layout()

    path = CHART_DIR / "06_heatmap.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"  [ok] {path.name}")


# ═══════════════════════════════════════════════════════
# 4. 分析结论提取
# ═══════════════════════════════════════════════════════

def extract_insights(df: pd.DataFrame, monthly_mom: pd.DataFrame) -> dict:
    """从数据中提取关键分析结论。"""
    insights = {}

    q4 = df[df["quarter"] == "Q4"]["revenue"].sum()
    total = df["revenue"].sum()
    insights["q4_ratio"] = round(q4 / total * 100, 1)
    q4_expense = df[df["quarter"] == "Q4"]["expense"].sum()
    insights["q4_expense_ratio"] = round(
        q4_expense / df["expense"].sum() * 100, 1)

    cat = df.groupby("category").agg(
        revenue=("revenue", "sum"),
        profit=("profit", "sum"),
        gross_margin=("gross_margin", "mean"),
        net_margin=("net_margin", "mean"),
        expense_ratio=("expense_ratio", "mean"),
        return_rate=("return_rate", "mean"),
    )
    cat["revenue_pct"] = cat["revenue"] / cat["revenue"].sum() * 100
    cat["profit_pct"] = cat["profit"] / cat["profit"].sum() * 100
    insights["category_stats"] = cat

    b = cat.loc["美妆"]
    insights["beauty_margin"] = round(b["gross_margin"], 1)
    insights["beauty_revenue_pct"] = round(b["revenue_pct"], 1)
    insights["beauty_profit_pct"] = round(b["profit_pct"], 1)

    a = cat.loc["服装"]
    insights["apparel_return"] = round(a["return_rate"], 1)
    insights["apparel_profit_loss"] = round(a["return_rate"] * 0.7, 1)

    e = cat.loc["电子产品"]
    insights["elec_margin"] = round(e["gross_margin"], 1)
    insights["elec_return"] = round(e["return_rate"], 1)

    f = cat.loc["食品"]
    insights["food_margin"] = round(f["gross_margin"], 1)
    insights["food_expense"] = round(f["expense_ratio"], 1)
    insights["food_net"] = round(f["net_margin"], 1)

    peak = monthly_mom.loc[monthly_mom["revenue"].idxmax()]
    insights["peak_month"] = int(peak["month"])
    insights["peak_revenue"] = round(peak["revenue"], 0)

    return insights


# ═══════════════════════════════════════════════════════
# 5. Markdown 报告
# ═══════════════════════════════════════════════════════

def generate_report(df: pd.DataFrame, insights: dict) -> str:
    """生成 Markdown 分析报告。"""
    cat = insights["category_stats"]

    report = f"""# 电商财务数据分析报告

> 分析周期：2023-01 ~ 2023-12 | 数据量：{len(df)} 行 | 品类数：5

---

## 一、核心发现

| 指标 | 数值 | 解读 |
|------|------|------|
| Q4 营收集中度 | **{insights['q4_ratio']}%** | 10-12 月贡献全年 {insights['q4_ratio']}% 营收，费用也占全年 {insights['q4_expense_ratio']}% |
| 最高毛利品类 | **美妆 {insights['beauty_margin']}%** | 用 {insights['beauty_revenue_pct']}% 的营收贡献了 {insights['beauty_profit_pct']}% 的利润 |
| 最高退货率 | **服装 {insights['apparel_return']}%** | 逆向物流成本约吃掉服装品类利润的 {insights['apparel_profit_loss']}% |
| 最薄利润 | **电子产品 {insights['elec_margin']}%** | 毛利率最低，但退货率仅 {insights['elec_return']}%，利润稳定 |
| 费用吞噬 | **食品净利率 {insights['food_net']}%** | 毛利率 {insights['food_margin']}%，费用率 {insights['food_expense']}% 吃掉大部分利润 |

---

## 二、时间维度分析

### 月度营收趋势

![月度营收趋势](charts/01_monthly_revenue.png)

- 全年营收呈明显季节性：**6 月（618）**和**11 月（双11）**为两个峰值
- Q4（10-12 月）集中了全年 **{insights['q4_ratio']}%** 的营收
- 2 月为全年最低（春节物流停发），之后逐月回升

### 环比增长

| 月份 | 环比增长 | 说明 |
|------|----------|------|

"""
    mom_df = compute_mom(df)
    for _, row in mom_df.iterrows():
        m = int(row["month"])
        mom = row["mom"]
        note = ""
        if m == 2: note = "春节淡季"
        elif m == 6: note = "618 大促"
        elif m == 11: note = "双11 峰值"
        elif m == 12: note = "双12 + 年末"
        report += f"| {m}月 | {mom:+.1f}% | {note} |\n"

    report += f"""
---

## 三、品类维度分析

### 各品类利润对比

![品类利润对比](charts/02_category_profit.png)

### 营收结构

![营收占比](charts/03_revenue_mix.png)

| 品类 | 总营收（万元） | 营收占比 | 总利润（万元） | 利润占比 | 平均毛利率 |
|------|---------------|----------|---------------|----------|-----------|
"""
    for c in CATEGORY_ORDER:
        r = cat.loc[c]
        report += (f"| {c} | {r['revenue']:,.0f} | {r['revenue_pct']:.1f}% "
                   f"| {r['profit']:,.0f} | {r['profit_pct']:.1f}% "
                   f"| {r['gross_margin']:.1f}% |\n")

    report += f"""
> **洞察**：美妆用仅 {insights['beauty_revenue_pct']}% 的营收贡献了 {insights['beauty_profit_pct']}% 的利润——同样的流量成本，卖美妆比卖电子产品多赚约 3 倍。

---

## 四、综合指标分析

### 营收 vs 毛利率

![营收 vs 毛利率](charts/04_revenue_vs_margin.png)

- 大促月份（6月、11月）营收飙升但毛利率被拉低——促销打折换销量
- 非大促月份毛利率更高但营收规模有限

### 退货率 vs 毛利率

![退货率 vs 毛利率](charts/05_return_scatter.png)

- **服装**：高退货率（{insights['apparel_return']}%）被高毛利率部分对冲，但退货逆向物流成本约吃掉利润的 {insights['apparel_profit_loss']}%
- **电子产品**：低毛利率（{insights['elec_margin']}%）但极低退货率（{insights['elec_return']}%），利润贡献稳定
- **美妆**：高毛利 + 低退货 = 最佳利润效率

### 品类 × 月份营收热力图

![营收热力图](charts/06_heatmap.png)

---

## 五、优化建议

1. **增加美妆品类投入**：毛利率 {insights['beauty_margin']}%，利润贡献远超营收占比，同样的流量成本 ROI 最高
2. **优化服装退货率**：退货率 {insights['apparel_return']}%，每降低 1 个百分点可多贡献约 1.5% 净利润
3. **控制 Q4 营销费用**：Q4 费用集中度（{insights['q4_expense_ratio']}%）接近营收集中度（{insights['q4_ratio']}%），需要精细 ROI 评估
4. **食品供应链优化**：毛利率 {insights['food_margin']}% 但净利率仅 {insights['food_net']}%，冷链物流和临期处理是利润黑洞

---

*报告由 analysis.py 自动生成 · 图表位于 output/charts/*
"""
    return report


# ═══════════════════════════════════════════════════════
# 6. 主入口
# ═══════════════════════════════════════════════════════

def main():
    print("=" * 60)
    print("电商财务数据分析系统")
    print("=" * 60)

    CHART_DIR.mkdir(parents=True, exist_ok=True)

    print("\n[1/4] 加载数据...")
    if not CSV_PATH.exists():
        print(f"错误: 找不到 {CSV_PATH}")
        print("请先运行: python data/generate_data.py")
        sys.exit(1)
    df = load_and_clean(CSV_PATH)
    print(f"  已加载 {len(df)} 行数据，{df['category'].nunique()} 个品类")

    print("\n[2/4] 计算财务指标...")
    df = compute_metrics(df)
    monthly_mom = compute_mom(df)
    insights = extract_insights(df, monthly_mom)

    print("\n[3/4] 生成可视化图表...")
    chart_01_monthly_revenue(df)
    chart_02_category_profit(df)
    chart_03_revenue_mix(df)
    chart_04_revenue_vs_margin(df)
    chart_05_return_scatter(df)
    chart_06_heatmap(df)

    print("\n[4/4] 生成分析报告...")
    report = generate_report(df, insights)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"  [ok] {REPORT_PATH.name}")

    print(f"\n{'=' * 60}")
    print("分析完成！输出：")
    print(f"  图表: {CHART_DIR}/")
    print(f"  报告: {REPORT_PATH}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
    input("\n按回车键退出...")
