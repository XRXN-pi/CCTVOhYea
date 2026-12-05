"""Dashboard หัวข้อ K: ฝนตกแล้ว คนแถวสถานีหันไปรถไฟฟ้าไหม

Run from the project root:
  streamlit run dashboard/app.py          # reads data/processed (override with DATA_DIR)
Open a page directly with ?page=1 … ?page=4
"""
import os
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(os.environ.get("DATA_DIR", "data/processed"))
CUTS = [300, 500, 800]
MAIN = {"cut_m": 500, "rain_mm": 0.5, "sat_pct": 90}   # main settings from config.yaml
NA = "N/A"

BLUE, RED, GREY, INK = "#2b6cb0", "#c0392b", "#a0a4ab", "#1f2933"
GROUP_COLORS = {"ใกล้สถานี": BLUE, "ไกลสถานี": RED}
LEVEL_NAME = {1: "hod+daytype", 2: "hod เท่านั้น", 3: "มัธยฐานแห้งทั้งกล้อง", 0: "ข้อมูลไม่พอ"}
FONT = "Bai Jamjuree, sans-serif"

# file -> (who sends it, what it is for)
FILES = {
    "camera_summary.parquet": ("ณัชณิชา", "% รถเพิ่มรายกล้อง"),
    "sensitivity.csv": ("ณัชณิชา", "ค่า Δ และช่วงความเชื่อมั่น"),
    "station_insight.csv": ("ณัชณิชา", "อันดับรายสถานี"),
    "ridership_check.csv": ("ณัชณิชา", "สรุปผู้โดยสารวันฝน/แห้ง"),
    "daily_ridership.parquet": ("ไอริณ", "ผู้โดยสารรายวัน"),
}
PAGES = {
    "1": ("แผนที่กล้อง", "ฝนตกแล้ว กล้องไหนรถเพิ่มมากที่สุด"),
    "2": ("ใกล้ vs ไกลสถานี", "ฝนตกแล้ว ถนนใกล้หรือไกลสถานีรถเพิ่มมากกว่ากัน"),
    "3": ("ผู้โดยสาร", "วันฝนตกกับวันแห้ง ผู้โดยสารรถไฟฟ้าต่างกันไหม"),
    "4": ("รายสถานี", "สถานีไหนควรเตรียมรับคนเพิ่มเมื่อพยากรณ์ว่าฝนจะตก"),
}

st.set_page_config(page_title="ฝนตกแล้ว คนหันไปรถไฟฟ้าไหม", page_icon="🌧️", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bai+Jamjuree:wght@400;500;600;700&display=swap');
.stApp, .stApp *:not(code):not(pre):not([data-testid="stIconMaterial"]):not([class*="material"]) { font-family: 'Bai Jamjuree', sans-serif !important; }
.block-container { padding-top: 3.5rem; max-width: 1280px; }
h1, h2, h3 { letter-spacing: -0.01em; }
.hero-kicker { font-size: .8rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; opacity: .6; }
.hero-title { font-size: 2rem; font-weight: 700; line-height: 1.25; margin: .15rem 0 .35rem; }
.hero-sub { opacity: .75; margin-bottom: .8rem; }
.chips { display: flex; flex-wrap: wrap; gap: .4rem; margin: .2rem 0 1rem; }
.chip { font-size: .78rem; padding: .18rem .6rem; border-radius: 999px; border: 1px solid rgba(128,128,128,.3); }
.chip.ok { background: rgba(46,160,67,.12); border-color: rgba(46,160,67,.35); }
.chip.na { background: rgba(128,128,128,.10); opacity: .8; }
.kpi { border: 1px solid rgba(128,128,128,.22); border-radius: 14px; padding: .9rem 1rem; height: 100%; }
.kpi .lbl { font-size: .82rem; opacity: .7; }
.kpi .val { font-size: 1.85rem; font-weight: 700; line-height: 1.2; margin-top: .15rem; }
.kpi .val.na { opacity: .35; }
.kpi .sub { font-size: .75rem; opacity: .6; margin-top: .2rem; }
.empty { border: 1.5px dashed rgba(128,128,128,.35); border-radius: 14px; padding: 1.1rem 1.2rem; margin: .6rem 0 1rem; }
.empty .t { font-weight: 600; }
.empty .d { font-size: .85rem; opacity: .7; margin-top: .2rem; }
.verdict { border-radius: 12px; padding: .75rem 1rem; margin: .8rem 0 .4rem; font-weight: 600; }
.verdict.pos { background: rgba(192,57,43,.10); border-left: 4px solid #c0392b; }
.verdict.neg { background: rgba(43,108,176,.10); border-left: 4px solid #2b6cb0; }
.verdict.flat { background: rgba(128,128,128,.10); border-left: 4px solid #a0a4ab; }
.legend { display: flex; flex-wrap: wrap; gap: 1rem; font-size: .82rem; opacity: .85; margin: .2rem 0 .5rem; }
.legend span::before { content: ""; display: inline-block; width: .7rem; height: .7rem; border-radius: 50%;
  margin-right: .35rem; vertical-align: -1px; background: var(--c); }
.rank { border: 1px solid rgba(128,128,128,.22); border-radius: 14px; padding: .9rem 1rem; }
.rank .n { font-size: .8rem; font-weight: 600; opacity: .55; }
.rank .s { font-size: 1.15rem; font-weight: 600; margin: .1rem 0; }
.rank .g { font-size: 1.5rem; font-weight: 700; color: #c0392b; }
.rank.na .s, .rank.na .g { opacity: .35; color: inherit; }
.note { font-size: .8rem; opacity: .6; margin-top: .4rem; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- data
def cctv_info_path() -> Path:
    try:
        import yaml
        with open("config.yaml", encoding="utf-8") as f:
            return Path(yaml.safe_load(f)["cctv_info_path"])
    except Exception:
        return Path("data/raw/100_cameras/cctv_info.csv")


def base_cameras() -> pd.DataFrame | None:
    """Camera positions from the course file, used before camera_summary exists."""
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
    return (cam, daily, opt_csv("sensitivity.csv"), opt_csv("station_insight.csv"),
            opt_csv("ridership_check.csv"))


# ---------------------------------------------------------------- ui helpers
def fmt(x, spec="+.1f", suffix=""):
    return NA if x is None or pd.isna(x) else f"{x:{spec}}{suffix}"


def kpi(col, label, value, sub=""):
    cls = "val na" if value == NA else "val"
    col.markdown(f'<div class="kpi"><div class="lbl">{escape(label)}</div>'
                 f'<div class="{cls}">{escape(str(value))}</div>'
                 f'<div class="sub">{escape(sub)}</div></div>', unsafe_allow_html=True)


def kpis(items):
    for col, item in zip(st.columns(len(items)), items):
        kpi(col, *item)


def empty(what, files):
    who = " · ".join(f"<code>{f}</code> จาก {FILES[f][0]}" for f in files)
    st.markdown(f'<div class="empty"><div class="t">{NA} — ยังไม่มีข้อมูล{escape(what)}</div>'
                f'<div class="d">รอไฟล์ {who}</div></div>', unsafe_allow_html=True)


def note(text):
    st.markdown(f'<div class="note">{text}</div>', unsafe_allow_html=True)


def style(fig, height=380):
    fig.update_layout(height=height, font_family=FONT, margin=dict(l=10, r=10, t=50, b=10),
                      title_font_size=15, legend_title_text="",
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right"))
    return fig


def verdict(lo, hi):
    if pd.isna(lo) or pd.isna(hi):
        return "flat", "คำนวณไม่ได้ (ข้อมูลไม่พอ)"
    if lo > 0:
        return "pos", "สอดคล้องกับสมมติฐาน: ฝนตกแล้วถนนไกลสถานีรถเพิ่มมากกว่า"
    if hi < 0:
        return "neg", "กลับทิศจากสมมติฐาน: ถนนใกล้สถานีรถเพิ่มมากกว่า"
    return "flat", "ยังไม่พบความต่างที่ชัดเจน (ช่วงความเชื่อมั่นคร่อม 0)"


# ---------------------------------------------------------------- load
cam_all, daily, sens, stn, rider_chk = load(str(DATA))
have = {f: (DATA / f).exists() for f in FILES}
if cam_all is None:
    st.error(f"ไม่พบ `{DATA}/camera_summary.parquet` และ `{cctv_info_path()}` จึงไม่มีตำแหน่งกล้องให้แสดง")
    st.stop()

# ---------------------------------------------------------------- header + nav
qp = st.query_params.get("page", "1")
qp = qp if qp in PAGES else "1"
st.markdown('<div class="hero-kicker">Bangkok CCTV · Rain × Rail</div>'
            '<div class="hero-title">ฝนตกแล้ว คนแถวสถานีหันไปใช้รถไฟฟ้าไหม</div>'
            '<div class="hero-sub">เทียบรถบนถนนตอนฝนตกกับตอนแห้ง จากกล้อง CCTV 100 ตัว (25–31 ส.ค. 2026) '
            'ถ้าถนนใกล้สถานีรถเพิ่มน้อยกว่าถนนไกลสถานี แปลว่าคนแถวนั้นน่าจะหันไปขึ้นรถไฟฟ้า</div>',
            unsafe_allow_html=True)
chips = "".join(f'<span class="chip {"ok" if ok else "na"}">{"✓" if ok else NA} {escape(FILES[f][1])}</span>'
                for f, ok in have.items())
st.markdown(f'<div class="chips">{chips}</div>', unsafe_allow_html=True)

page = st.segmented_control("หน้า", list(PAGES), default=qp, label_visibility="collapsed",
                            format_func=lambda k: f"{k}  {PAGES[k][0]}") or qp
st.query_params["page"] = page
st.subheader(PAGES[page][1])

# filters only exist where they apply (pages 1–2)
cut, road = MAIN["cut_m"], "ทั้งหมด"
rain_mm, sat_pct = MAIN["rain_mm"], MAIN["sat_pct"]
if page in ("1", "2"):
    f1, f2, f3 = st.columns([2, 2, 1], vertical_alignment="bottom")
    cut = f1.segmented_control("นับว่า 'ใกล้สถานี' เมื่อห่างไม่เกิน", CUTS, default=MAIN["cut_m"],
                               format_func=lambda v: f"{v} ม.") or MAIN["cut_m"]
    road = f2.selectbox("ประเภทถนน", ["ทั้งหมด", "ถนนหลัก", "ถนนรอง"])
    if page == "2":
        with f3.popover("เกณฑ์อื่น", use_container_width=True):
            rain_opts = sorted(sens["rain_mm"].unique()) if sens is not None else [MAIN["rain_mm"]]
            sat_opts = sorted(sens["sat_pct"].unique()) if sens is not None else [MAIN["sat_pct"]]
            rain_mm = st.selectbox("ฝนตก ≥ (มม./ชม.)", rain_opts,
                                   index=rain_opts.index(MAIN["rain_mm"]) if MAIN["rain_mm"] in rain_opts else 0)
            sat_pct = st.selectbox("ตัดชั่วโมงรถติดเต็ม ≥ เปอร์เซ็นไทล์", sat_opts,
                                   index=sat_opts.index(MAIN["sat_pct"]) if MAIN["sat_pct"] in sat_opts else 0)
            st.caption("มีผลกับตัวเลข Δ และกราฟ Δ ตามระยะเท่านั้น")

cam = cam_all.copy()
cam["near"] = cam["dist_m"] <= cut
cam["กลุ่ม"] = np.where(cam["near"], "ใกล้สถานี", "ไกลสถานี")
if road != "ทั้งหมด":
    cam = cam[cam["road_type"] == road]
valid = cam[cam["pct"].notna()]


def sens_row(cut_m, road_name, rain, sat):
    if sens is None or road_name is None:
        return None
    r = sens[(sens["cut_m"] == cut_m) & (sens["road"] == road_name) &
             np.isclose(sens["rain_mm"], rain) & (sens["sat_pct"] == sat)]
    return None if r.empty else r.iloc[0]


# ---------------------------------------------------------------- page 1: map
if page == "1":
    has_dist = cam["dist_m"].notna().any()
    kpis([
        ("กล้องที่แสดง", f"{len(cam)}", "จากทั้งหมด 100 ตัว"),
        ("คำนวณ % ได้", f"{len(valid)}" if len(valid) else NA, "มีชั่วโมงฝนจับคู่ ≥ 3"),
        ("ใกล้สถานี", f"{int(cam['near'].sum())}" if has_dist else NA, f"ห่าง ≤ {cut} ม."),
        ("รถเพิ่มตอนฝน (มัธยฐาน)", fmt(valid["pct"].median() if len(valid) else None, suffix="%"),
         "เทียบกับชั่วโมงแห้งของกล้องเดียวกัน"),
    ])
    if not len(valid):
        empty(" % รถที่เพิ่มตอนฝนของแต่ละกล้อง จุดบนแผนที่จึงเป็นสีเทา", ["camera_summary.parquet"])

    st.markdown(f'<div class="legend"><span style="--c:{RED}">รถเพิ่มมากตอนฝน</span>'
                f'<span style="--c:{BLUE}">เพิ่มน้อยหรือลดลง</span>'
                f'<span style="--c:{GREY}">ข้อมูลไม่พอ</span>'
                f'<span style="--c:{INK}">สถานีรถไฟฟ้า</span></div>', unsafe_allow_html=True)

    lim = float(np.nanpercentile(np.abs(valid["pct"]), 95)) if len(valid) else 1.0
    m = cam.assign(tip=cam.apply(
        lambda r: f"<b>กล้อง {r.camera_id}</b><br>สถานีใกล้สุด: {r.nearest_station} "
                  f"({fmt(r.dist_m, ',.0f', ' ม.')})<br>{r.road_type}<br>"
                  f"รถเพิ่มตอนฝน: <b>{fmt(r.pct, suffix='%')}</b>", axis=1))
    fig = go.Figure()
    nan = m[m["pct"].isna()]
    fig.add_trace(go.Scattermap(lat=nan["lat"], lon=nan["lon"], mode="markers",
                                marker=dict(size=10, color=GREY, opacity=.85),
                                hovertext=nan["tip"], hoverinfo="text"))
    ok = m[m["pct"].notna()]
    fig.add_trace(go.Scattermap(
        lat=ok["lat"], lon=ok["lon"], mode="markers", hovertext=ok["tip"], hoverinfo="text",
        marker=dict(size=13, color=ok["pct"], colorscale="RdBu_r", cmin=-lim, cmax=lim, opacity=.95,
                    colorbar=dict(title="% เพิ่ม", thickness=12, len=.6))))
    if stn is not None and len(stn):
        fig.add_trace(go.Scattermap(lat=stn["lat"], lon=stn["lon"], mode="markers",
                                    marker=dict(size=7, color=INK),
                                    hovertext=stn["station"], hoverinfo="text"))
    fig.update_layout(map=dict(style="carto-positron", zoom=11,
                               center=dict(lat=cam_all["lat"].mean(), lon=cam_all["lon"].mean())),
                      height=560, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      font_family=FONT, hoverlabel=dict(font_family=FONT))
    st.plotly_chart(fig, width="stretch")

    with st.expander(f"ตารางกล้อง ({len(cam)} ตัว)"):
        show = cam[["camera_id", "nearest_station", "dist_m", "road_type", "pct", "match_level"]].copy()
        show["match_level"] = show["match_level"].map(LEVEL_NAME)
        st.dataframe(show.sort_values("pct", ascending=False), hide_index=True, width="stretch",
                     column_config={
                         "camera_id": "กล้อง", "nearest_station": "สถานีใกล้สุด",
                         "dist_m": st.column_config.NumberColumn("ระยะ (ม.)", format="%.0f"),
                         "road_type": "ถนน",
                         "pct": st.column_config.NumberColumn("% เพิ่มตอนฝน", format="%+.1f%%"),
                         "match_level": "ฐานเทียบที่ใช้"})

# ---------------------------------------------------------------- page 2: near vs far
elif page == "2":
    road_key = road if road != "ถนนรอง" else None
    r = sens_row(cut, road_key, rain_mm, sat_pct)
    if r is None:
        kpis([("ส่วนต่าง Δ (ไกล − ใกล้)", NA, "หน่วย: จุด %"), ("ช่วงความเชื่อมั่น 95%", NA, "bootstrap ระดับกล้อง"),
              ("p-value", NA, "Mann–Whitney"), ("กล้อง ใกล้ / ไกล", NA, f"แบ่งที่ {cut} ม.")])
        if sens is None:
            empty("ค่า Δ, ช่วงความเชื่อมั่น และ p-value", ["sensitivity.csv"])
        else:
            st.info("ค่า Δ คำนวณไว้เฉพาะ 'ทั้งหมด' และ 'ถนนหลัก' เลือกประเภทถนนอื่นเพื่อดูตัวเลข")
    else:
        kpis([("ส่วนต่าง Δ (ไกล − ใกล้)", f"{r['delta']:+.1f}", "หน่วย: จุด %"),
              ("ช่วงความเชื่อมั่น 95%", f"{r['ci_lo']:+.1f} ถึง {r['ci_hi']:+.1f}", "bootstrap ระดับกล้อง"),
              ("p-value", f"{r['p_value']:.3f}", "Mann–Whitney"),
              ("กล้อง ใกล้ / ไกล", f"{int(r['n_near'])} / {int(r['n_far'])}", f"แบ่งที่ {cut} ม.")])
        cls, text = verdict(r["ci_lo"], r["ci_hi"])
        st.markdown(f'<div class="verdict {cls}">{escape(text)}</div>', unsafe_allow_html=True)

    if not len(valid):
        empty("กราฟเทียบกล้องใกล้กับไกลสถานี", ["camera_summary.parquet"])
    else:
        left, right = st.columns(2)
        fig = px.box(valid, x="กลุ่ม", y="pct", points="all", color="กลุ่ม",
                     color_discrete_map=GROUP_COLORS,
                     category_orders={"กลุ่ม": ["ใกล้สถานี", "ไกลสถานี"]},
                     hover_data={"camera_id": True, "dist_m": ":.0f", "กลุ่ม": False},
                     labels={"กลุ่ม": "", "pct": "% รถเพิ่มตอนฝน"}, title="แต่ละจุด = กล้อง 1 ตัว")
        fig.add_hline(y=0, line_dash="dot", line_color=GREY)
        left.plotly_chart(style(fig).update_layout(showlegend=False), width="stretch")
        fig = px.scatter(valid, x="dist_m", y="pct", color="กลุ่ม", color_discrete_map=GROUP_COLORS,
                         hover_data=["camera_id", "nearest_station"],
                         labels={"dist_m": "ระยะถึงสถานีใกล้สุด (ม.)", "pct": "% รถเพิ่มตอนฝน"},
                         title="ยิ่งไกลสถานี รถยิ่งเพิ่มไหม")
        fig.add_vline(x=cut, line_dash="dash", line_color=GREY, annotation_text=f"{cut} ม.")
        fig.add_hline(y=0, line_dash="dot", line_color=GREY)
        right.plotly_chart(style(fig), width="stretch")

    s = (sens[(sens["road"] == road_key) & np.isclose(sens["rain_mm"], rain_mm) &
              (sens["sat_pct"] == sat_pct)].sort_values("cut_m")
         if sens is not None and road_key else pd.DataFrame())
    if len(s):
        fig = go.Figure(go.Scatter(
            x=s["cut_m"], y=s["delta"], mode="markers+lines", line=dict(color=RED),
            error_y=dict(type="data", symmetric=False, color=RED,
                         array=s["ci_hi"] - s["delta"], arrayminus=s["delta"] - s["ci_lo"]),
            marker=dict(size=11, color=RED)))
        fig.add_hline(y=0, line_dash="dot", line_color=GREY)
        fig.update_layout(title="ผลยังอยู่ไหมเมื่อเปลี่ยนระยะ 'ใกล้สถานี' (เส้นตั้ง = ช่วงความเชื่อมั่น 95%)",
                          xaxis=dict(title="ระยะ (ม.)", tickvals=CUTS), yaxis_title="Δ (จุด %)")
        st.plotly_chart(style(fig, 320), width="stretch")

    note("% เพิ่มของกล้อง = เทียบชั่วโมงฝนกับชั่วโมงแห้งของกล้องตัวเองที่ชั่วโมงและประเภทวันเดียวกัน · "
         "Δ เป็นบวกและช่วงไม่คร่อม 0 = สอดคล้องกับว่าคนแถวสถานีหันไปรถไฟฟ้า · เป็นความสัมพันธ์ ไม่ใช่เหตุและผล")

# ---------------------------------------------------------------- page 3: ridership
elif page == "3":
    if daily is None:
        kpis([("สายที่ใช้", NA, ""), ("วันฝนตก", NA, "ฝน ≥ 0.5 มม. อย่างน้อย 3 ชม."),
              ("ผู้โดยสารวันฝน เทียบวันแห้ง", NA, "วันทำงาน")])
        empty("ผู้โดยสารรถไฟฟ้ารายวัน", ["daily_ridership.parquet"])
        st.stop()

    lines = sorted(daily["line"].unique())
    excluded = [l for l in ["SRT", "Red Line"] if l in lines]
    pick = st.multiselect("สาย", lines, default=[l for l in lines if l not in excluded])
    d = daily[daily["line"].isin(pick)]
    wk = d[d["daytype"] == "weekday"].groupby("is_rain_day")["passengers"].mean()
    diff = (wk.get(1) / wk.get(0) - 1) * 100 if {0, 1} <= set(wk.index) else None
    kpis([("สายที่ใช้", f"{len(pick)}", ", ".join(excluded) and f"ไม่รวม {', '.join(excluded)}"),
          ("วันฝนตก", f"{d.drop_duplicates('date')['is_rain_day'].sum()}",
           f"จาก {d['date'].nunique()} วัน"),
          ("ผู้โดยสารวันฝน เทียบวันแห้ง", fmt(diff, suffix="%"), "วันทำงาน, ทุกสายที่เลือกรวมกัน")])

    g = d.groupby(["line", "daytype", "is_rain_day"], as_index=False)["passengers"].mean()
    g["สภาพวัน"] = g["is_rain_day"].map({1: "วันฝนตก", 0: "วันแห้ง"})
    g["ประเภทวัน"] = g["daytype"].map({"weekday": "วันทำงาน", "weekend": "วันหยุด"})
    fig = px.bar(g, x="line", y="passengers", color="สภาพวัน", barmode="group", facet_col="ประเภทวัน",
                 color_discrete_map={"วันฝนตก": BLUE, "วันแห้ง": "#e8a87c"},
                 labels={"line": "", "passengers": "ผู้โดยสารเฉลี่ยต่อวัน"},
                 title="ผู้โดยสารเฉลี่ยต่อวัน แยกสาย")
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    st.plotly_chart(style(fig), width="stretch")

    if rider_chk is None:
        empty("ตารางสรุปผู้โดยสารวันฝนเทียบวันแห้ง", ["ridership_check.csv"])
    else:
        t = rider_chk[rider_chk["line"].isin(pick)].copy()
        t["diff"] = (t["ratio"] - 1) * 100
        t["daytype"] = t["daytype"].map({"weekday": "วันทำงาน", "weekend": "วันหยุด"})
        st.dataframe(t[["line", "daytype", "n_rain", "n_dry", "diff", "interpretable"]],
                     hide_index=True, width="stretch",
                     column_config={"line": "สาย", "daytype": "ประเภทวัน", "n_rain": "วันฝน",
                                    "n_dry": "วันแห้ง",
                                    "diff": st.column_config.NumberColumn("ต่างจากวันแห้ง", format="%+.1f%%"),
                                    "interpretable": st.column_config.CheckboxColumn("จำนวนวันพอทดสอบ")})

    ts = d.groupby("date", as_index=False).agg(passengers=("passengers", "sum"), rain=("is_rain_day", "max"))
    fig = px.line(ts, x="date", y="passengers", labels={"date": "", "passengers": "ผู้โดยสารรวม"},
                  title="ผู้โดยสารรวมรายวัน (จุดน้ำเงิน = วันฝนตก)")
    fig.update_traces(line_color=GREY)
    rainy = ts[ts["rain"] == 1]
    fig.add_trace(go.Scatter(x=rainy["date"], y=rainy["passengers"], mode="markers",
                             marker=dict(color=BLUE, size=6), name="วันฝนตก"))
    st.plotly_chart(style(fig, 300), width="stretch")
    note("วันฝนตก = มีชั่วโมงฝน ≥ 0.5 มม. อย่างน้อย 3 ชั่วโมงในช่วง 07–20 น. · เทียบเฉพาะวันประเภทเดียวกัน"
         + (f" · ค่าเริ่มต้นไม่รวม {', '.join(excluded)} เพราะไม่ใช่รถไฟฟ้าในเขตที่กล้องอยู่" if excluded else ""))

# ---------------------------------------------------------------- page 4: stations
elif page == "4":
    ranked = (stn.sort_values("gap", ascending=False).reset_index(drop=True)
              if stn is not None and len(stn) else None)
    cols = st.columns(3)
    for i, col in enumerate(cols):
        if ranked is not None and i < len(ranked):
            row = ranked.iloc[i]
            col.markdown(f'<div class="rank"><div class="n">อันดับ {i + 1}</div>'
                         f'<div class="s">{escape(str(row["station"]))}</div>'
                         f'<div class="g">{row["gap"]:+.1f}</div>'
                         f'<div class="sub note">ส่วนต่าง % เพิ่ม (ไกล − ใกล้) · กล้องใกล้ {int(row["n_near_cams"])} ตัว</div>'
                         f'</div>', unsafe_allow_html=True)
        else:
            col.markdown(f'<div class="rank na"><div class="n">อันดับ {i + 1}</div>'
                         f'<div class="s">{NA}</div><div class="g">{NA}</div>'
                         f'<div class="sub note">ส่วนต่าง % เพิ่ม (ไกล − ใกล้)</div></div>',
                         unsafe_allow_html=True)

    if stn is None:
        empty("อันดับสถานี", ["station_insight.csv"])
        st.stop()
    if stn.empty:
        st.info(f"{NA} — ไม่มีสถานีที่มีกล้องทั้งใกล้และไกลพอให้เทียบ")
        st.stop()

    top = stn.sort_values("gap", ascending=True)
    fig = px.bar(top, x="gap", y="station", orientation="h",
                 color=np.where(top["gap"] > 0, "ไกล > ใกล้", "ไกล ≤ ใกล้"),
                 color_discrete_map={"ไกล > ใกล้": RED, "ไกล ≤ ใกล้": BLUE},
                 labels={"station": "", "gap": "ส่วนต่าง % เพิ่ม (ไกล − ใกล้)", "color": ""},
                 hover_data={"n_near_cams": True, "n_far_cams": True}, title="ทุกสถานีที่มีกล้องพอเทียบ")
    st.plotly_chart(style(fig, max(320, 34 * len(top) + 80)), width="stretch")

    keep = [c for c in ["station", "n_near_cams", "n_far_cams", "mean_pct_near", "mean_pct_far", "gap"]
            if c in stn.columns]
    pct = lambda name: st.column_config.NumberColumn(name, format="%+.1f")
    st.dataframe(ranked[keep], hide_index=True, width="stretch",
                 column_config={"station": "สถานี", "n_near_cams": "กล้องใกล้", "n_far_cams": "กล้องไกล",
                                "mean_pct_near": pct("% เพิ่ม (ใกล้)"), "mean_pct_far": pct("% เพิ่ม (ไกล)"),
                                "gap": pct("ส่วนต่าง")})
    if "min_cams_rule" in stn.columns and (stn["min_cams_rule"] == 1).any():
        st.warning("ตารางนี้ใช้เกณฑ์ขั้นต่ำ 1 กล้องต่อกลุ่ม (เกณฑ์ 2 กล้องไม่มีสถานีผ่าน) ตัวเลขแกว่งได้มาก")
    note("ส่วนต่างสูง = ถนนรอบสถานีรถเพิ่มน้อยกว่าถนนที่ไกลออกไป → ควรเพิ่มความถี่รถช่วงฝนตก · "
         "ใช้ค่าหลัก (ใกล้ ≤ 500 ม., ไกล 500–2,000 ม.) · ข้อจำกัด: กล้องต่อสถานีมีไม่กี่ตัว และข้อมูลมีแค่ 7 วัน")
