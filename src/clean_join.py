from pathlib import Path

import numpy as np
import pandas as pd
import yaml

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
P = Path("data/processed")
P.mkdir(parents=True, exist_ok=True)

def to_bkk(s):
    return pd.to_datetime(s, utc=True).dt.tz_convert("Asia/Bangkok")

def main():
    print("======== clean + join ========")
    # ---- โหลดข้อมูล ----
    img = pd.read_csv("data/interim/images_index.csv", dtype={"camera_id": str})
    img["ts"] = to_bkk(img["ts"])
    img = img[img["ts"].dt.hour.between(cfg["hour_min"], cfg["hour_max"])].copy()
    det = pd.read_csv("data/interim/detections.csv")
    img = img.merge(det, on="path", how="inner")            # เฉพาะรูปที่ YOLO ทำแล้ว
    img["car_total"] = img["car"] + img["bus"] + img["truck"]
    img["hour"] = img["ts"].dt.floor("h")

    # ฝนรายกล้องรายชั่วโมง
    weather = pd.read_csv("data/external/weather_hourly.csv", dtype={"camera_id": str})
    weather["hour"] = to_bkk(weather["timestamp"])
    weather = weather.rename(columns={"precipitation": "precip_mm"})[["camera_id", "hour", "precip_mm"]]
    cam_meta = pd.read_csv(P / "cam_meta.csv", dtype={"camera_id": str})
    rid = pd.read_csv("data/external/ridership.csv", parse_dates=["Date"]).rename(
        columns={"Date": "date", "Organization": "line", "Number_Passenger": "passengers"})
    rid = rid.dropna(subset=["passengers"])
    rid = rid[~rid["line"].isin(cfg["ridership_exclude"])]
    rid = rid[rid["date"].between(cfg["weather_start"], cfg["weather_end"])]   # เฉพาะช่วงที่มีข้อมูลฝน

    # ---- camera_hour ----
    cam_hour = (img.groupby(["camera_id", "hour"], as_index=False)
                .agg(cars=("car_total", "median"),
                        motorcycle=("motorcycle", "median"),
                        n_images=("path", "size")))
    n_before = len(cam_hour)
    # ต้องคำนวณชั่วโมงก่อนหน้าจากตารางฝนที่ต่อเนื่อง (รูปมีแค่ 06–21 น.)
    weather = weather.sort_values(["camera_id", "hour"])
    weather["precip_prev"] = weather.groupby("camera_id")["precip_mm"].shift(1)
    cam_hour = cam_hour.merge(weather, on=["camera_id", "hour"], how="inner")  # ตัดชั่วโมงที่ไม่มีข้อมูลฝน
    n_no_weather = n_before - len(cam_hour)
    thr_rain = cfg["rain_mm_per_h"]
    cam_hour = cam_hour.sort_values(["camera_id", "hour"])
    cam_hour["is_rain"] = (cam_hour["precip_mm"] >= thr_rain).astype(int)
    # แห้ง = ต่ำกว่าเกณฑ์ทั้งชั่วโมงนี้และชั่วโมงก่อนหน้า (ตรงกับ src/analysis/analysis.py)
    cam_hour["is_dry"] = ((cam_hour["precip_mm"] < thr_rain) &
                        (cam_hour["precip_prev"].fillna(0) < thr_rain)).astype(int)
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
    # ผู้โดยสารเป็นตัวเลขทั้งเมือง จึงใช้ฝนเฉลี่ยของทุกกล้องในแต่ละชั่วโมง
    wl = weather.groupby("hour", as_index=False)["precip_mm"].mean()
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

if __name__ == "__main__":
    main()