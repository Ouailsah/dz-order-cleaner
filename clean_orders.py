import sys
from pathlib import Path

import pandas as pd

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%y", "%b %d, %Y"]
REQUIRED_COLUMNS = ["order_id", "customer_name", "city", "status",
                    "order_date", "qty", "price_dzd"]


def parse_dates(s):
    s = s.astype(str).str.strip()
    out = pd.Series(pd.NaT, index=s.index)
    for fmt in DATE_FORMATS:
        out = out.fillna(pd.to_datetime(s, format=fmt, errors="coerce"))
    return out


def main(path):
    src = Path(path)
    try:
        raw = pd.read_csv(src)
    except pd.errors.EmptyDataError:
        raise ValueError("Empty CSV file") from None
    orders = raw.copy()

    orders.columns = (
        orders.columns.str.strip().str.lower()
        .str.replace(" ", "_", regex=False)
        .str.replace("(", "", regex=False)
        .str.replace(")", "", regex=False)
    )

    missing = [c for c in REQUIRED_COLUMNS if c not in orders.columns]
    if missing:
        raise ValueError(f"Missing required column(s): {', '.join(missing)}")

    n_in = len(orders)
    missing_before = orders.isna().sum()
    is_dupe = orders.duplicated(subset=["order_id"], keep="first") & orders["order_id"].notna()
    orders = orders[~is_dupe].copy()
    n_dupes = n_in - len(orders)

    orders["customer_name"] = orders["customer_name"].str.strip().str.title()
    orders["city"] = orders["city"].str.strip().str.title()
    orders["status"] = orders["status"].str.strip().str.title().fillna("Unknown")

    orders["order_date"] = parse_dates(orders["order_date"])
    bad_dates = int(orders["order_date"].isna().sum())

    orders["qty_assumed"] = orders["qty"].isna()
    orders["qty"] = orders["qty"].fillna(1).astype(int)
    orders["needs_review"] = (orders["price_dzd"].isna() | orders["qty_assumed"] | orders["order_date"].isna() | orders["order_id"].isna())
    orders["total_dzd"] = orders["qty"] * orders["price_dzd"]

    summary = (
        orders.groupby(["city", "status"])
        .agg(total_orders=("order_id", "size"),
             total_dzd=("total_dzd", "sum"),
             needs_review=("needs_review", "sum"))
        .reset_index()
        .sort_values("total_dzd", ascending=False)
    )

    orders.to_csv(src.with_name("cleaned_orders.csv"), index=False)
    summary.to_csv(src.with_name("city_summary.csv"), index=False)

    report = [
        "QUALITY REPORT",
        f"Rows in: {n_in}",
        f"Rows out: {len(orders)}",
        f"Duplicate order_ids removed: {n_dupes}",
        f"Dates that could not be parsed: {bad_dates}",
        f"Rows flagged needs_review: {int(orders['needs_review'].sum())}",
        f"Quantities assumed to be 1: {int(orders['qty_assumed'].sum())}",
        "Missing values before cleaning:",
        missing_before.to_string(),
    ]
    text = "\n".join(report)
    src.with_name("quality_report.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python clean_orders.py <orders.csv>")
    main(sys.argv[1])
