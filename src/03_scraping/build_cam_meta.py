# รวมพิกัดกล้อง + พิกัดสถานี + ประเภทถนน เป็น cam_meta.csv

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo import haversine_m  # noqa: E402

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
EXT = Path("data/external")
OUT = Path("data/processed/cam_meta.csv")
STATIONS_JSON = EXT / "osm_stations.json"  # สร้างโดย scrape_osm.py


def main():
    # อ่านเฉพาะ 3 คอลัมน์ ไม่เอา ip_address ออกไปกับผลลัพธ์
    cols = [CFG["cctv_id_col"], CFG["cctv_lat_col"], CFG["cctv_lon_col"]]
    cam = pd.read_csv(CFG["cctv_info_path"], usecols=cols, dtype={cols[0]: str}, encoding="utf-8-sig")
    cam = cam[cols].set_axis(["camera_id", "lat", "lon"], axis=1)

    raw = json.load(open(STATIONS_JSON, encoding="utf-8"))
    st = pd.DataFrame([{"station": e["tags"].get("name", "ไม่ระบุชื่อ"),
                        "latitude": e["lat"], "longitude": e["lon"]} for e in raw])

    dist = haversine_m(cam["lat"].values[:, None], cam["lon"].values[:, None],
                       st["latitude"].values[None, :], st["longitude"].values[None, :])
    cam["dist_m"] = dist.min(axis=1).round(1)
    cam["nearest_station"] = st["station"].values[dist.argmin(axis=1)]

    road = pd.read_csv(EXT / "osm_camera_road.csv", dtype={"camera_id": str})
    cam = cam.merge(road[["camera_id", "road_type"]], on="camera_id", how="left")
    cam["road_type"] = cam["road_type"].fillna("ไม่ทราบ")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    cam.to_csv(OUT, index=False)

    near = int((cam["dist_m"] <= CFG["near_cut_m"]).sum())
    print({"cameras": len(cam), "stations_used": len(st), "near": near, "far": len(cam) - near, "dist_max_m": float(cam["dist_m"].max())})


if __name__ == "__main__":
    main()
