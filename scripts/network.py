"""Build the board network: cities, interstate links, real road miles."""
import json, math, sys
import geopandas as gpd
import networkx as nx
from shapely.geometry import Point, LineString
from scipy.spatial import cKDTree
import numpy as np

D = sys.argv[1]
CRS = "EPSG:5070"  # USA Contiguous Albers Equal Area

CITIES = {
 "Seattle":(47.61,-122.33),"Portland":(45.52,-122.68),"San Francisco":(37.77,-122.42),
 "Los Angeles":(34.05,-118.24),"San Diego":(32.72,-117.16),"Las Vegas":(36.17,-115.14),
 "Phoenix":(33.45,-112.07),"Flagstaff":(35.20,-111.65),"Salt Lake City":(40.76,-111.89),
 "Boise":(43.62,-116.20),"Spokane":(47.66,-117.43),"Billings":(45.78,-108.50),
 "Cheyenne":(41.14,-104.82),"Denver":(39.74,-104.99),"Albuquerque":(35.08,-106.65),
 "El Paso":(31.76,-106.49),"Rapid City":(44.08,-103.23),"Fargo":(46.88,-96.79),
 "Sioux Falls":(43.55,-96.73),"Minneapolis":(44.98,-93.27),"Omaha":(41.26,-95.94),
 "Des Moines":(41.59,-93.62),"Kansas City":(39.10,-94.58),"Oklahoma City":(35.47,-97.52),
 "Dallas":(32.78,-96.80),"Houston":(29.76,-95.37),"San Antonio":(29.42,-98.49),
 "New Orleans":(29.95,-90.07),"Jackson":(32.30,-90.18),"Memphis":(35.15,-90.05),
 "St. Louis":(38.63,-90.20),"Chicago":(41.88,-87.63),"Indianapolis":(39.77,-86.16),
 "Louisville":(38.25,-85.76),"Nashville":(36.16,-86.78),"Birmingham":(33.52,-86.80),
 "Atlanta":(33.75,-84.39),"Jacksonville":(30.33,-81.66),"Miami":(25.76,-80.19),
 "Charlotte":(35.23,-80.84),"Washington":(38.91,-77.04),"Pittsburgh":(40.44,-80.00),
 "Columbus":(39.96,-83.00),"Cleveland":(41.50,-81.69),"Detroit":(42.33,-83.05),
 "Buffalo":(42.89,-78.88),"Philadelphia":(39.95,-75.17),"New York":(40.71,-74.01),
 "Boston":(42.36,-71.06),
}

LINKS = [  # (a, b, interstate)
 ("Seattle","Portland",5),("Portland","San Francisco",5),("San Francisco","Los Angeles",5),
 ("Los Angeles","San Diego",5),("Los Angeles","Las Vegas",15),("San Diego","Phoenix",8),
 ("Los Angeles","Phoenix",10),("Las Vegas","Salt Lake City",15),("San Francisco","Salt Lake City",80),
 ("Seattle","Spokane",90),("Spokane","Billings",90),("Portland","Boise",84),
 ("Boise","Salt Lake City",84),("Salt Lake City","Cheyenne",80),("Cheyenne","Denver",25),
 ("Denver","Albuquerque",25),("Albuquerque","El Paso",25),("Albuquerque","Flagstaff",40),
 ("Flagstaff","Phoenix",17),("Flagstaff","Los Angeles",40),("Phoenix","El Paso",10),
 ("Billings","Rapid City",90),("Billings","Fargo",94),("Rapid City","Sioux Falls",90),
 ("Fargo","Sioux Falls",29),("Fargo","Minneapolis",94),("Sioux Falls","Omaha",29),
 ("Minneapolis","Chicago",94),("Minneapolis","Des Moines",35),("Des Moines","Omaha",80),
 ("Des Moines","Chicago",80),("Des Moines","Kansas City",35),("Cheyenne","Omaha",80),
 ("Denver","Kansas City",70),("Kansas City","St. Louis",70),("Omaha","Kansas City",29),
 ("Kansas City","Oklahoma City",35),("Oklahoma City","Dallas",35),("Oklahoma City","Albuquerque",40),
 ("Oklahoma City","Memphis",40),("Dallas","Houston",45),("Houston","San Antonio",10),
 ("San Antonio","Dallas",35),("San Antonio","El Paso",10),("Houston","New Orleans",10),
 ("Dallas","Jackson",20),("Jackson","Birmingham",20),("Birmingham","Atlanta",20),
 ("Jackson","New Orleans",55),("Jackson","Memphis",55),("Memphis","Nashville",40),
 ("Memphis","St. Louis",55),("St. Louis","Chicago",55),("St. Louis","Indianapolis",70),
 ("Nashville","Birmingham",65),("Nashville","Atlanta",24),("Nashville","Louisville",65),
 ("Louisville","Indianapolis",65),("Indianapolis","Chicago",65),("Indianapolis","Columbus",70),
 ("Chicago","Detroit",94),("Chicago","Cleveland",90),("Columbus","Cleveland",71),
 ("Columbus","Pittsburgh",70),("Atlanta","Charlotte",85),("Charlotte","Washington",85),
 ("Atlanta","Jacksonville",75),("Jacksonville","Miami",95),("New Orleans","Jacksonville",10),
 ("Pittsburgh","Washington",70),("Cleveland","Buffalo",90),("Cleveland","New York",80),
 ("Pittsburgh","Philadelphia",76),("Philadelphia","New York",95),("Washington","Philadelphia",95),
 ("New York","Boston",95),("Buffalo","Boston",90),
]
LINKS = [l for l in LINKS if l[2]]
# Detroit connects south on I-75 toward Columbus area via Toledo; give it a second link.
LINKS.append(("Detroit","Cleveland",75))

roads = gpd.read_file(f"{D}/ne_10m_roads.geojson")
roads = roads[(roads.sov_a3 == "USA") & (roads.level == "Interstate")].to_crs(CRS)
roads = roads.explode(index_parts=False)

G = nx.Graph()
def key(c): return (round(c[0] / 50) * 50, round(c[1] / 50) * 50)
for _, r in roads.iterrows():
    num = str(r["name"]).strip()
    cs = list(r.geometry.coords)
    for a, b in zip(cs[:-1], cs[1:]):
        ka, kb = key(a), key(b)
        if ka == kb: continue
        L = math.dist(a, b)
        if G.has_edge(ka, kb):
            G[ka][kb]["routes"].add(num)
        else:
            G.add_edge(ka, kb, length=L, routes={num})

# Stitch small gaps between components (Natural Earth has missing junction vertices)
nodes = np.array(list(G.nodes()))
comp_id = {}
for i, comp in enumerate(nx.connected_components(G)):
    for n in comp: comp_id[n] = i
tree = cKDTree(nodes)
added = 0
for i, j in tree.query_pairs(r=2500):
    a, b = tuple(nodes[i]), tuple(nodes[j])
    if not G.has_edge(a, b):
        # gap joins between two pieces of the same interstate keep that route's name
        shared = set.union(*[G[a][x]["routes"] for x in G[a]]) & set.union(*[G[b][x]["routes"] for x in G[b]])
        G.add_edge(a, b, length=math.dist(a, b), routes=shared or {"gap"}); added += 1
print("nodes", G.number_of_nodes(), "edges", G.number_of_edges(), "gap links", added,
      "components", nx.number_connected_components(G))

# Snap cities to nearest interstate node
cpts = gpd.GeoSeries([Point(lon, lat) for lat, lon in CITIES.values()], crs=4326).to_crs(CRS)
nodes = np.array(list(G.nodes())); tree = cKDTree(nodes)
city_xy, city_node = {}, {}
for name, p in zip(CITIES, cpts):
    city_xy[name] = (p.x, p.y)
    d, i = tree.query((p.x, p.y))
    city_node[name] = tuple(nodes[i])
    if d > 15000: print("WARN snap", name, round(d / 1000), "km")

M = 1609.344
# Standard driving distances, used only where Natural Earth's interstate data has gaps
REF = {("Oklahoma City","Memphis"):466,("Dallas","Jackson"):405,("Jackson","New Orleans"):187,
 ("Nashville","Louisville"):175,("Chicago","Cleveland"):345,("Charlotte","Washington"):400,
 ("Atlanta","Jacksonville"):345,("Nashville","Atlanta"):250,("Philadelphia","New York"):95,
 ("New York","Boston"):215,("Buffalo","Boston"):455,("Detroit","Cleveland"):170,
 ("Washington","Philadelphia"):140,("Cleveland","Buffalo"):190,("Cleveland","New York"):460,
 ("Chicago","Detroit"):283,("Pittsburgh","Washington"):245,("Pittsburgh","Philadelphia"):305,
 ("San Francisco","Salt Lake City"):735,("Salt Lake City","Cheyenne"):440,("Houston","San Antonio"):197,
 ("Minneapolis","Chicago"):410,("Boise","Salt Lake City"):340,("Seattle","Portland"):174,("Flagstaff","Los Angeles"):470,("Minneapolis","Des Moines"):245,("Columbus","Cleveland"):143,("Columbus","Pittsburgh"):185,("Los Angeles","San Diego"):120,("Indianapolis","Columbus"):175,("Kansas City","St. Louis"):248,("Nashville","Birmingham"):191}
LABEL = {("Charlotte","Washington"):"85/95",("Atlanta","Jacksonville"):"75/10",
 ("Nashville","Atlanta"):"24/75",("Detroit","Cleveland"):"75/90",("Flagstaff","Los Angeles"):"40/15",
 ("Portland","San Francisco"):"5/80",("Pittsburgh","Washington"):"70/270"}
out = []; nfb = 0
for a, b, num in LINKS:
    n = str(num)
    def w(u, v, e):
        return e["length"] * (1.0 if n in e["routes"] else 2.5)
    rnodes = np.array([u for u in G.nodes if any(n in G[u][x]["routes"] for x in G[u])])
    rt = cKDTree(rnodes)
    def snap(c):
        d, i = rt.query(city_xy[c]); return tuple(rnodes[i]) if d < 40000 else city_node[c]
    straight = math.dist(city_xy[a], city_xy[b]) / M
    try:
        path = nx.shortest_path(G, snap(a), snap(b), weight=w)
        road = sum(G[u][v]["length"] for u, v in zip(path[:-1], path[1:])) / M
        on = sum(G[u][v]["length"] for u, v in zip(path[:-1], path[1:]) if n in G[u][v]["routes"]) / M / road
    except nx.NetworkXNoPath:
        road, on = 0, 0
    ok = on >= 0.75 and 1.03 <= road / straight <= 1.42
    src = "ne"
    if not ok:
        if (a, b) not in REF: print("NEED REF", a, b, round(road), round(on, 2)); continue
        road, src = REF[(a, b)], "ref"; nfb += 1
    out.append(dict(a=a, b=b, route=num, label=LABEL.get((a, b), str(num)), miles=round(road),
                    straight=round(straight), src=src))
    print(f"{a:>14} - {b:<14} I-{LABEL.get((a,b),num):<6} {road:6.0f} mi  straight {straight:5.0f}  {src}")
print("links", len(out), "fallbacks", nfb)
json.dump(dict(cities={k: list(v) for k, v in city_xy.items()}, links=out), open(f"{D}/board.json", "w"))
