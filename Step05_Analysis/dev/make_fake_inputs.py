"""สร้างอินพุตปลอมให้ครบตาม Data Contract (ข้อ 3 ของไฟล์ 00)

ใช้ตอน A/C/D ยังไม่ส่งข้อมูลจริง เพื่อให้ E รัน analysis.py ได้ครบทุกขั้น
และ B ทำ dashboard ได้ไปพร้อมกัน (นี่คือ "แผนสำรอง" ในข้อ 2 ของไฟล์ 00)

!! ผลที่ได้จากข้อมูลนี้ห้ามเอาไปใส่สไลด์หรือวิดีโอ !!
   ทุกไฟล์ที่สร้างจะมีคอลัมน์/ไฟล์กำกับว่าเป็นของปลอม

รัน:  python Step05_Analysis/dev/make_fake_inputs.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SEED = 11
N_CAM = 100
# ตรงกับข้อมูลจริง: 25–31 ส.ค. 2026, 06:00–21:00, ทุก 10 นาที (6 รูป/ชม.)
DAYS = 7
START = "2026-08-25"
HOUR_MIN, HOUR_MAX = 6, 20
EFFECT_PER_KM = 12.0        # ฝนตก: กล้องไกลสถานี 1 กม. รถเพิ่มขึ้น 12 คัน/ชม.
# ชื่อสายตรงกับไฟล์จริงของกรมการขนส่งทางราง (คอลัมน์ Organization)
LINES = ["ARL", "BTS Gold Line", "BTS Green Line", "MRT Blue Line", "MRT Pink Line",
         "MRT Purple Line", "MRT Yellow Line", "Red Line", "SRT"]


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))


def main():
    rng = np.random.default_rng(SEED)
    P = Path("data/processed"); P.mkdir(parents=True, exist_ok=True)
    X = Path("data/external"); X.mkdir(parents=True, exist_ok=True)

    # ---- สถานี 18 สถานี วางเป็นสองแนวตัดกันแบบคร่าวๆ
    st = []
    for i in range(10):
        st.append({"name": f"สถานีสุขุมวิท {i+1}", "lat": 13.72, "lon": 100.52 + i * 0.012})
    for i in range(8):
        st.append({"name": f"สถานีสีน้ำเงิน {i+1}", "lat": 13.69 + i * 0.011, "lon": 100.56})
    stations = pd.DataFrame(st)
    json.dump([{"type": "node", "id": 1000 + i, "lat": r.lat, "lon": r.lon,
                "tags": {"railway": "station", "station": "subway", "name": r["name"]}}
               for i, r in stations.iterrows()],
              open(X / "osm_stations.json", "w", encoding="utf-8"), ensure_ascii=False)

    # ---- กล้อง 100 ตัว กระจายรอบสถานี ให้มีทั้งใกล้และไกล
    rows = []
    for c in range(N_CAM):
        s = stations.iloc[rng.integers(len(stations))]
        d = rng.uniform(80, 2200)                       # ระยะที่ "ตั้งใจ" วาง
        brg = rng.uniform(0, 2 * np.pi)
        lat = s["lat"] + (d * np.cos(brg)) / 111_320
        lon = s["lon"] + (d * np.sin(brg)) / (111_320 * np.cos(np.radians(s["lat"])))
        rows.append({"camera_id": f"{c+1:03d}", "lat": lat, "lon": lon})
    cams = pd.DataFrame(rows)

    # ระยะจริง = ถึงสถานีที่ใกล้ที่สุด (กล้องอาจใกล้สถานีอื่นกว่าที่วางไว้)
    dmat = np.array([haversine_m(cams["lat"].values, cams["lon"].values, s.lat, s.lon)
                     for s in stations.itertuples()])
    cams["dist_m"] = dmat.min(axis=0)
    cams["nearest_station"] = stations["name"].values[dmat.argmin(axis=0)]
    cams["road_type"] = rng.choice(["ถนนหลัก", "ถนนรอง", "ไม่ทราบ"], N_CAM, p=[.45, .45, .10])
    cams["is_fake"] = True
    cams[["camera_id", "lat", "lon", "dist_m", "nearest_station", "road_type", "is_fake"]] \
        .to_csv(P / "cam_meta.csv", index=False, encoding="utf-8-sig")

    # ---- ฝนรายชั่วโมง ระดับเมือง (ทุกกล้องเจอฝนชั่วโมงเดียวกัน เหมือนข้อมูลจริง)
    all_h = pd.date_range(START, periods=24 * DAYS, freq="h", tz="Asia/Bangkok")
    hours = all_h[(all_h.hour >= HOUR_MIN) & (all_h.hour <= HOUR_MAX)]
    wet_day = rng.random(DAYS) < 0.6
    precip = np.zeros(len(hours))
    for i, h in enumerate(hours):
        day = (h.normalize() - hours[0].normalize()).days
        # ฝนมักตกบ่าย-เย็น
        p_rain = 0.35 if (wet_day[day] and 13 <= h.hour <= 20) else (0.06 if wet_day[day] else 0.02)
        if rng.random() < p_rain:
            precip[i] = rng.uniform(0.2, 9.0)
    wx = pd.DataFrame({"hour": hours, "precip_mm": precip})
    wx["precip_prev"] = wx["precip_mm"].shift(1).fillna(0.0)
    wx.to_csv(X / "weather_hourly.csv", index=False)

    # ---- camera_hour
    ch = []
    for _, c in cams.iterrows():
        cam_scale = rng.uniform(0.6, 1.8)               # กล้องแต่ละตัวเห็นถนนกว้างไม่เท่ากัน
        for h, pr, prp in wx.itertuples(index=False):
            rain = int(pr >= 0.1)
            hod = h.hour
            peak = 14 if hod in (7, 8, 9) else (12 if hod in (17, 18, 19) else 0)
            night = -18 if hod <= 5 or hod >= 23 else 0
            wk = -6 if h.dayofweek >= 5 else 0
            base = max(2.0, 32 + peak + night + wk)
            mu = (base + rain * (c["dist_m"] / 1000) * EFFECT_PER_KM) * cam_scale
            cars = max(0.0, rng.normal(mu, mu * 0.18))
            ch.append({"camera_id": c["camera_id"], "hour": h,
                       "cars": round(cars, 1),
                       "motorcycle": round(max(0.0, rng.normal(cars * 0.4, 3)), 1),
                       "n_images": 6,
                       "precip_mm": pr, "precip_prev": prp,
                       "hod": hod,
                       "daytype": "weekend" if h.dayofweek >= 5 else "weekday",
                       "dist_m": c["dist_m"], "dist_km": c["dist_m"] / 1000,
                       "road_type": c["road_type"]})
    cam_hour = pd.DataFrame(ch)
    cam_hour["is_rain"] = (cam_hour["precip_mm"] >= 0.1).astype(int)
    cam_hour["is_dry"] = ((cam_hour["precip_mm"] < 0.1) &
                          (cam_hour["precip_prev"] < 0.1)).astype(int)
    cam_hour["near"] = (cam_hour["dist_m"] <= 500).astype(int)
    thr = cam_hour.groupby("camera_id")["cars"].transform(lambda s: s.quantile(0.90))
    cam_hour["saturated"] = cam_hour["cars"] >= thr
    cam_hour.to_parquet(P / "camera_hour.parquet", index=False)

    # ---- ผู้โดยสารรายวัน: วันฝน = ชั่วโมงฝน >= 3 ในช่วง 07:00-20:59
    wx["date"] = wx["hour"].dt.date
    day_tbl = (wx[(wx["hour"].dt.hour >= 7) & (wx["hour"].dt.hour <= 20)]
               .assign(rain_h=lambda d: (d["precip_mm"] >= 0.1).astype(int))
               .groupby("date", as_index=False)["rain_h"].sum()
               .rename(columns={"rain_h": "rain_hours_day"}))
    day_tbl["is_rain_day"] = (day_tbl["rain_hours_day"] >= 3).astype(int)
    day_tbl["daytype"] = pd.to_datetime(day_tbl["date"]).dt.dayofweek.map(
        lambda x: "weekend" if x >= 5 else "weekday")
    dr = []
    for line in LINES:
        b = rng.uniform(250_000, 700_000)
        for _, d in day_tbl.iterrows():
            lv = b * (0.62 if d["daytype"] == "weekend" else 1.0)
            lv *= 1 + 0.035 * d["is_rain_day"]          # วันฝนผู้โดยสารเพิ่ม ~3.5%
            dr.append({"date": d["date"], "line": line,
                       "passengers": int(rng.normal(lv, lv * 0.06)),
                       "rain_hours_day": int(d["rain_hours_day"]),
                       "is_rain_day": int(d["is_rain_day"]), "daytype": d["daytype"]})
    pd.DataFrame(dr).to_parquet(P / "daily_ridership.parquet", index=False)

    (P / "_FAKE_DATA_DO_NOT_SUBMIT.txt").write_text(
        "ไฟล์ใน data/processed/ ชุดนี้สร้างจาก Step05_Analysis/dev/make_fake_inputs.py\n"
        "เป็นข้อมูลปลอมสำหรับทดสอบ pipeline เท่านั้น ห้ามเอาตัวเลขไปใส่สไลด์หรือวิดีโอ\n"
        "ลบไฟล์นี้เมื่อแทนด้วยข้อมูลจริงจาก A แล้ว\n", encoding="utf-8")

    n_rain_day = int(day_tbl["is_rain_day"].sum())
    print(f"สร้างข้อมูลปลอมแล้ว: {N_CAM} กล้อง, {len(cam_hour):,} แถว camera_hour")
    print(f"  ชั่วโมงฝน {int(cam_hour['is_rain'].sum()/N_CAM)} ชม./กล้อง "
          f"จาก {len(hours)} ชม., วันฝน {n_rain_day}/{DAYS} วัน")
    print(f"  กล้องใกล้ (<=500ม.) {int((cams['dist_m']<=500).sum())} / "
          f"ไกล {int((cams['dist_m']>500).sum())}")
    print(f"  ผลที่ใส่ไว้: EFFECT_PER_KM = {EFFECT_PER_KM} -> analysis.py ควรได้ Δ เป็นบวก")


if __name__ == "__main__":
    main()
