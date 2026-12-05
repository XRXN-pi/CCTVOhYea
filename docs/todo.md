# TODO ของไอริณ (อัปเดต ส. 5 ธ.ค.)

ติ๊กโดยเปลี่ยน `[ ]` เป็น `[x]`

## ทำได้เลย
- [x] สร้าง `run_all.ps1` (โค้ดในขั้นที่ 5 ของ `plan/01`)
- [ ] วาด `docs/pipeline.mmd` (ตัวอย่างในขั้นที่ 6 ของ `plan/01`)
- [x] สไลด์ 1 ปก
- [ ] สไลด์ 5 pipeline diagram
- [ ] สไลด์ 7 cleaning (ตัวเลขใน `docs/data_quality.md`)
- [x] README: เพิ่มโจทย์ ข้อจำกัด และผู้จัดทำ
- [ ] สร้างโฟลเดอร์ Drive สำหรับส่งงาน

## ตามคนอื่น
- [ ] สิรวิชญ์: `cam_meta.csv`, `weather_hourly.csv`, `ridership.csv`, `osm_stations.json` และ push สคริปต์
- [ ] วัตตะนะ: dashboard ทำถึงไหน
- [ ] สุรสิทธิ์: นับมือ validation (รอไฟล์ฝน)
- [ ] ณัชณิชา: เช็กเวลาปิดรับใน MCV

## รอไฟล์จากสิรวิชญ์
- [ ] รัน `src/04_clean_join.py`
- [ ] ส่ง `camera_hour.parquet`, `daily_ridership.parquet` ให้ณัชณิชา
- [ ] เติมหัวข้อ "การ join" ใน `docs/data_quality.md`
- [ ] สไลด์ 15 สรุป + ลิงก์

## อา. 6 ส่งงาน
- [ ] อัดคลิปส่วนตัว 2 นาที
- [ ] รวมวิดีโอ 15 นาที แล้วอัป YouTube (unlisted หรือ public)
- [ ] export สไลด์เป็น PDF
- [ ] Drive: สไลด์ PDF + source code, ตั้ง Anyone with the link → Viewer (ห้ามมี `cctv_info.csv`)
- [ ] ส่งลิงก์ใน MCV
- [ ] โพสต์ Discord `#project-showroom`
- [ ] เปิดทุกลิงก์ใน incognito

## เสร็จแล้ว
- [x] index + cleaning รูป (เหลือ 60,815)
- [x] `detections.csv` อยู่ใน `data/interim/`
- [x] `src/04_clean_join.py`
- [x] `docs/data_quality.md`, README setup, `requirements.txt`
- [x] `colab/YOLO.ipynb` เข้า repo
