import requests
from dotenv import load_dotenv
import os
import psycopg
from pathlib import Path
from datetime import datetime, timezone
import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

load_dotenv()
DB_USER = os.getenv("POSTGRES_USER")
DB_PASS = os.getenv("POSTGRES_PASSWORD")
DB_NAME = os.getenv("POSTGRES_DB")

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
COLD_THRESHOLD_C = 4
INTERVAL_SECONDS = 3600

params = {
    "latitude": 40.71,
    "longitude": -74.01,
    "hourly": "temperature_2m,precipitation",
    "timezone": "UTC",
    "past_days": 2
}

def fetch_weather(url, params):
    response = requests.get(url=url, params=params, timeout=30)
    response.raise_for_status()
    weather_data = response.json()
    hourly = weather_data['hourly']

    times = hourly['time']
    temps = hourly['temperature_2m']
    precs = hourly['precipitation']

    data = [{"time": datetime.fromisoformat(t).replace(tzinfo=timezone.utc), "temp_c": tmp, "precip_mm": prec} for t, tmp, prec in zip(times, temps, precs)]
    return data

def enrich(row):
    temp_f = None
    is_cold = None
    is_raining = None
    if row['temp_c'] is not None:
        temp_f = row['temp_c'] * 9/5 + 32
        is_cold = row['temp_c'] < COLD_THRESHOLD_C

    if row['precip_mm'] is not None:
        is_raining = row['precip_mm'] > 0

    return {**row, 'temp_f': temp_f, "is_cold": is_cold, "is_raining": is_raining}

def main(url, params):
    data = fetch_weather(url, params)
    enriched_data = [enrich(row) for row in data]
    with get_connection('localhost', port=5432, dbname=DB_NAME, user=DB_USER, password=DB_PASS) as conn:
        init_db(conn=conn)
        save_rows(conn, enriched_data)
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM weather")
            count = cur.fetchone()[0]
            logging.info("rows in table: %d", count)
    logging.info("fetched %d rows, upserted %d rows", len(data), len(enriched_data))

def get_connection(host, port, dbname, user, password):
    return psycopg.connect(host=host, port=port, dbname = dbname, user = user, password = password)

def init_db(conn):
    sql_query = (Path(__file__).parent / "init.sql").read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql_query)
    conn.commit()

def save_rows(conn, rows):
    UPSERT_SQL = """
    INSERT INTO weather (time, temp_c, precip_mm, temp_f, is_cold, is_raining)
    VALUES (%(time)s, %(temp_c)s, %(precip_mm)s, %(temp_f)s, %(is_cold)s, %(is_raining)s)
    ON CONFLICT (time) DO UPDATE SET
        temp_c     = EXCLUDED.temp_c,
        precip_mm  = EXCLUDED.precip_mm,
        temp_f     = EXCLUDED.temp_f,
        is_cold    = EXCLUDED.is_cold,
        is_raining = EXCLUDED.is_raining
    """
    with conn.cursor() as cur:
        cur.executemany(UPSERT_SQL, rows)
    conn.commit()

def run_forever(interval_seconds, url, params):
    while True:
        try:
            main(url, params)
        except Exception:
            logging.exception("Run failed")
        time.sleep(interval_seconds)

if __name__ == "__main__":
    run_forever(INTERVAL_SECONDS, WEATHER_URL, params)