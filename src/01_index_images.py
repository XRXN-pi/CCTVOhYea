"""Step 1: สร้าง images_index.csv จากรูปทั้งหมดในโฟลเดอร์กล้อง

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
TS_PAT = re.compile(r"(\d{2})-(\d{2})-(\d{4})\s+\w{3}\s+(\d{2}):(\d{2}):(\d{2})")


def parse_ts(text: str):
    """อ่านเวลาจากชื่อไฟล์ เช่น 25-08-2026 Tue 09:36:18 ถ้าไม่พบคืน NaT"""
    m = TS_PAT.search(text)
    if not m:
        return pd.NaT
    d, mo, y, H, M, S = map(int, m.groups())
    return pd.Timestamp(year=y, month=mo, day=d, hour=H, minute=M, second=S,
                        tz="Asia/Bangkok")


def read_gray(path: Path):
    """อ่านรูปด้วย np.fromfile รองรับ path ภาษาไทยบน Windows"""
    data = np.fromfile(str(path), dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)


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

# terminal log ตอน clean file 
def read_and_stats(p: Path):
    """อ่านไฟล์ครั้งเดียว คำนวณ md5 และค่าความสว่างจากข้อมูลชุดเดียวกัน"""
    data = p.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    img = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_4)
    brightness = float(img.mean()) if img is not None else np.nan
    return md5, brightness


def build_index(root: Path):
    files, skipped = list_images(root)
    rows = []
    for i, p in enumerate(files, 1):
        md5, brightness = read_and_stats(p)
        rows.append({
            "path": p.as_posix(),
            "camera_id": p.relative_to(root).parts[0],
            "ts": parse_ts(p.name),
            "brightness": brightness,
            "md5": md5,
        })
        if i % 5000 == 0:
            print(f"{i}/{len(files)}", flush=True)
    return pd.DataFrame(rows), skipped


def clean(df: pd.DataFrame):
    stats = {"raw": len(df)}
    df = df[df["ts"].notna()]
    stats["dropped_no_ts"] = stats["raw"] - len(df)
    n = len(df)
    df = df.drop_duplicates("md5")
    stats["dropped_dup"] = n - len(df)
    n = len(df)
    df = df[df["brightness"].notna()]
    stats["dropped_corrupt"] = n - len(df)
    stats["kept"] = len(df)
    return df, stats


def main():
    root = Path(CFG["images_root"])
    df, skipped = build_index(root)
    df, stats = clean(df)
    df["ts"] = pd.to_datetime(df["ts"]).dt.strftime("%Y-%m-%dT%H:%M:%S%z")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print({"skipped_by_ext": skipped, **stats})   # เก็บตัวเลขนี้ไปใส่ data_quality.md


if __name__ == "__main__":
    main()