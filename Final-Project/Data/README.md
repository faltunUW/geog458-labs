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
| processed/flight_trips.json | Aircraft identifiers, model, callsign, associated airports, path coordinates, relative timestamps, altitude, speed, and heading. |
| processed/flight_trips.json.gz | The same animation data compressed for a smaller download. |
| processed/flight_trips_metadata.json | UTC origin, units, study period, airport points, processing settings, data totals, and model names and groups. |
| processed/hourly_airport_counts.csv | Hour index, associated airport, aircraft model, and distinct observed aircraft. |
| coverage_summary.json and coverage_by_hour.csv | Initial checks confirming usable observations near all three airports on both dates. These checks examine each area independently. |
| download_manifest.json | Original source URLs, file sizes, and SHA256 checksums. The airport checksum refers to the full original CSV rather than the three-row GitHub subset. |

## Preparation

I adapted the pandas conversion workflow from the Lab 5 AccessAIS CSV converter. I validate aircraft identifiers, timestamps, and coordinates, remove stale reports, keep the last duplicate aircraft/time record, and sort observations chronologically. Like Lab 5, I use a shared UTC reference, aligned path and timestamp arrays, and latest valid static attributes. The aircraft model uses the latest valid model for that aircraft across the two input files.

The aircraft JSON reader, airport-track association, path splitting, sampling, and hourly counts are additions for this project. I split paths at gaps longer than 120 seconds and detected flight-leg changes. I do not split or clip paths when they leave the vicinity of an airport. Continuous paths can span midnight between the two source files. I keep the first and last position and sample the middle about every five seconds. Aircraft positions between samples are interpolated during playback.

The metadata also use the `desc` model names already present in the downloaded aircraft records. If a code has multiple descriptions, I keep the variants together. I group models for readability as airliners/transport, business jets, general aviation/utility, helicopters, and military models. These are broad design groups, not verified ownership or flight-purpose categories. Missing names stay marked as unavailable. The model codes and hourly counts are unchanged.

The chart uses valid observations before this sampling. I link a continuous track to each airport that has at least one nearby report on that track. Nearby reports use the nearest airport within 5 km. This distance is only an association rule: all observed positions on the matched track remain available across the full study region, and no airport circles are drawn. A track can be linked to multiple airports. In the all-aircraft view, its color uses the airport with the most nearby reports on that track. In an airport view, matched tracks use the selected airport color. Hourly airport counts cover the full associated tracks, while the regional count deduplicates aircraft across the whole study area. These are observed aircraft, including ground activity and possible overflights, rather than official airport operations.

The initial coverage checks counted observations inside each airport radius. The dashboard now follows complete associated regional tracks, so its airport counts use a different spatial scope. I keep the worldwide archives locally in raw/; they are not included in the repository. The regional inputs and prepared website data are included.

## Attribution

Aircraft data are from ADSB.lol contributors. The flight source subsets and derived flight datasets are provided under [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Airport records are from OurAirports and are public domain. The map also displays Mapbox and OpenStreetMap attribution.
