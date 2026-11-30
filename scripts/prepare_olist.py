"""Prepare order and item data for delivery performance analysis."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.data import ITEM_COLUMNS, ORDER_COLUMNS, check_data

FILES = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "categories": "product_category_name_translation.csv",
    "geolocations": "olist_geolocation_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv"
}

def load_raw(folder):
    tables = {}

    for name, filename in FILES.items():
        file_path = folder / filename

        if not file_path.is_file():
            raise FileNotFoundError(f"Missing file: {filename}")

        tables[name] = pd.read_csv(file_path)

    return tables

def prepare(source, destination):
    tables = load_raw(source)

    orders = tables["orders"]
    items = tables["items"]
    customers = tables["customers"]
    sellers = tables["sellers"]
    products = tables["products"]
    categories = tables["categories"]
    geolocation = tables["geolocations"]

    # Select delivered orders with item records
    orders = orders[orders["order_status"] == "delivered"].copy()
    items = items[items["order_id"].isin(orders["order_id"])].copy()
    orders = orders[orders["order_id"].isin(items["order_id"])].copy()

    # Translate product categories
    product_lookup = products[["product_id", "product_category_name"]]

    product_lookup = product_lookup.merge(
        categories,
        on="product_category_name",
        how="left",
        validate="m:1"
    )

    items = items.merge(
        product_lookup,
        on="product_id",
        how="left",
        validate="m:1"
    )

    # Use the original category when translation is unavailable
    items["category"] = (
        items["product_category_name_english"]
        .fillna(items["product_category_name"])
        .fillna("Unknown")
    )

    items_out = items[ITEM_COLUMNS].copy()

    # Calculate order-level merchandise value and seller count
    item_summary = items.groupby("order_id", as_index=False).agg(
        gmv=("price", "sum"),
        seller_count=("seller_id", "nunique"),
        earliest_deadline=("shipping_limit_date", "min")
    )

    # Identify single-seller orders
    seller_orders = items[["order_id", "seller_id"]].drop_duplicates()

    seller_orders = seller_orders.merge(
        item_summary[["order_id", "seller_count"]],
        on="order_id",
        validate="m:1"
    )

    single_seller = seller_orders.loc[
        seller_orders["seller_count"] == 1,
        ["order_id", "seller_id"]
    ]

    # Select the category with the highest merchandise value
    category_values = items.groupby(
        ["order_id", "category"], as_index=False
    )["price"].sum()

    category_values = category_values.sort_values(
        ["order_id", "price", "category"],
        ascending=[True, False, True]
    )

    main_category = category_values.drop_duplicates("order_id")

    main_category = main_category[["order_id", "category"]].rename(
        columns={"category": "main_category"}
    )

    # Join customer, item and seller data
    customer_columns = [
        "customer_id",
        "customer_unique_id",
        "customer_state",
        "customer_zip_code_prefix"
    ]

    joined = orders.merge(
        customers[customer_columns],
        on="customer_id",
        validate="m:1"
    )

    joined = joined.merge(
        item_summary, on="order_id", validate="1:1"
    )

    joined = joined.merge(
        single_seller, on="order_id", how="left", validate="1:1"
    )

    joined = joined.merge(
        main_category, on="order_id", validate="1:1"
    )

    if len(joined) != len(orders):
        raise ValueError("Order count changed after joining tables.")

    seller_columns = [
        "seller_id",
        "seller_state",
        "seller_zip_code_prefix"
    ]

    joined = joined.merge(
        sellers[seller_columns],
        on="seller_id",
        how="left",
        validate="m:1"
    )

    joined["seller_state"] = joined["seller_state"].fillna("Unknown")

    # Remove coordinates outside approximate mainland Brazil bounds
    valid_coordinates = (
        geolocation["geolocation_lat"].between(-34, 6)
        & geolocation["geolocation_lng"].between(-74, -34)
    )

    invalid_coordinates = int((~valid_coordinates).sum())

    geolocation = geolocation.loc[valid_coordinates].copy()

    # Calculate median coordinates for each ZIP code prefix
    zip_coordinates = geolocation.groupby(
        "geolocation_zip_code_prefix", as_index=False
    ).agg(
        lat=("geolocation_lat", "median"),
        lon=("geolocation_lng", "median")
    )

    customer_coordinates = zip_coordinates.rename(columns={
        "geolocation_zip_code_prefix": "customer_zip_code_prefix",
        "lat": "customer_lat",
        "lon": "customer_lon"
    })

    seller_coordinates = zip_coordinates.rename(columns={
        "geolocation_zip_code_prefix": "seller_zip_code_prefix",
        "lat": "seller_lat",
        "lon": "seller_lon"
    })

    joined = joined.merge(
        customer_coordinates,
        on="customer_zip_code_prefix",
        how="left",
        validate="m:1"
    )

    joined = joined.merge(
        seller_coordinates,
        on="seller_zip_code_prefix",
        how="left",
        validate="m:1"
    )

    # Estimate straight-line distance using the Haversine formula
    customer_lat = np.radians(joined["customer_lat"])
    seller_lat = np.radians(joined["seller_lat"])

    lat_difference = seller_lat - customer_lat

    lon_difference = np.radians(
        joined["seller_lon"] - joined["customer_lon"]
    )

    a = (
        np.sin(lat_difference / 2) ** 2
        + np.cos(customer_lat)
        * np.cos(seller_lat)
        * np.sin(lon_difference / 2) ** 2
    )

    joined["distance_km"] = (
        2 * 6371 * np.arcsin(np.sqrt(a.clip(0, 1)))
    )

    # Calculate promised delivery duration in days
    purchase_date = pd.to_datetime(joined["order_purchase_timestamp"])
    estimated_date = pd.to_datetime(joined["order_estimated_delivery_date"])

    joined["promise_days"] = (
        (estimated_date - purchase_date).dt.total_seconds() / 86400
    )

    joined["order_estimated_delivery_date"] = (
        estimated_date.dt.strftime("%Y-%m-%d")
    )

    # Validate the prepared datasets
    orders_out = joined[ORDER_COLUMNS].copy()
    orders_out["gmv"] = orders_out["gmv"].round(5)

    audit = check_data(orders_out, items_out)

    # Export order and item data
    destination.mkdir(parents=True, exist_ok=True)

    orders_out.to_csv(destination / "orders_history.csv", index=False)
    items_out.to_csv(destination / "order_items.csv", index=False)

    print("\nData Preparation Summary")
    print(f"Orders: {audit['orders']:,}")
    print(f"Order items: {audit['items']:,}")
    print(f"GMV: BRL {orders_out['gmv'].sum():,.2f}")
    print(f"GMV difference: BRL {audit['gmv_difference_brl']:.2f}")
    print(f"Geolocation records excluded: {invalid_coordinates:,}")
    print(f"Orders without distance: {orders_out['distance_km'].isna().sum():,}")
    print(f"Output directory: {destination}")

def main():
    parser = argparse.ArgumentParser(description="Prepare Olist data")

    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("data/generated"))

    args = parser.parse_args()

    prepare(args.raw, args.out)

if __name__ == "__main__":
    main()


    