"""
planet_sim/engine/spatial_network.py
Spatial Econometrics (libpysal) & Complex Network Topology (networkx).

Features:
  - Spatial Contiguity Weights Matrix (W) constructed from Voronoi state borders
  - Spatial Lag Spillover: political instability (psi), environmental awareness,
    and development diffuse across borders
  - Global Moran's I spatial autocorrelation indices
  - NetworkX Inter-State Trade & Resource Flow Graph (Volatiles, Food, Minerals,
    Energy, High-Tech) with betweenness centrality & chokepoint detection
  - NetworkX Diplomatic Alliance & Conflict Blocs
"""

import math
import numpy as np

from engine.repo_loader import init_refinement_repos

init_refinement_repos()

import libpysal
import networkx as nx


COMMODITIES = ("Volatiles", "Food", "Minerals", "Energy", "High-Tech")


class SpatialNetworkEngine:
    def __init__(self, world, seed=42):
        self.rng = np.random.default_rng(seed)
        self.n_states = len(world.states)
        self.state_grid = world.state_grid

        # 1. Build real libpysal.weights.W from Voronoi state border contiguity
        self.neighbors, self.weights_dict = self._build_border_adjacency(world)
        self.w_matrix = libpysal.weights.W(self.neighbors, self.weights_dict, silence_warnings=True)
        self.w_matrix.transform = "r"  # Row-standardize for spatial lag & Moran's I

        # 2. Complex Networks (NetworkX)
        self.trade_graph = nx.DiGraph()
        self.alliance_graph = nx.Graph()
        self.moran_stats = {
            "instability": 0.0,
            "development": 0.0,
            "awareness": 0.0,
        }
        self.spillover_pressures = {s.id: 0.0 for s in world.states}
        self._init_graphs(world)

    def _build_border_adjacency(self, world):
        """Extracts exact neighbor pairs from the planetary Voronoi state_grid."""
        grid = world.state_grid
        h, w = grid.shape
        adj = {i: set() for i in range(self.n_states)}

        # Horizontal wrap-around + vertical contiguity
        for y in range(h):
            for x in range(w):
                s1 = int(grid[y, x])
                s_right = int(grid[y, (x + 1) % w])
                if s1 != s_right:
                    adj[s1].add(s_right)
                    adj[s_right].add(s1)
                if y + 1 < h:
                    s_down = int(grid[y + 1, x])
                    if s1 != s_down:
                        adj[s1].add(s_down)
                        adj[s_down].add(s1)

        # Ensure connected fallback if an island state has 0 contiguous neighbors
        for i in range(self.n_states):
            if not adj[i]:
                nxt = (i + 1) % self.n_states
                adj[i].add(nxt)
                adj[nxt].add(i)

        neighbors = {i: sorted(list(nbs)) for i, nbs in adj.items()}
        weights = {i: [1.0] * len(nbs) for i, nbs in neighbors.items()}
        return neighbors, weights

    def _init_graphs(self, world):
        for s in world.states:
            self.trade_graph.add_node(
                s.id,
                name=s.name,
                color=f"rgb({s.color_rgb[0]},{s.color_rgb[1]},{s.color_rgb[2]})",
                lon=round(s.capital_coords[0], 4),
                lat=round(s.capital_coords[1], 4),
            )
            self.alliance_graph.add_node(s.id, name=s.name)

        # Seed initial trade corridors along contiguous borders
        for u, nbs in self.neighbors.items():
            for v in nbs:
                if u < v:
                    comm = str(self.rng.choice(COMMODITIES))
                    self.trade_graph.add_edge(u, v, commodity=comm, volume=10.0)
                    self.trade_graph.add_edge(v, u, commodity=str(self.rng.choice(COMMODITIES)), volume=8.0)

    def _compute_moran_i(self, values):
        """Computes Global Moran's I using libpysal's row-standardized spatial weights W."""
        y = np.asarray(values, dtype=float)
        n = len(y)
        if n < 3:
            return 0.0
        z = y - y.mean()
        denom = float(np.sum(z ** 2))
        if denom < 1e-12:
            return 0.0
        wy = libpysal.weights.lag_spatial(self.w_matrix, z)
        num = float(np.sum(z * wy))
        s0 = float(self.w_matrix.s0)
        if s0 <= 0:
            return 0.0
        return round(max(-1.0, min(1.0, (n / s0) * (num / denom))), 3)

    def step(self, dt, states, relations):
        """
        1. Computes spatial lag spillover across contiguous borders (libpysal).
        2. Computes Global Moran's I spatial autocorrelation.
        3. Updates trade flows, chokepoint centrality, and alliance blocs (networkx).
        """
        events = []
        n = len(states)
        psi_vec = np.array([s.instability for s in states], dtype=float)
        dev_vec = np.array([s.development for s in states], dtype=float)
        aw_vec = np.array([s.environmental_awareness for s in states], dtype=float)

        # Spatial lags W * y
        lag_psi = libpysal.weights.lag_spatial(self.w_matrix, psi_vec)
        lag_aw = libpysal.weights.lag_spatial(self.w_matrix, aw_vec)

        for idx, s in enumerate(states):
            # Contagion: neighboring crisis spills over (+refugee/border friction)
            psi_diff = float(lag_psi[idx] - s.instability)
            spillover = max(0.0, psi_diff) * 0.12
            self.spillover_pressures[s.id] = round(float(lag_psi[idx]), 3)
            s.instability = float(max(0.0, min(1.5, s.instability + spillover * dt)))

            # Awareness diffusion across borders
            aw_diff = float(lag_aw[idx] - s.environmental_awareness)
            if aw_diff > 0:
                s.environmental_awareness = float(min(1.0, s.environmental_awareness + 0.05 * aw_diff * dt))

            if spillover > 0.03 and s.instability > 0.65 and self.rng.random() < 0.03 * dt:
                events.append({
                    "type": "spillover",
                    "severity": "major",
                    "state_id": s.id,
                    "causes": ["border_contagion", "spatial_lag_psi"],
                    "msg": f"Border Spillover: Refugee & unrest pressure radiating into {s.name} (Spatial Lag PSI: {lag_psi[idx]:.2f}).",
                })

        # Global Moran's I
        self.moran_stats = {
            "instability": self._compute_moran_i(psi_vec),
            "development": self._compute_moran_i(dev_vec),
            "awareness": self._compute_moran_i(aw_vec),
        }

        # Update NetworkX Trade & Alliance Graphs
        self.alliance_graph.clear_edges()
        for (i, j), score in relations.items():
            if i >= j:
                continue
            s1, s2 = states[i], states[j]
            if score > 40.0:
                self.alliance_graph.add_edge(i, j, status="Allied", weight=round(score, 1))
            elif score < -30.0:
                # Hostility disrupts trade volume
                if self.trade_graph.has_edge(i, j):
                    self.trade_graph[i][j]["volume"] = max(0.5, self.trade_graph[i][j]["volume"] * (1.0 - 0.3 * dt))
                if self.trade_graph.has_edge(j, i):
                    self.trade_graph[j][i]["volume"] = max(0.5, self.trade_graph[j][i]["volume"] * (1.0 - 0.3 * dt))
            else:
                # Peaceful trade grows with joint development
                base_vol = 5.0 + 45.0 * (s1.development + s2.development) * (1.0 + max(0.0, score) / 100.0)
                if self.trade_graph.has_edge(i, j):
                    self.trade_graph[i][j]["volume"] = round(base_vol, 1)
                if self.trade_graph.has_edge(j, i):
                    self.trade_graph[j][i]["volume"] = round(base_vol * 0.9, 1)

        return events

    def to_dict(self, states):
        centrality = nx.betweenness_centrality(self.trade_graph, weight="volume")
        blocs = [sorted(list(c)) for c in nx.connected_components(self.alliance_graph) if len(c) > 1]

        nodes = []
        for s in states:
            nodes.append({
                "id": s.id,
                "name": s.name,
                "color": f"rgb({s.color_rgb[0]},{s.color_rgb[1]},{s.color_rgb[2]})",
                "lon": round(s.capital_coords[0], 4),
                "lat": round(s.capital_coords[1], 4),
                "centrality": round(centrality.get(s.id, 0.0), 3),
                "spatial_lag_psi": self.spillover_pressures.get(s.id, 0.0),
                "neighbors": self.neighbors.get(s.id, []),
            })

        trade_edges = []
        for u, v, d in self.trade_graph.edges(data=True):
            trade_edges.append({
                "source": u,
                "target": v,
                "commodity": d.get("commodity", "Goods"),
                "volume": d.get("volume", 1.0),
            })

        alliance_edges = [
            {"source": u, "target": v, "weight": d.get("weight", 50.0)}
            for u, v, d in self.alliance_graph.edges(data=True)
        ]

        return {
            "moran_i": self.moran_stats,
            "nodes": nodes,
            "trade_edges": trade_edges,
            "alliance_edges": alliance_edges,
            "alliance_blocs": blocs,
            "total_trade_volume": round(sum(e["volume"] for e in trade_edges), 1),
        }
