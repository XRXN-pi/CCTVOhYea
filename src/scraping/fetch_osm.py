from pathlib import Path
import pandas as pd
from .fetch import *

CAM_INFO = Path("data/interim/camera_locations.csv")
OUT = Path("data/external/osm_camera_road.csv")

FEATURE_DIST = 30

def main():
  if OUT.exists(): return
  cam_info = pd.read_csv(CAM_INFO)

  query = "".join(f'way(around:30,{c.lat},{c.lon})["highway"];out tags;make sep;out;' for c in cam_info.itertuples())
  elems = fetch_overpass(query)
  tags = [[]]
  for el in elems:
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

if __name__ == "__main__":
  main()
