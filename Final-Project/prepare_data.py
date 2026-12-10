from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime, timezone
import csv, gzip, json, math

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'Data'
OUT = DATA / 'processed'
ORIGIN = datetime(2026, 11, 12, tzinfo=timezone.utc).timestamp()
END = ORIGIN + 48 * 3600
RADIUS = 5000
GAP = 120
SAMPLE = 5
COLORS = {'KSEA': [239, 151, 67], 'KBFI': [57, 180, 131], 'KPAE': [171, 135, 238], 'REGION': [209, 227, 240]}

# I use distance from the airport point to check the 5 km area.
def distance(lat, lon, airport):
    a, b = math.radians(lat), math.radians(airport['lat'])
    q = math.sin((b-a)/2)**2 + math.cos(a)*math.cos(b)*math.sin(math.radians(airport['lon']-lon)/2)**2
    return 12742017.6 * math.asin(min(1, math.sqrt(q)))

def main():
    OUT.mkdir(exist_ok=True)
    labels = {'KSEA': 'Sea-Tac', 'KBFI': 'Boeing Field', 'KPAE': 'Paine Field'}
    with (DATA/'airports.csv').open(newline='', encoding='utf-8-sig') as f:
        airports = [{'id': r['ident'], 'name': labels[r['ident']], 'fullName': r['name'], 'lat': float(r['latitude_deg']), 'lon': float(r['longitude_deg']), 'elevation': float(r['elevation_ft']), 'color': COLORS[r['ident']]} for r in csv.DictReader(f) if r['ident'] in labels]
    airports.sort(key=lambda a: ['KSEA','KBFI','KPAE'].index(a['id']))
    # A set lets me count an aircraft once per hour instead of counting every report.
    counts = defaultdict(set)
    trips = []
    aircraft_types = Counter()
    totals = Counter()
    unique_aircraft = set()
    def add_segment(points, aircraft, callsign):
        if len(points)<2 or points[-1][0]<=points[0][0]: return
        # I keep the first and last point and sample the middle about every five seconds.
        sampled = [points[0]]
        for i, p in enumerate(points[1:-1], 1):
            if p[0]-sampled[-1][0]>=SAMPLE or points[i+1][0]-p[0]>GAP-SAMPLE: sampled.append(p)
        sampled.append(points[-1])
        trips.append({'id': len(trips), 'aircraftId': aircraft['icao'], 'registration': aircraft.get('r') or '', 'type': aircraft.get('t') or 'Unknown', 'callsign': callsign, 'area': points[0][6], 'path': [[p[2],p[1]] for p in sampled], 'timestamps': [round(p[0]-ORIGIN,2) for p in sampled], 'altitudes': [p[3] for p in sampled], 'speeds': [p[4] for p in sampled], 'headings': [p[5] for p in sampled]})
    for day in ['2026-11-12','2026-11-13']:
        with gzip.open(DATA/'seattle_subset'/f'seattle_traces_{day}.jsonl.gz','rt') as f:
            for line in f:
                aircraft=json.loads(line)
                typ=aircraft.get('t') or 'Unknown'
                hexid=aircraft['icao']
                current=[]; previous=None; callsign=''; observed=False
                for p in aircraft['trace']:
                    t=aircraft['timestamp']+p[0]
                    if not ORIGIN<=t<END: continue
                    lat,lon=p[1:3]
                    if not (isinstance(lat,(int,float)) and isinstance(lon,(int,float)) and math.isfinite(lat) and math.isfinite(lon)):continue
                    if int(p[6] or 0)&1:
                        totals['stale_points_removed']+=1
                        continue
                    if isinstance(p[8],dict) and p[8].get('flight'):callsign=p[8]['flight'].strip()
                    near=[]
                    for a in airports:
                        if abs(lat-a['lat'])<0.046 and abs(lon-a['lon'])<0.071:
                            d=distance(lat,lon,a)
                            if d<=RADIUS:near.append((d,a['id']))
                    area=min(near)[1] if near else 'REGION'
                    hour=int((t-ORIGIN)//3600)
                    alt=p[3] if isinstance(p[3],(int,float)) and math.isfinite(p[3]) else None
                    speed=round(p[4],1) if isinstance(p[4],(int,float)) and math.isfinite(p[4]) else None
                    heading=round(p[5],1) if isinstance(p[5],(int,float)) and math.isfinite(p[5]) else 0
                    point=(t,round(lat,6),round(lon,6),alt,speed,heading,area)
                    if previous and t<=previous[0]:
                        totals['duplicate_or_out_of_order_points_removed']+=1
                        continue
                    for key in [('ALL','ALL'),('ALL',typ)]+([(area,'ALL'),(area,typ)] if area!='REGION' else []):
                        counts[(hour,*key)].add(hexid)
                    # I start a new path when there is a long gap, a new area, or a new flight leg.
                    if previous and (t-previous[0]>GAP or area!=previous[6] or int(p[6] or 0)&2):
                        add_segment(current,aircraft,callsign)
                        current=[]
                    current.append(point)
                    previous=point
                    totals['valid_observations']+=1
                    observed=True
                add_segment(current,aircraft,callsign)
                if observed:
                    unique_aircraft.add(hexid)
                    aircraft_types[typ]+=1
        print('Prepared '+day,flush=True)
    # I save the path and timestamp arrays in the format used by my Lab 5 map.
    payload=json.dumps(trips,separators=(',',':')).encode()
    (OUT/'flight_trips.json').write_bytes(payload)
    (OUT/'flight_trips.json.gz').write_bytes(gzip.compress(payload,compresslevel=6,mtime=0))
    with (OUT/'hourly_airport_counts.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['hour_index','airport','aircraft_type','distinct_aircraft'])
        for (hour,airport,typ), ids in sorted(counts.items()):w.writerow([hour,airport,typ,len(ids)])
    features=[]
    for a in airports:
        ring=[]
        for step in range(73):
            angle=2*math.pi*step/72
            lat=a['lat']+math.degrees(RADIUS/6371008.8)*math.cos(angle)
            lon=a['lon']+math.degrees(RADIUS/(6371008.8*math.cos(math.radians(a['lat']))))*math.sin(angle)
            ring.append([lon,lat])
        features.append({'type':'Feature','properties':{'id':a['id'],'name':a['name'],'color':'#%02x%02x%02x'%tuple(a['color'])},'geometry':{'type':'Polygon','coordinates':[ring]}})
    (OUT/'airport_areas.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},separators=(',',':')))
    meta={'time_origin_utc':'2026-11-12T00:00:00Z','end_time_utc':'2026-11-14T00:00:00Z','duration_seconds':172800,'display_timezone':'America/Los_Angeles','start_time_local':'November 11, 2026, 4:00 p.m. PST','end_time_local':'November 13, 2026, 4:00 p.m. PST','airports':airports,'airport_radius_m':RADIUS,'sampling_interval_seconds':SAMPLE,'maximum_gap_seconds':GAP,'distinct_regional_aircraft':len(unique_aircraft),'segment_count':len(trips),'animation_points':sum(len(t['path']) for t in trips),'types':sorted(aircraft_types),'observation_statistics':dict(totals),'counting_method':'Unique aircraft identifiers per UTC hour from valid source observations. Assign overlapping 5 km airport areas to the nearest airport. ALL deduplicates aircraft across the complete region. Counts include ground observations and possible overflights, not airport operations. Chart counts use observations before animation sampling.','source_links':{'flight_data':'https://www.adsb.lol/docs/open-data/historical','airports':'https://ourairports.com/data/'}}
    (OUT/'flight_trips_metadata.json').write_text(json.dumps(meta,indent=2))
    assert trips and all(len(t['path'])==len(t['timestamps'])==len(t['altitudes'])==len(t['speeds'])==len(t['headings']) for t in trips)
    assert all(all(0<b-a<=GAP for a,b in zip(t['timestamps'],t['timestamps'][1:])) for t in trips)
    print(json.dumps({k:meta[k] for k in ['distinct_regional_aircraft','segment_count','animation_points','observation_statistics']},indent=2))
    print('Animation JSON: '+str((OUT/'flight_trips.json').stat().st_size)+' bytes')
if __name__=='__main__':main()
