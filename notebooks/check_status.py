import pandas as pd
from src.profile_raw import load_raw

df = load_raw().sort_values("_run").drop_duplicates("unique_key", keep="last")
bad = df[df.closed_date.notna() & (df.status != "Closed")].copy()

print("By agency:")
print(bad.agency.value_counts().head(8))

print("\nBy complaint type:")
print(bad.complaint_type.value_counts().head(8))

c = pd.to_datetime(bad.closed_date, errors="coerce")
r = pd.to_datetime(bad.created_date, errors="coerce")
print("\nDays from created to closed_date:")
print(((c - r).dt.total_seconds() / 86400).describe().round(2))

print("\nSample resolution_description:")
print(bad.resolution_description.dropna().str[:90].head(5).to_string())