import re
from pathlib import Path
import pandas as pd
from bs4 import BeautifulSoup, Tag
from .fetch import *

OUT = Path("data/external/stations.csv")

# Wikipedia
route_pages = [
  "Sukhumvit_Line",
  "Silom_Line",
  "Gold_Line_(Bangkok)",
  "Blue_Line_(Bangkok)",
  "Purple_Line_(Bangkok)",
  # "Pink_Line_(Bangkok)", # wikipedia has incomplete coordinate data
  "Yellow_Line_(Bangkok)",
  "Dark_Red_Line_(Bangkok)",
  "Light_Red_Line_(Bangkok)",
  "Airport_Rail_Link_(Bangkok)",
]
stations_section_id = [
  "Stations",
  "List_of_stations",
]
exclude_section_id = [
  "Under_construction",
]

# OSM
refs = {
  "MRT Pink": "MRT Pink Line",
  "IMPACT Link": "MRT Muang Thong Thani Line",
}

def main():
  if OUT.exists(): return
  station_data = wiki_stations() + osm_stations()

  df = pd.DataFrame(data=station_data, columns=["code", "route", "station", "lat", "lon", "color"])
  df.to_csv(OUT, index=False)

def wiki_stations():
  stations_section = f":is({",".join(f"section:has(> #{id})" for id in stations_section_id)})"
  exclude_section = f":is({",".join(f"section:has(> #{id})" for id in exclude_section_id)})"

  station_data = []
  for route_page in route_pages:
    route_html = fetch(f"https://en.wikipedia.org/api/rest_v1/page/html/{route_page}")
    route_soup = BeautifulSoup(route_html, "html.parser")
    route_infobox = route_soup.select_one("table.infobox")
    route_infobox_header = route_infobox.select_one("th.infobox-above")
    color = re.search(r"#[\da-f]+", route_infobox_header["style"], re.I)[0].lower()
    if len(color) == 4: color = f"#{color[1]*2}{color[2]*2}{color[3]*2}"
    route_name = (route_infobox_header.select_one(".fn") or route_infobox_header).text.strip()
    print(f"===== {route_name} =====")

    stations_tables = route_soup.select(f"{stations_section} table.wikitable:not({exclude_section} *)")
    station_links = [
      (station_row.select_one("td > a[rel='mw:WikiLink']"), station_row.select_one(f"td:nth-child({code_col + 1})"))
      for stations_table in stations_tables
      for stations_table, code_header in [(stations_table, stations_table.find(name=re.compile(r"th|td"), string="Code"))]
      for stations_table, code_col in [(stations_table, col_idx(code_header))]
      for station_row in stations_table.select("tr:has(a[rel='mw:WikiLink'])")
      if not station_row.has_attr("bgcolor")
    ]
    stations = [(link["href"][2:], link.text, code_elem) for link, code_elem in station_links]
    for station_page, station_name, code_elem in stations:
      station_html = fetch(f"https://en.wikipedia.org/api/rest_v1/page/html/{station_page}")
      station_soup = BeautifulSoup(station_html, "html.parser")
      # station_infobox = station_soup.select_one("table.infobox")
      station_code = (code_elem.select_one("span") or code_elem).text.strip() or re.search(r"(?<=_)\w+(?=\.(?:svg|png)$)", code_elem.find(name="img")["resource"])[0]
      station_geo = station_soup.select_one(".geo")
      lat, lon = map(float, station_geo.text.split("; ")) if station_geo else (None, None)
      print(f"  {station_code} {station_name}")

      station_data.append([station_code, route_name, station_name, lat, lon, color])
  return station_data

def col_idx(tag: Tag):
  index = 0
  for cell in tag.parent.find_all(recursive=False):
    if cell is tag: break
    if cell.has_attr("colspan"):
      index += int(cell["colspan"])
    else:
      index += 1
  return index

def osm_stations():
  routes: list[list] = []
  query = "".join(f'rel[ref="{ref}"];out tags 1;rel[ref="{ref}"];node(r);out body;' for ref in refs.keys())
  elems = fetch_overpass(query)
  for el in elems:
    if el["type"] == "relation":
      routes.append([])
      tags = el["tags"]
      route_name = refs[tags["ref"]]
      color = tags["colour"].lower()
    elif el["type"] == "node":
      tags = el["tags"]
      station_code = tags["ref"]
      station_name = tags["name:en"]
      lat, lon = el["lat"], el["lon"]
      routes[-1].append([station_code, route_name, station_name, lat, lon, color])
  for route in routes:
    route.sort(key=lambda x: x[0])
  return [station for route in routes for station in route]

if __name__ == "__main__":
  main()
