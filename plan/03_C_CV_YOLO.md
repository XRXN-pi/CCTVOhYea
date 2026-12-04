# 03 — สิรวิชญ์: Computer Vision (นับรถด้วย YOLO)

อ่าน `00_ภาพรวม_ทุกคนอ่านก่อน.md` ก่อน โดยเฉพาะข้อ 2 (ห่วงโซ่ส่งต่อ) และข้อ 3 (ข้อตกลงไฟล์)

## สิ่งที่ต้องส่งมอบ

- `data/interim/detections.csv` ครบทุกรูปที่อยู่ใน `images_index.csv` (ส่งให้ ไอริณ ภายในคืน ศ. 4 ธ.ค.)
- `docs/validation_yolo.md`: ผลตรวจการนับรถด้วยมือ 100 รูป (MAE, bias แยกกลางวัน / มืด / ฝน)
- `Step02_Detect_Vehicles/detect_vehicles.py`
- สไลด์ 6 (YOLO + validation)
- คลิปวิดีโอ 2 นาที (ช่วง 5:00–7:00)

**ไฟล์ที่คุณเป็นเจ้าของ:** `Step02_Detect_Vehicles/detect_vehicles.py`, `docs/validation_yolo.md`, `docs/validation_sample.csv`

## รับจากใคร / ส่งให้ใคร

| ข้อมูล | จาก | ทำอะไร |
| --- | --- | --- |
| `images_index.csv` | ไอริณ (ตั้งแต่ ศ. 27) | รายการรูปที่ต้องนับ |
| `weather_hourly.csv` | สุรสิทธิ์ | ใช้แยกรูปตอนฝนตกตอน validation |
| `detections.csv` | คุณ | ส่งให้ ไอริณ |
| `validation_yolo.md` | คุณ | ส่งให้ ณัชณิชา (ใช้เขียนข้อจำกัด) |

## แผนรายวัน

แผนเร่ง 2 วัน (ภาพรวมทั้งทีมและจุดตรวจอยู่ใน 00 ข้อ 5)

| ช่วง | งานของคุณ |
| --- | --- |
| **ศ. 4 บ่าย–คืน** | รอ zip จาก ไอริณ, ทดสอบ 200 รูปบน Colab, **รัน YOLO เต็ม** ส่ง `detections.csv` |
| **ส. 5 เช้า** | นับมือ ~100 รูป (แบ่งกับ วัตตะนะ, สุรสิทธิ์ คนละส่วน) |
| **ส. 5 บ่าย–คืน** | `validation_yolo.md`, สไลด์ 6 |
| **อา. 6 เช้า–บ่าย** | อัดคลิปส่ง ไอริณ |
| **อา. 6 เย็น** | ช่วยเช็กไฟล์ส่ง |

---

## ขั้นที่ 1: ติดตั้งและ smoke test (พ. 25)

```bash
pip install ultralytics opencv-python
python -c "from ultralytics import YOLO; m = YOLO('yolov8s.pt'); print('โหลดได้แล้ว')"
```

- ครั้งแรกที่รันระบบจะดาวน์โหลดน้ำหนักโมเดลอัตโนมัติ ต้องมีอินเทอร์เน็ต
- ทดสอบนับรถกับรูปจากโฟลเดอร์ตัวอย่าง 1 รูป แล้วดูว่ากรอบที่ขึ้นมาถูกต้องหรือไม่
- ถ้า `torch.cuda.is_available()` เป็น `True` แปลว่าเครื่องมี GPU ใช้งานได้
```bash
python -c "import torch; print(torch.cuda.is_available())"
```

---

## ขั้นที่ 2: benchmark และเลือกที่รัน (ศ. 27)

วัดความเร็วก่อนตัดสินใจ เพราะรูปมีประมาณ 60,800 ใบ (หลังตัดรูปเปล่า) รูปเล็กแค่ประมาณ 352×288 รถที่อยู่ไกลจึงเล็กมาก ลองเทียบ `imgsz=960` กับค่าเริ่มต้น 640 กับ 50 รูปก่อน แล้วเลือกค่าเดียวใช้ตลอดการรันเต็ม (ถ้าใช้ค่าอื่นต้องใส่ `imgsz` ในโค้ด benchmark และ `detect_vehicles.py` ด้วย)

```python
import time

import pandas as pd
from ultralytics import YOLO

index = pd.read_csv("data/interim/images_index.csv")
total = len(index)
paths = index["path"].sample(200, random_state=0).tolist()

model = YOLO("yolov8s.pt")
t0 = time.time()
for i in range(0, len(paths), 16):      # ส่งทีละ 16 รูป
    model.predict(source=paths[i:i + 16], classes=[2, 3, 5, 7], conf=0.35, verbose=False)
rate = len(paths) / (time.time() - t0)
print(f"{rate:.1f} รูป/วินาที → ทั้งหมดประมาณ {total / rate / 3600:.1f} ชั่วโมง")
```

**เกณฑ์ตัดสินใจ**

| ความเร็วที่วัดได้ | ทำอย่างไร |
| --- | --- |
| 15 รูป/วินาทีขึ้นไป | รันบนเครื่องตัวเองได้ (ประมาณ 1 ชั่วโมง) |
| 5–15 รูป/วินาที | ใช้ Colab GPU |
| ต่ำกว่า 5 รูป/วินาที | ใช้ Colab GPU และเปลี่ยนเป็น `yolov8n.pt` |

**ทีมตัดสินใจใช้ Colab GPU** (ไม่ใช้เกณฑ์ตารางด้านบนเลือกเครื่อง ใช้ดูแค่ว่าจะเปลี่ยนโมเดลไหม)

| ขั้น | ที่ไหน | ทำอะไร |
| --- | --- | --- |
| 1 | เครื่อง ไอริณ | รัน `index_images.py` ได้ `images_index.csv` |
| 2 | เครื่อง ไอริณ | zip โฟลเดอร์ `data` ด้วย Python (กันชื่อไฟล์ภาษาไทยเพี้ยน) แล้วอัปขึ้น Drive (~2 GB) |
| 3 | Colab | Runtime → Change runtime type → T4 GPU |
| 4 | Colab | mount Drive, แตก zip ลง `/content/project`, อัปโหลด `detect_vehicles.py` |
| 5 | Colab | ทดสอบ 200 รูปด้วยโค้ด benchmark ด้านบน แล้วรันเต็ม |
| 6 | เครื่องตัวเอง | โหลด `detections.csv` ไปไว้ที่ `data/interim/` |

คำสั่งบนเครื่อง ไอริณ (รันที่รากโปรเจกต์):
```powershell
python -c "import shutil; shutil.make_archive('cctv', 'zip', '.', 'data')"
```

เซลล์แรกใน Colab:
```python
from google.colab import drive
drive.mount('/content/drive')

!pip install -q ultralytics
!mkdir -p /content/project
!python -m zipfile -e /content/drive/MyDrive/cctv.zip /content/project
%cd /content/project
```

- อัปโหลด `detect_vehicles.py` ไว้ที่ `/content/project` แล้วรัน `!python detect_vehicles.py`
- ก่อนรันบน Colab ให้เปลี่ยน `OUT` เป็น `Path("/content/drive/MyDrive/detections.csv")` ถ้า Colab หลุดจะได้รันต่อได้ (ห้าม commit ค่านี้)
- อย่าอ่านรูปตรงจาก Drive ระหว่างรัน เพราะช้ามาก
- โควตา GPU ฟรีไม่แน่นอน ถ้าไม่ได้ GPU ให้ลองบัญชีของสมาชิกคนอื่น

---

## ขั้นที่ 3: รันจริงและเขียน detections (ส. 28 – อา. 29)

สร้าง `Step02_Detect_Vehicles/detect_vehicles.py` ผลลัพธ์เขียนลง CSV ทีละ batch และข้ามรูปที่ทำไปแล้ว ถ้าหลุดกลางทางให้รันซ้ำได้เลย

```python
from pathlib import Path
import csv

import pandas as pd
from ultralytics import YOLO

CLASS_NAMES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
OUT = Path("data/interim/detections.csv")
BATCH = 16

index = pd.read_csv("data/interim/images_index.csv", dtype={"camera_id": str})
has_rows = OUT.exists() and OUT.stat().st_size > 0
done = set(pd.read_csv(OUT, usecols=["path"])["path"]) if has_rows else set()
todo = [p for p in index["path"] if p not in done]
print(f"ต้องทำ {len(todo)} รูป (เคยทำแล้ว {len(done)})")

model = YOLO("yolov8s.pt")
new_file = not has_rows
n = 0
with OUT.open("a", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    if new_file:
        w.writerow(["path", "car", "bus", "truck", "motorcycle"])
    # ส่ง list ทีละ BATCH รูป ถ้าส่งทั้งหมดครั้งเดียว ultralytics จะโหลดเข้าหน่วยความจำพร้อมกัน
    for i in range(0, len(todo), BATCH):
        chunk = todo[i:i + BATCH]
        results = model.predict(source=chunk, classes=list(CLASS_NAMES), conf=0.35, verbose=False)
        for path, r in zip(chunk, results):
            cls = r.boxes.cls.int().tolist()
            c = {name: cls.count(k) for k, name in CLASS_NAMES.items()}
            w.writerow([path, c["car"], c["bus"], c["truck"], c["motorcycle"]])
        f.flush()
        n += len(chunk)
        if n % 1600 == 0:
            print(f"{n}/{len(todo)}", flush=True)
print(f"เสร็จ {n} รูป")
```

**หลักการที่ต้องรักษา:**
- นับ **car + bus + truck** เป็นรถยนต์ และเก็บ `motorcycle` ไว้เพื่อตรวจสอบเท่านั้น ห้ามใช้ `motorcycle` ในตัวเลขหลัก
- ใช้ `conf=0.35` ตั้งแต่ต้น ห้ามเปลี่ยนระหว่างรันเพราะจะทำให้ข้อมูลไม่สม่ำเสมอ ถ้าอยากเปลี่ยนค่าต้องรันใหม่ทั้งหมด
- `path` ต้องเป็นรูปแบบ `as_posix()` เสมอ เพื่อให้ตรงกับ `images_index.csv`

**Checkpoint (คืน ศ. 4):** จำนวนแถวใน `detections.csv` เท่ากับจำนวนแถวใน `images_index.csv` และไม่มี path ซ้ำ
```bash
python -c "import pandas as pd; d=pd.read_csv('data/interim/detections.csv'); i=pd.read_csv('data/interim/images_index.csv'); print(len(d), len(i), d.path.duplicated().sum())"
```

---

## ขั้นที่ 4: validation ด้วยการนับมือ 100 รูป (อา. 29 – จ. 30)

**4.1 สุ่มตัวอย่าง** แบ่งเป็นกลุ่มตามสภาพ ลำดับความสำคัญคือ ฝน > มืด > กลางวัน และสุ่มประมาณ 34 รูปต่อกลุ่ม (รวม ~102 รูป อย่าใช้ `head(100)` เพราะจะตัดกลุ่มท้ายไม่เท่ากัน)

```python
import numpy as np
import pandas as pd

idx = pd.read_csv("data/interim/images_index.csv", dtype={"camera_id": str})
det = pd.read_csv("data/interim/detections.csv")
w = pd.read_csv("data/external/weather_hourly.csv")

df = det.merge(idx[["path", "ts", "brightness"]], on="path")
df["hour"] = pd.to_datetime(df["ts"], utc=True).dt.tz_convert("Asia/Bangkok").dt.floor("h")
w["hour"] = pd.to_datetime(w["hour"], utc=True).dt.tz_convert("Asia/Bangkok")
df = df.merge(w, on="hour", how="left")
df["cond"] = np.select([df["precip_mm"] >= 0.1, df["brightness"] < 40],
                       ["ฝน", "มืด"], default="กลางวัน")

sample = (df.groupby("cond", group_keys=False)
            .apply(lambda g: g.sample(min(len(g), 34), random_state=42)))
sample["manual_total"] = ""                 # จะกรอกด้วยมือ
sample.to_csv("docs/validation_sample.csv", index=False)
print(sample["cond"].value_counts())
```

**4.2 นับด้วยมือ** เปิดแต่ละรูปจาก `path` แล้วนับจำนวน **รถยนต์ = car + bus + truck** กรอกลงคอลัมน์ `manual_total` ใน `docs/validation_sample.csv`
- ใช้ตัวนับเดียวกันทั้ง 100 รูป เพื่อไม่ให้มาตรฐานเปลี่ยนระหว่างทาง
- ถ้ารถอยู่ไกลมากและเห็นไม่ชัด ให้นับเท่าที่เห็นชัดจริง และบันทึกไว้ในหมายเหตุ

**4.3 คำนวณ MAE และ bias**

```python
import pandas as pd

s = pd.read_csv("docs/validation_sample.csv")
s["yolo_total"] = s["car"] + s["bus"] + s["truck"]
s["manual_total"] = pd.to_numeric(s["manual_total"])
s["err"] = s["yolo_total"] - s["manual_total"]        # + = YOLO นับเกิน, - = นับขาด

by_cond = s.groupby("cond").agg(n=("err", "size"),
                                MAE=("err", lambda e: e.abs().mean()),
                                bias=("err", "mean"))
overall_mae = s["err"].abs().mean()
print(by_cond.round(2))
print("MAE รวม:", round(overall_mae, 2))
```

---

## ขั้นที่ 5: เขียน `validation_yolo.md` (จ. 30)

ใช้โครงนี้ และกรอกตัวเลขจริงจากขั้นที่ 4

```markdown
# ผลตรวจความแม่นของการนับรถด้วย YOLO

- โมเดล: yolov8s, conf = 0.35, นับ car + bus + truck
- จำนวนรูปที่ตรวจด้วยมือ: 100 รูป (ฝน __ / มืด __ / กลางวัน __)
- MAE รวม: __ คัน/รูป

| สภาพ | n | MAE (คัน) | bias (+ = นับเกิน) |
| --- | --- | --- | --- |
| กลางวัน | | | |
| มืด | | | |
| ฝน | | | |

## ข้อจำกัด
- วัดความคลาดเคลื่อนของ "จำนวนรถ" ไม่ได้วัด precision/recall ของกรอบแต่ละกรอบ
- ตัวอย่าง 100 รูปน้อยเกินกว่าจะสรุปเป็นค่าที่แม่นยำเด่นชัด
- ถ้าความคลาดเคลื่อนตอนฝนสูงกว่าชัดเจน ให้เขียนเป็นข้อจำกัดของผลวิเคราะห์ตอนฝนด้วย
```

**ข้อควรระวัง:** ถ้า bias ติดลบมาก (YOLO นับขาด) หรือบวกมาก (นับเกิน) ให้บันทึกไว้ตรงๆ อย่าปรับตัวเลขให้ดูดี

---

## ขั้นที่ 6: สไลด์ 6 และคลิป 2 นาที (พ. 2 – ศ. 4)

**สไลด์ 6 ประกอบด้วย 3 ส่วน:** (1) รูปตัวอย่างที่ YOLO วาดกรอบรถ 1 รูป (2) ตารางผล validation (3) ข้อจำกัด 2 ข้อ

**สคริปต์คลิป 2 นาที (ช่วง 5:00–7:00)**
1. (0:00–0:20) เราใช้ YOLOv8 นับรถ 3 ประเภท และตัดมอเตอร์ไซค์ออกจากตัวเลขหลัก
2. (0:20–1:10) โชว์ตัวอย่างการทำงานบนรูปจริง 1 รูป
3. (1:10–1:50) ตรวจด้วยมือ 100 รูป ได้ MAE __ คัน และผลแยกสภาพ
4. (1:50–2:00) ข้อจำกัดคือตอนฝนและกลางคืนคลาดเคลื่อนมากกว่า จึงนำไปคิดในผลวิเคราะห์ด้วย

อัดด้วยโปรแกรมอัดหน้าจอหรือมือถือ ความละเอียดอย่างน้อย 1080p เสียงชัด

---

## ถ้าเจอปัญหา

| อาการ | แก้ |
| --- | --- |
| `CUDA out of memory` หรือโปรเซสดับโดยไม่มี error | ลด `BATCH` เป็น 8 หรือ 4 |
| รันช้ามาก | ตรวจ `torch.cuda.is_available()` ถ้าเป็น `False` ให้ใช้ Colab |
| `FileNotFoundError` ตอนอ่านรูป | ต้องรันจากรากโปรเจกต์ และโฟลเดอร์รูปต้องอยู่ที่ `data/raw/100_cameras/cctv_images/` |
| `detections.csv` มี path ซ้ำ | ตอน resume อาจซ้ำ ให้ `drop_duplicates("path")` ก่อนส่ง ไอริณ |
| ผลนับ 0 คันเยอะผิดปกติ | ลอง `conf=0.25` กับ 50 รูปทดสอบ แต่ถ้าเปลี่ยนค่า ต้องรันใหม่ทั้งหมด |
| ดาวน์โหลด `yolov8s.pt` ไม่ได้ | ดาวน์โหลดไฟล์เองจาก Ultralytics แล้ววางไว้ที่รากโปรเจกต์ |
| Colab ตัดการเชื่อมต่อกลางคัน | รันต่อได้เพราะโค้ดข้ามรูปที่ทำแล้ว แต่ต้องดาวน์โหลด `detections.csv` มาเก็บไว้ทุกครั้งที่เสร็จ batch |

---

## Checklist ก่อนส่งงาน

- [ ] `detections.csv` จำนวนแถวตรงกับ `images_index.csv` และไม่มี path ซ้ำ
- [ ] path ทั้งหมดเป็นรูปแบบ `data/raw/100_cameras/cctv_images/...` ด้วย `/`
- [ ] `validation_yolo.md` มี MAE และ bias ครบทั้ง 3 สภาพ
- [ ] สไลด์ 6 พร้อม และคลิป 2 นาทีส่งให้ ไอริณ แล้ว
