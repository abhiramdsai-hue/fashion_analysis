
from pathlib import Path
import pandas as pd

data_folder = Path("data")

for file in data_folder.rglob("*.parquet"):
    print("\n" + "=" * 60)
    print("FILE:", file.name)

    df = pd.read_parquet(file)

    print("Rows:", len(df))
    print("Columns:", list(df.columns))
    print(df.head(3))
