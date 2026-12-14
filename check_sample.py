"""Reconcile the three bundled CSVs before loading a fresh warehouse."""
import csv
from decimal import Decimal
from pathlib import Path


def rows(filename):
    with Path(__file__).with_name(filename).open(newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


customers = {r["Customer_ID"] for r in rows("customer_master_data.csv")}
prices = {r["Product_ID"]: Decimal(r["price$"]) for r in rows("product_master_data.csv")}
assert len(customers) == 5891 and len(prices) == 3631
revenue = Decimal(0)
count = 0
for count, row in enumerate(rows("transactional_data.csv"), 1):
    assert row["Customer_ID"] in customers, f"Unknown customer in row {count}"
    revenue += prices[row["Product_ID"]] * int(row["quantity"])
assert count == 550068
print(f"{count:,} rows | {revenue:,.2f} total sales")
