# dashboard (วัตตะนะ)

Streamlit 4 หน้า อ่านผลจาก `src/05_analysis/analysis.py`

| หน้า | ใช้ไฟล์ |
| --- | --- |
| 1. แผนที่กล้อง | `camera_summary.parquet`, `station_insight.csv` (จุดสถานี) |
| 2. ใกล้ vs ไกล | `camera_summary.parquet`, `sensitivity.csv` |
| 3. ผู้โดยสาร | `daily_ridership.parquet`, `ridership_check.csv` |
| 4. รายสถานี | `station_insight.csv` |

ตัวกรองระยะและประเภทถนนมีผลกับหน้า 1–2 ส่วนหน้า 3–4 ใช้ค่าหลักเสมอ (เขียนบอกไว้บนหน้า)

## รัน (จากรากโปรเจกต์)

```bash
pip install streamlit plotly pandas pyarrow
streamlit run dashboard/app.py                      # ข้อมูลจริงใน data/processed
```

ไฟล์ไหนยังไม่มี หน้านั้นจะแสดง N/A และบอกว่ารอไฟล์จากใคร (แผนที่ยังแสดงตำแหน่งกล้องจริงจาก `cctv_info.csv` ถ้ามีไฟล์ใน `data/raw/`)

เปิดหน้าตรงได้ด้วย `?page=1` ถึง `?page=4`

