"""Dashboard หัวข้อ K: ฝนตกแล้ว คนแถวสถานีหันไปรถไฟฟ้าไหม

รัน (จากรากโปรเจกต์):
  streamlit run dashboard/app.py          # อ่านจาก data/processed (เปลี่ยนได้ด้วย DATA_DIR)
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(os.environ.get("DATA_DIR", "data/processed"))
CUTS = [300, 500, 800]
MAIN = {"cut_m": 500, "rain_mm": 0.5, "sat_pct": 90}   # ค่าหลักตาม config.yaml
BLUE, RED, GREY = "#2166ac", "#b2182b", "#9a9a9a"
GROUP_COLORS = {"ใกล้สถานี": BLUE, "ไกลสถานี": RED}
LEVEL_NAME = {1: "hod+daytype", 2: "hod เท่านั้น", 3: "มัธยฐานแห้งทั้งกล้อง", 0: "ข้อมูลไม่พอ"}

st.set_page_config(page_title="ฝนตกแล้ว คนหันไปรถไฟฟ้าไหม", layout="wide")


NA = "N/A"
# ไฟล์ที่ dashboard ใช้ และคนที่ต้องส่งมา (ใช้บอกบนหน้าจอเวลายังไม่มีไฟล์)
OWNERS = {
    "camera_summary.parquet": "ณัชณิชา",
    "sensitivity.csv": "ณัชณิชา",
    "station_insight.csv": "ณัชณิชา",
    "ridership_check.csv": "ณัชณิชา",
    "daily_ridership.parquet": "ไอริณ",
}


def cctv_info_path() -> Path:
    try:
        import yaml
        with open("config.yaml", encoding="utf-8") as f:
            return Path(yaml.safe_load(f)["cctv_info_path"])
    except Exception:
        return Path("data/raw/100_cameras/cctv_info.csv")


def base_cameras() -> pd.DataFrame | None:
    """ตำแหน่งกล้องจากไฟล์โจทย์ ใช้ตอนยังไม่มี camera_summary (ค่าวิเคราะห์เป็น N/A)"""
    f = cctv_info_path()
    if not f.exists():
        return None
    info = pd.read_csv(f, dtype={"camera_id": str})
    cam = info[["camera_id", "latitude", "longitude"]].rename(
        columns={"latitude": "lat", "longitude": "lon"})
    road_f = Path("data/external/osm_camera_road.csv")
    if road_f.exists():
        road = pd.read_csv(road_f, dtype={"camera_id": str})[["camera_id", "road_type"]]
        cam = cam.merge(road, on="camera_id", how="left")
    cam["road_type"] = cam.get("road_type", pd.Series(dtype=str)).fillna("ไม่ทราบ")
    cam["dist_m"] = np.nan
    cam["nearest_station"] = NA
    cam["pct"] = np.nan
    cam["match_level"] = np.nan
    return cam


@st.cache_data
def load(data_dir: str):
    d = Path(data_dir)

    def opt_csv(name):
        f = d / name
        return pd.read_csv(f) if f.exists() else None

    f = d / "camera_summary.parquet"
    cam = pd.read_parquet(f) if f.exists() else base_cameras()
    if cam is not None:
        cam["camera_id"] = cam["camera_id"].astype(str)
    daily = pd.read_parquet(d / "daily_ridership.parquet") if (d / "daily_ridership.parquet").exists() else None
    if daily is not None:
        daily["date"] = pd.to_datetime(daily["date"])
    numbers = None
    if (d / "results_numbers.json").exists():
        numbers = json.loads((d / "results_numbers.json").read_text(encoding="utf-8"))
    return (cam, daily, opt_csv("sensitivity.csv"), opt_csv("station_insight.csv"),
            opt_csv("ridership_check.csv"), numbers)


def na_box(what: str, files: list[str]):
    who = ", ".join(f"`{x}` ({OWNERS.get(x, '?')})" for x in files)
    st.info(f"**{NA}** — {what} ยังไม่มีข้อมูล รอไฟล์ {who}")


def fmt(x, spec="+.1f", suffix=""):
    return NA if x is None or pd.isna(x) else f"{x:{spec}}{suffix}"


cam_all, daily, sens, stn, rider_chk, numbers = load(str(DATA))
missing = [f for f in OWNERS if not (DATA / f).exists()]
if cam_all is None:
    st.error(f"ไม่พบ `{DATA}/camera_summary.parquet` และไม่พบ `{cctv_info_path()}` "
             "จึงไม่มีตำแหน่งกล้องให้แสดง")
    st.stop()

# ---------------------------------------------------------------- sidebar
st.sidebar.title("ตัวกรอง")
PAGES = ["1. แผนที่กล้อง", "2. ใกล้ vs ไกล", "3. ผู้โดยสาร", "4. รายสถานี"]
qp = st.query_params.get("page", "1")          # เปิดหน้าตรงได้ เช่น ?page=3
page = st.sidebar.radio("หน้า", PAGES, index=int(qp) - 1 if qp in "1234" and qp else 0)
cut = st.sidebar.select_slider("ระยะที่นับว่า 'ใกล้สถานี' (ม.)", options=CUTS, value=MAIN["cut_m"])
road = st.sidebar.selectbox("ประเภทถนน", ["ทั้งหมด", "ถนนหลัก", "ถนนรอง"])
with st.sidebar.expander("เกณฑ์อื่น (sensitivity)"):
    rain_opts = sorted(sens["rain_mm"].unique()) if sens is not None else [MAIN["rain_mm"]]
    sat_opts = sorted(sens["sat_pct"].unique()) if sens is not None else [MAIN["sat_pct"]]
    rain_mm = st.selectbox("ฝนตก ≥ (มม./ชม.)", rain_opts,
                           index=rain_opts.index(MAIN["rain_mm"]) if MAIN["rain_mm"] in rain_opts else 0)
    sat_pct = st.selectbox("ตัดชั่วโมงรถติดเต็ม ≥ เปอร์เซ็นไทล์", sat_opts,
                           index=sat_opts.index(MAIN["sat_pct"]) if MAIN["sat_pct"] in sat_opts else 0)
    st.caption("แผนที่และกราฟกล่องใช้เกณฑ์ฝน/รถติดค่าหลักเสมอ ค่าที่เลือกตรงนี้มีผลกับตัวเลข Δ ในหน้า 2")
st.sidebar.caption(f"ข้อมูลจาก `{DATA}`")

if missing:
    st.warning(f"ผลวิเคราะห์ยังมาไม่ครบ ส่วนที่ยังไม่มีแสดงเป็น **{NA}** · "
               f"ยังขาด: {', '.join(f'`{m}`' for m in missing)}")

cam = cam_all.copy()
cam["near"] = cam["dist_m"] <= cut
cam["กลุ่ม"] = np.where(cam["near"], "ใกล้สถานี", "ไกลสถานี")
if road != "ทั้งหมด":
    cam = cam[cam["road_type"] == road]
valid = cam[cam["pct"].notna()]


def sens_row(cut_m, road_name, rain, sat):
    if sens is None:
        return None
    r = sens[(sens["cut_m"] == cut_m) & (sens["road"] == road_name) &
             np.isclose(sens["rain_mm"], rain) & (sens["sat_pct"] == sat)]
    return None if r.empty else r.iloc[0]


def verdict(lo, hi):
    if pd.isna(lo) or pd.isna(hi):
        return "คำนวณไม่ได้ (ข้อมูลไม่พอ)"
    if lo > 0:
        return "สอดคล้องกับสมมติฐาน: ถนนไกลสถานีรถเพิ่มมากกว่า"
    if hi < 0:
        return "กลับทิศจากสมมติฐาน: ถนนใกล้สถานีรถเพิ่มมากกว่า"
    return "ยังไม่พบหลักฐานชัดเจน (ช่วงความเชื่อมั่นคร่อม 0)"


# ---------------------------------------------------------------- หน้า 1
if page == "1. แผนที่กล้อง":
    st.header("ฝนตกแล้ว กล้องไหนรถเพิ่มมากที่สุด")
    st.caption("แต่ละจุดคือกล้อง 1 ตัว · **สีแดง** = ตอนฝนตกรถเพิ่มมาก · **สีน้ำเงิน** = รถเพิ่มน้อยหรือลดลง · "
               "**สีเทา** = ข้อมูลชั่วโมงฝนไม่พอ · จุดดำเล็ก = สถานีรถไฟฟ้า")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("กล้องที่แสดง", f"{len(cam)}")
    c2.metric("คำนวณ % ได้", f"{len(valid)}" if len(valid) else NA)
    has_dist = cam["dist_m"].notna().any()
    c3.metric(f"ใกล้สถานี (≤ {cut} ม.)", f"{int(cam['near'].sum())}" if has_dist else NA)
    c4.metric("% เพิ่มตอนฝน (มัธยฐาน)", fmt(valid["pct"].median() if len(valid) else None, suffix="%"))
    if not len(valid):
        na_box("% รถที่เพิ่มตอนฝนตกของแต่ละกล้อง (สีบนแผนที่)", ["camera_summary.parquet"])

    lim = float(np.nanpercentile(np.abs(valid["pct"]), 95)) if len(valid) else 1.0
    m = cam.assign(
        ข้อความ=lambda d: d.apply(
            lambda r: f"กล้อง {r.camera_id}<br>สถานีใกล้สุด {r.nearest_station} "
                      f"({fmt(r.dist_m, ',.0f', ' ม.')})<br>{r.road_type}<br>"
                      f"รถเพิ่มตอนฝน {fmt(r.pct, suffix='%')}", axis=1))
    fig = go.Figure()
    nan = m[m["pct"].isna()]
    fig.add_trace(go.Scattermap(lat=nan["lat"], lon=nan["lon"], mode="markers",
                                marker=dict(size=9, color=GREY), hovertext=nan["ข้อความ"],
                                hoverinfo="text", name="ข้อมูลไม่พอ"))
    ok = m[m["pct"].notna()]
    fig.add_trace(go.Scattermap(
        lat=ok["lat"], lon=ok["lon"], mode="markers", hovertext=ok["ข้อความ"], hoverinfo="text",
        marker=dict(size=12, color=ok["pct"], colorscale="RdBu_r", cmin=-lim, cmax=lim,
                    colorbar=dict(title="% เพิ่ม")), name="กล้อง"))
    if stn is not None and len(stn):
        fig.add_trace(go.Scattermap(lat=stn["lat"], lon=stn["lon"], mode="markers",
                                    marker=dict(size=8, color="black", symbol="circle"),
                                    hovertext=stn["station"], hoverinfo="text", name="สถานี"))
    fig.update_layout(map=dict(style="carto-positron", zoom=11,
                               center=dict(lat=cam_all["lat"].mean(), lon=cam_all["lon"].mean())),
                      height=600, margin=dict(l=0, r=0, t=0, b=0), showlegend=False)
    st.plotly_chart(fig, width="stretch")

    with st.expander("ตารางกล้องทั้งหมด"):
        show = cam[["camera_id", "nearest_station", "dist_m", "road_type", "pct", "match_level"]].copy()
        show["match_level"] = show["match_level"].map(LEVEL_NAME)
        st.dataframe(show.sort_values("pct", ascending=False).rename(columns={
            "camera_id": "กล้อง", "nearest_station": "สถานีใกล้สุด", "dist_m": "ระยะ (ม.)",
            "road_type": "ถนน", "pct": "% เพิ่มตอนฝน", "match_level": "ฐานเทียบที่ใช้"}),
            hide_index=True, width="stretch")

# ---------------------------------------------------------------- หน้า 2
elif page == "2. ใกล้ vs ไกล":
    st.header("กล้องใกล้สถานีกับไกลสถานี ฝนตกแล้วฝั่งไหนรถเพิ่มมากกว่า")

    road_key = road if road != "ถนนรอง" else None
    r = sens_row(cut, road_key, rain_mm, sat_pct) if road_key else None
    if sens is None:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("ส่วนต่าง Δ (ไกล − ใกล้)", NA)
        c2.metric("ช่วงความเชื่อมั่น 95%", NA)
        c3.metric("p-value", NA)
        c4.metric("จำนวนกล้อง ใกล้ / ไกล", NA)
        na_box("ค่า Δ, ช่วงความเชื่อมั่น และ p-value", ["sensitivity.csv"])
    elif r is None:
        st.info("ตาราง sensitivity ไม่มีค่าสำหรับตัวเลือกนี้ (คำนวณไว้เฉพาะ 'ทั้งหมด' และ 'ถนนหลัก')")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("ส่วนต่าง Δ (ไกล − ใกล้)", f"{r['delta']:+.1f} จุด%")
        c2.metric("ช่วงความเชื่อมั่น 95%", f"{r['ci_lo']:+.1f} ถึง {r['ci_hi']:+.1f}")
        c3.metric("p-value", f"{r['p_value']:.3f}")
        c4.metric("จำนวนกล้อง ใกล้ / ไกล", f"{int(r['n_near'])} / {int(r['n_far'])}")
        st.markdown(f"**ข้อสรุป:** {verdict(r['ci_lo'], r['ci_hi'])}")

    if not len(valid):
        na_box("กราฟเทียบกล้องใกล้/ไกลสถานี", ["camera_summary.parquet"])
    else:
        left, right = st.columns(2)
        with left:
            fig = px.box(valid, x="กลุ่ม", y="pct", points="all", color="กลุ่ม",
                         color_discrete_map=GROUP_COLORS,
                         category_orders={"กลุ่ม": ["ใกล้สถานี", "ไกลสถานี"]},
                         hover_data={"camera_id": True, "dist_m": ":.0f"},
                         labels={"กลุ่ม": "", "pct": "% รถเพิ่มตอนฝนตก"})
            fig.add_hline(y=0, line_dash="dot", line_color=GREY)
            fig.update_layout(showlegend=False, title=f"แบ่งกลุ่มที่ {cut} ม.")
            st.plotly_chart(fig, width="stretch")
        with right:
            fig = px.scatter(valid, x="dist_m", y="pct", color="กลุ่ม", color_discrete_map=GROUP_COLORS,
                             hover_data=["camera_id", "nearest_station"],
                             labels={"dist_m": "ระยะถึงสถานีใกล้สุด (ม.)", "pct": "% รถเพิ่มตอนฝนตก"})
            fig.add_vline(x=cut, line_dash="dash", line_color=GREY)
            fig.add_hline(y=0, line_dash="dot", line_color=GREY)
            fig.update_layout(title="ยิ่งไกลสถานี รถยิ่งเพิ่มไหม", legend_title_text="")
            st.plotly_chart(fig, width="stretch")

    if sens is not None and road_key:
        s = sens[(sens["road"] == road_key) & np.isclose(sens["rain_mm"], rain_mm) &
                 (sens["sat_pct"] == sat_pct)].sort_values("cut_m")
        if len(s):
            fig = go.Figure(go.Scatter(
                x=s["cut_m"], y=s["delta"], mode="markers+lines",
                error_y=dict(type="data", symmetric=False,
                             array=s["ci_hi"] - s["delta"], arrayminus=s["delta"] - s["ci_lo"]),
                marker=dict(size=10, color=RED)))
            fig.add_hline(y=0, line_dash="dot", line_color=GREY)
            fig.update_layout(title="Δ เมื่อเปลี่ยนระยะ 'ใกล้สถานี' (แท่งคือช่วงความเชื่อมั่น 95%)",
                              xaxis=dict(title="ระยะ (ม.)", tickvals=CUTS),
                              yaxis_title="Δ (จุด%)", height=350)
            st.plotly_chart(fig, width="stretch")

    st.caption("% เพิ่มของแต่ละกล้อง = เทียบชั่วโมงฝนกับชั่วโมงแห้งของกล้องตัวเองที่ชั่วโมงและประเภทวันเดียวกัน "
               "· Δ เป็นบวกและช่วงไม่คร่อม 0 = สอดคล้องกับว่าคนแถวสถานีหันไปรถไฟฟ้า "
               "· เป็นความสัมพันธ์ ไม่ใช่เหตุและผล")

# ---------------------------------------------------------------- หน้า 3
elif page == "3. ผู้โดยสาร":
    st.header("วันฝนตกกับวันแห้ง ผู้โดยสารรถไฟฟ้าต่างกันไหม")
    if daily is None:
        na_box("ผู้โดยสารรถไฟฟ้ารายวันแยกวันฝน/วันแห้ง", ["daily_ridership.parquet"])
        st.stop()
    lines = sorted(daily["line"].unique())
    excluded = [l for l in ["SRT", "Red Line"] if l in lines]
    pick = st.multiselect("สาย", lines, default=[l for l in lines if l not in excluded])
    d = daily[daily["line"].isin(pick)]

    g = d.groupby(["line", "daytype", "is_rain_day"], as_index=False)["passengers"].mean()
    g["สภาพวัน"] = g["is_rain_day"].map({1: "วันฝนตก", 0: "วันแห้ง"})
    g["ประเภทวัน"] = g["daytype"].map({"weekday": "วันทำงาน", "weekend": "วันหยุด"})
    fig = px.bar(g, x="line", y="passengers", color="สภาพวัน", barmode="group",
                 facet_col="ประเภทวัน", color_discrete_map={"วันฝนตก": BLUE, "วันแห้ง": "#f4a582"},
                 labels={"line": "", "passengers": "ผู้โดยสารเฉลี่ยต่อวัน"})
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    st.plotly_chart(fig, width="stretch")

    if rider_chk is None:
        na_box("ตาราง % ผู้โดยสารวันฝนเทียบวันแห้ง", ["ridership_check.csv"])
    else:
        t = rider_chk[rider_chk["line"].isin(pick)].copy()
        t["ต่างจากวันแห้ง"] = (t["ratio"] - 1) * 100
        t["ประเภทวัน"] = t["daytype"].map({"weekday": "วันทำงาน", "weekend": "วันหยุด"})
        st.dataframe(t[["line", "ประเภทวัน", "n_rain", "n_dry", "ต่างจากวันแห้ง", "interpretable"]]
                     .rename(columns={"line": "สาย", "n_rain": "วันฝน", "n_dry": "วันแห้ง",
                                      "interpretable": "จำนวนวันพอทดสอบ"}),
                     hide_index=True, width="stretch",
                     column_config={"ต่างจากวันแห้ง": st.column_config.NumberColumn(format="%+.1f%%")})

    ts = d.groupby("date", as_index=False).agg(passengers=("passengers", "sum"),
                                               rain=("is_rain_day", "max"))
    fig = px.line(ts, x="date", y="passengers",
                  labels={"date": "", "passengers": "ผู้โดยสารรวมต่อวัน (สายที่เลือก)"})
    rainy = ts[ts["rain"] == 1]
    fig.add_trace(go.Scatter(x=rainy["date"], y=rainy["passengers"], mode="markers",
                             marker=dict(color=BLUE, size=6), name="วันฝนตก"))
    fig.update_layout(height=320, legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, width="stretch")
    st.caption("วันฝนตก = มีชั่วโมงฝน ≥ 0.5 มม. อย่างน้อย 3 ชั่วโมงในช่วง 07–20 น. "
               "· เทียบเฉพาะวันประเภทเดียวกัน · ไม่ใช้ตัวกรองระยะ/ถนนในหน้านี้"
               + (f" · ค่าเริ่มต้นไม่รวม {', '.join(excluded)} (ไม่ใช่รถไฟฟ้าในเขตที่กล้องอยู่)" if excluded else ""))

# ---------------------------------------------------------------- หน้า 4
elif page == "4. รายสถานี":
    st.header("สถานีไหนควรเตรียมรับคนเพิ่มเมื่อพยากรณ์ว่าฝนจะตก")
    if stn is None:
        na_box("อันดับสถานีตามส่วนต่าง", ["station_insight.csv"])
        st.dataframe(pd.DataFrame({"อันดับ": [1, 2, 3], "สถานี": [NA] * 3, "ส่วนต่าง": [NA] * 3}),
                     hide_index=True)
        st.stop()
    if stn.empty:
        st.info(f"**{NA}** — ไม่มีสถานีที่มีกล้องทั้งใกล้และไกลพอให้เทียบ")
        st.stop()
    st.caption("ส่วนต่างสูง = ถนนรอบสถานีรถเพิ่มน้อยกว่าถนนไกลออกไป แปลว่าคนแถวนั้นน่าจะหันไปใช้รถไฟฟ้า "
               "จึงควรเตรียมความถี่รถเพิ่ม · ใช้ค่าหลัก (ใกล้ ≤ 500 ม., ไกล 500–2,000 ม.) ไม่เปลี่ยนตามตัวกรอง")
    top = stn.sort_values("gap", ascending=True)
    fig = px.bar(top, x="gap", y="station", orientation="h",
                 color=np.where(top["gap"] > 0, "ไกล > ใกล้", "ไกล ≤ ใกล้"),
                 color_discrete_map={"ไกล > ใกล้": RED, "ไกล ≤ ใกล้": BLUE},
                 labels={"station": "", "gap": "ส่วนต่าง % เพิ่ม (ไกล − ใกล้)", "color": ""},
                 hover_data={"n_near_cams": True, "n_far_cams": True})
    fig.update_layout(height=max(300, 32 * len(top)), legend_title_text="")
    st.plotly_chart(fig, width="stretch")

    cols = ["station", "n_near_cams", "n_far_cams", "mean_pct_near", "mean_pct_far", "gap"]
    st.dataframe(stn.sort_values("gap", ascending=False)[[c for c in cols if c in stn.columns]]
                 .rename(columns={"station": "สถานี", "n_near_cams": "กล้องใกล้",
                                  "n_far_cams": "กล้องไกล", "mean_pct_near": "% เพิ่ม (ใกล้)",
                                  "mean_pct_far": "% เพิ่ม (ไกล)", "gap": "ส่วนต่าง"}),
                 hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="%+.1f")
                                for c in ["% เพิ่ม (ใกล้)", "% เพิ่ม (ไกล)", "ส่วนต่าง"]})
    if "min_cams_rule" in stn.columns and (stn["min_cams_rule"] == 1).any():
        st.warning("ตารางนี้ใช้เกณฑ์ขั้นต่ำ 1 กล้องต่อกลุ่ม (เกณฑ์ 2 กล้องไม่มีสถานีผ่าน) ตัวเลขแกว่งได้มาก")
    st.caption("ข้อจำกัด: มีกล้องรอบแต่ละสถานีไม่กี่ตัว และข้อมูลภาพมีแค่ 7 วัน (25–31 ส.ค. 2026)")
