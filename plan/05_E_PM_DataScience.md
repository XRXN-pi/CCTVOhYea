# 05 — E: PM & Data Science

อ่าน `00_ภาพรวม_ทุกคนอ่านก่อน.md` ก่อน โดยเฉพาะข้อ 2 (ห่วงโซ่ส่งต่อ) และข้อ 3 (ข้อตกลงไฟล์)

## สิ่งที่ต้องส่งมอบ

**ส่วน PM**
- `docs/pm_log.md`: tracker งานรายวัน, บันทึกการตัดสินใจ, ความเสี่ยง
- นำประชุมสั้นทุกวัน และนำการตัดสินใจ go/no-go วันพฤ. 26
- ตรวจความสอดคล้องของตัวเลขทั้งทีม (สไลด์ วิดีโอ dashboard ต้องตรงกับ `results.md`)
- ติดต่อ TA เรื่องกลุ่ม MCV และเรื่องที่ทีมติดขัดกับอาจารย์

**ส่วน Data Science**
- `Step05_Analysis/analysis.py` (วิเคราะห์ทั้งหมด)
- `data/processed/camera_summary.parquet`, `sensitivity.csv`, `station_insight.csv`, `ridership_check.csv`
- `docs/results.md`, `docs/insights.md`
- สไลด์ 2, 8, 9, 11, 14
- สคริปต์และคลิปวิดีโอ 5 นาที (ช่วง 0:00–1:00, 7:00–10:00 และ 14:00–15:00)

**ไฟล์ที่คุณเป็นเจ้าของ:** `Step05_Analysis/analysis.py`, `docs/results.md`, `docs/insights.md`, `docs/pm_log.md`

---

## รับจากใคร / ส่งให้ใคร

| ข้อมูล | จาก | ใช้ทำอะไร |
| --- | --- | --- |
| `camera_hour.parquet` | A | หัวใจของการวิเคราะห์ทั้งหมด |
| `daily_ridership.parquet` | A | วิเคราะห์ผู้โดยสาร |
| `cam_meta.csv` | D | ระยะและประเภทถนนของแต่ละกล้อง |
| `osm_stations.json` | D | ตำแหน่งสถานีสำหรับ station insight |
| `validation_yolo.md` | C | ใช้เขียนข้อจำกัดเรื่องความแม่นของการนับ |
| `camera_summary.parquet`, `sensitivity.csv`, `station_insight.csv` | คุณ | B ใช้ทำ dashboard |

## แผนรายวัน

| วัน | งาน | เสร็จเมื่อ |
| --- | --- | --- |
| **พ. 25** | ตั้งกลุ่มแชท, กำหนดเวลาประชุม 15 นาที, สร้าง tracker ใน `pm_log.md`, เช็กสถานะกลุ่ม MCV | ทีมรู้เวลาประชุมและงานของตัวเอง |
| **พฤ. 26** | นำประชุม go/no-go (ดูข้อ 0 ด้านล่าง), ถ้า no-go แจ้ง TA ทันที | ได้มติและบันทึกใน `pm_log.md` |
| **ศ. 27** | ตกลง config กับ A, เขียนโครง `Step05_Analysis/analysis.py`, ทดสอบด้วยข้อมูลจำลอง | โครงรันได้ |
| **ส. 28** | ทดสอบ `camera_pct` กับข้อมูลจำลองแบบมีผลที่รู้ค่า (ข้อ 2) | โค้ดจับผลที่ใส่ไว้ได้ |
| **อา. 29** | ตรวจ `validation_yolo.md` กับ C, เตรียมคำถามที่ต้องการคำตอบจากข้อมูลจริง | รายการคำถามครบ |
| **จ. 30** | รับ `camera_hour.parquet`, ตรวจคุณภาพข้อมูล (จำนวนกล้องครบ, สัดส่วนฝน/แห้ง) | พร้อมวิเคราะห์จริง |
| **อ. 1** | รันขั้นที่ 3 (ข้อ 5.2–5.4) และเขียน `results.md` v1 | ได้ Δ, CI, p, regression |
| **พ. 2** | ขั้นที่ 4 (ข้อ 5.5–5.7): ผู้โดยสาร, sensitivity, รายสถานี | ไฟล์ทั้งหมดใน `processed/` พร้อม |
| **พฤ. 3** | เขียน `insights.md`, ทบทวนผลกับทีมทั้งหมด, ส่งไฟล์ให้ B | ทีมเห็นตัวเลขและตกลงตรงกัน |
| **ศ. 4** | สไลด์ 2, 8, 9, 11, 14, เขียนสคริปต์วิดีโอส่วนของคุณ | สไลด์และสคริปต์พร้อม |
| **ส. 5** | อัดและส่งคลิปส่วนของตัวเอง, รวมวิดีโอกับ A | วิดีโอ 15 นาทีเสร็จ |
| **อา. 6** | ตรวจรอบสุดท้ายกับ A (ตัวเลข, ลิงก์, ข้อจำกัด) | ติ๊กทุกข้อใน checklist ของ 00 |

---

## ข้อ 0: go / no-go (พฤ. 26)

ประชุม 30 นาทีโดยใช้ผลขั้นที่ 0 ของทุกคนเป็นข้อมูล แล้วตัดสินตามเกณฑ์นี้

| ผลที่เจอ | มติ | ทำอะไรต่อ |
| --- | --- | --- |
| ฝนตกอย่างน้อย 3 วัน และชั่วโมงฝนรวม ≥ 30 ชม. | **Go** | ทำตามแผนหลัก |
| วันฝนตกน้อยกว่า 3 วัน | **ปรับ design** | เปลี่ยนเป็นเทียบชั่วโมงฝนกับชั่วโมงแห้งภายในวันเดียวกัน แจ้ง TA |
| ผู้โดยสารไม่ครอบคลุมช่วงรูป | **ปรับแหล่ง** | ใช้แหล่งสำรองที่เป็นทางการ (ต้องได้ 3 แหล่งครบ) |
| ไม่มีพิกัดกล้องเลย | **หยุดและปรึกษาอาจารย์** | ห้ามเปลี่ยนหัวข้อเอง ต้องถามอาจารย์หรือ TA ก่อน |
| กล้องใกล้/ไกลไม่สมดุลมาก | **Go พร้อมเงื่อนไข** | ปรับระยะ cut ตามข้อมูล แล้วรายงานใน sensitivity |

บันทึกมติ วันที่ และเหตุผลลง `docs/pm_log.md` ทุกครั้ง

---

## ขั้นที่ 1: กำหนดนิยามและค่าหลักก่อนรัน (ศ. 27)

**ประกาศค่าหลักก่อนดูผลเสมอ** ห้ามเปลี่ยนค่าหลังเห็นตัวเลข เพื่อไม่ให้ผลเกิดจากการเลือกค่าที่ได้ผลดี ค่าที่ใช้หลักคือค่าใน `config.yaml` ของ A

| นิยาม | ค่า |
| --- | --- |
| ฝนตก | precipitation ≥ 0.1 มม./ชม. |
| แห้ง | ไม่มีฝนทั้งชั่วโมงนี้และชั่วโมงก่อนหน้า |
| ใกล้สถานี | ระยะถึงสถานีที่ใกล้ที่สุด ≤ 500 ม. |
| ถนนติดเต็ม | จำนวนรถในชั่วโมงนั้น ≥ P90 ของกล้องนั้น |
| % เพิ่มของกล้อง | มัธยฐานของ (จำนวนรถชั่วโมงฝน ÷ จำนวนรถชั่วโมงแห้งที่ `hod` และ `daytype` เดียวกัน) − 1 |
| ลำดับการจับคู่ฐานแห้ง | 1) `hod`+`daytype` → 2) `hod` → 3) มัธยฐานแห้งทั้งกล้อง (ดูด้านล่าง) |
| สายที่ใช้ตอบคำถามหลัก | ทุกสายยกเว้น **SRT และ Red Line** (ดูเหตุผลด้านล่าง) |
| ส่วนต่าง Δ | mean(% เพิ่มกลุ่มไกล) − mean(% เพิ่มกลุ่มใกล้) |
| ผู้โดยสารวันฝน | วันที่มีชั่วโมงฝนตั้งแต่ 3 ชั่วโมงขึ้นไปในช่วง 07:00–20:59 |

### ขอบเขตข้อมูลจริง (ยืนยัน 4 ธ.ค.)

100 กล้อง · ทุก 10 นาที · **06:00–21:00** · **25–31 ส.ค. 2026 (7 วัน)**
วันธรรมดา 5 วัน (อ.25–ศ.28, จ.31) · วันหยุด **2 วัน** (ส.29, อา.30)
105 ชั่วโมง/กล้อง · ~630 ภาพ/กล้อง · กล้องมี lat/lon มาให้แล้ว

### ลำดับการจับคู่ฐานแห้ง (ประกาศก่อนเห็นผล — สำคัญมาก)

วันหยุดมีแค่ 2 วัน ถ้าบังคับจับคู่ `hod`+`daytype` อย่างเดียว กล้องที่ฝนตกเฉพาะวันหยุด
จะมีฐานเทียบมาจาก**วันเดียว** ซึ่งแกว่งเกินกว่าจะเชื่อได้ จึงกำหนดลำดับไว้ล่วงหน้า

| ขั้น | จับคู่ด้วย | ใช้เมื่อ |
| --- | --- | --- |
| 1 | `hod` + `daytype` | ค่าเริ่มต้น กล้องส่วนใหญ่ใช้ขั้นนี้ |
| 2 | `hod` อย่างเดียว | ขั้น 1 จับคู่ได้ < `min_rain_matches` |
| 3 | มัธยฐานชั่วโมงแห้งทั้งกล้อง | ขั้น 2 ยังไม่พอ |
| 0 | ตัดกล้องออก (NaN) | ขั้น 3 ยังไม่พอ |

โค้ดบันทึกขั้นที่ใช้ลงคอลัมน์ `match_level` ของ `camera_summary.parquet`
**ต้องรายงานจำนวนกล้องในแต่ละขั้นใน `results.md` เสมอ** ไม่ใช่ซ่อนไว้

### สายผู้โดยสารที่ตัดออก (ประกาศก่อนเห็นผล)

ตัด **SRT** และ **Red Line** ออกจากผลหลัก ด้วยเหตุผลเชิงนิยาม ไม่ใช่เพราะตัวเลข
1. ระยะกล้องถึงสถานีวัดจากสถานีที่ OSM ติดแท็ก `subway` / `light_rail` เท่านั้น
   **สถานี SRT ไม่อยู่ในชุดนั้น** ถ้าเอาผู้โดยสาร SRT มารวม = รายงานเครือข่าย
   ที่ไม่ได้อยู่ในการคำนวณระยะของเราเลย เป็นความไม่สอดคล้องที่คนตรวจจับได้
2. SRT เป็นรถไฟทางไกล การเดินทางวางแผนล่วงหน้า ไม่ใช่การตัดสินใจตอนฝนเริ่มตก
3. Red Line เป็นสายชานเมืองรอบนอก อยู่นอกพื้นที่ที่กล้องกระจุกตัว

เหลือ 7 สาย: BTS Green, BTS Gold, MRT Blue, MRT Purple, MRT Pink, MRT Yellow, ARL
ยังคำนวณทุกสายลงไฟล์ไว้ให้ตรวจย้อนได้ แต่ติดธง `in_scope` และรายงานเฉพาะที่ `True`

เขียนตารางนี้ลง `docs/results.md` หัวข้อแรกก่อนรัน `Step05_Analysis/analysis.py` ครั้งแรก

---

## ขั้นที่ 2: ทดสอบโค้ดด้วยข้อมูลจำลองที่รู้ค่า (ส. 28)

**ทำไมต้องทำ:** ถ้าโค้ดวิเคราะห์ผิด ผลที่ได้จะดูสมเหตุสมผลได้เหมือนกัน วิธีตรวจคือสร้างข้อมูลที่ "ใส่ผลไว้แล้ว" แล้วดูว่าโค้ดคืนผลนั้นได้หรือไม่

สร้างข้อมูลจำลอง: รถในกล้องที่ไกลสถานีจะเพิ่มขึ้นมากกว่าตอนฝนตก

```python
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)
rows = []
for cid in range(20):
    dist = rng.uniform(100, 1500)
    for h in pd.date_range("2026-08-01", periods=24 * 30, freq="h", tz="Asia/Bangkok"):
        rain = int(rng.random() < 0.05)
        base = 30 + (10 if 7 <= h.hour <= 9 else 0)
        cars = max(0.0, rng.normal(base + rain * (dist / 1000) * 15, 5))
        rows.append({"camera_id": f"C{cid:02d}", "hour": h, "cars": cars,
                     "is_rain": rain, "is_dry": 1 - rain, "hod": h.hour,
                     "daytype": "weekend" if h.dayofweek >= 5 else "weekday",
                     "dist_m": dist, "dist_km": dist / 1000,
                     "near": int(dist <= 500), "saturated": False})
syn = pd.DataFrame(rows)
```

วางฟังก์ชัน `camera_pct` จากขั้นที่ 3 ลงใน notebook แล้วรัน

```python
syn_pct = syn.groupby("camera_id").apply(camera_pct)
check = pd.DataFrame({"dist_m": syn.groupby("camera_id")["dist_m"].first(),
                      "pct": syn_pct}).sort_values("dist_m")
print(check)
print("correlation:", round(check["dist_m"].corr(check["pct"]), 3))
```

**เกณฑ์ผ่าน:** ค่า `pct` ต้องเพิ่มขึ้นตาม `dist_m` ชัดเจน และ correlation ควรมากกว่า 0.8 ถ้าไม่ผ่านให้หาบั๊กก่อนไปข้อมูลจริง

---

## ขั้นที่ 3: เขียน `Step05_Analysis/analysis.py` (จ. 30 – อ. 1)

### 3.1 โหลดข้อมูลและฟังก์ชันหลัก

```python
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import yaml
from scipy.stats import mannwhitneyu

from common.geo import haversine_m

cfg = yaml.safe_load(open("config.yaml"))
P = Path("data/processed")

cam_hour = pd.read_parquet(P / "camera_hour.parquet")
cam_meta = pd.read_csv(P / "cam_meta.csv", dtype={"camera_id": str})
cam_meta = cam_meta[cam_meta["road_type"].isin(["ถนนหลัก", "ถนนรอง"])]
cam_hour = cam_hour[cam_hour["camera_id"].isin(cam_meta["camera_id"])]

def camera_pct(g: pd.DataFrame, min_match: int = cfg["min_rain_matches"]) -> float:
    """% ที่รถเพิ่มขึ้นตอนฝนตก เทียบชั่วโมงเดียวกันตอนแห้ง ของกล้องนี้"""
    g = g[~g["saturated"]]
    rain = g[g["is_rain"] == 1]
    dry = g[g["is_dry"] == 1]
    # ไล่ลำดับการจับคู่: hod+daytype -> hod -> มัธยฐานแห้งทั้งกล้อง
    # แล้วคืนขั้นที่ใช้ออกไปด้วย เพื่อรายงานว่ากล้องไหนฐานเทียบบาง
    for level, keys in enumerate([("hod", "daytype"), ("hod",), ()], start=1):
        if keys:
            base = (dry.groupby(list(keys), as_index=False)["cars"].median()
                       .rename(columns={"cars": "base"}))
            m = rain.merge(base, on=list(keys), how="inner")
        else:
            m = rain.assign(base=dry["cars"].median())
        m = m[m["base"] > 0]
        if len(m) >= min_match:
            return float(((m["cars"] / m["base"]) - 1).median() * 100), len(m), level
    return np.nan, len(m), 0

def delta_ci(near: np.ndarray, far: np.ndarray,
             n: int = cfg["bootstrap_n"], seed: int = cfg["seed"]):
    """Δ = mean(far) − mean(near) พร้อม CI 95% จากการ resample ระดับกล้อง"""
    rng = np.random.default_rng(seed)
    boots = [rng.choice(far, far.size).mean() - rng.choice(near, near.size).mean()
             for _ in range(n)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return far.mean() - near.mean(), lo, hi

def summarize(cam: pd.DataFrame, cut: float) -> dict:
    near = cam.loc[(cam["dist_m"] <= cut) & cam["pct"].notna(), "pct"].to_numpy()
    far = cam.loc[(cam["dist_m"] > cut) & cam["pct"].notna(), "pct"].to_numpy()
    d, lo, hi = delta_ci(near, far)
    p = mannwhitneyu(far, near, alternative="greater")[1]
    return {"cut_m": cut, "delta": d, "ci_lo": lo, "ci_hi": hi, "p_value": p,
            "n_near": len(near), "n_far": len(far)}
```

### 3.2 รันผลหลักและเขียน camera_summary

```python
pct = (cam_hour.groupby("camera_id").apply(camera_pct)
               .rename("pct").reset_index())
cam = pct.merge(cam_meta, on="camera_id")
cam.to_parquet(P / "camera_summary.parquet", index=False)

main = summarize(cam, cfg["near_cut_m"])
print("ผลหลัก:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in main.items()})
```

### 3.3 Regression ยืนยันอีกทาง (ข้อ 5.4)

```python
d = cam_hour[~cam_hour["saturated"]].copy()
d["lcars"] = np.log1p(d["cars"])
reg = smf.ols("lcars ~ is_rain + is_rain:dist_km + C(camera_id) + C(hod) + C(daytype)",
              data=d).fit(cov_type="cluster", cov_kwds={"groups": d["camera_id"]})
coef = reg.params["is_rain:dist_km"]
pval = reg.pvalues["is_rain:dist_km"]
print(f"is_rain:dist_km = {coef:.4f}, p = {pval:.4f}")
```

**การอ่านผล:** ค่าบวกหมายความว่ายิ่งกล้องไกลสถานี รถยิ่งเพิ่มมากขึ้นตอนฝนตก ตรงกับสมมติฐาน ถ้าค่าเป็นลบหรือ p ไม่น่าเชื่อถือ ให้รายงานตรงๆ

### 3.4 ผู้โดยสาร (ข้อ 5.5)

```python
daily = pd.read_parquet(P / "daily_ridership.parquet")
rows = []
for (line, dt), g in daily.groupby(["line", "daytype"]):
    rain = g.loc[g["is_rain_day"] == 1, "passengers"]
    dry = g.loc[g["is_rain_day"] == 0, "passengers"]
    row = {"line": line, "daytype": dt, "in_scope": line not in ["SRT", "Red Line"],
           "n_rain": len(rain), "n_dry": len(dry)}
    if len(rain) >= 1 and len(dry) >= 1:
        row["ratio"] = rain.mean() / dry.mean()
    # ⚠️ 7 วันน้อยเกินกว่าจะทดสอบนัยสำคัญ คำนวณไว้ได้แต่ห้ามอ้างใน results.md
    if len(rain) >= 3 and len(dry) >= 3:
        row["p_value"] = mannwhitneyu(rain, dry, alternative="two-sided")[1]
    rows.append(row)
pd.DataFrame(rows).to_csv(P / "ridership_check.csv", index=False)
```

⚠️ **ข้อมูลมีแค่ 7 วัน** แบ่งตาม `daytype` แล้วเหลือวันธรรมดา 5 วัน วันหยุด 2 วัน
แบ่งเป็นวันฝน/วันแห้งอีกทีจะเหลือกลุ่มละ 1–3 วัน **ห้ามอ้าง p-value จากตารางนี้เด็ดขาด**
ให้รายงานเป็นค่าสังเกตพร้อมระบุจำนวนวันเสมอ และบางเซลล์จะว่าง (เช่น วันหยุดไม่มีวันฝนเลย)
ซึ่งเป็นเรื่องปกติที่ต้องเขียนไว้ตรงๆ

วิธีนี้เทียบวันฝนกับวันแห้งทั้งช่วงที่มี ในวันประเภทเดียวกัน ถ้าเวลาเหลือให้เพิ่มการเทียบแบบหน้าต่าง ±7 วันรอบวันฝน เพื่อกันผลฤดูกาล และระบุเป็นการตรวจเพิ่มใน `results.md`

### 3.5 Sensitivity (ข้อ 5.6)

```python
rows = []
for rain_mm in cfg["sens_rain_mm"]:
    for sat in cfg["sens_sat_pct"]:
        h = cam_hour.copy()
        h["is_rain"] = (h["precip_mm"] >= rain_mm).astype(int)
        thr = h.groupby("camera_id")["cars"].transform(lambda s: s.quantile(sat / 100))
        h["saturated"] = h["cars"] >= thr
        pct_s = h.groupby("camera_id").apply(camera_pct).rename("pct").reset_index()
        for road in ["ทั้งหมด", "ถนนหลัก"]:
            meta = cam_meta if road == "ทั้งหมด" else cam_meta[cam_meta["road_type"] == road]
            c = pct_s.merge(meta, on="camera_id")
            for cut in cfg["sens_cuts_m"]:
                rows.append({"rain_mm": rain_mm, "sat_pct": sat, "road": road,
                             **summarize(c, cut)})

sens = pd.DataFrame(rows)
sens.to_csv(P / "sensitivity.csv", index=False)

# ตรวจว่าแถวหลักตรงกับผลหลักในข้อ 3.2
key = sens[(sens["rain_mm"] == 0.1) & (sens["sat_pct"] == 90) &
           (sens["road"] == "ทั้งหมด") & (sens["cut_m"] == cfg["near_cut_m"])]
print("ตรงกับผลหลัก:", np.isclose(key["delta"].iloc[0], main["delta"]))
```

**ต้องได้ `True`** ถ้าไม่ตรงแปลว่ามีบั๊กในการคำนวณซ้ำ ให้แก้ก่อนทำอย่างอื่น

### 3.6 Station insight (ข้อ 5.7)

```python
stations = pd.DataFrame(json.load(open("data/external/osm_stations.json", encoding="utf-8")))
stations["name"] = stations["tags"].apply(lambda t: t.get("name", "ไม่ระบุชื่อ"))

valid = cam[cam["pct"].notna()]
rows = []
for _, s in stations.iterrows():
    d = haversine_m(valid["lat"].values, valid["lon"].values, s["lat"], s["lon"])
    near = valid[d <= cfg["near_cut_m"]]
    far = valid[(d > cfg["near_cut_m"]) & (d <= 2000)]
    if len(near) >= 2 and len(far) >= 2:
        rows.append({"station": s["name"], "lat": s["lat"], "lon": s["lon"],
                     "n_near_cams": len(near),
                     "mean_pct_near": near["pct"].mean(),
                     "mean_pct_far": far["pct"].mean(),
                     "gap": far["pct"].mean() - near["pct"].mean()})
pd.DataFrame(rows).sort_values("gap", ascending=False).to_csv(
    P / "station_insight.csv", index=False)
```

**นิยาม:** สถานีหนึ่งมี "กล้องใกล้" คือกล้องที่ห่างไม่เกิน 500 ม. และ "กล้องไกล" คือกล้องที่ห่าง 500–2,000 ม. ถ้ามีกล้องไม่ถึง 2 ตัวในกลุ่มใดกลุ่มหนึ่ง จะไม่แสดงสถานีนั้น เพื่อไม่ให้ตัวเลขอิงกล้องตัวเดียว

---

## ขั้นที่ 4: อ่านผลและเขียน `results.md` (อ. 1 – พ. 2)

โครงของ `docs/results.md` ให้ใช้ตามนี้ และกรอกตัวเลขจากไฟล์ที่รันได้จริงเท่านั้น

```markdown
# ผลการวิเคราะห์

## ค่าหลัก (ประกาศก่อนดูผล)
(ตารางนิยามจากขั้นที่ 1 วางตรงนี้)
- จำนวนกล้องที่วิเคราะห์ได้: __ (ใกล้ __ / ไกล __)

## 1. % เพิ่มรายกล้อง
- มัธยฐานทั้งหมด: __ %, ช่วงกลาง (IQR): __ ถึง __ %

## 2. ส่วนต่างใกล้-ไกล
- Δ = __ % (CI 95%: __ ถึง __), Mann-Whitney p = __

## 3. Regression (ยืนยัน)
- ค่าสัมประสิทธิ์ is_rain:dist_km = __ (p = __)

## 4. ผู้โดยสาร
(ตารางจาก ridership_check.csv: สาย, ประเภทวัน, จำนวนวันฝน/แห้ง, อัตราส่วน, p)

## 5. Sensitivity
(ตารางย่อจาก sensitivity.csv)
- เครื่องหมายของ Δ เป็นบวกทุกแถวหรือไม่: __
- ถ้าไม่: แถวไหนที่เปลี่ยน และเพราะอะไร

## 6. ข้อจำกัด
- (รายการจากข้อ 3 ของไฟล์ 00 และผล validation ของ C)
```

**กฎการรายงาน**
- รายงาน Δ พร้อม CI เสมอ ห้ามรายงานแค่ค่าเดียว
- ถ้า CI คร่อม 0 ให้เขียนว่า "ยังไม่พบหลักฐานที่ชัดเจน" ห้ามเขียนว่า "ไม่มีผล"
- ถ้าผลกลับทิศ (Δ < 0) ให้เขียนตรงๆ และวิเคราะห์เพิ่มว่าเป็นเพราะถนนติดหรือ confounder ตัวไหน

---

## ขั้นที่ 5: insights และข้อจำกัด (พฤ. 3)

`docs/insights.md` ใช้รูปแบบ **คำถาม → ผล (ตัวเลข + CI) → ความหมาย → ข้อจำกัด**

| ถ้าผลเป็น | เขียนว่า | ข้อเสนอต่อการเตรียมรถไฟฟ้า |
| --- | --- | --- |
| Δ > 0, CI ไม่คร่อม 0, ผู้โดยสารวันฝนเพิ่ม | ผลสอดคล้องกับการหันไปรถไฟฟ้าตอนฝนตก | สถานีที่อยู่ในอันดับต้นของ station_insight ควรเตรียมความถี่รถเพิ่มเมื่อพยากรณ์ฝน |
| Δ ≈ 0 หรือ CI คร่อม 0 | ยังไม่พบหลักฐานที่ชัดเจน | รถไฟฟ้าอาจไม่ได้ช่วยรับคนตอนฝนตกอย่างที่คิด ไม่ควรลงทุนเพิ่มโดยอาศัยหลักฐานนี้ |
| Δ < 0 | ตรงข้ามกับสมมติฐาน | วิเคราะห์เพิ่มว่ามาจากถนนติดหรือ confounder ใด |

**ข้อจำกัดที่ต้องมีในรายงานและวิดีโอ**
- เป็นความสัมพันธ์ ไม่ใช่เหตุและผล ใช้คำว่า "สอดคล้องกับ" ห้ามใช้คำว่า "ทำให้"
- ผู้โดยสารเป็นรายวัน ไม่ใช่รายชั่วโมง และเป็นยอดรวมทั้งระบบ **ไม่มีรายสถานี**
  จึง join กับข้อมูลกล้องไม่ได้ ใช้เป็นการตรวจทิศทางประกอบเท่านั้น
- ข้อมูลมีแค่ 7 วัน (25–31 ส.ค. 2026) สรุปข้ามฤดูไม่ได้ และวันหยุดมีแค่ 2 วัน
- ฝนเป็นระดับเมือง/จุดเดียว ไม่ใช่ระดับกล้อง
- กล้องเห็นแค่รถบนถนน ไม่เห็นว่าคนขึ้นรถไฟฟ้าจริงหรือไม่
- บอกได้ว่าควรเพิ่มความถี่ แต่บอกไม่ได้ว่าต้องเพิ่มกี่ขบวน และควรเช็กก่อนว่าช่วงเร่งด่วนยังเพิ่มได้หรือไม่
- YOLO มีความคลาดเคลื่อนตอนฝน ส่วนกลางคืนไม่เป็นปัญหามากเพราะข้อมูลมีแค่ 06:00–21:00
  เหลือเฉพาะช่วงโพล้เพล้ 19:00–21:00 (ดูผล validation ของ C)
- ฝนอาจทำให้คนไม่ออกจากบ้านเลย ผลที่เห็นอาจรวมผลนี้ด้วย

---

## ขั้นที่ 6: สไลด์และสคริปต์ของคุณ (ศ. 4)

| แผ่น | เนื้อหา | ตัวเลขมาจากไหน |
| --- | --- | --- |
| 2 | ปัญหาและคำถาม: ทำไมคนหันไปรถไฟฟ้าตอนฝนตกหรือไม่ | — |
| 8 | วิธีวัด: % เพิ่มรายกล้องเทียบกับตัวเอง พร้อมแผนภาพ 1 รูป | `results.md` ข้อ 1 |
| 9 | ผลหลัก: กราฟ box plot ใกล้ vs ไกล พร้อม Δ และ CI | `results.md` ข้อ 2 |
| 11 | Sensitivity: ตารางย่อ และข้อสรุปว่าเครื่องหมายคงที่หรือไม่ | `results.md` ข้อ 5 |
| 14 | ข้อจำกัด 4–5 ข้อ | `insights.md` |

**สคริปต์วิดีโอส่วนของคุณ**
- (0:00–1:00) ปัญหา: ตอนฝนตกรถติดและคนแถวสถานีจะเลือกอะไร คำถามของเราคืออะไร
- (7:00–10:00) วิธีวิเคราะห์และผลหลัก: อธิบาย "เทียบกับตัวเอง" ก่อน แล้วให้ดูตัวเลข Δ และ CI
- (14:00–15:00) ข้อจำกัดและการสรุป: บอกชัดว่าเป็นความสัมพันธ์ และเสนอการใช้งานจริงแบบมีเงื่อนไข

---

## PM: วิธีดูแลทีม

**กฎทอง:** ตัวเลขที่ปรากฏในสไลด์ วิดีโอ หรือ dashboard ต้องมาจาก `results.md` และไฟล์ใน `data/processed/` เท่านั้น ถ้ามีตัวเลขที่ไม่ตรงกัน ให้ถือว่า `results.md` ถูกต้อง แล้วแก้ที่ต้นทาง

**tracker ใน `docs/pm_log.md`**

```markdown
# PM Log

## สถานะรายวัน
| วัน | ใคร | งานที่ทำเสร็จ | ติดอะไร | ต้องการความช่วยเหลือ |
| --- | --- | --- | --- | --- |

## มติและการตัดสินใจ
| วันที่ | เรื่อง | มติ | เหตุผล | ใครเห็นชอบ |
| --- | --- | --- | --- | --- |

## ความเสี่ยงที่ติดตาม
| ความเสี่ยง | ระดับ | ใครดูแล | สถานะ |
| --- | --- | --- | --- |
```

**ประชุม 15 นาที** ทุกวันตามที่ตกลงใน 00 ข้อ 6 ตอบ 3 ข้อ: เมื่อวานทำอะไร วันนี้ทำอะไร ติดอะไร และบันทึกเฉพาะสิ่งที่ตัดสินใจลง `pm_log.md`

**เมื่อมีคนติดปัญหาเกินเวลา:** ถามว่า "ถ้าปัญหานี้ยังอยู่ต่อไปอีก 1 วัน งานไหนจะกระทบบ้าง" แล้วปรับแผนตามนั้น ห้ามให้คนเดียวติดอยู่เงียบๆ

**จริยธรรมของการวิเคราะห์:** ห้ามปรับเกณฑ์หลังเห็นผลเพื่อให้ได้ตัวเลขที่ต้องการ ถ้าผลไม่ตามสมมติฐานต้องรายงานตามจริง และรายงาน sensitivity ทั้งหมดเสมอ

---

## ถ้าเจอปัญหา

| อาการ | แก้ |
| --- | --- |
| `KeyError: 'saturated'` | ตรวจว่ารัน `Step04_Clean_Join/clean_join.py` ล่าสุดแล้ว |
| `camera_pct` คืน NaN เกือบทุกกล้อง | จำนวนชั่วโมงแห้งหรือฝนน้อยเกินไป ตรวจ `is_rain.sum()` และ `is_dry.sum()` ตามขั้นที่ 0 |
| Δ ติดลบทั้งที่คาด | ตรวจว่า `near` ตรงกับ `dist_m ≤ cut` และตรวจลำดับ `far` กับ `near` ใน `summarize` |
| CI กว้างมาก | จำนวนกล้องในกลุ่มน้อย ให้รายงานตรงๆ และอย่าสรุปแรง |
| regression ขึ้น warning เรื่อง singular matrix | มีค่าซ้ำซ้อนระหว่าง `is_rain` กับ `dist_km` ตรวจว่า `dist_km` ไม่ได้คงที่ทุกแถว |
| `sensitivity` แถวหลักไม่ตรงกับผลหลัก | ตรวจการ filter `saturated` และ `is_rain` ในลูปว่าคำนวณเหมือนกับที่ 3.2 |
| `station_insight.csv` ว่าง | ปกติ เมื่อไม่มีสถานีไหนมีกล้องพอทั้งสองกลุ่ม ให้ลดเกณฑ์จำนวนกล้องขั้นต่ำเป็น 1 แล้วบันทึกไว้ |
| เวลารันนานมาก | `delta_ci` ใช้ `bootstrap_n = 5000` ทุกครั้งที่เรียก ลองลดเป็น 1000 ในการทดสอบ แล้วใช้ 5000 ตอนรันจริง |

---

## Checklist ก่อนส่งงาน

- [ ] `results.md` มีค่าหลักที่ประกาศไว้ก่อนดูผลอยู่ด้านบน
- [ ] ข้อ 2 (ทดสอบด้วยข้อมูลจำลอง) ผ่าน และบันทึกผลไว้
- [ ] แถวหลักใน `sensitivity.csv` ตรงกับผลหลัก (`True`)
- [ ] Δ พร้อม CI และ p-value ปรากฏในสไลด์ 9 ตรงกับ `results.md`
- [ ] `insights.md` มีข้อจำกัดครบ 5 ข้อ
- [ ] `pm_log.md` บันทึกมติ go/no-go และการตัดสินใจสำคัญทั้งหมด
- [ ] สไลด์ 2, 8, 9, 11, 14 และสคริปต์วิดีโอ 3 ช่วงส่งให้ A แล้ว
- [ ] ตรวจตัวเลขในทุกสไลด์และ dashboard กับ `results.md` แล้ว
