"""Step 7: run every query in sql/03_analysis.sql and save each result as reports/csv/<name>.csv"""
import argparse
import re

import pandas as pd
from sqlalchemy import create_engine, text

from src.config import BASE_DIR, DB_NAME
from src.load_db import make_url

SQL_FILE = BASE_DIR / "sql" / "03_analysis.sql"
OUT_DIR = BASE_DIR / "reports" / "csv"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--show", help="print the full result of one query by name")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    engine = create_engine(make_url(DB_NAME))
    parts = re.split(r"^-- name:\s*(\w+)\s*$", SQL_FILE.read_text(encoding="utf-8"), flags=re.M)

    for name, sql in zip(parts[1::2], parts[2::2]):
        df = pd.read_sql(text(sql), engine)
        df.to_csv(OUT_DIR / f"{name}.csv", index=False)
        print(f"{name:28s}{len(df):>6} rows")
        if args.show == name:
            print(df.to_string(index=False))
            print()
    engine.dispose()


if __name__ == "__main__":
    main()