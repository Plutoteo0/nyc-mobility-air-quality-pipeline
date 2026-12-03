import pandas as pd
import great_expectations as gx
import great_expectations.expectations as gxe
import os
import requests
from dotenv import load_dotenv
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_CHAT_ID = int(os.getenv("TELEGRAM_CHAT_ID"))

tables = ["dim_zone", "fact_air_quality_daily", "fact_taxi_daily"]

data = {name: pd.read_parquet(DATA_DIR / f"{name}.parquet") for name in tables}

EXPECTATIONS = {
    "fact_taxi_daily": [
        gxe.ExpectTableRowCountToBeBetween(min_value=230000, max_value=250000),
        gxe.ExpectColumnValuesToNotBeNull(column="trip_count"),
        gxe.ExpectColumnValuesToBeBetween(column="trip_count", min_value=1),
        gxe.ExpectColumnValuesToBeBetween(column="avg_duration_min", min_value=0),
        gxe.ExpectCompoundColumnsToBeUnique(column_list=["pickup_date", "PULocationID"])],
    "dim_zone": [
        gxe.ExpectTableRowCountToEqual(value=265),
        gxe.ExpectColumnValuesToBeUnique(column="zone_id"),
        gxe.ExpectColumnValuesToBeBetween(column="zone_id", min_value=1, max_value=265),
        gxe.ExpectColumnValuesToNotBeNull(column="borough"),
    ],
    "fact_air_quality_daily": [
        gxe.ExpectTableRowCountToBeBetween(min_value=950000, max_value=1100000),
        gxe.ExpectCompoundColumnsToBeUnique(column_list=["zone_id", "date_local"]),
        gxe.ExpectColumnValuesToBeBetween(column="zone_id", min_value=1, max_value=265),
        gxe.ExpectColumnValuesToNotBeNull(column="date_local"),
        gxe.ExpectColumnValuesToBeBetween(column="pm25_value", min_value=0, max_value=500,
                                          meta={"description": "PM2.5 should be between 0 and 500"}),
        gxe.ExpectColumnValuesToBeBetween(column="no2_value", min_value=0, max_value=1),
        gxe.ExpectColumnValuesToBeBetween(column="pm25_dist_km", min_value=0, max_value=30),
        gxe.ExpectColumnValuesToBeBetween(column="no2_dist_km", min_value=0, max_value=30),
    ],
}

def run_checks(table_name):
    context = gx.get_context()
    data_source = context.data_sources.add_pandas("gold_files")
    asset = data_source.add_dataframe_asset(name=table_name)
    batch_def = asset.add_batch_definition_whole_dataframe("whole_table")

    batch = batch_def.get_batch(batch_parameters={"dataframe": data[table_name]})
    suite = gx.ExpectationSuite(name=f"{table_name}_suite")
    for expectation in EXPECTATIONS[table_name]:
        suite.add_expectation(expectation)

    result = batch.validate(suite)
    return result

def summarize(table_name, result):
    failed = []
    for r in result.results:
        if not r.success:
            failed.append({
                "type": r.expectation_config.type,
                "column": r.expectation_config.kwargs.get("column"),
                "description": r.expectation_config.meta.get("description"),
                "unexpected_count": r.result.get("unexpected_count"),
                "unexpected_percent": r.result.get("unexpected_percent"),
                "examples": list(set(r.result.get("partial_unexpected_list", []))),
            })
    return {
        "table": table_name,
        "success": result.success,
        "evaluated": len(result.results),
        "failed": failed,
    }

def format_message(table_name, result):
    summary = summarize(table_name, result)
    failed = summary['failed']

    if summary['success']:
        lines = [f"{table_name}: OK ({summary['evaluated']} of {summary['evaluated']} checks passed)"]
    else:
        lines = [f"{table_name}: FAILED ({len(failed)} of {summary['evaluated']} checks failed)"]

    for item in failed:
        parts = [item['description'] or item['type']]
        count = item['unexpected_count']
        if count is not None:
            percent = item['unexpected_percent']
            percent_text = f" ({round(percent, 3)}%)" if percent is not None else ""
            parts.append(f"{count} rows{percent_text}")
        if item['examples']:
            parts.append(f"examples {item['examples']}")
        lines.append("- " + ", ".join(parts))
    return "\n".join(lines)

def build_report():
    messages = []
    for name in tables:
        result = run_checks(name)
        message = format_message(name, result)
        messages.append(message)
    return "\n\n".join(messages)

def send_message(text):
    response = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", json={"chat_id":ALLOWED_CHAT_ID, "text": text}, timeout=30)
    response.raise_for_status()

if __name__ == "__main__":
    report_text = build_report()
    print(report_text)
    send_message(report_text)