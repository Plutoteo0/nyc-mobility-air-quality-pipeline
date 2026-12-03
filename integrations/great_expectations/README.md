# Data quality checks (Great Expectations) + Telegram

Data quality checks for the Gold layer of the NYC mobility & air quality
pipeline, built with [Great Expectations](https://greatexpectations.io/).
Results are delivered to Telegram, either on demand (bot command) or pushed
from the terminal.

## What is checked

| Table | Checks |
|---|---|
| `fact_taxi_daily` | row count range, `trip_count` not null and ≥ 1, `avg_duration_min` ≥ 0, (`pickup_date`, `PULocationID`) unique |
| `fact_air_quality_daily` | row count range, (`zone_id`, `date_local`) unique, `zone_id` in 1–265, `date_local` not null, PM2.5 / NO2 value ranges, station distance ≤ 30 km |
| `dim_zone` | exactly 265 rows, `zone_id` unique and in 1–265, `borough` not null |

The report lists, per table, how many checks passed and, for each failed
check, the number and share of offending rows with example values.

## Data

The checks read Parquet exports of the Gold tables from `data/`
(git-ignored): `fact_taxi_daily.parquet`, `fact_air_quality_daily.parquet`,
`dim_zone.parquet`. They are produced from the Fabric Warehouse by the
`nb_export_facts` notebook and downloaded from the lakehouse.

## Run

```bash
pip install pandas pyarrow great_expectations python-dotenv requests python-telegram-bot
cp .env.example .env
```

Run the checks from the terminal and push the report to Telegram:

```bash
python check_data.py
```

Start the bot and request a report from Telegram with `/report`
(`/start` shows the help):

```bash
python bot.py
```
