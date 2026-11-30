"""Checking invalid orders, item references and merchandise values."""

import pandas as pd
import pytest

from scripts.data import ORDERS_FILE, ITEMS_FILE, check_data

def sample_tables():
    orders = pd.read_csv(ORDERS_FILE, nrows=1)
    items = pd.read_csv(ITEMS_FILE)

    items = items.loc[
        items["order_id"].isin(orders["order_id"])
    ].copy()

    return orders, items

def test_bad_order_price_is_rejected():
    orders, items = sample_tables()

    orders["gmv"] = 100000

    with pytest.raises(ValueError, match="reconcile"):
        check_data(orders, items)

def test_duplicate_keys_are_rejected():
    orders, items = sample_tables()

    duplicate_orders = pd.concat(
        [orders, orders], ignore_index=True
    )

    with pytest.raises(ValueError, match="repeated"):
        check_data(duplicate_orders, items)

def test_unknown_item_reference_is_rejected():
    orders, items = sample_tables()

    items["order_id"] = "missing-from-orders"

    with pytest.raises(ValueError, match="unknown order"):
        check_data(orders, items)

def test_missing_purchase_date_is_rejected():
    orders, items = sample_tables()

    orders["order_purchase_timestamp"] = ""

    with pytest.raises(ValueError, match="timestamp"):
        check_data(orders, items)


