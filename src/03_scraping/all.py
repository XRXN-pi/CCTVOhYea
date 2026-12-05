import scrape_osm  # noqa: F401  (รันตอน import)
import scrape_stations
import fetch_ridership
import fetch_weather

scrape_stations.main()
fetch_ridership.main()
fetch_weather.main()
