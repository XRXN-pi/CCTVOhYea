"""สร้างรูปสำหรับสไลด์ 9 (box plot ผลหลัก) และ 11 (forest plot sensitivity)

รัน:  python -m src.analysis.make_figures
เอาต์พุต: docs/screenshots/fig_main_box.png, fig_sensitivity.png, fig_dist_scatter.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ฟอนต์ไทย: ถ้าไม่ตั้ง ตัวหนังสือไทยจะกลายเป็นสี่เหลี่ยมทั้งหมด
# Tahoma / Leelawadee UI มีมาให้ในทุกเครื่อง Windows, Sarabun ถ้าติดตั้งเพิ่ม
from matplotlib import font_manager
_installed = {fo.name for fo in font_manager.fontManager.ttflist}
for _f in ("Sarabun", "Leelawadee UI", "Tahoma", "Microsoft Sans Serif"):
    if _f in _installed:
        # ใส่ DejaVu Sans ต่อท้ายเป็นตัวสำรอง เพราะฟอนต์ไทยหลายตัวไม่มีอักษรกรีก (Δ)
        plt.rcParams["font.family"] = [_f, "DejaVu Sans"]
        print(f"  ใช้ฟอนต์: {_f}")
        break
else:
    print("  !! ไม่พบฟอนต์ไทย ตัวหนังสือไทยในรูปจะเป็นสี่เหลี่ยม")
plt.rcParams.update({"figure.dpi": 150, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.spines.top": False, "axes.spines.right": False})

P = Path("data/processed")
OUT = Path("docs/screenshots")

def fig_box():
    cam = pd.read_parquet(P / "camera_summary.parquet").dropna(subset=["pct"])
    near = cam.loc[cam["dist_m"] <= cut, "pct"]
    far = cam.loc[cam["dist_m"] > cut, "pct"]
    fig, ax = plt.subplots(figsize=(6.5, 4.4))
    bp = ax.boxplot([near, far], widths=.5, patch_artist=True,
                    medianprops=dict(color="black", lw=2), showfliers=False)
    # set_xticklabels แทน labels=/tick_labels= เพราะชื่อ argument เปลี่ยนตามเวอร์ชัน matplotlib
    ax.set_xticks([1, 2])
    ax.set_xticklabels([f"ใกล้สถานี" + chr(10) + f"(≤ {cut} ม., n = {len(near)})",
                        f"ไกลสถานี" + chr(10) + f"(> {cut} ม., n = {len(far)})"])
    for patch, c in zip(bp["boxes"], ["#8ecae6", "#f4a261"]):
        patch.set_facecolor(c); patch.set_alpha(.85)
    rng = np.random.default_rng(0)
    for i, vals in enumerate([near, far], start=1):       # จุดรายกล้อง เห็นการกระจายจริง
        ax.scatter(rng.normal(i, .035, len(vals)), vals, s=14,
                   color="#333", alpha=.45, zorder=3)
    ax.axhline(0, color="#888", lw=1, ls="--")
    ax.set_ylabel("% รถเพิ่มขึ้นตอนฝนตก (เทียบชั่วโมงเดียวกันตอนแห้ง)")
    ax.set_title(f"Δ = {m['delta']:.1f} %   (CI 95%: {m['ci_lo']:.1f} ถึง {m['ci_hi']:.1f})",
                 fontsize=13, pad=12)
    fig.tight_layout(); fig.savefig(OUT / "fig_main_box.png"); plt.close(fig)
    print("  fig_main_box.png")


def fig_sens():
    s = pd.read_csv(P / "sensitivity.csv")
    s = s.sort_values(["road", "rain_mm", "sat_pct", "cut_m"]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.2, max(4.5, .22 * len(s))))
    y = range(len(s))
    key = ((s["rain_mm"] == res["constants"]["rain_mm_per_h"]) &
           (s["sat_pct"] == res["constants"]["saturation_pct"]) &
           (s["road"] == "ทั้งหมด") & (s["cut_m"] == cut))
    colors = ["#e63946" if k else "#264653" for k in key]
    for i, (_, r) in enumerate(s.iterrows()):
        ax.plot([r["ci_lo"], r["ci_hi"]], [i, i], color=colors[i], lw=1.6, alpha=.8)
    ax.scatter(s["delta"], y, color=colors, s=22, zorder=3)
    ax.axvline(0, color="#c00", lw=1.2, ls="--")
    ax.set_yticks(list(y))
    ax.set_yticklabels([f"{r.rain_mm} มม. · P{r.sat_pct} · {r.road} · {r.cut_m} ม."
                        for r in s.itertuples()], fontsize=7)
    ax.set_xlabel("Δ = mean(% ไกล) − mean(% ใกล้)  [%]")
    n_pos = int((s["delta"] > 0).sum())
    ax.set_title(f"Sensitivity {len(s)} แบบ · Δ > 0 ใน {n_pos}/{len(s)} แถว\n"
                 "(จุดแดง = ค่าหลักที่ประกาศไว้ก่อนดูผล)", fontsize=11)
    fig.tight_layout(); fig.savefig(OUT / "fig_sensitivity.png"); plt.close(fig)
    print("  fig_sensitivity.png")


def fig_scatter():
    cam = pd.read_parquet(P / "camera_summary.parquet").dropna(subset=["pct"])
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for rt, c in [("ถนนหลัก", "#264653"), ("ถนนรอง", "#e76f51")]:
        d = cam[cam["road_type"] == rt]
        ax.scatter(d["dist_m"], d["pct"], s=26, alpha=.75, color=c, label=rt)
    ax.axvline(cut, color="#888", ls="--", lw=1)
    ax.axhline(0, color="#888", ls=":", lw=1)
    ax.annotate(f"เส้นแบ่งใกล้/ไกล {cut} ม.", (cut, ax.get_ylim()[1]),
                xytext=(6, -12), textcoords="offset points", fontsize=8, color="#555")
    ax.set_xlabel("ระยะจากกล้องถึงสถานีที่ใกล้ที่สุด (เมตร)")
    ax.set_ylabel("% รถเพิ่มขึ้นตอนฝนตก")
    ax.set_title("กล้องแต่ละตัว: ยิ่งไกลสถานี ฝนยิ่งทำให้รถเพิ่มมากขึ้นหรือไม่", fontsize=11)
    ax.legend(title="ประเภทถนน", frameon=False)
    fig.tight_layout(); fig.savefig(OUT / "fig_dist_scatter.png"); plt.close(fig)
    print("  fig_dist_scatter.png")

def main():
    global res, cut, m
    res = json.loads((P / "results_numbers.json").read_text(encoding="utf-8"))
    cut = res["constants"]["near_cut_m"]
    m = res["main"]

    OUT.mkdir(parents=True, exist_ok=True)
    print("สร้างรูปใน docs/screenshots/")
    fig_box(); fig_sens(); fig_scatter()
    print("เสร็จ — ถ้าตัวหนังสือไทยเป็นสี่เหลี่ยม ให้ติดตั้งฟอนต์ Sarabun แล้วรันซ้ำ")

if __name__ == "__main__":
    main()
