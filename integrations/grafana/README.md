# Weather → TimescaleDB → Grafana

A small periodic job that pulls hourly weather for New York City from the
[Open-Meteo](https://open-meteo.com/) API, enriches it, stores it in a
TimescaleDB (PostgreSQL) time-series table, and shows it on a Grafana dashboard.

## How it works

1. `weather_job.py` requests hourly temperature and precipitation
   (last 2 days + 7-day forecast, UTC) every `INTERVAL_SECONDS`.
2. Each hour is enriched with:
   - `temp_f` – temperature in °F,
   - `is_cold` – `true` when below `COLD_THRESHOLD_C` (4 °C),
   - `is_raining` – `true` when precipitation is above 0 mm.
3. Rows are written to the `weather` hypertable with an upsert
   (`ON CONFLICT (time) DO UPDATE`), so re-runs update changed forecast hours
   and never create duplicates, while history keeps accumulating.
4. Grafana reads the table and renders the dashboard.

## Files

| File | Purpose |
|---|---|
| `docker-compose.yml` | TimescaleDB + Grafana |
| `init.sql` | Creates the `weather` table and turns it into a hypertable |
| `weather_job.py` | Fetch → enrich → upsert, in a loop with logging |
| `.env.example` | Names of the required environment variables |

## Run

```bash
cp .env.example .env
docker compose up -d
pip install requests "psycopg[binary]" python-dotenv
python weather_job.py
```

Open Grafana at <http://localhost:3000> and add a PostgreSQL data source:
host `db:5432`, database/user/password from `.env`, TLS/SSL mode `disable`,
TimescaleDB enabled. The dashboard uses the `weather` table
(temperature with a 4 °C threshold line, precipitation, current temperature,
cold/rainy hour counts, latest rows).
