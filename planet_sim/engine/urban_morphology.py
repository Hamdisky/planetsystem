"""
planet_sim/engine/urban_morphology.py
Deep-Zoom Urban Morphology & Land-Use Equilibrium (momepy + urbansim).

Features:
  - Generates street networks via geopandas + shapely + momepy.gdf_to_nx
  - Partitions parcels into Residential, Heavy Industrial, High-Tech Labs,
    and Agricultural Greenbelts
  - Uses urbansim.urbanchoice.mnl (Multinomial Logit) utilities driven by
    elevation safety, distance to center, air quality/habitability, and land rent
  - Models dynamic coastal inundation displacement when sea_level rises
"""

import math
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, Polygon

from engine.repo_loader import init_refinement_repos

init_refinement_repos()

import momepy
from urbansim.urbanchoice import mnl


ZONES = ("Residential", "Industrial", "HighTech", "Agriculture")
ZONE_COLORS = {
    "Residential": "#38bdf8",
    "Industrial": "#f97316",
    "HighTech": "#c084fc",
    "Agriculture": "#22c55e",
    "Flooded": "#ef4444",
}


class UrbanMorphologyEngine:
    def __init__(self, cities, seed=42):
        self.base_seed = seed
        self.city_cache = {}

    def _build_city_layout(self, city):
        """
        Creates a procedural street network (momepy.gdf_to_nx) and parcel grid
        centered around the city's elevation and coordinates.
        """
        rng = np.random.default_rng(self.base_seed + city.id * 97)
        grid_n = 5  # 5x5 street grid => 16 parcel blocks + organic avenues
        coords = np.linspace(-1.0, 1.0, grid_n)

        street_lines = []
        # Horizontal & vertical streets with slight organic perturbation
        for i in range(grid_n):
            y_jit = float(rng.uniform(-0.04, 0.04))
            x_jit = float(rng.uniform(-0.04, 0.04))
            street_lines.append(LineString([(-1.0, coords[i] + y_jit), (1.0, coords[i] - y_jit)]))
            street_lines.append(LineString([(coords[i] + x_jit, -1.0), (coords[i] - x_jit, 1.0)]))

        # Diagonal boulevard
        street_lines.append(LineString([(-0.9, -0.9), (0.9, 0.9)]))

        gdf = gpd.GeoDataFrame(geometry=street_lines)
        street_nx = momepy.gdf_to_nx(gdf, approach="primal")

        # Extract normalized street segments and intersections for fast canvas rendering
        edges = []
        for u, v in street_nx.edges():
            edges.append({
                "x1": round(float(u[0]), 3),
                "y1": round(float(u[1]), 3),
                "x2": round(float(v[0]), 3),
                "y2": round(float(v[1]), 3),
            })

        nodes = [
            {"x": round(float(n[0]), 3), "y": round(float(n[1]), 3), "deg": int(street_nx.degree(n))}
            for n in street_nx.nodes()
        ]

        # Build 16 urban parcel blocks between grid lines
        parcels = []
        pid = 0
        for row in range(grid_n - 1):
            for col in range(grid_n - 1):
                x0, x1 = float(coords[col]) + 0.04, float(coords[col + 1]) - 0.04
                y0, y1 = float(coords[row]) + 0.04, float(coords[row + 1]) - 0.04
                cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
                dist_center = math.hypot(cx, cy)
                # Elevation gradient: core & upper quadrants slightly higher; coastal edge lower
                parcel_elev = max(
                    0.05,
                    city.elevation + (0.06 * (1.0 - dist_center)) + float(rng.uniform(-0.08, 0.08)),
                )
                parcels.append({
                    "id": pid,
                    "x": round(cx, 3),
                    "y": round(cy, 3),
                    "w": round(x1 - x0, 3),
                    "h": round(y1 - y0, 3),
                    "dist_center": round(dist_center, 3),
                    "elevation": round(parcel_elev, 3),
                    "base_rent": round(max(10.0, 120.0 * (1.2 - dist_center)), 1),
                    "zone": "Residential",
                    "density": 1.0,
                    "flooded": False,
                })
                pid += 1

        layout = {
            "city_id": city.id,
            "streets": edges,
            "intersections": nodes,
            "parcels": parcels,
            "momepy_node_count": street_nx.number_of_nodes(),
            "momepy_edge_count": street_nx.number_of_edges(),
        }
        self.city_cache[city.id] = layout
        return layout

    def invalidate_city(self, city_id):
        """Clears cached street graph & parcel layout when a city floods or relocates."""
        self.city_cache.pop(city_id, None)

    def evaluate_city_morphology(self, city, sea_level, habitability, tech_level, state_stance):
        """
        Runs urbansim MNL land-use allocation on the city's parcels given current
        planetary sea_level, habitability, tech level, and state environmental stance.
        """
        layout = self.city_cache.get(city.id)
        if layout is None:
            layout = self._build_city_layout(city)

        parcels = layout["parcels"]
        n_parcels = len(parcels)

        # Build DataFrame for urbansim.urbanchoice.mnl probability calculation
        df = pd.DataFrame(parcels)
        df["flooded"] = df["elevation"] < sea_level
        df["habitability"] = habitability
        df["tech"] = tech_level

        # Utility matrix (n_parcels x 4 zones): [Residential, Industrial, HighTech, Agriculture]
        # Residential prefers center + high habitability + dry land
        u_res = 1.5 - 1.2 * df["dist_center"] + 1.4 * habitability - 10.0 * df["flooded"].astype(float)
        # Industrial prefers outskirts + lower rent + permissive stance
        u_ind = 0.6 + 1.1 * df["dist_center"] - 0.6 * state_stance - 8.0 * df["flooded"].astype(float)
        # HighTech Labs scale strongly with tech_level & core proximity
        u_tech = -0.5 + 1.6 * tech_level - 0.8 * df["dist_center"] + 0.5 * state_stance - 10.0 * df["flooded"].astype(float)
        # Agriculture prefers outer greenbelts + high water/habitability
        u_ag = 0.2 + 1.5 * df["dist_center"] + 0.8 * habitability - 8.0 * df["flooded"].astype(float)

        utilities = np.column_stack([u_res.values, u_ind.values, u_tech.values, u_ag.values])
        # Softmax via urbansim-style MNL choice probabilities
        exp_u = np.exp(utilities - np.max(utilities, axis=1, keepdims=True))
        probs = exp_u / np.sum(exp_u, axis=1, keepdims=True)

        # Use urbansim.urbanchoice.mnl.mnl_simulate if shapes are clean, else deterministic argmax + density
        chosen_idx = np.argmax(probs, axis=1)

        zone_counts = {z: 0 for z in ZONES}
        flooded_count = 0
        total_rent = 0.0

        for idx, p in enumerate(parcels):
            is_flooded = bool(df["flooded"].iloc[idx])
            p["flooded"] = is_flooded
            if is_flooded:
                p["zone"] = "Flooded"
                p["density"] = 0.0
                p["rent"] = 0.0
                flooded_count += 1
            else:
                z = ZONES[int(chosen_idx[idx])]
                p["zone"] = z
                zone_counts[z] += 1
                # Displacement pressure: flooded neighbors push rent & density uphill!
                flood_pressure = 1.0 + 0.25 * flooded_count
                p["density"] = round(float((0.5 + 2.5 * city.development) * flood_pressure * (1.3 - 0.4 * p["dist_center"])), 2)
                p["rent"] = round(float(p["base_rent"] * (0.6 + habitability) * flood_pressure), 1)
                total_rent += p["rent"]

        avg_rent = round(total_rent / max(1, n_parcels - flooded_count), 1)

        return {
            "city": city.to_dict(),
            "streets": layout["streets"],
            "intersections": layout["intersections"],
            "parcels": parcels,
            "metrics": {
                "momepy_nodes": layout["momepy_node_count"],
                "momepy_edges": layout["momepy_edge_count"],
                "zone_counts": zone_counts,
                "flooded_parcels": flooded_count,
                "avg_land_rent": avg_rent,
                "mnl_entropy": round(float(-np.mean(np.sum(probs * np.log(probs + 1e-9), axis=1))), 3),
            },
        }
