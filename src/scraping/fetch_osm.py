import time
from pathlib import Path
import pandas as pd
from .fetch import *

CAM_INFO = Path("data/interim/camera_locations.csv")
OUT = Path("data/external/osm_camera_road.csv")

OVERPASS_BASE = "https://overpass-api.de/api/interpreter"

FEATURE_DIST = 30

def main():
  if OUT.exists(): return
  cam_info = pd.read_csv(CAM_INFO)

  query = "[out:json];" + "".join(f'way(around:30,{c.lat},{c.lon})["highway"];out tags;make sep;out;' for c in cam_info.itertuples())
  res = fetch_overpass(query)
  tags = [[]]
  for el in res["elements"]:
    if el["type"] == "sep":
      tags.append([])
    else:
      tags[-1].append(el)
  rows = []
  for ways in tags:
    hw = [w["tags"]["highway"] for w in ways if "highway" in w.get("tags", {})]
    if not hw:
      road_type = "ไม่ทราบ"
    elif any(h in {"primary", "secondary", "trunk"} for h in hw):
      road_type = "ถนนหลัก"
    else:
      road_type = "ถนนรอง"
    rows.append({
      "highway_tags": ",".join(sorted(set(hw))),
      "road_type": road_type
    })
  cam_info = cam_info.join(pd.DataFrame(rows))

  cam_info.drop(columns=["lat", "lon"]).to_csv(OUT, index=False)

def fetch_overpass(query: str):
  wait = 10
  for attempt in range(6):                   # server เต็มบ่อย ให้รอแล้วลองใหม่
    res = fetch_base(OVERPASS_BASE, method="POST", data=f"data={query}")
    if res.status_code == 200:
      return res.json()
    print(f"Overpass returned {res.status_code}, waiting {wait}s")
    time.sleep(wait)
    wait *= 2
  res.raise_for_status()

if __name__ == "__main__":
  main()
