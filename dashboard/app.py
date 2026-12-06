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

# the paper look needs a fixed light base; dark panels are styled by hand below
st._config.set_option("theme.base", "light")
st._config.set_option("theme.primaryColor", "#171717")

DATA = Path(os.environ.get("DATA_DIR", "data/processed"))
CUTS = [300, 500, 800]
MAIN = {"cut_m": 500, "rain_mm": 0.5, "sat_pct": 90}   # main settings from config.yaml
NA = "N/A"

# palette
PAPER, INK, MUTED = "#F2F0E9", "#171717", "#89877F"
NAVY, YELLOW, SIGNAL = "#17192D", "#D6B65C", "#B8432F"
RULE = "rgba(23,23,23,.16)"
PANEL, PANEL_INK, PANEL_MUTED = "#171717", "#ECE9E0", "#89877F"
STEEL = "#7C88A6"                          # rain, decrease
GROUP_COLORS = {"ใกล้สถานี": YELLOW, "ไกลสถานี": "#CFCBC0"}
MAP_SCALE = [[0, STEEL], [.5, "#4A4945"], [1, YELLOW]]
ROAD_COLORS = {"ถนนหลัก": PAPER, "ถนนรอง": "#E8833A", "ไม่ทราบ": MUTED}
LEVEL_NAME = {1: "hod+daytype", 2: "hod เท่านั้น", 3: "มัธยฐานแห้งทั้งกล้อง", 0: "ข้อมูลไม่พอ"}
SANS = "Bai Jamjuree"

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
@import url('https://fonts.googleapis.com/css2?family=Bai+Jamjuree:wght@300;400;500;600;700&display=swap');

/* ---------- base ---------- */
.stApp :where(*:not(code):not(pre):not([data-testid="stIconMaterial"]):not([class*="material"])) {{
  font-family: '{SANS}', sans-serif !important; }}
.stApp {{ background: {PAPER}; color: {INK}; }}
[data-testid="stHeader"] {{ background: transparent; height: 2.4rem; }}
[data-testid="stHeader"] * {{ color: {INK} !important; }}
.block-container {{ padding: 2.6rem 2.5rem 4rem; max-width: 1180px; }}
[data-testid="stVerticalBlock"] {{ gap: .75rem; }}
[data-testid="stMarkdownContainer"] p {{ margin-bottom: 0; }}
.m, .m * {{ font-variant-numeric: tabular-nums; }}
.lbl {{ font-size: .74rem; font-weight: 500; letter-spacing: .02em;
  text-transform: uppercase; color: {MUTED}; line-height: 1.4; }}

/* ---------- hero ---------- */
.hero {{ position: relative; overflow: hidden; height: 460px; background: {NAVY}; margin: 0; }}
.hero > svg {{ position: absolute; inset: 0; width: 100%; height: 100%; display: block; }}
.hero .shade {{ position: absolute; inset: 0;
  background: linear-gradient(90deg, rgba(10,11,20,.92) 0%, rgba(10,11,20,.72) 38%, rgba(10,11,20,.15) 70%),
              linear-gradient(0deg, rgba(10,11,20,.85) 0%, rgba(10,11,20,0) 45%); }}
.hero .copy {{ position: absolute; left: 2.4rem; right: 2.4rem; bottom: 2.2rem; max-width: 720px; }}
.hero h1 {{ font-weight: 700 !important; font-size: 3.6rem !important; line-height: 1.04; letter-spacing: -.035em; color: {PAPER} !important;
  margin: 0 0 .9rem; padding: 0; }}
.hero h1 .sub {{ color: #B9B6AC; font-weight: 300 !important; }}
.hero [data-testid="stHeaderActionElements"], .sec [data-testid="stHeaderActionElements"] {{ display: none; }}
.hero .dek {{ color: rgba(242,240,233,.82); font-size: 1rem; line-height: 1.6; max-width: 560px; font-weight: 300; }}
.rain line {{ stroke: rgba(205,212,230,.28); stroke-width: .8; animation: fall 1.6s linear infinite; }}
.rain.far line {{ stroke: rgba(205,212,230,.14); animation-duration: 2.4s; }}
@keyframes fall {{ from {{ transform: translate(0,-50px); }} to {{ transform: translate(-10px,70px); }} }}
@media (prefers-reduced-motion: reduce) {{ .rain line {{ animation: none; }} }}

/* metadata row under the hero */
.meta {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0 1.2rem; padding-top: .4rem; }}
.meta > div {{ padding: .4rem 0; }}
.meta .v {{ font-size: .95rem; font-weight: 500; color: {INK}; margin-top: .1rem; }}

/* data availability */
.avail {{ display: flex; flex-wrap: wrap; align-items: center; gap: .35rem 1.3rem; padding: .3rem 0 .2rem; }}
.avail .it {{ font-size: .78rem; color: {MUTED}; }}
.avail .it::before {{ content: ""; display: inline-block; width: .5rem; height: .5rem; margin-right: .45rem;
  border: 1px solid {MUTED}; vertical-align: 0; }}
.avail .it.ok {{ color: {INK}; }}
.avail .it.ok::before {{ background: {YELLOW}; border-color: {YELLOW}; }}

/* ---------- navigation: editorial tabs ---------- */
.st-key-nav [data-testid="stButtonGroup"] > div {{ gap: 0 !important; flex-wrap: wrap; }}
.st-key-nav button[data-variant="segmented_control"] {{ border: 0 !important; border-radius: 0 !important;
  background: transparent !important; padding: .9rem 1.6rem .75rem 0 !important; margin: 0 !important;
  box-shadow: none !important; position: relative; transition: color .2s ease; min-height: 0; }}
.st-key-nav button[data-variant="segmented_control"] p {{ font-size: .95rem !important; color: {MUTED} !important;
  font-weight: 500; transition: color .2s ease; }}
.st-key-nav button[data-variant="segmented_control"]::after {{ content: ""; position: absolute; left: 0; right: 1.6rem;
  bottom: -1px; height: 3px; background: {INK}; transform: scaleX(0); transform-origin: left; transition: transform .25s ease; }}
.st-key-nav button[data-variant="segmented_control"]:hover p {{ color: {INK} !important; }}
.st-key-nav button[data-variant="segmented_control"][aria-checked="true"] p {{ color: {INK} !important; }}
.st-key-nav button[data-variant="segmented_control"][aria-checked="true"]::after {{ transform: scaleX(1); }}

/* ---------- section heading ---------- */
.sec {{ display: grid; grid-template-columns: 5.5rem 1fr; gap: 1rem; align-items: start; margin: 1.6rem 0 .4rem; }}
.sec .no {{ font-variant-numeric: tabular-nums; font-size: .8rem; color: {MUTED}; padding-top: .9rem; }}
.sec h2 {{ font-weight: 600 !important; font-size: 2.1rem !important; line-height: 1.12; letter-spacing: -.03em; margin: 0; padding: .3rem 0 0;
  color: {INK}; }}

/* ---------- controls ---------- */
[data-testid="stWidgetLabel"] p {{ font-size: .74rem !important;
  font-weight: 500; letter-spacing: .02em; text-transform: uppercase; color: {MUTED} !important; }}
[class*="st-key-filters"] [data-testid="stButtonGroup"] > div {{ gap: 0 !important; }}
[class*="st-key-filters"] button[data-variant="segmented_control"] {{ border-radius: 0 !important; border: 1px solid rgba(23,23,23,.3) !important;
  margin-left: -1px !important; background: transparent !important; padding: .28rem .9rem !important; min-height: 2.25rem;
  box-shadow: none !important; transition: background .15s ease; }}
[class*="st-key-filters"] button[data-variant="segmented_control"] p {{
  font-size: .85rem !important; color: {INK} !important; }}
[class*="st-key-filters"] button[data-variant="segmented_control"]:first-child {{ margin-left: 0 !important; }}
[class*="st-key-filters"] button[data-variant="segmented_control"]:hover {{ background: rgba(23,23,23,.06) !important; }}
[class*="st-key-filters"] button[data-variant="segmented_control"][aria-checked="true"] {{ background: {INK} !important; }}
[class*="st-key-filters"] button[data-variant="segmented_control"][aria-checked="true"] p {{ color: {PAPER} !important; }}
[class*="st-key-filters"] label[data-selected="true"] > div:not([data-testid]) {{ background: {INK} !important; }}
[class*="st-key-filters"] label > div:not([data-testid]) {{ border-radius: 0 !important; }}
[class*="st-key-filters"] label > div:not([data-testid]) > div {{ border-radius: 0 !important; }}
[data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"], [data-baseweb="select"] > div,
[data-testid="stPopover"] button, [data-testid="stExpander"] details {{
  background: transparent !important; border: 1px solid rgba(23,23,23,.3) !important; border-radius: 0 !important;
  color: {INK} !important; box-shadow: none !important; min-height: 2.25rem; }}
[data-testid="stPopover"] button:hover {{ background: rgba(23,23,23,.06) !important; }}
[data-testid="stSelectbox"] [role="group"] *, [data-baseweb="select"] *, [data-testid="stPopover"] button *,
[data-testid="stExpander"] summary * {{ color: {INK} !important; font-size: .88rem; }}
[role="listbox"] {{ background: {PAPER} !important; border: 1px solid {INK} !important; border-radius: 0 !important;
  box-shadow: 0 6px 18px rgba(23,23,23,.12) !important; }}
[role="listbox"] [role="option"] {{ background: {PAPER} !important; color: {INK} !important; border-radius: 0 !important; }}
[role="listbox"] [role="option"][data-focused="true"], [role="listbox"] [role="option"]:hover {{ background: #E4E1D7 !important; }}
[data-tag], [data-baseweb="tag"] {{ background: {INK} !important; border-radius: 0 !important; }}
[data-tag], [data-tag] *, [data-baseweb="tag"] * {{ color: {PAPER} !important; font-size: .8rem; }}
[data-testid="stPopoverBody"] {{ background: {PAPER} !important; color: {INK} !important; border-radius: 0 !important;
  border: 1px solid {INK}; }}
[data-testid="stExpander"] summary {{ background: transparent !important; }}
[data-testid="stCaptionContainer"], [data-testid="stAlert"] * {{ color: {INK} !important; }}
[data-testid="stAlert"] > div {{ border-radius: 0 !important; background: rgba(23,23,23,.04) !important; }}

/* ---------- statistics ---------- */
.stats {{ display: grid; grid-template-columns: repeat(var(--n), 1fr); gap: 0 1.5rem; margin: .6rem 0 .4rem; }}
.stats > div {{ padding: .4rem 0 .6rem; min-width: 0; }}
.stats .v {{ font-variant-numeric: tabular-nums; font-size: 2.6rem; line-height: 1; letter-spacing: -.02em;
  height: 2.9rem; display: flex; align-items: flex-end;
  color: {INK}; margin: .45rem 0 .35rem; white-space: nowrap; }}
.stats .v.long {{ font-size: 2.2rem; }}
.stats .v.na {{ font-size: 1.15rem; letter-spacing: .04em; color: {MUTED}; }}
.stats .s {{ font-size: .76rem; color: {MUTED}; line-height: 1.4; }}

/* ---------- dark panels: the night-city instruments ---------- */
[class*="st-key-panel"] {{ background: {PANEL}; padding: .9rem 1rem 1rem; color: {PANEL_INK}; gap: .3rem; }}
[class*="st-key-panel"] .lbl {{ color: {PANEL_MUTED}; }}
.phead {{ display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; flex-wrap: wrap;
  padding-bottom: .4rem; }}
.phead .t {{ color: {PANEL_INK}; font-weight: 500; font-size: .95rem; }}
.legend {{ display: flex; flex-wrap: wrap; gap: .3rem 1.1rem; align-items: baseline; }}
.legend.lines {{ padding-top: .5rem; }}
.legend.lines .lbl {{ margin-right: .2rem; }}
.legend .lbl::before {{ display: none; }}
.legend span {{ font-size: .76rem; color: {PANEL_MUTED}; }}
.legend span::before {{ content: ""; display: inline-block; width: .5rem; height: .5rem; margin-right: .4rem;
  background: var(--c); border-radius: 50%; }}

/* ---------- notices ---------- */
.na-line {{ display: grid; grid-template-columns: 5.5rem 1fr; gap: 1rem; padding: .5rem 0; }}
.na-line .tag {{ font-variant-numeric: tabular-nums; font-size: .72rem; color: {MUTED}; padding-top: .1rem; }}
.na-line .t {{ font-size: .92rem; }}
.na-line .d {{ font-size: .78rem; color: {MUTED}; margin-top: .1rem; }}
.na-line code {{ background: transparent; color: {INK}; font-size: .74rem; padding: 0; }}
.verdict {{ display: grid; grid-template-columns: 5.5rem 1fr; gap: 1rem; padding: .8rem 0 .6rem; }}
.verdict .t {{ font-size: 1.45rem; font-weight: 600; line-height: 1.25; letter-spacing: -.02em; }}
.note {{ font-size: .76rem; color: {MUTED}; line-height: 1.55; margin-top: .3rem; max-width: 860px; }}

/* ---------- ranking ---------- */
.rank .row {{ display: grid; grid-template-columns: 3rem 1fr auto auto; gap: 1rem; align-items: baseline;
  padding: .5rem 0; }}
.rank .n {{ font-variant-numeric: tabular-nums; color: {MUTED}; font-size: .8rem; }}
.rank .s {{ font-size: 1.35rem; font-weight: 600; letter-spacing: -.02em; }}
.rank .c {{ font-size: .8rem; color: {MUTED}; }}
.rank .g {{ font-variant-numeric: tabular-nums; font-size: 2rem; letter-spacing: -.04em; min-width: 6rem; text-align: right; }}
.rank.cams .row {{ grid-template-columns: 2rem 1fr auto; padding: .75rem 0; border-top: 1px solid rgba(23,23,23,.1); }}
.rank.cams .row:first-child {{ border-top: 0; }}
[class*="st-key-camlists"] {{ margin-top: 1.8rem; }}
[class*="st-key-camlists"] .lbl {{ margin-bottom: .3rem; }}
.verdict {{ margin: .4rem 0 1.2rem; }}
[class*="st-key-camlists"] + div .note {{ margin-top: .9rem; }}
.rank.cams .s {{ font-size: 1.05rem; display: flex; flex-direction: column; gap: .3rem; line-height: 1.3; }}
.rank.cams .c {{ font-weight: 400; letter-spacing: 0; }}
.rank.cams .g {{ font-size: 1.5rem; min-width: 4.5rem; align-self: center; }}
.rank .na {{ color: {MUTED}; font-variant-numeric: tabular-nums; font-size: .9rem; }}

/* ---------- responsive ---------- */
@media (max-width: 900px) {{
  .block-container {{ padding: 2.4rem 1.2rem 3rem; }}
  .hero {{ height: 420px; }} .hero h1 {{ font-size: 2.6rem !important; }}
  .meta, .stats {{ grid-template-columns: repeat(2, 1fr); }}
  .sec, .verdict, .na-line {{ grid-template-columns: 1fr; gap: .3rem; }}
  .sec .no {{ padding-top: 0; }}
}}
@media (max-width: 560px) {{
  .hero {{ height: 440px; }} .hero .copy {{ left: 1.1rem; right: 1.1rem; bottom: 1.4rem; }}
  .hero h1 {{ font-size: 2.05rem !important; }} .hero .dek {{ font-size: .9rem; }}
  .sec h2 {{ font-size: 1.55rem !important; }} .stats .v {{ font-size: 1.6rem; height: 1.8rem; }} .stats .v.long {{ font-size: 1.3rem; }}
  .rank .row {{ grid-template-columns: 2.2rem 1fr auto; }} .rank .c {{ display: none; }}
  .st-key-nav button[data-variant="segmented_control"] {{ padding: .7rem 1rem .6rem 0 !important; }}
}}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- hero art
@st.cache_data
def skyline_svg() -> str:
    """Bangkok at night in the rain: towers, sodium-lit windows, the elevated line, a train."""
    rng = np.random.default_rng(7)
    W, H, ground = 1400, 460, 400
    p = [f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" xmlns="http://www.w3.org/2000/svg">',
         '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
         f'<stop offset="0" stop-color="#0D0F1C"/><stop offset=".55" stop-color="{NAVY}"/>'
         '<stop offset=".8" stop-color="#34333A"/><stop offset="1" stop-color="#5A4E33"/></linearGradient>'
         '<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>'
         '<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .55 0"/></filter></defs>',
         f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    # three depths of towers; nearer = darker, more windows
    for layer, (col, hmin, hmax, wmin, wmax, lit) in enumerate(
            [("#262838", 120, 260, 40, 95, .05), ("#13141F", 80, 290, 32, 85, .12), ("#08090F", 40, 170, 30, 75, .07)]):
        x = -20
        while x < W:
            w, h = int(rng.integers(wmin, wmax)), int(rng.integers(hmin, hmax))
            y = ground - h
            p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h + 80}" fill="{col}"/>')
            if layer == 1 and rng.random() < .2:
                p.append(f'<rect x="{x + w // 2 - 1}" y="{y - 34}" width="2" height="34" fill="{col}"/>')
                p.append(f'<circle cx="{x + w // 2}" cy="{y - 35}" r="1.6" fill="{SIGNAL}"/>')
            for wy in range(y + 9, ground - 8, 12):
                for wx in range(x + 5, x + w - 6, 9):
                    if rng.random() < lit:
                        p.append(f'<rect x="{wx}" y="{wy}" width="4" height="5" fill="{YELLOW}" '
                                 f'opacity="{rng.uniform(.35, .85):.2f}"/>')
            x += w + int(rng.integers(0, 5))
    # the elevated line: deck, edge light, pillars, train
    deck = ground - 46
    p.append(f'<rect x="0" y="{deck}" width="{W}" height="12" fill="#07080F"/>')
    p.append(f'<rect x="0" y="{deck}" width="{W}" height="1.5" fill="{YELLOW}" opacity=".55"/>')
    for x in range(40, W, 140):
        p.append(f'<rect x="{x}" y="{deck + 12}" width="16" height="{H - deck}" fill="#07080F"/>')
    tx = 820
    p.append(f'<rect x="{tx}" y="{deck - 26}" width="420" height="24" fill="#C9CBCF"/>'
             f'<rect x="{tx}" y="{deck - 9}" width="420" height="3" fill="#1F6B47"/>'
             + "".join(f'<rect x="{tx + 8 + i * 26}" y="{deck - 22}" width="18" height="8" fill="#F4E3B0" opacity=".9"/>'
                       for i in range(16))
             + f'<rect x="{tx - 1}" y="{deck - 26}" width="420" height="24" fill="none" stroke="#07080F" stroke-width="1"/>')
    # wet reflection strip below the deck
    p.append(f'<rect x="0" y="{ground}" width="{W}" height="{H - ground}" fill="#07080F"/>')
    for x in rng.uniform(0, W, 60):
        p.append(f'<rect x="{x:.0f}" y="{ground + rng.uniform(8, 50):.0f}" width="{rng.uniform(2, 14):.0f}" height="1.5" '
                 f'fill="{YELLOW}" opacity="{rng.uniform(.1, .35):.2f}"/>')
    for cls, n, length in (("rain far", 140, 14), ("rain", 120, 24)):
        p.append(f'<g class="{cls}">' + "".join(
            f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x - length * .3:.0f}" y2="{y + length:.0f}" '
            f'style="animation-delay:-{rng.uniform(0, 2.4):.2f}s"/>'
            for x, y in zip(rng.uniform(0, W + 40, n), rng.uniform(-50, H, n))) + '</g>')
    p.append(f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity=".09"/>')
    p.append('</svg>')
    return "".join(p)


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


# BRT Sathorn–Ratchaphruek, drawn on the map only. It is a bus line, so it stays out of
# stations.csv and the analysis (distance to rail). Positions: OpenStreetMap station nodes.
BUS_COLOR = "#8F8C83"
BRT_ROUTE, BRT_COLOR = "BRT Sathorn–Ratchaphruek", "#5BC2E7"
BRT = [
    ("B1", "Sathorn", 13.7212784, 100.5305891),
    ("B2", "Akhan Songkhro", 13.7171628, 100.5326654),
    ("B3", "Technic Krungthep", 13.7124952, 100.5349634),
    ("B3A", "Thanon Chan Nuea", 13.7074102, 100.5375118),
    ("B4", "Thanon Chan", 13.7046666, 100.5389851),
    ("B4A", "Thanon Chan Tai", 13.7010022, 100.5412650),
    ("B5", "Nararam 3", 13.6963526, 100.5453658),
    ("B6", "Wat Dan", 13.6742341, 100.5431596),
    ("B7", "Wat Pariwat", 13.6746876, 100.5342612),
    ("B8", "Wat Dokmai", 13.6823887, 100.5253772),
    ("B9", "Rama IX Bridge", 13.6882009, 100.5154578),
    ("B10", "Charoenrat", 13.6902750, 100.5041959),
    ("B11", "Rama III Bridge", 13.6939354, 100.5000723),
    ("B12", "Ratchaphruek", 13.7158923, 100.4789498),
]


@st.cache_data
def load_cam_avg(data_dir: str):
    """Average cars per hour for each camera (camera_hour.parquet); None if missing."""
    f = Path(data_dir) / "camera_hour.parquet"
    if not f.exists():
        return {}
    h = pd.read_parquet(f, columns=["camera_id", "cars"])
    return h.groupby(h["camera_id"].astype(str))["cars"].mean().to_dict()


@st.cache_data
def load_names():
    """Camera place names (course cctv_info.csv, if present) and station code -> name (stations.csv)."""
    cams, stns = {}, {}
    f = cctv_info_path()
    if f.exists():
        info = pd.read_csv(f, dtype={"camera_id": str}, usecols=["camera_id", "location"])
        cams = dict(zip(info["camera_id"], info["location"].fillna("").str.strip()))
    sf = Path("data/external/stations.csv")
    if sf.exists():
        st_df = pd.read_csv(sf, usecols=["code", "station"]).dropna()
        stns = dict(zip(st_df["code"], st_df["station"]))
    return cams, stns


@st.cache_data
def load_bus():
    """Every bus stop in Bangkok (data/external/bus_stops.csv, from OpenStreetMap), for the map only."""
    f = Path("data/external/bus_stops.csv")
    if not f.exists():
        return None
    b = pd.read_csv(f, dtype=str).fillna("")
    b[["lat", "lon"]] = b[["lat", "lon"]].astype(float)
    name = b["name"].where(b["name"] != "", "ไม่มีชื่อ")
    b["tip"] = "ป้ายรถเมล์ · " + name + np.where(b["routes"] != "", "<br>สาย " + b["routes"], "")
    return b[["lat", "lon", "tip"]]


@st.cache_data
def load_rail():
    """Every rail station with its line colour (data/external/stations.csv), plus BRT for the map only."""
    f = Path("data/external/stations.csv")
    if not f.exists():
        return None
    r = pd.read_csv(f).rename(columns={"lat": "latitude", "lon": "longitude"}).dropna(subset=["latitude", "longitude"])
    brt = pd.DataFrame(BRT, columns=["code", "station", "latitude", "longitude"]).assign(route=BRT_ROUTE, color=BRT_COLOR)
    return pd.concat([r, brt], ignore_index=True).drop_duplicates(["route", "station"])


# ---------------------------------------------------------------- ui helpers
def html(s, where=st):
    where.markdown(s, unsafe_allow_html=True)


def fmt(x, spec="+.1f", suffix=""):
    return NA if x is None or pd.isna(x) else f"{x:{spec}}{suffix}"


def stats(items):
    """One ruled row of figures: (label, value, sub)."""
    cells = "".join(
        f'<div><div class="lbl">{escape(label)}</div>'
        f'<div class="v{" na" if value == NA else ""}{" long" if len(str(value)) > 6 else ""}">{escape(str(value))}</div>'
        f'<div class="s">{escape(sub)}</div></div>' for label, value, sub in items)
    html(f'<div class="stats" style="--n:{len(items)}">{cells}</div>')


def empty(what, files):
    who = " · ".join(f"<code>{f}</code> จาก {FILES[f][0]}" for f in files)
    html(f'<div class="na-line"><div class="tag">{NA}</div><div><div class="t">ยังไม่มี{escape(what)}</div>'
         f'<div class="d">รอไฟล์ {who}</div></div></div>')


def note(text):
    html(f'<div class="note">{text}</div>')


def panel_head(title, legend=""):
    return f'<div class="phead"><span class="t">{escape(title)}</span>{legend}</div>'


def dark(fig, height=380):
    """Chart styling for the dark panels: hairline grid, mono numerals."""
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=height, font=dict(family=SANS, color=PANEL_INK, size=12),
                      margin=dict(l=6, r=6, t=34, b=6), legend_title_text="", title=None,
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right",
                                  font=dict(family=SANS, size=10, color=PANEL_MUTED)),
                      hoverlabel=dict(font_family=SANS, bgcolor=INK, bordercolor=PANEL_MUTED))
    axis = dict(gridcolor="rgba(236,233,224,.08)", zerolinecolor="rgba(236,233,224,.2)", linecolor="rgba(236,233,224,.25)",
                tickfont=dict(family=SANS, size=10, color=PANEL_MUTED), title_font=dict(size=11, color=PANEL_MUTED))
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def chart(fig, where=st):
    where.plotly_chart(fig, width="stretch", theme=None, config={"displaylogo": False})


def verdict(lo, hi):
    if pd.isna(lo) or pd.isna(hi):
        return MUTED, "คำนวณไม่ได้ (ข้อมูลไม่พอ)"
    if lo > 0:
        return YELLOW, "สอดคล้องกับสมมติฐาน: ฝนตกแล้วถนนไกลสถานีรถเพิ่มมากกว่า"
    if hi < 0:
        return SIGNAL, "กลับทิศจากสมมติฐาน: ถนนใกล้สถานีรถเพิ่มมากกว่า"
    return MUTED, "ยังไม่พบความต่างที่ชัดเจน ช่วงความเชื่อมั่นคร่อม 0"


# ---------------------------------------------------------------- load
cam_all, daily, sens, stn, rider_chk = load(str(DATA))
rail = load_rail()
cam_names, stn_names = load_names()
cam_avg = load_cam_avg(str(DATA))
MIN_CARS = 1.0   # cameras quieter than this swing to ±100% on one car, so they are not ranked
bus = load_bus()
have = {f: (DATA / f).exists() for f in FILES}
if cam_all is None:
    st.error(f"ไม่พบ `{DATA}/camera_summary.parquet` และ `{cctv_info_path()}` จึงไม่มีตำแหน่งกล้องให้แสดง")
    st.stop()

# ---------------------------------------------------------------- hero
html(f'<div class="hero">{skyline_svg()}<div class="shade"></div><div class="copy">'
     '<h1>ฝนตกแล้ว คนแถวสถานี<br><span class="sub">หันไปใช้รถไฟฟ้าไหม</span></h1>'
     '<div class="dek">เทียบรถบนถนนตอนฝนตกกับตอนแห้งจากกล้อง CCTV 100 ตัว ถ้าถนนใกล้สถานีรถเพิ่มน้อยกว่าถนนไกลสถานี '
     'แปลว่าคนแถวนั้นน่าจะหันไปขึ้นรถไฟฟ้า</div></div></div>')
html('<div class="meta">'
     '<div><div class="lbl">ช่วงข้อมูล</div><div class="v">25–31 ส.ค. 2026</div></div>'
     '<div><div class="lbl">เวลา</div><div class="v">06:00–21:00 · ทุก 10 นาที</div></div>'
     f'<div><div class="lbl">กล้อง</div><div class="v">{len(cam_all)} จุด · กรุงเทพฯ</div></div>'
     '<div><div class="lbl">นิยามฝน</div><div class="v">≥ 0.5 มม./ชม.</div></div></div>')
html('<div class="avail"><span class="lbl">สถานะข้อมูล</span>' + "".join(
    f'<span class="it{" ok" if ok else ""}">{escape(FILES[f][1])}{"" if ok else " — " + NA}</span>'
    for f, ok in have.items()) + '</div>')

qp = st.query_params.get("page", "1")
qp = qp if qp in PAGES else "1"
with st.container(key="nav"):
    page = st.segmented_control("หน้า", list(PAGES), default=qp, label_visibility="collapsed",
                                format_func=lambda k: f"0{k}  {PAGES[k][0]}") or qp
st.query_params["page"] = page
html(f'<div class="sec"><div class="no">0{page} / 04</div><h2>{escape(PAGES[page][1])}</h2></div>')

# filters only exist where they apply (pages 1–2)
cut, road = MAIN["cut_m"], "ทั้งหมด"
rain_mm, sat_pct = MAIN["rain_mm"], MAIN["sat_pct"]
if page in ("1", "2"):
    with st.container(key="filters"):
        f1, f2, f3 = st.columns([1.3, 1.4, 1], vertical_alignment="bottom")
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
    near_v, far_v = valid[valid["near"]], valid[~valid["near"]]

    def up_share(g):
        return (g["pct"] > 0).mean() * 100 if len(g) else np.nan

    up_near, up_far = up_share(near_v), up_share(far_v)
    stats([
        ("กล้อง", f"{len(cam)}", f"ใกล้สถานี {int(cam['near'].sum())} · ไกล {int((~cam['near']).sum())} (แบ่งที่ {cut} ม.)"
         if has_dist else f"จากทั้งหมด {len(cam_all)} ตัว"),
        ("กล้อง เพิ่ม / เท่าเดิม / ลด",
         f'{(valid["pct"] > 0).sum()}/{(valid["pct"] == 0).sum()}/{(valid["pct"] < 0).sum()}'
         if len(valid) else NA,
         "ตอนฝน เทียบชั่วโมงแห้งของกล้องเดียวกัน"),
        ("ใกล้สถานี · รถเพิ่ม", fmt(up_near if len(near_v) else None, ".0f", "%"),
         f"{(near_v['pct'] > 0).sum()} จาก {len(near_v)} กล้อง" if len(near_v) else "ไม่มีกล้องในกลุ่มนี้"),
        ("ไกลสถานี · รถเพิ่ม", fmt(up_far if len(far_v) else None, ".0f", "%"),
         f"{(far_v['pct'] > 0).sum()} จาก {len(far_v)} กล้อง" if len(far_v) else "ไม่มีกล้องในกลุ่มนี้"),
    ])
    if len(near_v) and len(far_v) and has_dist:
        r = sens_row(cut, road if road != "ถนนรอง" else None, MAIN["rain_mm"], MAIN["sat_pct"])
        if up_far > up_near:
            color = YELLOW
            ratio = f"ราว {up_far / up_near:.1f} เท่า · ".replace(".0 ", " ") if up_near > 0 else ""
            head = f"ฝนตกแล้ว รถเพิ่มใน {up_far:.0f}% ของกล้องไกลสถานี แต่แค่ {up_near:.0f}% ของกล้องใกล้สถานี"
            tail = f"{ratio}ไปทางเดียวกับสมมติฐานว่าคนแถวสถานีหันไปขึ้นรถไฟฟ้า"
        elif up_far < up_near:
            color = SIGNAL
            head = f"ฝนตกแล้ว รถเพิ่มใน {up_near:.0f}% ของกล้องใกล้สถานี มากกว่า {up_far:.0f}% ของกล้องไกลสถานี"
            tail = "กลับทิศจากสมมติฐาน"
        else:
            color, head, tail = MUTED, f"กล้องใกล้และไกลสถานีมีสัดส่วนรถเพิ่มเท่ากัน ({up_near:.0f}%)", ""
        if r is not None:
            sig = ("และผ่านการทดสอบ (ช่วงความเชื่อมั่นไม่คร่อม 0)" if r["ci_lo"] > 0 or r["ci_hi"] < 0
                   else "แต่ส่วนต่างยังไม่ผ่านการทดสอบทางสถิติ (ช่วงความเชื่อมั่นคร่อม 0)")
            tail = f"{tail} {sig} · ดูหน้า 02".strip()
        html(f'<div class="verdict"><div><div class="lbl">ข้อสังเกต</div></div>'
             f'<div><div class="t">{escape(head)}</div><div class="note">{escape(tail)}</div></div></div>')
    if not len(valid):
        empty(" % รถที่เพิ่มตอนฝนของแต่ละกล้อง แผนที่จึงแสดงสีตามประเภทถนนไปก่อน", ["camera_summary.parquet"])

    color_by = "road"
    with st.container(key="filters-map"):
        c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
        if len(valid):
            with c1:
                color_by = st.segmented_control("สีจุดกล้องตาม", ["pct", "road"], default="pct",
                                                format_func=lambda k: {"pct": "% รถเพิ่มตอนฝน", "road": "ประเภทถนน"}[k]
                                                ) or "pct"
        with c2:
            show_bus = st.toggle("แสดงป้ายรถเมล์", value=True, disabled=bus is None) and bus is not None

    m = cam.assign(tip=cam.apply(
        lambda r: f"<b>กล้อง {r.camera_id}</b> {cam_names.get(r.camera_id, '')}<br>"
                  f"สถานีใกล้สุด: {stn_names.get(r.nearest_station, r.nearest_station)} "
                  f"({fmt(r.dist_m, ',.0f', ' ม.')})<br>{r.road_type}<br>"
                  f"รถเพิ่มตอนฝน: <b>{fmt(r.pct, suffix='%')}</b>", axis=1))
    fig = go.Figure()
    legend = ""
    bus_legend = ""
    # bus stops at the very bottom: small and faint, so they never hide stations or cameras
    if show_bus:
        fig.add_trace(go.Scattermap(lat=bus["lat"], lon=bus["lon"], mode="markers",
                                    marker=dict(size=4, color=BUS_COLOR, opacity=.6),
                                    hovertext=bus["tip"], hoverinfo="text"))
        bus_legend = f'<span style="--c:{BUS_COLOR}">ป้ายรถเมล์ ({len(bus):,} ป้าย)</span>'
    # stations first so the cameras sit on top; each line in its own colour
    if rail is not None:
        for (route, color), g in rail.groupby(["route", "color"], sort=False):
            fig.add_trace(go.Scattermap(lat=g["latitude"], lon=g["longitude"], mode="markers",
                                        marker=dict(size=9, color=color, opacity=1),
                                        hovertext=g["station"] + " · " + route, hoverinfo="text"))
        legend += "".join(f'<span style="--c:{c}">{escape(r)}</span>'
                          for r, c in rail[["route", "color"]].drop_duplicates().itertuples(index=False))
    # white glow under every camera so cameras stand out from the station dots
    for size, alpha in ((28, .10), (20, .22), (15, .55)):
        fig.add_trace(go.Scattermap(lat=m["lat"], lon=m["lon"], mode="markers", hoverinfo="skip",
                                    marker=dict(size=size, color="#FFFFFF", opacity=alpha)))
    if color_by == "pct":
        lim = float(np.nanpercentile(np.abs(valid["pct"]), 95))
        nan = m[m["pct"].isna()]
        fig.add_trace(go.Scattermap(lat=nan["lat"], lon=nan["lon"], mode="markers",
                                    marker=dict(size=10, color="#A9A79F", opacity=.9),
                                    hovertext=nan["tip"], hoverinfo="text"))
        ok = m[m["pct"].notna()]
        fig.add_trace(go.Scattermap(
            lat=ok["lat"], lon=ok["lon"], mode="markers", hovertext=ok["tip"], hoverinfo="text",
            marker=dict(size=12, color=ok["pct"], colorscale=MAP_SCALE, cmin=-lim, cmax=lim, opacity=1,
                        colorbar=dict(title=dict(text="% เพิ่ม", font=dict(color=PANEL_MUTED, size=10)),
                                      thickness=8, len=.5, x=.985, outlinewidth=0,
                                      tickfont=dict(family=SANS, size=10, color=PANEL_MUTED)))))
        cam_legend = (f'<span style="--c:{YELLOW}">รถเพิ่มมาก</span><span style="--c:{STEEL}">เพิ่มน้อย / ลดลง</span>'
                      f'<span style="--c:#A9A79F">ข้อมูลไม่พอ</span>')
    else:
        cam_legend = ""
        for road_name, g in m.groupby("road_type"):
            c = ROAD_COLORS.get(road_name, MUTED)
            fig.add_trace(go.Scattermap(lat=g["lat"], lon=g["lon"], mode="markers",
                                        marker=dict(size=12, color=c, opacity=1),
                                        hovertext=g["tip"], hoverinfo="text"))
            cam_legend += f'<span style="--c:{c}">กล้อง · {escape(road_name)}</span>'
    # keep the map on the camera area: no panning or zooming out past it
    lat0, lat1 = cam_all["lat"].min() - .08, cam_all["lat"].max() + .08
    lon0, lon1 = cam_all["lon"].min() - .12, cam_all["lon"].max() + .12
    fig.update_layout(map=dict(style="carto-darkmatter", zoom=11,
                               center=dict(lat=(lat0 + lat1) / 2, lon=(lon0 + lon1) / 2),
                               bounds=dict(south=lat0, north=lat1, west=lon0, east=lon1)),
                      height=580, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)",
                      hoverlabel=dict(font_family=SANS, bgcolor=INK, bordercolor=PANEL_MUTED))
    with st.container(key="panel-map"):
        html(panel_head("ตำแหน่งกล้อง CCTV และสถานีรถไฟฟ้า", f'<div class="legend">{cam_legend}</div>'))
        chart(fig)
        if legend:
            html(f'<div class="legend lines"><span class="lbl">สถานีตามสาย</span>{legend}{bus_legend}</div>')

    ranked_cams = valid[valid["camera_id"].map(lambda c: cam_avg.get(c, MIN_CARS) >= MIN_CARS)]
    quiet = sorted(set(valid["camera_id"]) - set(ranked_cams["camera_id"]), key=int)
    if len(ranked_cams) >= 2:
        def cam_rows(g):
            out = []
            for i, r in enumerate(g.itertuples()):
                place = cam_names.get(r.camera_id) or f"กล้อง {r.camera_id}"
                bits = [f"กล้อง {r.camera_id}"]
                if pd.notna(r.dist_m):
                    bits.append(f"{stn_names.get(r.nearest_station, r.nearest_station)} {r.dist_m:,.0f} ม.")
                if r.camera_id in cam_avg:
                    bits.append(f"เฉลี่ย {cam_avg[r.camera_id]:.1f} คัน/ชม.")
                bits.append(f"ฝน {r.n_rain_match} ชม.")
                out.append(f'<div class="row"><span class="n">0{i + 1}</span>'
                           f'<span class="s">{escape(place)}<span class="c">{escape(" · ".join(bits))}</span></span>'
                           f'<span class="g">{r.pct:+.0f}%</span></div>')
            return "".join(out)
        top = ranked_cams.sort_values("pct", ascending=False).head(3)
        low = ranked_cams.sort_values("pct").head(3)
        with st.container(key="camlists"):
            a, b = st.columns(2, gap="large")
            html('<div class="lbl">รถเพิ่มมากสุดตอนฝน</div>'
                 f'<div class="rank cams">{cam_rows(top)}</div>', a)
            html('<div class="lbl">รถลดมากสุดตอนฝน</div>'
                 f'<div class="rank cams">{cam_rows(low)}</div>', b)
        skipped = (f" · ไม่จัดอันดับกล้องที่รถเฉลี่ยไม่ถึง {MIN_CARS:.0f} คัน/ชม. ({', '.join(quiet)}) "
                   "เพราะรถคันเดียวก็ทำให้ % แกว่งเป็น ±100%" if quiet else "")
        note("% เพิ่ม = ชั่วโมงฝนเทียบชั่วโมงแห้งของกล้องเดียวกัน ที่ชั่วโมงและประเภทวันเดียวกัน · "
             "ฝน = จำนวนชั่วโมงฝนที่ใช้คำนวณ ยิ่งน้อยยิ่งไม่แน่นอน" + skipped)

    html('<div style="height:1.2rem"></div>')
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
        color, text = verdict(r["ci_lo"], r["ci_hi"])
        html(f'<div class="verdict"><div><div class="lbl">ข้อสรุป</div></div>'
             f'<div><div class="t">{escape(text)}</div>'
             f'<div class="lbl" style="margin-top:.35rem">ระยะ {cut} ม. · ถนน{escape(road)} · ฝน ≥ {rain_mm} มม. · '
             f'ตัด P{sat_pct}</div></div></div>')
        stats([("ส่วนต่าง Δ ไกล − ใกล้", f"{r['delta']:+.1f}", "หน่วย: จุด %"),
               ("ช่วงความเชื่อมั่น 95%", f"{r['ci_lo']:+.1f}…{r['ci_hi']:+.1f}", "bootstrap ระดับกล้อง"),
               ("p-value", f"{r['p_value']:.3f}", "Mann–Whitney"),
               ("กล้อง ใกล้ / ไกล", f"{int(r['n_near'])}/{int(r['n_far'])}", f"แบ่งที่ {cut} ม.")])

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
            fig.update_traces(marker=dict(size=4), line=dict(width=1))
            fig.add_hline(y=0, line_dash="dot", line_color=PANEL_MUTED, line_width=1)
            html(panel_head("การกระจายรายกล้อง · แต่ละจุด = กล้อง 1 ตัว"), left)
            chart(dark(fig).update_layout(showlegend=False), left)
            fig = px.scatter(valid, x="dist_m", y="pct", color="กลุ่ม", color_discrete_map=GROUP_COLORS,
                             hover_data=["camera_id", "nearest_station"],
                             labels={"dist_m": "ระยะถึงสถานีใกล้สุด (ม.)", "pct": "% รถเพิ่มตอนฝน"})
            fig.update_traces(marker=dict(size=6))
            fig.add_vline(x=cut, line_dash="dash", line_color=PANEL_MUTED, line_width=1,
                          annotation_text=f"{cut} ม.", annotation_font=dict(family=SANS, size=10, color=PANEL_MUTED))
            fig.add_hline(y=0, line_dash="dot", line_color=PANEL_MUTED, line_width=1)
            html(panel_head("ยิ่งไกลสถานี รถยิ่งเพิ่มไหม"), right)
            chart(dark(fig), right)

    s = (sens[(sens["road"] == road_key) & np.isclose(sens["rain_mm"], rain_mm) &
              (sens["sat_pct"] == sat_pct)].sort_values("cut_m")
         if sens is not None and road_key else pd.DataFrame())
    if len(s):
        fig = go.Figure(go.Scatter(
            x=s["cut_m"], y=s["delta"], mode="markers+lines", line=dict(color=YELLOW, width=1.5),
            error_y=dict(type="data", symmetric=False, color=YELLOW, thickness=1, width=6,
                         array=s["ci_hi"] - s["delta"], arrayminus=s["delta"] - s["ci_lo"]),
            marker=dict(size=8, color=YELLOW, symbol="square")))
        fig.add_hline(y=0, line_dash="dot", line_color=PANEL_MUTED, line_width=1)
        fig.update_layout(xaxis=dict(title="ระยะ (ม.)", tickvals=CUTS), yaxis_title="Δ (จุด %)")
        with st.container(key="panel-sens"):
            html(panel_head("ผลยังอยู่ไหมเมื่อเปลี่ยนระยะ 'ใกล้สถานี'",
                            '<span class="lbl">เส้นตั้ง = ช่วงความเชื่อมั่น 95%</span>'))
            chart(dark(fig, 280))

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
                 color_discrete_map={"วันฝนตก": STEEL, "วันแห้ง": YELLOW},
                 labels={"line": "", "passengers": "ผู้โดยสารเฉลี่ยต่อวัน"})
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1],
                                               font=dict(family=SANS, size=11, color=PANEL_MUTED)))
    fig.update_layout(bargap=.35)
    ts = d.groupby("date", as_index=False).agg(passengers=("passengers", "sum"), rain=("is_rain_day", "max"))
    line = px.line(ts, x="date", y="passengers", labels={"date": "", "passengers": "ผู้โดยสารรวม"})
    line.update_traces(line=dict(color="#6E6C66", width=1))
    rainy = ts[ts["rain"] == 1]
    line.add_trace(go.Scatter(x=rainy["date"], y=rainy["passengers"], mode="markers",
                              marker=dict(color=STEEL, size=5), name="วันฝนตก"))
    with st.container(key="panel-rider"):
        html(panel_head("ผู้โดยสารเฉลี่ยต่อวัน แยกสาย"))
        chart(dark(fig, 340))
        html(panel_head("ผู้โดยสารรวมรายวัน", f'<div class="legend"><span style="--c:{STEEL}">วันฝนตก</span></div>'))
        chart(dark(line, 250))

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
    rows = []
    for i in range(3):
        if ranked is not None and i < len(ranked):
            row = ranked.iloc[i]
            rows.append(f'<div class="row"><span class="n">0{i + 1}</span>'
                        f'<span class="s">{escape(str(row["station"]))}</span>'
                        f'<span class="c">กล้องใกล้ {int(row["n_near_cams"])} · ไกล {int(row.get("n_far_cams", 0))}</span>'
                        f'<span class="g">{row["gap"]:+.1f}</span></div>')
        else:
            rows.append(f'<div class="row"><span class="n">0{i + 1}</span><span class="na">{NA}</span>'
                        f'<span class="c"></span><span class="na">{NA}</span></div>')
    html('<div class="lbl" style="margin-top:.4rem">3 อันดับแรก · ส่วนต่าง % เพิ่ม (ไกล − ใกล้)</div>'
         f'<div class="rank">{"".join(rows)}</div>')

    if stn is None:
        empty("อันดับสถานี", ["station_insight.csv"])
        st.stop()
    if stn.empty:
        st.info(f"{NA} — ไม่มีสถานีที่มีกล้องทั้งใกล้และไกลพอให้เทียบ")
        st.stop()

    top = stn.sort_values("gap", ascending=True)
    fig = px.bar(top, x="gap", y="station", orientation="h",
                 color=np.where(top["gap"] > 0, "ไกล > ใกล้", "ไกล ≤ ใกล้"),
                 color_discrete_map={"ไกล > ใกล้": YELLOW, "ไกล ≤ ใกล้": STEEL},
                 labels={"station": "", "gap": "ส่วนต่าง % เพิ่ม (ไกล − ใกล้)", "color": ""},
                 hover_data={"n_near_cams": True, "n_far_cams": True})
    fig.update_layout(bargap=.45)
    with st.container(key="panel-stations"):
        html(panel_head("ทุกสถานีที่มีกล้องพอเทียบ"))
        chart(dark(fig, max(300, 30 * len(top) + 80)))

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
