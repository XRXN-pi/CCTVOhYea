import pandas as pd
from fetch import *

OUT = "data/external/weather_hourly.csv"
CAM_INFO = "data/raw/100_cameras/cctv_info.csv"
BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

TIMEZONE = "Asia/Bangkok"
PARAMS = {
  "start_date": "2026-08-25",
  "end_date": "2026-08-31",
  "hourly": ["precipitation"],
  "timezone": TIMEZONE,
}

def main():
  camera_coords = pd.read_csv(CAM_INFO, usecols=["camera_id", "latitude", "longitude"])

  weather_hourly = fetch_json(BASE_URL, params={
    "latitude": camera_coords["latitude"],
    "longitude": camera_coords["longitude"],
    **PARAMS,
  })

  results = [
    pd.DataFrame({
      "camera_id": camera_id,
      "timestamp": pd.Series(res["hourly"]["time"], dtype=pd.DatetimeTZDtype("s", TIMEZONE)),
      "latitude": res["latitude"],
      "longitude": res["longitude"],
      "precipitation": res["hourly"]["precipitation"],
    })
    for res, camera_id
    in zip(weather_hourly, camera_coords["camera_id"])
  ]

  df = pd.concat(results)
  df.to_csv(OUT, index=False)

if __name__ == "__main__":
  main()
