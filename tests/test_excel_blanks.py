"""Check that months without deliveries show a blank late rate."""

from zipfile import ZipFile

import pandas as pd

from scripts.analysis import calculate
from scripts.data import ORDERS_FILE
from scripts.excel import write_excel

def test_empty_month_lanes_are_blank(tmp_path):

    orders = pd.read_csv(ORDERS_FILE)
    result = calculate(orders)

    file = tmp_path / "scorecard.xlsx"

    write_excel(result, file)

    with ZipFile(file) as workbook:

        book = workbook.read("xl/workbook.xml").decode("utf-8")
        matrix = workbook.read("xl/worksheets/sheet4.xml").decode("utf-8")

        assert "Month x lane" in book
        assert "IF(SUMIFS(" in matrix
        assert '&quot;&quot;' in matrix or '""' in matrix
        assert "IFERROR(" not in matrix


        