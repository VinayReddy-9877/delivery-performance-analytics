"""Check generated reports and exported analysis results."""

import json
import subprocess
import sys

from zipfile import ZipFile

import pandas as pd
import pytest
from pypdf import PdfReader

from scripts.data import ROOT, read_tables
from scripts.reports import write_reports


@pytest.fixture(scope="module")
def artifact(tmp_path_factory):

    folder = tmp_path_factory.mktemp("report_test") / "run"

    orders, items = read_tables()

    write_reports(orders, items, folder, week="2018-03-12")

    return folder


def test_html_contains_priority_and_caveats(artifact):

    html = (artifact / "weekly_brief.html").read_text(
        encoding="utf-8"
    )

    assert "SP → RJ" in html
    assert "not a causal estimate" in html


def test_workbook_is_readable_and_formula_driven(artifact):

    with ZipFile(artifact / "operations_workbook.xlsx") as workbook:

        sheets = workbook.read("xl/workbook.xml").decode("utf-8")

        formulas = sum(
            workbook.read(name).count(b"<f>")
            for name in workbook.namelist()
            if name.startswith("xl/worksheets/sheet")
            and name.endswith(".xml")
        )

        assert "Lane data" in sheets
        assert "Lane scorecard" in sheets
        assert "Month x lane" in sheets
        assert formulas > 100


def test_pdf_is_one_page(artifact):

    pdf = PdfReader(artifact / "01_insight_memo.pdf")

    assert len(pdf.pages) == 1


def test_exported_csv_contains_sp_rj(artifact):

    lanes = pd.read_csv(
        artifact / "tables/lane_priorities.csv"
    )

    assert lanes.iloc[0]["lane"] == "SP → RJ"


def test_alert_csv_contains_real_rule(artifact):

    alerts = pd.read_csv(
        artifact / "tables/alerts.csv"
    )

    assert not alerts.empty
    assert (alerts["multiple"] >= 2).all()


def test_metrics_match(artifact):

    file = artifact / "tables/metrics.json"

    metrics = json.loads(file.read_text(encoding="utf-8"))

    assert metrics["late_orders"] == 6534


def test_source_preparation_command_is_available():

    result = subprocess.run(
        [sys.executable, "-m", "scripts.prepare_olist", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, result.stderr
    assert "--raw" in result.stdout

    