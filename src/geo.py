import numpy as np

def haversine_m(a: tuple[float, float], b: tuple[float, float]):
  lat1, lon1 = a
  lat2, lon2 = b
  R = 6371000
  p1, p2 = np.radians(lat1), np.radians(lat2)
  dphi = p2 - p1
  dl = np.radians(lon2 - lon1)
  a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
  return 2 * R * np.arcsin(np.sqrt(a))
