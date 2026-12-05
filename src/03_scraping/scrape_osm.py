"""ดึงสถานีรถไฟฟ้าและประเภทถนนข้างกล้องจาก OpenStreetMap (Overpass API)

รันจากรากโปรเจกต์ ข้ามไฟล์ที่มีอยู่แล้ว
"""
import json
import time
from pathlib import Path

import pandas as pd
import requests

OVERPASS = "https://overpass-api.de/api/interpreter"
HEADERS = {"User-Agent": "dsde-topicK-rain-rail/1.0 (student project)"}
RAW = Path("data/external")
RAW.mkdir(parents=True, exist_ok=True)

def overpass(query: str):
    for attempt in range(6):                   # server เต็มบ่อย ให้รอแล้วลองใหม่
        r = requests.post(OVERPASS, data={"data": query}, headers=HEADERS, timeout=200)
        if r.status_code not in (429, 502, 503, 504):
            break
        wait = 15 * (attempt + 1)
        print(f"Overpass ตอบ {r.status_code} รอ {wait} วินาที", flush=True)
        time.sleep(wait)
    r.raise_for_status()
    time.sleep(1)                              # เว้นระหว่าง request ตามมารยาท
    return r.json()["elements"]

# 1) สถานี MRT (subway) และ BTS / ARL (light_rail) ในกรอบกรุงเทพและปริมณฑล
ST_FILE = RAW / "osm_stations.json"
if not ST_FILE.exists():
    Q_ST = """[out:json][timeout:60];
(
  node["railway"="station"]["station"~"^(subway|light_rail|monorail)$"](13.50,100.30,14.10,100.95);
  node["railway"="station"]["network"~"^(BTS|ARL)$|สายสีแดง"](13.50,100.30,14.10,100.95);
  // สายสีแดงบางสถานีไม่มี tag network จึงค้นด้วยชื่อ
  node["railway"~"^(station|halt)$"]["name:en"~"Lak Hok|Don Mueang|Krung Thep Aphiwat|Bang Bamru|Taling Chan"](13.50,100.30,14.10,100.95);
);
out body;"""
    stations = overpass(Q_ST)
    json.dump(stations, open(ST_FILE, "w", encoding="utf-8"), ensure_ascii=False)

# 2) ถนนที่อยู่ภายใน 30 ม. ของกล้องแต่ละตัว
ROAD_FILE = RAW / "osm_camera_road.csv"
if not ROAD_FILE.exists():
    loc = pd.read_csv("data/raw/100_cameras/cctv_info.csv", dtype={"camera_id": str},
                      usecols=["camera_id", "latitude", "longitude"], encoding="utf-8-sig")
    # ถามครบทุกกล้องในคำขอเดียว (ยิงทีละกล้อง 100 ครั้งมักโดน 502) "make sep" คั่นผลของแต่ละกล้อง
    q = "[out:json][timeout:180];" + "".join(
        f'way(around:30,{c.latitude},{c.longitude})["highway"];out tags;make sep;out;' for c in loc.itertuples())
    groups = [[]]
    for el in overpass(q):
        if el["type"] == "sep":
            groups.append([])
        else:
            groups[-1].append(el)
    assert len(groups) - 1 == len(loc), "ผลจาก Overpass ไม่ครบทุกกล้อง ให้รันใหม่"
    rows = []
    for c, ways in zip(loc.itertuples(), groups):
        hw = [w["tags"]["highway"] for w in ways if "highway" in w.get("tags", {})]
        if not hw:
            road_type = "ไม่ทราบ"
        elif any(h in {"primary", "secondary", "trunk"} for h in hw):
            road_type = "ถนนหลัก"
        else:
            road_type = "ถนนรอง"
        rows.append({"camera_id": c.camera_id,
                     "highway_tags": ",".join(sorted(set(hw))),
                     "road_type": road_type})
    pd.DataFrame(rows).to_csv(ROAD_FILE, index=False)
