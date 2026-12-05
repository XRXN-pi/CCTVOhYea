import io
import requests

UA = "DSDE-Project-scraper (chris.sophos@gmail.com)"

def fetch_base(url: str, *, method: str = "GET", params: dict = None, data = None) -> requests.Response:
  return requests.request(method, url, params=params, data=data, headers={ "User-Agent": UA })

def fetch(url: str, *, method: str = "GET", params: dict = None, data = None) -> str:
  return fetch_base(url, method=method, params=params, data=data).text

def fetch_io(url: str, *, method: str = "GET", params: dict = None, data = None):
  return io.BytesIO(fetch_base(url, method=method, params=params, data=data).content)

def fetch_json(url: str, *, method: str = "GET", params: dict = None, data = None):
  return fetch_base(url, method=method, params=params, data=data).json()
