# CCTVOhYea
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

## การรัน

รันจากรากโปรเจกต์ และตั้ง `PYTHONPATH` เป็น `src` ก่อน (PowerShell)

```powershell
$env:PYTHONPATH="src"
python src/01_index_images.py
```
