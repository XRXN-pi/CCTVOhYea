# 01 — ไอริณ: Architect & Data Engineering

อ่าน `00_ภาพรวม_ทุกคนอ่านก่อน.md` ก่อน โดยเฉพาะข้อ 3 (ข้อตกลงไฟล์) เพราะทุกไฟล์ในโปรเจกต์ต้องเข้ากับสัญญานี้

## สิ่งที่ต้องส่งมอบ

- repo พร้อมโครงสร้าง, `.gitignore`, `config.yaml`, `Makefile`, `README.md`
- `Step01_Index_Images/index_images.py`: สร้าง `images_index.csv` และ cleaning รูป
- `Step04_Clean_Join/clean_join.py`: สร้าง `camera_hour.parquet` และ `daily_ridership.parquet`
- `docs/data_quality.md`, `docs/pipeline.mmd`
- รวมสไลด์ทั้งกลุ่มเป็น master file และ export เป็น PDF
- ส่งงานทั้งหมด (ข้อ 9 ใน 00)

**ไฟล์ที่คุณเป็นเจ้าของ:** `config.yaml`, `Makefile`, `README.md`, `.gitignore`, `Step01_Index_Images/index_images.py`, `Step04_Clean_Join/clean_join.py`, `docs/data_quality.md`, `docs/pipeline.mmd`

## รับจากใคร / ส่งให้ใคร

| ข้อมูล | จาก | คุณใช้ทำอะไร |
| --- | --- | --- |
| `images_index.csv` | ตัวคุณเอง | ส่งให้ สิรวิชญ์ |
| `detections.csv` | สิรวิชญ์ | join เป็น camera_hour |
| `cam_meta.csv` | สุรสิทธิ์ | ระยะถึงสถานีและประเภทถนน |
| `weather_hourly.csv` | สุรสิทธิ์ | ฝนรายชั่วโมง |
| `ridership.csv` | สุรสิทธิ์ | สร้าง daily_ridership |
| `camera_hour.parquet` | ตัวคุณเอง | ส่งให้ ณัชณิชา |
| `daily_ridership.parquet` | ตัวคุณเอง | ส่งให้ ณัชณิชา และ วัตตะนะ |

## แผนรายวัน

แผนเร่ง 2 วัน (ภาพรวมทั้งทีมและจุดตรวจอยู่ใน 00 ข้อ 5)

| ช่วง | งานของคุณ |
| --- | --- |
| **ศ. 4 บ่าย–คืน** | repo + config, `index_images.py`, zip รูปขึ้น Drive ให้ สิรวิชญ์, `clean_join.py`, template สไลด์ |
| **ส. 5 เช้า** | รับ detections, รัน clean_join, `data_quality.md`, ส่ง parquet ให้ ณัชณิชา |
| **ส. 5 บ่าย–คืน** | `run_all.ps1`, README, diagram, สไลด์ 1, 5, 7, 15 |
| **อา. 6 เช้า–บ่าย** | อัดคลิป, รวมวิดีโอ, export slides PDF, อัป YouTube + Drive |
| **อา. 6 เย็น** | ส่ง MCV, โพสต์ Discord, เช็กลิงก์ใน incognito |

---

## ขั้นที่ 0 ส่วนของคุณ (พ. 25 – พฤ. 26)

1. ตรวจโครงสร้างข้อมูลก่อนทุกอย่าง รันจากรากโปรเจกต์
```python
from pathlib import Path

root = Path("data/raw/100_cameras/cctv_images")
folders = sorted(p for p in root.iterdir() if p.is_dir())
print("จำนวนโฟลเดอร์กล้อง:", len(folders), "(ควรเป็น 100)")
print("ชื่อโฟลเดอร์ตัวอย่าง:", [p.name for p in folders[:5]])

files = [p for p in root.rglob("*") if p.is_file()]
ext_count = {}
for p in files:
    ext_count[p.suffix.lower()] = ext_count.get(p.suffix.lower(), 0) + 1
print("นามสกุลที่พบ:", ext_count)

nested = [p for p in files if len(p.relative_to(root).parts) > 2]
print("ไฟล์ที่ซ้อนลึกกว่าโฟลเดอร์กล้อง:", len(nested), nested[:3])
```
   - ต้องได้ 100 โฟลเดอร์ ถ้าไม่ตรงให้แจ้งทีม
   - `.png` ที่พบจะถูกตัดตอน index

2. เวลาอยู่ในชื่อไฟล์ (ตรวจแล้วทั้ง 61,319 ไฟล์) รูปแบบ `<camera_id>_<สถานที่>_<ทิศทาง>_YYYYMMDD_HHMMSS.jpg` ไม่ต้องใช้ OCR

3. ผลตรวจที่ได้แล้ว: 100 โฟลเดอร์, `.jpg` 61,319, `.png` 0, md5 ซ้ำ 0, รูปเปล่าขาวล้วน (< 1,500 bytes) 504 รูป ส่วนรูป 6–10 KB เป็นภาพกลางคืนจริง ห้ามตัด

4. นับไฟล์เพื่อยืนยันเลขด้านบน
```bash
ls data/raw/100_cameras/cctv_images | wc -l                 # ควรได้ 100 โฟลเดอร์
find data/raw/100_cameras/cctv_images -type f -iname "*.jpg" | wc -l
find data/raw/100_cameras/cctv_images -type f -iname "*.png" | wc -l
```
Windows PowerShell ใช้ `(Get-ChildItem data\raw\100_cameras\cctv_images -Recurse -File -Filter *.jpg).Count` แทนได้

---

---

## ขั้นที่ 1: ตั้ง repo และเตรียมข้อมูล (พ. 25)

1. สร้าง repo และโครงโฟลเดอร์ตาม 00 ข้อ 4.1
```bash
mkdir dsde-topicK-rain-rail && cd dsde-topicK-rain-rail
git init
mkdir -p common data/raw data/external data/interim data/processed docs/screenshots notebooks
mkdir -p Step01_Index_Images Step02_Detect_Vehicles Step03_Scraping Step04_Clean_Join Step05_Analysis
mkdir -p Step06_Dashboard/streamlit_rain_rail Step06_Dashboard/dev
```

2. ย้าย `100_cameras` เข้า `data/raw/` (ย้ายไม่ใช่คัดลอก ไม่เปลืองพื้นที่เพิ่ม)
   - Windows (รันที่รากโปรเจกต์):
```bat
mkdir data\raw
move raw\100_cameras data\raw\100_cameras
```
   - Git Bash:
```bash
mkdir -p data/raw && mv raw/100_cameras data/raw/
```
   - ถ้า `100_cameras` อยู่ที่อื่น ลากโฟลเดอร์มาไว้ที่ `data/raw/` ใน VS Code หรือ Explorer ได้เลย
   - ตรวจว่ามี `data/raw/100_cameras/cctv_images/` และ `data/raw/100_cameras/cctv_info.csv` ครบ
   - config ชี้ไปที่ตำแหน่งนี้แล้ว ไม่ต้องแก้โค้ด

3. สร้าง `.gitignore`
```
data/raw/
data/interim/
*.pt
.venv/
__pycache__/
```

4. สร้าง `config.yaml` (ไฟล์นี้แก้ได้เฉพาะ ไอริณ)
```yaml
# ค่าตั้งต้นของทั้งโปรเจกต์

# ข้อมูลและ path (สัมพัทธ์จากรากโปรเจกต์)
images_root: data/raw/100_cameras/cctv_images
image_exts: [".jpg", ".jpeg"]          # .png ไม่ใช้ ตัดทิ้ง
cctv_info_path: data/raw/100_cameras/cctv_info.csv
cctv_id_col: "camera_id"
cctv_lat_col: "latitude"
cctv_lon_col: "longitude"
blank_max_bytes: 1500                  # ไฟล์เล็กกว่านี้ = รูปเปล่า
blank_max_std: 2.0                     # ส่วนเบี่ยงเบนของพิกเซลต่ำกว่านี้ = รูปเปล่า
hour_min: 6
hour_max: 20

# ค่าวิเคราะห์
rain_mm_per_h: 0.5          # ฝนตก = precipitation ≥ ค่านี้ (แก้จาก 0.1 เมื่อ 4 ธ.ค. เหตุผลใน pm_log)
near_cut_m: 500             # ใกล้สถานี = ระยะ ≤ ค่านี้
sens_cuts_m: [300, 500, 800]
sens_rain_mm: [0.1, 0.5]
sens_sat_pct: [80, 90, 95]
saturation_pct: 90          # P90 ของกล้องนั้น = ถนนติดเต็ม
rain_day_min_hours: 3       # วันฝนตก = ชั่วโมงฝน ≥ ค่านี้ ในช่วง 07:00–20:59
min_rain_matches: 3         # จับคู่ได้น้อยกว่านี้ ไม่คำนวณ % ของกล้องนั้น
bootstrap_n: 5000
seed: 42
dark_brightness: 40         # ค่าความสว่างต่ำกว่านี้ = มืด (flag ไว้ ไม่ตัดทิ้ง)
weather_start: "2026-05-01"  # ครอบคลุมทั้งรูปและช่วงผู้โดยสาร
weather_end: "2026-10-31"
ridership_rain_mm: 0.5       # ผู้โดยสาร: นับชั่วโมงฝนที่ ≥ ค่านี้
ridership_exclude: ["SRT", "Red Line"]   # SRT = รถไฟทางไกล, Red Line = ชานเมือง ไม่ใช่รถไฟฟ้าในเขตที่กล้องอยู่
```

5. สร้าง `README.md` ระดับโปรเจกต์ (โจทย์ ข้อมูล วิธีรัน โครงสร้าง ข้อจำกัด ผู้จัดทำ) ค่อยเติมเนื้อหาตอน พ. 2 และสร้าง `README.md` สั้นในทุกโฟลเดอร์ `StepNN_` ด้วย เจ้าของโฟลเดอร์เขียนเอง

6. commit และ push
```bash
git add .gitignore config.yaml README.md
git commit -m "[ไอริณ] init repo and config"
git push -u origin main
```

---

## ขั้นที่ 2: ดัชนีรูปและ cleaning (ศ. 27)

เวลาอ่านจากชื่อไฟล์ จึงมีสคริปต์เดียว

### 2.1 ดัชนีรูป (`index_images.py`)

ผลลัพธ์คือ `data/interim/images_index.csv` ตามสัญญาในไฟล์ 00 ข้อ 3 สคริปต์นี้ตัดไฟล์ที่ไม่ใช่ `.jpg` และ `.jpeg` ทิ้งทั้งหมด รวมถึง `.png` และตรวจว่าเลขนำหน้าชื่อไฟล์ตรงกับโฟลเดอร์กล้องหรือไม่

```python
"""Step 1a: สร้าง images_index.csv จากไฟล์รูปทั้งหมดในโฟลเดอร์กล้อง

รัน: python Step01_Index_Images/index_images.py
"""
import hashlib
import re
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import yaml

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
OUT = Path("data/interim/images_index.csv")
EXTS = {e.lower() for e in CFG["image_exts"]}
TS_PAT = re.compile(r"_(\d{8})_(\d{6})$")


def parse_ts(stem: str) -> str:
    """เวลาจากท้ายชื่อไฟล์ เช่น ..._20260825_061012 คืนข้อความมี +07:00 หรือค่าว่าง"""
    m = TS_PAT.search(stem)
    if not m:
        return ""
    ts = pd.to_datetime(m[1] + m[2], format="%Y%m%d%H%M%S")
    return ts.tz_localize("Asia/Bangkok").isoformat()


def list_images(root: Path):
    """คืนรายการไฟล์รูปที่ใช้ได้ และจำนวนไฟล์ที่ถูกตัดแยกตามนามสกุล"""
    keep, skipped = [], {}
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        ext = p.suffix.lower()
        if ext in EXTS:
            keep.append(p)
        else:
            skipped[ext] = skipped.get(ext, 0) + 1
    return keep, skipped


def file_stats(p: Path):
    """อ่านไฟล์ครั้งเดียว คืน md5, ความสว่าง, std ของพิกเซล และขนาดไฟล์ (ถอดรหัสที่ 1/4 ขนาดให้เร็ว)"""
    data = p.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    img = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_4)
    brightness = float(img.mean()) if img is not None else np.nan
    pixel_std = float(img.std()) if img is not None else np.nan
    return md5, brightness, pixel_std, len(data)


def build_index(root: Path):
    files, skipped = list_images(root)
    rows = []
    for i, p in enumerate(files, 1):
        md5, brightness, pixel_std, size = file_stats(p)
        cam = p.relative_to(root).parts[0]
        rows.append({
            "path": p.as_posix(),
            "camera_id": cam,
            "ts": parse_ts(p.stem),
            "brightness": brightness,
            "pixel_std": pixel_std,
            "size": size,
            "md5": md5,
            "name_prefix_ok": p.name.split("_", 1)[0] == cam,
        })
        if i % 5000 == 0:
            print(f"{i}/{len(files)}", flush=True)
    return pd.DataFrame(rows), skipped


def clean(df: pd.DataFrame):
    stats = {"raw": len(df)}
    n = len(df)
    df = df.drop_duplicates("md5")
    stats["dropped_dup"] = n - len(df)
    n = len(df)
    df = df[df["brightness"].notna()]
    stats["dropped_corrupt"] = n - len(df)
    n = len(df)
    blank = (df["size"] < CFG["blank_max_bytes"]) | (df["pixel_std"] < CFG["blank_max_std"])
    df = df[~blank]
    stats["dropped_blank"] = n - len(df)
    n = len(df)
    df = df[df["ts"] != ""]
    stats["dropped_no_ts"] = n - len(df)
    stats["kept"] = len(df)
    return df, stats


def main():
    root = Path(CFG["images_root"])
    df, skipped = build_index(root)
    name_mismatch = int((~df["name_prefix_ok"]).sum())
    df, stats = clean(df)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.drop(columns="size").to_csv(OUT, index=False)
    print({"skipped_by_ext": skipped, **stats, "name_prefix_mismatch": name_mismatch})
    if stats["kept"] < 0.95 * stats["raw"]:
        raise SystemExit("ตัดรูปเกินเกณฑ์ ตรวจไฟล์และ path ก่อนรันต่อ")


if __name__ == "__main__":
    main()
```

| ปัญหา | วิธีจัดการ |
| --- | --- |
| ไฟล์ที่ไม่ใช่ .jpg/.jpeg (เช่น .png) | ตัดทิ้ง นับไว้ใน `skipped_by_ext` |
| รูปซ้ำ (md5 เหมือนกัน) | เก็บไว้ 1 รูป นับใน `dropped_dup` |
| อ่านรูปไม่ได้ | ตัดออก นับใน `dropped_corrupt` |
| รูปเปล่า (ขาวล้วน) | ตัดออก นับใน `dropped_blank` (คาดว่าประมาณ 504) |
| ชื่อไฟล์ไม่มีเวลา | ตัดออก นับใน `dropped_no_ts` (คาดว่า 0) |
| เลขนำหน้าชื่อไฟล์ไม่ตรงโฟลเดอร์ | ไม่ตัด นับใน `name_prefix_mismatch` ให้แจ้ง สุรสิทธิ์ |
| มืดมาก (brightness < `dark_brightness`) | **ไม่ตัด** ให้ สิรวิชญ์ ใช้ตอน validation |

ถ้าเหลือรูปน้อยกว่า 95% สคริปต์จะหยุดพร้อมข้อความ ไม่สร้างไฟล์ที่ผิดให้ทีมใช้ต่อ

**Checkpoint:** `images_index.csv` ประมาณ 60,815 แถว ครบ 100 กล้อง คอลัมน์ `ts` ไม่ว่าง และตัวเลขที่ตัดทิ้งถูกบันทึกลง `data_quality.md`

---

## ขั้นที่ 3: รับ detections และเตรียม 04 (ส. 28 – อา. 29)

1. ทุกเช้าเปิด `data/interim/detections.csv` ตรวจว่ามีแถวเพิ่มขึ้นและไม่มี path ซ้ำ
```bash
python -c "import pandas as pd; d=pd.read_csv('data/interim/detections.csv'); print(len(d), d.path.duplicated().sum())"
```
2. เตรียมไฟล์รับข้อมูลจาก สุรสิทธิ์ (`cam_meta.csv`, `weather_hourly.csv`, `ridership.csv`) ให้พร้อมจะ join
3. ถ้า detections ยังไม่ครบตอนอา. 29 ให้รัน 04 กับข้อมูลบางส่วนก่อน เพื่อหาบั๊กตั้งแต่เนิ่นๆ

---

## ขั้นที่ 4: `Step04_Clean_Join/clean_join.py` (อา. 29 – จ. 30)

ไฟล์นี้สร้างตาราง `camera_hour` (หนึ่งแถวต่อกล้องต่อชั่วโมง) และ `daily_ridership` ทั้งสองไฟล์ผ่าน flag ที่ ณัชณิชา ใช้วิเคราะห์

```python
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
P = Path("data/processed")
P.mkdir(parents=True, exist_ok=True)

def to_bkk(s):
    return pd.to_datetime(s, utc=True).dt.tz_convert("Asia/Bangkok")

# ---- โหลดข้อมูล ----
img = pd.read_csv("data/interim/images_index.csv", dtype={"camera_id": str})
img["ts"] = to_bkk(img["ts"])
img = img[img["ts"].dt.hour.between(cfg["hour_min"], cfg["hour_max"])].copy()
det = pd.read_csv("data/interim/detections.csv")
img = img.merge(det, on="path", how="inner")            # เฉพาะรูปที่ YOLO ทำแล้ว
img["car_total"] = img["car"] + img["bus"] + img["truck"]
img["hour"] = img["ts"].dt.floor("h")

weather = pd.read_csv("data/external/weather_hourly.csv")
weather["hour"] = to_bkk(weather["hour"])
cam_meta = pd.read_csv(P / "cam_meta.csv", dtype={"camera_id": str})
rid = pd.read_csv("data/external/ridership.csv", parse_dates=["date"])
rid = rid[~rid["line"].isin(cfg["ridership_exclude"])]
rid = rid[rid["date"].between(cfg["weather_start"], cfg["weather_end"])]   # เฉพาะช่วงที่มีข้อมูลฝน

# ---- camera_hour ----
cam_hour = (img.groupby(["camera_id", "hour"], as_index=False)
               .agg(cars=("car_total", "median"),
                    motorcycle=("motorcycle", "median"),
                    n_images=("path", "size")))
n_before = len(cam_hour)
# ต้องคำนวณชั่วโมงก่อนหน้าจากตารางฝนที่ต่อเนื่อง (รูปมีแค่ 06–21 น.)
weather = weather.sort_values("hour")
weather["precip_prev"] = weather["precip_mm"].shift(1)
cam_hour = cam_hour.merge(weather, on="hour", how="inner")  # ตัดชั่วโมงที่ไม่มีข้อมูลฝน
n_no_weather = n_before - len(cam_hour)
thr_rain = cfg["rain_mm_per_h"]
cam_hour = cam_hour.sort_values(["camera_id", "hour"])
cam_hour["is_rain"] = (cam_hour["precip_mm"] >= thr_rain).astype(int)
cam_hour["is_dry"] = ((cam_hour["precip_mm"] == 0) &
                      (cam_hour["precip_prev"] == 0)).astype(int)
cam_hour["hod"] = cam_hour["hour"].dt.hour
cam_hour["daytype"] = np.where(cam_hour["hour"].dt.dayofweek >= 5, "weekend", "weekday")

cam_meta = cam_meta[cam_meta["road_type"].isin(["ถนนหลัก", "ถนนรอง"])]  # ตัดกล้องที่ไม่ทราบประเภทถนน
cam_hour = cam_hour.merge(cam_meta[["camera_id", "dist_m", "road_type"]], on="camera_id")
cam_hour["dist_km"] = cam_hour["dist_m"] / 1000
cam_hour["near"] = (cam_hour["dist_m"] <= cfg["near_cut_m"]).astype(int)

sat_thr = cam_hour.groupby("camera_id")["cars"].transform(
    lambda s: s.quantile(cfg["saturation_pct"] / 100))
cam_hour["saturated"] = cam_hour["cars"] >= sat_thr
cam_hour.to_parquet(P / "camera_hour.parquet", index=False)

# ---- daily_ridership ----
wl = weather.copy()
wl["date"] = wl["hour"].dt.tz_localize(None).dt.normalize()   # วันที่ล้วน
wl["h"] = wl["hour"].dt.hour
per_day = (wl[wl["h"].between(7, 20)]
           .groupby("date")
           .agg(rain_hours_day=("precip_mm", lambda s: int((s >= cfg["ridership_rain_mm"]).sum()))))
daily = rid.merge(per_day, left_on="date", right_index=True, how="left")
n_no_weather_day = int(daily["rain_hours_day"].isna().sum())
daily = daily.dropna(subset=["rain_hours_day"])
daily["is_rain_day"] = (daily["rain_hours_day"] >= cfg["rain_day_min_hours"]).astype(int)
daily["daytype"] = np.where(daily["date"].dt.dayofweek >= 5, "weekend", "weekday")
daily.to_parquet(P / "daily_ridership.parquet", index=False)

# ---- สรุปไปใส่ data_quality.md ----
print({
    "images_after_cleaning": len(img),
    "camera_hours": len(cam_hour),
    "camera_hours_no_weather_dropped": int(n_no_weather),
    "cameras": int(cam_hour["camera_id"].nunique()),
    "rain_hours": int(cam_hour["is_rain"].sum()),
    "dry_hours": int(cam_hour["is_dry"].sum()),
    "saturated_hours": int(cam_hour["saturated"].sum()),
    "daily_rows": len(daily),
    "daily_rows_no_weather_dropped": n_no_weather_day,
})
```

**ตรวจก่อนส่งให้ ณัชณิชา (อย่าข้าม):**
- เวลาในรูป, เวลาของ Open-Meteo, และเวลาของผู้โดยสาร ต้องอยู่ในเขตเวลา `Asia/Bangkok` เดียวกัน ตรวจด้วยการพิมพ์ตัวอย่าง 3 แถวจากแต่ละตาราง
- `cam_hour` ต้องมีกล้องครบ (ดู `cameras`) ถ้าหายไปกล้องหนึ่ง ให้หาสาเหตุก่อน
- `is_rain` ของชั่วโมงที่ฝนตกต้องไม่เป็น 0 ทั้งหมด และ `is_dry` ไม่เป็น 0 ทั้งหมด

**Checkpoint:** `camera_hour.parquet` และ `daily_ridership.parquet` สร้างได้ และตัวเลขทั้งหมดถูกบันทึกลง `data_quality.md`

---

## ขั้นที่ 5: Makefile (จ. 30)

Windows ไม่มี `make` ให้ทำ `run_all.ps1` ที่เรียกสคริปต์ตามลำดับเดียวกัน: index → camera_locations → detect → osm → weather → ridership → cam_meta → clean_join → analysis และหยุดเมื่อสคริปต์ใดล้ม

```powershell
# run_all.ps1  รันจากรากโปรเจกต์ (เปิด venv ก่อน)
$env:PYTHONPATH = "."
$steps = @(
  "Step01_Index_Images/index_images.py",
  "Step03_Scraping/build_camera_locations.py",
  "Step02_Detect_Vehicles/detect_vehicles.py",
  "Step03_Scraping/scrape_osm.py",
  "Step03_Scraping/scrape_weather.py",
  "Step03_Scraping/scrape_ridership.py",
  "Step03_Scraping/build_cam_meta.py",
  "Step04_Clean_Join/clean_join.py",
  "Step05_Analysis/analysis.py"
)
foreach ($s in $steps) {
  Write-Host "== $s"
  python $s
  if ($LASTEXITCODE -ne 0) { throw "ล้มที่ $s" }
}
```

รันทั้ง pipeline ด้วยคำสั่งเดียว ต้องใช้ Tab หน้าคำสั่งทุกบรรทัด ไม่ใช่ space

```make
export PYTHONPATH := $(CURDIR)
PY := python

.PHONY: all analysis

all: data/processed/camera_hour.parquet data/processed/daily_ridership.parquet

data/interim/images_index.csv: Step01_Index_Images/index_images.py config.yaml
	$(PY) Step01_Index_Images/index_images.py

data/interim/camera_locations.csv: Step03_Scraping/build_camera_locations.py data/raw/100_cameras/cctv_info.csv config.yaml
	$(PY) Step03_Scraping/build_camera_locations.py

data/interim/detections.csv: data/interim/images_index.csv Step02_Detect_Vehicles/detect_vehicles.py
	$(PY) Step02_Detect_Vehicles/detect_vehicles.py

data/external/osm_stations.json data/external/osm_camera_road.csv: Step03_Scraping/scrape_osm.py data/interim/camera_locations.csv
	$(PY) Step03_Scraping/scrape_osm.py

data/processed/cam_meta.csv: Step03_Scraping/build_cam_meta.py common/geo.py data/interim/camera_locations.csv data/external/osm_stations.json data/external/osm_camera_road.csv
	$(PY) Step03_Scraping/build_cam_meta.py

data/external/weather_hourly.csv: Step03_Scraping/scrape_weather.py config.yaml
	$(PY) Step03_Scraping/scrape_weather.py

data/external/ridership.csv: Step03_Scraping/scrape_ridership.py
	$(PY) Step03_Scraping/scrape_ridership.py

data/processed/camera_hour.parquet data/processed/daily_ridership.parquet: \
	data/interim/detections.csv data/processed/cam_meta.csv \
	data/external/weather_hourly.csv data/external/ridership.csv \
	Step04_Clean_Join/clean_join.py config.yaml
	$(PY) Step04_Clean_Join/clean_join.py

analysis: data/processed/camera_hour.parquet data/processed/daily_ridership.parquet Step05_Analysis/analysis.py
	$(PY) Step05_Analysis/analysis.py
```

หมายเหตุ: กฎที่มี output 2 ไฟล์ (OSM) อาจรันซ้ำ 2 รอบ ซึ่งไม่เป็นไรเพราะสคริปต์ข้ามไฟล์ที่มีแล้ว ถ้าเครื่องใช้ `python3` ให้แก้ตัวแปร `PY` บรรทัดเดียว Windows ไม่มี `make` ให้ใช้ Git Bash หรือ WSL หรือรันสคริปต์ตามลำดับเอง

---

---

## ขั้นที่ 6: README และ diagram (พ. 2 – พฤ. 3)

**README** เขียนตามหัวข้อนี้: 1) โจทย์ 2) ข้อมูลและแหล่ง (อ้าง `docs/sources.md`) 3) วิธีรัน (venv, `pip install -r requirements.txt`, `make all`, `make analysis`, `streamlit run Step06_Dashboard/streamlit_rain_rail/app.py`) 4) โครงสร้าง 5) ข้อจำกัด 6) ผู้จัดทำ

**Diagram** เก็บไว้ที่ `docs/pipeline.mmd` และนำไปทำเป็นรูปในสไลด์ 5

```mermaid
flowchart LR
  A["รูป CCTV 100 กล้อง"] --> B["01 index + cleaning"]
  B --> C["02 YOLO นับรถ"]
  P["พิกัดกล้อง"] --> M["03 cam_meta: ระยะ + ถนน"]
  O["OSM สถานี"] --> M
  C --> F["04 clean + join"]
  M --> F
  E["Open-Meteo ฝนรายชั่วโมง"] --> F
  G["ผู้โดยสารรายวัน"] --> F
  F --> H["05 วิเคราะห์ + สถิติ"]
  H --> I["06 Streamlit Dashboard"]
  H --> J["Insight + ข้อจำกัด"]
```

**ทดสอบ reproducibility (พฤ. 3):** clone repo ไปโฟลเดอร์ใหม่ วางรูปไว้ที่ `data/raw/100_cameras/cctv_images/` แล้วรัน `make all` ถ้ามีขั้นไหนต้องแก้มือ ให้เขียนเป็นข้อแก้ไขใน README แล้วแก้โค้ดให้ทำอัตโนมัติ

---

## ขั้นที่ 7: ส่งงาน (ศ. 4 – อา. 6)

1. **repo:** ลบ TODO ทั้งหมด `git status` ต้องไม่มี `✖` และ `git tag -a v1.0 -m "final submission"` แล้ว push
2. **Drive folder** ชื่อ `DSDE_TopicK_Final` มี `slides.pdf`, `source_code.zip` (หรือลิงก์ GitHub), `data/processed/` (parquet และ csv), `docs/`, และ `links.txt` ที่บอกลิงก์ทั้งหมด ตั้งค่า "Anyone with the link → Viewer" แล้วเปิดใน incognito เพื่อตรวจ
3. **YouTube:** ตั้งชื่อวิดีโอ เช่น `DSDE Project 2026/1 หัวข้อ K — ฝนตกแล้ว คนหันไปรถไฟฟ้าไหม` ตั้ง unlisted หรือ public ใส่ลิงก์ GitHub และ Drive ไว้ใน description
4. **MCV:** ส่งลิงก์ YouTube, Drive และ GitHub ตามรูปแบบที่ MCV กำหนด ส่งภายในเย็นวันอาทิตย์ 6 ธ.ค. ก่อนเวลาปิดรับ
5. **Discord `#project-showroom`:** โพสต์ลิงก์วิดีโอพร้อมคำอธิบายสั้น 2–3 บรรทัด
6. **หลังส่ง 1 ชั่วโมง:** เปิดลิงก์ทุกอันใน incognito อีกรอบ

---

## ส่วนของคุณในวิดีโอและสไลด์

- **วิดีโอ 2 นาที (ช่วง 1:00–3:00):** ภาพรวม pipeline จากรูปดิบจนถึง dashboard, ชี้ diagram ทีละช่วง, อธิบายว่าทำไมแยกขั้นตอนและใช้ parquet, ทำให้รันซ้ำได้ด้วย `make`
- **สไลด์ 1, 5, 7, 15:** ปก, diagram, cleaning และ data quality (ตัวเลขจาก `data_quality.md`), สรุปพร้อมลิงก์

---

## ถ้าเจอปัญหา

| อาการ | แก้ |
| --- | --- |
| `ModuleNotFoundError: No module named 'common'` | รันจากรากโปรเจกต์เสมอ และตั้ง `PYTHONPATH` เป็นรากโปรเจกต์ (Makefile ตั้งให้แล้ว) |
| `FileNotFoundError: data/raw/100_cameras/cctv_images` | `images_root` ใน config.yaml ไม่ตรงกับตำแหน่งจริง ตรวจด้วย `dir data\raw\100_cameras\cctv_images` |
| `KeyError` ตอนอ่าน config | `config.yaml` ยังเป็นชุดเก่า คัดลอกจากขั้นที่ 1 ข้อ 4 |
| รายงาน `folder_not_in_info` ไม่ว่าง | ชื่อโฟลเดอร์ไม่ตรงกับรหัสกล้องในไฟล์ แจ้ง สุรสิทธิ์ และตรวจช่องว่างกับตัวพิมพ์ |
| `skipped_by_ext` มี .png เยอะ | ปกติ ตัดทิ้งแล้ว บันทึกจำนวนลง data_quality.md |
| `dropped_corrupt` สูงมาก | ตรวจว่าอ่านด้วย `read_bytes` + `imdecode` ตามโค้ด (ไม่ใช่ `cv2.imread`) |
| merge ไม่ได้ เพราะ timezone | ใช้ฟังก์ชัน `to_bkk()` กับทุกคอลัมน์เวลาก่อน merge |
| `Makefile:N: *** missing separator` | บรรทัดคำสั่งใช้ space แทน Tab |
| `kept` ต่ำกว่า 95% หลังตัดรูป | ดู `skipped_by_ext`, `dropped_corrupt`, `dropped_dup` แล้วเช็กว่าเกิดกับกล้องไหน |
| merge detections ได้ 0 แถว | path ไม่ตรงรูปแบบ ตรวจว่าทุกไฟล์ใช้ `as_posix()` |
| `camera_id` หายศูนย์นำหน้า | อ่านด้วย `dtype={"camera_id": str}` ทุกครั้ง |
| รายงาน `folder_not_in_info` มีแต่รหัสที่หน้าตาเหมือนกัน (เช่น `11` กับ `011`) | ตัวเลขใน cctv_info ถูกแปลงโดย Excel แก้ให้ตรงกับชื่อโฟลเดอร์ก่อนรัน อย่าเปลี่ยนชื่อโฟลเดอร์รูป |
| `camera_hours_no_weather_dropped` สูงมาก | ช่วงเวลาของรูปไม่ตรงกับช่วงฝน ให้ สุรสิทธิ์ ดึงฝนใหม่ให้ครอบคลุม |

---

## Checklist ก่อนส่งงานของคุณ

- [ ] `images_index.csv` ไม่มี .png และ `detections.csv` จำนวนแถวตรงกันหลัง cleaning
- [ ] `data_quality.md` มีตัวเลขครบทุกข้อจาก print ของ 01 และ 04 (รวม `dropped_blank`)
- [ ] `make all` รันจบบนเครื่องอีกเครื่องหนึ่ง
- [ ] README อธิบายวิธีรันครบ
- [ ] diagram ใช้ได้ในสไลด์ 5
- [ ] ส่งลิงก์ทั้งหมดใน MCV และ Discord แล้ว
