import pandas as pd

CAM_INFO = "data/raw/100_cameras/cctv_info.csv"
OUT = "data/interim/camera_locations.csv"

def main():
  cam_info = pd.read_csv(CAM_INFO, usecols=["camera_id", "latitude", "longitude"]).rename(columns={ "camera_id": "camera_id", "latitude": "lat", "longitude": "lon" })
  cam_info.to_csv(OUT, index=False)

if __name__ == "__main__":
  main()
