"""Step 4: profile the raw NYC 311 data and write docs/profiling_report.md"""

import pandas as pd
from sqlalchemy import true

from src.config import BASE_DIR, RAW_DIR

REPORT = BASE_DIR / "docs" / "profiling_report.md"

def load_raw() -> pd.DataFrame:
    runs = sorted(p for p in RAW_DIR.glob("run_*") if p.is_dir())
    if not runs:
        raise SystemExit(f"No run folders under {RAW_DIR}. Run: python -m src.ingest")
    frames = []
    for run in runs:
        d = pd.read_parquet(run)
        d["_run"] = run.name
        frames.append(d)
    return pd.concat(frames, ignore_index=True)

def md_table(df: pd.DataFrame) -> str:
    df =df.reset_index()
    head = "| " + " | ".join(map(str, df.columns)) + " | "
    sep = " | " + "---|" * len(df.columns)
    rows = [" |" + "|".join(map(str,r )) + " | " for r in df.itertuples(index=False)]
    return "\n".join([head, sep, *rows])

def main() -> None:
    raw = load_raw()
    # keep the latest version of each request ( later runs overwrite earlier ones)
    df = raw.sort_values("_run").drop_duplicates("unique_key", keep="last").copy()
    n = len(df)
    now = pd.Timestamp.now()

    created = pd.to_datetime(df["created_date"], errors="coerce")
    closed = pd.to_datetime(df["closed_date"], errors="coerce")
    lat = pd.to_numeric(df["latitude"], errors="coerce")
    lon = pd.to_numeric(df["longitude"], errors="coerce")
    zip_ = df["incident_zip"]

    # ---- data quality checks ----
    checks = {
        "created_date missing or unparseable" : created.isna(),
        "created_date in the future" : created > now,
        "closed_date in future" : closed > now,
        "closed_date before created_date" : closed < created,
        "status Closed but closed_date missing" : (df["status"] == "Closed") & closed.isna(),
        "closed_date present but status not Closed" : (df["status"] != "Closed") & closed.notna(),
        "borough is Unspecified" : df["borough"] == "Unspecified",
        "incident_zip not 5 digits": zip_.notna() & ~zip_.fillna("").str.fullmatch(r"\d{5}"),
        "coordinates missing": lat.isna() | lon.isna(),
        "coordinates outside NYC": lat.notna() & ~(lat.between(40.4, 41.0) & lon.between(-77.3, -73.6)),
    }
    qc = pd.DataFrame(
        {"rows": {k: int(v.sum()) for k, v in checks.items()}}
    )
    qc["pct"] = (qc["rows"] / n * 100).round(2)
    qc.index.name = "check"

    # ---- nulls and distinct values per column ----
    cols = pd.DataFrame(
        {"null_pct": (df.drop(columns="_run").isna().mean() * 100).round(1),
         "distinct": df.drop(columns="_run").nunique()}
    ).sort_values("null_pct", ascending=False)
    cols.index.name = "column"

    # ---- resolution time (valid closed requests only) ----
    days = (closed - created).dt.total_seconds() / 86400
    valid = days[(days >= 0) & (closed <= now)]
    stats = valid.describe().round(2).to_frame("resolution_days")
    over7 = round((valid > 7).mean() * 100, 1)

    def top(col, k=10):
        t = df[col].value_counts(dropna=False).head(k).to_frame("rows")
        t["pct"] = (t["rows"] / n * 100).round(1)
        t.index.name = col
        return t

    lines = [
        "# Raw Data Profiling Report",
        f"\nGenerated: {now:%Y-%m-%d %H:%M}",
        f"\n- Rows loaded across all runs: **{len(raw):,}**",
        f"- Unique requests (after keeping latest version): **{n:,}**",
        f"- Duplicate rows across runs: **{len(raw) - n:,}**",
        f"- Columns: **{raw.shape[1] - 1}**",
        f"- created_date range: {created.min()} to {created[created <= now].max()}",
        "\n## Data quality checks",
        md_table(qc),
        "\n## Null % and distinct values per column",
        md_table(cols),
        "\n## Resolution time in days (valid closed requests)",
        md_table(stats),
        f"\nShare of closed requests taking more than 7 days: **{over7}%**",
        "\n## Status", md_table(top("status")),
        "\n## Borough", md_table(top("borough")),
        "\n## Top agencies", md_table(top("agency")),
        "\n## Top complaint types", md_table(top("complaint_type", 15)),
        "\n## Channel", md_table(top("open_data_channel_type")),
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report written to {REPORT}\n")
    print(qc.to_string())
    print(f"\nUnique requests: {n:,} | >7 days: {over7}%")


if __name__ == "__main__":
    main()