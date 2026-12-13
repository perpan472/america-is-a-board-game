"""Export the board as GIS layers (File Geodatabase + GeoPackage) for ArcGIS Pro."""
import json, sys, math
import numpy as np
import geopandas as gpd
import networkx as nx
from shapely.geometry import Point, LineString, Polygon
from matplotlib.colors import LinearSegmentedColormap, to_hex

D, OUT = sys.argv[1], sys.argv[2]
CRS = "EPSG:5070"
odd_cm = LinearSegmentedColormap.from_list("odd", ["#7A3E9D", "#2D63B0", "#178F86", "#3D8A2E"])
even_cm = LinearSegmentedColormap.from_list("even", ["#C2302E", "#E36A26", "#E6A400"])

def color(label):
    n = int(label.split("/")[0])
    return to_hex(odd_cm(min(1, max(0, (n - 5) / 90)))) if n % 2 else to_hex(even_cm(min(1, max(0, (n - 8) / 86))))

b = json.load(open(f"{D}/board.json"))
cities = {k: np.array(v) for k, v in b["cities"].items()}
links = b["links"]
G = nx.Graph()
for l in links:
    l["cars"] = max(1, round(l["miles"] / 100))
    G.add_edge(l["a"], l["b"], miles=l["miles"], cars=l["cars"])

# Stations
st = gpd.GeoDataFrame(
    [dict(name=n, n_routes=G.degree[n], is_hub=int(G.degree[n] >= 5)) for n in cities],
    geometry=[Point(*cities[n]) for n in cities], crs=CRS)

# Board routes (straight station-to-station edges)
rows, geoms = [], []
for i, l in enumerate(links, 1):
    num = int(l["label"].split("/")[0])
    rows.append(dict(route_id=i, from_city=l["a"], to_city=l["b"], interstate=l["label"],
                     direction="North-South" if num % 2 else "East-West",
                     road_mi=l["miles"], straight_mi=l["straight"],
                     detour_pct=round((l["miles"] / l["straight"] - 1) * 100, 1),
                     cars=l["cars"], color_hex=color(l["label"]),
                     dist_source="Natural Earth network" if l["src"] == "ne" else "Standard driving distance"))
    geoms.append(LineString([cities[l["a"]], cities[l["b"]]]))
routes = gpd.GeoDataFrame(rows, geometry=geoms, crs=CRS)

# Train cars: polygons sized for the 36x24 in layout (map scale ~1:7,000,000)
UPI = 177_000  # metres of ground per inch of poster
R, W, GAP = 0.16 * UPI, 0.21 * UPI, 0.07 * UPI
crow, cgeo = [], []
for r in routes.itertuples():
    a, c = np.array(r.geometry.coords[0]), np.array(r.geometry.coords[1])
    d = c - a; L = np.hypot(*d); u = d / L; nrm = np.array([-u[1], u[0]])
    start = a + u * (R + GAP); avail = L - 2 * (R + GAP); n = r.cars
    clen = (avail - (n - 1) * GAP) / n
    for k in range(n):
        s = start + u * k * (clen + GAP); e = s + u * clen
        cgeo.append(Polygon([s + nrm * W / 2, e + nrm * W / 2, e - nrm * W / 2, s - nrm * W / 2]))
        crow.append(dict(route_id=r.route_id, car_no=k + 1, interstate=r.interstate, color_hex=r.color_hex))
cars = gpd.GeoDataFrame(crow, geometry=cgeo, crs=CRS)

# Destination tickets (shortest board path)
TICKETS = [("Seattle", "Miami", "The Great Diagonal"), ("Boston", "San Diego", "Sea to Shining Sea"),
           ("New York", "San Francisco", "Coast to Coast on I-80"), ("Chicago", "Los Angeles", "Lake Michigan to the Pacific"),
           ("Miami", "Boston", "The East Coast Run"), ("Portland", "Denver", "Over the Rockies"),
           ("Chicago", "New Orleans", "Down the Mississippi"), ("Houston", "Atlanta", "Gulf Coast to the A")]
trow, tgeo = [], []
for a, c, nick in TICKETS:
    p = nx.shortest_path(G, a, c, weight="miles")
    trow.append(dict(ticket=f"{a} to {c}", nickname=nick, points=nx.path_weight(G, p, "cars"),
                     road_mi=nx.path_weight(G, p, "miles"), stops=" > ".join(p)))
    tgeo.append(LineString([cities[x] for x in p]))
tickets = gpd.GeoDataFrame(trow, geometry=tgeo, crs=CRS)

# Real interstates + base layers
roads = gpd.read_file(f"{D}/ne_10m_roads.geojson")
roads = roads[(roads.sov_a3 == "USA") & (roads.level == "Interstate")][["name", "length_km", "geometry"]]
roads = roads.rename(columns={"name": "interstate"}).to_crs(CRS)
states = gpd.read_file(f"{D}/ne_50m_admin_1_states_provinces_lakes.geojson")
states = states[(states.adm0_a3 == "USA") & (~states.name.isin(["Alaska", "Hawaii"]))][["name", "postal", "geometry"]].to_crs(CRS)
nb = gpd.read_file(f"{D}/ne_50m_admin_0_countries_lakes.geojson")
nb = nb[nb.ADM0_A3.isin(["CAN", "MEX", "CUB", "BHS"])][["NAME", "geometry"]].rename(columns={"NAME": "name"}).to_crs(CRS)
lakes = gpd.read_file(f"{D}/ne_50m_lakes.geojson")[["name", "geometry"]].to_crs(CRS)

layers = dict(Stations=st, Board_Routes=routes, Train_Cars=cars, Destination_Tickets=tickets,
              Interstates_Real=roads, States=states, Neighbor_Countries=nb, Lakes=lakes)
for name, g in layers.items():
    multi = g.geom_type.nunique() > 1
    g.to_file(f"{OUT}/America_Board_Game.gdb", layer=name, driver="OpenFileGDB", promote_to_multi=multi)
    g.to_file(f"{OUT}/America_Board_Game.gpkg", layer=name, driver="GPKG")
    print(f"{name:20} {len(g):5} features  {g.geom_type.iloc[0]}")
routes.drop(columns="geometry").to_csv(f"{OUT}/board_routes.csv", index=False)
