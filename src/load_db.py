"""Step 6: load requests_clean.parquet into PostgreSQL (upsert by unique_key)."""
import logging

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from src.config import (BASE_DIR, DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT,
                        DB_USER, LOG_DIR, PROCESSED_DIR)

SCHEMA_FILE = BASE_DIR / "sql" / "01_schema.sql"
DATA_FILE = PROCESSED_DIR / "requests_clean.parquet"

LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler(LOG_DIR / "load_db.log"), logging.StreamHandler()],
)
log = logging.getLogger("load_db")


def make_url(database: str) -> URL:
    return URL.create("postgresql+psycopg2", username=DB_USER, password=DB_PASSWORD,
                      host=DB_HOST, port=int(DB_PORT), database=database)


def ensure_database() -> None:
    admin = create_engine(make_url("postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.execute(text("SELECT 1 FROM pg_database WHERE datname = :n"),
                              {"n": DB_NAME}).scalar()
        if not exists:
            conn.exec_driver_sql(f'CREATE DATABASE "{DB_NAME}"')
            log.info("Created database %s", DB_NAME)
    admin.dispose()


def main() -> None:
    if not DATA_FILE.exists():
        raise SystemExit(f"{DATA_FILE} not found. Run: python -m src.clean_spark")

    ensure_database()
    engine = create_engine(make_url(DB_NAME))

    df = pd.read_parquet(DATA_FILE)
    # Spark labelled the NYC local times as UTC. Drop the label, keep the clock values.
    for c in df.columns:
        if isinstance(df[c].dtype, pd.DatetimeTZDtype):
            df[c] = df[c].dt.tz_localize(None)
    log.info("Read %d rows, %d columns", len(df), df.shape[1])

    with engine.begin() as conn:
        conn.exec_driver_sql(SCHEMA_FILE.read_text(encoding="utf-8"))

        target = conn.execute(text(
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = 'clean' AND table_name = 'requests' "
            "ORDER BY ordinal_position")).fetchall()
        types = {name: dtype for name, dtype in target}
        unknown = [c for c in df.columns if c not in types]
        if unknown:
            raise SystemExit(f"Columns in file but not in table: {unknown}")

        df.to_sql("requests_stage", conn, schema="clean", if_exists="replace",
                  index=False, method="multi", chunksize=1000)

        cols = list(df.columns)
        col_list = ", ".join(f'"{c}"' for c in cols)
        select_list = ", ".join(f'"{c}"::{types[c]}' for c in cols)
        update_set = ", ".join(f'"{c}" = EXCLUDED."{c}"' for c in cols if c != "unique_key")
        conn.exec_driver_sql(
            f"INSERT INTO clean.requests ({col_list}) "
            f"SELECT {select_list} FROM clean.requests_stage "
            f"ON CONFLICT (unique_key) DO UPDATE SET {update_set}, loaded_at = now()"
        )
        conn.exec_driver_sql("DROP TABLE clean.requests_stage")

        total = conn.execute(text("SELECT COUNT(*) FROM clean.requests")).scalar()
        conn.execute(text("INSERT INTO clean.etl_runs (rows_in_file, rows_in_table) "
                          "VALUES (:a, :b)"), {"a": len(df), "b": total})

    log.info("Upsert done: %d rows in file, %d rows in clean.requests", len(df), total)
    engine.dispose()


if __name__ == "__main__":
    main()