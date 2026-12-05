import os

for folder in ["raw", "external", "interim", "processed"]:
  os.makedirs(f"data/{folder}", exist_ok=True)

from . import index_images
from . import detect_vehicles
from . import scraping
from . import clean_join
from . import analysis

index_images.main()
scraping.main()
detect_vehicles.main()
clean_join.main()
analysis.main()
