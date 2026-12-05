from pathlib import Path
import pandas as pd
from .fetch import *

OUT = Path("data/external/ridership.csv")
METADATA_URL = "https://data.go.th/api/3/action/package_show?id=stat_pass_rail"

def main():
  metadata = fetch_json(METADATA_URL)
  resources: list = metadata["result"]["resources"]
  daily_ridership_url = next(res["url"] for res in resources if res["url"].endswith("daily_passenger.csv"))
  daily_ridership = pd.read_csv(
    fetch_io(daily_ridership_url),
    usecols=["Date", "Organization", "Number_Passenger"],
    parse_dates=["Date"],
    date_format="%d/%m/%Y",
  )
  daily_ridership["Number_Passenger"] = daily_ridership["Number_Passenger"].str.strip().str.replace(",", "").replace("-", pd.NA).astype(int, errors="ignore")
  daily_ridership.to_csv(OUT, index=False)

if __name__ == "__main__":
  main()
