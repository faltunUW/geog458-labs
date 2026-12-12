# Seattle Area Air Traffic Tracker

GEOG 458 final project by Faruk Altun.

[Open the interactive map](https://faltunuw.github.io/geog458-labs/Final-Project/Farukaltun_finalproject.html)

## Project idea and audience

For my final project, I wanted to take something I enjoyed in the earlier labs and develop it further to something that is useful and understandable by any user. I wanted to create a map that is informative while being interesting. In Lab 5, I liked watching the vessels move across the map and using the controls to explore their paths. I wanted to implement a similar idea with aircraft around the 3 major airports in the Seattle and Everett area. My main intention was to create a map where someone could watch recorded aircraft movements, choose different models, and compare activity around Sea-Tac, Boeing Field, and Paine Field.

I made this project for local residents, students, and people interested in aviation while they are getting a nice map view. I also wanted for people without much knowledge of aircraft or GIS to be able to explore it. The main questions are simple: Where were aircraft moving? How did observed activity change throughout the day? How did the patterns around the three airports compare? The map replays observations using the recorded historical datasets, so the viewers can return to the same time and explore different selections with their details.

## Study period

I chose the November 12 and 13, 2026 UTC archives because I wanted to examine activity before and during the [November 13 FAA nationwide ground stop](https://en.wikipedia.org/wiki/2026_FAA_nationwide_ground_stop), which followed air traffic control communications problems. In Seattle time, these archives cover November 11 at 4 p.m. through November 13 at 4 p.m. PST. This difference between UTC and local time was important to explain as well. The observations include part of the ground stop, but the data end before it was lifted, so the map does not show the full disruption or the recovery afterward.

## Design

My design sketch was a full-screen map with a control panel on the left. The panel includes my name and project title in the panel. The airport and aircraft-model filters, playback controls, time slider, and the hourly chart. I wanted the map to cover most of the screen space with a dark basemap and give each airport a consistent color: orange for Sea-Tac, green for Boeing Field, and purple for Paine Field. I kept the controls together on the left as it was done in lab 6.

## Data and workflow

The aircraft observations were taken from the [ADSB.lol historical archive](https://www.adsb.lol/docs/open-data/historical). I used compressed JSON files containing aircraft traces from the Seattle–Everett region. The observations include coordinates, timestamps, aircraft identifiers, model codes, and reported movement information. Airport locations came from [OurAirports](https://ourairports.com/data/) in CSV format. The prepared dataset contains 1,731 distinct regional aircraft and approximately 1.48 million cleaned observations. The website loads prepared JSON paths, metadata, and a CSV containing hourly aircraft counts.

For data preparation, I adapted the pandas workflow from the Lab 5 converter. The script checks identifiers, times, and coordinates, removes stale reports, keeps the last duplicate observation, and sorts the records chronologically. It then groups positions into paths with matching timestamps. All aircraft share the same UTC reference time. To keep the animation manageable, I sampled positions about every five seconds while preserving segment endpoints. Gaps longer than 120 seconds remain disconnected. The hourly counts use cleaned observations before animation sampling.

I used Mapbox GL JS for the main map, deck.gl for the moving aircraft and trails, and D3 for the charts. Following the structure of Labs 5 and 6, I kept the page layout, CSS, and browser JavaScript together in one HTML file. The Python converter remains separate because it prepares the data before the website loads. The interactive timeline developed from the [kepler.gl Time Playback Guide](https://docs.kepler.gl/docs/user-guides/h-playback) from my Lab 5 feature proposal, upon the feedback of my TA. Basically selecting an hour in the chart that moves the animation to that time.

## Challenges and improvements

One issue was how the airport filters handled flight paths. An earlier version displayed five-kilometer circles and split paths when aircraft left those areas. This made the simulation feel too limited. I removed the circles and changed the preparation process so the aircrafts from the certain airport selection keeps existing in the map continuously across the study region. I also checked the published website after a deployment failed, because pushing the code did not immediately mean the updated page was available.

Feedback helped me improve parts that seemed clear to me while I was building the project. I added titles to both chart axes, displayed the dates directly on the charts, and marked the [FAA ground-stop order at 12:54 p.m. PST](https://www.fly.faa.gov/ois/oisedit/adv_oisedit_dis?day=11132026&gstop=196093&number=111). I added full aircraft names and broad model groups to the filter and hover popups so that when hovering over an interesting aircraft, we can also see what type it is. This makes codes such as A20N easier to understand that it is a Airliners/Transport type aircraft. Then I shortened repeated explanations and moved longer details into “About the data.” part.

The comparison feature inspired by the side-by-side idea from Lab 6. It now includes two zoomed in/cropped airport maps above two hourly charts. Both maps use the same zoom level and follow the shared playback time and aircraft-model filter. The charts use matching axes, which helps users to compare their patterns. I tested airport selections, playback, chart clicks, and the layout at desktop and it worked fine.

## Reflection and conclusion

I marked the ground stop on the charts to help viewers compare activity before and during the event. However, I cannot assume that every drop happened because of the ground stop. Slower periods and [missing receiver coverage](https://www.adsb.lol/docs/ads-b-faq#why-is-a-flight-missing) can also lower the counts. I would need additional information, such as airport operation records or flight cancellation data, to better explain those reasons and changes.

The Seattle Area Air Traffic Tracker puts recorded aircraft movements and hourly activities into one interactive map of Sea-Tac, Boeing Field, and Paine Field. It has playback controls, filters, and comparison maps that help users explore how recorded activities change across the region. The project also provides context for the November 13 FAA ground stop while remembering that the conclusion is not only subjected to the receiver coverage and the limited study period.

## AI disclosure

I used code from Labs 5 and 6 as a starting point for the data converter, map, and charts. ChatGPT 6.1Sol helped me adapt and write the code, debug it, test it, and prepare the documentation. It also helped me organize and revise the final report. The flight project idea, study area, dates, datasets, and design choices came from me.

## Run locally

From the Final-Project folder, run:

```sh
python3 -m http.server 8787 --bind 127.0.0.1
```

Open [the local map](http://127.0.0.1:8787/Farukaltun_finalproject.html) and keep the server running. Internet access is needed for Mapbox and the map/chart libraries.

To rebuild the prepared data with pandas installed, run:

```sh
python3 prepare_data.py
```

See [Data/README.md](Data/README.md) for dataset links, processing details, and attribution. The worldwide archives remain local; regional inputs and prepared data are included in the repository.
