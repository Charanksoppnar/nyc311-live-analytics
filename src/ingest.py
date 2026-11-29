""" Step 3: incremental ingestion of NYC 311 data from the Socrata API."""
import argparse
import json
import logging 
import time
from datetime import datetime, timedelta

import requests
import pandas as pd

from src.config import API_URL, APP_TOKEN, LOG_DIR, RAW_DIR

PAGE_SIZE = 50_000
OVERLAP = timedelta(days=1)
FMT = "%y-%m-%dT%H:%M:%S"
STATE_FILE = RAW_DIR / "_state.json"

LOG_DIR.mkdir(exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler(LOG_DIR / "ingest.log"), logging.StreamHandler()], 
)
log = logging.getLogger("ingest")

def get_watermark(days: int) -> datetime:
    """State point: last run's watermark(minus overlap) or 'days' ago on first run."""
    if STATE_FILE.exists(): 
        last = datetime.fromisoformat(json.loads(STATE_FILE.read_text())["watermark"])
        log.info("Incremental run, last watermark %s", last)
        return last -OVERLAP
    log.info("First run, loading last %d days", days)
    return datetime.now() - timedelta(days=days)

def fetch_page (where : str, offset : int, retries: int = 3) -> list:
    headers = {"X-App-Token": APP_TOKEN} if APP_TOKEN else{}
    params = {"$where": where, "$order": ":id","$limit": PAGE_SIZE, "$offset": offset}
    for attempt in range(1, retries +1):
        try:
            resp = requests.get(API_URL, params=params, headers=headers, timeout=120)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            log.warning("Attempt %d failed: %s", attempt, exc)
            time.sleep(5 * attempt)
    raise RuntimeError("API failed after retries")

def run(days: int) -> None:
    start = get_watermark(days).isoformat(timespec="seconds")
    if STATE_FILE.exists():
        where = f"created_date > '{start}' OR closed_date > '{start}'"
    else:
        where = f"created_date > '{start}'"
    run_dir = RAW_DIR / f"run_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}"
    run_dir.mkdir()

    offset, part, total = 0,0,0
    newest = None
    while True:
       rows = fetch_page(where, offset)
       if not rows:
           break
       df = pd.DataFrame(rows).astype("string") # keep raw as text, clean in Step 5
       part += 1
       df.to_parquet(run_dir / f"part_{part:04d}.parquet", index=False)
       
       now = datetime.now()
       for col in ("created_date", "closed_date"):
            if col in df.columns:
                dates = pd.to_datetime(df[col], errors="coerce")
                m = dates[dates <= now].max()  # ignore future dates (bad source data)
                if pd.notna(m) and (newest is None or m > newest):
                    newest = m
                    
       total += len(df)
       log.info("Part %d saved, %d rows so far", part, total)
       if len(rows) < PAGE_SIZE:
            break
       offset += PAGE_SIZE

    if total == 0:
        log.info("No new data")
        run_dir.rmdir()
        return

    STATE_FILE.write_text(json.dumps({"watermark": newest.isoformat(timespec="seconds")}))
    log.info("Done: %d rows in %s, new watermark %s", total, run_dir.name, newest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7, help="history to load on first run")
    run(parser.parse_args().days)