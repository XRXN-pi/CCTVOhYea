import os

for folder in ["raw", "external", "interim", "processed"]:
  os.makedirs(f"data/{folder}", exist_ok=True)

from . import A_index_images
from . import B_detect_vehicles
from . import C_scraping
from . import D_clean_join
from . import E_analysis

A_index_images.main()
C_scraping.main()
B_detect_vehicles.main()
D_clean_join.main()
E_analysis.main()
