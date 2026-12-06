# Power Automate: Dropbox → e-mail + Slack

Exports the last 7 days of air-quality data as JSON to Dropbox. A Power Automate cloud flow picks up the new file, parses it, and notifies the admin by e-mail and Slack.

## How it works

1. `export_to_dropbox.py` reads `fact_air_quality_daily.parquet`, keeps the last 7 days, serializes it to JSON, and uploads it to Dropbox via the API (`/Apps/itra-json/air_quality_<date>_<time>.json`).
2. The flow **Air quality weekly export**:
   - **Dropbox, When a file is created** (trigger, folder `/Apps/itra-json`)
   - **Dropbox, Get file content**
   - **Parse JSON** (schema describes one air-quality record)
   - **Create HTML table** (first 5 rows: date, NO2, PM2.5, zone)
   - **SMTP, Send Email (V3)** (subject with date, row count and table in the body)
   - **Slack, Post message** (short notification as a bot)

## Setup

```bash
cd integrations/power_automate
cp .env.example .env        # set DROPBOX_ACCESS_TOKEN
pip install pandas pyarrow requests python-dotenv
python export_to_dropbox.py
```

The script expects the data at `integrations/great_expectations/data/fact_air_quality_daily.parquet`.

Dropbox app: scoped access, App folder, permission `files.content.write`. The access token is generated in the Dropbox App Console.

## Flow notes

- E-mail is sent through the SMTP connector (`smtp.gmail.com`, port 587, SSL, Google app password), because the Gmail connector cannot be combined with Dropbox on a consumer Google account (documented limitation).
- Credentials live only in the Power Automate connections and in `.env`, never in the repository.
