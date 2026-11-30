"""Checking delay analysis, weekly alerts and email reports."""

import pandas as pd
import pytest

from scripts.analysis import calculate, lane_alerts
from scripts.data import ORDERS_FILE
from automation.send_brief import make_message


@pytest.fixture(scope="module")
def result():
    return calculate(pd.read_csv(ORDERS_FILE))


def test_episode_and_distance(result):

    episode = result["episode"]
    distance = result["distance"]

    assert episode["start"] == "2017-11"
    assert episode["end"] == "2018-03"

    assert episode["during"]["late"] == 912
    assert episode["outside"]["late"] == 235

    assert episode["scenario_excess"] == pytest.approx(
        779.975, abs=0.01
    )

    assert distance["orders"] == 8021
    assert distance["excess"] == pytest.approx(
        719.504, abs=0.01
    )


def test_escalation_does_not_repeat(result):

    lane = "SP → RJ"

    first_week = lane_alerts(result, "2018-03-05")
    second_week = lane_alerts(result, "2018-03-12")
    third_week = lane_alerts(result, "2018-03-19")

    assert lane not in first_week["lane"].tolist()
    assert lane in second_week["lane"].tolist()
    assert lane not in third_week["lane"].tolist()


def test_email_preview_has_attachments(tmp_path):

    tables = tmp_path / "tables"
    tables.mkdir()

    (tables / "alerts.csv").write_text(
        "lane,late_orders,orders,late_rate\n"
        "SP-RJ,15,50,0.3\n",
        encoding="utf-8"
    )

    files = [
        "01_insight_memo.pdf",
        "operations_workbook.xlsx"
    ]

    for name in files:
        (tmp_path / name).write_bytes(b"fixture")

    message = make_message(
        tmp_path,
        "sender@example.com",
        "receiver@example.com"
    )

    body = message.get_body().get_content()

    assert "SP-RJ: 15 late / 50" in body
    assert len(list(message.iter_attachments())) == 2


