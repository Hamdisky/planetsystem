"""
planet_sim/solar_system_engine.py
Procedural Multi-Body Solar System, Keplerian Astrodynamics, Hohmann vs.
Brachistochrone Transfer Windows, & Light-Lag Sovereignty Decay Engine
(100% Torch-Free, Zero-LLM).

Implements:
  1. Deterministic procedural star system generation (Host Star, Homeworld,
     Inner Geothermal/Metallic World, Outer Habitable-Edge Terrestrial World,
     Cislunar & Low-Orbit Hubs, L1/L4 Lagrange Stations, Main Asteroid Belt
     Clusters, and Gas/Ice Giant Moon Systems).
  2. Keplerian orbital propagation (mean anomaly, eccentric 2D heliocentric
     coordinates, parent-relative moon & Trojan Lagrange kinematics).
  3. Two-way speed-of-light communication latency (tau in minutes) between
     every pair of bodies, driving provincial ideological drift and
     organizational branch secession in `ideology_dynamics.py` and
     `orgs_and_geniuses.py`.
  4. Hohmann minimum-energy vs. high-thrust continuous-acceleration
     brachistochrone transfer windows (Delta-v in km/s, synodic phase
     alignment, transit duration in years, gravity-well / tether / ISRU
     propellant discounts).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

import numpy as np

try:
    from engine.repo_loader import init_refinement_repos
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos

init_refinement_repos()

import networkx as nx
from rdflib import Literal
from rdflib.namespace import RDF, RDFS


# Physical Constants (Heliocentric AU / Year / km-s units)
AU_KM: float = 149_597_870.7
LIGHT_MIN_PER_AU: float = 8.316746       # One-way light travel time per AU (minutes)
EARTH_ORBITAL_VEL_KMS: float = 29.7847   # Circular orbital speed at 1 AU around 1 M_sun
SECONDS_PER_YEAR: float = 31_557_600.0

AUTONOMY_STAGES: tuple[str, ...] = (
    "uncolonized",
    "outpost",
    "dependent_territory",
    "autonomous_commonwealth",
    "sovereign_world",
)

COLONY_SETTLEMENT_TEMPLATES: dict[str, list[tuple[str, str]]] = {
    "thurayya": [
        ("Aurum Prime Dome", "dome_capital"),
        ("Chryse Spaceport", "spaceport"),
        ("Qasr al-Dhahab Refinery", "isru_mine"),
        ("Saffron Ridge Array", "solar_array"),
        ("Aurelia Spire", "research_spire"),
        ("Gilded Basin Foundry", "isru_mine"),
    ],
    "ares_basin": [
        ("Mirrikh Landing Dome", "dome_capital"),
        ("Tharsis Mass-Driver", "spaceport"),
        ("Valles Aquifer Vault", "isru_mine"),
        ("Olympus Mirror Array", "solar_array"),
        ("Noctis Bio-Arcology", "research_spire"),
        ("Hellas Sabkha Works", "isru_mine"),
    ],
    "cislunar_depot": [
        ("Shackleton Rim Dome", "dome_capital"),
        ("Qamar Tether Port", "spaceport"),
        ("Aristarchus He-3 Mine", "isru_mine"),
        ("Peaks of Eternal Light", "solar_array"),
        ("Farside Radio Observatory", "research_spire"),
        ("Mare Tranquil Smelter", "isru_mine"),
    ],
    "vulcan_forge": [
        ("Terminator Vault Alpha", "dome_capital"),
        ("Caloris Slag Spaceport", "spaceport"),
        ("Siderophile Core Bore", "isru_mine"),
        ("Helios Collector Matrix", "solar_array"),
        ("Borealis Cold-Trap Lab", "research_spire"),
        ("Pyra Electro-Foundry", "isru_mine"),
    ],
    "belt_transfer_hub": [
        ("Ceres Spin-Cavern", "dome_capital"),
        ("Kawkab Zero-G Dock", "spaceport"),
        ("Occator Brine Extractor", "isru_mine"),
        ("Pallas Ore Processor", "isru_mine"),
        ("Vesta Survey Spire", "research_spire"),
        ("Hygiea Propellant Tankage", "spaceport"),
    ],
    "jovian_titan": [
        ("Europa Sub-Ice Citadel", "dome_capital"),
        ("Kraken Mare Landing", "spaceport"),
        ("Cryo-Methane Cracker", "isru_mine"),
        ("Tidal Thermal Plant", "solar_array"),
        ("Pelagic Xenolab", "research_spire"),
        ("Tannin Ice Quarry", "isru_mine"),
    ],
    "helios_ice_moon": [
        ("Tiger-Stripe Geyser Dome", "dome_capital"),
        ("Qaf Orbital Anchor", "spaceport"),
        ("Deuterium Plume Harvester", "isru_mine"),
        ("Kronos Flux Collectors", "solar_array"),
        ("Deep Cryo Archive", "research_spire"),
        ("Enceladus Ice Docks", "spaceport"),
    ],
    "low_orbit_ring": [
        ("Aegis Equatorial Hub", "dome_capital"),
        ("Skyhook Docking Spoke", "spaceport"),
        ("Micro-G Alloy Foundry", "isru_mine"),
        ("Orbital Solar Wing", "solar_array"),
    ],
    "L1_mirror_hub": [
        ("Sol-L1 Command Ring", "dome_capital"),
        ("Sunshield Trim Array", "solar_array"),
        ("Lagrange Transit Berth", "spaceport"),
        ("Heliophysics Observatory", "research_spire"),
    ],
    "L4_shipyard": [
        ("Trojan Drydock Prime", "dome_capital"),
        ("Commonwealth Slipway", "spaceport"),
        ("Captured Trojan Quarry", "isru_mine"),
        ("Customs & Quarantine Hub", "research_spire"),
    ],
}

ASTEROID_NAMES: tuple[str, ...] = (
    "16 Psyche", "101955 Bennu", "162173 Ryugu", "1566 Icarus",
    "4660 Nereus", "2024 QK-7", "24 Themis", "433 Eros",
    "511 Davida", "4 Vesta", "2 Pallas", "10 Hygiea",
    "2062 Aten", "99942 Apophis", "101955 Bennu-B", "3200 Phaethon",
    "21 Lutetia", "253 Mathilde", "25143 Itokawa", "65 Cybele",
    "87 Sylvia", "511 Interamnia", "704 Patientia", "52 Europa",
)


@dataclass
class StarParameters:
    name: str
    spectral_class: str
    mass_solar: float          # M_star / M_sun
    luminosity_solar: float    # L_star / L_sun
    effective_temp_k: float
    habitable_inner_au: float
    habitable_outer_au: float
    frost_line_au: float

    def solar_flux_at(self, distance_au: float) -> float:
        """Returns bolometric solar flux relative to 1361 W/m^2 Earth baseline."""
        r = max(0.05, float(distance_au))
        return float(self.luminosity_solar / (r * r))

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "spectral_class": self.spectral_class,
            "mass_solar": round(self.mass_solar, 3),
            "luminosity_solar": round(self.luminosity_solar, 3),
            "effective_temp_k": round(self.effective_temp_k, 0),
            "habitable_inner_au": round(self.habitable_inner_au, 3),
            "habitable_outer_au": round(self.habitable_outer_au, 3),
            "frost_line_au": round(self.frost_line_au, 3),
        }


@dataclass
class CelestialBody:
    body_id: str
    name: str
    body_class: str            # 'terrestrial', 'orbital_hub', 'moon', 'lagrange_hub', 'asteroid_belt', 'gas_giant', 'ice_giant'
    semi_major_axis_au: float  # Heliocentric AU (or parent-relative orbital radius in AU if parent_id is set)
    eccentricity: float
    phase_rad: float           # Current orbital true/mean longitude (radians)
    orbital_period_yrs: float
    gravity_g: float           # Surface or spin gravity relative to 1.0g
    escape_dv_kms: float       # Surface-to-orbit / capture gravity-well Delta-v (km/s)
    radiation_load: float      # Ambient ionizing radiation index in [0.0, 1.0]
    volatile_richness: float   # H2O / CH4 / NH3 / He-3 abundance in [0.0, 1.0]
    metal_richness: float      # Siderophile / PGM / rare-earth abundance in [0.0, 1.0]
    geothermal_tidal_kw: float # Endogenous non-solar thermal/tidal potential in [0.0, 1.0]
    colonizable: bool = True
    parent_id: str | None = None
    lagrange_offset_rad: float | None = None
    x_au: float = 1.0
    y_au: float = 0.0
    heliocentric_r_au: float = 1.0
    solar_flux_rel: float = 1.0
    two_way_light_lag_home_min: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "body_id": self.body_id,
            "name": self.name,
            "body_class": self.body_class,
            "parent_id": self.parent_id,
            "semi_major_axis_au": round(self.semi_major_axis_au, 4),
            "eccentricity": round(self.eccentricity, 3),
            "phase_rad": round(self.phase_rad, 4),
            "orbital_period_yrs": round(self.orbital_period_yrs, 3),
            "gravity_g": round(self.gravity_g, 3),
            "escape_dv_kms": round(self.escape_dv_kms, 2),
            "radiation_load": round(self.radiation_load, 3),
            "volatile_richness": round(self.volatile_richness, 3),
            "metal_richness": round(self.metal_richness, 3),
            "geothermal_tidal_kw": round(self.geothermal_tidal_kw, 3),
            "colonizable": self.colonizable,
            "x_au": round(self.x_au, 4),
            "y_au": round(self.y_au, 4),
            "heliocentric_r_au": round(self.heliocentric_r_au, 4),
            "solar_flux_rel": round(self.solar_flux_rel, 3),
            "two_way_light_lag_home_min": round(self.two_way_light_lag_home_min, 3),
            "surface_telemetry": self._surface_telemetry(),
        }

    def _surface_telemetry(self) -> dict[str, Any]:
        """Returns realistic ambient planetary/orbital conditions for top-ribbon switching."""
        if self.body_id == "thurayya":
            temp_k, pres, o2_pct, hab = 286.0, 0.68, 14.5, 62.4
        elif self.body_id == "ares_basin":
            temp_k, pres, o2_pct, hab = 218.0, 0.08, 0.12, 8.2
        elif self.body_id == "vulcan_forge":
            temp_k, pres, o2_pct, hab = 442.0, 0.02, 0.00, 3.1
        elif self.body_id == "jovian_titan":
            temp_k, pres, o2_pct, hab = 96.0, 1.45, 0.00, 5.8
        elif self.body_id == "helios_ice_moon":
            temp_k, pres, o2_pct, hab = 84.0, 0.01, 0.00, 3.4
        elif self.body_class in ("orbital_hub", "lagrange_hub"):
            temp_k, pres, o2_pct, hab = 293.0, 1.00, 20.90, 48.0
        else:
            temp_k, pres, o2_pct, hab = 210.0, 0.00, 0.00, 2.5
        return {
            "temperature_k": round(temp_k, 1),
            "temperature_c": round(temp_k - 273.15, 1),
            "pressure_atm": round(pres, 3),
            "oxygen_pct": round(o2_pct, 2),
            "habitability_pct": round(hab, 1),
        }


@dataclass
class TransferWindow:
    origin_id: str
    dest_id: str
    distance_au: float
    two_way_light_lag_min: float
    propulsion_mode: str       # 'chemical_hohmann', 'nuclear_thermal', 'fusion_brachistochrone'
    hohmann_dv_kms: float
    effective_dv_kms: float
    transit_years: float
    window_alignment: float    # [0, 1] synodic phase alignment (1.0 = optimal launch window open)
    is_window_open: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "origin_id": self.origin_id,
            "dest_id": self.dest_id,
            "distance_au": round(self.distance_au, 4),
            "two_way_light_lag_min": round(self.two_way_light_lag_min, 2),
            "propulsion_mode": self.propulsion_mode,
            "hohmann_dv_kms": round(self.hohmann_dv_kms, 2),
            "effective_dv_kms": round(self.effective_dv_kms, 2),
            "transit_years": round(self.transit_years, 3),
            "transit_days": round(self.transit_years * 365.25, 1),
            "window_alignment": round(self.window_alignment, 3),
            "is_window_open": self.is_window_open,
        }


@dataclass
class OffWorldColony:
    body_id: str
    name: str
    sponsor_polity_id: int
    founded_year: float
    population: float
    infrastructure_level: float = 0.18
    autonomy_stage: str = "outpost"
    sovereignty_decay: float = 0.0     # [0, 1] effective imperial control loss from light-lag tau
    local_instability: float = 0.08
    controlling_orgs: set[str] = field(default_factory=set)
    dominant_tradition: str = "science_cosmos"
    settlements: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "body_id": self.body_id,
            "name": self.name,
            "sponsor_polity_id": self.sponsor_polity_id,
            "founded_year": round(self.founded_year, 1),
            "population": round(self.population, 0),
            "infrastructure_level": round(self.infrastructure_level, 3),
            "autonomy_stage": self.autonomy_stage,
            "sovereignty_decay": round(self.sovereignty_decay, 3),
            "local_instability": round(self.local_instability, 3),
            "controlling_orgs": sorted(list(self.controlling_orgs)),
            "dominant_tradition": self.dominant_tradition,
            "settlements": self.settlements,
        }


class SolarSystemEngine:
    """
    Procedural multi-body solar system orchestrator computing Keplerian orbital
    kinematics, Hohmann vs. brachistochrone transfer windows, two-way light-lag
    matrices, off-world colony founding, and light-lag sovereignty decay.
    """

    def __init__(self, states: list[Any], seed: int = 42):
        self.seed = seed
        self.rng = np.random.default_rng(seed + 4040)

        self.star: StarParameters = self._generate_star()
        self.bodies: dict[str, CelestialBody] = {}
        self.colonies: dict[str, OffWorldColony] = {}
        self.transit_graph = nx.DiGraph()

        # Pairwise matrices updated every tick
        self.distance_matrix_au: dict[tuple[str, str], float] = {}
        self.light_lag_matrix_min: dict[tuple[str, str], float] = {}
        self.homeworld_transfers: dict[str, TransferWindow] = {}
        self.active_propulsion_mode: str = "chemical_hohmann"

        # Procedural Asteroid Nodes & Active Mining Operations
        self.asteroid_nodes: list[dict[str, Any]] = []
        self.mining_operations: list[dict[str, Any]] = []
        self.annual_metals_mined_tons: float = 0.0
        self.annual_volatiles_mined_tons: float = 0.0
        self.cumulative_metals_mined_tons: float = 0.0
        self.cumulative_volatiles_mined_tons: float = 0.0
        self._mining_milestone_logged: bool = False
        self._deep_belt_milestone_logged: bool = False

        self._last_expansion_check_year: float = 0.0
        self._build_procedural_system()
        self._build_asteroid_field()
        self._update_orbital_kinematics(dt=0.0, tech_unlocked=set(), isru_discount_by_body={})

    # -------------------------------------------------------------------------
    # 1. Procedural Star & Multi-Body Hierarchy Generation
    # -------------------------------------------------------------------------

    def _generate_star(self) -> StarParameters:
        star_prefixes = ("Sol- Aurelia", "Helios-Vega", "Al-antara Prime", "Cygnus-Kora", "Surya-Noor")
        star_name = str(star_prefixes[self.seed % len(star_prefixes)])
        mass = float(np.clip(self.rng.normal(1.00, 0.06), 0.88, 1.14))
        lum = float(mass ** 3.5)
        if mass >= 1.07:
            spec = "F9V"
            temp = 6050.0 + 220.0 * (mass - 1.07)
        elif mass >= 0.94:
            spec = "G2V"
            temp = 5778.0 + 240.0 * (mass - 1.00)
        else:
            spec = "K0V"
            temp = 5280.0 + 300.0 * (mass - 0.88)

        hz_in = float(0.95 * math.sqrt(lum))
        hz_out = float(1.42 * math.sqrt(lum))
        frost = float(2.70 * math.sqrt(lum))
        return StarParameters(
            name=star_name,
            spectral_class=spec,
            mass_solar=mass,
            luminosity_solar=lum,
            effective_temp_k=temp,
            habitable_inner_au=hz_in,
            habitable_outer_au=hz_out,
            frost_line_au=frost,
        )

    def _kepler_period_yrs(self, a_au: float) -> float:
        return float(math.sqrt((max(1e-4, a_au) ** 3) / max(0.2, self.star.mass_solar)))

    def _build_procedural_system(self) -> None:
        s_scale = math.sqrt(self.star.luminosity_solar)

        # 1. Inner High-Flux Metallic/Geothermal World
        a_inner = float(0.41 * s_scale * self.rng.uniform(0.95, 1.06))
        self.bodies["vulcan_forge"] = CelestialBody(
            body_id="vulcan_forge",
            name="Pyra-Vulcan",
            body_class="terrestrial",
            semi_major_axis_au=a_inner,
            eccentricity=float(self.rng.uniform(0.04, 0.11)),
            phase_rad=float(self.rng.uniform(0.0, 2.0 * math.pi)),
            orbital_period_yrs=self._kepler_period_yrs(a_inner),
            gravity_g=0.54,
            escape_dv_kms=4.6,
            radiation_load=0.78,
            volatile_richness=0.08,
            metal_richness=0.92,
            geothermal_tidal_kw=0.74,
            colonizable=True,
        )

        # 2. Binary Planet System around Shared Center of Gravity (Barycenter at ~1.0 AU)
        a_home = float(1.00 * s_scale)
        home_phase = float(self.rng.uniform(0.0, 2.0 * math.pi))
        home_period = self._kepler_period_yrs(a_home)
        binary_period = 0.085  # ~31-day mutual binary orbit around Center of Gravity
        binary_phase = float(self.rng.uniform(0.0, 2.0 * math.pi))

        self.bodies["binary_barycenter"] = CelestialBody(
            body_id="binary_barycenter",
            name="Binary Center of Gravity",
            body_class="barycenter",
            semi_major_axis_au=a_home,
            eccentricity=0.017,
            phase_rad=home_phase,
            orbital_period_yrs=home_period,
            gravity_g=0.0,
            escape_dv_kms=0.0,
            radiation_load=0.06,
            volatile_richness=0.0,
            metal_richness=0.0,
            geothermal_tidal_kw=0.0,
            colonizable=False,
        )

        # 2a. Primary Homeworld: Qamar (orbiting binary barycenter at phase theta)
        self.bodies["homeworld"] = CelestialBody(
            body_id="homeworld",
            name="Qamar",
            body_class="terrestrial",
            semi_major_axis_au=0.0014,
            eccentricity=0.012,
            phase_rad=binary_phase,
            orbital_period_yrs=binary_period,
            gravity_g=1.00,
            escape_dv_kms=9.4,
            radiation_load=0.06,
            volatile_richness=0.85,
            metal_richness=0.62,
            geothermal_tidal_kw=0.45,
            colonizable=True,
            parent_id="binary_barycenter",
        )

        # 2b. Companion Binary Planet: Thurayya (Gold-Tinted Sister World at phase theta + PI)
        self.bodies["thurayya"] = CelestialBody(
            body_id="thurayya",
            name="Thurayya",
            body_class="terrestrial",
            semi_major_axis_au=0.0018,
            eccentricity=0.012,
            phase_rad=(binary_phase + math.pi) % (2.0 * math.pi),
            orbital_period_yrs=binary_period,
            gravity_g=0.88,
            escape_dv_kms=8.2,
            radiation_load=0.08,
            volatile_richness=0.62,
            metal_richness=0.96,
            geothermal_tidal_kw=0.58,
            colonizable=True,
            parent_id="binary_barycenter",
        )

        # 3. Low-Orbit Tether & Ring Hub (orbiting Homeworld; matches orgs_and_geniuses ID)
        self.bodies["low_orbit_ring"] = CelestialBody(
            body_id="low_orbit_ring",
            name="Aegis Low-Orbit Ring",
            body_class="orbital_hub",
            semi_major_axis_au=0.0003,
            eccentricity=0.001,
            phase_rad=0.0,
            orbital_period_yrs=0.002,
            gravity_g=0.12,
            escape_dv_kms=0.4,
            radiation_load=0.36,
            volatile_richness=0.05,
            metal_richness=0.20,
            geothermal_tidal_kw=0.0,
            colonizable=True,
            parent_id="homeworld",
        )

        # 4. Cislunar Natural Moon & Polar Volatile Depot (matches orgs_and_geniuses ID)
        self.bodies["cislunar_depot"] = CelestialBody(
            body_id="cislunar_depot",
            name="Selene-Qamar Depot",
            body_class="moon",
            semi_major_axis_au=0.0026,
            eccentricity=0.045,
            phase_rad=float(self.rng.uniform(0.0, 2.0 * math.pi)),
            orbital_period_yrs=0.0748,
            gravity_g=0.17,
            escape_dv_kms=2.4,
            radiation_load=0.48,
            volatile_richness=0.44,
            metal_richness=0.58,
            geothermal_tidal_kw=0.12,
            colonizable=True,
            parent_id="homeworld",
        )

        # 5. Sun-Binary L1 Solar Mirror & Beamed Power Hub
        self.bodies["L1_mirror_hub"] = CelestialBody(
            body_id="L1_mirror_hub",
            name="Sol-L1 Mirror Array",
            body_class="lagrange_hub",
            semi_major_axis_au=a_home * 0.99,
            eccentricity=0.017,
            phase_rad=home_phase,
            orbital_period_yrs=home_period,
            gravity_g=0.05,
            escape_dv_kms=0.25,
            radiation_load=0.62,
            volatile_richness=0.02,
            metal_richness=0.15,
            geothermal_tidal_kw=0.0,
            colonizable=True,
            parent_id="binary_barycenter",
            lagrange_offset_rad=0.0,
        )

        # 6. Sun-Binary L4 Trojan Shipyard & Customs Hub (+60 deg ahead)
        self.bodies["L4_shipyard"] = CelestialBody(
            body_id="L4_shipyard",
            name="Trojan-L4 Commonwealth Dock",
            body_class="lagrange_hub",
            semi_major_axis_au=a_home,
            eccentricity=0.017,
            phase_rad=home_phase + (math.pi / 3.0),
            orbital_period_yrs=home_period,
            gravity_g=0.18,
            escape_dv_kms=0.35,
            radiation_load=0.55,
            volatile_richness=0.32,
            metal_richness=0.52,
            geothermal_tidal_kw=0.0,
            colonizable=True,
            parent_id="binary_barycenter",
            lagrange_offset_rad=math.pi / 3.0,
        )

        # 7. Outer Habitable-Edge Arid Terrestrial World (Mars-Analog)
        a_ares = float(1.53 * s_scale * self.rng.uniform(0.96, 1.05))
        self.bodies["ares_basin"] = CelestialBody(
            body_id="ares_basin",
            name="Mirrikh-Ares",
            body_class="terrestrial",
            semi_major_axis_au=a_ares,
            eccentricity=float(self.rng.uniform(0.05, 0.095)),
            phase_rad=float(self.rng.uniform(0.0, 2.0 * math.pi)),
            orbital_period_yrs=self._kepler_period_yrs(a_ares),
            gravity_g=0.38,
            escape_dv_kms=5.0,
            radiation_load=0.44,
            volatile_richness=0.56,
            metal_richness=0.68,
            geothermal_tidal_kw=0.32,
            colonizable=True,
        )

        # 8. Main Asteroid Belt C/M-Type Dwarf Hub (matches orgs_and_geniuses ID)
        a_belt = float(2.77 * s_scale * self.rng.uniform(0.96, 1.04))
        self.bodies["belt_transfer_hub"] = CelestialBody(
            body_id="belt_transfer_hub",
            name="Ceres-Kawkab Belt Hub",
            body_class="asteroid_belt",
            semi_major_axis_au=a_belt,
            eccentricity=float(self.rng.uniform(0.06, 0.12)),
            phase_rad=float(self.rng.uniform(0.0, 2.0 * math.pi)),
            orbital_period_yrs=self._kepler_period_yrs(a_belt),
            gravity_g=0.03,
            escape_dv_kms=0.52,
            radiation_load=0.52,
            volatile_richness=0.78,
            metal_richness=0.95,
            geothermal_tidal_kw=0.10,
            colonizable=True,
        )

        # 9. Gas Giant Primary (non-surface anchor) + Major Subsurface-Ocean Moon
        a_jov = float(5.20 * s_scale * self.rng.uniform(0.95, 1.05))
        self.bodies["jovian_prime"] = CelestialBody(
            body_id="jovian_prime",
            name="Marduk-Jove",
            body_class="gas_giant",
            semi_major_axis_au=a_jov,
            eccentricity=0.048,
            phase_rad=float(self.rng.uniform(0.0, 2.0 * math.pi)),
            orbital_period_yrs=self._kepler_period_yrs(a_jov),
            gravity_g=2.36,
            escape_dv_kms=59.5,
            radiation_load=0.96,
            volatile_richness=0.95,
            metal_richness=0.10,
            geothermal_tidal_kw=0.80,
            colonizable=False,
        )
        self.bodies["jovian_titan"] = CelestialBody(
            body_id="jovian_titan",
            name="al-Tannin Europa-Titan",
            body_class="moon",
            semi_major_axis_au=0.0082,
            eccentricity=0.028,
            phase_rad=float(self.rng.uniform(0.0, 2.0 * math.pi)),
            orbital_period_yrs=0.044,
            gravity_g=0.14,
            escape_dv_kms=2.6,
            radiation_load=0.68,
            volatile_richness=0.96,
            metal_richness=0.38,
            geothermal_tidal_kw=0.88,
            colonizable=True,
            parent_id="jovian_prime",
        )

        # 10. Outer Ice-Giant Cryo/He-3 Moon System
        a_outer = float(9.55 * s_scale * self.rng.uniform(0.95, 1.05))
        self.bodies["kronos_ice_giant"] = CelestialBody(
            body_id="kronos_ice_giant",
            name="Zuhal-Kronos",
            body_class="ice_giant",
            semi_major_axis_au=a_outer,
            eccentricity=0.054,
            phase_rad=float(self.rng.uniform(0.0, 2.0 * math.pi)),
            orbital_period_yrs=self._kepler_period_yrs(a_outer),
            gravity_g=1.06,
            escape_dv_kms=35.5,
            radiation_load=0.58,
            volatile_richness=0.98,
            metal_richness=0.08,
            geothermal_tidal_kw=0.50,
            colonizable=False,
        )
        self.bodies["helios_ice_moon"] = CelestialBody(
            body_id="helios_ice_moon",
            name="Enceladus-Qaf Outpost",
            body_class="moon",
            semi_major_axis_au=0.0065,
            eccentricity=0.015,
            phase_rad=float(self.rng.uniform(0.0, 2.0 * math.pi)),
            orbital_period_yrs=0.032,
            gravity_g=0.11,
            escape_dv_kms=1.9,
            radiation_load=0.42,
            volatile_richness=0.99,
            metal_richness=0.34,
            geothermal_tidal_kw=0.82,
            colonizable=True,
            parent_id="kronos_ice_giant",
        )

    def _build_asteroid_field(self) -> None:
        """Generates 24 deterministic NEO and Main-Belt resource asteroids for active mining."""
        s_scale = math.sqrt(self.star.luminosity_solar)
        self.asteroid_nodes = []
        for idx, aname in enumerate(ASTEROID_NAMES):
            is_neo = (idx % 4 == 0)
            if is_neo:
                a_au = float(self.rng.uniform(1.09, 1.44) * s_scale)
                ecc = float(self.rng.uniform(0.06, 0.19))
            else:
                a_au = float(self.rng.uniform(2.18, 3.28) * s_scale)
                ecc = float(self.rng.uniform(0.04, 0.16))

            if idx % 3 == 0:
                spec = "M-type"   # Nickel-iron, gold, platinum-group metals
                metal_grade = float(self.rng.uniform(0.76, 0.98))
                vol_grade = float(self.rng.uniform(0.08, 0.25))
            elif idx % 3 == 1:
                spec = "C-type"   # Carbonaceous water-ice, ammonia, volatiles
                metal_grade = float(self.rng.uniform(0.28, 0.55))
                vol_grade = float(self.rng.uniform(0.72, 0.97))
            else:
                spec = "S-type"   # Silicate-magnesium-iron mixed body
                metal_grade = float(self.rng.uniform(0.52, 0.78))
                vol_grade = float(self.rng.uniform(0.32, 0.62))

            phase = float((idx * 2.39996 + self.rng.uniform(-0.18, 0.18)) % (2.0 * math.pi))
            period = self._kepler_period_yrs(a_au)
            reserve = float(self.rng.uniform(4.5e6, 4.8e7))
            r = (a_au * (1.0 - ecc ** 2)) / max(0.2, 1.0 + ecc * math.cos(phase))
            self.asteroid_nodes.append({
                "asteroid_id": f"AST-{idx + 1:02d}",
                "name": aname.strip(),
                "zone": "NEO" if is_neo else "Main Belt",
                "spectral_type": spec,
                "a_au": round(a_au, 4),
                "eccentricity": round(ecc, 3),
                "phase_rad": round(phase, 4),
                "orbital_period_yrs": round(period, 3),
                "x_au": round(r * math.cos(phase), 4),
                "y_au": round(r * math.sin(phase), 4),
                "metal_grade": round(metal_grade, 3),
                "volatile_grade": round(vol_grade, 3),
                "initial_reserve_tons": round(reserve, 0),
                "remaining_reserve_tons": round(reserve, 0),
                "active_miners": 0,
            })

    def _sync_colony_settlements(self, col: OffWorldColony) -> None:
        """Deterministically populates and grows surface colony settlements as population expands."""
        templates = COLONY_SETTLEMENT_TEMPLATES.get(
            col.body_id,
            [
                (f"{col.name} Alpha Dome", "dome_capital"),
                (f"{col.name} Landing Pad", "spaceport"),
                (f"{col.name} Extraction Rig", "isru_mine"),
                (f"{col.name} Power Array", "solar_array"),
            ],
        )
        thresholds = [0.0, 400.0, 2_600.0, 8_500.0, 24_000.0, 65_000.0]
        target_count = sum(1 for th in thresholds[:len(templates)] if col.population >= th)
        target_count = max(2, min(len(templates), target_count))

        # Deterministic golden-angle surface placement seeded per body
        b_hash = sum((i + 1) * ord(ch) for i, ch in enumerate(col.body_id)) + self.seed * 17
        existing_by_idx = {i: s for i, s in enumerate(col.settlements)}
        weights = [1.0 / (1.0 + 0.42 * i) for i in range(target_count)]
        w_sum = sum(weights) or 1.0

        updated: list[dict[str, Any]] = []
        for i in range(target_count):
            sname, srole = templates[i]
            if i in existing_by_idx:
                lon = existing_by_idx[i]["lon"]
                lat = existing_by_idx[i]["lat"]
            else:
                lon = float(((b_hash * 0.137 + i * 0.2817) % 0.84) + 0.08)
                lat_norm = ((b_hash * 0.073 + i * 0.369) % 1.0) * 2.0 - 1.0
                lat = float(lat_norm * 0.88)  # keep inside temperate/mid latitudes [-50 deg, +50 deg]

            share = weights[i] / w_sum
            spop = max(40, int(round(col.population * share)))
            sdev = float(np.clip(col.infrastructure_level * (1.08 - 0.08 * i), 0.12, 1.0))
            b_count = int(np.clip(round(5 + math.log10(max(50.0, spop)) * 5.5 + sdev * 10.0), 6, 42))
            updated.append({
                "id": f"{col.body_id}-S{i + 1}",
                "name": sname.strip(),
                "body_id": col.body_id,
                "sponsor_polity_id": col.sponsor_polity_id,
                "role": srole,
                "lon": round(lon, 4),
                "lat": round(lat, 4),
                "population": spop,
                "development": round(sdev, 3),
                "buildings_count": b_count,
                "flooded": False,
                "abandoned": False,
            })
        col.settlements = updated

    # -------------------------------------------------------------------------
    # 2. Orbital Kinematics, Light-Lag Matrix, & Transfer Windows
    # -------------------------------------------------------------------------

    def _determine_propulsion_mode(self, tech_unlocked: set[str]) -> str:
        if "fusion_torch_drive" in tech_unlocked or "fusion" in tech_unlocked or "dyson" in tech_unlocked:
            return "fusion_brachistochrone"
        if "nuclear_thermal_drive" in tech_unlocked or (("nuclear" in tech_unlocked or "fission" in tech_unlocked) and "rocketry" in tech_unlocked):
            return "nuclear_thermal"
        return "chemical_hohmann"

    def _update_orbital_kinematics(
        self,
        dt: float,
        tech_unlocked: set[str],
        isru_discount_by_body: dict[str, float],
    ) -> None:
        self.active_propulsion_mode = self._determine_propulsion_mode(tech_unlocked)
        has_tether = "space_elev" in tech_unlocked or "orbital_mass_driver" in tech_unlocked

        # Step primary heliocentric bodies first
        for b in self.bodies.values():
            if b.parent_id is not None:
                continue
            omega = (2.0 * math.pi) / max(1e-4, b.orbital_period_yrs)
            b.phase_rad = float((b.phase_rad + omega * dt) % (2.0 * math.pi))
            # First-order eccentric radius r(theta) = a(1 - e^2) / (1 + e cos(theta))
            r = (b.semi_major_axis_au * (1.0 - b.eccentricity ** 2)) / max(
                0.2, 1.0 + b.eccentricity * math.cos(b.phase_rad)
            )
            b.heliocentric_r_au = float(r)
            b.x_au = float(r * math.cos(b.phase_rad))
            b.y_au = float(r * math.sin(b.phase_rad))
            b.solar_flux_rel = self.star.solar_flux_at(r)

        # Step moons, binary companions, orbital rings, and Lagrange stations (2 passes for nested parents)
        for _pass in range(2):
            for b in self.bodies.values():
                if b.parent_id is None:
                    continue
                is_grandchild = self.bodies[b.parent_id].parent_id is not None
                if (_pass == 0 and is_grandchild) or (_pass == 1 and not is_grandchild):
                    continue
                parent = self.bodies[b.parent_id]
                if b.lagrange_offset_rad is not None:
                    if abs(b.lagrange_offset_rad) < 1e-6:
                        b.phase_rad = parent.phase_rad
                        r = parent.heliocentric_r_au * 0.99
                        b.x_au = float(r * math.cos(b.phase_rad))
                        b.y_au = float(r * math.sin(b.phase_rad))
                        b.heliocentric_r_au = float(r)
                    else:
                        b.phase_rad = float((parent.phase_rad + b.lagrange_offset_rad) % (2.0 * math.pi))
                        r = parent.heliocentric_r_au
                        b.x_au = float(r * math.cos(b.phase_rad))
                        b.y_au = float(r * math.sin(b.phase_rad))
                        b.heliocentric_r_au = float(r)
                else:
                    omega = (2.0 * math.pi) / max(1e-4, b.orbital_period_yrs)
                    b.phase_rad = float((b.phase_rad + omega * dt) % (2.0 * math.pi))
                    b.x_au = float(parent.x_au + b.semi_major_axis_au * math.cos(b.phase_rad))
                    b.y_au = float(parent.y_au + b.semi_major_axis_au * math.sin(b.phase_rad))
                    b.heliocentric_r_au = float(math.hypot(b.x_au, b.y_au))
                b.solar_flux_rel = self.star.solar_flux_at(b.heliocentric_r_au)

        # Update pairwise distance & two-way communication light-lag tau_ij
        body_ids = list(self.bodies.keys())
        self.distance_matrix_au.clear()
        self.light_lag_matrix_min.clear()
        self.transit_graph.clear()

        for bid in body_ids:
            self.transit_graph.add_node(bid, name=self.bodies[bid].name)

        for i, id_a in enumerate(body_ids):
            ba = self.bodies[id_a]
            self.distance_matrix_au[(id_a, id_a)] = 0.0
            self.light_lag_matrix_min[(id_a, id_a)] = 0.0
            for id_b in body_ids[i + 1:]:
                bb = self.bodies[id_b]
                dist = float(math.hypot(ba.x_au - bb.x_au, ba.y_au - bb.y_au))
                # Relay switching floor: low-orbit ~0.03 min, cislunar ~0.06 min
                tau = float(max(0.02, 2.0 * dist * LIGHT_MIN_PER_AU))
                self.distance_matrix_au[(id_a, id_b)] = dist
                self.distance_matrix_au[(id_b, id_a)] = dist
                self.light_lag_matrix_min[(id_a, id_b)] = tau
                self.light_lag_matrix_min[(id_b, id_a)] = tau

        for b in self.bodies.values():
            b.two_way_light_lag_home_min = self.light_lag_matrix_min.get(("homeworld", b.body_id), 0.0)

        # Propagate procedural asteroid belt & NEO resource nodes
        for ast in self.asteroid_nodes:
            omega = (2.0 * math.pi) / max(1e-3, float(ast["orbital_period_yrs"]))
            phase = float((float(ast["phase_rad"]) + omega * dt) % (2.0 * math.pi))
            ecc = float(ast["eccentricity"])
            a_au = float(ast["a_au"])
            r = (a_au * (1.0 - ecc ** 2)) / max(0.2, 1.0 + ecc * math.cos(phase))
            ast["phase_rad"] = round(phase, 4)
            ast["x_au"] = round(r * math.cos(phase), 4)
            ast["y_au"] = round(r * math.sin(phase), 4)

        # Compute transfer windows from Homeworld to all colonizable off-world bodies
        self.homeworld_transfers.clear()
        for bid, dest in self.bodies.items():
            if bid == "homeworld" or not dest.colonizable:
                continue
            tw = self.compute_transfer_window(
                "homeworld",
                bid,
                has_tether=has_tether,
                isru_discount=isru_discount_by_body.get(bid, 0.0),
            )
            self.homeworld_transfers[bid] = tw
            self.transit_graph.add_edge(
                "homeworld",
                bid,
                dv_kms=tw.effective_dv_kms,
                transit_years=tw.transit_years,
                tau_min=tw.two_way_light_lag_min,
            )
            self.transit_graph.add_edge(
                bid,
                "homeworld",
                dv_kms=max(0.4, tw.effective_dv_kms - 4.0),
                transit_years=tw.transit_years,
                tau_min=tw.two_way_light_lag_min,
            )

    def compute_transfer_window(
        self,
        origin_id: str,
        dest_id: str,
        has_tether: bool = False,
        isru_discount: float = 0.0,
    ) -> TransferWindow:
        orig = self.bodies[origin_id]
        dest = self.bodies[dest_id]
        dist_au = self.distance_matrix_au.get((origin_id, dest_id), 0.01)
        tau_min = self.light_lag_matrix_min.get((origin_id, dest_id), 0.05)

        # Cislunar / Low-orbit / L1 local transfers around the same parent world
        same_hill_sphere = (
            dest.parent_id == origin_id
            or orig.parent_id == dest_id
            or (orig.parent_id is not None and orig.parent_id == dest.parent_id)
        ) and (dest.lagrange_offset_rad is None or abs(dest.lagrange_offset_rad) < 0.2)

        v_earth = EARTH_ORBITAL_VEL_KMS * math.sqrt(self.star.mass_solar)

        if same_hill_sphere:
            if dest.body_id == "low_orbit_ring":
                hohmann_dv = 9.2
                base_transit_yrs = 0.0015  # ~13 hours
            elif dest.body_id == "cislunar_depot":
                hohmann_dv = 12.4
                base_transit_yrs = 0.0095  # ~3.5 days
            else:
                hohmann_dv = 12.8
                base_transit_yrs = 0.045   # ~16 days to L1
            alignment = 0.96
        else:
            r1 = max(0.15, orig.heliocentric_r_au)
            r2 = max(0.15, dest.heliocentric_r_au)
            a_trans = 0.5 * (r1 + r2)
            v1 = v_earth / math.sqrt(r1)
            v2 = v_earth / math.sqrt(r2)
            dv1 = abs(v1 * (math.sqrt(2.0 * r2 / (r1 + r2)) - 1.0))
            dv2 = abs(v2 * (1.0 - math.sqrt(2.0 * r1 / (r1 + r2))))
            well_penalty = 0.65 * orig.escape_dv_kms + 0.45 * dest.escape_dv_kms
            hohmann_dv = float(dv1 + dv2 + well_penalty)
            base_transit_yrs = float(0.5 * math.sqrt((a_trans ** 3) / self.star.mass_solar))

            # Ideal Hohmann phase angle vs. current angular separation
            ideal_phase = (math.pi * (1.0 - ((r1 + r2) / (2.0 * r2)) ** 1.5)) % (2.0 * math.pi)
            actual_phase = (dest.phase_rad - orig.phase_rad) % (2.0 * math.pi)
            phase_err = abs(((actual_phase - ideal_phase + math.pi) % (2.0 * math.pi)) - math.pi)
            alignment = float(0.5 * (1.0 + math.cos(phase_err)))

        # Apply tether/elevator & ISRU propellant depot discounts
        tether_cut = 4.8 if (has_tether and orig.body_id == "homeworld") else 0.0
        isru_cut = float(np.clip(isru_discount, 0.0, 0.45)) * hohmann_dv

        if self.active_propulsion_mode == "fusion_brachistochrone":
            # Continuous 0.03g (~0.294 m/s^2) fusion torch flip-and-burn brachistochrone
            accel_ms2 = 0.294
            dist_m = max(1e7, dist_au * AU_KM * 1000.0)
            transit_sec = 2.0 * math.sqrt(dist_m / accel_ms2)
            transit_yrs = float(max(0.001, transit_sec / SECONDS_PER_YEAR))
            eff_dv = float(max(1.2, (hohmann_dv - tether_cut - isru_cut) * 0.48))
            eff_align = float(max(alignment, 0.85))  # Torch drives launch outside strict Hohmann windows
        elif self.active_propulsion_mode == "nuclear_thermal":
            phase_penalty = 1.0 + 0.30 * (1.0 - alignment)
            transit_yrs = float(max(0.0012, base_transit_yrs * 0.58))
            eff_dv = float(max(1.6, (hohmann_dv - tether_cut - isru_cut) * 0.72 * phase_penalty))
            eff_align = alignment
        else:
            phase_penalty = 1.0 + 0.65 * (1.0 - alignment)
            transit_yrs = float(base_transit_yrs)
            eff_dv = float(max(2.2, (hohmann_dv - tether_cut - isru_cut) * phase_penalty))
            eff_align = alignment

        return TransferWindow(
            origin_id=origin_id,
            dest_id=dest_id,
            distance_au=dist_au,
            two_way_light_lag_min=tau_min,
            propulsion_mode=self.active_propulsion_mode,
            hohmann_dv_kms=hohmann_dv,
            effective_dv_kms=eff_dv,
            transit_years=transit_yrs,
            window_alignment=eff_align,
            is_window_open=bool(eff_align >= 0.72),
        )

    # -------------------------------------------------------------------------
    # 3. Colony Founding, Sovereignty Decay, & Batch 1 Light-Lag Couplings
    # -------------------------------------------------------------------------

    def get_light_lag_to_home(self, body_id: str) -> float:
        return float(self.light_lag_matrix_min.get(("homeworld", body_id), 0.0))

    def compute_state_light_lag_pressures(self, states: list[Any]) -> dict[int, float]:
        """
        Computes effective governance light-lag (in minutes) experienced by each
        homeworld polity due to its off-world colonial & orbital exposure.
        Directly feeds `IdeologyDynamicsEngine.step(..., light_lag_by_state=...)`.
        """
        lag_by_state: dict[int, float] = {s.id: 0.0 for s in states}
        if not self.colonies:
            return lag_by_state

        colonies_by_polity: dict[int, list[OffWorldColony]] = {s.id: [] for s in states}
        for col in self.colonies.values():
            if col.sponsor_polity_id in colonies_by_polity:
                colonies_by_polity[col.sponsor_polity_id].append(col)

        for s in states:
            sponsored = colonies_by_polity.get(s.id, [])
            if not sponsored:
                continue
            # Population- and infrastructure-weighted off-world latency exposure
            weights = [max(250.0, c.population) * (0.5 + c.infrastructure_level) for c in sponsored]
            taus = [self.get_light_lag_to_home(c.body_id) for c in sponsored]
            weighted_tau = float(np.average(taus, weights=weights))
            # Scale by off-world strategic dependency
            lag_by_state[s.id] = round(weighted_tau, 3)

        return lag_by_state

    def sync_organization_light_lags(self, orgs_engine: Any) -> None:
        """
        Updates every multi-scale Organization's off-world branch light-lag (tau)
        from live Keplerian inter-body positions, driving authentic orbital/outer-system
        doctrinal drift and organizational schisms in `orgs_and_geniuses.py`.
        """
        if orgs_engine is None:
            return
        for org in orgs_engine.organizations.values():
            hq_body = org.hq_body_id if org.hq_body_id in self.bodies else "homeworld"
            for b_key in list(org.branch_light_lag_min.keys()):
                if b_key.startswith("body:"):
                    target_body = b_key.split(":", 1)[1]
                    if target_body in self.bodies:
                        tau = self.light_lag_matrix_min.get((hq_body, target_body), 1.5)
                        org.branch_light_lag_min[b_key] = float(tau)
                        # Link org to active colony if present
                        if target_body in self.colonies:
                            self.colonies[target_body].controlling_orgs.add(org.org_id)

            # Allow interplanetary organizations to open branches on newly founded colonies
            if org.scale == "interplanetary" and self.colonies:
                for body_id, col in self.colonies.items():
                    b_key = f"body:{body_id}"
                    if b_key not in org.branch_vectors and len(org.presence_bodies) < 6:
                        if self.rng.random() < 0.08:
                            org.presence_bodies.add(body_id)
                            org.branch_vectors[b_key] = org.vec.copy()
                            org.branch_light_lag_min[b_key] = self.light_lag_matrix_min.get(
                                (hq_body, body_id), 5.0
                            )
                            col.controlling_orgs.add(org.org_id)

    def found_colony(
        self,
        body_id: str,
        sponsor_state: Any,
        year: float,
        initial_pop: float = 1_800.0,
        ideology_engine: Any | None = None,
        orgs_engine: Any | None = None,
        kg: Any | None = None,
    ) -> dict[str, Any] | None:
        """Establishes a permanent off-world outpost on `body_id`."""
        if body_id == "homeworld" or body_id in self.colonies or body_id not in self.bodies:
            return None
        body = self.bodies[body_id]
        if not body.colonizable:
            return None

        dom_trad = "science_cosmos"
        if ideology_engine and sponsor_state.id in ideology_engine.polity_factions:
            flist = ideology_engine.polity_factions[sponsor_state.id]
            if flist:
                dom_trad = max(flist, key=lambda f: f.seats).tradition_key

        colony = OffWorldColony(
            body_id=body_id,
            name=f"{body.name} Settlement",
            sponsor_polity_id=sponsor_state.id,
            founded_year=year,
            population=initial_pop,
            infrastructure_level=0.22,
            autonomy_stage="outpost",
            sovereignty_decay=float(1.0 - math.exp(-0.022 * body.two_way_light_lag_home_min)),
            local_instability=float(min(0.45, 0.06 + 0.25 * sponsor_state.instability)),
            dominant_tradition=dom_trad,
        )

        if orgs_engine is not None:
            for org in orgs_engine.organizations.values():
                if sponsor_state.id in org.presence_states and org.scale in ("planetary", "orbital", "interplanetary"):
                    colony.controlling_orgs.add(org.org_id)
                    org.presence_bodies.add(body_id)
                    b_key = f"body:{body_id}"
                    if b_key not in org.branch_vectors:
                        org.branch_vectors[b_key] = org.vec.copy()
                        org.branch_light_lag_min[b_key] = body.two_way_light_lag_home_min

        self._sync_colony_settlements(colony)
        self.colonies[body_id] = colony

        if kg is not None:
            try:
                from engine.knowledge_graph import SIM
            except ImportError:
                from planet_sim.engine.knowledge_graph import SIM
            safe_b = re.sub(r"[^A-Za-z0-9_]", "_", body_id)
            b_uri = SIM[f"Body_{safe_b}"]
            kg.graph.add((b_uri, RDF.type, SIM.CelestialColony))
            kg.graph.add((b_uri, RDFS.label, Literal(colony.name)))
            kg.graph.add((b_uri, SIM.sponsoredBy, SIM[f"State_{sponsor_state.id}"]))

        return {
            "type": "offworld_colony",
            "severity": "major",
            "state_id": sponsor_state.id,
            "state_name": sponsor_state.name,
            "body_id": body_id,
            "causes": ["technological_research", "light_lag_isolation"],
            "msg": (
                f"Off-World Colonization (Yr {year:.0f}): {sponsor_state.name} commissioned "
                f"{colony.name} ({body.semi_major_axis_au if body.parent_id is None else self.bodies[body.parent_id].semi_major_axis_au:.2f} AU, "
                f"{body.gravity_g:.2f}g, 2-way light-lag tau={body.two_way_light_lag_home_min:.2f} min)."
            ),
        }

    def step(
        self,
        dt: float,
        year: float,
        states: list[Any],
        tech_engine: Any,
        geopolitics: Any | None = None,
        ideology_engine: Any | None = None,
        orgs_engine: Any | None = None,
        isru_discount_by_body: dict[str, float] | None = None,
        kg: Any | None = None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if dt <= 0:
            return events

        # 1. Propagate Keplerian orbits, light-lag matrix, and transfer windows
        self._update_orbital_kinematics(
            dt=dt,
            tech_unlocked=tech_engine.unlocked,
            isru_discount_by_body=isru_discount_by_body or {},
        )

        # 2. Check autonomous off-world colony founding as propulsion & tech unlock
        canon_lvl = float(getattr(tech_engine, "canonical_tech_level", tech_engine.total_tech_level))
        space_capable = (
            "rocketry" in tech_engine.unlocked
            or "space_elev" in tech_engine.unlocked
            or canon_lvl >= 0.85
        )
        deep_space_capable = (
            "space_elev" in tech_engine.unlocked
            or "nuclear_thermal_drive" in tech_engine.unlocked
            or "robotic_isru" in tech_engine.unlocked
            or "fusion" in tech_engine.unlocked
            or canon_lvl >= 1.35
        )
        outer_system_capable = (
            "fusion" in tech_engine.unlocked
            or "fusion_torch_drive" in tech_engine.unlocked
            or canon_lvl >= 1.85
        )

        if space_capable and (year - self._last_expansion_check_year) >= 3.5 and states:
            self._last_expansion_check_year = year
            # Ordered candidate bodies by reachability tier (Thurayya binary sister world first)
            tier_candidates: list[str] = ["thurayya", "low_orbit_ring", "cislunar_depot", "L1_mirror_hub"]
            if deep_space_capable:
                tier_candidates.extend(["L4_shipyard", "ares_basin", "belt_transfer_hub", "vulcan_forge"])
            if outer_system_capable:
                tier_candidates.extend(["jovian_titan", "helios_ice_moon"])

            available = [
                bid for bid in tier_candidates
                if bid not in self.colonies
                and bid in self.homeworld_transfers
                and (self.homeworld_transfers[bid].is_window_open or self.rng.random() < 0.35)
            ]
            if available:
                # Most developed stable polity sponsors the next launch mission
                sponsor = max(
                    states,
                    key=lambda s: float(s.development) * (1.2 - 0.5 * min(1.0, float(s.instability))),
                )
                if float(sponsor.development) >= 0.16 or len(self.colonies) == 0:
                    target_bid = available[0]
                    init_pop = 2_400.0 if target_bid in ("low_orbit_ring", "cislunar_depot", "ares_basin") else 1_200.0
                    ev = self.found_colony(
                        target_bid,
                        sponsor,
                        year=year,
                        initial_pop=init_pop,
                        ideology_engine=ideology_engine,
                        orgs_engine=orgs_engine,
                        kg=kg,
                    )
                    if ev:
                        events.append(ev)

        # 3. Update active colonies' sovereignty decay & infrastructure maturation
        for bid, col in self.colonies.items():
            tau = self.get_light_lag_to_home(bid)
            # Sovereignty decay: 1 - exp(-lambda * tau) + demographic maturity term
            pop_maturity = min(0.35, math.log10(max(100.0, col.population) / 100.0) * 0.10)
            target_decay = float(np.clip((1.0 - math.exp(-0.025 * tau)) + pop_maturity, 0.02, 0.98))
            col.sovereignty_decay = float(col.sovereignty_decay + (target_decay - col.sovereignty_decay) * min(1.0, 0.18 * dt))
            col.infrastructure_level = float(
                np.clip(col.infrastructure_level + 0.018 * (1.0 - 0.5 * col.local_instability) * dt, 0.05, 1.0)
            )

            # Autonomy stage progression driven by population & light-lag sovereignty decay
            if col.autonomy_stage == "outpost" and col.population >= 8_000:
                col.autonomy_stage = "dependent_territory"
            elif col.autonomy_stage == "dependent_territory" and (col.population >= 35_000 or col.sovereignty_decay >= 0.52):
                col.autonomy_stage = "autonomous_commonwealth"
            self._sync_colony_settlements(col)

        # 3B. Update Autonomous & Crewed Asteroid Mining Operations
        mining_events = self._step_asteroid_mining(dt, year, states, tech_engine)
        events.extend(mining_events)

        # 4. Sync live Keplerian inter-body light-lags into Organizations
        self.sync_organization_light_lags(orgs_engine)

        return events

    def _step_asteroid_mining(
        self,
        dt: float,
        year: float,
        states: list[Any],
        tech_engine: Any,
    ) -> list[dict[str, Any]]:
        """Simulates active asteroid mining fleets extracting metals & volatiles back to civilization."""
        events: list[dict[str, Any]] = []
        for ast in self.asteroid_nodes:
            ast["active_miners"] = 0

        space_mining_unlocked = (
            "rocketry" in tech_engine.unlocked
            or "robotic_isru" in tech_engine.unlocked
            or "space_elev" in tech_engine.unlocked
            or len(self.colonies) > 0
        )
        if not space_mining_unlocked:
            self.mining_operations = []
            self.annual_metals_mined_tons = 0.0
            self.annual_volatiles_mined_tons = 0.0
            return events

        has_isru = "robotic_isru" in tech_engine.unlocked or tech_engine.total_tech_level >= 1.25
        has_mass_driver = "orbital_mass_driver" in tech_engine.unlocked or "space_elev" in tech_engine.unlocked
        has_torch = self.active_propulsion_mode == "fusion_brachistochrone"
        has_ntr = self.active_propulsion_mode in ("nuclear_thermal", "fusion_brachistochrone")

        # Determine active staging hubs
        staging_hubs = ["homeworld"]
        for hub_id in ("thurayya", "cislunar_depot", "L4_shipyard", "ares_basin", "belt_transfer_hub"):
            if hub_id in self.colonies:
                staging_hubs.append(hub_id)

        fleet_cap = 2 + len(self.colonies)
        if has_isru:
            fleet_cap += 3
        if has_mass_driver:
            fleet_cap += 2
        if has_torch:
            fleet_cap += 3
        fleet_cap = min(12, fleet_cap)

        # Candidate asteroids: NEOs first, Main Belt unlocked with NTR/ISRU/colonies
        belt_accessible = has_isru or has_ntr or ("belt_transfer_hub" in self.colonies) or ("ares_basin" in self.colonies)
        candidates = [
            ast for ast in self.asteroid_nodes
            if ast["remaining_reserve_tons"] > 5.0e4 and (ast["zone"] == "NEO" or belt_accessible)
        ]
        if not candidates:
            self.mining_operations = []
            self.annual_metals_mined_tons = 0.0
            self.annual_volatiles_mined_tons = 0.0
            return events

        # Rank asteroids by combined ore value & proximity to nearest staging hub
        scored_targets: list[tuple[float, dict[str, Any], str]] = []
        for ast in candidates:
            ax, ay = float(ast["x_au"]), float(ast["y_au"])
            best_hub = "homeworld"
            best_dist = 999.0
            for hid in staging_hubs:
                hb = self.bodies[hid]
                d = math.hypot(ax - hb.x_au, ay - hb.y_au)
                if d < best_dist:
                    best_dist = d
                    best_hub = hid
            richness = 0.62 * float(ast["metal_grade"]) + 0.38 * float(ast["volatile_grade"])
            score = richness / (0.35 + 0.45 * best_dist)
            scored_targets.append((score, ast, best_hub))

        scored_targets.sort(key=lambda t: t[0], reverse=True)
        selected = scored_targets[:fleet_cap]

        tech_yield_mult = (
            (1.0 + 0.85 * tech_engine.total_tech_level)
            * (2.1 if has_isru else 1.0)
            * (1.65 if has_mass_driver else 1.0)
            * (1.85 if has_torch else (1.30 if has_ntr else 1.0))
        )
        sponsor_name = states[0].name if states else "Commonwealth"
        if states:
            top_state = max(states, key=lambda s: float(s.development))
            sponsor_name = top_state.name

        ops: list[dict[str, Any]] = []
        total_metals_yr = 0.0
        total_vols_yr = 0.0

        for idx, (_sc, ast, hub_id) in enumerate(selected):
            hb = self.bodies[hub_id]
            dist_au = max(0.02, math.hypot(float(ast["x_au"]) - hb.x_au, float(ast["y_au"]) - hb.y_au))
            miners_count = 1 + int(has_isru) + int(has_mass_driver) + (1 if hub_id in ("belt_transfer_hub", "thurayya") else 0)
            base_tons_yr = 28_000.0 * miners_count * tech_yield_mult / (0.6 + 0.35 * dist_au)
            extracted_dt = min(float(ast["remaining_reserve_tons"]), base_tons_yr * dt)
            ast["remaining_reserve_tons"] = round(max(0.0, float(ast["remaining_reserve_tons"]) - extracted_dt), 0)
            ast["active_miners"] = miners_count

            eff_tons_yr = extracted_dt / max(1e-4, dt)
            m_share = float(ast["metal_grade"]) / max(0.2, float(ast["metal_grade"]) + float(ast["volatile_grade"]))
            metals_yr = eff_tons_yr * m_share
            vols_yr = eff_tons_yr * (1.0 - m_share)
            total_metals_yr += metals_yr
            total_vols_yr += vols_yr

            ops.append({
                "op_id": f"MINE-{idx + 1:02d}",
                "origin_body_id": hub_id,
                "origin_name": hb.name,
                "asteroid_id": ast["asteroid_id"],
                "asteroid_name": ast["name"],
                "spectral_type": ast["spectral_type"],
                "zone": ast["zone"],
                "asteroid_x_au": ast["x_au"],
                "asteroid_y_au": ast["y_au"],
                "origin_x_au": round(hb.x_au, 4),
                "origin_y_au": round(hb.y_au, 4),
                "distance_au": round(dist_au, 3),
                "miners_count": miners_count,
                "metals_tons_yr": round(metals_yr, 1),
                "volatiles_tons_yr": round(vols_yr, 1),
                "sponsor": sponsor_name,
            })

        # Add planetary auric/siderophile exports from colonized Thurayya & Pyra-Vulcan
        if "thurayya" in self.colonies:
            alm = self.colonies["thurayya"]
            total_metals_yr += 45_000.0 * (0.4 + alm.infrastructure_level) * (1.0 + math.log10(max(100.0, alm.population) / 100.0))
        if "vulcan_forge" in self.colonies:
            vul = self.colonies["vulcan_forge"]
            total_metals_yr += 65_000.0 * (0.4 + vul.infrastructure_level)

        self.mining_operations = ops
        self.annual_metals_mined_tons = float(total_metals_yr)
        self.annual_volatiles_mined_tons = float(total_vols_yr)
        self.cumulative_metals_mined_tons += float(total_metals_yr * dt)
        self.cumulative_volatiles_mined_tons += float(total_vols_yr * dt)

        if ops and not self._mining_milestone_logged:
            self._mining_milestone_logged = True
            first = ops[0]
            events.append({
                "type": "asteroid_mining",
                "severity": "major",
                "state_name": sponsor_name,
                "causes": ["technological_research", "resource_scarcity"],
                "msg": (
                    f"Asteroid Mining Commenced (Yr {year:.0f}): {sponsor_name} deployed extraction drones to "
                    f"{first['asteroid_name']} ({first['spectral_type']}), shipping {total_metals_yr:,.0f} t/yr "
                    f"of space metals & volatiles to relieve planetary resource limits."
                ),
            })
        elif belt_accessible and any(o["zone"] == "Main Belt" for o in ops) and not self._deep_belt_milestone_logged:
            self._deep_belt_milestone_logged = True
            belt_op = next(o for o in ops if o["zone"] == "Main Belt")
            events.append({
                "type": "asteroid_mining",
                "severity": "major",
                "state_name": sponsor_name,
                "causes": ["technological_research", "isru_expansion"],
                "msg": (
                    f"Main-Belt Megaton Extraction (Yr {year:.0f}): Autonomous ISRU barges reached {belt_op['asteroid_name']} "
                    f"in the Main Asteroid Belt ({total_metals_yr:,.0f} t/yr metals, {total_vols_yr:,.0f} t/yr volatiles)."
                ),
            })

        return events

    def step_binary_orbit(self, dt: float) -> None:
        """Advances standard Keplerian orbital phase for the Qamar-Thurayya binary pair."""
        home = self.bodies.get("homeworld")
        comp = self.bodies.get("thurayya")
        bary = self.bodies.get("binary_barycenter")
        if home is None or comp is None or dt <= 0:
            return
        omega = (2.0 * math.pi) / max(1e-4, home.orbital_period_yrs)
        home.phase_rad = float((home.phase_rad + omega * dt) % (2.0 * math.pi))
        comp.phase_rad = float((home.phase_rad + math.pi) % (2.0 * math.pi))
        if bary is not None:
            home.x_au = float(bary.x_au + home.semi_major_axis_au * math.cos(home.phase_rad))
            home.y_au = float(bary.y_au + home.semi_major_axis_au * math.sin(home.phase_rad))
            comp.x_au = float(bary.x_au + comp.semi_major_axis_au * math.cos(comp.phase_rad))
            comp.y_au = float(bary.y_au + comp.semi_major_axis_au * math.sin(comp.phase_rad))

    def summary_dict(self) -> dict[str, Any]:
        total_offworld_pop = sum(c.population for c in self.colonies.values())
        max_tau = max(
            (self.get_light_lag_to_home(bid) for bid in self.colonies),
            default=0.0,
        )
        # Active interplanetary trade corridors for animated Orrery & 3D telemetry
        trade_routes: list[dict[str, Any]] = [
            {
                "origin_id": "homeworld",
                "dest_id": "thurayya",
                "cargo": "Auric Metals & Volatiles" if "thurayya" in self.colonies else "Binary Probe & Relay",
                "volume": 28.0 if "thurayya" in self.colonies else 6.0,
                "color": "#fbbf24",
            }
        ]
        for bid, col in self.colonies.items():
            if bid == "thurayya":
                continue
            origin = "thurayya" if bid in ("belt_transfer_hub", "ares_basin") and "thurayya" in self.colonies else "homeworld"
            trade_routes.append({
                "origin_id": origin,
                "dest_id": bid,
                "cargo": "ISRU Propellant & Ore" if bid in ("cislunar_depot", "belt_transfer_hub") else "CELSS & Habitat Freight",
                "volume": round(min(40.0, 5.0 + col.population / 1000.0), 1),
                "color": "#38bdf8" if bid in ("cislunar_depot", "low_orbit_ring") else "#34d399",
            })

        return {
            "star": self.star.to_dict(),
            "active_propulsion_mode": self.active_propulsion_mode,
            "body_count": len(self.bodies),
            "colonized_count": len(self.colonies),
            "total_offworld_population": round(total_offworld_pop, 0),
            "max_active_colony_light_lag_min": round(max_tau, 2),
            "bodies": [b.to_dict() for b in self.bodies.values()],
            "colonies": [c.to_dict() for c in self.colonies.values()],
            "transfer_windows": [tw.to_dict() for tw in self.homeworld_transfers.values()],
            "active_trade_routes": trade_routes,
            "asteroid_nodes": self.asteroid_nodes,
            "mining_operations": self.mining_operations,
            "annual_metals_mined_tons": round(self.annual_metals_mined_tons, 1),
            "annual_volatiles_mined_tons": round(self.annual_volatiles_mined_tons, 1),
            "cumulative_metals_mined_tons": round(self.cumulative_metals_mined_tons, 0),
            "cumulative_volatiles_mined_tons": round(self.cumulative_volatiles_mined_tons, 0),
        }
