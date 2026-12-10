# Project data

I downloaded the November 12 and 13, 2026 UTC aircraft archives and kept the Seattle–Everett records. The map uses WGS84 longitude and latitude. Source timestamps are in UTC, and the page displays America/Los_Angeles time. Reported altitude is in feet and ground speed is in knots.

## Sources

- [ADSB.lol historical-data documentation](https://www.adsb.lol/docs/open-data/historical)
- [November 12 aircraft archive](https://github.com/adsblol/globe_history_2026/releases/tag/v2026.11.12-planes-readsb-prod-0)
- [November 13 aircraft archive](https://github.com/adsblol/globe_history_2026/releases/tag/v2026.11.13-planes-readsb-prod-0)
- [Aircraft trace format and field definitions](https://github.com/wiedehopf/readsb/blob/dev/README-json.md#trace-jsons)
- [OurAirports airport CSV and documentation](https://ourairports.com/data/)

## Files

| File or folder | Contents |
| --- | --- |
| airports.csv | OurAirports records used to locate KSEA, KBFI, and KPAE. The GitHub copy keeps only these three airport rows. |
| seattle_subset/*.jsonl.gz | The two regional aircraft source files, with one aircraft trace per line. |
| processed/flight_trips.json | Aircraft identifiers, model, callsign, airport area, path coordinates, relative timestamps, altitude, speed, and heading. |
| processed/flight_trips.json.gz | The same animation data compressed for a smaller download. |
| processed/flight_trips_metadata.json | UTC origin, units, study period, airport points, processing settings, and data totals. |
| processed/hourly_airport_counts.csv | Hour index, airport area, aircraft model, and distinct observed aircraft. |
| processed/airport_areas.geojson | The three 5 km airport areas drawn on the map. |
| coverage_summary.json and coverage_by_hour.csv | Initial checks confirming usable observations near all three airports on both dates. These checks examine each area independently. |
| download_manifest.json | Original source URLs, file sizes, and SHA256 checksums. The airport checksum refers to the full original CSV rather than the three-row GitHub subset. |

## Preparation

I adapted the pandas conversion workflow from the Lab 5 AccessAIS CSV converter. I validate aircraft identifiers, timestamps, and coordinates, remove stale reports, keep the last duplicate aircraft/time record, and sort observations chronologically. Like Lab 5, I use a shared UTC reference, aligned path and timestamp arrays, and latest valid static attributes. The aircraft model uses the latest valid model for that aircraft across the two input files.

The aircraft JSON reader, airport-area assignment, path splitting, sampling, and hourly counts are additions for this project. I split paths at gaps longer than 120 seconds, detected flight-leg changes, and airport-area changes. Continuous paths can span midnight between the two source files. I keep the first and last position and sample the middle about every five seconds. Aircraft positions between samples are interpolated during playback.

The chart uses valid observations before this sampling. I count distinct aircraft per UTC hour and assign overlapping 5 km areas to the nearest airport. The regional count deduplicates aircraft across the whole study area. These counts describe observed presence, including ground activity and possible overflights, rather than official airport operations.

The coverage-check counts may differ from the dashboard counts because the initial checks examine each airport radius independently. I keep the worldwide archives locally in raw/; they are not included in the repository. The regional inputs and prepared website data are included.

## Attribution

Aircraft data are from ADSB.lol contributors. The flight source subsets and derived flight datasets are provided under [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Airport records are from OurAirports and are public domain. The map also displays Mapbox and OpenStreetMap attribution.
