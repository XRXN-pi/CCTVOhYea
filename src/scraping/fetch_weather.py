from pathlib import Path
import pandas as pd
from .fetch import *

OUT = Path("data/external/weather_hourly.csv")
CAM_INFO = Path("data/interim/camera_locations.csv")
BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

TIMEZONE = "Asia/Bangkok"
PARAMS = {
  "start_date": "2026-08-25",
  "end_date": "2026-08-31",
  "hourly": ["precipitation"],
  "timezone": TIMEZONE,
}

def main():
  camera_coords = pd.read_csv(CAM_INFO)

  weather_hourly = fetch_json(BASE_URL, params={
    "latitude": camera_coords["lat"],
    "longitude": camera_coords["lon"],
    **PARAMS,
  })

  results = [
    pd.DataFrame({
      "camera_id": camera_id,
      "timestamp": pd.Series(res["hourly"]["time"], dtype=pd.DatetimeTZDtype("s", TIMEZONE)),
      "lat": res["latitude"],
      "lon": res["longitude"],
      "precipitation": res["hourly"]["precipitation"],
    })
    for res, camera_id
    in zip(weather_hourly, camera_coords["camera_id"])
  ]

  df = pd.concat(results)
  df.to_csv(OUT, index=False)

if __name__ == "__main__":
  main()
