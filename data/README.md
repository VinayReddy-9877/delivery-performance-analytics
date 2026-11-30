# Data

**Source:** [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Dataset license: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Retain attribution and follow noncommercial, share-alike conditions for data derivatives. Project code uses a separate MIT license.

`prepared/` contains the order and item extracts used for the historical reports. The included files are not the full nine-table Olist release. They do not support claims about all undelivered orders, carrier handoff duration or review-score impact.

## Prepare data from Olist's nine raw tables

Download the original nine CSVs into `data/raw/`, then run:

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_olist --raw data/raw --out data/generated
```

The preparation script uses delivered-status orders with item rows, joins customer and seller geography, aggregates item prices before joining to orders, and estimates straight-line distance from ZIP-prefix locations. It checks the payment and review file names but does not join those tables, which would change the reporting grain. The resulting extract is **separate from the bundled one**; compare counts and KPI definitions before using it to replace a published report.

The original nine CSVs are not bundled. Place them in `data/raw/` before running the handoff, review and order-status notebooks or SQL queries 14–16. The PostgreSQL loader imports the required order and review columns when these files are present. Raw review text is not needed or published.
