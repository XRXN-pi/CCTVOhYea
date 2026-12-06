import io
import time
import requests

UA = "DSDE-Project-scraper (chris.sophos977@gmail.com)"

def fetch_base(url: str, *, method: str = "GET", params: dict = None, data = None) -> requests.Response:
  return requests.request(method, url, params=params, data=data, headers={ "User-Agent": UA })

def fetch(url: str, *, method: str = "GET", params: dict = None, data = None) -> str:
  return fetch_base(url, method=method, params=params, data=data).text

def fetch_io(url: str, *, method: str = "GET", params: dict = None, data = None):
  return io.BytesIO(fetch_base(url, method=method, params=params, data=data).content)

def fetch_json(url: str, *, method: str = "GET", params: dict = None, data = None):
  return fetch_base(url, method=method, params=params, data=data).json()

OVERPASS_BASE = "https://overpass-api.de/api/interpreter"

def fetch_overpass(query: str):
  wait = 10
  for attempt in range(6):                   # server เต็มบ่อย ให้รอแล้วลองใหม่
    res = fetch_base(OVERPASS_BASE, method="POST", data=f"data=[out:json];{query}")
    if res.status_code == 200:
      return res.json()["elements"]
    print(f"Overpass returned {res.status_code}, waiting {wait}s")
    time.sleep(wait)
    wait *= 2
  res.raise_for_status()
