# America Is Already a Board Game

The contiguous U.S. interstate network, redrawn as a route-building board game. Cities become stations and interstates become tracks, drawn at true scale. **48 states · 49 stations · 78 routes.**

Made for Georgia Tech's GIS Day 2026 map contest (24×36 poster). Inspired by Alan McConchie's *Voronoi Highways* (Stamen, #30DayMapChallenge).

![America Is Already a Board Game poster](poster.png)

📄 [Full-resolution poster (PDF)](poster.pdf)

## How to read the board

- **1 car ≈ 100 road miles.** A route's length is its cost to claim.
- **Stations:** a larger ring marks a hub with 5 or more routes. Chicago is the most connected.
- **Colors are a coordinate grid.** Odd-numbered interstates run north–south, from I-5 on the Pacific to I-95 on the Atlantic, colored purple → green. Even-numbered ones run east–west, from I-10 on the Gulf to I-90/94 near Canada, colored red → yellow.
- **Roads aren't straight lines.** On average the real road is **13% longer** than the straight line between two stations. The biggest gap is Detroit → Cleveland: 90 miles apart, but 170 by road around Lake Erie.
- **Destination tickets** score classic road trips, such as Seattle → Miami (34 cars) and Houston → Atlanta (8).

In total: 23,892 miles of routes, 231 cars.

## Repository

| Path | What it is |
|---|---|
| `poster.pdf` / `poster.png` | The 24×36 poster and a preview |
| `data/board_routes.csv` | All 78 routes: endpoints, interstate, road vs. straight-line miles, detour %, cars, color |
| `data/America_Board_Game.gpkg` | Stations and routes as GIS layers (GeoPackage) |
| `data/America_Board_Game.gdb.zip` | The same layers as a File Geodatabase for ArcGIS Pro |
| `data/arcgis/America_Board_Game.aprx` | ArcGIS Pro project (Pro 3.7): one map with all 8 layers (stations, routes, train cars, destination tickets, real interstates, states, lakes, neighboring countries), symbolized in USA Contiguous Albers |
| `scripts/network.py` | Builds the network: snaps cities to Natural Earth interstates and computes shortest-path road miles |
| `scripts/export_layers.py` | Exports the board as GeoPackage + File Geodatabase |

## Open it in ArcGIS Pro

1. Unzip `data/America_Board_Game.gdb.zip` inside the `data` folder, so you get `data/America_Board_Game.gdb`.
2. Open `data/arcgis/America_Board_Game.aprx`. It finds the layers through a relative path (`..\America_Board_Game.gdb`).

## Method

- **Data:** Natural Earth 1:10m roads (interstates) and 1:50m boundaries, both public domain
- **Road miles:** city-to-city shortest paths along interstate segments, measured in USA Contiguous Albers Equal Area (EPSG:5070). Where the Natural Earth network has gaps (22 of 78 routes), standard driving distances are used instead.
- **Built with** Python: GeoPandas, Shapely, NetworkX, SciPy and Matplotlib

## What's next

- Add a print layout to the ArcGIS Pro project so the full poster can be exported from Pro
- Use the station network to explore faster routing between cities
- A playable edition, possibly for the SCaRP lounges

---
Parnika Jain · B.S. Urban Planning and Spatial Analytics, Georgia Tech
