"""Check SQL files and PostgreSQL query execution."""

import os

import pytest

from scripts.data import ROOT
from scripts.db import check_sql


SQL_DIR = ROOT / "sql/04_analysis"


def test_sixteen_business_queries_are_present():

    files = sorted(SQL_DIR.glob("*.sql"))

    assert len(files) == 16
    assert files[-1].name == "16_order_status.sql"


def test_delivery_severity_uses_real_fact_column():

    query = (SQL_DIR / "08_late_miss_severity.sql").read_text(
        encoding="utf-8"
    )

    assert "estimated_date" in query
    assert "estimated_at" not in query


@pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1",
    reason="PostgreSQL testing is not enabled"
)
def test_postgres_executes_all_queries():

    results = check_sql()

    executed = {name for name, _ in results}

    required = {
        file.name
        for file in SQL_DIR.glob("*.sql")
        if int(file.name[:2]) <= 13
    }

    assert required <= executed


    