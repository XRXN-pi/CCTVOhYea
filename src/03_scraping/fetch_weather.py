"""ดึงฝนรายชั่วโมงจาก Open-Meteo ช่วงตาม config ได้ค่าระดับเมืองชั่วโมงละ 1 แถว"""
import pandas as pd
import yaml

from fetch import fetch_json

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
OUT = "data/external/weather_hourly.csv"
BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
TIMEZONE = "Asia/Bangkok"


def main():
  cam = pd.read_csv(CFG["cctv_info_path"], usecols=["latitude", "longitude"], encoding="utf-8-sig")
  # รวมกล้องที่อยู่ใกล้กัน (ทศนิยม 1 ตำแหน่ง ~11 กม.) แล้วถ่วงน้ำหนักด้วยจำนวนกล้อง
  points = cam.round(1).value_counts().reset_index(name="n_cameras")

  res = fetch_json(BASE_URL, params={
    "latitude": ",".join(map(str, points["latitude"])),
    "longitude": ",".join(map(str, points["longitude"])),
    "start_date": str(CFG["weather_start"]),
    "end_date": str(CFG["weather_end"]),
    "hourly": "precipitation",
    "timezone": TIMEZONE,
  })
  res = res if isinstance(res, list) else [res]

  total = sum(pd.Series(r["hourly"]["precipitation"], dtype=float) * n
              for r, n in zip(res, points["n_cameras"]))
  out = pd.DataFrame({
    "hour": pd.to_datetime(res[0]["hourly"]["time"]).tz_localize(TIMEZONE),
    "precip_mm": (total / points["n_cameras"].sum()).round(3),
  }).dropna()
  out.to_csv(OUT, index=False)
  print(len(out), "ชั่วโมง", out["hour"].min(), "ถึง", out["hour"].max(), "จุดที่ดึง", len(points))


if __name__ == "__main__":
  main()
