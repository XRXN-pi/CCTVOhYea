# CCTVOhYea
## Data Info

- ภาพ CCTV กรุงเทพฯ 100 กล้อง ใช้เฉพาะไฟล์ `.jpg` 61,319 รูป (ลบ `.png` ออกก่อนเข้า pipeline)
- ตัดรูปเปล่า 504 รูป เหลือใช้ 60,815 รูป ดูรายละเอียดใน [docs/data_quality.md](docs/data_quality.md)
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
│   ├── 02_detect_vehicles.py     สิรวิชญ์
│   ├── 03_scraping/              สุรสิทธิ์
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
│   └── geo.py                    สุรสิทธิ์ (ใช้ร่วมกัน)
├── dashboard/                    วัตตะนะ
│   ├── app.py
│   └── fake_data.py
├── notebooks/          สำรวจข้อมูล
└── docs/               เอกสาร ผลลัพธ์ screenshots
```

## Setup

รันจากรากโปรเจกต์ และตั้ง `PYTHONPATH` เป็น `src` ก่อน (PowerShell)

```powershell
$env:PYTHONPATH="src"
python src/01_index_images.py
```
