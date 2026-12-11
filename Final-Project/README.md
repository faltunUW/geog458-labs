# Seattle Area Air Traffic Through the Day

GEOG 458 final project by Faruk Altun.

## My project idea

For this project, I wanted to take the vessel animation from Lab 5 and try it with aircraft. I enjoyed watching the Miami vessel paths, and I wanted to see how flights move around Seattle and Everett during a short period. I also wanted to use the side-by-side comparison idea from Lab 6 to compare activity near Sea-Tac, Boeing Field, and Paine Field.

The map is for local residents, students, and people interested in aviation. I used Mapbox GL JS for the full-screen map, deck.gl for the moving aircraft, and D3 for the hourly charts. The controls are in a dark panel on the left, like my lab maps.

## Using the map

From the Final-Project folder, run:

```sh
python3 -m http.server 8787 --bind 127.0.0.1
```

Then open [the local map](http://127.0.0.1:8787/Farukaltun_finalproject.html). The server needs to stay running while the map is open. Opening Farukaltun_finalproject.html directly will not load the data correctly. Internet access is needed for Mapbox and the map/chart libraries. I reused my public Mapbox token from Lab 5.

- Press Play, move the time slider, or change the playback speed to explore the recorded flights.
- Choose an airport and aircraft model, or hover over an aircraft for its reported details.
- Model options include only models with animated tracks, with full names and broad design groups. Hovering over an aircraft shows its model code and group, followed by the full model name. These groups describe the model, rather than confirming a flight's operator or purpose.
- Select an hour in the chart to move the map to that time.
- Use Compare airports to view two airport detail maps above hourly charts with matching axes. Both maps use the same zoom and follow the main playback time and aircraft-model filter. Play or pause inside the comparison, or select a chart hour to change the time.
- Use Hide and Show to manage the left panel, or Reset view to return to the starting view.

## Dates and datasets

I used the November 12 and 13, 2026 UTC archives. These cover November 11 at 4 p.m. through November 13 at 4 p.m. PST. The map displays Seattle local time and starts at November 12, 11 a.m. PST.

I chose these dates to explore activity before and during the [November 13 FAA nationwide ground stop](https://en.wikipedia.org/wiki/2026_FAA_nationwide_ground_stop), which followed communications problems. The charts label both axes and dates, and mark the [FAA order issued at 12:54 p.m. PST](https://www.fly.faa.gov/ois/oisedit/adv_oisedit_dis?day=11132026&gstop=196093&number=111). The data end at 4 p.m., before the stop was lifted. This context does not establish the cause of every drop in the chart. [Receiver coverage](https://www.adsb.lol/docs/ads-b-faq#why-is-a-flight-missing) can also affect the observations.

Flight observations came from [ADSB.lol](https://www.adsb.lol/docs/open-data/historical), and airport locations came from [OurAirports](https://ourairports.com/data/). The prepared regional data contain 1,731 distinct aircraft. Source links, fields, processing steps, and attribution are in [Data/README.md](Data/README.md).

Airport selections show complete continuous tracks across the Seattle–Everett study region. I associate a track with an airport when a report passes within 5 km of it, using the nearest airport if proximity areas overlap. This only links the track to an airport; it does not limit where the track is displayed. A track can be associated with more than one airport. The hourly charts count distinct aircraft on these regional tracks, including possible overflights and ground activity, rather than official takeoffs or landings. Missing reception can also affect the results.

## How I organized the code

| File | What it does |
| --- | --- |
| Farukaltun_finalproject.html | Contains the page layout, CSS styles, and browser JavaScript together, like Labs 5 and 6. It loads the data and connects Mapbox, deck.gl, controls, and D3 charts. |
| prepare_data.py | Adapts the Lab 5 converter to clean aircraft observations and create animation paths and hourly counts. |
| Data/processed | Contains the files loaded by the website. |
| Data/seattle_subset | Contains the regional source inputs used by the preparation script. |

In the script block in Farukaltun_finalproject.html, applyFilters updates the map and chart together, renderFrame draws the aircraft and trails, and updateComparison updates the two airport detail maps and gives both charts the same scale. I reuse the same flight layers for all three maps and create the detail maps when the comparison first opens. These follow the map and chart patterns I worked with in Labs 5 and 6.

I adapted the Lab 5 AccessAIS converter's pandas cleaning, keep-last deduplication, chronological sorting, shared UTC time axis, grouped path arrays, static attributes, and JSON writing. I added the aircraft JSON reader, airport-track associations, path splitting, animation sampling, and hourly summaries for this flight project.

To rebuild the prepared data from the included regional inputs, run:

```sh
python3 prepare_data.py
```

The preparation script uses pandas, like the Lab 5 notebook. If it is not installed in my local Python environment, I can install it with `python3 -m pip install pandas`. The original worldwide archives stay in my local working folder and are excluded from GitHub because of their size.

## AI disclosure

I used code from Labs 5 and 6 as a starting point for the data converter, map, and charts. ChatGPT 6.1Sol helped me adapt and write the code, debug it, test it, and prepare the documentation. The flight project idea, study area, dates, datasets, and design choices came from me.
