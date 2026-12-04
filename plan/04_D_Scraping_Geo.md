# 04 — สุรสิทธิ์: Web Scraping & Geo

อ่าน `00_ภาพรวม_ทุกคนอ่านก่อน.md` ก่อน โดยเฉพาะข้อ 2 (ห่วงโซ่ส่งต่อ) และข้อ 3 (ข้อตกลงไฟล์)

## สิ่งที่ต้องส่งมอบ

- ข้อมูลจาก 3 แหล่ง ตามข้อกำหนด "อย่างน้อย 3 แหล่ง":
  1. OSM (ตำแหน่งสถานีรถไฟฟ้า และประเภทถนนของแต่ละกล้อง)
  2. Open-Meteo (ฝนรายชั่วโมง)
  3. กรมการขนส่งทางราง (ผู้โดยสารรถไฟฟ้ารายวันแยกตามสาย)
- `data/interim/camera_locations.csv` (พิกัดกล้อง 100 ตัว)
- `data/processed/cam_meta.csv` (ระยะถึงสถานี, ประเภทถนน, พิกัด)
- `common/geo.py` (ฟังก์ชัน `haversine_m` ที่ทุกคนจะใช้ร่วมกัน)
- `docs/sources.md` (URL, วันที่ดึง, วิธีดึงของทุกแหล่ง)
- สคริปต์ 4 ไฟล์ที่รันซ้ำได้
- สไลด์ 3, 4, 10 และคลิปวิดีโอ 2 นาที (ช่วง 3:00–5:00)

**ไฟล์ที่คุณเป็นเจ้าของ:** `common/geo.py`, `Step03_Scraping/build_camera_locations.py`, `Step03_Scraping/scrape_osm.py`, `Step03_Scraping/scrape_weather.py`, `Step03_Scraping/scrape_ridership.py`, `Step03_Scraping/build_cam_meta.py`, `docs/sources.md`

---

## งานแรกที่สำคัญที่สุด: สร้างพิกัดกล้องจาก cctv_info.csv

ตรวจแล้ว: `cctv_info.csv` มีคอลัมน์ `camera_id, location, location_detail, location_en, location_detail_en, latitude, longitude, ip_address, image_count` ครบ 100 แถว รหัสตรงกับโฟลเดอร์ทุกตัว พิกัดอยู่ในกรุงเทพทั้งหมด `image_count` ตรงกับจำนวนไฟล์ (ไม่ต้องใช้ `ip_address` และห้ามใส่ใน dashboard หรือสไลด์)

1. ตรวจคอลัมน์ในไฟล์ก่อนเขียนโค้ดอื่น
```python
import pandas as pd

info = pd.read_csv("data/raw/100_cameras/cctv_info.csv", dtype=str, encoding="utf-8-sig")
print(info.columns.tolist())
print(info.head(3))
```
ถ้าอ่านภาษาไทยไม่ได้ ลอง `encoding="cp874"`

2. `config.yaml` ใช้ `cctv_id_col: camera_id`, `cctv_lat_col: latitude`, `cctv_lon_col: longitude`

3. รัน `build_camera_locations.py` (โค้ดด้านล่าง) จะได้ `data/interim/camera_locations.csv`

4. อ่านรายงานที่สคริปต์พิมพ์ ถ้ามีรายการใน `folder_not_in_info`, `info_not_in_folder` หรือ `outside_bangkok` สคริปต์จะหยุดและไม่สร้างไฟล์ ให้แก้ตามสาเหตุ
   - ชื่อโฟลเดอร์ไม่ตรงรหัสกล้อง: เช็กช่องว่างและตัวพิมพ์
   - พิกัดนอกกรุงเทพ: มักเป็นละติจูดกับลองจิจูดสลับกัน


```python
"""Step 3 (ก่อนขั้นอื่น): แปลง cctv_info.csv เป็น camera_locations.csv (camera_id, lat, lon)

รัน: python Step03_Scraping/build_camera_locations.py
"""
from pathlib import Path

import pandas as pd
import yaml

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
OUT = Path("data/interim/camera_locations.csv")

# กรอบพิกัดกรุงเทพโดยประมาณ ใช้จับพิกัดที่สลับลำดับหรือผิดปกติ
BKK_LAT = (13.4, 14.1)
BKK_LON = (100.3, 100.95)


def load_locations(path: str) -> pd.DataFrame:
    info = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    return pd.DataFrame({
        "camera_id": info[CFG["cctv_id_col"]].str.strip(),
        "lat": pd.to_numeric(info[CFG["cctv_lat_col"]], errors="coerce"),
        "lon": pd.to_numeric(info[CFG["cctv_lon_col"]], errors="coerce"),
    })


def check_locations(df: pd.DataFrame, folders: set) -> dict:
    in_bkk = df["lat"].between(*BKK_LAT) & df["lon"].between(*BKK_LON)
    return {
        "rows": len(df),
        "duplicate_ids": int(df["camera_id"].duplicated().sum()),
        "missing_coords": int(df[["lat", "lon"]].isna().any(axis=1).sum()),
        "outside_bangkok": int((~in_bkk).sum()),
        "folder_not_in_info": sorted(folders - set(df["camera_id"])),
        "info_not_in_folder": sorted(set(df["camera_id"]) - folders),
    }


def main():
    folders = {p.name for p in Path(CFG["images_root"]).iterdir() if p.is_dir()}
    df = load_locations(CFG["cctv_info_path"])
    report = check_locations(df, folders)
    print(report)
    failed = any([report["duplicate_ids"], report["missing_coords"],
                  report["outside_bangkok"], report["folder_not_in_info"],
                  report["info_not_in_folder"]])
    if failed:
        raise SystemExit("ข้อมูลกล้องไม่ผ่านการตรวจ แก้ตามรายงานก่อนรันต่อ")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)


if __name__ == "__main__":
    main()
```

---

## รับจากใคร / ส่งให้ใคร

| ข้อมูล | จาก | ส่งให้ | ใช้ทำอะไร |
| --- | --- | --- | --- |
| `images_index.csv` | ไอริณ | คุณ | รู้ camera_id ทั้งหมดที่ต้องมีพิกัด |
| `cam_meta.csv` | คุณ | ไอริณ | ระยะและประเภทถนนเข้า camera_hour |
| `weather_hourly.csv` | คุณ | ไอริณ, สิรวิชญ์ | ฝนรายชั่วโมง |
| `ridership.csv` | คุณ | ไอริณ | สร้าง daily_ridership |
| `ridership.csv` + `weather` | คุณ | ณัชณิชา | ตรวจวันฝนกับวันแห้ง (ขั้นที่ 5 ข้อ 5.5 ของ ณัชณิชา) |

## แผนรายวัน

แผนเร่ง 2 วัน (ภาพรวมทั้งทีมและจุดตรวจอยู่ใน 00 ข้อ 5)

| ช่วง | งานของคุณ |
| --- | --- |
| **ศ. 4 บ่าย–คืน** | `camera_locations`, OSM, ฝน, ผู้โดยสาร, `geo.py`, `cam_meta.csv` ส่ง ไอริณ |
| **ส. 5 เช้า** | ตรวจ timezone และการ join กับ ไอริณ, `sources.md`, ช่วยนับมือ |
| **ส. 5 บ่าย–คืน** | สไลด์ 3, 4, 10 |
| **อา. 6 เช้า–บ่าย** | อัดคลิปส่ง ไอริณ |
| **อา. 6 เย็น** | ช่วยเช็กไฟล์ส่ง |

---

## ขั้นที่ 0 ส่วนของคุณ (พ. 25 – พฤ. 26)

**ฝนรายชั่วโมงของช่วงรูป** ดึงด้วยโค้ดในขั้นที่ 2 แล้วนับ
- จำนวนวันที่มีชั่วโมงฝนอย่างน้อย 3 ชั่วโมง ในช่วง 07:00–20:59
- จำนวนชั่วโมงฝนรวมทั้งช่วง (เกณฑ์ที่กลุ่มตั้งไว้คือ 30 ชั่วโมงขึ้นไป)

**ผู้โดยสารรายวัน** หาให้เจอว่ามีข้อมูลช่วงเดียวกับรูปหรือไม่ ถ้าเจอให้จด URL และรูปแบบไฟล์ลงใน `docs/sources.md` ทันที

**ตำแหน่งสถานี + กล้องใกล้/ไกล** ดึง OSM สถานี (ขั้นที่ 1) แล้วนับจำนวนกล้องที่อยู่ไม่เกิน 500 ม. กับเกินกว่า 500 ม. ถ้าต่างกันมาก ให้แจ้งทีมเพื่อพิจารณาปรับระยะ cut

ทั้งหมดนี้ส่งผลให้ทีมก่อนประชุม go/no-go วันพฤ. 26

---

## ขั้นที่ 1: OSM สถานีและประเภทถนน (ศ. 27)

สร้าง `Step03_Scraping/scrape_osm.py`

```python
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
);
out body;"""
    stations = overpass(Q_ST)
    json.dump(stations, open(ST_FILE, "w", encoding="utf-8"), ensure_ascii=False)

# 2) ถนนที่อยู่ภายใน 30 ม. ของกล้องแต่ละตัว
ROAD_FILE = RAW / "osm_camera_road.csv"
if not ROAD_FILE.exists():
    loc = pd.read_csv(Path("data/interim") / "camera_locations.csv", dtype={"camera_id": str})
    # ถามครบทุกกล้องในคำขอเดียว (ยิงทีละกล้อง 100 ครั้งมักโดน 502) "make sep" คั่นผลของแต่ละกล้อง
    q = "[out:json][timeout:180];" + "".join(
        f'way(around:30,{c.lat},{c.lon})["highway"];out tags;make sep;out;' for c in loc.itertuples())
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
```

**ตรวจผล**
- ต้องมีครบทั้ง BTS, MRT, monorail (สายเหลือง/ชมพู), ARL และสายสีแดง ถ้าสายไหนหายให้ดู tag ของสถานีนั้นใน OSM แล้วปรับ query (ทดลองรัน query ด้านบนเมื่อ 4 ธ.ค. ได้ 191 node, ชื่อไม่ซ้ำ 181 มี ARL และสายสีทองแล้ว แต่**ไม่พบ "ตลิ่งชัน" และ "บางบำหรุ"** ของสายสีแดงตะวันตก ให้เช็ก tag ใน OSM แล้วเพิ่ม)
- นับจำนวนสถานีใน `osm_stations.json` แล้วเทียบกับรายชื่อสถานี MRT และ BTS ในวิกิพีเดีย ถ้าได้น้อยกว่ามาก ให้ดู tag `network` หรือ `operator` แล้วปรับ query
- ดูว่ากล้องที่ `road_type = ไม่ทราบ` มีกี่ตัว ถ้าเยอะเกิน 10% ให้เพิ่มระยะค้นหาจาก 30 ม. เป็น 50 ม. แล้วบันทึกไว้

---

## ขั้นที่ 2: Open-Meteo ฝนรายชั่วโมง (ส. 28)

สร้าง `Step03_Scraping/scrape_weather.py`

```python
from pathlib import Path

import pandas as pd
import requests

OUT = Path("data/external/weather_hourly.csv")
OUT.parent.mkdir(parents=True, exist_ok=True)

# ช่วงจาก config: ครอบคลุมรูป (25–31 ส.ค.) และช่วงเทียบผู้โดยสาร (พ.ค.–ต.ค.)
import yaml

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
START, END = CFG["weather_start"], CFG["weather_end"]
LAT, LON = 13.7563, 100.5018                    # จุดกลางเมือง (ค่าตั้งต้น)

params = {
    "latitude": LAT, "longitude": LON,
    "start_date": START, "end_date": END,
    "hourly": "precipitation", "timezone": "Asia/Bangkok",
}
r = requests.get("https://archive-api.open-meteo.com/v1/archive",
                 params=params, timeout=60)
r.raise_for_status()

h = pd.DataFrame(r.json()["hourly"])
h["hour"] = pd.to_datetime(h["time"]).dt.tz_localize("Asia/Bangkok")
out = h[["hour", "precipitation"]].rename(columns={"precipitation": "precip_mm"})
out.to_csv(OUT, index=False)
print(len(out), "ชั่วโมง", out["hour"].min(), "ถึง", out["hour"].max())
```

**ข้อควรรู้**
- ใช้ `precipitation` (มม.) ไม่ใช่ `precipitation_probability`
- archive API มีความล่าช้าหลายวัน ถ้าช่วงรูปที่มีล่าสุดยังไม่มีข้อมูล ให้เปลี่ยนไปใช้ `https://api.open-meteo.com/v1/forecast` พร้อมพารามิเตอร์ `past_days` (สูงสุด 92 วัน)
- ข้อมูลเป็นฝนระดับเมือง (จุดเดียว) ไม่ใช่ระดับกล้อง ต้องเขียนเป็นข้อจำกัดในรายงาน
- ถ้าเวลาเหลือ ดึงหลายจุดในเมือง (เช่น 4 มุม) แล้วบันทึกเป็นคนละคอลัมน์ ให้ ไอริณ เลือกจุดที่ใกล้กล้องที่สุดใน 04 (เขียนเป็นส่วนเสริม ไม่บังคับ)

---

## ขั้นที่ 3: ผู้โดยสารรถไฟฟ้ารายวัน (ส. 28 – อา. 29)

**3.1 แหล่งข้อมูล (ตรวจแล้ว 4 ธ.ค.)** ชุด "ปริมาณผู้โดยสารในระบบขนส่งทางราง" ของกรมการขนส่งทางราง

- หน้าชุดข้อมูล: https://datagov.mot.go.th/dataset/stat_pass_rail
- ไฟล์รายวัน: `daily_passenger.csv` มีข้อมูล 1 ต.ค. 2022 ถึง 30 พ.ย. 2026
- คอลัมน์: `No.,Date,Organization,Number_Passenger,Note` โดย `Date` เป็น `d/m/yyyy` และ `Number_Passenger` มี comma
- ค่า Organization (9 ค่า ตรวจจากไฟล์จริงแล้ว): `SRT`, `ARL`, `Red Line`, `MRT Blue Line`, `MRT Purple Line`, `MRT Yellow Line`, `MRT Pink Line`, `BTS Green Line`, `BTS Gold Line`
- **ตัด `SRT` และ `Red Line` ออกจากผลหลัก** (`ridership_exclude` ใน `config.yaml`) SRT = รถไฟทางไกล, Red Line = ชานเมือง ทั้งสองไม่ใช่รถไฟฟ้าในเขตที่กล้องตั้งอยู่ เหลือ 7 สายในเมือง
- เขียนชื่อสายให้ตรงตัวอักษรเป๊ะ ถ้าสะกดต่างจากนี้ การตัดสายจะไม่ทำงานและ**จะไม่มี error แจ้ง**

**3.2 สคริปต์** เรียก CKAN API หา URL ล่าสุดก่อนดาวน์โหลด นับเป็นแหล่ง API

> **ทดลองเรียกแล้ว 4 ธ.ค. ใช้ได้ทั้งคู่ (HTTP 200)**
> `https://datagov.mot.go.th/api/3/action/package_show?id=stat_pass_rail`
> `https://data.go.th/api/3/action/package_show?id=stat_pass_rail`
> ทั้งสองพอร์ทัลคืนชุดเดียวกัน (7 resources, UUID `6b47ab28-…` ของ drt.gdcatalog.go.th)
> ไฟล์ที่ดึงมาแล้วอยู่ที่ `data/external/ridership_raw.csv` (13,037 แถว, 1 ต.ค. 2022 – 30 พ.ย. 2026, ครบ 184 วันในช่วง พ.ค.–ต.ค. 2026)
> **ยังต้องเขียนสคริปต์เอง** เพราะเกณฑ์ให้คะแนนดูที่โค้ด ไม่ใช่ไฟล์ผลลัพธ์

```python
from io import StringIO
from pathlib import Path

import pandas as pd
import requests

OUT = Path("data/external/ridership.csv")
API = "https://datagov.mot.go.th/api/3/action/package_show"
FALLBACK = ("https://drt.gdcatalog.go.th/dataset/6b47ab28-60ac-400f-a977-7baabe888303/"
            "resource/8a8d53fc-0c9c-4301-a354-8529bf487ceb/download/daily_passenger.csv")


def find_url() -> str:
    try:
        r = requests.get(API, params={"id": "stat_pass_rail"}, timeout=60)
        r.raise_for_status()
        return next(x["url"] for x in r.json()["result"]["resources"]
                    if x["url"].endswith("daily_passenger.csv"))
    except Exception as e:
        print("เรียก API ไม่สำเร็จ ใช้ URL สำรอง:", e)
        return FALLBACK


LOCAL = Path("data/external/daily_passenger.csv")


def load_raw() -> bytes:
    """ดาวน์โหลดจากเว็บ ถ้าเชื่อมไม่ได้ (เช่นรันบน Colab) ใช้ไฟล์ที่วางไว้ในเครื่อง"""
    try:
        r = requests.get(find_url(), timeout=60)
        r.raise_for_status()
        LOCAL.parent.mkdir(parents=True, exist_ok=True)
        LOCAL.write_bytes(r.content)
        return r.content
    except requests.RequestException as e:
        if not LOCAL.exists():
            raise SystemExit(f"เชื่อมเว็บไม่ได้ ให้ดาวน์โหลด daily_passenger.csv ด้วยเบราว์เซอร์ไปไว้ที่ {LOCAL} ({e})")
        print("เชื่อมเว็บไม่ได้ ใช้ไฟล์ในเครื่อง", LOCAL)
        return LOCAL.read_bytes()


df = pd.read_csv(StringIO(load_raw().decode("utf-8-sig")), dtype=str)

out = pd.DataFrame({
    "date": pd.to_datetime(df["Date"], format="%d/%m/%Y", errors="coerce"),
    "line": df["Organization"].str.strip(),
    "passengers": pd.to_numeric(df["Number_Passenger"].str.replace(",", ""), errors="coerce"),
}).dropna().drop_duplicates(["date", "line"])
out.to_csv(OUT, index=False)
print(out.groupby("line")["date"].agg(["min", "max", "size"]))
```

**กฎของข้อมูล**
- `date` เป็นวันที่ล้วน ไม่มีเวลาและไม่มี timezone
- `line` ใช้ชื่อตามไฟล์ต้นทาง (เช่น `BTS Green Line`, `MRT Blue Line`) ห้ามมีชื่อซ้ำคนละแบบ
- ห้ามมีวันซ้ำในสายเดียวกัน

---

## ขั้นที่ 4: ระยะถึงสถานีและ `cam_meta.csv` (อา. 29)

**4.1 สร้าง `common/geo.py`** ฟังก์ชันนี้ไฟล์เดียวใช้ร่วมกันทั้งทีม

```python
import numpy as np

def haversine_m(lat1, lon1, lat2, lon2):
    """ระยะทางบนผิวโลกเป็นเมตร รองรับ numpy array และ broadcasting"""
    R = 6371000
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))
```

**4.2 สร้าง `Step03_Scraping/build_cam_meta.py`**

```python
import json
from pathlib import Path

import pandas as pd

from common.geo import haversine_m

RAW = Path("data/external")
OUT = Path("data/processed/cam_meta.csv")
OUT.parent.mkdir(parents=True, exist_ok=True)

loc = pd.read_csv(Path("data/interim") / "camera_locations.csv", dtype={"camera_id": str})
road = pd.read_csv(RAW / "osm_camera_road.csv", dtype={"camera_id": str})
st = pd.DataFrame(json.load(open(RAW / "osm_stations.json", encoding="utf-8")))
st["name"] = st["tags"].apply(lambda t: t.get("name", "ไม่ระบุชื่อ"))

# ระยะจากทุกกล้องถึงทุกสถานี → รูปร่าง (จำนวนกล้อง, จำนวนสถานี)
dist = haversine_m(loc["lat"].values[:, None], loc["lon"].values[:, None],
                   st["lat"].values[None, :], st["lon"].values[None, :])
nearest = dist.argmin(axis=1)

out = loc.copy()
out["dist_m"] = dist.min(axis=1).round(1)
out["nearest_station"] = st["name"].values[nearest]
out = out.merge(road[["camera_id", "road_type"]], on="camera_id", how="left")
out["road_type"] = out["road_type"].fillna("ไม่ทราบ")
out.to_csv(OUT, index=False)
print(out["dist_m"].describe())
```

**ตรวจ cam_meta ก่อนส่งให้ ไอริณ**
- มีกล้อง 100 แถว ไม่มี camera_id ซ้ำ
- `dist_m` ทุกค่าไม่เกิน 3,000 ม. ถ้าเกินให้ดูว่าเป็นกล้องนอกพื้นที่หรือ OSM ขาดสถานีไหน
- คอลัมน์ `road_type` ไม่มีค่าว่าง

---

## ขั้นที่ 5: ตรวจข้อมูลก่อนส่ง (จ. 30 – อ. 1)

| สิ่งที่ตรวจ | วิธี | เกณฑ์ผ่าน |
| --- | --- | --- |
| camera_id ตรงกับโฟลเดอร์รูป | เทียบ `camera_locations.csv` กับ `images_index.csv` | ตรงทุกตัว |
| timezone ของฝน | เปิด `weather_hourly.csv` ดูตัวอย่าง 3 แถว | มีเขตเวลา `+07:00` |
| ฝนครอบคลุมช่วงรูป | เทียบค่า `hour` ต่ำสุดและสูงสุดกับช่วงรูป | ครอบคลุมทั้งหมด |
| ผู้โดยสารไม่มีวันว่างหรือค่าติดลบ | `df.isna().sum()` และ `(passengers < 0).sum()` | ไม่มี |
| ชื่อสายผู้โดยสารสม่ำเสมอ | `ridership["line"].unique()` | ไม่มีชื่อซ้ำ |

---

## ขั้นที่ 6: sources.md และสไลด์ (พ. 2 – พฤ. 3)

`docs/sources.md` ใช้ตารางนี้

| แหล่ง | URL | วิธีดึง | วันที่ดึง | ไฟล์ที่ได้ | ข้อจำกัด |
| --- | --- | --- | --- | --- | --- |
| OSM Overpass | overpass-api.de | API | | `osm_stations.json`, `osm_camera_road.csv` | ความครบของ tag |
| Open-Meteo | open-meteo.com | API | | `weather_hourly.csv` | ฝนระดับเมือง ไม่ใช่ระดับกล้อง |
| กรมการขนส่งทางราง | https://datagov.mot.go.th/dataset/stat_pass_rail | CKAN API + CSV | | `ridership.csv` | รายวัน รายผู้ให้บริการ/สาย ไม่ใช่รายสถานีหรือรายชั่วโมง |
| พิกัดกล้อง | โฟลเดอร์ 100_cameras (`cctv_info.csv`) | ไฟล์จากโจทย์ | | `camera_locations.csv` | ดึงคอลัมน์รหัสและพิกัดจากไฟล์นี้ |

**สไลด์ที่คุณทำ**
- **สไลด์ 3 (ข้อมูล):** ตารางเดียวสรุป 100 กล้อง, 61,319 รูป (ใช้ได้ ~60,815), 25–31 ส.ค. 2026, ช่วงวันที่, และ 3 แหล่ง
- **สไลด์ 4 (Web scraping):** แต่ละแหล่งมี ที่มา / วิธีดึง / ได้อะไร เป็นกล่องละ 1 แหล่ง
- **สไลด์ 10 (ผู้โดยสาร):** กราฟวันฝนกับวันแห้งแยกสาย ตัวเลขมาจาก ณัชณิชา ส่วนคุณรับผิดชอบการทำกราฟและการจัดหน้า

---

## ขั้นที่ 7: clean run และคลิป 2 นาที (ศ. 4 – ส. 5)

**Clean run:** ย้าย `data/external/` ออกไปไว้ที่อื่นชั่วคราว แล้วรัน scraper ทั้งหมดใหม่ ดูว่าได้ไฟล์เหมือนเดิมทุกไฟล์ ตัวเลขควรตรงกันหรือใกล้เคียงมาก ถ้าไม่ตรงให้บันทึกเหตุผลใน `sources.md`

**สคริปต์คลิป 2 นาที (ช่วง 3:00–5:00)**
1. (0:00–0:20) ข้อมูลเราไม่ได้มีแค่รูป แต่เราดึงข้อมูลจาก 3 แหล่งเพิ่ม
2. (0:20–1:00) แต่ละแหล่งคืออะไร ดึงมาอย่างไร (แสดงโค้ดสั้นๆ 10 วินาที)
3. (1:00–1:40) ปัญหาที่เจอและวิธีแก้ เช่น timezone, พิกัด, ข้อมูลผู้โดยสารที่ไม่ตรงช่วง
4. (1:40–2:00) ข้อจำกัดของแต่ละแหล่ง ที่ส่งผลต่อการตีความ

---

## ถ้าเจอปัญหา

| อาการ | แก้ |
| --- | --- |
| Overpass ตอบ 429 หรือ 504 | รอ 60 วินาทีแล้วรันใหม่ สคริปต์ข้ามไฟล์ที่มีแล้ว จึงไม่ต้องดึงซ้ำ |
| ได้สถานีน้อยกว่าที่คาด | ตรวจ tag `network` หรือ `operator` ปรับ query ใหม่ |
| Open-Meteo ไม่มีข้อมูลช่วงท้าย | เปลี่ยนไปใช้ endpoint forecast พร้อม `past_days` |
| `camera_id` ไม่ตรงกับโฟลเดอร์ | อ่านด้วย `dtype=str` และเทียบตัวพิมพ์เล็กใหญ่ |
| `KeyError: 'lat'` ตอนอ่าน OSM | ใช้ `pd.DataFrame(json)` แล้วตรวจว่าเป็น node ไม่ใช่ way |

---

## Checklist ก่อนส่งงาน

- [ ] `camera_locations.csv` มี 100 แถว และ camera_id ตรงกับโฟลเดอร์รูปทุกตัว
- [ ] `osm_stations.json` และ `osm_camera_road.csv` ครบ
- [ ] `weather_hourly.csv` ครอบคลุมช่วงรูปทั้งหมด
- [ ] `ridership.csv` มีคอลัมน์ `date, line, passengers` ไม่มีวันซ้ำในสายเดียวกัน
- [ ] `cam_meta.csv` มี 100 แถว `dist_m` ไม่เกิน 3,000 ม.
- [ ] `docs/sources.md` ครบ 4 แถว (3 แหล่ง + พิกัด)
- [ ] สไลด์ 3, 4, 10 พร้อม และคลิป 2 นาทีส่งให้ ไอริณ แล้ว
