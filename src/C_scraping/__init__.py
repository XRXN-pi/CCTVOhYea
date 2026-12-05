from . import scrape_stations
from . import camera_info
from . import fetch_ridership
from . import fetch_weather

def main():
  print("======== C ========")
  scrape_stations.main()
  camera_info.main()
  fetch_ridership.main()
  fetch_weather.main()
