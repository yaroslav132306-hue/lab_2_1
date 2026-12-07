from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
orders = pd.read_csv(ROOT / "orders.csv")

# 7. Normalization and revenue
df1 = orders.copy()
df1["client_clean"] = df1["client"].str.strip().str.title()
df1["city_clean"] = df1["city"].str.strip().str.title()
df1["category_clean"] = df1["category"].str.strip().str.lower()
df1["product_clean"] = df1["product"].str.strip().str.upper()
df1["revenue"] = (df1["qty"] * df1["price"] * (1 - df1["discount"])).round(2)

# 8. Sorting and dense ranks
df2 = df1.copy()
df2["revenue_rank"] = df2["revenue"].rank(method="dense", ascending=False).astype(int)
df2 = df2.sort_values(["revenue", "order_date"], ascending=[False, True])

# 9. Calendar fields
df3 = df2.copy()
dates = df3["order_date"] = pd.to_datetime(df3["order_date"])
df3["order_year"] = dates.dt.year
df3["order_month"] = dates.dt.month
df3["order_quarter"] = dates.dt.quarter
df3["order_weekday"] = dates.dt.day_name()
df3["is_weekend"] = dates.dt.dayofweek.ge(5)
df3["delivery_date"] = dates + pd.to_timedelta(df3["delivery_days"], unit="D")
df3["days_to_month_end"] = dates.dt.days_in_month - dates.dt.day

# 10. Duplicates
key = ["client_clean", "order_date", "product_clean"]
df4 = df3.assign(duplicate_group_flag=df3.duplicated(key, keep=False))
df4 = df4.drop_duplicates(key, keep="first").sort_values("order_id")

# 11. Categories
df5 = df4.copy()
df5["revenue_segment"] = pd.cut(df5["revenue"], [0, 1000, 5000, 20000, float("inf")],
                               labels=["low", "medium", "high", "vip"], right=False)
df5["status_ru"] = df5["status"].replace({
    "new": "новый", "paid": "оплачен", "shipped": "отправлен",
    "cancelled": "отменён", "returned": "возврат",
})
df5["promo_used"] = df5["promo_code"].ne("NO_PROMO")

# 12. Row-wise processing
def priority(row):
    if row["status"] in {"cancelled", "returned"}:
        return "archive"
    if row["revenue"] >= 20000 and row["delivery_days"] <= 3:
        return "A"
    if row["revenue"] >= 5000:
        return "B"
    return "C"


df6 = df5.copy()
df6["priority"] = df6.apply(priority, axis=1)
df6["manager_email"] = df6["manager"].str.strip().str.lower().str.replace(r"\s+", ".", regex=True) + "@shop.ru"
df6["final_comment"] = df6.apply(
    lambda row: f"{row['client_clean']}: {row['priority']}, {row['revenue_segment']}", axis=1
)
df6.to_csv(ROOT / "orders_final.csv", index=False)
print(df6[["order_id", "revenue", "final_comment"]].to_string(index=False))
