import io
import requests

UA = "DSDE-Project-scraper (chris.sophos@gmail.com)"

def fetch_base(url: str, params: dict = None) -> requests.Response:
  return requests.get(url, params=params, headers={ "User-Agent": UA })

def fetch(url: str, params: dict = None) -> str:
  return fetch_base(url, params).text

def fetch_io(url: str, params: dict = None):
  return io.BytesIO(fetch_base(url, params).content)

def fetch_json(url: str, params: dict = None):
  return fetch_base(url, params).json()
