"""Load and validate prepared delivery data."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

ORDERS_FILE = ROOT / "data/prepared/orders_history.csv"
ITEMS_FILE = ROOT / "data/prepared/order_items.csv"


ORDER_COLUMNS = [
    "order_id",
    "customer_unique_id",
    "seller_id",
    "seller_count",
    "order_purchase_timestamp",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
    "customer_state",
    "gmv",
    "promise_days",
    "distance_km",
    "earliest_deadline",
    "main_category",
    "seller_state"
]

ITEM_COLUMNS = [
    "order_id",
    "order_item_id",
    "seller_id",
    "category",
    "price"
]


def read_tables():

    orders = pd.read_csv(ORDERS_FILE)
    items = pd.read_csv(ITEMS_FILE)

    return orders, items


def check_data(orders, items):

    # 1. Validate dataset columns
    if set(orders.columns) != set(ORDER_COLUMNS):
        raise ValueError(
            "Order columns do not match the documented CSV schema."
        )

    if set(items.columns) != set(ITEM_COLUMNS):
        raise ValueError(
            "Item columns do not match the documented CSV schema."
        )

    # 2. Check missing and repeated order IDs
    if orders["order_id"].isna().any() or orders["order_id"].duplicated().any():
        raise ValueError(
            "order_id is missing or repeated in orders_history.csv"
        )

    # 3. Validate composite item keys
    item_keys = ["order_id", "order_item_id"]

    if items[item_keys].isna().any().any():
        raise ValueError("Item keys must not be empty.")

    if items.duplicated(item_keys).any():
        raise ValueError("Each order item key must appear once.")

    # 4. Check relationships between orders and items
    if not items["order_id"].isin(orders["order_id"]).all():
        raise ValueError("Items refer to an unknown order.")

    if not orders["order_id"].isin(items["order_id"]).all():
        raise ValueError("Every order must have at least one item.")

    # 5. Validate merchandise values
    gmv = pd.to_numeric(orders["gmv"], errors="coerce")
    price = pd.to_numeric(items["price"], errors="coerce")

    if gmv.isna().any() or price.isna().any():
        raise ValueError(
            "Merchandise values must be numeric and nonnegative."
        )

    if (gmv < 0).any() or (price < 0).any():
        raise ValueError(
            "Merchandise values must be numeric and nonnegative."
        )

    # 6. Reconcile order GMV with item prices
    item_values = items.assign(price=price)

    item_totals = item_values.groupby("order_id")["price"].sum()

    order_totals = gmv.copy()
    order_totals.index = orders["order_id"]

    difference = order_totals - item_totals.reindex(order_totals.index)

    if (difference.abs() > 0.011).any():
        raise ValueError(
            "Order GMV does not reconcile with item prices."
        )

    # 7. Validate delivery dates
    purchase = pd.to_datetime(
        orders["order_purchase_timestamp"],
        errors="coerce",
        format="mixed"
    )

    delivered = pd.to_datetime(
        orders["order_delivered_customer_date"],
        errors="coerce",
        format="mixed"
    )

    promised = pd.to_datetime(
        orders["order_estimated_delivery_date"],
        errors="coerce",
        format="mixed"
    )

    if purchase.isna().any() or promised.isna().any():
        raise ValueError(
            "Purchase timestamp and promised date are required."
        )

    if (delivered.notna() & (delivered < purchase)).any():
        raise ValueError("Delivery cannot precede purchase.")

    # 8. Identify orders without an assessable delivery outcome
    unassessed = delivered.isna() | promised.isna()

    return {
        "orders": len(orders),
        "items": len(items),
        "unassessed_in_extract": int(unassessed.sum()),
        "gmv_difference_brl": round(float(difference.sum()), 2)
    }


