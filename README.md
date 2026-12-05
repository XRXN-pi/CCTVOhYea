# CCTVOhYea
## Data Info

- ภาพ CCTV กรุงเทพฯ 100 กล้อง ใช้เฉพาะไฟล์ `.jpg` 61,319 รูป (ลบ `.png` ออกก่อนเข้า pipeline)
- ตัดรูปเปล่า 504 รูป และรูปซ้ำ 585 รูป เหลือใช้ 60,230 รูป ดูรายละเอียดใน [docs/data_quality.md](docs/data_quality.md)
- ข้อมูลเพิ่มเติม: OpenStreetMap (สถานีและประเภทถนน), Open-Meteo (ฝนรายชั่วโมง), กรมการขนส่งทางราง (ผู้โดยสารรายวัน)

## Project Structure

```text
dsde-topicK-rain-rail/
├── README.md
├── requirements.txt
├── config.yaml
├── Makefile
├── run_all.ps1
├── data/               raw, interim (ไม่ commit), external, processed
├── src/                          สคริปต์ pipeline
│   ├── 01_index_images.py        ไอริณ
│   ├── 02_detect_vehicles.py     สุรสิทธิ์
│   ├── 03_scraping/              สิรวิชญ์
│   │   ├── build_camera_locations.py
│   │   ├── scrape_osm.py
│   │   ├── scrape_weather.py
│   │   ├── scrape_ridership.py
│   │   └── build_cam_meta.py
│   ├── 04_clean_join.py          ไอริณ
│   ├── 05_analysis/              ณัชณิชา
│   │   ├── analysis.py
│   │   ├── make_figures.py
│   │   ├── test_synthetic.py
│   │   └── make_fake_inputs.py
│   └── geo.py                    สิรวิชญ์ (ใช้ร่วมกัน)
├── dashboard/                    วัตตะนะ
│   ├── app.py
│   └── fake_data.py
├── notebooks/          สำรวจข้อมูล
└── docs/               เอกสาร ผลลัพธ์ screenshots
```

## Setup

ใช้ Python 3.11 หรือ 3.12 และรันทุกคำสั่งจากรากโปรเจกต์

```powershell
pip install -r requirements.txt
```

วางชุดรูปจากรายวิชาไว้ที่ `data/raw/100_cameras/` (มี `cctv_images/` และ `cctv_info.csv`)

## Quick Start

ตั้ง `PYTHONPATH` เป็น `src` ก่อน (PowerShell)

```powershell
$env:PYTHONPATH="src"
```

รันตามลำดับ

```powershell
python src/01_index_images.py
python src/03_scraping/build_camera_locations.py
python src/02_detect_vehicles.py
python src/03_scraping/scrape_osm.py
python src/03_scraping/scrape_weather.py
python src/03_scraping/scrape_ridership.py
python src/03_scraping/build_cam_meta.py
python src/04_clean_join.py
python src/05_analysis/analysis.py
streamlit run dashboard/app.py
```

ขั้น `02_detect_vehicles.py` ควรรันบนเครื่องที่มี GPU เรารันบน Google Colab (T4) ด้วย `colab/YOLO.ipynb`
