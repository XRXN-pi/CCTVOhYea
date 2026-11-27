# CCTVOhYea
## Project Structure

```text
dsde-topicK-rain-rail/
├── README.md
├── requirements.txt
├── config.yaml
├── Makefile
├── common/
│   └── geo.py
├── data/
│   ├── raw/        <-- add data here
│   │   └── 100_cameras/
│   │       ├── cctv_images/
│   │       └── cctv_info.csv
│   ├── external/
│   ├── interim/
│   └── processed/
├── Step01_Index_Images/
│   ├── README.md
│   └── index_images.py
├── Step02_Detect_Vehicles/
│   ├── README.md
│   └── detect_vehicles.py
├── Step03_Scraping/
│   ├── README.md
│   ├── build_camera_locations.py
│   ├── scrape_osm.py
│   ├── scrape_weather.py
│   ├── scrape_ridership.py
│   └── build_cam_meta.py
├── Step04_Clean_Join/
│   ├── README.md
│   └── clean_join.py
├── Step05_Analysis/
│   ├── README.md
│   └── analysis.py
├── Step06_Dashboard/
│   ├── README.md
│   ├── streamlit_rain_rail/
│   │   └── app.py
│   └── dev/
│       └── fake_data.py
├── notebooks/
└── docs/
```
