# CCTVOhYea
## Project Structure
# CCTVOhYea

```text
dsde-topicK-rain-rail/
├── README.md
├── config.yaml
├── Makefile
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/images/
│   ├── raw/external/
│   ├── interim/
│   └── processed/
├── src/
│   ├── geo.py
│   ├── 01_index_images.py
│   ├── 02_detect_vehicles.py
│   ├── 03_scrape_osm.py
│   ├── 03_scrape_weather.py
│   ├── 03_scrape_ridership.py
│   ├── 03_build_cam_meta.py
│   ├── 04_clean_join.py
│   └── 05_analysis.py
├── dashboard/
│   ├── app.py
│   └── dev/fake_data.py
└── docs/
    ├── sources.md
    ├── data_quality.md
    ├── validation_yolo.md
    ├── results.md
    ├── insights.md
    ├── ux_test.md
    ├── pm_log.md
    ├── pipeline.mmd
    └── screenshots/
```