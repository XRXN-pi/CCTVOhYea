from pathlib import Path
import csv

import pandas as pd
from ultralytics import YOLO

CLASS_NAMES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
OUT = Path("data/interim/detections.csv")
BATCH = 16
IMG_SIZE = 640

def main():
    print("======== detect vehicles ========")
    index = pd.read_csv("data/interim/images_index.csv", dtype={"camera_id": str})
    has_rows = OUT.exists() and OUT.stat().st_size > 0
    done = set(pd.read_csv(OUT, usecols=["path"])["path"]) if has_rows else set()
    todo = [p for p in index["path"] if p not in done]
    print(f"ต้องทำ {len(todo)} รูป (เคยทำแล้ว {len(done)}) | ใช้ imgsz={IMG_SIZE}")

    model = YOLO("yolov8s.pt")
    new_file = not has_rows
    n = 0
    with OUT.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["path", "car", "bus", "truck", "motorcycle"])
        for i in range(0, len(todo), BATCH):
            chunk = todo[i:i + BATCH]
            results = model.predict(source=chunk, classes=list(CLASS_NAMES), conf=0.35, imgsz=IMG_SIZE, verbose=False)
            for path, r in zip(chunk, results):
                cls = r.boxes.cls.int().tolist()
                c = {name: cls.count(k) for k, name in CLASS_NAMES.items()}
                w.writerow([path, c["car"], c["bus"], c["truck"], c["motorcycle"]])
            f.flush()
            n += len(chunk)
            if n % 1600 == 0:
                print(f"{n}/{len(todo)}", flush=True)
    print(f"เสร็จ {n} รูป")

if __name__ == "__main__":
    main()