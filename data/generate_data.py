"""生成电商财务分析模拟数据。

12 个月 × 5 个品类 = 60 行核心数据。
每个品类有独立的营收基准、成本结构、季节性因子和退货率，
保证分析结论与项目规格书一致。
"""

from pathlib import Path
import numpy as np
import pandas as pd

OUTPUT_DIR = Path(__file__).resolve().parent

np.random.seed(42)

# ── 品类参数 ──────────────────────────────────────────
CATEGORY_PARAMS = {
    "电子产品": {
        "base_revenue": 530,
        "cost_rate": 0.82,
        "expense_rate": 0.08,
        "return_rate": 0.03,
        "atv": 2000,
    },
    "服装": {
        "base_revenue": 480,
        "cost_rate": 0.58,
        "expense_rate": 0.18,
        "return_rate": 0.17,
        "atv": 300,
    },
    "美妆": {
        "base_revenue": 420,
        "cost_rate": 0.38,
        "expense_rate": 0.28,
        "return_rate": 0.05,
        "atv": 180,
    },
    "食品": {
        "base_revenue": 350,
        "cost_rate": 0.72,
        "expense_rate": 0.22,
        "return_rate": 0.02,
        "atv": 80,
    },
    "家居": {
        "base_revenue": 380,
        "cost_rate": 0.60,
        "expense_rate": 0.18,
        "return_rate": 0.08,
        "atv": 500,
    },
}

# ── 月度季节性因子（乘数） ─────────────────────────────
MONTHLY_FACTORS = {
    1:  {"电子产品": 0.68, "服装": 0.72, "美妆": 0.78, "食品": 0.88, "家居": 0.72},
    2:  {"电子产品": 0.60, "服装": 0.65, "美妆": 0.76, "食品": 0.85, "家居": 0.70},
    3:  {"电子产品": 0.78, "服装": 0.90, "美妆": 0.90, "食品": 0.95, "家居": 0.85},
    4:  {"电子产品": 0.83, "服装": 0.85, "美妆": 0.92, "食品": 1.00, "家居": 0.92},
    5:  {"电子产品": 0.88, "服装": 0.80, "美妆": 0.96, "食品": 1.03, "家居": 0.97},
    6:  {"电子产品": 1.55, "服装": 1.10, "美妆": 1.12, "食品": 1.03, "家居": 1.02},
    7:  {"电子产品": 0.85, "服装": 0.70, "美妆": 0.92, "食品": 0.98, "家居": 0.92},
    8:  {"电子产品": 0.80, "服装": 0.66, "美妆": 0.90, "食品": 0.98, "家居": 0.88},
    9:  {"电子产品": 0.90, "服装": 0.88, "美妆": 0.96, "食品": 0.98, "家居": 0.97},
    10: {"电子产品": 1.35, "服装": 1.58, "美妆": 1.35, "食品": 1.08, "家居": 1.48},
    11: {"电子产品": 2.30, "服装": 1.90, "美妆": 1.70, "食品": 1.15, "家居": 1.78},
    12: {"电子产品": 1.65, "服装": 2.00, "美妆": 1.58, "食品": 1.15, "家居": 1.85},
}

CATEGORIES = list(CATEGORY_PARAMS.keys())
MONTHS = list(range(1, 13))
NOISE_LEVEL = 0.05


def generate_row(month: int, category: str) -> dict:
    """为指定月份和品类生成一行财务数据。"""
    params = CATEGORY_PARAMS[category]
    factor = MONTHLY_FACTORS[month][category]

    noise = 1 + np.random.uniform(-NOISE_LEVEL, NOISE_LEVEL)
    revenue = round(params["base_revenue"] * factor * noise, 2)

    cost_noise = 1 + np.random.uniform(-NOISE_LEVEL * 0.5, NOISE_LEVEL * 0.5)
    cost = round(revenue * params["cost_rate"] * cost_noise, 2)

    expense_noise = 1 + np.random.uniform(-NOISE_LEVEL, NOISE_LEVEL)
    expense = round(revenue * params["expense_rate"] * expense_noise, 2)

    profit = round(revenue - cost - expense, 2)

    return_noise = 1 + np.random.uniform(-NOISE_LEVEL * 0.3, NOISE_LEVEL * 0.3)
    actual_return_rate = params["return_rate"] * return_noise
    actual_return_rate = max(0.005, min(0.25, actual_return_rate))
    gmv = round(revenue / (1 - actual_return_rate), 2)

    return {
        "date": f"2023-{month:02d}",
        "category": category,
        "revenue": revenue,
        "cost": cost,
        "expense": expense,
        "profit": profit,
        "gmv": gmv,
        "return_rate": round(actual_return_rate * 100, 2),
    }


def main():
    rows = []
    for month in MONTHS:
        for category in CATEGORIES:
            rows.append(generate_row(month, category))

    df = pd.DataFrame(rows)
    out_path = OUTPUT_DIR / "ecommerce_finance.csv"
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"已生成 {len(df)} 行数据 -> {out_path}")
    print(f"  字段: {', '.join(df.columns)}")
    print(f"  品类: {', '.join(CATEGORIES)}")
    print(f"  时间: 2023-01 ~ 2023-12")


if __name__ == "__main__":
    main()
