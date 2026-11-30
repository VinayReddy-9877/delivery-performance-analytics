"""Load Olist data into PostgreSQL and check SQL results."""

import os

import pandas as pd
import psycopg
from psycopg import sql

from .data import ROOT


# Queries that require the original datasets
RAW_QUERIES = {
    "14_carrier_handoff.sql": "olist_orders",
    "15_review_scores_by_delay.sql": "olist_reviews",
    "16_order_status.sql": "olist_orders"
}


def _upload(connection, table, frame):

    # Create columns using the CSV headers
    table_name = sql.Identifier("raw", table)

    columns = sql.SQL(", ").join(
        sql.SQL("{} TEXT").format(sql.Identifier(column))
        for column in frame.columns
    )

    connection.execute(
        sql.SQL("DROP TABLE IF EXISTS {} CASCADE").format(table_name)
    )

    connection.execute(
        sql.SQL("CREATE TABLE {} ({})").format(table_name, columns)
    )

    # Import CSV records using PostgreSQL COPY
    csv_data = frame.to_csv(index=False, header=False)

    query = sql.SQL(
        "COPY {} FROM STDIN WITH (FORMAT CSV, NULL '')"
    ).format(table_name)

    with connection.cursor() as cursor:
        with cursor.copy(query) as writer:
            writer.write(csv_data)


def load_original_sources(connection):

    raw_dir = ROOT / "data" / "raw"

    orders_path = raw_dir / "olist_orders_dataset.csv"
    reviews_path = raw_dir / "olist_order_reviews_dataset.csv"

    # Load order status and carrier handoff dates
    if orders_path.is_file():

        orders = pd.read_csv(
            orders_path,
            usecols=[
                "order_id",
                "order_status",
                "order_delivered_carrier_date",
                "order_delivered_customer_date"
            ],
            dtype=str
        )

        if orders["order_id"].isna().any() or orders["order_id"].duplicated().any():
            raise ValueError("Original orders must have one non-null row per order.")

        _upload(connection, "olist_orders", orders)

    else:
        connection.execute("DROP TABLE IF EXISTS raw.olist_orders")

    # Load customer review scores
    if reviews_path.is_file():

        reviews = pd.read_csv(
            reviews_path,
            usecols=["order_id", "review_score"],
            dtype=str
        )

        _upload(connection, "olist_reviews", reviews)

    else:
        connection.execute("DROP TABLE IF EXISTS raw.olist_reviews")


def install_database(orders, items, url=None):

    url = url or os.environ.get("DATABASE_URL")

    if not url:
        raise ValueError("DATABASE_URL is required for the PostgreSQL step.")

    with psycopg.connect(url) as connection:

        # Create schemas
        connection.execute("CREATE SCHEMA IF NOT EXISTS raw")
        connection.execute("CREATE SCHEMA IF NOT EXISTS analytics")

        # Load prepared and original datasets
        _upload(connection, "orders_history", orders)
        _upload(connection, "order_items", items)

        load_original_sources(connection)

        # Create staging, cleaning and analytical views
        folders = ["01_staging", "02_cleaning", "03_marts"]

        for folder in folders:
            sql_files = sorted((ROOT / "sql" / folder).glob("*.sql"))

            for file in sql_files:
                connection.execute(file.read_text(encoding="utf-8"))

        # Reconcile PostgreSQL order counts and merchandise values
        query = """
            SELECT
                COUNT(*),
                COALESCE(SUM(gmv - item_gmv), 0)
            FROM analytics.fact_orders;
        """

        count, difference = connection.execute(query).fetchone()

        if count != len(orders) or abs(difference) > 0.01:
            raise AssertionError(
                f"PostgreSQL reconciliation failed: "
                f"orders={count}, difference={difference}"
            )

    return int(count)


def check_sql(url=None):

    url = url or os.environ.get("DATABASE_URL")

    if not url:
        raise ValueError("DATABASE_URL is required to check the SQL files.")

    results = []

    with psycopg.connect(url) as connection:

        # Check business analysis queries
        analysis_files = sorted(
            (ROOT / "sql" / "04_analysis").glob("*.sql")
        )

        for file in analysis_files:

            required_table = RAW_QUERIES.get(file.name)

            if required_table:
                table_exists = connection.execute(
                    "SELECT to_regclass(%s)",
                    (f"raw.{required_table}",)
                ).fetchone()[0]

                if table_exists is None:
                    print(f"Skipped {file.name}: source table missing.")
                    continue

            with connection.cursor() as cursor:
                cursor.execute(file.read_text(encoding="utf-8"))

                # Fetch sample rows to verify query execution
                rows = cursor.fetchmany(3)

                results.append((file.name, len(rows)))

        # Check data reconciliation queries
        quality_files = sorted(
            (ROOT / "sql" / "05_quality").glob("*.sql")
        )

        for file in quality_files:

            row = connection.execute(
                file.read_text(encoding="utf-8")
            ).fetchone()

            if row is None or row[1] or row[2] or abs(row[3]) > 0.01:
                raise AssertionError(
                    f"{file.name}: quality check failed: {row}"
                )

    return results


