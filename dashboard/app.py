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

# the editorial look needs a fixed light base; dark panels are styled by hand below
st._config.set_option("theme.base", "light")
st._config.set_option("theme.primaryColor", "#151515")

DATA = Path(os.environ.get("DATA_DIR", "data/processed"))
CUTS = [300, 500, 800]
MAIN = {"cut_m": 500, "rain_mm": 0.5, "sat_pct": 90}   # main settings from config.yaml
NA = "N/A"

# palette: warm paper by day, dark panels for the city at night
PAPER, INK, MUTED = "#f1efe9", "#151515", "#6d6a63"
PANEL, PANEL_INK, PANEL_MUTED = "#121417", "#ebe8e1", "#8b8f96"
DUSK, RAIN = "#e8794a", "#6fa8ff"
RED, BLUE, GREY = "#ff6b57", "#5aa9ff", "#5d636b"
GROUP_COLORS = {"ใกล้สถานี": BLUE, "ไกลสถานี": RED}
LEVEL_NAME = {1: "hod+daytype", 2: "hod เท่านั้น", 3: "มัธยฐานแห้งทั้งกล้อง", 0: "ข้อมูลไม่พอ"}
BODY, SERIF, MONO = "Bai Jamjuree", "Noto Serif Thai", "JetBrains Mono"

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
    "2": ("ใกล้ vs ไกลสถานี", "ถนนใกล้หรือไกลสถานี รถเพิ่มมากกว่ากัน"),
    "3": ("ผู้โดยสาร", "วันฝนตกกับวันแห้ง ผู้โดยสารต่างกันไหม"),
    "4": ("รายสถานี", "สถานีไหนควรเตรียมรับคนเพิ่มเมื่อฝนจะตก"),
}

st.set_page_config(page_title="ฝนตกแล้ว คนหันไปรถไฟฟ้าไหม", page_icon="🌧️", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bai+Jamjuree:wght@300;400;500;600;700&family=Noto+Serif+Thai:wght@300;400;500&family=JetBrains+Mono:wght@400;500&display=swap');
.stApp :where(*:not(code):not(pre):not([data-testid="stIconMaterial"]):not([class*="material"])) {{
  font-family: '{BODY}', sans-serif !important; }}
.stApp {{ background: {PAPER}; color: {INK}; }}
[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 2.2rem; max-width: 1240px; }}

.serif, .serif * {{ font-family: '{SERIF}', serif !important; font-weight: 300; letter-spacing: -0.02em; }}
.mono, .mono * {{ font-family: '{MONO}', monospace !important; font-size: .68rem; letter-spacing: .12em;
  text-transform: uppercase; color: {MUTED}; }}

/* hero */
.hero {{ position: relative; border-radius: 22px; overflow: hidden; height: 360px; margin-bottom: 1.4rem; }}
.hero svg {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
.hero .copy {{ position: absolute; left: 2.2rem; bottom: 2rem; right: 2.2rem; color: #fff; }}
.hero .copy .mono {{ color: rgba(255,255,255,.7); }}
.hero h1 {{ font-family: '{SERIF}', serif !important; font-weight: 300; font-size: 2.9rem; line-height: 1.12;
  letter-spacing: -0.03em; margin: .5rem 0 .6rem; color: #fff; padding: 0; max-width: 760px; }}
.hero h1 em {{ font-style: normal; color: rgba(255,255,255,.55); }}
.hero p {{ max-width: 620px; color: rgba(255,255,255,.78); font-size: .95rem; margin: 0; }}
.rain line {{ stroke: rgba(190,215,255,.35); stroke-width: 1; animation: fall 1.1s linear infinite; }}
@keyframes fall {{ from {{ transform: translate(0,-40px); }} to {{ transform: translate(-14px,60px); }} }}

/* status strip */
.status {{ display: flex; flex-wrap: wrap; gap: .5rem 1.4rem; margin: 0 0 1.4rem; align-items: center; }}
.status .it {{ font-family: '{MONO}', monospace !important; font-size: .68rem; letter-spacing: .1em;
  text-transform: uppercase; color: {MUTED}; }}
.status .it b {{ display: inline-block; width: .5rem; height: .5rem; border-radius: 50%; margin-right: .45rem;
  background: #c9c5bb; }}
.status .it.ok b {{ background: #2e9e5b; }}
.status .it.ok {{ color: {INK}; }}

/* section heading */
.sec {{ display: flex; align-items: baseline; justify-content: space-between; gap: 1rem;
  border-top: 1px solid rgba(21,21,21,.14); padding-top: 1rem; margin: 1.2rem 0 1rem; }}
.sec h2 {{ font-family: '{SERIF}', serif !important; font-weight: 300; font-size: 2rem; line-height: 1.2;
  letter-spacing: -0.02em; margin: 0; padding: 0; color: {INK}; }}

/* stats: big serif numbers like an annual report */
.stat {{ padding: .2rem 0 .6rem; border-top: 1px solid rgba(21,21,21,.14); }}
.stat .v {{ font-family: '{SERIF}', serif !important; font-weight: 300; font-size: 2.8rem; line-height: 1.15;
  letter-spacing: -0.03em; color: {INK}; margin-top: .5rem; }}
.stat .v.na {{ color: #bdb8ad; }}
.stat .s {{ font-size: .8rem; color: {MUTED}; margin-top: .1rem; }}

/* dark product panels */
[class*="st-key-panel"] {{ background: {PANEL}; border-radius: 20px; padding: 1.1rem 1.2rem 1rem; color: {PANEL_INK}; }}
[class*="st-key-panel"] .mono, [class*="st-key-panel"] .mono * {{ color: {PANEL_MUTED}; }}
[class*="st-key-panel"] p, [class*="st-key-panel"] span {{ color: {PANEL_INK}; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 1.1rem; margin: .1rem 0 .3rem; }}
.legend span::before {{ content: ""; display: inline-block; width: .55rem; height: .55rem; border-radius: 50%;
  margin-right: .4rem; background: var(--c); }}

/* empty state, verdict, ranks */
.empty {{ border: 1px dashed rgba(21,21,21,.28); border-radius: 16px; padding: 1rem 1.2rem; margin: .4rem 0 1rem;
  background: rgba(255,255,255,.35); }}
.empty .t {{ font-family: '{SERIF}', serif !important; font-size: 1.15rem; font-weight: 300; }}
.empty .d {{ font-size: .82rem; color: {MUTED}; margin-top: .25rem; }}
.verdict {{ border-radius: 16px; padding: 1rem 1.2rem; margin: .2rem 0 1rem; color: #fff; }}
.verdict .serif {{ font-size: 1.35rem; line-height: 1.3; }}
.verdict.pos {{ background: linear-gradient(120deg, #2a1712, #6b2a1d); }}
.verdict.neg {{ background: linear-gradient(120deg, #101b2b, #1d3f6b); }}
.verdict.flat {{ background: linear-gradient(120deg, #1a1b1e, #3a3c40); }}
.verdict .mono {{ color: rgba(255,255,255,.6); }}
.rank {{ border-top: 1px solid rgba(21,21,21,.14); padding: .3rem 0 .2rem; }}
.rank .s {{ font-size: 1.05rem; font-weight: 500; margin-top: .6rem; }}
.rank .g {{ font-family: '{SERIF}', serif !important; font-weight: 300; font-size: 3rem; line-height: 1.1;
  letter-spacing: -0.03em; color: {INK}; }}
.rank.na .s, .rank.na .g {{ color: #bdb8ad; }}
.note {{ font-size: .78rem; color: {MUTED}; margin-top: .6rem; max-width: 900px; }}

/* widgets: segmented controls as dark pills */
button[data-variant="segmented_control"] {{ border-radius: 999px !important; border-color: rgba(21,21,21,.18) !important;
  background: transparent !important; padding: .25rem .95rem !important; }}
button[data-variant="segmented_control"][aria-checked="true"] {{ background: {INK} !important; border-color: {INK} !important; }}
button[data-variant="segmented_control"][aria-checked="true"] p {{ color: #fff !important; }}
[data-testid="stButtonGroup"] > div {{ gap: .35rem; }}
[data-testid="stWidgetLabel"] p {{ font-family: '{MONO}', monospace !important; font-size: .66rem !important;
  letter-spacing: .1em; text-transform: uppercase; color: {MUTED} !important; }}
[data-testid="stExpander"] details {{ border-radius: 14px; border-color: rgba(21,21,21,.14); background: rgba(255,255,255,.35); }}
[data-baseweb="tag"] {{ background: {INK} !important; border-radius: 999px !important; }}
/* keep widgets on the paper look even when the OS is in dark mode */
button[data-variant="segmented_control"] p {{ color: {INK} !important; }}
[data-baseweb="select"] > div, [data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"],
[data-testid="stPopover"] button, [data-testid="stExpander"] summary {{
  background: #fbfaf7 !important; color: {INK} !important; border-color: rgba(21,21,21,.18) !important; }}
[data-baseweb="select"] *, [data-testid="stSelectbox"] [role="group"] *, [data-testid="stPopover"] button *,
[data-testid="stExpander"] summary * {{ color: {INK} !important; }}
[role="listbox"], [role="listbox"] [role="option"] {{ background: #fbfaf7 !important; color: {INK} !important; }}
[role="listbox"] [role="option"][data-focused="true"], [role="listbox"] [role="option"]:hover {{ background: #ebe8e1 !important; }}
[data-tag] {{ background: {INK} !important; border-radius: 999px !important; }}
[data-baseweb="tag"] *, [data-tag], [data-tag] * {{ color: #fff !important; }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li {{ background: #fbfaf7 !important; color: {INK} !important; }}
[data-testid="stPopoverBody"] {{ background: #fbfaf7 !important; color: {INK} !important; }}
[data-testid="stCaptionContainer"], [data-testid="stAlert"] * {{ color: {INK} !important; }}
[data-testid="stHeader"] button, [data-testid="stHeader"] * {{ color: {INK} !important; }}
@media (max-width: 760px) {{ .hero {{ height: 420px; }} .hero h1 {{ font-size: 2rem; }} .sec h2 {{ font-size: 1.5rem; }} }}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- hero art
@st.cache_data
def skyline_svg() -> str:
    """Bangkok at dusk in the rain: towers, lit windows, an elevated train line."""
    rng = np.random.default_rng(7)
    W, H, ground = 1200, 360, 300
    parts = [f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" xmlns="http://www.w3.org/2000/svg">',
             '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
             '<stop offset="0" stop-color="#10162a"/><stop offset=".3" stop-color="#3a3556"/>'
             f'<stop offset=".5" stop-color="#9a5a5a"/><stop offset=".62" stop-color="{DUSK}"/>'
             '<stop offset="1" stop-color="#f2b37a"/></linearGradient>'
             '<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset=".35" stop-color="#000" stop-opacity="0"/>'
             '<stop offset="1" stop-color="#000" stop-opacity=".72"/></linearGradient></defs>',
             f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    for layer, (col, hmin, hmax, wmin, wmax) in enumerate(
            [("#3b2f3f", 50, 140, 40, 90), ("#1c1a24", 60, 190, 30, 80), ("#0e0f14", 30, 120, 30, 70)]):
        x = -20
        while x < W:
            w = int(rng.integers(wmin, wmax))
            h = int(rng.integers(hmin, hmax))
            y = ground - h
            parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h + 60}" fill="{col}"/>')
            if layer == 1 and rng.random() < .25:   # a spire on some towers
                parts.append(f'<rect x="{x + w // 2 - 1}" y="{y - 28}" width="2" height="28" fill="{col}"/>')
            if layer > 0:
                for wy in range(y + 8, ground - 6, 11):
                    for wx in range(x + 5, x + w - 5, 9):
                        if rng.random() < (.16 if layer == 1 else .08):
                            parts.append(f'<rect x="{wx}" y="{wy}" width="4" height="5" fill="#ffd28a" '
                                         f'opacity="{rng.uniform(.45, .95):.2f}"/>')
            x += w + int(rng.integers(0, 6))
    # elevated rail: deck, pillars, and a train
    deck = ground - 34
    parts.append(f'<rect x="0" y="{deck}" width="{W}" height="9" fill="#0a0b0e"/>')
    for px_ in range(30, W, 120):
        parts.append(f'<rect x="{px_}" y="{deck + 9}" width="12" height="{H - deck}" fill="#0a0b0e"/>')
    parts.append(f'<g><rect x="690" y="{deck - 22}" width="300" height="20" rx="6" fill="#d9dde3"/>'
                 f'<rect x="690" y="{deck - 13}" width="300" height="4" fill="#2f7d4f"/>'
                 + "".join(f'<rect x="{698 + i * 24}" y="{deck - 19}" width="16" height="6" rx="1" fill="#ffe2a8"/>'
                           for i in range(12)) + '</g>')
    parts.append(f'<rect width="{W}" height="{H}" fill="url(#fade)"/>')
    parts.append('<g class="rain">' + "".join(
        f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x - 7:.0f}" y2="{y + 22:.0f}" '
        f'style="animation-delay:-{rng.uniform(0, 1.1):.2f}s"/>'
        for x, y in zip(rng.uniform(0, W + 40, 170), rng.uniform(-40, H, 170))) + '</g>')
    parts.append('</svg>')
    return "".join(parts)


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
def html(s):
    st.markdown(s, unsafe_allow_html=True)


def fmt(x, spec="+.1f", suffix=""):
    return NA if x is None or pd.isna(x) else f"{x:{spec}}{suffix}"


def stats(items):
    """Row of big serif numbers: (label, value, sub)."""
    for col, (label, value, sub) in zip(st.columns(len(items), gap="large"), items):
        cls = "v na" if value == NA else "v"
        col.markdown(f'<div class="stat"><div class="mono">{escape(label)}</div>'
                     f'<div class="{cls}">{escape(str(value))}</div><div class="s">{escape(sub)}</div></div>',
                     unsafe_allow_html=True)


def empty(what, files):
    who = " · ".join(f"<code>{f}</code> จาก {FILES[f][0]}" for f in files)
    html(f'<div class="empty"><div class="mono">{NA} · รอข้อมูล</div><div class="t">ยังไม่มี{escape(what)}</div>'
         f'<div class="d">รอไฟล์ {who}</div></div>')


def note(text):
    html(f'<div class="note">{text}</div>')


def dark(fig, height=380, title=None):
    """Chart styling for the dark panels."""
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=height, font=dict(family=BODY, color=PANEL_INK, size=12),
                      margin=dict(l=8, r=8, t=46 if title else 16, b=8), legend_title_text="",
                      title=dict(text=title, font=dict(family=SERIF, size=17, color=PANEL_INK)) if title else None,
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right"),
                      hoverlabel=dict(font_family=BODY))
    fig.update_xaxes(gridcolor="rgba(255,255,255,.07)", zerolinecolor="rgba(255,255,255,.15)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.07)", zerolinecolor="rgba(255,255,255,.15)")
    return fig


def chart(fig, where=st):
    where.plotly_chart(fig, width="stretch", theme=None)


def verdict(lo, hi):
    if pd.isna(lo) or pd.isna(hi):
        return "flat", "คำนวณไม่ได้ (ข้อมูลไม่พอ)"
    if lo > 0:
        return "pos", "สอดคล้องกับสมมติฐาน: ฝนตกแล้วถนนไกลสถานีรถเพิ่มมากกว่า"
    if hi < 0:
        return "neg", "กลับทิศจากสมมติฐาน: ถนนใกล้สถานีรถเพิ่มมากกว่า"
    return "flat", "ยังไม่พบความต่างที่ชัดเจน ช่วงความเชื่อมั่นคร่อม 0"


# ---------------------------------------------------------------- load
cam_all, daily, sens, stn, rider_chk = load(str(DATA))
have = {f: (DATA / f).exists() for f in FILES}
if cam_all is None:
    st.error(f"ไม่พบ `{DATA}/camera_summary.parquet` และ `{cctv_info_path()}` จึงไม่มีตำแหน่งกล้องให้แสดง")
    st.stop()

# ---------------------------------------------------------------- hero + nav
html(f'<div class="hero">{skyline_svg()}<div class="copy">'
     '<div class="mono">Bangkok CCTV &nbsp;·&nbsp; Rain × Rail &nbsp;·&nbsp; 25–31 Aug 2026</div>'
     '<h1>ฝนตกแล้ว คนแถวสถานี<br><em>หันไปใช้รถไฟฟ้าไหม</em></h1>'
     '<p>เทียบรถบนถนนตอนฝนตกกับตอนแห้งจากกล้อง CCTV 100 ตัว ถ้าถนนใกล้สถานีรถเพิ่มน้อยกว่าถนนไกลสถานี '
     'แปลว่าคนแถวนั้นน่าจะหันไปขึ้นรถไฟฟ้า</p></div></div>')
html('<div class="status">' + "".join(
    f'<span class="it {"ok" if ok else ""}"><b></b>{escape(FILES[f][1])} · {"พร้อม" if ok else NA}</span>'
    for f, ok in have.items()) + '</div>')

qp = st.query_params.get("page", "1")
qp = qp if qp in PAGES else "1"
page = st.segmented_control("หน้า", list(PAGES), default=qp, label_visibility="collapsed",
                            format_func=lambda k: f"0{k}  {PAGES[k][0]}") or qp
st.query_params["page"] = page
html(f'<div class="sec"><h2>{escape(PAGES[page][1])}</h2><span class="mono">0{page} / 04</span></div>')

# filters only exist where they apply (pages 1–2)
cut, road = MAIN["cut_m"], "ทั้งหมด"
rain_mm, sat_pct = MAIN["rain_mm"], MAIN["sat_pct"]
if page in ("1", "2"):
    f1, f2, f3 = st.columns([2, 2, 1], vertical_alignment="bottom")
    cut = f1.segmented_control("ใกล้สถานี = ห่างไม่เกิน", CUTS, default=MAIN["cut_m"],
                               format_func=lambda v: f"{v} ม.") or MAIN["cut_m"]
    road = f2.selectbox("ประเภทถนน", ["ทั้งหมด", "ถนนหลัก", "ถนนรอง"])
    if page == "2":
        with f3.popover("เกณฑ์อื่น", width="stretch"):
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
    stats([
        ("กล้องที่แสดง", f"{len(cam)}", "จากทั้งหมด 100 ตัว"),
        ("คำนวณ % ได้", f"{len(valid)}" if len(valid) else NA, "มีชั่วโมงฝนจับคู่ ≥ 3"),
        ("ใกล้สถานี", f"{int(cam['near'].sum())}" if has_dist else NA, f"ห่าง ≤ {cut} ม."),
        ("รถเพิ่มตอนฝน", fmt(valid["pct"].median() if len(valid) else None, suffix="%"),
         "มัธยฐาน เทียบชั่วโมงแห้งของกล้องเดียวกัน"),
    ])
    if not len(valid):
        empty(" % รถที่เพิ่มตอนฝนของแต่ละกล้อง จุดบนแผนที่จึงยังเป็นสีเทา", ["camera_summary.parquet"])

    lim = float(np.nanpercentile(np.abs(valid["pct"]), 95)) if len(valid) else 1.0
    m = cam.assign(tip=cam.apply(
        lambda r: f"<b>กล้อง {r.camera_id}</b><br>สถานีใกล้สุด: {r.nearest_station} "
                  f"({fmt(r.dist_m, ',.0f', ' ม.')})<br>{r.road_type}<br>"
                  f"รถเพิ่มตอนฝน: <b>{fmt(r.pct, suffix='%')}</b>", axis=1))
    fig = go.Figure()
    nan = m[m["pct"].isna()]
    fig.add_trace(go.Scattermap(lat=nan["lat"], lon=nan["lon"], mode="markers",
                                marker=dict(size=10, color="#9aa0a8", opacity=.8),
                                hovertext=nan["tip"], hoverinfo="text"))
    ok = m[m["pct"].notna()]
    fig.add_trace(go.Scattermap(
        lat=ok["lat"], lon=ok["lon"], mode="markers", hovertext=ok["tip"], hoverinfo="text",
        marker=dict(size=13, color=ok["pct"], colorscale="RdBu_r", cmin=-lim, cmax=lim, opacity=.95,
                    colorbar=dict(title="% เพิ่ม", thickness=10, len=.55, x=.99,
                                  tickfont=dict(color=PANEL_INK), title_font=dict(color=PANEL_INK)))))
    if stn is not None and len(stn):
        fig.add_trace(go.Scattermap(lat=stn["lat"], lon=stn["lon"], mode="markers",
                                    marker=dict(size=7, color="#ffd28a"),
                                    hovertext=stn["station"], hoverinfo="text"))
    fig.update_layout(map=dict(style="carto-darkmatter", zoom=11,
                               center=dict(lat=cam_all["lat"].mean(), lon=cam_all["lon"].mean())),
                      height=540, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", hoverlabel=dict(font_family=BODY))
    with st.container(key="panel-map"):
        html(f'<div class="legend mono"><span style="--c:{RED}">รถเพิ่มมากตอนฝน</span>'
             f'<span style="--c:{BLUE}">เพิ่มน้อย / ลดลง</span><span style="--c:#9aa0a8">ข้อมูลไม่พอ</span>'
             f'<span style="--c:#ffd28a">สถานีรถไฟฟ้า</span></div>')
        chart(fig)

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
        stats([("ส่วนต่าง Δ ไกล − ใกล้", NA, "หน่วย: จุด %"), ("ช่วงความเชื่อมั่น 95%", NA, "bootstrap ระดับกล้อง"),
               ("p-value", NA, "Mann–Whitney"), ("กล้อง ใกล้ / ไกล", NA, f"แบ่งที่ {cut} ม.")])
        if sens is None:
            empty("ค่า Δ ช่วงความเชื่อมั่น และ p-value", ["sensitivity.csv"])
        else:
            st.info("ค่า Δ คำนวณไว้เฉพาะ 'ทั้งหมด' และ 'ถนนหลัก' เลือกประเภทถนนอื่นเพื่อดูตัวเลข")
    else:
        cls, text = verdict(r["ci_lo"], r["ci_hi"])
        html(f'<div class="verdict {cls}"><div class="mono">ข้อสรุปที่ระยะ {cut} ม. · ถนน{escape(road)}</div>'
             f'<div class="serif">{escape(text)}</div></div>')
        stats([("ส่วนต่าง Δ ไกล − ใกล้", f"{r['delta']:+.1f}", "หน่วย: จุด %"),
               ("ช่วงความเชื่อมั่น 95%", f"{r['ci_lo']:+.1f} … {r['ci_hi']:+.1f}", "bootstrap ระดับกล้อง"),
               ("p-value", f"{r['p_value']:.3f}", "Mann–Whitney"),
               ("กล้อง ใกล้ / ไกล", f"{int(r['n_near'])} / {int(r['n_far'])}", f"แบ่งที่ {cut} ม.")])

    if not len(valid):
        empty("กราฟเทียบกล้องใกล้กับไกลสถานี", ["camera_summary.parquet"])
    else:
        with st.container(key="panel-compare"):
            left, right = st.columns(2, gap="large")
            fig = px.box(valid, x="กลุ่ม", y="pct", points="all", color="กลุ่ม",
                         color_discrete_map=GROUP_COLORS,
                         category_orders={"กลุ่ม": ["ใกล้สถานี", "ไกลสถานี"]},
                         hover_data={"camera_id": True, "dist_m": ":.0f", "กลุ่ม": False},
                         labels={"กลุ่ม": "", "pct": "% รถเพิ่มตอนฝน"})
            fig.add_hline(y=0, line_dash="dot", line_color=GREY)
            chart(dark(fig, title="แต่ละจุด = กล้อง 1 ตัว").update_layout(showlegend=False), left)
            fig = px.scatter(valid, x="dist_m", y="pct", color="กลุ่ม", color_discrete_map=GROUP_COLORS,
                             hover_data=["camera_id", "nearest_station"],
                             labels={"dist_m": "ระยะถึงสถานีใกล้สุด (ม.)", "pct": "% รถเพิ่มตอนฝน"})
            fig.add_vline(x=cut, line_dash="dash", line_color=GREY, annotation_text=f"{cut} ม.")
            fig.add_hline(y=0, line_dash="dot", line_color=GREY)
            chart(dark(fig, title="ยิ่งไกลสถานี รถยิ่งเพิ่มไหม"), right)

    s = (sens[(sens["road"] == road_key) & np.isclose(sens["rain_mm"], rain_mm) &
              (sens["sat_pct"] == sat_pct)].sort_values("cut_m")
         if sens is not None and road_key else pd.DataFrame())
    if len(s):
        fig = go.Figure(go.Scatter(
            x=s["cut_m"], y=s["delta"], mode="markers+lines", line=dict(color=DUSK),
            error_y=dict(type="data", symmetric=False, color=DUSK,
                         array=s["ci_hi"] - s["delta"], arrayminus=s["delta"] - s["ci_lo"]),
            marker=dict(size=11, color=DUSK)))
        fig.add_hline(y=0, line_dash="dot", line_color=GREY)
        fig.update_layout(xaxis=dict(title="ระยะ (ม.)", tickvals=CUTS), yaxis_title="Δ (จุด %)")
        with st.container(key="panel-sens"):
            chart(dark(fig, 300, "ผลยังอยู่ไหมเมื่อเปลี่ยนระยะ 'ใกล้สถานี'"))

    note("% เพิ่มของกล้อง = เทียบชั่วโมงฝนกับชั่วโมงแห้งของกล้องตัวเองที่ชั่วโมงและประเภทวันเดียวกัน · "
         "Δ เป็นบวกและช่วงไม่คร่อม 0 = สอดคล้องกับว่าคนแถวสถานีหันไปรถไฟฟ้า · เป็นความสัมพันธ์ ไม่ใช่เหตุและผล")

# ---------------------------------------------------------------- page 3: ridership
elif page == "3":
    if daily is None:
        stats([("สายที่ใช้", NA, "BTS · MRT · ARL"), ("วันฝนตก", NA, "ฝน ≥ 0.5 มม. อย่างน้อย 3 ชม."),
               ("วันฝน เทียบวันแห้ง", NA, "วันทำงาน")])
        empty("ข้อมูลผู้โดยสารรถไฟฟ้ารายวัน", ["daily_ridership.parquet"])
        st.stop()

    lines = sorted(daily["line"].unique())
    excluded = [l for l in ["SRT", "Red Line"] if l in lines]
    pick = st.multiselect("สาย", lines, default=[l for l in lines if l not in excluded])
    d = daily[daily["line"].isin(pick)]
    wk = d[d["daytype"] == "weekday"].groupby("is_rain_day")["passengers"].mean()
    diff = (wk.get(1) / wk.get(0) - 1) * 100 if {0, 1} <= set(wk.index) else None
    stats([("สายที่ใช้", f"{len(pick)}", f"ไม่รวม {', '.join(excluded)}" if excluded else "ทุกสาย"),
           ("วันฝนตก", f"{d.drop_duplicates('date')['is_rain_day'].sum()}", f"จาก {d['date'].nunique()} วัน"),
           ("วันฝน เทียบวันแห้ง", fmt(diff, suffix="%"), "วันทำงาน ทุกสายที่เลือกรวมกัน")])

    g = d.groupby(["line", "daytype", "is_rain_day"], as_index=False)["passengers"].mean()
    g["สภาพวัน"] = g["is_rain_day"].map({1: "วันฝนตก", 0: "วันแห้ง"})
    g["ประเภทวัน"] = g["daytype"].map({"weekday": "วันทำงาน", "weekend": "วันหยุด"})
    fig = px.bar(g, x="line", y="passengers", color="สภาพวัน", barmode="group", facet_col="ประเภทวัน",
                 color_discrete_map={"วันฝนตก": RAIN, "วันแห้ง": DUSK},
                 labels={"line": "", "passengers": "ผู้โดยสารเฉลี่ยต่อวัน"})
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    ts = d.groupby("date", as_index=False).agg(passengers=("passengers", "sum"), rain=("is_rain_day", "max"))
    line = px.line(ts, x="date", y="passengers", labels={"date": "", "passengers": "ผู้โดยสารรวม"})
    line.update_traces(line_color="#7d828a")
    rainy = ts[ts["rain"] == 1]
    line.add_trace(go.Scatter(x=rainy["date"], y=rainy["passengers"], mode="markers",
                              marker=dict(color=RAIN, size=6), name="วันฝนตก"))
    with st.container(key="panel-rider"):
        chart(dark(fig, 360, "ผู้โดยสารเฉลี่ยต่อวัน แยกสาย"))
        chart(dark(line, 280, "ผู้โดยสารรวมรายวัน · จุดฟ้า = วันฝนตก"))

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
    note("วันฝนตก = มีชั่วโมงฝน ≥ 0.5 มม. อย่างน้อย 3 ชั่วโมงในช่วง 07–20 น. · เทียบเฉพาะวันประเภทเดียวกัน"
         + (f" · ค่าเริ่มต้นไม่รวม {', '.join(excluded)} เพราะไม่ใช่รถไฟฟ้าในเขตที่กล้องอยู่" if excluded else ""))

# ---------------------------------------------------------------- page 4: stations
elif page == "4":
    ranked = (stn.sort_values("gap", ascending=False).reset_index(drop=True)
              if stn is not None and len(stn) else None)
    for i, col in enumerate(st.columns(3, gap="large")):
        if ranked is not None and i < len(ranked):
            row = ranked.iloc[i]
            col.markdown(f'<div class="rank"><div class="mono">อันดับ 0{i + 1}</div>'
                         f'<div class="s">{escape(str(row["station"]))}</div>'
                         f'<div class="g">{row["gap"]:+.1f}</div>'
                         f'<div class="mono">ส่วนต่าง % · กล้องใกล้ {int(row["n_near_cams"])} ตัว</div></div>',
                         unsafe_allow_html=True)
        else:
            col.markdown(f'<div class="rank na"><div class="mono">อันดับ 0{i + 1}</div>'
                         f'<div class="s">{NA}</div><div class="g">{NA}</div>'
                         f'<div class="mono">ส่วนต่าง % ไกล − ใกล้</div></div>', unsafe_allow_html=True)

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
                 hover_data={"n_near_cams": True, "n_far_cams": True})
    with st.container(key="panel-stations"):
        chart(dark(fig, max(320, 34 * len(top) + 80), "ทุกสถานีที่มีกล้องพอเทียบ"))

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
