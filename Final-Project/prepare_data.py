import csv
import gzip
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'Data'
OUT = DATA / 'processed'
START = pd.Timestamp('2026-11-12T00:00:00Z')
END = pd.Timestamp('2026-11-14T00:00:00Z')
ASSOCIATION_RADIUS = 5000
STUDY_BOUNDS = [[-122.75, 47.20], [-121.90, 48.15]]
GAP = 120
SAMPLE = 5
COLORS = {'KSEA': [239, 151, 67], 'KBFI': [57, 180, 131], 'KPAE': [171, 135, 238]}
MODEL_GROUPS = {
    'Airliners / transport': (
        'A20N A21N A319 A320 A321 A332 A339 A343 A359 A35K A388 B190 B38M B39M B3XM '
        'B737 B738 B739 B744 B748 B752 B753 B763 B772 B779 B77L B77W B788 B789 B78X '
        'BCS1 BCS3 BE99 CRJ7 CRJ9 DH8C DH8D E170 E190 E295 E75L MD11'
    ).split(),
    'Business jets': (
        'ASTR C25A C25B C25C C25M C510 C550 C560 C56X C680 C68A C700 C750 CL30 CL35 CL60 '
        'E545 E550 E55P F2TH F900 FA50 FA7X FA8X G150 G280 GA5C GA6C GA7C GALX GL5T GL7T '
        'GLEX GLF4 GLF5 GLF6 H25B LJ35 LJ40 LJ45 LJ60 SF50'
    ).split(),
    'Helicopters': 'A139 ALO2 AS50 B06 B407 B429 EC35 H500 R44'.split(),
    'Military models': 'C17 H47 H60 P8 T34T T38'.split(),
}


def read_model_info(json_paths):
    # I use the model names already included in the downloaded aircraft files.
    names = {}
    for json_path in json_paths:
        with gzip.open(json_path, 'rt', encoding='utf-8') as f:
            for line in f:
                aircraft = json.loads(line)
                code, name = aircraft.get('t'), aircraft.get('desc')
                if code and name:
                    names.setdefault(code, set()).add(' '.join(name.split()))
    info = {}
    for code, descriptions in names.items():
        group = 'General aviation / utility'
        for label, codes in MODEL_GROUPS.items():
            if code in codes:
                group = label
        info[code] = {'name': ' / '.join(sorted(descriptions)), 'group': group}
    return info


def read_flight_json(json_path):
    """Put the aircraft observations into columns for the Lab 5 conversion steps."""
    rows = []
    with gzip.open(json_path, 'rt', encoding='utf-8') as f:
        for line in f:
            aircraft = json.loads(line)
            callsign = None
            for point in aircraft['trace']:
                if len(point) < 9:
                    continue
                if isinstance(point[8], dict) and point[8].get('flight'):
                    callsign = point[8]['flight'].strip()
                rows.append((
                    aircraft['icao'], aircraft['timestamp'] + point[0],
                    point[1], point[2], aircraft.get('r'), aircraft.get('t'),
                    callsign, point[3], point[4], point[5], point[6],
                ))
    columns = ['ICAO24', 'BaseDateTime', 'LAT', 'LON', 'Registration',
               'AircraftType', 'CallSign', 'Altitude', 'GroundSpeed', 'Track', 'Flags']
    frame = pd.DataFrame(rows, columns=columns)
    frame['BaseDateTime'] = pd.to_datetime(
        frame['BaseDateTime'], unit='s', errors='coerce', utc=True
    )
    return frame


def read_airports(csv_path):
    labels = {'KSEA': 'Sea-Tac', 'KBFI': 'Boeing Field', 'KPAE': 'Paine Field'}
    with Path(csv_path).open(newline='', encoding='utf-8-sig') as f:
        airports = [
            {'id': row['ident'], 'name': labels[row['ident']], 'fullName': row['name'],
             'lat': float(row['latitude_deg']), 'lon': float(row['longitude_deg']),
             'elevation': float(row['elevation_ft']), 'color': COLORS[row['ident']]}
            for row in csv.DictReader(f) if row['ident'] in labels
        ]
    airports.sort(key=lambda a: list(labels).index(a['id']))
    return airports


def nearby_airport(lat, lon, airports):
    # I use nearby reports to associate a track with an airport, not to clip its path.
    nearby = []
    for airport in airports:
        if abs(lat - airport['lat']) >= .046 or abs(lon - airport['lon']) >= .071:
            continue
        a, b = math.radians(lat), math.radians(airport['lat'])
        q = (math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b)
             * math.sin(math.radians(airport['lon'] - lon) / 2) ** 2)
        distance = 12742017.6 * math.asin(min(1, math.sqrt(q)))
        if distance <= ASSOCIATION_RADIUS:
            nearby.append((distance, airport['id']))
    return min(nearby)[1] if nearby else 'REGION'


def sample_segment(group):
    # I sample the animation separately from the observations used by the chart.
    times = group['elapsed'].tolist()
    keep = [0]
    for i in range(1, len(times) - 1):
        if times[i] - times[keep[-1]] >= SAMPLE or times[i + 1] - times[i] > GAP - SAMPLE:
            keep.append(i)
    keep.append(len(times) - 1)
    return group.iloc[keep]


def save_hourly_counts(df, output_dir, associations):
    frames = []
    airport_rows = df[['hour_index', 'ICAO24', 'AircraftType', 'segment']].copy()
    airport_rows['airport'] = airport_rows['segment'].map(associations)
    airport_rows = airport_rows.explode('airport').dropna(subset=['airport'])
    # I count the full associated track in each hour, including positions away from the airport.
    for rows, keys in [
        (df, ['hour_index']),
        (df, ['hour_index', 'AircraftType']),
        (airport_rows, ['hour_index', 'airport']),
        (airport_rows, ['hour_index', 'airport', 'AircraftType']),
    ]:
        counts = rows.groupby(keys)['ICAO24'].nunique().reset_index(name='distinct_aircraft')
        counts = counts.rename(columns={'AircraftType': 'aircraft_type'})
        if 'airport' not in counts:
            counts['airport'] = 'ALL'
        if 'aircraft_type' not in counts:
            counts['aircraft_type'] = 'ALL'
        frames.append(counts)
    counts = pd.concat(frames, ignore_index=True)
    columns = ['hour_index', 'airport', 'aircraft_type', 'distinct_aircraft']
    counts[columns].sort_values(columns[:3]).to_csv(
        output_dir / 'hourly_airport_counts.csv', index=False, lineterminator='\n'
    )


def convert_flight_json(json_paths, airports_csv, output_dir=OUT):
    """Adapt the Lab 5 AccessAIS converter to the aircraft data and map outputs."""
    frames = []
    required = {'ICAO24', 'BaseDateTime', 'LAT', 'LON'}
    static_columns = {'Registration': 'registration', 'AircraftType': 'type', 'CallSign': 'callsign'}
    dynamic_columns = {'Altitude': 'altitudes', 'GroundSpeed': 'speeds', 'Track': 'headings'}

    # These cleaning, grouping, time-axis, and JSON-writing steps come from Lab 5.
    for json_path in json_paths:
        frame = read_flight_json(json_path)
        frame.columns = frame.columns.str.strip()
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f'{json_path}: Missing required columns: {sorted(missing)}')
        keep = required | set(static_columns) | set(dynamic_columns) | {'Flags'}
        frames.append(frame[[c for c in frame.columns if c in keep]])
    if not frames:
        raise ValueError('Specify at least one flight data file.')

    df = pd.concat(frames, ignore_index=True)
    input_rows = len(df)
    df['ICAO24'] = df['ICAO24'].astype('string').str.strip().str.lower()
    df['BaseDateTime'] = pd.to_datetime(df['BaseDateTime'], errors='coerce', utc=True)
    for col in {'LAT', 'LON', 'Flags'} | set(dynamic_columns):
        if col in df:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            df[col] = df[col].replace([math.inf, -math.inf], float('nan'))
    valid = (
        df['ICAO24'].str.fullmatch(r'~?[0-9a-f]{6}', na=False)
        & df['ICAO24'].ne('000000')
        & df['BaseDateTime'].notna()
        & df['BaseDateTime'].ge(START) & df['BaseDateTime'].lt(END)
        & df['LAT'].between(-90, 90) & df['LON'].between(-180, 180)
    )
    df = df.loc[valid].copy()
    invalid_rows = input_rows - len(df)
    # In the source data, flag 1 marks a stale report and flag 2 starts a new leg.
    stale = df['Flags'].fillna(0).astype('int64').map(lambda flag: bool(flag & 1))
    stale_rows = int(stale.sum())
    df = df.loc[~stale].copy()
    if df.empty:
        raise ValueError('No rows have valid aircraft identifiers, times, and coordinates.')

    # Like Lab 5, I keep the last duplicate and then sort the observations.
    before = len(df)
    df = df.drop_duplicates(['ICAO24', 'BaseDateTime'], keep='last')
    duplicate_rows = before - len(df)
    df = df.sort_values(['ICAO24', 'BaseDateTime'], kind='stable')
    time_origin = df['BaseDateTime'].min().floor('D')
    df['elapsed'] = (df['BaseDateTime'] - time_origin).dt.total_seconds().round(2)

    def scalar(value):
        if pd.isna(value):
            return None
        return value.item() if hasattr(value, 'item') else value

    # I use the latest valid aircraft model, following Lab 5's static attributes.
    def latest_text(values):
        values = values.dropna().astype('string').str.strip()
        values = values[values.ne('')]
        return scalar(values.iloc[-1]) if len(values) else None

    models = df.groupby('ICAO24', sort=False)['AircraftType'].agg(latest_text)
    df['AircraftType'] = df['ICAO24'].map(models).fillna('Unknown')
    df['GroundSpeed'] = df['GroundSpeed'].round(1)
    df['Track'] = df['Track'].round(1)

    # I associate complete continuous tracks with nearby airports for the flight filters.
    airports = read_airports(airports_csv)
    df['Area'] = [nearby_airport(lat, lon, airports) for lat, lon in df[['LAT', 'LON']].itertuples(index=False, name=None)]
    df['hour_index'] = ((df['BaseDateTime'] - START).dt.total_seconds() // 3600).astype(int)
    new_segment = (
        df['ICAO24'].ne(df['ICAO24'].shift()).fillna(True)
        | df['elapsed'].diff().gt(GAP)
        | df['Flags'].fillna(0).astype('int64').map(lambda flag: bool(flag & 2))
    )
    df['segment'] = new_segment.cumsum()

    associations = {
        segment_id: group.loc[group['Area'].ne('REGION'), 'Area'].unique().tolist()
        for segment_id, group in df.groupby('segment', sort=False)
    }
    trips = []
    for segment_id, group in df.groupby('segment', sort=False):
        if len(group) < 2:
            continue
        nearby = group.loc[group['Area'].ne('REGION'), 'Area'].value_counts()
        primary = nearby.index[0] if len(nearby) else 'REGION'
        group = sample_segment(group)
        trip = {'id': len(trips), 'aircraftId': str(group['ICAO24'].iloc[0]),
                'area': primary, 'airports': associations[segment_id]}
        for col, key in static_columns.items():
            values = group[col].dropna() if col in group else pd.Series(dtype='object')
            values = values.astype('string').str.strip()
            values = values[values.ne('')]
            trip[key] = scalar(values.iloc[-1]) if len(values) else None
        trip['path'] = group[['LON', 'LAT']].astype(float).round(6).values.tolist()
        trip['timestamps'] = group['elapsed'].tolist()
        for col, key in dynamic_columns.items():
            if col in group:
                trip[key] = [scalar(value) for value in group[col]]
        trips.append(trip)

    model_info = read_model_info(json_paths)
    metadata = {
        'time_origin_utc': time_origin.isoformat(),
        'timestamp_unit': 'seconds since time_origin_utc',
        'coordinate_order': ['longitude', 'latitude'],
        'altitude_unit': 'feet', 'speed_unit': 'knots', 'angle_unit': 'degrees',
        'input_rows': input_rows, 'invalid_rows_removed': invalid_rows,
        'duplicate_rows_removed': duplicate_rows, 'stale_rows_removed': stale_rows,
        'output_observations': len(df), 'max_timestamp': float(df['elapsed'].max()),
        'end_time_utc': END.isoformat(), 'duration_seconds': int((END - time_origin).total_seconds()),
        'display_timezone': 'America/Los_Angeles',
        'start_time_local': 'November 11, 2026, 4:00 p.m. PST',
        'end_time_local': 'November 13, 2026, 4:00 p.m. PST',
        'airports': airports, 'airport_association_radius_m': ASSOCIATION_RADIUS,
        'study_bounds': STUDY_BOUNDS,
        'sampling_interval_seconds': SAMPLE, 'maximum_gap_seconds': GAP,
        'distinct_regional_aircraft': int(df['ICAO24'].nunique()),
        'segment_count': len(trips), 'animation_points': sum(len(t['path']) for t in trips),
        'types': sorted(df['AircraftType'].unique().tolist()),
        'model_info': {code: model_info.get(code, {'name': 'Description unavailable', 'group': 'Other / unknown'})
                       for code in sorted(df['AircraftType'].unique())},
        'observation_statistics': {'valid_observations': len(df), 'stale_points_removed': stale_rows,
                                   'duplicate_rows_removed': duplicate_rows, 'invalid_rows_removed': invalid_rows},
        'counting_method': 'Unique aircraft per UTC hour from cleaned observations before animation sampling. Airport selections count full continuous regional tracks that have at least one nearby report associated with that airport. A report is matched to its nearest airport within 5 km, but the entire track remains visible across the study region. A track can be associated with more than one airport. Counts include ground activity and possible overflights, not airport operations.',
        'converter_basis': 'Adapted from the GEOG 458 Lab 5 AccessAIS CSV converter, with an aircraft JSON reader, airport-track association, path segmentation, animation sampling, and hourly counts added for this project.',
        'source_links': {'flight_data': 'https://www.adsb.lol/docs/open-data/historical',
                         'airports': 'https://ourairports.com/data/'},
    }
    assert trips and all(len(t['path']) == len(t['timestamps']) == len(t['altitudes']) == len(t['speeds']) == len(t['headings']) for t in trips)
    assert all(all(0 < b - a <= GAP for a, b in zip(t['timestamps'], t['timestamps'][1:])) for t in trips)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, data in [('flight_trips.json', trips), ('flight_trips_metadata.json', metadata)]:
        with (output_dir / filename).open('w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    (output_dir / 'flight_trips.json.gz').write_bytes(gzip.compress(
        (output_dir / 'flight_trips.json').read_bytes(), compresslevel=6, mtime=0
    ))
    save_hourly_counts(df, output_dir, associations)
    print(json.dumps({key: metadata[key] for key in ['input_rows', 'invalid_rows_removed', 'duplicate_rows_removed', 'stale_rows_removed', 'output_observations', 'distinct_regional_aircraft', 'segment_count', 'animation_points']}, indent=2))
    return trips, metadata


def main():
    json_paths = [DATA / 'seattle_subset' / f'seattle_traces_{day}.jsonl.gz'
                  for day in ['2026-11-12', '2026-11-13']]
    convert_flight_json(json_paths, DATA / 'airports.csv', OUT)


if __name__ == '__main__':
    main()
