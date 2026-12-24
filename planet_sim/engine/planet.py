"""
planet_sim/engine/planet.py
Procedural generation and spatial model for the Fictional Sandbox Planet.
Handles terrain generation (continents, mountains, biomes), sea-level flooding,
fictional states/borders, cities, and elevation-aware settlement adaptation.
"""

import math
import numpy as np
from config import GRID_WIDTH, GRID_HEIGHT, N_STATES, N_CITIES


class BiomeType:
    DEEP_OCEAN      = 0
    SHALLOW_OCEAN   = 1
    ICE             = 2
    TUNDRA          = 3
    TAIGA           = 4
    TEMPERATE_FOREST= 5
    RAINFOREST      = 6
    SAVANNA         = 7
    GRASSLAND       = 8
    ARID_DESERT     = 9
    BARREN_ROCK     = 10

BIOME_COLORS = {
    BiomeType.DEEP_OCEAN:       (12, 28, 64),
    BiomeType.SHALLOW_OCEAN:    (28, 84, 140),
    BiomeType.ICE:              (225, 240, 255),
    BiomeType.TUNDRA:           (160, 175, 170),
    BiomeType.TAIGA:            (45, 90, 65),
    BiomeType.TEMPERATE_FOREST: (55, 130, 60),
    BiomeType.RAINFOREST:       (20, 110, 40),
    BiomeType.SAVANNA:          (180, 165, 80),
    BiomeType.GRASSLAND:        (110, 160, 70),
    BiomeType.ARID_DESERT:      (210, 180, 120),
    BiomeType.BARREN_ROCK:      (120, 105, 90),
}


class City:
    def __init__(self, city_id, name, lon, lat, state_id, elevation):
        self.id = city_id
        self.name = name
        self.lon = lon          # 0.0 to 1.0 (normalized)
        self.lat = lat          # -pi/2 to pi/2 (radians)
        self.state_id = state_id
        self.elevation = elevation
        self.population = 1.0e5
        self.development = 0.10
        self.flooded = False
        self.abandoned = False
        self.relocation_count = 0
        self.original_name = name
        self.is_district = False
        self.parent_megacity = None

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'original_name': self.original_name,
            'is_district': self.is_district,
            'parent_megacity': self.parent_megacity,
            'lon': round(self.lon, 4),
            'lat': round(self.lat, 4),
            'state_id': self.state_id,
            'elevation': round(self.elevation, 3),
            'population': 0 if self.abandoned else int(self.population),
            'development': round(self.development, 3),
            'flooded': self.flooded,
            'abandoned': self.abandoned,
            'relocation_count': self.relocation_count,
        }


class StateFaction:
    def __init__(
        self,
        state_id,
        name,
        color_rgb,
        capital_coords,
        body_id="homeworld",
        origin_colony_id=None,
        is_offworld_sovereign=False,
        parent_state_id=None,
    ):
        self.id = state_id
        self.name = name
        self.color_rgb = color_rgb  # (r, g, b)
        self.capital_coords = capital_coords  # (lon, lat)
        self.body_id = body_id
        self.origin_colony_id = origin_colony_id
        self.is_offworld_sovereign = bool(is_offworld_sovereign)
        self.parent_state_id = parent_state_id
        
        # Cliodynamics state variables (Turchin SDT)
        self.population = 1.0e6
        self.elites = 1000.0
        self.real_wages = 1.00
        self.fiscal_health = 1.00
        self.instability = 0.08      # PSI (Political Stress Index)
        
        # Social & Environmental parameters
        self.development = 0.15
        self.environmental_awareness = 0.05
        self.environmental_stance = 0.00   # -1 (exploit) to +1 (preserve)
        self.religion = None
        self.ideology = None
        
        # Economic policy
        self.elite_tax = 0.12
        self.public_goods = 0.18
        
        # Cell count
        self.land_cells = 0

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'body_id': getattr(self, 'body_id', 'homeworld'),
            'origin_colony_id': getattr(self, 'origin_colony_id', None),
            'is_offworld_sovereign': bool(getattr(self, 'is_offworld_sovereign', False)),
            'parent_state_id': getattr(self, 'parent_state_id', None),
            'color': f"rgb({self.color_rgb[0]},{self.color_rgb[1]},{self.color_rgb[2]})",
            'population': int(self.population),
            'elites': int(self.elites),
            'real_wages': round(self.real_wages, 3),
            'fiscal_health': round(self.fiscal_health, 3),
            'instability': round(self.instability, 3),
            'development': round(self.development, 3),
            'awareness': round(self.environmental_awareness, 3),
            'stance': round(self.environmental_stance, 3),
            'elite_tax': round(self.elite_tax, 3),
            'public_goods': round(self.public_goods, 3),
            'religion': self.religion.name if self.religion else 'Animism',
            'ideology': self.ideology.name if self.ideology else 'Traditionalism',
            'land_cells': self.land_cells
        }


class ProceduralWorld:
    """
    Simulates the spatial planetary surface:
    - 2D grid elevation heightmap with continents & mountains
    - Dynamic sea level flooding & retreat
    - Latitudinal and altitudinal temperature/moisture gradients
    - Biome distribution
    - States and cities
    """

    # Phonaesthetic one-word sovereign state pool grouped by regional linguistic family:
    # (no apostrophes, clear pronunciation, natural demonyms)
    STATE_NAME_FAMILIES = {
        "maritime_classical": ["Meros", "Savalos", "Caloria", "Tarsis", "Velora", "Naris"],
        "northern_border":    ["Ostmark", "Nordland", "Karden", "Bralt", "Alden", "Vester"],
        "steppe_highland":    ["Samandar", "Khorstan", "Baktar", "Almor", "Qadar", "Zandar"],
        "archipelagic":       ["Malaka", "Toruva", "Lanora", "Samaris", "Marola", "Talava"],
    }
    STATE_NAMES = [n for fam in STATE_NAME_FAMILIES.values() for n in fam]

    STATE_COLORS = [
        (65, 145, 245),   # Azure
        (240, 110, 60),   # Amber
        (60, 205, 130),   # Emerald
        (180, 85, 235),   # Violet
        (245, 205, 55),   # Gold
        (230, 65, 105)    # Crimson
    ]

    CITY_PREFIXES = ["Neo-", "Port ", "Fort ", "Mount ", "Upper ", "New ", "Cape ", "San "]
    CITY_ROOTS = [
        "Vanguard", "Astra", "Haven", "Elysium", "Apex", "Kryos", "Solis", "Aethel",
        "Meridian", "Zenith", "Borealis", "Nadir", "Arcadia", "Helios", "Thule",
        "Veridia", "Titan", "Olympus", "Vesper", "Dawn", "Aegis", "Vortex"
    ]

    def __init__(self, seed=42):
        self.w = GRID_WIDTH
        self.h = GRID_HEIGHT
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        
        # 1. Generate Terrain Elevation Heightmap
        self.elevation = self._generate_heightmap()
        
        # 2. Dynamic Sea Level (starts so that ~35% of planet is land initially)
        self.sea_level = 0.42
        
        # 3. Moisture map
        self.moisture = self._generate_moisture_map()
        
        # 4. State Voronoi partition & Cities
        self.states = []
        self.cities = []
        self.state_grid = np.zeros((self.h, self.w), dtype=np.int32)
        self.biome_grid = np.zeros((self.h, self.w), dtype=np.uint8)
        self.ecumenopolis_active = False
        self.ecumenopolis_city_name = "Qamar Prime Ecumenopolis"
        self.ecumenopolis_year = None
        
        self._init_states()
        self._init_cities()
        self.update_biomes(mean_temp=260.0, biomass=0.02)

    def _generate_noise_octave(self, w, h, freq_x, freq_y, seed):
        rng = np.random.default_rng(seed)
        grid = rng.random((max(2, freq_y), max(2, freq_x))).astype(np.float32)
        # Bilinear interpolation to (h, w)
        y_coords = np.linspace(0, grid.shape[0] - 1, h)
        x_coords = np.linspace(0, grid.shape[1] - 1, w)
        
        y0 = np.floor(y_coords).astype(int)
        y1 = np.clip(y0 + 1, 0, grid.shape[0] - 1)
        x0 = np.floor(x_coords).astype(int)
        x1 = np.clip(x0 + 1, 0, grid.shape[1] - 1)
        
        wy = (y_coords - y0)[:, None]
        wx = (x_coords - x0)[None, :]
        
        top = (1 - wx) * grid[y0[:, None], x0] + wx * grid[y0[:, None], x1]
        bottom = (1 - wx) * grid[y1[:, None], x0] + wx * grid[y1[:, None], x1]
        return ((1 - wy) * top + wy * bottom).astype(np.float32)

    def _generate_heightmap(self):
        w, h = self.w, self.h
        # Low frequency: major continental plates
        continents = self._generate_noise_octave(w, h, 4, 2, self.seed + 101)
        # Mid frequency: mountain chains
        hills = self._generate_noise_octave(w, h, 8, 4, self.seed + 202)
        # High frequency ridged noise: mountain crags
        crags_raw = self._generate_noise_octave(w, h, 16, 8, self.seed + 303)
        crags = 1.0 - np.abs(crags_raw - 0.5) * 2.0
        # Ultra-fine detail
        detail = self._generate_noise_octave(w, h, 32, 16, self.seed + 404)
        
        raw = 0.52 * continents + 0.28 * hills + 0.15 * crags + 0.05 * detail
        lo, hi = float(raw.min()), float(raw.max())
        return ((raw - lo) / max(1e-6, hi - lo)).astype(np.float32)

    def _generate_moisture_map(self):
        w, h = self.w, self.h
        noise = self._generate_noise_octave(w, h, 6, 3, self.seed + 505)
        # Latitude Hadley cell effect: wet equator, dry subtropics, wet temperate
        lats = np.linspace(-np.pi / 2, np.pi / 2, h)
        hadley = 0.5 + 0.5 * np.cos(2.0 * lats)[:, None]
        return np.clip(0.4 * noise + 0.6 * hadley, 0.0, 1.0).astype(np.float32)

    def _init_states(self):
        w, h = self.w, self.h
        self.states = []
        
        # Find land coordinates
        land_y, land_x = np.where(self.elevation >= self.sea_level)
        if len(land_y) < N_STATES:
            # Fallback if sea level covers too much
            land_y, land_x = np.where(self.elevation >= 0.3)
            
        indices = self.rng.choice(len(land_y), size=N_STATES, replace=False)
        centers_x = land_x[indices]
        centers_y = land_y[indices]
        
        # 3D spherical positions of state centers for distance metrics
        u = centers_x / float(w)
        v = centers_y / float(h)
        theta = (u - 0.5) * 2 * math.pi
        lat = (v - 0.5) * math.pi
        cx = np.cos(lat) * np.sin(theta)
        cy = np.sin(lat)
        cz = np.cos(lat) * np.cos(theta)
        centers_3d = np.stack([cx, cy, cz], axis=1)

        chosen_names = list(
            self.rng.choice(self.STATE_NAMES, size=N_STATES, replace=False)
            if N_STATES <= len(self.STATE_NAMES)
            else [self.STATE_NAMES[i % len(self.STATE_NAMES)] for i in range(N_STATES)]
        )
        for i in range(N_STATES):
            name = str(chosen_names[i])
            color = self.STATE_COLORS[i % len(self.STATE_COLORS)]
            self.states.append(StateFaction(i, name, color, (float(u[i]), float(lat[i]))))

        # Build Voronoi map across the entire planetary grid
        all_u = np.arange(w) / float(w)
        all_v = np.arange(h) / float(h)
        all_theta = (all_u - 0.5) * 2 * math.pi
        all_lat = (all_v - 0.5) * math.pi
        
        X = np.cos(all_lat)[:, None] * np.sin(all_theta)[None, :]
        Y = np.sin(all_lat)[:, None] * np.ones_like(all_theta)[None, :]
        Z = np.cos(all_lat)[:, None] * np.cos(all_theta)[None, :]
        grid_3d = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)

        # Dot product with centers for spherical nearest neighbor
        dot_products = grid_3d @ centers_3d.T
        nearest_state = np.argmax(dot_products, axis=1).astype(np.int32)
        self.state_grid = nearest_state.reshape(h, w)
        
        # Count land cells per state
        is_land = (self.elevation >= self.sea_level)
        for s in self.states:
            s.land_cells = int(np.sum((self.state_grid == s.id) & is_land))

    def _init_cities(self):
        w, h = self.w, self.h
        self.cities = []
        safe_margin = 0.03
        is_land = (self.elevation >= self.sea_level + safe_margin)
        land_y, land_x = np.where(is_land)
        if len(land_y) < N_CITIES:
            is_land = (self.elevation >= self.sea_level + 0.008)
            land_y, land_x = np.where(is_land)

        if len(land_y) == 0:
            return

        # Place cities on well-drained land above shoreline
        attempts = 0
        used_coords = set()
        while len(self.cities) < N_CITIES and attempts < N_CITIES * 40:
            attempts += 1
            idx = self.rng.integers(0, len(land_y))
            y, x = int(land_y[idx]), int(land_x[idx])
            if (y, x) in used_coords:
                continue
            used_coords.add((y, x))

            lon = (x + 0.5) / float(w)
            lat = ((y + 0.5) / float(h) - 0.5) * math.pi
            state_id = int(self.state_grid[y, x])
            elev = float(self.elevation[y, x])

            prefix = self.rng.choice(self.CITY_PREFIXES) if self.rng.random() < 0.4 else ""
            root = self.rng.choice(self.CITY_ROOTS)
            name = f"{prefix}{root}"

            city = City(len(self.cities), name, lon, lat, state_id, elev)
            city.development = float(self.rng.uniform(0.1, 0.4))
            self.cities.append(city)

    def sample_elevation_at(self, lon, lat):
        """Samples grid elevation at normalized lon [0,1) and lat [-pi/2, pi/2]."""
        w, h = self.w, self.h
        gx = int(round((lon % 1.0) * (w - 1))) % w
        gy = int(np.clip(round(((lat / math.pi) + 0.5) * (h - 1)), 0, h - 1))
        return float(self.elevation[gy, gx]), gy, gx

    def check_city_flooding(self):
        """
        Checks if sea-level rise has inundated any settlements.
        Inundated settlements either relocate inland to nearby higher ground
        or are permanently abandoned underwater (redistributing population to dry cities).
        """
        w, h = self.w, self.h
        events = []
        occupied_cells = {
            (
                int(np.clip(round(((c.lat / math.pi) + 0.5) * (h - 1)), 0, h - 1)),
                int(round((c.lon % 1.0) * (w - 1))) % w,
            )
            for c in self.cities
            if not c.abandoned
        }

        for city in self.cities:
            if city.abandoned:
                city.flooded = True
                city.population = 0
                continue

            grid_elev, cy, cx = self.sample_elevation_at(city.lon, city.lat)
            city.elevation = grid_elev

            if grid_elev < self.sea_level + 0.004:
                city.flooded = True
                city.relocation_count += 1
                events.append({
                    'type': 'flood',
                    'city': city.name,
                    'state_id': city.state_id,
                    'msg': f"Ocean inundation reached {city.name}! Citizens are evacuating inland."
                })

                # 1. Prefer nearby uphill cells within local coastal hinterland (radius <= 14 cells)
                best_cell = None
                best_score = -1e9
                for radius in (7, 16):
                    y0 = max(1, cy - radius)
                    y1 = min(h - 2, cy + radius)
                    for ny in range(y0, y1 + 1):
                        for dx in range(-radius, radius + 1):
                            nx_cell = (cx + dx) % w
                            if (ny, nx_cell) in occupied_cells:
                                continue
                            cand_elev = float(self.elevation[ny, nx_cell])
                            if cand_elev < self.sea_level + 0.028:
                                continue
                            same_state_bonus = 0.25 if int(self.state_grid[ny, nx_cell]) == city.state_id else -0.15
                            dist_pen = 0.012 * math.hypot(ny - cy, dx)
                            score = (cand_elev - self.sea_level) + same_state_bonus - dist_pen
                            if score > best_score:
                                best_score = score
                                best_cell = (ny, nx_cell)
                    if best_cell is not None:
                        break

                # 2. Fallback: any dry highland in the same polity
                if best_cell is None:
                    state_mask = (self.state_grid == city.state_id) & (self.elevation >= self.sea_level + 0.025)
                    high_y, high_x = np.where(state_mask)
                    if len(high_y) > 0:
                        dists = (high_y - cy) ** 2 + ((high_x - cx + w // 2) % w - w // 2) ** 2
                        order = np.argsort(dists)
                        for idx in order[:25]:
                            cand = (int(high_y[idx]), int(high_x[idx]))
                            if cand not in occupied_cells:
                                best_cell = cand
                                break

                if best_cell is not None:
                    occupied_cells.discard((cy, cx))
                    new_y, new_x = best_cell
                    occupied_cells.add((new_y, new_x))
                    city.lon = (new_x + 0.5) / float(w)
                    city.lat = ((new_y + 0.5) / float(h) - 0.5) * math.pi
                    city.elevation = float(self.elevation[new_y, new_x])
                    city.state_id = int(self.state_grid[new_y, new_x])
                    city.flooded = False
                    city.abandoned = False
                    city.development = max(0.05, city.development * 0.88)
                    events.append({
                        'type': 'rebuild',
                        'city': city.name,
                        'state_id': city.state_id,
                        'msg': f"{city.name} relocated inland to dry ground (Elev: {city.elevation:.2f})."
                    })
                else:
                    # 3. Entire island/basin submerged: permanently abandon settlement & evacuate survivors
                    occupied_cells.discard((cy, cx))
                    evacuees = city.population
                    city.abandoned = True
                    city.flooded = True
                    city.population = 0
                    dry_cities = [
                        c for c in self.cities
                        if not c.abandoned and c.id != city.id and c.elevation >= self.sea_level + 0.004
                    ]
                    refuge_name = "highland shelters"
                    if dry_cities:
                        same_polity = [c for c in dry_cities if c.state_id == city.state_id]
                        pool = same_polity if same_polity else dry_cities
                        refuge = max(pool, key=lambda c: c.elevation)
                        refuge.population += evacuees
                        refuge_name = refuge.name
                    events.append({
                        'type': 'abandon',
                        'city': city.name,
                        'state_id': city.state_id,
                        'msg': f"{city.name} was permanently abandoned to the rising ocean; survivors evacuated to {refuge_name}."
                    })
            else:
                city.flooded = False

        # Recompute dry land cells per state as sea level shifts
        is_land = (self.elevation >= self.sea_level)
        for s in self.states:
            s.land_cells = int(np.sum((self.state_grid == s.id) & is_land))

        return events

    def update_biomes(self, mean_temp, biomass):
        """
        Computes dynamic biomes per cell based on temperature, moisture, and biomass.
        """
        w, h = self.w, self.h
        lats = np.linspace(-np.pi / 2, np.pi / 2, h)
        # Local temperature formula: Mean - Pole-to-Equator gradient - Altitude lapse
        equator_factor = np.cos(lats)[:, None]
        local_temp = (mean_temp - 25.0) + (35.0 * equator_factor) - (self.elevation * 15.0)
        
        is_ocean = (self.elevation < self.sea_level)
        depth = (self.sea_level - self.elevation) / max(0.01, self.sea_level)
        
        # Start with default barren rock
        grid = np.full((h, w), BiomeType.BARREN_ROCK, dtype=np.uint8)
        
        # Ocean cells
        ocean_deep = is_ocean & (depth > 0.15)
        ocean_shallow = is_ocean & (~ocean_deep)
        grid[ocean_shallow] = BiomeType.SHALLOW_OCEAN
        grid[ocean_deep] = BiomeType.DEEP_OCEAN
        
        # Land cells
        land = ~is_ocean
        freezing = land & (local_temp < 268.0)
        grid[freezing] = BiomeType.ICE
        
        tundra = land & (local_temp >= 268.0) & (local_temp < 275.0)
        grid[tundra] = BiomeType.TUNDRA
        
        habitable_land = land & (local_temp >= 275.0)
        
        # Temperate / warm biomes modulated by biomass and moisture
        moist = self.moisture
        if biomass > 0.05:
            rainforest = habitable_land & (local_temp > 293.0) & (moist > 0.65)
            savanna    = habitable_land & (local_temp > 293.0) & (moist <= 0.65) & (moist > 0.35)
            desert     = habitable_land & (local_temp > 293.0) & (moist <= 0.35)
            
            temp_forest= habitable_land & (local_temp <= 293.0) & (moist > 0.55)
            grassland  = habitable_land & (local_temp <= 293.0) & (moist <= 0.55) & (moist > 0.25)
            taiga      = habitable_land & (local_temp < 280.0) & (moist > 0.30)
            
            grid[rainforest] = BiomeType.RAINFOREST
            grid[savanna]    = BiomeType.SAVANNA
            grid[desert]     = BiomeType.ARID_DESERT
            grid[temp_forest]= BiomeType.TEMPERATE_FOREST
            grid[grassland]  = BiomeType.GRASSLAND
            grid[taiga]      = BiomeType.TAIGA
        else:
            # Barren / Pre-terraformed planet
            hot_desert = habitable_land & (local_temp > 300.0)
            grid[hot_desert] = BiomeType.ARID_DESERT
            
        self.biome_grid = grid
        return grid

    def get_surface_albedo(self, mean_temp, biomass):
        """
        Computes the global area-weighted planetary albedo based on biomes.
        """
        is_ocean = (self.elevation < self.sea_level)
        ice_cells = (self.biome_grid == BiomeType.ICE)
        land_cells = (~is_ocean) & (~ice_cells)
        
        total = float(self.w * self.h)
        f_ocean = np.sum(is_ocean) / total
        f_ice = np.sum(ice_cells) / total
        f_land = np.sum(land_cells) / total
        
        land_albedo = max(0.18, 0.35 - 0.15 * min(1.0, biomass * 1.5))
        return float(f_ocean * 0.08 + f_ice * 0.65 + f_land * land_albedo)

    def merge_settlements_into_ecumenopolis(self, year=0.0):
        """
        Merges all active dry settlements on Qamar into unified districts of
        Qamar Prime Ecumenopolis once the Planetary Ecumenopolis milestone is unlocked.
        """
        if self.ecumenopolis_active:
            return None
        self.ecumenopolis_active = True
        self.ecumenopolis_year = round(float(year), 1)
        merged_count = 0
        for city in self.cities:
            if getattr(city, 'abandoned', False):
                continue
            if not getattr(city, 'original_name', None):
                city.original_name = city.name
            city.is_district = True
            city.parent_megacity = self.ecumenopolis_city_name
            if "District" not in city.name:
                city.name = f"{city.original_name} District"
            city.development = float(max(city.development, 0.90))
            merged_count += 1
        for st in self.states:
            st.development = float(max(st.development, 0.90))
        return {
            'type': 'milestone',
            'severity': 'critical',
            'causes': ['technological_research'],
            'msg': (
                f"PLANETARY ECUMENOPOLIS UNIFICATION (Year {int(year)}): All {merged_count} settlements on Qamar "
                f"merged into continuous urban districts of {self.ecumenopolis_city_name}!"
            ),
        }

    def ecumenopolis_summary(self, population=0.0):
        dry_cities = [c for c in self.cities if not getattr(c, 'abandoned', False)]
        if self.ecumenopolis_active:
            sprawl = float(min(1.0, 0.72 + 0.28 * min(1.0, float(population) / 1.5e12)))
        elif float(population) > 1.0e10:
            sprawl = float(min(0.65, 0.65 * (math.log10(float(population)) - 10.0) / 1.7))
        else:
            sprawl = 0.0
        return {
            'active': bool(self.ecumenopolis_active),
            'megacity_name': self.ecumenopolis_city_name,
            'unified_year': self.ecumenopolis_year,
            'district_count': len(dry_cities),
            'sprawl_coverage': round(sprawl, 3),
        }
