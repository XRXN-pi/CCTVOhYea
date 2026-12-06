from . import load_cameras
from . import get_stations
from . import fetch_osm
from . import camera_info
from . import fetch_ridership
from . import fetch_weather

def main():
  print("======== scraping ========")
  load_cameras.main()
  get_stations.main()
  fetch_osm.main()
  camera_info.main()
  fetch_ridership.main()
  fetch_weather.main()
