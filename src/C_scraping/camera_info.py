import pandas as pd
from .fetch import *
from ..geo import haversine_m

CAM_INFO = "data/raw/100_cameras/cctv_info.csv"
STATION_INFO = "data/external/stations.csv"
ROAD_INFO = "data/external/osm_camera_road.csv"

OUT_INTERIM = "data/interim/camera_locations.csv"
OUT = "data/processed/cam_meta.csv"

def main():
  cam_info = pd.read_csv(CAM_INFO, usecols=["camera_id", "latitude", "longitude"]).rename(columns={ "camera_id": "camera_id", "latitude": "lat", "longitude": "lon" })
  cam_info.to_csv(OUT_INTERIM, index=False)

  stations = pd.read_csv(STATION_INFO)
  road = pd.read_csv(ROAD_INFO)
  cam_info[["dist_m", "nearest_station"]] = cam_info.apply(lambda row: get_closest_station((row["lat"], row["lon"]), stations), axis=1)
  cam_info = cam_info.merge(road[["camera_id", "road_type"]], on="camera_id", how="left")
  cam_info.to_csv(OUT, index=False)

def get_closest_station(point: tuple[int, int], stations: pd.DataFrame):
  distances = stations.apply(lambda st: haversine_m(point, (st["lat"], st["lon"])), axis=1)
  closest_idx = distances.idxmin()
  return pd.Series([round(distances[closest_idx], 3), stations.loc[closest_idx, "code"]])

if __name__ == "__main__":
  main()
