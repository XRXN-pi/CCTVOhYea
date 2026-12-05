# CCTVOhYea
## Data Info

- ภาพ CCTV กรุงเทพฯ 100 กล้อง ใช้เฉพาะไฟล์ `.jpg` 61,319 รูป (ลบ `.png` ออกก่อนเข้า pipeline)
- ตัดรูปเปล่า 504 รูป และรูปซ้ำ 585 รูป เหลือใช้ 60,230 รูป ดูรายละเอียดใน [docs/data_quality.md](docs/data_quality.md)
- ข้อมูลเพิ่มเติม: Wikipedia (สถานีรถไฟฟ้า), OpenStreetMap (ประเภทถนน), Open-Meteo (ฝนรายชั่วโมง), กรมการขนส่งทางราง (ผู้โดยสารรายวัน)

## Project Structure

```text
├── README.md
├── requirements.txt
├── config.yaml
├── src/
│   ├── index_images.py       ทำ index และ cleaning รูป
│   ├── detect_vehicles.py    นับรถด้วย YOLOv8s
│   ├── scraping/             สถานี, กล้อง, ประเภทถนน, ฝน, ผู้โดยสาร
│   ├── clean_join.py         รวมข้อมูลรายกล้องรายชั่วโมง
│   ├── analysis/             เทียบใกล้/ไกลสถานี และทำกราฟ
│   └── geo.py                ฟังก์ชันคำนวณระยะ
├── dashboard/app.py          Streamlit
├── colab/                    notebook สำหรับรัน YOLO
├── data/                     raw, interim (ไม่ commit), external, processed
└── docs/                     เอกสารและผลลัพธ์
```

## Setup

ใช้ Python 3.11 หรือ 3.12 และรันทุกคำสั่งจากรากโปรเจกต์

```powershell
pip install -r requirements.txt
```

วางชุดรูปจากรายวิชาไว้ที่ `data/raw/100_cameras/` (มี `cctv_images/` และ `cctv_info.csv`)

## Quick Start

รันทั้ง pipeline

```powershell
python -m src
```

หรือรันทีละขั้นตามลำดับ

```powershell
python -m src.index_images
python -m src.scraping
python -m src.detect_vehicles
python -m src.clean_join
python -m src.analysis
```

เปิด dashboard

```powershell
streamlit run dashboard/app.py
```

ขั้น `detect_vehicles` ควรรันบนเครื่องที่มี GPU เรารันบน Google Colab (T4) ด้วย `colab/YOLO.ipynb`
