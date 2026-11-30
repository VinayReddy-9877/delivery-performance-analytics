"""Sending the weekly delivery report by email."""

import argparse
import csv
import json
import os
import smtplib
import ssl

from email.message import EmailMessage
from pathlib import Path


def make_message(folder, sender, recipient):

    tables = folder / "tables"

    with (tables / "alerts.csv").open(
        encoding="utf-8", newline=""
    ) as file:
        alerts = list(csv.DictReader(file))

    metrics = tables / "weekly_metrics.json"

    week = folder.name

    if metrics.exists():
        week = json.loads(
            metrics.read_text(encoding="utf-8")
        )["week_start"]

    message = EmailMessage()

    message["Subject"] = f"Delivery report | Historical week {week}"
    message["From"] = sender
    message["To"] = recipient

    # Include shipping lanes requiring investigation.
    body = "Historical delivery report, not a live feed.\n\n"

    if alerts:
        body += "New escalations:\n"

        for alert in alerts:
            body += (
                f"{alert['lane']}: "
                f"{alert['late_orders']} late / "
                f"{alert['orders']} completed "
                f"({float(alert['late_rate']):.1%})\n"
            )
    else:
        body += "No new lane escalations.\n"

    body += "\nSee the attached PDF memo and Excel workbook."

    message.set_content(body)

    # Attach the reports.
    attachments = {
        "01_insight_memo.pdf": "pdf",
        "operations_workbook.xlsx":
            "vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    }

    for name, subtype in attachments.items():
        message.add_attachment(
            (folder / name).read_bytes(),
            maintype="application",
            subtype=subtype,
            filename=name
        )

    return message


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("folder", type=Path)
    parser.add_argument("--preview", type=Path)

    args = parser.parse_args()

    # Creating an email preview without sending it.

    if args.preview:
        message = make_message(
            args.folder,
            "preview@example.com",
            "preview@example.com"
        )

        args.preview.write_bytes(message.as_bytes())
        return

    # Read email settings from environment variables.
    sender = os.environ["SMTP_USER"]
    recipient = os.environ["BRIEF_TO"]
    host = os.environ["SMTP_HOST"]
    port = int(os.getenv("SMTP_PORT") or "587")
    password = os.environ["SMTP_PASSWORD"]

    message = make_message(args.folder, sender, recipient)

    with smtplib.SMTP(host, port, timeout=30) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(sender, password)
        smtp.send_message(message)

    print("Delivery report sent successfully.")


if __name__ == "__main__":
    main()

