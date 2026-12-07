"""OSM city/district geometry and explicitly fictional locker locations."""
import json
from pathlib import Path

GEOJSON=Path(__file__).resolve().parent.parent/'assets/map/astana-districts.geojson'
FEATURES=json.loads(GEOJSON.read_text(encoding='utf-8'))['features']
LANDMARKS=json.loads((GEOJSON.parent/'landmarks.json').read_text(encoding='utf-8'))
CITY=FEATURES[0]
DISTRICTS={f['properties']['name']:f for f in FEATURES[1:]}


def polygons(feature):
    geometry=feature['geometry']
    return [geometry['coordinates']] if geometry['type']=='Polygon' else geometry['coordinates']


def in_ring(lon,lat,ring):
    inside=False
    for a,b in zip(ring,ring[1:]+ring[:1]):
        if (a[1]>lat)!=(b[1]>lat) and lon<(b[0]-a[0])*(lat-a[1])/(b[1]-a[1])+a[0]:inside=not inside
    return inside


def contains(feature,lon,lat):
    inside=any(in_ring(lon,lat,p[0]) and not any(in_ring(lon,lat,h) for h in p[1:]) for p in polygons(feature))
    # OSM's Esil relation still includes the newer Nura district. Prefer Nura's
    # separate geometry instead of drawing two districts over the same area.
    if feature['properties']['name']=='Есіл' and contains(DISTRICTS['Нұра'],lon,lat):return False
    return inside


def demo_points(feature):
    lon,lat=feature['properties']['center']
    candidates=[(lon,lat),(lon-.018,lat+.012),(lon+.018,lat-.012)]
    south,north,west,east=feature['properties']['bbox']
    candidates += [(west+(east-west)*x/10,south+(north-south)*y/10) for y in range(2,9) for x in range(2,9)]
    result=[]
    for point in candidates:
        if contains(feature,*point) and all((point[0]-q[0])**2+(point[1]-q[1])**2>.0001 for q in result):result.append(point)
        if len(result)==3:return result
    raise ValueError('Cannot place demo points inside district')


class Geography:
    def init_geography(self):
        columns={r['name'] for r in self.db.execute('PRAGMA table_info(locations)')}
        with self.db:
            for name,definition in [('latitude','REAL'),('longitude','REAL'),('district','TEXT'),('demo','INTEGER NOT NULL DEFAULT 1')]:
                if name not in columns:self.db.execute(f'ALTER TABLE locations ADD COLUMN {name} {definition}')
            for p in LANDMARKS:
                lid=p['id']
                self.db.execute('INSERT OR IGNORE INTO locations (id,name,walk,distance,rate,capacity,all_day,latitude,longitude,district,demo) VALUES (?,?,?,?,?,?,?,?,?,?,1)',
                    (lid,p['name'],0,0,200+(lid%3)*50,6+((lid-4)%3)*3,1,p['latitude'],p['longitude'],p['district']))
                self.db.execute('UPDATE locations SET name=?,latitude=?,longitude=?,district=? WHERE id=? AND demo=1',
                    (p['name'],p['latitude'],p['longitude'],p['district'],lid))
