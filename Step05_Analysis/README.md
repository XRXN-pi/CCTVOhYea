# Step05 — Analysis (เจ้าของ: E)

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
```bash
# Linux/Mac
PYTHONPATH=. python Step05_Analysis/analysis.py
# Windows PowerShell
$env:PYTHONPATH="."; python Step05_Analysis/analysis.py

python Step05_Analysis/analysis.py --quick       # ตอนพัฒนา: bootstrap 1000, sensitivity ย่อ
python Step05_Analysis/test_synthetic.py         # ตรวจความถูกต้องของโค้ด (ต้องผ่านก่อนใช้จริง)
python Step05_Analysis/dev/make_fake_inputs.py   # สร้างอินพุตปลอม ตอนรอข้อมูลจาก A/C/D
python Step05_Analysis/make_figures.py           # รูปสำหรับสไลด์ 9 และ 11
```

**ต้องมี:** `pandas numpy scipy pyyaml pyarrow statsmodels matplotlib`
(ไม่มี statsmodels จะข้าม regression แล้วรันต่อได้)

**กฎ:** ตัวเลขทุกตัวในสไลด์/วิดีโอ/dashboard ต้องมาจาก `docs/results_auto.md`
ซึ่งสร้างอัตโนมัติจากโค้ดนี้ ห้ามพิมพ์มือ
