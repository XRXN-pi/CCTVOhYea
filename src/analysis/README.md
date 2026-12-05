# Analysis (เจ้าของ: E)

วิเคราะห์ว่าตอนฝนตก ถนนใกล้สถานีรถไฟฟ้ามีรถเพิ่มน้อยกว่าถนนไกลสถานีหรือไม่

**อินพุต**
- `data/processed/camera_hour.parquet` (A) — หัวใจของทุกอย่าง
- `data/processed/cam_meta.csv` (D) — ระยะถึงสถานี + ประเภทถนน
- `data/processed/daily_ridership.parquet` (A) — ไม่มีก็รันได้ จะข้ามข้อ 4
- `data/external/osm_stations.json` (D) — ไม่มีก็รันได้ จะข้าม station insight

**เอาต์พุต** → `data/processed/`
`camera_summary.parquet`, `sensitivity.csv`, `station_insight.csv`,
`ridership_check.csv`, `results_numbers.json` + `docs/results_auto.md`

**คำสั่ง** (รันจากรากโปรเจกต์)
```powershell
python -m src.analysis.analysis            # วิเคราะห์ (ใส่ --quick ตอนพัฒนา)
python -m src.analysis.test_synthetic      # ตรวจความถูกต้องของโค้ด
python -m src.analysis.make_figures        # รูปสำหรับสไลด์ 9 และ 11
python -m src.analysis.make_fake_inputs    # ข้อมูลปลอมสำหรับทดสอบ จะเขียนทับข้อมูลจริง
```

**ต้องมี:** `pandas numpy scipy pyyaml pyarrow statsmodels matplotlib`
(ไม่มี statsmodels จะข้าม regression แล้วรันต่อได้)

**กฎ:** ตัวเลขทุกตัวในสไลด์/วิดีโอ/dashboard ต้องมาจาก `docs/results_auto.md`
ซึ่งสร้างอัตโนมัติจากโค้ดนี้ ห้ามพิมพ์มือ
