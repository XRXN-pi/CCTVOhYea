"""Step05 — การวิเคราะห์ทั้งหมดของหัวข้อ K (เจ้าของไฟล์: E)

คำถาม: ตอนฝนตก ถนนใกล้สถานีรถไฟฟ้ามีรถเพิ่มขึ้น "น้อยกว่า" ถนนไกลสถานีหรือไม่

อินพุต
  data/processed/camera_hour.parquet      (จาก A)
  data/processed/cam_meta.csv             (จาก D)
  data/processed/daily_ridership.parquet  (จาก A)
  data/external/stations.csv              (จาก D — code, route, station, lat, lon)
    หรือ data/external/osm_stations.json  (รูปแบบเดิมตามแผน 04 ยังรองรับอยู่)

เอาต์พุต
  data/processed/camera_summary.parquet
  data/processed/sensitivity.csv
  data/processed/station_insight.csv
  data/processed/ridership_check.csv
  data/processed/results_numbers.json     ตัวเลขทุกตัวที่ใช้อ้างในสไลด์/วิดีโอ
  docs/results_auto.md                    ตัวเลขที่กรอกอัตโนมัติ (ห้ามแก้มือ)

รันจากรากโปรเจกต์:
  python -m src.analysis.analysis
  python -m src.analysis.analysis --quick     # bootstrap 1000, sensitivity ย่อ (ตอนพัฒนา)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import mannwhitneyu

# haversine_m เป็นของ D ใน src/geo.py ถ้ายังไม่มีให้ใช้ตัวสำรองที่สูตรเดียวกัน
try:
    from geo import haversine_m
except Exception:  # pragma: no cover
    def haversine_m(lat1, lon1, lat2, lon2):
        R = 6371000
        p1, p2 = np.radians(lat1), np.radians(lat2)
        dphi = p2 - p1
        dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
        a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
        return 2 * R * np.arcsin(np.sqrt(a))

# Windows console เป็น cp1252 ทำให้ print ภาษาไทยพัง ต้องบังคับ UTF-8 ก่อน
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROAD_KEEP = ["ถนนหลัก", "ถนนรอง"]

# สายที่ใช้ตอบคำถามหลัก (ประกาศก่อนเห็นผล 4 ธ.ค.)
# ตัด SRT และ Red Line ออกด้วยเหตุผลเชิงนิยาม ไม่ใช่เพราะตัวเลข:
#   - ระยะกล้องถึงสถานีวัดจากสถานีที่ OSM ติดแท็ก subway / light_rail เท่านั้น
#     สถานี SRT ไม่อยู่ในชุดนั้น ถ้าเอาผู้โดยสาร SRT มารวมจะกลายเป็นการรายงาน
#     เครือข่ายที่ไม่ได้อยู่ในการคำนวณระยะของเราเลย
#   - SRT เป็นรถไฟทางไกล การเดินทางวางแผนล่วงหน้า ไม่ใช่การตัดสินใจตอนฝนเริ่มตก
#   - Red Line เป็นสายชานเมืองรอบนอก อยู่นอกพื้นที่ที่กล้องกระจุกตัว
# ยังคำนวณและเขียนทุกสายลงไฟล์ไว้ให้ตรวจสอบย้อนได้ แต่ติดธง in_scope ไว้
RIDERSHIP_EXCLUDE = ["SRT", "Red Line"]


# ---------------------------------------------------------------- utilities
def load_config(path: str = "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def apply_thresholds(df: pd.DataFrame, rain_mm: float, sat_pct: float) -> pd.DataFrame:
    """สร้าง is_rain / is_dry / saturated ใหม่จากเกณฑ์ที่ส่งเข้ามา

    ใช้ฟังก์ชันนี้ทั้งในผลหลักและใน sensitivity เพื่อให้แถวหลักของ sensitivity
    ตรงกับผลหลักเสมอ (ถ้าเขียนแยกกันจะเพี้ยนได้ง่าย)

    ฝนตก  = precip_mm >= rain_mm
    แห้ง   = precip_mm < rain_mm ทั้งชั่วโมงนี้และชั่วโมงก่อนหน้า (ไม่ใช่ "เท่ากับ 0")
    ติดเต็ม = cars >= เปอร์เซ็นไทล์ sat_pct ของกล้องนั้น
    """
    d = df.copy()
    if "precip_prev" not in d.columns:
        d = d.sort_values(["camera_id", "hour"])
        d["precip_prev"] = d.groupby("camera_id")["precip_mm"].shift(1)
    d["is_rain"] = (d["precip_mm"] >= rain_mm).astype(int)
    prev_wet = (d["precip_prev"].fillna(0) >= rain_mm)
    d["is_dry"] = ((d["precip_mm"] < rain_mm) & (~prev_wet)).astype(int)
    thr = d.groupby("camera_id")["cars"].transform(lambda s: s.quantile(sat_pct / 100))
    d["saturated"] = d["cars"] >= thr
    return d


# ลำดับการจับคู่ชั่วโมงฝนกับชั่วโมงแห้ง (ประกาศไว้ก่อนเห็นผล)
# ข้อมูลมีแค่ 7 วัน (25–31 ส.ค. 2026) และเป็นวันหยุดแค่ 2 วัน (ส. 29, อา. 30)
# ถ้าบังคับจับคู่ที่ hod+daytype อย่างเดียว กล้องที่ฝนตกเฉพาะวันหยุด
# จะมีฐานเทียบมาจากวันเดียว ซึ่งแกว่งเกินกว่าจะเชื่อได้
# จึงไล่จากเกณฑ์เข้มที่สุดก่อน แล้วผ่อนทีละขั้นเฉพาะกล้องที่จับคู่ไม่พอ
# และ "บันทึกไว้ว่ากล้องไหนใช้ขั้นไหน" เพื่อรายงานตรงๆ ใน results.md
MATCH_LEVELS = [("hod", "daytype"), ("hod",), ()]
LEVEL_NAME = {1: "hod+daytype", 2: "hod เท่านั้น", 3: "มัธยฐานแห้งทั้งกล้อง", 0: "ไม่พอ (ตัดออก)"}


def camera_pct(g: pd.DataFrame, min_match: int) -> tuple[float, int, int]:
    """% ที่รถเพิ่มขึ้นตอนฝนตก เทียบกับชั่วโมงแห้งของกล้องตัวเดียวกัน

    เทียบกับตัวเองเสมอ จึงไม่ต้องกังวลว่ากล้องแต่ละตัวเห็นถนนกว้างไม่เท่ากัน
    คืนค่า (pct, จำนวนชั่วโมงฝนที่จับคู่ได้, ขั้นการจับคู่ที่ใช้)
    ขั้น 1 = hod+daytype (ที่ต้องการ), 2 = hod, 3 = มัธยฐานแห้งทั้งกล้อง, 0 = ตัดออก
    """
    g = g[~g["saturated"]]
    rain = g[g["is_rain"] == 1]
    dry = g[g["is_dry"] == 1]
    if rain.empty or dry.empty:
        return np.nan, 0, 0
    n_last = 0
    for level, keys in enumerate(MATCH_LEVELS, start=1):
        if keys:
            base = (dry.groupby(list(keys), as_index=False)["cars"].median()
                       .rename(columns={"cars": "base"}))
            m = rain.merge(base, on=list(keys), how="inner")
        else:
            m = rain.assign(base=dry["cars"].median())
        m = m[m["base"] > 0]
        n_last = len(m)
        if n_last >= min_match:
            return float(((m["cars"] / m["base"]) - 1).median() * 100), n_last, level
    return np.nan, n_last, 0


def pct_table(df: pd.DataFrame, min_match: int) -> pd.DataFrame:
    rows = []
    for cid, g in df.groupby("camera_id", sort=True):
        pct, n, lvl = camera_pct(g, min_match)
        rows.append({"camera_id": cid, "pct": pct, "n_rain_match": n, "match_level": lvl})
    return pd.DataFrame(rows)


def delta_ci(near: np.ndarray, far: np.ndarray, n: int, seed: int):
    """Δ = mean(ไกล) − mean(ใกล้) พร้อม CI 95% จากการ resample ระดับ "กล้อง"

    resample ระดับกล้องเพราะหน่วยที่เป็นอิสระต่อกันคือกล้อง ไม่ใช่ชั่วโมง
    """
    if near.size == 0 or far.size == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    boots = np.empty(n)
    for i in range(n):
        boots[i] = rng.choice(far, far.size).mean() - rng.choice(near, near.size).mean()
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(far.mean() - near.mean()), float(lo), float(hi)


def summarize(cam: pd.DataFrame, cut: float, boot_n: int, seed: int) -> dict:
    near = cam.loc[(cam["dist_m"] <= cut) & cam["pct"].notna(), "pct"].to_numpy()
    far = cam.loc[(cam["dist_m"] > cut) & cam["pct"].notna(), "pct"].to_numpy()
    d, lo, hi = delta_ci(near, far, boot_n, seed)
    if near.size >= 1 and far.size >= 1:
        p = float(mannwhitneyu(far, near, alternative="greater")[1])
    else:
        p = np.nan
    return {"cut_m": cut, "delta": d, "ci_lo": lo, "ci_hi": hi, "p_value": p,
            "n_near": int(near.size), "n_far": int(far.size),
            "mean_near": float(near.mean()) if near.size else np.nan,
            "mean_far": float(far.mean()) if far.size else np.nan}


# ---------------------------------------------------------------- steps
def run_regression(cam_hour: pd.DataFrame):
    """ยืนยันผลอีกทางด้วย OLS ที่คุมกล้อง ชั่วโมง และประเภทวัน

    is_rain:dist_km > 0 แปลว่ายิ่งไกลสถานี ฝนยิ่งทำให้รถเพิ่มมากขึ้น (ตรงกับสมมติฐาน)
    """
    try:
        import statsmodels.formula.api as smf
    except ImportError:
        print("  [ข้าม] ไม่มี statsmodels — pip install statsmodels")
        return None
    d = cam_hour[~cam_hour["saturated"]].copy()
    d = d[d["cars"].notna() & d["dist_km"].notna()]
    if d["dist_km"].nunique() < 2 or d["camera_id"].nunique() < 2:
        print("  [ข้าม] dist_km หรือ camera_id ไม่มีความแปรปรวนพอ")
        return None
    d["lcars"] = np.log1p(d["cars"])
    reg = smf.ols("lcars ~ is_rain + is_rain:dist_km + C(camera_id) + C(hod) + C(daytype)",
                  data=d).fit(cov_type="cluster", cov_kwds={"groups": d["camera_id"]})
    term = "is_rain:dist_km"
    out = {"coef": float(reg.params[term]), "p_value": float(reg.pvalues[term]),
           "n_obs": int(reg.nobs), "n_cameras": int(d["camera_id"].nunique())}
    print(f"  is_rain:dist_km = {out['coef']:.4f}, p = {out['p_value']:.4f}, n = {out['n_obs']}")
    return out


def run_ridership(P: Path, exclude: list[str]) -> pd.DataFrame | None:
    f = P / "daily_ridership.parquet"
    if not f.exists():
        print("  [ข้าม] ยังไม่มี daily_ridership.parquet")
        return None
    daily = pd.read_parquet(f)
    rows = []
    for (line, dt), g in daily.groupby(["line", "daytype"]):
        rain = g.loc[g["is_rain_day"] == 1, "passengers"]
        dry = g.loc[g["is_rain_day"] == 0, "passengers"]
        # ข้อมูลมีแค่ 7 วัน การทดสอบนัยสำคัญกับ n ระดับนี้ไม่มีความหมาย
        # จึงรายงานเป็นค่าสังเกต (descriptive) และติดธงไว้ว่าตีความเชิงสถิติไม่ได้
        row = {"line": line, "daytype": dt, "in_scope": line not in exclude,
               "n_rain": len(rain), "n_dry": len(dry),
               "ratio": np.nan, "p_value": np.nan, "interpretable": False}
        if len(rain) >= 1 and len(dry) >= 1:
            row["ratio"] = float(rain.mean() / dry.mean())
        if len(rain) >= 3 and len(dry) >= 3:
            row["p_value"] = float(mannwhitneyu(rain, dry, alternative="two-sided")[1])
            row["interpretable"] = bool(len(rain) >= 8 and len(dry) >= 8)
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(P / "ridership_check.csv", index=False, encoding="utf-8-sig")
    n_ok = int(out["interpretable"].sum()) if "interpretable" in out else 0
    n_in = int(out["in_scope"].sum())
    print(f"  เขียน ridership_check.csv ({len(out)} แถว, "
          f"อยู่ในขอบเขต {n_in} แถว, ตีความเชิงสถิติได้ {n_ok} แถว)")
    dropped = sorted(set(out.loc[~out["in_scope"], "line"]))
    if dropped:
        print(f"  ตัดออกจากผลหลัก (ประกาศไว้ก่อน): {', '.join(dropped)}")
    if n_ok == 0:
        print("  หมายเหตุ: จำนวนวันน้อยเกินกว่าจะทดสอบนัยสำคัญ "
              "ให้รายงานเป็นค่าสังเกตเท่านั้น ห้ามอ้าง p-value")
    return out


def run_sensitivity(cam_hour_raw, cam_meta, cfg, P: Path, boot_n: int, quick: bool):
    rain_grid = cfg["sens_rain_mm"] if not quick else [cfg["rain_mm_per_h"]]
    sat_grid = cfg["sens_sat_pct"] if not quick else [cfg["saturation_pct"]]
    rows = []
    for rain_mm in rain_grid:
        for sat in sat_grid:
            h = apply_thresholds(cam_hour_raw, rain_mm, sat)
            pct_s = pct_table(h, cfg["min_rain_matches"])
            for road in ["ทั้งหมด", "ถนนหลัก"]:
                meta = cam_meta if road == "ทั้งหมด" else cam_meta[cam_meta["road_type"] == road]
                c = pct_s.merge(meta, on="camera_id")
                for cut in cfg["sens_cuts_m"]:
                    rows.append({"rain_mm": rain_mm, "sat_pct": sat, "road": road,
                                 **summarize(c, cut, boot_n, cfg["seed"])})
    sens = pd.DataFrame(rows)
    sens.to_csv(P / "sensitivity.csv", index=False, encoding="utf-8-sig")
    print(f"  เขียน sensitivity.csv ({len(sens)} แถว)")
    return sens


def load_stations(ext: Path):
    """อ่านตำแหน่งสถานี คืน (DataFrame[name, lat, lon], ชื่อไฟล์ที่ใช้) หรือ (None, None)

    รองรับ 2 รูปแบบ เพราะ D ส่ง stations.csv (ดึงจาก Wikipedia) ไม่ใช่
    osm_stations.json ตามที่แผน 04 เขียนไว้เดิม
      - stations.csv      : code, route, station, lat, lon, color
      - osm_stations.json : รูปแบบ Overpass (tags.name)
    ชื่อสถานีใน stations.csv ซ้ำกันข้ามสาย จึงต่อรหัสสถานีท้ายชื่อให้แยกออกจากกัน
    """
    csv_f, json_f = ext / "stations.csv", ext / "osm_stations.json"
    if csv_f.exists():
        st = pd.read_csv(csv_f)
        n_all = len(st)
        st = st.dropna(subset=["lat", "lon"])
        if n_all - len(st):
            print(f"  [เตือน] stations.csv ไม่มีพิกัด {n_all - len(st)} สถานี ตัดออก")
        name = st["station"].astype(str)
        if "code" in st.columns:
            name = name + " (" + st["code"].astype(str) + ")"
        return pd.DataFrame({"name": name.values,
                             "lat": st["lat"].astype(float).values,
                             "lon": st["lon"].astype(float).values}), csv_f.name
    if json_f.exists():
        raw = json.load(open(json_f, encoding="utf-8"))
        st = pd.DataFrame(raw)
        if st.empty:
            return None, None
        name = st.get("tags", pd.Series([{}] * len(st))).apply(
            lambda t: (t or {}).get("name", "ไม่ระบุชื่อ"))
        return pd.DataFrame({"name": name.values,
                             "lat": st["lat"].astype(float).values,
                             "lon": st["lon"].astype(float).values}), json_f.name
    return None, None


def run_station_insight(cam: pd.DataFrame, cfg, P: Path, ext: Path):
    stations, src_name = load_stations(ext)
    if stations is None or stations.empty:
        print(f"  [ข้าม] ยังไม่มีไฟล์สถานี ({ext / 'stations.csv'} "
              f"หรือ {ext / 'osm_stations.json'})")
        return None
    print(f"  ใช้ตำแหน่งสถานีจาก {src_name} ({len(stations)} สถานี)")
    valid = cam[cam["pct"].notna()]
    for min_cams in (2, 1):          # ถ้าเกณฑ์ 2 กล้องได้ตารางว่าง ค่อยลดเป็น 1 แล้วบันทึกไว้
        rows = []
        for _, s in stations.iterrows():
            d = haversine_m(valid["lat"].values, valid["lon"].values, s["lat"], s["lon"])
            near = valid[d <= cfg["near_cut_m"]]
            far = valid[(d > cfg["near_cut_m"]) & (d <= 2000)]
            if len(near) >= min_cams and len(far) >= min_cams:
                rows.append({"station": s["name"], "lat": float(s["lat"]), "lon": float(s["lon"]),
                             "n_near_cams": len(near), "n_far_cams": len(far),
                             "mean_pct_near": float(near["pct"].mean()),
                             "mean_pct_far": float(far["pct"].mean()),
                             "gap": float(far["pct"].mean() - near["pct"].mean()),
                             "min_cams_rule": min_cams})
        if rows:
            break
    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values("gap", ascending=False)
    out.to_csv(P / "station_insight.csv", index=False, encoding="utf-8-sig")
    print(f"  เขียน station_insight.csv ({len(out)} สถานี, เกณฑ์ขั้นต่ำ "
          f"{out['min_cams_rule'].iloc[0] if not out.empty else '-'} กล้อง/กลุ่ม)")
    return out


# ---------------------------------------------------------------- report
def _ridership_note(res: dict) -> str:
    """ข้อความกำกับหัวข้อผู้โดยสาร สร้างจากจำนวนวันจริง ไม่ hardcode

    เดิมเขียนตายตัวว่า "ข้อมูลมีแค่ 7 วัน" ซึ่งจริงตอนที่ยังไม่มีไฟล์ผู้โดยสาร
    ครบช่วง พอได้ข้อมูล พ.ค.-ต.ค. แล้วข้อความนั้นขัดกับตารางใต้มันเอง
    """
    rows = res.get("ridership_rows") or []
    if not rows:
        return "- ยังไม่มีข้อมูลผู้โดยสาร"
    n_ok = sum(1 for r in rows if r.get("interpretable"))
    # นับจำนวนวันของสายเดียว โดยรวมทุก daytype เข้าด้วยกัน
    # (ถ้าใช้ max ต่อแถวจะได้แค่ weekday ไม่รวม weekend)
    per_line = {}
    for r in rows:
        a, b = per_line.get(r["line"], (0, 0))
        per_line[r["line"]] = (a + r["n_rain"], b + r["n_dry"])
    rain, dry = max(per_line.values(), key=sum)
    days = rain + dry
    if n_ok == 0:
        return (f"⚠️ เทียบได้ {days} วัน (วันฝน {rain}) น้อยเกินกว่าจะทดสอบนัยสำคัญ "
                "รายงานเป็นค่าสังเกต ห้ามอ้าง p-value")
    return (f"เทียบรายวัน {days} วัน (วันฝน {rain}) **คนละช่วงกับภาพ CCTV** "
            f"ซึ่งมีแค่ 7 วัน · ตีความเชิงสถิติได้ {n_ok} จาก {len(rows)} แถว")


def _nan_to_none(o):
    """NaN/Inf ไม่ใช่ JSON ที่ถูกต้องตามมาตรฐาน ตัวอ่านภาษาอื่น (เช่น JSON.parse
    ของ JavaScript ที่ dashboard ใช้) จะ error แปลงเป็น null ก่อนเขียนเสมอ"""
    if isinstance(o, dict):
        return {k: _nan_to_none(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_nan_to_none(v) for v in o]
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return None
    return o


def write_results_auto(res: dict, path: Path):
    def f(x, nd=2):
        return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.{nd}f}"

    m, c = res["main"], res["constants"]
    verdict = res["verdict"]
    lines = [
        "# ตัวเลขผลการวิเคราะห์ (สร้างอัตโนมัติ — ห้ามแก้ด้วยมือ)",
        "",
        f"สร้างจาก `src/analysis/analysis.py` เมื่อ {res['generated_at']}",
        "",
        "ทุกตัวเลขในสไลด์ วิดีโอ และ dashboard ต้องมาจากไฟล์นี้",
        "",
        "## ค่าหลัก (ประกาศก่อนดูผล)",
        "",
        "| นิยาม | ค่า |", "| --- | --- |",
        f"| ฝนตก | precipitation ≥ {c['rain_mm_per_h']} มม./ชม. |",
        f"| แห้ง | ฝน < {c['rain_mm_per_h']} มม./ชม. ทั้งชั่วโมงนี้และชั่วโมงก่อนหน้า "
        f"(ไม่ใช่ \"เท่ากับ 0\") |",
        f"| ใกล้สถานี | ระยะถึงสถานีใกล้สุด ≤ {c['near_cut_m']} ม. |",
        f"| ถนนติดเต็ม | รถในชั่วโมงนั้น ≥ P{c['saturation_pct']} ของกล้องนั้น |",
        f"| จับคู่ขั้นต่ำ | {c['min_rain_matches']} ชั่วโมงฝน |",
        f"| bootstrap | {c['bootstrap_n']} รอบ, seed {c['seed']} |",
        "",
        f"- กล้องที่มีข้อมูล: {res['n_cameras_total']} ตัว "
        f"(วิเคราะห์ได้ {res['n_cameras_valid']} / ใกล้ {m['n_near']} / ไกล {m['n_far']})",
        f"- ชั่วโมงทั้งหมด {res['n_hours']:,} แถว | ชั่วโมงฝน {res['n_rain_hours']:,} | "
        f"ชั่วโมงแห้ง {res['n_dry_hours']:,}",
        "- ขั้นการจับคู่ชั่วโมงแห้งที่ใช้จริง (ประกาศลำดับไว้ก่อนเห็นผล): "
        + ", ".join(f"{k} = {v} กล้อง" for k, v in res["match_levels"].items()),
        "",
        "## 1. % เพิ่มรายกล้อง",
        "",
        f"- มัธยฐานทั้งหมด: **{f(res['pct_median'])} %**, "
        f"ช่วงกลาง (IQR): {f(res['pct_q25'])} ถึง {f(res['pct_q75'])} %",
        f"- กลุ่มใกล้ mean = {f(m['mean_near'])} % | กลุ่มไกล mean = {f(m['mean_far'])} %",
        "",
        "## 2. ส่วนต่างใกล้-ไกล (ผลหลัก)",
        "",
        f"- **Δ = {f(m['delta'])} %** (CI 95%: {f(m['ci_lo'])} ถึง {f(m['ci_hi'])})",
        f"- Mann-Whitney p = {f(m['p_value'], 4)} (ทางเดียว: ไกล > ใกล้)",
        f"- ข้อสรุปตามกฎการรายงาน: **{verdict}**",
        "",
        "## 3. Regression (ยืนยันอีกทาง)",
        "",
    ]
    if res.get("regression"):
        r = res["regression"]
        lines += [f"- `is_rain:dist_km` = **{f(r['coef'], 4)}** (p = {f(r['p_value'], 4)}), "
                  f"n = {r['n_obs']:,} แถว, {r['n_cameras']} กล้อง",
                  "- คุม: กล้อง (fixed effect), ชั่วโมงของวัน, ประเภทวัน | "
                  "SE แบบ cluster ที่ระดับกล้อง",
                  "- ค่าบวก = ยิ่งไกลสถานี ฝนยิ่งทำให้รถเพิ่มมากขึ้น (ตรงกับสมมติฐาน)"]
    else:
        lines.append("- ยังไม่ได้รัน")
    lines += ["", "## 4. ผู้โดยสาร", "",
              "ตัดออกจากผลหลักตามที่ประกาศไว้ก่อนเห็นผล: "
              + ", ".join(res.get("ridership_excluded", [])) +
              " (สถานีสองสายนี้ไม่อยู่ในชุด subway/light_rail ที่ใช้วัดระยะกล้อง)",
              _ridership_note(res), ""]
    if res.get("ridership_rows"):
        lines += ["| สาย | ประเภทวัน | วันฝน | วันแห้ง | อัตราส่วน ฝน/แห้ง | p |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for r in res["ridership_rows"]:
            lines.append(f"| {r['line']} | {r['daytype']} | {r['n_rain']} | {r['n_dry']} | "
                         f"{f(r['ratio'], 3)} | {f(r['p_value'], 4)} |")
    else:
        lines.append("- ยังไม่มีข้อมูลผู้โดยสาร")
    lines += ["", "## 5. Sensitivity", ""]
    if res.get("sens_summary"):
        s = res["sens_summary"]
        lines += [f"- จำนวนแถวทั้งหมด: {s['n_rows']}",
                  f"- Δ เป็นบวกทุกแถวหรือไม่: **{'ใช่' if s['all_positive'] else 'ไม่'}** "
                  f"(บวก {s['n_positive']} / ลบ {s['n_negative']} แถว)",
                  f"- Δ ต่ำสุด {f(s['delta_min'])} % ถึงสูงสุด {f(s['delta_max'])} %",
                  f"- แถวที่ CI ไม่คร่อม 0: {s['n_ci_excludes_zero']} / {s['n_rows']}",
                  f"- แถวหลักตรงกับผลหลัก: **{'ตรง' if s['key_row_matches_main'] else 'ไม่ตรง — มีบั๊ก'}**"]
    else:
        lines.append("- ยังไม่ได้รัน")
    lines += ["", "## 6. Station insight", ""]
    if res.get("station_top"):
        lines += ["| สถานี | กล้องใกล้ | mean % ใกล้ | mean % ไกล | gap |",
                  "| --- | --- | --- | --- | --- |"]
        for r in res["station_top"]:
            lines.append(f"| {r['station']} | {r['n_near_cams']} | {f(r['mean_pct_near'])} | "
                         f"{f(r['mean_pct_far'])} | {f(r['gap'])} |")
    else:
        lines.append("- ยังไม่มีผล")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  เขียน {path}")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--quick", action="store_true", help="bootstrap 1000 + sensitivity ย่อ")
    args = ap.parse_args()

    cfg = load_config(args.config)
    boot_n = 1000 if args.quick else cfg["bootstrap_n"]
    P = Path("data/processed")
    P.mkdir(parents=True, exist_ok=True)

    ch_file = P / "camera_hour.parquet"
    meta_file = P / "cam_meta.csv"
    if not ch_file.exists() or not meta_file.exists():
        sys.exit(f"ไม่พบ {ch_file} หรือ {meta_file}\n"
                 f"ถ้า A ยังไม่ส่งข้อมูล ให้สร้างข้อมูลจำลองก่อน:\n"
                 f"  python -m src.analysis.make_fake_inputs")

    print("== โหลดข้อมูล ==")
    cam_hour_raw = pd.read_parquet(ch_file)
    cam_hour_raw["camera_id"] = cam_hour_raw["camera_id"].astype(str)
    cam_meta = pd.read_csv(meta_file, dtype={"camera_id": str})
    n_meta_all = len(cam_meta)
    cam_meta = cam_meta[cam_meta["road_type"].isin(ROAD_KEEP)]
    cam_hour_raw = cam_hour_raw[cam_hour_raw["camera_id"].isin(cam_meta["camera_id"])]
    print(f"  กล้องใน cam_meta {n_meta_all} ตัว, ใช้ได้ {len(cam_meta)} ตัว "
          f"(ตัด road_type = ไม่ทราบ ออก {n_meta_all - len(cam_meta)} ตัว)")
    print(f"  camera_hour {len(cam_hour_raw):,} แถว")

    # ผลหลัก — ใช้ apply_thresholds ตัวเดียวกับ sensitivity
    print("== ผลหลัก ==")
    cam_hour = apply_thresholds(cam_hour_raw, cfg["rain_mm_per_h"], cfg["saturation_pct"])
    pct = pct_table(cam_hour, cfg["min_rain_matches"])
    cam = pct.merge(cam_meta, on="camera_id")
    cam["near"] = (cam["dist_m"] <= cfg["near_cut_m"]).astype(int)
    cam.to_parquet(P / "camera_summary.parquet", index=False)
    print(f"  เขียน camera_summary.parquet ({len(cam)} กล้อง, "
          f"วิเคราะห์ได้ {int(cam['pct'].notna().sum())} ตัว)")
    lvl_counts = cam["match_level"].value_counts().to_dict()
    print("  ขั้นการจับคู่ที่ใช้: " + ", ".join(
        f"{LEVEL_NAME[int(k)]} = {v} กล้อง" for k, v in sorted(lvl_counts.items())))
    main_res = summarize(cam, cfg["near_cut_m"], boot_n, cfg["seed"])
    print(f"  Δ = {main_res['delta']:.2f} % "
          f"(CI {main_res['ci_lo']:.2f} ถึง {main_res['ci_hi']:.2f}), "
          f"p = {main_res['p_value']:.4f}, ใกล้ {main_res['n_near']} / ไกล {main_res['n_far']}")

    # กฎการรายงาน: ห้ามรายงาน Δ เดี่ยวๆ และห้ามเขียนว่า "ไม่มีผล" เมื่อ CI คร่อม 0
    if np.isnan(main_res["delta"]):
        verdict = "คำนวณไม่ได้ (ข้อมูลไม่พอ)"
    elif main_res["ci_lo"] > 0:
        verdict = "พบหลักฐานสอดคล้องกับสมมติฐาน (ถนนไกลสถานีรถเพิ่มมากกว่า)"
    elif main_res["ci_hi"] < 0:
        verdict = "ผลกลับทิศจากสมมติฐาน — ต้องรายงานตรงๆ และหา confounder"
    else:
        verdict = "ยังไม่พบหลักฐานที่ชัดเจน (CI คร่อม 0)"
    print(f"  ข้อสรุป: {verdict}")

    print("== Regression ==")
    reg = run_regression(cam_hour)
    print("== ผู้โดยสาร ==")
    rider = run_ridership(P, cfg.get("ridership_exclude", RIDERSHIP_EXCLUDE))
    print("== Sensitivity ==")
    sens = run_sensitivity(cam_hour_raw, cam_meta, cfg, P, boot_n, args.quick)
    key = sens[(sens["rain_mm"] == cfg["rain_mm_per_h"]) &
               (sens["sat_pct"] == cfg["saturation_pct"]) &
               (sens["road"] == "ทั้งหมด") & (sens["cut_m"] == cfg["near_cut_m"])]
    key_ok = bool(len(key) and np.isclose(key["delta"].iloc[0], main_res["delta"], equal_nan=True))
    print(f"  แถวหลักตรงกับผลหลัก: {key_ok}")
    if not key_ok:
        print("  !! ไม่ตรง = มีบั๊ก ให้แก้ก่อนทำอย่างอื่น (ดูข้อ 'ถ้าเจอปัญหา' ในไฟล์ 05)")
    print("== Station insight ==")
    st = run_station_insight(cam, cfg, P, Path("data/external"))

    valid_pct = cam["pct"].dropna()
    res = {
        "generated_at": pd.Timestamp.now(tz="Asia/Bangkok").strftime("%Y-%m-%d %H:%M"),
        "constants": {k: cfg[k] for k in
                      ["rain_mm_per_h", "near_cut_m", "saturation_pct", "min_rain_matches",
                       "bootstrap_n", "seed", "rain_day_min_hours", "sens_cuts_m",
                       "sens_rain_mm", "sens_sat_pct"]},
        "n_cameras_total": int(len(cam)),
        "n_cameras_valid": int(cam["pct"].notna().sum()),
        "match_levels": {LEVEL_NAME[int(k)]: int(v)
                         for k, v in sorted(cam["match_level"].value_counts().items())},
        "n_hours": int(len(cam_hour)),
        "n_rain_hours": int(cam_hour["is_rain"].sum()),
        "n_dry_hours": int(cam_hour["is_dry"].sum()),
        "pct_median": float(valid_pct.median()) if len(valid_pct) else np.nan,
        "pct_q25": float(valid_pct.quantile(.25)) if len(valid_pct) else np.nan,
        "pct_q75": float(valid_pct.quantile(.75)) if len(valid_pct) else np.nan,
        "main": main_res,
        "verdict": verdict,
        "regression": reg,
        "ridership_rows": (rider[rider["in_scope"]].to_dict("records")
                           if rider is not None else None),
        "ridership_excluded": cfg.get("ridership_exclude", RIDERSHIP_EXCLUDE),
        "sens_summary": {
            "n_rows": int(len(sens)),
            "n_positive": int((sens["delta"] > 0).sum()),
            "n_negative": int((sens["delta"] < 0).sum()),
            "all_positive": bool((sens["delta"].dropna() > 0).all()),
            "delta_min": float(sens["delta"].min()), "delta_max": float(sens["delta"].max()),
            "n_ci_excludes_zero": int(((sens["ci_lo"] > 0) | (sens["ci_hi"] < 0)).sum()),
            "key_row_matches_main": key_ok,
        },
        "station_top": st.head(5).to_dict("records") if st is not None and not st.empty else None,
    }
    (P / "results_numbers.json").write_text(
        json.dumps(_nan_to_none(res), ensure_ascii=False, indent=2,
                   default=str, allow_nan=False), encoding="utf-8")
    print(f"  เขียน {P / 'results_numbers.json'}")
    Path("docs").mkdir(exist_ok=True)
    write_results_auto(res, Path("docs/results_auto.md"))
    print("\nเสร็จ — เอาตัวเลขจาก docs/results_auto.md ไปกรอกใน docs/results.md")


if __name__ == "__main__":
    main()
