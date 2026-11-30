"""Generate a delivery report for a selected historical week."""

import argparse
from pathlib import Path

import pandas as pd

from scripts.data import ROOT, read_tables, check_data
from scripts.db import install_database, check_sql
from scripts.reports import write_reports


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--week", default="2018-03-12")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--postgres", action="store_true")

    args = parser.parse_args()

    # Validating the selected reporting week.
    week = pd.to_datetime(args.week, errors="coerce")

    start = pd.Timestamp("2017-11-06")
    end = pd.Timestamp("2018-08-20")

    if pd.isna(week) or week.dayofweek != 0 or not start <= week <= end:
        parser.error("Choose a Monday between 2017-11-06 and 2018-08-20.")

    date = str(week.date())

    output = args.out or ROOT / "report/runs" / date

    if output.exists():
        parser.error(f"{output} already exists. Choose another output folder.")

    # Load and validate data.
    orders, items = read_tables()
    audit = check_data(orders, items)

    # Run PostgreSQL analysis when requested.
    if args.postgres:
        install_database(orders, items)
        queries = check_sql()
        print("SQL queries checked:", len(queries))

    # Generate the weekly reports.
    _, alerts = write_reports(orders, items, output, date)

    print("\nDelivery Report Summary")
    print("Reporting week:", date)
    print(f"Orders in dataset: {audit['orders']:,}")
    print("New lane alerts:", len(alerts))
    print("Reports saved to:", output)


if __name__ == "__main__":
    main()

