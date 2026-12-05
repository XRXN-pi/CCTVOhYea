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
    """อ่านไฟล์ครั้งเดียว คืน md5 ของไฟล์, md5 ของพิกเซล, ความสว่าง, std ของพิกเซล และขนาดไฟล์"""
    data = p.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    buf = np.frombuffer(data, dtype=np.uint8)
    full = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    px_md5 = "" if full is None else hashlib.md5(str(full.shape).encode() + full.tobytes()).hexdigest()
    img = cv2.imdecode(buf, cv2.IMREAD_REDUCED_GRAYSCALE_4)
    brightness = float(img.mean()) if img is not None else np.nan
    pixel_std = float(img.std()) if img is not None else np.nan
    return md5, px_md5, brightness, pixel_std, len(data)


def build_index(root: Path):
    files, skipped = list_images(root)
    rows = []
    for i, p in enumerate(files, 1):
        md5, px_md5, brightness, pixel_std, size = file_stats(p)
        cam = p.relative_to(root).parts[0]
        rows.append({
            "path": p.as_posix(),
            "camera_id": cam,
            "ts": parse_ts(p.stem),
            "brightness": brightness,
            "pixel_std": pixel_std,
            "size": size,
            "md5": md5,
            "px_md5": px_md5,
            "name_prefix_ok": p.name.split("_", 1)[0] == cam,
        })
        if i % 5000 == 0:
            print(f"{i}/{len(files)}", flush=True)
    return pd.DataFrame(rows), skipped


def clean(df: pd.DataFrame):
    stats = {"raw": len(df)}
    n = len(df)
    df = df[df["brightness"].notna()]
    stats["dropped_corrupt"] = n - len(df)
    n = len(df)
    blank = (df["size"] < CFG["blank_max_bytes"]) | (df["pixel_std"] < CFG["blank_max_std"])
    df = df[~blank]
    stats["dropped_blank"] = n - len(df)
    # รูปซ้ำ = พิกเซลเหมือนกันทุกจุด (เช่นกล้องค้าง) เรียงตามเวลาแล้วเก็บอันแรก
    n = len(df)
    df = df.sort_values(["ts", "path"], key=lambda c: c.replace("", None), na_position="last")
    df = df.drop_duplicates("px_md5")
    stats["dropped_dup"] = n - len(df)
    n = len(df)
    df = df[df["ts"] != ""]
    stats["dropped_no_ts"] = n - len(df)
    stats["kept"] = len(df)
    return df, stats


def main():
    print("======== index images ========")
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