import pandas as pd
from pathlib import Path
from datetime import datetime
import os
from dotenv import load_dotenv
import json
import requests

load_dotenv()
key = os.getenv("DROPBOX_ACCESS_TOKEN")

DATA_DIR = Path(__file__).parent.parent / "great_expectations" / "data"
path = DATA_DIR / "fact_air_quality_daily.parquet"

def load_week(path, days=7):
    df = pd.read_parquet(path)
    df["date_local"] = pd.to_datetime(df['date_local'])
    cutoff = df['date_local'].max() - pd.Timedelta(days=days)
    week = df[df['date_local'] > cutoff]
    return week

def to_json_bytes(week):
    week_c = week.copy()
    week_c['date_local'] = week_c['date_local'].dt.strftime("%Y-%m-%d")
    payload = week_c.to_json(orient='records')
    return payload.encode("utf-8")

def make_filename():
    now = datetime.now().strftime("%Y-%m-%d_%H%M")
    return f"air_quality_{now}.json"

def upload_to_dropbox(file_name, data_bytes):
    headers = {
        "Authorization": f"Bearer {key}",
        "Dropbox-API-Arg": json.dumps({"path": f"/{file_name}", "mode": "add","autorename": True}),
        "Content-Type": "application/octet-stream"
    }
    response = requests.post("https://content.dropboxapi.com/2/files/upload", headers=headers, data=data_bytes, timeout=30)
    response.raise_for_status()
    return response.json()

def main():
    week = load_week(path)
    json_bytes = to_json_bytes(week)
    file_name = make_filename()
    print(f"Data size: {len(json_bytes) / 1024}", file_name)
    status = upload_to_dropbox(file_name, json_bytes)
    print(status)

main()