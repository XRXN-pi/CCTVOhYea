"""ขั้นที่ 2 — ทดสอบโค้ดวิเคราะห์ด้วยข้อมูลจำลองที่ "รู้คำตอบอยู่แล้ว"

ทำไมต้องทำ: ถ้า camera_pct เขียนผิด ผลที่ได้จะยังดูสมเหตุสมผล จับไม่ได้ด้วยตาเปล่า
วิธีตรวจ: สร้างข้อมูลที่ใส่ผลไว้แล้ว (กล้องไกลสถานี = ฝนตกแล้วรถเพิ่มมากกว่า)
          แล้วดูว่าโค้ดคืนผลนั้นได้หรือไม่

เกณฑ์ผ่าน
  1. corr(dist_m, pct) > 0.8
  2. Δ ของ summarize() > 0 และ CI ไม่คร่อม 0
  3. placebo: ข้อมูลที่ไม่มีผลจริง ต้องได้ CI ที่คร่อม 0 (ไม่ใช่ว่าโค้ดเจอผลตลอด)

รัน:  python src/05_analysis/test_synthetic.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

# โฟลเดอร์ 05_analysis ขึ้นต้นด้วยตัวเลข import เป็นแพ็กเกจไม่ได้
# จึงใส่โฟลเดอร์นี้เข้า sys.path แล้ว import จากไฟล์ตรงๆ
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis import apply_thresholds, pct_table, summarize  # noqa: E402

# Windows console เป็น cp1252 ทำให้ print ภาษาไทยพัง ต้องบังคับ UTF-8 ก่อน
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

SEED = 0
MIN_MATCH = 3
BOOT_N = 2000


def make_syn(effect_per_km: float, n_cam: int = 20, days: int = 30, seed: int = SEED):
    """effect_per_km = รถเพิ่มกี่คันต่อระยะ 1 กม. เมื่อฝนตก (0 = ไม่มีผล = placebo)"""
    rng = np.random.default_rng(seed)
    hours = pd.date_range("2026-08-01", periods=24 * days, freq="h", tz="Asia/Bangkok")
    # ฝนเป็นระดับ "เมือง" เหมือนข้อมูลจริง คือทุกกล้องเจอฝนชั่วโมงเดียวกัน
    precip = np.where(rng.random(len(hours)) < 0.08, rng.uniform(0.2, 6.0, len(hours)), 0.0)
    rows = []
    for cid in range(n_cam):
        dist = rng.uniform(100, 1500)
        for h, pr in zip(hours, precip):
            rain = int(pr >= 0.1)
            base = 30 + (10 if 7 <= h.hour <= 9 else 0)
            cars = max(0.0, rng.normal(base + rain * (dist / 1000) * effect_per_km, 5))
            rows.append({"camera_id": f"C{cid:02d}", "hour": h, "cars": cars,
                         "precip_mm": pr, "hod": h.hour,
                         "daytype": "weekend" if h.dayofweek >= 5 else "weekday",
                         "dist_m": dist, "dist_km": dist / 1000})
    return pd.DataFrame(rows)


def evaluate(syn: pd.DataFrame, label: str):
    h = apply_thresholds(syn, rain_mm=0.1, sat_pct=90)
    pct = pct_table(h, MIN_MATCH)
    cam = pct.merge(syn.groupby("camera_id", as_index=False)["dist_m"].first(), on="camera_id")
    corr = cam["dist_m"].corr(cam["pct"])
    s = summarize(cam, cut=500, boot_n=BOOT_N, seed=42)
    print(f"\n--- {label} ---")
    print(cam.sort_values("dist_m").to_string(index=False,
          formatters={"dist_m": "{:.0f}".format, "pct": "{:.2f}".format}))
    print(f"correlation(dist_m, pct) = {corr:.3f}")
    print(f"Δ = {s['delta']:.2f} % (CI {s['ci_lo']:.2f} ถึง {s['ci_hi']:.2f}), "
          f"p = {s['p_value']:.4f}, ใกล้ {s['n_near']} / ไกล {s['n_far']}")
    return corr, s


def main() -> int:
    ok = True

    corr, s = evaluate(make_syn(effect_per_km=15.0), "มีผลจริง (effect = 15 คัน/กม.)")
    if not (corr > 0.8):
        print("ไม่ผ่าน: correlation ต้อง > 0.8"); ok = False
    if not (s["delta"] > 0 and s["ci_lo"] > 0):
        print("ไม่ผ่าน: Δ ต้องเป็นบวกและ CI ต้องไม่คร่อม 0"); ok = False

    _, sp = evaluate(make_syn(effect_per_km=0.0, seed=7), "placebo (ไม่มีผลจริง)")
    if sp["ci_lo"] > 0 or sp["ci_hi"] < 0:
        print("ไม่ผ่าน: placebo ไม่ควรเจอผล — โค้ดอาจสร้างผลขึ้นมาเอง"); ok = False

    print("\n==== " + ("ผ่านทุกเกณฑ์ — เอาไปใช้กับข้อมูลจริงได้" if ok
                       else "ไม่ผ่าน — ต้องหาบั๊กก่อนใช้กับข้อมูลจริง") + " ====")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
