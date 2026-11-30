"""Step 5: clean raw NYC 311 data with PySpark -> data/processed/requests_clean.parquet"""
import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

import pandas as pd
import pyarrow.parquet as pq
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType

from src.config import PROCESSED_DIR, RAW_DIR

OUT_FILE = PROCESSED_DIR / "requests_clean.parquet"

KEEP = [
    "unique_key", "created_date", "closed_date", "due_date",
    "resolution_action_updated_date", "agency", "agency_name", "complaint_type",
    "descriptor", "location_type", "incident_zip", "city", "borough",
    "community_board", "council_district", "police_precinct",
    "open_data_channel_type", "status", "resolution_description",
    "latitude", "longitude",
]
TS_COLS = ["created_date", "closed_date", "due_date", "resolution_action_updated_date"]


def flag(cond):
    """Boolean flag that is False instead of null."""
    return F.coalesce(cond, F.lit(False))


def read_raw(spark):
    """Read raw parquet runs with pandas (avoids Hadoop native IO on Windows)."""
    frames = []
    for run in sorted(p for p in RAW_DIR.glob("run_*") if p.is_dir()):
        d = pd.read_parquet(run)
        for c in KEEP:
            if c not in d.columns:
                d[c] = None
        d = d[KEEP].astype(object)
        d = d.where(d.notna(), None)
        d["_run"] = run.name
        frames.append(d)
    if not frames:
        raise SystemExit(f"No run folders under {RAW_DIR}. Run: python -m src.ingest")
    pdf = pd.concat(frames, ignore_index=True)
    schema = StructType([StructField(c, StringType(), True) for c in KEEP + ["_run"]])
    return spark.createDataFrame(pdf, schema=schema)


def main() -> None:
    spark = (
        SparkSession.builder.appName("nyc311-clean")
        .master("local[*]")
        .config("spark.driver.memory", "4g")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.ansi.enabled", "false")
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    raw = read_raw(spark)
    n_raw = raw.count()

    # ---- rule 1: keep the latest version of each request ----
    w = Window.partitionBy("unique_key").orderBy(F.col("_run").desc())
    df = raw.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").select(*KEEP)

    # ---- rules 2, 3: types ----
    for c in TS_COLS:
        df = df.withColumn(c, F.col(c).cast("timestamp"))
    for c in ("latitude", "longitude"):
        df = df.withColumn(c, F.col(c).cast("double"))

    # ---- rules 4, 5: bad closed dates ----
    now = F.current_timestamp()
    df = (
        df.withColumn("closed_in_future", flag(F.col("closed_date") > now))
        .withColumn("closed_before_created", flag(F.col("closed_date") < F.col("created_date")))
        .withColumn("is_invalid_closed_date", F.col("closed_in_future") | F.col("closed_before_created"))
        .withColumn(
            "closed_date",
            F.when(F.col("closed_in_future"), F.lit(None).cast("timestamp")).otherwise(F.col("closed_date")),
        )
    )

    # ---- rules 6, 7: consistent labels ----
    for c in ("borough", "agency", "complaint_type"):
        df = df.withColumn(c, F.upper(F.trim(F.col(c))))
    df = df.withColumn(
        "borough",
        F.when(F.col("borough").isNull() | (F.col("borough") == "UNSPECIFIED"), "UNKNOWN")
        .otherwise(F.col("borough")),
    )

    # ---- rules 8, 9, 10, 11: derived columns ----
    df = (
        df.withColumn("is_closed", flag(F.col("status") == "Closed"))
        .withColumn("status_conflict", flag(F.col("closed_date").isNotNull() & ~F.col("is_closed")))
        .withColumn("has_coordinates", flag(F.col("latitude").isNotNull() & F.col("longitude").isNotNull()))
        .withColumn(
            "valid_resolution",
            F.col("is_closed") & F.col("closed_date").isNotNull() & ~F.col("is_invalid_closed_date"),
        )
        .withColumn(
            "resolution_days",
            F.when(
                F.col("valid_resolution"),
                (F.unix_timestamp("closed_date") - F.unix_timestamp("created_date")) / 86400,
            ),
        )
        .withColumn("is_within_7_days", F.when(F.col("valid_resolution"), F.col("resolution_days") <= 7))
        .withColumn("created_day", F.to_date("created_date"))
        .withColumn("created_month", F.date_format("created_date", "yyyy-MM"))
        .withColumn("created_dow", F.date_format("created_date", "E"))
        .withColumn("created_hour", F.hour("created_date"))
    )

    # ---- quality summary ----
    s = df.agg(
        F.count("*").alias("rows"),
        F.countDistinct("unique_key").alias("unique_keys"),
        F.sum(F.col("created_date").isNull().cast("int")).alias("null_created"),
        F.sum(F.col("closed_in_future").cast("int")).alias("closed_in_future"),
        F.sum(F.col("closed_before_created").cast("int")).alias("closed_before_created"),
        F.sum(F.col("status_conflict").cast("int")).alias("status_conflict"),
        F.sum((~F.col("has_coordinates")).cast("int")).alias("no_coordinates"),
        F.sum((F.col("borough") == "UNKNOWN").cast("int")).alias("borough_unknown"),
        F.sum(F.col("valid_resolution").cast("int")).alias("valid_resolution"),
        F.round(F.avg("resolution_days"), 2).alias("avg_resolution_days"),
    ).first()
    print(f"\nRaw rows read: {n_raw:,}")
    for k, v in s.asDict().items():
        print(f"{k:24s}{v:,}" if isinstance(v, int) else f"{k:24s}{v}")
    assert s["rows"] == s["unique_keys"], "duplicate unique_key left after cleaning"

    # ---- write one parquet file (pyarrow, so no Hadoop/winutils needed) ----
    df = df.drop("closed_in_future", "closed_before_created")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    try:
        pq.write_table(df.toArrow(), OUT_FILE)
    except AttributeError:  # older PySpark without toArrow()
        df.toPandas().to_parquet(OUT_FILE, index=False)
    print(f"\nWritten: {OUT_FILE}")
    spark.stop()


if __name__ == "__main__":
    main()