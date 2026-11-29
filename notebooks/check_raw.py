import pandas as pd
from src.config import RAW_DIR

df = pd.read_parquet(sorted(RAW_DIR.glob("run_*"))[-1])
print(df.shape)
print(df.columns.tolist())
print(df[["unique_key", "created_date", "closed_date", "agency", "complaint_type", "borough", "status"]].head()) 