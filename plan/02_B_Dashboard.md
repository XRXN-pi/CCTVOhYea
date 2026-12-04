# 02 — วัตตะนะ: Dashboard & UX

อ่าน `00_ภาพรวม_ทุกคนอ่านก่อน.md` ก่อน โดยเฉพาะข้อ 3 (ข้อตกลงไฟล์) เพราะ dashboard อ่านไฟล์ทุกตัวที่ ณัชณิชา และ ไอริณ สร้าง

## สิ่งที่ต้องส่งมอบ

- `Step06_Dashboard/streamlit_rain_rail/app.py` (Streamlit 4 หน้า)
- `Step06_Dashboard/dev/fake_data.py` (ข้อมูลปลอมสำหรับพัฒนาก่อนข้อมูลจริงมา)
- `docs/ux_test.md` (ผลทดสอบกับคนนอกกลุ่ม 2–3 คน)
- `docs/screenshots/` (ภาพ dashboard 4 หน้า)
- สไลด์ 12 (Dashboard) และสไลด์ 13 (Insight รายสถานี)
- คลิป demo 4 นาที (ช่วง 10:00–14:00)

**ไฟล์ที่คุณเป็นเจ้าของ:** `Step06_Dashboard/streamlit_rain_rail/app.py`, `Step06_Dashboard/dev/fake_data.py`, `docs/ux_test.md`, `docs/screenshots/`

## รับจากใคร / ส่งให้ใคร

| ข้อมูล | จาก | ใช้ทำอะไรในหน้า |
| --- | --- | --- |
| `camera_summary.parquet` | ณัชณิชา | หน้า 1 แผนที่, หน้า 2 box plot |
| `daily_ridership.parquet` | ไอริณ | หน้า 3 ผู้โดยสาร |
| `sensitivity.csv` | ณัชณิชา | หน้า 2 ค่า Δ และ CI ของเกณฑ์ที่เลือก |
| `station_insight.csv` | ณัชณิชา | หน้า 4 ตารางรายสถานี |

คุณไม่ส่งไฟล์ข้อมูลให้ใคร แต่ส่งข้อเสนอแนะด้าน UX ให้ ณัชณิชา เรื่องคำอธิบายกราฟ

## แผนรายวัน

แผนเร่ง 2 วัน (ภาพรวมทั้งทีมและจุดตรวจอยู่ใน 00 ข้อ 5)

| ช่วง | งานของคุณ |
| --- | --- |
| **ศ. 4 บ่าย–คืน** | `fake_data.py`, dashboard 4 หน้าบนข้อมูลปลอม |
| **ส. 5 เช้า** | ปรับ UX และ label, ต่อ `daily_ridership` จริง |
| **ส. 5 บ่าย–คืน** | ต่อข้อมูลจริงทั้งหมด, UX test 2 คน, screenshot, สไลด์ 12–13 |
| **อา. 6 เช้า–บ่าย** | อัดคลิป demo ส่ง ไอริณ |
| **อา. 6 เย็น** | สำรอง / แก้บั๊ก |

---

## ขั้นที่ 1: ติดตั้งและสร้างข้อมูลปลอม (พ. 25 – พฤ. 26)

```bash
pip install streamlit plotly folium streamlit-folium matplotlib pandas pyarrow
```

**ทำไมต้องมีข้อมูลปลอม:** ข้อมูลจริงจะมาช้ากว่า dashboard ต้องพัฒนาได้โดยไม่รอ ข้อมูลปลอมต้องมีคอลัมน์ตรงตามสัญญาในข้อ 3 ของ 00 ทุกอย่าง

สร้าง `Step06_Dashboard/dev/fake_data.py` แล้วรันด้วย `python Step06_Dashboard/dev/fake_data.py`

```python
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("data/fake")
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(0)

# ---- camera_summary ----
cam = pd.DataFrame({
    "camera_id": [f"CAM{i:03d}" for i in range(100)],
    "lat": rng.uniform(13.65, 13.85, 100),
    "lon": rng.uniform(100.45, 100.65, 100),
    "dist_m": rng.uniform(50, 2000, 100).round(1),
    "nearest_station": rng.choice(["สถานี A", "สถานี B", "สถานี C"], 100),
    "road_type": rng.choice(["ถนนหลัก", "ถนนรอง"], 100),
})
cam["near"] = cam["dist_m"] <= 500
cam["pct"] = rng.normal(15, 8, 100) + cam["dist_m"] / 100
cam.to_parquet(OUT / "camera_summary.parquet", index=False)

# ---- daily_ridership ----
days = pd.date_range("2026-05-01", "2026-10-31", freq="D")
daily = pd.DataFrame({
    "date": np.tile(days, 3),
    "line": np.repeat(["สาย A", "สาย B", "สาย C"], len(days)),
})
daily["passengers"] = rng.integers(80_000, 200_000, len(daily))
daily["rain_hours_day"] = rng.integers(0, 8, len(daily))
daily["is_rain_day"] = (daily["rain_hours_day"] >= 3).astype(int)
daily["daytype"] = np.where(daily["date"].dt.dayofweek >= 5, "weekend", "weekday")
daily.to_parquet(OUT / "daily_ridership.parquet", index=False)

# ---- sensitivity ----
sens = pd.DataFrame([
    {"rain_mm": r, "sat_pct": s, "road": rd, "cut_m": c,
     "delta": rng.normal(5, 3), "ci_lo": 1.0, "ci_hi": 9.0,
     "p_value": 0.03, "n_near": 40, "n_far": 60}
    for r in [0.1, 0.5] for s in [80, 90, 95]
    for rd in ["ทั้งหมด", "ถนนหลัก", "ถนนรอง"] for c in [300, 500, 800]
])
sens.to_csv(OUT / "sensitivity.csv", index=False)

# ---- station_insight ----
stn = pd.DataFrame({
    "station": ["สถานี A", "สถานี B", "สถานี C"],
    "lat": [13.73, 13.76, 13.80], "lon": [100.55, 100.56, 100.60],
    "n_near_cams": [3, 4, 2],
    "mean_pct_near": [10.0, 14.0, 6.0],
    "mean_pct_far": [20.0, 18.0, 15.0],
})
stn["gap"] = stn["mean_pct_far"] - stn["mean_pct_near"]
stn.to_csv(OUT / "station_insight.csv", index=False)

print("สร้างข้อมูลปลอมใน", OUT)
```

ให้ `app.py` อ่านจากโฟลเดอร์ที่ตั้งผ่าน environment variable `DATA_DIR` เพื่อสลับระหว่างข้อมูลปลอมและข้อมูลจริงได้ทันที
```bash
# macOS / Linux
DATA_DIR=data/fake streamlit run Step06_Dashboard/streamlit_rain_rail/app.py
# Windows PowerShell
$env:DATA_DIR="data/fake"; streamlit run Step06_Dashboard/streamlit_rain_rail/app.py
```

---

## ขั้นที่ 2: โครงแอปและหน้า 1 แผนที่ (ศ. 27)

สร้าง `Step06_Dashboard/streamlit_rain_rail/app.py`

```python
import os
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import folium
import streamlit as st
from streamlit_folium import st_folium

DATA = Path(os.environ.get("DATA_DIR", "data/processed"))
st.set_page_config(page_title="ฝนตกแล้ว คนหันไปรถไฟฟ้าไหม", layout="wide")

@st.cache_data
def load():
    cam = pd.read_parquet(DATA / "camera_summary.parquet")
    daily = pd.read_parquet(DATA / "daily_ridership.parquet")
    sens = pd.read_csv(DATA / "sensitivity.csv")
    stn = pd.read_csv(DATA / "station_insight.csv")
    return cam, daily, sens, stn

cam_all, daily, sens, stn = load()

# ---- sidebar ----
st.sidebar.title("ตัวกรอง")
cut = st.sidebar.select_slider("ระยะใกล้สถานี (ม.)", options=[300, 500, 800], value=500)
road = st.sidebar.selectbox("ประเภทถนน", ["ทั้งหมด", "ถนนหลัก", "ถนนรอง"])
page = st.sidebar.radio("หน้า", ["1. แผนที่กล้อง", "2. ใกล้ vs ไกล",
                                 "3. ผู้โดยสาร", "4. รายสถานี"])

cam = cam_all.copy()
cam["near"] = cam["dist_m"] <= cut
cam["กลุ่ม"] = np.where(cam["near"], "ใกล้สถานี", "ไกลสถานี")
if road != "ทั้งหมด":
    cam = cam[cam["road_type"] == road]

# ---- สีตาม % เพิ่ม ----
norm = mcolors.Normalize(vmin=-20, vmax=60)
cmap = plt.get_cmap("RdYlBu_r")

def pct_color(p):
    return "#999999" if pd.isna(p) else mcolors.to_hex(cmap(norm(p)))

# ---- หน้า 1: แผนที่ ----
if page == "1. แผนที่กล้อง":
    st.header("กล้องไหนรถเพิ่มมากตอนฝนตก")
    st.caption("สีแดง = รถเพิ่มมาก · สีน้ำเงิน = รถเพิ่มน้อยหรือลดลง · สีเทา = ข้อมูลไม่พอ")
    m = folium.Map(location=[13.75, 100.55], zoom_start=11)
    for _, r in cam.iterrows():
        label = f"{r.camera_id} · ห่างสถานี {r.dist_m:.0f} ม."
        if pd.notna(r.pct):
            label += f" · เพิ่ม {r.pct:+.1f}%"
        folium.CircleMarker([r.lat, r.lon], radius=7, color=pct_color(r.pct),
                            fill=True, fill_opacity=0.9, tooltip=label).add_to(m)
    st_folium(m, width=1100, height=550)

# ---- หน้า 2, 3, 4 เขียนต่อในขั้นที่ 3 และ 4 ----
```

**หลักการของหน้า 1**
- ใช้สีแบบ diverging (แดง-ขาว-น้ำเงิน) เพราะมีจุดกึ่งกลางที่ 0 ต้องชัดว่าอะไรเพิ่มอะไรลด
- ทุก label เป็นภาษาไทย และบอกระยะให้เห็นทันที
- เพิ่ม `st.caption` อธิบายสี เพราะคนดูจะถามว่าสีหมายถึงอะไรเป็นอันดับแรก

---

## ขั้นที่ 3: หน้า 2 และ 3 (ส. 28)

เพิ่มต่อท้ายไฟล์ `app.py`

```python
# ---- หน้า 2: ใกล้ vs ไกล ----
elif page == "2. ใกล้ vs ไกล":
    st.header("กล้องใกล้สถานีกับกล้องไกลสถานี ใครรถเพิ่มมากกว่ากัน")
    valid = cam.dropna(subset=["pct"])
    fig = px.box(valid, x="กลุ่ม", y="pct", points="all",
                 labels={"กลุ่ม": "", "pct": "% รถที่เพิ่มตอนฝนตก"})
    st.plotly_chart(fig)

    # ค่าหลักมาจากตาราง sensitivity ที่ ณัชณิชา คำนวณไว้ล่วงหน้า
    row = sens[(sens["cut_m"] == cut) & (sens["rain_mm"] == 0.1) &
               (sens["sat_pct"] == 90) & (sens["road"] == road)]
    if row.empty:
        st.info("ไม่มีค่าในตาราง sensitivity สำหรับตัวเลือกนี้")
    else:
        r = row.iloc[0]
        c1, c2, c3 = st.columns(3)
        c1.metric("ส่วนต่าง (ไกล − ใกล้)", f"{r['delta']:+.1f} %")
        c2.metric("ช่วงความเชื่อมั่น 95%", f"{r['ci_lo']:.1f} ถึง {r['ci_hi']:.1f}")
        c3.metric("p-value", f"{r['p_value']:.3f}")
    st.caption("ถ้าส่วนต่างเป็นบวกและช่วงไม่คร่อม 0 สอดคล้องกับสมมติฐานว่าคนใกล้สถานีหันไปรถไฟฟ้า "
               "แต่เป็นความสัมพันธ์ ไม่ใช่เหตุและผล")

# ---- หน้า 3: ผู้โดยสาร ----
elif page == "3. ผู้โดยสาร":
    st.header("วันฝนตกกับวันแห้ง ผู้โดยสารรถไฟฟ้าต่างกันไหม")
    g = (daily.groupby(["line", "daytype", "is_rain_day"], as_index=False)["passengers"].mean())
    g["สภาพวัน"] = g["is_rain_day"].map({1: "วันฝนตก", 0: "วันแห้ง"})
    fig = px.bar(g, x="line", y="passengers", color="สภาพวัน", barmode="group",
                 facet_col="daytype",
                 labels={"line": "สาย", "passengers": "ผู้โดยสารเฉลี่ยต่อวัน",
                         "daytype": "ประเภทวัน"})
    st.plotly_chart(fig)
    st.caption("ข้อมูล พ.ค.–ต.ค. 2026 · วันฝนตก = ฝน ≥ 0.5 มม. อย่างน้อย 3 ชั่วโมง (07–20 น.) · "
               "เปรียบเทียบเฉพาะวันประเภทเดียวกัน เพื่อไม่ให้วันหยุดปนกับวันทำงาน")
```

**หมายเหตุ:** `st.plotly_chart` ไม่ต้องใส่พารามิเตอร์ความกว้าง เพราะ Streamlit ใหม่บางเวอร์ชันเปลี่ยนชื่อพารามิเตอร์นี้ ให้ใช้ค่าเริ่มต้นไปก่อนแล้วปรับถ้าจำเป็น

---

## ขั้นที่ 4: หน้า 4 รายสถานี (อา. 29)

เพิ่มต่อท้ายไฟล์ `app.py`

```python
# ---- หน้า 4: รายสถานี ----
elif page == "4. รายสถานี":
    st.header("สถานีไหนควรเตรียมรับคนเพิ่มตอนพยากรณ์ว่าฝนจะตก")
    st.caption("ส่วนต่างสูง = คนใกล้สถานีนั้นหันไปรถไฟฟ้ามากกว่า จึงควรเตรียมความถี่รถเพิ่ม "
               "ส่วนต่างต่ำหรือไม่มี = รถไฟฟ้าอาจไม่ได้ช่วยรับคนตอนฝนตกอย่างที่คิด")
    top = stn.sort_values("gap", ascending=False)
    fig = px.bar(top, x="station", y="gap", labels={"station": "สถานี", "gap": "ส่วนต่าง (%)"})
    st.plotly_chart(fig)
    st.dataframe(top[["station", "n_near_cams", "mean_pct_near", "mean_pct_far", "gap"]]
                 .rename(columns={"station": "สถานี", "n_near_cams": "จำนวนกล้องใกล้",
                                  "mean_pct_near": "% เพิ่ม (ใกล้)",
                                  "mean_pct_far": "% เพิ่ม (ไกล)", "gap": "ส่วนต่าง"}))
```

**หลักการของหน้า 4:** ตารางนี้คือ insight ที่ทีมต้องการให้ผู้ชมจำได้ ดังนั้นต้องอ่านรู้เรื่องได้ทันทีโดยไม่ต้องอธิบายประกอบ

---

## ขั้นที่ 5: UX test (พฤ. 3)

**ขั้นตอน:** ให้คนนอกกลุ่ม 2–3 คนดู dashboard 2 นาทีโดยไม่บอกอะไรก่อน แล้วถาม 3 ข้อ บันทึกคำตอบลง `docs/ux_test.md`

1. สีแดงกับสีน้ำเงินบนแผนที่หมายถึงอะไร
2. ถ้าเปลี่ยนระยะใกล้สถานีจาก 500 เป็น 300 ม. เห็นอะไรเปลี่ยน
3. สถานีไหนน่าจะต้องเตรียมรับคนเพิ่มตอนฝนตก

**เกณฑ์:** ถ้าคนส่วนใหญ่ตอบข้อ 1 ไม่ได้ภายใน 30 วินาที ให้แก้หน้า 1 ก่อนอย่างอื่น

**แบบฟอร์มใน `ux_test.md`**

```markdown
# ผลทดสอบ UX

| ผู้ทดสอบ | ข้อ 1 ตอบถูกไหม | ข้อ 2 | ข้อ 3 | สิ่งที่สับสน |
| --- | --- | --- | --- | --- |
| คนที่ 1 | | | | |
| คนที่ 2 | | | | |

## การแก้ไขที่ทำจากผลนี้
- …
```

---

## ขั้นที่ 6: screenshot, สไลด์ 12–13 และคลิป demo (ศ. 4)

**Screenshot:** ถ่ายทั้ง 4 หน้าด้วยการตั้งค่าเริ่มต้น (ระยะ 500 ม., ถนนทั้งหมด) และบันทึกใน `docs/screenshots/` ชื่อไฟล์ เช่น `page1_map.png`

**สไลด์ 12 (Dashboard):** ใส่ screenshot หน้าแผนที่ 1 ภาพ และคำอธิบายสั้น 2 บรรทัด

**สไลด์ 13 (Insight รายสถานี):** ใส่กราฟแท่งส่วนต่างรายสถานีจากหน้า 4 และบอกสถานีที่อันดับ 1–3 พร้อมข้อจำกัดหนึ่งข้อ

**สคริปต์คลิป demo 4 นาที (ช่วง 10:00–14:00)**

| ช่วงเวลา | หน้า | สิ่งที่ต้องพูดหรือโชว์ |
| --- | --- | --- |
| 0:00–0:40 | หน้า 1 แผนที่ | โชว์ทั้งแผนที่ อธิบายสีและการอ่านแผนที่ |
| 0:40–1:30 | หน้า 1 + sidebar | ขยับระยะ 300 → 500 → 800 ม. ชี้ว่าอะไรเปลี่ยน |
| 1:30–2:30 | หน้า 2 | อ่านค่าส่วนต่างและ CI ให้ชัด พร้อมบอกว่าเป็นความสัมพันธ์ |
| 2:30–3:20 | หน้า 3 | เปรียบวันฝนกับวันแห้งในวันประเภทเดียวกัน |
| 3:20–4:00 | หน้า 4 | ชี้สถานีอันดับบนและบอกว่าทีมควรทำอะไรต่อ |

**เทคนิคอัด:** ตั้ง zoom ของเบราว์เซอร์ 110% ปิดแจ้งเตือนทั้งหมด ใช้ข้อมูลจริงเท่านั้น (ห้ามใช้ `data/fake`) และอัดครั้งเดียวให้จบก่อนค่อยตัดต่อ

---

## ขั้นที่ 7: deploy (ไม่บังคับ) และส่งงาน (ส. 5)

- ถ้าจะ deploy บน Streamlit Community Cloud ให้ตรวจก่อนว่าไฟล์ข้อมูลที่ใช้รวมไม่เกิน 100 MB และลิงก์ต้องเปิดได้จากเครื่องอื่น
- ถ้าไม่แน่ใจ ให้ใช้วิดีโอ demo เป็นหลัก แล้วใส่โค้ดให้รันบนเครื่องได้ใน README (ไอริณ เขียน)
- ส่งคลิป demo ให้ ไอริณ ภายในช่วงเช้าวันอาทิตย์ 6 ธ.ค.

---

## ถ้าเจอปัญหา

| อาการ | แก้ |
| --- | --- |
| `FileNotFoundError: camera_summary.parquet` | ตั้ง `DATA_DIR` ให้ถูก หรือรอข้อมูลจริงจาก ณัชณิชา |
| แผนที่ไม่ขึ้น | ตรวจอินเทอร์เน็ต เพราะ folium โหลดแผนที่จากภายนอก |
| `st_folium` ไม่ทำงาน | ติดตั้ง `streamlit-folium` ให้ตรงกับเวอร์ชัน Streamlit |
| กราฟ facet ซ้อนกันยาก | ลดจำนวนสายที่แสดง หรือเปลี่ยนเป็น `facet_row` |
| แอปช้าเมื่อเลื่อน sidebar | ใส่ `@st.cache_data` ที่ `load()` แล้วอย่าเรียกอ่านไฟล์ซ้ำในทุก rerun |
| `KeyError` ตอนเปลี่ยนสถานะ | ตรวจว่าคอลัมน์ที่ใช้ตรงกับสัญญาในข้อ 3 ของ 00 |
| ตัวเลข Δ บนหน้า 2 ไม่เปลี่ยนเมื่อเลื่อนระยะ | ตรวจว่า `sensitivity.csv` มีแถวของ `cut_m` และ `road` ที่เลือก |

---

## Checklist ก่อนส่งงาน

- [ ] ทั้ง 4 หน้าทำงานด้วยข้อมูลจริงโดยไม่มี error
- [ ] sidebar เปลี่ยนระยะและประเภทถนนแล้วหน้า 1–2 อัปเดต (หน้า 3–4 ใช้ค่าหลัก ต้องเขียนบอกบนหน้า)
- [ ] ทุก label และคำอธิบายเป็นภาษาไทยและอ่านรู้เรื่อง
- [ ] `docs/ux_test.md` มีผลจากคนนอกอย่างน้อย 2 คน
- [ ] screenshot 4 หน้าอยู่ใน `docs/screenshots/`
- [ ] สไลด์ 12, 13 และคลิป demo 4 นาทีส่งให้ ไอริณ แล้ว
